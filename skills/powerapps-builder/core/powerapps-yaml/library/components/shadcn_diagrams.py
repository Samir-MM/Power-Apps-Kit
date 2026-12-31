"""The architecture of a system as a grid: one element in each cell, its arrows, and the zones behind them.

It is made of native controls. An SVG written by a formula drew its parts piled up in Studio (2026-12-18), and a gallery is
also what makes every element a button. Each cell draws its part of the lines, so nothing has to be placed over the grid.
Drawn with the pieces of shadcn_boards.py. The PDF of a diagram: references/print-pdf.md.
"""
# Zone: (dot, tint, ink). The tint and its ink are a pair that reads on light and dark surfaces.
ZONES = {"azul": ("3B82F6", "DBEAFE", "1E40AF"), "verde": ("22C55E", "DCFCE7", "166534"), "morado": ("8B5CF6", "EDE9FE", "5B21B6"),
         "naranja": ("F97316", "FFEDD5", "9A3412"), "rojo": ("EF4444", "FEE2E2", "991B1B"), "gris": ("737373", "EFEFEF", "404040")}
# Literal colors of the sheet to print: paper is white whatever the theme of the app.
PAPER = {name: f'=ColorValue("#{tone}")' for name, tone in {"surface": "FFFFFF", "edge": "D4D4D4", "ink": "171717", "muted": "525252"}.items()}
LINE = "7F7F7F"
MOST = 10      # columns and rows
SHEET = (1123, 794)      # horizontal A4, in pixels


def sheet_width(nodes):
    """Width of the horizontal sheet that holds the whole diagram: an A4, or larger in the same proportion. nodes: its table."""
    wide, tall = SHEET
    return f"RoundUp(Max({wide}, 64 + 160 * Max({nodes}, Col), (170 + 104 * Max({nodes}, Row)) * {wide} / {tall}), 0)"


