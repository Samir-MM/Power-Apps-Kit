"""App kit: the building blocks every generated app shares, on top of pa_build and the shadcn library.

Theme: theme_mode(palette) gives one mode of varTheme (Light and Dark share the keys the adapters read:
varTheme.Color.*, varTheme.Text.*, varTheme.Field.*, varTheme.Radius.*). Start from LIGHT_PALETTE and DARK_PALETTE and
override the brand colors. Icons: lucide_icon(name) from the Lucide library (icons.py) and ICONS (name -> (svg, palette color)) for pa_build.app_startup (legacy pa_build.app_onstart).
Layout: T, P, TX, V, H, child, fit. Controls: every interactive control comes from the library through an adapter
(button, icon_button, icon_only, text_input, dropdown, date_input, toggle, search_box, field, tab_bar, badge, avatar,
dialog_card, alert_dialog, layer, overlay). Each adapter only binds theme, text, size, data and action, and carries
the fixes Studio taught (see references/layout.md and references/app-kit.md).

Verified in Studio.
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import kit_paths  # noqa: E402,F401  every code folder of the kit on sys.path
import math
import re

import pa_build as pb
import filter_policy
import icons as _icons
import label_width
import motion
from sizes import CONTROL, FIELD, NAV, TEXT
import record_logic

WIDE = "App.Width >= 1024"        # sidebar beside the page
NARROW = "App.Width < 640"        # phone: one column
PAD = "If(App.Width >= 640, 24, 16)"   # page padding, for the build scripts of projects

def rgba(h, a=1):
    h = h.lstrip("#")
    return f"RGBA({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)}, {a})"


def _q(s):
    return '"' + s + '"'


def _style(size, weight, color):
    return {"Size": size, "Weight": f"FontWeight.{weight}", "Color": rgba(color)}


def _font(name):
    if not re.fullmatch(r"[A-Za-z]+( [A-Za-z]+)*", name):
        raise ValueError(f"font must be the name of a Power Apps font, not {name!r}")
    return f"Font.'{name}'" if " " in name else f"Font.{name}"


def theme_mode(c, *, radii=(6, 8, 12), font="Segoe UI", canvas=None):
    """One mode's theme record from a palette dict. radii are the S, M and L corners in px, font is a Power Apps font
    name and canvas is the #RRGGBB page color behind the surfaces (None: the surface color)."""
    if len(radii) != 3 or any(isinstance(r, bool) or not isinstance(r, int) or r < 0 for r in radii):
        raise ValueError("radii must be three nonnegative integers: S, M and L")
    if canvas is not None and not re.fullmatch("#[0-9a-fA-F]{6}", canvas):
        raise ValueError("canvas must be #RRGGBB")
    return {
        "Font": _font(font),
        "Text": {
            "Display": _style(40, "Bold", "#FFFFFF"),
            "Title": _style(TEXT["Title"], "Semibold", c["ink"]),
            "Kpi": _style(TEXT["Kpi"], "Semibold", c["ink"]),
            "Heading": _style(TEXT["Heading"], "Semibold", c["ink"]),
            "Subheading": _style(TEXT["Subheading"], "Semibold", c["ink"]),
            "Label": _style(TEXT["Label"], "Semibold", c["ink"]),
            "Body": _style(TEXT["Body"], "Normal", c["ink"]),
            "Secondary": _style(TEXT["Secondary"], "Normal", c["text2"]),
            "Muted": _style(TEXT["Muted"], "Normal", c["muted"]),
            "Field": _style(TEXT["Field"], "Semibold", c["text2"]),
            "Caption": _style(TEXT["Caption"], "Normal", c["muted"]),
            "Button": _style(TEXT["Button"], "Semibold", "#FFFFFF"),
        },
        "Color": {
            "Focus": rgba(c.get("focus") or pb._mix(c["muted"], c["surface"], .20)),
            "Background": rgba(canvas or c["surface"]), "Surface": rgba(c["surface"]), "Sidebar": rgba(c["sidebar"]),
            "Soft": rgba(c["soft"]), "Subtle": rgba(c["subtle"]), "Border": rgba(c["edge"]),
            "BorderStrong": rgba(c["edgeStrong"]), "Ink": rgba(c["ink"]), "Text2": rgba(c["text2"]),
            "Muted": rgba(c["muted"]), "OnInk": rgba(c["onInk"]), "White": rgba("#FFFFFF"),
            "Transparent": "RGBA(0, 0, 0, 0)", "Hover": c["hover"], "Pressed": c["pressed"],
            "RowHover": c["rowHover"], "RowSel": c["rowSel"], "Scrim": "RGBA(10, 10, 10, 0.45)",
            "Primary": {"Base": rgba(c["primary"]), "Hover": rgba(c["primaryHover"]), "Soft": rgba(c["primarySoft"]),
                        "Text": rgba(c["primaryText"]), "Edge": rgba(c["primaryEdge"])},
            "Danger": {"Base": rgba(c["danger"]), "Hover": rgba(c["dangerHover"]), "Soft": rgba(c["dangerSoft"])},
            "DangerHover": c["dangerTint"], "DangerPressed": c["dangerTint2"],
            "Success": {"Text": rgba(c["success"]), "Fill": rgba(c["successSoft"]), "Edge": rgba(c["successEdge"])},
            "Warning": {"Text": rgba(c["warning"]), "Fill": rgba(c["warningSoft"]), "Edge": rgba(c["warningEdge"])},
            "Info": {"Text": rgba(c["info"]), "Fill": rgba(c["infoSoft"]), "Edge": rgba(c["infoEdge"])},
            "Result": rgba(c["result"]),
        },
        # Dropdown and date boxes: their open list is always white, so dark text and a light box in both modes
        "Field": {"Fill": rgba(c["fieldFill"]), "Text": rgba("#0A0A0A"), "Border": rgba(c["fieldEdge"])},
        # Colors written into SVG drawings (Gantt, architecture)
        "Hex": {"Ink": _q(c["ink"]), "Muted": _q(c["muted"]), "Border": _q(c["edge"]), "Grid": _q(c["grid"]),
                "Surface": _q(c["surface"]), "Soft": _q(c["soft"]), "Primary": _q(c["primary"]),
                "PrimaryText": _q(c["primaryText"]), "Strong": _q(c["edgeStrong"]), "Danger": _q(c["danger"])},
        "Radius": dict(zip("SML", radii)),
    }


def contrast(one, other):
    """WCAG contrast of two #RRGGBB colors."""
    def light(color):
        channels = [v / 255 for v in bytes.fromhex(color[1:])]
        return sum(w * (c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)
                   for c, w in zip(channels, (.2126, .7152, .0722))) + .05
    a, b = light(one), light(other)
    return max(a, b) / min(a, b)


def _until(color, end, *backs, least=4.5):
    """color, moved toward end in small steps until it reads on every back."""
    for step in range(0, 101, 4):
        made = pb._mix(color, end, step / 100)
        if all(contrast(made, back) >= least for back in backs):
            return made
    return end


def readable_primary(color, surface=None):
    """The brand color as a fill under white labels: the same hue, darker only when white would not read on it. surface is
    the one of the dark mode: there the color is also the focus ring, so a very dark one gets lighter until it shows."""
    made = _until(color, "#000000", "#FFFFFF")
    return _until(made, "#FFFFFF", surface, least=3) if surface else made


def brand_tints(primary, surface, dark=False):
    """The tints that go with a brand color: hover, soft fill, text, edge and the rows under the pointer or chosen. An app
    that gives only its primary gets all of them, so no color of the default palette is left in it."""
    toward = "#FFFFFF" if dark else "#000000"
    soft = pb._mix(primary, surface, .78 if dark else .92)
    text = _until(primary, toward, soft, surface)
    if dark:
        text = _until(pb._mix(primary, toward, .45), toward, soft, surface)
    glow = text if dark else primary
    return dict(primaryHover=pb._mix(primary, "#000000", .16), primarySoft=soft, primaryText=text,
                primaryEdge=pb._mix(primary, surface, .55 if dark else .74), rowHover=rgba(glow, .07),
                rowSel=rgba(glow, .12 if dark else .11), result=soft)


# The kit has no brand: without a color the primary is a gray, and nobody takes it for a choice. The color comes from the
# interview (brand.color in the app spec, app_look in Python) and its tints from brand_tints. Success, warning, danger and info
# mean something, so they never follow the brand.
NEUTRAL = "#3F3F46"
LIGHT_PALETTE = dict(ink="#0A0A0A", text2="#404040", muted="#666666", surface="#FFFFFF", sidebar="#F5F5F5", soft="#F5F5F5",
               subtle="#FAFAFA", edge="#E5E5E5", edgeStrong="#D4D4D4", onInk="#FFFFFF", grid="#F0F0F0",
               hover="RGBA(100, 100, 100, 0.09)", pressed="RGBA(100, 100, 100, 0.16)",
               primary=NEUTRAL, danger="#DC2626", dangerHover="#B91C1C", dangerSoft="#FEF2F2",
               dangerTint="RGBA(220, 38, 38, 0.12)", dangerTint2="RGBA(220, 38, 38, 0.22)",
               success="#166534", successSoft="#F0FDF4", successEdge="#BBF7D0", warning="#92400E",
               warningSoft="#FFFBEB", warningEdge="#FDE68A", info="#1E40AF", infoSoft="#EFF6FF", infoEdge="#BFDBFE",
               fieldFill="#FFFFFF", fieldEdge="#E5E5E5")
DARK_PALETTE = dict(ink="#FAFAFA", text2="#D4D4D4", muted="#A3A3A3", surface="#0A0A0A", sidebar="#111111", soft="#171717",
              subtle="#111111", edge="#262626", edgeStrong="#404040", onInk="#0A0A0A", grid="#1C1C1C",
              hover="RGBA(255, 255, 255, 0.07)", pressed="RGBA(255, 255, 255, 0.12)",
              primary=readable_primary(NEUTRAL, "#0A0A0A"), danger="#F87171", dangerHover="#EF4444", dangerSoft="#2A0E0E",
              dangerTint="RGBA(248, 113, 113, 0.14)", dangerTint2="RGBA(248, 113, 113, 0.24)",
              success="#4ADE80", successSoft="#052E16", successEdge="#14532D", warning="#FBBF24",
              warningSoft="#2A1A03", warningEdge="#713F12", info="#93C5FD", infoSoft="#0E1B33", infoEdge="#1E3A8A",
              fieldFill="#E9E9F2", fieldEdge="#404040")
LIGHT_PALETTE.update(brand_tints(LIGHT_PALETTE["primary"], LIGHT_PALETTE["surface"]))
DARK_PALETTE.update(brand_tints(DARK_PALETTE["primary"], DARK_PALETTE["surface"], dark=True))

# Icon colors by palette name, per mode. Canvas, Surface, Ink and Accent also feed the installation guide.
LIGHT_HEX = {"Canvas": "#FFFFFF", "Surface": "#FFFFFF", "Ink": "#0A0A0A", "Accent": NEUTRAL, "Muted": "#666666",
             "Primary": NEUTRAL, "PrimaryText": LIGHT_PALETTE["primaryText"], "Danger": "#DC2626", "White": "#FFFFFF"}
DARK_HEX = {"Canvas": "#0A0A0A", "Surface": "#0A0A0A", "Ink": "#FAFAFA", "Accent": NEUTRAL, "Muted": "#A3A3A3",
            "Primary": DARK_PALETTE["primaryText"], "PrimaryText": DARK_PALETTE["primaryText"], "Danger": "#F87171", "White": "#FFFFFF"}

# Icons come from the Lucide library (icons.py, every icon of https://lucide.dev): never draw a path by hand,
# validate.py errors on a 24 x 24 SVG that is not a library icon. LUCIDE keeps the kit's short keys.
LUCIDE_NAMES = {
    "Grid": "layout-grid", "Edit": "pen-line", "Users": "users", "Search": "search", "Plus": "plus",
    "Clock": "clock", "Zap": "zap", "Pct": "percent", "Code": "code", "Ext": "external-link", "Arrow": "arrow-right",
    "Back": "arrow-left", "Star": "star", "Chevron": "chevron-right", "UpDown": "chevrons-up-down", "Mail": "mail",
    "Del": "trash", "Close": "x", "Menu": "menu", "Exit": "log-out", "Monitor": "monitor", "Sun": "sun",
    "Moon": "moon", "Check": "check", "Lock": "lock", "File": "file", "Eye": "eye", "Shield": "shield-check",
}
LUCIDE = {key: _icons.body(name) for key, name in LUCIDE_NAMES.items()}


