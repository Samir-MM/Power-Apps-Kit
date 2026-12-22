"""Portable Power Apps UI templates. No writes on import. See references/shadcn.md."""

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import kit_paths  # noqa: E402,F401  every code folder of the kit on sys.path
from copy import deepcopy
import json
from pathlib import Path
import re
import pa_build as p
import icons
from shadcn_base import original, vector_button

catalog = json.loads((Path(__file__).resolve().parents[2] / "catalog/catalog.json").read_text())["controls"]
INK, WHITE, EDGE, SOFT, MUTED, PRIMARY, HOVER, RED = map(
    p.rgba, ["0A0A0A", "FFFFFF", "E5E5E5", "F5F5F5", "737373", "171717", "303030", "B91C1C"]
)
# Secondary text on a soft or tinted surface: MUTED drops to 4.35:1 on SOFT and 3.69:1 under a pressed row tint.
SUBTLE = p.rgba("5F5F5F")
colors = dict(
    ink=INK, surface=WHITE, edge=EDGE, soft=SOFT, muted=MUTED, primary=PRIMARY, hover=HOVER, danger=RED
)
library = {}


def add(name, note, root, *layers):
    library[name] = (section, note, [root, *layers])


def child(n, align="Stretch", flex=0):
    p.free(n)
    n["props"].update(
        FillPortions="=" + str(flex),
        LayoutMinWidth="=0",
        LayoutMinHeight="=0",
        AlignInContainer="=AlignInContainer." + align,
    )
    return n


def box(key, kids, h, w=360, axis="V", gap=8, pad=2, frame=False, **kw):
    return p.auto(
        "conSd" + key,
        kids,
        axis,
        gap,
        w=w,
        h=h,
        pad=(pad,) * 4,
        align="Stretch",
        justify="Center",
        fill=WHITE if frame else None,
        r=12 if frame else 0,
        border=EDGE if frame else None,
        **kw,
    )


def label(key, s, size=14, tone=INK, bold=False, align="Left"):
    return child(p.line("lblSd" + key, s, size, tone, "Semibold" if bold else "Normal", align))


def ctl(kind, key, h, w=340, **props):
    return p.node(key, catalog[kind]["yaml"], dict(Width="=" + str(w), Height="=" + str(h), **props))


def btn(key, s, action, w=120, style="primary", h=36):
    fg, bg, over = {
        "primary": (WHITE, PRIMARY, HOVER),
        "outline": (INK, WHITE, SOFT),
        "secondary": (INK, SOFT, EDGE),
        "danger": (WHITE, RED, p.rgba("991B1B")),
        "ghost": (INK, "=RGBA(0,0,0,0)", SOFT),
    }[style]
    b = p.button(
        "btnSd" + key,
        s,
        None,
        None,
        w,
        h,
        14,
        fg,
        bg,
        action,
        r=7,
        border=EDGE if style == "outline" else None,
        hover=over,
    )
    # A filled button takes its foreground as focus ring (GUIDE, focus rings): gray was 1.36:1 on red and
    # 1.09:1 on a brand blue primary.
    ring = fg if style in ("primary", "danger") else MUTED
    b["props"].update(PressedColor=fg, FocusedBorderColor=ring, FocusedBorderThickness="=1")
    return b


def field(key="Input", hint="Escribe aquí", mode="SingleLine", h=40):
    return ctl(
        "Classic/TextInput",
        "txtSd" + key,
        h,
        Default='=""',
        HintText='="' + hint + '"',
        AccessibleLabel='="' + hint + '"',
        Mode="=TextMode." + mode,
        DelayOutput="=true",
        Size="=10.5",
        Font="=Font.Lato",
        Color=INK,
        Fill=WHITE,
        BorderThickness="=1",
        BorderColor=EDGE,
        HoverBorderColor=MUTED,
        HoverFill=WHITE,
        HoverColor=INK,
        FocusedBorderColor=PRIMARY,
        FocusedBorderThickness="=1",
        PaddingLeft="=12",
        PaddingRight="=10",
        **p.radius(7),
    )


def modern(kind, key, **kw):
    return ctl(
        "Modern" + kind,
        key,
        40,
        Color=INK,
        Fill=WHITE,
        BorderThickness="=1",
        BorderColor=EDGE,
        BorderStyle="=BorderStyle.Solid",
        BasePaletteColor=PRIMARY,
        **p.radius(7),
        **kw,
    )


def row(key, kids, h=46, w=360, **kw):
    return box(key, kids, h, w, axis="H", **kw)


def strip(key, w, h, tone=EDGE, r=4):
    return p.auto("conSd" + key, [], "H", w=w, h=h, fill=tone, r=r)


section = "Básicos"
for name, nodes in original().items():
    add(
        name,
        dict(
            Button="Pulsa Continuar.",
            Card="Tarjeta de meta diaria.",
            Alert="Aviso con icono y descripción.",
            Drawer="Ábrelo, ajusta la meta y guarda o cancela.",
        )[name],
        *nodes,
    )
for direction, suffix in [("Bottom", "inferior"), ("Right", "derecho"), ("Left", "izquierdo")]:
    launch, overlay = deepcopy(library["Drawer"][2])
    launch["props"].update(
        Text='="Drawer ' + suffix + '"', Width="=174", Y="=Max(8, (Parent.Height - Self.Height) / 2)"
    )
    panel = overlay["children"][1]
    if direction != "Bottom":
        panel["props"].update(
            X="=0" if direction == "Left" else "=Parent.Width - Self.Width",
            Y="=0",
            Width="=Min(408, Parent.Width - 20)",
            Height="=Parent.Height",
            **p.radius(0),
        )
        content = panel["children"][0]
        content["children"].pop(0)
    add(
        "Drawer" + direction,
        "Abre el panel " + suffix + " y prueba Guardar, Cancelar y pulsar fuera.",
        launch,
        overlay,
    )

for variant, style, title in [
    ("Outline", "outline", "Cancelar"),
    ("Secondary", "secondary", "Duplicar"),
    ("Destructive", "danger", "Eliminar"),
    ("Ghost", "ghost", "Opciones"),
]:
    add(
        "Button" + variant,
        "Prueba el estado al pasar el cursor y pulsar.",
        btn("Action", title, 'Notify("' + title + '")', 116, style),
    )
plus = btn("Plus", "", 'Notify("Agregar")', 36)
plus["props"].update(Tooltip='="Agregar"', Size="=16")
plus["vector"] = dict(symbol="plus", color="white", size=20)
add("ButtonIcon", "Pulsa el botón de agregar.", plus)
add(
    "ButtonGroup",
    "Prueba las dos acciones.",
    row(
        "Actions",
        [
            child(btn("Back", "Volver", 'Notify("Volver")', 96, "outline"), "Center"),
            child(btn("Next", "Continuar", 'Notify("Continuar")', 114), "Center"),
        ],
        w=236,
    ),
)
for name, title, fg, bg in [
    ("Badge", "Activo", WHITE, PRIMARY),
    ("BadgeSecondary", "Borrador", INK, SOFT),
    ("BadgeDestructive", "Vencido", WHITE, RED),
    ("Status", "En línea", p.rgba("166534"), p.rgba("DCFCE7")),
]:
    add(
        name,
        (
            "Etiqueta de estado con un punto de color delante del texto. Badge no lleva punto."
            if name == "Status"
            else "Etiqueta de estado solo con texto. Status añade un punto de color."
            if name == "Badge"
            else "Etiqueta de estado."
        ),
        p.auto(
            "conSdBadge",
            (
                [
                    child(strip("StatusDot", 7, 7, fg, 4), "Center"),
                    child(label("State", title, 12, fg, True, "Center"), "Center", 1),
                ]
                if name == "Status"
                else [label("State", title, 12, fg, True, "Center")]
            ),
            "H" if name == "Status" else "V",
            pad=(0, 10, 0, 10) if name == "Status" else (0, 0, 0, 0),
            w=94,
            h=26,
            fill=bg,
            r=13,
            align="Stretch",
            justify="Center",
        ),
    )
add("Separator", "Divisor horizontal.", strip("Divider", 360, 1, r=0))
add("Label", "Etiqueta de campo.", box("Caption", [label("Name", "Nombre del proyecto", 14, bold=True)], 36))
add(
    "Typography",
    "Jerarquía de título, cuerpo y ayuda.",
    box(
        "Type",
        [
            label("Title", "Proyectos", 26, bold=True),
            label("Body", "Consulta las tareas de tu equipo."),
            label("Note", "Última actualización de hoy", 12, MUTED),
        ],
        136,
    ),
)
add(
    "Kbd",
    "Indicador visual de atajo.",
    box("Key", [label("Key", "Ctrl + K", 12, bold=True, align="Center")], 32, 76, frame=True),
)
add(
    "Avatar",
    "Iniciales del usuario actual (nunca una foto).",
    # Initials, never a photo: ModernAvatar shows the profile picture and ignored Fill in Studio (2026-12-21).
    p.label_mid("lblSdUser", '=With({avName: Trim(User().FullName)}, Upper(Left(avName, 1) & If(IsBlank(Find(" ", avName)), "", Mid(avName, Find(" ", avName) + 1, 1))))', 0, 0, 44, 44, 15, INK, "Semibold", "Center", fill=SOFT, r=22),
)
add(
    "Spinner",
    "Indicador de carga.",
    ctl(
        "ModernSpinner",
        "spnSdWait",
        50,
        200,
        Label='="Cargando…"',
        SpinnerColor=PRIMARY,
        TrackColor=EDGE,
        Color=INK,
    ),
)
add(
    "Progress",
    "Vincula Value al avance real.",
    ctl(
        "ModernProgressBar",
        "prgSdValue",
        20,
        340,
        Max="=100",
        Value="=65",
        FillColor=PRIMARY,
        TrackColor=SOFT,
    ),
)
add(
    "Skeleton",
    "Marcador de carga estático.",
    row(
        "Loading",
        [
            child(strip("Circle", 44, 44, SOFT, 22), "Center"),
            child(
                box(
                    "Lines",
                    [
                        child(strip("Top", 180, 14, SOFT), "Start"),
                        child(strip("Bottom", 116, 12, SOFT), "Start"),
                    ],
                    52,
                ),
                flex=1,
            ),
        ],
        64,
    ),
)
add(
    "Empty",
    "Prueba la acción del estado vacío.",
    box(
        "Empty",
        [
            label("Title", "Sin proyectos", 18, bold=True, align="Center"),
            label("Help", "Crea tu primer proyecto.", 14, MUTED, align="Center"),
            child(btn("Add", "Crear proyecto", 'Notify("Crear proyecto")', 148), "Center"),
        ],
        176,
        380,
        pad=16,
        frame=True,
    ),
)
add(
    "AlertDestructive",
    "Mensaje de error en línea.",
    box(
        "Error",
        [
            label("Title", "No se pudo guardar", 14, RED, True),
            label("Help", "Revisa los campos obligatorios.", 14, RED),
        ],
        104,
        390,
        pad=14,
        frame=True,
    ),
)


# Icon color, outline and Lucide library icon (icons.py). Neutral notices have no leading slot.
toast_styles = {
    "Normal": ("FFFFFF", "E5E5E5", ""),
    "Success": ("15803D", "86D7A1", "circle-check"),
    "Info": ("1D4ED8", "91BBFB", "info"),
    "Warning": ("B45309", "F3BE53", "triangle-alert"),
    "Error": ("B91C1C", "F59B9B", "circle-x"),
}


def toast_template(title, detail, trigger="Mostrar toast", kind="Normal"):
    color, border, mark = toast_styles[kind]
    undo = kind == "Normal"
    icon = '""'
    if mark:
        icon = p.svg_colored(icons.svg(mark), "#" + color)
    action = (
        "With({token: GUID(), created: Now()}, RemoveIf(colSdQueue, ExpiresAt <= Now()); "
        + ('Collect(colSdEvents, {EventId: token, Title: "Reunión de equipo"}); ' if undo else "")
        + f'Collect(colSdQueue, {{Ticket: token, Heading: "{title}", Detail: "{detail}", StartedAt: created, '
        + f"OutlineColor: {p.rgba(border)[1:]}, Glyph: {icon}, "
        + f"CanUndo: {str(undo).lower()}, ExpiresAt: DateAdd(created, 5, TimeUnit.Seconds)}}); "
        + "If(CountRows(colSdQueue) > 3, Remove(colSdQueue, First(colSdQueue))))"
    )
    launch = btn("Toast", trigger, action, 180, "outline")
    timer = ctl(
        "Timer",
        "tmrSdExpiry",
        1,
        1,
        X="=0",
        Y="=0",
        Visible="=false",
        Duration="=100",
        Repeat="=true",
        AutoStart="=false",
        AutoPause="=true",
        Start="=!IsEmpty(colSdQueue)",
        OnTimerEnd="=Set(varSdTick, Now()); RemoveIf(colSdQueue, ExpiresAt <= varSdTick)",
        TabIndex="=-1",
    )
    cards = []
    for i in range(1, 4):
        key = str(i)
        current = f"Index(colSdQueue, CountRows(colSdQueue) - {i-1})"
        visible = f"CountRows(colSdQueue) >= {i}"

        def value(prop):
            return f"=If({visible}, {current}.{prop})"

        close = btn("Dismiss" + key, "", f"If({visible}, Remove(colSdQueue, {current}))", 28, "ghost", 28)
        close["props"].update(Tooltip='="Cerrar aviso"', Size="=14", Color=MUTED)
        caption = label("Heading" + key, value("Heading"), 14, INK, True)
        description = label("Detail" + key, value("Detail"), 13, MUTED)
        glyph = p.image("imgSdStatus" + key, value("Glyph"), 0, 0, 21, 21, "")
        glyph["props"]["Visible"] = f"=If({visible}, !IsBlank({current}.Glyph), false)"
        kids = [
            child(glyph, "Center"),
            child(box("Copy" + key, [caption, description], "Parent.Height - 2", gap=3, pad=0), "Center", 1),
        ]
        if undo:
            button = btn(
                "Undo" + key,
                "Deshacer",
                f"If({visible}, With({{notice: {current}}}, RemoveIf(colSdEvents, EventId = notice.Ticket); Remove(colSdQueue, notice)))",
                80,
                "outline",
                30,
            )
            button["props"].update(Size="=9.75", Visible=value("CanUndo"))
            kids.append(child(button, "Center"))
        kids.append(child(vector_button(close, "close", size=16, color="#737373"), "Center"))
        # Bind progress to the ticket so moving a card never restarts its clock.
        width = (
            f"If({visible}, With({{notice: {current}}}, Parent.Width * "
            "Max(0, Min(1, DateDiff(notice.StartedAt, Coalesce(varSdTick, notice.StartedAt), TimeUnit.Milliseconds) / "
            "Max(1, DateDiff(notice.StartedAt, notice.ExpiresAt, TimeUnit.Milliseconds))))), 0)"
        )
        progress = child(strip("Progress" + key, width, 3, PRIMARY, 2), "Center")
        track = p.auto(
            "conSdTrack" + key, [progress], "H", h=3, fill=EDGE, r=2, align="Center", justify="Start"
        )
        content = row("Body" + key, kids, 56, gap=9, pad=2)
        cards.append(
            box(
                "Notice" + key,
                [child(content, flex=1), child(track)],
                "If(Parent.Width < 380, 108, 88)",
                "Min(416, Parent.Width - 24)",
                gap=6,
                pad=12,
                frame=True,
                x="Parent.Width - Self.Width - 12",
                y=f"Max(4, Parent.Height - 16 - Self.Height - {i-1} * (Self.Height + 8))",
                extra={
                    "Visible": "=" + visible,
                    "DropShadow": "=DropShadow.Regular",
                    "Fill": WHITE,
                    "BorderColor": value("OutlineColor"),
                },
            )
        )
    return [launch, timer, *reversed(cards)]


