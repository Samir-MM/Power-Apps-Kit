"""List template: the records of an entity, in three layouts.

    table    one panel with a header row that sorts; a row folds to two lines on a phone
    cards    one to three columns; each card leads with the title and the status, then up to four facts
    compact  one short line per record, for long lists that are scanned

The three share the search, the filters, the count, the sort and the states without rows. A row opens the detail, or
the form when the app has no detail.

State, besides the entity's own: var<Key>Filter (applied filters), var<Key>Panel (filter panel open), var<Key>Sort
(label of the chosen order). They stay while the app is open, so coming back from a record keeps the list as it was.
"""
import importlib
import math

import app_kit as kit
import pa_build as pb
import tpl_base as base
import tpl_entity
from app_kit import (H, TX, V, avatar, card_props, child, dropdown, field, fit, icon_button, lucide_icon, modal_mode,
                     overlay, rule)
from tpl_base import below, both, fx_text, q, set_props, stretch, total
from tpl_entity import TONES, Entity, check_condition, record_list

ICONS = {
    "ListFilter": (lucide_icon("list-filter"), "Ink"),
    "SortUp": (lucide_icon("arrow-up"), "Ink"),
    "SortDown": (lucide_icon("arrow-down"), "Ink"),
}

# {holes} are filled by the template. The words about the record itself ("Nuevo pedido") are texts of the entity.
# A sort pair is (ascending, descending).
TEXTS = {
    **base.TEXTS,
    "count": ("{count} {one}", "{count} {many}"),
    "open_tip": "Abrir {name}",
    "edit_tip": "Editar {name}",
    "empty_hint": ("Cuando se registre información aparecerá aquí.", "Usa el botón {new} para agregar el primer registro."),
    "no_match": ("{none} para “{query}”", "Revisa la búsqueda o quita los filtros."),
    "clear": "Quitar búsqueda y filtros",
    "filters": "Filtros",
    "filters_on": "Filtros ({count})",
    "filters_clear": "Limpiar",
    "filters_apply": "Aplicar",
    "all": "Todos",
    "year": "{field}: año",
    "month": "{field}: mes",
    "months": kit.MONTHS,
    "sort": "Ordenar por",
    "sort_tip": "Ordenar por {field}",
    "sort_now": "Orden actual: {order}",
    "sort_recent": "Más recientes",
    "sort_text": ("{field}: A a Z", "{field}: Z a A"),
    "sort_number": ("{field}: menor a mayor", "{field}: mayor a menor"),
    "sort_date": ("{field}: más antigua primero", "{field}: más reciente primero"),
    "sort_choice": ("{field}: del primero al último", "{field}: del último al primero"),
    "sort_bool": ("{field}: No primero", "{field}: Sí primero"),
}

PHONE = base.FOLD                         # the toolbar stacks and the rows fold
EDGE = 8                                  # half of the space between two cards
AROUND = 61 + 24 + 16 + 16 + 24 + 8       # px of a page of two blocks: bar, margins, gaps, scroll end and some slack
QUERY = base.query()
FILTERABLE = ("choice", "bool", "person", "record", "date")
MENU = 232                                # least width of the sort menu
ARROW = 44                                # px of the sort menu that hold no text: side paddings and arrow
PHONE_MENU = 292                          # px the sort menu gets alone in its row at 360 px
NARROWEST = 360                           # px of the smallest phone the toolbar is measured for
LIMITS = {"table": 6, "cards": 4, "compact": 2}
_PERSON = 'Nombre & " (" & Correo & ")"'  # the mail tells two people with one name apart


def _at(phone, wide, stacked=PHONE):
    return f"If({stacked}, {phone}, {wide})"


def _raw(text):
    """A text for the app_kit parameters that write the quotes themselves."""
    return text.replace('"', '""')


def _capital(text):
    return text[:1].upper() + text[1:]


def _var(record, suffix):
    return f"var{record.key}{suffix}"


# ---------------------------------------------------------------- which fields

def _pick(record, names, option, limit=None):
    """The fields named by a parameter, checked."""
    if isinstance(names, str):
        raise ValueError(f"{option} must be a list of field names")
    names = list(names)
    if len(set(names)) != len(names):
        raise ValueError(f"{option} repeats a field")
    if limit and len(names) > limit:
        raise ValueError(f"{option} takes up to {limit} fields in this layout")
    return [record.field(name) for name in names]


def _fixed(record):
    """Title, subtitle and status: one field may play two of these roles."""
    return list({f.name: f for f in (record.title, record.subtitle, record.status) if f}.values())


def _columns(record, layout, names):
    """The fields the layout shows besides the ones it always shows."""
    fixed = _fixed(record)
    limit = LIMITS[layout]
    if layout == "table":
        if names is None:
            rest = [f for f in record.fields if f not in fixed and f.kind != "long"]
            return [*fixed, *rest][:5]
        lead = [] if record.title.name in names else [record.title]
        return lead + _pick(record, names, "columns", limit - len(lead))
    if names is not None:
        chosen = _pick(record, names, "columns", limit)
        if any(f in fixed for f in chosen):
            raise ValueError(f"columns: the {layout} layout already shows the title, the subtitle and the status")
        return chosen
    rest = [f for f in record.fields if f not in fixed and f.kind != "long"]
    return [f for f in rest if f.kind == "date"][:1] if layout == "compact" else rest[:limit]


