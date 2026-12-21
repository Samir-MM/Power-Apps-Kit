"""App kit: the building blocks every generated app shares, on top of pa_build and the shadcn library.

Theme: theme_mode(palette) gives one mode of varTheme (Light and Dark share the keys the adapters read:
varTheme.Color.*, varTheme.Text.*, varTheme.Field.*, varTheme.Radius.*). Start from LIGHT_PALETTE and DARK_PALETTE and
override the brand colors. Icons: lucide() and ICONS (name -> (svg, palette color)) for pa_build.app_startup (legacy pa_build.app_onstart).
Layout: T, P, TX, V, H, child, fit. Controls: every interactive control comes from the library through an adapter
(button, icon_button, icon_only, text_input, dropdown, date_input, toggle, search_box, field, tab_bar, badge, avatar,
dialog_card, alert_dialog, layer, overlay). Each adapter only binds theme, text, size, data and action, and carries
the fixes Studio taught (see references/layout.md and references/app-kit.md).

Built for catalogo-iniciativas (2026-12-18/19) and verified in Studio there.
"""
import re

import pa_build as pb
import filter_policy

WIDE = "App.Width >= 1024"        # sidebar beside the page
NARROW = "App.Width < 640"        # phone: one column
PAD = "If(App.Width >= 1024, 32, If(App.Width >= 640, 24, 16))"   # page padding

def rgba(h, a=1):
    h = h.lstrip("#")
    return f"RGBA({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)}, {a})"


def _q(s):
    return '"' + s + '"'


def _style(size, weight, color):
    return {"Size": size, "Weight": f"FontWeight.{weight}", "Color": rgba(color)}


def theme_mode(c):
    """One mode's theme record from a palette dict."""
    return {
        "Font": "Font.'Segoe UI'",
        "Text": {
            "Display": _style(40, "Bold", "#FFFFFF"),
            "Title": _style(28, "Semibold", c["ink"]),
            "Kpi": _style(30, "Semibold", c["ink"]),
            "Heading": _style(18, "Semibold", c["ink"]),
            "Subheading": _style(16, "Semibold", c["ink"]),
            "Label": _style(14, "Semibold", c["ink"]),
            "Body": _style(14, "Normal", c["ink"]),
            "Secondary": _style(14, "Normal", c["text2"]),
            "Muted": _style(14, "Normal", c["muted"]),
            "Field": _style(13, "Semibold", c["text2"]),
            "Caption": _style(12, "Normal", c["muted"]),
            "Button": _style(14, "Semibold", "#FFFFFF"),
        },
        "Color": {
            "Focus": rgba(c.get("focus") or pb._mix(c["muted"], c["surface"], .20)),
            "Background": rgba(c["surface"]), "Surface": rgba(c["surface"]), "Sidebar": rgba(c["sidebar"]),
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
                "PrimaryText": _q(c["primaryText"])},
        "Radius": {"S": 6, "M": 8, "L": 12},
    }


# Default palettes (neutral shadcn grays, green primary). Override the brand keys: dict(LIGHT_PALETTE, primary=...).
LIGHT_PALETTE = dict(ink="#0A0A0A", text2="#404040", muted="#666666", surface="#FFFFFF", sidebar="#F5F5F5", soft="#F5F5F5",
               subtle="#FAFAFA", edge="#E5E5E5", edgeStrong="#D4D4D4", onInk="#FFFFFF", grid="#F0F0F0",
               hover="RGBA(100, 100, 100, 0.09)", pressed="RGBA(100, 100, 100, 0.16)",
               rowHover="RGBA(0, 132, 58, 0.07)", rowSel="RGBA(0, 132, 58, 0.11)",
               primary="#00843A", primaryHover="#006E31", primarySoft="#EAF8EF", primaryText="#006E31",
               primaryEdge="#BDE5CB", danger="#DC2626", dangerHover="#B91C1C", dangerSoft="#FEF2F2",
               dangerTint="RGBA(220, 38, 38, 0.12)", dangerTint2="RGBA(220, 38, 38, 0.22)",
               success="#166534", successSoft="#F0FDF4", successEdge="#BBF7D0", warning="#92400E",
               warningSoft="#FFFBEB", warningEdge="#FDE68A", info="#5B21B6", infoSoft="#F5F3FF", infoEdge="#DDD6FE",
               result="#EAF8EF", fieldFill="#FFFFFF", fieldEdge="#E5E5E5")
