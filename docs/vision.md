# Vision

**Devfolio is the free place where people build a portfolio from community components, own the code, and
publish new versions straight to their own site.**

The full market research (with sources), the ranked list of problems, and the growth plan are in the project's
research document. The short version:

## The problem

- **Portfolios are rented.** Hosted builders charge $10–30 a month per site, and the site disappears when you
  stop paying. Framer has no code export; Webflow's export leaves out CMS content and forms.
- **Platforms close.** Read.cv wound down in 2025 with a four-month export window; Glitch took hosted projects
  offline on July 8, 2025.
- **Free options stop at a ZIP.** Open source templates and v1 of Devfolio leave users to install, build and
  deploy on their own, which is where most people stop.
- **Everyone looks the same, and nothing has history.** Few templates, generic AI output, and edits that
  overwrite the live site.
- **Component makers get no reach.** Beautiful components are shared as loose parts with no way to see them
  used or get credit.

## The answer

| Problem | Devfolio |
| --- | --- |
| Rent and lock-in | Free; output is a normal React, Next.js or Vue project in the user's repo |
| Platforms close | The repo is the source of truth; `devfolio.json` records what built it |
| Deploy cliff | Connect a repo once; each publish commits and a generated workflow deploys to GitHub Pages |
| Sameness | A growing pool of community components, plus tokens and style variations |
| No history | Numbered, permanent releases; roll back by redeploying an older one |
| No reach for makers | Weekly and monthly leaderboards ranked by real use in published sites, credit in every export |
| Retyping | One JSON Resume profile; components bind to it, so switching templates keeps everything |
| AI cost | Nothing requires AI: props are read from code, shadcn items import as-is |

## The growth loop

1. A user picks a template, fills in one profile and publishes to their own GitHub Pages.
2. Each component in that release gets a use counted, and the code credits its author.
3. Use counts drive the leaderboards, so authors share their components to climb.
4. More and better components attract more users, who publish more portfolios.

## Principles

- Free for users, cheap to run (sites are hosted on GitHub Pages), easy to self-host.
- Code ownership is the product, not an escape hatch.
- Community first: anyone can share, fork and version components and templates.
- Works for developers first, then designers, students, writers and freelancers.
