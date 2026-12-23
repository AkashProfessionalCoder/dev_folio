"""Pieces shared by every code generator target.

A target module (react_vite, nextjs, vue_vite) turns a manifest into a dict of
{path: content}. Everything that does not depend on the framework lives here:
section layout, dependency merging, design tokens as CSS, SEO files, the
GitHub Pages workflow, README and credits.
"""
import html
import json
import re
from dataclasses import dataclass, field

from ...schemas import validate_relative_path

# Versions used in generated projects. Bump them here, in one place.
VERSIONS = {
    "react": "^19.3.0",
    "react-dom": "^19.3.0",
    "vite": "^8.4.0",
    "@vitejs/plugin-react": "^6.4.0",
    "next": "^16.5.0",
    "vue": "^3.5.0",
    "@vitejs/plugin-vue": "^6.1.0",
    "tailwindcss": "^4.3.0",
    "@tailwindcss/vite": "^4.3.0",
    "@tailwindcss/postcss": "^4.3.0",
    "clsx": "^2.1.1",
    "tailwind-merge": "^3.7.0",
    "typescript": "^5.9.0",
    "@types/react": "^19.3.0",
    "@types/node": "^24.0.0",
}

FRAMEWORK_OF_TARGET = {"react-vite": "react", "nextjs": "react", "vue-vite": "vue"}
DIST_DIR = {"react-vite": "dist", "nextjs": "out", "vue-vite": "dist"}


class CodegenError(ValueError):
    pass


@dataclass
class SectionPlan:
    id: str
    dir: str  # folder name under sections/, e.g. "AuroraHero"
    import_name: str  # identifier used in the generated code
    entry: str  # entry file path relative to the section folder
    files: list[dict]
    dependencies: dict[str, str]
    styling: str
    props: dict


@dataclass
class Project:
    target: str
    files: dict[str, str] = field(default_factory=dict)
    # Binary files (uploaded images) by path, written next to `files`.
    binary: dict[str, bytes] = field(default_factory=dict)
    dependencies: dict[str, str] = field(default_factory=dict)
    dev_dependencies: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def pascal(slug: str) -> str:
    name = "".join(part.capitalize() for part in re.split(r"[^a-zA-Z0-9]", slug) if part)
    return name if name and not name[0].isdigit() else f"C{name}"


def plan_sections(manifest: dict, framework: str) -> list[SectionPlan]:
    """Decide where each section's code goes. One folder per component version."""
    missing = [
        f"{s['id']} ({s['component']['slug']}@{s['component']['version']})"
        for s in manifest["sections"]
        if framework not in s["implementations"]
    ]
    if missing:
        raise CodegenError(f"these sections have no {framework} implementation: " + ", ".join(missing))

    versions_by_slug: dict[str, set[str]] = {}
    for s in manifest["sections"]:
        versions_by_slug.setdefault(s["component"]["slug"], set()).add(s["component"]["version"])

    plans: list[SectionPlan] = []
    for s in manifest["sections"]:
        comp = s["component"]
        impl = s["implementations"][framework]
        base = pascal(comp["slug"])
        folder = base if len(versions_by_slug[comp["slug"]]) == 1 else f"{base}_v{comp['version'].replace('.', '_')}"
        files = [{"path": validate_relative_path(f["path"]), "content": f["content"]} for f in impl["files"]]
        plans.append(
            SectionPlan(
                id=s["id"],
                dir=folder,
                import_name=folder,
                entry=validate_relative_path(impl["entry"]),
                files=files,
                dependencies=impl.get("dependencies") or {},
                styling=impl.get("styling", "css"),
                props=s["props"],
            )
        )
    return plans


def unique_folders(plans: list[SectionPlan]) -> list[SectionPlan]:
    seen: set[str] = set()
    out = []
    for p in plans:
        if p.dir not in seen:
            seen.add(p.dir)
            out.append(p)
    return out


def merge_dependencies(plans: list[SectionPlan], base: dict[str, str], warnings: list[str]) -> dict[str, str]:
    deps = dict(base)
    for p in plans:
        for name, rng in p.dependencies.items():
            if name in base:
                continue  # the target's own framework version always wins
            if name in deps and deps[name] != rng:
                warnings.append(f"{name}: sections ask for {deps[name]} and {rng}; using {rng}")
            deps[name] = rng
    return dict(sorted(deps.items()))


def needs_tailwind(plans: list[SectionPlan]) -> bool:
    return any(p.styling == "tailwind" for p in plans)


def uses_alias_utils(plans: list[SectionPlan]) -> bool:
    return any("@/lib/utils" in f["content"] for p in plans for f in p.files)


def uses_typescript(plans: list[SectionPlan]) -> bool:
    return any(f["path"].endswith((".ts", ".tsx")) for p in plans for f in p.files)


UTILS_JS = """import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

/** Join class names and let later Tailwind classes win over earlier ones. */
export function cn(...inputs) {
  return twMerge(clsx(inputs));
}
"""


