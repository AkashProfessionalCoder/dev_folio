"""Command line tasks.

    python -m devfolio_api.cli seed            # load official components and templates from packages/
    python -m devfolio_api.cli seed --demo     # ...plus a demo account with a sample profile
    python -m devfolio_api.cli make-admin EMAIL
    python -m devfolio_api.cli check-packages  # validate packages/ without touching the database

The seed is idempotent: run it after every pull. New versions in packages/ are
added; existing versions are never changed (versions are permanent).
"""
import argparse
import json
import os
import secrets
import sys
from pathlib import Path

from sqlalchemy import select

from .db import get_db
from .models import Portfolio, Profile, User
from .schemas import ComponentIn, ComponentVersionIn, TemplateIn, TemplateVersionIn
from .security import hash_password
from .services import catalog

DEFAULT_PACKAGES = Path(__file__).resolve().parents[3] / "packages"


def packages_dir() -> Path:
    return Path(os.environ.get("DEVFOLIO_PACKAGES", DEFAULT_PACKAGES))


def load_component_package(folder: Path) -> dict:
    """Read packages/components/<slug>/component.json and inline the files it points to."""
    spec = json.loads((folder / "component.json").read_text())
    implementations = {}
    for framework, impl in spec["implementations"].items():
        files = [{"path": name, "content": (folder / src).read_text()} for name, src in impl["files"].items()]
        implementations[framework] = {
            "entry": impl["entry"],
            "files": files,
            "dependencies": impl.get("dependencies", {}),
            "styling": impl.get("styling", "css"),
        }
    return {
        "slug": spec["slug"],
        "name": spec["name"],
        "description": spec.get("description", ""),
        "kind": spec.get("kind", "section"),
        "tags": spec.get("tags", []),
        "license": spec.get("license", "MIT"),
        "version": {
            "version": spec["version"],
            "props_schema": {"props": spec.get("props", [])},
            "implementations": implementations,
            "preview_props": spec.get("preview_props", {}),
            "changelog": spec.get("changelog", ""),
        },
    }


def iter_component_packages():
    root = packages_dir() / "components"
    for folder in sorted(p for p in root.iterdir() if (p / "component.json").exists()):
        yield ComponentIn.model_validate(load_component_package(folder))


def iter_template_packages():
    root = packages_dir() / "templates"
    for path in sorted(root.glob("*.json")):
        raw = json.loads(path.read_text())
        version = {"version": raw["version"], "sections": raw["sections"], "tokens": raw.get("tokens", {})}
        yield TemplateIn.model_validate({**{k: raw[k] for k in ("slug", "name", "description")}, "version": version})


def system_user(db) -> User:
    user = db.scalar(select(User).where(User.username == "devfolio"))
    if user is None:
        user = User(
            email="maintainers@devfolio.invalid",
            username="devfolio",
            display_name="Devfolio",
            password_hash=hash_password(secrets.token_urlsafe(32)),  # nobody signs in as this account
            role="admin",
        )
        db.add(user)
        db.flush()
    return user


def seed(demo: bool = False) -> None:
    db = next(get_db())
    try:
        owner = system_user(db)
        for data in iter_component_packages():
            existing = db.scalar(select(catalog.Component).where(catalog.Component.slug == data.slug))
            if existing is None:
                catalog.create_component(db, owner, data)
                print(f"  + component {data.slug}@{data.version.version}")
            elif data.version.version not in {v.version for v in existing.versions}:
                catalog.add_component_version(db, existing, ComponentVersionIn.model_validate(data.version.model_dump()))
                print(f"  + component {data.slug}@{data.version.version} (new version)")
            else:
                stored = next(v for v in existing.versions if v.version == data.version.version)
                wanted = ComponentVersionIn.model_validate(data.version.model_dump()).model_dump(mode="json")["implementations"]
                if stored.implementations != wanted:
                    # Versions never change once stored, so an edited package needs a new version number.
                    print(f"  ! component {data.slug}@{data.version.version} differs from the database copy; "
                          "bump its version in component.json (or recreate a local dev database)")
        db.flush()
        for data in iter_template_packages():
            existing = db.scalar(select(catalog.Template).where(catalog.Template.slug == data.slug))
            if existing is None:
                catalog.create_template(db, owner, data)
                print(f"  + template {data.slug}@{data.version.version}")
            elif data.version.version not in {v.version for v in existing.versions}:
                catalog.add_template_version(db, existing, TemplateVersionIn.model_validate(data.version.model_dump()))
                print(f"  + template {data.slug}@{data.version.version} (new version)")
        if demo:
            _demo(db)
        db.commit()
        print("Seed finished.")
    finally:
        db.close()


def _demo(db) -> None:
    if db.scalar(select(User).where(User.username == "demo")):
        return
    user = User(email="demo@example.com", username="demo", display_name="Ada Lovelace",
                password_hash=hash_password("demo-password-123"))
    db.add(user)
    sample = json.loads((packages_dir() / "sample-profile.json").read_text())
    db.add(Profile(user=user, data=sample))
    db.flush()
    tpl = db.scalar(select(catalog.Template).where(catalog.Template.slug == "aurora"))
    db.add(Portfolio(user_id=user.id, name="My portfolio", slug="me", template_version=catalog.template_latest(tpl),
                     target="react-vite", overrides={}))
    print("  + demo account: demo@example.com / demo-password-123")


def make_admin(email: str) -> None:
    db = next(get_db())
    try:
        user = db.scalar(select(User).where(User.email == email.lower()))
        if user is None:
            sys.exit(f"No user with email {email}")
        user.role = "admin"
        db.commit()
        print(f"{email} is now a maintainer.")
    finally:
        db.close()


def check_packages() -> None:
    """Validate every package with the same rules the API uses. Exit 1 on the first problem."""
    count = 0
    for data in iter_component_packages():
        count += 1
        print(f"  ok component {data.slug}@{data.version.version} ({', '.join(data.version.implementations)})")
    slugs = {(d.slug, d.version.version) for d in iter_component_packages()}
    for tpl in iter_template_packages():
        missing = [f"{s.component}@{s.version}" for s in tpl.version.sections if (s.component, s.version) not in slugs]
        if missing:
            sys.exit(f"template {tpl.slug} uses unknown components: {', '.join(missing)}")
        print(f"  ok template {tpl.slug}@{tpl.version.version}")
    print(f"{count} components valid.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="devfolio_api.cli", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p_seed = sub.add_parser("seed", help="load official components and templates")
    p_seed.add_argument("--demo", action="store_true", help="also create a demo account")
    p_admin = sub.add_parser("make-admin", help="give an account maintainer rights")
    p_admin.add_argument("email")
    sub.add_parser("check-packages", help="validate packages/ without a database")
    args = parser.parse_args(argv)
    if args.command == "seed":
        seed(args.demo)
    elif args.command == "make-admin":
        make_admin(args.email)
    elif args.command == "check-packages":
        check_packages()


if __name__ == "__main__":
    main()
