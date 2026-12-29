"""Charts drawn from your tables: an SVG for the shapes, native controls for figures and legends, buttons to choose.

The drawing is an Image whose viewBox has the size of the control in pixels, so its axis text is sharp and nothing stretches.
Every number reaches the SVG through Text(n, "0.0", "en-US"): with a comma decimal the shapes pile up (layout.md). Colors
of the marks are hex texts in the data (`accent`, `Hex`), because an SVG cannot read a Power Fx color. Grid and axis text
are a mid gray that reads on light and dark surfaces.
"""
# Studio test screens for these components, one list of columns per screen (component_sets.py).
groups = [
    ["TrendChart ColumnChart ColumnChartSingle", "StackedBars Sparkline"],
    ["ActivityHeatmap TimelineBars", "DonutChart RankedBars GaugeChart"],
]

import motion

AXIS = "#767676"       # axis text: 4.5:1 on white
FACE = "Segoe UI, Open Sans, sans-serif"     # the font of the app: figures are not code (ux-principles.md, 6)
GRID = "stroke='#7F7F7F' stroke-opacity='0.22' stroke-width='1'"
LEFT, TOP, BOTTOM = 44, 18, 24     # room of the axis texts around a plot, px


def num(value):
    return f'Text({value}, "0.0", "en-US")'


def tag(name, body=None, **attrs):
    """An SVG element as a Power Fx text. An attribute that starts with '=' is a number formula, '&' a text formula."""
    out = f'"<{name}'
    for key, value in attrs.items():
        key = key.replace("_", "-")
        value = str(value)
        if value.startswith("="):
            value = f'" & {num(value[1:])} & "'
        elif value.startswith("&"):
            value = f'" & {value[1:]} & "'
        out += f" {key}='{value}'"
    return out + ('/>"' if body is None else f'>" & {body} & "</{name}>"')


def words(value, x, y, anchor="middle", size=11, fill=AXIS, weight="normal"):
    safe = f'Substitute(Substitute({value}, "&", "&amp;"), "<", "&lt;")'
    return tag("text", safe, x=x, y=y, text_anchor=anchor, font_family=FACE, font_size=size, fill=fill, font_weight=weight)


def svg(*parts):
    return ('"data:image/svg+xml;utf8," & EncodeUrl("<svg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 " & '
            + num("wide") + ' & " " & ' + num("high") + ' & "\'>" & ' + " & ".join(parts) + ' & "</svg>")')


def let(*steps_and_body):
    """Nested With: each record can read the names of the ones before it."""
    *steps, body = steps_and_body
    for step in reversed(steps):
        body = f"With({{{step}}}, {body})"
    return body


SIZE = "wide: Max(1, Self.Width), high: Max(1, Self.Height)"


def axis(least="0"):
    """Records for let(): a round step (1, 2, 5 or 10) with three or four lines that cover from `least` to `most`."""
    return ("rough: Max(1, (most - " + least + ") / 3)",
            'power: 10 ^ (Len(Text(Int(rough), "0")) - 1)',
            "step: power * If(rough <= power, 1, rough <= 2 * power, 2, rough <= 5 * power, 5, 10)",
            f"base: Int({least} / step) * step",
            "lines: Max(1, RoundUp((most - Int(" + least + " / step) * step) / step, 0))",
            f"tall: high - {TOP + BOTTOM}, peak: base + lines * step")


def level(value):
    """The y of an amount inside a plot."""
    return f"high - {BOTTOM} - ({value} - base) / (peak - base) * tall"


def grid():
    amount = "(base + (rule.Value - 1) * step)"
    line = tag("line", x1=LEFT, x2="=wide", y1="=" + level(amount), y2="=" + level(amount)).replace("/>", f" {GRID}/>")
    mark = f'If(step >= 1000, Text({amount} / 1000, "#,##0") & "k", Text({amount}, "#,##0"))'
    return f"Concat(Sequence(lines + 1) As rule, {line} & {words(mark, 0, '=' + level(amount) + ' + 4', 'start')})"


