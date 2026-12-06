#!/usr/bin/env python3
"""Layout check: renders STATIC final frames, opens each SVG in headless Chromium and reports
text that overlaps other text or leaves the card. Needs: pip install playwright && playwright install chromium"""
import os, subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
root = Path(__file__).resolve().parent
tmp = tempfile.mkdtemp()
subprocess.run([sys.executable, str(root / "render.py")], env={**os.environ, "STATIC": "1", "CARDS_DIR": tmp}, check=True, stdout=subprocess.DEVNULL)
JS = """() => {
  const vis = e => { for (let n = e; n && n.nodeType === 1; n = n.parentNode) { const s = getComputedStyle(n); if (s.opacity === '0' || s.display === 'none') return false; } return true; };
  const W = +document.documentElement.getAttribute('width'), H = +document.documentElement.getAttribute('height');
  const T = [...document.querySelectorAll('text')].filter(vis).map(t => { const r = t.getBoundingClientRect(); return {s: t.textContent, x: r.x, y: r.y + r.height*.2, w: r.width, h: r.height*.6}; });
  const out = [];
  T.forEach(a => { if (a.x < 0 || a.y < 0 || a.x + a.w > W + 0.5 || a.y + a.h > H) out.push('outside: ' + a.s); });
  for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) {
    const a = T[i], b = T[j]; if (a.s === b.s) continue;
    const ox = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x), oy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
    if (ox > 2 && oy > 2) out.push('overlap: "' + a.s + '" x "' + b.s + '"');
  }
  return out; }"""
bad = 0
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    for f in sorted(Path(tmp).glob("*.svg")):
        pg.goto(f"file://{f}"); pg.wait_for_timeout(150); res = pg.evaluate(JS)
        print(("FAIL " if res else "ok   ") + f.name); bad += bool(res)
        for r in res: print("      ", r)
    b.close()
sys.exit(1 if bad else 0)