def lucide(body):
    """Wrap library markup (LUCIDE[key] or icons.body(name)) in the Lucide root. A body drawn by hand fails
    validation: use lucide_icon(name) for any other icon."""
    return ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' "
            "stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>" + body.replace('"', "'") + "</svg>")


def lucide_icon(name, stroke_width=2):
    """Any Lucide icon by name (python3 icons.py search <word> finds it)."""
    return _icons.svg(name, stroke_width)


# Default icon set: name -> (svg, palette color). One icon in two colors is two entries. Extend it per app.
ICONS = {
    "Grid": (LUCIDE["Grid"], "Muted"), "GridOn": (LUCIDE["Grid"], "PrimaryText"),
    "Edit": (LUCIDE["Edit"], "Muted"), "EditOn": (LUCIDE["Edit"], "PrimaryText"), "EditInk": (LUCIDE["Edit"], "Ink"),
    "Users": (LUCIDE["Users"], "Muted"), "UsersOn": (LUCIDE["Users"], "PrimaryText"),
    "Search": (LUCIDE["Search"], "Muted"), "Plus": (LUCIDE["Plus"], "White"), "PlusInk": (LUCIDE["Plus"], "Ink"),
    "Clock": (LUCIDE["Clock"], "Muted"), "Zap": (LUCIDE["Zap"], "Muted"), "Pct": (LUCIDE["Pct"], "Muted"),
    "Code": (LUCIDE["Code"], "Muted"), "Ext": (LUCIDE["Ext"], "PrimaryText"), "ExtWhite": (LUCIDE["Ext"], "White"),
    "ArrowWhite": (LUCIDE["Arrow"], "White"), "Star": (LUCIDE["Star"], "Ink"), "Chevron": (LUCIDE["Chevron"], "Muted"),
    "UpDown": (LUCIDE["UpDown"], "Muted"), "Mail": (LUCIDE["Mail"], "Muted"), "Del": (LUCIDE["Del"], "Danger"),
    "Close": (LUCIDE["Close"], "Muted"), "Menu": (LUCIDE["Menu"], "Ink"), "Exit": (LUCIDE["Exit"], "Danger"),
    "Monitor": (LUCIDE["Monitor"], "Ink"), "Sun": (LUCIDE["Sun"], "Ink"), "Moon": (LUCIDE["Moon"], "Ink"),
    "Check": (LUCIDE["Check"], "PrimaryText"), "CheckWhite": (LUCIDE["Check"], "White"), "Lock": (LUCIDE["Lock"], "Muted"), "File": (LUCIDE["File"], "Muted"),
    "Eye": (LUCIDE["Eye"], "Muted"), "EyeOn": (LUCIDE["Eye"], "PrimaryText"),
    "Shield": (LUCIDE["Shield"], "Muted"), "ShieldOn": (LUCIDE["Shield"], "PrimaryText"),
}
ICONS = {k: (lucide(svg), color) for k, (svg, color) in ICONS.items()}
# Placeholder for the team's logo: replace the LogoMark entry with the real one (svg_to_image.py)
ICONS["LogoMark"] = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 36 36'><rect width='36' height='36' rx='8' "
                     f"fill='{NEUTRAL}'/><text x='18' y='21.5' text-anchor='middle' font-family='Segoe UI, Arial' "
                     "font-size='9' font-weight='700' fill='#FFFFFF'>LOGO</text></svg>", "White")

# ---------------------------------------------------------------- sample data

def _fx(v):
    """A JSON value as a Power Fx literal: dates become Date(), lists become lines joined with Char(10)."""
    if v is None:
        return "Blank()"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, list):
        return " & Char(10) & ".join(_fx(x) for x in v) or '""'
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        y, m, d = v.split("-")
        return f"Date({int(y)}, {int(m)}, {int(d)})"
    return '"' + v.replace('"', '""') + '"'


def sample_table(rows):
    """Pure Table expression for immutable App.Formulas data or a mutable seed."""
    out = []
    for i, r in enumerate(rows, 1):
        rec = {"ID": r.get("Id", i), **{c: v for c, v in r.items() if c != "Id"}}
        out.append("        {" + ", ".join(f"{c}: {_fx(v)}" for c, v in rec.items()) + "}")
    return "Table(\n" + ",\n".join(out) + "\n    )"


def seed(col, rows):
    return f"ClearCollect(\n    {col},\n    {sample_table(rows)}\n)"


def local_demo_users(rows, collection="colUsuarios", extra=None):
    """Seed local test roles, including the current Power Apps player as Admin. Never use for live data.
    extra adds literal fields the fixture schema has (e.g. Area). Activo: true is added only when the fixtures
    have an Activo column, so the tester's record keeps the collection's schema."""
    if not re.fullmatch(r"[A-Za-z]\w*", collection):
        raise ValueError("Expected a collection name")
    next_id = max((r.get("Id", r.get("ID", i)) for i, r in enumerate(rows, 1)), default=0) + 1
    fixtures = (f"Filter({sample_table(rows)}, Lower(Trim(Correo)) <> Lower(Trim(User().Email))), "
                if rows else "")
    fields = "".join(f", {k}: {_fx(v)}" for k, v in (extra or {}).items())
    active = ", Activo: true" if not rows or any("Activo" in r for r in rows) else ""
    return (f'ClearCollect({collection}, {fixtures}{{ID: {next_id}, Nombre: User().FullName, '
            f'Correo: User().Email{fields}, Rol: "Admin"{active}}})')


def initials(name):
    return (f"With({{nm: Split(Trim({name}), \" \")}}, Upper(Left(First(nm).Value, 1) & "
            f"If(CountRows(nm) > 1, Left(Last(nm).Value, 1), \"\")))")


# ---------------------------------------------------------------- primitives

def T(name, s, style="Body", **kw):
    """One line of text in an AutoLayout stack, styled from a token."""
    n = pb.line(name, s, pb.tok(f"Text.{style}.Size"), pb.tv(f"Text.{style}.Color"),
                pb.tv(f"Text.{style}.Weight"), align=kw.pop("align", "Left"), **kw)
    n["props"]["Font"] = "=varTheme.Font"
    return n


def P(name, s, style="Body", **kw):
    """Wrapping text that grows with its content (AutoHeight) in an AutoLayout stack."""
    # A token Size is blank while Studio lays out the pasted screen, and an AutoHeight text then clips or scrolls:
    # wrapping text gets the literal size so AutoHeight measures it.
    n = pb.line(name, s, float(pb.tok(f"Text.{style}.Size")), pb.tv(f"Text.{style}.Color"),
                pb.tv(f"Text.{style}.Weight"), align=kw.pop("align", "Left"), **kw)
    n["props"]["Font"] = "=varTheme.Font"
    n["props"]["AutoHeight"] = "=true"
    n["props"].pop("Height", None)
    return n


def TX(name, s, style, x, y, w, **kw):
    """Positioned one-line text (gallery templates and manual layers)."""
    n = pb.text(name, s, x, y, w, pb.tok(f"Text.{style}.Size"), pb.tv(f"Text.{style}.Color"),
                pb.tv(f"Text.{style}.Weight"), align=kw.pop("align", "Left"), **kw)
    n["props"]["Font"] = "=varTheme.Font"
    return n


def child(n, fp=0, align=None, w=None, h=None):
    """Make a node an AutoLayout child: FillPortions, minimum sizes and optional alignment."""
    p = n["props"]
    p.pop("X", None)
    p.pop("Y", None)
    p["FillPortions"] = f"={fp}"
    p["LayoutMinWidth"] = "=0"
    p["LayoutMinHeight"] = "=0"
    if align:
        p["AlignInContainer"] = f"=AlignInContainer.{align}"
    if w is not None:
        p["Width"] = f"={w}"
    if h is not None:
        p["Height"] = f"={h}"
    return n


def _num(v):
    try:
        return float(str(v).lstrip("="))
    except ValueError:
        return 0


def fit_expr(c):
    """The content height of a vertical stack as a formula (see fit), without setting it."""
    p = c["props"]
    gap = _num(p.get("LayoutGap", 0))
    base = _num(p.get("PaddingTop", 0)) + _num(p.get("PaddingBottom", 0)) - gap
    return f"({base:g} + " + " + ".join(f"If({k['name']}.Visible, {height_of(k)} + {gap:g}, 0)"
                                         for k in c["children"]) + ")"


def height_of(k):
    """A child's height for a parent formula. A container's Height is inlined: Studio can collapse an AutoLayout
    container whose Height reads a nested container's Height. Texts and controls are read by name."""
    if k["control"].startswith("GroupContainer"):
        return "(" + k["props"].get("Height", "=0").lstrip("=") + ")"
    return f"{k['name']}.Height"


def fit(c, *caps):
    """Height of a vertical stack = its padding + the visible children's heights + the gaps between them.
    The formula reads each child's real Height, so wrapped text (AutoHeight) and hidden rows never clip or leave
    holes. Children must not size themselves from Parent.Height. caps: its maximums (a modal never grows past the screen)."""
    total = fit_expr(c)
    c["props"]["Height"] = f"=Min({total}, {', '.join(caps)})" if caps else f"={total}"
    return c


def V(name, kids, gap=0, **kw):
    kw.setdefault("align", "Stretch")
    return pb.auto(name, kids, "V", gap, **kw)


def H(name, kids, gap=0, **kw):
    kw.setdefault("align", "Center")
    return pb.auto(name, kids, "H", gap, **kw)


def card_props(n, fill="varTheme.Color.Surface", border="varTheme.Color.Border", r="varTheme.Radius.L"):
    p = n["props"]
    p["Fill"] = f"={fill}"
    if border:
        p.update({"BorderColor": f"={border}", "BorderThickness": "=1", "BorderStyle": "=BorderStyle.Solid"})
    for k in ("RadiusTopLeft", "RadiusTopRight", "RadiusBottomLeft", "RadiusBottomRight"):
        p[k] = f"={r}"
    return n


def rule(name, vertical=False):
    """A 1 px divider in an AutoLayout stack."""
    n = pb.rect(name, None, None, 1 if vertical else None, None if vertical else 1, "#E5E5E5")
    n["props"]["Fill"] = "=varTheme.Color.Border"
    return child(n, 0, "Stretch", w=1 if vertical else None, h=None if vertical else 1)


def spacer(name, fp=1):
    return child(pb.manual(name, [], w=1, h=1), fp)


def hero_copy(title, body=None, stats=(), *, wide="App.Width >= 900", show_stats="true"):
    """The words over the picture of an entry screen: figures, title and explanation on one left edge, as tall as their
    content, so the stack that holds them can leave them at the bottom (put a spacer before). title and body are literal
    text; stats are formulas of short texts ("7 proveedores"), one pill each, as wide as its text. A single fixed pill
    with centered text never lined up with the title, and a fixed height left a hole under the text (2026-12-23)."""
    head = P("lblHeroTitle", title, "Title")
    head["props"].update(Color="=varTheme.Color.White", Size=f"=If({wide}, 34, 26)")
    words = [head]
    if body:
        text = P("lblHeroBody", body, "Body")
        text["props"]["Color"] = "=RGBA(255, 255, 255, 0.88)"
        words.append(text)
    kids = [child(fit(V("conHeroWords", words, 6)), 0, "Stretch")]
    if stats:
        pills = []
        for i, value in enumerate(stats, 1):
            label = pb.label_mid(f"lblHeroStat{i}", "=" + value, 0, 0, 10, 26, 12, "#FFFFFF", "Semibold", "Center")
            label["props"]["Font"] = "=varTheme.Font"
            pill = H(f"conHeroStat{i}", [child(label, 1)], w=f"Len({value}) * 7 + 24", h=28, r=14)
            pill["props"]["Fill"] = "=RGBA(255, 255, 255, 0.18)"       # no border: Studio would cut it at the left edge
            pill["props"]["Visible"] = f"=Len({value}) > 0"        # a figure the person may not see is an empty text
            pills.append(child(pill, 0, "Center"))
        row = child(H("conHeroStats", pills, 8, h=32), 0, "Stretch")
        row["props"]["Visible"] = f"={wide} && {show_stats}"
        kids.insert(0, row)
    return child(fit(V("conHeroCopy", kids, 14)), 0, "Stretch")


