---
description: Create a template (sections + design tokens) from existing components
argument-hint: <slug> <mood or audience>
---
Create a Devfolio template: $ARGUMENTS

1. Read docs/templates.md and docs/design.md (token guidance, contrast rules).
2. Pick sections from packages/components (check each component.json for its props and version).
3. Write packages/templates/<slug>.json: unique slug, a description that says who it suits, sections with stable
   ids that the navigation links to, and a full token set (7 colors, heading/body/mono fonts, radius, motion,
   one fonts_href).
4. Check contrast: text and muted on bg at least 4.5:1; white on accent at least 4.5:1.
5. `make check`, `make exports` and `make a11y`. Report any target that fails to build or any accessibility failure.
