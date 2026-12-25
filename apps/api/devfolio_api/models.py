"""Database models.

The data model has four layers:

* Profile: one per user, shaped like JSON Resume. Template independent.
* Component -> ComponentVersion: a reusable section (hero, project grid, ...).
  Versions are immutable, so a published portfolio never changes under you.
* Template -> TemplateVersion: an ordered list of component versions plus
  design tokens, like a WordPress theme.
* Portfolio -> Release: a user's site. Every publish creates an immutable,
  numbered Release whose manifest pins exact component code and content.

Uploaded images live in Asset and are referenced as ``asset://<id>`` strings, so
releases keep pointing at them. See services/assets.py.
"""
import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_id() -> uuid.UUID:
    return uuid.uuid4()


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    username: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    # "user" for everyone; "admin" can mark components official.
    role: Mapped[str] = mapped_column(String(20), default="user", nullable=False)

    profile: Mapped["Profile"] = relationship(back_populates="user", uselist=False)


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    data: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="profile")


class Component(TimestampMixin, Base):
    __tablename__ = "components"
    __table_args__ = (
        Index("ix_components_listing", "visibility", "status", "created_at"),
        Index("ix_components_tags", "tags", postgresql_using="gin"),
        Index("ix_components_name_trgm", "name", postgresql_using="gin", postgresql_ops={"name": "gin_trgm_ops"}),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    # section | block | effect
    kind: Mapped[str] = mapped_column(String(20), default="section", nullable=False)
    tags: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    license: Mapped[str] = mapped_column(String(40), default="MIT", nullable=False)
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    forked_from_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("components.id", ondelete="SET NULL"))
    # public | private
    visibility: Mapped[str] = mapped_column(String(20), default="public", nullable=False)
    # community | official | flagged
    status: Mapped[str] = mapped_column(String(20), default="community", nullable=False)
    # Denormalized from the newest version so listings need no join.
    latest_version: Mapped[str | None] = mapped_column(String(40))
    frameworks: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)

    author: Mapped[User] = relationship()
    versions: Mapped[list["ComponentVersion"]] = relationship(
        back_populates="component", order_by="ComponentVersion.created_at", cascade="all, delete-orphan"
    )


