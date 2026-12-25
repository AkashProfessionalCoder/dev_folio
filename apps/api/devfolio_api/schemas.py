"""Request and response models.

Validation lives here, so routers stay thin. The component format (props schema
and implementations) is documented in docs/components.md.
"""
import re
import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
USERNAME_RE = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9-]{1,38})$")
# Files a component may ship. Anything else (binaries, shell scripts, configs) is refused.
ALLOWED_EXTENSIONS = (".jsx", ".tsx", ".js", ".ts", ".vue", ".css", ".json", ".svg", ".md")
NPM_NAME_RE = re.compile(r"^(@[a-z0-9-~][a-z0-9-._~]*/)?[a-z0-9-~][a-z0-9-._~]*$")

Target = Literal["react-vite", "nextjs", "vue-vite"]
Framework = Literal["react", "vue"]
PropType = Literal["string", "text", "number", "boolean", "image", "url", "color", "list", "stringList", "object"]


def validate_slug(value: str) -> str:
    if not SLUG_RE.match(value) or len(value) > 80:
        raise ValueError("use lowercase letters, numbers and single dashes, up to 80 characters")
    return value


def validate_relative_path(path: str) -> str:
    """A component file path must stay inside its own folder."""
    if not path or path.startswith(("/", "\\")) or ":" in path:
        raise ValueError(f"file path must be relative: {path!r}")
    parts = path.replace("\\", "/").split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise ValueError(f"file path may not contain empty, '.' or '..' parts: {path!r}")
    if not path.endswith(ALLOWED_EXTENSIONS):
        raise ValueError(f"file type not allowed: {path!r}")
    return "/".join(parts)


# ---------------------------------------------------------------- auth


def required_name(value: str) -> str:
    """Trimmed, single-spaced and not empty: a name made of spaces is no name."""
    value = " ".join(value.split())
    if not value:
        raise ValueError("enter a name")
    return value


class RegisterIn(BaseModel):
    email: EmailStr
    username: str = Field(min_length=2, max_length=39)
    password: str = Field(min_length=10, max_length=200)
    display_name: str = Field(default="", max_length=120)

    @field_validator("username")
    @classmethod
    def check_username(cls, v: str) -> str:
        if not USERNAME_RE.match(v):
            raise ValueError("use letters, numbers and dashes, and start with a letter or number")
        return v.lower()


class LoginIn(BaseModel):
    # Plain string: sign-in should never fail on email syntax rules that registration enforced.
    email: str = Field(max_length=320)
    password: str = Field(max_length=200)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    username: str
    display_name: str
    role: str


class AuthorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    username: str
    display_name: str


# ---------------------------------------------------------------- profile


class ProfileOut(BaseModel):
    data: dict[str, Any]
    updated_at: datetime | None = None


ReportReason = Literal["malicious", "broken", "copyright", "spam", "other"]


class ReportIn(BaseModel):
    reason: ReportReason
    details: str = Field(default="", max_length=1000)


class ReportOut(BaseModel):
    id: uuid.UUID
    reason: ReportReason
    details: str
    status: str
    created_at: datetime


class QueueReport(BaseModel):
    id: uuid.UUID
    reason: ReportReason
    details: str
    reporter: str
    created_at: datetime


class QueueItem(BaseModel):
    slug: str
    name: str
    author: str
    status: str
    latest_version: str
    warnings: list[str] = Field(description="Static scan warnings on the latest version")
    open_reports: list[QueueReport]


class ModerationQueue(BaseModel):
    reported: list[QueueItem] = Field(description="Components with open reports, most reported first")
    candidates: list[QueueItem] = Field(description="Community components most used in the last 30 days, for an Official review")


class ResolveIn(BaseModel):
    action: Literal["resolve", "dismiss"]
    note: str = Field(default="", max_length=1000)
    component_status: Literal["community", "official", "flagged"] | None = Field(
        default=None, description="Optionally set the component's status in the same step")


class GitHubImportIn(BaseModel):
    username: str = Field(min_length=1, max_length=39, description="A public GitHub username")
    max_projects: int = Field(default=6, ge=1, le=12)


