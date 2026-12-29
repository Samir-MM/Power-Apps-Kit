"""Home template: what the day asks for, before any list. Only an app with several lists needs it.

From top to bottom: a few figures, the records that wait for somebody, and the charts that explain them. Each piece reads one
entity and shows only to who may open its list. The kind of chart comes from the field, not from taste (chart_for):

    a date                     TrendChart, by month, against the year before (ColumnChartSingle with as="columns")
    a choice of 2 to 5         DonutChart: the parts of a total
    a longer choice, a record  RankedBars: who is first, with room for long names
    or a person

The tables that feed them are named formulas (homeFigures, homeChart1...), so the app works each one out once.
"""
import re

import app_kit as kit
import pa_build as pb
import tpl_base as base
import tpl_money
from app_kit import H, P, T, V, card_props, child, fit, height_of, overlay, rule
from shadcn_boards import NEUTRAL, TONES
from tpl_base import q, set_props, stretch
from tpl_entity import Entity, check_condition

ICONS = {}
TEXTS = {
    **base.TEXTS,
    "versus": "mismos días de {month}",
    "month_language": "es-ES",                      # of the names of the months
    "see_all": "Ver todos",
    "none": "Nada pendiente por ahora.",
    "open_tip": "Abrir {name}",
    "closed": ("Todavía no hay nada para ti aquí", "Tu rol no abre ninguna de las secciones que alimentan este inicio."),
    "total": "Total",
    "last_months": "Últimos meses",
    "by_size": "De mayor a menor",
    "now": "Este año",
    "before": "Año anterior",
    "loading": "Cargando datos…",
}

WIDE = "App.Width >= 1000"
ROWS = 5                # of a list; the rest is one tap away
TOP = 6                 # bars of a ranking
FIGURES = "homeFigures"
TALL, QUIET = 156, 118       # height of a figure with and without its comparison
MONTH = "Date(Year(Today()), Month(Today()), 1)"
TONE_HEX = {"success": "#16A34A", "warning": "#D97706", "danger": "#DC2626", "info": "#2563EB", "neutral": "#94A3B8"}
HUES = ("#2563EB", "#8B5CF6", "#0D9488", "#D97706", "#64748B")
WHEN = {"overdue": "{0} < Today()", "today": "{0} = Today()", "week": "{0} >= Today() && {0} < DateAdd(Today(), 7, TimeUnit.Days)",
        "month": "{0} >= " + MONTH + " && {0} < DateAdd(" + MONTH + ", 1, TimeUnit.Months)", "empty": "IsBlank({0})"}


# ---------------------------------------------------------------- rows and amounts

def condition(entity, where):
    """The rule of a Filter for where: {field: value}. A choice takes one or several options; a person, "me" or "empty"; a bool, True or
    False; a date, a key of WHEN."""
    rules = []
    for name, value in (where or {}).items():
        item = entity.field(name)
        if item.kind == "choice":
            values = list(value) if isinstance(value, (list, tuple)) else [value]
            unknown = [v for v in values if v not in item.options]
            if unknown or not values:
                raise ValueError(f"where: {name} has no option {unknown[0]!r}; use {', '.join(item.options)}" if unknown else f"where: {name} is empty")
            rules.append(f"{name} = {q(values[0])}" if len(values) == 1 else f"{name} in [{', '.join(map(q, values))}]")
        elif item.kind == "bool" and isinstance(value, bool):
            rules.append(f"Coalesce({name}, false) = {'true' if value else 'false'}")
        elif item.kind == "person" and value in ("me", "empty"):
            rules.append(f"Lower(Trim({name})) = myEmail" if value == "me" else f"IsBlank({name})")
        elif item.kind == "date" and value in WHEN:
            rules.append(WHEN[value].format(name) if value == "empty" else f"!IsBlank({name}) && {WHEN[value].format(name)}")
        else:
            raise ValueError(f"where: {name} is a {item.kind} and does not take {value!r}; a choice takes its options, a person me or "
                             f"empty, a bool yes or no, a date {', '.join(WHEN)}")
    return " && ".join(f"({r})" if "||" in r else r for r in rules)