def tokens_css(tokens: dict) -> str:
    lines = ["/* Design tokens from your Devfolio template. Edit freely: every section reads these. */", ":root {"]
    for name, value in (tokens.get("colors") or {}).items():
        lines.append(f"  --df-color-{name}: {value};")
    for name, value in (tokens.get("fonts") or {}).items():
        lines.append(f"  --df-font-{name}: {value};")
    lines.append(f"  --df-radius: {tokens.get('radius') or '14px'};")
    motion = {"full": "1", "reduced": "0.4", "none": "0"}.get(tokens.get("motion") or "full", "1")
    lines.append(f"  --df-motion: {motion};")
    lines.append("}")
    return "\n".join(lines) + "\n"


BASE_CSS = """/* Base styles shared by all sections. */
*, *::before, *::after { box-sizing: border-box; }
html { scroll-behavior: smooth; -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  background: var(--df-color-bg);
  color: var(--df-color-text);
  font-family: var(--df-font-body);
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}
h1, h2, h3, h4 { font-family: var(--df-font-heading); line-height: 1.15; margin: 0 0 0.5em; }
img, svg, video { max-width: 100%; height: auto; display: block; }
a { color: inherit; }
:focus-visible { outline: 2px solid var(--df-color-accent); outline-offset: 3px; border-radius: 4px; }
.df-skip {
  position: absolute; left: 1rem; top: -3rem; z-index: 100;
  padding: 0.5rem 1rem; border-radius: var(--df-radius);
  background: var(--df-color-accent); color: #fff; text-decoration: none;
}
.df-skip:focus { top: 1rem; }
.df-section { scroll-margin-top: 4rem; }
/* Motion: the template's motion token and the visitor's OS setting both apply. */
html[data-motion="none"] *, html[data-motion="none"] *::before, html[data-motion="none"] *::after {
  animation: none !important; transition: none !important;
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 0.001ms !important; animation-iteration-count: 1 !important;
    transition-duration: 0.001ms !important; scroll-behavior: auto !important; }
}
"""


def content_json(plans: list[SectionPlan]) -> str:
    return json.dumps({"sections": [{"id": p.id, "props": p.props} for p in plans]}, indent=2, ensure_ascii=False) + "\n"


def public_manifest(manifest: dict) -> str:
    """devfolio.json: the manifest without code, so the repo records what built it."""
    slim = {k: v for k, v in manifest.items() if k != "sections"}
    slim["sections"] = [{"id": s["id"], "component": s["component"], "props": s["props"]} for s in manifest["sections"]]
    return json.dumps(slim, indent=2, ensure_ascii=False) + "\n"


def _e(value: str) -> str:
    return html.escape(str(value or ""), quote=True)


def head_tags(manifest: dict, *, asset_prefix: str = "") -> str:
    """SEO and social tags for index.html (Vite targets)."""
    seo = manifest["seo"]
    tokens = manifest["tokens"]
    tags = [
        '<meta charset="UTF-8" />',
        '<meta name="viewport" content="width=device-width, initial-scale=1.0" />',
        f"<title>{_e(seo['title'])}</title>",
        f'<meta name="description" content="{_e(seo["description"])}" />',
        f'<meta name="theme-color" content="{_e(tokens["colors"].get("bg", "#000000"))}" />',
        '<meta name="generator" content="Devfolio" />',
        f'<link rel="icon" type="image/svg+xml" href="{asset_prefix}favicon.svg" />',
        '<meta property="og:type" content="profile" />',
        f'<meta property="og:title" content="{_e(seo["title"])}" />',
        f'<meta property="og:description" content="{_e(seo["description"])}" />',
        f'<meta name="twitter:card" content="{"summary_large_image" if seo.get("image") else "summary"}" />',
        f'<meta name="twitter:title" content="{_e(seo["title"])}" />',
        f'<meta name="twitter:description" content="{_e(seo["description"])}" />',
    ]
    if seo.get("site_url"):
        tags.append(f'<link rel="canonical" href="{_e(seo["site_url"])}/" />')
        tags.append(f'<meta property="og:url" content="{_e(seo["site_url"])}/" />')
    if seo.get("image"):
        tags.append(f'<meta property="og:image" content="{_e(seo["image"])}" />')
        tags.append(f'<meta name="twitter:image" content="{_e(seo["image"])}" />')
    if tokens.get("fonts_href"):
        tags.append('<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />')
        tags.append(f'<link rel="stylesheet" href="{_e(tokens["fonts_href"])}" />')
    tags.append(f'<script type="application/ld+json">{jsonld(manifest)}</script>')
    return "\n    ".join(tags)


def jsonld(manifest: dict) -> str:
    # Escape "<" so profile text can never close the script tag.
    return json.dumps(manifest["seo"]["jsonld"], ensure_ascii=False).replace("<", "\\u003c")