def img(name, value, w, h, alt="", **kw):
    n = pb.image(name, value if value.startswith("=") else "=" + value, None, None, w, h, alt, **kw)
    n["props"].pop("X", None)
    n["props"].pop("Y", None)
    return n


def icon(name, key, size=16, alt="", **kw):
    return img(name, f"=varIcons.{key}", size, size, alt, **kw)


# ---------------------------------------------------------------- component library (shadcn) adapters
# Every interactive control is a library component: the adapters below only bind the app's theme, text, size,
# data and action. Nothing here draws a control from scratch (GUIDE.md, Library components only).


import shadcn  # noqa: E402

DANGER = "varTheme.Color.Danger.Base"
# Red text over a red tint: Danger.Base is under 4.5:1 there in the light theme.
DANGER_TEXT = "If(varDarkMode, varTheme.Color.Danger.Base, varTheme.Color.Danger.Hover)"
_CORNERS = ("RadiusTopLeft", "RadiusTopRight", "RadiusBottomLeft", "RadiusBottomRight")
_RADIUS_STEPS = {"=6": "=varTheme.Radius.S", "=8": "=varTheme.Radius.M", "=12": "=varTheme.Radius.L"}
_library = shadcn.design(primary="varTheme.Color.Primary.Base", hover="varTheme.Color.Primary.Hover",
                         surface="varTheme.Color.Surface", edge="varTheme.Color.Border", soft="varTheme.Color.Soft",
                         ink="varTheme.Color.Ink", muted="varTheme.Color.Muted", danger=DANGER,
                         onPrimary="varTheme.Color.White", onDanger="varTheme.Color.White", radius="varTheme.Radius.M",
                         font="varTheme.Font")


def UI(name, instance, **options):
    """Library component in the app's theme. Panels keep their own step of the radius scale (6, 8 and 12 are S, M and
    L); pills and circles, whose radius is half their size, stay numeric."""
    nodes = _library(name, instance, **options)
    for p in (n["props"] for root in nodes for n in _walk(root)):
        for corner in _CORNERS:
            step = _RADIUS_STEPS.get(p.get(corner))
            if step and f"={2 * int(p[corner][1:])}" not in (p.get("Width"), p.get("Height")):
                p[corner] = step
        if pb.THEME and p.get("Fill") == "=" + DANGER and p.get("Color") == "=varTheme.Color.White" and "HoverFill" in p:
            p.update(_danger_fills(), FocusedBorderColor="=varTheme.Color.White")
    return nodes

# kind -> (library variant of Button, extra theme)
_VARIANTS = {
    "primary": (None, {}),
    "outline": ("outline", {}),
    "ghost": ("ghost", {}),
    "link": ("link", {}),
    "danger": ("destructive", {}),
    "dangerOutline": ("outline", {"ink": DANGER_TEXT, "edge": DANGER, "soft": "varTheme.Color.Danger.Soft"}),
    "dangerGhost": ("ghost", {"ink": DANGER_TEXT, "soft": "varTheme.Color.DangerHover"}),
}
_PLACE = ("X", "Y", "FillPortions", "AlignInContainer", "LayoutMinWidth", "LayoutMinHeight")


def _walk(n):
    yield n
    for c in n["children"]:
        yield from _walk(c)


def _rename(nodes, names):
    """Give library controls the app's names and rewrite the references inside the component."""
    for n in (m for root in nodes for m in _walk(root)):
        for k, v in list(n["props"].items()):
            for old, new in names.items():
                v = re.sub(rf"\b{old}\b", new, v)
            n["props"][k] = v
        if n["name"] in names:
            n["name"] = names[n["name"]]
    return nodes


def _inst(name):
    """A unique PascalCase instance id from an app control name (btnMgSave -> MgSave)."""
    rest = re.sub(r"^[a-z]+", "", name)
    return rest[0].upper() + rest[1:] if rest else "X"


def _unplace(n):
    for k in _PLACE:
        n["props"].pop(k, None)
    return n


def _q_or_fx(label):
    return label if label.startswith("=") else '="' + label.replace('"', '""') + '"'


def lib(component, name, variant=None, theme=None, **kw):
    """One library component, its root renamed to name. Returns the node list (root first)."""
    nodes = UI(component, _inst(name), variant=variant, theme=theme, **kw)
    for node in (n for root in nodes for n in _walk(root)):      # its copy buttons answer with a toast
        copied = re.fullmatch(r'(=?Copy\((.+)\)); Notify\("(Copiado)"\)', node["props"].get("OnSelect", ""))
        if copied:
            node["props"]["OnSelect"] = f"{copied[1]}; {toast('info', _text(copied[3]), copied[2])}"
    return _rename(nodes, {nodes[0]["name"]: name})


def _danger_fills():
    """Fills of a red button with a white label. The light red in both modes: the dark palette's reds are text colors,
    too pale under a white label."""
    red = "varTheme" if pb.THEME and pb.THEME_DARK is pb.THEME else pb.THEME_SETS + ".Light"
    pressed = "=" + _rgba_fx(_darken(_theme_rgb("Danger.Hover")[0], .175))
    return {"Fill": f"={red}.Color.Danger.Hover", "HoverFill": pressed, "PressedFill": pressed}


def _roomy(label, w, icon=0):
    """w, or more when a literal label needs it to keep label_width.SIDE px of air on both sides. A formula stays."""
    if not isinstance(w, (int, float)) or label.startswith("="):
        return w
    return max(w, math.ceil(label_width.width(label)) + icon + 2 * label_width.SIDE)


def button(name, label, action, kind="primary", w=120, h=CONTROL, size=14, align="Center", pad_left=0, tip=None):
    """Library Button in the given variant. label is literal text or a formula starting with '='."""
    variant, theme = _VARIANTS[kind]
    if align == "Center":
        w = _roomy(label, w)
    b = _unplace(lib("Button", name, variant, theme)[0])
    p = b["props"]
    p.update({"Text": _q_or_fx(label), "OnSelect": "=" + action, "Width": f"={w}", "Height": f"={h}",
              "Size": f"={round(size * 0.75, 2)}"})
    if kind == "danger":
        p.update(_danger_fills())
    if kind in ("primary", "danger"):
        p["FocusedBorderColor"] = "=varTheme.Color.White"
    elif kind.startswith("danger"):
        p["FocusedBorderColor"] = "=varTheme.Color.Danger.Base"
    else:
        p["FocusedBorderColor"] = "=varTheme.Color.Focus"
    if align != "Center" or pad_left:
        p.update({"Align": f"=Align.{align}", "PaddingLeft": f"={pad_left}"})
    if tip:
        p["Tooltip"] = '="' + tip + '"'
    return b


def text_width(label, size=14, k=0.52):
    """Estimated width in px of a one-line label. label is literal text or a formula that starts with '='.
    The '=' is dropped before the formula goes inside Len(): '=' inside another formula is a syntax error."""
    if label.startswith("="):
        return f"(Len({label[1:]}) * {size} * {k})"
    return str(round(len(label) * size * k))


_COLORS = ("FocusedBorderColor", "Fill", "HoverFill", "PressedFill", "Color", "HoverColor", "PressedColor", "BorderThickness",
           "BorderColor", "HoverBorderColor")


def icon_button(name, key, label, action, kind="primary", w=140, h=CONTROL, size=14, icon_size=16, right=False):
    """Library ButtonWithIcon, recolored to the variant. right=True puts the icon after the text."""
    con = _unplace(lib("ButtonWithIcon", "con" + name)[0])
    btn, ico = con["children"]
    _rename([con], {btn["name"]: "btn" + name, ico["name"]: "img" + name})
    look = button("btn" + name, label, action, kind, w, h, size)["props"]
    bp = btn["props"]
    for k in _COLORS:
        if k in look:
            bp[k] = look[k]
    bp.update({"Text": _q_or_fx(label), "OnSelect": "=" + action, "Size": f"={round(size * 0.75, 2)}"})
    beside = icon_size + label_width.ICON_GAP
    text = label_width.in_formula(bp["Text"], round(size * 0.75, 2))
    con["props"].update({"Width": f"={_roomy(label, w, beside)}", "Height": f"={h}"})
    ico["props"].update({"Image": f"=varIcons.{key}", "Width": f"={icon_size}", "Height": f"={icon_size}"})
    if right:
        bp["PaddingLeft"] = f"=Max(8, RoundDown((Self.Width - {beside} - {text}) / 2, 0))"
        ico["props"]["X"] = (f"=btn{name}.X + btn{name}.PaddingLeft + {text.replace('Self.', f'btn{name}.')}"
                             f" + {label_width.ICON_GAP}")
    else:
        bp["PaddingLeft"] = f"=Max({beside + 8}, RoundDown((Self.Width + {beside} - {text}) / 2, 0))"
        ico["props"]["X"] = f"=btn{name}.X + btn{name}.PaddingLeft - Self.Width - {label_width.ICON_GAP}"
    return con


def icon_only(name, key, tip, action, kind="ghost", size=32, icon_size=16, visible=None):
    """Library ButtonIcon (icon only, tooltip), recolored to the variant. Row actions and toolbars."""
    con = _unplace(lib("ButtonIcon", "con" + name)[0])
    btn, ico = con["children"]
    _rename([con], {btn["name"]: "btn" + name, ico["name"]: "img" + name})
    look = button("btn" + name, tip, action, kind)["props"]
    bp = btn["props"]
    for k in ("FocusedBorderColor", "Fill", "HoverFill", "PressedFill", "BorderThickness", "BorderColor", "HoverBorderColor"):
        if k in look:
            bp[k] = look[k]
    bp.update({"Text": f'="{tip}"', "Tooltip": f'="{tip}"', "OnSelect": "=" + action})
    con["props"].update({"Width": f"={size}", "Height": f"={size}"})
    ico["props"].update({"Image": f"=varIcons.{key}", "Width": f"={icon_size}", "Height": f"={icon_size}",
                         "X": "=(Parent.Width - Self.Width) / 2", "Y": "=(Parent.Height - Self.Height) / 2"})
    if bp.get("Fill", "").replace(" ", "") in ("=RGBA(0,0,0,0)", "=varTheme.Color.Transparent"):
        # A ghost button is see-through: the icon goes under it so the whole button shows hover and takes the click
        # (on top, the icon covered the center and only the edge reacted, 2026-12-18).
        ico["covered"] = True
        con["children"] = [ico, btn]
        danger = "Danger" in bp.get("HoverFill", "")
        bp.update({"HoverFill": "=varTheme.Color." + ("DangerHover" if danger else "Hover"),
                   "PressedFill": "=varTheme.Color." + ("DangerPressed" if danger else "Pressed")})
    if visible:
        con["props"]["Visible"] = "=" + visible
    return con


def expanded_gallery(gallery, *, child_actions=False):
    """For content-height galleries only. Keep labels and the individual actions in the tab order."""
    gallery["props"]["Selectable"] = "=false"
    gallery["focus_role"] = "child-actions" if child_actions else "read-only"
    return gallery


def row_gutter(gallery, row, margin=6, cols=None):
    """Formula of the free space at the right of a row card in a list that may scroll. While it scrolls, Studio draws its
    bar over the last 12 px of the row and cuts what is there (2026-12-23); a short list keeps the plain margin.
    Use it in the widths and the right-hand X of the row: Width = gallery.Width - left - row_gutter(...).
    cols is the number of cards per line of a wrapped gallery."""
    rows = f"RoundUp({gallery}.AllItemsCount / {cols}, 0)" if cols else f"{gallery}.AllItemsCount"
    return f"If({rows} * ({row}) > {gallery}.Height, {12 + min(margin, 6)}, {margin})"


SHEET = (1123, 794)      # horizontal A4 in pixels, as a browser prints it
PAPER = {"Surface": 'ColorValue("#FFFFFF")', "Ink": 'ColorValue("#171717")', "Muted": 'ColorValue("#525252")'}