def register(u, b):
    """u is shadcn.py and b the drawing pieces of shadcn_boards.py."""
    p, child, box = u.p, u.child, u.box
    INK, MUTED, WHITE, SOFT, EDGE, SUBTLE = u.INK, u.MUTED, u.WHITE, u.SOFT, u.EDGE, u.SUBTLE
    edit, shown, table, q, text, dot, hit, top = b.edit, b.shown, b.table, b.q, b.text, b.dot, b.hit, b.top

    def add(name, note, root, **tables):
        b.add(name, note, root, **tables)

    def card(key, parts, w):
        """A framed column of parts. parts: (node, height as number or formula)."""
        gap, pad = 12, 18
        fixed = sum(h for _, h in parts if isinstance(h, int)) + gap * (len(parts) - 1) + 2 * pad + 2
        height = " + ".join([str(fixed), *(h for _, h in parts if not isinstance(h, int))])
        return top(box(key, [child(n) for n, _ in parts], height, w, gap=gap, pad=pad, frame=True))

    def strip(key, kids, h):
        return p.manual("conSd" + key, kids, h=h), h

    def picture(key, formula, alt, x=0, y=0, w="Parent.Width", h="Parent.Height"):
        return p.image("imgSd" + key, "=" + formula, x, y, w, h, alt if alt.startswith("=") else alt, position="Fit")

    def toggle(var, value="ThisItem.Idx"):
        return f"Set({var}, If({var} = {value}, Blank(), {value}))"

    def inset(press, width, height):
        """Studio cuts the frame of a pressed button where it touches the edge of its gallery: 3 px away on every side."""
        return edit(press, X="=3", Y="=3", Width=f"={width} - 6", Height=f"={height} - 6")

    def bands(key, items, var, tip, left=LEFT):
        """One transparent button per mark, over the plot. The tooltip gives the exact value on hover. The drawing reads the
        same whole width per mark (recSd<key>Band): with a fraction, the buttons drift away from the marks in Studio."""
        band = f"recSd{key}Band.Width"
        ruler = shown(p.rect(f"recSd{key}Band", 0, 0, f"Max(1, RoundDown((Parent.Width - {left}) / Max(1, CountRows({items})), 0))", 1, EDGE), "false")
        g = f"galSd{key}Hits"
        press = inset(hit(key + "Pick", tip, toggle(var), 6), band, g + ".Height")
        view = b.gallery(key + "Hits", items, band, f"Min(Parent.Width - {left}, Max(1, CountRows({items})) * {band})", "Parent.Height", [press], "Elige un dato")
        view["variant"] = "Horizontal"
        return [ruler, edit(view, X=f"={left}", Y="=0")]

    still = "!true"          # `motion`: a true or false formula; true draws the marks when the chart arrives
    unit = '"S/ "'           # what goes before an amount
    better = '"subir"'       # the direction that is good news; "bajar" for costs, errors or open tickets

    def money(value):
        return f'{unit} & Text({value}, "[$-en-US]#,##0", "en-US")'

    def change(key, now, before, y, pick="Blank()"):
        """Rise or fall against another figure, with an icon: never color alone. It sits after the figure lblSd<key>Value.
        pick, the chosen row, is worked out once."""
        now, before = (v.replace(pick, "picked") for v in (now, before))
        both = f"With({{picked: {pick}}}, With({{now: {now}, before: {before}}}, "
        def by_rate(good, bad):
            return both + f'If((now < before) = ({better} = "bajar"), {good}, {bad})))'
        danger, success = '"danger"', '"success"'
        said = both + 'Text(Abs(now - before) / Max(1, before) * 100, "0") & " %"))'
        label = text(key + "Change", "=" + said, 23, 1, "Parent.Width - 26", 20, 12, "=" + by_rate(b.tone(success, 1), b.tone(danger, 1)), True, clip=False)
        return shown(p.manual(f"conSd{key}Change", [
            b.pic(key + "Change", let(f"picked: {pick}", f"now: {now}, before: {before}", f'ink: If((now < before) = ({better} = "bajar"), {b.tone_hex(success)}, {b.tone_hex(danger)})',
                                       f"If(now < before, {b.tinted('trending-down', 'ink')}, {b.tinted('trending-up', 'ink')})"), 7, 5, 12), label,
        ], after(key, 6), y, f"Len(lblSd{key}Change.Text) * 7 + 34", 22, fill="=" + by_rate(b.tone(success, 0), b.tone(danger, 0)), r=6), f"With({{picked: {pick}}}, {before}) > 0")

    def figure(key, value, y=0, size=30):
        return text(key + "Value", "=" + value, 0, y, f'Len(Substitute(Substitute(Substitute(Self.Text, ",", ""), ".", ""), " ", "")) * {round(size * 0.58, 2)} + 20', round(size * 1.5) + 1, size, INK, clip=False)

    def after(key, gap):
        """The X of what follows a figure."""
        return f"lblSd{key}Value.Width + {gap}"

    def tiles(key, parts, value, share, var=None):
        """Legend with figures: two or four per row. Tapping one keeps it and fades the others."""
        steps = ((520, 4), (200, 2))
        _, w = b.tiled(key, parts, 62, [], "", *steps)
        kids = [dot(key + "Dot", "ColorValue(ThisItem.Hex)", 12, 14, 8),
                text(key + "Name", "=ThisItem.Label", 26, 8, "Parent.Width - 34", 20, 12, SUBTLE),
                text(key + "Value", "=" + value, 12, 28, "Parent.Width - 64", 24, 16, INK),
                text(key + "Share", "=" + share, "Parent.Width - 52", 31, 42, 20, 12, SUBTLE, align="Right", clip=False)]
        if var:
            kids.append(hit(key + "Tile", "=ThisItem.Label", toggle(var), 8))
        cell = p.manual(f"conSd{key}Tile", kids, 2, 2, w + " - 8", 56, fill=SOFT, r=8,
                        border=f"=If({var} = ThisItem.Idx, {INK[1:]}, {SOFT[1:]})" if var else None)
        view, _ = b.tiled(key, parts, 62, [cell], "Leyenda", *steps)
        return view, view["props"]["Height"][1:].replace("Self.Width", f"galSd{key}.Width")

    def key_line(key, now, before, accent):
        """Legend of two series: this period, and the one it is compared with."""
        return strip(key + "Key", [
            p.rect(f"recSd{key}Now", 0, 9, 14, 3, f"=ColorValue({accent})"),
            text(key + "Now", now, 20, 0, 100, 20, 12, MUTED),
            p.rect(f"recSd{key}Before", 128, 9, 14, 3, "=RGBA(127, 127, 127, 0.55)"),
            text(key + "Before", before, 148, 0, 130, 20, 12, MUTED)], 20)

    def title(key, name, note, right=None, room=0):
        kids = [text(key + "Title", name, 0, 0, f"Parent.Width - {room}", 24, 15, INK, True),
                text(key + "Note", note, 0, 24, f"Parent.Width - {room}", 18, 12, MUTED)]
        return strip(key + "Head", kids + ([right] if right else []), 44)

    u.section = "Gráficos"
    months = "Ene Feb Mar Abr May Jun Jul Ago Set Oct Nov Dic".split()

    # Trend ----------------------------------------------------------------------------------------------------------
    points = table("Idx Label Amount Previous", *(
        [str(i), f'"{m}"', str(now), str(old)] for i, (m, now, old) in enumerate(zip(
            months, (15200, 16900, 21400, 21100, 17800, 20100, 21500, 19600, 20900, 22700, 19400, 25300),
            (14100, 14900, 15800, 15000, 16400, 15900, 17200, 17600, 16700, 18100, 17700, 19000)), 1)))
    spans = table("Label Take", ['"3M"', "3"], ['"6M"', "6"], ['"1A"', "12"])
    accent = '"#2A78D6"'
    take = f"Coalesce(varSdSpan, Max({spans}, Take))"
    seen = f"LastN({points}, {take})"
    chosen = f"LookUp({points}, Idx = varSdPoint)"

    def linked(columns):
        """Each dot with its neighbors. Idx is consecutive, so a neighbor is found by it."""
        near = ", ".join(f"{name}: LookUp(dots As other, other.Idx = d.Idx {step})" for name, step in
                         (("Early", "- 2"), ("Prior", "- 1"), ("Later", "+ 1")))
        return "links: ForAll(dots As d, {" + ", ".join(f"{c}: d.{c}" for c in columns.split()) + ", " + near + "})"

    def curve(field):
        """A smooth path through the dots that never leaves the plot."""
        clamp = "Max(ceiling, Min(ground, {}))"
        bend = (f'"C" & {num("d.X - gap * 2 / 3")} & " " & {num(clamp.format("prior + (here - early) / 6"))} & " " & '
                f'{num("d.X - gap / 3")} & " " & {num(clamp.format("here - (later - prior) / 6"))} & " "')
        return (f'Concat(links As d, With({{here: d.{field}, prior: Coalesce(d.Prior.{field}, d.{field}), '
                f'early: Coalesce(d.Early.{field}, d.Prior.{field}, d.{field}), later: Coalesce(d.Later.{field}, d.{field})}}, '
                f'If(d.Idx = start, "M", {bend}) & {num("d.X")} & " " & {num("here")} & " "))')

    fade = ('"<defs><linearGradient id=\'fade\' x1=\'0\' y1=\'0\' x2=\'0\' y2=\'1\'><stop offset=\'0\' stop-opacity=\'0.22\' stop-color=\'" & '
            + accent + ' & "\'/><stop offset=\'1\' stop-opacity=\'0\' stop-color=\'" & ' + accent + ' & "\'/></linearGradient></defs>"')

    def stroke(path, color, width=2, **more):
        return tag("path", d="&" + path, fill="none", stroke=color, stroke_width=width, stroke_linecap="round", stroke_linejoin="round", **more)

    def area(path, last):
        return tag("path", d=f'&{path} & "L" & {num(last)} & " " & {num("ground")} & " L" & {num("origin")} & " " & {num("ground")} & "Z"', fill="url(#fade)")

    def ring(x, y):
        """The chosen point: the mark, with a ring of the surface around it."""
        return tag("circle", cx=x, cy=y, r=5, fill="&" + accent, stroke="#FFFFFF", stroke_width=2)

    every = "Max(1, RoundUp(40 / gap, 0))"
    trend = let(
        f"{SIZE}, shown: {seen}",
        "most: Max(shown, Max(Amount, Coalesce(Previous, Amount))), lowest: Min(shown, Min(Amount, Coalesce(Previous, Amount))), "
        f"start: Min(shown, Idx), count: CountRows(shown), gap: recSdTrendBand.Width",
        "least: If(lowest > most * 0.4, lowest * 0.8, Min(0, lowest))",
        *axis("least"),
        f"ceiling: {TOP}, ground: high - {BOTTOM}, origin: {LEFT} + gap / 2",
        f"dots: ForAll(shown As one, {{Idx: one.Idx, Label: one.Label, X: {LEFT} + (one.Idx - start + 0.5) * gap, "
        f"Y: {level('one.Amount')}, Z: {level('Coalesce(one.Previous, base)')}}})",
        linked("Idx X Y Z"),
        f"now: {curve('Y')}, old: {curve('Z')}",
        svg(motion.chart_style(f"({still}) && IsBlank(varSdPoint)"), fade, grid(), area("now", "Last(dots).X"),
            f"If(Sum(shown, Previous) > 0, {stroke('old', '#7F7F7F', 1.5, stroke_opacity='0.7', stroke_dasharray='4 5')}, \"\")",
            stroke("now", "&" + accent, stroke_opacity="0.3"),
            stroke("now", "&" + accent, **{"class": motion.LINE, "pathLength": 1}),
            f"Concat(Filter(dots As d, d.Idx = varSdPoint || Mod(d.Idx - start, {every}) = 0) As d, "
            + words("d.Label", "=d.X", "=high - 5",
                    fill=f'" & If(d.Idx = varSdPoint, {accent}, "{AXIS}") & "') + ")",
            "Concat(Filter(dots As d, d.Idx = varSdPoint) As d, "
            + tag("line", x1="=d.X", x2="=d.X", y1="=ceiling", y2="=ground", stroke="&" + accent, stroke_opacity="0.45", stroke_width=1)
            + " & " + ring("=d.X", "=d.Y") + ")"))
    now = f"Coalesce(If(IsBlank(varSdPoint), Sum({seen}, Amount), {chosen}.Amount), 0)"
    old = f"Coalesce(If(IsBlank(varSdPoint), Sum({seen}, Previous), {chosen}.Previous), 0)"
    on = f"ThisItem.Take = {take}"
    span = edit(p.button("btnSdSpan", "=ThisItem.Label", 2, 2, 40, 26, 12, f"=If({on}, {INK[1:]}, {MUTED[1:]})",
                         f"=If({on}, {WHITE[1:]}, {SOFT[1:]})", "Set(varSdSpan, ThisItem.Take); Set(varSdPoint, Blank())", r=6),
                HoverFill=WHITE, PressedFill=WHITE)
    pills = b.gallery("Spans", spans, 44, "Parent.Width", 30, [span], "Periodo")
    pills["variant"] = "Horizontal"
    picker = p.manual("conSdSpans", [edit(pills, X="=0", Y="=0")], f"Parent.Width - CountRows({spans}) * 44", 0,
                      f"CountRows({spans}) * 44", 30, fill=SOFT, r=8)
    said = money(now)
    add("TrendChart", "Evolución con área suave, periodo anterior punteado y selector de periodo. Toca un punto para ver su cifra.",
        card("Trend", [
            title("Trend", "Ventas", f'=If(IsBlank(varSdPoint), "Total del periodo", {chosen}.Label)', picker, f"CountRows({spans}) * 44 - 8"),
            strip("TrendFigure", [
                figure("Trend", said),
                change("Trend", now, old, 13, chosen)], 46),
            strip("TrendPlot", [picture("TrendArt", trend, f'="Ventas de " & First({seen}).Label & " a " & Last({seen}).Label & ", total " & {money(f"Sum({seen}, Amount)")}'),
                                *bands("Trend", seen, "varSdPoint", '=ThisItem.Label & ": " & ' + money("ThisItem.Amount"))], 220),
            key_line("Trend", "Este periodo", "Periodo anterior", accent)], 640),
        points=points, spans=spans, accent=accent, better=better, motion=still, unit=unit)

    # Columns --------------------------------------------------------------------------------------------------------
    columns = table("Idx Label Amount Previous", *(
        [str(i), f'"{m}"', str(now), str(old)] for i, (m, now, old) in enumerate(zip(
            months[:8], (128, 164, 151, 190, 176, 214, 203, 236), (110, 132, 149, 158, 169, 171, 188, 197)), 1)))
    pick = f"LookUp({columns}, Idx = varSdColumn)"
    dim = 'If(IsBlank(varSdColumn) || varSdColumn = one.Idx, {}, {})'

    def column(value, x, fill, opacity, moves=False):
        y = level(value)
        def mark(solid, **more):
            return tag("rect", x=x, y="=" + y, width="=bar", height=f"=Max(0, high - {BOTTOM} - ({y}))", rx=4, fill=fill,
                       fill_opacity=f'&Text({solid}, "0.0", "en-US")', **more)
        # A pale column with the right height stays under the one that grows.
        return mark("0.3") + " & " + mark(opacity, **{"class": motion.COLUMN}) if moves else mark(opacity)

    for single in (False, True):
        key = "Bars" if single else "Columns"
        most = f"Max({columns}, Amount)" if single else f"Max({columns}, Max(Amount, Coalesce(Previous, 0)))"
        if single:
            marks = column("one.Amount", "=middle - bar / 2", "&" + accent, dim.format("1", "0.3"), True)
        else:
            marks = (column("Coalesce(one.Previous, 0)", "=middle - bar - 1", "#7F7F7F", dim.format("0.4", "0.2")) + " & "
                     + column("one.Amount", "=middle + 1", "&" + accent, dim.format("1", "0.3"), True))
        bars = let(
            f"{SIZE}, most: {most}, band: recSd{key}Band.Width",
            *axis(),
            "bar: Min(36, band * 0.58)" if single else "bar: Min(20, band * 0.32)",
            svg(motion.chart_style(f"({still}) && IsBlank(varSdColumn)"), grid(), f"Concat({columns} As one, With({{middle: {LEFT} + (one.Idx - 0.5) * band}}, " + marks + " & "
                + "If(Mod(one.Idx - 1, Max(1, RoundUp(34 / band, 0))) = 0 || one.Idx = varSdColumn, "
                + words("one.Label", "=middle", "=high - 5", fill=f'" & If(one.Idx = varSdColumn, {accent}, "{AXIS}") & "') + ', "")))'))
        now, old = (f"Coalesce(If(IsBlank(varSdColumn), Sum({columns}, {f}), {pick}.{f}), 0)" for f in ("Amount", "Previous"))
        said = f'Text({now}, "#,##0")'
        amount = [figure(key, said)] + ([] if single else [change(key, now, old, 13, pick)])
        body = [
            title(key, "Pedidos por mes" if single else "Pedidos atendidos", f'=If(IsBlank(varSdColumn), "Total del periodo", {pick}.Label)'),
            strip(key + "Figure", amount, 46),
            strip(key + "Plot", [picture(key + "Art", bars, f'="Pedidos de " & First({columns}).Label & " a " & Last({columns}).Label & ", total " & Sum({columns}, Amount)'),
                                 *bands(key, columns, "varSdColumn", '=ThisItem.Label & ": " & Text(ThisItem.Amount, "#,##0")')], 220)]
        if single:
            add("ColumnChartSingle", "Una columna por periodo. Toca una columna para ver su cifra.", card(key, body, 640),
                columns=columns, accent=accent, motion=still)
        else:
            add("ColumnChart", "Compara cada periodo con el anterior en dos columnas. Toca una para ver su cifra.",
                card(key, [*body, key_line(key, "Este año", "Año anterior", accent)], 640), columns=columns, accent=accent, better=better, motion=still)

    # Stacked bars ---------------------------------------------------------------------------------------------------
    days = "Lun Mar Mié Jue Vie Sáb Dom".split()
    periods = table("Idx Label", *([str(i), f'"{d}"'] for i, d in enumerate(days, 1)))
    hues = ['"#64748B"', '"#8B5CF6"', '"#5AA9E6"', '"#E8743B"']
    parts = table("Idx Label Hex", *([str(i), f'"{name}"', hue] for i, (name, hue) in enumerate(
        zip(("Cerradas", "En revisión", "En curso", "Vencidas"), hues), 1)))
    load = ((14, 16, 33, 4), (11, 17, 31, 4), (16, 18, 35, 3), (9, 13, 32, 5), (17, 19, 35, 4), (16, 22, 38, 3), (13, 18, 35, 3))
    amounts = table("Period Part Amount", *([str(i), str(j), str(v)] for i, line in enumerate(load, 1) for j, v in enumerate(line, 1)))
    whole = f"Sum(Filter({amounts} As unit, unit.Period = one.Idx), Amount)"
    lower = f"Sum(Filter({amounts} As unit, unit.Period = one.Idx && unit.Part < piece.Idx), Amount)"
    own = f"Sum(Filter({amounts} As unit, unit.Period = one.Idx && unit.Part = piece.Idx), Amount)"
    stacked = let(
        f"{SIZE}, sums: ForAll({periods} As one, {{Idx: one.Idx, Label: one.Label, Whole: {whole}}})",
        f"most: Max(1, Max(sums, Whole)), band: recSdStackedBand.Width, tall: high - {TOP + BOTTOM}",
        "bar: Min(48, band * 0.56)",
        svg(tag("line", x1=0, x2="=wide", y1=f"=high - {BOTTOM}", y2=f"=high - {BOTTOM}").replace("/>", f" {GRID}/>"),
            "Concat(sums As one, With({middle: (one.Idx - 0.5) * band, solid: "
            'If(IsBlank(varSdPeriod) || varSdPeriod = one.Idx, "1", "0.35")}, '
            + f"Concat({parts} As piece, With({{size: {own} / most * tall, under: {lower} / most * tall}}, If(size > 0, "
            + tag("rect", x="=middle - bar / 2", width="=bar", y=f"=high - {BOTTOM} - under - size", height="=Max(1, size - 2)", rx=3,
                  fill="&piece.Hex", fill_opacity="&solid") + ', ""))) & '
            + words('Text(one.Whole, "#,##0")', "=middle", f"=high - {BOTTOM + 7} - one.Whole / most * tall") + " & "
            + words("one.Label", "=middle", "=high - 5",
                    weight='" & If(varSdPeriod = one.Idx, "bold", "normal") & "') + "))"))
    inside = "(IsBlank(varSdPeriod) || unit.Period = varSdPeriod)"
    scope = f"Sum(Filter({amounts} As unit, {inside}), Amount)"

    def portion(row):
        return f"Sum(Filter({amounts} As unit, unit.Part = {row}.Idx && {inside}), Amount)"
    split = let(
        f"{SIZE}, whole: Max(1, {scope})",
        svg(f"Concat({parts} As piece, With({{before: Sum(Filter({amounts} As unit, unit.Part < piece.Idx && {inside}), Amount) / whole * wide}}, "
            + tag("rect", x="=before", y=0, height="=high", width=f"=Max(0, {portion('piece')} / whole * wide - 2)", rx=2, fill="&piece.Hex") + "))"))
    said = f'Text(Coalesce({scope}, 0), "#,##0")'
    add("StackedBars", "Composición de cada periodo por categorías, con su total. Toca una barra para ver su reparto.",
        card("Stacked", [
            title("Stacked", "Solicitudes por estado", f'=If(IsBlank(varSdPeriod), "Toda la semana", LookUp({periods}, Idx = varSdPeriod).Label)'),
            strip("StackedFigure", [figure("Stacked", said),
                                    text("StackedUnit", "solicitudes", after("Stacked", 2), 16, 110, 22, 14, MUTED)], 46),
            strip("StackedPlot", [picture("StackedArt", stacked, f'="Solicitudes por estado, total " & Sum({amounts}, Amount)'),
                                  *bands("Stacked", periods, "varSdPeriod", "=ThisItem.Label", 0)], 210),
            strip("StackedSplit", [picture("StackedSplitArt", split, "Reparto por estado")], 6),
            tiles("StackedLegend", parts, f'Text({portion("ThisItem")}, "#,##0")',
                  f'Text({portion("ThisItem")} / Max(1, {scope}) * 100, "0") & " %"')], 640),
        periods=periods, parts=parts, amounts=amounts)

    # Heatmap --------------------------------------------------------------------------------------------------------
    records = ("ForAll(Sequence(140), {Day: DateAdd(Today(), Value - 140, TimeUnit.Days), "
               "Amount: If(Mod(Value * 7, 5) < 2 && Value < 70, 0, Mod(Value * Value + 3 * Value, 11) > 6, 0, Mod(Value * 13, 9))})")
    green = '"#2F855A"'

    def monday(day):
        return f"DateAdd({day}, 1 - Weekday({day}, StartOfWeek.Monday), TimeUnit.Days)"
    last = f"Max({records}, Day)"
    all_weeks = f"RoundUp((DateDiff({monday(f'Min({records}, Day)')}, {last}, TimeUnit.Days) + 1) / 7, 0)"
    fit = f"Max(1, Min({all_weeks}, Int(conSdHeatPlot.Width / 19) - 1))"      # the weeks that fit beside the day names, the latest ones
    pitch = "recSdHeatWeek.Width"
    weeks = "recSdHeatWeeks.Width"
    week_day = f"DateAdd(final, (spot.Value - weeks) * 7, TimeUnit.Days)"
    # Studio moved a gallery placed at X 34, Y 20 to 0, 0 while it pasted. Nothing here has a position: the months are a row
    # of their own and the day names are the first column of the gallery.
    month_row = let(
        f"{SIZE}, weeks: {weeks}, pitch: {pitch}, final: {monday(last)}",
        svg(f"Concat(Sequence(weeks) As spot, If(Day({week_day}) <= 7, "
            + words(f'Text({week_day}, "mmm", "es-PE")', "=(spot.Value + 0.5) * pitch", 11, size=10) + ', ""))'))
    day_names = let(SIZE, svg(
        'Concat(Table({Row: 0, Name: "Lun"}, {Row: 2, Name: "Mié"}, {Row: 4, Name: "Vie"}, {Row: 6, Name: "Dom"}) As line, '
        + words("line.Name", 0, "=(line.Row + 0.5) * wide + 4", "start", 10) + ")"))

    def week_start(week):
        return f"DateAdd({monday(last)}, ({week} - {weeks}) * 7, TimeUnit.Days)"

    def week_sum(week):
        start = week_start(week)
        return f"Sum(Filter({records} As one, one.Day >= {start} && one.Day < DateAdd({start}, 7, TimeUnit.Days)), Amount)"
    press = edit(hit("HeatPick", '="Semana del " & Text(ThisItem.From, "d mmm", "es-PE") & ": " & ThisItem.Total',
                     toggle("varSdWeek", "ThisItem.Value"), 8), X="=2", Y="=2", Width=f"={pitch} - 4", Height="=galSdHeatHits.Height - 4",
                 FocusedBorderColor=f"=ColorValue({green})")     # same place and color as the frame of the chosen week
    spot = "(Weekday({}, StartOfWeek.Monday) - 0.5) * wide"
    # Each week draws its own days, so the button over it always matches them, whatever width Studio gives the row.
    column = let(
        f"{SIZE}, week: ThisItem.Value, most: ThisItem.Most, latest: ThisItem.Latest, from: ThisItem.From",
        svg(f"Concat(Filter({records} As one, one.Day >= from && one.Day < DateAdd(from, 7, TimeUnit.Days)) As one, "
            + tag("circle", cx="=wide / 2", cy="=" + spot.format("one.Day"), r="=wide * 0.34", fill=f'&If(one.Amount > 0, {green}, "#7F7F7F")',
                  fill_opacity='&If(one.Amount > 0, Text(RoundUp(one.Amount / most * 4, 0) * 0.25, "0.00", "en-US"), "0.13")') + ")",
            "Concat(Filter(Sequence(7) As step, DateAdd(from, step.Value - 1, TimeUnit.Days) > latest) As step, "
            + tag("circle", cx="=wide / 2", cy="=(step.Value - 0.5) * wide", r="=wide * 0.32", fill="none", stroke="#7F7F7F",
                  stroke_opacity="0.4", stroke_dasharray="2 2") + ")",
            'If(varSdWeek = week, ' + tag("rect", x="2.5", y="2.5", width="=wide - 5", height="=high - 5", rx="7.5", fill="none",
                                        stroke="&" + green, stroke_width=1) + ', "")'))
    art = p.image("imgSdHeatWeek", f"=If(ThisItem.Value = 0, {day_names}, {column})", 0, 0, pitch, "galSdHeatHits.Height", "", position="Fit")
    # What every week needs is worked out once here, not in each cell. Row 0 is the column of day names.
    items = let(
        f"log: {records}, weeks: {weeks}", "latest: Max(log, Day), most: Max(1, Max(log, Amount))", f"final: {monday('latest')}",
        "ForAll(Sequence(weeks + 1, 0) As spot, With({from: DateAdd(final, (spot.Value - weeks) * 7, TimeUnit.Days)}, "
        "{Value: spot.Value, From: from, Latest: latest, Most: most, "
        "Total: Sum(Filter(log As one, one.Day >= from && one.Day < DateAdd(from, 7, TimeUnit.Days)), Amount)}))")
    hits = b.gallery("HeatHits", items, pitch, f"({weeks} + 1) * {pitch}", f"7 * {pitch}",
                     [art, shown(press, "ThisItem.Value > 0")], "Semanas")
    hits["variant"] = "Horizontal"
    months_art = p.image("imgSdHeatArt", "=" + month_row, None, None, None, 20, f'="Actividad diaria, total " & Sum({records}, Amount)', position="Fit")
    plot = p.auto("conSdHeatPlot", [
        child(p.manual("conSdHeatRules", [
            shown(p.rect("recSdHeatWeeks", 0, 0, fit, 1, EDGE), "false"),
            shown(p.rect("recSdHeatWeek", 0, 2, f"Max(1, Min(26, RoundDown(conSdHeatPlot.Width / ({weeks} + 1), 0)))", 1, EDGE), "false")], h=4)),
        child(months_art), child(hits, "Start")], "V", 0,
        h="7 * recSdHeatWeek.Width + 24", w="If(conSdHeatBody.Width >= 560, conSdHeatBody.Width - 156, conSdHeatBody.Width)")
    streak = (f"DateDiff(Coalesce(Max(Filter({records}, Amount = 0), Day), DateAdd(Min({records}, Day), -1, TimeUnit.Days)), {last}, TimeUnit.Days)")
    by_day = f"ForAll(Sequence(7) As day, {{Idx: day.Value, Whole: Sum(Filter(log As one, Weekday(one.Day, StartOfWeek.Monday) = day.Value), Amount)}})"
    best = f"With({{log: {records}}}, Index([" + ", ".join(f'"{d}"' for d in days) + f'], First(SortByColumns({by_day}, "Whole", SortOrder.Descending)).Idx).Value)'

    wide_heat = "conSdHeatBody.Width >= 560"

    def stat(n, name, value, size=20):
        return p.manual(f"conSdHeatStat{n}", [text(f"HeatStatName{n}", name, 0, 0, "Parent.Width", 18, 12, MUTED),
                                              text(f"HeatStat{n}", "=" + value, 0, 18, "Parent.Width", 38, size, INK, clip=False)], w=f"If({wide_heat}, 128, (conSdHeatBody.Width - 28) / 3)", h=58)
    stats = p.auto("conSdHeatStats", [child(stat(1, "Racha actual", f'Coalesce({streak}, 0) & " días"', 24), "Start"),
                                      child(stat(2, '=If(IsBlank(varSdWeek), "Total", "Semana elegida")',
                                                 f'Text(Coalesce(If(IsBlank(varSdWeek), Sum({records}, Amount), {week_sum("varSdWeek")}), 0), "#,##0")'), "Start"),
                                      child(stat(3, "Día más activo", best), "Start")],
                   f"=If({wide_heat}, LayoutDirection.Vertical, LayoutDirection.Horizontal)", 14,
                   w=f"If({wide_heat}, 132, conSdHeatBody.Width)", h=f"If({wide_heat}, 200, 58)", align="Start")
    body_h = "If(conSdHeatBody.Width >= 560, 206, 7 * recSdHeatWeek.Width + 98)"
    body = p.auto("conSdHeatBody", [child(plot, "Start"), child(stats, "Start")],
                  "=If(Self.Width >= 560, LayoutDirection.Horizontal, LayoutDirection.Vertical)", 16, h=body_h, align="Start")
    scale = svg("Concat(Sequence(5) As one, " + tag("circle", cx="=one.Value * 16 - 8", cy=8, r=5, fill=f'&If(one.Value = 1, "#7F7F7F", {green})',
                fill_opacity='&If(one.Value = 1, "0.13", Text((one.Value - 1) * 0.25, "0.00", "en-US"))') + ")")
    add("ActivityHeatmap", "Actividad por día y semana, con racha, total y día más activo. Muestra las últimas semanas que caben.",
        card("Heat", [
            title("Heat", "Constancia de registros", f'={weeks} & If({weeks} = 1, " semana", " semanas") & " hasta hoy"'),
            (body, body_h),
            strip("HeatScale", [text("HeatLess", "Menos", 0, 0, 44, 20, 12, MUTED),
                                picture("HeatScaleArt", let(SIZE, scale), "Escala de menos a más", 46, 2, 80, 16),
                                text("HeatMore", "Más", 132, 0, 40, 20, 12, MUTED)], 20)], 720),
        records=records, accent=green)

    # Timeline bars --------------------------------------------------------------------------------------------------
    states = table("Idx Label Hex", *([str(i), f'"{name}"', hue] for i, (name, hue) in enumerate(
        zip(("En producción", "Preparación", "En espera", "Detenida"), ('"#6D28D9"', '"#A78BFA"', '"#C7D2FE"', '"#E8973B"')), 1)))
    spans_of = "Switch(true, Value <= 3, 4, Value <= 7, 3, Value <= 15, 1, Value <= 19, 3, Value <= 23, 2, Value <= 30, 1, Value <= 36, 3, " \
               "Value = 37, 4, Value <= 42, 3, Value <= 48, 2, Value <= 54, 3, Value <= 58, 1, Value <= 63, 3, Value <= 71, 2, Value <= 73, 4, Value <= 78, 3, 2)"
    ticks = 'Switch(Value, 1, "06:00", 21, "09:00", 41, "12:00", 61, "15:00", "")'
    bars = (f"ForAll(Sequence(84), With({{state: {spans_of}}}, {{Idx: Value, State: state, "
            f"Amount: Switch(state, 1, 92, 2, 66, 3, 42, 20) + Mod(Value * 7, 6), Label: {ticks}}}))")
    line = let(
        f"{SIZE}, most: Max(1, Max({bars}, Amount)), count: Max(1, CountRows({bars}))",
        "band: wide / count",
        svg(tag("line", x1=0, x2="=wide", y1="=high - 22", y2="=high - 22").replace("/>", f" {GRID}/>"),
            f"Concat({bars} As one, With({{size: Max(1, one.Amount / most * (high - 30))}}, "
            + tag("rect", x="=(one.Idx - 0.82) * band", width="=Min(24, band * 0.64)", y="=high - 26 - size", height="=size", rx="=Min(2, band * 0.32)",
                  fill=f"&LookUp({states} As kind, kind.Idx = one.State).Hex",
                  fill_opacity='&If(IsBlank(varSdState) || varSdState = one.State, "1", "0.18")')
            + ' & If(IsBlank(one.Label), "", '
            + words("one.Label", "=Max(0, (one.Idx - 0.82) * band)", "=high - 5", "start") + ")))"))

    def of_state(kind):
        return f"CountRows(Filter({bars} As one, one.State = {kind}.Idx))"

    def share(kind):
        return f'Text({of_state(kind)} / Max(1, CountRows({bars})) * 100, "0") & " %"'
    main_state = f"Coalesce(LookUp({states}, Idx = varSdState), First({states}))"
    main_share = share(main_state)
    add("TimelineBars", "Muchas mediciones seguidas en barras finas, con color por estado. Toca un estado para resaltarlo.",
        card("Line", [
            title("Line", "Uso de la línea 2", "Turno de hoy"),
            strip("LineFigure", [figure("Line", main_share),
                                 text("LineUnit", f"=Lower({main_state}.Label)", after("Line", 2), 16, 150, 22, 14, MUTED)], 46),
            strip("LinePlot", [picture("LineArt", line, f'="Estados de la línea en " & CountRows({bars}) & " mediciones"')], 180),
            tiles("LineLegend", states, of_state("ThisItem"), share("ThisItem"), "varSdState")], 640),
        bars=bars, states=states)

    # Donut ----------------------------------------------------------------------------------------------------------
    slices = table("Idx Label Amount Hex", ["1", '"Transferencia"', "486", hues[2]], ["2", '"Tarjeta"', "312", hues[1]],
                   ["3", '"Efectivo"', "174", hues[3]], ["4", '"Crédito"', "98", hues[0]])
    total = f"Sum({slices}, Amount)"
    donut = let(
        f"{SIZE}, whole: Max(1, {total})",
        svg(f"Concat({slices} As one, With({{from: Sum(Filter({slices} As prior, prior.Idx < one.Idx), Amount) / whole * 100, size: one.Amount / whole * 100}}, "
            + "If(size > 0, " + tag("circle", cx="=wide / 2", cy="=high / 2", r="=high / 2 - 14", fill="none", stroke="&one.Hex",
                  stroke_width="=If(varSdSlice = one.Idx, 24, 18)", pathLength=100,
                  stroke_opacity='&If(IsBlank(varSdSlice) || varSdSlice = one.Idx, "1", "0.3")',
                  stroke_dasharray=f'&{num("Max(0.4, size - If(size < 100, 0.9, 0))")} & " 100"', stroke_dashoffset="=0 - from",
                  transform=f'rotate(-90 " & {num("wide / 2")} & " " & {num("high / 2")} & ")') + ', "")))'))
    held = f"LookUp({slices}, Idx = varSdSlice)"
    ring_box = p.manual("conSdDonutRing", [
        picture("DonutArt", donut, f'="Pagos por medio, total " & {total}'),
        text("DonutValue", f'=Text(Coalesce(If(IsBlank(varSdSlice), {total}, {held}.Amount), 0), "#,##0")', 40, 63, 120, 43, 28, INK, align="Center", clip=False),
        text("DonutName", f'=If(IsBlank(varSdSlice), "pagos", {held}.Label)', 40, 106, 120, 20, 12, MUTED, align="Center")], w=200, h=200)
    side_by = "conSdDonutBody.Width >= 420"
    legend_h = f"CountRows({slices}) * 40"
    legend = b.gallery("DonutLegend", slices, 40, f"If({side_by}, conSdDonutBody.Width - 224, conSdDonutBody.Width)", legend_h, [
        dot("DonutDot", "ColorValue(ThisItem.Hex)", 8, 16, 8),
        text("DonutLabel", "=ThisItem.Label", 24, 9, "galSdDonutLegend.Width - 134", 22, 13, INK),
        text("DonutAmount", '=Text(ThisItem.Amount, "#,##0")', "galSdDonutLegend.Width - 108", 9, 54, 22, 13, INK, align="Right", clip=False),
        text("DonutShare", f'=Text(ThisItem.Amount / Max(1, {total}) * 100, "0") & " %"', "galSdDonutLegend.Width - 52", 9, 44, 22, 12, SUBTLE,
             align="Right", clip=False),
        inset(hit("DonutPick", "=ThisItem.Label", toggle("varSdSlice"), 8), "galSdDonutLegend.Width", 40)], "Medios de pago")
    body_h = f"If({side_by}, Max(200, {legend_h}), 216 + {legend_h})"
    body = p.auto("conSdDonutBody", [child(ring_box, "Center"), child(legend, "Center")],
                  "=If(Self.Width >= 420, LayoutDirection.Horizontal, LayoutDirection.Vertical)", 16, h=body_h, align="Center")
    add("DonutChart", "Partes de un total con la cifra al centro. Toca una categoría para resaltarla.",
        card("Donut", [title("Donut", "Pagos por medio", "Este mes"), (body, body_h)], 520), slices=slices)

    # Ranked bars ----------------------------------------------------------------------------------------------------
    rows = table("Idx Label Amount", ["1", '"Equipos de cómputo"', "48200"], ["2", '"Mantenimiento de local"', "36900"],
                 ["3", '"Servicios de limpieza"', "27400"], ["4", '"Útiles de oficina"', "15800"], ["5", '"Capacitación"', "9600"])
    most = f"Max(1, Max({rows}, Amount))"
    bar = p.manual("conSdRankTrack", [
        p.manual("conSdRankBar", [], 0, 0, f"Max(4, Parent.Width * ThisItem.Amount / {most})", 8,
                 fill=f"=If(IsBlank(varSdRank) || varSdRank = ThisItem.Idx, ColorValue({accent}), ColorFade(ColorValue({accent}), 0.6))", r=4)],
        12, 30, "galSdRank.Width - 24", 8, fill=SOFT, r=4)
    ranking = b.gallery("Rank", f'SortByColumns({rows}, "Amount", SortOrder.Descending)', 48, 320, f"CountRows({rows}) * 48", [
        text("RankLabel", "=ThisItem.Label", 12, 6, "galSdRank.Width - 138", 22, 13, INK),
        text("RankAmount", "=" + money("ThisItem.Amount"), "galSdRank.Width - 122", 6, 110, 22, 13, INK, align="Right", clip=False),
        bar, inset(hit("RankPick", '=ThisItem.Label & ": " & ' + money("ThisItem.Amount"), toggle("varSdRank"), 8), "galSdRank.Width", 48)], "Ranking")
    add("RankedBars", "Ranking de mayor a menor en barras horizontales. Admite nombres largos.",
        card("Ranked", [title("Ranked", "Gasto por categoría", "De mayor a menor"), (ranking, f"CountRows({rows}) * 48")], 520),
        rows=rows, accent=accent, unit=unit)

    # Sparkline ------------------------------------------------------------------------------------------------------
    trail = table("Idx Amount", *([str(i), str(v)] for i, v in enumerate((32, 38, 35, 44, 41, 52, 49, 58, 55, 67), 1)))
    spark = let(
        f"{SIZE}, start: Min({trail}, Idx), count: CountRows({trail}), most: Max({trail}, Amount), least: Min({trail}, Amount)",
        "ceiling: 5, ground: high - 3, origin: 4, plot: wide - 10",
        "gap: plot / Max(1, count - 1)",
        f"dots: ForAll({trail} As one, {{Idx: one.Idx, X: origin + (one.Idx - start) * gap, "
        "Y: ground - 4 - (one.Amount - least) / Max(1, most - least) * (ground - ceiling - 4)})",
        linked("Idx X Y"),
        f"now: {curve('Y')}",
        svg(fade, area("now", "Last(dots).X"), stroke("now", "&" + accent), ring("=Last(dots).X", "=Last(dots).Y").replace("r='5'", "r='4'")))
    said = f'Text(Coalesce(Last({trail}).Amount, 0), "#,##0")'
    add("Sparkline", "Cifra con su cambio y una línea pequeña de tendencia, para indicadores.",
        card("Spark", [
            strip("SparkFigure", [
                text("SparkName", "Clientes nuevos", 0, 0, "Parent.Width", 20, 13, MUTED),
                figure("Spark", said, 22, 28),
                change("Spark", f"Last({trail}).Amount", f"First({trail}).Amount", 33)], 66),
            strip("SparkPlot", [picture("SparkArt", spark, f'="Tendencia, de " & First({trail}).Amount & " a " & Last({trail}).Amount')], 48)], 300),
        trail=trail, accent=accent, better=better)

    # Gauge ----------------------------------------------------------------------------------------------------------
    goal = "Table({Label: \"Meta mensual\", Amount: 742, Target: 1000})"
    done, target = f"Coalesce(First({goal}).Amount, 0)", f"Coalesce(First({goal}).Target, 0)"
    part = f"{done} / Max(1, {target})"
    gauge = let(
        f"{SIZE}, part: {part}",
        "far: Min(wide / 2 - 4, high - 12)",
        svg("Concat(Sequence(41) As one, " + tag(
            "line", x1="=wide / 2 - far", x2="=wide / 2 - far * 0.8", y1="=high - 8", y2="=high - 8", stroke_width="=Max(2, far * 0.034)", stroke_linecap="round",
            stroke=f'&If(part > 0 && (one.Value - 1) / 40 <= part, {accent}, "#7F7F7F")',
            stroke_opacity='&If(part > 0 && (one.Value - 1) / 40 <= part, "1", "0.22")',
            transform=f'rotate(" & {num("(one.Value - 1) * 4.5")} & " " & {num("wide / 2")} & " " & {num("high - 8")} & ")') + ")"))
    add("GaugeChart", "Avance de una cifra contra su meta, en un medio círculo de marcas.",
        card("Gauge", [
            title("Gauge", f"=First({goal}).Label", f'="Meta: " & Text({target}, "#,##0")'),
            strip("GaugePlot", [picture("GaugeArt", gauge, f'="Avance " & Text({part} * 100, "0") & " %"'),
                                text("GaugeValue", f'=Text({part} * 100, "0") & " %"', "(Parent.Width - Self.Width) / 2", 82, 140, 52, 34, INK, align="Center", clip=False),
                                text("GaugeSoFar", f'=Text({done}, "#,##0") & " de " & Text({target}, "#,##0")', "(Parent.Width - Self.Width) / 2", 134, 150, 20, 12,
                                     MUTED, align="Center", clip=False)], 164),
            strip("GaugeLeft", [text("GaugeLeft", f'=If({target} = 0, "Sin meta", {done} >= {target}, "Meta cumplida", "Faltan " & Text({target} - {done}, "#,##0"))', 0, 0,
                                     "Parent.Width", 20, 13, MUTED, align="Center", clip=False)], 20)], 340),
        goal=goal, accent=accent)