add(
    "Toast",
    "Crea un evento local. Apila hasta tres avisos durante 5 segundos. Deshacer elimina el evento y × solo cierra el aviso.",
    *toast_template("Evento creado", "Reunión de equipo · 9:00"),
)
section = "Formularios"
add("Input", "Escribe texto.", field())
add("Password", "Escribe una contraseña de prueba.", field("Password", "Contraseña", "Password"))
add("Textarea", "Escribe varias líneas.", field("Notes", "Añade un comentario", "MultiLine", 112))
search = field("Search", "Buscar…")
search["props"]["Clear"] = "=true"
add("SearchInput", "Escribe y limpia la búsqueda.", search)
amount = field("Amount", "0.00")
amount["props"]["Format"] = "=TextFormat.Number"
add(
    "InputGroup",
    "Introduce un monto en soles.",
    row(
        "Amount",
        [
            child(box("Currency", [label("Unit", "S/", 14, MUTED, True)], 42, 32), "Center"),
            child(amount, "Center", 1),
        ],
        54,
    ),
)
email = field("Email", "nombre@empresa.com")
bad = "!IsBlank(txtSdEmail.Text) && !IsMatch(txtSdEmail.Text, Match.Email)"
email["props"]["BorderColor"] = "=If(" + bad + ", " + RED[1:] + ", " + EDGE[1:] + ")"
add(
    "Field",
    "Escribe un correo incorrecto y corrígelo.",
    box(
        "Field",
        [
            label("Caption", "Correo electrónico", bold=True),
            child(email),
            label(
                "Help",
                "=If(" + bad + ', "Correo no válido", "Usa tu correo de trabajo.")',
                12,
                "=If(" + bad + ", " + RED[1:] + ", " + MUTED[1:] + ")",
            ),
        ],
        128,
    ),
)
add(
    "NumberInput",
    "Incrementa o reduce la cantidad.",
    modern("NumberInput", "numSdCount", Min="=0", Max="=100", Step="=1", Default="=1"),
)
choices = dict(Items='=["Pendiente", "En curso", "Completado"]', ItemDisplayText="=ThisItem.Value")
add(
    "Select",
    "Elige un estado. Desplegable moderno con aspecto shadcn; NativeSelect conserva el menú que dibuja la plataforma.",
    modern("Dropdown", "drpSdState", Default='={Value: "Pendiente"}', **choices)
)
for multi in (False, True):
    add(
        "ComboboxMultiple" if multi else "Combobox",
        "Busca y selecciona opciones.",
        modern(
            "Combobox",
            "cmbSdState",
            InputTextPlaceholder='="Seleccionar estado"',
            SelectMultiple="=" + str(multi).lower(),
            IsSearchable="=true",
            **choices,
        ),
    )
CLEAR = "=RGBA(0,0,0,0)"


def checkbox(key, text, width=256):
    # Keep the native hit target, label and keyboard handling over the rounded surface.
    selected = "chkSd" + key + ".Value"
    # The native checkmark sits low and right of this 18 px box (Studio, 2026-12-18), so it is hidden and the mark
    # is drawn inside the box, centered. The box is behind the checkbox, so clicks still reach the checkbox.
    mark = p.svg_img(
        "imgSdTick" + key,
        icons.svg("check", 3).replace("currentColor", "#FFFFFF"),
        "(Parent.Width - Self.Width) / 2",
        "(Parent.Height - Self.Height) / 2",
        12,
        12,
        "",
    )
    mark["props"]["Visible"] = "=" + selected
    face = p.manual(
        "conSdTick",
        [mark],
        5,
        "(Parent.Height - Self.Height) / 2",
        18,
        18,
        fill=f"=If({selected}, {PRIMARY[1:]}, {WHITE[1:]})",
        r=4,
        border=f"=If({selected}, {PRIMARY[1:]}, {EDGE[1:]})",
    )
    check = ctl(
        "Classic/CheckBox",
        "chkSd" + key,
        "Parent.Height",
        "Parent.Width",
        X="=0",
        Y="=0",
        Text=text,
        CheckboxSize="=28",
        Color=INK,
        Size="=10.5",
        PaddingLeft="=0",
        PaddingTop="=0",
        PaddingBottom="=0",
        CheckboxBorderColor=CLEAR,
        CheckboxBackgroundFill=CLEAR,
        Fill=CLEAR,
        CheckmarkFill=CLEAR,
        HoverColor=INK,
        HoverFill="=RGBA(0,0,0,0.035)",
        PressedFill="=RGBA(0,0,0,0.07)",
        PressedColor=INK,
        FocusedBorderColor=MUTED,
        # The checkbox covers its whole row: a focus ring would be cut at the row edges; the hover tint shows focus.
        FocusedBorderThickness="=0",
        BorderThickness="=0",
    )
    return p.manual("conSdCheck", [face, check], w=width, h=40)


add("Checkbox", "Marca o desmarca la casilla.", checkbox("Opt", '="Recibir notificaciones"'))
add(
    "Switch",
    "Activa o desactiva las notificaciones.",
    ctl(
        "Classic/Toggle",
        "tglSdOpt",
        32,
        54,
        ShowLabel="=false",
        TrueFill=PRIMARY,
        FalseFill=EDGE,
        HandleFill=WHITE,
        TrueHoverFill=HOVER,
        FocusedBorderColor=MUTED,
        FocusedBorderThickness="=1",
        FalseHoverFill=MUTED,
        AccessibleLabel='="Notificaciones"',
    ),
)
add(
    "RadioGroup",
    "Selecciona una prioridad.",
    ctl(
        "Classic/Radio",
        "radSdPriority",
        52,
        308,
        Items='=["Baja","Media","Alta"]',
        Layout="=Layout.Horizontal",
        Size="=10.5",
        Color=INK,
        RadioSize="=22",
        BorderThickness="=0",
        PaddingTop="=0",
        PaddingBottom="=0",
        PaddingLeft="=2",
        PaddingRight="=2",
        HoverColor=PRIMARY,
        HoverFill=SOFT,
        FocusedBorderColor=MUTED,
        FocusedBorderThickness="=1",
        RadioBorderColor=MUTED,
        RadioSelectionFill=PRIMARY,
        **{"Items.Value": "=Value"},
    ),
)
add(
    "Slider",
    "Arrastra para cambiar el valor.",
    ctl(
        "Classic/Slider",
        "sldSdValue",
        40,
        340,
        Min="=0",
        Max="=100",
        Default="=45",
        HandleFill=PRIMARY,
        HandleSize="=18",
        RailThickness="=6",
        FocusedBorderColor=MUTED,
        FocusedBorderThickness="=1",
        HandleActiveFill=PRIMARY,
        HandleHoverFill=HOVER,
        ValueHoverFill=HOVER,
        RailHoverFill=EDGE,
        ValueFill=PRIMARY,
        RailFill=EDGE,
        ShowValue="=true",
    ),
)
add(
    "Rating",
    "Selecciona de una a cinco estrellas.",
    ctl("ModernRating", "rtgSdValue", 44, 200, Default="=3", Max="=5", Color=PRIMARY),
)
add("DatePicker", "Elige una fecha.", modern("DatePicker", "dteSdDay", DefaultDate="=Today()"))
add(
    "DateRangePicker",
    "El final queda limitado por la fecha inicial.",
    box(
        "Dates",
        [
            label("From", "Desde", bold=True),
            child(modern("DatePicker", "dteSdFrom", DefaultDate="=Today()")),
            label("Until", "Hasta", bold=True),
            child(
                modern(
                    "DatePicker",
                    "dteSdUntil",
                    StartDate="=dteSdFrom.SelectedDate",
                    DefaultDate="=DateAdd(dteSdFrom.SelectedDate, 7, TimeUnit.Days)",
                )
            ),
        ],
        180,
    ),
)
add(
    "FileUpload",
    "Adjunta y retira archivos locales. Sin almacenamiento. Acepta varios archivos; Attachment se limita a uno con su propio título.",
    ctl(
        "ModernAttachments",
        "attSdFiles",
        180,
        410,
        MaxAttachments="=5",
        DropZoneText='="Suelta aquí tus archivos"',
        NoAttachmentsText='="Sin archivos"',
        BorderColor=EDGE,
        BorderThickness="=1",
        Fill=WHITE,
        **p.radius(10),
    ),
)
add(
    "FormSection",
    "Rellena el nombre y el estado.",
    box(
        "Form",
        [
            label("Title", "Datos del proyecto", 18, bold=True),
            label("Name", "Nombre"),
            child(field("Name", "Proyecto")),
            label("Status", "Estado"),
            child(modern("Dropdown", "drpSdState", Default='={Value: "Pendiente"}', **choices)),
        ],
        260,
        400,
        pad=18,
        frame=True,
    ),
)


# Names for assistive technologies. App builders can override these in context.
accessible = {
    "ModernAvatar": "=User().FullName",
    "ModernSpinner": '="Cargando"',
    "ModernProgressBar": '="Progreso " & Text(Self.Value)',
    "Classic/Slider": '="Valor de 0 a 100"',
    "Classic/Radio": '="Prioridad"',
    "ModernNumberInput": '="Cantidad"',
    "ModernRating": '="Calificación de una a cinco estrellas"',
    "ModernDropdown": '="Estado"',
    "ModernCombobox": '="Buscar estado"',
    "ModernAttachments": '="Adjuntar archivos"',
    "AddMedia": '="Seleccionar imagen"',
    "ModernDatePicker": '="Fecha"',
    "ModernTabList": '="Secciones"',
}
gallery_labels = {
    "Accordion": "Preguntas frecuentes",
    "AccordionMultiple": "Preguntas frecuentes",
    "Collapsible": "Información del pedido",
    "QuestionnaireMultiple": "Áreas de mejora",
    "DataTable": "Proyectos",
    "Table": "Proyectos",
    "FilterPanel": "Resultados",
    "FilterBar": "Resultados",
    "Timeline": "Historial",
    "Command": "Acciones",
    "AvatarGroup": "Equipo",
    "Sidebar": "Navegación",
}


anchored_names = {"DropdownMenu", "Popover", "DropdownMenuRow", "HoverCard", "SplitButtonJoined", "DateFilter"}


def resolve_variant(name, variant):
    name = patterns.aliases.get(name, name)
    if not variant or variant == "default":
        return name
    try:
        return variants[name][variant]
    except KeyError:
        raise ValueError(
            f"Unknown variant {variant!r} for {name}. Options: {list(variants.get(name, {}))}"
        ) from None


def design(**defaults):
    """Reusable component factory. Local tokens override the shared defaults."""

    def make(name, instance, *, theme=None, **options):
        return component(name, instance, theme={**defaults, **(theme or {})}, **options)

    return make


# A named formula or token (varTheme.Radius.M), a call (If(...)) or arithmetic that starts with one.
RADIUS_FORMULA = re.compile(r"=?\s*[A-Za-z_]\w*(\.[A-Za-z_]\w*)*\s*(\(.*\)|[-+*/].*)?\s*", re.S)


def valid_radius(value):
    if isinstance(value, str):
        return bool(RADIUS_FORMULA.fullmatch(value))
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def prepare_theme(theme):
    palette = {}
    for key, val in theme.items():
        if key in ("radius", "panelRadius", "font", "onPrimary", "onDanger"):
            continue
        if key not in colors:
            raise KeyError(key)
        if val.startswith("#") and not re.fullmatch("#[0-9a-fA-F]{6}", val):
            raise ValueError("Expected #RRGGBB")
        palette[colors[key][1:]] = p.rgba(val)[1:] if val.startswith("#") else val.lstrip("=")
    for key in ("radius", "panelRadius"):
        if key in theme and not valid_radius(theme[key]):
            raise ValueError(key + " must be a nonnegative integer or a formula such as varTheme.Radius.M")
    return palette


def apply_styles(kind, props, theme, background):
    if "font" in theme and "Font" in catalog[kind]["properties"]:
        props["Font"] = "=" + theme["font"].lstrip("=")
    radius = "panelRadius" if kind == "GroupContainer" else "radius"
    if radius in theme and kind != "ModernAvatar":
        for key, v in list(props.items()):
            if key.startswith("Radius") and v in ("=6", "=7", "=8", "=10", "=12", "=14"):
                props[key] = "=" + str(theme[radius]).lstrip("= ")
    if background in (PRIMARY, RED, success, info, warning):
        token = "onDanger" if background == RED else "onPrimary"
        color = theme.get(token, WHITE)
        color = p.rgba(color) if color.startswith("#") else "=" + color.lstrip("=")
        for key in ("Color", "HoverColor", "PressedColor"):
            if props.get(key) == WHITE:
                props[key] = color


def interaction_style(node):
    """Give galleries and actions a visible keyboard focus indicator."""
    if node["control"].split("@")[0] in ("Gallery", "Classic/Button") and not node.get("focus_role"):
        props = node["props"]
        props.update(FocusedBorderThickness="=1", TabIndex="=0")
        props.setdefault("FocusedBorderColor", MUTED)
    return node


