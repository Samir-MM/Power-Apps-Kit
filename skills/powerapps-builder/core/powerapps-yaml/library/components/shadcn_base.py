"""Generate a test screen and three independent controls for Studio."""

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import kit_paths  # noqa: E402,F401  every code folder of the kit on sys.path
from pathlib import Path
import pa_build as p
import icons

light = dict(
    Surface="FFFFFF",
    Ink="0A0A0A",
    Muted="737373",
    Edge="E5E5E5",
    Primary="171717",
    Hover="303030",
    Soft="F5F5F5",
    Inverse="FFFFFF",
)
dark = dict(
    Surface="171717",
    Ink="FAFAFA",
    Muted="A3A3A3",
    Edge="404040",
    Primary="FAFAFA",
    Hover="E5E5E5",
    Soft="262626",
    Inverse="171717",
)


def palette(colors):
    return {key: p.rgba(value)[1:] for key, value in colors.items()}


# Vector marks are Lucide library icons (icons.py): the key names the icon a button shows.
marks = {
    "plus": "plus",
    "minus": "minus",
    "close": "x",
    "down": "chevron-down",
    "up": "chevron-up",
    "left": "chevron-left",
    "right": "chevron-right",
    "star": "star",
    "info": "info",
    "asc": "arrow-up",
    "desc": "arrow-down",
    "calendar": "calendar-days",
}


def vector_button(
    button,
    symbol,
    *,
    x="(Parent.Width - Self.Width) / 2",
    size=18,
    color="#171717",
    alternate=None,
    when=None,
    leading_gap=None,
    **padding,
):
    """Keep binding order until pa_build emits the single button above its artwork."""
    ref = button["name"]
    props = button["props"]
    position = (
        "X",
        "Y",
        "Width",
        "Height",
        "Visible",
        "FillPortions",
        "AlignInContainer",
        "LayoutMinWidth",
        "LayoutMinHeight",
    )
    frame = {key: props.pop(key) for key in position if key in props}
    props.update(X="=1", Y="=1", Width="=Parent.Width - 2", Height="=Parent.Height - 2", **padding)
    if leading_gap is not None:
        # Keep the icon anchored to the label even when the button stretches or the text changes.
        offset = size + leading_gap
        props.update(
            Align="=Align.Left",
            PaddingLeft=f"=Max({offset + 4}, RoundDown((Self.Width + {offset} - Len(Self.Text) * Self.Size * 0.68) / 2, 0))",
        )
        x = f"{ref}.X + {ref}.PaddingLeft - Self.Width - {leading_gap}"
    if props["Text"] == '=""':
        clear = "=RGBA(0,0,0,0)"
        props.update(
            Text=props["Tooltip"], Color=clear, HoverColor=clear, PressedColor=clear, DisabledColor=clear
        )

    def uri(key, filled=False):
        svg = icons.svg(marks[key]).replace("currentColor", color)
        if filled:
            svg = svg.replace("fill='none'", f"fill='{color}'", 1)
        return p.convert(svg)[1:]

    source = uri(symbol)
    if alternate:
        source = f"If({when},{uri(alternate, alternate == 'star')},{source})"
    image = p.image(
        "img" + ref[3:] + "Mark",
        "=" + source,
        x,
        "(Parent.Height - Self.Height) / 2",
        size,
        size,
        "",
        onselect=f"Select({ref})",
    )
    image["button_icon"] = True
    # Without a clear DisabledFill, Studio paints a gray square behind the icon of a disabled button.
    image["props"].update(TabIndex="=-1", DisplayMode=f"={ref}.DisplayMode", DisabledFill="=RGBA(0, 0, 0, 0)")
    return p.manual("con" + ref[3:] + "Icon", [button, image], extra=frame)


