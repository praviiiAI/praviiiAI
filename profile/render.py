#!/usr/bin/env python3
"""Animated GitHub profile README cards.

Writes every card into profile/cards/. Pure SVG: inline <style> (CSS keyframes) + SMIL,
fonts subset with fontTools and embedded as base64 WOFF, no JavaScript.
  GITHUB_TOKEN=... python profile/render.py     # live data
  python profile/render.py                       # labelled sample data
  STATIC=1 python profile/render.py              # final-frame stills (no animation)
"""
import base64, datetime as dt, io, json, math, os, random, re, sys, urllib.request
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools import subset
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ["CARDS_DIR"]) if os.environ.get("CARDS_DIR") else ROOT / "cards"
CFG = json.loads((ROOT / "config.json").read_text())
ICONS = json.loads((ROOT / "icons.json").read_text())
STATIC = os.environ.get("STATIC") == "1"
USER = CFG["username"]

BG, BORDER, TEXT, MUTED = "#0F1012", "#26292E", "#F3EEE6", "#A29C94"
TANG, BUTTER, SAGE, BLUSH = "#FF8A3D", "#FFD45C", "#8FD694", "#FF9EB1"
HEAT = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]
DARK = "#14110E"
FW, HW = 1280, 630

def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

# ------------------------------------------------------------------ fonts
class Font:
    def __init__(self, key, file, family, weight):
        self.key, self.file, self.family, self.weight = key, ROOT / "fonts" / file, family, weight
        self.tt = TTFont(self.file)
        self.upm = self.tt["head"].unitsPerEm
        self.cmap = self.tt.getBestCmap()
        self.hmtx = self.tt["hmtx"]
        self._cache = {}
    def width(self, s, size, ls=0.0):
        w = 0
        for ch in s:
            g = self.cmap.get(ord(ch))
            w += self.hmtx[g][0] if g else self.upm * 0.5
        return w / self.upm * size + ls * len(s)
    def b64(self, chars):
        key = "".join(sorted(chars))
        if key not in self._cache:
            opts = subset.Options(); opts.flavor = "woff"; opts.layout_features = ["kern", "liga"]
            opts.notdef_outline = True; opts.name_IDs = []; opts.hinting = False
            f = TTFont(self.file)
            sub = subset.Subsetter(opts); sub.populate(text=key + " "); sub.subset(f)
            buf = io.BytesIO(); f.flavor = "woff"; f.save(buf)
            self._cache[key] = base64.b64encode(buf.getvalue()).decode()
        return self._cache[key]

FONTS = {
    "b5": Font("b5", "bricolage-grotesque-latin-500-normal.woff", "BG", 500),
    "b7": Font("b7", "bricolage-grotesque-latin-700-normal.woff", "BG", 700),
    "b8": Font("b8", "bricolage-grotesque-latin-800-normal.woff", "BG", 800),
    "m":  Font("m",  "fragment-mono-latin-400-normal.woff", "FM", 400),
}
STACK = {"b5": "'BG',system-ui,sans-serif", "b7": "'BG',system-ui,sans-serif", "b8": "'BG',system-ui,sans-serif",
         "m": "'FM',ui-monospace,monospace"}

def wrap(text, f, size, maxw):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if FONTS[f].width(t, size) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = word
    if cur: lines.append(cur)
    return lines

def fit(text, f, size, maxw):
    w = FONTS[f].width(text, size)
    return size if w <= maxw else size * maxw / w

# ------------------------------------------------------------------ svg card builder
def smil(s):
    return "" if STATIC else s

class Card:
    def __init__(self, name, w, h, bg=BG, border=True, radius=18, sample=False):
        self.name, self.w, self.h, self.bg, self.border, self.r = name, w, h, bg, border, radius
        self.defs, self.body, self.css, self.chars, self.sample = [], [], [], {}, sample
    def add(self, s): self.body.append(s)
    def d(self, s): self.defs.append(s)
    def anim(self, s): self.css.append(s)
    def text(self, x, y, t, f="b5", size=16, fill=TEXT, anchor="start", cls="", extra="", ls=0):
        self.chars.setdefault(f, set()).update(t)
        c = f' class="{cls}"' if cls else ""
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        l = f' letter-spacing="{ls}"' if ls else ""
        return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{STACK[f]}" font-weight="{FONTS[f].weight}" '
                f'font-size="{size:.1f}" fill="{fill}"{a}{l}{c} {extra}>{esc(t)}</text>')
    def sample_tag(self):
        if self.sample:
            self.add(self.text(self.w - 22, 30, "sample data", "m", 11, MUTED, "end"))
    def svg(self):
        faces = ""
        for k, cs in self.chars.items():
            F = FONTS[k]
            faces += (f"@font-face{{font-family:'{F.family}';font-weight:{F.weight};"
                      f"src:url(data:font/woff;base64,{F.b64(cs)}) format('woff');}}")
        anim = "" if STATIC else "".join(self.css) + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        clip = f'<clipPath id="card"><rect width="{self.w}" height="{self.h}" rx="{self.r}"/></clipPath>'
        bg = ""
        if self.bg:
            bg = (f'<rect x=".5" y=".5" width="{self.w-1}" height="{self.h-1}" rx="{self.r}" fill="{self.bg}"'
                  + (f' stroke="{BORDER}"' if self.border else "") + "/>")
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{esc(self.name)}">'
                f'<defs>{clip}{"".join(self.defs)}</defs><style>{faces}text{{font-kerning:normal}}{anim}</style>'
                f'{bg}<g clip-path="url(#card)">{"".join(self.body)}</g></svg>')
    def save(self):
        OUT.mkdir(parents=True, exist_ok=True)
        data = self.svg()
        (OUT / f"{self.name}.svg").write_text(data, encoding="utf-8")
        print(f"  {self.name}.svg  {len(data)/1024:.0f} KB")

def icon(slug, cx, cy, size, fill=None, darken=True, extra=""):
    ic = ICONS[slug]; col = fill or "#" + ic["h"]
    if fill is None and darken: col = fix_light(col)
    k = size / 24
    return f'<path d="{ic["p"]}" fill="{col}" transform="translate({cx-12*k:.2f} {cy-12*k:.2f}) scale({k:.4f})" {extra}/>'

def hex2rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
def fix_light(h):
    r, g, b = hex2rgb(h); lum = (0.299*r + 0.587*g + 0.114*b) / 255
    if lum > 0.72:
        k = 0.55; r, g, b = int(r*k), int(g*k), int(b*k)
    return "#%02X%02X%02X" % (r, g, b)
def shade(h, k):
    r, g, b = hex2rgb(h)
    if k >= 0: r, g, b = [int(c + (255-c)*k) for c in (r, g, b)]
    else: r, g, b = [int(c*(1+k)) for c in (r, g, b)]
    return "#%02X%02X%02X" % (r, g, b)
def mix(h1, h2, t):
    a, b = hex2rgb(h1), hex2rgb(h2)
    return "#%02X%02X%02X" % tuple(int(a[i] + (b[i]-a[i])*t) for i in range(3))

# ------------------------------------------------------------------ data
def http(url, data=None, headers=None, timeout=20):
    req = urllib.request.Request(url, data=data, headers=headers or {"User-Agent": "profile-cards"})
    with urllib.request.urlopen(req, timeout=timeout) as r: return r.read()

def gql(query, variables, token):
    body = json.dumps({"query": query, "variables": variables}).encode()
    raw = http("https://api.github.com/graphql", body,
               {"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-cards"})
    j = json.loads(raw)
    if "errors" in j and not j.get("data"): raise RuntimeError(j["errors"])
    return j["data"]

Q_MAIN = """query($login:String!){ user(login:$login){ name createdAt followers{totalCount}
 repositories(ownerAffiliations:OWNER,isFork:false,first:100,orderBy:{field:STARGAZERS,direction:DESC}){totalCount
   nodes{name stargazerCount primaryLanguage{name} languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
 pullRequests{totalCount} issues{totalCount}
 repositoriesContributedTo(first:1,contributionTypes:[COMMIT,ISSUE,PULL_REQUEST,REPOSITORY]){totalCount}
 contributionsCollection{totalCommitContributions restrictedContributionsCount
   contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
Q_COMMITS = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
 contributionsCollection(from:$from,to:$to){totalCommitContributions restrictedContributionsCount}}}"""

LANG_COLORS = {"Python": "#3572A5", "Jupyter Notebook": "#DA5B0B", "C++": "#f34b7d", "C": "#8a8a8a", "HTML": "#e34c26",
               "JavaScript": "#f1e05a", "CSS": "#8a5cf6", "Java": "#b07219", "Shell": "#89e051", "TypeScript": "#3178c6"}

def sample_data():
    rnd = random.Random(26)
    today = dt.date.today(); start = today - dt.timedelta(days=370)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)       # align to Sunday
    days, d = [], start
    while d <= today:
        wk = d.weekday() < 5
        base = rnd.random()
        n = 0 if base < (0.45 if wk else 0.7) else int(rnd.expovariate(1/ (3.2 if wk else 1.8))) + 1
        if (d - start).days > 200 and rnd.random() < 0.12: n += rnd.randint(4, 9)
        days.append((d.isoformat(), min(n, 14))); d += dt.timedelta(days=1)
    for i in range(1, 7): days[-i] = (days[-i][0], max(days[-i][1], 1 + i % 3))   # a live-looking current streak
    langs = {"Python": 61, "Jupyter Notebook": 18, "C++": 9, "C": 6, "HTML": 4, "Other": 2}
    return dict(sample=True, name=CFG["name"], created=CFG["joined_fallback"], followers=7, stars=4, repos=9, prs=6,
                issues=3, commits=214, contributed=3, days=days, langs=langs,
                total=sum(n for _, n in days), pinned_langs={})