def rows_of(entity, *rules):
    rules = [r for r in rules if r]
    return f"Filter({entity.collection}, {' && '.join(rules)})" if rules else entity.collection


def amount(entity, total, *rules):
    """How many rows, or the sum of a number field, as a number."""
    rows = rows_of(entity, *rules)
    return f"Coalesce(Sum({rows}, {total.name}), 0)" if total else base.total(rows)


def _total(entity, name):
    item = entity.field(name) if name else None
    if item and item.kind != "number":
        raise ValueError(f"sum: {name} is not a number field")
    return item


def shown(total, value):
    """An amount as people read it in a big figure: whole numbers."""
    return total.style.text(value, 0 if total.style.digits is not None else None) if total and total.style else f'Text({value}, "[$-en-US]#,##0", "en-US")'


def themed(node):
    """The tones of a library component (up, down, neutral) in the colors of the app, so they also change in dark mode."""
    tokens = {**{pb.rgba(TONES[kind][part])[1:]: f"varTheme.Color.{token}" for kind, part, token in (
        ("success", 0, "Success.Fill"), ("success", 1, "Success.Text"), ("danger", 0, "Danger.Soft"), ("danger", 1, "Danger.Base"),
        ("warning", 0, "Warning.Fill"), ("warning", 1, "Warning.Text"), ("info", 0, "Info.Fill"), ("info", 1, "Info.Text"))},
        pb.rgba(NEUTRAL[0])[1:]: "varTheme.Color.Soft", pb.rgba(NEUTRAL[1])[1:]: "varTheme.Color.Text2",
        "RGBA(127, 127, 127, 0.55)": "varTheme.Color.BorderStrong"}
    for one in base.walk(node):
        for prop in ("Fill", "Color"):
            for literal, token in tokens.items():
                if literal in str(one["props"].get(prop, "")):
                    one["props"][prop] = one["props"][prop].replace(literal, token)
    return node


# ---------------------------------------------------------------- figures

class Figure:
    """title, entity, icon (Lucide), where, sum (a number field; the rows are counted without it), month (a date field: this month until
    today, against the same days of the one before), better ("up" or "down", which change is good news), allowed (who sees it)."""

    def __init__(self, *, title, entity, icon, where=None, sum=None, month=None, better="up", allowed="hasAccess"):
        self.title, self.entity, self.icon, self.allowed, self.better = title, entity, icon, allowed, better
        self.total, self.rule = _total(entity, sum), condition(entity, where)
        self.month = entity.field(month) if month else None
        if self.month and self.month.kind != "date":
            raise ValueError(f"month: {month} is not a date field")
        if better not in ("up", "down"):
            raise ValueError('better must be "up" or "down"')

    def row(self, glyph, texts):
        def so_far(start, end):
            return f"{self.month.name} >= {start} && {self.month.name} <= {end}"
        if not self.month:
            now, trend, way, tone, period = amount(self.entity, self.total, self.rule), '""', '"up"', '""', '""'
            body = lambda record: record
        else:
            current, before = (amount(self.entity, self.total, self.rule, so_far(*days)) for days in (
                ("thisMonth", "Today()"), ("lastMonth", "DateAdd(Today(), -1, TimeUnit.Months)")))
            body = lambda record: (f"With({{thisMonth: {MONTH}, lastMonth: DateAdd({MONTH}, -1, TimeUnit.Months)}}, "
                                   f"With({{now: {current}, before: {before}}}, {record}))")
            now = "now"
            trend = 'If(before = 0 || now = before || now > before * 10, "", Text(Abs(now - before) / before * 100, "[$-en-US]#,##0", "en-US") & " %")'
            way = 'If(now < before, "down", "up")'
            tone = f'If((now < before) = {"true" if self.better == "down" else "false"}, "success", "danger")'
            period = 'If(before = 0 || now = before || now > before * 10, "", ' + base.fx_text(texts["versus"], month=f'Lower(Text(lastMonth, "mmmm", {q(texts["month_language"])}))') + ")"
        value = shown(self.total, now)
        if self.entity.source.later:
            value = f'If({self.entity.table.unread}, "–", {value})'
        return body(f"{{Glyph: varIcons.{glyph}, Label: {q(self.title)}, Value: {value}, Trend: {trend}, Direction: {way}, "
                    f"Tone: {tone}, Period: {period}, Show: {self.allowed}}}")