def print_sheet(name, title, detail, body, back, *, portrait=False, width=None):
    """The screen that saves something as PDF (references/print-pdf.md): Print() prints the whole open screen, so this one
    holds only the sheet. name: its screen, such as "scrOrderSheet"; title and detail: text or formulas; body: nodes in light
    literal colors, with widths taken from the sheet; back: what Volver runs; width: a formula, for more than one A4."""
    wide, tall = reversed(SHEET) if portrait else SHEET
    width, printing = width or str(wide), f"{name}.Printing"
    hint = "En la ventana que se abre, elige Guardar como PDF." if portrait else "En la ventana que se abre, elige Diseño: Horizontal y guarda como PDF."
    bar = H("conSheetBar", [child(button("btnSheetBack", "Volver", back, "outline", 96), 0), child(P("lblSheetHint", hint, "Muted"), 1),
                            child(button("btnSheetPrint", "Guardar como PDF", "Print()", "primary", 168), 0)], 12, h=64, pad=(12, 32, 12, 32))
    bar["props"].update(Fill="=varTheme.Color.Surface", Visible=f"=!{printing}")
    head = [child(P("lblSheetTitle", title, "Heading"), 0, "Stretch"), child(P("lblSheetDetail", detail, "Muted"), 0, "Stretch")]
    for line, tone in zip(head, ("Ink", "Muted")):
        line["props"]["Color"] = "=" + PAPER[tone]
    paper = V("conSheetPaper", [*head, *body], 12, pad=(28, 32, 20, 32))
    # On the screen it can be longer than the window; what is out of the sheet is not printed.
    paper["props"].update(Fill="=" + PAPER["Surface"], LayoutOverflowY=f"=If({printing}, LayoutOverflow.Hide, LayoutOverflow.Scroll)")
    root = V("conSheetRoot", [child(bar, 0, "Stretch"), child(paper, 1, "Stretch")], 0, x=0, y=0, w="Parent.Width", h="Parent.Height")
    root["props"]["Fill"] = "=" + PAPER["Surface"]
    return pb.screen(name, [root], "=" + PAPER["Surface"], width=f"If({printing}, {width}, Max(App.Width, App.MinScreenWidth))",
                     height=f"If({printing}, RoundDown({width} * {tall} / {wide}, 0), Max(App.Height, App.MinScreenHeight))")


def inset_target(node, *, gutter=0):
    """Inset a full-size hit area by 2 px per edge, plus any right scrollbar gutter."""
    p = node["props"]
    p.update(X="=2", Y="=2", Width=f"=Max(0, ({p['Width'][1:]}) - {4 + gutter})",
             Height=f"=Max(0, ({p['Height'][1:]}) - 4)")
    return node


def theme_choice(name="Um", labels=("Claro", "Oscuro")):
    """Bind both the active pill and its action to the same mode variable."""
    light, dark = labels
    modes = []
    for key, label, ico, value in (("Light", light, "Sun", "false"), ("Dark", dark, "Moon", "true")):
        selected = f"Coalesce({pb.MODE}, false) = {value}"
        b = icon_button(name + key, ico, label, pb.apply_mode(value), "ghost", 114, 32, 13, 14)
        b["children"][0]["props"].update(
            Fill=f"=If({selected}, varTheme.Color.Surface, varTheme.Color.Transparent)",
            BorderThickness=f"=If({selected}, 1, 0)", BorderColor="=varTheme.Color.Border",
            Tooltip=pb._q(label))
        modes.append(child(b, 1))
    seg = H("con" + name + "Theme", modes, 2, h=40, pad=(4, 4, 4, 4), r="varTheme.Radius.M")
    seg["props"]["Fill"] = "=varTheme.Color.Soft"
    return child(seg, 0)


def overlay(name, action, w="Parent.Width", h="Parent.Height", x=0, y=0, hover="varTheme.Color.RowHover",
            pressed="varTheme.Color.RowSel", r=0, tip=None):
    """Transparent hit target placed over a composed row or card (the library's table_target, themed)."""
    b = pb.overlay_button(name, x, y, w, h, action, "=" + hover, "=" + pressed, r=r, tip=tip)
    shadcn.interaction_style(b)
    b["props"]["FocusedBorderColor"] = "=varTheme.Color.Focus" if "Focus" in pb.THEME.get("Color", {}) else "=varTheme.Color.Ink"
    b["lib"] = "table_target"
    return b


def badge(name, text_fx, color, fill, edge, w=None, h=26, dot=False):
    """Library Badge (Status with a dot). text_fx is a formula without '='; colors are formulas with '='."""
    con = _unplace(lib("Status" if dot else "Badge", "con" + name)[0])
    kids = con["children"]
    lbl = kids[-1]
    names = {lbl["name"]: "lbl" + name}
    if dot:
        names[kids[0]["name"]] = "con" + name + "Dot"
        kids[0]["props"]["Fill"] = color
    _rename([con], names)
    lbl["props"].update({"Text": "=" + text_fx, "Color": color})
    con["props"].update({"Width": f"={w or f'Len({text_fx}) * 7 + {38 if dot else 24}'}", "Height": f"={h}",
                         "Fill": fill, "BorderColor": edge, "BorderThickness": "=1",
                         "BorderStyle": "=BorderStyle.Solid"})
    for k in ("RadiusTopLeft", "RadiusTopRight", "RadiusBottomLeft", "RadiusBottomRight"):
        con["props"][k] = f"={h / 2:g}"
    return con


# Profile colors. The avatar fills a pastel tint (dark shade in dark mode) and writes the initials in the deep tone, 5:1
# or more in both themes. What must differ is the tint, not this hex: twelve deep hues once looked like five pastels
# (2026-12-23), so any two tints are 2.6 or more apart in OKLab x 100 (tests/test_avatars.py). The first ones differ most.
# Store one per person in a Color column, picked at random on create.
AVATAR_COLORS = ["#3B5B92", "#D818C5", "#109310", "#E73623", "#1818D8", "#650B0B", "#8B854B", "#19571F",
                 "#0B0B65", "#7C0E7C", "#A960A9", "#109379", "#7E4025", "#7123E7", "#D81865", "#234AE7",
                 "#273549", "#6085A9", "#352A92", "#AA1322", "#9F36BA", "#C15A15", "#5B7C0E", "#2371E7"]
AVATAR_TINT = 0.75
# Color of the signed-in person's avatar in the shared profile row and menu (an app sets it, e.g. "myAccount.Color").
PROFILE_COLOR = None


def avatar_palette():
    """App.Formulas table of the profile colors (name it appAvatarColors)."""
    return "Table(" + ", ".join(f'{{Hex: "{c}"}}' for c in AVATAR_COLORS) + ")"


def random_avatar_color(current=None, table="appAvatarColors"):
    """A random profile color, different from current when given."""
    pool = f"Filter({table}, Hex <> curColor)" if current else table
    pick = f"With({{colorPool: {pool}}}, Index(colorPool, RandBetween(1, CountRows(colorPool))).Hex)"
    return f"With({{curColor: {current}}}, {pick})" if current else pick


def _name_color(name_fx):
    """Stable fallback color from the name, for records without a stored Color."""
    hues = "[" + ", ".join(f'"{c}"' for c in AVATAR_COLORS) + "]"
    return (f'Index({hues}, Mod(Len(Trim({name_fx})) * 7 + Coalesce(Find(Upper(Left(Trim({name_fx}), 1)), '
            f'"ABCDEFGHIJKLMNOPQRSTUVWXYZ"), 0), {len(AVATAR_COLORS)}) + 1).Value')


def avatar(name, name_fx, size=32, text=12, color_fx=None):
    """Initials avatar: a round text chip tinted with the person's color. Apps never show profile photos.
    color_fx is the stored hex (e.g. ThisItem.Color); without it the color comes from the name."""
    hex_fx = f"Coalesce({color_fx}, {_name_color(name_fx)})" if color_fx else _name_color(name_fx)
    # First and Last of Split run once per gallery row: take the first letter of the first two words instead.
    letters = (f'With({{avName: Trim({name_fx})}}, Upper(Left(avName, 1) & '
               f'If(IsBlank(Find(" ", avName)), "", Mid(avName, Find(" ", avName) + 1, 1))))')
    a = pb.label_mid("ava" + name, "=" + letters, 0, 0, size, size, text, "#000000", "Semibold", "Center",
                     fill="#FFFFFF", r=size / 2)
    a["props"].pop("X", None), a["props"].pop("Y", None)
    a["props"].update({
        "Font": "=varTheme.Font", "AccessibleLabel": "=" + name_fx, "PaddingLeft": "=0", "PaddingRight": "=0",
        "Fill": f"=With({{avColor: ColorValue({hex_fx})}}, If({pb.MODE}, ColorFade(avColor, -0.55), ColorFade(avColor, {AVATAR_TINT})))",
        "Color": f"=With({{avColor: ColorValue({hex_fx})}}, If({pb.MODE}, ColorFade(avColor, 0.75), ColorFade(avColor, -0.3)))"})
    return pb.custom(a, "Library Avatar (ModernAvatar) ignores Fill in Studio and shows photos; initials chip with the person's color")


# ---------------------------------------------------------------- inputs

def text_input(name, default, hint, label, h=FIELD, multiline=False, number=False, invalid=None):
    """Library Input (Textarea when multiline)."""
    t = _unplace(lib("Textarea" if multiline else "Input", name)[0])
    p = t["props"]
    p.pop("Width", None)
    p.update({"Default": "=" + default, "HintText": f'="{hint}"', "AccessibleLabel": f'="{label}"', "Height": f"={h}"})
    if number:
        p["Format"] = "=TextFormat.Number"
    if invalid:
        p["BorderColor"] = f"=If({invalid}, varTheme.Color.Danger.Base, varTheme.Color.Border)"
    return child(t, 0, "Stretch")


def dropdown(name, items, default, label, h=FIELD, onchange=None):
    """Library Select (ModernDropdown). To start empty, default is '""': Studio rejects {Value: Blank()}."""
    if default.replace(" ", "") == "Blank()":
        default = '""'
    d = _unplace(lib("Select", name)[0])
    p = d["props"]
    p.pop("Width", None)
    p.update({"Items": "=" + items, "ItemDisplayText": "=ThisItem.Value", "Default": "={Value: " + default + "}",
              "AccessibleLabel": f'="{label}"', "Height": f"={h}"})
    if onchange:
        p["OnChange"] = "=" + onchange
    return child(d, 0, "Stretch")


def date_input(name, default, label, h=FIELD, invalid=None):
    """Library DatePicker (ModernDatePicker)."""
    d = _unplace(lib("DatePicker", name)[0])
    p = d["props"]
    p.pop("Width", None)
    p.update({"DefaultDate": "=" + default, "AccessibleLabel": f'="{label}"', "Height": f"={h}",
              "Format": "=DatePickerFormat.Short"})
    if invalid:
        p["BorderColor"] = f"=If({invalid}, varTheme.Color.Danger.Base, varTheme.Field.Border)"
    return child(d, 0, "Stretch")


def toggle(name, default, label, onchange, *, external_label=False):
    """Show state text, or preserve 54 x 32 beside a separate visible label."""
    t = _unplace(lib("Switch", name)[0])
    t["props"].update({"Default": "=" + default, "AccessibleLabel": pb._q(label), "OnChange": "=" + onchange,
                       "Width": "=54", "Height": "=32"})
    if external_label:
        t["focus_role"] = "compact-switch"
    t["props"]["ShowLabel"] = "=false" if external_label else "=true"
    if not external_label:
        t["props"].update(Width="=104", Size="=10.5", Color="=varTheme.Color.Ink", TrueText='="Sí"', FalseText='="No"')
    return child(t, 0, "Center")


def search_box(name, hint, label, w=None, h=CONTROL):
    """Library SearchInput (text input with a clear button) with the search icon inside on the left. Returns the
    con<name> container; the input is txt<name>."""
    t = _unplace(lib("SearchInput", "txt" + name)[0])
    p = t["props"]
    p.update({"HintText": f'="{hint}"', "AccessibleLabel": f'="{label}"', "DelayOutput": "=true",
              "X": "=3", "Y": "=2", "Width": "=Parent.Width - 6", "Height": f"={h}", "PaddingLeft": "=38"})
    ico = icon("img" + name + "Icon", "Search", 16)
    ico["props"].update({"X": "=16", "Y": f"={(h + 4 - 16) / 2:g}"})
    c = pb.manual("con" + name, [t, ico], w=w or "Parent.Width", h=h + 4)
    if not w:
        c["props"].pop("Width")   # an auto-layout parent sizes it (Stretch or FillPortions)
    return c


def spinner(name, label, visible):
    """Library Spinner (ModernSpinner) with its text: the sign of loading. It moves by itself in every player, which an
    animated SVG does not (references/motion.md)."""
    s = _unplace(lib("Spinner", name)[0])
    s["props"].update(Label="=" + label, Visible="=" + visible, Width="=Min(260, Parent.Width - 48)", Height="=72",
                      SpinnerColor="=varTheme.Color.Primary.Base", TrackColor="=varTheme.Color.Border", Color="=varTheme.Color.Muted")
    return child(s, 0, "Center")