def component(
    name,
    instance,
    *,
    variant=None,
    size=None,
    text=None,
    action=None,
    width=None,
    height=None,
    theme=None,
    overrides=None,
    layout=False,
    versions=None,
    data=None,
    path=None,
):
    """Return [main, *screen_layers]. Overrides use template names before scoping. data replaces sample tables.
    path names the containers around an anchored trigger, from the screen down, so its popover opens under it."""
    if not re.fullmatch("[A-Z][a-zA-Z0-9]*", instance):
        raise ValueError("Use a unique PascalCase instance, e.g. OrdersSave")
    name = resolve_variant(name, variant)
    if versions is not None and name != "WhatsNew":
        raise ValueError("versions requires WhatsNew")
    tables = boards.samples.get(name, {})
    unknown = sorted(set(data or {}) - set(tables))
    if unknown:
        raise KeyError(f"{name} has no sample table {unknown}. Options: {sorted(tables)}")
    # A sample table can hold another one (the facts of the open record read the records): the longest goes first.
    swaps = {tables[key]: data[key].lstrip("= ") for key in sorted(data or {}, key=lambda k: -len(tables[k]))}
    nodes = deepcopy(library[name][2])
    main = nodes[0]
    props = main["props"]
    if size:
        if size not in ("sm", "md", "lg") or main["control"].split("@")[0] not in (
            "Classic/Button",
            "Classic/TextInput",
            "ModernDropdown",
            "ModernCombobox",
        ):
            raise ValueError("size requires sm, md or lg on a button or single-line input")
        if props.get("Mode") == "=TextMode.MultiLine":
            raise ValueError("Use height for multiline fields")
        height = height if height is not None else {"sm": 32, "md": 36, "lg": 44}[size]
        if name == "ButtonIcon" and width is None:
            width = height
    literal_edits = {}
    if text is not None or action is not None:
        if not main["control"].startswith("Classic/Button@"):
            raise ValueError("text and action require a button root")
        if text is not None:
            literal_edits["Text"] = '="' + text.replace('"', '""') + '"'
        if action is not None:
            literal_edits["OnSelect"] = "=" + action.lstrip("=")
    if width is not None:
        props["Width"] = "=" + str(width)
    if height is not None:
        props["Height"] = "=" + str(height)
    if path and name not in anchored_names:
        raise ValueError(f"{name} opens no popover: path is only for {', '.join(sorted(anchored_names))}")
    if layout and name in anchored_names and not path:
        raise ValueError(
            "Place anchored triggers directly on the screen, or give path: the containers from the screen down to the trigger"
        )
    if name in (
        "Sidebar",
        "SidebarCollapsible",
        "NavigationMenu",
        "NavigationMenuDropdown",
        *patterns.shells,
    ):
        if layout:
            child(main, "Stretch")
    elif layout:
        props["Width"] = "=Min(" + props["Width"][1:] + ", Parent.Width - 4)"
        child(main, "Center")
    else:
        if not props["Width"].endswith("Parent.Width - 32)"):
            props["Width"] = "=Min(" + props["Width"][1:] + ", Parent.Width - 32)"
        props.setdefault("X", "=(Parent.Width - Self.Width) / 2")
        props.setdefault("Y", "=Max(8, (Parent.Height - Self.Height) / 2)")
    theme = theme or {}
    palette = prepare_theme(theme)
    if name in boards.samples and "muted" in theme:
        palette[SUBTLE[1:]] = palette[MUTED[1:]]
    if not theme and name in {"UserMenu", "Sidebar", "SidebarCollapsible", "NavigationMenu",
                              "NavigationMenuDropdown", *patterns.shells}:
        # Standalone examples own the switch. App adapters bind the application's theme.
        dark = dict(ink="FAFAFA", surface="171717", soft="303030", muted="BDBDBD",
                    edge="474747", primary="166534", hover="14532D", danger="F87171")
        palette = {colors[k][1:]: f"If(var{instance}DarkMode, {p.rgba(v)[1:]}, {colors[k][1:]})"
                   for k, v in dark.items()}
        palette[MUTED[1:]] = f"If(var{instance}DarkMode, {p.rgba('BDBDBD')[1:]}, {p.rgba('555555')[1:]})"
    pending = dict(overrides or {})
    pending[main["name"]] = {**literal_edits, **pending.get(main["name"], {})}

    def bind(n, background=None):
        if versions is not None:
            for key, value in n["props"].items():
                n["props"][key] = value.replace(NEWS_SAMPLE, versions.lstrip("="))
        for sample_table, source in swaps.items():
            for key, value in n["props"].items():
                n["props"][key] = value.replace(sample_table, source)
        kind = n["control"].split("@")[0]
        props = n["props"]
        if kind in accessible:
            props.setdefault("AccessibleLabel", accessible[kind])
        if kind == "ModernDatePicker" and name == "DateRangePicker":
            props["AccessibleLabel"] = '="Fecha inicial"' if n["name"].endswith("From") else '="Fecha final"'
        if kind == "ModernText":
            props.setdefault("AccessibleLabel", "=Self.Text")
        if kind == "Gallery":
            own = props.get("AccessibleLabel") if name in boards.samples else None
            props["AccessibleLabel"] = own or '="' + gallery_labels.get(name, "Opciones") + '"'
        interaction_style(n)
        if kind == "Classic/Button":
            if n["name"].endswith("Outside"):
                props.setdefault("Tooltip", '="Cerrar sin guardar"')
        background = props.get("Fill", background)
        foreground = {
            key
            for key in ("Color", "HoverColor", "PressedColor")
            if background in (PRIMARY, RED, success, warning, info) and props.get(key) == WHITE
        }
        apply_styles(kind, props, theme, background)
        edits = pending.pop(n["name"], {})

        def scope(v):
            return re.sub(r"\b([a-z]+)Sd(?=[A-Z])", lambda m: m[1] + instance, v)

        n["name"] = scope(n["name"])
        for key, v in n["props"].items():
            v = scope(v)
            if palette and key not in foreground:
                v = re.sub(r"RGBA\(\d+, \d+, \d+, 1\)", lambda m: palette.get(m[0], m[0]), v)
            if not theme and palette and key == "Image" and "stroke='#262626'" in v:
                v = f'=If(var{instance}DarkMode, {v[1:].replace("#262626","#FAFAFA")}, {v[1:]})'
            if not theme and palette and key == "FocusedBorderColor" and kind == "Classic/TextInput":
                v = "=" + palette[MUTED[1:]]
            n["props"][key] = v
        for key, v in edits.items():
            if not v.startswith("="):
                raise ValueError("Expected Power Fx starting with =")
            n["props"][key] = v
        for c in n["children"]:
            bind(c, background)

    # Apply instance sizing and actions to a standalone button before adding its SVG.
    if "vector" in main:
        nodes[0] = vector_button(main, **main.pop("vector"))
    for n in nodes:
        bind(n)
    if pending:
        raise KeyError(list(pending))
    if path:
        # The popover lives in a screen-level layer, where the X and Y of a nested trigger count from its own parent.
        trigger = nodes[0]["name"]

        def place(n):
            for key, v in n["props"].items():
                n["props"][key] = re.sub(rf"\b{trigger}\.([XY])\b", lambda m: "(" + " + ".join(f"{c}.{m[1]}" for c in [*path, trigger]) + ")", v)
            for c in n["children"]:
                place(c)

        for n in nodes[1:]:
            place(n)

    # Mark every control as built by this library: pa_build.write_screens lists the marks in the app's
    # components manifest, and validate.py checks interactive controls against it.
    def tag(n):
        n["lib"] = name
        for c in n["children"]:
            tag(c)

    for n in nodes:
        tag(n)
    return nodes


def emit(nodes):
    return "\n".join(line for n in nodes for line in p._emit(n, 0)) + "\n"


section = "Navegación e interacción"


def toggle():
    b = btn(
        "Toggle",
        '=If(varSdPinned, "Fijado", "Fijar")',
        "Set(varSdPinned, !Coalesce(varSdPinned, false))",
        104,
        "outline",
    )
    b["props"].update(Fill="=If(varSdPinned, " + EDGE[1:] + ", " + WHITE[1:] + ")")
    return b


add("Toggle", "Pulsa dos veces para alternar.", toggle())
tip = btn("Help", "Más información", 'Notify("Solo el propietario puede editar.")', 184, "outline")
tip["props"]["Tooltip"] = '="Solo el propietario puede editar."'
add("Tooltip", "Pasa el cursor o pulsa para leer la ayuda.", tip)
add(
    "Breadcrumb",
    "Pulsa una ruta anterior.",
    row(
        "Path",
        [
            child(btn("Home", "Inicio", 'Notify("Inicio")', 62, "ghost"), "Center"),
            child(box("Slash", [label("Sep", "/", 14, MUTED)], 36, 12), "Center"),
            child(btn("Projects", "Proyectos", 'Notify("Proyectos")', 84, "ghost"), "Center"),
            child(box("Current", [label("Current", "/   Sitio web", 14, bold=True)], 36, 102), "Center"),
        ],
        w=326,
        gap=3,
    ),
)


def tabs(names):
    return ctl(
        "ModernTabList",
        "tabSdSections",
        48,
        380,
        Items="=" + json.dumps(names, ensure_ascii=False),
        Default='={Value: "' + names[0] + '"}',
        ItemDisplayText="=ThisItem.Value",
        Appearance="=TabListAppearance.Transparent",
        Color=INK,
        BasePaletteColor=PRIMARY,
    )


add(
    "Tabs",
    "Cambia de pestaña y revisa el contenido.",
    box(
        "Tabs",
        [
            child(tabs(["Resumen", "Tareas", "Archivos"])),
            child(strip("Line", 320, 1)),
            label(
                "Panel",
                '=Switch(tabSdSections.Selected.Value, "Tareas", "3 tareas pendientes", "Archivos", "2 documentos", "Proyecto en curso")',
            ),
        ],
        124,
        410,
    ),
)
add("TabsSegmented", "Alterna la escala del informe.", tabs(["Día", "Semana", "Mes"]))


def entries(titles):
    return (
        "=Table("
        + ", ".join("{Idx: " + str(i) + ', Title: "' + s + '"}' for i, s in enumerate(titles, 1))
        + ")"
    )


def menu(data, action, h=132, key="Menu", show=False):
    b = btn("Item", "=ThisItem.Title", action, "Parent.TemplateWidth - " + ("24" if show else "8"), "ghost")
    b["props"].update(X="=4", Y="=4", Align="=Align.Left", PaddingLeft="=12")
    g = p.gallery("galSd" + key, data, 44, None, None, 320, h, [b])
    g["props"]["ShowScrollbar"] = "=" + str(show).lower()
    return g


nav = entries(["Inicio", "Proyectos", "Equipo", "Configuración"])
# The icon and caption sit behind one keyboard-accessible hit target.
# Navigation glyphs are Lucide library icons (icons.py): the key names the icon.
paths = {
    "Check": "check",
    "Brand": "layers",
    "Panel": "panel-left",
    "Home": "house",
    "Folder": "folder",
    "Team": "users",
    "Chart": "chart-column",
    "Book": "book-open",
    "Settings": "settings-2",
    "Bell": "bell",
    "More": "chevrons-up-down",
    "Down": "chevron-down",
    "Right": "chevron-right",
    "Menu": "menu",
}


def glyph(key, symbol, x, size=18, color="#262626"):
    svg = icons.svg(paths[symbol], 1.8).replace("currentColor", color)
    return p.svg_img("imgSd" + key, svg, x, "(Parent.Height - Self.Height) / 2", size, size, "")


def tap(key, tip, action):
    target = p.overlay_button(
        "btnSd" + key,
        2,
        2,
        "Parent.Width - 4",
        "Parent.Height - 4",
        action,
        "=RGBA(100,100,100,0.09)",
        "=RGBA(100,100,100,0.16)",
        7,
        tip,
    )
    target["props"].update(
        FocusedBorderThickness="=1",
        FocusedBorderColor=MUTED,
        Text=target["props"]["Tooltip"],
        PressedColor=CLEAR,
    )
    return target


def icon_action(key, symbol, tip, action):
    return child(
        p.manual(
            "conSd" + key,
            [glyph(key, symbol, "(Parent.Width - Self.Width) / 2", 20), tap(key, tip, action)],
            w=40,
            h=40,
        ),
        "Center",
    )


def mark(key):
    return p.manual(
        "conSd" + key,
        [glyph(key, "Brand", 6, 20, "white")],
        8,
        "(Parent.Height - Self.Height) / 2",
        32,
        32,
        fill="#171717",
        r=9,
    )


def side_identity(profile=False, switcher=False):
    """Profile row (opens the user menu) or brand row. The brand row (logo, app title, subtitle) is
    decorative by default: no button, no chevron. switcher=True adds the workspace menu when requested."""
    key = "Profile" if profile else "Workspace"
    title = "=User().FullName" if profile else '=Coalesce(varSdSpace, "Acme Inc")'
    detail = '="Usuario"' if profile else "Enterprise"
    photo = (
        p.label_mid("lblSdAvatar", '=With({avName: Trim(User().FullName)}, Upper(Left(avName, 1) & If(IsBlank(Find(" ", avName)), "", Mid(avName, Find(" ", avName) + 1, 1))))', 8, 12, 32, 32, 12, INK, "Semibold", "Center", fill=SOFT, r=16)
        if profile
        else mark("Logo")
    )
    kids = [photo]
    for suffix, value, y, color, bold in [
        ("Title", title, 7, INK, "Semibold"),
        ("Detail", detail, 30, MUTED, "Normal"),
    ]:
        kids.append(
            p.text(
                "lblSd" + key + suffix,
                value,
                50,
                y,
                "Max(1, Parent.Width - 80)",
                14 if y == 7 else 12,
                color,
                bold,
                extra={
                    "Visible": "=Parent.Width > 80",
                    "AutoHeight": "=false",
                    # One line needs 1.5 x Size: 22 px for the 14 px title, 20 px for the 12 px detail.
                    "Height": "=22" if y == 7 else "=20",
                    "Wrap": "=false",
                },
            )
        )
    if profile or switcher:
        arrow = glyph(key, "More", "Parent.Width - 24", 16, "#737373")
        arrow["props"]["Visible"] = "=Parent.Width > 80"
        target = tap(
            key,
            "Menú de perfil" if profile else "Cambiar espacio",
            f'Set(varSdCompact, false); Set(varSdPopup, If(varSdPopup = "{key}", Blank(), "{key}"))',
        )
        if not profile:
            p.brand_action(target, "workspace switcher requested")
        kids.extend([arrow, target])
    if profile:
        kids[-1]["props"].update(p.radius(8))
    return child(p.manual("conSd" + key, kids, h=56, r=8 if profile else 0))


def account_panel(close):
    """Same profile content for sidebar, top navigation and standalone UserMenu."""
    modes = []
    for key, caption, selected in [("Light", "Claro", "!varSdDarkMode"), ("Dark", "Oscuro", "varSdDarkMode")]:
        value = "true" if key == "Dark" else "false"
        option = btn(key, caption, f"Set(varSdDarkMode, {value})", 92, "ghost")
        option["props"].update(Fill=f"=If({selected}, {SOFT[1:]}, {CLEAR[1:]})")
        modes.append(child(option, "Center", 1))
    leave = btn("SignOut", "Salir de la app", close + "; Exit()", 180, "ghost")
    leave["props"]["Color"] = RED
    card = box("ProfileOptions", [
        label("MeName", "=User().FullName", 14, bold=True),
        label("MeMail", "=User().Email", 12, MUTED),
        child(strip("ProfileSep", 180, 1, r=0)),
        label("MeTheme", "Tema", 12, MUTED),
        child(box("Theme", modes, 40, axis="H", gap=4)),
        child(leave),
    ], 208, 272, gap=8, pad=12, frame=True)
    card["props"].update(LayoutOverflowY="=LayoutOverflow.Scroll", LayoutJustifyContent="=LayoutJustifyContent.Start")
    return card