# ---------------------------------------------------------------- sort

def _sort_options(record, shown, sort, texts):
    """[(field, ascending label, descending label)] and the label of the order the list starts with."""
    options = []
    for item in shown:
        if item.kind != "long":
            up, down = texts.get("sort_" + item.sort_kind, texts["sort_text"])
            options.append((item, up.replace("{field}", item.label), down.replace("{field}", item.label)))
    labels = [texts["sort_recent"], *(label for _, *pair in options for label in pair)]
    if len(set(labels)) != len(labels):
        raise ValueError("two sort options read the same; give the fields different labels or change the sort texts")
    if sort is None:
        return options, texts["sort_recent"]
    name, way = (sort, "asc") if isinstance(sort, str) else sort
    return options, next(pair[way == "desc"] for item, *pair in options if item.name == name)


def _check_sort(record, sort):
    """The field of sort, or None."""
    if sort is None:
        return []
    good = isinstance(sort, str) or (isinstance(sort, (tuple, list)) and len(sort) == 2 and sort[1] in ("asc", "desc"))
    if not good:
        raise ValueError('sort must be a field name or (field name, "asc" or "desc")')
    item = record.field(sort if isinstance(sort, str) else sort[0])
    if item.kind == "long":
        raise ValueError(f"sort: {item.name} is a long text")
    return [item]


def _sorted(record, rows, options, current):
    """The filtered rows in the chosen order; the newest first when nothing else is chosen."""
    cases = "".join(f",\n    {q(label)}, Sort(shownRows, {item.sort_value()}, SortOrder.{way})"
                    for item, *pair in options if item.kind != "record"
                    for label, way in zip(pair, ("Ascending", "Descending")))
    newest = "Sort(shownRows, ID, SortOrder.Descending)"
    for item, up, down in options:
        if item.kind == "record":       # one formula for both ways, because its value is a lookup
            newest = (f"If({current} in [{q(up)}, {q(down)}], Sort(shownRows, {item.sort_value()}, "
                      f"If({current} = {q(down)}, SortOrder.Descending, SortOrder.Ascending)), {newest})")
    return f"With({{shownRows: {rows}}}, Switch({current}{cases},\n    {newest}))"


def _sort_menu(record, options, current, texts, only_phone):
    labels = [texts["sort_recent"], *(label for _, *pair in options for label in pair)]
    longest = max(labels, key=len)
    menu = dropdown("drpSort", "[" + ", ".join(map(q, labels)) + "]", current, _raw(texts["sort"]),
                    h=kit.CONTROL, onchange=f"Set({_var(record, 'Sort')}, Coalesce(Self.Selected.Value, {current}))")
    if only_phone:
        set_props(menu, Visible=PHONE)
    need = math.ceil(len(longest) * 14 * 0.52) + ARROW          # as app_kit.text_width, rounded up
    if need > PHONE_MENU:       # not even a whole row of a small phone: the text shrinks there, down to 11 px
        fits = f"RoundDown((Self.Width - {ARROW}) / {len(longest) * 0.52:.4g}, 0)"
        set_props(menu, Size=f"Max(11, Min(14, {fits}))")
    return menu, need


# ---------------------------------------------------------------- filters

