# Roadmap

v1 (DevFolio Forge, `client/` + `server/`) proved the idea: schema-driven forms, live preview, ZIP export.
v2 (`apps/` + `packages/`) is the rebuild described in [vision.md](vision.md).

## Done in the v2 foundation

- [x] FastAPI + PostgreSQL API with Alembic migrations, tests against a real database
- [x] One JSON Resume profile; components bind props to it
- [x] Components with permanent versions, forks, stars, static scan warnings, React and Vue implementations
- [x] Templates as sections + design tokens; four official templates, twelve official animated components
- [x] Code generation for React + Vite, Next.js (static export) and Vue + Vite, with SEO tags, JSON-LD,
      sitemap, robots, credits and a GitHub Pages workflow; exports build in CI
- [x] Numbered releases, re-export of any release to any framework, roll back by redeploying
- [x] Publish to the user's GitHub repository through the Git Data API, Pages enabled automatically
- [x] Weekly, monthly and all-time leaderboards ranked by real use
- [x] Builder: landing, templates, components, leaderboard, portfolio editor with live preview, component editor
      with prop inference and shadcn import, template composer (pick, order and configure components, set tokens)
- [x] Reports and a maintainer review queue: enough reports hide a component from listings until reviewed; most-used community components are queued for the Official badge
- [x] GitHub import: public profile and best original repositories merged into the profile, no token needed
- [x] Image uploads stored in Postgres and bundled into exports under `public/media/`
- [x] v1 security fixes (debug endpoint removed, URI no longer logged, CORS limited)

## Next

| Priority | Item | Why |
| --- | --- | --- |
| 1 | Deploy v2 (API + Postgres + builder) and move v1 users' data | Ship it; v1 stays up until then |
| 2 | GitHub App sign-in instead of pasted tokens | Fewer steps and narrower, revocable access |
| 3 | Resume PDF import into the profile | Faster first preview |
| 4 | Background worker for publishing; shared rate limiter | Scale beyond one API process |
| 5 | Self-hosted Sandpack bundler option documented and tested | Previews without a third-party bundler |
| 6 | More targets (Astro, Svelte) and multi-page sites (blog, case studies) | Wider audience |
| 7 | Optional AI helpers with the user's own key (writing help, component scaffolds) | Useful, never required |