def field(name, label, control, ctrl_h=FIELD, flex=1, extra=None):
    """A label over its control (13 px label, 8 px gap). flex is the share of the row the field takes. ctrl_h is not read
    any more: older projects still pass it by position."""
    kids = [T("lbl" + name, label, "Field"), control] + ([extra] if extra else [])
    c = V("con" + name, kids, 8, pad=(2, 2, 2, 2))
    # No own alignment: in a form column the field stretches to the column width like its siblings; in a row of
    # fields the row's LayoutAlignItems decides. "Start" left it at Studio's default width (2026-12-19).
    child(c, flex)
    return fit(c)


def error_text(name, s, visible):
    n = T(name, s, "Caption")
    n["props"]["Color"] = "=varTheme.Color.Danger.Base"
    n["props"]["Visible"] = "=" + visible
    return n


def tab_bar(name, tabs, current, select, open_text="pestaña abierta"):
    """Tabs with a visible selection: each tab is a ghost button with a 2 px primary bar under the selected one.
    ModernTabList (Transparent) showed no selection line in Studio, so the indicator is drawn. current is the
    formula of the selected tab; select(t) returns the OnSelect formula for tab t. open_text (text or a formula that
    starts with '=') follows the name of the open tab in its Tooltip, which the bar repeats for screen readers."""
    opened = _q_or_fx(open_text).removeprefix("=")
    kids = []
    for i, t in enumerate(tabs):
        on = f'{current} = "{t}"'
        w = round(len(t) * 14 * 0.52) + 32
        b = button(f"btn{name}{i}", t, select(t), "ghost", "Parent.Width", "Parent.Height - 2", 14)
        b["focus_role"] = "underline-tab"
        b["props"].update({"X": "=0", "Y": "=0", "FocusedBorderThickness": "=0",
                           "Color": f"=If({on}, varTheme.Color.Ink, varTheme.Color.Muted)",
                           "HoverColor": "=varTheme.Color.Ink", "PressedColor": "=varTheme.Color.Ink",
                           "Tooltip": f'=If({on}, Self.Text & ", " & {opened}, "")'})
        bar = pb.rect(f"rct{name}{i}", 8, "Parent.Height - 2", "Parent.Width - 16", 2, "#000000")
        bar["props"].update({"Fill": "=varTheme.Color.Primary.Base", "Visible": "=" + on,
                             "AccessibleLabel": f"={b['name']}.Tooltip"})
        kids.append(child(pb.manual(f"con{name}{i}", [b, bar], w=w, h=40), 0, "Stretch", w=w))
    c = H(f"con{name}", kids, 4, align="Stretch", h=40)
    c["props"]["LayoutOverflowX"] = "=LayoutOverflow.Scroll"
    return child(c, 0, "Stretch")


# ---------------------------------------------------------------- illustrations of a state without content

# case -> (Lucide icon of the badge, color of the badge, dashed front card, icon inside its rows)
ART = {"search": ("search", "Primary", True, None), "first": ("plus", "Primary", True, None),
       "done": ("check", "Primary", False, "check"), "error": ("cloud-off", "Danger", False, None),
       "locked": ("lock", "Primary", False, None)}
ART_W = 160


def _art_svg(case):
    """A stack of record cards with a round badge. Colors are {Name} holes for varTheme.Hex."""
    badge_icon, tone, dashed, mark = ART[case]

    def glyph(name, x, y, size, color, width):
        lines = re.sub(r'"', "'", re.sub(r"\s+", " ", _icons.body(name))).strip()
        return (f"<g transform='translate({x} {y}) scale({size / 24:.4g})' stroke='{{{color}}}' stroke-width='{width}' "
                f"stroke-linecap='round' stroke-linejoin='round'>{lines}</g>")

    out = ("<rect x='54' y='14' width='92' height='60' rx='10' fill='{Soft}' stroke='{Border}'/>"
           "<rect x='44' y='26' width='112' height='66' rx='11' fill='{Soft}' stroke='{Border}'/>"
           "<rect x='32' y='40' width='136' height='76' rx='12' fill='{Surface}' stroke='{Strong}'"
           + (" stroke-dasharray='5 5'" if dashed else "") + "/>")
    for y, first, second in ((54, 58, 36), (82, 44, 52)):
        out += (f"<circle cx='54' cy='{y + 8}' r='9' fill='{{Soft}}' stroke='{{Border}}'/>"
                f"<rect x='72' y='{y + 1}' width='{first}' height='6' rx='3' fill='{{Strong}}'/>"
                f"<rect x='72' y='{y + 11}' width='{second}' height='5' rx='2.5' fill='{{Border}}'/>")
        if mark:
            out += glyph(mark, 49, y + 3, 10, "PrimaryText", 3)
    out += (f"<circle cx='160' cy='108' r='21' fill='{{{tone}}}' stroke='{{Surface}}' stroke-width='4'/>"
            + glyph(badge_icon, 150, 98, 20, "Surface" if tone == "Danger" else "White", 2.4))
    return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 200 140' width='200' height='140' fill='none'>{out}</svg>"


def art(case):
    """Formula, without '=', of the drawing of an empty state, in the colors of the open mode. case is a key of ART:
    search (nothing matches), first (no records yet), done (nothing pending), error (it did not load), locked (no
    permission)."""
    if case not in ART:
        raise ValueError(f"art must be one of {sorted(ART)}, not {case!r}")
    svg = re.sub(r"\{(\w+)\}", lambda m: "#FFFFFF" if m[1] == "White" else f'" & varTheme.Hex.{m[1]} & "', _art_svg(case))
    return f'"data:image/svg+xml;utf8, " & EncodeUrl("{svg}")'


def illustration(name, case, w=ART_W):
    """The drawing of an empty state, decorative: the text beside it says the same. case is a key of ART, or a tuple
    (condition, case while it holds, case otherwise)."""
    formula = art(case) if isinstance(case, str) else f"If({case[0]}, {art(case[1])}, {art(case[2])})"
    return child(img(name, "=" + formula, w, round(w * 0.7)), 0, "Center")


# ---------------------------------------------------------------- layers

def modal_mode(variable, *modes):
    """Return the layer visibility and shared dismissal action for explicit text modes."""
    if not re.fullmatch(r"[A-Za-z_]\w*", variable) or not modes or any(not m.strip() for m in modes):
        raise ValueError("Provide a variable and at least one nonempty modal mode")
    visible = " || ".join(variable + ' = "' + m.replace('"', '""') + '"' for m in modes)
    return visible, f'Set({variable}, "")'


def layer(name, visible, kids, scrim=True, close=None):
    """Full-screen ManualLayout layer after the root: a scrim (or an invisible catcher) that closes it, then content."""
    if not close or close.strip().lower() in ("", "false", "true", "blank()"):
        raise ValueError(f"{name}: layer requires an explicit close action")
    tint = "=varTheme.Color.Scrim" if scrim else "=varTheme.Color.Transparent"
    catch = pb.button("btn" + name + "Scrim", "", 0, 0, "Parent.Width", "Parent.Height", 14,
                      "=varTheme.Color.Transparent", tint, close, r=0)
    catch["props"].update({"HoverFill": tint, "PressedFill": tint, "TabIndex": "=-1", "Tooltip": '="Cerrar ventana"'})
    pb.custom(catch, "scrim behind a modal or popover layer; tried: AlertDialog, Dialog and Popover ship their own outside button inside a fixed overlay, and these layers hold app content")
    l = pb.manual("con" + name, [catch, *kids], x=0, y=0, w="Parent.Width", h="Parent.Height")
    l["props"]["Visible"] = "=" + visible
    return l


DIALOG_W, DIALOG_H = 640, 640       # the largest dialog on a computer; what does not fit scrolls inside


def dialog_card(name, kids, w=480, h=None, gap=16):
    """Centered dialog card (vertical AutoLayout) inside a layer. As tall as its content up to DIALOG_H; a phone gives it
    the whole screen."""
    c = V("con" + name, kids, gap, pad=(24, 24, 24, 24), fill="#FFFFFF")
    card_props(c)
    c["props"].update({"X": "=(Parent.Width - Self.Width) / 2", "Y": "=Max((Parent.Height - Self.Height) / 2, 16)",
                       "Width": f"=Min({w}, Parent.Width - 32)",
                       "DropShadow": "=DropShadow.Bold", "LayoutOverflowY": "=LayoutOverflow.Scroll"})
    return fit(c, f"If({NARROW}, Parent.Height - 32, {DIALOG_H})", "Parent.Height - 32")


def dialog_head(name, title, subtitle, close):
    t = fit(V("con" + name + "Texts", [T("lbl" + name + "Title", title, "Heading"),
                                         P("lbl" + name + "Sub", subtitle, "Muted")] if subtitle else
              [T("lbl" + name + "Title", title, "Heading")], 4))
    child(t, 1)
    x = close_button(name + "Close", close)
    return child(H("con" + name + "Head", [t, x], 12, align="Start", h=f"Max({height_of(t)}, 32)"), 0)


def close_button(name, action, tip="Cerrar"):
    """Library ButtonIcon with the close icon."""
    return child(icon_only(name, "Close", tip, action, "ghost", 32, 16), 0, "Start")


def alert_dialog(name, visible, title_fx, body_fx, confirm_label, confirm, cancel):
    """Library AlertDialog: nothing is removed until the red button is pressed. Cancel and the scrim keep the data."""
    nodes = UI("AlertDialog", _inst("con" + name))
    layer_ = nodes[1]
    outside, panel = layer_["children"]
    ttl, body, ok, no = panel["children"]
    _rename([layer_], {layer_["name"]: "con" + name, outside["name"]: "btn" + name + "Scrim",
                       panel["name"]: "con" + name + "Card", ttl["name"]: "lbl" + name + "Title",
                       body["name"]: "lbl" + name + "Body", ok["name"]: "btn" + name + "Confirm",
                       no["name"]: "btn" + name + "Cancel"})
    layer_["props"]["Visible"] = "=" + visible
    outside["props"].update({"OnSelect": "=" + cancel, "Fill": "=varTheme.Color.Scrim",
                             "HoverFill": "=varTheme.Color.Scrim", "PressedFill": "=varTheme.Color.Scrim"})
    ttl["props"]["Text"] = "=" + title_fx
    body["props"]["Text"] = "=" + body_fx
    ok["props"].update({"Text": f'="{confirm_label}"', "OnSelect": "=" + confirm, **_danger_fills(),
                        "FocusedBorderColor": "=varTheme.Color.White"})
    no["props"]["OnSelect"] = "=" + cancel
    return layer_


TOAST_KINDS = ("success", "info", "warning", "error")
TOAST_SECONDS = 5
TOAST_ROW, TOAST_CARD = 96, 84
TOAST_WIDTH = 356         # of the card, as in Sonner; 416 px looked like a banner in a real app (2026-12-23)
# Literal colors that read on the light and the dark surface (3:1 or more), so an app needs no new palette names.
TOAST_ICONS = {
    "ToastSuccess": (lucide_icon("circle-check"), "#16A34A"), "ToastInfo": (lucide_icon("info"), "#2563EB"),
    "ToastWarning": (lucide_icon("triangle-alert"), "#D97706"), "ToastError": (lucide_icon("circle-x"), "#EF4444"),
}
ICONS.update(TOAST_ICONS)


# The empty collection with its columns, for the startup of an app whose screens show toast_layer.
TOAST_STATE = ('ClearCollect(colToasts, FirstN(Table({Id: 0, Kind: "", Title: "", Detail: "", Started: Now(), Ends: Now()}), '
               "0))")


pb.LIBRARY_FUNCTIONS["MostrarAviso"] = (
    "tipo: success, info, warning o error. Devuelve true.",
    "MostrarAviso(tipo: Text, titulo: Text, detalle: Text): Boolean = { "
    "Collect(colToasts, {Id: Coalesce(Max(colToasts, Id), 0) + 1, Kind: tipo, Title: titulo, Detail: detalle, "
    f"Started: Now(), Ends: DateAdd(Now(), {TOAST_SECONDS}, TimeUnit.Seconds)}}); true }}")


def toast(kind, title, detail='""'):
    """Action that shows a notice in toast_layer, in place of Notify. title and detail are formulas without '='.
    It calls MostrarAviso, which write_app adds to App.Formulas, and returns true, so it fits as any argument of
    IfError. An error stays until the person closes it."""
    if kind not in TOAST_KINDS:
        raise ValueError(f"kind must be one of {TOAST_KINDS}, not {kind!r}")
    return f'MostrarAviso("{kind}", {title}, {detail})'


