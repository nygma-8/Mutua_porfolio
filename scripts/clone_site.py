"""Mirror ashishtewari.in into ./site for local hosting.

Re-runnable: fetches every sitemap page, then downloads every same-origin
asset referenced in the HTML (src/href/srcset/data-src/url()/manifest icons),
preserving URL paths so the captured pages need no rewriting — python
http.server serves them with identical absolute paths.
"""
import json, os, re, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = "https://ashishtewari.in"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root (script lives in scripts/)
OUT = os.path.join(HERE, "site")
_CFG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site_config.json")
with open(_CFG_PATH, encoding="utf-8") as _f:
    CFG = json.load(_f) if os.path.exists(_CFG_PATH) else {}
RAW = CFG.get("raw_dir") or os.environ.get("RE_RAW_DIR") or ""
if not RAW:
    sys.exit("site_config.json: set raw_dir to the mirror cache from the reverse-engineering pass")
SITEMAP_JSON = os.path.join(RAW, "sitemap-urls.json")

os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (clone-mirror)"}

def fetch(url, dest):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f:
        f.write(data)
    return len(data)

# ---------- 1. pages ----------
page_urls = [u["url"] for u in json.load(open(SITEMAP_JSON, encoding="utf-8"))]
print(f"pages: {len(page_urls)}")

def save_page(url):
    path = urlparse_path = url[len(ROOT):].strip("/")
    dest = os.path.join(OUT, *(path.split("/") if path else ["index.html"]))
    if not path:
        dest = os.path.join(OUT, "index.html")
    elif not path.endswith("/") and "." not in path.split("/")[-1]:
        dest = os.path.join(OUT, path, "index.html")
    else:
        # keep trailing-slash dirs as index.html, files as-is
        dest = os.path.join(OUT, *path.split("/"))
        if dest.endswith("/"):
            dest += "index.html"
    n = fetch(url, dest)
    return url, n, None

ok = fail = 0
errors = []
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(save_page, u): u for u in page_urls}
    for f in as_completed(futs):
        u = futs[f]
        try:
            _, n, _ = f.result()
            ok += 1
        except Exception as e:
            fail += 1
            errors.append((u, str(e)))
print(f"pages done: {ok} ok, {fail} failed")

# ---------- 2. collect asset refs from every local HTML ----------
htmls = []
for base, _, files in os.walk(OUT):
    for fn in files:
        if fn.endswith((".html", ".webmanifest")):
            htmls.append(os.path.join(base, fn))

refs = set()
REF_RE = re.compile(
    r"""(?:src|href|data-src|poster|content)\s*=\s*["']([^"']+)["']"""
    r"""|srcset\s*=\s*["']([^"']+)["']"""
    r"""|url\(\s*['"]?([^'")]+)""",
)
for p in htmls:
    try:
        t = open(p, encoding="utf-8", errors="replace").read()
    except Exception:
        continue
    for m in REF_RE.finditer(t):
        for g in m.groups():
            if not g:
                continue
            for cand in g.split(","):
                cand = cand.strip().split(" ")[0].strip()
                if cand.startswith(ROOT):
                    cand = cand[len(ROOT):]
                if cand.startswith("/") and "?" not in cand and not cand.startswith("//"):
                    refs.add(cand)
# webmanifest icons are same-dir relative; resolve after fetch pass if needed
print(f"asset refs found: {len(refs)}")

def save_asset(path):
    if path.endswith("/"):
        dest = os.path.join(OUT, *path.strip("/").split("/"), "index.html")
    else:
        dest = os.path.join(OUT, *path.lstrip("/").split("/"))
        if os.path.isdir(dest):
            dest = os.path.join(dest, "index.html")
    n = fetch(ROOT + path, dest)
    return path, n, None

aok = afail = 0
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(save_asset, r): r for r in sorted(refs)}
    for f in as_completed(futs):
        r = futs[f]
        try:
            _, n, _ = f.result()
            aok += 1
        except urllib.error.HTTPError as e:
            if e.code == 404:
                afail += 1
                errors.append((r, "404"))
            else:
                afail += 1
                errors.append((r, str(e)))
        except Exception as e:
            afail += 1
            errors.append((r, str(e)))
print(f"assets done: {aok} ok, {afail} failed/404")
for r, e in errors[:20]:
    print("  ERR", r, e)

# ---------- 5. JS-built frame sprites (canvas draws them at runtime; HTML crawl misses them) ----------
# Hero character: <canvas data-turn="img/ah/turn-ps/"> loads turn-ps/00.webp..69.webp via new Image()
FRAMES = os.path.join(OUT, "wp-content", "themes", "ashish", "assets", "img", "ah", "turn-ps")
os.makedirs(FRAMES, exist_ok=True)
fok = 0
for i in range(70):
    dst = os.path.join(FRAMES, f"{i:02d}.webp")
    if not os.path.exists(dst):
        try:
            fetch(f"{ROOT}/wp-content/themes/ashish/assets/img/ah/turn-ps/{i:02d}.webp", dst)
            fok += 1
        except Exception:
            print(f"  FRAME MISS {i:02d}.webp")
print(f"frame sprites: {fok} fetched (70 total expected)")
print("mirror complete:", OUT)