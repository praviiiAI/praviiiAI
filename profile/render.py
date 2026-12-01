#!/usr/bin/env python3
"""Renders every profile card into profile/cards/. Edit the CONFIG block, then run it.
STATIC=1 renders the final frame without animation."""
import base64, datetime as dt, io, json, math, os, random, re, urllib.request
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools import subset
from PIL import Image

# ───────────────────────── CONFIG ─────────────────────────
USER = "Praveen2600t"
NAME = "Praveen K"
ROLES = ["AI & Data Science Student", "Machine Learning Learner", "Data Science Enthusiast", "Building an ML Library"]
LOCATION = "Coimbatore, Tamil Nadu, India"
COLLEGE = "B.Tech AI & DS · Sri Ramakrishna Institute of Technology · 2025–2029"
LEARNING = "Learning: LLM internals and ML algorithms from scratch"
# Optional: set PROFILE_EMAIL yourself (GitHub repository variable) to show an Email button.
EMAIL = os.environ.get("PROFILE_EMAIL", "").strip()
LINKEDIN = "https://www.linkedin.com/in/praveen-kathiresan"
CHAT = [
    ("Who are you?", "Praveen, an AI & Data Science student from Coimbatore."),
    ("What do you work with?", "Python, with NumPy, Pandas, Matplotlib and Scikit-learn."),
    ("What are you exploring?", "LLM internals, and ML algorithms built from scratch."),
    ("Open to opportunities?", "Yes! I'm looking for an internship. Say hello."),
]
# Coding profiles: add "LeetCode": {"url": "...", "value": 25, "unit": "solved", "goal": 100}
# Platforms left out are not shown. Then run the script again: the card and button appear.
PLATFORMS = {}
PROJECTS = [
    ("VERIDOC", "VeriDoc 2.0 · SIH 2026 team project", ["AI-powered checks for identity documents,", "with OCR, checksum and image forensics."], "Computer vision", ["OCR", "Verhoeff", "ELA"], f"https://github.com/{USER}/VERIDOC"),
    ("SIMS", "StockPulse · IBM academic team project", ["Smart grocery inventory with stock tracking,", "low-stock alerts and demand prediction."], "Inventory", ["docker", "Compose"], f"https://github.com/{USER}/SIMS"),
    ("LLM from scratch", "Ongoing", ["Exploring how large language models work", "and trying out their core parts."], "In progress", ["LLM", "NLP"], f"https://github.com/{USER}?tab=repositories"),
    ("Custom ML library", "Ongoing", ["Studying ML algorithms from scratch and", "comparing them with Scikit-learn."], "In progress", ["python", "scikitlearn"], f"https://github.com/{USER}?tab=repositories"),
]
# (ring title, accent, tools). A tool is an icons.json key, or plain text drawn as a monogram.
RINGS = [
    ("languages & data", "#FF8A3D", ["python", "c", "cplusplus", "mysql", "numpy", "pandas", "Matplotlib"]),
    ("machine learning & ai", "#FFD45C", ["scikitlearn", "EDA", "Features", "Stats", "Neural Nets", "NLP", "LLM", "Gen AI"]),
    ("tools & platforms", "#8FD694", ["jupyter", "VS Code", "streamlit", "docker", "github", "Excel", "googlesheets", "MATLAB"]),
]
ORBIT = ["python", "scikitlearn", "numpy", "pandas", "jupyter", "docker", "mysql", "github"]
# ──────────────────────────────────────────────────────────

ROOT = Path(__file__).parent
OUT = ROOT / "cards"
OUT.mkdir(exist_ok=True)
STATIC = os.environ.get("STATIC") == "1"
ICONS = json.loads((ROOT / "icons.json").read_text())
BG, LINE, TXT, MUTED = "#0F1012", "#26292E", "#F3EEE6", "#A29C94"
ORANGE, BUTTER, SAGE, BLUSH = "#FF8A3D", "#FFD45C", "#8FD694", "#FF9EB1"
HEAT = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]
SOLID = [ORANGE, BLUSH, SAGE, BUTTER]
FONT_FILES = {"b5": "b500", "b7": "b700", "b8": "b800", "m": "mono"}
FONTS = {k: TTFont(ROOT / "fonts" / f"{v}.woff") for k, v in FONT_FILES.items()}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def width(s, f, size):
    font = FONTS[f]
    cmap, hm = font.getBestCmap(), font["hmtx"]
    return sum(hm[cmap.get(ord(c), ".notdef")][0] for c in s) * size / font["head"].unitsPerEm


class Card:
    def __init__(s, w, h):
        s.w, s.h, s.body, s.css, s.defs, s.used = w, h, [], [], [], {}

    def add(s, x):
        s.body.append(x)

    def text(s, x, y, t, f="b5", size=18, fill=TXT, anchor="start", extra="", fit=None):
        s.used.setdefault(f, set()).update(str(t))
        if fit and width(str(t), f, size) > fit:
            size = size * fit / width(str(t), f, size)
        return f'<text x="{x:.1f}" y="{y:.1f}" class="{f}" font-size="{size:.1f}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(t)}</text>'

    def t(s, *a, **k):
        s.add(s.text(*a, **k))

    def title(s, t, sub="", sample=False):
        s.t(32, 48, t, "b8", 28)
        if sub:
            s.t(32, 74, sub, "m", 14, MUTED)
        if sample:
            s.sample_chip()

    def sample_chip(s, y=20):
        label = "SAMPLE DATA · not real stats"
        w = width(label, "m", 13) + 24
        s.add(f'<rect x="{s.w-w-24:.0f}" y="{y}" width="{w:.0f}" height="28" rx="14" fill="{BLUSH}"/>')
        s.t(s.w - w / 2 - 24, y + 19, label, "m", 13, BG, "middle")

    def save(s, name, frame=True):
        faces = []
        for f, chars in s.used.items():
            font = TTFont(ROOT / "fonts" / f"{FONT_FILES[f]}.woff")
            sub = subset.Subsetter()
            sub.populate(text="".join(sorted(chars)))
            sub.subset(font)
            font.flavor = "woff"
            font.recalcTimestamp = False  # same input gives the same file, so no noisy commits
            buf = io.BytesIO()
            font.save(buf)
            faces.append(f"@font-face{{font-family:'{f}';src:url(data:font/woff;base64,{base64.b64encode(buf.getvalue()).decode()}) format('woff')}}.{f}{{font-family:'{f}',sans-serif}}")
        css = "".join(faces) + "".join(s.css)
        css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        bg = f'<rect x=".5" y=".5" width="{s.w-1}" height="{s.h-1}" rx="18" fill="{BG}" stroke="{LINE}"/>' if frame else ""
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}"><style>{css}</style><defs>{"".join(s.defs)}</defs>{bg}{"".join(s.body)}</svg>'
        if STATIC:
            svg = re.sub(r"<(animate|animateTransform|animateMotion)\b[^>]*?/>", "", svg)
            svg = svg.replace("</style>", "*{animation:none!important}.tile,.scan{opacity:0}[class^='dot']{opacity:0}</style>")
        (OUT / f"{name}.svg").write_text(svg)