class ComponentVersion(TimestampMixin, Base):
    __tablename__ = "component_versions"
    __table_args__ = (UniqueConstraint("component_id", "version"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    component_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("components.id", ondelete="CASCADE"), index=True)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    # {"props": [{"name", "type", "label", "default", "bind", "fields"}]}
    props_schema: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    # {"react": {"entry", "files": [{"path", "content"}], "dependencies": {}, "styling": "css"|"tailwind"}, "vue": {...}}
    implementations: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    preview_props: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    # Results of the static scan (network calls, eval, storage access...), shown before use.
    warnings: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    changelog: Mapped[str] = mapped_column(Text, default="", nullable=False)

    component: Mapped[Component] = relationship(back_populates="versions")


class ComponentStar(Base):
    __tablename__ = "component_stars"
    __table_args__ = (Index("ix_component_stars_component_created", "component_id", "created_at"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    component_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("components.id", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ComponentUse(Base):
    """One row per component per published release. Feeds the leaderboards."""

    __tablename__ = "component_uses"
    __table_args__ = (
        UniqueConstraint("component_id", "release_id"),
        Index("ix_component_uses_component_created", "component_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    component_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("components.id", ondelete="CASCADE"))
    component_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("component_versions.id", ondelete="CASCADE"))
    release_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("releases.id", ondelete="CASCADE"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Template(TimestampMixin, Base):
    __tablename__ = "templates"
    __table_args__ = (Index("ix_templates_listing", "visibility", "status", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    forked_from_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("templates.id", ondelete="SET NULL"))
    visibility: Mapped[str] = mapped_column(String(20), default="public", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="community", nullable=False)
    latest_version: Mapped[str | None] = mapped_column(String(40))

    author: Mapped[User] = relationship()
    versions: Mapped[list["TemplateVersion"]] = relationship(
        back_populates="template", order_by="TemplateVersion.created_at", cascade="all, delete-orphan"
    )


class TemplateVersion(TimestampMixin, Base):
    __tablename__ = "template_versions"
    __table_args__ = (UniqueConstraint("template_id", "version"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    template_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("templates.id", ondelete="CASCADE"), index=True)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    # [{"id": "hero", "component": "aurora-hero", "version": "1.0.0", "props": {}, "bindings": {}}]
    sections: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    # {"colors": {...}, "fonts": {...}, "radius": "12px", "motion": "full"}
    tokens: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    template: Mapped[Template] = relationship(back_populates="versions")


class Portfolio(TimestampMixin, Base):
    __tablename__ = "portfolios"
    __table_args__ = (UniqueConstraint("user_id", "slug"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), nullable=False)
    template_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("template_versions.id"))
    # {"order": ["hero", ...], "hidden": ["blog"], "props": {"hero": {"title": "..."}}, "tokens": {...}}
    overrides: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    # react-vite | nextjs | vue-vite
    target: Mapped[str] = mapped_column(String(20), default="react-vite", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    template_version: Mapped[TemplateVersion] = relationship()
    releases: Mapped[list["Release"]] = relationship(
        back_populates="portfolio", order_by="Release.number.desc()", cascade="all, delete-orphan"
    )
    deploy_target: Mapped["DeployTarget"] = relationship(
        back_populates="portfolio", uselist=False, cascade="all, delete-orphan"
    )


class Release(TimestampMixin, Base):
    __tablename__ = "releases"
    __table_args__ = (UniqueConstraint("portfolio_id", "number"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    portfolio_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"), index=True)
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    target: Mapped[str] = mapped_column(String(20), nullable=False)
    manifest: Mapped[dict] = mapped_column(JSONB, nullable=False)
    # none | pushed | failed
    deploy_status: Mapped[str] = mapped_column(String(20), default="none", nullable=False)
    deploy_commit_sha: Mapped[str | None] = mapped_column(String(64))
    deploy_error: Mapped[str | None] = mapped_column(Text)

    portfolio: Mapped[Portfolio] = relationship(back_populates="releases")


class DeployTarget(TimestampMixin, Base):
    __tablename__ = "deploy_targets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    portfolio_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"), unique=True)
    provider: Mapped[str] = mapped_column(String(20), default="github", nullable=False)
    repo_owner: Mapped[str] = mapped_column(String(100), nullable=False)
    repo_name: Mapped[str] = mapped_column(String(100), nullable=False)
    branch: Mapped[str] = mapped_column(String(100), default="main", nullable=False)
    # Fernet-encrypted token; never returned by the API.
    token_encrypted: Mapped[str] = mapped_column(Text, nullable=False)

    portfolio: Mapped[Portfolio] = relationship(back_populates="deploy_target")


class Asset(TimestampMixin, Base):
    """An uploaded image. Stored in Postgres so a self-hosted Devfolio needs no object store.

    Images are small (a few hundred KB, capped by MAX_ASSET_BYTES), and exports copy
    them into the generated project, so the API only serves them to previews.
    """
    __tablename__ = "assets"
    __table_args__ = (
        # Dedupes re-uploads of the same file.
        UniqueConstraint("owner_id", "sha256"),
        # "My images, newest first" without a sort.
        Index("ix_assets_owner_created", "owner_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    filename: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    content_type: Mapped[str] = mapped_column(String(40), nullable=False)
    size: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    # Deferred so listing assets never loads the bytes.
    data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, deferred=True)


class ComponentReport(Base):
    """Someone's report that a component is harmful, broken, copied or spam.

    One per person per component (reporting again updates it). Reports from enough
    different people hide the component from listings until a maintainer looks;
    portfolios that already use it keep working because their versions are pinned.
    """
    __tablename__ = "component_reports"
    __table_args__ = (
        UniqueConstraint("component_id", "reporter_id"),
        # The maintainer queue: open reports, oldest first.
        Index("ix_component_reports_queue", "status", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=new_id)
    component_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("components.id", ondelete="CASCADE"), nullable=False)
    reporter_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    reason: Mapped[str] = mapped_column(String(20), nullable=False)
    details: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="open", nullable=False)  # open | resolved | dismissed
    resolution_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    resolved_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    component: Mapped[Component] = relationship()
    reporter: Mapped[User] = relationship(foreign_keys=[reporter_id])
