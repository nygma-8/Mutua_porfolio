"""Validate that every internal reference in site/ resolves to a real file.

The site is a prebuilt static mirror: pages reference assets with absolute
paths (/wp-content/...), so a broken path is the only way deployment breaks.
This is also the Cloudflare Pages "build" gate — it exits non-zero when a
file reference is missing, so a bad deploy fails the build instead of
shipping a 404.

Usage:  python scripts/check_links.py
Exit:   0 = clean, 1 = missing file references found.
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(os.path.dirname(HERE), "site")

ATTR_RE = re.compile(r"""(?:src|href|data-src|poster)\s*=\s*["']([^"']+)["']""")
SRCSET_RE = re.compile(r"""srcset\s*=\s*["']([^"']+)["']""")
URL_RE = re.compile(r"""url\(\s*['"]?([^'")]+)""")

# Refs the ORIGIN itself fails to serve (500/404) — faithful mirror gaps,
# not breakage introduced here. Verified against https://ashishtewari.in.
KNOWN_ORIGIN_GAPS = {
    "/wp-content/themes/ashish/assets/js/ah-splat.js",          # origin 500
    "/wp-content/themes/ashish/assets/img/ah/bg-street.webp",   # origin 404
    "/wp-content/themes/ashish/assets/img/ah/bg-street-sm.webp",  # origin 404
}

missing = []
endpoints = []
gaps = []
pending = []
checked = 0


def consider(page, ref, kind):
    global checked
    ref = ref.split("#")[0].split("?")[0].strip()
    if not ref or ref.startswith(("http://", "https://", "//", "mailto:", "tel:", "data:", "javascript:")):
        return
    checked += 1
    if ref in KNOWN_ORIGIN_GAPS:
        gaps.append((os.path.relpath(page, SITE), ref))
        return
    if ref.startswith("/"):
        target = os.path.join(SITE, ref.lstrip("/"))
    else:
        target = os.path.normpath(os.path.join(os.path.dirname(page), ref))
    if os.path.isfile(target) or os.path.isfile(os.path.join(target, "index.html")):
        return
    if ref.startswith("/works/"):
        # case studies stay unpushed until publication rights are confirmed;
        # refs to them are pending, not broken (the Pages tree lacks the dirs)
        pending.append((os.path.relpath(page, SITE), ref))
        return
    if "." not in os.path.basename(target):
        # extension-less refs are runtime endpoints (e.g. /wp-json/oembed/...)
        # or JS-filled placeholders, not files on disk
        endpoints.append((os.path.relpath(page, SITE), ref))
    else:
        missing.append((os.path.relpath(page, SITE), ref, kind))


htmls = sorted(glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True))
csss = sorted(glob.glob(os.path.join(SITE, "**", "*.css"), recursive=True))

for page in htmls:
    text = open(page, encoding="utf-8", errors="replace").read()
    for m in ATTR_RE.finditer(text):
        consider(page, m.group(1), "attr")
    for m in SRCSET_RE.finditer(text):
        for cand in m.group(1).split(","):
            consider(page, cand.strip().split(" ")[0], "srcset")
    for m in URL_RE.finditer(text):
        consider(page, m.group(1), "inline")
for page in csss:
    text = open(page, encoding="utf-8", errors="replace").read()
    for m in URL_RE.finditer(text):
        consider(page, m.group(1), "css")

print(f"pages: {len(htmls)}  stylesheets: {len(csss)}  internal refs checked: {checked}")
print(f"missing file refs: {len(missing)}")
for page, ref, kind in missing[:20]:
    print(f"  MISS [{kind}] {page}: {ref}")
print(f"endpoint-style refs (endpoints/placeholders, not files): {len(endpoints)}")
print(f"pending publication refs (case studies not in this tree): {len(pending)}")
for page, ref in pending[:5]:
    print(f"  PEND {page}: {ref}")
print(f"known origin gaps (500/404 upstream, kept faithful): {len(gaps)}")
for page, ref in gaps:
    print(f"  GAP {page}: {ref}")
sys.exit(1 if missing else 0)