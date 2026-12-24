# Architecture

Devfolio v2 has two apps and one shared folder of content:

- **API** (`apps/api`): FastAPI on PostgreSQL. Owns accounts, profiles, the component and template catalog,
  portfolios, releases, publishing and leaderboards. Generates code.
- **Builder** (`apps/web`): React single-page app. Forms, live preview, component editor.
- **Packages** (`packages/`): official components and templates as plain files, seeded into the database.

## Request flow

```mermaid
sequenceDiagram
  participant U as User
  participant W as Builder
  participant A as API
  participant D as PostgreSQL
  participant G as GitHub
  U->>W: edits profile / sections / tokens
  W->>A: PUT /api/profile, PATCH /api/portfolios/{id} (debounced autosave)
  A->>D: save
  W->>A: GET /api/portfolios/{id}/preview
  A->>A: resolver → manifest → codegen → files
  A-->>W: {files, dependencies}
  W->>W: Sandpack runs the files in a cross-origin iframe
  U->>W: Publish
  W->>A: POST /api/portfolios/{id}/releases
  A->>D: lock portfolio row, insert Release vN + ComponentUse rows
  A->>G: blobs → tree → commit → move branch ref, enable Pages
  G->>G: Actions workflow: npm install, build, deploy-pages
```

## Data model

```mermaid
erDiagram
  USER ||--o| PROFILE : has
  USER ||--o{ COMPONENT : authors
  USER ||--o{ TEMPLATE : authors
  USER ||--o{ PORTFOLIO : owns
  COMPONENT ||--o{ COMPONENT_VERSION : "permanent versions"
  COMPONENT ||--o{ COMPONENT : "forked_from"
  TEMPLATE ||--o{ TEMPLATE_VERSION : "permanent versions"
  TEMPLATE_VERSION }o--o{ COMPONENT_VERSION : "sections pin slug@version"
  PORTFOLIO }o--|| TEMPLATE_VERSION : uses
  PORTFOLIO ||--o{ RELEASE : "numbered v1, v2…"
  PORTFOLIO ||--o| DEPLOY_TARGET : "GitHub repo + encrypted token"
  RELEASE ||--o{ COMPONENT_USE : counts
  USER ||--o{ COMPONENT_STAR : stars
```

| Table | Notes |
| --- | --- |
| `users` | Argon2id password hashes. `role` is `user` or `admin` (maintainers). |
| `profiles` | One JSON Resume document per user (JSONB). Template independent. |
| `components` | Catalog entry. `latest_version` and `frameworks` are denormalized for fast listings. |
| `component_versions` | Immutable: props schema, implementations (files per framework), preview props, scan warnings. |
| `templates` / `template_versions` | Ordered sections (`component`, `version`, `props`, `bindings`) plus design tokens. |
| `portfolios` | Points at a template version; `overrides` holds order, hidden sections, prop overrides, tokens, SEO meta, added sections (`added`) and component swaps (`swaps`). |
| `releases` | Immutable manifest per publish, numbered per portfolio, with deploy status. |
| `component_uses` | One row per component per release; feeds leaderboards. |
| `component_stars` | Composite key (user, component). |
| `deploy_targets` | Repo owner/name/branch and a Fernet-encrypted token. |
| `component_reports` | One per person per component (unique), with status and resolution; indexed by status and date for the queue. |
| `assets` | Uploaded images (bytes, type, sha256), unique per owner and hash, indexed by owner and date. Referenced as `asset://<id>`. |

### Indexes and query plan

- Listing components filters on `(visibility, status, created_at)` → composite index `ix_components_listing`.
- Tag filter uses JSONB containment (`tags @> '["hero"]'`) → GIN index `ix_components_tags`.
- Name search uses `ILIKE` → trigram GIN index `ix_components_name_trgm` (extension `pg_trgm`).
- Star and use counts come from grouped subqueries joined once per listing page, never per row.
- Leaderboards: three grouped queries on `(component_id, created_at)` indexes, then one query for names.
  Responses carry `Cache-Control: public, max-age=120`.
- Pinned component previews are immutable and cached for a year; a template gallery preview for five minutes.
- Publishing locks the portfolio row (`SELECT … FOR UPDATE`) so two publishes can't take the same number.

## The manifest

`services/resolver.py:build_manifest` turns (profile, template version, overrides) into a self-contained
document. It is stored on every release and is the only input to the code generator.