# ---------------------------------------------------------------- charts

CHARTS = {"trend": "TrendChart", "columns": "ColumnChartSingle", "parts": "DonutChart", "ranking": "RankedBars"}


def chart_for(item):
    """The chart that answers what a field asks."""
    if item.kind == "date":
        return "trend"
    if item.kind == "choice" and len(item.options) <= 5:
        return "parts"
    if item.kind in ("choice", "record", "person"):
        return "ranking"
    raise ValueError(f"by: a chart groups by a date, a choice, a record or a person, not by {item.name}, a {item.kind}")


class Chart:
    """title, entity, by (the field that groups), where, sum and better (as in Figure), kind (None: chart_for), allowed."""

    def __init__(self, *, title, entity, by, where=None, sum=None, kind=None, better="up", allowed="hasAccess"):
        if better not in ("up", "down"):
            raise ValueError('better must be "up" or "down"')
        self.better = better
        self.title, self.entity, self.by, self.allowed = title, entity, entity.field(by), allowed
        self.total, self.rule = _total(entity, sum), condition(entity, where)
        usual = chart_for(self.by)
        fits = {"trend": ("trend", "columns"), "parts": ("parts", "ranking"), "ranking": ("ranking",)}[usual]
        self.kind = kind or usual
        if self.kind not in fits:
            raise ValueError(f"{self.by.name} is drawn as {' or '.join(fits)}, not as {kind!r}")

    def formula(self, texts):
        """The table that the chart reads."""
        name = self.by.name
        if self.kind in ("trend", "columns"):
            start = f"DateAdd({MONTH}, spot.Value - 12, TimeUnit.Months)"
            def month(first):
                return amount(self.entity, self.total, self.rule, f"{name} >= {first} && {name} < DateAdd({first}, 1, TimeUnit.Months)")
            before = f", Previous: {month('DateAdd(first, -12, TimeUnit.Months)')}" if self.kind == "trend" else ""
            return (f"ForAll(Sequence(12) As spot, With({{first: {start}}}, {{Idx: spot.Value, "
                    f"Label: Proper(Substitute(Text(first, \"mmm\", {q(texts['month_language'])}), \".\", \"\")), Amount: {month('first')}{before}}}))")
        if self.by.kind == "choice":
            tones = set(self.by.options.values())
            rows = []
            for i, (option, tone) in enumerate(self.by.options.items(), 1):
                hue = TONE_HEX.get(tone, HUES[0]) if len(tones) > 1 else HUES[(i - 1) % len(HUES)]
                hex_ = f', Hex: "{hue}"' if self.kind == "parts" else ""
                rows.append(f"{{Idx: {i}, Label: {q(option)}, Amount: {amount(self.entity, self.total, self.rule, f'{name} = {q(option)}')}{hex_}}}")
            table = f"Table({', '.join(rows)})"
            if self.kind == "parts":        # the share of each part comes worked out: a gallery would add them all up in every row
                return (f"With({{parts: Filter({table}, Amount > 0)}}, With({{whole: Max(1, Sum(parts, Amount))}}, AddColumns(parts, Share, "
                        f"Text(Amount / whole * 100, \"0\") & \" %\")))")
            return self._first(table)
        if self.by.kind == "record":
            parent = self.by.parent
            label, source, link = parent.title._shown("one." + parent.title.name), parent.collection, f"{name} = one.ID"
        else:
            label, source, link = "one.Nombre", "colUsuarios", f"Lower(Trim({name})) = Lower(Trim(one.Correo))"
        table = f"ForAll({source} As one, {{Idx: one.ID, Label: {label}, Amount: {amount(self.entity, self.total, self.rule, link)}}})"
        return self._first(table)

    @staticmethod
    def _first(table):
        return f"FirstN(Sort(Filter({table}, Amount > 0), Amount, SortOrder.Descending), {TOP})"

    def node(self, i, texts):
        name, source = CHARTS[self.kind], f"homeChart{i}"
        key = {"trend": "Trend", "columns": "Bars", "parts": "Donut", "ranking": "Ranked"}[self.kind]
        unit = q(self.total.style.before) if self.total and self.total.style else '""'
        accent, motion = "varTheme.Hex.PrimaryText", base._registered["motion"] or "false"
        edits = {f"lblSd{key}Title": {"Text": "=" + q(self.title)}}
        data = {"trend": dict(points=source, accent=accent, motion=motion, unit=unit, better='"subir"' if self.better == "up" else '"bajar"'), "columns": dict(columns=source, accent=accent, motion=motion),
                "parts": dict(slices=source), "ranking": dict(rows=source, accent=accent, unit=unit)}[self.kind]
        if self.kind == "trend":
            edits.update(lblSdTrendNow={"Text": "=" + q(texts["now"])}, lblSdTrendBefore={"Text": "=" + q(texts["before"])})
        elif self.kind == "parts":
            edits.update(lblSdDonutShare={"Text": "=ThisItem.Share"}, lblSdDonutNote={"Text": "=" + q(self.by.label)}, lblSdDonutName={
                "Text": f"=If(IsBlank(varChart{i}Slice), {q(texts['total'])}, LookUp({source}, Idx = varChart{i}Slice).Label)"})
        elif self.kind == "ranking":
            edits["lblSdRankedNote"] = {"Text": "=" + q(texts["by_size"])}
        elif self.kind == "columns":
            edits["lblSdBarsNote"] = {"Text": f"=If(IsBlank(varChart{i}Column), {q(texts['last_months'])}, LookUp({source}, Idx = varChart{i}Column).Label)"}
        node = themed(kit.UI(name, f"Chart{i}", layout=True, data=data, overrides=edits)[0])
        node["name"], old = f"conChart{i}", node["name"]
        kit._rename([node], {old: f"conChart{i}"})
        art = next((n for n in base.walk(node) if n["control"].startswith("Image") and "Art" in n["name"]), None)
        if art:         # the drawing says what it is to who does not see it
            art["props"]["AccessibleLabel"] = f"={q(self.title + ': ')} & Concat({source}, Label & \" \" & Text(Amount, \"[$-en-US]#,##0\"), \", \")"
        empty = f"CountIf({source}, Amount > 0) = 0"
        return set_props(node, Visible=base.both(self.allowed, f"!({empty})"))


