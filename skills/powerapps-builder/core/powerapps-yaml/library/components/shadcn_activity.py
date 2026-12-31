"""What happened to a record, change by change: grouped by day and by month, with tabs by kind of change.

Every row of the gallery has the same height: the name of a group is a row too (Id 0). Studio measures one template for all,
and a gallery for each group would repeat its controls. Drawn with the pieces of shadcn_boards.py.
"""
ROW = 88      # height of a change with two lines of text
PAGE = 15      # changes shown at first, and added by the button


def register(u, b):
    """u is shadcn.py and b the drawing pieces of shadcn_boards.py."""
    p, child, btn, label, box, row = u.p, u.child, u.btn, u.label, u.box, u.row
    INK, MUTED, SUBTLE, SOFT, EDGE, PRIMARY = u.INK, u.MUTED, u.SUBTLE, u.SOFT, u.EDGE, u.PRIMARY
    add, edit, shown, table, q, glyph, text, hit, top, gallery = (
        b.add, b.edit, b.shown, b.table, b.q, b.glyph, b.text, b.hit, b.top, b.gallery)

    u.section = "Actividad"
    kinds = table("Kind Group Glyph Color Comment", *(
        [*q(kind, group), glyph(icon, "#" + color), f'"#{color}"', comment] for kind, group, icon, color, comment in (
            ("Comentario", "Notas", "message-square", "B45309", "true"), ("Tarea", "Plan", "list-checks", "1D4ED8", "false"),
            ("Reunión", "Plan", "calendar", "1D4ED8", "false"), ("Documento", "Archivos", "file-text", "6D28D9", "false"),
            ("Estado", "Gestión", "activity", "15803D", "false"), ("Riesgo", "Gestión", "shield-alert", "B91C1C", "false"),
            ("Datos", "Gestión", "pencil", "525252", "false"))))
    ago = lambda n, unit="Days": f"DateAdd(Now(), -{n}, TimeUnit.{unit})"
    changes = table("Id Date Person Kind Detail", *(
        [str(i), when, *q(who, kind, detail)] for i, (when, who, kind, detail) in enumerate((
            (ago(20, "Minutes"), "Elena Ruiz", "Tarea", "Pasó Validar el diseño a Completada"),
            (ago(1), "Marco Soto", "Comentario", "Probé el registro con dos casos reales y se entiende bien. Pediría que la evidencia se adjunte desde el mismo formulario, porque hoy hay que salir a otra pantalla."),
            (ago(1), "Elena Ruiz", "Documento", "Guardó el documento Casos de prueba.xlsx"),
            (ago(3), "Ana Torres", "Riesgo", "Guardó el riesgo Permisos del sitio incompletos"),
            (ago(5), "Elena Ruiz", "Reunión", "Guardó la reunión Demo de las pantallas"),
            (ago(35), "Ana Torres", "Datos", "Editó los datos generales"),
            (ago(38), "Marco Soto", "Tarea", "Pasó Validar el diseño a En curso"),
            (ago(66), "Ana Torres", "Estado", "Registró la solicitud")), 1)))

    # Group: 1 today, 2 yesterday, 3 the last seven days and, from 4 on, the month: 4 is this one, 5 the one before.
    day = "DateValue(Text(change.Date, \"yyyy-mm-dd\"))"
    group = (f"If({day} >= Today(), 1, {day} >= DateAdd(Today(), -1, TimeUnit.Days), 2, {day} >= DateAdd(Today(), -7, TimeUnit.Days), 3, "
             "4 + (Year(Today()) - Year(change.Date)) * 12 + Month(Today()) - Month(change.Date))")
    found = f"Filter({changes}, IsBlank(varSdGroup) || LookUp({kinds} As sort, sort.Kind = Kind, sort.Group) = varSdGroup)"
    most = f"Coalesce(varSdMost, {PAGE})"
    month = "DateAdd(Date(Year(Today()), Month(Today()), 1), 4 - part.Value, TimeUnit.Months)"
    name = ('Switch(part.Value, 1, "Hoy", 2, "Ayer", 3, "Últimos 7 días", '
            f'Proper(Text({month}, "[$-es-ES]mmmm", "es-ES")) & If(Year({month}) = Year(Today()), "", " " & Year({month})))')
    rows = (f"With({{all: AddColumns({found} As change, Group, {group})}}, With({{some: FirstN(SortByColumns(all, \"Date\", SortOrder.Descending), {most})}}, "
            "SortByColumns(Filter(Ungroup(Table({Rows: ForAll(Distinct(some, Group) As part, {Id: 0, Date: Date(9999, 12, 31), Group: part.Value, "
            f'Person: {name}, Kind: "", Detail: Text(CountIf(all, Group = part.Value)), Final: true}})}}, '
            '{Rows: ForAll(Filter(some, !(("|" & Group & "|") in varSdClosed)) As change, {Id: change.Id, Date: change.Date, Group: change.Group, Person: change.Person, Kind: change.Kind, '
            "Detail: change.Detail, Final: CountIf(some, Group = change.Group && Date < change.Date) = 0})}), Rows), !IsBlank(Group)), "
            '"Group", SortOrder.Ascending, "Date", SortOrder.Descending)))')

    g, w = "galSdRows", "galSdRows.Width"
    is_group, change = "ThisItem.Id = 0", "ThisItem.Id > 0"
    look = lambda column: f"LookUp({kinds}, Kind = ThisItem.Kind, {column})"
    closed = '("|" & ThisItem.Group & "|") in varSdClosed'
    comment = look("Comment")
    two = f"Len(ThisItem.Detail) * 7 > {w} - 100"      # the text takes two lines
    long = f"Len(ThisItem.Detail) * 7 > ({w} - 100) * 1.8"
    pill = "Len(ThisItem.Person) * 7 + 24"
    since = ("With({min: DateDiff(ThisItem.Date, Now(), TimeUnit.Minutes)}, If(min < 1, \"ahora\", min < 60, \"hace \" & min & \" min\", ThisItem.Date >= Today(), "
             "\"hace \" & RoundDown(min / 60, 0) & \" h\", ThisItem.Date >= DateAdd(Today(), -1, TimeUnit.Days), Text(ThisItem.Date, \"hh:mm\"), "
             "Text(ThisItem.Date, \"[$-es-ES]d mmm\" & If(Year(ThisItem.Date) = Year(Today()), \"\", \" yyyy\"), \"es-ES\")))")
    head = [
        shown(edit(p.label_mid("lblSdPart", "=ThisItem.Person", 8, 40, pill, 26, 12, INK, "Normal", "Center"), Fill=SOFT, **p.radius(13)), is_group),
        shown(p.rect("recSdPart", f"{pill} + 18", 52, f"{w} - Self.X - 76", 1, EDGE), is_group),
        shown(text("Many", "=ThisItem.Detail", f"{w} - 66", 43, 30, 20, 12, SUBTLE, align="Right", clip=False), is_group),
        shown(p.image("imgSdFold", f"=If({closed}, {glyph('chevron-right')}, {glyph('chevron-down')})", f"{w} - 28", 45, 16, 16, ""), is_group)]
    said = p.label_mid("lblSdDetail", p.ellipsis("ThisItem.Detail", "Self.Width / 7 * 1.8"), f"If({comment}, 64, 54)", f"If({comment}, 39, 33)", f"{w} - 100", f"If({two}, 42, 22)", 13, INK)
    edit(said, Wrap="=true", VerticalAlign="=VerticalAlign.Top", AccessibleLabel='=ThisItem.Detail & ", " & Text(ThisItem.Date, "[$-es-ES]d mmm yyyy, hh:mm", "es-ES")')
    body = [
        shown(p.rect("recSdNext", 25, 52, 2, ROW - 52, EDGE), f"{change} && !ThisItem.Final"),
        shown(p.manual("conSdKind", [p.image("imgSdKind", "=" + look("Glyph"), 9, 9, 18, 18, "")], 8, 8, 36, 36,
                       fill=f'=ColorFade(ColorValue(Coalesce({look("Color")}, "#525252")), 0.86)', r=18), change),
        shown(text("Who", f'=ThisItem.Person & If({comment}, " comentó", "")', 54, 10, f"{w} - 168", 22, 14, INK, True), change),
        shown(text("When", "=" + since, f"{w} - 112", 11, 84, 20, 12, SUBTLE, align="Right", clip=False), change),
        shown(p.manual("conSdSaid", [], 54, 36, f"{w} - 64", f"If({two}, 48, 28)", fill=SOFT, r=8, border=EDGE), f"{change} && {comment}"),
        shown(said, change),
        shown(p.image("imgSdGo", "=" + glyph("chevron-right"), f"{w} - 26", 12, 14, 14, ""), "btnSdChange.Visible")]
    fold = ('Set(varSdClosed, If(' + closed + ', Substitute(varSdClosed, "|" & ThisItem.Group & "|", ""), varSdClosed & "|" & ThisItem.Group & "|"))')
    # The buttons start 2 px inside the gallery, which would cut their focus border.
    touch = [
        shown(edit(hit("Part", f'=If({closed}, "Mostrar ", "Ocultar ") & Lower(ThisItem.Person)', fold), X="=2", Y="=36", Width=f"={w} - 4", Height="=34"), is_group),
        shown(edit(hit("Change", '="Leer completo: " & ThisItem.Person', "Set(varSdRead, ThisItem.Id)"), X="=2", Y="=0", Width=f"={w} - 4", Height=f"=If({two}, {ROW - 2}, 62)"), f"{change} && {long}")]
    view = gallery("Rows", rows, ROW, 480, f"CountRows({rows}) * {ROW}", [*head, *body, *touch], "Historial", ShowScrollbar="=false", TemplatePadding="=0")

    # The tabs come from the groups of `kinds`; the first one shows everything.
    names = f"Distinct({kinds}, Group)"
    tabs = f'ForAll(Sequence(CountRows({names}) + 1) As place, {{Group: If(place.Value = 1, "", Index({names}, place.Value - 1).Value)}})'
    here, wide = 'If(IsBlank(ThisItem.Group), IsBlank(varSdGroup), ThisItem.Group = varSdGroup)', "galSdTabs.TemplateWidth"
    bar = gallery("Tabs", tabs, 40, f"Min(Parent.Width - 36, 92 * CountRows({tabs}))", 40, [
        shown(p.rect("recSdTab", 8, 38, f"{wide} - 16", 2, PRIMARY), here),
        edit(p.label_mid("lblSdTab", '=Coalesce(ThisItem.Group, "Todo")', 0, 0, wide, 38, 14, INK, "Semibold", "Center"), Color=f"=If({here}, {INK[1:]}, {MUTED[1:]})"),
        edit(hit("Tab", f'="Ver " & Coalesce(ThisItem.Group, "Todo") & If({here}, ", pestaña abierta", "")', f'Set(varSdGroup, ThisItem.Group); Set(varSdMost, {PAGE}); Set(varSdRead, Blank())', 6), Width=f"={wide}", Height="=36")],
        "Tipos de cambio", WrapCount=f"=CountRows({tabs})", ShowScrollbar="=false", TemplatePadding="=0")

    read = f"LookUp({changes}, Id = varSdRead)"
    full = box("Read", [
        child(row("ReadHead", [child(label("ReadWho", f"={read}.Person", 14, INK, True), "Center", 1), child(btn("ReadClose", "Cerrar", "Set(varSdRead, Blank())", 80, "ghost", 32), "Center")], 36, gap=8)),
        label("ReadText", f"={read}.Detail", 14)], 100, 480, gap=6, pad=12, frame=True)
    full["props"]["Height"] = "=lblSdReadText.Height + 72"
    shown(edit(child(full), Fill=SOFT), "!IsBlank(varSdRead)")
    left = f"CountRows({found}) - {most}"
    more = shown(child(btn("More", f'="Ver " & Min({PAGE}, {left}) & " más"', f"Set(varSdMost, {most} + {PAGE})", 140, "outline"), "Center"), f"{left} > 0")
    none = shown(label("None", "Todavía no hay cambios de este tipo.", 14, MUTED), f"CountRows({found}) = 0")
    child(bar, "Start")
    kids = [label("Title", "Historial", 16, INK, True), bar, full, none, child(view), more]
    add("ActivityHistory", "Historial de un registro: cambios agrupados por día y por mes, con pestañas por tipo. Un comentario largo se abre completo y cada grupo se puede ocultar.",
        top(box("History", kids, u.content_height(kids) + " + 32", 520, gap=12, pad=16, frame=True)), changes=changes, kinds=kinds)
