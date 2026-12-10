# Chris Mutua — Portfolio Website

Personal professional portfolio for **Chris Mutua** (website & UI/UX designer, Nairobi, Kenya): brand identity, websites, mobile apps, e-commerce and design systems, presented as a fast static site with GSAP-driven motion design.

The site is a **prebuilt static mirror** of an Astro-generated design system (originally captured from a live Astro + WordPress-hybrid build), re-skinned end-to-end — identity, copy, imagery, CV, navigation and footer wordmark — with the original layout, styling, typography, animations and responsiveness preserved.

## Features

- 56 static HTML pages (home, works index, 12+ project detail pages, about, services, contact, thank-you, utilities)
- Pointer hover-trail gallery on the home page (8 rotating image slots, GSAP-tweened)
- "Chris" footer wordmark with per-letter Gaussian weight expansion on hover (all pages)
- Avatar smile-on-hover easter egg on the home CTA
- Contact form, FAQ accordions, services deep-dive cards, project case-study galleries
- `llms.txt` + structured data (JSON-LD) for AI/LLM discoverability
- Clean-URL static routing (`/works/forma/` → `works/forma/index.html`)
- Baseline security headers via Cloudflare `_headers`

## Technology stack

| Layer | Technology |
|---|---|
| Markup | Static HTML (Astro-generated output, mirrored locally) |
| Styling | Inline critical CSS + theme stylesheets; CSS custom properties |
| Behaviour | Vanilla JS bundles (`assets/_astro/*.js`) — GSAP + Lenis motion |
| Tooling | Python 3 (mirror, customization, link validation) |
| Hosting target | Cloudflare Pages (static, no runtime) |
| No runtime dependencies | No server, database, or bundler required |

## Folder structure

```
MyPortfolio/
├── site/                  ← the complete website; Cloudflare Pages output dir
│   ├── index.html             home
│   ├── works/                 works index + project detail pages
│   ├── about/ services/ contact/
│   ├── wp-content/…/assets/   CSS, JS bundles, images, fonts, icons
│   ├── _headers               Cloudflare Pages security headers
│   ├── llms.txt               LLM-facing site summary
│   └── robots.txt
├── scripts/
│   ├── clone_site.py          re-mirror the origin (needs RE captures, see below)
│   ├── customize.py           identity/geo copy pass (Ashish → Chris Mutua)
│   └── check_links.py         build gate: every internal ref resolves
├── qa/                     local QA screenshots (gitignored, not published)
├── wrangler.toml           Cloudflare Pages config (output dir = site/)
├── package.json            convenience scripts (serve / validate / build)
├── .gitignore
└── README.md
```

> **Why no `src/`, `components/`, `pages/` or bundler?** The site ships prebuilt HTML — the framework conventions are inherited from the Astro build on the origin, and `site/` *is* its output directory. Forcing a Vite/Next-style source tree onto a static mirror would add machinery without changing a single rendered pixel, so the repo keeps the mirror's own convention: publishable output at `site/`, tooling in `scripts/`.

### Case studies (publication hold)

The 47 third-party case studies under `site/works/` are kept **local-only** until their
ownership and publication rights are confirmed: the directory is gitignored, so the pushed
tree and the Cloudflare Pages build exclude them. References to unpublished case studies are
reported as `PEND` (pending) by `scripts/check_links.py` instead of failing the build.
To publish them later: delete the `site/works/` line from `.gitignore`, run
`git add site/works`, and commit.

## Installation

Requirements: **Python 3.8+** (any OS). No package installation needed — the site has zero runtime dependencies.

```bash
git clone <your-repo-url> MyPortfolio
cd MyPortfolio
```

### Re-mirroring the origin (optional)

`scripts/clone_site.py` and `scripts/customize.py` read the sitemap and `llms.txt` captured during the original reverse-engineering pass; the cache location and the production domain live in `scripts/site_config.json` (template: `scripts/site_config.example.json`). `raw_dir` points at that mirror cache outside the repo; `site_url` is the domain that `scripts/apply_domain.py` stamps into canonical, og:url, og:image, JSON-LD and RSS links — leave it empty for relative refs until the Cloudflare Pages project exists, then set it (temporary `*.pages.dev` or a custom domain) and re-run `python scripts/apply_domain.py`.

## Local development

```bash
cd site
python -m http.server 8080
# or, from the repo root:
npm run serve
```

Open <http://127.0.0.1:8080/>. Absolute asset paths (`/wp-content/...`) are served correctly because `site/` is the web root.

## Production build

There is no compile step — `site/` is the build output. The build command is a **validation gate** that fails the deploy if any internal reference is broken:

```bash
python scripts/check_links.py     # or: npm run build / npm run validate
```

Expected output: page/stylesheet counts, `missing file refs: 0`, and a list of endpoint-style refs (`/wp-json/...`) that resolve at runtime, not on disk.

## Publishing to GitHub

```bash
git add -A
git commit -m "Production prep"
git remote add origin git@github.com:<username>/MyPortfolio.git
git push -u origin main
```

Secrets check: the repo contains no `.env`, API keys, passwords or tokens — everything is static markup, CSS and images. Local-only artifacts (QA screenshots) are excluded via `.gitignore`.

## Deploying to Cloudflare Pages

1. Cloudflare Dashboard → **Workers & Pages → Create → Pages → Connect to Git**.
2. Select the GitHub repo.
3. Build settings:
   - **Framework preset:** None
   - **Build command:** `python scripts/check_links.py` (or leave empty — the site is prebuilt)
   - **Build output directory:** `site`
4. Save and deploy. Every push to `main` triggers a new deployment.

`wrangler.toml` already pins `pages_build_output_dir = "site"` for CLI deploys (`wrangler pages deploy site`).

## Known non-issues (inherited from the origin)

- `js/ah-splat.js` → 500 and a few `bg-street*.webp` / `street.spz` → 404 on the *origin*; kept as-is for a faithful mirror.
- `/wp-json/oembed/1.0/embed` refs are WordPress REST endpoints, not files.