class _Filter:
    """One dropdown of the filter panel. state is its column in var<Key>Filter; blank means every record."""

    def __init__(self, record, item, texts, part=""):
        self.item, self.part, self.texts = item, part, texts
        self.input = f"{'cmb' if item.kind == 'record' else 'drp'}Filter{base.slug(item)}{part}"
        self.column = base.slug(item) + (f"_{part}" if part else "")
        self.state = f"{_var(record, 'Filter')}.{self.column}"
        self.record = record
        self.label = texts[part.lower()].replace("{field}", item.label) if part else item.label
        self.none = record.texts["unassigned"]
        words = {"choice": item.options, "bool": (record.texts["yes"], record.texts["no"]), "person": (self.none,),
                 "record": (record.texts["choose"],)}
        if texts["all"] in words.get(item.kind, ()):
            raise ValueError(f"filters: {texts['all']!r} is an option of {item.name!r} and also the text for no filter; "
                             "replace texts['all']")

    def _items(self):
        col, name, everyone = self.record.collection, self.item.name, q(self.texts["all"])
        if self.item.kind == "choice":
            return "[" + ", ".join([everyone, *map(q, self.item.options)]) + "]"
        if self.item.kind == "bool":
            return f"[{everyone}, {q(self.record.texts['yes'])}, {q(self.record.texts['no'])}]"
        if self.part == "Month":
            return "[" + ", ".join([everyone, *map(q, self.texts["months"])]) + "]"
        filled = f"Filter({col}, !IsBlank({name}))"
        if self.item.kind == "record":          # the parents that some row has; 0 is no filter and -1 no parent
            first = f"{{ID: 0, Value: {everyone}}}, {{ID: -1, Value: {q(self.record.texts['choose'])}}}"
            used = f"ForAll(Distinct({filled}, {name}), With({{usedLink: Value}}, {self.item.row_of('usedLink')}))"
            return f"Ungroup(Table({{Rows: Table({first})}}, {{Rows: Sort({used}, Value)}}), Rows)"
        if self.part == "Year":
            first = f"[{everyone}]"
            found = f"Sort(Distinct({filled}, Text(Year({name}))), Value, SortOrder.Descending)"
        else:
            first = f"[{everyone}, {q(self.none)}]"
            person = (f"With({{rowMail: Lower(Trim({name}))}}, "
                      f"Coalesce(LookUp(colUsuarios, Lower(Trim(Correo)) = rowMail, {_PERSON}), rowMail))")
            found = f"Sort(Distinct({filled}, {person}), Value)"
        return f"Ungroup(Table({{Rows: {first}}}, {{Rows: {found}}}), Rows)"

    def control(self):
        start = f"Coalesce({self.state}, {q(self.texts['all'])})"
        if self.item.kind == "record":
            row = f"{{ID: Coalesce({self.state}_Key, 0), Value: {start}}}"
            menu = record_list(self.input, self._items(), row, q(self.texts["all"]), _raw(self.label))
            menu["props"]["DefaultSelectedItems"] = f"=[{row}]"
            return field("Filter" + base.slug(self.item), self.label, menu, flex=0)
        return field("Filter" + base.slug(self.item) + self.part, self.label,
                     dropdown(self.input, self._items(), start, _raw(self.label)), flex=0)

    def applied(self):
        """The columns that Apply writes."""
        if self.item.kind == "record":          # an empty box is no filter
            key = f"Coalesce({self.input}.Selected.ID, 0)"
            return f'{self.column}: If({key} = 0, "", {self.input}.Selected.Value), {self.column}_Key: {key}'
        picked = f"Coalesce({self.input}.Selected.Value, {self.state})"
        out = f"{self.column}: If({picked} = {q(self.texts['all'])}, \"\", {picked})"
        if self.item.kind == "person":
            # The row stores the mail, so the panel finds it once here and not once per row.
            out += (f", {self.column}_Mail: With({{pickedPerson: {picked}}}, "
                    f"Lower(Trim(Coalesce(LookUp(colUsuarios, {_PERSON} = pickedPerson, Correo), pickedPerson))))")
        return out

    def condition(self):
        """True for the rows that pass."""
        name, state = self.item.name, self.state
        if self.item.kind == "choice":
            match = f"{name} = {state}"
        elif self.item.kind == "bool":
            match = f"Coalesce({name}, false) = ({state} = {q(self.record.texts['yes'])})"
        elif self.item.kind == "person":
            match = f"If({state} = {q(self.none)}, IsBlank({name}), Lower(Trim({name})) = {state}_Mail)"
        elif self.item.kind == "record":
            match = f"If({state}_Key = -1, IsBlank({name}), {name} = {state}_Key)"
        elif self.part == "Year":
            match = f"Text(Year({name})) = {state}"
        else:
            months = ", ".join(f"{i}, {q(m)}" for i, m in enumerate(self.texts["months"], 1))
            match = f"Switch(Month({name}), {months}) = {state}"
        if self.item.kind == "date":
            match = f"!IsBlank({name}) && {match}"
        return f"(IsBlank({state}) || {match})"


def _filters(record, names, texts):
    out = []
    for item in _pick(record, names, "filters"):
        if item.kind not in FILTERABLE:
            raise ValueError(f"filters: {item.name} is a {item.kind}; use fields of type {', '.join(FILTERABLE)}")
        out += [_Filter(record, item, texts, part) for part in (("Year", "Month") if item.kind == "date" else ("",))]
    return out


def _filter_button(record, filters, texts):
    active = " + ".join(f"If(IsBlank({f.state}), 0, 1)" for f in filters)
    label = (f"=With({{activeCount: {active}}}, If(activeCount = 0, {q(texts['filters'])}, "
             f"{fx_text(texts['filters_on'], count='activeCount')}))")
    fresh = "; ".join(f"Reset({f.input})" for f in filters)
    width = base.button_width(max(texts["filters"], texts["filters_on"].replace("{count}", "88"), key=len), 124)
    return icon_button("Filters", "ListFilter", label, f"{fresh}; Set({_var(record, 'Panel')}, \"Filters\")", "outline",
                       width), width


def _filter_panel(record, filters, texts, path):
    """The panel that stores the choices. path is the containers from the page to the toolbar, for the popover."""
    visible, close = modal_mode(_var(record, "Panel"), "Filters")
    state = _var(record, "Filter")
    panel = kit.filter_panel(
        "Filters", texts["filters"], [f.control() for f in filters],
        f"Set({state}, {{{', '.join(f.applied() for f in filters)}}}); {close}", f"Set({state}, Blank()); {close}",
        visible, close, ancestors=path)
    for node in base.walk(panel):
        for name, key, least in (("btnResetFilters", "filters_clear", 88), ("btnApplyFilters", "filters_apply", 108)):
            if node["name"] == name:
                set_props(node, Text=q(texts[key]), Width=base.button_width(texts[key], least, False))
    return panel


# ---------------------------------------------------------------- toolbar and empty state

