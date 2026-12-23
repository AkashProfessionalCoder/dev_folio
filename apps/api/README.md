# Devfolio API

FastAPI + PostgreSQL. Accounts, profiles, the component and template catalog, portfolios, releases,
code generation, GitHub publishing and leaderboards.

```bash
make setup migrate seed   # from the repository root
make api                  # http://localhost:8000, interactive docs at /api/docs
make test                 # pytest against the devfolio_test database
```

## Layout

| Path | Purpose |
| --- | --- |
| `devfolio_api/main.py` | App factory: CORS, gzip, security headers, generic 500 handler, routers |
| `devfolio_api/config.py` | Settings from environment (see `.env.example`) |
| `devfolio_api/models.py` | SQLAlchemy models; data model docs in `docs/architecture.md` |
| `devfolio_api/schemas.py` | Every request/response model and all input validation |
| `devfolio_api/routers/` | HTTP routes, kept thin |
| `devfolio_api/services/resolver.py` | Profile + template + overrides → manifest |
| `devfolio_api/services/codegen/` | Manifest → project files (`react_vite`, `nextjs`, `vue_vite`, shared `common`) |
| `devfolio_api/services/github_publish.py` | Commit a project to a repo with the Git Data API |
| `devfolio_api/services/leaderboard.py` | Weekly/monthly/all-time scores |
| `devfolio_api/services/props_infer.py` | Read props from React/Vue source (no AI) |
| `devfolio_api/services/shadcn_import.py` | shadcn registry item → component |
| `devfolio_api/services/scanning.py` | Static warnings on component code |
| `devfolio_api/cli.py` | `seed`, `make-admin`, `check-packages` |
| `migrations/` | Alembic migrations |
| `scripts/build_exports.py` | Generate and `npm run build` every template × target |

## Environment

| Variable | Required | Meaning |
| --- | --- | --- |
| `DATABASE_URL` | yes | `postgresql+psycopg://user:pass@host:5432/devfolio` |
| `JWT_SECRET` | in production | Long random string that signs session tokens |
| `CORS_ORIGINS` | yes | Comma-separated builder origins; `*` is refused |
| `ENCRYPTION_KEY` | to deploy to GitHub | Fernet key that encrypts users' tokens |
| `ENVIRONMENT` | no | `production` makes cookies `Secure` and requires `JWT_SECRET` |
| `DEVFOLIO_PACKAGES` | no | Path to `packages/` for the seed (defaults to the repo's) |