# ---------------------------------------------------------------- lists

class Waiting:
    """The records that wait for somebody: title, entity, where, sort (a field, or (field, "desc")), open and all (formulas: open the row,
    with ThisItem, and open the whole list), allowed."""

    def __init__(self, *, title, entity, open, all, where=None, sort=None, allowed="hasAccess"):
        self.title, self.entity, self.allowed, self.open, self.all = title, entity, allowed, open, all
        self.rule = condition(entity, where)
        name, way = (sort, "asc") if isinstance(sort, str) else sort or ("ID", "desc")
        value = "ID" if name == "ID" else entity.field(name).sort_value()
        self.order = f"{value}, SortOrder.{'Descending' if way == 'desc' else 'Ascending'}"
        fixed = [f for f in (entity.title, entity.subtitle) if f]
        chosen = {name for name in (where or {}) if not isinstance(where[name], (list, tuple))}
        first = [f for f in entity.fields if f.name == name]
        rest = [f for f in entity.fields if f not in (*fixed, entity.status, *first) and f.kind != "long" and f.name not in chosen]
        # The rows have no header: a second date would not say which one it is, and the amount decides what goes first.
        if first and first[0].kind == "date":
            rest = [f for f in rest if f.kind != "date"]
        rest.sort(key=lambda f: not f.style or f.style == tpl_money.PERCENT)
        many = isinstance((where or {}).get(entity.status.name if entity.status else ""), (list, tuple)) or entity.status and entity.status.name not in chosen
        status = [entity.status] if entity.status and many and entity.status not in fixed else []
        named = {f.name: f for f in (*fixed, *first, *rest)}
        self.columns = [*list(named.values())[:4 - len(status)], *status]

    def node(self, i, texts):
        e, tag, items = self.entity, f"Wait{i}", rows_of(self.entity, self.rule)
        count, gallery = base.total(items), f"galWait{i}"
        status = e.status if e.status in self.columns and e.status is not e.title else None
        row, cells, _ = base.table_row(self.columns, e.title, status, gallery + ".Width", 44)
        go = pb.image("imgGo", "=varIcons.Chevron", f"{gallery}.Width - 32", f"({row} - 16) / 2", 16, 16, "")
        line = set_props(pb.rect("rctLine", 0, f"{row} - 1", gallery + ".Width", 1, "#E5E5E5"), Fill="varTheme.Color.Border")
        press = overlay("btnGo", self.open, w=f"{gallery}.Width - 4", h=f"{row} - 4", x=2, y=2, r="varTheme.Radius.M")
        set_props(press, Tooltip=base.fx_text(texts["open_tip"], name=e.title.display("ThisItem")))
        cells = [*cells, go, line, press]
        kit._rename(cells, {n["name"]: n["name"] + tag for c in cells for n in base.walk(c)})
        gal = pb.gallery(gallery, f"=FirstN(Sort({items}, {self.order}), {ROWS})", row, None, None, None, f"Min({count}, {ROWS}) * ({row})", cells,
                         label=self.title)
        kit.expanded_gallery(stretch(gal), child_actions=True)
        name = child(T(f"lbl{tag}", "=" + q(self.title) + f' & If({count} > 0, " · " & {count}, "")', "Subheading"), 1, "Center")
        more = kit.button(f"btn{tag}All", texts["see_all"], self.all, "ghost", base.button_width(texts["see_all"], 88, False), 32, 13)
        head = stretch(H(f"con{tag}Head", [name, child(more, 0, "Center")], 8, h=52, pad=(8, 10, 8, 16)))
        none = P(f"lbl{tag}None", "=" + base.waiting_text(e, texts, q(texts["none"])), "Muted")
        none = set_props(stretch(fit(V(f"con{tag}None", [stretch(none)], pad=(16, 16, 20, 16)))), Visible=f"{count} = 0")
        card = stretch(fit(card_props(V(f"con{tag}", [head, rule(f"rct{tag}"), gal, none], 0, pad=(2, 2, 2, 2)))))
        return set_props(card, Visible=self.allowed)


