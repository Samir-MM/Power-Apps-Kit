#!/usr/bin/env python3
"""Turn any SVG file into a classic Image control that shows it inline.

The output follows the form the user copied from Studio (2026-12-15):
  Image: ="data:image/svg+xml;utf8, "&EncodeUrl("<svg xmlns='...' ...>...</svg>")
EncodeUrl percent-encodes the markup, so '#' in colors does not end the data URI.
The SVG sits inside a Power Fx string, so attributes use single quotes and any
remaining double quote is doubled ("").

Usage: python3 svg_to_image.py icon.svg [--name imgIcon] [--label "Icon"]
                                [--color '#0F6CBD'] [--width 40] [--height 40] [--x 0] [--y 0]
Prints the control YAML (a control list, paste onto an open screen). Warnings go to stderr.
"""
import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SVG_NS = "http://www.w3.org/2000/svg"
PREFIX = '="data:image/svg+xml;utf8, "&EncodeUrl("'
DROP = [
    (re.compile(r"<\?xml.*?\?>", re.S), None),
    (re.compile(r"<!DOCTYPE[^>]*>", re.S | re.I), None),
    (re.compile(r"<!--.*?-->", re.S), None),
    (re.compile(r"<metadata\b.*?</metadata>", re.S), None),
    (re.compile(r"<script\b.*?</script>", re.S), "removed <script>: an Image never runs it"),
]
TAG = re.compile(r"<[^!?][^>]*>")
ATTR = re.compile(r'(\s[\w:.-]+)\s*=\s*"([^"]*)"')
ROOT = re.compile(r"<svg\b[^>]*>")


def warn(msg):
    print(f"warning: {msg}", file=sys.stderr)


def number(value):
    m = re.fullmatch(r"\s*([\d.]+)\s*(px)?\s*", value or "")
    return m.group(1) if m else None


def fix_root(tag, color):
    attrs = dict(re.findall(r'\s([\w:.-]+)\s*=\s*["\']([^"\']*)["\']', tag))
    extra = []
    if "xmlns" not in attrs:
        extra.append(f'xmlns="{SVG_NS}"')
    if "viewBox" not in attrs:
        w, h = number(attrs.get("width")), number(attrs.get("height"))
        if w and h:
            extra.append(f'viewBox="0 0 {w} {h}"')
        else:
            warn("no viewBox and no numeric width/height: the icon may not scale with the control")
    if not extra:
        return tag
    return tag[:4] + " " + " ".join(extra) + tag[4:]


def convert(text, color=None):
    text = text.lstrip("﻿")
    for pattern, note in DROP:
        if pattern.search(text) and note:
            warn(note)
        text = pattern.sub("", text)
    try:
        root = ET.fromstring(text.strip())
    except ET.ParseError as err:
        raise SystemExit(f"error: the SVG is not well-formed XML ({err})")
    if root.tag.split("}")[-1] != "svg":
        raise SystemExit("error: root element is not <svg>")
    if re.search(r'href\s*=\s*["\']https?:', text):
        warn("the SVG links an external file (href=http...); it may not load inside an Image")

    svg = re.sub(r">\s+<", "><", text.strip())
    svg = re.sub(r"\s+", " ", svg)
    svg = ROOT.sub(lambda m: fix_root(m.group(0), color), svg, count=1)
    if "currentColor" in svg:
        if color:
            svg = svg.replace("currentColor", color)
        else:
            warn("currentColor renders black inside an Image (verified in Studio); pass --color for another color")
    elif color and not re.search(r"<svg\b[^>]*\sfill\s*=", svg):
        svg = ROOT.sub(lambda m: m.group(0)[:-1] + f' fill="{color}">', svg, count=1)
    # Single quotes where the value allows it; Power Fx escapes the rest as "".
    svg = TAG.sub(lambda t: ATTR.sub(lambda a: f"{a.group(1)}='{a.group(2)}'" if "'" not in a.group(2) else a.group(0), t.group(0)), svg)
    svg = svg.replace('"', '""')
    return PREFIX + svg + '")'


def label_from(path):
    words = re.sub(r"[_\-]+", " ", Path(path).stem).strip()
    return words[:1].upper() + words[1:] if words else "Icon"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("svg", help="SVG file, or - for stdin")
    ap.add_argument("--name", default="imgIcon", help="control name (img prefix + PascalCase)")
    ap.add_argument("--label", help="AccessibleLabel text (default: from the file name)")
    ap.add_argument("--color", help="color for currentColor, or root fill when the SVG has none (for example #0F6CBD)")
    ap.add_argument("--width", type=int, default=40)
    ap.add_argument("--height", type=int, default=40)
    ap.add_argument("--x", type=int, default=0)
    ap.add_argument("--y", type=int, default=0)
    args = ap.parse_args()

    text = sys.stdin.read() if args.svg == "-" else Path(args.svg).read_text(encoding="utf-8")
    formula = convert(text, args.color)
    label = (args.label or label_from(args.svg if args.svg != "-" else "icon")).replace('"', '""')
    print(f"""- {args.name}:
    Control: Image@2.2.3
    Properties:
      AccessibleLabel: ="{label}"
      BorderThickness: =0
      FocusedBorderThickness: =0
      Height: ={args.height}
      Image: |-
        {formula}
      Width: ={args.width}
      X: ={args.x}
      Y: ={args.y}""")


if __name__ == "__main__":
    main()