def _toolbar(record, items, menu, menu_on_phone, button, texts, pad):
    """The count at the left; search, sort and filters together at the right. They stack below 800 px, or before when
    a long sort text leaves no room for the search. Stacked, the sort menu and the filters share a row while the longest
    sort text fits; if not, each one has its own.
    Returns (row, px it takes stacked, high). high(stacked, wide) is a height as a formula, with the px of the second row
    of tools in the windows that have it. pad is (top, side, bottom)."""
    top, side, bottom = pad
    names = dict(one=record.texts["count_one"], many=record.texts["count_many"])
    words = tuple(t.replace("{one}", names["one"]).replace("{many}", names["many"]) for t in texts["count"])
    menu, need = menu
    menu_w = max(MENU, need)
    wide = (0 if menu_on_phone else menu_w) + (button[1] if button else 0) + (0 if menu_on_phone or not button else 8)
    taken = 2 * side + 140 + (wide + 4 + 8 if wide else 0) + 8
    # The page is at least 95% of the window from 640 px on.
    limit = 800 if menu_on_phone else max(800, math.ceil((taken + base.SEARCH_W) / 0.95))
    stacked = PHONE if limit == 800 else f"App.Width < {limit}"
    count = child(base.count_label("lblCount", items, words, "Label"), _at(0, 1, stacked))
    set_props(count, Text=record.search_scope(QUERY, count["props"]["Text"][1:]))
    tools = [set_props(child(menu, _at(1, 0, stacked), "Center"), Width=menu_w)]
    if button:
        tools.append(child(button[0], 0, "Center"))
    actions = H("conActions", tools, 8, h=40, pad=(2, 2, 2, 2), justify="End")
    child(actions, 0, w=_at(f"Parent.Width - {2 * side}", wide + 4, stacked))
    if not wide:
        set_props(actions, Visible=PHONE)
    # The narrowest window whose row holds both: the page margins, 4 px of the panel and the sides of the row go apart.
    pair = 0 if not button else need + 8 + button[1] + 4 + 2 * side + 4 + 2 * math.ceil(limit * 0.025)
    piled = "" if pair <= NARROWEST else f"App.Width < {min(pair, limit)}"

    def high(narrow, wide):
        second = f"{piled}, {narrow + 44}, " if piled else ""
        return f"If({second}{wide})" if piled == stacked else f"If({second}{stacked}, {narrow}, {wide})"

    if piled:
        set_props(actions, LayoutDirection=f"If({piled}, LayoutDirection.Vertical, LayoutDirection.Horizontal)",
                  Height=f"If({piled}, 84, 40)")
        set_props(menu, FillPortions="0" if piled == stacked else f"If({piled}, 0, {stacked}, 1, 0)",
                  AlignInContainer=f"If({piled}, AlignInContainer.Stretch, AlignInContainer.Center)")
        set_props(button[0], AlignInContainer=f"If({piled}, AlignInContainer.Start, AlignInContainer.Center)")
    search = base.search_field(_raw(record.texts["search"]), _raw(record.texts["search"]), inset=2 * side, stacked=stacked)
    kids = [count, search, actions]
    # The search keeps one alignment: its width is already the whole row when stacked.
    for node in (count, actions):
        set_props(node, AlignInContainer=f"If({stacked}, AlignInContainer.Stretch, AlignInContainer.Center)")
    phone_h = top + 21 + 8 + 40 + 8 + 40 + bottom
    row = pb.auto("conTools", kids, f"=If({stacked}, LayoutDirection.Vertical, LayoutDirection.Horizontal)", 8,
                  h=high(phone_h, top + 40 + bottom), align="Center", pad=(top, side, bottom, side))
    return stretch(row), phone_h, high


def _empty(record, filtered, form, texts):
    """No records yet (with the way to add the first one) or no matches (with the way to see them all again)."""
    words, none = record.texts, f"IsEmpty({record.collection})"
    waiting, first = (q(t) for t in (texts["empty_hint"][0], texts["empty_hint"][1].replace("{new}", words["new"])))
    hint = f"If({record.can_edit}, {first}, {waiting})" if form else waiting
    missing, advice = texts["no_match"]
    found = fx_text(missing.replace("{none}", words["no_matches"]), query=QUERY)
    clear = kit.button("btnClear", texts["clear"],
                       "Reset(txtSearch)" + (f"; Set({_var(record, 'Filter')}, Blank())" if filtered else ""),
                       "outline", base.button_width(texts["clear"], 152, False))
    actions = [set_props(child(clear, 0, "Center"), Visible=f"!{none}")]
    if form:
        add = kit.button("btnFirst", words["new"], record.open_new(form), "outline",
                         base.button_width(words["new"], 152, False))
        actions.insert(0, set_props(child(add, 0, "Center"), Visible=both(none, record.can_edit)))
    shown = "galRecords.Height = 0"         # as tall as its rows: this does not run the filter again
    title = f"If({none}, {q(words['empty'])}, IsBlank({QUERY}), {q(words['no_matches'])}, {found})"
    hint, drawing = f"If({none}, {hint}, {q(advice)})", (none, "first", "search")
    unread = record.table.unread if record.source.later else ""
    if unread:      # the screen reads the list: an empty one may be on its way, or may not have come
        title = f"If({unread}, {q(texts['failed'][0])}, {title})"
        hint = f"If({unread}, {q(texts['failed'][1])}, {hint})"
    card = base.empty_state(shown, title, hint, art=drawing, action=actions[0])
    card["children"] += actions[1:]
    if unread:
        for node in card["children"]:
            seen = node["props"].get("Visible", "=")[1:]
            if node in actions:
                seen = both(seen, f"!{unread}")
            set_props(node, Visible=both(seen, f"!{base.READING}") if seen else f"!{base.READING}")
        words_ = q(texts["reading"].replace("{many}", words["count_many"]))
        card["children"].insert(0, kit.spinner("spnReading", words_, base.READING))
    return set_props(fit(card), Visible=shown)


