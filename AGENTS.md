# AGENTS.md

Shared context for anyone working on Devfolio, people and coding agents alike.
Read this first; it links to the deeper docs. Keep it short and true: when you
change how something works, update the line here in the same pull request.

## What Devfolio is

A free, open source portfolio builder. People fill in one profile, pick a
template made of community components, preview it live, and publish. Every
publish is a numbered release that becomes a real React, Next.js or Vue project
committed to the user's own GitHub repository, where a generated workflow deploys
it to GitHub Pages. Devfolio is a code generator, not a host.

Product context and research: [docs/vision.md](docs/vision.md). Words used
everywhere: [docs/glossary.md](docs/glossary.md).

## Repository map

| Path | What lives there |
| --- | --- |
| `apps/api/` | **v2 API.** Python 3.12+, FastAPI, SQLAlchemy 2, PostgreSQL, Alembic. |
| `apps/api/devfolio_api/services/codegen/` | Manifest to project files, one module per target. The heart of the product. |
| `apps/web/` | **v2 builder.** React 19, TypeScript, Vite, TanStack Query, Sandpack previews. |
| `packages/components/<slug>/` | Official components: `component.json` + `react/`, `vue/`, `shared/` files. |
| `packages/templates/<slug>.json` | Official templates: sections + design tokens. |
| `packages/sample-profile.json` | Sample JSON Resume used by tests, previews and the export build check. |
| `docs/` | Architecture, formats, design guide, API, deploy, glossary. |
| `client/`, `server/`, `api/` | **v1** (React + Express + MongoDB). Kept running until v2 replaces it; see [docs/v1.md](docs/v1.md). |

## Commands

Everything runs through the Makefile from the repository root. `make help` lists them.

```bash
make setup          # Python venv + API deps, web deps
make db             # start PostgreSQL in Docker (or use your own and set DATABASE_URL)
make migrate seed   # create tables, load official components/templates and a demo account
make api            # API on http://localhost:8000 (docs at /api/docs)
make web            # builder on http://localhost:5173 (proxies /api to :8000)
make test           # API tests (needs PostgreSQL; uses the devfolio_test database)
make check          # validate packages/, type-check and build the web app
make exports        # generate every template for every target and run `npm run build` on each
make a11y           # exports, then axe-core (WCAG 2.1 AA) on every built site at phone and desktop widths
```

Demo sign-in after `make seed`: `demo@example.com` / `demo-password-123`.

## Invariants: don't break these

1. **Versions are permanent.** A `ComponentVersion` or `TemplateVersion` is never edited or deleted once saved.
   Changes ship as a higher semver. Releases pin exact versions and copy the code into their manifest.
2. **The manifest is the only input to codegen.** `services/resolver.py` builds it; `services/codegen/*` reads
   nothing else (no database, no network). Preview, ZIP export and GitHub publish all use the same path, so
   what users preview is exactly what ships.
3. **Exports must build and be accessible.** Any change to codegen, components or templates must pass
   `make exports` and `make a11y` (no serious or critical axe-core violations). CI runs both.
4. **No paid AI in any required path.** Prop inference, imports and previews work without AI. Optional AI
   features must be off by default and use the user's own key.
5. **Never return or log secrets.** GitHub tokens are Fernet-encrypted at rest and never leave the API. Errors
   sent to clients are generic; details go to server logs. There is no debug endpoint.
6. **Untrusted component code never runs in the builder's origin.** Previews run in Sandpack's cross-origin
   iframe. Every saved version is statically scanned (`services/scanning.py`) and warnings are shown.
7. **Profile is JSON Resume.** Components bind props to profile paths (`basics.name`, `projects`), never to
   template-specific keys, so switching templates never loses data.
8. **Uploaded images are `asset://<id>` references.** They are stored as references everywhere (profile,
   props, release manifests). Only `services/assets.py` turns them into URLs (previews) or files under
   `public/media/` (exports and deploys). Never store an API URL for an uploaded image.

## Conventions

- **Python:** type hints, Pydantic models in `schemas.py` for every request and response, thin routers that call
  `services/`. Database access in routers uses the `DB` dependency; avoid N+1 queries (use `selectinload` or
  grouped counts, see `services/catalog.py:component_counts`). Format/lint with `ruff` (config in `pyproject.toml`).
- **Tests:** pytest against a real PostgreSQL. Each test gets empty tables plus the seeded official packages.
  Add a test for every endpoint behavior and every bug fix. Pure helpers get unit tests in `test_units.py`.
- **TypeScript:** strict mode; API types mirror `schemas.py` in `apps/web/src/lib/types.ts`; all calls go
  through `apps/web/src/lib/api.ts`. Server state lives in TanStack Query, not component state.
- **CSS:** builder styles are one file, `apps/web/src/styles/app.css`, BEM-ish class names. Generated sites use
  design tokens as CSS variables (`--df-color-accent`), never hard-coded colors. See [docs/design.md](docs/design.md).
- **Components:** plain CSS (or Tailwind if declared), class prefix unique to the component (`.dfah__…`),
  respect `--df-motion` and `prefers-reduced-motion`, accessible markup. See [docs/components.md](docs/components.md).
- **Copy:** plain, friendly sentences. Errors say what happened and what to do.
- **Commits:** Conventional Commits (`feat(api):`, `fix(web):`, `docs:`). One concern per commit.

## How to…

| Task | Where to start |
| --- | --- |
| Add an official component | [docs/components.md](docs/components.md#add-an-official-component), then `make check exports` |
| Add a template | [docs/templates.md](docs/templates.md) |
| Add an API endpoint | Model in `schemas.py`, logic in `services/`, route in `routers/`, test in `tests/`, client in `web/src/lib/api.ts` |
| Change the database | Edit `models.py`, then `make migration m="what changed"` and review the generated file |
| Add an export target | New module in `services/codegen/`, register in `codegen/__init__.py:TARGETS`, add to `Target` in `schemas.py` and `TARGETS` in `web/src/pages/Dashboard.tsx`, extend `scripts/build_exports.py` checks |
| Understand publishing | [docs/publishing.md](docs/publishing.md) |

Agent shortcuts for common jobs live in `.claude/commands/` (usable by any agent as plain instructions).

## Architecture in one picture

```mermaid
flowchart LR
  subgraph Browser
    W[Builder web app] -->|JSON over /api| A
    W --> S[Sandpack preview iframe]
  end
  A[FastAPI] --> DB[(PostgreSQL)]
  A --> R[resolver: profile + template + overrides → manifest]
  R --> C[codegen: manifest → React / Next.js / Vue project]
  C -->|files| W
  C -->|ZIP| U[User download]
  C -->|Git Data API commit| G[User's GitHub repo]
  G -->|Actions workflow| P[GitHub Pages site]
```

Details: [docs/architecture.md](docs/architecture.md).
