"""Publish a generated project to the user's own GitHub repository.

One release becomes one commit on the configured branch. The commit replaces
the generated files and keeps a few files that belong to the user (CNAME for a
custom domain, and anything listed in .devfolio-keep). The generated workflow
then builds the site and deploys it to GitHub Pages.

Uses the Git Data API (blobs -> tree -> commit -> ref), so it works without a
local clone. The token needs: Contents (read/write), Workflows (read/write) and
Pages (read/write) on that one repository. A fine-grained token is recommended.
"""
import base64
from dataclasses import dataclass

import httpx

ALWAYS_KEEP = {"CNAME", ".devfolio-keep"}


class PublishError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


@dataclass
class PublishResult:
    commit_sha: str
    commit_url: str
    pages_enabled: bool


class GitHubPublisher:
    def __init__(self, token: str, api_url: str = "https://api.github.com", transport: httpx.BaseTransport | None = None):
        self._client = httpx.Client(
            base_url=api_url,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "devfolio-publisher",
            },
            timeout=30.0,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # ------------------------------------------------------------- helpers

    def _req(self, method: str, url: str, ok: tuple[int, ...] = (200, 201), **kwargs) -> httpx.Response:
        try:
            res = self._client.request(method, url, **kwargs)
        except httpx.HTTPError as exc:
            raise PublishError(f"could not reach GitHub: {exc.__class__.__name__}") from exc
        if res.status_code not in ok:
            raise PublishError(self._explain(res), res.status_code)
        return res

    @staticmethod
    def _explain(res: httpx.Response) -> str:
        try:
            msg = res.json().get("message", "")
        except ValueError:
            msg = ""
        hints = {
            401: "the token is invalid or expired",
            403: "the token is missing a permission (Contents, Workflows and Pages need write access)",
            404: "the repository was not found, or the token can't see it",
            409: "the repository is empty or the branch moved; try again",
            422: "GitHub refused the change",
        }
        hint = hints.get(res.status_code, "GitHub returned an error")
        return f"{hint} (HTTP {res.status_code}{': ' + msg if msg else ''})"

    # ------------------------------------------------------------- steps

    def _head(self, owner: str, repo: str, branch: str) -> tuple[str | None, str | None]:
        """Return (commit_sha, tree_sha) of the branch, or (None, None) for an empty repository."""
        res = self._req("GET", f"/repos/{owner}/{repo}/git/ref/heads/{branch}", ok=(200, 404, 409))
        if res.status_code in (404, 409):
            # 404 can mean "branch missing" or "repo missing": check the repo itself.
            self._req("GET", f"/repos/{owner}/{repo}")
            return None, None
        commit_sha = res.json()["object"]["sha"]
        commit = self._req("GET", f"/repos/{owner}/{repo}/git/commits/{commit_sha}").json()
        return commit_sha, commit["tree"]["sha"]

    def _kept_entries(self, owner: str, repo: str, tree_sha: str | None) -> list[dict]:
        if not tree_sha:
            return []
        tree = self._req("GET", f"/repos/{owner}/{repo}/git/trees/{tree_sha}", params={"recursive": "1"}).json()
        entries = {e["path"]: e for e in tree.get("tree", []) if e.get("type") == "blob"}
        keep = set(ALWAYS_KEEP)
        if ".devfolio-keep" in entries:
            blob = self._req("GET", f"/repos/{owner}/{repo}/git/blobs/{entries['.devfolio-keep']['sha']}").json()
            text = base64.b64decode(blob.get("content", "")).decode("utf-8", "replace")
            keep |= {line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#")}
        return [
            {"path": path, "mode": e["mode"], "type": "blob", "sha": e["sha"]}
            for path, e in entries.items()
            if path in keep
        ]

    def _bootstrap_empty_repo(self, owner: str, repo: str, branch: str) -> tuple[str, str]:
        """The Git Data API can't write to an empty repository, so create a first commit."""
        content = base64.b64encode(b"# Portfolio\n\nPublished with Devfolio.\n").decode()
        self._req(
            "PUT",
            f"/repos/{owner}/{repo}/contents/README.md",
            json={"message": "Initialize repository", "content": content, "branch": branch},
        )
        commit_sha, tree_sha = self._head(owner, repo, branch)
        if not commit_sha:
            raise PublishError("could not initialize the empty repository")
        return commit_sha, tree_sha

    def enable_pages(self, owner: str, repo: str) -> bool:
        """Turn on Pages with GitHub Actions as the source. True when it is on (or already was)."""
        res = self._req("POST", f"/repos/{owner}/{repo}/pages", ok=(201, 409, 403, 422), json={"build_type": "workflow"})
        if res.status_code in (201, 409):
            if res.status_code == 409:  # already enabled: make sure it builds from Actions
                self._req("PUT", f"/repos/{owner}/{repo}/pages", ok=(204, 400, 403, 422), json={"build_type": "workflow"})
            return True
        return False

    def publish(self, *, owner: str, repo: str, branch: str, files: dict[str, str], message: str,
                binary: dict[str, bytes] | None = None) -> PublishResult:
        parent, base_tree = self._head(owner, repo, branch)
        if parent is None:
            parent, base_tree = self._bootstrap_empty_repo(owner, repo, branch)

        tree_entries = self._kept_entries(owner, repo, base_tree)
        kept_paths = {e["path"] for e in tree_entries}
        for path, content in sorted(files.items()):
            if path in kept_paths:
                continue
            # Inline content works for text files.
            tree_entries.append({"path": path, "mode": "100644", "type": "blob", "content": content})
        for path, data in sorted((binary or {}).items()):
            if path in kept_paths:
                continue
            # Binary files (images) need a base64 blob first; inline tree content is text only.
            blob = self._req("POST", f"/repos/{owner}/{repo}/git/blobs",
                             json={"content": base64.b64encode(data).decode("ascii"), "encoding": "base64"}).json()
            tree_entries.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})

        tree = self._req("POST", f"/repos/{owner}/{repo}/git/trees", json={"tree": tree_entries}).json()
        commit = self._req(
            "POST",
            f"/repos/{owner}/{repo}/git/commits",
            json={"message": message, "tree": tree["sha"], "parents": [parent]},
        ).json()
        self._req(
            "PATCH",
            f"/repos/{owner}/{repo}/git/refs/heads/{branch}",
            json={"sha": commit["sha"], "force": False},
        )
        pages = self.enable_pages(owner, repo)
        return PublishResult(
            commit_sha=commit["sha"],
            commit_url=f"https://github.com/{owner}/{repo}/commit/{commit['sha']}",
            pages_enabled=pages,
        )