# ---------------------------------------------------------------- cells

def _tone(item):
    """The color of a choice as one mark on the surface."""
    cases = "".join(f", {q(value)}, {TONES[tone][0]}" for value, tone in item.options.items() if tone != "neutral")
    return f"Switch(ThisItem.{item.name}{cases}, {TONES['neutral'][0]})" if cases else TONES["neutral"][0]


def _hit(record, action, texts, **place):
    """The target over a row or a card. action is (formula, condition, text key), None when nothing opens."""
    if not action:
        return []
    formula, allowed, tip = action
    node = overlay("btnRecord", formula, **place)
    set_props(node, Tooltip=fx_text(texts[tip], name=record.title.display("ThisItem")))
    return [set_props(node, Visible=allowed) if allowed else node]


def _arrow(action, y, w="galRecords.Width"):
    """The mark of a row that opens."""
    if not action:
        return []
    node = pb.image("imgOpen", "=varIcons.Chevron", f"{w} - 32", y, 16, 16, "")
    return [set_props(node, Visible=action[1]) if action[1] else node]


def _line(row):
    return set_props(pb.rect("rctLine", 0, f"{row} - 1", "galRecords.Width", 1, "#E5E5E5"), Fill="varTheme.Color.Border")


def _gallery(ctx, row, kids, rows, chrome):
    """The rows, as tall as they need up to the space the window leaves. chrome is (stacked, wide): the px
    of everything else on the screen but the title, whose height depends on its text."""
    record, full, (phone, wide) = ctx.record, f"{rows} * ({row})", (AROUND + px for px in chrome)
    cap = f"Max(264, App.Height - conTitleRow.Height - {ctx.high(phone, wide)})"
    gal = pb.gallery("galRecords", "=" + ctx.source, row, None, None, None,
                     record.search_scope(QUERY, f"With({{allRows: {full}}}, Min(allRows, {cap}))"), kids, label=_capital(record.texts["count_many"]))
    # It can scroll, so it keeps its own keyboard stop (expanded_gallery is only for lists that never do).
    # Its own height tells when it reached the limit, so the filter does not run again.
    return stretch(set_props(gal, ShowScrollbar=f"Self.Height >= {cap}", Selectable="false"))


# ---------------------------------------------------------------- layout: table

def _head(record, columns, places, options, current, texts):
    """The header row. Each name sorts by its column: up first, then down."""
    pairs = {item.name: pair for item, *pair in options}
    kids, plain = [], []
    for item, (left, width) in zip(columns, places):
        slug, right = base.slug(item), item.kind == "number"
        w = kit.text_width(item.label, 12, 0.6)
        if item.name not in pairs:
            plain.append(TX("lblHead" + slug, item.label, "Caption", left, 10, width))
            continue
        up, down = map(q, pairs[item.name])
        button = kit.button("btnHead" + slug, item.label, f"Set({_var(record, 'Sort')}, If({current} = {up}, {down}, {up}))",
                            "ghost", f"Min({int(w) + 20}, {width} - 10)", 32, 12, align="Right" if right else "Left")
        sorted_here = f"{current} = {up} || {current} = {down}"
        tip = q(texts["sort_tip"].replace("{field}", item.label))
        set_props(button, X=f"{left} + {width} - Self.Width + 8" if right else f"{left} - 8", Y=3,
                  Color="varTheme.Color.Muted", PaddingLeft=8, PaddingRight=8, FontWeight="FontWeight.Semibold",
                  Tooltip=f"If({sorted_here}, {fx_text(texts['sort_now'], order=current)}, {tip})")
        name = button["name"]
        mark = pb.image("imgHead" + slug, f"=If({current} = {down}, varIcons.SortDown, varIcons.SortUp)",
                        f"{name}.X - 14" if right else f"{name}.X + {name}.Width", 12, 14, 14, "")
        kids += [button, set_props(mark, Visible=sorted_here)]
    head = pb.manual("conHead", kids + plain, h=38)
    return set_props(stretch(head), Visible=f"!({PHONE})", Fill="varTheme.Color.Soft")


