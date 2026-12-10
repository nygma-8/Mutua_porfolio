#!/usr/bin/env python3
"""Generate site/sitemap.xml from every HTML page, base-aware.

Reads `site_url` from scripts/site_config.json. Empty site_url -> relative
<loc> paths (staged state; resolved against the deploy domain by the browser);
set site_url -> absolute URLs. Re-runnable, and points robots.txt at the result.

Usage:  python scripts/build_sitemap.py
"""
import datetime
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = os.path.join(ROOT, "site")
CFG = os.path.join(HERE, "site_config.json")

base = ""
if os.path.exists(CFG):
    with open(CFG, encoding="utf-8") as f:
        base = (json.load(f).get("site_url") or "").rstrip("/")

urls = []
for path in sorted(glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True)):
    rel = os.path.relpath(path, SITE).replace(os.sep, "/")
    # Directory index.html collapses to its directory URL (keep the trailing slash).
    if rel.endswith("index.html"):
        rel = rel[: -len("index.html")]
    if rel == "":
        rel = "/"
    # Post-submit redirect pages are not indexed content.
    if "thank-you" in rel:
        continue
    urls.append((base + rel) if base else rel)

today = datetime.date.today().isoformat()
lines = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
]
for loc in urls:
    lines.append(f"  <url><loc>{loc}</loc><lastmod>{today}</lastmod></url>")
lines.append("</urlset>")

out = os.path.join(SITE, "sitemap.xml")
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")

# Point robots.txt at the sitemap we just built (idempotent).
rb = os.path.join(SITE, "robots.txt")
if os.path.exists(rb):
    t = open(rb, encoding="utf-8").read()
    t2 = t.replace("Sitemap: /wp-sitemap.xml", "Sitemap: /sitemap.xml")
    if t2 != t:
        open(rb, "w", encoding="utf-8", newline="\n").write(t2)

print(f"wrote {os.path.relpath(out, ROOT).replace(os.sep, '/')} "
      f"with {len(urls)} URLs (base={base or '(relative)'})")