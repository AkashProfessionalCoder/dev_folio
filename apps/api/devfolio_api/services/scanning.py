"""Static checks on component source.

Pasted community code ends up in other people's sites, so every version is
scanned and the findings are shown before anyone adds it. The scan never
blocks a save: it informs. Reviewed ("official") components are the ones the
maintainers have read by hand.
"""
import re

# A Vue single-file component's own <script setup> block is not a script tag in the page.
_VUE_SFC_SCRIPT = re.compile(r"(?m)^<script\b[^>]*>")

_CHECKS: list[tuple[str, re.Pattern[str], str]] = [
    ("network", re.compile(r"\b(fetch|XMLHttpRequest|WebSocket|EventSource|navigator\.sendBeacon)\b"),
     "makes network requests"),
    ("eval", re.compile(r"\b(eval|new\s+Function)\s*\("), "runs code from strings (eval)"),
    ("storage", re.compile(r"\b(localStorage|sessionStorage|indexedDB|document\.cookie)\b"),
     "reads or writes browser storage or cookies"),
    ("raw-html", re.compile(r"dangerouslySetInnerHTML|v-html|\.innerHTML\s*="), "injects raw HTML"),
    ("external-url", re.compile(r"""['"`]https?://(?!fonts\.(googleapis|gstatic|bunny)\.)[^'"`\s]+"""),
     "loads something from an external URL"),
    ("script-tag", re.compile(r"<script\b", re.I), "adds script tags"),
    ("window-open", re.compile(r"\bwindow\.(open|location)\b"), "opens windows or navigates"),
]


def scan_files(files: list[dict]) -> list[dict]:
    """Return one finding per (check, file): {"code", "message", "file"}."""
    findings: list[dict] = []
    for f in files:
        content = f.get("content", "")
        path = f.get("path", "")
        for code, pattern, message in _CHECKS:
            text = _VUE_SFC_SCRIPT.sub("", content) if code == "script-tag" and path.endswith(".vue") else content
            if pattern.search(text):
                findings.append({"code": code, "message": message, "file": f.get("path", "")})
    return findings


def scan_implementations(implementations: dict) -> list[dict]:
    out: list[dict] = []
    for framework, impl in implementations.items():
        for finding in scan_files(impl.get("files", [])):
            out.append({**finding, "framework": framework})
    return out
