"""Identity + geo customization pass: Ashish Tewari -> Chris Mutua.

Order matters: longest/most-specific patterns first, generic last.
Runs over every site/**/*.html, plus site.webmanifest, llms.txt, robots.txt.
"""
import glob, json, os, re, shutil

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root (script lives in scripts/)
SITE = os.path.join(HERE, "site")

# (old, new) — applied in order
REPL = [
    # 1. JSON-LD areaServed (add Kenya, Africa, Asia; keep all existing)
    ('"areaServed":["United States","United Kingdom","Europe","Middle East","India"]',
     '"areaServed":["Kenya","Africa","United States","United Kingdom","Europe","Middle East","Asia","India"]'),
    # 2. FAQ answer variant (has "and beyond")
    ("the United States, United Kingdom, Europe, the Middle East and beyond",
     "Kenya, Africa, the United States, the United Kingdom, Europe, the Middle East, Asia and beyond"),
    # 3. Generic geographic phrase (intro / about / services / meta descriptions)
    ("the United States, United Kingdom, Europe and the Middle East",
     "Kenya, Africa, the United States, the United Kingdom, Europe, the Middle East and Asia"),
    # 4. Hero trust badge: four countries -> four continents (Kenya/Asia make continents accurate)
    ("teams in four countries", "teams on four continents"),
    # 4b. llms.txt location line (origin owner was Noida-based; Chris is Nairobi-based)
    ("based in Noida, India", "based in Nairobi, Kenya"),
    # 4b2. llms.txt "Location:" bullet (different phrasing 4b misses)
    ("Location: Noida, India", "Location: Nairobi, Kenya"),
    # 4c. llms.txt stats line (origin-era "45 websites are live" -> verified case-study count)
    ("45 websites are live, built on Astro (18), Wix Studio (13), WordPress (5), Shopify (3), Custom code (3), Framer (2), Next.js (1), plus 1 UI/UX case study.",
     "The portfolio documents 47 project case studies across website design and redesign, e-commerce, brand and motion work."),
    # 5. Full name
    ("Ashish Tewari", "Chris Mutua"),
    # 6. CV download attribute (file path stays until Chris's CV replaces it)
    ('download="Ashish-Tewari-CV.pdf"', 'download="Chris-Mutua-CV.pdf"'),
    # 7. Identity regexes (word-boundary; lowercase 'ashishtewari.in' domain + asset paths untouched)
    (r"\bTewari\b", "Mutua"),
    (r"\bAshish\b", "Chris"),
    # 8. Email
    ("asho98375@gmail.com", "mutuachris02@gmail.com"),
    # 9. LinkedIn (exact URL from task, trailing hyphen preserved)
    ("https://www.linkedin.com/in/ashishtewari02/", "https://www.linkedin.com/in/chris-mutua-"),
]

def apply(text):
    counts = {}
    for old, new in REPL:
        if old.startswith("\\b") or old.startswith(r"\b"):
            text, n = re.subn(old, new, text)
        else:
            n = text.count(old)
            text = text.replace(old, new)
        counts[old[:44]] = n
    return text, counts

total = {}
files = sorted(glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True))
files += [os.path.join(SITE, "wp-content", "themes", "ashish", "assets", "site.webmanifest")]
for f in files:
    t = open(f, encoding="utf-8").read()
    t2, c = apply(t)
    if t2 != t:
        open(f, "w", encoding="utf-8", newline="").write(t2)
    for k, v in c.items():
        total[k] = total.get(k, 0) + v
print(f"processed {len(files)} files")
for k, v in total.items():
    print(f"  {v:5d}  {k}")

# llms.txt + robots.txt into site/ (AI layer, same replacements)
_CFG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site_config.json")
with open(_CFG_PATH, encoding="utf-8") as _f:
    CFG = json.load(_f) if os.path.exists(_CFG_PATH) else {}
_RAW = CFG.get("raw_dir") or os.environ.get("RE_RAW_DIR") or ""
if not _RAW:
    raise SystemExit("site_config.json: set raw_dir to the mirror cache from the reverse-engineering pass")
src = os.path.join(_RAW, "llms.txt")
t = open(src, encoding="utf-8").read()
t2, _ = apply(t)
open(os.path.join(SITE, "llms.txt"), "w", encoding="utf-8", newline="\n").write(t2)
rt = "https://ashishtewari.in/robots.txt"
import urllib.request
open(os.path.join(SITE, "robots.txt"), "w", encoding="utf-8", newline="\n").write(
    urllib.request.urlopen(rt).read().decode())
print("wrote site/llms.txt (name-replaced) + site/robots.txt")

# --- verification ---
all_html = sorted(glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True))
blob = "".join(open(f, encoding="utf-8").read() for f in all_html)
checks = {
    "Ashish Tewari (want 0)": len(re.findall(r"Ashish Tewari", blob)),
    r"\bAshish\b (want 0)": len(re.findall(r"\bAshish\b", blob)),
    r"\bTewari\b (want 0)": len(re.findall(r"\bTewari\b", blob)),
    "asho98375 (want 0)": blob.count("asho98375"),
    "linkedin ashishtewari02 (want 0)": blob.count("ashishtewari02"),
    "Chris Mutua (want ~500)": blob.count("Chris Mutua"),
    "mutuachris02@ (want ~400)": blob.count("mutuachris02@gmail.com"),
    "chris-mutua- LinkedIn (want 110)": blob.count("linkedin.com/in/chris-mutua-"),
    "Kenya (want >0)": blob.count("Kenya"),
    "Africa (want >0)": blob.count("Africa"),
    "four continents (want 1)": blob.count("four continents"),
    "ashishtewari.in domain kept (want >0)": blob.count("ashishtewari.in"),
    "themes/ashish asset paths kept (want >0)": blob.count("themes/ashish/"),
}
print("--- VERIFY ---")
for k, v in checks.items():
    print(f"  {v:5d}  {k}")