def _table(ctx):
    record, columns, action, texts = ctx.record, ctx.columns, ctx.action, ctx.texts
    end = 44 if action else 16
    status = record.status if record.status in columns and record.status is not record.title else None
    w = "galRecords.Width"
    row, kids, places = base.table_row(columns, record.title, status, w, end)
    kids += [*_arrow(action, f"({row} - 16) / 2"), _line(row),
             *_hit(record, action, texts, w=f"{w} - 2 - {kit.row_gutter('galRecords', row, 2)}", h=f"{row} - 4", x=2, y=2, r="varTheme.Radius.M")]

    tools, tools_h = ctx.toolbar((12, 14, 12), True)
    gal = _gallery(ctx, row, kids, total(ctx.items), (tools_h + 5, 64 + 38 + 5))
    head = _head(record, columns, list(places("Parent.Width")), ctx.options, ctx.current, texts)
    panel = V("conPanel", [tools, rule("rctTools"), head, gal, ctx.empty()], 0, pad=(2, 2, 2, 2))
    return [stretch(fit(card_props(panel)))]


# ---------------------------------------------------------------- layout: cards

def _cards(ctx):
    record, action = ctx.record, ctx.action
    cols = f"(3 - {below(720)} - {below(1180)})"
    facts_n = sum(f.kind != "person" for f in ctx.columns)
    tile = (EDGE + 20 + 28 + (24 if record.subtitle else 0) + (12 + 48 * -(-facts_n // 2) if facts_n else 0)
            + (56 if facts_n < len(ctx.columns) else 12) + EDGE)       # the widths need the height of a row first
    wide = f"(galRecords.Width / {cols} - {EDGE} - {kit.row_gutter('galRecords', tile, EDGE, cols)})"
    pad, inner = EDGE + 20, f"({wide} - 40)"
    person = next((f for f in ctx.columns if f.kind == "person"), None)
    facts = [f for f in ctx.columns if f is not person]
    status = record.status

    kids, y = [], pad
    room = f"{inner} - {status.badge('ThisItem')['name']}.Width - 12" if status else inner
    kids.append(base.cell("lblTitleValue", record.title, "Subheading", pad, y, room, 9.4))
    if status:
        kids.append(base.choice_badge(status, f"{EDGE} + {wide} - 20 - Self.Width", y - 1, f"{inner} * 0.5"))
    y += 28
    if record.subtitle:
        kids.append(base.cell("lblSubtitleValue", record.subtitle, "Muted", pad, y, inner, 7.6))
        y += 24
    if facts:
        y += 12
        for i in range(0, len(facts), 2):
            pair = facts[i:i + 2]
            # The last fact takes the whole line when it has no neighbor.
            width = f"({inner} / 2 - 6)" if len(pair) == 2 else inner
            line = []
            for item, left in zip(pair, (0, f"{inner} / 2 + 6")):
                line += [TX("lblName" + base.slug(item), item.label, "Caption", left, 0, width),
                         base.cell("lblFact" + base.slug(item), item, "Body", left, 19, width, 7.6)]
            kids.append(pb.manual(f"conFacts{i // 2 + 1}", line, x=pad, y=y, w=inner, h=42))
            y += 48
    if person:
        source = f"ThisItem.{person.name}"
        found = f"With({{rowMail: Lower(Trim({source}))}}, LookUp(colUsuarios, Lower(Trim(Correo)) = rowMail, Color))"
        y += 4
        line = set_props(pb.rect("rctCard", EDGE + 1, y, f"{wide} - 2", 1, "#E5E5E5"), Fill="varTheme.Color.Border")
        face = avatar("Owner", person.display("ThisItem"), 28, 12, found)
        set_props(face, X=pad, Y=y + 12, Visible=f"!IsBlank({source})")
        name = base.cell("lblOwner", person, "Secondary", f"If(IsBlank({source}), {pad}, {pad + 38})", y + 16,
                     f"{inner} - 38", 7.6)
        kids += [line, face, set_props(name, AccessibleLabel=f"{q(person.label + ': ')} & {person.display('ThisItem')}")]
        y += 52
    else:
        y += 12
    high = y - EDGE
    if tile != high + 2 * EDGE:
        raise ValueError(f"the card is {high} px high and its row {tile}")
    card = card_props(pb.manual("conCard", [], x=EDGE, y=EDGE, w=wide, h=high))
    kids = [card, *kids, *_hit(record, action, ctx.texts, w=f"{wide} - 4", h=high - 4, x=EDGE + 2, y=EDGE + 2,
                               r="varTheme.Radius.L")]

    tools, tools_h = ctx.toolbar((2, EDGE, 2), False)
    gal = _gallery(ctx, tile, kids, f"RoundUp({total(ctx.items)} / {cols}, 0)", (tools_h + 16, 44 + 16))
    return [tools, set_props(gal, WrapCount=cols), ctx.empty()]


# ---------------------------------------------------------------- layout: compact

def _compact(ctx):
    """One line: a colored mark and the name at the left, what changes (status, date) at the right."""
    record, action, w, row = ctx.record, ctx.action, "galRecords.Width", 40
    status, kids = record.status, []
    end, left = 44 if action else 12, 12
    if status:
        dot = pb.manual("conDot", [], x=12, y=16, w=8, h=8, r=4)
        kids.append(set_props(dot, Fill=_tone(status)))
        left = 32
    taken = end
    for item in reversed(ctx.columns):
        width = {"person": 150, "text": 150, "record": 150, "long": 180, "choice": 120}.get(item.kind, 96)
        taken += width + 12
        cell = base.cell("lblFact" + base.slug(item), item, "Muted", f"{w} - {taken - 12}", 9, width, 7.6,
                     "Right" if item.kind in ("number", "date") else "Left")
        kids.append(set_props(cell, Visible=f"!({PHONE})"))
    phone = end
    if status:
        taken, phone = taken + 124, phone + 104
        # On a phone the status takes the place of the other values.
        kids.append(base.cell("lblState", status, "Secondary", _at(f"{w} - {phone}", f"{w} - {taken}"), 9, _at(104, 112), 7.6))
    room = f"({w} - {left + taken + 12})"
    name_w = f"Min(320, {room} * 0.4)"        # the subtitle stays near the title on a wide screen
    title_w = _at(f"{w} - {left + phone + 12}", name_w if record.subtitle else room)
    kids.append(base.cell("lblTitleValue", record.title, "Label", left, 9, title_w, 8.2))
    if record.subtitle:
        subtitle = base.cell("lblSubtitleValue", record.subtitle, "Muted", f"{left} + {name_w} + 12", 9,
                         f"{room} - {name_w} - 12", 7.6)
        kids.append(set_props(subtitle, Visible=f"!({PHONE})"))
    kids += [*_arrow(action, 12), _line(row),
             *_hit(record, action, ctx.texts, w=f"{w} - 2 - {kit.row_gutter('galRecords', row, 2)}", h=row - 4, x=2, y=2, r="varTheme.Radius.S")]
    tools, tools_h = ctx.toolbar((2, 2, 2), False)
    gal = _gallery(ctx, row, kids, total(ctx.items), (tools_h + 17, 45 + 16))
    # No panel: the lines sit on the page, under one rule.
    body = V("conLines", [rule("rctTools"), gal, ctx.empty()], 0)
    return [tools, stretch(fit(body))]


# ---------------------------------------------------------------- screen

LAYOUTS = {"table": _table, "cards": _cards, "compact": _compact}

ABOUT = dict(
    purpose="the records of an entity, with search, filters, sort and the way to open or create one",
    layouts=tuple(LAYOUTS),
    example="""
        list_screen(
            entity(key="Order", collection="colPedidos", singular="pedido", plural="pedidos", gender="m",
                   title="Codigo", subtitle="Cliente", status="Estado", fields=[
                       field_def("Codigo", "Código", "text", required=True),
                       field_def("Cliente", "Cliente", "text"),
                       field_def("Estado", "Estado", "choice", options={"Pendiente": "warning", "Entregado": "success"}),
                       field_def("Entrega", "Fecha de entrega", "date")]),
            layout="table", filters=["Estado", "Entrega"], sort=("Entrega", "desc"), nav=nav,      # navigation([...])
            roles=[("Lector", "Consulta"), ("Editor", "Operaciones"), ("Admin", "Administración")])
    """)


class _Context:
    """What a layout needs to draw its rows and place the shared pieces."""

    def __init__(self, record, columns, items, source, options, current, action, filters, form, texts):
        self.record, self.columns, self.items, self.source = record, columns, items, source
        self.options, self.current, self.action = options, current, action
        self.filters, self.form, self.texts = filters, form, texts

    def toolbar(self, pad, menu_on_phone):
        """(row, px it takes stacked). It also gives _gallery the function that follows its height."""
        menu = _sort_menu(self.record, self.options, self.current, self.texts, menu_on_phone)
        button = _filter_button(self.record, self.filters, self.texts) if self.filters else None
        row, px, self.high = _toolbar(self.record, self.items, menu, menu_on_phone, button, self.texts, pad)
        return row, px

    def empty(self):
        return _empty(self.record, bool(self.filters), self.form, self.texts)


def list_screen(entity, *, layout="table", title=None, subtitle=None, columns=None, filters=(), sort=None,
                form="screen", detail=True, related=(), linked=False, allowed="hasAccess", back="Navigate(scrWelcome)", exit="Navigate(scrWelcome)",
                nav=None, roles, texts=None):
    """The list of an entity (scr<Key>List).

    entity           the record type (tpl_entity.entity)
    layout           "table" (header row that sorts, chosen columns), "cards" (one to three columns) or "compact"
                     (one short line per record, for long lists)
    title, subtitle  the heading; the plural name of the entity and nothing by default
    columns          field names, in order. table: up to 6, the title leads. cards: up to 4 facts below the title and
                     the status; a person goes in the foot of the card. compact: up to 2 at the right of the line, one
                     date by default
    filters          field names of type choice, bool, person, record or date. A date gives two inputs, year and month. Up to
                     five inputs open beside the button; six or more, in a dialog
    sort             the order the list starts with: a field name or (field name, "desc"); the newest first by default
    form             where a record is created: "screen" (scr<Key>Form), "modal" (form_dialog on this screen) or None
    detail           True opens scr<Key>Detail; "modal" shows the record in a dialog over the list (detail_dialog), for a
                     short record without related rows; False opens the form to edit, for who can edit. With form="modal" that
                     dialog also deletes, for who can delete; with form="screen" pass delete=True to form_screen
    related          with detail=False and form="modal": the rows that block that delete, as in detail_screen
    linked           with detail="modal": another screen, such as the home, opens a record here with
                     Set(var<Key>Open, <its ID>); Navigate(scr<Key>List)
    allowed          who opens the screen: a condition, everyone with access by default. To follow the access matrix,
                     app_state(formulas={"opensOrders": screen_access("Pedidos")}) and then "opensOrders" here, in the
                     visible of the navigation, in the detail and in the form
    nav              the menu of the app, navigation([...]); without it the bar holds only the way back
    back             the formula that leaves the screen, when there is no nav
    exit             the formula of "Salir de la app" in the profile menu; an app without scrWelcome passes its own
    roles            [("Lector", label), ("Editor", label), ("Admin", label)]
    texts            replacements for TEXTS, by key; with form="modal" also for the texts of the dialog (tpl_form.TEXTS).
                     The words about the record are texts of the entity
    """
    record = entity
    if not isinstance(record, Entity):
        raise ValueError(f"entity must be the result of entity(), not {record!r}")
    if layout not in LAYOUTS:
        raise ValueError(f"layout must be one of {sorted(LAYOUTS)}")
    if form not in ("screen", "modal", None):
        raise ValueError('form must be "screen", "modal" or None')
    if detail not in (True, False, "modal"):
        raise ValueError('detail must be True, False or "modal"')
    delete = form == "modal" and not detail       # no other screen can delete the record
    if related and not delete:
        raise ValueError('related goes with detail=False and form="modal": pass it to detail_screen or form_screen')
    check_condition("allowed", allowed)
    base.check_roles(roles)
    dialog = importlib.import_module("tpl_form") if form == "modal" else None
    view = importlib.import_module("tpl_detail") if detail == "modal" else None
    given = dict(texts or {})
    seen = {key: given[key] for key in given if view and key in view.TEXTS}
    inner = {key: value for key, value in given.items() if dialog and key in dialog.TEXTS}
    words = [key for key in given if key in record.texts and key not in TEXTS and key not in inner and key not in seen]
    if words:
        raise ValueError(f"{', '.join(map(repr, words))}: words about the record, pass them in entity(texts={{...}})")
    texts = base.merge_texts(TEXTS, {key: value for key, value in given.items() if key in TEXTS or key not in inner and key not in seen})
    shown = _columns(record, layout, columns)
    chosen = _filters(record, filters, texts)

    fixed = [] if layout == "table" else _fixed(record)
    sortable = list({f.name: f for f in [*fixed, *shown, *_check_sort(record, sort)]}.values())
    options, start = _sort_options(record, sortable, sort, texts)
    current = f"Coalesce({_var(record, 'Sort')}, {q(start)})"
    items = f"Filter({record.collection}, {' && '.join([record.search(QUERY, shared=True), *(f.condition() for f in chosen)])})"

    action = None
    if view:
        action = (view.open_view(record, "ThisItem"), "", "open_tip")
    elif detail:
        action = (f"Set({record.var('Id')}, ThisItem.ID); Navigate({record.screen('Detail')})", "", "open_tip")
    elif form:
        action = (record.open_edit("ThisItem", form), record.can_edit, "edit_tip")

    inset = EDGE if layout == "cards" else 0      # cards carry their own half gap, so the page margin shrinks by it
    new = None
    if form:
        label = record.texts["new"]
        new = icon_button("New", "Plus", label, record.open_new(form), "primary", base.button_width(label, 164))
    heading = title or _capital(record.texts["count_many"])
    source = record.search_scope(QUERY, _sorted(record, items, options, current))
    ctx = _Context(record, shown, items, source, options, current, action, chosen,
                   form, texts)
    sections = [base.title_row(heading, subtitle or "", new, inset=inset or 2, shown=record.can_edit if new else None),
                *LAYOUTS[layout](ctx)]

    layers, on_visible, last = [], [], []
    if record.source.later:
        on_visible.append(base.entry_reads(record, texts, allowed, [r["entity"] for r in related]))
    elif not record.source.paged:      # what other people saved meanwhile; many pages load only at start
        on_visible.append(base.entry_notices(record.table, texts, allowed, texts["refresh_failed"]))
    if chosen:
        inside = ("conPage", *(("conPanel",) if layout == "table" else ()), "conTools", "conActions")
        layers.append(_filter_panel(record, chosen, texts, inside))
        on_visible.append(f"Set({_var(record, 'Panel')}, \"\")")
    if view:
        layers.append(view.detail_dialog(record, form=form, texts=seen))
        on_visible.append(view.close_view(record))
        if linked:
            sent = f"var{record.key}Open"
            last.append(f"If(!IsBlank({sent}), Set({record.var('Id')}, {sent}); Set({record.var('View')}, true); Set({sent}, Blank()))")
    if dialog:
        layers.append(dialog.form_dialog(record, delete=delete, related=related, texts=inner))
        on_visible.append(dialog.close_dialog(record) + (f"; {record.close_delete()}" if delete else ""))
    return base.shell(record.screen("List"), record.key + "List", template="list", back=back, roles=roles, texts=texts,
                      sections=sections, allowed=allowed, layers=layers, inset=inset, exit=exit, on_visible="; ".join([*on_visible, *last]),
                      nav=nav, active=record.key + "List", current=True)
