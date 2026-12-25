---
description: Add an official component to packages/components and prove it builds
argument-hint: <slug> <one-line description>
---
Add an official Devfolio component: $ARGUMENTS

1. Read AGENTS.md, docs/components.md (authoring rules) and docs/design.md.
2. Study one existing package for structure, e.g. packages/components/project-grid/.
3. Create packages/components/<slug>/ with component.json, react/<Name>.jsx, vue/<Name>.vue and
   shared/<Name>.css. Use a unique class prefix, theme tokens only, `--df-motion`, reduced-motion support,
   reveal styles only under `@media (scripting: enabled)`, and accessible markup. Bind props to JSON Resume paths.
4. Run `make check` (package validation + web build), then `make seed` and open /components/<slug>.
5. Run `make exports` and `make a11y`; if you added it to a template, every target must build and pass.
6. Summarize what you built and anything you couldn't verify.
