# Contributing to Devfolio

Thanks for helping. Devfolio is free and open source (MIT), and it grows through components, templates and
fixes from people like you.

## Ways to help

- **Share a component** in the builder (no code review needed to share; maintainers review for the Official badge).
- **Add an official component or template** to `packages/` with a pull request.
- **Fix a bug or build a roadmap item** from [docs/ROADMAP.md](docs/ROADMAP.md).
- **Improve docs.** If something confused you, it will confuse the next person.

## Set up

You need Python 3.12+, Node 22+, and PostgreSQL 16 (or Docker).

```bash
make setup        # venv + npm install, creates apps/api/.env
make db           # PostgreSQL in Docker (skip if you have your own; set DATABASE_URL)
make migrate seed
make api          # terminal 1
make web          # terminal 2 → http://localhost:5173, demo@example.com / demo-password-123
```

## Before you open a pull request

1. Read [AGENTS.md](AGENTS.md): the invariants there are the rules reviewers check first.
2. Run `make test`, `make check`, and `make exports` plus `make a11y` if you touched codegen, components or templates.
3. Fill in the pull request template. Screenshots for anything visual.
4. Keep commits focused and use Conventional Commit messages (`feat(web): …`, `fix(api): …`).

Working with an AI coding agent? Point it at AGENTS.md; `.claude/commands/` has ready-made task recipes.

## Code of conduct

Be kind, assume good intent, and critique work rather than people. Maintainers may remove content or
contributors that make the project unwelcoming.
