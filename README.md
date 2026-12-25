# Devfolio

**Build a portfolio you actually own.** Devfolio is a free, open source portfolio builder: fill in one profile,
pick a template made of community components, preview it live, and publish a real React, Next.js or Vue site
to your own GitHub repository, where it deploys to GitHub Pages for free.

- **No rent, no lock-in.** The output is a normal project you can edit by hand or host anywhere.
- **Every publish is a release.** Numbered, permanent, downloadable in any framework, and easy to roll back.
- **Community components.** Share, fork and version sections; weekly and monthly leaderboards rank them by
  how many real portfolios ship them.
- **No AI required.** Paste a component and Devfolio reads its settings from the code; shadcn registry items
  import as they are.

> This branch contains **Devfolio v2** (`apps/`, `packages/`). The original v1 app (DevFolio Forge, in
> `client/` and `server/`, live at https://dev-folio-sepia.vercel.app/) still works and is described in
> [docs/v1.md](docs/v1.md) and [docs/v1-readme.md](docs/v1-readme.md).

## How it works

```mermaid
flowchart LR
  P[Your profile<br/>JSON Resume] --> R[Resolver]
  T[Template<br/>components + tokens] --> R
  O[Your edits<br/>order, text, colors] --> R
  R --> M[Manifest]
  M --> G[Code generator]
  G --> Z[ZIP download]
  G --> V[Live preview]
  G --> H[Commit to your GitHub repo] --> A[Actions → GitHub Pages]
```

## Quick start

Requirements: Python 3.12+, Node 22+, PostgreSQL 16 (or Docker).

```bash
git clone https://github.com/AkashProfessionalCoder/dev_folio && cd dev_folio
make setup              # Python venv + npm install; creates apps/api/.env
make db                 # PostgreSQL in Docker (or set DATABASE_URL to your own)
make migrate seed       # tables, official components and templates, demo account
make api                # http://localhost:8000  (API docs at /api/docs)
make web                # http://localhost:5173  (sign in: demo@example.com / demo-password-123)
```

`make help` lists every command. `make test`, `make check`, `make exports` and `make a11y` are the checks CI runs.

## What runs where

Everything is free to use, and nothing you export depends on Devfolio. One part of the builder runs on someone
else's servers: the **live preview** uses [Sandpack](https://sandpack.codesandbox.io), CodeSandbox's open source
in-browser bundler, which by default loads from CodeSandbox's hosting. If that is blocked or offline, the preview
says so after a few seconds, and download and publish still work. To avoid the dependency, host the bundler
yourself ([how](docs/architecture.md#previews-and-the-sandpack-bundler)). Publishing uses GitHub, with your own
token, and GitHub Pages hosts the published site.

## Self-host with Docker

```bash
export JWT_SECRET=$(python3 -c "import secrets; print(secrets.token_urlsafe(48))")
export ENCRYPTION_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
docker compose --profile full up --build   # open http://localhost:8080
```

That runs PostgreSQL, the API (migrations and official packages load on start) and the builder behind nginx,
which serves the app and proxies `/api`, so the browser sees one origin. Put it behind HTTPS and set
`ENVIRONMENT=production` for secure cookies. `ENCRYPTION_KEY` is needed to save GitHub tokens; keep it, because
tokens saved with one key can't be read with another. Make an account, then
`docker compose exec api python -m devfolio_api.cli make-admin you@example.com` to review reports.

## What's inside

| Path | Contents |
| --- | --- |
| `apps/api` | FastAPI + SQLAlchemy + PostgreSQL. Catalog, portfolios, releases, code generation, GitHub publishing, leaderboards. |
| `apps/web` | React + TypeScript builder with a live, in-browser preview of the exact exported code. |
| `packages/` | Official components (React and Vue) and templates as files. |
| `docs/` | Architecture, component and template formats, design guide, publishing, API, glossary, roadmap. |

Official templates: **Aurora** (dark, animated), **Paper** (light, editorial), **Sunset** (warm, bold) and
**Terminal** (for developers), built from twelve components: Aurora Hero, Terminal Hero, Glass Nav, About Split,
Stats Counter, Project Grid, Bento Projects, Experience Timeline, Skills Marquee, Education List, Contact CTA and
Footer Minimal, each in React and Vue.

## Documentation

| Read this | To |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Get the shared context: repo map, commands, invariants, conventions (people and AI agents) |
| [docs/vision.md](docs/vision.md) | Understand the problem and the plan |
| [docs/architecture.md](docs/architecture.md) | See the data model, manifest, code generation and security model |
| [docs/components.md](docs/components.md) | Build or share a component |
| [docs/templates.md](docs/templates.md) | Make a template or style variation |
| [docs/design.md](docs/design.md) | Follow the visual and motion rules |
| [docs/publishing.md](docs/publishing.md) | Set up GitHub Pages publishing |
| [docs/api.md](docs/api.md) | Use the API |
| [docs/glossary.md](docs/glossary.md) | Learn the terms |
| [docs/ROADMAP.md](docs/ROADMAP.md) | See what's done and what's next |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contribute |

## License

MIT. Components shared on Devfolio are MIT licensed too, and every exported site lists them in `CREDITS.md`.