def live_data(token):
    u = gql(Q_MAIN, {"login": USER}, token)["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [(x["date"], x["contributionCount"]) for w in cal["weeks"] for x in w["contributionDays"]]
    created = u["createdAt"][:10]; langs = {}; stars = 0
    for r in u["repositories"]["nodes"]:
        stars += r["stargazerCount"]
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
            LANG_COLORS.setdefault(e["node"]["name"], e["node"]["color"] or "#8a8a8a")
    commits = 0
    for y in range(int(created[:4]), dt.date.today().year + 1):
        try:
            c = gql(Q_COMMITS, {"login": USER, "from": f"{y}-01-01T00:00:00Z", "to": f"{y}-12-31T23:59:59Z"}, token)
            cc = c["user"]["contributionsCollection"]
            commits += cc["totalCommitContributions"] + cc["restrictedContributionsCount"]
        except Exception as e: print("  commits", y, e)
    pinned = {}
    for p in CFG["projects"]:
        if p.get("repo"):
            try:
                r = gql("query($o:String!,$n:String!){repository(owner:$o,name:$n){primaryLanguage{name color}}}",
                        {"o": USER, "n": p["repo"]}, token)["repository"]
                if r and r["primaryLanguage"]: pinned[p["repo"]] = (r["primaryLanguage"]["name"], r["primaryLanguage"]["color"] or "#8a8a8a")
            except Exception as e: print("  repo", p["repo"], e)
    return dict(sample=False, name=u["name"] or CFG["name"], created=created, followers=u["followers"]["totalCount"],
                stars=stars, repos=u["repositories"]["totalCount"], prs=u["pullRequests"]["totalCount"],
                issues=u["issues"]["totalCount"], commits=commits,
                contributed=u["repositoriesContributedTo"]["totalCount"], days=days, langs=langs,
                total=cal["totalContributions"], pinned_langs=pinned)

def get_data():
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        try: return live_data(tok)
        except Exception as e: print("! live data failed, using sample data:", e)
    else: print("! no GITHUB_TOKEN, using labelled sample data")
    return sample_data()

def get_achievements():
    try:
        html = http(f"https://github.com/{USER}?tab=achievements", timeout=15).decode("utf-8", "ignore")
        out = []
        for m in re.finditer(r'Achievement:\s*([^"<]+)', html):
            name = m.group(1).strip()
            if name in [o[0] for o in out]: continue
            tier = re.search(r'achievement-tier-label[^>]*>\s*x(\d+)', html[m.end():m.end() + 900])
            out.append((name, int(tier.group(1)) if tier else 1))
        if out: return out, False
    except Exception as e: print("! achievements scrape failed:", e)
    return [("Pull Shark", 2), ("Quickdraw", 1), ("YOLO", 1), ("Starstruck", 1)], True

def get_avatar():
    try:
        raw = http(f"https://avatars.githubusercontent.com/{USER}?s=260"); im = Image.open(io.BytesIO(raw)).convert("RGB")
        return im.resize((240, 240)), False
    except Exception as e: print("! avatar fetch failed, using placeholder:", e)
    im = Image.new("RGB", (240, 240)); px = im.load()
    for y in range(240):
        for x in range(240):
            t = (x + y) / 480; px[x, y] = tuple(int(a + (b - a) * t) for a, b in zip((255, 138, 61), (143, 214, 148)))
    dr = ImageDraw.Draw(im); dr.ellipse((82, 52, 158, 128), fill=(15, 16, 18)); dr.ellipse((40, 140, 200, 300), fill=(15, 16, 18))
    return im, True

def streaks(days):
    cur = best = run = 0; best_rng = cur_rng = None; run_start = None
    last = len(days) - 1
    for i, (d, n) in enumerate(days):
        if n > 0:
            if run == 0: run_start = d
            run += 1
            if run > best: best, best_rng = run, (run_start, d)
        else: run = 0
    # current streak: today may still be empty
    i = last
    if days[i][1] == 0: i -= 1
    j = i
    while j >= 0 and days[j][1] > 0: j -= 1
    cur = i - j
    cur_rng = (days[j + 1][0], days[i][0]) if cur else None
    return cur, cur_rng, best, best_rng

def fmt_date(s, year=False):
    d = dt.date.fromisoformat(s); return d.strftime("%b ") + str(d.day) + (f", {d.year}" if year else "")

def fmt_num(n): return f"{n:,}"

def rank_of(D):
    cdf = lambda x: 1 - 2 ** -x
    hv = lambda x: x / (1 + x)
    parts = [(2, cdf(D["commits"] / 250)), (3, cdf(D["prs"] / 50)), (1, cdf(D["issues"] / 25)),
             (4, hv(D["stars"] / 50)), (1, hv(D["followers"] / 10))]
    score = 1 - sum(w * v for w, v in parts) / 11
    for th, lv in zip([1, 12.5, 25, 37.5, 50, 62.5, 75, 87.5, 100], ["S", "A+", "A", "A-", "B+", "B", "B-", "C+", "C"]):
        if score * 100 <= th: return lv
    return "C"

# ================================================================== shared pieces
def jpeg_b64(im, q=82):
    b = io.BytesIO(); im.save(b, "JPEG", quality=q); return base64.b64encode(b.getvalue()).decode()

def weekly(days, n=52):
    d = days[-n * 7:]
    return [sum(x[1] for x in d[i:i + 7]) for i in range(0, len(d), 7)]

def level_fn(days):
    nz = sorted(n for _, n in days if n > 0)
    if not nz: return lambda n: 0
    qs = [nz[int(len(nz) * p) - 1 if p > 0 else 0] for p in (0.2, 0.4, 0.6, 0.8)]
    def lv(n):
        if n <= 0: return 0
        return 1 + sum(n > q for q in qs)
    return lv

def stroke_icon(kind, x, y, s=0.8, color=TANG):
    paths = {
        "pin": 'M12 21s-6-5.2-6-10a6 6 0 1 1 12 0c0 4.8-6 10-6 10zM12 8.8a2.2 2.2 0 1 0 0 4.4 2.2 2.2 0 0 0 0-4.4z',
        "cap": 'M2 9l10-5 10 5-10 5zM6 11.5V16c0 1.5 3 3 6 3s6-1.5 6-3v-4.5',
        "book": 'M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2zM4 19a2 2 0 0 1 2-2h13',
    }
    return (f'<g transform="translate({x} {y}) scale({s})"><path class="draw" pathLength="1" d="{paths[kind]}" fill="none" '
            f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>')

# ================================================================== 1. header
def card_header(D, av, av_sample):
    H = 470; c = Card("header", FW, H, sample=D["sample"])
    cx, cy, R = 270, 235, 112
    n = 24; cs = 2 * R / n; rnd = random.Random(7); tiles = []
    scale = av.size[0] / (2 * R)
    for gy in range(n):
        for gx in range(n):
            tx, ty = (gx + .5) * cs - R, (gy + .5) * cs - R
            if tx * tx + ty * ty <= R * R:
                box = (int(gx * cs * scale), int(gy * cs * scale), int((gx + 1) * cs * scale), int((gy + 1) * cs * scale))
                col = av.crop(box).resize((1, 1), Image.BOX).getpixel((0, 0))
                tiles.append((tx, ty, "#%02X%02X%02X" % col))
    c.d(f'<clipPath id="av"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath>')
    c.d(f'<linearGradient id="rg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{TANG}"/><stop offset=".5" stop-color="{BUTTER}"/><stop offset="1" stop-color="{SAGE}"/></linearGradient>')
    c.d('<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    c.d(f'<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{TANG}" stop-opacity=".16"/><stop offset="1" stop-color="{TANG}" stop-opacity="0"/></radialGradient>')
    c.add(f'<circle cx="{cx}" cy="{cy}" r="250" fill="url(#glow)"/>')
    # halo of 52 weekly bars
    wk = weekly(D["days"]); mx = max(wk) or 1; lv = level_fn([("", w) for w in wk]); halo = []
    for i, w in enumerate(wk):
        a = i * 360 / len(wk); ln = 6 + 34 * w / mx
        halo.append(f'<g transform="rotate({a:.2f} {cx} {cy})"><rect class="hb" style="animation-delay:-{i*0.07:.2f}s" x="{cx-2.5}" y="{cy-138-ln:.1f}" width="5" height="{ln:.1f}" rx="2.5" fill="{HEAT[max(1, lv(w))]}"/></g>')
    c.add("".join(halo))
    c.add(f'<circle class="spin" style="transform-origin:{cx}px {cy}px;animation-duration:9s" cx="{cx}" cy="{cy}" r="124" fill="none" stroke="url(#rg)" stroke-width="6" stroke-dasharray="520 260" stroke-linecap="round"/>')
    c.add(f'<circle cx="{cx}" cy="{cy}" r="124" fill="none" stroke="{BORDER}" stroke-width="1"/>')
    c.add(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="#1C1E22"/>')
    c.add(f'<image class="ph" href="data:image/jpeg;base64,{jpeg_b64(av)}" x="{cx-R}" y="{cy-R}" width="{2*R}" height="{2*R}" clip-path="url(#av)" preserveAspectRatio="xMidYMid slice"/>')
    if not STATIC:
        g = []
        for i, (tx, ty, col) in enumerate(tiles):
            ang = rnd.uniform(0, 6.28); dist = rnd.uniform(260, 520)
            g.append(f'<rect class="tl" style="--dx:{math.cos(ang)*dist:.0f}px;--dy:{math.sin(ang)*dist:.0f}px;--r:{rnd.randint(-300,300)}deg;--dl:{i*0.0012:.3f}s" '
                     f'x="{cx+tx-cs/2+.3:.1f}" y="{cy+ty-cs/2+.3:.1f}" width="{cs-.6:.1f}" height="{cs-.6:.1f}" rx="2" fill="{col}"/>')
        c.add("".join(g))
        c.add(f'<g clip-path="url(#av)"><rect class="sc" x="{cx-R}" y="{cy-30}" width="{2*R}" height="60" fill="url(#scan)"/></g>')
    # orbit
    c.add(f'<circle cx="{cx}" cy="{cy}" r="206" fill="none" stroke="#3A3E45" stroke-width="1.5" stroke-dasharray="3 9" stroke-linecap="round"/>')
    orb = ["python", "pandas", "numpy", "scikitlearn", "docker", "mysql", "github", "jupyter"]; o = []
    for i, s in enumerate(orb):
        a = i * 2 * math.pi / len(orb) - math.pi / 2; x, y = cx + 206 * math.cos(a), cy + 206 * math.sin(a)
        o.append(f'<g class="cr"><circle cx="{x:.1f}" cy="{y+2:.1f}" r="19" fill="#000" opacity=".35"/><circle cx="{x:.1f}" cy="{y:.1f}" r="20" fill="#EDE6DA" stroke="#B7AD9E"/>{icon(s, x, y, 21)}</g>')
    c.add(f'<g class="orb" style="transform-origin:{cx}px {cy}px">{"".join(o)}</g>')
    # status bubble
    st = CFG["status"]; sw = FONTS["m"].width(st, 12) + 40
    c.add(f'<g class="bob"><rect x="{cx+30}" y="{cy+104}" width="{sw:.0f}" height="30" rx="15" fill="{BG}" stroke="{SAGE}" stroke-opacity=".6"/>'
          f'<circle class="pulse" cx="{cx+46}" cy="{cy+119}" r="4" fill="{SAGE}"/>' + c.text(cx + 58, cy + 123.5, st, "m", 12, TEXT) + "</g>")
    # right side
    X = 560
    mw_ = FONTS["m"].width("W", 20)
    c.add(c.text(X, 92, "~/github", "m", 20, SAGE) + c.text(X + mw_ * 9, 92, "$", "m", 20, TANG) +
          c.text(X + mw_ * 11, 92, "whoami", "m", 20, TEXT))
    c.add(c.text(X - 3, 178, D["name"] if D["name"] and not D["sample"] else CFG["name"], "b8", fit(CFG["name"], "b8", 70, 660), TEXT, ls=-1.5))
    # typewriter
    roles = CFG["roles"]; k = len(roles); fs = 26; cw = FONTS["m"].width("W", fs); tx0 = X + 26; ty = 236
    c.add(c.text(X, ty, ">", "m", fs, TANG))
    for i, r in enumerate(roles):
        W = cw * len(r); a = i / k * 100; t1 = a + 0.4 * 100 / k; t2 = a + 0.84 * 100 / k; t3 = a + 0.96 * 100 / k
        c.anim(f"@keyframes ty{i}{{0%,{a:.2f}%{{transform:translateX(0);animation-timing-function:steps({len(r)})}}{t1:.2f}%,{t2:.2f}%{{transform:translateX({W:.1f}px);animation-timing-function:steps({len(r)})}}"
               f"{t3:.2f}%,100%{{transform:translateX(0)}}}}"
               f"@keyframes tv{i}{{0%,{max(a-0.01,0):.2f}%{{opacity:{1 if i==0 and a==0 else 0}}}{a+0.01:.2f}%{{opacity:1}}{t3:.2f}%{{opacity:1}}{t3+0.02:.2f}%,100%{{opacity:0}}}}")
        c.add(f'<g class="tv" style="animation-name:tv{i};opacity:{1 if i==0 else 0}">' + c.text(tx0, ty, r, "m", fs, BUTTER)
              + f'<rect class="tcov" style="animation-name:ty{i};transform:translateX({W:.1f}px)" x="{tx0-2}" y="{ty-fs}" width="{W+30:.1f}" height="{fs+10}" fill="{BG}"/>'
              + f'<rect class="tcur" style="animation-name:ty{i};transform:translateX({W:.1f}px)" x="{tx0}" y="{ty-fs+3}" width="{cw*0.62:.1f}" height="{fs}" fill="{TANG}"/></g>')
    # info lines
    info = [("pin", CFG["location"]), ("cap", f'{CFG["college"]} \u00b7 {CFG["years"]}'), ("book", f'Learning: {CFG["learning"]}')]
    for i, (ic, t) in enumerate(info):
        y = 298 + i * 37
        c.add(stroke_icon(ic, X, y - 17, 0.82) + c.text(X + 32, y, t, "b5", fit(t, "b5", 19, 640), TEXT))
    # stats
    stats = [("followers", D["followers"], TANG), ("stars", D["stars"], BUTTER), ("repos", D["repos"], SAGE), ("contributions / yr", D["total"], BLUSH)]
    x = X
    for lab, v, col in stats:
        c.add(c.text(x, 424, fmt_num(v), "b8", 34, col) + c.text(x, 446, lab, "m", 12, MUTED))
        x += max(FONTS["b8"].width(fmt_num(v), 34), FONTS["m"].width(lab, 12)) + 46
    c.sample_tag()
    c.anim("""@keyframes spin{to{transform:rotate(360deg)}}@keyframes spinr{to{transform:rotate(-360deg)}}
.spin{animation:spin 9s linear infinite}.orb{animation:spin 48s linear infinite}
.cr{transform-box:fill-box;transform-origin:center;animation:spinr 48s linear infinite}
@keyframes hb{0%,100%{transform:scaleY(.72)}50%{transform:scaleY(1)}}
.hb{transform-box:fill-box;transform-origin:50% 100%;animation:hb 3.4s ease-in-out infinite}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}.bob{animation:bob 3s ease-in-out infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.3}}.pulse{animation:pulse 1.6s ease-in-out infinite}
@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}.draw{stroke-dasharray:1;animation:draw 1.6s ease-out both}
@keyframes ph{0%,40%{opacity:0}52%,84%{opacity:1}92%,100%{opacity:0}}.ph{animation:ph 14s ease-in-out infinite}
@keyframes tl{0%{transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.4);opacity:0}
 24%{transform:none;opacity:1}44%{transform:none;opacity:1}54%{transform:none;opacity:0}84%{transform:none;opacity:0}
 85%{transform:none;opacity:1}97%{transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.4);opacity:0}100%{transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.4);opacity:0}}
.tl{opacity:0;transform-box:fill-box;transform-origin:center;animation:tl 14s ease-in-out var(--dl) infinite backwards}
@keyframes sc{0%,52%{transform:translateY(-120px);opacity:0}58%{opacity:.9}70%{transform:translateY(120px);opacity:0}100%{transform:translateY(120px);opacity:0}}
.sc{opacity:0;animation:sc 14s ease-in-out infinite}
.tv,.tcov,.tcur{animation-duration:@@D@@s;animation-iteration-count:infinite;animation-timing-function:linear}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}""".replace("@@D@@", str(5 * k)))
    return c

# ================================================================== 2. about (chat)
def card_about(D, av):
    items = CFG["about"]; pairs = [(q, "q") for q, a in items for _ in [0]]
    seq = []
    for q, a in items: seq += [(q, "q"), (a, "a")]
    c = Card("about", FW, 100, sample=False); f, fs, lh, mw = "b5", 17, 25, 640
    layout, y = [], 108
    for t, who in seq:
        lines = wrap(t, f, fs, mw - 40); w = max(FONTS[f].width(l, fs) for l in lines) + 40; h = len(lines) * lh + 26
        layout.append((t, who, lines, w, h, y)); y += h + 20
    H = y + 88; c.h = H
    L = 22.0; slot = 2.45; t0 = 0.7
    c.d('<clipPath id="mav"><circle cx="64" cy="46" r="24"/></clipPath>')
    c.add(f'<rect x="0" y="0" width="{FW}" height="84" fill="#141619"/><rect x="0" y="84" width="{FW}" height="1" fill="{BORDER}"/>')
    c.add(f'<circle cx="64" cy="46" r="27" fill="none" stroke="{TANG}" stroke-width="2"/>'
          f'<image href="data:image/jpeg;base64,{jpeg_b64(av.resize((96,96)))}" x="40" y="22" width="48" height="48" clip-path="url(#mav)"/>'
          f'<circle cx="84" cy="64" r="7.5" fill="#141619"/><circle class="pulse" cx="84" cy="64" r="5.5" fill="{SAGE}"/>')
    c.add(c.text(106, 40, CFG["name"], "b7", 21) + c.text(106, 62, "online \u00b7 usually replies in a commit", "m", 13, SAGE))
    def pct(t): return t / L * 100
    for i, (t, who, lines, w, h, y) in enumerate(layout):
        left = who == "q"; x = 40 if left else FW - 40 - w
        ts = t0 + i * slot; ta = ts + 1.05
        fill, tc = ("#23262B", TEXT) if left else (TANG, DARK)
        origin = f"{x if left else x + w:.0f}px {y + h:.0f}px"
        c.anim(f"@keyframes bi{i}{{0%,{pct(ta):.2f}%{{opacity:0;transform:translateY(14px) scale(.8)}}{pct(ta+.35):.2f}%,{pct(21.1):.2f}%{{opacity:1;transform:none}}100%{{opacity:0;transform:none}}}}"
               f"@keyframes kd{i}{{0%,{pct(ts):.2f}%{{opacity:0}}{pct(ts+.25):.2f}%,{pct(ta-.1):.2f}%{{opacity:1}}{pct(ta):.2f}%,100%{{opacity:0}}}}")
        corner = (f'<rect x="{x}" y="{y+h-18}" width="20" height="18" fill="{fill}"/>' if left else
                  f'<rect x="{x+w-20}" y="{y+h-18}" width="20" height="18" fill="{fill}"/>')
        body = f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" rx="18" fill="{fill}"/>{corner}'
        for j, ln in enumerate(lines): body += c.text(x + 20, y + 33 + j * lh - 4, ln, f, fs, tc)
        c.add(f'<g class="bb" style="animation-name:bi{i};transform-origin:{origin}">{body}</g>')
        dx = x if left else FW - 40 - 78
        dots = f'<rect x="{dx}" y="{y}" width="78" height="44" rx="18" fill="{fill}"/>' + "".join(
            f'<circle class="dt" style="animation-delay:{k*0.15}s" cx="{dx+24+k*15}" cy="{y+22}" r="4.2" fill="{"#A29C94" if left else DARK}"/>' for k in range(3))
        c.add(f'<g class="kd" style="animation-name:kd{i}">{dots}</g>')
    yb = H - 68
    c.add(f'<rect x="0" y="{yb-12}" width="{FW}" height="1" fill="{BORDER}"/><rect x="40" y="{yb}" width="{FW-140}" height="40" rx="20" fill="#1C1E22"/>'
          + c.text(66, yb + 25, "Type a message\u2026", "b5", 15, "#6F6A63") + f'<circle cx="{FW-62}" cy="{yb+20}" r="20" fill="{TANG}"/>'
          f'<path d="M{FW-70} {yb+12}l16 8-16 8 3-8z" fill="{DARK}"/>')
    c.anim(f""".bb,.kd{{animation-duration:{L}s;animation-iteration-count:infinite;animation-timing-function:ease-out}}.kd{{opacity:0}}
@keyframes dt{{0%,60%,100%{{transform:translateY(0)}}30%{{transform:translateY(-7px)}}}}
.dt{{transform-box:fill-box;transform-origin:center;animation:dt .9s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}.pulse{{animation:pulse 1.8s ease-in-out infinite}}""")
    return c

# ================================================================== 3. tech stack rings
def card_tech():
    H = 650; c = Card("tech-stack", FW, H); cx, rx, ry = 640, 480, 58
    cys = [170, 345, 520]; tilts = [-3, 3, -3]; dirs = [1, -1, 1]; N, T = 48, 36
    c.d('<radialGradient id="ballg" cx=".35" cy=".3" r=".85"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".55" stop-color="#E4DCCF"/><stop offset="1" stop-color="#B7AD9E"/></radialGradient>'
        '<radialGradient id="rim" cx=".5" cy=".5" r=".5"><stop offset=".62" stop-color="#5A4632" stop-opacity="0"/><stop offset="1" stop-color="#5A4632" stop-opacity=".42"/></radialGradient>'
        '<radialGradient id="spec" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="shd" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#000" stop-opacity=".55"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>'
        '<g id="ball"><ellipse cx="0" cy="31" rx="21" ry="5.5" fill="url(#shd)"/><circle r="26" fill="url(#ballg)"/><circle r="26" fill="url(#rim)"/></g>'
        '<g id="gloss"><ellipse cx="-9" cy="-12" rx="10" ry="6" fill="url(#spec)" transform="rotate(-32 -9 -12)"/></g>')
    c.add(c.text(FW - 36, 42, "// 36 tools on 3 orbits", "m", 13, MUTED, "end"))
    for r, ring in enumerate(CFG["rings"]):
        cy, col = cys[r], ring["color"]; items = []
        tools = ring["tools"]
        for k, slug in enumerate(tools):
            th0 = 2 * math.pi * k / len(tools); P, S, O = [], [], []
            for s in range(N + 1):
                th = th0 + dirs[r] * 2 * math.pi * s / N; z = (math.sin(th) + 1) / 2
                P.append(f"{cx + rx*math.cos(th):.1f},{cy + ry*math.sin(th):.1f}"); S.append(f"{0.7 + 0.42*z:.3f}"); O.append(f"{0.5 + 0.5*z:.3f}")
            z0 = (math.sin(th0) + 1) / 2
            x0, y0 = P[0].split(",")
            anim = smil(f'<animateTransform attributeName="transform" type="translate" values="{";".join(P)}" dur="{T}s" repeatCount="indefinite"/>'
                        f'<animateTransform attributeName="transform" type="scale" additive="sum" values="{";".join(S)}" dur="{T}s" repeatCount="indefinite"/>'
                        f'<animate attributeName="opacity" values="{";".join(O)}" dur="{T}s" repeatCount="indefinite"/>')
            items.append(f'<g transform="translate({x0} {y0}) scale({S[0]})" opacity="{O[0]}">{anim}<use href="#ball"/>{icon(slug, 0, 0, 29)}<use href="#gloss"/></g>')
        c.d(f'<g id="ring{r}">{"".join(items)}</g>')
        c.d(f'<clipPath id="bk{r}"><rect x="0" y="{cy-ry-70}" width="{FW}" height="{ry+70}"/></clipPath><clipPath id="fr{r}"><rect x="0" y="{cy}" width="{FW}" height="{ry+70}"/></clipPath>')
        c.add(f'<g transform="rotate({tilts[r]} {cx} {cy})"><g clip-path="url(#bk{r})"><use href="#ring{r}"/></g>'
              f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{col}" stroke-opacity=".4" stroke-width="1.5" stroke-dasharray="2 8" stroke-linecap="round"/>'
              f'<g clip-path="url(#fr{r})"><use href="#ring{r}"/></g></g>')
        c.add(f'<rect x="36" y="{cy-ry-48}" width="18" height="3" rx="1.5" fill="{col}"/>' + c.text(62, cy - ry - 42, ring["title"], "m", 14, col))
    return c

# ================================================================== 4a. GitHub stats (isometric bars + rank coin)
PAL = [TANG, BUTTER, SAGE, BLUSH, "#F0B98A", "#B7D98C"]
C30, S30 = math.cos(math.radians(30)), math.sin(math.radians(30))

def card_stats(D):
    H = 490; c = Card("stats", HW, H, sample=D["sample"])
    c.add(c.text(32, 52, "GitHub Stats", "b8", 26))
    stats = [("Commits", D["commits"]), ("Pull requests", D["prs"]), ("Issues", D["issues"]),
             ("Stars", D["stars"]), ("Followers", D["followers"]), ("Contributed to", D["contributed"])]
    ox, oy, a, pitch = 205, 215, 40, 60
    iso = lambda x, y, z: (ox + (x - y) * C30, oy + (x + y) * S30 - z)
    pts = lambda L: " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in L)
    fl = [iso(-18, -18, 0), iso(3 * pitch + 6, -18, 0), iso(3 * pitch + 6, 2 * pitch + 6, 0), iso(-18, 2 * pitch + 6, 0)]
    c.add(f'<polygon points="{pts(fl)}" fill="#15171A" stroke="{BORDER}"/>')
    for i in range(1, 3):
        c.add(f'<polyline points="{pts([iso(i*pitch-10,-18,0), iso(i*pitch-10,2*pitch+6,0)])}" stroke="{BORDER}" stroke-width="1"/>')
    c.add(f'<polyline points="{pts([iso(-18,pitch-10,0), iso(3*pitch+6,pitch-10,0)])}" stroke="{BORDER}" stroke-width="1"/>')
    order = sorted(range(6), key=lambda i: ((i % 3) + (i // 3), i // 3))
    for rank_i, i in enumerate(order):
        name, v = stats[i]; gx, gy = i % 3, i // 3; x, y = gx * pitch, gy * pitch
        h = 10 + 112 * math.log10(1 + v) / 4; col = PAL[i]
        top = [iso(x, y, h), iso(x + a, y, h), iso(x + a, y + a, h), iso(x, y + a, h)]
        left = [iso(x, y + a, 0), iso(x + a, y + a, 0), iso(x + a, y + a, h), iso(x, y + a, h)]
        right = [iso(x + a, y, 0), iso(x + a, y + a, 0), iso(x + a, y + a, h), iso(x + a, y, h)]
        bx, by = iso(x + a / 2, y + a / 2, 0); tx, ty = iso(x + a / 2, y + a / 2, h)
        dl = 0.35 + rank_i * 0.12
        c.add(f'<g class="bar" style="transform-origin:{bx:.1f}px {by:.1f}px;animation-delay:{dl:.2f}s">'
              f'<polygon points="{pts(left)}" fill="{shade(col,-.28)}"/><polygon points="{pts(right)}" fill="{shade(col,-.5)}"/>'
              f'<polygon points="{pts(top)}" fill="{shade(col,.12)}"/></g>')
        vw = FONTS["b8"].width(fmt_num(v), 16) + 16
        c.add(f'<g class="pop" style="transform-origin:{tx:.1f}px {ty-14:.1f}px;animation-delay:{dl+.55:.2f}s">'
              f'<rect x="{tx-vw/2:.1f}" y="{ty-34:.1f}" width="{vw:.1f}" height="22" rx="7" fill="{BG}" stroke="{PAL[i]}" stroke-width="1.5"/>'
              + c.text(tx, ty - 18, fmt_num(v), "b8", 16, TEXT, "middle") + "</g>")
    # rank coin
    rk = rank_of(D); kx, ky = 502, 200
    c.d('<radialGradient id="gold" cx=".35" cy=".3" r=".9"><stop offset="0" stop-color="#FFF1B8"/><stop offset=".45" stop-color="#F6BE45"/><stop offset="1" stop-color="#9A5E0E"/></radialGradient>'
        '<linearGradient id="goldedge" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8A540C"/><stop offset=".5" stop-color="#E9AE3A"/><stop offset="1" stop-color="#7A480A"/></linearGradient>')
    c.add(f'<ellipse cx="{kx}" cy="{ky+82}" rx="52" ry="8" fill="#000" opacity=".4"/>')
    c.add(f'<g class="float"><g class="coin" style="transform-origin:{kx}px {ky}px">'
          f'<circle cx="{kx+7}" cy="{ky+4}" r="62" fill="url(#goldedge)"/>'
          f'<circle cx="{kx}" cy="{ky}" r="62" fill="url(#gold)"/>'
          f'<circle cx="{kx}" cy="{ky}" r="55" fill="none" stroke="#7A480A" stroke-opacity=".55" stroke-width="2.5" stroke-dasharray="3 4.2"/>'
          f'<circle cx="{kx}" cy="{ky}" r="46" fill="none" stroke="#FFF1B8" stroke-opacity=".7" stroke-width="1.5"/>'
          + c.text(kx + 2, ky + 20, rk, "b8", fit(rk, "b8", 62, 80), "#7A480A", "middle", extra='opacity=".7"')
          + c.text(kx, ky + 17, rk, "b8", fit(rk, "b8", 62, 80), "#FFF4CF", "middle")
          + c.text(kx, ky + 38, "rank", "m", 11, "#7A480A", "middle") + "</g></g>")
    c.add(c.text(kx, ky + 112, "github rank", "m", 12, MUTED, "middle"))
    # legend
    for i, (name, v) in enumerate(stats):
        x = 32 + (i % 2) * 290; y = 398 + (i // 2) * 32
        c.add(f'<rect x="{x}" y="{y-12}" width="14" height="14" rx="4" fill="{PAL[i]}"/>' + c.text(x + 24, y, name, "m", 14, MUTED)
              + c.text(x + 250, y, fmt_num(v), "b8", 18, TEXT, "end"))
    c.sample_tag()
    c.anim("""@keyframes bar{0%,2%{transform:scaleY(.02)}14%{transform:scaleY(1.06)}18%,93%{transform:scaleY(1)}100%{transform:scaleY(.02)}}
.bar{animation:bar 10s ease-out infinite}
@keyframes pop{0%,3%{transform:scale(0);opacity:0}9%{transform:scale(1.35);opacity:1}13%,93%{transform:scale(1);opacity:1}98%,100%{transform:scale(0);opacity:0}}
.pop{animation:pop 10s ease-out infinite}
@keyframes coin{0%,60%{transform:scaleX(1)}66%{transform:scaleX(.04)}72%,100%{transform:scaleX(1)}}.coin{animation:coin 6s ease-in-out infinite}
@keyframes flt{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}.float{animation:flt 3.2s ease-in-out infinite}""")
    return c

# ================================================================== 4b. languages donut
def card_langs(D):
    H = 490; c = Card("languages", HW, H, sample=D["sample"])
    c.add(c.text(32, 52, "Most Used Languages", "b8", 26))
    L = sorted(D["langs"].items(), key=lambda kv: -kv[1]); tot = sum(v for _, v in L) or 1
    top = L[:5]; other = sum(v for _, v in L[5:])
    if other: top.append(("Other", other))
    cx, cy, Ro, Ri, k, dep = 315, 215, 172, 92, 0.5, 34
    pt = lambda th, R, z=0: (cx + R * math.cos(th), cy + R * k * math.sin(th) + z)
    P = lambda L_: " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in L_)
    c.add(f'<ellipse cx="{cx}" cy="{cy+dep+8}" rx="{Ro+14}" ry="{Ro*k+14}" fill="#000" opacity=".28"/>')
    a = -math.pi / 2; slices = []
    for i, (name, v) in enumerate(top):
        span = 2 * math.pi * v / tot; slices.append((i, name, v, a, a + span)); a += span
    pcts = [round(v * 100 / tot) for _, v in top]
    out = []
    for i, name, v, a0, a1 in sorted(slices, key=lambda s: math.sin((s[3] + s[4]) / 2)):
        col = PAL[i]; g0, g1 = a0 + 0.012, a1 - 0.012; n = max(2, int((g1 - g0) / 0.07)); ths = [g0 + (g1 - g0) * j / n for j in range(n + 1)]
        parts = ""
        for j in range(n):                                              # inner far wall (back half)
            t0, t1 = ths[j], ths[j + 1]
            if math.sin((t0 + t1) / 2) < 0:
                parts += f'<polygon points="{P([pt(t0,Ri),pt(t1,Ri),pt(t1,Ri,dep),pt(t0,Ri,dep)])}" fill="{shade(col,-.55)}"/>'
        for j in range(n):                                              # outer front wall
            t0, t1 = ths[j], ths[j + 1]; m = (t0 + t1) / 2
            if math.sin(m) > 0:
                parts += f'<polygon points="{P([pt(t0,Ro),pt(t1,Ro),pt(t1,Ro,dep),pt(t0,Ro,dep)])}" fill="{shade(col,-.2-.3*abs(math.cos(m)))}" stroke="{shade(col,-.2-.3*abs(math.cos(m)))}" stroke-width=".6"/>'
        for j in range(n):                                              # inner near wall is hidden; top face
            pass
        poly = [pt(t, Ro) for t in ths] + [pt(t, Ri) for t in reversed(ths)]
        parts += f'<polygon points="{P(poly)}" fill="{col}" stroke="{BG}" stroke-width="1.5" stroke-linejoin="round"/>'
        lift = ' class="lift"' if i == 0 else ""
        out.append(f'<g class="sd" style="animation-delay:{0.15*i:.2f}s"><g{lift}>{parts}</g></g>')
    c.add("".join(out))
    c.add(c.text(cx, cy + 4, f"{pcts[0]}%", "b8", 40, TEXT, "middle") + c.text(cx, cy + 26, top[0][0], "m", 13, MUTED, "middle"))
    for i, (name, v) in enumerate(top):
        x = 32 + (i % 2) * 290; y = 398 + (i // 2) * 32
        c.add(f'<circle cx="{x+7}" cy="{y-5}" r="7" fill="{PAL[i]}"/>' + c.text(x + 24, y, name, "m", 14, MUTED)
              + c.text(x + 250, y, f"{pcts[i]}%", "b8", 18, TEXT, "end"))
    c.sample_tag()
    c.anim("""@keyframes sd{0%{transform:translateY(-110px);opacity:0}9%{transform:translateY(8px);opacity:1}12%,92%{transform:translateY(0);opacity:1}100%{transform:translateY(-40px);opacity:0}}
.sd{animation:sd 9s ease-out infinite backwards}
@keyframes lift{0%,30%{transform:translateY(0)}40%,66%{transform:translateY(-18px)}76%,100%{transform:translateY(0)}}.lift{animation:lift 9s ease-in-out infinite}""")
    return c

# ================================================================== 5. streak
def flame(x, y, s, col1=TANG, col2=BUTTER):
    return (f'<g transform="translate({x} {y}) scale({s})"><g class="fl"><path d="M0 -34 C 14 -20 22 -8 22 6 A22 22 0 0 1 -22 6 C -22 -4 -17 -10 -12 -18 C -9 -12 -6 -9 -3 -9 C -5 -20 -3 -28 0 -34Z" fill="{col1}"/>'
            f'<path d="M0 -8 C 8 0 12 6 12 12 A12 12 0 0 1 -12 12 C -12 6 -6 2 0 -8Z" fill="{col2}"/></g></g>')

def card_streak(D):
    H = 290; c = Card("streak", FW, H, sample=D["sample"]); days = D["days"]
    cur, crng, best, brng = streaks(days); third = FW / 3
    for x in (third, 2 * third): c.add(f'<rect x="{x:.0f}" y="54" width="1" height="{H-108}" fill="{BORDER}"/>')
    # col 1
    x1 = third / 2; c.add(c.text(x1, 84, "Total contributions", "m", 15, MUTED, "middle") + c.text(x1, 170, fmt_num(D["total"]), "b8", 72, TANG, "middle", cls="num")
                          + c.text(x1, 214, f'{fmt_date(days[0][0], True)} \u2013 Present', "m", 14, MUTED, "middle"))
    # col 2
    x2 = third * 1.5; r = 62; cy = 148; frac = min(1, cur / max(best, cur, 1)); circ = 2 * math.pi * r
    c.add(f'<circle cx="{x2}" cy="{cy}" r="{r}" fill="none" stroke="#1C1E22" stroke-width="11"/>'
          f'<circle class="ring" cx="{x2}" cy="{cy}" r="{r}" fill="none" stroke="{BUTTER}" stroke-width="11" stroke-linecap="round" '
          f'stroke-dasharray="{circ*frac:.1f} {circ:.1f}" transform="rotate(-90 {x2} {cy})" style="--c:{circ:.1f};--f:{circ*frac:.1f}"/>')
    c.add(f'<rect x="{x2-26}" y="{cy-r-22}" width="52" height="40" fill="{BG}"/>' + flame(x2, cy - r + 2, 0.78))
    c.add(c.text(x2, cy + 20, str(cur), "b8", 58, TEXT, "middle") + c.text(x2, 242, "Current streak", "b7", 18, BUTTER, "middle")
          + c.text(x2, 266, f'{fmt_date(crng[0])} \u2013 {fmt_date(crng[1])}' if crng else "no active streak", "m", 14, MUTED, "middle"))
    # col 3
    x3 = third * 2.5; c.add(c.text(x3, 84, "Longest streak", "m", 15, MUTED, "middle") + c.text(x3, 170, str(best), "b8", 72, SAGE, "middle", cls="num")
                            + c.text(x3 + FONTS["b8"].width(str(best), 72) / 2 + 12, 170, "days", "m", 16, MUTED)
                            + c.text(x3, 214, f'{fmt_date(brng[0])} \u2013 {fmt_date(brng[1])}' if brng else "\u2013", "m", 14, MUTED, "middle"))
    c.sample_tag()
    c.anim("""@keyframes fl{0%,100%{transform:scale(1,1) rotate(0)}25%{transform:scale(.94,1.07) rotate(-2deg)}50%{transform:scale(1.04,.96) rotate(1.5deg)}75%{transform:scale(.97,1.05) rotate(-1deg)}}
.fl{transform-box:fill-box;transform-origin:50% 100%;animation:fl 1.4s ease-in-out infinite}
@keyframes ring{0%{stroke-dasharray:0 var(--c)}30%,100%{stroke-dasharray:var(--f) var(--c)}}.ring{animation:ring 6s ease-out infinite}
@keyframes num{0%,4%{opacity:0;transform:translateY(10px)}14%,100%{opacity:1;transform:none}}.num{animation:num 6s ease-out infinite}""")
    return c

# ================================================================== 6. contribution tetris
def card_tetris(D):
    H = 440; c = Card("tetris", FW, H, sample=D["sample"]); days = D["days"]
    cell, stride, gx0, gy0 = 17, 21, 96, 222; lv = level_fn(days); L = 16.0
    ncol = (len(days) + 6) // 7
    c.add(c.text(40, 46, "Contribution Tetris", "b8", 26))
    c.d(f'<linearGradient id="sw" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".6"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    pos = lambda i: (gx0 + (i // 7) * stride, gy0 + (i % 7) * stride)
    # crane (static parts)
    rail_y = 84
    c.add(f'<rect x="62" y="{rail_y}" width="1156" height="9" rx="3" fill="#2A2D33"/><rect x="62" y="{rail_y+3}" width="1156" height="3" fill="url(#hz)"/>'
          f'<rect x="58" y="{rail_y-4}" width="10" height="{gy0+7*stride-rail_y+8}" rx="3" fill="#2A2D33"/><rect x="1212" y="{rail_y-4}" width="10" height="{gy0+7*stride-rail_y+8}" rx="3" fill="#2A2D33"/>')
    c.d(f'<pattern id="hz" width="16" height="3" patternUnits="userSpaceOnUse"><rect width="8" height="3" fill="{BUTTER}"/></pattern>')
    # cells
    shapes, cells = [], []
    for i, (d, n) in enumerate(days):
        x, y = pos(i); col, row = i // 7, i % 7; l = lv(n)
        dist = y - 148 + 6
        shapes.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5"/>')
        cells.append(f'<rect class="cl" style="--fy:-{dist}px;animation-delay:{col*0.09 + (6-row)*0.014:.3f}s" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5" fill="{HEAT[l]}"/>')
    c.d(f'<mask id="gm"><g fill="#fff">{"".join(shapes)}</g></mask>')
    c.add("".join(cells))
    if not STATIC: c.add(f'<g mask="url(#gm)"><rect class="sweep" x="{gx0-130}" y="{gy0-4}" width="110" height="{7*stride+8}" fill="url(#sw)"/></g>')
    # labels
    last = -9
    for col in range(ncol):
        d0 = dt.date.fromisoformat(days[min(col * 7, len(days) - 1)][0])
        if col == 0 or dt.date.fromisoformat(days[col * 7][0]).month != dt.date.fromisoformat(days[(col - 1) * 7][0]).month:
            if col - last >= 3: c.add(c.text(gx0 + col * stride, gy0 - 12, d0.strftime("%b"), "m", 12, MUTED)); last = col
    for r_, nm in ((1, "Mon"), (3, "Wed"), (5, "Fri")): c.add(c.text(gx0 - 12, gy0 + r_ * stride + 13, nm, "m", 11, MUTED, "end"))
    # busiest + today
    bi = max(range(len(days)), key=lambda i: days[i][1]); bx, by = pos(bi)
    if days[bi][1] > 0:
        msg = f"Busiest day \u00b7 {days[bi][1]} contributions \u00b7 {fmt_date(days[bi][0])}"; tw = FONTS["b7"].width(msg, 14) + 28
        tx = min(max(bx + cell / 2 - tw / 2, 40), FW - 40 - tw); ty = gy0 - 62
        c.add(f'<g class="tip"><rect x="{tx:.1f}" y="{ty}" width="{tw:.1f}" height="28" rx="9" fill="{BUTTER}"/>'
              f'<path d="M{bx+cell/2-6:.1f} {ty+28}h12l-6 7z" fill="{BUTTER}"/><rect x="{bx-1.5}" y="{by-1.5}" width="{cell+3}" height="{cell+3}" rx="4.5" fill="none" stroke="{BUTTER}" stroke-width="2"/>'
              + c.text(tx + 14, ty + 19, msg, "b7", 14, DARK) + "</g>")
    tx_, ty_ = pos(len(days) - 1)
    c.add(f'<rect class="today" style="transform-origin:{tx_+cell/2}px {ty_+cell/2}px" x="{tx_-1}" y="{ty_-1}" width="{cell+2}" height="{cell+2}" rx="4.5" fill="none" stroke="{TANG}" stroke-width="2"/>')
    # legend
    ly = gy0 + 7 * stride + 28; lx = gx0 + ncol * stride - 4 - (6 * 21 + 90)
    c.add(c.text(lx, ly + 11, "Less", "m", 12, MUTED, "end") + "".join(f'<rect x="{lx+10+i*21}" y="{ly}" width="{cell}" height="{cell}" rx="3.5" fill="{h}"/>' for i, h in enumerate(HEAT))
          + c.text(lx + 10 + 6 * 21 + 4, ly + 11, "More", "m", 12, MUTED))
    # trolley
    span = (ncol - 1) * stride
    c.add(f'<g class="crane"><rect x="{gx0+cell/2-20}" y="{rail_y-12}" width="40" height="20" rx="5" fill="{BUTTER}"/><rect x="{gx0+cell/2-20}" y="{rail_y+4}" width="40" height="4" fill="{shade(BUTTER,-.3)}"/>'
          f'<circle cx="{gx0+cell/2-11}" cy="{rail_y+10}" r="3.5" fill="{DARK}"/><circle cx="{gx0+cell/2+11}" cy="{rail_y+10}" r="3.5" fill="{DARK}"/>'
          f'<line x1="{gx0+cell/2}" y1="{rail_y+8}" x2="{gx0+cell/2}" y2="{136}" stroke="#A29C94" stroke-width="2"/>'
          f'<rect x="{gx0+cell/2-13}" y="132" width="26" height="8" rx="2.5" fill="{BUTTER}"/>'
          f'<rect x="{gx0}" y="144" width="{cell}" height="{cell}" rx="3.5" fill="{TANG}"/>'
          f'<path d="M{gx0-3} 140V164M{gx0+cell+3} 140V164" stroke="{BUTTER}" stroke-width="3" stroke-linecap="round"/></g>')
    c.sample_tag()
    c.anim(f"""@keyframes cl{{0%{{transform:translateY(var(--fy));opacity:0}}.6%{{opacity:1}}3.4%{{transform:translateY(0)}}4.6%{{transform:translateY(-5px)}}5.6%{{transform:translateY(0)}}
 80%{{transform:translateY(0) scale(1);opacity:1}}86%{{transform:scale(1.5);opacity:.5}}88%,100%{{transform:scale(0);opacity:0}}}}
.cl{{transform-box:fill-box;transform-origin:center;animation:cl {L}s ease-in infinite backwards}}
@keyframes crane{{0%{{transform:translateX(0)}}{(ncol-1)*0.09/L*100:.2f}%{{transform:translateX({span}px)}}{(ncol-1)*0.09/L*100+7:.2f}%,100%{{transform:translateX(0)}}}}
.crane{{animation:crane {L}s linear infinite}}
@keyframes sweep{{0%,36%{{transform:translateX(0);opacity:0}}38%{{opacity:1}}56%{{transform:translateX(1280px);opacity:1}}58%,100%{{transform:translateX(1280px);opacity:0}}}}.sweep{{opacity:0;animation:sweep {L}s ease-in-out infinite}}
@keyframes tip{{0%,34%{{opacity:0;transform:translateY(6px)}}38%,80%{{opacity:1;transform:none}}84%,100%{{opacity:0}}}}.tip{{animation:tip {L}s ease-out infinite}}
@keyframes today{{0%{{transform:scale(1);opacity:.9}}100%{{transform:scale(2.1);opacity:0}}}}.today{{animation:today 1.8s ease-out infinite}}""")
    return c

# ================================================================== 7. contribution activity ribbon (60 days)
def card_activity(D):
    H = 450; c = Card("activity", FW, H, sample=D["sample"]); days = D["days"][-60:]; n = len(days)
    c.add(c.text(40, 52, "Contribution Activity", "b8", 26) + c.text(40, 76, "last 60 days", "m", 13, MUTED))
    X0, Y0, sx, zd, hs = 120, 340, 17.0, 38, 1.0
    vmax = max(v for _, v in days) or 1; hs = 150 / vmax
    P = lambda i, h, z: (X0 + i * sx + z * 0.78, Y0 - h * hs - z * 0.42)
    pts = lambda L_: " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in L_)
    raw = [max(v, 0.25) for _, v in days]
    H_ = [(raw[max(i-1,0)] + 2*raw[i] + raw[min(i+1,n-1)]) / 4 for i in range(n)]
    # iso floor grid
    zf0, zf1 = -30, zd + 40
    c.add(f'<polygon points="{pts([P(-2,0,zf0),P(n+1,0,zf0),P(n+1,0,zf1),P(-2,0,zf1)])}" fill="#131518" stroke="{BORDER}"/>')
    g = ""
    for i in range(0, n + 1, 6): g += f'<polyline points="{pts([P(i,0,zf0),P(i,0,zf1)])}" stroke="#1E2125" stroke-width="1" fill="none"/>'
    for z in range(zf0 + 17, zf1, 24): g += f'<polyline points="{pts([P(-2,0,z),P(n+1,0,z)])}" stroke="#1E2125" stroke-width="1" fill="none"/>'
    c.add(g)
    c.d(f'<linearGradient id="face" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{TANG}"/><stop offset="1" stop-color="{shade(TANG,-.7)}"/></linearGradient>')
    face = [P(0, 0, 0)] + [P(i, H_[i], 0) for i in range(n)] + [P(n - 1, 0, 0)]
    rib = f'<polygon points="{pts(face)}" fill="url(#face)"/>'
    # right end cap
    rib += f'<polygon points="{pts([P(n-1,0,0),P(n-1,H_[-1],0),P(n-1,H_[-1],zd),P(n-1,0,zd)])}" fill="{shade(TANG,-.55)}"/>'
    for i in range(n - 1):
        hm = (H_[i] + H_[i + 1]) / 2 / vmax
        rib += f'<polygon points="{pts([P(i,H_[i],0),P(i+1,H_[i+1],0),P(i+1,H_[i+1],zd),P(i,H_[i],zd)])}" fill="{mix(BUTTER,TANG,min(1,hm*1.15))}" stroke="{mix(BUTTER,TANG,min(1,hm*1.15))}" stroke-width=".8"/>'
    c.add(f'<g class="rise" style="transform-origin:{X0+n*sx/2:.0f}px {Y0}px">{rib}</g>')
    ridge = [P(i, H_[i], zd / 2) for i in range(n)]; d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in ridge)
    pk = max(range(n), key=lambda i: days[i][1]); px, py = ridge[pk]
    dot_pos = f'cx="{px:.1f}" cy="{py:.1f}"' if STATIC else 'cx="0" cy="0"'
    mo = smil(f'<animateMotion dur="9s" repeatCount="indefinite" path="{d}"/>')
    c.add(f'<g class="ridge"><circle {dot_pos} r="13" fill="{BUTTER}" opacity=".25">{mo}</circle><circle {dot_pos} r="6" fill="#FFF4CF" stroke="{BUTTER}" stroke-width="2">{mo}</circle></g>')
    if days[pk][1] > 0:
        msg = f"Peak \u00b7 {days[pk][1]} contributions \u00b7 {fmt_date(days[pk][0])}"; tw = FONTS["b7"].width(msg, 14) + 28
        tx = min(max(px - tw / 2, 30), FW - 30 - tw); ty = max(py - 70, 92)
        c.add(f'<g class="tag" style="transform-origin:{px:.0f}px {ty+36:.0f}px"><rect x="{tx:.1f}" y="{ty:.1f}" width="{tw:.1f}" height="28" rx="9" fill="{BUTTER}"/>'
              f'<path d="M{px-6:.1f} {ty+28:.1f}h12l-6 8z" fill="{BUTTER}"/>' + c.text(tx + 14, ty + 19, msg, "b7", 14, DARK) + "</g>")
    for i in range(0, n, 10):
        x, y = P(i, 0, 0); c.add(c.text(x, Y0 + 30, fmt_date(days[i][0]), "m", 12, MUTED, "middle"))
    x, y = P(n - 1, 0, 0); c.add(c.text(x, Y0 + 30, "today", "m", 12, TANG, "middle"))
    c.sample_tag()
    c.anim("""@keyframes rise{0%{transform:scaleY(.02)}18%{transform:scaleY(1.04)}24%,92%{transform:scaleY(1)}100%{transform:scaleY(.02)}}.rise{animation:rise 12s cubic-bezier(.2,.8,.2,1) infinite}
@keyframes tag{0%,20%{transform:scale(0);opacity:0}28%{transform:scale(1.12);opacity:1}32%,92%{transform:scale(1);opacity:1}100%{transform:scale(0);opacity:0}}.tag{animation:tag 12s ease-out infinite}""")
    return c

# ================================================================== 8. trophy cabinet
METALS = {"gold": ["#7A4A0A", "#F7D77A", "#FFF6D2", "#E8B64A", "#7A4A0A"], "silver": ["#5B6168", "#D9DEE4", "#FFFFFF", "#AEB5BD", "#5B6168"],
          "bronze": ["#5A3014", "#C98B55", "#F2C494", "#A9683A", "#5A3014"]}
def age_years(D):
    return (dt.date.today() - dt.date.fromisoformat(D["created"])).days / 365.25

def card_trophies(D):
    H = 490; c = Card("trophies", FW, H, sample=D["sample"])
    c.add(c.text(40, 52, "Trophy Cabinet", "b8", 26))
    spec = [("Commits", D["commits"], 100, 500), ("Stars", D["stars"], 10, 50), ("Pull requests", D["prs"], 10, 50), ("Repos", D["repos"], 5, 20),
            ("Followers", D["followers"], 10, 50), ("Issues", D["issues"], 10, 50), ("Years on GitHub", round(age_years(D), 1), 2, 4)]
    for m, cols in METALS.items():
        stops = "".join(f'<stop offset="{j/(len(cols)-1):.2f}" stop-color="{col}"/>' for j, col in enumerate(cols))
        sl = smil('<animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="110 0" dur="7s" repeatCount="indefinite"/>')
        c.d(f'<linearGradient id="m_{m}" gradientUnits="userSpaceOnUse" x1="-55" y1="0" x2="55" y2="0" spreadMethod="repeat">{stops}{sl}</linearGradient>')
    c.d('<linearGradient id="ped" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#17191C"/><stop offset=".35" stop-color="#3A3E45"/><stop offset=".6" stop-color="#2A2D33"/><stop offset="1" stop-color="#121417"/></linearGradient>'
        '<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF1D0" stop-opacity=".22"/><stop offset="1" stop-color="#FFF1D0" stop-opacity="0"/></linearGradient>')
    slot = FW / 7
    for i, (label, v, silver, gold) in enumerate(spec):
        cx = slot * (i + .5); tier = "gold" if v >= gold else "silver" if v >= silver else "bronze"
        nxt = {"bronze": silver, "silver": gold, "gold": gold}[tier]; frac = min(1, v / nxt)
        code = {"gold": "1ST", "silver": "2ND", "bronze": "3RD"}[tier]; m = f"url(#m_{tier})"
        c.add(f'<polygon class="beam" style="animation-delay:-{i*1.3:.1f}s" points="{cx-9:.0f},70 {cx-78:.0f},350 {cx+78:.0f},350 {cx+9:.0f},70" fill="url(#beam)"/>'
              f'<rect x="{cx-16:.0f}" y="58" width="32" height="14" rx="5" fill="#2A2D33"/><ellipse cx="{cx:.0f}" cy="72" rx="12" ry="3.5" fill="#FFF1D0"/>')
        ped = (f'<path d="M{cx-56:.0f} 306V352A56 14 0 0 0 {cx+56:.0f} 352V306Z" fill="url(#ped)"/><ellipse cx="{cx:.0f}" cy="306" rx="56" ry="14" fill="#2F3238" stroke="#4A4F57"/>'
               f'<ellipse cx="{cx:.0f}" cy="306" rx="40" ry="9" fill="none" stroke="{TANG}" stroke-opacity=".5"/>')
        c.add(ped)
        c.add(f'<ellipse class="shd" style="transform-origin:{cx:.0f}px 304px;animation-delay:-{i*.45:.2f}s" cx="{cx:.0f}" cy="304" rx="34" ry="7" fill="#000" opacity=".5"/>')
        cup = (f'<g class="tf" style="animation-delay:-{i*.45:.2f}s"><g transform="translate({cx:.0f} 150)">'
               f'<path d="M-44 14C-76 14 -74 56 -36 62M44 14C76 14 74 56 36 62" fill="none" stroke="{m}" stroke-width="9" stroke-linecap="round"/>'
               f'<path d="M-46 0H46C46 54 26 80 0 84C-26 80 -46 54 -46 0Z" fill="{m}"/><ellipse cx="0" cy="0" rx="46" ry="7" fill="{m}" stroke="#00000055"/>'
               f'<ellipse cx="0" cy="0" rx="40" ry="5" fill="#00000040"/>'
               f'<rect x="-6" y="82" width="12" height="26" fill="{m}"/><rect x="-30" y="106" width="60" height="12" rx="4" fill="{m}"/><rect x="-40" y="116" width="80" height="11" rx="3" fill="{m}"/>'
               + c.text(1.5, 47.5, code, "b8", 22, "#000000", "middle", extra='opacity=".45"') + c.text(0, 46, code, "b8", 22, "#FFF8E0", "middle", extra='opacity=".92"')
               + '</g></g>')
        c.add(cup)
        c.add(c.text(cx, 392, label, "b7", 17, TEXT, "middle") + c.text(cx, 413, tier, "m", 12, METALS[tier][2] if tier != "bronze" else "#F2C494", "middle")
              + f'<rect x="{cx-52:.0f}" y="424" width="104" height="7" rx="3.5" fill="#1C1E22"/><rect x="{cx-52:.0f}" y="424" width="{104*frac:.1f}" height="7" rx="3.5" fill="{SAGE if tier=="gold" else TANG}"/>'
              + c.text(cx, 452, f"{fmt_num(v) if isinstance(v,int) else v} / {nxt}" if tier != "gold" else f"{fmt_num(v) if isinstance(v,int) else v} \u00b7 max tier", "m", 12, MUTED, "middle"))
    c.sample_tag()
    c.anim("""@keyframes tf{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}.tf{animation:tf 3.6s ease-in-out infinite}
@keyframes shd{0%,100%{transform:scale(1)}50%{transform:scale(.82)}}.shd{animation:shd 3.6s ease-in-out infinite}
@keyframes beam{0%,100%{opacity:.75}50%{opacity:1}}.beam{animation:beam 4.4s ease-in-out infinite}""")
    return c

# ================================================================== 9. achievements
GLYPHS = {  # original drawn glyphs, 24x24: (path, mode)
    "Pull Shark": ("M3 19c3-1 5-5 6-10l1.5-6c3 3.5 5.5 7 5.5 11 2 .2 3.4 1.4 4 3.5z M8 21h9", "f"),
    "Quickdraw": ("M13.5 2 5 13.5h6L9.5 22 19 10h-6.2z", "f"),
    "YOLO": ("M10.4 3h3.2l-.8 11h-1.6zM12 17.1a2 2 0 1 1 0 4 2 2 0 0 1 0-4z", "f"),
    "Starstruck": ("M12 2l3 6.5 7 .9-5.1 4.9 1.3 7L12 17.8 5.8 21.3l1.3-7L2 9.4l7-.9z", "f"),
    "Galaxy Brain": ("M12 12m-1 0a1 1 0 1 1 2 0a3 3 0 1 1-4 0a5 5 0 1 1 8 0a7 7 0 1 1-10-5", "s"),
    "Pair Extraordinaire": ("M8.5 5a4.3 4.3 0 1 0 0 8.6 4.3 4.3 0 0 0 0-8.6zM15.5 10.4a4.3 4.3 0 1 0 0 8.6 4.3 4.3 0 0 0 0-8.6z", "f"),
    "Arctic Code Vault Contributor": ("M12 2v20M3.3 7l17.4 10M3.3 17 20.7 7M9 3.5l3 2.5 3-2.5M9 20.5l3-2.5 3 2.5", "s"),
    "Heart On Your Sleeve": ("M12 21s-8-5.3-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 5.7-8 11-8 11z", "f"),
    "Public Sponsor": ("M12 21s-8-5.3-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 5.7-8 11-8 11z", "f"),
    "Open Sourcerer": ("M12 2l2.4 5.6 6 .6-4.5 4 1.3 6L12 15.2 6.8 18.2l1.3-6-4.5-4 6-.6z M12 20v3", "s"),
}
GENERIC = ("M12 3a6 6 0 1 0 0 12 6 6 0 0 0 0-12zM8.5 14.5 6 21l6-3 6 3-2.5-6.5", "f")

def hexpts(cx, cy, r, rot=90):
    return " ".join(f"{cx + r*math.cos(math.radians(rot + 60*k)):.1f},{cy + r*math.sin(math.radians(rot + 60*k)):.1f}" for k in range(6))

def card_achievements(ach, sample):
    cols = 8; r = 56; rows = (len(ach) + cols - 1) // cols; H = 130 + rows * 190
    c = Card("achievements", FW, H, sample=sample)
    c.add(c.text(40, 52, "GitHub Achievements", "b8", 26) + c.text(40, 76, f"{len(ach)} unlocked", "m", 13, MUTED))
    palette = [TANG, BUTTER, SAGE, BLUSH]
    for i, (name, tier) in enumerate(ach):
        row, col = divmod(i, cols); n_in_row = min(cols, len(ach) - row * cols)
        cx = FW / 2 + (col - (n_in_row - 1) / 2) * 150; cy = 160 + row * 190; colr = palette[i % 4]
        gp, mode = GLYPHS.get(name, GENERIC)
        glyph = (f'<path d="{gp}" fill="{DARK}"/>' if mode == "f" else f'<path d="{gp}" fill="none" stroke="{DARK}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
        chip = ""
        if tier > 1:
            chip = (f'<circle cx="{cx+r*0.78:.1f}" cy="{cy+r*0.72:.1f}" r="17" fill="{BG}" stroke="{colr}" stroke-width="2.5"/>'
                    + c.text(cx + r * 0.78, cy + r * 0.72 + 5.5, f"x{tier}", "b8", 15, TEXT, "middle"))
        c.add(f'<g class="hx" style="transform-origin:{cx:.0f}px {cy}px;animation-delay:{i*0.18:.2f}s">'
              f'<polygon points="{hexpts(cx,cy,r+6)}" fill="{shade(colr,-.55)}"/><polygon points="{hexpts(cx,cy,r)}" fill="{colr}" stroke="{shade(colr,.35)}" stroke-width="2"/>'
              f'<polygon points="{hexpts(cx,cy,r-12)}" fill="{shade(colr,.28)}" opacity=".55"/>'
              f'<g transform="translate({cx-25.2:.1f} {cy-25.2:.1f}) scale(2.1)">{glyph}</g>{chip}</g>')
        c.add(c.text(cx, cy + r + 38, name, "b7", fit(name, "b7", 15, 138), TEXT, "middle"))
    c.sample_tag()
    c.anim("""@keyframes hx{0%{transform:rotate(-200deg) scale(0);opacity:0}12%{transform:rotate(8deg) scale(1.1);opacity:1}16%,58%{transform:none;opacity:1}63%{transform:scaleX(.04)}69%,100%{transform:none;opacity:1}}
.hx{animation:hx 9s ease-out infinite}""")
    return c

# ================================================================== 10. competitive programming
SOLID = [TANG, BLUSH, SAGE, BUTTER]
def card_cp(i, p):
    w, h = 310, 252; c = Card(f"cp-{p['slug']}", w, h, bg=None); col = SOLID[i]
    c.d(f'<clipPath id="cc"><rect x="0" y="10" width="{w}" height="{h-20}" rx="22"/></clipPath><linearGradient id="shn" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    solved = p.get("solved"); val = fmt_num(solved) if solved is not None else "\u2014"
    nxt = next((m for m in (50, 100, 250, 500, 1000, 2000) if (solved or 0) < m), 2000); frac = min(1, (solved or 0) / nxt)
    handle = f'@{p["handle"]}' if p.get("handle") else "handle not set yet"
    body = (f'<rect x="0" y="10" width="{w}" height="{h-20}" rx="22" fill="{col}"/>'
            f'<g clip-path="url(#cc)"><g transform="rotate(-12 240 170)">{icon(p["slug"], 232, 168, 170, fill=DARK, extra="opacity=\".13\"")}</g>'
            f'<rect class="shine" style="animation-delay:{i*0.8}s" x="-140" y="0" width="90" height="{h}" fill="url(#shn)" transform="skewX(-18)"/></g>'
            + c.text(24, 56, p["name"], "b8", fit(p["name"], "b8", 26, 262), DARK) + c.text(24, 80, handle, "m", 13, DARK, extra='opacity=".65"')
            + c.text(24, 158, val, "b8", 66, DARK) + c.text(24, 182, p["label"], "m", 13, DARK, extra='opacity=".7"')
            + f'<rect x="24" y="200" width="{w-48}" height="10" rx="5" fill="{DARK}" opacity=".16"/><rect x="24" y="200" width="{(w-48)*frac:.1f}" height="10" rx="5" fill="{DARK}" opacity=".85"/>'
            + c.text(w - 24, 230, f"next: {nxt}", "m", 11, DARK, "end", extra='opacity=".6"'))
    c.add(f'<g class="flt" style="animation-delay:-{i*0.9}s">{body}</g>')
    c.anim("""@keyframes flt{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}.flt{animation:flt 4.2s ease-in-out infinite}
@keyframes shine{0%,55%{transform:skewX(-18deg) translateX(0)}100%{transform:skewX(-18deg) translateX(560px)}}.shine{transform:skewX(-18deg);animation:shine 5s ease-in-out infinite}""")
    return c

# ================================================================== 11. project cards
def card_project(i, pr, D):
    w, h = HW, 250; c = Card(f"project-{i+1}", w, h, bg=None); col = SOLID[i]
    lang, lcol = pr["lang"], pr["lang_color"]
    if pr.get("repo") and pr["repo"] in D.get("pinned_langs", {}): lang, lcol = D["pinned_langs"][pr["repo"]]
    c.d(f'<clipPath id="cc"><rect x="0" y="6" width="{w}" height="{h-12}" rx="20"/></clipPath><linearGradient id="shn" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".42"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    nm = pr["name"]; nf = fit(nm, "b8", 28, 380); nw = FONTS["b8"].width(nm, nf)
    chip = pr["status"]; cw = FONTS["m"].width(chip, 12) + 24
    desc = wrap(pr["desc"], "b5", 17, w - 64)
    if len(desc) > 3: desc = desc[:3]; desc[-1] = desc[-1].rstrip(".,") + "\u2026"
    body = (f'<rect x="0" y="6" width="{w}" height="{h-12}" rx="20" fill="{col}"/><g clip-path="url(#cc)">'
            f'<g transform="translate({w-120} 120) rotate(-10)">{icon("github", 0, 0, 190, fill=DARK, extra="opacity=\".09\"")}</g>'
            f'<rect class="shine" style="animation-delay:{i*1.1}s" x="-140" y="0" width="100" height="{h}" fill="url(#shn)" transform="skewX(-18)"/></g>'
            f'<g transform="translate(30 30) scale(1.05)"><path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2zM4 19a2 2 0 0 1 2-2h13" fill="none" stroke="{DARK}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>'
            + c.text(66, 55, nm, "b8", nf, DARK)
            + f'<rect x="{66+nw+14:.1f}" y="35" width="{cw:.1f}" height="26" rx="13" fill="none" stroke="{DARK}" stroke-width="1.6" opacity=".8"/>'
            + c.text(66 + nw + 14 + cw / 2, 53, chip, "m", 12, DARK, "middle"))
    for j, ln in enumerate(desc): body += c.text(32, 100 + j * 25, ln, "b5", 17, DARK, extra='opacity=".85"')
    x = 32; y = 205
    lw = FONTS["b7"].width(lang, 14) + 44
    body += (f'<rect x="{x}" y="{y-20}" width="{lw:.1f}" height="32" rx="16" fill="{DARK}"/><circle cx="{x+18}" cy="{y-4}" r="6" fill="{lcol}"/>'
             + c.text(x + 32, y + 1, lang, "b7", 14, TEXT)); x += lw + 12
    for s in pr["icons"]:
        body += f'<rect x="{x}" y="{y-20}" width="32" height="32" rx="10" fill="{DARK}" opacity=".12"/>' + icon(s, x + 16, y - 4, 18, fill=DARK); x += 42
    for t in pr["chips"]:
        tw = FONTS["m"].width(t, 12) + 22
        body += f'<rect x="{x}" y="{y-20}" width="{tw:.1f}" height="32" rx="10" fill="{DARK}" opacity=".12"/>' + c.text(x + tw / 2, y + 0.5, t, "m", 12, DARK, "middle"); x += tw + 10
    c.add(f'<g class="flt" style="animation-delay:-{i*1.2}s">{body}</g>')
    c.anim("""@keyframes flt{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}.flt{animation:flt 4.6s ease-in-out infinite}
@keyframes shine{0%,55%{transform:skewX(-18deg) translateX(0)}100%{transform:skewX(-18deg) translateX(900px)}}.shine{transform:skewX(-18deg);animation:shine 6s ease-in-out infinite}""")
    return c

# ================================================================== 12. buttons + footer
def card_button(i, ln):
    w, h = 190, 64; c = Card(f"btn-{ln['name'].lower()}", w, h, radius=16); col = ln["color"]
    c.d(f'<linearGradient id="ul" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{col}" stop-opacity="0"/><stop offset=".5" stop-color="{col}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></linearGradient>'
        f'<filter id="gl" x="-20%" y="-300%" width="140%" height="700%"><feGaussianBlur stdDeviation="3"/></filter>')
    nf = fit(ln["name"], "b7", 15, 110); tw = FONTS["b7"].width(ln["name"], nf); x0 = (w - (24 + 10 + tw)) / 2
    c.add(f'<rect x="30" y="{h-14}" width="{w-60}" height="3" rx="1.5" fill="url(#ul)" filter="url(#gl)" class="glow"/><rect x="30" y="{h-13}" width="{w-60}" height="2" rx="1" fill="url(#ul)"/>'
          + icon(ln["slug"], x0 + 12, 30, 24, fill=col) + c.text(x0 + 34, 36, ln["name"], "b7", nf, TEXT))
    c.anim("@keyframes glow{0%,100%{opacity:.35}50%{opacity:1}}.glow{animation:glow 2.8s ease-in-out infinite}")
    return c

def card_footer():
    msg = CFG["footer"]; fs = 21; cw = FONTS["m"].width("W", fs); W = cw * len(msg); pre = "$ echo "
    w, h = FW, 92; c = Card("footer", w, h); x0 = (w - cw * (len(pre) + len(msg) + 2)) / 2 + cw * len(pre); y = 56
    n = len(msg)
    c.add(c.text(x0 - cw * len(pre), y, pre, "m", fs, SAGE) + c.text(x0 - cw * 0, y, "\u201c", "m", fs, MUTED))
    x0 += cw
    c.add(c.text(x0, y, msg, "m", fs, TEXT) + c.text(x0 + W, y, "\u201d", "m", fs, MUTED)
          + f'<rect class="fc" style="transform:translateX({W:.1f}px)" x="{x0-2:.1f}" y="{y-fs-2}" width="{W+6:.1f}" height="{fs+14}" fill="{BG}"/>'
          + f'<rect class="fc fcur" style="transform:translateX({W:.1f}px)" x="{x0:.1f}" y="{y-fs+2}" width="{cw*.62:.1f}" height="{fs}" fill="{TANG}"/>')
    c.chars.setdefault("m", set()).update("\u201c\u201d")
    c.anim(f"""@keyframes ft{{0%,6%{{transform:translateX(0);animation-timing-function:steps({n})}}58%,90%{{transform:translateX({W:.1f}px)}}100%{{transform:translateX(0)}}}}
.fc{{animation:ft 9s linear infinite}}@keyframes cur{{0%,49%{{opacity:1}}50%,100%{{opacity:.15}}}}""")
    return c

# ================================================================== README + main
def write_readme():
    u = USER; i = lambda n, w="100%", alt="": f'<img src="profile/cards/{n}.svg" width="{w}" alt="{alt or n}"/>'
    a = lambda url, inner: f'<a href="{url}">{inner}</a>'
    cp = "".join(a(p["url"] if not p.get("handle") else p["url"], i(f"cp-{p['slug']}", "24.5%", p["name"])) for p in CFG["platforms"])
    pj = [a(p["url"], i(f"project-{k+1}", "49%", p["name"])) for k, p in enumerate(CFG["projects"])]
    bt = "".join(a(l["url"], i(f"btn-{l['name'].lower()}", "13.4%", l["name"])) for l in CFG["links"])
    md = f"""<div align="center">

{i("header", alt=f"{CFG['name']} \u2014 GitHub profile")}

<img src="https://komarev.com/ghpvc/?username={u}&color=FF8A3D&style=for-the-badge&label=PROFILE+VIEWS" alt="profile views"/>

{i("about", alt="About me, as a chat")}

{i("tech-stack", alt="Tech stack")}

{i("stats", "49%", "GitHub stats")}{i("languages", "49%", "Most used languages")}

{i("streak", alt="Contribution streak")}

{i("tetris", alt="Contribution Tetris")}

{i("activity", alt="Contribution activity, last 60 days")}

{i("trophies", alt="Trophy cabinet")}

{i("achievements", alt="GitHub achievements")}

{cp}

{pj[0]}{pj[1]}
{pj[2]}{pj[3]}

{bt}

{i("footer", alt=CFG["footer"])}

</div>
"""
    (ROOT.parent / "README.md").write_text(md, encoding="utf-8"); print("  README.md")

def main():
    print("rendering", "(STATIC)" if STATIC else "", "cards \u2192", OUT)
    D = get_data(); av, av_sample = get_avatar(); ach, ach_sample = get_achievements()
    if D["sample"] is False and av_sample: pass
    cards = [card_header(D, av, av_sample), card_about(D, av), card_tech(), card_stats(D), card_langs(D), card_streak(D), card_tetris(D),
             card_activity(D), card_trophies(D), card_achievements(ach, ach_sample)]
    cards += [card_cp(i, p) for i, p in enumerate(CFG["platforms"])]
    cards += [card_project(i, p, D) for i, p in enumerate(CFG["projects"])]
    cards += [card_button(i, l) for i, l in enumerate(CFG["links"])] + [card_footer()]
    for c in cards: c.save()
    if not os.environ.get("CARDS_DIR"): write_readme()

if __name__ == "__main__":
    main()
