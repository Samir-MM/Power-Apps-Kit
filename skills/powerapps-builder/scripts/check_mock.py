#!/usr/bin/env python3
"""Check a proposal built by build_mock.py in a real browser before handing it over.

For every role, screen and width of the viewer it reports:
  - content that overflows sideways out of its screen;
  - text below WCAG 2.2 AA contrast against the pixels actually behind it
    (light theme, and dark theme when the mock has a [data-theme-mode="dark"] control);
  - [data-destructive] controls that do not open a [role="alertdialog"] confirmation
    (inside rows marked [data-reveal], after choosing the row);
  - console errors.

Usage: python3 check_mock.py screens/<slug>/design/proposal.html [--browser <chromium path>]
Needs: playwright (pip install playwright) and Pillow. Exit code 1 when anything fails.
"""
import argparse
import glob
import io
import os
import sys
from pathlib import Path

WIDTHS = ("Móvil", "Tablet", "Escritorio")
ARTICLE = ".preview:not([hidden]) article"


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
TEXTS = """()=>{const a=document.querySelector('%s');const out=[];const ar=a.getBoundingClientRect();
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
return out}""" % ARTICLE

# Elements whose right edge leaves the screen without a scrolling ancestor to hold them
OVERFLOW = """()=>{const a=document.querySelector('%s');const ar=a.getBoundingClientRect();const out=[];
for(const el of a.querySelectorAll('*')){if(!el.offsetParent)continue;const b=el.getBoundingClientRect();
 if(b.width===0||b.right<=ar.right+1)continue;let held=false;
 for(let e=el.parentElement;e&&e!==a;e=e.parentElement){if(getComputedStyle(e).overflowX!=='visible'){held=true;break}}
 if(!held)out.push((el.className&&el.className.baseVal===undefined?'.'+String(el.className).split(' ')[0]:el.tagName)+' +'+Math.round(b.right-ar.right)+'px')}
return out.slice(0,3)}""" % ARTICLE


def launch(playwright, browser_path):
    if browser_path:
        return playwright.chromium.launch(executable_path=browser_path)
    try:
        return playwright.chromium.launch()
    except Exception:
        found = glob.glob(os.path.expanduser("~/Library/Caches/ms-playwright/chromium-*/*/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")) \
            + glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome"))
        if not found:
            raise SystemExit("error: no Chromium found; run 'python3 -m playwright install chromium' or pass --browser")
        return playwright.chromium.launch(executable_path=sorted(found)[-1])


def choices(page, label):
    box = page.locator(f'#tools [aria-label="{label}"]')
    if not box.count():
        return []
    select = box.locator("select")
    if select.count():
        return [o for o in select.locator("option").all_text_contents()]
    return box.locator("button").all_text_contents()


def pick(page, label, value):
    box = page.locator(f'#tools [aria-label="{label}"]')
    if box.locator("select").count():
        box.locator("select").select_option(value)
    else:
        box.locator(f'button:text-is("{value}")').click()
    page.wait_for_timeout(150)


def audit_contrast(page, where):
    from PIL import Image
    fails = []
    items = page.evaluate(TEXTS)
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


def _check_trigger(page, trigger, where):
    name = (trigger.get_attribute("aria-label") or trigger.inner_text() or "control").strip()[:30]
    trigger.click()
    page.wait_for_timeout(100)
    if not page.locator(f'{ARTICLE} [role="alertdialog"]:visible').count():
        return [f"destructive {where}: '{name}' deletes without a confirmation dialog"]
    page.keyboard.press("Escape")
    page.wait_for_timeout(100)
    if page.locator(f'{ARTICLE} [role="alertdialog"]:visible').count():
        return [f"destructive {where}: '{name}' confirmation does not close with Esc"]
    return []


def audit_destructive(page, where):
    """Check every [data-destructive] control; rows marked [data-reveal] show theirs once chosen."""
    fails = []
    loose = page.locator(f"{ARTICLE} [data-destructive]:visible")
    for k in range(loose.count()):
        trigger = loose.nth(k)
        if trigger.evaluate("e=>!e.closest('[data-reveal]')"):
            fails += _check_trigger(page, trigger, where)
    rows = page.locator(f"{ARTICLE} [data-reveal]:visible")
    for k in range(rows.count()):
        row = rows.nth(k)
        row.locator("td, *").first.click(position={"x": 4, "y": 4})
        page.wait_for_timeout(80)
        triggers = row.locator("[data-destructive]:visible")
        for j in range(triggers.count()):
            fails += _check_trigger(page, triggers.nth(j), where)
    return fails


def current_screen(page):
    return page.locator(ARTICLE).get_attribute("data-name") or "screen"


def set_dark(page):
    """Press the mock's own dark-theme control; returns False when the mock has none."""
    return page.evaluate("""()=>{const b=document.querySelector('[data-theme-mode="dark"]');if(!b)return false;b.click();return true}""")


def run(path, browser_path=None):
    from playwright.sync_api import sync_playwright
    url = Path(path).resolve().as_uri()
    problems, errors = [], []
    with sync_playwright() as p:
        browser = launch(p, browser_path)
        page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: m.type == "error" and errors.append(m.text))
        page.goto(url)
        roles = choices(page, "Rol") or [None]
        widest = None
        for role in roles:
            if role:
                pick(page, "Rol", role)
            screens = choices(page, "Pantalla") or [None]
            if widest is None or len(screens) >= len(widest[1]):
                widest = (role, screens)
            for screen in screens:
                if screen:
                    pick(page, "Pantalla", screen)
                name = current_screen(page)
                for width in WIDTHS:
                    pick(page, "Ancho", width)
                    for item in page.evaluate(OVERFLOW):
                        problems.append(f"overflow {role or 'all'}/{name}/{width}: {item}")
        role, screens = widest
        if role:
            pick(page, "Rol", role)
        themes = ["light"]
        for theme in ("light", "dark"):
            if theme == "dark":
                if not set_dark(page):
                    break
                themes.append("dark")
            for screen in screens:
                if screen:
                    pick(page, "Pantalla", screen)
                for width in WIDTHS:
                    pick(page, "Ancho", width)
                    problems += audit_contrast(page, f"{theme}/{current_screen(page)}/{width}")
        page.reload()
        if role:
            pick(page, "Rol", role)
        pick(page, "Ancho", "Escritorio")
        for screen in screens:
            if screen:
                pick(page, "Pantalla", screen)
            problems += audit_destructive(page, current_screen(page))
        browser.close()
    problems += [f"console: {e}" for e in errors]
    return problems, themes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("proposal", help="path to design/proposal.html")
    parser.add_argument("--browser", help="Chromium executable when Playwright's own is not installed")
    args = parser.parse_args(argv)
    problems, themes = run(args.proposal, args.browser)
    for line in problems:
        print(line)
    print(f"{len(problems)} problem(s); themes checked: {', '.join(themes)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