DARK_PALETTE = dict(ink="#FAFAFA", text2="#D4D4D4", muted="#A3A3A3", surface="#0A0A0A", sidebar="#111111", soft="#171717",
              subtle="#111111", edge="#262626", edgeStrong="#404040", onInk="#0A0A0A", grid="#1C1C1C",
              hover="RGBA(255, 255, 255, 0.07)", pressed="RGBA(255, 255, 255, 0.12)",
              rowHover="RGBA(74, 222, 128, 0.07)", rowSel="RGBA(74, 222, 128, 0.12)",
              primary="#00843A", primaryHover="#006E31", primarySoft="#0C2A18", primaryText="#4ADE80",
              primaryEdge="#14532D", danger="#F87171", dangerHover="#EF4444", dangerSoft="#2A0E0E",
              dangerTint="RGBA(248, 113, 113, 0.14)", dangerTint2="RGBA(248, 113, 113, 0.24)",
              success="#4ADE80", successSoft="#052E16", successEdge="#14532D", warning="#FBBF24",
              warningSoft="#2A1A03", warningEdge="#713F12", info="#C4B5FD", infoSoft="#1E1338", infoEdge="#4C1D95",
              result="#0C2A18", fieldFill="#E9E9F2", fieldEdge="#404040")
# Icon colors by palette name, per mode. Canvas, Surface, Ink and Accent also feed the installation guide.
LIGHT_HEX = {"Canvas": "#FFFFFF", "Surface": "#FFFFFF", "Ink": "#0A0A0A", "Accent": "#00843A", "Muted": "#666666",
             "Primary": "#00843A", "PrimaryText": "#006E31", "Danger": "#DC2626", "White": "#FFFFFF"}
DARK_HEX = {"Canvas": "#0A0A0A", "Surface": "#0A0A0A", "Ink": "#FAFAFA", "Accent": "#00843A", "Muted": "#A3A3A3",
            "Primary": "#4ADE80", "PrimaryText": "#4ADE80", "Danger": "#F87171", "White": "#FFFFFF"}

# Lucide icons (24 x 24, stroke)
LUCIDE = {
    "Grid": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
    "Edit": '<path d="M12 20h9"/><path d="M16.4 3.6a2.1 2.1 0 1 1 3 3L7 19l-4 1 1-4Z"/>',
    "Users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>',
    "Search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    "Plus": '<path d="M12 5v14M5 12h14"/>',
    "Clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "Zap": '<path d="M13 2 3 14h9l-1 8 10-12h-9Z"/>',
    "Pct": '<path d="M19 5 5 19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>',
    "Code": '<path d="m16 18 6-6-6-6M8 6l-6 6 6 6"/>',
    "Ext": '<path d="M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    "Arrow": '<path d="M5 12h14M12 5l7 7-7 7"/>',
    "Star": '<path d="M12 3l1.9 5.8H20l-4.9 3.6 1.9 5.8-5-3.6-5 3.6 1.9-5.8L4 8.8h6.1Z"/>',
    "Chevron": '<path d="m9 18 6-6-6-6"/>',
    "UpDown": '<path d="m7 15 5 5 5-5M7 9l5-5 5 5"/>',
    "Mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',
    "Del": '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6"/>',
    "Close": '<path d="M18 6 6 18M6 6l12 12"/>',
    "Menu": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "Exit": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
    "Monitor": '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "Sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "Moon": '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/>',
    "Check": '<path d="M20 6 9 17l-5-5"/>',
    "Lock": '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "File": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6"/>',
    "Eye": '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
    "Shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
}


def lucide(body):
    return ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' "
            "stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>" + body.replace('"', "'") + "</svg>")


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
                     "fill='#00843A'/><text x='18' y='21.5' text-anchor='middle' font-family='Segoe UI, Arial' "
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
    if not re.fullmatch(r"col[A-Z][A-Za-z0-9]*", collection):
        raise ValueError("Expected a local collection name")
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


