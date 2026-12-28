# 🎨 Nine-Security Frontend: AI Context (L2)

> **AI Directive**: You are in the Frontend context: a static multi-page site published by GitHub Pages straight from the root of `main` (no build step). **There is no Vite source.** `src/js/*` and `vite.config.js` were deleted in April 2026 (`102d50c`, `22cd3c0`). The built bundles in `assets/` are the only source: edit them in place. Never rebuild from the April source in git history, because it is far behind the live site.

## 📂 Directory Map
- `*.html`: one file per page (`*.zh-tw.html` are the Traditional Chinese twins).
- `assets/styles-BxbEqz2_-…-npN.js`, `assets/main-C6k6dQLZ-…-npN.js`: shared bundles (nav, i18n, background, news / threat intel / autoCTI).
- `assets/services-…`, `assets/arsenal-…`: page chunks that `import` the main bundle.
- `assets/brand-…`: brand scanner (carries its own i18n dictionary copy).
- `assets/dns-…`: HelixDNS centre (talks to `api.nine-security.com` on purpose).
- `scripts/check-asset-dedup.mjs`: the CI check (one variant per chunk family).

## ⚙️ Core Logic
- **API base**: news, threat intel and autoCTI go straight to the worker `https://9sec-smtp-backend.nine-security.workers.dev` (constant `w` in the shared bundles, since `da8cc1f`). Brand scanner, AD assessment and VERIS use `gov.nine-security.com` (node01).
- **i18n**: one dictionary object keyed `en` / `tw` / `jp`, present in three bundles (styles, main, brand). Update all three, and check `data-i18n` usage with `git grep` before deleting keys.
- **Removed (2026-11-30)**: SMTP Security Check, Governance Automation, the DMARC analyzer page, and the SMTP promo popup. Their code and strings are gone from the bundles.
- **Removed (2026-12-28)**: the dead internal pages `xdr-internal.html`, `9sec-p6x-portal.html`, `helix-dns-center.html` and their own assets.
- **Escaping**: the template escape helpers (`m()` in main/styles, `_()` in brand) also escape quotes; feed hrefs go through `__9sSafeUrl()` (https only). Never put data into inline `on*=` handlers: the CSP blocks them. Bind events with `addEventListener`.

## 🛠️ Editing SOP
- Everything under `assets/` is cached 1 month at the Cloudflare edge and **7 days** in browsers (`max-age=604800`, Cache Rule since 2026-12-28); HTML is cached for 10 min and not at the edge. Never change an `assets/` file in place, images included. After deploying new asset names, `curl -sI` each one: a 404 requested before the deploy stays cached at the edge until purged by URL. After editing a bundle, **rename it** and rename every chunk that imports it, then update all references. Do not use `?v=` query strings, because the chunks import by bare filename and the module would run twice.
- Minified code: use an `acorn` pass over the top-level declarations rather than string surgery. Verify with headless Edge `--dump-dom`, comparing before and after, plus a control run against the old commit.
- **CSP**: response headers come from a Cloudflare Transform Rule whose source of truth is `_headers`. Every inline `<script>` is allowed by its sha256 hash, so after editing one run `python scripts/csp-hashes.py --write` and paste the new policy into the Cloudflare rule. Otherwise the browser blocks that script.
- Third-party CSS/JS must carry an `integrity` (SRI) hash plus `crossorigin="anonymous"`.
- Full notes: monorepo `docs/maintenance/FE_MAINTENANCE.md`.