# ---------------------------------------------------------------- the screen

def home_data(figures, charts, texts=None):
    """(formulas, icons) for app_state: the tables of the figures and the charts, and the icons of the figures."""
    texts = base.merge_texts(TEXTS, texts)
    icons = {f"HomeFigure{i}": (kit.lucide_icon(f.icon), "PrimaryText") for i, f in enumerate(figures, 1)}
    formulas = {f"homeChart{i}": chart.formula(texts) for i, chart in enumerate(charts, 1)}
    if figures:
        rows = ", ".join(f.row(f"HomeFigure{i}", texts) for i, f in enumerate(figures, 1))
        formulas[FIGURES] = f"Filter(Table({rows}), Show)"
    return formulas, icons


def _pairs(nodes):
    """Two charts per row on a wide page, one under the other on a narrow one. A chart without data leaves its place to the other."""
    out = []
    for i in range(0, len(nodes), 2):
        pair = nodes[i:i + 2]
        heights, seen = [height_of(n) for n in pair], [n["props"]["Visible"][1:] for n in pair]
        shown_h = [f"If({s}, {h}, 0)" for s, h in zip(seen, heights)]
        for n in pair:
            n["props"].pop("Width", None)
            set_props(child(n, f"If({WIDE}, 1, 0)"), AlignInContainer=f"If({WIDE}, AlignInContainer.Start, AlignInContainer.Stretch)")
        high = f"If({WIDE}, Max({', '.join(shown_h)}), {' + '.join(shown_h)} + {16 * (len(pair) - 1)}) + 4" if len(pair) > 1 else shown_h[0] + " + 4"
        row = pb.auto(f"conCharts{i // 2 + 1}", pair, f"=If({WIDE}, LayoutDirection.Horizontal, LayoutDirection.Vertical)", 16, h=high, align="Start", pad=(2, 2, 2, 2))
        out.append(set_props(stretch(row), Visible=" || ".join(f"({s})" for s in seen)))
    return out