def fit(c, cap=None):
    """Height of a vertical stack = its padding + the visible children's heights + the gaps between them.
    The formula reads each child's real Height, so wrapped text (AutoHeight) and hidden rows never clip or leave
    holes. Children must not size themselves from Parent.Height. cap: a maximum (a modal never grows past the screen)."""
    total = fit_expr(c)
    c["props"]["Height"] = f"=Min({total}, {cap})" if cap else f"={total}"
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
UI = shadcn.design(primary="varTheme.Color.Primary.Base", hover="varTheme.Color.Primary.Hover",
                   surface="varTheme.Color.Surface", edge="varTheme.Color.Border", soft="varTheme.Color.Soft",
                   ink="varTheme.Color.Ink", muted="varTheme.Color.Muted", danger=DANGER,
                   onPrimary="varTheme.Color.White", onDanger="varTheme.Color.White", radius=8, font="varTheme.Font")

# kind -> (library variant of Button, extra theme)
_VARIANTS = {
    "primary": (None, {}),
    "outline": ("outline", {}),
    "ghost": ("ghost", {}),
    "link": ("link", {}),
    "danger": ("destructive", {}),
    "dangerOutline": ("outline", {"ink": DANGER, "edge": DANGER, "soft": "varTheme.Color.Danger.Soft"}),
    "dangerGhost": ("ghost", {"ink": DANGER, "soft": "varTheme.Color.DangerHover"}),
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
    return _rename(nodes, {nodes[0]["name"]: name})


def button(name, label, action, kind="primary", w=120, h=36, size=14, align="Center", pad_left=0, tip=None):
    """Library Button in the given variant. label is literal text or a formula starting with '='."""
    variant, theme = _VARIANTS[kind]
    b = _unplace(lib("Button", name, variant, theme)[0])
    p = b["props"]
    p.update({"Text": _q_or_fx(label), "OnSelect": "=" + action, "Width": f"={w}", "Height": f"={h}",
              "Size": f"={round(size * 0.75, 2)}"})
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


def icon_button(name, key, label, action, kind="primary", w=140, h=36, size=14, icon_size=16, right=False):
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
    con["props"].update({"Width": f"={w}", "Height": f"={h}"})
    ico["props"].update({"Image": f"=varIcons.{key}", "Width": f"={icon_size}", "Height": f"={icon_size}"})
    if right:
        bp["PaddingLeft"] = "=Max(12, RoundDown((Self.Width - 22 - Len(Self.Text) * Self.Size * 0.68) / 2, 0))"
        ico["props"]["X"] = f"=btn{name}.X + btn{name}.PaddingLeft + Len(btn{name}.Text) * btn{name}.Size * 0.68 + 6"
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
    seg = H("con" + name + "Theme", modes, 2, h=40, pad=(4, 4, 4, 4), r=8)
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


def avatar(name, name_fx, size=32, text=12):
    """Library Avatar (ModernAvatar): initials from the person's name."""
    a = _unplace(lib("Avatar", "ava" + name)[0])
    a["props"].update({"Name": "=" + name_fx, "AccessibleLabel": "=" + name_fx, "Width": f"={size}",
                       "Height": f"={size}", "Fill": "=varTheme.Color.Soft", "Color": "=varTheme.Color.Ink"})
    for k in ("RadiusTopLeft", "RadiusTopRight", "RadiusBottomLeft", "RadiusBottomRight"):
        a["props"][k] = f"={size / 2:g}"
    return a


# ---------------------------------------------------------------- inputs

def text_input(name, default, hint, label, h=40, multiline=False, number=False, invalid=None):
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


def dropdown(name, items, default, label, h=40, onchange=None):
    """Library Select (ModernDropdown)."""
    d = _unplace(lib("Select", name)[0])
    p = d["props"]
    p.pop("Width", None)
    p.update({"Items": "=" + items, "ItemDisplayText": "=ThisItem.Value", "Default": "={Value: " + default + "}",
              "AccessibleLabel": f'="{label}"', "Height": f"={h}"})
    if onchange:
        p["OnChange"] = "=" + onchange
    return child(d, 0, "Stretch")


def date_input(name, default, label, h=40, invalid=None):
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
        t["props"].update(Width="=146", TrueText='="Sí"', FalseText='="No"')
    return child(t, 0, "Center")


def search_box(name, hint, label, w=None, h=40):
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


def field(name, label, control, ctrl_h=40, flex=1, extra=None):
    """A label over its control (13 px label, 8 px gap). flex is the share of the row the field takes."""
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


def tab_bar(name, tabs, current, select):
    """Tabs with a visible selection: each tab is a ghost button with a 2 px primary bar under the selected one.
    ModernTabList (Transparent) showed no selection line in Studio, so the indicator is drawn. current is the
    formula of the selected tab; select(t) returns the OnSelect formula for tab t."""
    kids = []
    for i, t in enumerate(tabs):
        on = f'{current} = "{t}"'
        w = round(len(t) * 14 * 0.52) + 32
        b = button(f"btn{name}{i}", t, select(t), "ghost", "Parent.Width", "Parent.Height - 2", 14)
        b["focus_role"] = "underline-tab"
        b["props"].update({"X": "=0", "Y": "=0", "FocusedBorderThickness": "=0",
                           "Color": f"=If({on}, varTheme.Color.Ink, varTheme.Color.Muted)",
                           "HoverColor": "=varTheme.Color.Ink", "PressedColor": "=varTheme.Color.Ink"})
        bar = pb.rect(f"rct{name}{i}", 8, "Parent.Height - 2", "Parent.Width - 16", 2, "#000000")
        bar["props"].update({"Fill": "=varTheme.Color.Primary.Base", "Visible": "=" + on})
        kids.append(child(pb.manual(f"con{name}{i}", [b, bar], w=w, h=44), 0, "Stretch", w=w))
    c = H(f"con{name}", kids, 4, align="Stretch", h=44)
    c["props"]["LayoutOverflowX"] = "=LayoutOverflow.Scroll"
    return child(c, 0, "Stretch")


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


def dialog_card(name, kids, w=480, h=None, gap=16):
    """Centered dialog card (vertical AutoLayout) inside a layer."""
    c = V("con" + name, kids, gap, pad=(24, 24, 24, 24), fill="#FFFFFF", r=12)
    card_props(c)
    c["props"].update({"X": "=(Parent.Width - Self.Width) / 2", "Y": "=Max((Parent.Height - Self.Height) / 2, 16)",
                       "Width": f"=Min({w}, Parent.Width - 32)",
                       "DropShadow": "=DropShadow.Bold", "LayoutOverflowY": "=LayoutOverflow.Scroll"})
    return fit(c, "Parent.Height - 32")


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
    ok["props"].update({"Text": f'="{confirm_label}"', "OnSelect": "=" + confirm,
                        "Fill": "=RGBA(185,28,28,1)", "FocusedBorderColor": "=varTheme.Color.White"})
    no["props"]["OnSelect"] = "=" + cancel
    return layer_


def bounded_search(node, *, limit=360, inset=4, align="Start"):
    """Size the outer search container. Keep the text input stretched inside it."""
    return child(node, 0, align, w=f"Min({limit}, Max(0, Parent.Width - {inset}))")


def form_actions(cancel_text, cancel, save_text, save):
    """Trailing, content-sized actions. Stack on narrow screens, retaining tab order."""
    secondary = button("btnCancel", cancel_text, cancel, "outline", min(200,int(text_width(cancel_text))+38))
    secondary["props"].update(BorderColor="=varTheme.Color.BorderStrong", HoverFill="=varTheme.Color.Hover", PressedFill="=varTheme.Color.Pressed")
    primary = icon_button("Save", "CheckWhite", save_text, save, w=min(208,int(text_width(save_text))+56))
    vertical = "App.Width<460"
    return child(pb.auto("conSaveRow", [child(secondary),child(primary)],
        f"=If({vertical},LayoutDirection.Vertical,LayoutDirection.Horizontal)",8,
        h=f"If({vertical},104,60)",pad=(12,16,12,16),align="End",justify="End",fill="=varTheme.Color.Soft"),0,"Stretch")


def themed_glyph(node, svg, tone, light_override=None):
    """Embed both SVG branches so replacing screens cannot retain a stale icon record."""
    image = next(k for k in node["children"] if k["control"].startswith("Image"))
    dark = pb.svg_colored(svg, DARK_HEX[tone])
    light = pb.svg_colored(svg, light_override or LIGHT_HEX[tone])
    image["props"]["Image"] = f"=If(varDarkMode,{dark},{light})"
    return node


def return_button(name, label, action, width=194):
    node = icon_button(name, "Back", label, action, "outline", width, 40)
    return themed_glyph(node, lucide("<path d='M19 12H5M12 5l-7 7 7 7'/>"), "Ink")


def nav_item(name, symbol, label, action, active, width, compact=False):
    """Flat top navigation with a persistent selected tint and a separate focus ring."""
    node = (icon_only(name, symbol, label, action, "ghost", 36) if compact
            else icon_button(name, symbol, label, action, "ghost", width))
    themed_glyph(node, ICONS[symbol][0], "PrimaryText" if active else "Ink", "#005A28" if active else None)
    node["props"].update(Fill="=varTheme.Color.Transparent", BorderThickness="=0")
    target = next(k["props"] for k in node["children"] if k["control"].startswith("Classic/Button"))
    target.update(Fill="=varTheme.Color.Transparent", BorderThickness="=0",
                  FocusedBorderColor="=varTheme.Color.Ink", FocusedBorderThickness="=1",
                  HoverFill="=RGBA(0,132,58,0.10)",
                  PressedFill="=RGBA(0,132,58,0.16)")
    if not compact:
        ink = "=If(varDarkMode,varTheme.Color.Primary.Text,RGBA(0,90,40,1))" if active else "=varTheme.Color.Ink"
        target.update(Color=ink, HoverColor=ink, PressedColor=ink)
    if active:
        node["props"].update(pb.radius(8), Fill="=RGBA(0,132,58,0.18)")
        target.update(HoverFill="=RGBA(0,132,58,0.05)", PressedFill="=RGBA(0,132,58,0.10)")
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
    fit(card, "Parent.Height - 24")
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
                   gap=5, h="If(App.Width<720,93,44)", align="End", justify="End")


