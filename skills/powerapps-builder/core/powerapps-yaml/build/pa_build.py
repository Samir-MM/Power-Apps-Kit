"""Build Power Apps screen YAML from Python, with the house rules built in.

Each helper returns a node; `write_screen` emits a `Screens:` block that `validate.py` accepts.
Every helper encodes something learned in Studio (see references/layout.md and references/catalog.md):

- containers get the four radii and DropShadow.None; inside AutoLayout also FillPortions and LayoutMin* = 0
- text is ModernText with AutoHeight and zero padding; `label_mid` centers one line vertically
- classic controls take Size in points (px * 0.75)
- gradients that fill a card are an Image with a stretched SVG (an HtmlViewer shows a scrollbar there)
- photos are an Image with a URL and ImagePosition.Fill
- gallery template children use the gallery's own Width, not Parent.TemplateWidth
- a design system (references/design-system.md): `use_theme` emits Set(varTheme, {...}) for the screen's OnVisible;
  `tok("Text.Body.Size")` is a number for layout math that writes itself as varTheme.Text.Body.Size, `tv("...")` a
  formula for colors, fonts and weights; `icon_set` writes each SVG once with its color already in it, `icon` reads
  it, and `svg_colored` builds an SVG whose color comes from data (ThisItem.Hex)

Example:
    from pa_build import *
    card = manual("conCard", [text("lblTitle", "Hello", 24, 24, "Parent.Width - 48", 20, "#111827", "Semibold")],
                  w=320, h=120, fp=0, fill="#FFFFFF", r=16)
    page = auto("conPage", [card], "V", 16, x=0, y=0, w="Parent.Width", h="Parent.Height", align="Center",
                extra={"LayoutOverflowY": "=LayoutOverflow.Scroll"})
    write_screen("scrHello", [page], "scrHello.pa.yaml")
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
import kit_paths  # noqa: E402,F401  every code folder of the kit on sys.path
import math
import re
from dataclasses import dataclass
from pathlib import Path

import project_tree
from svg_to_image import convert

__all__ = ["rgba", "wl", "radius", "node", "free", "manual", "auto", "responsive_row", "text", "line", "label_mid",
           "ellipsis", "button", "image", "svg_img", "photo", "gradient", "rect", "chart", "gallery", "text_width", "next_y",
           "write_screen", "set_breakpoint", "use_theme", "tok", "tv", "icon_set", "icon", "fx_record", "svg_colored",
           "use_themes", "icon_sets", "apply_mode", "screen", "write_screens", "overlay_button",
           "measured_stack", "gallery_extent", "tile_width", "pill", "write_app", "onstart_text", "installation_guide", "app_onstart", "app_startup", "write_guide"]

LARGE = "scrMain.Size >= ScreenSize.Large"
FONT = "=Font.Lato"
THEME_VAR, THEME, THEME_DARK = "varTheme", {}, {}   # THEME is the light (or only) mode
ICONS_VAR = "varIcons"
NAMED_MODE = False
MODE, THEME_SETS, ICON_SETS = "varDarkMode", "varThemes", None
_COLOR_SLOT = "ICONCOLORSLOT"


class Tok(float):
    """A design token: behaves as its number in layout math and writes itself as varTheme.<path> in YAML."""

    def __new__(cls, path, value):
        obj = super().__new__(cls, value)
        obj.path = path
        return obj

    def __str__(self):
        return f"{THEME_VAR}.{self.path}"

    __format__ = lambda self, spec: str(self)


def _leaf(path):
    node = THEME
    for part in path.split("."):
        node = node[part]
    return node


def tok(path):
    """A numeric token (sizes, radii, spacing). Raises KeyError for a path the theme does not define."""
    return Tok(path, float(_leaf(path)))


def tv(path):
    """A token used as a whole formula (colors, fonts, weights): '=varTheme.<path>'."""
    _leaf(path)
    return f"={THEME_VAR}.{path}"


def fx_record(record, indent=0):
    """A Python dict as a Power Fx record literal, one field per line. Values are raw Power Fx (numbers or text)."""
    pad, inner = " " * indent, " " * (indent + 4)
    if record and all(not isinstance(v, dict) and not k.startswith("//") for k, v in record.items()):
        flat = "{" + ", ".join(f"{k}: {v}" for k, v in record.items()) + "}"
        if len(flat) <= 110 and "\n" not in flat:
            return flat
    fields = []
    for key, value in record.items():
        if key.startswith("//"):
            fields.append(f"{inner}{key}")
            continue
        body = fx_record(value, indent + 4) if isinstance(value, dict) else str(value)
        fields.append(f"{inner}{key}: {body}")
    lines, out = [f for f in fields], []
    for i, f in enumerate(lines):
        last_field = all(l.strip().startswith("//") for l in lines[i + 1:])
        out.append(f if f.strip().startswith("//") or last_field else f + ",")
    return "{\n" + "\n".join(out) + f"\n{pad}}}"


def use_theme(record, var="varTheme"):
    """Register the screen's design system and return its Set(...) for OnVisible. Keys starting with '//' are comments."""
    global THEME_VAR, THEME, THEME_DARK, FONT
    THEME_VAR, THEME = var, {k: v for k, v in record.items() if not k.startswith("//")}
    THEME_DARK = THEME
    FONT = f"={var}.Font" if "Font" in THEME else "=Font.Lato"
    return f"Set(\n    {var},\n    {fx_record(record, 4)}\n)"


def _same_shape(a, b, path="varThemes"):
    if isinstance(a, dict) != isinstance(b, dict):
        raise ValueError(f"{path}: Light and Dark differ in shape")
    if isinstance(a, dict):
        if set(a) != set(b):
            raise ValueError(f"{path}: keys differ between Light and Dark: {sorted(set(a) ^ set(b))}")
        for k in a:
            _same_shape(a[k], b[k], f"{path}.{k}")


def _mode_pair(var, sets, body, mode, definitions):
    active = f"If({mode}, {sets}.Dark, {sets}.Light)"
    if definitions is not None:
        definitions[sets] = body
        definitions[var] = active
        return ""
    return f"Set(\n    {sets},\n    {body}\n);\nSet({var}, {active})"


def use_themes(light, dark, var="varTheme", sets="varThemes", mode="varDarkMode", *, definitions=None):
    """Light and dark design systems with the same keys. Returns the OnVisible formula:
    Set(varThemes, {Light: {...}, Dark: {...}}); Set(varTheme, If(varDarkMode, varThemes.Dark, varThemes.Light)).
    Controls keep reading varTheme.<path>; switching the mode is apply_mode(), which sets varTheme again."""
    global THEME_VAR, THEME, THEME_DARK, FONT, MODE, THEME_SETS, NAMED_MODE
    NAMED_MODE = definitions is not None
    clean = lambda r: {k: v for k, v in r.items() if not k.startswith("//")}
    _same_shape(clean(light), clean(dark))
    THEME_VAR, THEME, THEME_DARK, MODE, THEME_SETS = var, clean(light), clean(dark), mode, sets
    FONT = f"={var}.Font" if "Font" in THEME else "=Font.Lato"
    body = fx_record({"Light": light, "Dark": dark}, 4)
    return _mode_pair(var, sets, body, mode, definitions)


