#!/usr/bin/env python3
"""The icon library: every Lucide icon (https://lucide.dev, ISC license in ../icons/LICENSE), ready for Power Apps.

Every icon in an app comes from here, or is the native icon of a Power Apps control (the Icon property of a modern
Button, Badge or Icon). Never draw an icon path by hand: validate.py errors on a 24 x 24 SVG that is not a library
icon.

  from icons import svg, image
  svg("trash")                      # full SVG markup, stroke currentColor (pa_build colors it)
  svg("chevron-down", stroke_width=1.5)
  ICONS = {"Del": (svg("trash"), "Danger")}   # app_kit / pa_build icon sets

Command line:
  python3 icons.py search delete            # names whose name or tags match
  python3 icons.py svg trash [--color '#DC2626'] [--stroke-width 2]
  python3 icons.py image trash --name imgDelete --color '#DC2626' [--size 16]   # Image control YAML
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import kit_paths  # noqa: E402,F401  every code folder of the kit on sys.path
import argparse
import json
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

LIBRARY = Path(__file__).resolve().parent / "lucide.json"
GEOMETRY = ("d", "cx", "cy", "r", "rx", "ry", "x", "y", "width", "height", "x1", "y1", "x2", "y2", "points")
ROOT = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' "
        "stroke-width='{w}' stroke-linecap='round' stroke-linejoin='round'>")


@lru_cache(maxsize=1)
def _data():
    return json.loads(LIBRARY.read_text(encoding="utf-8"))


def names():
    return sorted(_data()["icons"])


def known(name):
    """True for a Lucide name or one of its old aliases, which resolve() turns into the current one."""
    return name in _data()["icons"] or name in _data()["aliases"]


def resolve(name):
    """The current Lucide name for name or one of its old aliases. Unknown names raise KeyError with suggestions."""
    data = _data()
    key = name.strip().lower()
    key = data["aliases"].get(key, key)
    if key not in data["icons"]:
        close = search(name)[:8]
        raise KeyError(f"'{name}' is not a Lucide icon" + (f"; try: {', '.join(close)}" if close else ""))
    return key


def body(name):
    return _data()["icons"][resolve(name)]["body"]


def svg(name, stroke_width=2):
    """The icon as one SVG string with single-quoted attributes (the form Power Fx strings take)."""
    w = ("%g" % stroke_width) if isinstance(stroke_width, (int, float)) else stroke_width
    return ROOT.format(w=w) + body(name) + "</svg>"


def search(term):
    """Icon names matching term: exact name first, then names containing it, then tag matches."""
    data = _data()["icons"]
    t = term.strip().lower()
    words = t.replace("-", " ").split()
    exact = [n for n in data if n == t]
    named = [n for n in data if t in n and n not in exact]
    tagged = [n for n, v in data.items() if n not in exact and n not in named
              and all(any(w in tag for tag in v["tags"]) or w in n for w in words)]
    return exact + sorted(named, key=len) + sorted(tagged)


def image(name, control="imgIcon", color="#171717", size=16, label=""):
    """An Image control (YAML text) showing the icon in color."""
    from svg_to_image import convert
    alt = label or name.replace("-", " ").capitalize()
    return (f"- {control}:\n    Control: Image@2.2.3\n    Properties:\n"
            f"      AccessibleLabel: =\"{alt}\"\n      Height: ={size}\n      Width: ={size}\n"
            f"      Image: {convert(svg(name), color)}\n")


# ---------------------------------------------------------------- recognition (validate.py)

def _number(value):
    try:
        return "%g" % float(value)
    except ValueError:
        return value


def _norm(attr, value):
    value = " ".join(value.split())
    if attr in ("d", "points"):
        # one spelling per path: spaces around commands and commas do not change the shape
        value = re.sub(r"\s*,\s*", ",", value)
        value = re.sub(r"\s*([A-Za-z])\s*", r"\1", value)
        return value
    return _number(value)


def fingerprint_elements(elements):
    """Shape of an icon: its drawing elements with their geometry, style (color, stroke width) and order ignored."""
    parts = []
    for tag, attrs in elements:
        if tag in ("g", "title", "desc", "defs"):
            continue
        parts.append((tag,) + tuple((k, _norm(k, attrs[k])) for k in GEOMETRY if k in attrs))
    return tuple(sorted(parts))


@lru_cache(maxsize=1)
def _index():
    out = {}
    for name, v in _data()["icons"].items():
        root = ET.fromstring(f"<svg>{v['body']}</svg>")
        out.setdefault(fingerprint_elements([(e.tag, e.attrib) for e in root]), name)
    return out


def match(markup):
    """The library name an SVG draws, or None. markup is the SVG text (colors may be placeholders)."""
    try:
        root = ET.fromstring(markup)
    except ET.ParseError:
        return None
    elements = [(e.tag.split("}")[-1], e.attrib) for e in root.iter() if e is not root]
    return _index().get(fingerprint_elements(elements))


def is_icon_svg(markup):
    """An icon-sized SVG: a square viewBox of 32 units or less (Lucide is 24). Charts, logos and illustrations
    use their own, larger canvas; a canvas measured by a formula reads as 0 here."""
    m = re.search(r"viewBox\s*=\s*['\"]\s*0[\s,]+0[\s,]+([\d.]+)[\s,]+([\d.]+)", markup)
    return bool(m) and m.group(1) == m.group(2) and 0 < float(m.group(1)) <= 32


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("term")
    g = sub.add_parser("svg")
    g.add_argument("name")
    g.add_argument("--color")
    g.add_argument("--stroke-width", type=float, default=2)
    i = sub.add_parser("image")
    i.add_argument("name")
    i.add_argument("--name", dest="control", default="imgIcon")
    i.add_argument("--color", default="#171717")
    i.add_argument("--size", type=int, default=16)
    i.add_argument("--label", default="")
    args = ap.parse_args()
    try:
        if args.cmd == "search":
            found = search(args.term)
            print("\n".join(found) if found else f"no icon matches '{args.term}'")
        elif args.cmd == "svg":
            out = svg(args.name, args.stroke_width)
            print(out.replace("currentColor", args.color) if args.color else out)
        else:
            print(image(args.name, args.control, args.color, args.size, args.label), end="")
    except KeyError as e:
        raise SystemExit(f"error: {e.args[0]}")


if __name__ == "__main__":
    main()
