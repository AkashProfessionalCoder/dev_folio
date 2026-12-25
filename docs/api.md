# API reference

The API serves interactive docs at **`/api/docs`** (Swagger UI) and the schema at `/api/openapi.json`; those are
always current. This page is the overview.

## Conventions

- JSON in and out. Validation errors are `422` with FastAPI's `{"detail": [{"loc", "msg"}]}`; other errors are
  `{"detail": "a sentence for people"}`.
- **Sessions:** `POST /api/auth/login` sets an httpOnly cookie (`df_session`). Scripts can use
  `POST /api/auth/token` and send `Authorization: Bearer <token>` instead.
- Lists take `limit` and `offset`; component listings return `{items, total}`.
- Versions are semver strings and never change once created (`409` if you reuse one).
- Public read endpoints set `Cache-Control`.

## Quick start with curl

```bash
API=http://localhost:8000
curl -s -c jar -H 'Content-Type: application/json' $API/api/auth/login \
  -d '{"email":"demo@example.com","password":"demo-password-123"}'
curl -s -b jar $API/api/portfolios                      # your portfolios
curl -s -b jar -X POST -H 'Content-Type: application/json' \
  $API/api/portfolios/<id>/releases -d '{"notes":"First release"}'
curl -s -b jar -o site.zip "$API/api/portfolios/<id>/releases/1/export?target=nextjs"
curl -s "$API/api/leaderboard/components?period=week"
```

## Endpoints

| Area | Method | Path | What it does |
| --- | --- | --- | --- |
| health | `GET` | `/api/health` | Liveness and database reachability. Reveals no configuration. |
| auth | `POST` | `/api/auth/register` | Register |
| auth | `POST` | `/api/auth/login` | Login |
| auth | `POST` | `/api/auth/logout` | Logout |
| auth | `GET` | `/api/auth/session` | The signed-in user or null, always 200: lets the web app check sign-in without a 401 in the console. |
| auth | `GET` | `/api/auth/me` | Me |
| auth | `POST` | `/api/auth/token` | Bearer token for scripts and the CLI. Same rules as /login. |
| profile | `GET` | `/api/profile` | Get Profile |
| profile | `PUT` | `/api/profile` | Put Profile |
| profile | `POST` | `/api/profile/import/github` | Fill empty profile fields and add projects from a public GitHub account. Returns the merged profile unsaved; nothing the user wrote is overwritten. |
| components | `GET` | `/api/components` | List Components |
| components | `POST` | `/api/components` | Create |
| components | `POST` | `/api/components/infer-props` | Read prop names from pasted source and suggest types and profile bindings. No AI involved. |
| components | `POST` | `/api/components/preview` | Runnable project for code that isn't saved yet. Signed-in only, to keep it from being an open code relay. |
| components | `POST` | `/api/components/import/shadcn` | Import Shadcn |
| components | `GET` | `/api/components/{slug}` | Get |
| components | `GET` | `/api/components/{slug}/versions/{version}` | Get Version |
| components | `GET` | `/api/components/{slug}/preview` | Preview |
| components | `POST` | `/api/components/{slug}/versions` | Add Version |
| components | `POST` | `/api/components/{slug}/fork` | Fork |
| components | `PUT` | `/api/components/{slug}/star` | Star |
| components | `DELETE` | `/api/components/{slug}/star` | Unstar |
| components | `PUT` | `/api/components/{slug}/status` | Maintainers mark reviewed components official, or hide flagged ones. |
| moderation | `POST` | `/api/components/{slug}/reports` | Report a component (`malicious`, `broken`, `copyright`, `spam`, `other`). One per person; reporting again updates it. Not your own. |
| moderation | `GET` | `/api/moderation/queue` | Maintainers: components with open reports, and the most-used community components as Official candidates. |
| moderation | `POST` | `/api/moderation/reports/{report_id}/resolve` | Maintainers: resolve or dismiss a report, optionally setting the component's status in the same step. |
| templates | `GET` | `/api/templates` | List Templates |
| templates | `POST` | `/api/templates` | Create |
| templates | `GET` | `/api/templates/{slug}` | Get |
| templates | `GET` | `/api/templates/{slug}/preview` | The template filled with a sample profile, for the gallery. |
| templates | `POST` | `/api/templates/{slug}/versions` | Add Version |
| templates | `POST` | `/api/templates/{slug}/fork` | Fork |
| portfolios | `GET` | `/api/portfolios` | List Mine |
| portfolios | `POST` | `/api/portfolios` | Create |
| portfolios | `GET` | `/api/portfolios/{portfolio_id}` | Get |
| portfolios | `PATCH` | `/api/portfolios/{portfolio_id}` | Patch |
| portfolios | `DELETE` | `/api/portfolios/{portfolio_id}` | Delete |
| portfolios | `GET` | `/api/portfolios/{portfolio_id}/preview` | The generated project for the current draft, used by the in-browser preview. |
| portfolios | `GET` | `/api/portfolios/{portfolio_id}/export` | Export Draft |
| portfolios | `GET` | `/api/portfolios/{portfolio_id}/releases` | List Releases |
| portfolios | `POST` | `/api/portfolios/{portfolio_id}/releases` | Freeze the current draft into release vN, count component uses, and deploy if a repo is connected. `409` when nothing changed since the latest release. |
| portfolios | `GET` | `/api/portfolios/{portfolio_id}/publish-status` | `{latest_release, changed}`: whether the draft would build a different site than the latest release. |
| portfolios | `GET` | `/api/portfolios/{portfolio_id}/releases/{number}/export` | Download any past release. Another target can be chosen: same content, other framework. |
| portfolios | `POST` | `/api/portfolios/{portfolio_id}/releases/{number}/rollback` | Publish an older release's exact content again as a new release (pushed if a repository is connected). The draft isn't touched. `409` if the latest release already has that content. |
| portfolios | `POST` | `/api/portfolios/{portfolio_id}/releases/{number}/deploy` | Push an older release again: this is how you roll back. |
| portfolios | `PUT` | `/api/portfolios/{portfolio_id}/deploy-target` | Set Deploy Target |
| portfolios | `DELETE` | `/api/portfolios/{portfolio_id}/deploy-target` | Remove Deploy Target |
| leaderboard | `GET` | `/api/leaderboard/components` | Components |
| assets | `POST` | `/api/assets` | Upload one image (multipart field `file`): PNG, JPEG, WebP, GIF or AVIF, up to 2 MB. Returns `ref` (`asset://<id>`) to put in the profile or an image prop. |
| assets | `GET` | `/api/assets` | My images, newest first. |
| assets | `GET` | `/api/assets/{asset_id}` | The image bytes. Public and cached forever, so previews can load it with a plain `<img>`. |
| assets | `DELETE` | `/api/assets/{asset_id}` | Delete one of my images. Releases that used it still export, without it and with a warning. |

Signed-in endpoints: everything under `/api/profile` and `/api/portfolios`, every write under
`/api/components` and `/api/templates`, and everything under `/api/assets` except reading one image. Portfolios are only visible to their owner (`404` for anyone else).
