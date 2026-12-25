---
description: Run every check before opening or updating a pull request
---
Run the full Devfolio check and report results:

1. `make test` — API tests against PostgreSQL.
2. `make check` — package validation, TypeScript type-check and web build.
3. `make exports` — every template for every target, real `npm run build`.
   Then `make a11y` — axe-core on every built site; fix anything serious or critical.
4. Read the diff (`git diff main...`) against the invariants in AGENTS.md: permanent versions, manifest-only
   codegen, no secrets in responses or logs, no required AI, untrusted code only in exports and the preview iframe.
5. Report pass/fail per step with the first error of anything that failed. Fix only if asked.