def icon_sets(icons, light_hex, dark_hex, var="varIcons", sets="varIconSets", *, definitions=None):
    """Icons for both modes, each SVG stored with its color written in. icons maps a name to (svg, color) where color
    is a literal "#hex" or a key of light_hex / dark_hex (the same palette name in each mode)."""
    global ICONS_VAR, ICON_SETS
    ICONS_VAR, ICON_SETS = var, sets

    def build(palette):
        return {n: convert(svg, palette.get(c, c))[1:] for n, (svg, c) in icons.items()}

    body = fx_record({"Light": build(light_hex), "Dark": build(dark_hex)}, 4)
    return _mode_pair(var, sets, body, MODE, definitions)


def apply_mode(value=None):
    """Behavior formula that switches light/dark: sets the mode (toggles it when value is None) and points varTheme
    and varIcons at the matching set."""
    set_mode = f"Set({MODE}, {value if value is not None else '!' + MODE})"
    if NAMED_MODE:
        return set_mode
    result = f"{set_mode}; Set({THEME_VAR}, If({MODE}, {THEME_SETS}.Dark, {THEME_SETS}.Light))"
    if ICON_SETS:
        result += f"; Set({ICONS_VAR}, If({MODE}, {ICON_SETS}.Dark, {ICON_SETS}.Light))"
    return result


def svg_colored(svg, color):
    """An SVG data URI formula (no leading '=') with its color written in. color is a literal hex ("#1F5EFF") or a
    formula (varTheme.Color.Icon.Hex, ThisItem.Hex) concatenated into the markup inside EncodeUrl. It replaces
    currentColor, or becomes the root fill when the SVG has none."""
    if str(color).startswith("#"):
        return convert(svg, color)[1:]
    return convert(svg, _COLOR_SLOT)[1:].replace(_COLOR_SLOT, f'" & {color} & "')


def icon_set(icons, var="varIcons"):
    """Set(varIcons, {Name: svg...}) for OnVisible. icons maps a name to (svg, color): each icon is stored with its
    color already in it, so a control only reads it (Image: =varIcons.Name). Two colors of one icon are two entries
    (Grid, GridActive); a color that comes from each row is built in place with svg_colored."""
    global ICONS_VAR
    ICONS_VAR = var
    body = {name: svg_colored(svg, color) for name, (svg, color) in icons.items()}
    return f"Set(\n    {var},\n    {fx_record(body, 4)}\n)"


def icon(name):
    """An Image value for an icon of the set."""
    return f"={ICONS_VAR}.{name}"


def set_breakpoint(screen_name, size="Large"):
    """Condition used by `wl` and `responsive_row`: wide layout at or above this screen size."""
    global LARGE
    LARGE = f"{screen_name}.Size >= ScreenSize.{size}"


def rgba(hex_color, alpha=1):
    h = hex_color.lstrip("#")
    return f"=RGBA({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)}, {alpha})"


def _color(c):
    return c if str(c).startswith("=") else rgba(c)


def _f(v):
    return f"={v}"


def _fx(formula):
    """A behavior formula with its leading '=' (accepts it with or without)."""
    return formula if str(formula).startswith("=") else f"={formula}"


def wl(wide, narrow):
    """A value for wide screens and another for narrow ones."""
    return f"If({LARGE}, {wide}, {narrow})"


def radius(r):
    return {k: _f(r) for k in ("RadiusTopLeft", "RadiusTopRight", "RadiusBottomLeft", "RadiusBottomRight")}


def node(name, control, props, children=None, variant=None):
    return {"name": name, "control": control, "props": props, "children": children or [], "variant": variant}


def _place(p, x, y, w, h):
    for k, v in (("X", x), ("Y", y), ("Width", w), ("Height", h)):
        if v is not None:
            p[k] = _f(v)
    return p


def free(n):
    """Drop X/Y for a child of an AutoLayout container."""
    n["props"].pop("X", None)
    n["props"].pop("Y", None)
    return n


def _container(p, fp, fill, r, border, extra):
    if fp is not None:
        p.update({"FillPortions": _f(fp), "LayoutMinHeight": "=0", "LayoutMinWidth": "=0"})
    if fill:
        p["Fill"] = _color(fill)
    if border:
        p.update({"BorderColor": _color(border), "BorderThickness": "=1", "BorderStyle": "=BorderStyle.Solid"})
    p.update(radius(r))
    p["DropShadow"] = "=DropShadow.None"
    p.update(extra or {})
    return p


def manual(name, kids, x=None, y=None, w=None, h=None, fill=None, r=0, border=None, fp=None, extra=None):
    """ManualLayout container. Its Height must cover every child's Y + Height (Studio moves overflowing children)."""
    p = _container(_place({}, x, y, w, h), fp, fill, r, border, extra)
    return node(name, "GroupContainer@1.5.0", p, kids, "ManualLayout")


def _row_child(parent, kid):
    """The alignment a row must write on this child, or None. Studio stretches a container to the row height even when
    the row centers its items (leaf controls do center), so one with its own Height is centered itself. A direction
    given as a formula is left alone: the same property would stop the child from filling the column."""
    row, p = parent["props"], kid["props"]
    if (row.get("LayoutDirection") == "=LayoutDirection.Horizontal"
            and row.get("LayoutAlignItems") == "=LayoutAlignItems.Center"
            and kid["control"].startswith("GroupContainer@") and "Height" in p and "AlignInContainer" not in p):
        return "=AlignInContainer.Center"


def auto(name, kids, direction, gap=0, x=None, y=None, w=None, h=None, fp=None, pad=(0, 0, 0, 0), align=None,
         justify=None, fill=None, r=0, border=None, extra=None):
    """AutoLayout container. direction: "H", "V" or a LayoutDirection formula. pad: (top, right, bottom, left).
    align="Center" in a row also centers the child containers that have a Height and no alignment of their own."""
    p = _place({}, x, y, w, h)
    if direction in ("H", "V"):
        direction = "=LayoutDirection." + ("Horizontal" if direction == "H" else "Vertical")
    p["LayoutDirection"] = direction
    p["LayoutGap"] = _f(gap)
    for k, v in zip(("PaddingTop", "PaddingRight", "PaddingBottom", "PaddingLeft"), pad):
        if v:
            p[k] = _f(v)
    if align:
        p["LayoutAlignItems"] = f"=LayoutAlignItems.{align}"
    if justify:
        p["LayoutJustifyContent"] = f"=LayoutJustifyContent.{justify}"
    _container(p, fp, fill, r, border, extra)
    row = node(name, "GroupContainer@1.5.0", p, kids, "AutoLayout")
    for kid in row["children"]:
        align_kid = _row_child(row, kid)
        if align_kid:
            kid["props"]["AlignInContainer"] = align_kid
    return row


def pill(name, kids, w, h, fill, r, gap=0):
    """Fixed-size status badge in a horizontal AutoLayout row."""
    return auto(name, kids, "H", gap=gap, w=w, h=h, fp=0, fill=fill, r=r,
                align="Center", justify="Center",
                extra={"AlignInContainer": "=AlignInContainer.Center"})