def account_target(action):
    target = side_identity(True)
    target["children"][-1]["props"]["OnSelect"] = "=" + action
    target["props"].update(Width="=208", AlignInContainer="=AlignInContainer.Center")
    return target


def side_link(key, title, subitems=()):
    opened = f'varSdGroup = "{key}"'
    action = f'Set(varSdPopup, Blank()); Set(varSdDestination, "{title}")'
    if subitems:
        action = f'Set(varSdPopup, Blank()); Set(varSdGroup, If({opened} && !varSdCompact, Blank(), "{key}")); Set(varSdCompact, false)'
    icon = glyph(key, key, "If(Parent.Width < 80, (Parent.Width - Self.Width) / 2, 12)")
    kids = [
        icon,
        p.text(
            "lblSd" + key,
            title,
            40,
            0,
            "Max(1, Parent.Width - 68)",
            14,
            INK,
            "Semibold",
            # The label takes the row height and Studio centers the line on the icon's axis; a Y formula from
            # Self.Size left the text above the icon (Sidebar "Inicio", 2026-12-18).
            extra={
                "Visible": "=Parent.Width > 80",
                "AutoHeight": "=false",
                "Height": "=Parent.Height",
                "VerticalAlign": "=VerticalAlign.Middle",
                "Wrap": "=false",
            },
        ),
    ]
    if subitems:
        for suffix, when in [("Right", "!(" + opened + ")"), ("Down", opened)]:
            arrow = glyph(key + suffix, suffix, "Parent.Width - 26", 16)
            arrow["props"]["Visible"] = "=Parent.Width > 80 && " + when
            kids.append(arrow)
    kids.append(tap(key, title, action))
    active = f'Coalesce(varSdDestination, "Inicio") = "{title}"'
    result = [child(p.manual("conSd" + key, kids, h=38, fill=f"=If({active}, {SOFT[1:]}, {CLEAR[1:]})", r=7))]
    if subitems:
        rows = []
        for i, text in enumerate(subitems):
            b = btn(
                "Sub" + key + str(i),
                text,
                f'Set(varSdDestination, "{text}"); Set(varSdPopup, Blank())',
                170,
                "ghost",
                32,
            )
            b["props"].update(
                Align="=Align.Left",
                PaddingLeft="=10",
                FontWeight="=FontWeight.Normal",
                Fill=f'=If(varSdDestination = "{text}", {SOFT[1:]}, {CLEAR[1:]})',
            )
            rows.append(child(b))
        height = 36 * len(rows)
        line = child(strip("Rail" + key, 1, height, EDGE, 0))
        # 2 px of padding keeps each button's focus ring whole (Studio cuts it at the container edge).
        branch = child(box("Branch" + key, rows, height, pad=2, gap=2), flex=1)
        sub = row(
            "Children" + key,
            [line, branch],
            height,
            pad=0,
            gap=10,
            extra={"PaddingLeft": "=20", "PaddingRight": "=4", "Visible": f"=!varSdCompact && {opened}"},
        )
        result.append(child(sub))
    return result


def sidebar(compact=False, switcher=False):
    """Sidebar. The brand row is decorative; switcher=True turns it into a workspace menu (only on request)."""
    toggle = icon_action(
        "Collapse",
        "Panel",
        '=If(varSdCompact, "Expandir barra", "Contraer barra")',
        "Set(varSdPopup, Blank()); Set(varSdCompact, !Coalesce(varSdCompact, false))",
    )
    header = side_identity(switcher=switcher)
    header["props"].update(
        Visible="=!varSdCompact", FillPortions="=1", AlignInContainer="=AlignInContainer.Center"
    )
    top = child(row("Head", [header, toggle], 60, gap=0, pad=0))
    mini = side_identity()
    mini["name"] = "conSdMini"
    mini["children"] = [mark("MiniLogo")]
    if switcher:
        mini_tap = tap("MiniSpace", "Cambiar espacio", 'Set(varSdCompact, false); Set(varSdPopup, "Workspace")')
        p.brand_action(mini_tap, "workspace switcher requested")
        mini["children"].append(mini_tap)
    mini["props"].update(Visible="=varSdCompact", Height="=48")
    links = []
    for key, title, items in [
        (
            "Main",
            "Plataforma",
            [
                ("Home", "Inicio", ()),
                ("Folder", "Proyectos", ("Recientes", "Favoritos", "Archivados")),
                ("Team", "Equipo", ("Miembros", "Invitaciones")),
                ("Chart", "Informes", ()),
            ],
        ),
        (
            "Tools",
            "Recursos",
            [("Book", "Documentación", ("Guías", "Referencias")), ("Settings", "Ajustes", ())],
        ),
    ]:
        heading = label(key, title, 12, MUTED, True)
        heading["props"].update(
            Visible="=!varSdCompact", PaddingLeft="=12", PaddingTop="=10", PaddingBottom="=4"
        )
        links.append(heading)
        for item in items:
            links.extend(side_link(*item))
    middle = child(
        box(
            "Sections",
            links,
            400,
            pad=0,
            gap=2,
            extra={
                "LayoutJustifyContent": "=LayoutJustifyContent.Start",
                "LayoutOverflowY": "=LayoutOverflow.Scroll",
                "PaddingRight": "=6",
            },
        ),
        flex=1,
    )
    children = [top, mini]
    for key, items, variable in [("Workspace", ["Acme Inc", "Estudio Norte"], "Space")] if switcher else []:
        options = []
        for i, t in enumerate(items):
            opt = btn(
                key + str(i), t, f'Set(varSd{variable}, "{t}"); Set(varSdPopup, Blank())', 180, "ghost", 32
            )
            opt["props"].update(Align="=Align.Left", PaddingLeft="=10")
            options.append(child(opt))
        children.append(
            child(
                box(
                    key + "Options",
                    options,
                    80,
                    pad=6,
                    gap=2,
                    frame=True,
                    extra={"Visible": f'=varSdPopup = "{key}"'},
                )
            )
        )
    account = account_panel("Set(varSdPopup, Blank())")
    account["props"].update(Visible='=varSdPopup = "Profile"', Height="=Min(208, Max(120, Parent.Height - 152))")
    children.extend([middle, child(account), side_identity(True)])
    width = 248 if compact else 280
    return p.auto(
        "conSdSidebar",
        children,
        "V",
        4,
        x=0,
        y=0,
        w=f"If(varSdCompact, 72, Min({width}, Parent.Width))",
        h="Parent.Height",
        pad=(10, 10, 10, 10),
        align="Stretch",
        fill=WHITE,
        border=EDGE,
    )


def navigation():
    groups = {
        "Proyectos": ["Recientes", "Favoritos", "Archivados"],
        "Equipo": ["Miembros", "Invitaciones", "Permisos"],
        "Avisos": ["Nuevo comentario", "Informe disponible", "Invitación recibida"],
        "Menú": ["Inicio", "Proyectos", "Equipo", "Documentación"],
    }
    narrow = "conSdHeader.Width < 1060"
    brand = child(
        p.manual(
            "conSdBrand",
            [
                mark("BrandIcon"),
                p.text(
                    "lblSdBrand",
                    "Acme Inc",
                    50,
                    12,
                    100,
                    16,
                    INK,
                    "Semibold",
                    extra={"Visible": "=Parent.Width > 90"},
                ),
            ],
            w=f"If({narrow}, 48, 146)",
            h=46,
        ),
        "Center",
    )

    def show(title):
        return f'Set(varSdMenu, If(varSdMenu = "{title}", Blank(), "{title}"))'

    burger = icon_action("Mobile", "Menu", "Menú", show("Menú"))
    burger["props"]["Visible"] = "=" + narrow
    items = [brand, burger]
    for key, t, w in [
        ("Home", "Inicio", 72),
        ("Projects", "Proyectos", 120),
        ("Team", "Equipo", 94),
        ("Docs", "Documentación", 138),
    ]:
        action = show(t) if t in groups else f'Set(varSdMenu, Blank()); Set(varSdDestination, "{t}")'
        inside = [p.text("lblSd" + key, t, 10, 10, w - 14, 14, INK, "Semibold")]
        if t in groups:
            inside.append(glyph(key, "Down", "Parent.Width - 26", 15))
        inside.append(tap(key, t, action))
        items.append(
            child(
                p.manual(
                    "conSd" + key,
                    inside,
                    w=w,
                    h=40,
                    r=7,
                    fill=f'=If(varSdMenu = "{t}" || varSdDestination = "{t}", {SOFT[1:]}, {CLEAR[1:]})',
                    extra={"Visible": "=! (" + narrow + ")"},
                ),
                "Center",
            )
        )
    items += [
        child(strip("Space", 4, 1, CLEAR), "Center", 1),
        icon_action("Bell", "Bell", "Notificaciones", show("Avisos")),
        child(
            btn(
                "Create",
                '=If(conSdHeader.Width < 420, "Crear", "Nuevo proyecto")',
                'Set(varSdMenu, Blank()); Set(varSdDestination, "Nuevo proyecto")',
                "If(conSdHeader.Width < 420, 70, 144)",
            ),
            "Center",
        ),
    ]
    account = account_target(show("Perfil"))
    account["props"].update(Width="=If(conSdHeader.Width < 640, 76, 208)")
    items[-1]["props"]["Visible"] = "=conSdHeader.Width >= 460"
    items[-1]["props"]["FocusedBorderColor"] = "=RGBA(255,255,255,1)"
    items.append(account)
    header = p.auto(
        "conSdHeader",
        items,
        "H",
        4,
        x=0,
        y=0,
        w="Parent.Width",
        h=68,
        pad=(6, 14, 6, 14),
        align="Center",
        fill=WHITE,
        border=EDGE,
    )
    data = (
        "=Switch(varSdMenu, "
        + ", ".join(f'"{key}", ' + entries(titles)[1:] for key, titles in groups.items())
        + ")"
    )
    action = 'If(varSdMenu = "Menú" && (ThisItem.Title = "Proyectos" || ThisItem.Title = "Equipo"), Set(varSdMenu, ThisItem.Title), Set(varSdDestination, ThisItem.Title); Set(varSdMenu, Blank()))'
    options = menu(data, action, 176)
    options["props"]["Height"] = '=If(varSdMenu = "Menú", 176, 132)'
    panel = box(
        "Options",
        [child(options)],
        'If(varSdMenu = "Menú", 192, 148)',
        248,
        pad=8,
        frame=True,
        extra={"DropShadow": "=DropShadow.Regular"},
    )
    panel["props"].update(
        X='=Max(4, Min(Parent.Width - Self.Width - 4, conSdHeader.X + If(conSdHeader.Width < 1060, 12, Switch(varSdMenu, "Proyectos", conSdProjects.X, "Equipo", conSdTeam.X, conSdBell.X + 40 - Self.Width))))',
        Y="=conSdHeader.Y + conSdHeader.Height + 4",
        Visible='=!IsBlank(varSdMenu) && varSdMenu <> "Perfil"',
    )
    outside = p.overlay_button(
        "btnSdOutside",
        "conSdHeader.X",
        "conSdHeader.Y + conSdHeader.Height",
        "conSdHeader.Width",
        "Max(0, Parent.Height - Self.Y)",
        "Set(varSdMenu, Blank())",
        CLEAR,
        tip="Cerrar menú",
    )
    outside["props"]["Visible"] = "=!IsBlank(varSdMenu)"
    profile = account_panel("Set(varSdMenu, Blank())")
    profile["props"].update(Visible='=varSdMenu = "Perfil"', X="=Parent.Width-Self.Width-12",
                            Y="=conSdHeader.Y+conSdHeader.Height+4", Width="=Min(272,Parent.Width-24)",
                            Height="=Min(208,Max(80,Parent.Height-Self.Y-8))", DropShadow="=DropShadow.Regular")
    return header, outside, panel, profile


add("Sidebar", "Muestra la marca, despliega proyectos y abre tu perfil.", sidebar())
add(
    "ScrollArea",
    "Desplázate por las ocho opciones.",
    box(
        "Scroll",
        [
            child(
                menu(
                    entries(
                        [
                            "Resumen",
                            "Equipo",
                            "Tareas",
                            "Documentos",
                            "Actividad",
                            "Calendario",
                            "Informes",
                            "Ayuda",
                        ]
                    ),
                    "Notify(ThisItem.Title)",
                    176,
                    show=True,
                )
            )
        ],
        200,
        320,
        pad=8,
        frame=True,
    ),
)
add(
    "NavigationMenu",
    "Barra superior con logo, enlaces, submenús, notificaciones y acción principal.",
    *navigation(),
)
toggle_many = "=With({id: ThisItem.Idx}, If(id in colSdExpanded.Idx, RemoveIf(colSdExpanded, Idx = id), Collect(colSdExpanded, {Idx: id})))"


def expand_many(node):
    for key, formula in node["props"].items():
        node["props"][key] = formula.replace(
            "Coalesce(varSdSection, 0) = ThisItem.Idx", "ThisItem.Idx in colSdExpanded.Idx"
        )
    if node["name"] == "btnSdQuestion":
        node["props"]["OnSelect"] = toggle_many
    for sub in node["children"]:
        expand_many(sub)


fold = btn(
    "Expand",
    "=ThisItem.Question",
    "",
    "Parent.Width - 4",
    "ghost",
    40,
)
fold["props"].update(X="=2", Y="=2", Align="=Align.Left", PaddingLeft="=8", OnSelect=toggle_many)
fold = vector_button(
    fold, "plus", x=6, size=16, alternate="minus", when="ThisItem.Idx in colSdExpanded.Idx", PaddingLeft="=28"
)
details = label("Details", "=ThisItem.Answer", 14, MUTED)
# Reserve answer space even on the first expansion, before Studio measures a hidden label.
details["props"].update(
    Visible="=ThisItem.Idx in colSdExpanded.Idx",
    AutoHeight="=false",
    Height="=24",
    PaddingLeft="=31",
    VerticalAlign="=VerticalAlign.Middle",
)
# The next header owns the rule so expanded answers keep their bottom spacing.
fold_rule = strip("Divider", "Parent.Width", 1, r=0)
fold_rule["props"].update(X="=0", Y="=0", Visible="=ThisItem.Idx > 1")
fold_body = p.auto(
    "conSdBody",
    [p.manual("conSdHead", [fold, fold_rule], h=44, fp=0), details],
    "V",
    x=0,
    y=0,
    w="galSdSections.Width",
    h="If(ThisItem.Idx in colSdExpanded.Idx, 74, 44)",
    align="Stretch",
    justify="Start",
)
sections = p.gallery(
    "galSdSections",
    '=Table({Idx: 1, Question: "Detalles del pedido", Answer: "Pedido 1042 · 3 artículos"}, {Idx: 2, Question: "Entrega", Answer: "Mañana de 9 a 12 h"}, {Idx: 3, Question: "Pago", Answer: "Tarjeta · Pago confirmado"})',
    44,
    None,
    None,
    360,
    "132 + 30 * CountRows(colSdExpanded)",
    [fold_body],
    variant="VariableHeight",
)
add(
    "Collapsible",
    "Abre y cierra pedido, entrega y pago de forma independiente.",
    box("Fold", [child(sections)], "galSdSections.Height + 20", 396, pad=10, frame=True),
)