def toast_layer(tip="Cerrar aviso", motion_on=None):
    """[timer, gallery] of the notices, for the end of every screen that runs toast(): bottom right, the newest below,
    three at most, over the dialogs. motion_on, a true or false formula, draws the tick of a success (motion.check). The library Toast draws three fixed cards (50 controls); one gallery needs 10."""
    by_kind = lambda **values: ("Switch(ThisItem.Kind, " + ", ".join(f'"{k}", {v}' for k, v in values.items()) + ")")
    timer = pb.node("tmrToast", "Timer@2.1.1", {
        "X": "=0", "Y": "=0", "Width": "=1", "Height": "=1", "Visible": "=false", "Duration": "=100", "Repeat": "=true",
        "AutoStart": "=false", "AutoPause": "=true", "TabIndex": "=-1",
        "Start": '=CountIf(colToasts, Kind <> "error") > 0',
        "OnTimerEnd": '=Set(varToastNow, Now()); RemoveIf(colToasts, Kind <> "error" && Ends <= varToastNow)'})
    pb.custom(timer, "clock of the notices, from the library Toast")
    g = "galToasts"
    tw = f"({g}.Width - 108)"      # from the icon to the close button
    card = pb.manual("conToast", [], x=8, y=4, w=f"{g}.Width - 16", h=TOAST_CARD, r=12)
    card_props(card)
    card["props"].update(DropShadow="=DropShadow.Regular", BorderColor="=" + by_kind(
        success="varTheme.Color.Success.Edge", warning="varTheme.Color.Warning.Edge", error="varTheme.Color.Danger.Base",
        info="varTheme.Color.Info.Edge"))
    done = motion.check("#16A34A", 'Text(ThisItem.Started, "[$-en-US]hhmmss")', motion_on) if motion_on else "varIcons.ToastSuccess"
    glyph = pb.image("imgToast", "=" + by_kind(success=done, warning="varIcons.ToastWarning",
                                               error="varIcons.ToastError", info="varIcons.ToastInfo"),
                     22, 34, 20, 20, "")
    alone = 'IsBlank(ThisItem.Detail) || ThisItem.Detail = ""'
    # A notice without detail centers its title, in two lines if it needs them.
    title = TX("lblToastTitle", "=ThisItem.Title", "Label", 52, f'If({alone}, 22, ThisItem.Kind = "error", 14, 21)', tw)
    title["props"].update(Height=f"=If({alone}, 44, 22)", Wrap=f"={alone}", VerticalAlign="=VerticalAlign.Middle")
    detail = TX("lblToastDetail", "=ThisItem.Detail", "Caption", 52, 45, tw)
    detail["props"]["Visible"] = f"=!({alone})"
    # The message of a failed write is long: it takes two lines.
    failed = 'ThisItem.Kind = "error"'
    detail["props"].update(Text=pb.ellipsis("ThisItem.Detail", f"{tw} / 6.6 * If({failed}, 1.8, 1)"), Wrap=f"={failed}",
                           Y=f"=If({failed}, 36, 45)", Height=f"=If({failed}, 38, 20)")
    left = "DateDiff(ThisItem.Started, Coalesce(varToastNow, ThisItem.Started), TimeUnit.Milliseconds)"
    bar = pb.rect("rctToast", 20, 79, f"({g}.Width - 40) * Max(0, Min(1, {left} / {TOAST_SECONDS * 1000}))", 3, "#16A34A")
    bar["props"].update(Visible='=ThisItem.Kind <> "error"', Fill="=" + by_kind(
        success="varTheme.Color.Success.Text", warning="varTheme.Color.Warning.Text", info="varTheme.Color.Info.Text"))
    close = overlay("btnToastClose", "Remove(colToasts, ThisItem)", 32, 32, f"{g}.Width - 52", 28,
                    hover="varTheme.Color.Hover", pressed="varTheme.Color.Pressed", r="varTheme.Radius.M", tip=tip)
    cross = pb.image("imgToastClose", "=varIcons.Close", f"{g}.Width - 44", 36, 16, 16, "")
    shown = f"Min(3, CountRows(colToasts)) * {TOAST_ROW}"
    gal = pb.gallery(g, "=LastN(colToasts, 3)", TOAST_ROW, "Parent.Width - Self.Width - 8", "Parent.Height - Self.Height - 8",
                     f"Min({TOAST_WIDTH + 16}, Parent.Width - 16)", shown, [card, glyph, title, detail, bar, close, cross], label="Avisos")
    gal["props"]["Visible"] = "=!IsEmpty(colToasts)"
    return [timer, expanded_gallery(gal, child_actions=True)]


def header_row(name, cells, h=38, pad_left=16):
    """Header of a table: cells are (label name, text, width formula or None for an equal share of the rest). The cells are
    laid out by the row: Studio turned the X of a header placed at a share of its parent into a number (2026-12-22)."""
    kids = []
    for key, text, width in cells:
        # A shared cell takes its width from the row; the nominal one is what its text needs.
        cell = TX(key, text, "Caption", 0, 0, width or int(text_width(text)) + 24)
        kids.append(child(cell, 0 if width else 1, "Center", w=width))
    return child(H(name, kids, 0, h=h, pad=(0, 0, 0, pad_left)), 0, "Stretch")


def bounded_search(node, *, limit=360, inset=4, align="Start"):
    """Size the outer search container. Keep the text input stretched inside it."""
    return child(node, 0, align, w=f"Min({limit}, Max(0, Parent.Width - {inset}))")


def _longest_text(label):
    """The label itself, or the longest quoted text of a formula that starts with '=' (None when it has none)."""
    if not label.startswith("="):
        return label
    texts = [t.replace('""', '"') for t in re.findall(r'"((?:[^"]|"")*)"', label)]
    return max(texts, key=len, default=None)


def form_actions(cancel_text, cancel, save_text, save):
    """Trailing, content-sized actions. Stack on narrow screens, retaining tab order. save_text is literal text or a
    formula that starts with '='; the button then fits the longest quoted text in it (208 px when it quotes none)."""
    longest = _longest_text(save_text)
    save_w = 208 if longest is None else min(208, _roomy(longest, int(text_width(longest)) + 56, 16 + label_width.ICON_GAP))
    secondary = button("btnCancel", cancel_text, cancel, "outline", min(200,int(text_width(cancel_text))+38))
    secondary["props"].update(BorderColor="=varTheme.Color.BorderStrong", HoverFill="=varTheme.Color.Hover", PressedFill="=varTheme.Color.Pressed")
    primary = icon_button("Save", "CheckWhite", save_text, save, w=save_w)
    vertical = "App.Width<460"
    return child(pb.auto("conSaveRow", [child(secondary),child(primary, 0, "End")],
        f"=If({vertical},LayoutDirection.Vertical,LayoutDirection.Horizontal)",8,
        h=f"If({vertical},104,60)",pad=(12,16,12,16),align="End",justify="End",fill="=varTheme.Color.Soft"),0,"Stretch")


def _theme_rgb(path):
    """(light, dark) channels of a color of the registered theme, or of the default palettes before one exists.
    An SVG and a translucent tint need the channels as literals, which also lets validate.py measure their contrast."""
    themes = (pb.THEME, pb.THEME_DARK) if "Primary" in pb.THEME.get("Color", {}) else (
        theme_mode(LIGHT_PALETTE), theme_mode(DARK_PALETTE))
    out = []
    for value in (theme["Color"] for theme in themes):
        for part in path.split("."):
            value = value[part]
        out.append(tuple(int(n) for n in re.findall(r"\d+", value)[:3]))
    return tuple(out)


def _darken(rgb, share):
    return tuple(round(c * (1 - share)) for c in rgb)


def _rgba_fx(rgb, alpha="1", sep=", "):
    return "RGBA(" + sep.join(str(v) for v in (*rgb, alpha)) + ")"


def _hex(rgb):
    return "#" + bytes(rgb).hex().upper()


def _tint(alpha):
    """A translucent brand color, per mode only when the two modes differ."""
    light, dark = (_rgba_fx(rgb, alpha, ",") for rgb in _theme_rgb("Primary.Base"))
    return f"={light}" if light == dark else f"=If({pb.MODE},{dark},{light})"


# Icon tone (the keys of LIGHT_HEX) -> theme color in the light and in the dark mode
_TONES = {"Canvas": ("Background",) * 2, "Surface": ("Surface",) * 2, "Ink": ("Ink",) * 2, "Muted": ("Muted",) * 2,
          "Accent": ("Primary.Base",) * 2, "Primary": ("Primary.Base", "Primary.Text"),
          "PrimaryText": ("Primary.Text",) * 2, "Danger": ("Danger.Base",) * 2, "White": ("White",) * 2}


def themed_glyph(node, svg, tone, light_override=None):
    """Embed both SVG branches, in the registered theme's colors, so replacing screens cannot retain a stale icon
    record."""
    image = next(k for k in node["children"] if k["control"].startswith("Image"))
    light_path, dark_path = _TONES[tone]
    dark = pb.svg_colored(svg, _hex(_theme_rgb(dark_path)[1]))
    light = pb.svg_colored(svg, light_override or _hex(_theme_rgb(light_path)[0]))
    image["props"]["Image"] = f"=If({pb.MODE},{dark},{light})"
    return node


def return_button(name, label, action, width=194):
    node = icon_button(name, "Back", label, action, "outline", width)
    return themed_glyph(node, lucide(LUCIDE["Back"]), "Ink")


def nav_item(name, symbol, label, action, active, width, compact=False, svg=None):
    """Flat top navigation with a persistent selected tint and a separate focus ring. Colors come from the registered
    theme. svg is the drawing (lucide_icon) of an icon that is not in ICONS. In light mode the selected label is the primary text 18% darker: it stays above 4.5:1 on the pressed tint."""
    strong = _darken(_theme_rgb("Primary.Text")[0], .18)
    node = (icon_only(name, symbol, label, action, "ghost", NAV) if compact
            else icon_button(name, symbol, label, action, "ghost", width, NAV))
    themed_glyph(node, svg or ICONS[symbol][0], "PrimaryText" if active else "Ink", _hex(strong) if active else None)
    node["props"].update(Fill="=varTheme.Color.Transparent", BorderThickness="=0")
    target = next(k["props"] for k in node["children"] if k["control"].startswith("Classic/Button"))
    target.update(Fill="=varTheme.Color.Transparent", BorderThickness="=0",
                  FocusedBorderColor="=varTheme.Color.Ink", FocusedBorderThickness="=1",
                  HoverFill=_tint("0.10"), PressedFill=_tint("0.16"))
    if not compact:
        ink = f"=If({pb.MODE},varTheme.Color.Primary.Text,{_rgba_fx(strong, sep=',')})" if active else "=varTheme.Color.Ink"
        target.update(Color=ink, HoverColor=ink, PressedColor=ink)
    if active:
        node["props"].update(pb.radius("varTheme.Radius.M"), Fill=_tint("0.18"))
        target.update(HoverFill=_tint("0.05"), PressedFill=_tint("0.10"))
        if not compact:
            target["FontWeight"] = "=FontWeight.Bold"
    return child(node, 0, "Center")


MONTHS = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
          "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre")


def month_name(value):
    pairs = ",".join(f'"{i}","{name}"' for i, name in enumerate(MONTHS, 1))
    return f'Switch({value},{pairs},"Todos")'


def month_code(value):
    pairs = ",".join(f'"{name}","{i}"' for i, name in enumerate(MONTHS, 1))
    return f'Switch({value},{pairs},"")'


