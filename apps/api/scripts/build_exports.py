"""Generate every official template for every target and run a real `npm run build` on each.

This is the strongest test of Devfolio's main promise: the exported code always builds.
It needs no database: components and templates are read straight from packages/.

    python scripts/build_exports.py                  # all templates x all targets
    python scripts/build_exports.py --target nextjs  # one target
    python scripts/build_exports.py --out /tmp/df    # keep the generated projects
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from devfolio_api.cli import iter_component_packages, iter_template_packages, packages_dir  # noqa: E402
from devfolio_api.services.codegen import TARGETS, generate  # noqa: E402
from devfolio_api.services.resolver import build_manifest  # noqa: E402


def loader():
    versions = {}
    for c in iter_component_packages():
        versions[(c.slug, c.version.version)] = {
            "component": {"id": f"pkg-{c.slug}", "slug": c.slug, "name": c.name, "license": c.license, "author": "devfolio"},
            "version": {"id": f"pkg-{c.slug}-{c.version.version}", "version": c.version.version,
                        "props_schema": c.version.props_schema.model_dump(exclude_none=True),
                        "implementations": {k: v.model_dump() for k, v in c.version.implementations.items()}},
        }
    return lambda slug, version: versions.get((slug, version))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=list(TARGETS), action="append")
    parser.add_argument("--template", action="append")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--no-build", action="store_true", help="only generate files")
    args = parser.parse_args()

    profile = json.loads((packages_dir() / "sample-profile.json").read_text())
    load = loader()
    out_root = args.out or Path(tempfile.mkdtemp(prefix="devfolio-exports-"))
    failures = []
    for tpl in iter_template_packages():
        if args.template and tpl.slug not in args.template:
            continue
        for target in args.target or list(TARGETS):
            manifest = build_manifest(
                portfolio={"name": "Sample", "slug": f"sample-{tpl.slug}", "owner": "demo",
                           "overrides": {"meta": {"site_url": "https://demo.github.io/portfolio"}}},
                template={"slug": tpl.slug, "version": tpl.version.version,
                          "sections": [s.model_dump() for s in tpl.version.sections],
                          "tokens": tpl.version.tokens.model_dump(exclude_none=True)},
                profile=profile, load_version=load, target=target, release_number=1,
            )
            project = generate(manifest, target)
            folder = out_root / f"{tpl.slug}-{target}"
            shutil.rmtree(folder, ignore_errors=True)
            for path, content in project.files.items():
                dest = folder / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(content)
            print(f"generated {folder} ({len(project.files)} files)")
            if args.no_build:
                continue
            for cmd in (["npm", "install", "--no-audit", "--no-fund", "--loglevel=error"], ["npm", "run", "build"]):
                result = subprocess.run(cmd, cwd=folder, capture_output=True, text=True)
                if result.returncode != 0:
                    failures.append(f"{tpl.slug}/{target}: {' '.join(cmd)}\n{result.stdout[-3000:]}\n{result.stderr[-3000:]}")
                    break
            else:
                print(f"  built {tpl.slug}/{target}")
    for failure in failures:
        print("FAILED", failure, file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
