---
description: Add an API endpoint the Devfolio way (schema, service, router, test, client)
argument-hint: <what the endpoint should do>
---
Add an API endpoint: $ARGUMENTS

1. Read AGENTS.md (invariants) and docs/architecture.md.
2. Request/response models go in apps/api/devfolio_api/schemas.py, with validation there.
3. Logic goes in apps/api/devfolio_api/services/; keep the router in routers/ thin.
4. Avoid N+1 queries (selectinload or grouped counts). Scope private data to the signed-in user and return 404,
   not 403, for other users' private items.
5. Write tests in apps/api/tests/ covering success, auth, validation and the not-found case. Run `make test`.
6. If the web app uses it: add the call to apps/web/src/lib/api.ts and types to lib/types.ts; run `make check`.
7. If you changed models: `make migration m="..."` and review the generated migration.
8. Update docs/api.md if the endpoint is user-facing.