def accordion(questions):
    data = (
        "=Table("
        + ", ".join(f'{{Idx: {i}, Question: "{q}", Answer: "{a}"}}' for i, (q, a) in enumerate(questions, 1))
        + ")"
    )
    active = "Coalesce(varSdSection, 0) = ThisItem.Idx"
    toggle = btn(
        "Question",
        "=ThisItem.Question",
        f"Set(varSdSection, If({active}, 0, ThisItem.Idx))",
        "Parent.Width - 4",
        "ghost",
        40,
    )
    toggle["props"].update(
        X="=2",
        Y="=2",
        Align="=Align.Left",
        PaddingLeft="=2",
        PaddingRight="=30",
        Fill="=RGBA(0,0,0,0)",
        HoverFill="=RGBA(0,0,0,0.035)",
        # The arrow sits under this button: an opaque press hid it (1.00:1), a tint keeps it visible.
        PressedFill="=RGBA(0,0,0,0.07)",
    )
    # A single path rotated about its center keeps both states optically identical.
    chevron = (
        '="data:image/svg+xml;utf8," & EncodeUrl("'
        + icons.svg("chevron-down", 1.5)
        .replace("currentColor", "#737373")
        .replace("'/>", f"' transform='rotate(\" & If({active}, \"180\", \"0\") & \" 12 12)'/>", 1)
        + '")'
    )
    arrow = p.image(
        "imgSdArrow",
        chevron,
        "Parent.Width - 26",
        "(Parent.Height - Self.Height) / 2",
        20,
        20,
        f'=If({active}, "Contraer", "Expandir")',
    )
    head = p.manual("conSdHead", [arrow, toggle], h=44, fp=0)
    detail = label("Answer", "=ThisItem.Answer", 14, MUTED)
    detail["props"]["Visible"] = "=" + active
    rule = child(strip("Divider", 300, 1, r=0))
    body = p.auto(
        "conSdBody",
        [head, detail, rule],
        "V",
        x=0,
        y=0,
        w="galSdFaq.Width",
        h="If(" + active + ", 49 + lblSdAnswer.Height, 45)",
        align="Stretch",
        justify="Start",
    )
    return p.gallery(
        "galSdFaq", data, 45, None, None, 384, 45 * len(questions) + 106, [body], variant="VariableHeight"
    )


add(
    "Accordion",
    "Alterna las tres preguntas y cierra la sección activa.",
    accordion(
        [
            ("¿Cómo cambio mi contraseña?", "En tu perfil, abre Seguridad y selecciona Cambiar contraseña."),
            ("¿Cómo actualizo mis datos?", "Abre tu perfil, edita tus datos y pulsa Guardar."),
            ("¿Dónde veo mis pedidos?", "En Mis pedidos puedes revisar el estado de cada envío."),
        ]
    ),
)


def arrow_button(button, right):
    props = button["props"]
    ref = button["name"]
    angle = 0 if right else 180
    stroke = f'" & If({ref}.DisplayMode = DisplayMode.Disabled, "#a3a3a3", "#171717") & "'
    icon = (
        '="data:image/svg+xml;utf8," & EncodeUrl("'
        + icons.svg("chevron-right", 1.7)
        .replace("currentColor", stroke)
        .replace("'/>", f"' transform='rotate({angle} 12 12)'/>", 1)
        + '")'
    )
    image = p.image(
        "img" + ref[3:],
        icon,
        "(Parent.Width - Self.Width) / 2",
        "(Parent.Height - Self.Height) / 2",
        20,
        20,
        "",
    )
    props.update(
        Text=props["Tooltip"],
        Color=CLEAR,
        HoverColor=CLEAR,
        PressedColor=CLEAR,
        DisabledColor=CLEAR,
        X="=2",
        Y="=2",
        Width="=36",
        Height="=36",
        Fill=CLEAR,
        HoverFill="=RGBA(0,0,0,0.045)",
        PressedFill="=RGBA(0,0,0,0.08)",
        DisabledFill="=RGBA(0,0,0,0.025)",
        DisabledBorderColor=EDGE,
    )
    return child(p.manual("con" + ref[3:], [image, button], w=40, h=40), "Center")


def pager(last):
    back = btn("Prev", "", "Set(varSdPage, Max(1, Coalesce(varSdPage, 1) - 1))", 40, "outline")
    forward = btn(
        "Next", "", "Set(varSdPage, Min(" + str(last) + ", Coalesce(varSdPage, 1) + 1))", 40, "outline"
    )
    back["props"].update(
        DisplayMode="=If(Coalesce(varSdPage, 1) = 1, DisplayMode.Disabled, DisplayMode.Edit)",
        Tooltip='="Anterior"',
    )
    forward["props"].update(
        DisplayMode="=If(varSdPage = " + str(last) + ", DisplayMode.Disabled, DisplayMode.Edit)",
        Tooltip='="Siguiente"',
    )
    return row(
        "Pagination",
        [
            arrow_button(back, False),
            child(
                box(
                    "Count",
                    [label("Page", '=Text(Coalesce(varSdPage, 1)) & " / ' + str(last) + '"', align="Center")],
                    40,
                    86,
                ),
                "Center",
            ),
            arrow_button(forward, True),
        ],
        w=220,
    )


add("Pagination", "Recorre las cinco páginas.", pager(5))
add(
    "Carousel",
    "Avanza y retrocede entre tres fichas.",
    box(
        "Slides",
        [
            label(
                "Title",
                '=Switch(varSdPage, 2, "Diseño", 3, "Entrega", "Planificación")',
                22,
                bold=True,
                align="Center",
            ),
            child(pager(3), "Center"),
        ],
        164,
        360,
        pad=16,
        frame=True,
    ),
)
add(
    "Stepper",
    "Cambia de etapa y verifica el progreso.",
    box(
        "Steps",
        [
            label(
                "Step",
                '=Switch(varSdPage, 2, "2. Revisión", 3, "3. Confirmación", "1. Datos")',
                16,
                bold=True,
            ),
            child(
                ctl(
                    "ModernProgressBar",
                    "prgSdStep",
                    18,
                    Max="=3",
                    Value="=Coalesce(varSdPage, 1)",
                    FillColor=PRIMARY,
                    TrackColor=EDGE,
                )
            ),
            child(pager(3), "Center"),
        ],
        174,
        360,
        pad=14,
        frame=True,
    ),
)
section = "Ventanas y menús"


def content_height(kids):
    """Fixed and auto-height children must be independent of panel height. A child with a Visible formula adds
    its height and gap only while shown. A container's own Height formula is inlined when it reads only its
    children: Studio can collapse an AutoLayout container whose Height reads a nested container's Height."""
    def height(k):
        own = k["props"].get("Height", "").lstrip("=")
        if k["control"].startswith("GroupContainer") and own and not re.search(r"\b(Self|Parent)\.", own):
            return "(" + own + ")"
        return k["name"] + ".Height"
    fixed = [k for k in kids if k["props"].get("Visible", "=true") == "=true"]
    shown = [k for k in kids if k not in fixed]
    heights = " + ".join(height(k) for k in fixed) or "0"
    extra = "".join(f" + If({k['props']['Visible'].lstrip('=')}, {height(k)} + Self.LayoutGap, 0)" for k in shown)
    return (f"Self.PaddingTop + {heights} + {max(len(fixed) - 1, 0)} * Self.LayoutGap{extra} "
            "+ Self.PaddingBottom")


def popup(name, title, kids, height, note, placement="center", width=384):
    close = "Set(varSdOpen, false)"
    trigger = btn("Launch", title, "Set(varSdOpen, true)", 184, "outline")
    anchored = placement == "below"
    shade = "=RGBA(0, 0, 0, 0)" if anchored else "=RGBA(0, 0, 0, 0.45)"
    catcher = p.button(
        "btnSdOutside", "", 0, 0, "Parent.Width", "Parent.Height", 14, WHITE, shade, close, r=0
    )
    catcher["props"]["Tooltip"] = '="Cerrar"'
    card = box(
        "Panel",
        kids,
        "Min(" + content_height(kids) + ", 640, Parent.Height - 24)",
        "Min(" + str(width) + ", Parent.Width - 32)",
        gap=12,
        pad=12 if anchored else 20,
        frame=True,
        extra={"LayoutOverflowY": "=LayoutOverflow.Scroll"},
    )
    props = card["props"]
    props.update(
        X="=(Parent.Width - Self.Width) / 2",
        Y="=(Parent.Height - Self.Height) / 2",
        LayoutJustifyContent="=LayoutJustifyContent.Start",
    )
    if anchored:
        trigger["props"]["Y"] = "=Max(8, (Parent.Height - " + str(height + 48) + ") / 2)"
        props.update(
            Y="=btnSdLaunch.Y + btnSdLaunch.Height + 6",
            Height="=Min("
            + content_height(kids)
            + ", Parent.Height - btnSdLaunch.Y - btnSdLaunch.Height - 10)",
            X="=Max(4, Min(btnSdLaunch.X, Parent.Width - Self.Width - 4))",
        )
    icons = {"TooltipHelp": dict(symbol="info", size=17, leading_gap=4),
             "WhatsNew": dict(symbol="star", size=16, leading_gap=4)}
    if name in icons:
        trigger["vector"] = icons[name]
        for key in ("X", "Y", "Height"):
            props[key] = props[key].replace("btnSdLaunch.", "conSdLaunchIcon.")
    if placement == "side":
        props.update(X="=Parent.Width - Self.Width - 2", Y="=2", Height="=Parent.Height - 4")
    layer = p.manual(
        "conSdOverlay",
        [catcher, card],
        0,
        0,
        "Parent.Width",
        "Parent.Height",
        extra={"Visible": "=varSdOpen"},
    )
    add(name, note, trigger, layer)


close = "Set(varSdOpen, false)"
dismiss = child(btn("Cancel", "Cancelar", close, 140, "outline"))
popup(
    "Dialog",
    "Editar proyecto",
    [
        label("Title", "Editar proyecto", 18, bold=True),
        child(field("Name", "Nombre del proyecto")),
        child(
            btn(
                "Save",
                "Guardar",
                'If(IsBlank(Trim(txtSdName.Text)), Notify("Escribe un nombre"), Set(varSdName, txtSdName.Text); '
                + close
                + "; Notify(varSdName))",
            )
        ),
        dismiss,
    ],
    238,
    "Escribe un nombre y guarda en memoria.",
)
popup(
    "AlertDialog",
    "Eliminar borrador",
    [
        label("Title", "¿Eliminar el borrador?", 18, bold=True),
        label("Body", "Esta acción es una simulación.", 14, MUTED),
        child(btn("Confirm", "Eliminar", close + '; Notify("Eliminación simulada")', 140, "danger")),
        dismiss,
    ],
    232,
    "Confirma o cancela. No borra datos.",
)
popup(
    "Sheet",
    "Abrir panel",
    [
        label("Title", "Filtros", 20, bold=True),
        label("State", "Estado"),
        child(modern("Dropdown", "drpSdState", Default='={Value: "Pendiente"}', **choices)),
        child(btn("Apply", "Aplicar", close + "; Notify(drpSdState.Selected.Value)")),
        dismiss,
    ],
    320,
    "Abre el panel lateral y elige un estado.",
    "side",
)
popup(
    "DropdownMenu",
    "Más acciones",
    [child(menu(entries(["Duplicar", "Compartir", "Archivar"]), close + "; Notify(ThisItem.Title)"))],
    160,
    "Elige una acción simulada o pulsa fuera.",
    "below",
    222,
)
popup(
    "Popover",
    "Preferencias",
    [
        label("Title", "Notificaciones", 16, bold=True),
        child(checkbox("News", '="Recibir novedades"', 340)),
        child(btn("Done", "Listo", close)),
    ],
    176,
    "Activa la casilla o pulsa fuera.",
    "below",
    268,
)
popup(
    "Command",
    "Buscar acción",
    [
        child(field("Query", "Buscar acción…")),
        child(
            menu(
                "=Filter("
                + nav[1:]
                + ", IsBlank(txtSdQuery.Text) || Lower(txtSdQuery.Text) in Lower(Title))",
                close + "; Notify(ThisItem.Title)",
                176,
            )
        ),
        dismiss,
    ],
    340,
    "Filtra comandos y selecciona uno.",
)

section = "Datos y seguimiento"
projects = 'Table({Title: "Sitio web", Stage: "En curso"}, {Title: "Inventario", Stage: "Pendiente"}, {Title: "Informe", Stage: "Completado"})'


def table_target(name, width, height, action, tip, selected):
    """Inset the hit area within a table row or grid cell, excluding the divider."""
    target = p.overlay_button(
        name,
        1,
        1,
        width + " - 2",
        height - 2,
        action,
        "=RGBA(70, 100, 160, 0.10)",
        pressed="=RGBA(70, 100, 160, 0.18)",
        r=5,
        tip=tip,
    )
    target["props"]["Fill"] = f"=If({selected}, RGBA(70, 100, 160, 0.13), Color.Transparent)"
    return interaction_style(target)


def records(items):
    width = "galSdRows.Width"
    kids = [
        p.text("lblSdName", "=ThisItem.Title", 8, 10, width + " - 130", 14, INK, "Semibold"),
        p.text("lblSdStage", "=ThisItem.Stage", width + " - 120", 10, 112, 14, SUBTLE, align="Right"),
        p.rect("recSdRule", 0, 43, width, 1, EDGE),
    ]
    target = table_target(
        "btnSdRow",
        width,
        43,
        "Set(varSdSelected, If(varSdSelected = ThisItem.Title, Blank(), ThisItem.Title))",
        "=ThisItem.Title",
        "varSdSelected = ThisItem.Title",
    )
    kids.append(target)
    return p.gallery("galSdRows", "=" + items, 44, None, None, 400, 132, kids)


def header():
    return row(
        "Header",
        [
            child(box("Names", [label("Names", "Proyecto", 13, MUTED, True)], 26), flex=1),
            child(box("States", [label("States", "Estado", 13, MUTED, True, "Right")], 26, 112)),
        ],
        h=38,
        pad=6,
    )