def noscript_fallback(manifest: dict) -> str:
    """Plain HTML of the essentials, inside the mount node, for crawlers that don't run JavaScript."""
    seo = manifest["seo"]
    return (
        f'<div class="df-fallback"><h1>{_e(seo["name"])}</h1>'
        f'<p>{_e(seo["description"])}</p></div>'
    )


def motion_attr(manifest: dict) -> str:
    return _e(manifest["tokens"].get("motion") or "full")


def favicon_svg(manifest: dict) -> str:
    initial = (manifest["seo"]["name"] or "D")[0].upper()
    accent = manifest["tokens"]["colors"].get("accent", "#7c5cff")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        f'<rect width="64" height="64" rx="14" fill="{_e(accent)}"/>'
        f'<text x="32" y="43" font-family="system-ui, sans-serif" font-size="34" font-weight="700" '
        f'text-anchor="middle" fill="#fff">{_e(initial)}</text></svg>\n'
    )


def robots_txt(manifest: dict) -> str:
    out = "User-agent: *\nAllow: /\n"
    if manifest["seo"].get("site_url"):
        out += f"\nSitemap: {manifest['seo']['site_url']}/sitemap.xml\n"
    return out


def sitemap_xml(manifest: dict) -> str | None:
    url = manifest["seo"].get("site_url")
    if not url:
        return None
    lastmod = manifest.get("generated_at", "")[:10]
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <url><loc>{_e(url)}/</loc><lastmod>{lastmod}</lastmod></url>\n"
        "</urlset>\n"
    )


def pages_workflow(target: str, branch: str = "main") -> str:
    dist = DIST_DIR[target]
    return f"""# Builds this portfolio and publishes it to GitHub Pages on every push.
# Generated by Devfolio. One-time setup: Settings > Pages > Source: GitHub Actions.
name: Deploy to GitHub Pages

on:
  push:
    branches: [{branch}]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: true

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - name: Work out the base path
        # A <user>.github.io repository is served from "/", any other from "/<repo>".
        run: |
          REPO="${{{{ github.event.repository.name }}}}"
          if [[ "$REPO" == *.github.io ]]; then echo "BASE_PATH=" >> "$GITHUB_ENV"; else echo "BASE_PATH=/$REPO" >> "$GITHUB_ENV"; fi
      - run: npm install --no-audit --no-fund
      - run: npm run build
      - uses: actions/configure-pages@v5
      - uses: actions/upload-pages-artifact@v4
        with:
          path: {dist}

  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{{{ steps.deployment.outputs.page_url }}}}
    steps:
      - id: deployment
        uses: actions/deploy-pages@v4
"""


GITIGNORE = "node_modules/\ndist/\nout/\n.next/\n.env\n.env.*\n.DS_Store\n"


def credits_md(manifest: dict) -> str:
    lines = [
        "# Credits",
        "",
        "This site is built from community components shared on Devfolio. Thank you to their authors.",
        "",
        "| Section | Component | Version | Author | License |",
        "| --- | --- | --- | --- | --- |",
    ]
    for s in manifest["sections"]:
        c = s["component"]
        lines.append(f"| {s['id']} | {c['name']} (`{c['slug']}`) | {c['version']} | @{c['author']} | {c['license']} |")
    return "\n".join(lines) + "\n"


def readme_md(manifest: dict, target: str) -> str:
    seo = manifest["seo"]
    run = {"react-vite": "npm run dev", "nextjs": "npm run dev", "vue-vite": "npm run dev"}[target]
    framework = {"react-vite": "React + Vite", "nextjs": "Next.js (static export)", "vue-vite": "Vue + Vite"}[target]
    release = manifest.get("release", {}).get("number")
    return f"""# {seo['name']}

Personal site built with [Devfolio](https://github.com/AkashProfessionalCoder/dev_folio), a free, open source portfolio builder.
This is a normal {framework} project: you own every line and can edit it by hand.

{f"Release v{release}." if release else "Preview build."} Template: `{manifest['template']['slug']}@{manifest['template']['version']}`.

## Run it locally

```bash
npm install
{run}
```

## Deploy

- **GitHub Pages (set up already):** push to GitHub, then open Settings > Pages and choose "GitHub Actions" as the source.
  `.github/workflows/deploy.yml` builds and publishes on every push.
- **Vercel or Netlify:** import the repository; the build command is `npm run build` and the output folder is `{DIST_DIR[target]}`.

## What is in here

| Path | What it is |
| --- | --- |
| `content.json` | Your text and links, one entry per section. Edit it to change what the site says. |
| `{'sections/' if target == 'nextjs' else 'src/sections/'}` | One folder per component. Change the code freely. |
| `{'styles/' if target == 'nextjs' else 'src/styles/'}theme.css` | Design tokens (colors, fonts, radius, motion) as CSS variables. |
| `devfolio.json` | What Devfolio used to build this release, so it can be rebuilt or re-imported. |
| `CREDITS.md` | The components used and their authors and licenses. |

If you publish again from Devfolio, it replaces the generated files with the new release.
"""
