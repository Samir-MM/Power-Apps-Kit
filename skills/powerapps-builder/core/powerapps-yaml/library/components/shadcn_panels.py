"""Pieces of a dense record screen: a joined split button, a date filter, a record stepper, the preview that a row opens and a
compact table. They take their rows through `data`, like the boards, and share their formulas with the app kit (record_logic.py).
"""
import record_logic

MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def register(u, b):
    """u is shadcn.py and b the drawing pieces of shadcn_boards.py."""
    p, child, btn, label, box, row = u.p, u.child, u.btn, u.label, u.box, u.row
    INK, MUTED, WHITE, SOFT, EDGE, PRIMARY, SUBTLE, CLEAR = (
        u.INK, u.MUTED, u.WHITE, u.SOFT, u.EDGE, u.PRIMARY, u.SUBTLE, u.CLEAR)
    add, edit, shown, table, q, glyph, text, chip, pic, hit, top = (
        b.add, b.edit, b.shown, b.table, b.q, b.glyph, b.text, b.chip, b.pic, b.hit, b.top)

    def gallery(key, items, ts, w, h, kids, name, **props):
        """A gallery whose container gives it the width. With a fixed Width, Studio places the rows for that width while it
        pastes, finds them outside a hidden or narrower panel and replaces their X and Y with numbers (layout.md)."""
        made = b.gallery(key, items, ts, w, h, kids, name, **props)
        if w == 320:      # the days of a week sit inside another gallery and keep theirs
            made["props"].pop("Width")
        return made
    close = "Set(varSdOpen, false)"

    def faded(name):
        """The icon of a disabled arrow: the same gray at 40 %, right on light and dark surfaces."""
        return p.convert(u.icons.svg(name, 1.8).replace("currentColor", "#7F7F7F").replace("<svg ", "<svg opacity='0.4' ", 1))[1:]

    def arrow(key, name, tip, action, off=None, size=32, frame=True):
        """Icon button for a row of tools, with its disabled state. off is the formula that disables it."""
        value = f"If({off}, {faded(name)}, {glyph(name)})" if off else glyph(name)
        press = edit(hit(key, tip, action, 6), DisabledFill=CLEAR, DisabledColor=CLEAR, DisabledBorderColor=CLEAR)
        if off:
            edit(press, DisplayMode=f"=If({off}, DisplayMode.Disabled, DisplayMode.Edit)")
        art = p.image("imgSd" + key, "=" + value, "(Parent.Width - Self.Width) / 2", "(Parent.Height - Self.Height) / 2", 16, 16, "")
        return child(p.manual("conSd" + key, [art, press], w=size, h=size, fill=WHITE if frame else None, r=7 if frame else 0,
                              border=EDGE if frame else None), "Center")

    def stepper(rows, current="varSdId"):
        """Previous, next and position of the open record within rows, in the order rows has."""
        back, forth, spot = record_logic.neighbors(rows, current, "Id", as_shown=True)
        parts = [arrow(key, name, tip, record_logic.open_record(target, "varSdId", "Id"), f"IsBlank({target}.Id)")
                 for key, name, tip, target in (("Prev", "chevron-up", "Anterior", back), ("Next", "chevron-down", "Siguiente", forth))]
        return [*parts, child(label("Where", f'=Text({spot}) & " de " & Text(CountRows({rows}))', 13, MUTED), "Center", 1)]

    def layer(panel, shade):
        catcher = p.button("btnSdOutside", "", 0, 0, "Parent.Width", "Parent.Height", 14, CLEAR, shade, close, r=0)
        edit(catcher, Tooltip='="Cerrar"', TabIndex="=-1")
        return p.manual("conSdOverlay", [catcher, panel], 0, 0, "Parent.Width", "Parent.Height", extra={"Visible": "=varSdOpen"})

    def popover(panel, trigger, w):
        place = record_logic.under([trigger], w)
        return layer(edit(panel, DropShadow="=DropShadow.Regular", **{k: "=" + v for k, v in place.items()}), CLEAR)

    def heading(key, s):
        return child(label(key, s, 14, INK, True), "Stretch")

    # Joined split button ----------------------------------------------------------------------------------------------
    u.section = "Paneles y registros"
    options = table("Title Glyph", ['"Desde una plantilla"', glyph("layout-template")], ['"Duplicar el último"', glyph("copy")],
                    ['"Importar un archivo"', glyph("upload")])
    main = btn("Main", "Nuevo pedido", 'Notify("Nuevo pedido")', "Len(Self.Text) * 7.6 + 34")
    more = u.vector_button(edit(btn("More", "", "Set(varSdOpen, true)", 36), Tooltip='="Más opciones"'), "down", size=16, color="#FFFFFF")
    press = more["children"][0]
    edit(press, X="=0", Y="=0", Width="=Parent.Width", Height="=Parent.Height")
    for n, corners in ((main, ("TopRight", "BottomRight")), (press, ("TopLeft", "BottomLeft"))):
        edit(n, **{"Radius" + c: "=0" for c in corners})
    # A translucent white over the primary color: it reads on every brand color, light or dark.
    seam = p.auto("conSdSeam", [child(p.rect("recSdSeam", None, None, 1, 36, "=RGBA(255, 255, 255, 0.3)"), "Center")], "H", w=1, h=36,
                  align="Center", fill=PRIMARY)
    joined = p.auto("conSdSplit", [child(main, "Center"), child(seam, "Center"), child(more, "Center")], "H", 0,
                    w="btnSdMain.Width + 37", h=36, align="Center")
    rows = gallery("Options", options, 40, 320, f"CountRows({options}) * 40", [
        pic("Option", "ThisItem.Glyph", 14, 12, 16),
        edit(p.overlay_button("btnSdOption", 2, 2, "galSdOptions.Width - 4", 36, f"Set(varSdChoice, ThisItem.Title); {close}",
                              "=RGBA(100, 100, 100, 0.09)", "=RGBA(100, 100, 100, 0.16)", 6, "=ThisItem.Title"), Text="=ThisItem.Title",
             Align="=Align.Left", PaddingLeft="=38", FontWeight="=FontWeight.Normal", Color=INK, HoverColor=INK, PressedColor=INK),
    ], "Más opciones")
    card = box("Options", [child(rows)], f"CountRows({options}) * 40 + 10", 240, pad=5, frame=True)
    add("SplitButtonJoined", "Un solo botón con divisor y flecha: la acción principal y un menú con sus variantes.",
        joined, popover(edit(card, **p.radius(8)), "conSdSplit", 240), options=options)

    # Date filter ------------------------------------------------------------------------------------------------------
    def month_start(day):
        return f"With({{shownDay: {day}}}, Date(Year(shownDay), Month(shownDay), 1))"

    records = table("Id Title Day", ["1", '"Pedido 1048"', "Today()"], ["2", '"Pedido 1047"', "Today()"],
                    ["3", '"Pedido 1046"', "DateAdd(Today(), -3, TimeUnit.Days)"],
                    ["4", '"Pedido 1031"', "DateAdd(" + month_start("Today()") + ", -2, TimeUnit.Months)"],
                    ["5", '"Entrega prevista"', "DateAdd(" + month_start("Today()") + ", 1, TimeUnit.Months)"])
    # The months go from the first record to the last one, and always include today.
    first = month_start(f"Min(Today(), Coalesce(Min({records}, Day), Today()))")
    last = month_start(f"Max(Today(), Coalesce(Max({records}, Day), Today()))")

    def show(day):
        return record_logic.month_cells(day, "varSdMonth", "colSdDays", records, "Day", "Total")

    date = u.vector_button(
        btn("Date", '=If(IsBlank(varSdDay), "Fecha", Text(varSdDay, "d mmm yyyy", "es-PE"))',
            show(month_start("Coalesce(varSdDay, Today())")) + "; Set(varSdOpen, true)", 140, "outline"),
        "calendar", x="12", size=16, color="#7F7F7F", Align="=Align.Left", PaddingLeft="=36")
    edit(date["children"][0], FontWeight="=FontWeight.Normal", BorderColor=f"=If(IsBlank(varSdDay), {EDGE[1:]}, {INK[1:]})",
         Tooltip='=If(IsBlank(varSdDay), "Filtrar por fecha", "Filtrando por " & Text(varSdDay, "d mmmm yyyy", "es-PE"))')
    names = "[" + ", ".join(f'"{m}"' for m in MONTHS) + "]"
    number = "Switch(Self.Selected.Value, " + ", ".join(f'"{m}", {i}' for i, m in enumerate(MONTHS, 1)) + ")"

    def pick(key, tip, items, default, changed, target):
        return edit(u.modern("Dropdown", "drpSd" + key, Items="=" + items, ItemDisplayText="=ThisItem.Value", Default=f"={{Value: {default}}}",
                             AccessibleLabel=f'="{tip}"', OnChange=f"=If(!IsBlank(Self.Selected.Value) && {changed}, {show(target)})"),
                    BorderThickness="=0", Fill=CLEAR, Height="=34")
    month = pick("Month", "Mes", names, f"Index({names}, Month(varSdMonth)).Value", f"{number} <> Month(varSdMonth)",
                 f"Date(Year(varSdMonth), {number}, 1)")
    year = pick("Year", "Año", f"ForAll(Sequence(Year({last}) - Year({first}) + 1, Year({first})), {{Value: Text(Value)}})",
                "Text(Year(varSdMonth))", "Value(Self.Selected.Value) <> Year(varSdMonth)", "Date(Value(Self.Selected.Value), Month(varSdMonth), 1)")
    bar = child(row("MonthBar", [
        arrow("Back", "arrow-left", "Mes anterior", show("DateAdd(varSdMonth, -1, TimeUnit.Months)"), f"varSdMonth <= {first}", 34, False),
        child(month, "Center", 1), child(edit(year, Width="=92"), "Center"),
        arrow("Forth", "arrow-right", "Mes siguiente", show("DateAdd(varSdMonth, 1, TimeUnit.Months)"), f"varSdMonth >= {last}", 34, False),
    ], 40, gap=4))
    week = child(p.manual("conSdWeek", [
        p.label_mid(f"lblSdWeek{i}", name, f"Parent.Width / 7 * {i}", 2, "Parent.Width / 7", 20, 12, MUTED, align="Center")
        for i, name in enumerate(("Lu", "Ma", "Mi", "Ju", "Vi", "Sá", "Do"))], h=24))
    on, wide = "varSdDay = ThisItem.Day", "galSdWeeks.Width / 7"
    ink = f"=If({on}, {WHITE[1:]}, Month(ThisItem.Day) <> Month(varSdMonth), {MUTED[1:]}, {INK[1:]})"
    day = edit(btn("Day", "=Text(Day(ThisItem.Day))", f"Set(varSdDay, If({on}, Blank(), ThisItem.Day)); {close}", 36, "ghost", 34),
               X=f"=({wide} - 36) / 2", Y="=2", FontWeight="=FontWeight.Normal", Color=ink, HoverColor=ink, PressedColor=ink,
               Fill=f"=If({on}, {INK[1:]}, {CLEAR[1:]})", HoverFill=f"=If({on}, {INK[1:]}, RGBA(100, 100, 100, 0.09))",
               PressedFill=f"=If({on}, {INK[1:]}, RGBA(100, 100, 100, 0.16))", BorderThickness="=If(ThisItem.Day = Today(), 1, 0)",
               BorderColor=INK, HoverBorderColor=INK,
               Tooltip='=Text(ThisItem.Day, "dddd d mmmm", "es-PE") & ", registros: " & ThisItem.Total' + f' & If({on}, ", elegido", "")')
    mark = shown(p.manual("conSdDayDot", [], f"({wide} - 4) / 2", 29, 4, 4, fill=INK, r=2), "ThisItem.Total > 0")
    # Wrapped tiles do not shrink under about 50 px in Studio: a gallery of weeks with seven days inside keeps every day.
    days = gallery("Days", "Filter(colSdDays, Week = ThisItem.Value)", wide, "galSdWeeks.Width", 38, [mark, day], "Días de la semana")
    days["variant"] = "Horizontal"
    weeks = gallery("Weeks", "Sequence(6, 0)", 38, 320, 228, [edit(days, X="=0", Y="=0")], "Semanas del mes")
    clear = edit(btn("Clear", "Quitar", f"Set(varSdDay, Blank()); {close}", 88, "ghost", 36),
                 DisplayMode="=If(IsBlank(varSdDay), DisplayMode.Disabled, DisplayMode.Edit)", DisabledFill=CLEAR, DisabledColor=MUTED,
                 DisabledBorderColor=CLEAR)
    foot = child(row("Foot", [child(label("Hint", "Un punto marca los días con registros", 12, MUTED), "Center", 1), child(clear, "Center")], 40))
    panel = top(box("Month", [bar, week, child(weeks), child(p.rect("recSdFoot", None, None, 10, 1, EDGE)), foot], 385, 336, gap=6, pad=12, frame=True))
    add("DateFilter", "Botón que filtra por día: calendario del mes con un punto en los días con registros. Lee varSdDay en tu lista.",
        date, popover(edit(panel, **p.radius(8)), "conSdDateIcon", 336), records=records)

    # Record stepper ---------------------------------------------------------------------------------------------------
    ids = table("Id Title", ["4", '"Pedido 1048"'], ["1", '"Pedido 1045"'], ["3", '"Pedido 1047"'], ["2", '"Pedido 1046"'])
    add("RecordStepper", "Anterior, siguiente y posición del registro abierto, en el orden de tu tabla. Guarda el Id en varSdId.",
        row("Steps", stepper(ids, f"Coalesce(varSdId, First({ids}).Id)"), 36, 176, gap=8), rows=ids)

    # Record preview ---------------------------------------------------------------------------------------------------
    people = table(
        "Id Name Detail Mail Phone Place Tag Stage Tone",
        ["1", *q("Elena Ruiz", "Andina S.A.", "elena@example.com", "(555) 010-0101", "Lima", "Cliente nuevo", "Activo", "success")],
        ["2", *q("Diego Paz", "Costa Verde", "diego@example.com", "(555) 010-0102", "Piura", "Mayorista", "En riesgo", "warning")],
        ["3", *q("Ana Flores", "Grupo Lima", "ana@example.com", "(555) 010-0103", "Cusco", "Mayorista", "Activo", "success")],
        ["4", *q("Luis Vega", "Nexo", "luis@example.com", "(555) 010-0104", "Tacna", "Minorista", "Vencido", "danger")])
    # The other tables hold the rows of the open record: they read varSdId, so a stepper arrow refreshes the whole panel.
    who = f"LookUp({people}, Id = varSdId)"
    kpis = table("Idx Label Value Note Tone", ["1", '"Pedidos"', 'Text(12 + varSdId)', '""', '""'], ["2", '"Abiertos"', "Text(2 + varSdId)", '""', '""'],
                 ["3", '"Vencidos"', "Text(varSdId)", '"Atender"', '"danger"'], ["4", '"Respuesta"', '"33 min"', '""', '""'])
    facts = f"With({{openPerson: {who}}}, " + table(
        "Idx Label Value CanCopy", ["1", '"Correo"', "openPerson.Mail", "true"], ["2", '"Empresa"', "openPerson.Detail", "false"],
        ["3", '"Teléfono"', "openPerson.Phone", "true"], ["4", '"Ciudad"', "openPerson.Place", "false"],
        ["5", '"Segmento"', "openPerson.Tag", "false"], ["6", '"Idioma"', '"Español"', "false"]) + ")"
    related = table("Id Code Title Stage Tone Kind Priority PriorityTone Owner Due",
                    ["varSdId", '"OC-" & (2040 + varSdId)', *q("Reposición de equipos", "En curso", "info", "Compra", "Alta", "danger", "Ana Flores", "22 dic")])
    log = table("Idx Title Stamp Glyph", ["1", *q("Ana Flores llamó al cliente", "Hoy, 10:24"), glyph("phone")],
                ["2", *q("El pedido pasó a En curso", "Ayer, 16:05"), glyph("refresh-cw")], ["3", *q("Se envió la cotización", "18 dic, 09:12"), glyph("mail")],
                ["4", *q("Se creó el registro", "12 dic, 11:40"), glyph("plus")])

    def face(key, value, x, y, size, px):
        return p.label_mid("lblSd" + key, "=" + b.initials(value), x, y, size, size, px, INK, "Semibold", "Center", SOFT, size // 2,
                           extra={"AccessibleLabel": "=" + value})

    g = "galSdPeople.Width"
    listed = gallery("People", people, 56, 320, f"Min(CountRows({people}), 8) * 56", [
        face("Face", "ThisItem.Name", 14, 10, 36, 13),
        text("Person", "=ThisItem.Name", 62, 7, f"{g} - 206", 22, 14, INK, True),
        text("PersonDetail", "=ThisItem.Detail", 62, 29, f"{g} - 206", 20, 13, SUBTLE),
        chip("PersonStage", "ThisItem.Stage", "ThisItem.Tone", f"{g} - Self.Width - 40", 17),
        pic("PersonOpen", glyph("chevron-right"), f"{g} - 30", 20, 16),
        shown(p.rect("recSdPerson", 0, 55, g, 1, EDGE), f"ThisItem.Id <> Last({people}).Id"),
        u.table_target("btnSdPerson", g + " - If(galSdPeople.AllItemsCount > 8, 14, 0)", 55, "Set(varSdId, ThisItem.Id); Set(varSdOpen, true)", '="Ver a " & ThisItem.Name',
                       "varSdOpen && varSdId = ThisItem.Id"),
    ], "Clientes", ShowScrollbar="=true")
    source = top(box("People", [child(listed)], "galSdPeople.Height + 2", 480, gap=0, pad=1, frame=True))

    title = shown(child(edit(label("Title", "Vista previa", 16, INK, True), Width="=122"), "Center"), "conSdPreview.Width >= 600")
    head = child(row("PreviewHead", [title, *stepper(people), child(btn("Full", "Abrir ficha", f'{close}; Notify("Abrir la ficha completa")', 112, "outline"), "Center"),
                                     arrow("Close", "x", "Cerrar", close, None, 36, False)], 60, gap=8, pad=2))
    edit(head, PaddingLeft="=20", PaddingRight="=12")
    top_card = child(p.manual("conSdWho", [
        face("WhoFace", who + ".Name", 0, 2, 56, 19),
        text("Name", f"={who}.Name", 70, 0, "Parent.Width - 70", 30, 20, INK, True),
        text("NameDetail", f"={who}.Detail", 70, 29, "Parent.Width - 70", 22, 14, MUTED),
        chip("NameStage", f"{who}.Stage", f"{who}.Tone", 70, 56),
        chip("NameTag", f"{who}.Tag", '""', "lblSdNameStage.X + lblSdNameStage.Width + 6", 56),
    ], h=80))
    steps = ((500, 4), (200, 2))
    view, w = b.tiled("Kpis", kpis, 70, [], "", *steps)
    per_row = "If(galSdKpis.Width >= 500, 4, 2)"
    view, w = b.tiled("Kpis", kpis, 70, [
        shown(p.rect("recSdKpi", 0, 14, 1, 42, EDGE), f"Mod(ThisItem.Idx - 1, {per_row}) > 0"),
        text("Kpi", "=ThisItem.Label", 16, 11, w + " - 24", 18, 12, MUTED),
        text("KpiValue", "=ThisItem.Value", 16, 31, "Len(ThisItem.Value) * 11 + 6", 28, 18, INK, True, clip=False),
        shown(chip("KpiNote", "ThisItem.Note", "ThisItem.Tone", "lblSdKpiValue.X + lblSdKpiValue.Width + 2", 34), "!IsBlank(ThisItem.Note)"),
    ], "Indicadores", *steps)
    view["props"].pop("Width")
    strip = edit(top(child(box("Kpis", [child(view)], "galSdKpis.Height + 2", gap=0, pad=1, frame=True))), **p.radius(8))
    steps = ((520, 2),)
    view, w = b.tiled("Facts", facts, 40, [], "", *steps)
    two = "galSdFacts.Width >= 520"
    x0, w = f"If({two} && Mod(ThisItem.Idx, 2) = 0, 14, 0)", f"({w} - If({two}, 14, 0))"
    room = f"{w} - 106"
    copy = edit(btn("Copy", p.ellipsis("ThisItem.Value", f"({room} - 20) / 7.4"), 'Copy(ThisItem.Value); Notify("Copiado")',
                    f"Min({room}, Len(ThisItem.Value) * 7.6 + 22)", "outline", 28),
                X=f"={x0} + {w} - Self.Width", Y="=5", FontWeight="=FontWeight.Normal", Tooltip='="Copiar " & Lower(ThisItem.Label) & ": " & ThisItem.Value')
    view, _ = b.tiled("Facts", facts, 40, [
        text("Fact", "=ThisItem.Label", x0, 9, 96, 20, 13, MUTED),
        shown(text("FactValue", "=ThisItem.Value", f"{x0} + 106", 8, room, 22, 14, INK, align="Right"), "!ThisItem.CanCopy"),
        shown(copy, "ThisItem.CanCopy"),
        p.rect("recSdFact", x0, 39, w, 1, EDGE),
    ], "Datos del registro", *steps)
    view["props"].pop("Width")
    rw = "galSdRelated.Width"

    shares = (0, .22, .46, .77, 1)      # the names of the four cells fit on a phone

    def part(i, key, name, value, tint=None):
        x, room = f"{rw} * {shares[i]}", f"{rw} * {shares[i + 1] - shares[i]:.2f} - 18"
        content = (edit(chip(key, value, tint, f"{x} + 14", 80), FontWeight="=FontWeight.Normal") if tint else text(key, "=" + value, f"{x} + 14", 80, room, 22, 13, INK))
        line = [p.rect("recSd" + key, x, 48, 1, 68, EDGE)] if i else []
        return [*line, text(key + "Name", name, f"{x} + 14", 58, room, 18, 12, SUBTLE), content]
    item = gallery("Related", related, 117, 320, f"CountRows({related}) * 117", [
        text("Code", "=ThisItem.Code", 14, 13, 76, 22, 14, SUBTLE),
        text("Related", "=ThisItem.Title", 92, 13, f"{rw} - 112 - lblSdRelatedStage.Width", 22, 14, INK),
        chip("RelatedStage", "ThisItem.Stage", "ThisItem.Tone", f"{rw} - Self.Width - 14", 13),
        p.rect("recSdRelated", 0, 47, rw, 1, EDGE),
        *part(0, "Kind", "Tipo", "ThisItem.Kind"), *part(1, "Priority", "Prioridad", "ThisItem.Priority", "ThisItem.PriorityTone"),
        *part(2, "Owner", "Responsable", "ThisItem.Owner"), *part(3, "Due", "Fecha", "ThisItem.Due"),
        shown(p.rect("recSdNextItem", 0, 116, rw, 1, EDGE), f"ThisItem.Id <> Last({related}).Id"),
        edit(p.overlay_button("btnSdRelated", 2, 2, f"{rw} - 4", 112, 'Notify("Abrir " & ThisItem.Code)', "=RGBA(100, 100, 100, 0.09)",
                              "=RGBA(100, 100, 100, 0.16)", 6, '="Abrir " & ThisItem.Code'), Text='="Abrir " & ThisItem.Code'),
    ], "Registros relacionados")
    item_card = shown(edit(top(child(box("Item", [child(item)], "galSdRelated.Height + 2", gap=0, pad=1, frame=True))), **p.radius(8)), f"!IsEmpty({related})")
    history = gallery("Log", log, 54, 320, f"CountRows({log}) * 54", [
        shown(p.rect("recSdLog", 15, 34, 1, 20, EDGE), f"ThisItem.Idx < CountRows({log})"),
        p.manual("conSdLogIcon", [p.image("imgSdLog", "=ThisItem.Glyph", 8, 8, 14, 14, "")], 0, 3, 30, 30, fill=SOFT, r=15),
        text("Log", "=ThisItem.Title", 42, 0, "galSdLog.Width - 42", 22, 14, INK),
        text("LogStamp", "=ThisItem.Stamp", 42, 22, "galSdLog.Width - 42", 18, 12, MUTED),
    ], "Actividad")
    content = top(box("PreviewBody", [
        top_card, strip, heading("FactsTitle", "Datos"), child(view),
        heading("RelatedTitle", "Pedido relacionado"), item_card,
        shown(label("NoRelated", "No hay pedidos relacionados.", 13, MUTED), f"IsEmpty({related})"),
        heading("LogTitle", "Actividad"), child(history), shown(label("NoLog", "Todavía no hay actividad.", 13, MUTED), f"IsEmpty({log})"),
        p.scroll_end("rctSdPreviewEnd", 16),
    ], 400, gap=14, pad=20))
    edit(content, PaddingBottom="=2", LayoutOverflowY="=LayoutOverflow.Scroll")
    margin = "If(Parent.Width < 640, 0, 12)"
    preview = top(box("Preview", [head, child(p.rect("recSdPreview", None, None, 10, 1, EDGE)), child(content, flex=1)], 600, 640, gap=0, pad=1, frame=True))
    edit(preview, X=f"=Parent.Width - Self.Width - {margin}", Y="=" + margin, Width="=Min(640, Parent.Width)", Height=f"=Parent.Height - 2 * {margin}",
         DropShadow="=DropShadow.Bold", **p.radius("If(Parent.Width < 640, 0, 12)"))
    add("RecordPreview", "Panel lateral que abre una fila: persona, indicadores, datos, registro relacionado y actividad, con flechas para pasar al siguiente.",
        source, layer(preview, "=RGBA(0, 0, 0, 0.45)"), records=people, kpis=kpis, facts=facts, related=related, activity=log)

    # Compact table ----------------------------------------------------------------------------------------------------
    clients = table(
        "Id Title Contact Owner Stage Tone Amount Day",
        *([str(i), *q(name, mail, owner, stage, tone), str(amount), f"DateAdd(Today(), -{ago}, TimeUnit.Days)"]
          for i, (name, mail, owner, stage, tone, amount, ago) in enumerate((
              ("Grupo Lima", "compras@grupolima.example", "Ana Flores", "Activo", "success", 61200, 0),
              ("Andina S.A.", "pagos@andina.example", "Elena Ruiz", "Activo", "success", 42000, 1),
              ("Nexo", "hola@nexo.example", "Elena Ruiz", "Vencido", "danger", 9800, 2),
              ("Costa Verde", "ventas@costaverde.example", "Diego Paz", "En riesgo", "warning", 18500, 4),
              ("Sierra Sur", "contacto@sierrasur.example", "Diego Paz", "Activo", "success", 27400, 6),
              ("Puerto Norte", "admin@puertonorte.example", "Ana Flores", "Nuevo", "info", 7350, 9),
              ("Textiles del Valle", "pedidos@textiles.example", "Luis Vega", "Activo", "success", 33900, 12),
              ("Librería Central", "tienda@central.example", "Luis Vega", "En pausa", "", 4100, 20)), 1)))
    gw = "galSdRows.Width"
    phone = f"{gw} < 600"
    start, end = 46, 60      # the check box on the left, and the same 14 px margin on the right
    # Fractions of the row after the check box. widest first; the last one is the phone, whose rows are cards of two lines.
    modes = [dict(Title=(0, .22), Contact=(.22, .48), Owner=(.48, .62), Stage=(.62, .75), Amount=(.75, .87), Day=(.87, 1)),
             dict(Title=(0, .34), Owner=(.34, .57), Stage=(.57, .78), Amount=(.78, 1)), dict(Title=(0, .64), Amount=(.64, 1))]

    def by_width(values):
        return f"If({gw} >= 900, {values[0]}, {gw} >= 600, {values[1]}, {values[2]})"

    def x(key):
        return by_width([f"{start} + ({gw} - {end}) * {m[key][0]}" if key in m else "0" for m in modes])

    def width(key, less=14):
        return "Max(0, " + by_width([f"({gw} - {end}) * {m[key][1] - m[key][0]:.2f} - {0 if m[key][1] == 1 else 36 if key == 'Amount' else less}" if key in m else "0" for m in modes]) + ")"

    def placed(n, key):
        if any(key not in m for m in modes):
            shown(n, by_width(["true" if key in m else "false" for m in modes]))
        return n

    def check(key, on, tip, action, x, y):
        """A drawn check box under one button. The tick is white, as in Checkbox."""
        tick = shown(p.svg_img("imgSd" + key, u.icons.svg("check", 3).replace("currentColor", "#FFFFFF"), 2, 2, 12, 12, ""), on)
        mark = p.manual(f"conSd{key}Box", [tick], 8, 8, 16, 16, fill=f"=If({on}, {PRIMARY[1:]}, {WHITE[1:]})", r=4,
                        border=f"=If({on}, {PRIMARY[1:]}, {MUTED[1:]})")
        return p.manual("conSd" + key, [mark, hit(key, tip, action, 6)], x, y, 32, 32)

    picked = f"CountRows(Filter({clients}, Id in colSdPicked.Id))"
    every = f"{picked} > 0 && {picked} = CountRows({clients})"
    order = "If(varSdDown, SortOrder.Descending, SortOrder.Ascending)"
    # One Sort per column keeps numbers and dates in their own order, and each one can be delegated.
    ordered = "Switch(varSdSort, " + ", ".join(f'"{k}", Sort({clients}, {k}, {order})' for k in modes[0]) + f", {clients})"
    heads = [check("All", every, f'=If({every}, "Quitar la selección", "Seleccionar todo")',
                   f"If({every}, Clear(colSdPicked), ClearCollect(colSdPicked, ForAll({clients} As line, {{Id: line.Id}})))", 6, 4)]
    # The third value is the width of the name in px: its sort arrow goes right after it.
    for key, name, size in (("Title", "Cliente", 46), ("Contact", "Correo", 46), ("Owner", "Responsable", 80), ("Stage", "Estado", 46),
                            ("Amount", "Importe", 50), ("Day", "Actividad", 60)):
        right = key == "Amount"
        act = f'Set(varSdDown, varSdSort = "{key}" && !varSdDown); Set(varSdSort, "{key}")'
        b_ = btn("Sort" + key, name, act, size + 30, "ghost", 30)
        edge = f"{x(key)} + {width(key)}"
        edit(b_, X=f"={edge} - Self.Width + 6" if right else f"=Max(0, {x(key)} - 6)", Y="=5", Size="=9.75", FontWeight="=FontWeight.Normal", Color=MUTED,
             Align="=Align.Right" if right else "=Align.Left", PaddingRight="=6" if right else "=0", PaddingLeft="=0" if right else "=6",
             HoverFill="=RGBA(100, 100, 100, 0.09)", PressedFill="=RGBA(100, 100, 100, 0.16)",
             Tooltip=f'="Ordenar por {name.lower()}" & If(varSdSort = "{key}", If(varSdDown, ", descendente", ", ascendente"), "")')
        mark = pic("Sort" + key, f'If(Coalesce(varSdSort, "") <> "{key}", {glyph("chevrons-up-down")}, varSdDown, {glyph("arrow-down")}, {glyph("arrow-up")})',
                   f"{edge} - {size + 18}" if right else f"{x(key)} + {size + 4}", 14, 12)
        heads += [placed(mark, key), placed(b_, key)]
    ts = "recSdRowSize.Width"

    def line(n, wide_y, phone_y):
        # Read from the row height itself: while loading, the width can say phone when the row is still 42 px, and Studio
        # replaces a Y that leaves the row with a fixed number.
        return edit(n, Y=f"=If({ts} > 42, {phone_y}, {wide_y})")
    chip_w = "Len(ThisItem.Stage) * 6.8 + 16"
    stage = line(chip("Stage", "ThisItem.Stage", "ThisItem.Tone", f"If({phone}, {gw} - 14 - Self.Width, {x('Stage')})", 0, chip_w), 10, 34)
    under = line(shown(text("Under", "=ThisItem.Contact", start, 0, f"{gw} - {start + 26} - lblSdStage.Width", 20, 13, INK), phone), 0, 34)
    target = edit(u.table_target("btnSdRow", f"{gw} - If(galSdRows.AllItemsCount * {ts} > galSdRows.Height, 14, 0)", 42, "Set(varSdRow, ThisItem.Id)", "=ThisItem.Title", "varSdRow = ThisItem.Id"), Height=f"={ts} - 3")
    chosen = "ThisItem.Id in colSdPicked.Id"
    body = gallery("Rows", ordered, ts, 320, 320, [
        shown(p.rect("recSdPicked", 0, 0, gw, f"{ts} - 1", "=RGBA(120, 120, 120, 0.06)"), chosen),
        line(text("Title", "=ThisItem.Title", x("Title"), 0, width("Title"), 22, 14, INK, True), 10, 9),
        placed(text("Contact", "=ThisItem.Contact", x("Contact"), 10, width("Contact"), 22, 14, INK), "Contact"),
        placed(text("Owner", "=ThisItem.Owner", x("Owner"), 10, width("Owner"), 22, 14, INK), "Owner"),
        stage, under,
        line(text("Amount", '=Text(ThisItem.Amount, "#,##0")', x("Amount"), 0, width("Amount"), 22, 14, INK, align="Right", clip=False), 10, 9),
        placed(text("Day", '=Text(ThisItem.Day, "d mmm yyyy", "es-PE")', x("Day"), 10, width("Day"), 22, 14, INK, clip=False), "Day"),
        p.rect("recSdLine", 0, f"{ts} - 1", gw, 1, EDGE), target,
        edit(check("Pick", chosen, f'=If({chosen}, "Quitar ", "Seleccionar ") & ThisItem.Title',
                   f"If({chosen}, RemoveIf(colSdPicked, Id = ThisItem.Id), Collect(colSdPicked, {{Id: ThisItem.Id}}))", 6, 0), Y=f"=({ts} - 33) / 2"),
    ], "Clientes", ShowScrollbar="=true")
    # TemplateSize cannot hold commas, so the row height is measured by a hidden rectangle (layout.md).
    ruler = shown(child(p.rect("recSdRowSize", None, None, "If(conSdTable.Width < 602, 64, 42)", 1, EDGE), "Start"), "false")
    total = f"CountRows({clients})"
    bar = shown(row("Tools", [child(label("Heading", "Clientes", 16, INK, True), "Center", 1),
                              child(edit(label("Total", f'={total} & If({total} = 1, " registro", " registros")', 13, MUTED, align="Right"), Width="=110"), "Center")],
                    52, gap=8, pad=2), f"{picked} = 0")
    chosen_bar = shown(edit(row("Picked", [
        child(label("Picked", f'={picked} & If({picked} = 1, " seleccionado", " seleccionados")', 14, INK, True), "Center", 1),
        child(btn("Export", "Exportar", 'Notify("Exportar la selección")', 100, "outline", 36), "Center"),
        child(btn("Unpick", "Quitar", "Clear(colSdPicked)", 88, "ghost", 36), "Center")], 52, gap=8, pad=2), Fill=SOFT), f"{picked} > 0")
    for n in (bar, chosen_bar):
        child(edit(n, PaddingLeft="=14", PaddingRight="=14"))
    none = shown(label("None", "Todavía no hay registros.", 13, MUTED, align="Center"), f"IsEmpty({clients})")
    none["props"].update(AutoHeight="=false", Height="=56", VerticalAlign="=VerticalAlign.Middle")
    add("TableCompact", "Tabla densa de borde a borde: filas de 42 px, orden por columna, selección múltiple con contador y tarjetas en el teléfono.",
        edit(top(box("Table", [ruler, bar, chosen_bar, child(p.rect("recSdTools", None, None, 10, 1, EDGE)), child(p.manual("conSdHeads", heads, h=40)),
                               child(p.rect("recSdHeads", None, None, 10, 1, EDGE)), none, child(body, flex=1)],
                      f"Max(1, Min({total}, 10)) * {ts} + 95", 1040, gap=0, pad=1, frame=True)), **p.radius(8)), rows=clients)
