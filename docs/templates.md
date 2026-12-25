# Templates

A template is to Devfolio what a theme is to WordPress: an ordered list of component versions plus design
tokens. It holds no code of its own, so anyone can make one by combining components.

## Format

`packages/templates/<slug>.json`:

```jsonc
{
  "slug": "paper",
  "name": "Paper",
  "description": "Calm and editorial.",
  "version": "1.0.0",
  "sections": [
    { "id": "nav", "component": "glass-nav", "version": "1.0.0" },
    { "id": "hero", "component": "aurora-hero", "version": "1.0.0", "props": { "ctaLabel": "Read my story", "ctaHref": "#about" } },
    { "id": "about", "component": "about-split", "version": "1.0.0", "bindings": { "summary": "basics.summary" } }
  ],
  "tokens": {
    "colors": { "bg": "#fbfaf7", "surface": "#ffffff", "text": "#1b1b1f", "muted": "#5c5f6a", "accent": "#2f5bea", "accent-2": "#e0a526", "border": "#e7e4dc" },
    "fonts": { "heading": "'Fraunces', Georgia, serif", "body": "'Inter', system-ui, sans-serif" },
    "radius": "10px",
    "motion": "reduced",
    "fonts_href": "https://fonts.googleapis.com/css2?family=Fraunces:wght@600;800&family=Inter:wght@400;600&display=swap"
  }
}
```

| Field | Meaning |
| --- | --- |
| `sections[].id` | Anchor id on the page (`#about`) and the key users' overrides attach to. Keep ids stable across versions. |
| `sections[].props` | Template defaults for that section; users can still override them. |
| `sections[].bindings` | Re-point a prop to another profile path for this template only. |
| `tokens.colors` | Becomes `--df-color-<name>`. The seven names above are what official components use. |
| `tokens.fonts` | Becomes `--df-font-<name>`: `heading`, `body`, `mono`. |
| `tokens.radius` | `--df-radius`, like `12px`. |
| `tokens.motion` | `full`, `reduced` or `none` → `--df-motion` 1, 0.4 or 0, plus `data-motion` on `<html>`. |
| `tokens.fonts_href` | One Google Fonts or Bunny Fonts stylesheet URL. |

## Make one in the builder

**Templates → Create a template** opens the composer: add components from the catalog, order them, open a
section to set its template-level text and its anchor id, choose colors, fonts, corner radius and motion, and
watch the preview with your own profile. **Remix in the composer** on any template starts from a copy; its
author sees **New version** instead.

## Style variations

A style variation is a template with the same sections and different tokens (Aurora and Sunset share most
components). Make one by forking a template in the builder or copying the JSON with a new slug.

## Checklist for a new template

- Contrast: body text on `bg` and `surface` reaches WCAG AA (4.5:1); `muted` reaches at least 4.5:1 on `bg`.
- The hero comes first after navigation; the contact section comes before the footer.
- Every section id that navigation links to exists.
- `make check` passes, `make exports` builds it for all three targets, and `make a11y` reports no serious issues
  (check your token colors: text on `bg` and `surface` needs 4.5:1).
- Add a short description that says who the template suits.

See [design.md](design.md) for palette and type guidance.