add(
    "Table",
    "Tabla de tres registros.",
    box("Table", [child(header()), child(records(projects))], 220, 480, pad=12, frame=True),
)
searchable = "Filter(" + projects + ", IsBlank(txtSdFind.Text) || Lower(txtSdFind.Text) in Lower(Title))"
ordered = (
    "SortByColumns(" + searchable + ', "Title", If(varSdDesc, SortOrder.Descending, SortOrder.Ascending))'
)
toolbar = row(
    "Tools",
    [
        child(field("Find", "Buscar proyecto"), "Center", 1),
        child(
            vector_button(
                btn(
                    "Sort",
                    '=If(varSdDesc, "Z–A", "A–Z")',
                    "Set(varSdDesc, !Coalesce(varSdDesc, false))",
                    80,
                    "outline",
                ),
                "asc",
                alternate="desc",
                when="varSdDesc",
                x=10,
                size=15,
                PaddingLeft="=18",
            ),
            "Center",
        ),
    ],
    h=52,
)
toolbar["props"]["Width"] = "=Min(452, Parent.Width - 24)"
empty = label("None", "Sin resultados", 14, MUTED, align="Center")
empty["props"]["Visible"] = "=IsEmpty(" + searchable + ")"
add(
    "DataTable",
    "Busca, ordena y pulsa una fila.",
    box(
        "Table",
        # The search grows to 360 px at most (80 px sort button, 8 px gap, 2 + 2 px focus inset).
        [child(toolbar, "Start"), child(header()), child(empty), child(records(ordered))],
        324,
        520,
        pad=12,
        frame=True,
    ),
)
add(
    "FilterBar",
    "Filtra la lista por estado.",
    box(
        "Filters",
        [
            child(
                modern(
                    "Dropdown",
                    "drpSdStage",
                    Items='=["Todos", "Pendiente", "En curso", "Completado"]',
                    Default='={Value: "Todos"}',
                    ItemDisplayText="=ThisItem.Value",
                )
            ),
            child(
                records(
                    "Filter("
                    + projects
                    + ', drpSdStage.Selected.Value = "Todos" || Stage = drpSdStage.Selected.Value)',
                )
            ),
        ],
        232,
        456,
        pad=14,
        frame=True,
    ),
)
add(
    "Item",
    "Fila con una acción de detalle.",
    row(
        "Item",
        [
            child(
                box(
                    "Text",
                    [
                        label("Name", "Informe mensual", bold=True),
                        label("Date", "Actualizado hoy", 12, MUTED),
                    ],
                    72,
                ),
                flex=1,
            ),
            child(btn("Open", "Abrir", 'Notify("Informe mensual")', 76, "outline"), "Center"),
        ],
        112,
        396,
        pad=12,
        frame=True,
    ),
)
add(
    "DataCard",
    "Ficha del proyecto con detalle.",
    box(
        "Project",
        [
            label("Title", "Sitio web", 18, bold=True),
            label("Team", "Equipo de producto", 14, MUTED),
            child(
                ctl(
                    "ModernProgressBar",
                    "prgSdDone",
                    20,
                    Value="=72",
                    Max="=100",
                    FillColor=PRIMARY,
                    TrackColor=EDGE,
                )
            ),
            child(btn("Details", "Ver detalle", 'Notify("72 % completado")', 122, "outline"), "Start"),
        ],
        210,
        360,
        pad=18,
        frame=True,
    ),
)
add(
    "KpiCard",
    "Personaliza el importe y su variación.",
    box(
        "Metric",
        [
            label("Title", "Ventas del mes", 14, MUTED),
            label("Total", "S/ 45 230", 30, bold=True),
            label("Delta", "+12,5 % frente al mes anterior", 13, p.rgba("166534")),
        ],
        160,
        340,
        pad=18,
        frame=True,
    ),
)
events = '=Table({Title: "Solicitud creada", Stamp: "09:00"}, {Title: "En revisión", Stamp: "10:30"}, {Title: "Aprobada", Stamp: "12:15"})'
timeline = p.gallery(
    "galSdEvents",
    events,
    56,
    None,
    None,
    320,
    168,
    [
        p.manual("conSdDot", [], 8, 12, 8, 8, fill=PRIMARY, r=4),
        p.text("lblSdEvent", "=ThisItem.Title", 30, 6, "galSdEvents.Width - 34", 14, INK, "Semibold"),
        p.text("lblSdStamp", "=ThisItem.Stamp", 30, 30, 92, 12, MUTED),
    ],
)
add("Timeline", "Historial de cambios.", box("Timeline", [child(timeline)], 204, 360, pad=12, frame=True))
data = [("Ene", 18), ("Feb", 30), ("Mar", 24), ("Abr", 42), ("May", 39), ("Jun", 52)]
for kind, title in [("bar", "BarChart"), ("line", "LineChart")]:
    chart = p.chart("chtSdSeries", kind, data, "#171717", None, None, 400, 208)
    if kind == "bar":
        chart["props"].update(AccessibleLabel='="Pedidos de enero a junio"', Markers="=true")
    add(
        title,
        "Serie mensual de ejemplo.",
        box(
            "Chart",
            [label("Title", "Pedidos por mes", 16, bold=True), child(chart)],
            298,
            488,
            pad=16,
            frame=True,
        ),
    )
pie = ctl(
    "PieChart",
    "chtSdSplit",
    222,
    360,
    Items='=Table({Category: "Web", Amount: 55}, {Category: "App", Amount: 30}, {Category: "Tienda", Amount: 15})',
    ItemColorSet="=[" + ", ".join(c[1:] for c in (PRIMARY, MUTED, p.rgba("BCBCBC"))) + "]",
    ShowLabels="=true",
    Size="=12",
    **{"Items.Labels": "=Category", "Items.Series": "=Amount"},
)
add(
    "PieChart",
    "Distribución de ventas por canal.",
    box(
        "Chart", [label("Title", "Ventas por canal", 16, bold=True), child(pie)], 306, 420, pad=16, frame=True
    ),
)
section = "Patrones adicionales"
otp = field("Code", "000000")
otp["props"].update(MaxLength="=6", Align="=Align.Center", Size="=16")
add(
    "InputOTP",
    "Valida seis dígitos de ejemplo, sin autenticación.",
    box(
        "Otp",
        [
            label("Title", "Código de verificación", bold=True),
            child(otp),
            label(
                "Status",
                '=If(IsMatch(txtSdCode.Text, "[0-9]{6}"), "Formato correcto", "Introduce seis dígitos.")',
                13,
                MUTED,
            ),
        ],
        136,
        282,
    ),
)
add(
    "Message",
    "Mensaje en un hilo de actividad.",
    box(
        "Message",
        [
            label("Author", "Ana Torres", 14, bold=True),
            label("Content", "Ya compartí el informe del mes."),
            label("Time", "Hace 5 minutos", 12, MUTED),
        ],
        144,
        380,
        pad=16,
        frame=True,
    ),
)
add(
    "CodeBlock",
    "Ejemplo estático de Power Fx.",
    box(
        "Code",
        [label("Type", "Power Fx", 12, MUTED, True), label("Code", "Set(varTotal, 0)", 16, bold=True)],
        100,
        360,
        pad=14,
        frame=True,
    ),
)
add(
    "AvatarGroup",
    "Iniciales de ejemplo en una galería.",
    p.gallery(
        "galSdTeam",
        entries(["AT", "LR", "CM"]),
        48,
        None,
        None,
        144,
        44,
        [
            p.auto(
                "conSdPerson",
                [label("Initials", "=ThisItem.Title", 13, INK, True, "Center")],
                "V",
                x=2,
                y=2,
                w=40,
                h=40,
                align="Stretch",
                justify="Center",
                r=20,
                fill=SOFT,
            )
        ],
        variant="Horizontal",
    ),
)


def picture_button():
    caption = '=If(IsBlank(addSdPicture.Media), "Seleccionar imagen", "Cambiar imagen")'
    icon = p.svg_img(
        "imgSdUploadIcon",
        icons.svg("upload").replace("currentColor", "white"),
        "If(IsBlank(addSdPicture.Media), 16, 26)",
        10,
        16,
        16,
        "",
    )
    title = p.text(
        "lblSdUploadCaption",
        caption,
        "imgSdUploadIcon.X + 24",
        "(Parent.Height - Self.Height) / 2",
        "Parent.Width - Self.X - 4",
        14,
        WHITE,
        "Semibold",
    )
    picker = ctl(
        "AddMedia",
        "addSdPicture",
        "Parent.Height",
        "Parent.Width",
        X="=0",
        Y="=0",
        Text='="Seleccionar imagen"',
        ChangePictureText='="Cambiar imagen"',
        AccessibleLabel=caption,
        Color=CLEAR,
        HoverColor=CLEAR,
        PressedColor=CLEAR,
        Fill=CLEAR,
        HoverFill="=RGBA(255,255,255,0.1)",
        PressedFill="=RGBA(255,255,255,0.18)",
        Padding="=0",
        Size="=12",
        BorderThickness="=0",
        FocusedBorderColor=MUTED,
        FocusedBorderThickness="=1",
    )
    return p.manual(
        "conSdPicker", [icon, title, picker], w="Min(184, Parent.Width - 28)", h=36, fill=PRIMARY, r=7
    )


add(
    "ImageUpload",
    "Selecciona una imagen local y comprueba la vista previa.",
    box(
        "Upload",
        [
            child(
                p.image(
                    "imgSdPreview",
                    "=addSdPicture.Media",
                    None,
                    None,
                    280,
                    144,
                    "Vista previa",
                    position="Fit",
                )
            ),
            child(picture_button(), "Center"),
        ],
        244,
        340,
        pad=14,
        frame=True,
    ),
)


def stage(n, control):
    control["props"]["Visible"] = "=Coalesce(varSdPage, 1) = " + str(n)
    return child(control)


add(
    "FormWizard",
    "Escribe un nombre, elige el estado y revisa el resumen.",
    box(
        "Wizard",
        [
            label(
                "Title", '=Switch(varSdPage, 2, "Estado", 3, "Resumen", "Nombre del proyecto")', 16, bold=True
            ),
            stage(1, field("Project", "Nombre del proyecto")),
            stage(2, modern("Dropdown", "drpSdStage", Default='={Value: "Pendiente"}', **choices)),
            stage(
                3,
                label(
                    "Summary",
                    '=Left(Coalesce(txtSdProject.Text, "Sin nombre"), 24) & " · " & drpSdStage.Selected.Value',
                ),
            ),
            child(pager(3), "Center"),
        ],
        216,
        386,
        pad=16,
        frame=True,
    ),
)

# Date grid is read-only. Navigation is handled by real buttons outside the SVG.
month = "Coalesce(varSdMonth, Date(Year(Today()), Month(Today()), 1))"


def move_month(key, offset):
    button = btn(
        key,
        "",
        "Set(varSdMonth, DateAdd(" + month + ", " + str(offset) + ", TimeUnit.Months))",
        40,
        "outline",
    )
    button["props"]["Tooltip"] = '="Mes siguiente"' if offset > 0 else '="Mes anterior"'
    return arrow_button(button, offset > 0)


month_label = label("Month", "=Text(" + month + ', "mmmm yyyy", "es-PE")', 15, bold=True, align="Center")
month_header = row(
    "Month",
    [
        move_month("Back", -1),
        child(box("Caption", [month_label], 46), flex=1),
        move_month("Next", 1),
    ],
    h=52,
)
calendar = """=With({firstDay: %s},
    "data:image/svg+xml;utf8," & EncodeUrl("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 280 252'><g font-family='sans-serif' font-size='13' text-anchor='middle'>" &
    Concat(Sequence(7) As col, "<text x='" & Text(col.Value * 40 - 20) & "' y='20' fill='#737373'>" & Mid("LMXJVSD", col.Value, 1) & "</text>") &
    Concat(Sequence(Day(DateAdd(DateAdd(firstDay, 1, TimeUnit.Months), -1, TimeUnit.Days))) As dayNum,
        With({slot: Weekday(firstDay, StartOfWeek.Monday) + dayNum.Value - 2},
            With({px: Mod(slot, 7) * 40 + 20, py: RoundDown(slot / 7, 0) * 36 + 48, isToday: DateAdd(firstDay, dayNum.Value - 1, TimeUnit.Days) = Today()},
                If(isToday, "<circle cx='" & Text(px) & "' cy='" & Text(py) & "' r='15' fill='#171717'/>", "") &
                "<text x='" & Text(px) & "' y='" & Text(py + 5) & "' fill='" & If(isToday, "white", "#171717") & "'>" & Text(dayNum.Value) & "</text>"))) &
    "</g></svg>"))""" % month
add(
    "Calendar",
    "Navega entre meses. Para elegir fechas usa DatePicker.",
    box(
        "Calendar",
        [
            child(month_header),
            child(
                p.image("imgSdMonth", calendar, None, None, 280, 252, "Calendario mensual", position="Fit")
            ),
        ],
        356,
        348,
        pad=12,
        frame=True,
    ),
)
area = """=With({series: Table({Pos: 0, Units: 18}, {Pos: 1, Units: 30}, {Pos: 2, Units: 24}, {Pos: 3, Units: 42}, {Pos: 4, Units: 39}, {Pos: 5, Units: 52})},
    With({coords: Concat(series, Text(Pos * 60) & "," & Text(120 - Units * 2), " ")},
        "data:image/svg+xml;utf8," & EncodeUrl("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 122'><polygon fill='#E5E5E5' points='0,120 " & coords & " 300,120'/><polyline fill='none' stroke='#171717' stroke-width='2' points='" & coords & "'/></svg>")))"""
add(
    "AreaChart",
    "Serie de seis meses en SVG.",
    box(
        "Area",
        [
            label("Heading", "Pedidos por mes", 16, bold=True),
            child(
                p.image("imgSdArea", area, None, None, 320, 148, "Pedidos de enero a junio", position="Fit")
            ),
            label("Period", "Enero – junio", 12, MUTED),
        ],
        268,
        420,
        pad=18,
        frame=True,
    ),
)
add(
    "FilterPanel",
    "Combina búsqueda y estado. Restablece ambos filtros.",
    box(
        "Filters",
        [
            label("Heading", "Filtros", 18, bold=True),
            child(field("Find", "Buscar proyecto")),
            child(
                modern(
                    "Dropdown",
                    "drpSdStage",
                    Items='=["Todos","Pendiente","En curso","Completado"]',
                    ItemDisplayText="=ThisItem.Value",
                    Default='={Value: "Todos"}',
                )
            ),
            child(
                records(
                    "Filter("
                    + searchable
                    + ', drpSdStage.Selected.Value = "Todos" || Stage = drpSdStage.Selected.Value)',
                )
            ),
            child(btn("Clear", "Restablecer", "Reset(txtSdFind); Reset(drpSdStage)", 140, "outline")),
        ],
        370,
        416,
        pad=16,
        frame=True,
    ),
)