def measured_stack(name, kids, direction, cross_size, gap=4):
    """Content-sized child of AutoLayout. Includes the final gap before the marker."""
    if direction not in ("H", "V"):
        raise ValueError("measured_stack requires H or V")
    vertical = direction == "V"
    end = name + "End"
    if any(k["name"] == end for k in kids):
        raise ValueError(f"reserved marker name: {end}")
    marker = manual(end, [], w=1 if vertical else 0, h=0 if vertical else 1, fp=0)
    return auto(name, [*kids, marker], direction, gap, fp=0, align="Stretch", justify="Start",
                w=cross_size if vertical else end + ".X", h=end + ".Y" if vertical else cross_size,
                extra={"AlignInContainer": "=AlignInContainer.Start", "LayoutWrap": "=false"})


def gallery_extent(count, template, *, wrap=1, padding="Self.TemplatePadding", limit=None):
    """Power Fx body for gallery height (or width for horizontal templates), including outer gaps."""
    rows = f"RoundUp(({count}) / Max(1, {wrap}), 0)"
    if limit is not None:
        rows = f"Min({limit}, {rows})"
    return (f"With({{rowsN: {rows}}}, If(rowsN <= 0, 0, "
            f"rowsN * ({template}) + (rowsN + 1) * ({padding})))")


def tile_width(count, available="Self.Width", padding="Self.TemplatePadding"):
    """Horizontal TemplateSize from an independent available width. Minimum size is one."""
    return (f"With({{tilesN: {count}}}, If(tilesN > 0, "
            f"Max(1, (({available}) - (tilesN + 1) * ({padding})) / tilesN), 1))")


def responsive_row(name, kids, h_wide, gap=16):
    """Cards side by side on wide screens, stacked on narrow ones; children should take fp=1."""
    n = len(kids)
    return auto(name, kids, f"=If({LARGE}, LayoutDirection.Horizontal, LayoutDirection.Vertical)", gap, fp=0,
                h=wl(h_wide, n * h_wide + (n - 1) * gap), align="Stretch")


def _q(s):
    return s if s.startswith("=") else '="' + s.replace('"', '""') + '"'


def _weight(w):
    return w if str(w).startswith("=") else f"=FontWeight.{w}"


def text(name, s, x=0, y=0, w=200, size=14, color="#374151", weight="Normal", align="Left", fill=None, r=0, pad=0,
         font=None, extra=None):
    """ModernText with AutoHeight. s is a literal, or a formula when it starts with '='.

    A Size given as a token (tok(...)) is blank when the screen is pasted, so an AutoHeight text would be laid out
    32 px tall and Studio would move it up onto the text above (2026-12-15). Such a text is one line with a fixed
    Height of 1.5 x its size instead (a ModernText of Size 32 showed a scrollbar at Height 44 and none at 48)."""
    p = _place({"Text": _q(s)}, x, y, w, None)
    one_line = isinstance(size, Tok)
    p.update({"AutoHeight": "=false" if one_line else "=true", "Size": _f(size), "Color": _color(color),
              "Font": font or FONT, "FontWeight": _weight(weight), "Align": f"=Align.{align}"})
    if one_line:
        # Wrap off: a long value in a one-line box would wrap and show a scrollbar instead of being cut
        p["Height"] = f"={math.ceil(float(size) * 1.5) + 2 * pad}"
        p["Wrap"] = "=false"
    for k in ("PaddingTop", "PaddingBottom", "PaddingLeft", "PaddingRight"):
        p[k] = _f(pad)
    if fill:
        p["Fill"] = _color(fill)
        p.update(radius(r))
    p.update(extra or {})
    return node(name, "ModernText@1.0.2", p)


def line(name, s, size, color="#374151", weight="Normal", align="Center", **kw):
    """A text line for a vertical AutoLayout stack (the stack needs LayoutAlignItems Stretch)."""
    n = text(name, s, size=size, color=color, weight=weight, align=align, **kw)
    for k in ("X", "Y", "Width"):
        n["props"].pop(k, None)
    n["props"]["FillPortions"] = "=0"
    return n


def label_mid(name, s, x, y, w, h, size, color, weight="Normal", align="Left", fill=None, r=0, **kw):
    """One line centered vertically in a fixed height (chips, brand names, labels beside icons)."""
    n = text(name, s, x, y, w, size, color, weight, align, fill, r, **kw)
    n["props"].update({"AutoHeight": "=false", "Height": _f(h), "VerticalAlign": "=VerticalAlign.Middle",
                       "Wrap": "=false"})
    return n


def button(name, s, x, y, w, h, px, color, fill, onselect, r=None, border=None, hover=None, weight="Semibold",
           align="Center", font=None):
    """Classic/Button for an exact fill. px is the text size in px; Size is written in points."""
    p = _place({"Text": _q(s)}, x, y, w, h)
    p.update({"Fill": _color(fill), "HoverFill": _color(hover or fill), "PressedFill": _color(hover or fill),
              "Color": _color(color), "HoverColor": _color(color),
              "Size": f"={px} * 0.75" if isinstance(px, Tok) else _f(round(px * 0.75, 2)), "Font": font or FONT,
              "FontWeight": _weight(weight), "Align": f"=Align.{align}", "FocusedBorderThickness": "=1",
              "PaddingTop": "=0", "PaddingBottom": "=0", "PaddingLeft": "=0", "PaddingRight": "=0",
              "OnSelect": _fx(onselect)})
    if border:
        p.update({"BorderColor": _color(border), "HoverBorderColor": _color(border), "BorderThickness": "=1"})
    else:
        p["BorderThickness"] = "=0"
    p.update(radius(h / 2 if r is None and isinstance(h, (int, float)) and not isinstance(h, Tok) else (r or 0)))
    return node(name, "Classic/Button@2.2.0", p)


def overlay_button(name, x, y, w, h, onselect, hover, pressed=None, r=0, tip=None):
    """A transparent Classic/Button placed LAST, on top of an icon and texts, so the whole row gets hover and click.
    hover is a translucent tint (RGBA(11, 11, 35, 0.05)), never an opaque color: the button sits over the content
    and an opaque hover would hide it."""
    b = button(name, "", x, y, w, h, 14, "=RGBA(0, 0, 0, 0)", "=RGBA(0, 0, 0, 0)", onselect, r=r, hover=hover)
    b["props"]["PressedFill"] = _color(pressed or hover)
    # A disabled overlay keeps Studio's grey DisabledFill unless it is cleared, and that grey box hides the content.
    b["props"].update({"DisabledFill": "=RGBA(0, 0, 0, 0)", "DisabledBorderColor": "=RGBA(0, 0, 0, 0)",
                       "DisabledColor": "=RGBA(0, 0, 0, 0)", "FocusedBorderThickness": "=1"})
    if tip:
        b["props"]["Tooltip"] = _q(tip)
    return b


def image(name, value, x, y, w, h, alt, r=0, position=None, onselect=None):
    p = _place({"AccessibleLabel": _q(alt), "BorderThickness": "=0", "FocusedBorderThickness": "=1" if onselect else "=0",
                "Image": value}, x, y, w, h)
    if position:
        p["ImagePosition"] = f"=ImagePosition.{position}"
    if r:
        p.update(radius(r))
    if onselect:
        p["OnSelect"] = _fx(onselect)
    return node(name, "Image@2.2.3", p)