def register(u, b):
    """u is shadcn.py and b the drawing pieces of shadcn_boards.py."""
    p, child, btn, label, box, row = u.p, u.child, u.btn, u.label, u.box, u.row
    INK, MUTED, WHITE, SOFT, EDGE, PRIMARY, CLEAR = u.INK, u.MUTED, u.WHITE, u.SOFT, u.EDGE, u.PRIMARY, u.CLEAR
    add, edit, shown, table, q, glyph, text, hit, top, gallery = (
        b.add, b.edit, b.shown, b.table, b.q, b.glyph, b.text, b.hit, b.top, b.gallery)

    u.section = "Diagramas"
    kinds = table("Kind Glyph", *([f'"{kind}"', glyph(icon)] for kind, icon in (
        ("Usuario", "user"), ("Grupo", "users"), ("App", "app-window"), ("Flujo", "workflow"), ("Lista", "list"), ("Reporte", "bar-chart-3"),
        ("Correo", "mail"), ("Chat", "message-square"), ("API", "plug"), ("Sitio web", "globe"), ("Inicio de sesión", "key-round"),
        ("Servidor", "server"), ("Máquina virtual", "monitor"), ("Base de datos", "database"), ("Almacenamiento", "hard-drive"),
        ("Firewall", "brick-wall-fire"), ("Balanceador", "network"), ("Nube", "cloud"))))
    sample = table(
        "Id Title Detail Kind Col Row Origins Zone ZoneColor",
        ["1", *q("Personal", "Registra solicitudes", "Usuario"), "1", "1", *q("|", "", "")],
        ["2", *q("App de registro", "Pantallas y permisos", "App"), "2", "1", *q("|1|", "Aplicación", "azul")],
        ["3", *q("Aprobación", "Avisa a quien decide", "Flujo"), "3", "1", *q("|2|", "Aplicación", "azul")],
        ["4", *q("Correo", "Llega al aprobar", "Correo"), "4", "1", *q("|3|", "", "")],
        ["5", *q("Firewall", "Entrada a la red", "Firewall"), "2", "2", *q("|1|", "Red interna", "naranja")],
        ["6", *q("Servidor", "Recibe los datos", "Servidor"), "3", "2", *q("|5|3|", "Red interna", "naranja")],
        ["7", *q("Base de datos", "Guarda el historial", "Base de datos"), "4", "2", *q("|6|", "Red interna", "naranja")],
    )
    editable = "!false"      # `editable`: a true or false formula; false leaves the diagram to read
    # After the first change the diagram draws its own copy, so it works without a list behind it.
    current = f"If(varSdEdited, colSdNodes, {sample})"

    def zone_color(name, part, paper=False):
        colors = ", ".join(f'"{key}", ' + (f'ColorValue("#{tones[part]}")' if paper else p.rgba(tones[part])[1:]) for key, tones in ZONES.items())
        last = f'ColorValue("#{ZONES["gris"][part]}")' if paper else p.rgba(ZONES["gris"][part])[1:]
        return f"Switch({name}, {colors}, {last})"

    def cells(nodes, cols, rows):
        """One row for each cell: its element, its zone and the sides where a line leaves or arrives."""
        zones = ("ForAll(Distinct(Filter(parts, !IsBlank(Zone)), Zone) As found, With({own: Filter(parts, Zone = found.Value)}, "
                 '{Zone: found.Value, Color: Coalesce(LookUp(own, !IsBlank(ZoneColor), ZoneColor), "azul"), '
                 "C1: Min(own, Col), C2: Max(own, Col), R1: Min(own, Row), R2: Max(own, Row)}))")
        # A line goes along one row and one column. It leaves sideways; with an element in the way, it leaves up or down.
        # A tip says the side of the element where the arrow arrives.
        # Every pair of elements is looked at once, and the ones without an arrow leave.
        lines = ("Filter(ForAll(Sequence(CountRows(parts) * CountRows(parts)) As pair, "
                 "With({origin: Index(parts, Mod(pair.Value - 1, CountRows(parts)) + 1), target: Index(parts, RoundDown((pair.Value - 1) / CountRows(parts), 0) + 1)}, "
                 "With({C1: Min(origin.Col, target.Col), C2: Max(origin.Col, target.Col)}, "
                 "With({turns: origin.Row <> target.Row && CountIf(parts, Row = origin.Row && Col >= C1 && Col <= C2 && Id <> origin.Id) > 0}, "
                 '{Linked: origin.Id <> target.Id && ("|" & origin.Id & "|") in target.Origins, '
                 "C1: C1, C2: C2, R1: Min(origin.Row, target.Row), R2: Max(origin.Row, target.Row), "
                 "AlongRow: If(turns, target.Row, origin.Row), AlongCol: If(turns, origin.Col, target.Col), ToCol: target.Col, ToRow: target.Row, "
                 'Tip: If(origin.Col <> target.Col && (turns || origin.Row = target.Row), If(origin.Col < target.Col, "left", "right"), '
                 'If(origin.Row < target.Row, "up", "down"))})))), Linked)')
        return (f"With({{parts: {nodes}, cols: {cols}, rows: {rows}}}, With({{zones: {zones}, lines: {lines}}}, "
                "ForAll(Sequence(cols * rows) As cell, With({c: Mod(cell.Value - 1, cols) + 1, r: RoundDown((cell.Value - 1) / cols, 0) + 1}, "
                "With({node: LookUp(parts, Col = c && Row = r), zone: LookUp(zones, C1 <= c && c <= C2 && R1 <= r && r <= R2), "
                "here: Filter(lines, AlongRow = r && C1 <= c && c <= C2 || AlongCol = c && R1 <= r && r <= R2)}, "
                "{Col: c, Row: r, Id: node.Id, Title: node.Title, Detail: node.Detail, Kind: node.Kind, Origins: node.Origins, "
                f"Glyph: LookUp({kinds}, Kind = node.Kind, Glyph), Zone: zone.Zone, ZoneColor: zone.Color, "
                "ZoneLeft: zone.C1 = c, ZoneRight: zone.C2 = c, ZoneTop: zone.R1 = r, ZoneBottom: zone.R2 = r, "
                "GoesLeft: CountIf(here, AlongRow = r && C1 < c && c <= C2) > 0, GoesRight: CountIf(here, AlongRow = r && C1 <= c && c < C2) > 0, "
                "GoesUp: CountIf(here, AlongCol = c && R1 < r && r <= R2) > 0, GoesDown: CountIf(here, AlongCol = c && R1 <= r && r < R2) > 0, "
                'Tips: Concat(Filter(here, ToCol = c && ToRow = r), Tip, "|")})))))')

    def grid(nodes, open_=None):
        """The gallery of cells. open_: what a cell does; without it, the diagram is drawn to print."""
        paper, g = open_ is None, "galSdCells"
        least, most, high, card_h, y, gap = (160, 250, 104, 62, 27, 15) if paper else (184, 250, 132, 86, 32, 20)
        used = [f"Max({nodes}, {side})" for side in ("Col", "Row")]
        cols, rows = (f"Max(1, {n})" if paper else f"If({editable}, Min({MOST}, Max({floor}, {n} + 1)), Max(1, {n}))" for n, floor in zip(used, (4, 3)))
        w, mid = f"{g}.TemplateWidth", y + card_h // 2
        center, card_w, has = f"{w} / 2", f"{w} - {2 * gap}", "!IsBlank(ThisItem.Id)"
        left, up, right, down = (f"If(ThisItem.Zone{side}, 5, 0)" for side in ("Left", "Top", "Right", "Bottom"))
        area = (left, up, f"{w} - {left} - {right}", f"{high} - {up} - {down}")
        if paper:      # a browser prints a rectangle, and leaves out the fill of a container (Studio, 2026-12-31)
            zone = p.rect("recSdZone", *area, "=" + zone_color("ThisItem.ZoneColor", 1, True))
        else:      # a light veil, so it reads on a light and on a dark surface
            veil = ", ".join(f'"{key}", ' + p.rgba(tones[0])[1:].replace(", 1)", ", 0.14)") for key, tones in ZONES.items())
            zone = p.manual("conSdZone", [], *area, fill=f"=Switch(ThisItem.ZoneColor, {veil}, " + p.rgba(ZONES["gris"][0])[1:].replace(", 1)", ", 0.14)") + ")")
            for side in ("Top", "Bottom"):
                for end in ("Left", "Right"):
                    zone["props"][f"Radius{side}{end}"] = f"=If(ThisItem.Zone{side} && ThisItem.Zone{end}, 8, 0)"
        shown(zone, "!IsBlank(ThisItem.Zone)")
        lines = [shown(p.rect("recSd" + key, x, at, wide, tall, "#" + LINE), "ThisItem.Goes" + key) for key, x, at, wide, tall in (
            ("Left", 0, mid - 1, f"{center} + 1", 2), ("Right", f"{center} - 1", mid - 1, f"{center} + 1", 2),
            ("Up", f"{center} - 1", 0, 2, mid), ("Down", f"{center} - 1", mid, 2, high - mid))]
        name = text("Zone", "=ThisItem.Zone", 14, 4 if paper else 7, f"Min({w} - 28, Len(ThisItem.Zone) * 6.8 + 16)", 20, 12,
                    "=" + zone_color("ThisItem.ZoneColor", 2, paper), True, "Left" if paper else "Center")
        if not paper:
            edit(name, Fill="=" + zone_color("ThisItem.ZoneColor", 1), **p.radius(6))
        shown(name, "ThisItem.ZoneLeft && ThisItem.ZoneTop")
        tips = [shown(p.image("imgSd" + key, "=" + glyph(icon, "#" + LINE), x, at, 14, 14, ""), f'"{side}" in ThisItem.Tips') for key, icon, side, x, at in (
            ("TipRight", "chevron-right", "left", gap - 11, mid - 7), ("TipLeft", "chevron-left", "right", f"{w} - {gap + 3}", mid - 7),
            ("TipDown", "chevron-down", "up", f"{center} - 7", y - 11), ("TipUp", "chevron-up", "down", f"{center} - 7", y + card_h - 3))]
        card = p.manual("conSdNode", [], gap, y, card_w, card_h, fill=PAPER["surface"] if paper else WHITE, r=10, border=PAPER["edge"] if paper else EDGE)
        if paper:
            face = [p.image("imgSdNode", "=ThisItem.Glyph", gap + 9, y + (card_h - 22) // 2, 22, 22, ""),
                    edit(text("Node", "=" + p.ellipsis("ThisItem.Title", "Self.Width / 6.6 * 1.8")[1:], gap + 38, y + 4, f"{card_w} - 44", card_h - 8, 12, PAPER["ink"], True, clip=False), Wrap="=true")]
        else:
            face = [p.image("imgSdNode", "=ThisItem.Glyph", f"{center} - 12", y + 10, 24, 24, ""),
                    text("Node", "=ThisItem.Title", gap + 6, y + 36, f"{card_w} - 12", 22, 14, INK, True, "Center"),
                    text("NodeDetail", "=ThisItem.Detail", gap + 6, y + 59, f"{card_w} - 12", 18, 12, MUTED, align="Center")]
        for n in (card, *face):
            shown(n, has)
        touch = []
        if not paper:
            free = f"{editable} && IsBlank(ThisItem.Id)"
            touch = [shown(p.image("imgSdFree", "=" + glyph("plus"), f"{center} - 8", mid - 8, 16, 16, ""),
                           f"{free} && !(ThisItem.GoesLeft || ThisItem.GoesRight || ThisItem.GoesUp || ThisItem.GoesDown)"),
                     shown(edit(hit("Node", f'=If({has}, ThisItem.Title & ": " & ThisItem.Detail, "Agregar en la columna " & ThisItem.Col & ", fila " & ThisItem.Row)', open_, 10),
                                X=f"={gap}", Y=f"={y}", Width=f"={card_w}", Height=f"={card_h}"), f"{has} || {editable}")]
        # The columns of the sheet never follow the screen: a gallery does not measure them again while it prints (Studio, 2026-12-31).
        room = f"{sheet_width(nodes)} - 68" if paper else "Parent.Width - 4"
        view = gallery("Cells", cells(nodes, cols, rows), high, f"{cols} * Max({least}, Min({most}, RoundDown(({room}) / {cols}, 0)))", f"{rows} * {high}",
                       [zone, *lines, name, *tips, card, *face, *touch], "Arquitectura", WrapCount="=" + cols, ShowScrollbar="=false", TemplatePadding="=0")
        child(view, "Start")
        edit(view, LayoutMinWidth="=Self.Width")
        return edit(p.auto("conSdGrid", [view], "H", 0, w=960, h=f"{rows} * {high} + 16", align="Start"), LayoutOverflowX="=LayoutOverflow.Scroll")

    # The diagram that is edited ---------------------------------------------------------------------------------------
    shut = "Set(varSdOpen, false); Set(varSdAsk, false)"
    typed = "Trim(txtSdZone.Text)"
    zone_now = f"LookUp({current}, Lower(Zone) = Lower({typed}))"      # the zone that already has the name being written
    # A new element comes from the one before it in its row.
    before = f"First(SortByColumns(Filter({current}, Row = ThisItem.Row && Col < ThisItem.Col), \"Col\", SortOrder.Descending)).Id"
    fields = "Reset(txtSdTitle); Reset(txtSdDetail); Reset(drpSdKind); Reset(drpSdCol); Reset(drpSdRow); Reset(txtSdZone)"
    open_ = ('Set(varSdNode, ThisItem); Set(varSdOrigins, If(IsBlank(ThisItem.Id), With({last: ' + before + '}, If(IsBlank(last), "|", "|" & last & "|")), Coalesce(ThisItem.Origins, "|"))); '
             f'Set(varSdColor, If(IsBlank(ThisItem.Id), "", ThisItem.ZoneColor)); Set(varSdAsk, false); {fields}; Set(varSdOpen, true)')
    board = grid(current, open_)
    root = top(box("Diagram", [
        label("Title", "Arquitectura", 16, INK, True),
        label("Hint", f'=If({editable}, "Toca un espacio libre para agregar un elemento, o un elemento para cambiarlo.", "Toca un elemento para ver su detalle.")', 13, MUTED),
        child(board)], board["props"]["Height"][1:] + " + 92", 1080, gap=8, pad=16, frame=True))

    lock = f"=If({editable}, DisplayMode.Edit, DisplayMode.View)"
    def written(key, title, hint, value):
        return [label("Field" + key, title, 14, INK, True), child(edit(u.field(key, hint), Default="=" + value, AccessibleLabel=f'="{title}"', DisplayMode=lock))]

    def choice(key, title, items, value):
        return [label("Field" + key, title, 14, INK, True), child(edit(u.modern("Dropdown", "drpSd" + key), Items="=" + items, Default="=" + value, AccessibleLabel=f'="{title}"', DisplayMode=lock))]

    def pair(key, *sides):
        """Two fields in one row; one under the other in a narrow panel."""
        narrow = "conSdPanel.Width < 480"
        half = f"If({narrow}, conSdPanel.Width - 44, (conSdPanel.Width - 56) / 2)"
        kids = [child(p.auto(f"conSd{key}{i}", side, "V", 6, w=half, h=68, pad=(2,) * 4, align="Stretch"), "Start") for i, side in enumerate(sides)]
        return child(p.auto("conSd" + key, kids, f"=If({narrow}, LayoutDirection.Vertical, LayoutDirection.Horizontal)", 8, w=460, h=f"If({narrow}, 148, 72)", align="Start"))
    places = "ForAll(Sequence(%d), {Value: Text(Value)})" % MOST
    others = f"Filter({current}, Id <> Coalesce(varSdNode.Id, -1))"
    linked = '(("|" & ThisItem.Id & "|") in varSdOrigins)'
    from_w = "galSdFrom.TemplateWidth"
    origin = gallery("From", others, 44, 460, f"Max(44, Min(3, RoundUp(CountRows({others}) / 2, 0)) * 44)", [
        p.manual("conSdFrom", [
            p.image("imgSdFromBox", f'=If({linked}, {glyph("square-check-big")}, {glyph("square")})', 10, 11, 18, 18, ""),
            text("From", "=ThisItem.Title", 36, 10, "Parent.Width - 44", 20, 13, INK),
            edit(hit("From", f'=If({linked}, "Quitar la flecha desde ", "Agregar una flecha desde ") & ThisItem.Title',
                     f'Set(varSdOrigins, If({linked}, Substitute(varSdOrigins, "|" & ThisItem.Id & "|", "|"), varSdOrigins & ThisItem.Id & "|"))', 7), DisplayMode=lock)],
            2, 2, f"{from_w} - 16", 40, fill=f"=If({linked}, {SOFT[1:]}, {WHITE[1:]})", r=7, border=EDGE)],
        "Elementos desde los que llega una flecha", WrapCount="=2", ShowScrollbar="=true", TemplatePadding="=0")
    color = f'Coalesce(varSdColor, {zone_now}.ZoneColor, "azul")'
    dots = gallery("Colors", table("Name", *([f'"{name}"'] for name in ZONES)), 40, 460, 40, [
        shown(p.manual("conSdRing", [], 2, 2, 36, 36, r=18, border=INK, fill=CLEAR), "ThisItem.Name = lblSdTone.Text"),
        p.manual("conSdDot", [], 8, 8, 24, 24, r=12, fill="=" + zone_color("ThisItem.Name", 0)),
        edit(hit("Color", '="Zona de color " & ThisItem.Name & If(ThisItem.Name = lblSdTone.Text, ", elegido", "")', "Set(varSdColor, ThisItem.Name)", 18), X="=2", Y="=2", Width="=36", Height="=36", DisplayMode=lock)],
        "Color de la zona", TemplatePadding="=0", ShowScrollbar="=false")
    dots["variant"] = "Horizontal"
    taken = f"!IsBlank(LookUp({others}, Col = Value(drpSdCol.Selected.Value) && Row = Value(drpSdRow.Selected.Value), Id))"
    values = ("Title: Trim(txtSdTitle.Text), Detail: Trim(txtSdDetail.Text), Kind: drpSdKind.Selected.Kind, Col: Value(drpSdCol.Selected.Value), "
              "Row: Value(drpSdRow.Selected.Value), Origins: varSdOrigins, Zone: area, ZoneColor: tone")
    own = f"If(!varSdEdited, ClearCollect(colSdNodes, {sample}); Set(varSdEdited, true))"
    save = (f'With({{area: If(IsBlank({typed}), "", Coalesce({zone_now}.Zone, {typed})), tone: If(IsBlank({typed}), "", lblSdTone.Text)}}, {own}; '
            "UpdateIf(colSdNodes, !IsBlank(area) && Zone = area, {ZoneColor: tone}); "
            f"If(IsBlank(varSdNode.Id), Collect(colSdNodes, {{Id: Max(colSdNodes, Id) + 1, {values}}}), UpdateIf(colSdNodes, Id = varSdNode.Id, {{{values}}}))); {shut}")
    # Its arrows go with it: an Id that nobody has would draw nothing, and could belong to another element later.
    drop = f'{own}; RemoveIf(colSdNodes, Id = varSdNode.Id); UpdateIf(colSdNodes, ("|" & varSdNode.Id & "|") in Origins, {{Origins: Substitute(Origins, "|" & varSdNode.Id & "|", "|")}}); {shut}'
    ready = f"!IsBlank(Trim(txtSdTitle.Text)) && !({taken})"
    asks = shown(child(row("Ask", [child(label("Ask", "¿Quitar el elemento y sus flechas?", 14, INK, True), "Center", 1),
                             child(btn("Keep", "No", "Set(varSdAsk, false)", 64, "outline"), "Center"), child(edit(btn("Drop", "Sí, quitar", drop, 104, "danger"), FocusedBorderColor=PAPER["surface"]), "Center")], 44, gap=8)), "varSdAsk")
    acts = shown(child(row("Acts", [child(shown(btn("Remove", "Quitar", "Set(varSdAsk, true)", 92, "outline"), f"{editable} && !IsBlank(varSdNode.Id)"), "Center"),
                              child(p.manual("conSdGap", [], h=1), "Center", 1), child(btn("Cancel", f'=If({editable}, "Cancelar", "Cerrar")', shut, 104, "outline"), "Center"),
                              child(shown(edit(btn("Save", "Guardar", save, 104), DisplayMode=f"=If({ready}, DisplayMode.Edit, DisplayMode.Disabled)", DisabledFill=SOFT, DisabledColor=MUTED), editable), "Center")], 44, gap=8)), "!varSdAsk")
    kids = [
        label("Panel", f'=If(IsBlank(varSdNode.Id), "Nuevo elemento", {editable}, "Editar elemento", "Elemento")', 18, INK, True),
        pair("Names", written("Title", "Elemento", "Ej. Lista de registros", 'Coalesce(varSdNode.Title, "")'), choice("Kind", "Tipo", kinds, f"If(IsBlank(varSdNode.Id), First({kinds}), LookUp({kinds}, Kind = varSdNode.Kind))")),
        pair("Details", written("Detail", "Qué hace (opcional)", "Ej. Guarda los datos", 'Coalesce(varSdNode.Detail, "")'),
             written("Zone", "Zona o contenedor (opcional)", "Ej. Red interna", 'If(IsBlank(varSdNode.Id), "", Coalesce(varSdNode.Zone, ""))')),
        shown(child(row("Tone", [child(edit(label("FieldTone", "Color de la zona:", 14, INK, True), Width="=140"), "Center"), child(label("Tone", "=" + color, 14, MUTED), "Center", 1)], 24, gap=6)), f"!IsBlank({typed})"),
        shown(child(dots), f"!IsBlank({typed})"),
        pair("Place", choice("Col", "Columna", places, "{Value: Text(varSdNode.Col)}"), choice("Row", "Fila", places, "{Value: Text(varSdNode.Row)}")),
        label("Origins", "¿Desde qué elementos llega la flecha?", 14, INK, True),
        child(origin),
        shown(edit(label("Wrong", "En esa columna y fila ya hay un elemento. Elige otro lugar.", 13, "=" + b.tone('"danger"', 1)), Fill="=" + b.tone('"danger"', 0), PaddingLeft="=10", **p.radius(6)), taken),
        asks, acts]
    panel = box("Panel", kids, f"Min({u.content_height(kids)}, 640, Parent.Height - 24)", "Min(560, Parent.Width - 32)", gap=12, pad=20, frame=True, extra={"LayoutOverflowY": "=LayoutOverflow.Scroll"})
    top(edit(panel, X="=(Parent.Width - Self.Width) / 2", Y="=(Parent.Height - Self.Height) / 2"))
    outside = edit(p.button("btnSdOutside", "", 0, 0, "Parent.Width", "Parent.Height", 14, WHITE, "=RGBA(0, 0, 0, 0.45)", shut, r=0), Tooltip='="Cerrar sin guardar"', TabIndex="=-1")
    layer = p.manual("conSdOverlay", [outside, panel], 0, 0, "Parent.Width", "Parent.Height", extra={"Visible": "=varSdOpen"})
    add("ArchitectureDiagram", "Arquitectura en una cuadrícula: elementos con su ícono, flechas que se dibujan solas y zonas de color. Toca un espacio libre para agregar un elemento.",
        root, layer, nodes=sample, kinds=kinds, editable=editable)

    # The same diagram on a sheet ----------------------------------------------------------------------------------------
    sheet = grid(sample)
    sheet["name"] = "conSdSheet"
    edit(sheet, Width="=" + sheet_width(sample) + " - 64", LayoutOverflowX="=LayoutOverflow.Scroll", Fill=PAPER["surface"])
    add("ArchitectureDiagramPaper", "La misma arquitectura para imprimir o guardar como PDF: colores claros y fijos, sin acciones.", sheet, nodes=sample, kinds=kinds)
