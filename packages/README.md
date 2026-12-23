# Packages

Official components and templates as plain files. `make seed` loads them into the database; `make check`
validates them with the same rules the API uses; `make exports` builds every template for every target.

- `components/<slug>/component.json` plus `react/`, `vue/` and `shared/` files. Format and authoring rules:
  [docs/components.md](../docs/components.md).
- `templates/<slug>.json`: sections and design tokens. See [docs/templates.md](../docs/templates.md).
- `sample-profile.json`: a JSON Resume used for previews, tests and the export build check.

Official components are MIT licensed and credited to the `devfolio` account.
