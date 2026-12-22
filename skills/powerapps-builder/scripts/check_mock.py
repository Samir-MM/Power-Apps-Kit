#!/usr/bin/env python3
"""Check the A/B comparison built by build_mock.py in a real browser before showing it.

For both variants and every width of the viewer it reports:
  - content that overflows sideways out of its screen;
  - text below WCAG 2.2 AA contrast against the pixels actually behind it;
  - console errors.

Usage: python3 check_mock.py screens/<slug>/design/variations.html [--browser <chromium path>]
Needs: playwright (pip install playwright) and Pillow. Exit code 1 when anything fails.
"""
import argparse
import glob
import io
import os
import sys
from pathlib import Path

WIDTHS = ("Móvil", "Tablet", "Escritorio")
ARTICLES = ".preview article"


def luminance(rgb):
    def channel(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb[:3]
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def required_ratio(font_px, weight):
    """WCAG large text is 24 px, or 18.66 px bold; it needs 3:1 instead of 4.5:1."""
    return 3.0 if font_px >= 24 or (font_px >= 18.66 and weight >= 700) else 4.5


# Visible text nodes not clipped by a scrolling or hidden-overflow ancestor
TEXTS = """i=>{const a=document.querySelectorAll('%s')[i];const out=[];const ar=a.getBoundingClientRect();
const w=document.createTreeWalker(a,NodeFilter.SHOW_TEXT);let n;
while(n=w.nextNode()){const t=n.textContent.trim();if(!t)continue;const el=n.parentElement;
 const cs=getComputedStyle(el);if(!el.offsetParent&&cs.position!=='fixed')continue;
 if(cs.visibility==='hidden'||+cs.opacity===0)continue;
 const r=document.createRange();r.selectNodeContents(n);const b=r.getBoundingClientRect();
 if(b.width<2||b.height<2||b.bottom<ar.top||b.top>ar.bottom)continue;
 let v={l:b.left,t:b.top,r:b.right,b:b.bottom};
 for(let e=el;e&&e!==document.body;e=e.parentElement){const s=getComputedStyle(e);
  if(s.overflowX!=='visible'||s.overflowY!=='visible'||e===a){const q=e.getBoundingClientRect();
   v={l:Math.max(v.l,q.left),t:Math.max(v.t,q.top),r:Math.min(v.r,q.right),b:Math.min(v.b,q.bottom)}}}
 if((v.r-v.l)*(v.b-v.t)<.9*b.width*b.height)continue;
 let op=1;for(let e=el;e&&e!==a;e=e.parentElement)op*=+getComputedStyle(e).opacity;
 out.push({t:t.slice(0,40),x:b.x,y:b.y,w:b.width,h:b.height,c:cs.color.match(/[\\d.]+/g).map(Number),
  op,fs:parseFloat(cs.fontSize),fw:+cs.fontWeight})}
return out}""" % ARTICLES

# Elements whose right edge leaves the screen without a scrolling ancestor to hold them
OVERFLOW = """i=>{const a=document.querySelectorAll('%s')[i];const ar=a.getBoundingClientRect();const out=[];
for(const el of a.querySelectorAll('*')){if(!el.offsetParent)continue;const b=el.getBoundingClientRect();
 if(b.width===0||b.right<=ar.right+1)continue;let held=false;
 for(let e=el.parentElement;e&&e!==a;e=e.parentElement){if(getComputedStyle(e).overflowX!=='visible'){held=true;break}}
 if(!held)out.push((el.className&&el.className.baseVal===undefined?'.'+String(el.className).split(' ')[0]:el.tagName)+' +'+Math.round(b.right-ar.right)+'px')}
return out.slice(0,3)}""" % ARTICLES


def launch(playwright, browser_path):
    if browser_path:
        return playwright.chromium.launch(executable_path=browser_path)
    try:
        return playwright.chromium.launch()
    except Exception:
        found = glob.glob(os.path.expanduser("~/Library/Caches/ms-playwright/chromium-*/*/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")) \
            + glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome"))
        if not found:
            for channel in ("chrome", "msedge"):   # the browser the person already has
                try:
                    return playwright.chromium.launch(channel=channel)
                except Exception:
                    continue
            raise SystemExit("error: no Chromium found; run 'python3 -m playwright install chromium' or pass --browser")
        return playwright.chromium.launch(executable_path=sorted(found)[-1])


def audit_contrast(page, index, where):
    from PIL import Image
    fails = []
    items = page.evaluate(TEXTS, index)
    page.add_style_tag(content=".preview *{color:transparent!important;text-shadow:none!important}")
    shot = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
    page.evaluate("document.head.lastElementChild.remove()")
    for it in items:
        box = shot.crop((int(it["x"]), int(it["y"]), int(it["x"] + it["w"]), int(it["y"] + it["h"])))
        flat = box.get_flattened_data() if hasattr(box, "get_flattened_data") else box.getdata()
        pixels = sorted(flat, key=luminance)
        if not pixels:
            continue
        c = it["c"]
        alpha = (c[3] if len(c) > 3 else 1) * it["op"]
        worst = min(
            contrast(tuple(c[i] * alpha + bg[i] * (1 - alpha) for i in range(3)), bg)
            for bg in (pixels[min(len(pixels) - 1, int(len(pixels) * q))] for q in (0.1, 0.5, 0.9))
        )
        need = required_ratio(it["fs"], it["fw"])
        if worst < need:
            fails.append(f"contrast {where}: '{it['t']}' {worst:.2f} < {need}")
    return fails


def run(path, browser_path=None):
    from playwright.sync_api import sync_playwright
    problems, errors = [], []
    with sync_playwright() as p:
        browser = launch(p, browser_path)
        page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: m.type == "error" and errors.append(m.text))
        page.goto(Path(path).resolve().as_uri())
        for width in WIDTHS:
            page.locator(f'#tools button:text-is("{width}")').click()
            page.wait_for_timeout(150)
            for index, name in enumerate(page.locator(ARTICLES).evaluate_all("all=>all.map(a=>a.dataset.name)")):
                where = f"{name}/{width}"
                problems += [f"overflow {where}: {item}" for item in page.evaluate(OVERFLOW, index)]
                problems += audit_contrast(page, index, where)
        browser.close()
    return problems + [f"console: {e}" for e in errors]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("variations", help="path to design/variations.html")
    parser.add_argument("--browser", help="Chromium executable when Playwright's own is not installed")
    args = parser.parse_args(argv)
    problems = run(args.variations, args.browser)
    for line in problems:
        print(line)
    print(f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
