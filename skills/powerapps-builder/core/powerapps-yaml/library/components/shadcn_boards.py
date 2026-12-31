"""Record summaries, boards and planning views. Layout ideas from dashboards such as reui.io, drawn with our tokens.

Every component reads its rows from sample tables registered in `samples`: `component(..., data={"tasks": "colTasks"})`
replaces them everywhere at once. The columns of each table are listed in references/shadcn.md, "Your own data".
"""
from types import SimpleNamespace

# Studio test screens for these components, one list of columns per screen (component_sets.py).
groups = [
    ["KpiGrid RecordStrip", "LauncherGrid LauncherGridCompact"],
    ["DataCardDetails SegmentedBar", "SplitButtonJoined DateFilter RecordStepper FilterBarChips", "AttachmentTypes Tree"],
    ["TableGrouped", "SlotPicker RecordPreview"],
    ["KanbanBoard TableCompact"],
    ["EventCalendar"],
    ["Gantt"],
    ["ArchitectureDiagram"],
    ["ArchitectureDiagramPaper"],
    ["ActivityHistory"],
]
# {component: {data key: sample expression}}
samples = {}

# Fixed tint pairs: readable on light and dark surfaces, so a theme never has to define them.
TONES = {
    "success": ("DCFCE7", "166534"),
    "warning": ("FEF3C7", "92400E"),
    "danger": ("FEE2E2", "991B1B"),
    "info": ("DBEAFE", "1E40AF"),
}
NEUTRAL = ("EFEFEF", "404040")


