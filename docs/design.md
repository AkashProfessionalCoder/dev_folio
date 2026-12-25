# Design guide

Devfolio sites should feel crafted, not generated. These rules apply to official components, templates and
the builder itself. Community authors are encouraged to follow them; reviewers use them to mark components
Official.

## Principles

1. **Content first.** A portfolio exists to show a person's work. Decoration supports the name, the projects
   and the contact button, and never competes with them.
2. **One moment of delight per screen.** An aurora behind the hero, cards that tilt toward the cursor, a
   timeline that draws itself. Not all of them at once on every section.
3. **Calm motion.** Ease out, 300–900 ms for reveals, 6–40 s for ambient loops. Nothing flashes, bounces or
   loops faster than a breath. Every animation scales with `--df-motion` and stops for reduced motion.
4. **Fast by default.** CSS animations over JavaScript, no animation libraries unless the effect needs physics,
   `loading="lazy"` on images, and no layout shift when reveals run.
5. **Accessible is not optional.** Contrast AA, visible focus rings, real buttons and links, headings in order,
   content readable without JavaScript. `make a11y` checks every exported site with axe-core at 390px and
   1280px, and CI fails on serious or critical issues. The builder itself passes the same audit.

## Tokens

| Token | Role | Guidance |
| --- | --- | --- |
| `bg` | Page background | Dark templates: near-black with a hint of hue (`#07080c`), not pure black. Light: warm off-white (`#fbfaf7`). |
| `surface` | Cards, panels | 4–8% lighter (dark) or pure white (light). |
| `text` | Body and headings | 13:1 or more on `bg`. |
| `muted` | Secondary text | At least 4.5:1 on `bg`. |
| `accent` | Primary actions, highlights | One saturated hue. Buttons use white text, so check 4.5:1 against white. |
| `accent-2` | Gradients, secondary highlights | Analogous or complementary to `accent`; never for body text. |
| `border` | Hairlines | Just visible against `surface`. |
| `radius` | Corners | 8–20px. Buttons use `radius`, cards `radius + 4px`, large panels `radius × 2`. |

## Type

- Headings: a display face with tight tracking (`letter-spacing: -0.03em` to `-0.045em`), weight 700–800.
- Body: a neutral sans at 16–18px, line height 1.6, measure 60–75 characters (`max-width: 40rem`).
- Sizes scale with `clamp()`: hero name `clamp(2.75rem, 8vw, 6.5rem)`, section titles `clamp(2rem, 4.5vw, 3rem)`.
- Monospace for dates, tags and labels: small, uppercase or tracked.
- Proven pairs: Inter Tight + Inter, Fraunces + Inter, Space Grotesk + Inter, Playfair Display + Source Sans 3.

## Layout

- Section padding `clamp(4rem, 10vw, 8rem)` vertically, `1.5rem` horizontally. Content width 52–72rem.
- Grids use `repeat(auto-fill, minmax(min(100%, 20rem), 1fr))` so they work at every width without breakpoints.
- Each section works from 320px wide upward. Test at 375, 768 and 1440.

## Motion patterns used by official components

| Pattern | Where | How |
| --- | --- | --- |
| Staggered reveal | Hero, about, project cards | `opacity` + `translateY(18–30px)` + optional `blur(6px)`, delay `index × 80–110ms`, triggered by IntersectionObserver |
| Ambient gradient | Hero | Large blurred circles drifting with `transform`, 20+ s, faded into the page at the bottom |
| Pointer tilt | Project cards | `perspective(900px) rotateX/Y` up to 8° × `--df-motion`, plus a radial light following the cursor |
| Scroll progress | Timeline | A line whose height follows scroll position, updated once per animation frame |
| Marquee | Skills | Duplicated row translating `-50%`, paused on hover, becomes a wrapped list when motion is off |
| Spinning border | Contact card | Conic gradient rotated behind a 1px inset card |

## The builder

The builder uses the same principles with its own palette (`apps/web/src/styles/app.css`): dark background
`#0a0b10`, violet accent `#8b6cff`, cyan secondary `#22d3ee`, Inter and Inter Tight. Status colors: green for
saved and pushed, amber for in progress, red for errors. Copy is plain and specific: say what happened and
what to do next.

## Review checklist for an Official badge

- [ ] Follows the authoring rules in [components.md](components.md#authoring-rules)
- [ ] Looks right in Aurora (dark) and Paper (light) tokens
- [ ] Works at 375px, 768px and 1440px
- [ ] Keyboard: every control reachable, visible focus
- [ ] Reduced motion and `motion: none` both leave a complete, static layout
- [ ] No scan warnings, or each one is explained in the description
