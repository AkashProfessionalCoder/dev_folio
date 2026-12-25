"""Which link values are safe to put in a generated site.

Profile data reaches `href` and `src` attributes in every target. React 19 refuses
`javascript:` links at runtime, but Vue's `:href` binding does not, and imports
(JSON Resume, GitHub) bring in values nobody typed. So links are checked twice:

* `unsafe_links(profile)` lists bad values in a profile, so the API can refuse it;
* `strip_unsafe(value)` blanks any string that would run as script, anywhere in a
  manifest, right before code generation (a second line of defense that also covers
  template props and portfolio overrides).
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any

# Keys whose values are links or image sources in JSON Resume and in component props.
LINK_KEYS = {"url", "image", "website", "repository", "href", "src", "avatar", "picture", "link"}
ALLOWED = re.compile(r"^(https?://|mailto:|tel:|asset://|/|#|\./|media/)", re.I)
# Browsers ignore control characters and whitespace inside a scheme ("java\tscript:").
_SCHEME_NOISE = re.compile(r"[\x00-\x20\x7f]+")
_SCRIPT_SCHEME = re.compile(r"^(javascript|vbscript|data|blob|file):", re.I)
_SAFE_DATA_IMAGE = re.compile(r"^data:image/(png|jpe?g|gif|webp|avif);base64,", re.I)


def is_script_url(value: str) -> bool:
    """True if a browser would treat the value as a script or unsafe document URL."""
    squeezed = _SCHEME_NOISE.sub("", value)
    return bool(_SCRIPT_SCHEME.match(squeezed)) and not _SAFE_DATA_IMAGE.match(squeezed)


def is_allowed_link(value: str) -> bool:
    value = value.strip()
    return value == "" or (bool(ALLOWED.match(value)) and not is_script_url(value))


def _walk(value: Any, path: str = "") -> Iterator[tuple[str, str]]:
    if isinstance(value, dict):
        for k, v in value.items():
            here = f"{path}.{k}" if path else str(k)
            if k.lower() in LINK_KEYS and isinstance(v, str):
                yield here, v
            else:
                yield from _walk(v, here)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from _walk(v, f"{path}[{i}]")


def unsafe_links(profile: dict) -> list[str]:
    """Paths of link fields whose value isn't http(s), mailto, tel or an uploaded image."""
    return [path for path, v in _walk(profile) if not is_allowed_link(v)]


def strip_unsafe(value: Any) -> Any:
    """A copy with every script URL (anywhere, under any key) replaced by an empty string."""
    if isinstance(value, str):
        return "" if is_script_url(value) else value
    if isinstance(value, dict):
        return {k: strip_unsafe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [strip_unsafe(v) for v in value]
    return value


_DATE = re.compile(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$")


def bad_dates(profile: dict) -> list[str]:
    """Paths of JSON Resume date fields (startDate, endDate, date, releaseDate) that aren't YYYY[-MM[-DD]]."""
    import calendar

    out = []

    def check(path: str, v: str) -> None:
        if not v.strip():
            return
        m = _DATE.match(v.strip())
        month = int(m.group(2) or 1) if m else 0
        day = int(m.group(3) or 1) if m else 0
        if not m or not 1 <= month <= 12 or not 1 <= day <= calendar.monthrange(int(m.group(1)), month)[1]:
            out.append(path)

    def walk(value: Any, path: str = "") -> None:
        if isinstance(value, dict):
            for k, v in value.items():
                here = f"{path}.{k}" if path else str(k)
                if (k == "date" or k.endswith("Date")) and isinstance(v, str):
                    check(here, v)
                else:
                    walk(v, here)
        elif isinstance(value, list):
            for i, v in enumerate(value):
                walk(v, f"{path}[{i}]")

    walk(profile)
    return out
