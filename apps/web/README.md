# Devfolio builder

React 19 + TypeScript + Vite. TanStack Query for server state, React Router for pages, Sandpack for live
previews.

```bash
npm install
npm run dev        # http://localhost:5173, proxies /api to http://localhost:8000
npm run build      # type-check and production build to dist/
```

| Path | Purpose |
| --- | --- |
| `src/lib/api.ts`, `src/lib/types.ts` | The only place that talks to the API; types mirror `schemas.py` |
| `src/lib/hooks.ts` | `useMe`, `usePageMeta`, `useDebounced`, `useToast`, `slugify` |
| `src/components/Preview.tsx` | Maps generated project files onto Sandpack and runs them in a cross-origin iframe |
| `src/components/PropsForm.tsx` | Forms generated from a props schema; list editor |
| `src/pages/editor/` | Portfolio editor: profile, sections, design and publish panels with autosave |
| `src/pages/ComponentEditor.tsx` | Share a component: paste code, read props, preview, publish; shadcn import |
| `src/styles/app.css` | The whole design system, tokens first |

| Variable | Meaning |
| --- | --- |
| `VITE_API_URL` | API origin when it isn't served on the same origin under `/api` |
| `VITE_SANDPACK_BUNDLER_URL` | A self-hosted Sandpack bundler, instead of CodeSandbox's hosted one |
| `DEVFOLIO_API` | Dev server proxy target (default `http://localhost:8000`) |