ABOUT = dict(
    purpose="the first screen of an app with several lists: figures, what waits for somebody and charts",
    layouts=("home",),
    example="""
        figures = [Figure(title="Por aprobar", entity=orders, icon="clock", where={"Estado": "En aprobación"})]
        charts = [Chart(title="Compras por mes", entity=orders, by="Fecha", sum="Total")]
        formulas, icons = home_data(figures, charts)       # both go into app_state, before the screens
        home_screen(figures=figures, charts=charts, waiting=[], nav=nav, roles=roles)
    """)


def home_screen(*, title="Inicio", subtitle="", figures=(), charts=(), waiting=(), allowed="hasAccess", exit="Navigate(scrWelcome)", nav=None,
                roles, texts=None):
    """The home of the app (scrHome).

    title, subtitle  the heading; subtitle may be a formula that starts with '='
    figures          up to 4 Figure, the same ones given to home_data
    waiting          up to 3 Waiting: what somebody has to do comes before what explains it
    charts           up to 4 Chart, the same ones given to home_data
    allowed          who opens the screen; every piece also has its own condition
    nav              the menu of the app, with an item whose key is "Home"
    """
    for name, given, kind, most in (("figures", figures, Figure, 4), ("charts", charts, Chart, 4), ("waiting", waiting, Waiting, 3)):
        if len(given) > most or not all(isinstance(one, kind) for one in given):
            raise ValueError(f"{name} takes up to {most} {kind.__name__}: a home that shows everything says nothing")
    if not (figures or charts or waiting):
        raise ValueError("a home needs figures, waiting or charts")
    check_condition("allowed", allowed)
    base.check_roles(roles)
    texts = base.merge_texts(TEXTS, texts)
    pieces = [*figures, *waiting, *charts]
    entities = list({p.entity.key: p.entity for p in pieces}.values())
    if not all(isinstance(e, Entity) for e in entities):
        raise ValueError("every piece of a home needs the entity() it reads")
    reads = base.entry_reads(None, texts, allowed, entities, notice=False)
    words = subtitle[1:] if subtitle.startswith("=") else q(subtitle)
    if reads:
        words = f"If({base.READING}, {q(texts['loading'])}, {words})"
    sections = [base.title_row(title, "=" + words if subtitle or reads else "")]
    if figures:
        grid = themed(kit.UI("KpiGrid", "Figures", layout=True, data={"kpis": FIGURES})[0])
        grid["props"].pop("Width", None)
        if not any(f.month for f in figures):       # no comparison, no empty line for it
            for one in base.walk(grid):
                for prop, value in one["props"].items():
                    if prop in ("TemplateSize", "Height"):
                        one["props"][prop] = re.sub(rf"\b{TALL}\b", str(QUIET), value).replace(f"={TALL - 4}", f"={QUIET - 4}")
        kit._rename([grid], {grid["name"]: "conFigures"})
        sections.append(set_props(stretch(grid), Visible=f"!IsEmpty({FIGURES})"))
    sections += [w.node(i, texts) for i, w in enumerate(waiting, 1)]
    sections += _pairs([c.node(i, texts) for i, c in enumerate(charts, 1)])
    seen = list(dict.fromkeys(p.allowed for p in pieces))
    if "hasAccess" not in seen:
        head, info = texts["closed"]
        sections.append(card_props(base.empty_state(base.negate(" || ".join(f"({c})" if "||" in c else c for c in seen)), q(head), q(info), art="locked")))
    return base.shell("scrHome", "Home", template="home", back=exit, roles=roles, texts=texts, sections=sections, allowed=allowed, exit=exit,
                      on_visible=reads, nav=nav, active="Home", current=True)