def register(u):
    p, icons = u.p, u.icons
    child, btn, label, box, row = u.child, u.btn, u.label, u.box, u.row
    INK, MUTED, WHITE, SOFT, EDGE = u.INK, u.MUTED, u.WHITE, u.SOFT, u.EDGE
    # Secondary text under a hover tint. shadcn.component maps it to the theme's muted color.
    SUBTLE = u.SUBTLE
    CLEAR = u.CLEAR

    def quiet(n):
        """A click between rows makes Studio frame the whole gallery. Only the buttons inside show focus."""
        acts = [quiet(kid) for kid in n["children"]]
        kind = n["control"].split("@")[0]
        if kind == "Gallery":
            n["props"].update(Selectable="=false", TabIndex="=-1", FocusedBorderThickness="=0")
            n["focus_role"] = "child-actions" if any(acts) else "read-only"
        return kind == "Classic/Button" or any(acts)

    def add(name, note, root, *layers, **tables):
        samples[name] = tables
        for node in (root, *layers):
            quiet(node)
        u.add(name, note, root, *layers)

    def edit(n, **props):
        n["props"].update(props)
        return n

    def shown(n, formula):
        return edit(n, Visible="=" + formula)

    def table(columns, *rows):
        names = columns.split()
        return "Table(" + ", ".join(
            "{" + ", ".join(f"{k}: {v}" for k, v in zip(names, r)) + "}" for r in rows) + ")"

    def q(*texts):
        return [f'"{t}"' for t in texts]

    def glyph(name, color="#7F7F7F"):
        """A Lucide icon as an image expression. The mid gray keeps 3:1 on light and dark surfaces."""
        return p.convert(icons.svg(name, 1.8).replace("currentColor", color))[1:]

    def tinted(name, color):
        """An icon whose stroke is a formula that returns a hex text."""
        return ('"data:image/svg+xml;utf8," & EncodeUrl("'
                + icons.svg(name, 2).replace("currentColor", f'" & {color} & "') + '")')

    def tone(value, part):
        pairs = ", ".join(f'"{k}", {p.rgba(v[part])[1:]}' for k, v in TONES.items())
        return f"Switch({value}, {pairs}, {p.rgba(NEUTRAL[part])[1:]})"

    def tone_hex(value):
        pairs = ", ".join(f'"{k}", "#{v[1]}"' for k, v in TONES.items())
        return f'Switch({value}, {pairs}, "#{NEUTRAL[1]}")'

    def text(key, s, x, y, w, h=20, size=13, color=INK, bold=False, align="Left", clip=True):
        """One line at an exact place of a card or row. A formula is cut with an ellipsis when it does not fit."""
        value = s
        if clip and s.startswith("="):
            value = p.ellipsis(s[1:], f"Self.Width / {round(size * 0.56, 2)}")
        n = p.label_mid("lblSd" + key, value, x, y, w, h, size, color, "Semibold" if bold else "Normal", align)
        if value is not s:
            n["props"]["AccessibleLabel"] = s
        return n

    def chip(key, value, tint, x, y, w=None, h=22, align="Center"):
        n = p.label_mid("lblSd" + key, "=" + value, x, y, w or f"Len({value}) * 6.8 + 16", h, 12,
                        "=" + tone(tint, 1), "Semibold", align, "=" + tone(tint, 0), 6)
        return n

    def pic(key, value, x, y, size=18):
        return p.image("imgSd" + key, "=" + value, x, y, size, size, "")

    def tile(key, value, x, y, size=36, fill=SOFT, icon=18):
        inner = p.image("imgSd" + key, "=" + value, "(Parent.Width - Self.Width) / 2",
                        "(Parent.Height - Self.Height) / 2", icon, icon, "")
        return p.manual("conSd" + key, [inner], x, y, size, size, fill=fill, r=8)

    def dot(key, fill, x, y, size=8):
        return p.manual("conSd" + key, [], x, y, size, size, fill="=" + fill, r=size // 2)

    def gallery(key, items, ts, w, h, kids, name, **props):
        return edit(p.gallery("galSd" + key, "=" + items, ts, None, None, w, h, kids, label=name), **props)

    def hit(key, tip, action, r=8):
        return edit(u.tap(key, tip, action), **p.radius(r))

    def icon_button(key, value, tip, action, x, y, size=32):
        """Icon under one transparent button, at an exact place of a card."""
        return p.manual("conSd" + key, [
            p.image("imgSd" + key, "=" + value, "(Parent.Width - Self.Width) / 2",
                    "(Parent.Height - Self.Height) / 2", 16, 16, ""),
            hit(key, tip, action, 6)], x, y, size, size)

    def cell(key, kids, w, h, frame=True, fill=None):
        """A card inside a gallery cell, 2 px away from its edges so Studio does not cut the border."""
        return p.manual("conSd" + key, kids, 2, 2, w + " - 4", h, fill=fill or (WHITE if frame else None),
                        r=10 if frame else 0, border=EDGE if frame else None)

    def beside_bar(name):
        """Width of the cards of a list that scrolls: while it does, they end before its bar, which Studio draws over the row."""
        g = "galSd" + name
        return f"{g}.Width - If({g}.AllItemsCount * {g}.TemplateHeight > {g}.Height, 12, 0)"

    def initials(value):
        return (f'Upper(Left({value}, 1) & If(CountRows(Split({value}, " ")) > 1, '
                f'Left(Last(Split({value}, " ")).Value, 1), ""))')

    def top(n):
        return edit(n, LayoutJustifyContent="=LayoutJustifyContent.Start")

    # Cards ----------------------------------------------------------------------------------------------------------
    u.section = "Resúmenes y accesos"

    kpis = table(
        "Glyph Label Value Trend Direction Tone Period",
        [glyph("package"), *q("Pedidos", "1 246", "23,1 %", "up", "success", "frente a 2025")],
        [glyph("truck"), *q("Entregas a tiempo", "96,7 %", "1,4 %", "up", "success", "este mes")],
        [glyph("clock"), *q("Pendientes", "329", "0,4 %", "down", "danger", "esta semana")],
        [glyph("undo-2"), *q("Devoluciones", "18", "5,8 %", "down", "success", "esta semana")],
    )

    def columns(width, items, *steps):
        """Columns for a width: steps are (minimum width, columns), widest first. Never more columns than rows."""
        out = "1"
        for least, count in reversed(steps):
            out = f"If({width} >= {least}, {count}, {out})"
        return f"Max(1, Min(CountRows({items}), {out}))"

    def tiled(key, items, ts, kids, name, *steps):
        g = "galSd" + key
        cols = columns("Self.Width", items, *steps)
        return gallery(key, items, ts, 320, f"RoundUp(CountRows({items}) / {cols}, 0) * {ts}", kids, name,
                       WrapCount="=" + cols), f"({g}.Width / {columns(g + '.Width', items, *steps)})"

    steps = ((760, 4), (380, 2))
    _, w = tiled("Kpis", kpis, 156, [], "", *steps)
    trend = "ThisItem.Tone"
    trend_icon = (f'If(ThisItem.Direction = "down", {tinted("trending-down", tone_hex(trend))}, '
                  f'{tinted("trending-up", tone_hex(trend))})')
    badge = shown(p.manual("conSdTrend", [
        pic("Trend", trend_icon, 7, 5, 12),
        text("Trend", "=ThisItem.Trend", 23, 1, "Parent.Width - 28", 20, 12, "=" + tone(trend, 1), True, clip=False),
    ], 14, 116, "Len(ThisItem.Trend) * 6.8 + 32", 22, fill="=" + tone(trend, 0), r=6), "!IsBlank(ThisItem.Trend)")
    view, _ = tiled("Kpis", kpis, 156, [cell("Kpi", [
        tile("KpiIcon", "ThisItem.Glyph", 14, 14, 32),
        text("Label", "=ThisItem.Label", 56, 20, "Parent.Width - 68", 20, 13, MUTED),
        text("Value", "=ThisItem.Value", 14, 62, "Parent.Width - 28", 42, 28, INK, True),
        badge,
        text("Period", "=ThisItem.Period", "conSdTrend.X + conSdTrend.Width + 8", 117,
             "Max(0, Parent.Width - Self.X - 8)", 20, 12, MUTED),
    ], w, 152)], "Indicadores", *steps)
    add("KpiGrid",
        "Indicadores con icono, valor, tendencia y periodo. De una a cuatro columnas según el ancho.",
        edit(top(box("Kpis", [child(view)], "galSdKpis.Height + 8", 880, pad=4, frame=True)), Fill=SOFT),
        kpis=kpis)

    facts = table(
        "Idx Label Value Glyph Tone CanCopy",
        ["1", *q("Estado", "Aprobado", "", "success"), "false"],
        ["2", *q("Solicitante", "Elena Ruiz"), glyph("user"), '""', "false"],
        ["3", *q("Correo", "elena@example.com"), glyph("mail"), '""', "true"],
        ["4", *q("Área", "Compras"), glyph("building-2"), '""', "false"],
        ["5", *q("Vence", "30 abr 2026"), glyph("calendar-days"), '""', "false"],
    )
    steps = ((800, 5), (520, 3), (320, 2))
    _, w = tiled("Facts", facts, 72, [], "", *steps)
    lead = 'If(!IsBlank(ThisItem.Tone), 14, !IsBlank(ThisItem.Glyph), 24, 0)'
    per_row = columns("galSdFacts.Width", facts, *steps)
    view, _ = tiled("Facts", facts, 72, [
        shown(p.rect("recSdDivider", 0, 12, 1, 48, EDGE), f"Mod(ThisItem.Idx - 1, {per_row}) > 0"),
        text("Fact", "=ThisItem.Label", 16, 12, w + " - 24", 18, 12, MUTED),
        shown(dot("FactTone", tone("ThisItem.Tone", 1), 16, 43), "!IsBlank(ThisItem.Tone)"),
        shown(pic("Fact", "ThisItem.Glyph", 16, 38, 16), "IsBlank(ThisItem.Tone) && !IsBlank(ThisItem.Glyph)"),
        text("FactValue", "=ThisItem.Value", "16 + " + lead, 35,
             f"{w} - 24 - {lead} - If(ThisItem.CanCopy, 28, 0)", 24, 14, INK, True),
        shown(icon_button("Copy", glyph("copy"), '="Copiar " & ThisItem.Label',
                          'Copy(ThisItem.Value); Notify("Copiado")', w + " - 36", 31), "ThisItem.CanCopy"),
    ], "Datos del registro", *steps)
    add("RecordStrip",
        "Datos clave de un registro en columnas, para la cabecera de un detalle. Copia los valores marcados.",
        top(box("Strip", [child(view)], "galSdFacts.Height + 4", 880, pad=2, frame=True)),
        facts=facts)

    links = table(
        "Id Title Detail Glyph Accent",
        ["1", *q("Pedidos", "Revisa compras y cambios de estado."), glyph("shopping-bag", "white"), '"#15803D"'],
        ["2", *q("Reportes", "Analiza el avance semanal y mensual."), glyph("chart-column", "white"), '"#4338CA"'],
        ["3", *q("Inventario", "Controla existencias y reposiciones."), glyph("package", "white"), '"#B45309"'],
        ["4", *q("Configuración", "Gestiona usuarios, roles y accesos."), glyph("settings-2", "white"), '"#525252"'],
    )
    go = "Set(varSdLink, ThisItem.Id)"
    for compact in (False, True):
        ts = 108 if compact else 164
        steps = ((560, 4), (200, 2)) if compact else ((520, 2),)
        _, w = tiled("Links", links, ts, [], "", *steps)
        kids = [tile("LinkIcon", "ThisItem.Glyph", 14, 14, 36, "=ColorValue(ThisItem.Accent)"),
                text("Link", "=ThisItem.Title", 14, 66, "Parent.Width - 28", 24, 14 if compact else 15, INK, True)]
        if not compact:
            kids += [text("LinkDetail", "=ThisItem.Detail", 14, 92, "Parent.Width - 28", 20, 13, SUBTLE),
                     text("LinkGo", "Abrir", 14, 124, 48, 20, 13, INK, True),
                     pic("LinkGo", glyph("arrow-right"), 56, 127, 14)]
        kids.append(hit("Link", "=ThisItem.Title", go, 10))
        view, _ = tiled("Links", links, ts, [cell("Link", kids, w, ts - 4)], "Accesos", *steps)
        add("LauncherGrid" + ("Compact" if compact else ""),
            "Accesos solo con icono y título." if compact else
            "Accesos con icono de color, título y descripción. Cambia la acción de btnSdLink por Navigate.",
            edit(top(box("Links", [child(view)], "galSdLinks.Height + 8", 720, pad=4, frame=True)), Fill=SOFT),
            links=links)

    details = table(
        "Glyph Value Hint Tag Tone",
        [glyph("map-pin"), *q("Av. Central 135, Lima", "", "Oficina", "info")],
        [glyph("clock"), *q("37 min", "hace 24 min", "", "")],
        [glyph("package"), *q("OC-2048", "Seguimiento activo", "", "")],
    )
    value_w = "Min(Len(ThisItem.Value) * 8.4 + 8, galSdDetails.Width - 40)"
    rows = gallery("Details", details, 34, 320, f"CountRows({details}) * 34", [
        pic("Detail", "ThisItem.Glyph", 4, 9, 16),
        text("DetailValue", "=ThisItem.Value", 30, 6, value_w, 22, 14, INK),
        shown(chip("DetailTag", "ThisItem.Tag", "ThisItem.Tone", f"36 + {value_w}", 6), "!IsBlank(ThisItem.Tag)"),
        shown(text("DetailHint", "=ThisItem.Hint", f"36 + {value_w}", 6,
                   f"Max(0, galSdDetails.Width - 40 - {value_w})", 22, 13, MUTED), "IsBlank(ThisItem.Tag)"),
    ], "Datos de la entrega")
    head = p.manual("conSdHead", [
        pic("Head", glyph("package"), 14, 14, 16),
        text("Title", "Datos de la entrega", 38, 11, "Parent.Width - 86", 22, 14, INK, True),
        icon_button("More", glyph("ellipsis-vertical"), "Acciones de la ficha",
                    "Set(varSdMenu, !Coalesce(varSdMenu, false))", "Parent.Width - 40", 6),
    ], h=44)
    body = top(box("Body", [
        child(rows),
        label("NotesTitle", "Notas", 14, INK, True),
        label("Notes", "Entrega confirmada en recepción. La foto está en el pedido.", 13, MUTED),
    ], f"CountRows({details}) * 34 + lblSdNotes.Height + 66", pad=14, frame=True))
    closed = "Set(varSdMenu, false)"
    options = table("Title", q("Editar"), q("Duplicar"), q("Archivar"))
    menu = u.menu("=" + options, closed + "; Notify(ThisItem.Title)", 132, "Options")
    card = top(box("Card", [child(head), child(body)], "Parent.Height - 2", "Parent.Width - 2", gap=0, pad=3, frame=True))
    edit(card, X="=1", Y="=1", Fill=SOFT)
    outside = p.button("btnSdAway", "", 0, 0, "Parent.Width", "Parent.Height", 14, CLEAR, CLEAR, closed, r=0)
    edit(outside, Tooltip='="Cerrar menú"', Visible="=varSdMenu")
    panel = box("Options", [child(menu)], 140, 180, pad=4, frame=True)
    edit(panel, X="=Parent.Width - Self.Width - 10", Y="=44", Visible="=varSdMenu")
    add("DataCardDetails", "Ficha con encabezado, menú de acciones y filas de icono y dato.",
        p.manual("conSdDetails", [card, outside, panel], w=440, h="conSdBody.Height + 52"), details=details)

    parts = table(
        "Idx Label Amount Hex",
        ["1", '"Completado"', "42", '"#1D4ED8"'], ["2", '"En curso"', "26", '"#3B82F6"'],
        ["3", '"En revisión"', "18", '"#93C5FD"'], ["4", '"Pendiente"', "14", '"#A3A3A3"'],
    )
    total = f"Sum({parts}, Amount)"
    # One drawing with no text: every number goes through Text(..., "en-US") because the user's locale writes 12,5.
    number = '"0.0", "en-US")'
    bar = f'''=With({{whole: Max(1, {total})}},
    "data:image/svg+xml;utf8," & EncodeUrl("<svg xmlns='http://www.w3.org/2000/svg' preserveAspectRatio='none' viewBox='0 0 1000 12'>" &
    Concat({parts} As part,
        "<rect y='0' height='12' x='" & Text(Sum(Filter({parts} As prior, prior.Idx < part.Idx), Amount) / whole * 1000, {number} & "' width='" & Text(Max(0, part.Amount / whole * 1000 - 6), {number} & "' fill='" & part.Hex & "'/>") &
    "</svg>"))'''
    legend = gallery("Parts", parts, 34, 320, f"CountRows({parts}) * 34", [
        dot("Part", "ColorValue(ThisItem.Hex)", 2, 13),
        text("Part", "=ThisItem.Label", 20, 6, "galSdParts.Width - 136", 22, 13, INK),
        text("PartAmount", '=Text(ThisItem.Amount, "#,##0")', "galSdParts.Width - 112", 6, 52, 22, 13, INK, True,
             "Right", clip=False),
        text("PartShare", f'=Text(ThisItem.Amount / Max(1, {total}) * 100, "0") & " %"', "galSdParts.Width - 56", 6, 54, 22, 13,
             MUTED, align="Right", clip=False),
    ], "Distribución")
    add("SegmentedBar", "Reparte un total por categorías, con su porcentaje y leyenda.",
        top(box("Parts", [
            label("Title", "Solicitudes por estado", 14, MUTED),
            label("Total", f'=Text({total}, "#,##0")', 28, INK, True),
            child(edit(p.image("imgSdBar", bar, None, None, 320, 12, "Reparto por estado", r=4, position="Stretch"))),
            child(legend),
        ], f"CountRows({parts}) * 34 + 142", 400, gap=10, pad=18, frame=True)), parts=parts)

    # Lists ----------------------------------------------------------------------------------------------------------
    u.section = "Listas con filtros y jerarquía"

    projects = table("Title Stage Area", q("Sitio web", "En curso", "Marketing"), q("Inventario", "Pendiente", "Logística"),
                     q("Informe anual", "Completado", "Finanzas"), q("Campaña", "En curso", "Finanzas"))

    def pick(key, first, tip, values):
        return u.modern("Dropdown", "drpSd" + key, Items="=[" + ", ".join(q(first, *values)) + "]",
                        ItemDisplayText="=ThisItem.Value", Default='={Value: "' + first + '"}',
                        AccessibleLabel=f'="{tip}"')

    def on(key):
        return f'!StartsWith(drpSd{key}.Selected.Value, "Tod")'

    def filter_chip(key, name):
        """As wide as its text. A horizontal gallery gives every tile the same width."""
        value = f'"{name}: " & drpSd{key}.Selected.Value'
        return shown(child(p.manual("conSdChip" + key, [
            text("Chip" + key, "=" + value, 12, 3, "Parent.Width - 42", 22, 13, INK, clip=False),
            icon_button("Drop" + key, glyph("x"), "Quitar filtro " + name, f"Reset(drpSd{key})", "Parent.Width - 30", 0, 28),
        ], w=f"Len({value}) * 6.8 + 48", h=30, fill=SOFT, border=EDGE, r=8), "Center"), on(key))

    any_on = f"({on('Stage')} || {on('Area')})"
    found = (f'Filter({projects}, (StartsWith(drpSdStage.Selected.Value, "Tod") || Stage = drpSdStage.Selected.Value) '
             '&& (StartsWith(drpSdArea.Selected.Value, "Tod") || Area = drpSdArea.Selected.Value))')
    chips = edit(row("Chips", [filter_chip("Stage", "Estado"), filter_chip("Area", "Área")], 40, gap=8, pad=2),
                 LayoutOverflowX="=LayoutOverflow.Scroll", LayoutJustifyContent="=LayoutJustifyContent.Start")
    clean = btn("Clear", "Limpiar", "Reset(drpSdStage); Reset(drpSdArea)", 92, "ghost", 36)
    strip = shown(child(row("Active", [child(chips, "Center", 1), child(clean, "Center")], 44)), any_on)
    lines = gallery("Rows", found, 44, 320, 176, [
        text("Name", "=ThisItem.Title", 8, 11, "galSdRows.Width - 240", 22, 14, INK, True),
        text("Area", "=ThisItem.Area", "galSdRows.Width - 226", 11, 104, 22, 13, MUTED),
        text("Stage", "=ThisItem.Stage", "galSdRows.Width - 116", 11, 108, 22, 13, MUTED, align="Right"),
        p.rect("recSdRule", 0, 43, "galSdRows.Width", 1, EDGE),
    ], "Resultados")
    none = shown(label("None", "Ningún proyecto coincide con los filtros.", 13, MUTED), f"IsEmpty({found})")
    add("FilterBarChips", "Dos filtros con sus valores activos como etiquetas que se quitan una a una o todas a la vez.",
        top(box("Filters", [
            child(row("Pickers", [child(pick("Stage", "Todos los estados", "Estado",
                                             ["Pendiente", "En curso", "Completado"]), "Center", 1),
                                  child(pick("Area", "Todas las áreas", "Área",
                                             ["Marketing", "Logística", "Finanzas"]), "Center", 1)], 44)),
            strip, none, child(lines),
        ], f"If({any_on}, 316, 264)", 480, pad=14, frame=True)), projects=projects)

    files = table("Name SizeText", q("Contrato marco.pdf", "1,2 MB"), q("Presupuesto.xlsx", "340 KB"),
                  q("Acta de reunión.docx", "88 KB"), q("Fachada.png", "2,4 MB"))
    ending = 'Lower(Last(Split(ThisItem.Name, ".")).Value)'
    kinds = [("pdf", "B91C1C"), ("xls", "15803D"), ("csv", "15803D"), ("doc", "1D4ED8"), ("ppt", "C2410C"),
             ("png", "7E22CE"), ("jpg", "7E22CE"), ("jpe", "7E22CE")]
    kind_fill = f"Switch(Left({ending}, 3), " + ", ".join(f'"{k}", {p.rgba(c)[1:]}' for k, c in kinds) + \
        f", {p.rgba('525252')[1:]})"
    paper = p.label_mid("lblSdKind", f"=Upper(Left({ending}, 4))", 10, 10, 40, 36, 12, "=RGBA(255, 255, 254, 1)",
                        "Semibold", "Center", "=" + kind_fill, 8)
    kept = f"Filter({files}, !(Name in colSdRemoved.Name))"
    add("AttachmentTypes",
        "Archivos con una etiqueta de color según su extensión. Acepta como datos la propiedad Attachments de un adjunto.",
        top(box("Files", [label("Title", f'="Archivos · " & CountRows({kept})', 14, INK, True), child(gallery(
            "Files", kept, 60, 320, f"Max(1, CountRows({kept})) * 60", [cell("File", [
                paper,
                text("FileName", "=ThisItem.Name", 60, 8, "Parent.Width - 104", 22, 14, INK, True),
                text("FileSize", "=ThisItem.SizeText", 60, 28, "Parent.Width - 104", 18, 12, MUTED),
                icon_button("Remove", glyph("trash-2"), '="Quitar " & ThisItem.Name',
                            "Collect(colSdRemoved, {Name: ThisItem.Name})", "Parent.Width - 42", 12),
            ], "galSdFiles.Width", 56)], "Archivos"))], "galSdFiles.Height + 40", 400, gap=10, pad=4)), files=files)

    nodes = table(
        "Title Path", q("Operaciones", "1/"), q("Compras", "1/1/"), q("Contratos", "1/1/1/"), q("Proveedores", "1/1/2/"),
        q("Logística", "1/2/"), q("Finanzas", "2/"), q("Tesorería", "2/1/"), q("Presupuesto", "2/2/"), q("Personas", "3/"))
    under = "StartsWith({0}.Path, {1}.Path) && {0}.Path <> {1}.Path"
    open_nodes = (f"Filter({nodes} As node, IsEmpty(Filter(colSdClosed As shut, {under.format('node', 'shut')})))")
    kids_of = f"!IsEmpty(Filter({nodes} As kid, {under.format('kid', 'ThisItem')}))"
    depth = '(Len(ThisItem.Path) - Len(Substitute(ThisItem.Path, "/", "")) - 1) * 20'
    shut_now = "ThisItem.Path in colSdClosed.Path"
    tree = gallery("Nodes", open_nodes, 38, 320, f"Min(CountRows({open_nodes}), 10) * 38", [p.manual("conSdNode", [
        shown(pic("Fold", f'If({shut_now}, {glyph("chevron-right")}, {glyph("chevron-down")})', "6 + " + depth, 10, 14),
              kids_of),
        pic("Node", f'If({kids_of}, {glyph("folder")}, {glyph("file-text")})', "26 + " + depth, 9, 16),
        text("Node", "=ThisItem.Title", "50 + " + depth, 6, "Max(0, Parent.Width - Self.X - 8)", 22, 14, INK),
        hit("Node", "=ThisItem.Title", f"Set(varSdNode, ThisItem.Path); If({kids_of}, If({shut_now}, "
            "RemoveIf(colSdClosed, Path = ThisItem.Path), Collect(colSdClosed, {Path: ThisItem.Path})))", 6),
    ], 0, 1, "galSdNodes.Width", 36, fill=f"=If(varSdNode = ThisItem.Path, {SOFT[1:]}, {CLEAR[1:]})", r=7)],
        "Estructura", ShowScrollbar="=true")
    add("Tree", "Jerarquía de cualquier profundidad. Pulsa una rama para seleccionarla y abrirla o cerrarla.",
        top(box("Tree", [label("Title", "Áreas", 14, INK, True), child(tree)],
                "galSdNodes.Height + 54", 360, gap=8, pad=12, frame=True)), nodes=nodes)

    accounts = table(
        "Id Title Owner Region Stage Tone Amount",
        ["1", *q("Andina S.A.", "Elena Ruiz", "Norte", "Activo", "success"), "42000"],
        ["2", *q("Costa Verde", "Diego Paz", "Norte", "En riesgo", "warning"), "18500"],
        ["3", *q("Grupo Lima", "Ana Flores", "Centro", "Activo", "success"), "61200"],
        ["4", *q("Nexo", "Elena Ruiz", "Centro", "Vencido", "danger"), "9800"],
        ["5", *q("Sierra Sur", "Diego Paz", "Sur", "Activo", "success"), "27400"],
    )
    money = '"#,##0"'
    of_group = f"Filter({accounts}, Region = ThisItem.Group)"
    folded = "ThisItem.Group in colSdFolded.Name"
    # One flat list with a row per group and a row per account. Studio does not grow the rows of a flexible-height
    # gallery around a nested gallery: it drew the accounts on top of their group. Item is always an account, so both
    # kinds of row have the same columns.
    group_rows = (f"ForAll(Distinct({accounts}, Region) As area, {{Group: area.Value, Spot: 0, Name: area.Value, "
                  f"Item: LookUp({accounts}, Region = area.Value)}})")
    account_rows = (f"ForAll(Filter({accounts} As opened, !(opened.Region in colSdFolded.Name)) As account, "
                    "{Group: account.Region, Spot: 1, Name: account.Title, Item: account})")
    lines = (f'SortByColumns(Ungroup(Table({{Rows: {group_rows}}}, {{Rows: {account_rows}}}), Rows), '
             '"Group", SortOrder.Ascending, "Spot", SortOrder.Ascending, "Name", SortOrder.Ascending)')
    gw = "galSdLines.Width"
    wide = gw + " >= 560"
    group_line = shown(p.manual("conSdGroup", [
        pic("Fold", f'If({folded}, {glyph("chevron-right")}, {glyph("chevron-down")})', 10, 13, 16),
        text("Group", f'=ThisItem.Group & " · " & CountRows({of_group})', 34, 10, "Parent.Width - 160", 22, 14, INK, True),
        text("Subtotal", f"=Text(Sum({of_group}, Amount), {money})", "Parent.Width - 112", 10, 100, 22, 14, INK, True,
             "Right", clip=False),
        hit("Fold", "=ThisItem.Group", f"If({folded}, RemoveIf(colSdFolded, Name = ThisItem.Group), "
            "Collect(colSdFolded, {Name: ThisItem.Group}))", 6),
    ], 0, 1, gw, 42, fill=SOFT, r=6), "ThisItem.Spot = 0")
    account_line = shown(p.manual("conSdAccount", [
        text("Account", "=ThisItem.Item.Title", 34, 11, f"{gw} - If({wide}, 390, 250)", 22, 14, INK),
        shown(text("Owner", "=ThisItem.Item.Owner", f"{gw} - 344", 11, 120, 22, 13, SUBTLE), wide),
        chip("Stage", "ThisItem.Item.Stage", "ThisItem.Item.Tone", f"{gw} - 210", 11),
        text("Amount", f"=Text(ThisItem.Item.Amount, {money})", f"{gw} - 112", 11, 100, 22, 14, INK, align="Right",
             clip=False),
        p.rect("recSdLine", 0, 43, gw, 1, EDGE),
        u.table_target("btnSdMember", gw + " - If(galSdLines.AllItemsCount > 12, 14, 0)", 43, "Set(varSdAccount, ThisItem.Item.Id)", "=ThisItem.Item.Title",
                       "varSdAccount = ThisItem.Item.Id"),
    ], 0, 0, gw, 44), "ThisItem.Spot = 1")
    rows = gallery("Lines", lines, 44, 320, f"Min(CountRows({lines}), 12) * 44", [group_line, account_line],
                   "Cuentas por región", ShowScrollbar="=true")
    heads = child(p.manual("conSdHeads", [
        text("HeadAccount", "Cuenta", 34, 4, 120, 20, 12, MUTED),
        shown(text("HeadOwner", "Responsable", f"{gw} - 344", 4, 120, 20, 12, MUTED), wide),
        text("HeadStage", "Estado", f"{gw} - 210", 4, 80, 20, 12, MUTED),
        text("HeadAmount", "Importe", f"{gw} - 112", 4, 100, 20, 12, MUTED, align="Right"),
    ], h=28))
    total = child(p.manual("conSdTotal", [
        text("TotalName", "Total", 34, 9, 120, 22, 14, INK, True),
        text("TotalAmount", f"=Text(Sum({accounts}, Amount), {money})", "Parent.Width - 132", 9, 120, 22, 14, INK, True,
             "Right", clip=False),
    ], h=40))
    add("TableGrouped", "Tabla agrupada con subtotales. Pulsa un grupo para plegarlo y una fila para seleccionarla.",
        top(box("Table", [label("Title", "Cuentas por región", 16, INK, True), heads, child(rows), total],
                "galSdLines.Height + 142", 720, gap=8, pad=14, frame=True)), accounts=accounts)

    # Planning -------------------------------------------------------------------------------------------------------
    u.section = "Tableros y planificación"

    stages = table("Idx Stage Tone", ["1", *q("Pendiente", "")], ["2", *q("En curso", "info")],
                   ["3", *q("En revisión", "warning")], ["4", *q("Completado", "success")])
    tasks = table(
        "Id Title Stage Owner Due Priority Tone",
        ["1", *q("Definir alcance", "Pendiente", "Elena Ruiz", "12 abr", "Alta", "danger")],
        ["2", *q("Cotizar equipos", "Pendiente", "Diego Paz", "15 abr", "Media", "warning")],
        ["3", *q("Migrar inventario", "En curso", "Ana Flores", "18 abr", "Alta", "danger")],
        ["4", *q("Validar accesos", "En revisión", "Diego Paz", "20 abr", "Baja", "info")],
        ["5", *q("Publicar guía", "Completado", "Elena Ruiz", "05 abr", "Media", "warning")],
    )
    lane = (f"Filter({tasks} As task, Coalesce(LookUp(colSdMoves, TaskId = task.Id, Stage), task.Stage) = "
            "ThisItem.Stage)")
    here = f"LookUp({stages}, Stage = lblSdLane.Text, Idx)"

    def move(key, step, name, tip, x):
        goal = f"LookUp({stages}, Idx = {here} + {step}, Stage)"
        button = icon_button(key, glyph(name), f'="{tip}: " & ThisItem.Title',
                             # The first write can take the row out of this gallery, so both values are read before it.
                             f"With({{movedId: ThisItem.Id, goalStage: {goal}}}, RemoveIf(colSdMoves, TaskId = movedId); "
                             "Collect(colSdMoves, {TaskId: movedId, Stage: goalStage}))", x, 82, 30)
        return shown(button, f"!IsBlank({goal})")

    cards = gallery("Cards", lane, 126, "Parent.Width - 12", "Parent.Height - 50", [cell("Task", [
        text("Task", "=ThisItem.Title", 12, 10, "Parent.Width - 24", 22, 14, INK, True),
        chip("Priority", "ThisItem.Priority", "ThisItem.Tone", 12, 40),
        text("Due", "=ThisItem.Due", "Parent.Width - 92", 41, 80, 20, 12, SUBTLE, align="Right"),
        p.label_mid("lblSdOwner", "=" + initials("ThisItem.Owner"), 12, 83, 28, 28, 12, INK, "Semibold", "Center",
                    SOFT, 14, extra={"AccessibleLabel": "=ThisItem.Owner"}),
        # The hover covers the whole card; the move buttons come later, so they stay on top of it.
        hit("Task", "=ThisItem.Title", "Set(varSdTask, ThisItem.Id)", 9),
        move("Back", -1, "arrow-left", "Retroceder", "Parent.Width - 72"),
        move("Forward", 1, "arrow-right", "Avanzar", "Parent.Width - 40"),
    ], beside_bar("Cards"), 120)], "Tarjetas")
    edit(cards, X="=6", Y="=46", ShowScrollbar="=true")
    lanes = gallery("Lanes", stages, "recSdStep.Width", 320, "Parent.Height - 24", [p.manual("conSdLane", [
        dot("LaneTone", tone("ThisItem.Tone", 1), 14, 19),
        p.label_mid("lblSdLane", "=ThisItem.Stage", 30, 12, "Parent.Width - 80", 22, 14, INK, "Semibold"),
        p.label_mid("lblSdCount", f"=CountRows({lane})", "Parent.Width - 42", 12, 30, 22, 12, INK, "Semibold",
                    "Center", WHITE, 6),
        shown(text("Vacant", "Sin tarjetas", 14, 56, "Parent.Width - 28", 22, 13, SUBTLE), f"IsEmpty({lane})"),
        cards,
    ], 4, 0, "recSdStep.Width - 8", "galSdLanes.Height - 12", fill=SOFT, r=10)], "Tablero",
        ShowScrollbar="=true")
    lanes["variant"] = "Horizontal"
    # TemplateSize cannot hold commas, so the column width is measured by a hidden rectangle (layout.md).
    ruler = shown(child(p.rect("recSdStep", None, None, f"Max(236, (conSdBoard.Width - 24) / CountRows({stages}))", 1,
                               EDGE), "Start"), "false")
    add("KanbanBoard",
        "Tarjetas por estado. Las flechas mueven la tarjeta de columna: Power Apps no arrastra controles.",
        top(box("Board", [ruler, child(lanes)], 500, 1080, gap=0, pad=12, frame=True)), stages=stages, tasks=tasks)

    month = u.month
    first_cell = f"DateAdd({month}, ThisItem.Value - Weekday({month}, StartOfWeek.Monday), TimeUnit.Days)"
    in_month = f"Month({first_cell}) = Month({month})"
    chosen = "Coalesce(varSdDay, Today())"

    def month_grid(key, ts, day, name):
        """Six week rows with seven days each; ThisItem.Value runs from 1 to 42. One gallery with WrapCount 7 is
        simpler, but Studio keeps wrapped tiles at about 50 px or more and a phone would lose the Sunday column."""
        week = gallery(key, "Sequence(7, (ThisItem.Value - 1) * 7 + 1)", "Self.Width / 7", f"galSd{key}Weeks.Width",
                       ts, [day], name)
        week["variant"] = "Horizontal"
        return gallery(key + "Weeks", "Sequence(6)", ts, 320, 6 * ts, [edit(week, X="=0", Y="=0")], name)

    def arrow(key, offset):
        holder = u.move_month(key, offset)
        drawing = holder["children"][0]["props"]
        drawing["Image"] = drawing["Image"].replace("#171717", "#7F7F7F")
        return holder

    def month_bar(today=True):
        name = label("Month", f'=Text({month}, "mmmm yyyy", "es-PE")', 16, INK, True)
        kids = [child(box("Caption", [name], 40), "Center", 1)]
        if today:
            kids.append(child(btn("Today", "Hoy", "Set(varSdDay, Today()); Set(varSdMonth, Date(Year(Today()), "
                                  "Month(Today()), 1))", 72, "outline", 36), "Center"))
        return child(row("MonthBar", [*kids, arrow("Prior", -1), arrow("Later", 1)], 48))

    def weekdays(align="Center"):
        names = [("Mon", "Lu"), ("Tue", "Ma"), ("Wed", "Mi"), ("Thu", "Ju"), ("Fri", "Vi"), ("Sat", "Sá"), ("Sun", "Do")]
        return child(row("Week", [child(edit(label(k, v, 12, MUTED, align=align), PaddingLeft="=9" if align == "Left" else "=0"), "Center", 1) for k, v in names], 24,
                         gap=0, pad=0))

    def in_this_month(day):
        return f"Date(Year(Today()), Month(Today()), {day})"

    events = table(
        "Id Title Day Slot Place Tone",
        ["1", '"Comité semanal"', in_this_month(4), *q("09:00", "Sala Norte", "info")],
        ["2", '"Cierre de compras"', in_this_month(9), *q("17:00", "En línea", "danger")],
        ["3", '"Capacitación"', "Today()", *q("10:00", "Auditorio", "success")],
        ["4", '"Entrevista"', "Today()", *q("12:30", "Sala Sur", "warning")],
        ["5", '"Revisión de avance"', "Today()", *q("16:00", "En línea", "info")],
        ["6", '"Inventario"', in_this_month(23), *q("08:00", "Almacén", "warning")],
    )
    of_day = f"Filter({events} As slot, slot.Day = {first_cell})"
    agenda = f'SortByColumns(Filter({events} As slot, slot.Day = {chosen}), "Slot", SortOrder.Ascending)'
    split = "conSdPlanner.Width >= 720"
    roomy = "galSdDays.Width >= 420"
    picked = f"{first_cell} = {chosen}"

    def event_chip(n, record, y):
        c = p.label_mid(f"lblSdEvent{n}", p.ellipsis(f"{record}.Title", "(Self.Width - 8) / 6.6"), 3, y, "Parent.Width - 6", 18, 12,
                        "=" + tone(record + ".Tone", 1), "Normal", "Left", "=" + tone(record + ".Tone", 0), 4)
        return shown(edit(c, PaddingLeft="=5", AccessibleLabel=f"={record}.Title"), f"{roomy} && CountRows({of_day}) >= {n}")

    days = month_grid("Days", 68, p.manual("conSdDay", [
        p.rect("recSdDayRule", 0, 0, "Parent.Width", 1, EDGE),
        p.label_mid("lblSdDay", f"=Text(Day({first_cell}))", 4, 4, 24, 22, 12,
                    f"=If({first_cell} = Today(), {WHITE[1:]}, {in_month}, {INK[1:]}, {MUTED[1:]})", "Semibold",
                    "Center", f"=If({first_cell} = Today(), {INK[1:]}, {CLEAR[1:]})", 11),
        shown(text("Extra", f'="+" & CountRows({of_day}) - 2', "Parent.Width - 28", 5, 24, 20, 12, INK,
                   align="Right", clip=False), f"{roomy} && CountRows({of_day}) > 2"),
        event_chip(1, f"First({of_day})", 28),
        event_chip(2, f"Last(FirstN({of_day}, 2))", 47),
        shown(dot("DayMark", INK[1:], "(Parent.Width - Self.Width) / 2", 38, 6),
              f"!({roomy}) && !IsEmpty({of_day})"),
        hit("Day", f'=Text({first_cell}, "dddd d mmmm", "es-PE") & ", eventos: " & CountRows({of_day})',
            f"Set(varSdDay, {first_cell})", 6),
    ], 0, 0, "galSdDays.Width / 7", 68, fill=f"=If({picked}, {SOFT[1:]}, {CLEAR[1:]})"), "Días del mes")
    month_pane = top(box("MonthPane", [month_bar(), weekdays("Left"), child(days)], 500,
                         f"If({split}, conSdPlanner.Width - 316, conSdPlanner.Width - 28)", gap=8))
    list_view = gallery("Agenda", agenda, 72, 320, 288, [cell("Event", [
        p.manual("conSdEventBar", [], 10, 12, 4, 44, fill="=" + tone("ThisItem.Tone", 1), r=2),
        text("EventTitle", "=ThisItem.Title", 24, 10, "Parent.Width - 36", 22, 14, INK, True),
        text("EventInfo", '=ThisItem.Slot & " · " & ThisItem.Place', 24, 34, "Parent.Width - 36", 20, 13, SUBTLE),
        hit("Event", "=ThisItem.Title", "Set(varSdEvent, ThisItem.Id)", 9),
    ], beside_bar("Agenda"), 66)], "Eventos del día", ShowScrollbar="=true")
    day_pane = top(box("DayPane", [
        label("DayName", f'=Text({chosen}, "dddd d", "es-PE")', 16, INK, True),
        label("DayCount", f'=If(IsEmpty({agenda}), "Sin eventos este día", "Eventos: " & CountRows({agenda}))', 13,
              MUTED),
        child(list_view)], 356, f"If({split}, 272, conSdPlanner.Width - 28)", gap=8))
    add("EventCalendar", "Calendario mensual con eventos y agenda del día elegido. En pantallas angostas marca los días con un punto.",
        top(box("Planner", [child(month_pane, "Start"), child(day_pane, "Start")],
                "If(Self.Width >= 720, 528, 896)", 960, gap=12, pad=14, frame=True,
                axis="=If(Self.Width >= 720, LayoutDirection.Horizontal, LayoutDirection.Vertical)")), events=events)

    plan = table(
        "Id Title Owner StartOn EndOn Done Tone",
        ["1", *q("Análisis", "Elena Ruiz"), "Today() - 21", "Today() - 8", "100", '"success"'],
        ["2", *q("Diseño", "Ana Flores"), "Today() - 12", "Today() + 2", "80", '"info"'],
        ["3", *q("Desarrollo", "Diego Paz"), "Today() - 3", "Today() + 19", "25", '"info"'],
        ["4", *q("Pruebas", "Ana Flores"), "Today() + 14", "Today() + 26", "0", '""'],
        ["5", *q("Puesta en marcha", "Elena Ruiz"), "Today() + 26", "Today() + 32", "0", '""'],
    )
    begins, ends = f"Min({plan}, StartOn)", f"Max({plan}, EndOn)"
    span = f"Max(1, DateDiff({begins}, {ends}, TimeUnit.Days) + 1)"
    side = "If(conSdGantt.Width >= 640, 200, 116)"
    track = f"(Parent.Width - {side} - 8)"

    def day_x(day):
        return f"DateDiff({begins}, {day}, TimeUnit.Days) / {span} * {track}"

    ticks = gallery("Ticks", "Sequence(6)", "Self.Width / 6", "Parent.Width - Self.X - 8", "Parent.Height", [
        p.rect("recSdTick", 0, 28, 1, "galSdTicks.Height - 28", EDGE),
        text("Tick", f'=Text(DateAdd({begins}, RoundDown((ThisItem.Value - 1) * {span} / 6, 0), TimeUnit.Days), '
             'If(conSdGantt.Width >= 640, "d mmm", "d/m"), "es-PE")', 0, 2, "galSdTicks.Width / 6 - 2", 20, 12, MUTED,
             clip=False),
    ], "Fechas")
    ticks["variant"] = "Horizontal"
    edit(ticks, X="=" + side, Y="=0")
    bar_w = f"Max(6, (DateDiff(ThisItem.StartOn, ThisItem.EndOn, TimeUnit.Days) + 1) / {span} * {track})"
    row_kids = [
        text("Step", "=ThisItem.Title", 8, 6, f"{side} - 16", 20, 13, INK, True),
        text("StepInfo", '=If(conSdGantt.Width >= 640, ThisItem.Owner & " · ", "") & ThisItem.Done & " %"', 8, 26, f"{side} - 16", 18, 12, SUBTLE),
        p.manual("conSdSpan", [
            p.manual("conSdDone", [], 0, 0, "Parent.Width * ThisItem.Done / 100", 20,
                     fill="=" + tone("ThisItem.Tone", 1), r=6)],
            f"{side} + " + day_x("ThisItem.StartOn"), 14, bar_w, 20, fill="=" + tone("ThisItem.Tone", 0), r=6,
            border=EDGE),
        hit("Step", '=ThisItem.Title & ", del " & Text(ThisItem.StartOn, "d mmm", "es-PE") & " al " & '
            'Text(ThisItem.EndOn, "d mmm", "es-PE")', "Set(varSdStep, ThisItem.Id)", 6),
    ]
    bars = gallery("Steps", plan, 48, "Parent.Width", "Parent.Height - 32", [
        p.manual("conSdStep", row_kids, 0, 0, "galSdSteps.Width", 48,
                 fill=f"=If(varSdStep = ThisItem.Id, RGBA(120, 120, 120, 0.10), {CLEAR[1:]})", r=6)], "Plan de trabajo",
        ShowScrollbar="=true")
    edit(bars, X="=0", Y="=32")
    now = shown(p.rect("recSdNow", f"{side} + " + day_x("Today()"), 24, 2, "Parent.Height - 24", u.RED),
                f"Today() >= {begins} && Today() <= {ends}")
    chart = p.manual("conSdChart", [ticks, now, bars], h=f"CountRows({plan}) * 48 + 36")
    add("Gantt", "Plan por fechas con avance y línea del día de hoy. Es de lectura: cambia las fechas en los datos.",
        top(box("Gantt", [label("Title", "Plan del proyecto", 16, INK, True), child(chart)],
                f"CountRows({plan}) * 48 + 104", 960, gap=12, pad=16, frame=True)), plan=plan)

    slots = "Table(" + ", ".join(f'{{Slot: "{t}"}}' for t in
                                 ("09:00", "09:30", "10:00", "11:00", "14:00", "15:30", "16:00", "17:00")) + ")"
    workday = "Today() + Switch(Weekday(Today(), StartOfWeek.Monday), 6, 2, 7, 1, 0)"      # a weekend opens on Monday
    booked = f'Table({{Day: {workday}, Slot: "09:30"}}, {{Day: {workday} + 1, Slot: "11:00"}})'
    # The first day offered is today, or Monday when today is a weekend.
    chosen = f"Coalesce(varSdDay, {workday})"
    picked = f"{first_cell} = {chosen}"
    taken = (f"!IsEmpty(Filter({booked} As used, used.Day = {chosen} && used.Slot = ThisItem.Slot)) || "
             f"!IsEmpty(Filter(colSdBooked As used, used.Day = {chosen} && used.Slot = ThisItem.Slot))")
    off = f"{first_cell} < Today() || Weekday({first_cell}, StartOfWeek.Monday) > 5"
    # A free day is a filled button; past days and weekends are plain pale numbers. Other months stay empty.
    small = btn("Pick", f"=Text(Day({first_cell}))", f'Set(varSdDay, {first_cell}); Set(varSdSlot, "")',
                "galSdPicks.Width / 7 - 4", "outline", 34)
    edit(small, X="=2", Y="=2", BorderThickness="=0", Visible="=" + in_month,
         Tooltip=f'=Text({first_cell}, "dddd d mmmm", "es-PE")',
         Fill=f"=If({picked}, {INK[1:]}, {SOFT[1:]})", Color=f"=If({picked}, {WHITE[1:]}, {INK[1:]})",
         HoverFill=f"=If({picked}, {INK[1:]}, {EDGE[1:]})", HoverColor=f"=If({picked}, {WHITE[1:]}, {INK[1:]})",
         PressedFill=f"=If({picked}, {INK[1:]}, {EDGE[1:]})", PressedColor=f"=If({picked}, {WHITE[1:]}, {INK[1:]})",
         DisabledFill=CLEAR, DisabledColor="=RGBA(163, 163, 163, 1)", DisabledBorderColor=CLEAR,
         DisplayMode=f"=If({off}, DisplayMode.Disabled, DisplayMode.Edit)")
    picks = month_grid("Picks", 38, small, "Elige un día")
    pair = "conSdBooking.Width >= 560"
    left = top(box("Dates", [month_bar(False), weekdays(), child(picks)], 320,
                   f"If({pair}, (conSdBooking.Width - 48) / 2, conSdBooking.Width - 32)", gap=8))
    is_slot = "varSdSlot = ThisItem.Slot"
    time_button = btn("Slot", "=ThisItem.Slot", "Set(varSdSlot, ThisItem.Slot)", "galSdSlots.Width / 2 - 6", "outline", 36)
    edit(time_button, X="=2", Y="=2", Fill=f"=If({is_slot}, {INK[1:]}, {WHITE[1:]})",
         Color=f"=If({is_slot}, {WHITE[1:]}, {INK[1:]})", HoverFill=f"=If({is_slot}, {INK[1:]}, {SOFT[1:]})",
         HoverColor=f"=If({is_slot}, {WHITE[1:]}, {INK[1:]})", PressedFill=f"=If({is_slot}, {INK[1:]}, {SOFT[1:]})",
         PressedColor=f"=If({is_slot}, {WHITE[1:]}, {INK[1:]})",
         DisabledFill=SOFT, DisabledColor=MUTED, DisabledBorderColor=EDGE,
         DisplayMode=f"=If({taken}, DisplayMode.Disabled, DisplayMode.Edit)")
    times = gallery("Slots", slots, 44, 320, 176, [time_button], "Horarios", WrapCount="=2", ShowScrollbar="=true")
    book = edit(btn("Book", "Reservar", f"Collect(colSdBooked, {{Day: {chosen}, Slot: varSdSlot}}); "
                    'Set(varSdSlot, ""); Notify("Reserva guardada", NotificationType.Success)', 140),
                DisplayMode='=If(IsBlank(varSdSlot), DisplayMode.Disabled, DisplayMode.Edit)',
                DisabledFill=SOFT, DisabledColor=MUTED)
    right = top(box("Times", [
        label("PickedDay", f'=Text({chosen}, "dddd d mmmm", "es-PE")', 16, INK, True),
        label("Hint", '=If(IsBlank(varSdSlot), "Elige un horario libre", "Horario elegido: " & varSdSlot)', 13, MUTED),
        child(times), child(book)], 304,
        f"If({pair}, (conSdBooking.Width - 48) / 2, conSdBooking.Width - 32)", gap=10))
    add("SlotPicker", "Elige un día hábil, un horario libre y reserva. Los horarios ocupados quedan desactivados.",
        top(box("Booking", [child(left, "Start"), child(right, "Start")], "If(Self.Width >= 560, 352, 672)", 680,
                gap=16, pad=16, frame=True,
                axis="=If(Self.Width >= 560, LayoutDirection.Horizontal, LayoutDirection.Vertical)")),
        slots=slots, booked=booked)

    # shadcn_panels.py draws with the same pieces.
    return SimpleNamespace(add=add, edit=edit, shown=shown, table=table, q=q, glyph=glyph, tinted=tinted, tone=tone, tone_hex=tone_hex, dot=dot, text=text, chip=chip, pic=pic,
                           gallery=gallery, hit=hit, cell=cell, initials=initials, top=top, tiled=tiled)