def filter_panel(key, title, controls, apply, clear, visible, close, *, large_panel="modal",
                   ancestors=("conPage", "conTools", "conSearchRow", "conActions")):
    """Count individual inputs before composing rows. Pass the app's established large panel."""
    controls = list(controls)
    count = filter_policy.field_count(controls, lambda n: (n["control"], n["props"], n["children"]))
    style = filter_policy.presentation(count, large_panel)

    def row(name, kids, h=40):
        return child(H("con" + name, kids, 8, h=h, pad=(2, 2, 2, 2)), 0, "Stretch")

    if style == "popover" and key == "Period" and len(controls) == 3:
        year, month, week = controls
        controls = [row("YearMonth", [child(year, 2), child(month, 3)], h=78), week]
    footer = row(key + "Footer", [
        child(button("btnReset" + key, "Limpiar", clear, "ghost", 88)),
        spacer("con" + key + "Space"),
        child(button("btnApply" + key, "Aplicar", apply, w=108)),
    ])
    content = [dialog_head(key + "Dialog", title, None, close), *controls, rule("rct" + key + "Line"), footer]
    if style == "modal":
        card = dialog_card(key + "Card", content, w=480, gap=12)
        return layer(key + "Modal", visible, [card], True, close)
    if style == "drawer":
        content.append(pb.scroll_end("rct" + key + "DrawerEnd", 8))
        card = card_props(V("con" + key + "Card", content, 12, pad=(20, 20, 0, 20)), border=None)
        card["props"].update(X="=Parent.Width-Self.Width", Y="=0", Width="=Min(420,Parent.Width)",
                             Height="=Parent.Height", LayoutOverflowY="=LayoutOverflow.Scroll",
                             DropShadow="=DropShadow.Regular", **pb.radius(0))
        return layer(key + "Drawer", visible, [card], True, close)
    card = card_props(V("con" + key + "Card", content, 10, pad=(14, 16, 14, 16)))
    fit(card, str(DIALOG_H), "Parent.Height - 24")
    # The screen-level layer must include each ancestor's offset from the toolbar.
    trigger = "con" + key
    path = [*ancestors, trigger]
    right, bottom = ("+".join(n + "." + axis for n in path) for axis in ("X", "Y"))
    card["props"].update(Width="=Min(348,Parent.Width-24)",
          X=f"=Max(12,Min(Parent.Width-Self.Width-12,{right}+{trigger}.Width-Self.Width))",
          Y=f"=Max(12,Min(Parent.Height-Self.Height-12,{bottom}+{trigger}.Height+8))",
          DropShadow="=DropShadow.Regular", LayoutOverflowY="=LayoutOverflow.Scroll")
    return layer(key + "Popup", visible, [card], False, close)


def filter_popover(*args, **kwargs):
    """Compatibility entry point for earlier app sources. Apply the same field threshold."""
    return filter_panel(*args, **kwargs)


def search_toolbar(search, actions):
    """Let the row consume the available space. Bound only the field and actions."""
    child(search, 0, "End", w="Min(360,Parent.Width)")
    child(actions, 0, "End", w="Min(274,Parent.Width)")
    actions["props"].update(PaddingRight="=0", LayoutJustifyContent="=LayoutJustifyContent.End")
    return pb.auto("conSearchRow", [search, actions],
                   "=If(App.Width<720,LayoutDirection.Vertical,LayoutDirection.Horizontal)",
                   gap=5, h="If(App.Width<720,85,40)", align="End", justify="End")


def profile_trigger(compact="App.Width < 720", *, role_fx="varRole", color_fx=None):
    """Shared account target for top navigation and sidebars. role_fx is the formula of the role text (map the stored
    key to a display label here); color_fx is the person's stored color, PROFILE_COLOR by default."""
    identity = V(
        "conAccount",
        [T("lblAccount", "=varMe.FullName", "Label"), T("lblAccountRole", "=" + role_fx.lstrip("= "), "Caption")],
        0,
        h=44,
    )
    identity["children"][0]["props"].update(
        Text=pb.ellipsis("varMe.FullName", "Self.Width/8"), AccessibleLabel="=varMe.FullName"
    )
    person = H(
        "conAccountRow",
        [
            child(avatar("Account", "varMe.FullName", color_fx=color_fx or PROFILE_COLOR)),
            child(identity, 1),
            child(icon("imgChevron", "UpDown")),
        ],
        8,
        x=0,
        y=0,
        w="Parent.Width",
        h=48,
        pad=(2, 4, 2, 4),
    )
    trigger = overlay("btnProfileOpen", "Set(varUserMenu,true)", r="varTheme.Radius.M", hover="varTheme.Color.Hover", pressed="varTheme.Color.Pressed", tip="Abrir menú de perfil")
    inset_target(trigger)
    identity["props"]["Visible"] = f"=!({compact})"
    hit = pb.manual("conAccountHit", [person, trigger], w=f"If({compact},76,206)", h=48, r="varTheme.Radius.M")
    hit["props"]["Fill"] = "=If(varUserMenu,varTheme.Color.Hover,varTheme.Color.Transparent)"
    return child(hit)


def profile_menu(exit_action="Navigate(scrWelcome)", *, sidebar=False, gutter="16", color_fx=None):
    """Pair with profile_trigger in any app shell. Keep the caller’s unsaved-change guard. color_fx as in the trigger."""
    close = "Set(varUserMenu,false)"
    name = V(
        "conMeInfo", [T("lblMeName", "=varMe.FullName", "Label"), T("lblMeMail", "=varMe.Email", "Caption")], 2, h=44
    )
    for txt, expr in zip(name["children"], ["varMe.FullName", "varMe.Email"]):
        txt["props"].update(Text=pb.ellipsis(expr, "Self.Width/7"), AccessibleLabel="=" + expr)
    head = child(H("conMeHead", [child(avatar("MeAv", "varMe.FullName", color_fx=color_fx or PROFILE_COLOR), 0), child(name, 1)], gap=8, h=50), 0, "Stretch")
    out = icon_button("Exit", "Exit", "Salir de la app", close + "; " + exit_action, "dangerGhost", 216)
    exit_btn = next(n for n in out["children"] if n["name"]=="btnExit")
    exit_btn["props"].update(HoverColor="=If(varDarkMode, varTheme.Color.Danger.Base, RGBA(153,27,27,1))",
                             PressedColor="=If(varDarkMode, varTheme.Color.Danger.Base, RGBA(153,27,27,1))")
    choices = theme_choice()
    for option in choices["children"]:
        option["children"][0]["props"]["OnSelect"] += "; " + close
    card = V(
        "conProfileCard",
        [
            head,
            rule("rctSepTheme"),
            T("lblTheme", "Tema", "Caption"),
            choices,
            rule("rctSepExit"),
            child(out, 0, "Stretch"),
        ],
        8,
        pad=(12,12,12,12),
    )
    fit(card_props(card))
    for k in ["AlignInContainer", "FillPortions", "LayoutMinHeight", "LayoutMinWidth"]:
        card["props"].pop(k, None)
    card["props"].update(
        X="=12" if sidebar else f"=Parent.Width-Self.Width-{gutter}",
        Y="=Max(4,Parent.Height-68-Self.Height)" if sidebar else "=62",
        Width="=Min(288,Parent.Width-32)",
        DropShadow="=DropShadow.Regular",
    )
    return layer("Profile", "varUserMenu", [card], False, close)


def release_history(count):
    """Novedades: the library WhatsNew (button top right, list of versions) bound to appVersions."""

    rows = "latestVersions"
    launch, pop = lib("WhatsNew", "conNews", versions=rows)
    ver = 'If(IsEmpty(appVersions), "", " v" & First(' + rows + ").Version)"
    label = '="Novedades" & ' + ver
    btn = next(n for n in launch["children"] if n["name"] == "btnNewsLaunch")
    btn["props"]["Text"] = label
    mark = next(n for n in launch["children"] if n["control"].startswith("Image@"))
    svg = mark["props"]["Image"][1:]
    mark["props"]["Image"] = f'=If(varDarkMode,{svg.replace("#171717","#FAFAFA")},{svg})'
    launch["props"].update(
        {
            "Visible": "=varLoaded",
            "X": "=Parent.Width - Self.Width - 20",
            "Y": "=20",
            "Width": "=" + text_width(label, 14) + " + 64",
        }
    )
    # Keep the library trigger, panel and dismissal. Auto-layout owns all vertical spacing:
    # Studio compressed absolute Y positions inside the variable-height template on paste.
    panel = next(n for n in pop["children"] if n["name"] == "conNewsPanel")
    pop["children"] = [n for n in pop["children"] if not n["name"].endswith("NewsMeasure")]
    panel["props"].update(
        X="=Max(16, conNews.X + conNews.Width - Self.Width)",
        LayoutGap="=12",
        PaddingLeft="=16",
        PaddingRight="=16",
        PaddingBottom="=2",
        DropShadow="=DropShadow.Regular",
    )
    heading = panel["children"][0]
    heading["props"]["Text"] = '="Historial de cambios"'
    items = [
        child(
            H("conNewsHeader", [child(heading, 1), close_button("NewsDismiss", "Set(varNewsOpen, false)")], 8, h=36),
            0,
            "Stretch",
        )
    ]
    for i in range(1, count + 1):
        rec = f"Index(latestVersions,{i})"
        kind = rec + ".Tipo"

        def tone(part):
            return f'=Switch({kind},"Nuevo",varTheme.Color.Primary.{"Soft" if part=="Fill" else part},"Corregido",varTheme.Color.Warning.{part},varTheme.Color.Info.{part})'

        tag = badge(f"ReleaseKind{i}", kind, tone("Text"), tone("Fill"), tone("Edge"), w=86, h=24)
        number = T(f"lblReleaseNumber{i}", '="Versión " & ' + rec + ".Version", "Label")
        date = T(f"lblReleaseDate{i}", "=Text(" + rec + '.Fecha,"[$-es-ES]d mmm yyyy","es-ES")', "Caption")
        body = P(f"lblReleaseBody{i}", '="• " & Substitute(' + rec + '.Cambios,Char(10),Char(10) & "• ")', "Body")
        body["props"].update(Size="=13", Wrap="=true")
        row = child(H(f"conReleaseTitle{i}", [child(number, 1), child(tag,0,"Center")], 8, h=28,pad=(2,2,2,2)), 0, "Stretch")
        if i > 1:
            items.append(rule(f"rctReleaseDivider{i}"))
        items.append(child(fit(V(f"conRelease{i}", [row, date, body], 6)), 0, "Stretch"))
    panel["children"] = [*items, pb.scroll_end("rctNewsEnd", 0)]
    fit(panel, "Parent.Height - conNews.Y - conNews.Height - 10")
    return launch, pop


# ---------------------------------------------------------------- panels
# Pieces that open over a page. Texts, variables, collections and actions are arguments: nothing here belongs to an app.

# Icons the panels read by default. They are not in ICONS, so existing apps keep their output: ICONS.update(PANEL_ICONS).
PANEL_ICONS = {key: (lucide_icon(name), tone) for key, name, tone in (
    ("MoreW", "chevron-down", "White"), ("PrevInk", "chevron-up", "Ink"), ("NextInk", "chevron-down", "Ink"),
    ("CalendarInk", "calendar-days", "Ink"), ("BackInk", "arrow-left", "Ink"), ("ForthInk", "arrow-right", "Ink"))}


def _text(s):
    return '"' + s.replace('"', '""') + '"'


def _set(n, **kw):
    n["props"].update({k: f"={v}" for k, v in kw.items()})
    return n


def _regular(n):
    return _set(n, FontWeight="FontWeight.Normal")


def _press(con):
    """The button inside a ButtonIcon or ButtonWithIcon container."""
    return next(k for k in con["children"] if k["control"].startswith("Classic/Button"))


def split_button(name, label, action, tip, more, w, *, h=CONTROL, size=14, key="MoreW"):
    """Main action joined to a chevron that opens its variants (action_menu). Only the outer corners are rounded; a phone
    keeps the main action alone. tip is the tooltip of the chevron, more its action, w the width of the main button.
    Returns con<name>Split, already an auto-layout child."""
    main = button("btn" + name, label, action, "primary", w, h, size)
    side = icon_only(name + "More", key, tip, more, "primary", 38, 18)
    chevron = _press(side)
    for n, corners in ((main, ("TopRight", "BottomRight")), (chevron, ("TopLeft", "BottomLeft"))):
        _set(n, **{"Radius" + c: f"If({NARROW}, varTheme.Radius.M, 0)" for c in corners})
    line = _set(rule(f"rct{name}Split", True), Fill="varTheme.Color.Primary.Edge", Visible=f"!({NARROW})")
    _set(child(side, 0, "Center"), Width=38, Height=h, Visible=f"!({NARROW})")
    _set(chevron, Width="Parent.Width", Height="Parent.Height")
    return child(H(f"con{name}Split", [child(main, 0, "Center"), line, side], 0, h=h), 0, "Center", w=f"If({NARROW}, {w}, {w + 39})")


def anchored(card, path, w):
    """Place a floating card under the last container of path, aligned to its right edge and kept inside the screen.
    path names every container from the screen down to the trigger, because the card lives in a screen-level layer."""
    return _set(card, **record_logic.under(path, w), DropShadow="DropShadow.Regular")