class GitHubImportOut(BaseModel):
    data: dict[str, Any] = Field(description="The merged profile. Not saved: PUT /api/profile to keep it.")
    filled: list[str]
    projects_added: list[str]
    skills_added: list[str]


class ProfileIn(BaseModel):
    data: dict[str, Any]

    @field_validator("data")
    @classmethod
    def limit_size(cls, v: dict) -> dict:
        import json

        if len(json.dumps(v)) > 200_000:
            raise ValueError("profile is too large (200 KB limit)")
        from .services.urls import bad_dates, unsafe_links

        bad = unsafe_links(v)
        if bad:
            raise ValueError("links must start with https://, http://, mailto: or tel:; check " + ", ".join(bad[:5]))
        dates = bad_dates(v)
        if dates:
            raise ValueError("dates must look like 2024-03 (YYYY-MM); check " + ", ".join(dates[:5]))
        return v


# ---------------------------------------------------------------- components


class PropDef(BaseModel):
    name: str = Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]*$", max_length=64)
    type: PropType = "string"
    label: str = ""
    default: Any = None
    # Dotted path into the profile, e.g. "basics.name" or "projects".
    bind: str | None = Field(default=None, max_length=120)
    # Shape of each item, for "list" and "object" props.
    fields: list["PropDef"] = Field(default_factory=list)
    description: str = ""


class PropsSchema(BaseModel):
    props: list[PropDef] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_names(self):
        names = [p.name for p in self.props]
        if len(names) != len(set(names)):
            raise ValueError("prop names must be unique")
        return self


class FileIn(BaseModel):
    path: str
    content: str

    @field_validator("path")
    @classmethod
    def check_path(cls, v: str) -> str:
        return validate_relative_path(v)


class Implementation(BaseModel):
    entry: str
    files: list[FileIn] = Field(min_length=1, max_length=30)
    dependencies: dict[str, str] = Field(default_factory=dict)
    styling: Literal["css", "tailwind"] = "css"

    @field_validator("dependencies")
    @classmethod
    def check_deps(cls, v: dict[str, str]) -> dict[str, str]:
        for name, rng in v.items():
            if not NPM_NAME_RE.match(name) or len(name) > 214:
                raise ValueError(f"not a valid npm package name: {name!r}")
            if not re.match(r"^[\w.^~<>=*| -]{1,40}$", rng):
                raise ValueError(f"version range for {name} must be a plain semver range")
        return v

    @model_validator(mode="after")
    def entry_exists(self):
        paths = {f.path for f in self.files}
        if self.entry not in paths:
            raise ValueError(f"entry {self.entry!r} is not one of the files")
        if len(paths) != len(self.files):
            raise ValueError("file paths must be unique")
        return self


class ComponentVersionIn(BaseModel):
    version: str
    props_schema: PropsSchema = Field(default_factory=PropsSchema)
    implementations: dict[Framework, Implementation]
    preview_props: dict[str, Any] = Field(default_factory=dict)
    changelog: str = Field(default="", max_length=5000)

    @field_validator("version")
    @classmethod
    def check_version(cls, v: str) -> str:
        if not SEMVER_RE.match(v):
            raise ValueError("version must look like 1.0.0")
        return v

    @field_validator("implementations")
    @classmethod
    def at_least_one(cls, v: dict) -> dict:
        if "react" not in v and "vue" not in v:
            raise ValueError("provide a react or a vue implementation")
        return v


class ComponentIn(BaseModel):
    slug: str
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)
    kind: Literal["section", "block", "effect"] = "section"
    tags: list[str] = Field(default_factory=list, max_length=12)
    license: str = Field(default="MIT", max_length=40)
    visibility: Literal["public", "private"] = "public"
    version: ComponentVersionIn

    _slug = field_validator("slug")(lambda cls, v: validate_slug(v))

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, v: list[str]) -> list[str]:
        return sorted({t.strip().lower()[:30] for t in v if t.strip()})


class ComponentVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version: str
    props_schema: dict
    implementations: dict
    preview_props: dict
    warnings: list
    changelog: str
    created_at: datetime


class ComponentSummary(BaseModel):
    slug: str
    name: str
    description: str
    kind: str
    tags: list[str]
    license: str
    status: str
    visibility: str
    author: AuthorOut
    latest_version: str | None
    frameworks: list[str]
    stars: int = 0
    uses: int = 0
    forked_from: str | None = None
    created_at: datetime


class ComponentDetail(ComponentSummary):
    versions: list[str]
    latest: ComponentVersionOut | None
    starred_by_me: bool = False


class ForkIn(BaseModel):
    slug: str
    name: str | None = None

    _slug = field_validator("slug")(lambda cls, v: validate_slug(v))


class InferPropsIn(BaseModel):
    source: str = Field(max_length=200_000)
    framework: Framework = "react"


class ShadcnImportIn(BaseModel):
    """A shadcn registry item, pasted as JSON. See https://ui.shadcn.com/docs/registry."""

    item: dict[str, Any]
    slug: str | None = None


class ComponentPage(BaseModel):
    items: list[ComponentSummary]
    total: int


# ---------------------------------------------------------------- templates


class SectionRef(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]{1,40}$")
    component: str
    version: str
    props: dict[str, Any] = Field(default_factory=dict)
    bindings: dict[str, str] = Field(default_factory=dict)


class Tokens(BaseModel):
    model_config = ConfigDict(extra="forbid")

    colors: dict[str, str] = Field(default_factory=dict)
    fonts: dict[str, str] = Field(default_factory=dict)
    radius: str | None = None
    motion: Literal["full", "reduced", "none"] | None = None
    fonts_href: str | None = None

    @field_validator("colors", "fonts")
    @classmethod
    def safe_values(cls, v: dict[str, str]) -> dict[str, str]:
        for key, value in v.items():
            if not re.match(r"^[a-zA-Z0-9-]{1,30}$", key):
                raise ValueError(f"token name not allowed: {key!r}")
            # Values end up in CSS; block anything that could close the rule.
            if re.search(r"[;{}<>]", value) or len(value) > 200:
                raise ValueError(f"token value not allowed for {key!r}")
        return v

    @field_validator("radius")
    @classmethod
    def safe_radius(cls, v):
        if v is not None and not re.match(r"^\d{1,3}(px|rem|em|%)$", v):
            raise ValueError("radius must look like 12px or 1rem")
        return v

    @field_validator("fonts_href")
    @classmethod
    def safe_href(cls, v):
        if v is not None and not re.match(r"^https://(fonts\.googleapis\.com|fonts\.bunny\.net)/css2?\?[\w=&:;,.@+%-]+$", v):
            raise ValueError("fonts_href must be a Google Fonts or Bunny Fonts CSS URL")
        return v


class TemplateVersionIn(BaseModel):
    version: str
    sections: list[SectionRef] = Field(min_length=1, max_length=40)
    tokens: Tokens = Field(default_factory=Tokens)

    @field_validator("version")
    @classmethod
    def check_version(cls, v: str) -> str:
        if not SEMVER_RE.match(v):
            raise ValueError("version must look like 1.0.0")
        return v

    @model_validator(mode="after")
    def unique_sections(self):
        ids = [s.id for s in self.sections]
        if len(ids) != len(set(ids)):
            raise ValueError("section ids must be unique")
        return self


class TemplateIn(BaseModel):
    slug: str
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)
    visibility: Literal["public", "private"] = "public"
    version: TemplateVersionIn

    _slug = field_validator("slug")(lambda cls, v: validate_slug(v))


class TemplateVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version: str
    sections: list
    tokens: dict
    created_at: datetime


class TemplateOut(BaseModel):
    slug: str
    name: str
    description: str
    status: str
    author: AuthorOut
    versions: list[str]
    latest: TemplateVersionOut | None
    forked_from: str | None = None
    created_at: datetime


# ---------------------------------------------------------------- portfolios