def svg_img(name, svg, x, y, w, h, alt, **kw):
    """An inline SVG (icon, illustration, chart drawing) as an Image."""
    return image(name, convert(svg), x, y, w, h, alt, **kw)


def photo(name, url, x, y, w, h, alt, r=0):
    """A photo by URL, cropped to fill. Check the URL answers 200 before using it."""
    return image(name, _q(url), x, y, w, h, alt, r, "Fill")


def _stops(spec):
    return "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in spec)


def gradient(name, linear, radials=(), r=0):
    """Full-size gradient background; place it first in a ManualLayout card.

    linear: (x2, y2, [(offset, "#hex", opacity), ...]) from the top-left corner.
    radials: [(cx, cy, r, stops), ...] in 0..1 units, drawn on top in order (glows, light spots).
    """
    x2, y2, lin = linear
    defs = f'<linearGradient id="g0" x1="0" y1="0" x2="{x2}" y2="{y2}">{_stops(lin)}</linearGradient>'
    rects = '<rect width="100" height="100" fill="url(#g0)"/>'
    for i, (cx, cy, rr, spec) in enumerate(radials, 1):
        defs += f'<radialGradient id="g{i}" cx="{cx}" cy="{cy}" r="{rr}">{_stops(spec)}</radialGradient>'
        rects += f'<rect width="100" height="100" fill="url(#g{i})"/>'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" preserveAspectRatio="none">'
           f'<defs>{defs}</defs>{rects}</svg>')
    return svg_img(name, svg, 0, 0, "Parent.Width", "Parent.Height", "Background", r=r, position="Stretch")


def scroll_end(name, h):
    """Empty space at the end of a scrolling auto-layout page. Studio drops PaddingBottom at the end of the scroll
    (2026-12-18), so the page sets PaddingBottom to 0 and ends with this spacer; the gap before it adds to h."""
    n = node(name, "Rectangle@2.3.0", {"Fill": "=RGBA(0, 0, 0, 0)", "Height": f"={h}", "FillPortions": "=0",
                                       "LayoutMinHeight": f"={h}", "AlignInContainer": "=AlignInContainer.Stretch"})
    return n


def rect(name, x, y, w, h, color):
    return node(name, "Rectangle@2.3.0", _place({"Fill": _color(color)}, x, y, w, h))


def chart(name, kind, rows, color, x, y, w, h, size=12):
    """LineChart ("line") or BarChart ("bar") over inline rows [(label, value), ...], no grid, one color."""
    items = "=Table(" + ", ".join(f'{{Label: "{a}", Value: {b}}}' for a, b in rows) + ")"
    p = _place({"Items": items, "Items.Labels": "=Label", "Items.Series1": "=Value", "NumberOfSeries": "=1",
                "ItemColorSet": f"=[{rgba(color)[1:]}]", "GridStyle": "=GridStyle.None", "Markers": "=false",
                "Size": _f(size), "Font": "=Font.Lato", "BorderThickness": "=0", "XLabelAngle": "=0"}, x, y, w, h)
    return node(name, "LineChart@2.3.0" if kind == "line" else "BarChart@2.4.0", p)


def gallery(name, items, template, x, y, w, h, kids, variant="Vertical", *, label=None):
    """Blank vertical gallery over Table(...). In template children use `<name>.Width`, not Parent.TemplateWidth,
    and keep every child inside `template` (Y + Height <= template)."""
    p = _place({"Items": items, "TemplateSize": _f(template), "TemplatePadding": "=0", "ShowScrollbar": "=false",
                "ShowNavigation": "=false", "BorderThickness": "=0"}, x, y, w, h)
    if label:
        p["AccessibleLabel"] = _q(label)
    return node(name, "Gallery@2.15.0", p, kids, variant)


def next_y(y, size, gap=10):
    """Y of the next text stacked under a text of this Size: Size + 10 px (the spacing validate.py checks), and never
    inside the 1.5 x Size box a token-sized text gets."""
    return y + max(float(size) + gap, math.ceil(float(size) * 1.5))


def text_width(s, size, font="", bold=False, pad=0):
    """One-line width in px with a safety margin, the same estimate validate.py checks.

    Monospace fonts (Courier New) take 0.6 em per glyph, proportional ones about 0.55 em; bold adds 8 %.
    A label sized to the exact estimate wraps in Studio, so 8 px of slack are added.
    """
    per_char = 0.6 if "Courier" in font else 0.55
    return math.ceil(len(s) * size * per_char * (1.08 if bold else 1) + 8) + pad


def _value(v, indent):
    if ": " in v or " #" in v or len(v) > 90 or "\n" in v:
        return "|-\n" + "\n".join(" " * (indent + 2) + line for line in v.split("\n"))
    return v


def ellipsis(text_expr, capacity):
    """Invariant Power Fx for a measured text slot, including initial zero-width layout."""
    return (f'=With({{slotChars: Max(0, RoundDown(Coalesce({capacity}, 0), 0))}}, '
            f'If(slotChars = 0, "", Len({text_expr}) > slotChars, '
            f'Left({text_expr}, Max(0, slotChars - 1)) & "…", {text_expr}))')


_TINT = r"RGBA\([^)]*,\s*0(?:\.\d+)?\)"   # a translucent literal


def _icon_layers(frame):
    """Normalize the two-child library frame after bindings, before serialization."""
    children = frame["children"]
    if len(children) == 3 and children[0]["name"].endswith("Indicator"):
        return children[:1] + _icon_layers(dict(frame, children=children[1:]))
    if frame["variant"] != "ManualLayout" or len(children) != 2:
        return children
    button, icon = children
    if not (button["control"].startswith("Classic/Button@") and icon["control"].startswith("Image@")):
        return children
    name = button["name"]
    if icon["props"].get("OnSelect") != f"=Select({name})" or not button["props"].get("OnSelect"):
        return children
    # Only a known compound button guarantees the picture lies inside the hit area.
    if not icon.get("button_icon"):
        return children
    props = button["props"].copy()
    image_props = icon["props"].copy()
    image_props.pop("OnSelect")
    image_props.update(AccessibleLabel='=""', TabIndex="=-1", FocusedBorderThickness="=0")
    layers = []
    clear = "=RGBA(0, 0, 0, 0)"
    fill = props.get("Fill", clear)
    if fill.replace(" ", "") not in ("=RGBA(0,0,0,0)", "=varTheme.Color.Transparent", "=Color.Transparent"):
        # Preserve the exact inset, radii and conditional selection fill behind the image.
        box = {k: props[k] for k in ("X", "Y", "Width", "Height", *radius(0)) if k in props}
        if "Visible" in props:
            box["Visible"] = "=" + name + ".Visible"
        layers.append(manual("con" + name[3:] + "IconFill", [], fill=fill, extra=box))
    props["Fill"] = clear
    # An opaque hover on the front button would hide the artwork.
    for key in ("HoverFill", "PressedFill"):
        color = props.get(key, "")
        if color == fill:
            props[key] = clear
        elif color == "=varTheme.Color.Primary.Hover":
            props[key] = "=RGBA(0, 0, 0, 0.165)"
        elif color == "=varTheme.Color.Danger.Soft":
            props[key] = "=varTheme.Color.DangerHover"
        elif color == "=varTheme.Color.Soft":
            props[key] = "=varTheme.Color.Hover"
        elif color not in ("=varTheme.Color.DangerHover", "=varTheme.Color.Hover", "=varTheme.Color.Pressed") and not re.fullmatch(
                rf"={_TINT}|=If\({MODE},\s*{_TINT},\s*{_TINT}\)", color):
            props[key] = "=RGBA(100, 100, 100, 0.12)"
    props.setdefault("DisabledFill", clear)
    layers.extend((dict(icon, props=image_props), dict(button, props=props)))
    return layers