def profile_trigger(compact="App.Width < 720"):
    """Shared account target for top navigation and sidebars."""
    identity = V(
        "conAccount",
        [T("lblAccount", "=varMe.FullName", "Label"), T("lblAccountRole", "=varRole", "Caption")],
        0,
        h=44,
    )
    identity["children"][0]["props"].update(
        Text=pb.ellipsis("varMe.FullName", "Self.Width/8"), AccessibleLabel="=varMe.FullName"
    )
    person = H(
        "conAccountRow",
        [
            child(avatar("Account", "varMe.FullName")),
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
    trigger = overlay("btnProfileOpen", "Set(varUserMenu,true)", r=8, hover="varTheme.Color.Hover", pressed="varTheme.Color.Pressed", tip="Abrir menú de perfil")
    inset_target(trigger)
    identity["props"]["Visible"] = f"=!({compact})"
    hit = pb.manual("conAccountHit", [person, trigger], w=f"If({compact},76,206)", h=48, r=8)
    hit["props"]["Fill"] = "=If(varUserMenu,varTheme.Color.Hover,varTheme.Color.Transparent)"
    return child(hit)


def profile_menu(exit_action="Navigate(scrWelcome)", *, sidebar=False, gutter="16"):
    """Pair with profile_trigger in any app shell. Keep the caller’s unsaved-change guard."""
    close = "Set(varUserMenu,false)"
    name = V(
        "conMeInfo", [T("lblMeName", "=varMe.FullName", "Label"), T("lblMeMail", "=varMe.Email", "Caption")], 2, h=44
    )
    for txt, expr in zip(name["children"], ["varMe.FullName", "varMe.Email"]):
        txt["props"].update(Text=pb.ellipsis(expr, "Self.Width/7"), AccessibleLabel="=" + expr)
    head = child(H("conMeHead", [child(avatar("MeAv", "varMe.FullName"), 0), child(name, 1)], gap=8, h=50), 0, "Stretch")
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
        Y="=Max(4,Parent.Height-68-Self.Height)" if sidebar else "=66",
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
            "Width": "=" + text_width(label, 14) + " + 56",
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
