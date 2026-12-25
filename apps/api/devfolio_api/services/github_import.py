"""Fill a profile from a public GitHub account: no token, no AI.

    import_github(profile, "octocat")  -> (merged profile, summary)

Reads the public user and their public repositories, then merges into the
existing JSON Resume profile without overwriting anything the user wrote:

* basics: name, headline (bio), photo, city, website and a GitHub link, only
  where the profile has no value yet;
* projects: the best original repositories (stars, then recent pushes), as
  JSON Resume projects with language and topics as keywords; repositories
  already in the profile (same URL) are skipped;
* skills: one "Languages" group from the languages of those repositories,
  added only if the profile has no skills yet.

The caller decides whether to save; this never writes to the database.
"""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field

import httpx

from .urls import is_allowed_link

USERNAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")


class GitHubImportError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


@dataclass
class ImportSummary:
    filled: list[str] = field(default_factory=list)
    projects_added: list[str] = field(default_factory=list)
    skills_added: list[str] = field(default_factory=list)


def _get(client: httpx.Client, url: str, **params) -> httpx.Response:
    try:
        res = client.get(url, params=params or None)
    except httpx.HTTPError as exc:
        raise GitHubImportError(f"Couldn't reach GitHub ({exc.__class__.__name__}). Try again in a moment.") from exc
    if res.status_code == 404:
        raise GitHubImportError("There's no public GitHub account with that username.", 404)
    if res.status_code in (403, 429):
        raise GitHubImportError("GitHub is limiting requests right now. Try again in a few minutes.", 429)
    if res.status_code != 200:
        raise GitHubImportError(f"GitHub answered with an error ({res.status_code}).")
    return res


def fetch(username: str, *, api_url: str = "https://api.github.com",
          transport: httpx.BaseTransport | None = None) -> tuple[dict, list[dict]]:
    """The public user and up to 100 of their repositories, most recently pushed first."""
    if not USERNAME_RE.match(username):
        raise GitHubImportError("That isn't a valid GitHub username.", 422)
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "devfolio-import"}
    with httpx.Client(base_url=api_url, headers=headers, timeout=15.0, transport=transport) as client:
        user = _get(client, f"/users/{username}").json()
        repos = _get(client, f"/users/{username}/repos", type="owner", sort="pushed", per_page=100).json()
    return user, repos


def pick_projects(repos: list[dict], limit: int) -> list[dict]:
    """Original, public, non-archived repositories, best first. The profile README repo is skipped."""
    owner_readme = {f"{r.get('owner', {}).get('login', '')}".lower() for r in repos}
    candidates = [
        r for r in repos
        if not r.get("fork") and not r.get("archived") and not r.get("private")
        and r.get("name", "").lower() not in owner_readme  # the <username>/<username> profile README
        and not r.get("name", "").lower().endswith(".github.io")
    ]
    candidates.sort(key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at") or ""), reverse=True)
    return candidates[:limit]


def _project(repo: dict) -> dict:
    keywords = [k for k in [repo.get("language"), *(repo.get("topics") or [])[:4]] if k]
    homepage = (repo.get("homepage") or "").strip()
    if homepage and not homepage.lower().startswith(("http://", "https://")):
        homepage = f"https://{homepage}" if "." in homepage and ":" not in homepage else ""
    project = {
        "name": repo.get("name", ""),
        "description": (repo.get("description") or "").strip(),
        "url": homepage if homepage and is_allowed_link(homepage) else repo.get("html_url", ""),
        "keywords": list(dict.fromkeys(keywords)),
    }
    if project["url"] != repo.get("html_url"):
        project["repository"] = repo.get("html_url", "")
    return {k: v for k, v in project.items() if v}


def merge(profile: dict, user: dict, repos: list[dict], max_projects: int = 6) -> tuple[dict, ImportSummary]:
    out = copy.deepcopy(profile or {})
    summary = ImportSummary()
    basics = out.setdefault("basics", {})

    def fill(key: str, value: str | None, label: str) -> None:
        if value and not basics.get(key):
            basics[key] = value.strip()
            summary.filled.append(label)

    fill("name", user.get("name") or user.get("login"), "name")
    fill("label", user.get("bio"), "headline")
    fill("image", user.get("avatar_url"), "photo")
    blog = (user.get("blog") or "").strip()
    if blog and not re.match(r"^https?://", blog):
        blog = f"https://{blog}" if ":" not in blog else ""
    fill("url", blog or None, "website")
    if user.get("location") and not (basics.get("location") or {}).get("city"):
        basics["location"] = {**(basics.get("location") or {}), "city": user["location"].strip()}
        summary.filled.append("city")

    profiles = basics.setdefault("profiles", [])
    if user.get("html_url") and not any((p.get("network") or "").lower() == "github" for p in profiles):
        profiles.append({"network": "GitHub", "username": user.get("login", ""), "url": user["html_url"]})
        summary.filled.append("GitHub link")

    projects = out.setdefault("projects", [])
    known = {p.get(k) for p in projects for k in ("url", "repository") if p.get(k)}
    for repo in pick_projects(repos, max_projects):
        project = _project(repo)
        if project.get("url") in known or project.get("repository") in known or repo.get("html_url") in known:
            continue
        projects.append(project)
        summary.projects_added.append(project["name"])

    if not out.get("skills"):
        languages = [r.get("language") for r in pick_projects(repos, 30) if r.get("language")]
        ranked = [lang for lang, _ in sorted(((lang, languages.count(lang)) for lang in set(languages)), key=lambda x: (-x[1], x[0]))]
        if ranked:
            out["skills"] = [{"name": "Languages", "keywords": ranked[:8]}]
            summary.skills_added = ranked[:8]
    return out, summary
