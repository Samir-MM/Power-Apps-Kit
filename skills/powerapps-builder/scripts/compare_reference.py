#!/usr/bin/env python3
"""Put a reference image and the same view of the built app side by side, at the same size, and measure both.

Usage:
  python3 compare_reference.py <design/preview.html> <reference.png> --name customer \\
      [--crop X,Y,W,H] [--click btnWelcomeStart --click btnPerson:0] [--browser <chromium path>]

--crop leaves out the device frame and backdrop of the reference. --click opens the view, in order: control names of
the app, with :N for the Nth row of a gallery (0 is the first). Writes validation/screenshots/compare-<name>.png in the
project and prints the row height of the tables on each side. The picture is for you to look at: list every difference
in density, weight, color, lines and alignment, fix the generator and run it again.
Needs: playwright (pip install playwright) and Pillow.
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core/powerapps-yaml/build"))
from check_mock import launch  # noqa: E402
import project_tree  # noqa: E402

RESIZE = """([w, h]) => {
  preview.app.width = w; preview.app.height = h;
  for (const id of ['frame', 'holder']) Object.assign(document.getElementById(id).style, {width: w + 'px', height: h + 'px', transform: 'none'});
  preview.page.draw();
}"""


def row_height(image, share=0.4):
    """Most common distance in px between horizontal hairlines that cross a good part of the image, or None."""
    from PIL import Image, ImageChops
    gray = image.convert("L")
    w, h = gray.size
    lines = None
    for step in (-2, 2):   # a hairline is darker than what is above and below it; scaled images draw it 2 px thick
        moved = gray.copy()
        moved.paste(gray, (0, step))
        darker = ImageChops.subtract(moved, gray).point(lambda v: 255 if v >= 5 else 0)
        lines = darker if lines is None else ImageChops.darker(lines, darker)
    column = lines.resize((1, h), Image.Resampling.BOX)
    values = column.tobytes()
    found = [y for y in range(1, h - 1) if values[y] >= 255 * share]
    found = [y for y in found if y - 1 not in found]
    gaps = Counter(b - a for a, b in zip(found, found[1:]) if 24 <= b - a <= 120)
    if not gaps:
        return None
    gap, times = gaps.most_common(1)[0]
    return gap if times >= 3 else None


def capture(preview, size, clicks, browser_path=None):
    """The app at the given size after pressing the controls in order, as a Pillow image."""
    import io

    from PIL import Image
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = launch(p, browser_path)
        page = browser.new_page(viewport={"width": size[0] + 120, "height": size[1] + 140}, device_scale_factor=1)
        page.set_default_timeout(3000)
        page.goto(Path(preview).resolve().as_uri())
        page.wait_for_function("window.preview")
        page.evaluate(RESIZE, list(size))
        for click in clicks:
            name, _, row = click.partition(":")
            try:
                page.locator(f'[data-name="{name}"]:visible').nth(int(row or 0)).click()
            except Exception as problem:
                raise SystemExit(f"error: '{click}' cannot be pressed in the preview: {str(problem).splitlines()[0]}")
            page.wait_for_timeout(150)
        page.mouse.move(0, 0)
        shot = page.locator("#frame").screenshot()
        browser.close()
    return Image.open(io.BytesIO(shot)).convert("RGB")


def side_by_side(reference, built, gap=24):
    from PIL import Image
    sheet = Image.new("RGB", (reference.width + gap + built.width, max(reference.height, built.height)), "#D4D4D4")
    sheet.paste(reference, (0, 0))
    sheet.paste(built, (reference.width + gap, 0))
    return sheet


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("preview", type=Path, help="the project's design/preview.html")
    parser.add_argument("reference", type=Path, help="reference image")
    parser.add_argument("--name", required=True, help="name of the view: compare-<name>.png")
    parser.add_argument("--crop", help="X,Y,W,H of the design inside the reference")
    parser.add_argument("--click", action="append", default=[], metavar="CONTROL[:ROW]")
    parser.add_argument("--browser", help="Chromium executable when none is found")
    args = parser.parse_args(argv)
    from PIL import Image
    reference = Image.open(args.reference).convert("RGB")
    if args.crop:
        try:
            x, y, w, h = (int(v) for v in args.crop.split(","))
        except ValueError:
            parser.error("--crop needs four whole numbers: X,Y,W,H")
        reference = reference.crop((x, y, x + w, y + h))
    if not project_tree.SLUG.fullmatch(args.name):
        parser.error("--name is lowercase letters, digits and hyphens: orders-list")
    built = capture(args.preview, reference.size, args.click, args.browser)
    out = args.preview.resolve().parents[1] / "validation/screenshots" / f"compare-{args.name}.png"
    project_tree.check_links(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    side_by_side(reference, built).save(out)
    print(out)
    sizes = [row_height(i) for i in (reference, built)]
    print("table rows: reference {}, app {}".format(*(f"{s} px" if s else "not measured" for s in sizes)))
    if all(sizes) and sizes[1] > sizes[0] * 1.15:
        print("the app's rows are more than 15% taller than the reference: lower TemplateSize")
    return 0


if __name__ == "__main__":
    sys.exit(main())
