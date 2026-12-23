# Components

A component is one reusable part of a portfolio: a section (hero, project grid, timeline), a block (navigation,
footer) or an effect. It has a props schema, one implementation per framework, sample props for its preview,
and permanent versions.

## The format

```jsonc
{
  "slug": "aurora-hero",                 // lowercase, dashes; unique across Devfolio
  "name": "Aurora Hero",
  "description": "Full-screen intro with a living aurora gradient.",
  "kind": "section",                     // section | block | effect
  "tags": ["hero", "animated"],
  "license": "MIT",
  "version": "1.0.0",                    // semver; a new version must be higher
  "props": [
    { "name": "name", "type": "string", "label": "Name", "bind": "basics.name", "default": "Your Name" },
    { "name": "links", "type": "list", "bind": "basics.profiles",
      "fields": [ { "name": "network", "type": "string" }, { "name": "url", "type": "url" } ] }
  ],
  "preview_props": { "name": "Ada Lovelace" },
  "implementations": {
    "react": { "entry": "AuroraHero.jsx", "files": { "AuroraHero.jsx": "react/AuroraHero.jsx", "AuroraHero.css": "shared/AuroraHero.css" } },
    "vue":   { "entry": "AuroraHero.vue", "files": { "AuroraHero.vue": "vue/AuroraHero.vue", "AuroraHero.css": "shared/AuroraHero.css" } }
  }
}
```

In `packages/components/<slug>/component.json`, `files` maps the name a file gets in the exported project to
its path inside the package folder, so React and Vue can share one CSS file. Through the API, `files` is a list
of `{path, content}`.

An implementation may also declare `"dependencies": {"motion": "^12.0.0"}` (merged into the exported
`package.json`) and `"styling": "tailwind"` (adds Tailwind v4 to the export).

### Prop types

| Type | Editor control | Notes |
| --- | --- | --- |
| `string` | text input | |
| `text` | textarea | Long text; render with `white-space: pre-line` if line breaks matter |
| `number`, `boolean` | number input, checkbox | |
| `image`, `url` | URL input | Use `loading="lazy"` and real `alt` text |
| `color` | color picker | Prefer theme tokens; use this only for per-section accents |
| `stringList` | comma-separated input | |
| `list` | repeatable item editor built from `fields` | |
| `object` | JSON editor | |

### Binding to the profile

`bind` is a dotted path into the user's [JSON Resume](https://jsonresume.org/schema) profile. Bound props
fill themselves; users override them per section only when they want to. Common paths:

| Path | Contains |
| --- | --- |
| `basics.name`, `basics.label`, `basics.summary`, `basics.email`, `basics.image` | Identity |
| `basics.location.city`, `basics.profiles` (`network`, `url`) | Location and links |
| `work` (`name`, `position`, `startDate`, `endDate`, `summary`, `highlights`) | Experience |
| `projects` (`name`, `description`, `url`, `image`, `keywords`) | Projects |
| `skills` (`name`, `keywords`), `education`, `awards`, `publications`, `references` | The rest of JSON Resume |

## Authoring rules

These keep the catalog consistent and every portfolio fast and accessible.

1. **Self-contained.** All code the component needs is in its files. No imports from other components.
2. **Prefixed class names.** Pick a short unique prefix (`.dfah`, `.dfpg`) and use BEM-ish names under it.
3. **Theme tokens only.** Colors, fonts and radius come from CSS variables: `--df-color-bg`, `--df-color-surface`,
   `--df-color-text`, `--df-color-muted`, `--df-color-accent`, `--df-color-accent-2`, `--df-color-border`,
   `--df-font-heading`, `--df-font-body`, `--df-font-mono`, `--df-radius`. Use `color-mix()` for tints.
4. **Motion is optional.** Scale durations by `--df-motion` (1, 0.4 or 0) and keep the page usable with
   `prefers-reduced-motion`. Hide content for reveal animations only under `@media (scripting: enabled)` so
   it stays visible without JavaScript.
5. **Accessible.** One `h1` per page (the hero); sections use `h2` with `aria-labelledby`. Decorative layers
   get `aria-hidden="true"`. Interactive things are real `<a>` or `<button>` elements. External links get
   `rel="noreferrer noopener"`.
6. **Empty-safe.** Every prop may be missing. Render nothing (or a helpful empty state) instead of crashing.
7. **No network calls, trackers or `eval`.** The static scan flags them and readers will see the warning.
8. **Both frameworks if you can.** A Vue version makes your component usable in Vue exports.

## Add an official component

1. Create `packages/components/<slug>/` with `component.json`, `react/`, `vue/` (optional) and `shared/`.
2. `make check` validates the package with the same rules the API uses.
3. `make seed` loads it into your local database; open `/components/<slug>` to preview it.
4. Add it to a template if it belongs in one, then run `make exports` to build every template for every target.
5. Open a pull request with a screenshot or short screen recording.

To change an official component, bump `version` in `component.json`; the seed adds the new version and
existing portfolios keep the old one until their template moves to it. If you edit a package without bumping
the version, `make seed` prints a warning instead of changing the stored version.

## Reports and the Official badge

Anyone signed in can **Report** a component from its page. When `AUTO_FLAG_REPORTS` different people (3 by
default) have open reports on a community component, it is hidden from listings and the leaderboard; it stays
reachable by link, and portfolios that use it keep building because releases pin versions. Official components
are never hidden automatically.

Maintainers (`python -m devfolio_api.cli make-admin EMAIL`) see **Review** in the navigation: reported
components with every report and the static scan results, and the community components with the most users in
the last 30 days. From there they hide or restore a component and mark reviewed ones Official.

## Share a community component (no pull request)

In the builder: **Components → Share a component**. Paste code, press **Read props from code** (Devfolio reads
destructured React props or Vue `defineProps`, guesses types and suggests profile bindings), check the
preview with sample data, and publish. Or paste a shadcn registry item (built with `shadcn build`) on the
**Import shadcn JSON** tab.

## How prop inference works

`services/props_infer.py` reads the entry file with a few patterns:

- React: `export default function X({ a, b = "x" })`, `function X({...})`, `const X = ({...}) =>`
- Vue: `defineProps({ a: String })`, `defineProps(["a"])`, `defineProps<{ a: string }>()`

Types come from default values (`"x"` → string, `[]` → list, `true` → boolean) or from names (`avatar` → image,
`url` → url, `showX` → boolean). Bindings come from a name table (`name` → `basics.name`, `projects` → `projects`).
It never runs the code and never calls a model.