section = "Adjuntos, menús y encuestas"


def sample(name):
    return deepcopy(library[name][2][0])


attachment = sample("FileUpload")
attachment["props"].update(
    MaxAttachments="=1",
    Height="=126",
    NoAttachmentsText='="Selecciona un documento"',
    DropZoneText='="Adjunta un archivo"',
    BasePaletteColor=PRIMARY,
)
add(
    "Attachment",
    "Adjunta un archivo y quítalo con el control nativo. Solo se conserva localmente. A diferencia de FileUpload, admite un único archivo.",
    box(
        "Attachment",
        [label("Title", "Documento de respaldo", 14, bold=True), child(attachment)],
        178,
        390,
        pad=6,
    ),
)

popup(
    "DropdownMenuRow",
    "···",
    [child(menu(entries(["Abrir ficha", "Duplicar", "Archivar"]), close + "; Notify(ThisItem.Title)"))],
    160,
    "Pulsa los tres puntos para abrir las acciones del registro.",
    "below",
    218,
)
library["DropdownMenuRow"][2][0]["props"].update(
    Width="=36",
    Size="=13",
    FontWeight="=FontWeight.Bold",
    Tooltip='="Acciones del registro"',
)

popup(
    "HoverCard",
    "Ver perfil",
    [
        label("Person", "=User().FullName", 16, bold=True),
        label("Address", "=User().Email", 13, MUTED),
        child(btn("Done", "Cerrar", close, 104, "outline"), "Start"),
    ],
    166,
    "Se abre con un clic, no al pasar el cursor: Power Apps no tiene hover. Pulsa fuera para cerrar.",
    "below",
    300,
)
library["HoverCard"][2][0]["props"].update(
    Underline="=true", BorderThickness="=0", Tooltip='=User().FullName & " · " & User().Email'
)


def menubar():
    groups = {
        "Archivo": ["Nuevo", "Abrir", "Guardar"],
        "Editar": ["Copiar", "Pegar", "Seleccionar todo"],
        "Ver": ["Resumen", "Detalles", "Historial"],
    }
    buttons = []
    for key in groups:
        opened = f'varSdMenu = "{key}"'
        b = btn(key, key, f'Set(varSdMenu, If({opened}, Blank(), "{key}"))', 84, "ghost")
        b["props"]["Fill"] = f"=If({opened}, {SOFT[1:]}, RGBA(0,0,0,0))"
        buttons.append(child(b, "Center", 1))
    options = "=Switch(varSdMenu, " + ", ".join(f'"{k}", ' + entries(v)[1:] for k, v in groups.items()) + ")"
    panel = box(
        "Options",
        [child(menu(options, "Set(varSdMenu, Blank()); Notify(ThisItem.Title)"))],
        148,
        pad=6,
        frame=True,
    )
    panel["props"]["Visible"] = "=!IsBlank(varSdMenu)"
    return box(
        "Bar",
        [child(row("Commands", buttons, 46, frame=True, gap=2, pad=4)), child(panel)],
        210,
        gap=4,
        extra={"LayoutJustifyContent": "=LayoutJustifyContent.Start"},
    )


add(
    "Menubar",
    "Abre Archivo, Editar o Ver. Repite la pulsación para cerrar. Las acciones son de ejemplo.",
    menubar(),
)


def questionnaire(multiple=False):
    if multiple:
        check = checkbox("Opt", "=ThisItem.Value")
        check["props"].update(
            Width="=Parent.TemplateWidth - 8",
            X="=4",
            Y="=2",
            Height="=36",
        )
        choices = p.gallery(
            "galSdTopics", '=["Calidad","Entrega","Atención"]', 40, None, None, 300, 120, [check]
        )
        value = 'Concat(Filter(galSdTopics.AllItems, chkSdOpt.Value), Value, ", ")'
        title = "¿Qué podemos mejorar?"
    else:
        choices = sample("RadioGroup")
        choices["props"].update(
            Items='=["Excelente","Buena","Regular"]',
            Layout="=Layout.Vertical",
            Height="=94",
            AccessibleLabel='="Valoración"',
        )
        value = "radSdPriority.Selected.Value"
        title = "¿Cómo fue tu experiencia?"
    submit = btn(
        "Submit",
        "Enviar respuesta",
        f'With({{answer: {value}}}, If(IsBlank(answer), Notify("Elige una opción", NotificationType.Warning), Set(varSdAnswer, answer)))',
        178,
    )
    return box(
        "Survey",
        [
            label("Title", title, 16, bold=True),
            child(choices),
            child(submit),
            label(
                "Result", '=If(IsBlank(varSdAnswer), "Sin enviar", "Respuesta: " & varSdAnswer)', 13, MUTED
            ),
        ],
        292,
        pad=16,
        frame=True,
    )


add("Questionnaire", "Selecciona una respuesta y envíala en memoria.", questionnaire())

section = "Variantes de acciones y estados"
transparent = "=RGBA(0, 0, 0, 0)"
success, warning, info = map(p.rgba, ["166534", "92400E", "1D4ED8"])
colors.update(success=success, warning=warning, info=info, dangerHover=p.rgba("991B1B"))
for suffix, title in [
    ("Transparent", "Cancelar"),
    ("Link", "Ver detalles"),
    ("Disabled", "Continuar"),
    ("Loading", "Guardando…"),
    ("WithIcon", "Agregar"),
]:
    b = btn(
        "Action",
        title,
        'Notify("' + title + '")',
        144,
        "ghost" if suffix in ("Transparent", "Link") else "primary",
    )
    if suffix == "WithIcon":
        b["vector"] = dict(symbol="plus", color="white", leading_gap=4)
    if suffix in ("Transparent", "Link"):
        b["props"].update(
            Fill=transparent,
            HoverFill=transparent,
            PressedFill=transparent,
            HoverColor=MUTED,
            PressedColor=HOVER,
            Underline="=" + str(suffix == "Link").lower(),
        )
    if suffix in ("Disabled", "Loading"):
        b["props"].update(
            DisplayMode="=DisplayMode.Disabled", DisabledColor=MUTED, DisabledFill=SOFT, OnSelect="=Blank()"
        )
    add(
        "Button" + suffix,
        (
            "Estado estático, sin temporizador."
            if suffix in ("Disabled", "Loading")
            else "Comprueba el color al pasar el cursor y pulsar."
        ),
        b,
    )
for suffix, height, width in [("Small", 32, 100), ("Large", 44, 152)]:
    add(
        "Button" + suffix,
        "Botón de " + str(height) + " px.",
        btn("Action", "Continuar", 'Notify("Continuar")', width, h=height),
    )

for suffix, tone, title, description in [
    ("Success", success, "Guardado", "Los cambios se guardaron correctamente."),
    ("Warning", warning, "Pendiente", "Revisa los campos antes de enviar."),
    ("Info", info, "En revisión", "Recibirás un aviso al finalizar la revisión."),
]:
    alert = sample("AlertDestructive")
    alert["children"][0]["props"].update(Text='="' + title + '"', Color=tone)
    alert["children"][1]["props"].update(Text='="' + description + '"', Color=INK)
    alert["props"]["BorderColor"] = tone
    add("Alert" + suffix, "Aviso de estado con título y detalle.", alert)
    badge = sample("Badge")
    badge["props"].update(Fill=tone, Width="=108")
    badge["children"][0]["props"]["Text"] = '="' + title + '"'
    add("Badge" + suffix, "Estado con texto y color.", badge)
    add(
        "Toast" + suffix,
        "Aviso flotante con icono y cierre automático en 5 segundos.",
        *toast_template(title, description, "Mostrar " + title.lower(), suffix),
    )
add(
    "ToastError",
    "Aviso de error con cierre automático en 5 segundos.",
    *toast_template(
        "Error al guardar", "No se guardaron los cambios. Inténtalo de nuevo.", "Mostrar error", "Error"
    ),
)
for suffix in ("Outline", "Ghost"):
    badge = sample("Badge")
    badge["props"].update(Fill=transparent)
    if suffix == "Outline":
        badge["props"].update(BorderThickness="=1", BorderStyle="=BorderStyle.Solid", BorderColor=EDGE)
    badge["children"][0]["props"].update(Color=INK)
    add("Badge" + suffix, "Etiqueta sin fondo.", badge)
for name in ("Card", "Item", "Empty", "Message"):
    muted = sample(name)
    muted["props"].update(Fill=SOFT, BorderThickness="=0")
    stack = [muted]
    while stack:
        node = stack.pop()
        if node["props"].get("Color") == MUTED:
            node["props"]["Color"] = SUBTLE
        stack.extend(node.get("children", []))
    add(name + "Muted", "Superficie secundaria sin borde.", muted)
card = sample("Card")
card["props"].update(Height="=212")
card["children"].append(child(btn("Edit", "Editar meta", 'Notify("Editar meta")')))
add("CardAction", "Tarjeta con acción inferior.", card)
add(
    "ProgressLabel",
    "Vincula el porcentaje al valor de la barra.",
    box(
        "Progress",
        [label("Value", '=Text(prgSdValue.Value) & "%"', 14, bold=True), child(sample("Progress"))],
        66,
    ),
)

section = "Variantes de entrada y selección"
for name in ("Input", "Textarea", "Select"):
    for suffix in ("Muted", "Disabled"):
        control = sample(name)
        control["props"].update(Fill=SOFT, BorderThickness="=0")
        if suffix == "Disabled":
            control["props"]["DisplayMode"] = "=DisplayMode.Disabled"
        add(
            name + suffix,
            "Campo deshabilitado." if suffix == "Disabled" else "Campo sobre fondo secundario.",
            control,
        )
invalid = sample("Field")
invalid["children"][1]["props"]["Default"] = '="correo@"'
add("FieldInvalid", "Corrige el correo para quitar el error.", invalid)
pwd = sample("Password")
pwd["props"].update(Mode="=If(varSdShow, TextMode.SingleLine, TextMode.Password)")
add(
    "PasswordReveal",
    "Muestra u oculta la contraseña.",
    row(
        "Reveal",
        [
            child(pwd, "Center", 1),
            child(
                btn(
                    "Reveal",
                    '=If(varSdShow, "Ocultar", "Ver")',
                    "Set(varSdShow, !Coalesce(varSdShow, false))",
                    78,
                    "outline",
                ),
                "Center",
            ),
        ],
        50,
    ),
)
vertical = sample("RadioGroup")
vertical["props"].update(Layout="=Layout.Vertical", Height="=100")
add("RadioGroupVertical", "Elige una prioridad.", vertical)
for name in ("Switch", "Checkbox"):
    opt = sample(name)
    if name == "Checkbox":
        opt["props"]["Width"] = "=32"
        opt["children"][1]["props"].update(Text='=""', Tooltip='="Notificaciones"')
    add(
        name + "Card",
        "Activa y desactiva las notificaciones.",
        row(
            "Setting",
            [
                child(
                    box(
                        "Copy",
                        [
                            label("Title", "Notificaciones", 14, bold=True),
                            label("Help", "Recibir avisos por correo", 13, MUTED),
                        ],
                        70,
                    ),
                    "Center",
                    1,
                ),
                child(opt, "Center"),
            ],
            104,
            pad=12,
            frame=True,
        ),
    )
add("QuestionnaireMultiple", "Marca varias respuestas y envía la selección.", questionnaire(True))
add(
    "AttachmentMultiple",
    "Adjunta hasta cinco archivos y revisa el contador.",
    box(
        "Files",
        [
            label("Count", '="Adjuntos (" & Text(attSdFiles.AttachmentsCount) & "/5)"', 14, bold=True),
            child(sample("FileUpload")),
        ],
        232,
        pad=6,
    ),
)

section = "Variantes de navegación"
multi = sample("Accordion")


expand_many(multi)
multi["props"]["Height"] = "=320"
add("AccordionMultiple", "Abre varias respuestas a la vez y vuelve a cerrarlas.", multi)
for suffix, pos in [("Left", "izquierdo"), ("Top", "superior"), ("Bottom", "inferior")]:
    trigger, layer = deepcopy(library["Sheet"][2])
    trigger["props"]["Text"] = '="Panel ' + pos + '"'
    panel = layer["children"][1]["props"]
    panel["X"] = "=2"
    if suffix != "Left":
        panel.update(
            Width="=Parent.Width - 4",
            Height="=Min(" + content_height(layer["children"][1]["children"]) + ", 640, Parent.Height - 4)",
            Y="=2" if suffix == "Top" else "=Parent.Height - Self.Height - 2",
        )
    add("Sheet" + suffix, "Abre el panel " + pos + " y prueba los filtros.", trigger, layer)
ghost = toggle()
ghost["props"].update(BorderThickness="=0", Fill=f"=If(varSdPinned, {SOFT[1:]}, RGBA(0,0,0,0))")
add("ToggleGhost", "Alterna el fondo sin borde.", ghost)
popup(
    "DialogInfo",
    "Ver detalle",
    [
        label("Title", "Detalle del pedido", 18, bold=True),
        label("Detail", "Tu pedido está listo para recoger.", 14, MUTED),
        child(btn("Done", "Entendido", close)),
    ],
    190,
    "Abre y cierra el detalle.",
)


project = field("Project", "Nombre del proyecto")
project["props"]["Default"] = '=Coalesce(varSdRecord.Title, "")'
state = modern(
    "Dropdown",
    "drpSdStage",
    Default='={Value: Coalesce(varSdRecord.Stage, "Pendiente")}',
    AccessibleLabel='="Estado del proyecto"',
    **choices,
)
notes = field("Notes", "Notas opcionales", "MultiLine", 86)
notes["props"]["Default"] = '=Coalesce(varSdRecord.Notes, "")'
save_record = 'If(IsBlank(Trim(txtSdProject.Text)), Notify("Escribe el nombre del proyecto", NotificationType.Warning), Set(varSdRecord, {Title: Trim(txtSdProject.Text), Stage: drpSdStage.Selected.Value, Notes: txtSdNotes.Text}); Set(varSdOpen, false))'
popup(
    "DialogForm",
    "Editar proyecto",
    [
        label("Title", "Editar proyecto", 20, bold=True),
        label("Name", "Nombre del proyecto", 14, bold=True),
        child(project),
        label("State", "Estado", 14, bold=True),
        child(state),
        label("Caption", "Notas", 14, bold=True),
        child(notes),
        child(btn("Save", "Guardar", save_record)),
        child(btn("Cancel", "Cancelar", close, 140, "outline")),
    ],
    510,
    "Formulario centrado. Guarda en memoria y vuelve a abrir. Cancelar y pulsar fuera descartan los cambios.",
    width=512,
)
library["DialogForm"][2][0]["props"][
    "OnSelect"
] = "=Reset(txtSdProject); Reset(drpSdStage); Reset(txtSdNotes); Set(varSdOpen, true)"