def accessible_props(n, siblings=()):
    """Resolve late component overrides at emission. Never mutate shared library nodes."""
    kind = n["control"].split("@")[0]
    props = n["props"].copy()
    if kind in (
            "Classic/TextInput", "Classic/ComboBox", "Classic/DropDown", "Classic/DatePicker", "Classic/Radio",
            "Classic/Slider", "Classic/Toggle", "ModernDropdown", "ModernDatePicker", "ModernTextInput", "ModernCombobox"):
        if props.get("AccessibleLabel") in (None, '=""'):
            for key in ("Tooltip", "HintText", "Placeholder"):
                if props.get(key) and props[key] != '=""':
                    props["AccessibleLabel"] = props[key]
                    break
    if kind == "ModernText" and "Text" in props and props.get("AccessibleLabel") in (None, '=""'):
        props["AccessibleLabel"] = "=Self.Text"
    if kind == "Gallery" and props.get("AccessibleLabel") in (None, '=""'):
        # Supply a localized label explicitly for abbreviations and technical names.
        words = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", re.sub(r"^gal(?=[A-Z])", "", n["name"]))
        props["AccessibleLabel"] = _q(words)
    if kind in ("Image", "Rectangle", "Classic/Icon") and props.get("OnSelect") not in (None, "=false", "=Blank()"):
        match = re.fullmatch(r"=Select\((\w+)\)", props["OnSelect"], re.I)
        target = next((c for c in siblings if match and c["name"] == match[1]
                       and c["control"].startswith("Classic/Button@") and c["props"].get("OnSelect")), None)
        if target:
            # A foreground icon must forward pointer clicks. A covered icon needs no action.
            props["TabIndex"] = "=-1"
            if n.get("covered") and siblings.index(target) > siblings.index(n):
                del props["OnSelect"]
            elif props.get("AccessibleLabel", '=""') == '=""':
                props["AccessibleLabel"] = "=" + target["name"] + (".Tooltip" if target["props"].get("Tooltip") else ".Text")
            return props
        if props.get("AccessibleLabel", '=""') == '=""' and props.get("Tooltip"):
            props["AccessibleLabel"] = props["Tooltip"]
    elif kind not in ("Classic/Button", "Classic/Toggle", "Gallery", "Classic/TextInput", "Classic/Radio",
                      "Classic/CheckBox", "Classic/ComboBox", "Classic/DropDown", "Classic/DatePicker", "Classic/Slider"):
        return props
    role = n.get("focus_role")
    if role in ("read-only", "child-actions") and kind == "Gallery":
        # Read-only rows need the gallery's own keyboard stop to scroll; with buttons inside, Tab scrolls to them.
        if props.get("Selectable") != "=false" or props.get("OnSelect") or (
                role == "read-only" and props.get("ShowScrollbar") != "=false"):
            raise ValueError("Only a non-selectable gallery, fully expanded or with row buttons, can omit group focus")
        props.update(TabIndex="=-1", FocusedBorderThickness="=0")
    elif (kind, role) in (("Classic/Button", "underline-tab"), ("Classic/Toggle", "compact-switch")):
        props.update(TabIndex="=0", FocusedBorderThickness="=0")
    elif role:
        raise ValueError(f"Invalid focus role {role} on {kind}")
    elif props.get("TabIndex") in (None, "=-1"):
        props["TabIndex"] = "=0"
    if not role and props.get("FocusedBorderThickness") in (None, "=0"):
        props["FocusedBorderThickness"] = "=1"
    if isinstance(THEME.get("Color"), dict) and "Focus" in THEME["Color"]:
        props.setdefault("FocusedBorderColor", f"={THEME_VAR}.Color.Focus")
    else:
        props.setdefault("FocusedBorderColor", "=RGBA(128, 128, 128, 1)")
    return props


def _emit(n, indent, siblings=()):
    pad = " " * indent
    out = [f"{pad}- {n['name']}:", f"{pad}    Control: {n['control']}"]
    if n["variant"]:
        out.append(f"{pad}    Variant: {n['variant']}")
    out.append(f"{pad}    Properties:")
    for k, v in accessible_props(n, siblings).items():
        out.append(f"{pad}      {k}: {_value(v, indent + 6)}")
    if n["children"]:
        out.append(f"{pad}    Children:")
        layers = _icon_layers(n)
        for c in layers:
            align = _row_child(n, c)   # a Height set after the row was built
            if align:
                c = dict(c, props=dict(c["props"], AlignInContainer=align))
            out += _emit(c, indent + 6, layers)
    return out


def scope_names(text, subject):
    """Put the screen's subject after each control's type prefix (lblTitle -> lblProjectsTitle) in names and formulas.
    Control names are unique across the app: Studio renames a pasted duplicate to name_1 and formulas that use the
    name then read another screen's control."""
    import re
    names = set(re.findall(r"^\s*- ([a-z]+[A-Z]\w*):\s*$", text, re.M))
    for name in sorted(names, key=len, reverse=True):
        if subject in name:
            continue
        prefix, rest = re.match(r"([a-z]+)(\w*)", name).groups()
        text = re.sub(rf"\b{name}\b", f"{prefix}{subject}{rest}", text)
    return text


def custom(n, reason):
    """Mark a control the component library does not cover (a hit target over a composed row, a scrim, a drawn
    indicator). The reason goes to the components manifest; validate.py accepts the control only with it."""
    if not reason:
        raise ValueError("custom() needs the reason: the library components tried and why none fits")
    n["custom"] = reason
    return n


def brand_action(n, reason):
    """Allow a click on the brand block (logo, app title, subtitle) only when the user asked for it, such as a
    workspace switcher. By default that block is decorative and validate.py rejects any action beside it."""
    if not reason:
        raise ValueError("brand_action() needs the reason: what the user asked the brand block to do")
    n["brand_action"] = reason
    return n


def _scoped(name, subject):
    import re
    if not subject or subject in name:
        return name
    prefix, rest = re.match(r"([a-z]+)(\w*)", name).groups()
    return f"{prefix}{subject}{rest}"


def _manifest(n, subject, out):
    entry = {"lib": n["lib"]} if n.get("lib") else {"custom": n["custom"]} if n.get("custom") else None
    if n.get("focus_role"):
        entry = dict(entry or {}, focus_role=n["focus_role"])
    if n.get("brand_action"):
        entry = dict(entry or {}, brand_action=n["brand_action"])
    if n.get("template"):   # validate.py asks these controls to take their look from the theme
        entry = dict(entry or {}, template=n["template"])
    if entry:
        out[_scoped(n["name"], subject)] = dict(entry, control=n["control"])
    for c in n["children"]:
        _manifest(c, subject, out)