def original(out=None):
    """Return independent prototypes or write the approved showcase."""
    demo = out is not None
    parts = {}

    def snippet(name, nodes):
        parts[name] = nodes

    def color(key):
        return (
            f"=If(IsBlank(varSdDark), {p.rgba(light[key])[1:]}, varSdTheme.{key})"
            if demo
            else p.rgba(light[key])
        )

    def txt(key, title, size=14, tone="Ink", bold=False, align="Center"):
        return p.line(
            "lblSd" + key,
            title,
            size,
            color(tone),
            "Semibold" if bold else "Normal",
            align,
            extra={"LayoutMinWidth": "=0", "LayoutMinHeight": "=0"},
        )

    def btn(key, title, action, outline=False, w=None, h=36):
        fg = color("Ink" if outline else "Inverse")
        b = p.button(
            "btnSd" + key,
            title,
            None,
            None,
            w,
            h,
            20 if h == 40 else 14,
            fg,
            color("Surface" if outline else "Primary"),
            action,
            r=20 if h == 40 else 7,
            border=color("Edge") if outline else None,
            hover=color("Soft" if outline else "Hover"),
        )
        b["props"].update(
            PressedColor=fg,
            FocusedBorderThickness="=1",
            # A filled button rings in its foreground: gray was 1.09:1 on a brand blue (GUIDE, focus rings).
            FocusedBorderColor=color("Muted") if outline else fg,
            FillPortions="=0",
            LayoutMinWidth="=0",
            LayoutMinHeight="=0",
        )
        return b

    def place(b, y):
        for k in ("FillPortions", "LayoutMinWidth", "LayoutMinHeight"):
            b["props"].pop(k)
        b["props"].update(X="=(Parent.Width - Self.Width) / 2", Y="=" + y)
        return b

    start = "Set(varSdDraft, Coalesce(varSdGoal, 350)); Set(varSdOpen, true)"
    close = "Set(varSdOpen, false)"
    save = "Set(varSdGoal, varSdDraft); " + close
    if not demo:
        save += '; Notify("Meta guardada: " & Text(varSdGoal) & " kcal", NotificationType.Success)'
    # Keep the original standalone Card available, outside the three examples.
    if not demo:
        card = p.auto(
            "conSdCard",
            [
                txt("Title", "Meta diaria", 18, bold=True, align="Left"),
                txt("Desc", "Calorías activas por día", 14, "Muted", align="Left"),
                txt("Amount", "350 kcal", 32, bold=True, align="Left"),
            ],
            "V",
            8,
            x="(Parent.Width - Self.Width) / 2",
            y="Max(8, (Parent.Height - Self.Height) / 2)",
            w="Min(384, Parent.Width - 32)",
            h=160,
            pad=(22, 24, 22, 24),
            align="Stretch",
            justify="Center",
            fill=color("Surface"),
            r=14,
            border=color("Edge"),
        )
        snippet("Card", [card])

    primary = btn("Test", "Continuar", 'Notify("Botón pulsado", NotificationType.Success)', w=112)
    trigger = btn("Launch", "Abrir Drawer", start, True, 144)
    # If pasted individually on the same blank canvas, reserve a separate row for each.
    top = "Max(12, (Parent.Height - 224) / 2)"
    if not demo:
        snippet("Button", [place(primary, top)])
    icon = p.image(
        "imgSdInfo",
        p.convert(icons.svg("info").replace("currentColor", "#171717")),
        None,
        None,
        18,
        18,
        "Información",
    )
    icon["props"].update(
        AlignInContainer="=AlignInContainer.Center",
        FillPortions="=0",
        LayoutMinWidth="=0",
        LayoutMinHeight="=0",
    )
    detail = (
        '="Tu meta diaria es de " & Text(Coalesce(varSdGoal, 350)) & " kcal."'
        if demo
        else "Tu meta diaria es de 350 kcal."
    )
    copy = p.auto(
        "conSdMessage",
        [
            txt("Notice", "Meta de actividad", 14, bold=True, align="Left"),
            txt("Detail", detail, 14, "Muted", align="Left"),
        ],
        "V",
        3,
        fp=1,
        align="Stretch",
        justify="Center",
    )
    alert = p.auto(
        "conSdNotice",
        [icon, copy],
        "H",
        12,
        h=84,
        pad=(6, 16, 6, 16),
        align="Stretch",
        fill=color("Surface"),
        r=10,
        border=color("Edge"),
    )
    if not demo:
        alert["props"].update(
            Width="=Min(480, Parent.Width - 32)", X="=(Parent.Width - Self.Width) / 2", Y="=" + top + " + 70"
        )
        snippet("Alert", [alert])

    shade = "=RGBA(0, 0, 0, 0.5)"
    scrim = p.button(
        "btnSdOutside", "", 0, 0, "Parent.Width", "Parent.Height", 14, "#FFFFFF", shade, close, r=0
    )
    scrim["props"].update(
        Tooltip='="Cerrar sin guardar"',
        DisabledFill=shade,
    )

    def step(key, action, label, limit):
        b = btn(key, "", action, True, 40, 40)
        b["props"].update(
            Tooltip='="' + label + '"',
            DisplayMode="=If(varSdDraft " + limit + ", DisplayMode.Disabled, DisplayMode.Edit)",
        )
        b["props"]["AlignInContainer"] = "=AlignInContainer.Center"
        return vector_button(b, key.lower(), size=20)

    value = p.auto(
        "conSdNumber",
        [txt("Value", "=Text(varSdDraft)", 48, bold=True), txt("Unit", "KCAL / DÍA", 12, "Muted")],
        "V",
        fp=1,
        h=94,
        align="Stretch",
        justify="Center",
    )
    row = p.auto(
        "conSdStepper",
        [
            step("Minus", "Set(varSdDraft, Max(200, varSdDraft - 10))", "Restar 10 kcal", "<= 200"),
            value,
            step("Plus", "Set(varSdDraft, Min(400, varSdDraft + 10))", "Sumar 10 kcal", ">= 400"),
        ],
        "H",
        h=98,
        fp=0,
        align="Center",
        pad=(2, 4, 2, 4),
    )
    # Demo history in kcal. The last bar shows the current draft.
    bars = (
        "Table("
        + ",".join(
            "{Kcal: " + str(x) + "}"
            for x in [160, 240, 200, 300, 180, 210, 290, 380, 270, 210, 320, 260, "varSdDraft"]
        )
        + ")"
    )
    ink = 'If(varSdDark, "#FAFAFA", "#0A0A0A")' if demo else '"#0A0A0A"'
    svg = (
        """=With({points: %s, ink: %s}, "data:image/svg+xml;utf8," & EncodeUrl("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 260 100' preserveAspectRatio='none'><g fill='" & ink & "'>" & Concat(Sequence(CountRows(points)) As idx, With({bar: Round(Index(points, idx.Value).Kcal / 4, 0)}, "<rect x='" & Text((idx.Value - 1) * 20 + 2) & "' y='" & Text(100 - bar) & "' width='16' height='" & Text(bar) & "'/>")) & "</g></svg>"))"""
        % (bars, ink)
    )
    chart = p.image(
        "imgSdHistory",
        svg,
        None,
        None,
        None,
        82,
        "Historial de ejemplo. La última barra representa la meta elegida.",
        position="Stretch",
    )
    chart["props"].update(FillPortions="=0", LayoutMinHeight="=0", LayoutMinWidth="=0")
    grip = p.auto(
        "conSdHandle",
        [],
        "H",
        w=92,
        h=6,
        r=3,
        fp=0,
        fill=color("Edge"),
        extra={"AlignInContainer": "=AlignInContainer.Center"},
    )
    actions = [btn("Save", "Guardar", save), btn("Cancel", "Cancelar", close, True)]
    body = p.auto(
        "conSdContent",
        [
            grip,
            txt("Heading", "Editar meta", 18, bold=True),
            txt("Help", "Ajusta tu meta diaria de actividad.", 14, "Muted"),
            row,
            chart,
            *actions,
        ],
        "V",
        10,
        w="Min(384, Parent.Width - 16)",
        h=416,
        fp=0,
        pad=(14, 16, 20, 16),
        align="Stretch",
    )
    body["props"]["AlignInContainer"] = "=AlignInContainer.Center"
    panel = p.auto(
        "conSdSheet",
        [body],
        "V",
        x=0,
        y="Parent.Height - Self.Height",
        w="Parent.Width",
        h="Min(416, Parent.Height - 12)",
        align="Center",
        fill=color("Surface"),
        r=14,
        extra=dict(RadiusBottomLeft="=0", RadiusBottomRight="=0", LayoutOverflowY="=LayoutOverflow.Scroll"),
    )
    overlay = p.manual(
        "conSdOverlay",
        [scrim, panel],
        0,
        0,
        "Parent.Width",
        "Parent.Height",
        extra={"Visible": "=varSdOpen"},
    )
    if not demo:
        snippet("Drawer", [place(trigger, top + " + 188"), overlay])
        return parts

    for button in (primary, trigger):
        button["props"]["AlignInContainer"] = "=AlignInContainer.Start"
    alert["props"].update(
        FillPortions="=0",
        LayoutMinWidth="=0",
        LayoutMinHeight="=0",
        AlignInContainer="=AlignInContainer.Stretch",
    )

    def example(name, control, height):
        return p.auto(
            "conSdExample" + name,
            [txt(name + "Label", name, 18, bold=True, align="Left"), control],
            "V",
            12,
            h=height,
            fp=0,
            align="Stretch",
            pad=(2, 3, 3, 3),
        )

    # Explicit child alignment prevents Studio from stretching the column to screen width.
    stack = p.auto(
        "conSdExamples",
        [example("Button", primary, 82), example("Alert", alert, 130), example("Drawer", trigger, 82)],
        "V",
        28,
        w="Min(486, Parent.Width - 32)",
        h=350,
        fp=0,
        align="Stretch",
        extra={"AlignInContainer": "=AlignInContainer.Center"},
    )
    space = p.auto("conSdSpace", [], "H", w=1, h="Max(0, (Parent.Height - 398) / 2)", fp=0)
    root = p.auto(
        "conSdRoot",
        [space, stack, p.scroll_end("rctSdEnd", 0)],
        "V",
        pad=(24, 0, 0, 0),
        x=0,
        y=0,
        w="Parent.Width",
        h="Parent.Height",
        align="Center",
        extra={"LayoutOverflowY": "=LayoutOverflow.Scroll"},
    )
    init = (
        "Set(varSdDark, false); "
        + p.use_themes(palette(light), palette(dark), "varSdTheme", "varSdThemes", "varSdDark")
        + "; Set(varSdOpen, false)"
    )
    def tag(n):  # the library's own demo: every control is a library control
        n["lib"] = "Demo"
        for c in n["children"]:
            tag(c)

    tag(root)
    tag(overlay)
    p.write_screen(
        "scrSdShowcase",
        [root, overlay],
        out / "Demo.pa.yaml",
        fill='=If(varSdDark, ColorValue("#0A0A0A"), ColorValue("#FAFAFA"))',
        on_visible=init,
    )

    # Isolate names from the first demo, which may still be installed.
    path = out / "Demo.pa.yaml"
    path.write_text(path.read_text().replace("Sd", "KitV2"))
    listing = path.with_suffix("").with_suffix(".components.json")
    listing.write_text(listing.read_text().replace("Sd", "KitV2"))
