# CLAUDE.md

Read [AGENTS.md](AGENTS.md) first: it is the shared context for every agent and contributor
(repository map, commands, invariants, conventions). Then the doc for the area you touch:

- API and data model: [docs/architecture.md](docs/architecture.md), [docs/api.md](docs/api.md)
- Components and templates: [docs/components.md](docs/components.md), [docs/templates.md](docs/templates.md)
- Visual design rules: [docs/design.md](docs/design.md)
- Publishing to GitHub: [docs/publishing.md](docs/publishing.md)
- Terms: [docs/glossary.md](docs/glossary.md)
- The old v1 app in `client/` and `server/`: [docs/v1.md](docs/v1.md)

Before you finish: `make test` for API changes, `make check` for web or package changes,
`make exports` for anything that touches codegen, components or templates.