def screen(screen_name, children, fill="#FFFFFF", on_visible=None, subject=None):
    """One screen for write_screens."""
    return {"name": screen_name, "children": children, "fill": fill, "on_visible": on_visible, "subject": subject}


def write_screens(screens, path):
    """Several screens in one `Screens:` block (an app that navigates between them). Each screen scopes its control
    names with its own subject, so the same builder can draw a sidebar on every screen. Returns the control count."""
    project_tree.check_write(path)
    out, total, manifest = ["Screens:"], 0, {}
    for sc in screens:
        lines = [f"  {sc['name']}:", "    Properties:", f"      Fill: {_color(sc['fill'])}"]
        if sc["on_visible"]:
            lines.append(f"      OnVisible: {_value('=' + sc['on_visible'], 6)}")
        lines.append("    Children:")
        for c in sc["children"]:
            lines += _emit(c, 6, sc["children"])
        block = "\n".join(lines)
        out.append(scope_names(block, sc["subject"]) if sc["subject"] else block)
        total += sum(line.strip().startswith("Control:") for line in lines)
        for c in sc["children"]:
            _manifest(c, sc["subject"], manifest)
    Path(path).write_text("\n".join(out) + "\n", encoding="utf-8")
    _write_manifest(manifest, path)
    project_tree.seal(path)
    return total


def _write_manifest(manifest, path):
    """<app>.components.json next to the YAML: which controls come from the component library and which are custom,
    with the reason. validate.py requires it for a Screens: block."""
    import json
    Path(path).with_suffix("").with_suffix(".components.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def write_screen(screen_name, children, path, fill="#FFFFFF", on_visible=None, subject=None):
    """Write a `Screens:` block with one screen; returns the number of controls. on_visible is a formula without '='
    (the design system, icons and collections, joined with ';'). subject ("Projects") scopes every control name."""
    project_tree.check_write(path)
    lines = ["Screens:", f"  {screen_name}:", "    Properties:", f"      Fill: {_color(fill)}"]
    if on_visible:
        lines.append(f"      OnVisible: {_value('=' + on_visible, 6)}")
    lines.append("    Children:")
    for c in children:
        lines += _emit(c, 6, children)
    out = "\n".join(lines) + "\n"
    Path(path).write_text(scope_names(out, subject) if subject else out, encoding="utf-8")
    manifest = {}
    for c in children:
        _manifest(c, subject, manifest)
    _write_manifest(manifest, path)
    project_tree.seal(path)
    return sum(line.strip().startswith("Control:") for line in lines)


def onstart_text(formula, decimal_comma=True):
    """Localize generated invariant Set records for the Studio formula bar, preserving literals and comments."""
    import re
    formula = formula.strip().removeprefix("=").rstrip(";")
    if not decimal_comma:
        return formula
    tokens = r'''"(?:[^"]|"")*"|'(?:[^']|'')*'|//[^\n]*|/\*.*?\*/|(?<=\d)\.(?=\d)|[,;]'''
    return re.sub(tokens, lambda m: {",": ";", ";": ";;", ".": ","}.get(m[0], m[0]), formula, flags=re.S)


def app_onstart(light, dark, icons, light_hex, dark_hex, *, user=False, prefix="var"):
    """Legacy one-block startup. Prefer app_startup for new apps."""
    global ICON_SETS
    mode = prefix + "DarkMode"
    parts = [f"Set({mode}, Coalesce({mode}, false))",
             use_themes(light, dark, prefix + "Theme", prefix + "Themes", mode)]
    if icons:
        parts.append(icon_sets(icons, light_hex, dark_hex, prefix + "Icons", prefix + "IconSets"))
    else:
        ICON_SETS = None
    if user:
        parts.append(f"Set({prefix}User, User())")
    return ";\n".join(parts)


@dataclass
class Startup:
    onstart: str
    formulas: dict
    has_loads: bool = False

    def definitions(self, decimal_comma=True):
        end = ";;" if decimal_comma else ";"
        return "\n".join(f"{key} = {onstart_text(expr, decimal_comma)}{end}"
                         for key, expr in self.formulas.items())


def app_startup(light, dark, icons, light_hex, dark_hex, *, user=False, prefix="var", formulas=None, loads=(),
                load_failed="No se pudieron cargar los datos. Vuelve a abrir la aplicación."):
    """Provide one invariant behavior expression per startup step, in dependency order.
    IfError stops at the first failure. Steps must be safe to repeat after a partial load.
    load_failed is the notice the user reads when a load fails.
    """
    global ICON_SETS
    mode = prefix + "DarkMode"
    definitions = {}
    use_themes(light, dark, prefix + "Theme", prefix + "Themes", mode, definitions=definitions)
    if icons:
        icon_sets(icons, light_hex, dark_hex, prefix + "Icons", prefix + "IconSets", definitions=definitions)
    else:
        ICON_SETS = None
    actions = [f"Set({mode}, Coalesce({mode}, false))"]
    if user:
        actions.append(f"Set({prefix}User, User())")
    reserved = {key.lower() for key in definitions} | {mode.lower(), (prefix + "User").lower(), "varappbuild"}
    if loads:
        if not isinstance(loads, (list, tuple)) or any(not isinstance(x, str) or not x.strip() for x in loads):
            raise ValueError("loads must be a sequence of nonempty startup expressions")
        reserved.update(("varloaded", "varloading", "varloadfailed"))
        steps = ", false,\n".join(loads)
        actions.append(
            "If(!Coalesce(varLoaded, false) && !Coalesce(varLoading, false),\n"
            "Set(varLoading, true);\nSet(varLoadFailed, false);\n"
            f"Set(varLoaded, IfError(\n{steps}, false,\ntrue));\n"
            "Set(varLoadFailed, !varLoaded);\nSet(varLoading, false);\n"
            'If(varLoadFailed, Notify("' + load_failed.replace('"', '""') + '", NotificationType.Error))\n)'
        )
    for key, expr in (formulas or {}).items():
        if not re.fullmatch(r"[A-Za-z_]\w*", key) or key.lower() in reserved or not expr.strip():
            raise ValueError(f"Invalid or duplicate named formula: {key}")
        reserved.add(key.lower())
        definitions[key] = expr
    return Startup(";\n".join(actions), definitions, bool(loads))


def write_guide(startup, path, *, palette, decimal_comma=None, lang="es"):
    """Generate the standalone installation template with both copy actions."""
    decimal_comma = _separators(decimal_comma, lang)
    payload = onstart_text(startup.onstart, decimal_comma)
    definitions = startup.definitions(decimal_comma)
    guide = installation_guide(payload, palette=palette, formulas=definitions, lang=lang)
    count = write_screens([guide], path)
    base = Path(path).with_suffix("")
    base.with_suffix(".Formulas.txt").write_text(definitions, encoding="utf-8")
    base.with_suffix(".OnStart.txt").write_text(payload, encoding="utf-8")
    project_tree.seal(path)
    return count


def _mix(a, b, fraction):
    return "#" + "".join(f"{round(x + (y - x) * fraction):02X}"
                          for x, y in zip(bytes.fromhex(a[1:]), bytes.fromhex(b[1:])))


def _contrast_text(bg, preferred):
    def luminance(color):
        channels = [v / 255 for v in bytes.fromhex(color[1:])]
        linear = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in channels]
        return sum(x * weight for x, weight in zip(linear, (.2126, .7152, .0722))) + .05

    light = luminance(bg)
    other = luminance(preferred)
    if max(light, other) / min(light, other) >= 4.5:
        return preferred
    return "#000000" if light / .05 >= 1.05 / light else "#FFFFFF"


