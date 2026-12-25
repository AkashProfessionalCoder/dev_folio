# Glossary

Use these words the same way in code, docs and the interface.

| Term | Meaning |
| --- | --- |
| **Profile** | One JSON Resume document per user: name, work, projects, skills. Every portfolio reads from it. |
| **Component** | A reusable part of a site (section, block or effect) with a props schema and one implementation per framework. |
| **Component version** | A permanent snapshot of a component's code and props schema, named with semver. Never edited. |
| **Implementation** | The files of a component for one framework (`react` or `vue`), with an entry file and npm dependencies. |
| **Props schema** | The list of a component's settings: name, type, label, default and optional profile binding. |
| **Binding** | A dotted path into the profile (`basics.name`) that fills a prop automatically. |
| **Template** | An ordered list of component versions plus design tokens. The equivalent of a WordPress theme. |
| **Section** | One entry in a template: an id (the page anchor), a component version, template props and bindings. |
| **Design tokens** | Colors, fonts, radius and motion level, written into the site as CSS variables `--df-*`. |
| **Style variation** | A template that reuses another's sections with different tokens. |
| **Portfolio** | A user's site: a template version plus the user's overrides and an export target. |
| **Overrides** | Per-portfolio changes: section order, hidden sections, prop values, tokens, SEO text, added sections and swaps. |
| **Added section** | A section a portfolio adds on top of its template, drawn by any public component or one of the owner's own. Goes before the footer. |
| **Swap** | A template section drawn by another component: same id, place and visibility, new component. |
| **Rollback** | Publishing an older release's content again as a new release, so history only grows. |
| **Target** | The framework of the generated project: `react-vite`, `nextjs` or `vue-vite`. |
| **Report** | Someone's note that a component is harmful, broken, copied or spam. Enough open reports hide it from listings (status `flagged`) until a maintainer decides. |
| **Maintainer** | A user with the `admin` role: reviews reports and marks components Official. Made with `cli make-admin`. |
| **Asset** | An uploaded image, referenced as `asset://<id>`. Previews load it from the API; exports copy it to `public/media/`. |
| **Manifest** | The self-contained JSON that describes exactly what to generate: resolved props, pinned code, tokens, SEO. |
| **Codegen** | The code generator: manifest in, project files out. Pure, no database or network. |
| **Release** | A numbered, permanent manifest created by Publish (`v1`, `v2`, …). |
| **Deploy target** | The GitHub repository (owner, name, branch, encrypted token) releases are pushed to. |
| **Use** | One component shipped in one published release by someone other than its author. Counts toward leaderboards. |
| **Leaderboard score** | 3 × uses + 2 × forks + 1 × star within the period (week, month or all time). |
| **Official** | A component or template reviewed by maintainers against [design.md](design.md). |
| **Scan warning** | A flag from the static check on component code: network calls, eval, storage, raw HTML, external URLs. |
| **Preview** | The generated project run in the browser by Sandpack, in a cross-origin iframe. |
| **Packages** | The `packages/` folder: official components and templates as files, loaded by `make seed`. |
