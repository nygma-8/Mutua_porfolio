#!/usr/bin/env python3
"""Stamp the site's own URLs with the production domain.

Rewrites canonical, og:url, og:image, JSON-LD @id/item/url, the RSS <link>
and the llms.txt links so they point at `site_url` from
scripts/site_config.json. Empty site_url -> same-origin relative refs
(staging before the Cloudflare Pages project exists).

Idempotent in both directions: re-run after changing site_url, or after
setting it from empty back to a domain. Also renames the JSON-LD person
anchor #ashish -> #chris.

Usage:  python scripts/apply_domain.py
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = os.path.join(ROOT, "site")
CFG = os.path.join(HERE, "site_config.json")

OLD_HOST = "https://ashishtewari.in"

base = ""
if os.path.exists(CFG):
    with open(CFG, encoding="utf-8") as f:
        base = (json.load(f).get("site_url") or "").rstrip("/")

# attribute prefixes whose value is a site-absolute URL; group(1)=prefix, group(2)=value
PREFIXES = [
    r'(rel="canonical"\s+href=")',
    r'(og:url"\s+content=")',
    r'(og:image"\s+content=")',
    r'(twitter:image"\s+content=")',
    r'("@id":")',
    r'("item":")',
    r'("url":")',
    r'("image":")',
    r'(<link>)',
    r'(<guid[^>]*>)',
    r'(- Website: )',
]


def stamp(m):
    v = m.group(2)
    p = re.sub(r"^https?://[^/]+", "", v, count=1) if v.startswith("http") else v
    return m.group(1) + ((base + p) if p else base)


changed = []
for dirpath, _, files in os.walk(SITE):
    for fn in sorted(files):
        if not fn.endswith((".html", ".txt", ".xml", ".webmanifest")):
            continue
        path = os.path.join(dirpath, fn)
        with open(path, encoding="utf-8") as f:
            t0 = f.read()
        t = t0
        if fn.endswith((".txt", ".xml")):
            # plain-text surfaces (llms.txt, robots.txt, sitemap.xml): every
            # absolute URL is the site's own, so stamp the literal host too.
            t = t.replace(OLD_HOST + "/", base + "/")
            t = t.replace(OLD_HOST, base)
        for pre in PREFIXES:
            t = re.sub(pre + r'([^"<]*)', stamp, t)
        t = t.replace("#ashish", "#chris")
        # Inline MCP server (ash-webmcp): base-aware enquiry URL, and a
        # domain-agnostic guard message (the origin host is not the deploy host).
        t = t.replace("Enquiry form: " + OLD_HOST + "/contact/",
                     "Enquiry form: " + (base + "/contact/" if base else "/contact/"))
        t = t.replace('"Only pages on ashishtewari.in"', '"Only pages on this site"')
        # Contact form targets -> clone-local (no-JS fallback action + the fetch
        # endpoint); the form's own JS redirect is already a relative path.
        t = t.replace('action="https://ashishtewari.in/contact/thank-you/"',
                     'action="' + (base + "/contact/thank-you/" if base else "/contact/thank-you/") + '"')
        t = t.replace('data-endpoint="https://ashishtewari.in/wp-admin/',
                     'data-endpoint="' + (base + "/wp-admin/" if base else "/wp-admin/"))
        # terms-page copy: the clone's domain is never stated, so de-brand prose
        # refs ("use ashishtewari.in" -> "use this site"); the oembed url= params
        # and the RSS feed titles above stay as the WP-runtime remnants they are.
        t = t.replace("when you use ashishtewari.in", "when you use this site")
        if t != t0:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(t)
            changed.append(os.path.relpath(path, ROOT).replace(os.sep, "/"))

print(f"site_url: {base or '(unset -> relative refs)'}")
print(f"files re-stamped: {len(changed)}")
for c in changed[:8]:
    print("  ", c)
if len(changed) > 8:
    print(f"   ... {len(changed) - 8} more")