_SETUP_ART = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 170">
<defs><linearGradient id="a" x2="1" y2="1"><stop stop-color="{highlight}"/><stop offset="1" stop-color="{accent}"/></linearGradient></defs>
<g stroke="{grid}" fill="none" stroke-dasharray="3 5">
<path d="M0 118L220 10 M80 160L300 52 M0 52L220 160 M80 10L300 118"/></g>
<g stroke-linejoin="round" stroke-width="2">
<path d="M65 112L150 71L235 112L235 119L150 161L65 119Z" fill="{base}" stroke="{highlight}"/>
<path d="M65 86L150 45L235 86L235 93L150 135L65 93Z" fill="{middle}" stroke="{highlight}"/>
<path d="M65 58L150 17L235 58L235 65L150 107L65 65Z" fill="{accent}" stroke="{highlight}"/>
<path d="M65 58L150 17L235 58L150 100Z" fill="url(#a)" stroke="{panel_text}"/>
<path d="M132 50L116 58L132 66M168 50L184 58L168 66M157 44L143 72" stroke="{symbol}" stroke-width="5" stroke-linecap="round" fill="none"/></g>
<path d="M42 25v14m-7-7h14M260 127v12m-6-6h12" stroke="{highlight}" stroke-width="2"/>
<circle cx="252" cy="36" r="3" fill="{highlight}"/><circle cx="52" cy="132" r="3" fill="{highlight}"/></svg>'''


def _hover(bg, text):
    # Choose a tint or shade that preserves text contrast.
    for end in ("#000000", "#FFFFFF"):
        candidate = _mix(bg, end, .12)
        if candidate != bg and _contrast_text(candidate, text) == text:
            return candidate
    return bg


# The texts of the setup screen. validate.py finds it by "heading" and by the captions of "copy".
SETUP_WORDS = {
    "es": dict(
        screen="scrGuiaInstalacion", heading="Configura tu app", file="Configuración", copy="Copiar", launch="Abrir la app  →",
        summary="Configuración compartida por todas las pantallas.",
        failed="No se pudo copiar. Usa el archivo .{key}.txt.", copied="Código copiado. Pégalo en App.{key}.",
        steps=(("Pega App.Formulas", "Pulsa Copiar Formulas. Sal con Esc y pega el código en App → Formulas."),
               ("Pega App.OnStart", "Vuelve a la vista previa. Copia OnStart y pégalo en App → OnStart."),
               ("Ejecuta OnStart", "En el menú de App, elige Ejecutar OnStart. Comprueba la vista previa.")),
        theme="el tema", icons="el tema y los iconos",
        only_onstart=(("Copia el código", "En vista previa, pulsa Copiar OnStart. Usa Esc para volver al editor."),
                      ("Pégalo en App.OnStart", "Selecciona App y elige OnStart. Añade el bloque una sola vez sin borrar tu código."),
                      ("Ejecuta OnStart", "En el menú ⋯ de App, elige Ejecutar OnStart para cargar {resources}."))),
    "en": dict(
        screen="scrSetupGuide", heading="Set up your app", file="Setup", copy="Copy", launch="Open the app  →",
        summary="Settings shared by every screen.",
        failed="Could not copy. Use the .{key}.txt file.", copied="Code copied. Paste it into App.{key}.",
        steps=(("Paste App.Formulas", "Press Copy Formulas. Leave with Esc and paste the code into App → Formulas."),
               ("Paste App.OnStart", "Go back to the preview. Copy OnStart and paste it into App → OnStart."),
               ("Run OnStart", "In the App menu, choose Run OnStart. Check the preview.")),
        theme="the theme", icons="the theme and the icons",
        only_onstart=(("Copy the code", "In the preview, press Copy OnStart. Use Esc to go back to the editor."),
                      ("Paste it into App.OnStart", "Select App and choose OnStart. Add the block once, without deleting your code."),
                      ("Run OnStart", "In the ⋯ menu of App, choose Run OnStart to load {resources}."))),
}


def _separators(decimal_comma, lang):
    """The separators of the text files: the ones given, or the usual ones of a Studio in that language."""
    if lang not in SETUP_WORDS:
        raise ValueError(f"The setup screen has no {lang!r}; use one of: {', '.join(SETUP_WORDS)}")
    return lang != "en" if decimal_comma is None else decimal_comma


def installation_guide(payload, target=None, preview=None, *, palette, formulas=None, lang="es"):
    """Self-contained guide in the language of the app. No dependency on theme tokens at paste time."""
    import re
    words_of = SETUP_WORDS[lang]
    keys = ("Canvas", "Surface", "Ink", "Accent")
    if not palette or any(not re.fullmatch(r"#[0-9a-fA-F]{6}", str(palette.get(k))) for k in keys):
        raise ValueError("Map the app's Canvas, Surface, Ink and Accent to #RRGGBB for the guide")
    canvas, surface, ink, accent = (palette[k] for k in keys)
    ink = _contrast_text(surface, ink)
    muted = _contrast_text(surface, _mix(ink, surface, .22))
    panel_bg = _mix(ink, accent, .18)
    panel_text = _contrast_text(panel_bg, surface)
    highlight = _mix(accent, panel_text, .56)
    badge = _mix(surface, accent, .12)
    badge_text = _contrast_text(badge, accent)
    button_text = _contrast_text(accent, surface)
    copy_text = _contrast_text(highlight, panel_bg)
    art = _SETUP_ART.format(accent=accent, highlight=highlight, panel_text=panel_text,
                            symbol=_contrast_text(_mix(accent, highlight, .5), surface),
                            grid=_mix(panel_bg, panel_text, .32), base=_mix(panel_bg, accent, .22),
                            middle=_mix(panel_bg, accent, .58))
    font = "=Font.'Segoe UI'"
    name = target + "Setup" if target else words_of["screen"]
    wide = f"{name}.Width >= 840"
    small = f"{name}.Width < 460"
    centered = {"AlignInContainer": "=AlignInContainer.Center"}
    card_height = f"If({wide}, 450, If({small}, 894, 798))"
    card_width = f"Min(Parent.Width - 32, If({wide}, 928, 570))"
    def item(n, flex=0):
        n["props"].update(FillPortions=_f(flex), LayoutMinWidth="=0", LayoutMinHeight="=0")
        return n

    def title(name, value, size, color=ink, bold=False, align="Left"):
        return item(line("lbl" + name, value, size, color, "Semibold" if bold else "Normal", align, font=font))

    def action(name, caption, formula, bg, color, hover, width=None):
        # The library Button, recolored to the guide palette. Imported here: shadcn imports pa_build at load time.
        import shadcn
        n, = shadcn.component("Button", name, text=caption, action=formula, height=48)
        n["name"] = "btn" + name
        pr = n["props"]
        for k in ("X", "Y"):
            pr.pop(k, None)
        pr.update({"Width": f"={width}" if width else "=Parent.Width - 36", "Fill": _color(bg), "Color": _color(color),
                   "HoverFill": _color(hover), "PressedFill": _color(hover), "HoverColor": _color(color),
                   "PressedColor": _color(color), "Size": "=12", "Font": font,
                   "FocusedBorderColor": _color(_mix(bg, color, .78)),
                   **{"Radius" + c: "=12" for c in ("TopLeft", "TopRight", "BottomLeft", "BottomRight")}})
        return item(n)

    def copy_action(key, text):
        literal = ' & Char(10) &\n'.join('"' + line.replace('"', '""') + '"' for line in text.splitlines())
        formula = ('IfError(Copy(\n' + literal + '\n),\n'
                   f'Notify("{words_of["failed"].format(key=key)}", NotificationType.Error),\n'
                   f'Notify("{words_of["copied"].format(key=key)}", NotificationType.Success))')
        return action("Copy" if key == "OnStart" else "CopyFormulas", f"{words_of['copy']} {key}",
                      formula, highlight, copy_text, _hover(highlight, copy_text))

    resources = words_of["icons" if "IconSets" in payload else "theme"]
    steps = [(head, body.format(resources=resources)) for head, body in words_of["steps" if formulas else "only_onstart"]]
    rows = []
    for key, (head, body) in zip(("One", "Two", "Three"), steps):
        number = item(label_mid("lblNumber" + key, str(len(rows)+1), None, None, 34, 34, 16, badge_text,
                                "Semibold", "Center", badge, 17, font=font))
        number["props"]["AlignInContainer"] = "=AlignInContainer.Start"
        words = auto("conWords" + key, [title("Step"+key, head, 17, bold=True), title("Hint"+key, body, 15, muted)],
                     "V", 4, fp=0, w="Parent.Width - 48", align="Stretch", h="Parent.Height")
        rows.append(auto("conRow"+key, [number, words], "H", 14, fp=0, align="Start",
                         h=f"If({small}, 124, 92)"))
    instructions = auto("conInstructions", [title("Heading", words_of["heading"], 30, bold=True), *rows],
                        "V", 14, fp=0, w=f"If({wide}, Parent.Width - 410, Parent.Width - 32)",
                        h=f"If({small}, 474, 378)", align="Stretch", extra=centered)
    panel = auto("conCode", [
        title("File", words_of["file"] if formulas else "App.OnStart", 18, panel_text, True, "Center"),
        item(svg_img("imgLayers", art, None, None, None, 92 if formulas else 156, "")),
        title("Summary", words_of["summary"], 15, panel_text, False, "Center"),
        *([copy_action("Formulas", formulas)] if formulas else []),
        copy_action("OnStart", payload)
    ], "V", 14, w=f"If({wide}, 326, Parent.Width - 32)", h=f"If({wide}, 402, 356)",
                 fp=0, align="Stretch", justify="Center", fill=panel_bg, r=20,
                 pad=(12,18,12,18), extra=centered)
    main = auto("conMain", [instructions, panel], f"=If({wide}, LayoutDirection.Horizontal, LayoutDirection.Vertical)",
                f"If({wide}, 32, 16)", fp=0, w=card_width, h=card_height,
                pad=(24,16,24,f"If({wide}, 36, 16)"), align="Center", fill=surface, r=24, extra=centered)
    children = [main]
    if target:
        launch = action("Launch", words_of["launch"], f"Navigate({target}, ScreenTransition.Fade)",
                        accent, button_text, _hover(accent, button_text), 164)
        launch["props"].update(centered)
        children.append(launch)
    children.append(scroll_end("rctSetupEnd", 16))
    total = f"({card_height})" + (" + 66" if target else "")
    root = auto("conSetup", children, "V", 18, x=0, y=0, w="Parent.Width", h="Parent.Height", align="Center",
                pad=(f"Max(16, (Parent.Height - ({total})) / 2)",2,2,2),
                extra={"LayoutOverflowY":"=LayoutOverflow.Scroll"})
    return screen(name, [root], canvas, preview, name[3:])


def write_app(screens, path, shared_init, setup=True, decimal_comma=None, *, palette=None, order=True, lang="es"):
    """Write business screens, OnStart and (with app_startup) Formulas. First screen is the entry point.
    order numbers the business screens in the order given (scrWelcome -> scr1Welcome): Studio lists pasted screens
    by name, so without the number the entry screen landed after the others (2026-12-19). The setup guide takes 0
    and sorts first (scr0WelcomeSetup). Control names are not renamed.
    lang is the language of that guide (es, en) and proposes the separators of the text files; decimal_comma decides
    them when the maker's Studio uses others."""
    import re
    decimal_comma = _separators(decimal_comma, lang)
    project_tree.check_write(path)
    pages = list(screens)
    target = pages[0]["name"]
    if not re.fullmatch(r"scr[A-Za-z]\w*", target):
        raise ValueError("Use a simple entry name such as scrHome")
    import hashlib
    # The entry guard can refresh mutable defaults. Named formulas must be installed in Studio.
    definitions = None
    has_loads = isinstance(shared_init, Startup) and shared_init.has_loads
    if isinstance(shared_init, Startup):
        definitions = shared_init.definitions(decimal_comma)
        shared_init = "// App.Formulas required\n" + shared_init.onstart
    preview = None
    if not has_loads:
        build = hashlib.sha1((shared_init + (definitions or "")).encode("utf-8")).hexdigest()[:8]
        shared_init += f';\nSet(varAppBuild, "{build}")'
        preview = f'If(Coalesce(varAppBuild, "") <> "{build}",\n{onstart_text(shared_init, False)}\n)'
    payload = onstart_text(shared_init, decimal_comma)
    if setup:
        pages.insert(0, installation_guide(payload, target, None if definitions else preview, palette=palette, formulas=definitions,
                                            lang=lang))
    entry = 1 if setup else 0
    local = pages[entry].get("on_visible")
    # Never replay data initialization from the entry screen while OnStart is running.
    if not has_loads:
        pages[entry] = dict(pages[entry], on_visible=preview + (";\n" + local if local else ""))
    if len({p["name"].lower() for p in pages}) != len(pages):
        raise ValueError("Duplicate screen name")
    count = write_screens(pages, path)
    onstart = Path(path).with_suffix("").with_suffix(".OnStart.txt")
    onstart.write_text(payload, encoding="utf-8")
    files = [Path(path), onstart]
    if definitions:
        sidecar = onstart.with_suffix("").with_suffix(".Formulas.txt")
        sidecar.write_text(definitions, encoding="utf-8")
        files.append(sidecar)
    if order:
        business = [p["name"] for p in screens]
        digits = len(str(len(business)))
        names = {old: f"scr{str(i).zfill(digits)}{old[3:]}" for i, old in enumerate(business, 1)}
        if setup:
            # The installation guide comes first: it is the first step after pasting.
            names[pages[0]["name"]] = f"scr{'0' * digits}{pages[0]['name'][3:]}"
        for f in files:
            text = f.read_text(encoding="utf-8")
            for old, new in names.items():
                text = re.sub(rf"\b{old}\b", new, text)
            f.write_text(text, encoding="utf-8")
    project_tree.seal(path)
    return count