def action_menu(name, visible, close, title, rows, action, path, w=232):
    """Popover with the variants of a split button. rows: [(value, icon key)]. action reads ThisItem.Value and also closes
    or replaces the menu. path as in anchored. Returns the con<name>Menu layer."""
    g = "gal" + name
    b = _regular(button("btn" + name, "=ThisItem.Value", action, "ghost", f"{g}.Width - 4", 36, 14, align="Left", pad_left=38))
    _set(b, X=2, Y=2, HoverFill="varTheme.Color.Hover", PressedFill="varTheme.Color.Pressed", Fill="varTheme.Color.Transparent",
         Tooltip=f"{_text(title + ': ')} & ThisItem.Value")
    items = "=Table(" + ", ".join(f"{{Value: {_text(v)}, Icon: varIcons.{k}}}" for v, k in rows) + ")"
    gal = pb.gallery(g, items, 40, None, None, None, 40 * len(rows), [pb.image("img" + name, "=ThisItem.Icon", 14, 12, 16, 16, ""), b], label=title)
    head = _set(T(f"lbl{name}Title", title, "Caption"), PaddingLeft=12)
    card = card_props(fit(V(f"con{name}Card", [child(head, 0, "Stretch"), child(expanded_gallery(gal, child_actions=True), 0, "Stretch")],
                            4, pad=(10, 6, 6, 6))))
    return layer(name + "Menu", visible, [anchored(card, path, w)], False, close)


def record_stepper(name, rows, current, previous_tip, next_tip, of, *, id_column="ID", descending=True, as_shown=False,
                   keys=("PrevInk", "NextInk")):
    """Previous (chevron up), next (chevron down) and the position ("1 of 16") of the open record; each arrow is disabled at
    its end. rows is the list in the order the person sees, sorted by id_column (descending: the highest first); current is
    the variable with the open ID and of the word between both numbers. as_shown=True follows the order rows already has,
    for a table that sorts by any header: give it the sorted expression of the gallery (id_column stays the key and
    descending is not used). Returns three children for a horizontal row."""
    back, forth, spot = record_logic.neighbors(rows, current, id_column, descending=descending, as_shown=as_shown)

    def step(part, key, tip, target):
        b = icon_only(name + part, key, tip, record_logic.open_record(target, current, id_column), "outline", 32, 16)
        _set(_press(b), DisplayMode=f"If(IsBlank({target}.{id_column}), DisplayMode.Disabled, DisplayMode.Edit)")
        return child(b, 0)
    where = f'=Text({spot}) & {_text(f" {of} ")} & Text(CountRows({rows}))'
    return [step("Prev", keys[0], previous_tip, back), step("Next", keys[1], next_tip, forth),
            child(T(f"lbl{name}Where", where, "Muted"), 1)]


def drawer(name, visible, close, key, title, bodies, footer=None, footer_visible=None, w=500, head=None, *, close_tip=None):
    """Floating side panel near the right edge: fixed head, a body that scrolls and an optional fixed footer; it covers a
    phone. bodies: {visible formula or None: controls}, so the panels of one screen share the frame. The default head has
    the icon key, the title and a close button, whose tooltip is close_tip; head replaces it. Returns the con<name>Drawer layer."""
    if head is None:
        if not close_tip:
            raise ValueError(f"{name}: the close button of the drawer needs its text (close_tip)")
        tile = H(f"con{name}Tile", [child(icon(f"img{name}Tile", key, 18), 0)], 0, h=36, pad=(9, 9, 9, 9), r="varTheme.Radius.M")
        child(_set(tile, Fill="varTheme.Color.Primary.Soft"), 0, "Center", w=36)
        head = child(H(f"con{name}Head", [tile, child(T(f"lbl{name}Title", title, "Heading"), 1),
                                          child(icon_only(name + "Close", "Close", close_tip, close, "ghost", 36, 18), 0)], 12, h=64, pad=(8, 14, 8, 20)), 0, "Stretch")
    kids = [head, rule(f"rct{name}Line")]
    for i, (when, body) in enumerate(bodies.items()):
        inside = V(f"con{name}Body{i or ''}", [*body, pb.scroll_end(f"rct{name}End{i or ''}", 20)], 16, pad=(18, 20, 2, 20))
        child(_set(inside, LayoutOverflowY="LayoutOverflow.Scroll"), 1, "Stretch")
        kids.append(_set(inside, Visible=when) if when else inside)
    if footer:
        kids.append(_set(footer, Visible=footer_visible) if footer_visible else footer)
    card = card_props(V(f"con{name}Card", kids, 0, pad=(1, 1, 1, 1)))
    m = f"If({NARROW}, 0, 12)"
    _set(card, X=f"Parent.Width - Self.Width - {m}", Y=m, Width=f"Min({w}, Parent.Width)", Height=f"Parent.Height - 2 * {m}", DropShadow="DropShadow.Bold")
    return layer(name + "Drawer", visible, [card], True, close)


DATE_TEXTS = ("label", "month", "year", "previous", "next", "weeks", "week", "records", "chosen", "hint", "clear")


def date_filter(name, value, month, days, visible, open_, close, path, *, rows, column, months, weekdays, language, texts,
                w=138, years_back=2, years_ahead=0, count="Total", dot="varTheme.Color.Primary.Base"):
    """Outline button that shows the chosen day, and its month popover: arrows, month and year, six weeks from Monday, a dot
    on the days with records, today outlined, the chosen day filled and a clear button. Returns (button, popover layer).

    value and month are the variables of the chosen day and of the open month, days the collection of its 42 cells (count is
    its column with the records). visible, open_ and close drive the popover (modal_mode); path as in anchored, ending in
    con<name>. rows and column are the records and their date. months are 12 names, weekdays 7 initials from Monday, language a
    tag such as "en-US" and texts a dict with every key of DATE_TEXTS. The years go from years_back ago to the current one;
    years_ahead adds future years, and their months, for due dates.
    The list filters itself with: IsBlank(value) || (column >= value && column < DateAdd(value, 1, TimeUnit.Days))."""
    if set(texts) != set(DATE_TEXTS):
        raise ValueError(f"{name}: texts needs exactly these keys: {', '.join(DATE_TEXTS)}")
    if len(months) != 12 or len(weekdays) != 7:
        raise ValueError(f"{name}: provide 12 months and 7 weekday initials")
    if any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in (years_back, years_ahead)):
        raise ValueError(f"{name}: years_back and years_ahead are whole numbers from 0")

    def show(first):
        return record_logic.month_cells(first, month, days, rows, column, count)

    def text(expr, fmt):
        return f'Text({expr}, "[$-en-US]{fmt}", "{language}")'

    trigger = icon_button(name, "CalendarInk", f"=If(IsBlank({value}), {_text(texts['label'])}, {text(value, 'd mmm yyyy')})",
                          show(f"With({{shown: Coalesce({value}, Today())}}, Date(Year(shown), Month(shown), 1))") + "; " + open_, "outline", w, 36)
    _set(_regular(_press(trigger)), BorderColor=f"If(IsBlank({value}), varTheme.Color.Border, varTheme.Color.Primary.Base)")

    chosen = "Self.Selected.Value"
    numbers = ", ".join(f"{_text(m)}, {i}" for i, m in enumerate(months, 1))
    number = f"Switch({chosen}, {numbers})"
    pick_month = child(dropdown(f"drp{name}Month", "Table(" + ", ".join(f"{{Value: {_text(m)}}}" for m in months) + ")",
                                "Index([" + ", ".join(_text(m) for m in months) + f"], Month({month})).Value", texts["month"], 34,
                                f"If(!IsBlank({chosen}) && {number} <> Month({month}), {show(f'Date(Year({month}), {number}, 1)')})"), 1)
    years = "Table(" + ", ".join(f"{{Value: Text(Year(Today()) - {n})}}" for n in range(years_back, -1, -1)) + "".join(
        f", {{Value: Text(Year(Today()) + {n})}}" for n in range(1, years_ahead + 1)) + ")"
    pick_year = child(dropdown(f"drp{name}Year", years, f"Text(Year({month}))", texts["year"], 34,
                               f"If(!IsBlank({chosen}) && Value({chosen}) <> Year({month}), {show(f'Date(Value({chosen}), Month({month}), 1)')})"), 0, w=88)
    for d in (pick_month, pick_year):
        _set(d, BorderThickness=0, Fill="varTheme.Color.Transparent")

    def move(part, key, tip, by, stop):
        b = icon_only(name + part, key, tip, show(f"DateAdd({month}, {by}, TimeUnit.Months)"), "ghost", 34, 18)
        _set(_press(b), DisplayMode=f"If({stop}, DisplayMode.Disabled, DisplayMode.Edit)")
        return child(b, 0, "Center")

    def line(part, kids, gap, h):
        return child(H(f"con{name}{part}", kids, gap, h=h, pad=(2, 2, 2, 2)), 0, "Stretch")
    last = f"Date(Year(Today()) + {years_ahead}, 12, 1)" if years_ahead else "Date(Year(Today()), Month(Today()), 1)"
    head = line("MonthHead", [move("MonthBack", "BackInk", texts["previous"], -1, f"{month} <= Date(Year(Today()) - {years_back}, 1, 1)"), pick_month, pick_year,
                              move("MonthForth", "ForthInk", texts["next"], 1, f"{month} >= {last}")], 4, 38)

    # Wrapped tiles do not shrink under about 50 px in Studio: a gallery of weeks with seven days inside keeps every day.
    g = f"gal{name}Weeks"
    letters = [_set(TX(f"lbl{name}Weekday{i}", c, "Caption", 0, 3, 10, align="Center"), X=f"Parent.Width / 7 * {i}", Width="Parent.Width / 7")
               for i, c in enumerate(weekdays)]
    initials_row = child(pb.manual(f"con{name}Weekdays", letters, h=24), 0, "Stretch")
    d, on, size = "ThisItem.Day", f"{value} = ThisItem.Day", f"{g}.Width / 7"
    cell = _regular(button(f"btn{name}Day", f"=Text(Day({d}))", f"Set({value}, If({on}, Blank(), {d})); {close}", "ghost", 36, 34, 14))
    ink = f"If({on}, varTheme.Color.White, Month({d}) <> Month({month}), varTheme.Color.Muted, varTheme.Color.Ink)"
    _set(cell, X=f"({size} - 36) / 2", Y=2, Color=ink, HoverColor=ink, PressedColor=ink,
         Fill=f"If({on}, varTheme.Color.Primary.Base, varTheme.Color.Transparent)",
         HoverFill=f"If({on}, varTheme.Color.Primary.Hover, varTheme.Color.Hover)",
         BorderThickness=f"If({d} = Today(), 1, 0)", BorderColor="varTheme.Color.Primary.Base",
         Tooltip=f'{text(d, "d mmmm yyyy")} & ", " & ThisItem.{count} & {_text(" " + texts["records"])} & If({on}, {_text(", " + texts["chosen"])}, "")')
    mark = _set(pb.manual(f"con{name}DayDot", [], x=0, y=29, w=4, h=4, r=2), X=f"({size} - 4) / 2", Fill=dot, Visible=f"ThisItem.{count} > 0")
    week = pb.gallery(f"gal{name}Days", f"=Filter({days}, Week = ThisItem.Value)", size, 0, 0, f"{g}.Width", 38, [mark, cell], "Horizontal", label=texts["week"])
    weeks = pb.gallery(g, "=Sequence(6, 0)", 38, None, None, None, 228, [expanded_gallery(week, child_actions=True)], label=texts["weeks"])
    clear = button(f"btn{name}ClearDay", texts["clear"], f"Set({value}, Blank()); {close}", "ghost", w=max(120, int(text_width(texts["clear"])) + 32), h=36)
    _set(clear, DisplayMode=f"If(IsBlank({value}), DisplayMode.Disabled, DisplayMode.Edit)")
    foot = line("CalendarFoot", [child(T(f"lbl{name}CalendarHint", texts["hint"], "Caption"), 1), child(clear, 0)], 8, 40)
    card = card_props(fit(V(f"con{name}CalendarCard", [head, initials_row, child(expanded_gallery(weeks, child_actions=True), 0, "Stretch"),
                                                       rule(f"rct{name}Calendar"), foot], 6, pad=(10, 12, 8, 12))))
    return trigger, layer(name + "Calendar", visible, [anchored(card, path, 336)], False, close)