section = "Navegación ampliada"
anchored_names.add("UserMenu")
def user_menu():
    target = account_target("Set(varSdOpen,true)")
    for key in ("FillPortions", "LayoutMinWidth", "LayoutMinHeight", "AlignInContainer"):
        target["props"].pop(key, None)
    target["props"].update(X="=Max(8,Parent.Width-Self.Width-16)",Y="=8",Fill=WHITE)
    close = "Set(varSdOpen,false)"
    outside = p.overlay_button("btnSdOutside", 0, 0, "Parent.Width", "Parent.Height", close, CLEAR, tip="Cerrar menú")
    card = account_panel(close)
    card["props"].update(X="=Parent.Width-Self.Width-12", Y="=68", Width="=Min(272,Parent.Width-24)",
                         Height="=Min(208,Max(80,Parent.Height-76))",DropShadow="=DropShadow.Regular")
    return target, p.manual("conSdOverlay",[outside,card],0,0,"Parent.Width","Parent.Height",extra={"Visible":"=varSdOpen"})


add("UserMenu", "Perfil con rol, correo, tema claro u oscuro y salida de la aplicación.", *user_menu())


NEWS_SAMPLE = (
    'Sort(Table({Version: "1.1", Fecha: Date(2026, 12, 18), Tipo: "Mejorado", '
    'Cambios: "Filtros por estado" & Char(10) & "Exportar a Excel"}, '
    '{Version: "1.0", Fecha: Date(2026, 12, 1), Tipo: "Nuevo", '
    'Cambios: "Primera versión"}), Fecha, SortOrder.Descending)'
)
NEWS_LINE = '"• " & Substitute(Trim(ThisItem.Cambios), Char(10), Char(10) & "• ")'
NEWS_MAX = 8   # versions shown, newest first; the panel scrolls


def whats_new():
    """Bind with component(..., versions="latestVersions"). One auto-layout row per version, newest first, at most
    NEWS_MAX. No gallery: a VariableHeight gallery positions its texts with absolute Y, and Studio compressed those
    rows on paste, so dates and changes overlapped (Studio 2026-12-21). Each row's height reads only
    its own texts, and rows past the table's end are hidden."""
    versions = NEWS_SAMPLE
    kids = [label("NewsTitle", "Novedades", 16, bold=True), label("NewsSub", "Lo nuevo de cada versión.", 13, MUTED)]
    for i in range(1, NEWS_MAX + 1):
        rec = f"Last(FirstN({versions}, {i}))"
        num = child(p.line(f"lblSdReleaseNumber{i}", f'="Versión " & {rec}.Version', 14, INK, "Semibold", "Left"),
                    "Center", 1)
        tag_text = p.label_mid(f"lblSdReleaseKind{i}", f"={rec}.Tipo", 0, 0, "Parent.Width", 22, 12, INK,
                               "Semibold", "Center")
        tag = child(p.manual(f"conSdReleaseKind{i}", [tag_text], None, None, 84, 22, SOFT, 11, EDGE), "Center")
        head = child(p.auto(f"conSdReleaseTitle{i}", [num, tag], "H", 8, h=28, pad=(2, 2, 2, 2), align="Center"))
        date = child(p.line(f"lblSdReleaseDate{i}", f'=Text({rec}.Fecha, "d mmm yyyy")', 12, MUTED, "Normal", "Left"))
        body = child(p.line(f"lblSdReleaseBody{i}", "=" + NEWS_LINE.replace("ThisItem", rec), 13, INK, "Normal",
                            "Left"))
        body["props"].update(AutoHeight="=true", Wrap="=true")
        body["props"].pop("Height", None)
        rows = [head, date, body]
        top = 0
        if i > 1:
            rows.insert(0, child(p.rect(f"rctSdReleaseRule{i}", None, None, None, 1, EDGE)))
            top = 1 + 6
        row = child(p.auto(f"conSdRelease{i}", rows, "V", 6))
        row["props"].update(
            Height=f"={top} + 28 + 6 + lblSdReleaseDate{i}.Height + 6 + lblSdReleaseBody{i}.Height",
            Visible=f"=CountRows({versions}) >= {i}")
        kids.append(row)
    return kids


anchored_names.add("WhatsNew")
popup("WhatsNew", "Novedades v1.1", whats_new(), 320,
      "Botón de novedades con la versión actual; abre la lista de versiones con sus cambios. Va arriba a la derecha.",
      "below", 380)


add("NavigationMenuDropdown", "Mismo menú superior que NavigationMenu (submenús, avisos y acción principal); existe como entrada aparte para el caso con desplegables.", *navigation())
add("SidebarCollapsible", "Barra lateral compacta con grupos y perfil.", sidebar(True))


def numbered():
    pages = pager(5)
    left, _, right = pages["children"]
    buttons = []
    for idx in range(1, 6):
        active = f"Coalesce(varSdPage, 1) = {idx}"
        button = btn("Page" + str(idx), str(idx), f"Set(varSdPage, {idx})", 34, "ghost", 34)
        button["props"].update(
            Fill=f"=If({active}, {SOFT[1:]}, {CLEAR[1:]})",
            BorderThickness=f"=If({active}, 1, 0)",
            BorderColor=EDGE,
            Tooltip=f'="Página {idx}"',
        )
        buttons.append(child(button, "Center"))
    return row("Pages", [left, *buttons, right], w=288, gap=3)


add("PaginationNumbered", "Paginación directa y anterior o siguiente entre cinco páginas.", numbered())
loading = []
for idx in range(3):
    sample_row = sample("Skeleton")

    def rename(node):
        node["name"] += str(idx + 1)
        for kid in node["children"]:
            rename(kid)

    rename(sample_row)
    loading.append(child(sample_row))
add("SkeletonList", "Tres filas de carga estática con avatar y dos líneas.", box("List", loading, 224, gap=4))

section = "Conversación y actividad"


def bubble(key, text, mine):
    return child(
        box(
            key,
            [label(key, text, 14, WHITE if mine else INK)],
            42,
            246,
            pad=10,
            extra={"Fill": PRIMARY if mine else SOFT, **p.radius(12)},
        ),
        "End" if mine else "Start",
    )


add(
    "Bubble",
    "Burbujas entrantes y salientes.",
    box(
        "Thread",
        [
            bubble("Request", "¿El pedido ya está listo?", True),
            bubble("Reply", "Sí, puedes recogerlo hoy.", False),
        ],
        106,
    ),
)
add(
    "Marker",
    "Separador de conversación con fecha.",
    row(
        "Marker",
        [
            child(strip("Left", 90, 1, r=0), "Center", 1),
            child(box("Date", [label("Today", "Hoy", 13, MUTED, align="Center")], 32, 56), "Center"),
            child(strip("Right", 90, 1, r=0), "Center", 1),
        ],
        38,
    ),
)


def transcript():
    messages = [
        "Hola, ¿tienen el pedido 120?",
        "Sí, ya está preparado.",
        "¿Puedo pasar por la tarde?",
        "Atendemos hasta las seis.",
        "¿Necesito llevar el recibo?",
        "Basta con el número de pedido.",
        "Perfecto, gracias.",
        "Te esperamos.",
    ]
    data = entries(messages)[1:]
    text = p.text(
        "lblSdBody",
        "=ThisItem.Title",
        "If(Mod(ThisItem.Idx, 2) = 1, Parent.TemplateWidth - Self.Width - 22, 2)",
        2,
        "Min(246, Parent.TemplateWidth - 26)",
        14,
        INK,
        fill=SOFT,
        r=10,
        pad=8,
    )
    text["props"].update(
        Fill=f"=If(Mod(ThisItem.Idx, 2) = 1, {PRIMARY[1:]}, {SOFT[1:]})",
        Color=f"=If(Mod(ThisItem.Idx, 2) = 1, {WHITE[1:]}, {INK[1:]})",
    )
    gallery = p.gallery(
        "galSdHistory",
        f"=With({{thread: {data}}}, If(varSdHistory, thread, LastN(thread, 4)))",
        46,
        None,
        None,
        320,
        184,
        [text],
    )
    gallery["props"]["ShowScrollbar"] = "=true"
    actions = [
        child(
            btn("History", "Ver historial", "Set(varSdHistory, true); Reset(galSdHistory)", 130, "ghost"),
            "Center",
            1,
        ),
        child(
            btn("Recent", "Ir al final", "Set(varSdHistory, false); Reset(galSdHistory)", 110, "outline"),
            "Center",
            1,
        ),
    ]
    return box(
        "Chat",
        [label("Title", "Soporte de pedidos", 16, bold=True), child(gallery), child(row("Actions", actions))],
        314,
        pad=14,
        frame=True,
    )


gallery_labels.update(
    MessageScroller="Historial de mensajes",
    SidebarCollapsible="Secciones",
    NavigationMenuDropdown="Destinos",
    UserMenu="Cuenta",
    WhatsNew="Versiones",
)
add(
    "MessageScroller",
    "Ver historial muestra ocho mensajes. Ir al final muestra los cuatro últimos. Sin seguimiento de streaming.",
    transcript(),
)
trace = accordion(
    [
        ("Consulta de inventario", "Se encontraron tres unidades disponibles."),
        ("Validación del pedido", "El pedido 120 está pagado."),
        ("Preparación", "Listo para recoger en tienda."),
    ]
)
add("Trace", "Expande las etapas de una operación simulada para inspeccionar el resultado.", trace)

section = "Adaptaciones de diseño"
preview = p.svg_img(
    "imgSdLandscape",
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 320 180'><rect width='320' height='180' fill='#e4e4e7'/><circle cx='235' cy='49' r='24' fill='white'/><path d='M0 130L90 40L230 180H0Z' fill='#a1a1aa'/><path d='M70 180L210 74L320 150V180Z' fill='#52525b'/></svg>",
    None,
    None,
    320,
    "Self.Width * 9 / 16",
    "Paisaje de ejemplo",
)
preview["props"].update(ImagePosition="=ImagePosition.Fill", **p.radius(10))
add("AspectRatio", "Imagen adaptable en proporción 16 a 9. Cambia el ancho para comprobarla.", preview)
native = sample("Select")
native["props"].update(
    Items='=["Español", "English", "Português"]', Default='={Value: "Español"}', AccessibleLabel='="Idioma"'
)
add(
    "NativeSelect",
    "Selector de idioma nativo de Power Apps mediante ModernDropdown. El menú lo dibuja la plataforma. A diferencia de Select, no replica el aspecto shadcn del menú.",
    native,
)
split = []
for key, title, flex in [
    ("List", "Lista", "Coalesce(varSdRatio, 2)"),
    ("Detail", "Detalle", "4 - Coalesce(varSdRatio, 2)"),
]:
    split.append(
        child(box(key, [label(key, title, 14, bold=True, align="Center")], 110, frame=True), "Stretch", flex)
    )
adjust = [
    child(btn(key, title, f"Set(varSdRatio, {value})", 90, "outline"), "Center", 1)
    for value, (key, title) in enumerate([("Reduce", "25 %"), ("Equal", "50 %"), ("Expand", "75 %")], 1)
]
add(
    "Resizable",
    "Ajusta el ancho del panel izquierdo con botones en lugar de arrastrar.",
    box("Split", [child(row("Panes", split, 124)), child(row("Adjust", adjust))], 194),
)

import sys
import shadcn_patterns as patterns
import shadcn_boards as boards
import shadcn_panels as panels

patterns.register(sys.modules[__name__])
panels.register(sys.modules[__name__], boards.register(sys.modules[__name__]))

variants = {}
for family, options in {
    "Table": "List Grid Compact",
    "SplitButton": "Joined",
    "Tabs": "Vertical Counts",
    "Stepper": "Vertical",
    "Slider": "Bubble",
    "Tooltip": "Help",
    "Rating": "Feedback",
    "Button": "Badge Secondary Outline Ghost Transparent Link Destructive Disabled Loading WithIcon Small Large",
    "Badge": "Secondary Destructive Outline Ghost Success Warning Info",
    "Alert": "Destructive Success Warning Info",
    "Toast": "Success Warning Info Error",
    "Drawer": "Bottom Left Right Center Filter Comments Actions",
    "Sheet": "Left Top Bottom",
    "Card": "Muted Action",
    "Item": "Muted",
    "Empty": "Muted",
    "Message": "Muted",
    "Progress": "Label Circle",
    "Select": "Muted Disabled",
    "Input": "Muted Disabled Floating",
    "Textarea": "Muted Disabled",
    "Field": "Invalid",
    "Password": "Reveal",
    "RadioGroup": "Vertical",
    "Switch": "Card",
    "Checkbox": "Card",
    "Questionnaire": "Multiple",
    "Attachment": "Multiple Types",
    "Accordion": "Multiple Steps Settings",
    "Toggle": "Ghost Favorite List",
    "Dialog": "Info Unsaved ConfirmText Bulk Progress Rating",
    "NavigationMenu": "Dropdown",
    "Sidebar": "Collapsible",
    "Pagination": "Numbered",
    "Skeleton": "List",
    "LauncherGrid": "Compact",
    "FilterBar": "Chips",
    "DataCard": "Details",
}.items():
    variants[family] = {opt.lower(): family + opt for opt in options.split()}
variants["Button"]["icon"] = "ButtonIcon"
variants["Drawer"]["center"] = "DialogForm"
variants["Toggle"]["list"] = "SwitchList"
variants["Sheet"]["right"] = "Sheet"
variants["Button"]["with-icon"] = variants["Button"].pop("withicon")

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", nargs="?", choices=[*library, *patterns.aliases])
    parser.add_argument("--instance")
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    parser.add_argument("--primary")
    parser.add_argument("--variant")
    parser.add_argument("--size", choices=("sm", "md", "lg"))
    parser.add_argument("--text")
    parser.add_argument("--action")
    parser.add_argument("--theme", type=json.loads, default={}, help="JSON token object")
    parser.add_argument("--describe", action="store_true")
    args = parser.parse_args()
    if not args.name:
        for group in dict.fromkeys(e[0] for e in library.values()):
            print(group, "·", ", ".join(k for k, v in library.items() if v[0] == group))
    elif args.describe:
        print("Variantes:", ", ".join(variants.get(args.name, {})) or "default")
        args.name = resolve_variant(args.name, args.variant)
        print(library[args.name][1])

        def tree(nodes, indent=""):
            for n in nodes:
                print(indent + n["name"], n["control"])
                tree(n["children"], indent + "  ")

        tree(library[args.name][2])
    else:
        print(
            emit(
                component(
                    args.name,
                    args.instance or "Sd" + args.name,
                    width=args.width,
                    height=args.height,
                    theme={**args.theme, **({"primary": args.primary} if args.primary else {})},
                    variant=args.variant,
                    size=args.size,
                    text=args.text,
                    action=args.action,
                )
            ),
            end="",
        )
