# Publishing and releases

## Releases

Pressing **Publish** creates release `vN` for the portfolio:

1. The API locks the portfolio row, picks the next number and builds the manifest from the current profile,
   template version and overrides.
2. It generates the project once, before saving, so a release that can't build is never stored.
3. It stores the manifest and records one `ComponentUse` per component (this feeds the leaderboards).
4. If a GitHub repository is connected, it pushes the project (below) and records `pushed` or `failed`.

Releases never change. Download any of them as React + Vite, Next.js or Vue: the content is the same, only
the framework differs. **Deploy this version** on an older release pushes it again, which is how you roll back.

## GitHub Pages

### What the user does once

1. Create a repository. `<username>.github.io` serves at `https://<username>.github.io/`; any other name serves
   at `https://<username>.github.io/<repo>/`.
2. Create a [fine-grained personal access token](https://github.com/settings/personal-access-tokens/new) for only
   that repository with read and write access to **Contents**, **Workflows** and **Pages**.
3. Paste owner, repository, branch and token into **Publish → Deploy to your GitHub**.

### What Devfolio does on each publish

`services/github_publish.py` uses the Git Data API, so no clone is needed:

1. Read the branch head and its tree. An empty repository first gets a one-file commit (the Git Data API can't
   write to an empty repository).
2. Keep the user's own files that should survive: `CNAME` (custom domain), `.devfolio-keep`, and every path
   listed in `.devfolio-keep` (one per line).
3. Create a new tree with the generated files plus the kept ones, a commit whose parent is the current head,
   and move the branch ref (not forced, so a concurrent push fails safely instead of being overwritten).
4. Turn on Pages with GitHub Actions as the source, if it isn't already.

The generated `.github/workflows/deploy.yml` then builds the site on every push and deploys it with the
official `configure-pages`, `upload-pages-artifact` and `deploy-pages` actions. It sets `BASE_PATH` to `/<repo>`
for project sites and to nothing for `<username>.github.io`, and both Vite and Next.js read it.

### Errors and what they mean

| Message | Cause |
| --- | --- |
| the token is invalid or expired (401) | Token revoked, expired or mistyped. |
| the token is missing a permission (403) | Contents, Workflows or Pages isn't set to read and write. Pushing a workflow file needs Workflows. |
| the repository was not found (404) | Wrong owner or name, or the token isn't scoped to that repository. |
| the repository is empty or the branch moved (409) | Someone pushed at the same moment; publish again. |

The release is kept either way; only its deploy status changes.

## Images

Images uploaded in the builder are stored as `asset://<id>` references, so profiles, overrides and releases
never depend on where the API runs.

- **Previews** load them from the API at `/api/assets/<id>` (public, cached for a year, served with a sandbox
  CSP so a mislabeled file can't run script).
- **Exports and deploys** copy each image into the project as `public/media/<first 16 hex of sha256>.<ext>`
  and reference it as `media/<name>`. The path is relative, so it works on `username.github.io` and under a
  project path like `/portfolio/` alike, and the hash in the name makes it safe to cache forever. On GitHub,
  images are sent as base64 blobs, because the Git Data API's inline tree content is text only.
- **Social cards** need an absolute image URL. A bundled image is used for `og:image` only when the site URL is
  known (after a GitHub repository is connected); otherwise the tag is left out rather than written wrong.
- Uploads are sniffed by their first bytes, not by name or the browser's claim. SVG is refused because it can
  carry script. Limits: 2 MB per image and 25 MB per user (`MAX_ASSET_BYTES`, `MAX_ASSET_BYTES_PER_USER`).
- Deleting an image doesn't break old releases: they export without it and the export lists a warning.

## Other hosts

Every export also works on Vercel, Netlify or Cloudflare Pages: import the repository, build command
`npm run build`, output `dist` (Vite) or `out` (Next.js).

## Custom domains

Add a `CNAME` file with the domain to the repository once (Devfolio keeps it on every publish) and point DNS
at GitHub Pages as GitHub's docs describe. The canonical URL and sitemap follow the repository; set
**Design → Site title / description** and, if needed, a `site_url` override for a custom domain.