```json
{
  "schema": "devfolio/manifest@1",
  "target": "nextjs",
  "portfolio": {"name": "Me", "slug": "me", "owner": "ada"},
  "template": {"slug": "aurora", "version": "1.0.0"},
  "release": {"number": 3},
  "tokens": {"colors": {"bg": "#07080c", "accent": "#7c5cff"}, "fonts": {}, "radius": "14px", "motion": "full"},
  "seo": {"title": "Ada Lovelace | Engineer", "description": "…", "site_url": "https://ada.github.io", "jsonld": {}},
  "sections": [
    {"id": "hero", "component": {"slug": "aurora-hero", "version": "1.0.0", "author": "devfolio", "license": "MIT"},
     "props": {"name": "Ada Lovelace"}, "implementations": {"react": {"entry": "AuroraHero.jsx", "files": []}}}
  ]
}
```

Prop resolution, per prop: portfolio override → template section prop → bound profile value → default.

Sections, in order: the template's sections with the portfolio's swaps applied (a swapped section keeps its id
and place but drops the template's props, which belonged to the old component), then added sections before the
footer. The saved order puts them in place; a section it doesn't mention goes right after its template
neighbour, and the footer stays last. Any string that would run as script (`javascript:`, `data:` and the like)
is blanked in props and SEO before generation, whatever its source.

## Code generation

`services/codegen/` has one module per target. Shared pieces (section layout, dependency merging, tokens as
CSS, SEO tags, sitemap, workflow, README, credits) are in `common.py`.

| Target | Output | SEO | Build output |
| --- | --- | --- | --- |
| `react-vite` | Vite + React SPA | Full meta, JSON-LD, sitemap; a no-JS fallback inside the mount node | `dist/` |
| `nextjs` | Next.js App Router, `output: "export"` | Every section pre-rendered to HTML at build time. Best choice for search. | `out/` |
| `vue-vite` | Vite + Vue 3 SPA | Same as React + Vite | `dist/` |

Every project gets `content.json` (the resolved props, so users can edit text by hand), `theme.css` (tokens),
`base.css` (reset, skip link, motion rules), one folder per component, `.github/workflows/deploy.yml`,
`README.md`, `CREDITS.md` (component authors and licenses) and `devfolio.json` (the manifest without code).

ZIP exports are deterministic: same release, same bytes.

## Previews and the Sandpack bundler

The builder previews the real generated project with Sandpack (`@codesandbox/sandpack-react`). The API returns
the files; Sandpack bundles and runs them in an iframe on another origin, so pasted component code can never
read the builder's cookies or DOM. If the bundler doesn't load within 25 seconds, the preview says so instead
of staying blank (`Watchdog` in `apps/web/src/components/Preview.tsx`), and ZIP export still works.

By default the bundler is CodeSandbox's hosted one (a `<version>-sandpack.codesandbox.io` subdomain), so the
browser must be able to reach it; some company networks block it. To host it yourself, following
[Sandpack's guide](https://sandpack.codesandbox.io/docs/guides/hosting-the-bundler):

1. Clone `codesandbox-client`, run `yarn install`, `yarn build:deps`, then `yarn build:sandpack`.
2. Serve the resulting `www` folder from its own origin (for example `https://sandbox.example.com`), never from
   the builder's origin, so previewed code stays isolated.
3. Build the builder with that address: `VITE_SANDPACK_BUNDLER_URL=https://sandbox.example.com npm run build`,
   or `docker build --build-arg VITE_SANDPACK_BUNDLER_URL=... -f apps/web/Dockerfile .`.

## Security model

| Risk | Control |
| --- | --- |
| Malicious component code | Runs only in exported sites and in Sandpack's cross-origin preview iframe; static scan warnings on every version; maintainers mark reviewed components Official; versions immutable so a reviewed version stays reviewed |
| Path traversal in component files | `schemas.validate_relative_path` on save and again in codegen; allow-listed extensions |
| CSS injection through tokens | Token values reject `; { } < >`; radius and font URLs have strict patterns |
| Stolen GitHub tokens | Fernet encryption at rest (`ENCRYPTION_KEY`), never returned or logged; fine-grained, single-repo tokens recommended |
| Session theft | httpOnly, SameSite=Lax cookie; `Secure` in production; no tokens in localStorage |
| Credential stuffing | In-process rate limit on `/api/auth/*` (put a shared limiter in front when running several workers) |
| CORS abuse | Explicit origin list; `*` is refused at startup because sessions use cookies |
| Leaking internals | Generic 500 responses; details only in server logs; no debug or env endpoints |

## Scaling notes

The API is stateless apart from the rate limiter, so it scales horizontally behind a load balancer. Codegen
is CPU-light (string templating). Publishing makes a handful of GitHub API calls synchronously; at higher
volume move `_deploy` to a background worker (the release row already records status). Hosting cost stays
small because user sites live on GitHub Pages.