class ComponentPin(BaseModel):
    component: str = Field(max_length=80)
    version: str = Field(max_length=40)


class AddedSection(ComponentPin):
    """A section the portfolio adds on top of its template: any public component, or one of the owner's own."""
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{0,39}$")


class Overrides(BaseModel):
    order: list[str] = Field(default_factory=list)
    hidden: list[str] = Field(default_factory=list)
    props: dict[str, dict[str, Any]] = Field(default_factory=dict)
    tokens: Tokens = Field(default_factory=Tokens)
    meta: dict[str, str] = Field(default_factory=dict)
    # Sections added to the template, and template sections drawn by another component.
    added: list[AddedSection] = Field(default_factory=list, max_length=30)
    swaps: dict[str, ComponentPin] = Field(default_factory=dict)

    @model_validator(mode="after")
    def unique_added_ids(self):
        ids = [a.id for a in self.added]
        if len(ids) != len(set(ids)):
            raise ValueError("added sections need different ids")
        return self


class PortfolioIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    slug: str
    template: str
    template_version: str | None = None
    target: Target = "react-vite"

    _slug = field_validator("slug")(lambda cls, v: validate_slug(v))
    _name = field_validator("name")(lambda cls, v: required_name(v))


class PortfolioPatch(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    target: Target | None = None
    overrides: Overrides | None = None
    template: str | None = None
    template_version: str | None = None

    _name = field_validator("name")(lambda cls, v: None if v is None else required_name(v))


class DeployTargetOut(BaseModel):
    provider: str
    repo_owner: str
    repo_name: str
    branch: str


class PortfolioOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    target: str
    template: str
    template_version: str
    overrides: dict
    deploy_target: DeployTargetOut | None
    latest_release: int | None
    updated_at: datetime | None


class PublishStatusOut(BaseModel):
    latest_release: int | None
    changed: bool = Field(description="False when publishing now would produce the same site as the latest release")


class ReleaseIn(BaseModel):
    notes: str = Field(default="", max_length=5000)
    deploy: bool = True


class ReleaseOut(BaseModel):
    id: uuid.UUID
    number: int
    notes: str
    target: str
    deploy_status: str
    deploy_commit_sha: str | None
    deploy_error: str | None
    created_at: datetime
    components: list[dict]


class DeployTargetIn(BaseModel):
    repo_owner: str = Field(pattern=r"^[A-Za-z0-9-]{1,39}$")
    repo_name: str = Field(pattern=r"^[A-Za-z0-9._-]{1,100}$")
    branch: str = Field(default="main", pattern=r"^[A-Za-z0-9._/-]{1,100}$")
    token: str = Field(min_length=20, max_length=400)


class PreviewOut(BaseModel):
    target: str
    files: dict[str, str]
    dependencies: dict[str, str]
    warnings: list[str]


class LeaderboardEntry(BaseModel):
    rank: int
    slug: str
    name: str
    author: AuthorOut
    score: int
    uses: int
    stars: int
    forks: int


class LeaderboardOut(BaseModel):
    period: Literal["week", "month", "all"]
    since: datetime | None
    entries: list[LeaderboardEntry]


class ComponentPreviewIn(BaseModel):
    """Preview code that isn't saved yet (the component editor)."""

    framework: Framework = "react"
    implementation: Implementation
    props: dict[str, Any] = Field(default_factory=dict)
    tokens: Tokens = Field(default_factory=Tokens)


class TemplatePreviewIn(BaseModel):
    """Preview a template that isn't saved yet (the template composer)."""

    sections: list[SectionRef] = Field(min_length=1, max_length=40)
    tokens: Tokens = Field(default_factory=Tokens)
    framework: Framework = "react"


class AssetOut(BaseModel):
    id: uuid.UUID
    ref: str = Field(description="Put this in a profile field or an image prop: asset://<id>")
    url: str = Field(description="Where this API serves the image, for showing it in the builder")
    filename: str
    content_type: str
    size: int
    created_at: datetime


PropDef.model_rebuild()