def icon(key, x, y, size, fill=None, extra=""):
    d = ICONS[key]
    if not fill:
        r, g, b = (int(d["hex"][i:i + 2], 16) for i in (0, 2, 4))
        if .299 * r + .587 * g + .114 * b > 170:
            r, g, b = (int(v * .6) for v in (r, g, b))
        fill = f"#{r:02x}{g:02x}{b:02x}"
    return f'<path transform="translate({x-size/2:.1f} {y-size/2:.1f}) scale({size/24:.3f})" d="{d["path"]}" fill="{fill}" {extra}/>'


def shade(hexc, k):
    return "#" + "".join(f"{max(0,min(255,int(int(hexc[i:i+2],16)*k))):02x}" for i in (1, 3, 5))


def poly(pts, fill, extra=""):
    return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{fill}" {extra}/>'


# ───────────────────────── DATA ─────────────────────────
def fetch(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "profile-cards", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def gql(query, variables):
    res = json.loads(fetch("https://api.github.com/graphql", json.dumps({"query": query, "variables": variables}).encode(),
                           {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]}))
    if res.get("errors"):
        raise RuntimeError(res["errors"])
    return res["data"]


def live_data():
    u = gql("""query($u:String!){user(login:$u){createdAt followers{totalCount} issues{totalCount} pullRequests{totalCount}
      repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,ISSUE]){totalCount}
      contributionsCollection{contributionYears}}}""", {"u": USER})["user"]
    repos, cursor = [], None
    while True:
        page = gql("""query($u:String!,$c:String){user(login:$u){repositories(first:100,after:$c,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
          totalCount pageInfo{hasNextPage endCursor} nodes{stargazerCount languages(first:20){edges{size node{name color}}}}}}}""",
                   {"u": USER, "c": cursor})["user"]["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    days, commits = {}, 0
    for y in u["contributionsCollection"]["contributionYears"]:
        c = gql("""query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){contributionsCollection(from:$f,to:$t){
          totalCommitContributions contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}""",
                {"u": USER, "f": f"{y}-01-01T00:00:00Z", "t": f"{y}-12-31T23:59:59Z"})["user"]["contributionsCollection"]
        commits += c["totalCommitContributions"]
        for w in c["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
    cal = gql("""query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions
      weeks{contributionDays{date contributionCount}}}}}}""", {"u": USER})["user"]["contributionsCollection"]["contributionCalendar"]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            langs.setdefault(n, [0, e["node"]["color"] or MUTED])[0] += e["size"]
    return dict(sample=False, weeks=[[(d["date"], d["contributionCount"]) for d in w["contributionDays"]] for w in cal["weeks"]],
                year=cal["totalContributions"], days=days, commits=commits, prs=u["pullRequests"]["totalCount"],
                issues=u["issues"]["totalCount"], stars=sum(r["stargazerCount"] for r in repos), followers=u["followers"]["totalCount"],
                repos=page["totalCount"], contributed=u["repositoriesContributedTo"]["totalCount"],
                age=(dt.date.today() - dt.date.fromisoformat(u["createdAt"][:10])).days // 365,
                langs=sorted(((n, v[0], v[1]) for n, v in langs.items()), key=lambda x: -x[1]))


def sample_data():
    rnd = random.Random(26)
    today = dt.date.today()
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7 + 52 * 7)
    flat = [((start + dt.timedelta(i)).isoformat(), rnd.choice([0, 0, 0, 1, 1, 2, 3, 4, 6, 9])) for i in range((today - start).days + 1)]
    return dict(sample=True, weeks=[flat[i:i + 7] for i in range(0, len(flat), 7)], year=sum(c for _, c in flat), days=dict(flat),
                commits=240, prs=12, issues=7, stars=9, followers=11, repos=8, contributed=3, age=1,
                langs=[("Python", 62, "#3572A5"), ("Jupyter Notebook", 22, "#DA5B0B"), ("C++", 9, "#f34b7d"), ("C", 4, "#8a8a8a"), ("Other", 3, MUTED)])


# With a token, an API failure stops the run, so sample numbers are never committed over real ones.
D = live_data() if os.environ.get("GITHUB_TOKEN") else sample_data()


def get_avatar():
    try:
        return Image.open(io.BytesIO(fetch(f"https://avatars.githubusercontent.com/{USER}?s=400"))).convert("RGB").resize((400, 400))
    except Exception as e:
        if os.environ.get("GITHUB_TOKEN"):
            raise
        print("avatar unavailable, using initials placeholder:", e)
        return None


AVATAR = get_avatar()


def avatar_uri():
    b = io.BytesIO()
    AVATAR.save(b, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def get_achievements():
    """Returns (list of (name, tier), is_sample). An empty real list is a valid result."""
    try:
        html = fetch(f"https://github.com/{USER}?tab=achievements").decode()
        found = {}
        parts = re.split(r'alt="Achievement: ', html)[1:]
        for part in parts:
            name = part.split('"', 1)[0]
            tier = re.search(r"achievement-tier-label[^>]*>\s*(x\d)", part[:900])
            found[name] = found.get(name) or (tier[1] if tier else "")
        return list(found.items()), False
    except Exception as e:
        print("achievements unavailable:", e)
        if os.environ.get("GITHUB_TOKEN"):
            return [], False  # never publish sample badges
        return [("Pull Shark", "x2"), ("Quickdraw", ""), ("YOLO", "")], True


ALL = [c for w in D["weeks"] for _, c in w]
PEAK = max(ALL) or 1


def level(c):
    return 0 if c == 0 else min(5, 1 + int(4.99 * c / PEAK))


def nice(d):
    d = dt.date.fromisoformat(d)
    return f"{d.day} {d:%b %Y}"


# ───────────────────────── CARDS ─────────────────────────
def header():
    c = Card(1280, 500)
    cx, cy, R = 250, 250, 105
    c.defs.append(f'<clipPath id="av"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath><linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{ORANGE}"/><stop offset=".5" stop-color="{BUTTER}"/><stop offset="1" stop-color="{SAGE}"/></linearGradient>')
    weekly = [sum(n for _, n in w) for w in D["weeks"]][-52:]
    top = max(weekly) or 1
    for i, v in enumerate(weekly):
        a = i / 52 * 2 * math.pi - math.pi / 2
        r1, r2 = 183, 188 + 28 * v / top
        c.add(f'<path d="M{cx+r1*math.cos(a):.1f} {cy+r1*math.sin(a):.1f}L{cx+r2*math.cos(a):.1f} {cy+r2*math.sin(a):.1f}" stroke="{HEAT[0] if not v else HEAT[min(5,1+int(4.99*v/top))]}" stroke-width="5" stroke-linecap="round"/>')
    c.add(f'<circle cx="{cx}" cy="{cy}" r="150" fill="none" stroke="#3A3D43" stroke-dasharray="4 7"/>')
    tiles = []
    n, size = 24, 2 * R / 24
    small = AVATAR.resize((n, n)) if AVATAR else None
    rnd = random.Random(7)
    for gy in range(n):
        for gx in range(n):
            x, y = cx - R + gx * size, cy - R + gy * size
            if math.hypot(x + size / 2 - cx, y + size / 2 - cy) > R:
                continue
            col = "#%02x%02x%02x" % small.getpixel((gx, gy)) if small else [ORANGE, BUTTER, SAGE, BLUSH][(gx + gy) // 6 % 4]
            tiles.append(f'<rect class="tile" x="{x:.1f}" y="{y:.1f}" width="{size+.4:.1f}" height="{size+.4:.1f}" fill="{col}" style="--dx:{rnd.randint(-70,70)}px;--dy:{rnd.randint(-70,70)}px;--r:{rnd.randint(-180,180)}deg;animation-delay:{rnd.random()*.6:.2f}s"/>')
    c.css.append(".tile{transform-box:fill-box;transform-origin:center;animation:tile 14s ease infinite both}@keyframes tile{0%,94%{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r))}14%,86%{opacity:1;transform:none}}"
                 ".photo{animation:photo 14s infinite both}@keyframes photo{0%,20%{opacity:0}28%,76%{opacity:1}84%,100%{opacity:0}}"
                 ".scan{animation:scan 14s infinite both;opacity:0}@keyframes scan{0%,34%{opacity:0;transform:translateY(0)}36%{opacity:.5}50%{opacity:.5;transform:translateY(250px)}52%,100%{opacity:0}}")
    c.add("".join(tiles))
    if AVATAR:
        c.add(f'<image class="photo" href="{avatar_uri()}" x="{cx-R}" y="{cy-R}" width="{2*R}" height="{2*R}" clip-path="url(#av)"/>')
    else:
        initials = "".join(p[0] for p in NAME.split()[:2])
        c.add(f'<g class="photo"><circle cx="{cx}" cy="{cy}" r="{R}" fill="#1C1E22"/>{c.text(cx, cy+28, initials, "b8", 78, ORANGE, "middle")}</g>')
    c.add(f'<g clip-path="url(#av)"><rect class="scan" x="{cx-R}" y="{cy-R-30}" width="{2*R}" height="22" fill="#fff"/></g>')
    c.add(f'<circle cx="{cx}" cy="{cy}" r="{R+9}" fill="none" stroke="url(#ring)" stroke-width="6" stroke-dasharray="520 40 130 30"><animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="9s" repeatCount="indefinite"/></circle>')
    for i, k in enumerate(ORBIT):
        a = i / len(ORBIT) * 360
        px, py = cx + 150 * math.cos(math.radians(a)), cy + 150 * math.sin(math.radians(a))
        path = ";".join(f"{150*math.cos(math.radians(a+s*15))-150*math.cos(math.radians(a)):.1f} {150*math.sin(math.radians(a+s*15))-150*math.sin(math.radians(a)):.1f}" for s in range(25))
        c.add(f'<g><animateTransform attributeName="transform" type="translate" values="{path}" dur="40s" repeatCount="indefinite"/><circle cx="{px:.1f}" cy="{py:.1f}" r="18" fill="#F3EEE6"/>{icon(k, px, py, 21)}</g>')
    c.add(f'<rect x="334" y="440" width="112" height="30" rx="15" fill="#1C1E22" stroke="{SAGE}"/><circle cx="352" cy="455" r="5" fill="{SAGE}"/>')
    c.t(365, 460, "learning", "m", 13)
    X = 530
    c.t(X, 82, "~/github $ whoami", "m", 17, SAGE)
    c.t(X, 160, NAME, "b8", 70)
    cw = width("M", "m", 25)
    for i, role in enumerate(ROLES):
        w = len(role) * cw
        # one 16s cycle, 4s per role: type, hold, erase
        kt = f"0;{i*.25:.3f};{i*.25+.08:.3f};{i*.25+.21:.3f};{i*.25+.249:.3f};1"
        anim = lambda attr, vals: f'<animate attributeName="{attr}" values="{vals}" keyTimes="{kt}" dur="16s" repeatCount="indefinite"/>'
        c.defs.append(f'<clipPath id="ty{i}"><rect x="{X}" y="180" height="40" width="{w if i==0 else 0:.0f}">{anim("width", f"0;0;{w:.0f};{w:.0f};0;0")}</rect></clipPath>')
        c.add(c.text(X, 208, role, "m", 25, BUTTER, extra=f'clip-path="url(#ty{i})"'))
        if i:
            vis = f'<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;{i*.25:.3f};{i*.25+.25:.3f};1" calcMode="discrete" dur="16s" repeatCount="indefinite"/>'
        else:
            vis = '<animate attributeName="opacity" values="1;0;0" keyTimes="0;0.25;1" calcMode="discrete" dur="16s" repeatCount="indefinite"/>'
        c.add(f'<g opacity="{1 if i==0 else 0}">{vis}<rect x="{X+(w if i==0 else 0)+3:.0f}" y="185" width="13" height="29" fill="{ORANGE}">{anim("x", f"{X+3};{X+3};{X+w+3:.0f};{X+w+3:.0f};{X+3};{X+3}")}</rect></g>')
    glyphs = ['<path d="M0-9a7 7 0 0 1 7 7c0 5-7 11-7 11s-7-6-7-11a7 7 0 0 1 7-7z"/><circle cy="-2" r="2.5"/>',
              '<path d="M-10-3 0-8l10 5-10 5zM-6 0v6q6 4 12 0V0"/>',
              '<path d="M0-5Q-5-9-10-7V7q5-2 10 2 5-4 10-2V-7Q5-9 0-5v14"/>']
    for i, (g, line) in enumerate(zip(glyphs, [LOCATION, COLLEGE, LEARNING])):
        y = 262 + i * 36
        c.add(f'<g transform="translate({X+10} {y-6})" fill="none" stroke="{ORANGE}" stroke-width="2" stroke-linejoin="round">{g}</g>')
        c.t(X + 32, y, line, "b5", 19, MUTED, fit=1280 - X - 70)
    for i, (v, label) in enumerate([(D["followers"], "followers"), (D["stars"], "stars"), (D["repos"], "repos"), (D["year"], "contributions / yr")]):
        x = X + i * 175
        c.add(f'<rect x="{x}" y="378" width="160" height="76" rx="12" fill="#17181C" stroke="{LINE}"/>')
        c.t(x + 16, 415, f"{v:,}", "b8", 30, [ORANGE, BUTTER, SAGE, BLUSH][i])
        c.t(x + 16, 439, label, "m", 12, MUTED)
    if D["sample"]:
        c.sample_chip()
    c.save("header")


def about():
    c = Card(1280, 700)
    c.add(f'<circle cx="64" cy="56" r="28" fill="{ORANGE}"/>')
    if AVATAR:
        c.defs.append('<clipPath id="mini"><circle cx="64" cy="56" r="28"/></clipPath>')
        c.add(f'<image href="{avatar_uri()}" x="36" y="28" width="56" height="56" clip-path="url(#mini)"/>')
    else:
        c.t(64, 65, "PK", "b8", 23, BG, "middle")
    c.add(f'<circle cx="85" cy="76" r="8" fill="{SAGE}" stroke="{BG}" stroke-width="3"/><path d="M0 104H1280" stroke="{LINE}"/>')
    c.t(110, 52, NAME, "b7", 23)
    c.t(110, 76, "online · usually replies in a commit", "m", 13, MUTED)
    msgs = [(m, i) for pair in CHAT for i, m in enumerate(pair)]
    for i, (m, ans) in enumerate(msgs):
        y = 126 + i * 69
        w = width(m, "b5", 20) + 44
        x = 1248 - w if ans else 32
        start = i * 9.5 + 2
        p = lambda v: f"{v:.2f}%"
        c.css.append(f".msg{i}{{animation:msg{i} 22s infinite both}}@keyframes msg{i}{{0%,{p(start+4)}{{opacity:0;transform:translateY(10px)}}{p(start+6)},95%{{opacity:1;transform:none}}99%,100%{{opacity:0}}}}"
                     f".dot{i}{{opacity:0;animation:dot{i} 22s infinite both}}@keyframes dot{i}{{0%,{p(start-.1)}{{opacity:0}}{p(start)},{p(start+4)}{{opacity:1}}{p(start+4.1)},100%{{opacity:0}}}}")
        dx = 1180 if ans else 32
        dots = "".join(f'<circle class="hop" style="animation-delay:{j*.15}s" cx="{dx+20+j*14}" cy="{y+27}" r="4.5" fill="{MUTED}"/>' for j in range(3))
        c.add(f'<g class="dot{i}" opacity="0"><rect x="{dx}" y="{y+5}" width="68" height="44" rx="22" fill="#222429"/>{dots}</g>')
        c.add(f'<g class="msg{i}"><rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="54" rx="22" fill="{ORANGE if ans else "#222429"}"/>{c.text(x+22, y+34, m, "b5", 20, BG if ans else TXT)}</g>')
    c.css.append(".hop{animation:hop .8s infinite}@keyframes hop{50%{transform:translateY(-6px)}}")
    c.save("about")


def stack():
    c = Card(1280, 820)
    total = sum(len(r[2]) for r in RINGS)
    c.title("Tech Stack", f"{total} tools and topics · three rings")
    c.defs.append('<radialGradient id="ball" cx=".35" cy=".3" r=".75"><stop stop-color="#fff"/><stop offset=".6" stop-color="#E6DED0"/><stop offset="1" stop-color="#B7AD9E"/></radialGradient>')
    N = 36
    for ri, (name, col, tools) in enumerate(RINGS):
        cy, rx, ry, tilt = 232 + ri * 225, 520, 62, math.radians([-4, 4, -4][ri])
        c.t(640, cy - 98, name, "m", 15, col, "middle")

        def pos(a):
            x, y = rx * math.cos(a), ry * math.sin(a)
            return 640 + x * math.cos(tilt) - y * math.sin(tilt), cy + x * math.sin(tilt) + y * math.cos(tilt)

        def arc(a0):
            return "M" + "L".join("{:.1f} {:.1f}".format(*pos(a0 + math.pi * k / 40)) for k in range(41))
        back, front = [], []
        for ti, key in enumerate(tools):
            a0 = 2 * math.pi * ti / len(tools) + math.pi / 2
            frames = [a0 + (1 if ri % 2 == 0 else -1) * 2 * math.pi * k / N for k in range(N + 1)]
            tr = ";".join("{:.1f} {:.1f}".format(*pos(a)) for a in frames)
            sc = ";".join(f"{.86+.2*math.sin(a):.3f}" for a in frames)
            if key in ICONS:
                logo = icon(key, 0, -5, 32)
                label = {"cplusplus": "C++", "googlesheets": "Sheets", "scikitlearn": "sklearn"}.get(key, ICONS[key]["title"])
                logo += c.text(0, 24, label, "b7", 10, "#4A4238", "middle", fit=52)
            else:
                logo = c.text(0, 6, key, "b8", 22, "#2A2118", "middle", fit=60)
            ball = f'<ellipse cy="44" rx="26" ry="5" fill="#000" opacity=".45"/><circle r="38" fill="url(#ball)" stroke="#9E9486" stroke-width="1.5"/><ellipse cx="-13" cy="-23" rx="10" ry="5" fill="#fff" opacity=".8" transform="rotate(-30 -13 -23)"/>{logo}'
            for layer, sign in ((back, -1), (front, 1)):
                dim = .62 if sign < 0 else 1
                shown = lambda a: sign * math.sin(a) >= 0
                op = ";".join(str(dim) if shown(a) else "0" for a in frames)
                x0, y0 = pos(a0)
                dur = f'dur="{30+ri*4}s" repeatCount="indefinite"'
                layer.append(f'<g transform="translate({x0:.1f} {y0:.1f})" opacity="{dim if shown(a0) else 0}"><animateTransform attributeName="transform" type="translate" values="{tr}" {dur}/>'
                             f'<animate attributeName="opacity" values="{op}" calcMode="discrete" {dur}/>'
                             f'<g transform="scale({.86+.2*math.sin(a0):.3f})"><animateTransform attributeName="transform" type="scale" values="{sc}" {dur}/>{ball}</g></g>')
        c.add("".join(back))
        c.add(f'<path d="{arc(math.pi)}" fill="none" stroke="{col}" stroke-opacity=".3" stroke-width="2"/><path d="{arc(0)}" fill="none" stroke="{col}" stroke-width="3"/>')
        c.add("".join(front))
    c.save("stack")


def rank():
    score = D["commits"] + D["prs"] * 3 + D["issues"] + D["stars"] * 4 + D["followers"] * 2
    return next((r for r, t in [("S", 5000), ("A+", 2500), ("A", 1200), ("A-", 600), ("B+", 250)] if score >= t), "B")


def stats():
    c = Card(630, 440)
    c.title("GitHub Stats", "all time · bars are log-scaled")
    if D["sample"]:
        c.sample_chip(402)
    items = [("commits", D["commits"]), ("PRs", D["prs"]), ("issues", D["issues"]), ("stars", D["stars"]), ("contrib. to", D["contributed"])]
    top = math.log1p(max(v for _, v in items)) or 1
    for i, (label, v) in enumerate(items):
        x, base, h, col = 38 + i * 77, 360, 14 + 190 * math.log1p(v) / top, [ORANGE, BUTTER, SAGE, BLUSH, ORANGE][i]
        bar = poly([(x, base), (x, base - h), (x + 36, base - h), (x + 36, base)], col) + poly([(x + 36, base), (x + 36, base - h), (x + 52, base - h - 10), (x + 52, base - 10)], shade(col, .65)) + poly([(x, base - h), (x + 16, base - h - 10), (x + 52, base - h - 10), (x + 36, base - h)], shade(col, 1.15))
        c.add(f'<g class="grow" style="animation-delay:{i*.15}s;transform-origin:{x}px {base}px">{bar}</g>')
        c.add(f'<g class="pop" style="animation-delay:{1+i*.15}s">{c.text(x+26, base-h-20, f"{v:,}", "b8", 20, TXT, "middle")}</g>')
        c.t(x + 24, 386, label, "m", 11, MUTED, "middle")
    c.defs.append('<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#FFF0B0"/><stop offset=".45" stop-color="#FFD45C"/><stop offset="1" stop-color="#A66A12"/></linearGradient>')
    coin = f'<circle cx="523" cy="236" r="70" fill="#8A560F"/><circle cx="517" cy="232" r="70" fill="url(#gold)"/><circle cx="517" cy="232" r="55" fill="none" stroke="#9A6614" stroke-width="3"/>{c.text(517, 253, rank(), "b8", 58, "#5A3A06", "middle")}'
    c.add(f'<g class="flip">{coin}</g>')
    c.t(519, 345, "rank", "m", 13, MUTED, "middle")
    c.css.append(".grow{animation:grow 1.1s cubic-bezier(.2,.9,.3,1.2) both}@keyframes grow{from{transform:scaleY(0)}}.pop{animation:pop .5s both}@keyframes pop{from{opacity:0;transform:translateY(10px)}}"
                 ".flip{transform-origin:519px 234px;animation:flip 6s ease-in-out infinite}@keyframes flip{0%,70%{transform:scaleX(1)}80%{transform:scaleX(.04)}90%,100%{transform:scaleX(1)}}")
    c.save("stats")


def languages():
    c = Card(630, 440)
    c.title("Most Used Languages", "share of code by bytes")
    if D["sample"]:
        c.sample_chip(402)
    langs = D["langs"]
    if len(langs) > 6:
        langs = langs[:5] + [("Other", sum(v for _, v, _ in langs[5:]), MUTED)]
    if not langs:
        c.t(315, 240, "No public code yet", "b7", 24, MUTED, "middle")
    total = sum(v for _, v, _ in langs) or 1
    cx, cy, R, r, k, a = 175, 232, 135, 65, .6, -math.pi / 2
    slices = []
    for i, (name, v, col) in enumerate(langs):
        a1 = a + 2 * math.pi * v / total
        steps = [a + (a1 - a) * j / 40 for j in range(41)]
        P = lambda ang, rad, dz=0: (cx + rad * math.cos(ang), cy + rad * k * math.sin(ang) + dz)
        walls = "".join(poly([P(p, R), P(q, R), P(q, R, 26), P(p, R, 26)], shade(col, .6), f'stroke="{shade(col,.6)}" stroke-width=".6"') for p, q in zip(steps, steps[1:]) if math.sin((p + q) / 2) > 0)
        face = poly([P(s, R) for s in steps] + [P(s, r) for s in reversed(steps)], col)
        slices.append((math.sin((a + a1) / 2), f'<g class="drop" style="animation-delay:{i*.18}s"><g class="{"lift" if i==0 else ""}">{walls}{face}</g></g>'))
        a = a1
        y = 140 + i * 40
        c.add(f'<rect x="352" y="{y-13}" width="14" height="14" rx="4" fill="{col}"/>')
        c.t(376, y, name, "b5", 17, fit=150)
        c.t(598, y, f"{100*v/total:.1f}%", "m", 15, MUTED, "end")
    c.add("".join(s for _, s in sorted(slices)))
    c.css.append(".drop{animation:drop .7s cubic-bezier(.3,1.4,.5,1) both}@keyframes drop{from{opacity:0;transform:translateY(-70px)}}.lift{animation:lift 3s 2s ease-in-out infinite}@keyframes lift{50%{transform:translateY(-14px)}}")
    c.save("languages")


def streaks():
    keys = sorted(k for k in D["days"] if k <= dt.date.today().isoformat())
    best, run = (0, None, None), []
    for k in keys:
        run = run + [k] if D["days"][k] else []
        if len(run) > best[0]:
            best = (len(run), run[0], run[-1])
    i = len(keys) - 1
    if i >= 0 and not D["days"][keys[i]]:
        i -= 1  # today is not over yet
    cur = []
    while i >= 0 and D["days"][keys[i]]:
        cur.insert(0, keys[i])
        i -= 1
    active = [k for k in keys if D["days"][k]]
    return sum(D["days"][k] for k in keys), (len(cur), cur[0] if cur else None, cur[-1] if cur else None), best, active[0] if active else None


def streak():
    c = Card(1280, 290)
    total, cur, best, first = streaks()
    span = lambda a, b: f"{nice(a)} – {nice(b)}" if a else "no active streak"
    for x, v, label, sub, col in [(220, total, "Total contributions", f"since {nice(first)}" if first else "no activity yet", SAGE), (1060, best[0], "Longest streak", span(best[1], best[2]), BLUSH)]:
        c.t(x, 140, f"{v:,}", "b8", 64, col, "middle")
        c.t(x, 187, label, "b7", 21, TXT, "middle")
        c.t(x, 217, sub, "m", 13, MUTED, "middle")
    frac = cur[0] / best[0] if best[0] else 0
    L = 2 * math.pi * 68
    c.add(f'<path d="M426 65V245M854 65V245" stroke="{LINE}"/><circle cx="640" cy="132" r="68" fill="none" stroke="{HEAT[0]}" stroke-width="10"/>'
          f'<circle class="ring" cx="640" cy="132" r="68" fill="none" stroke="{ORANGE}" stroke-width="10" stroke-linecap="round" stroke-dasharray="{L*frac:.0f} {L:.0f}" transform="rotate(-90 640 132)"/>'
          f'<circle cx="640" cy="64" r="19" fill="{BG}"/><path class="flame" d="M640 43c3 11 15 15 13 27-1 8-7 12-13 12s-13-5-13-13c0-7 5-11 7-15 1 4 3 6 5 6 3-5 3-11 1-17z" fill="{ORANGE}"/>')
    c.t(640, 150, str(cur[0]), "b8", 52, TXT, "middle")
    c.t(640, 236, "Current streak", "b7", 21, ORANGE, "middle")
    c.t(640, 263, span(cur[1], cur[2]), "m", 13, MUTED, "middle")
    c.css.append(f".flame{{transform-origin:640px 82px;animation:fl .7s ease-in-out infinite alternate}}@keyframes fl{{to{{transform:scale(1.1,.9) skewX(4deg)}}}}.ring{{animation:rg 1.6s ease-out both}}@keyframes rg{{from{{stroke-dasharray:0 {L:.0f}}}}}")
    if D["sample"]:
        c.sample_chip(16)
    c.save("streak")


def tetris():
    c = Card(1280, 390)
    c.title("Contribution Tetris", f"{D['year']:,} contributions in the last year", D["sample"])
    weeks = D["weeks"][-53:]
    step, size, X, Y = 22, 18, 74, 192
    today = dt.date.today().isoformat()
    cells, mask, peak, mark, last_month, last_x = [], [], None, None, "", -99
    for wi, w in enumerate(weeks):
        x = X + wi * step
        month = dt.date.fromisoformat(w[0][0]).strftime("%b")
        if month != last_month and x - last_x > 40:
            c.t(x, Y - 10, month, "m", 11, MUTED)
            last_x = x
        last_month = month
        a = wi / 53 * 40 + 1
        c.css.append(f".c{wi}{{animation:c{wi} 16s infinite both}}@keyframes c{wi}{{0%,{a:.2f}%{{opacity:0;transform:translateY(-34px)}}{a+3:.2f}%{{opacity:1;transform:translateY(3px)}}{a+4.5:.2f}%,{78+wi*.15:.2f}%{{opacity:1;transform:none}}{84+wi*.15:.2f}%,100%{{opacity:0;transform:scale(1.8)}}}}")
        for d, n in w:
            dow = (dt.date.fromisoformat(d).weekday() + 1) % 7
            y = Y + dow * step
            cells.append(f'<rect class="cell c{wi}" x="{x}" y="{y}" width="{size}" height="{size}" rx="4" fill="{HEAT[level(n)]}" style="animation-delay:{(6-dow)*.07:.2f}s"/>')
            mask.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="4" fill="#fff"/>')
            if n and n == max(ALL) and not peak:
                peak = (x + 9, y, n, d)
            if d == today:
                mark = (x, y)
    c.css.append(".cell{transform-box:fill-box;transform-origin:center}")
    for i, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        c.t(30, Y + i * step + 13, label, "m", 11, MUTED)
    c.add("".join(cells))
    c.defs.append(f'<mask id="sq">{"".join(mask)}</mask><linearGradient id="sw"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".45"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    c.add(f'<g mask="url(#sq)"><rect x="-120" y="{Y}" width="110" height="154" fill="url(#sw)"><animate attributeName="x" values="-120;-120;1280;1280" keyTimes="0;.52;.72;1" dur="16s" repeatCount="indefinite"/></rect></g>')
    c.add(f'<path d="M30 112H1252" stroke="#4A4E56" stroke-width="5"/><g class="crane"><rect x="{X-12}" y="102" width="42" height="18" rx="5" fill="{BUTTER}"/><circle cx="{X-2}" cy="107" r="4" fill="#555"/><circle cx="{X+20}" cy="107" r="4" fill="#555"/><path d="M{X+9} 120v22m0 0-10 9v6m10-15 10 9v6" stroke="{MUTED}" stroke-width="2.5" fill="none"/><rect x="{X}" y="150" width="18" height="18" rx="4" fill="{ORANGE}"/></g>')
    c.css.append(f".crane{{animation:crane 16s linear infinite both}}@keyframes crane{{0%,1%{{transform:none}}41%,92%{{transform:translateX({(len(weeks)-1)*step}px)}}100%{{transform:none}}}}")
    # legend sits bottom right; the tooltip is kept to the left of it
    if peak:
        px, py, n, d = peak
        label = f"busiest: {n} on {nice(d)}"
        w = width(label, "m", 12) + 20
        bx = max(12, min(1000 - w, px - w / 2))
        lead = f'<path d="M{px} {py+18}V348L{bx+w/2:.0f} 354" fill="none" stroke="{BUTTER}" stroke-dasharray="3 3"/>'
        c.add(f'<rect x="{px-11}" y="{py-2}" width="22" height="22" rx="6" fill="none" stroke="{BUTTER}" stroke-width="2"/>')
        c.add(f'<g class="tip">{lead}<rect x="{bx:.0f}" y="354" width="{w:.0f}" height="26" rx="8" fill="{BUTTER}"/>{c.text(bx+w/2, 371, label, "m", 12, BG, "middle")}</g>')
        c.css.append(".tip{animation:tip 16s infinite both}@keyframes tip{0%,48%{opacity:0}52%,76%{opacity:1}79%,100%{opacity:0}}")
    c.t(1030, 371, "Less", "m", 11, MUTED)
    for i, h in enumerate(HEAT):
        c.add(f'<rect x="{1068+i*22}" y="358" width="16" height="16" rx="4" fill="{h}"/>')
    c.t(1206, 371, "More", "m", 11, MUTED)
    if mark:
        c.add(f'<rect x="{mark[0]-2}" y="{mark[1]-2}" width="22" height="22" rx="6" fill="none" stroke="{TXT}" stroke-width="2"><animate attributeName="opacity" values="1;.15;1" dur="1.4s" repeatCount="indefinite"/></rect>')
    c.save("tetris")


def activity():
    c = Card(1280, 420)
    c.title("Contribution Activity", "last 60 days", D["sample"])
    last = sorted(k for k in D["days"] if k <= dt.date.today().isoformat())[-60:]
    vals = [D["days"][k] for k in last]
    top = max(vals + [1])
    X, base, dx, dy = 70, 360, 18, -22
    pts = [(X + i * 1110 / max(1, len(vals) - 1), base - 200 * v / top) for i, v in enumerate(vals)]
    for i in range(0, 13):
        c.add(f'<path d="M{X+i*92.5} {base}l{dx*2} {dy*2}" stroke="#33363D"/>')
    for k in range(3):
        c.add(f'<path d="M{X+dx*k} {base+dy*k}h1110" stroke="#33363D"/>')
    c.defs.append(f'<linearGradient id="front" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{ORANGE}" stop-opacity=".95"/><stop offset="1" stop-color="{ORANGE}" stop-opacity=".18"/></linearGradient>')
    shapes = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        h = (base - (y0 + y1) / 2) / 200
        col = "#%02x%02x%02x" % tuple(int(a + (b - a) * h) for a, b in zip((255, 212, 92), (255, 138, 61)))
        shapes.append(poly([(x0, y0), (x1, y1), (x1 + dx, y1 + dy), (x0 + dx, y0 + dy)], col, f'stroke="{col}" stroke-width=".5"'))
    shapes.append(poly([(X, base)] + pts + [(pts[-1][0], base)], "url(#front)"))
    d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    c.add(f'<g class="rise">{"".join(shapes)}<path d="{d}" fill="none" stroke="{TXT}" stroke-width="1.5"/><circle r="6" fill="{TXT}"><animateMotion path="{d}" dur="9s" repeatCount="indefinite"/></circle></g>')
    c.css.append(f".rise{{transform-origin:0 {base}px;animation:rise 1.6s cubic-bezier(.2,.9,.3,1.15) both}}@keyframes rise{{from{{transform:scaleY(0)}}}}")
    if max(vals):
        i = vals.index(max(vals))
        px, py = pts[i]
        label = f"peak {vals[i]} · {nice(last[i])}"
        w = width(label, "m", 12) + 20
        bx = max(20, min(1260 - w, px - w / 2))
        c.add(f'<rect x="{bx:.0f}" y="{py-62:.0f}" width="{w:.0f}" height="26" rx="8" fill="{BUTTER}"/><path d="M{px} {py-36}V{py-24}" stroke="{BUTTER}" stroke-width="2"/>')
        c.t(bx + w / 2, py - 45, label, "m", 12, BG, "middle")
    c.t(X, 393, nice(last[0]), "m", 12, MUTED)
    c.t(X + 1110, 393, nice(last[-1]), "m", 12, MUTED, "end")
    c.save("activity")


def trophies():
    c = Card(1280, 410)
    c.title("Trophy Cabinet", "ranked automatically: bronze → silver → gold", D["sample"])
    items = [("Commits", D["commits"], 200, 1000), ("Stars", D["stars"], 20, 100), ("Pull Requests", D["prs"], 20, 100), ("Repos", D["repos"], 15, 40), ("Followers", D["followers"], 20, 100), ("Issues", D["issues"], 15, 60), ("Years", D["age"], 2, 5)]
    metals = {"bronze": ("#7A441C", "#E7A266"), "silver": ("#6F767E", "#F1F4F7"), "gold": ("#9A6614", "#FFE58A")}
    for i, (label, v, s, g) in enumerate(items):
        x = 100 + i * 180
        tier = "gold" if v >= g else "silver" if v >= s else "bronze"
        goal = s if tier == "bronze" else g
        frac = min(1, v / goal)
        dark, light = metals[tier]
        c.defs.append(f'<linearGradient id="m{i}" x1="0" y1="0" x2="1" y2="0" spreadMethod="reflect"><stop stop-color="{dark}"/><stop offset=".5" stop-color="{light}"/><stop offset="1" stop-color="{dark}"/><animate attributeName="x1" values="0;2" dur="5s" repeatCount="indefinite"/><animate attributeName="x2" values="1;3" dur="5s" repeatCount="indefinite"/></linearGradient>')
        c.add(poly([(x - 18, 90), (x + 18, 90), (x + 70, 285), (x - 70, 285)], "#fff", 'opacity=".035"'))
        cup = (f'<path d="M{x-38} 122h76q-2 54-27 66l-3 22h14l8 22h-60l8-22h14l-3-22q-25-12-27-66z" fill="url(#m{i})"/>'
               f'<path d="M{x-37} 134q-24 0-18 20t28 23M{x+37} 134q24 0 18 20t-28 23" fill="none" stroke="url(#m{i})" stroke-width="7"/><ellipse cx="{x}" cy="122" rx="38" ry="7" fill="{light}"/>')
        c.add(f'<g class="float" style="animation-delay:{-i*.4}s">{cup}{c.text(x, 164, {"bronze": "III", "silver": "II", "gold": "I"}[tier], "b8", 26, "#2A1C08", "middle")}</g>')
        c.add(f'<path d="M{x-52} 262v16c0 18 104 18 104 0v-16" fill="#25272D"/><ellipse cx="{x}" cy="262" rx="52" ry="11" fill="#3A3D45"/>')
        c.t(x, 320, f"{v:,}", "b8", 26, TXT, "middle")
        c.t(x, 343, label, "m", 12, MUTED, "middle")
        c.add(f'<rect x="{x-55}" y="356" width="110" height="7" rx="3.5" fill="{HEAT[0]}"/><rect x="{x-55}" y="356" width="{110*frac:.0f}" height="7" rx="3.5" fill="{light}"/>')
        c.t(x, 386, "max tier" if tier == "gold" else f"next at {goal}", "m", 11, MUTED, "middle")
    c.css.append(".float{animation:fl 3s ease-in-out infinite}@keyframes fl{50%{transform:translateY(-9px)}}")
    c.save("trophies")


def achievements():
    c = Card(1280, 320)
    items, sample = get_achievements()
    c.title("GitHub Achievements", "from the public profile", sample)
    glyphs = ['<path d="M-24 10Q-6-34 18-24Q6-8 26 10Z"/>', '<path d="M6-32-18 6H-2L-8 32 20-8H3Z"/>', '<path d="M0-30 9-9 31-8 14 7 20 29 0 16-20 29-14 7-31-8-9-9Z"/>', '<circle r="22"/><path d="M-9 0 -2 8 12-9" fill="none" stroke="#F3EEE6" stroke-width="6"/>']
    items = items[:7]
    if not items:
        c.t(640, 195, "No badges to show yet. Keep committing.", "b7", 28, MUTED, "middle")
    gap = 1200 / max(len(items), 1)
    for i, (name, tier) in enumerate(items):
        x, y, col = 40 + gap * (i + .5), 170, SOLID[i % 4]
        hexp = [(x + 64 * math.cos(math.pi / 3 * k - math.pi / 2), y + 64 * math.sin(math.pi / 3 * k - math.pi / 2)) for k in range(6)]
        g = poly(hexp, col, f'stroke="{shade(col,.6)}" stroke-width="7" stroke-linejoin="round"') + f'<g transform="translate({x:.0f} {y})" fill="{BG}">{glyphs[i%4]}</g>'
        if tier:
            g += f'<rect x="{x+26:.0f}" y="{y+30}" width="40" height="24" rx="12" fill="{TXT}"/>' + c.text(x + 46, y + 47, tier, "m", 13, BG, "middle")
        c.add(f'<g class="spin" style="transform-origin:{x:.0f}px {y}px;animation-delay:{i*.2}s"><g class="flip" style="transform-origin:{x:.0f}px {y}px;animation-delay:{3+i*1.3}s">{g}</g></g>')
        c.t(x, 280, name, "b7", 18, TXT, "middle", fit=gap - 12)
    c.css.append(".spin{animation:sp 1s both}@keyframes sp{from{opacity:0;transform:rotate(-360deg) scale(0)}}.flip{animation:fp 8s infinite}@keyframes fp{0%,86%,100%{transform:scaleX(1)}93%{transform:scaleX(.05)}}")
    c.save("achievements")


def platforms():
    if not PLATFORMS:
        return
    c = Card(1280, 270)
    c.title("Competitive Programming")
    n = len(PLATFORMS)
    w = (1216 - 16 * (n - 1)) / n
    for i, (name, p) in enumerate(PLATFORMS.items()):
        x, col = 32 + i * (w + 16), SOLID[i % 4]
        c.defs.append(f'<clipPath id="p{i}"><rect x="{x}" y="80" width="{w}" height="160" rx="14"/></clipPath>')
        mark = icon(name.lower(), x + w - 45, 180, 150, BG, 'opacity=".12"')
        g = f'<rect x="{x}" y="80" width="{w}" height="160" rx="14" fill="{col}"/><g clip-path="url(#p{i})">{mark}<g transform="skewX(-12)"><rect class="shine" x="{x-80}" y="60" width="40" height="220" fill="#fff" opacity=".35"/></g></g>'
        g += c.text(x + 20, 115, name, "b7", 21, BG, fit=w - 40) + c.text(x + 20, 175, str(p["value"]), "b8", 46, BG) + c.text(x + 20, 198, p["unit"], "m", 13, BG)
        g += f'<rect x="{x+20}" y="214" width="{w-40}" height="7" rx="3" fill="#000" opacity=".2"/><rect x="{x+20}" y="214" width="{(w-40)*min(1,p["value"]/p["goal"]):.0f}" height="7" rx="3" fill="{BG}"/>'
        c.add(f'<g class="float" style="animation-delay:{-i*.5}s">{g}</g>')
    c.css.append(f".float{{animation:f 3.5s ease-in-out infinite}}@keyframes f{{50%{{transform:translateY(-6px)}}}}.shine{{animation:s 5s infinite}}@keyframes s{{0%,60%{{transform:none}}100%{{transform:translateX({w+200:.0f}px)}}}}")
    c.save("platforms")


def projects():
    for i, (repo, sub, lines, pill, chips, _) in enumerate(PROJECTS):
        c = Card(630, 260)
        col = SOLID[i]
        c.add(f'<rect width="630" height="260" rx="18" fill="{col}"/>')
        c.defs.append('<clipPath id="k"><rect width="630" height="260" rx="18"/></clipPath>')
        c.t(30, 52, repo, "b8", 30, BG, fit=470)
        c.add(f'<rect x="522" y="28" width="78" height="28" rx="14" fill="none" stroke="{BG}" stroke-width="1.5"/>')
        c.t(561, 47, "Public" if i < 2 else "WIP", "m", 13, BG, "middle")
        c.t(30, 84, sub, "m", 13, BG)
        for j, line in enumerate(lines):
            c.t(30, 125 + j * 30, line, "b5", 21, BG, fit=570)
        w = width(pill, "m", 13) + 40
        c.add(f'<rect x="30" y="199" width="{w:.0f}" height="32" rx="16" fill="{BG}"/><circle cx="46" cy="215" r="5" fill="{col}"/>')
        c.t(58, 220, pill, "m", 13)
        x = 30 + w + 12
        for key in chips:
            label = ICONS[key]["title"] if key in ICONS else key
            w = width(label, "m", 13) + (44 if key in ICONS else 24)
            c.add(f'<rect x="{x:.0f}" y="199" width="{w:.0f}" height="32" rx="8" fill="#000" fill-opacity=".08" stroke="{BG}" stroke-opacity=".35"/>')
            if key in ICONS:
                c.add(icon(key, x + 18, 215, 16, BG))
            c.t(x + (32 if key in ICONS else 12), 220, label, "m", 13, BG)
            x += w + 8
        c.add('<g clip-path="url(#k)"><g transform="skewX(-14)"><rect class="shine" x="-120" y="-20" width="50" height="320" fill="#fff" opacity=".22"/></g></g>')
        c.css.append(f".shine{{animation:s 6s {i*.8}s infinite}}@keyframes s{{0%,65%{{transform:none}}100%{{transform:translateX(900px)}}}}")
        c.save(f"project{i+1}", frame=False)


def link_list():
    links = [("email", "Email", f"mailto:{EMAIL}", "gmail")] if EMAIL else []
    links += [("linkedin", "LinkedIn", LINKEDIN, None), ("github", "GitHub", f"https://github.com/{USER}", "github"),
              ("veridoc", "VeriDoc", PROJECTS[0][5], "github"), ("sims", "StockPulse", PROJECTS[1][5], "github")]
    return links + [(n.lower(), n, p["url"], n.lower()) for n, p in PLATFORMS.items()]


def buttons():
    for i, (key, label, _, logo) in enumerate(link_list()):
        c = Card(170, 70)
        col = SOLID[i % 4]
        size = min(17, 17 * 112 / width(label, "b7", 17))
        w = width(label, "b7", size)
        x = (170 - w - 30) / 2
        if logo:
            c.add(icon(logo, x + 11, 32, 21, TXT))
        else:
            c.add(f'<rect x="{x:.0f}" y="21" width="22" height="22" rx="4" fill="{TXT}"/>')
            c.t(x + 11, 38, "in", "b8", 15, BG, "middle")
        c.t(x + 30, 38, label, "b7", size)
        c.add(f'<rect class="glow" x="35" y="55" width="100" height="8" rx="4" fill="{col}" opacity=".25"/><rect x="45" y="58" width="80" height="3" rx="1.5" fill="{col}"/>')
        c.css.append(".glow{animation:g 2.4s ease-in-out infinite}@keyframes g{50%{opacity:.6}}")
        c.save(f"btn-{key}")


def footer():
    c = Card(1280, 100)
    msg = "Thanks for stopping by — let's build something that scales."
    w = width(msg, "m", 24)
    x = (1280 - w) / 2
    times = 'keyTimes="0;.45;.92;1" dur="10s" repeatCount="indefinite"'
    c.defs.append(f'<clipPath id="f"><rect x="{x:.0f}" y="25" height="50" width="{w+2:.0f}"><animate attributeName="width" values="0;{w+2:.0f};{w+2:.0f};0" {times}/></rect></clipPath>')
    c.add(c.text(x, 59, msg, "m", 24, TXT, extra='clip-path="url(#f)"'))
    c.add(f'<rect x="{x+w+5:.0f}" y="36" width="12" height="29" fill="{ORANGE}"><animate attributeName="x" values="{x:.0f};{x+w+5:.0f};{x+w+5:.0f};{x:.0f}" {times}/></rect>')
    c.save("footer")


def readme():
    def img(name, alt, w="100%"):
        return f'<img src="profile/cards/{name}.svg" width="{w}" alt="{esc(alt)}">'

    def block(*items):
        return '<p align="center">\n  ' + "\n  ".join(items) + "\n</p>\n"
    parts = [block(img("header", f"{NAME} · {ROLES[0]}")),
             block(f'<img src="https://komarev.com/ghpvc/?username={USER}&amp;color=FF8A3D&amp;style=flat-square&amp;label=profile+views" alt="Profile views">'),
             block(img("about", "About me: " + " ".join(a for _, a in CHAT))),
             block(img("stack", "Tech stack: " + ", ".join(ICONS[t]["title"] if t in ICONS else t for r in RINGS for t in r[2]))),
             block(img("stats", "GitHub stats", "49%"), img("languages", "Most used languages", "49%"))]
    parts += [block(img(n, a)) for n, a in [("streak", "Contribution streak"), ("tetris", "Contribution Tetris"), ("activity", "Activity in the last 60 days"), ("trophies", "Trophy cabinet"), ("achievements", "GitHub achievements")]]
    if PLATFORMS:
        parts.append(block(img("platforms", "Competitive programming")))
    cards = [f'<a href="{p[5]}">{img(f"project{i+1}", p[0] + ": " + " ".join(p[2]), "49%")}</a>' for i, p in enumerate(PROJECTS)]
    parts += [block(*cards[:2]), block(*cards[2:])]
    parts.append(block(*[f'<a href="{url}">{img("btn-"+k, label, "13.4%")}</a>' for k, label, url, _ in link_list()]))
    parts.append(block(img("footer", "Thanks for stopping by")))
    (ROOT.parent / "README.md").write_text("\n".join(parts))


for old in OUT.glob("*.svg"):
    old.unlink()
for fn in (header, about, stack, stats, languages, streak, tetris, activity, trophies, achievements, platforms, projects, buttons, footer, readme):
    fn()
print("done:", len(list(OUT.glob("*.svg"))), "cards ·", "SAMPLE DATA" if D["sample"] else "live data")
