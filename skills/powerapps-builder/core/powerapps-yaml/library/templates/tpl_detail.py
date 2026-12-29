"""Detail template: one record of an entity, read only, in three layouts.

    single  a document in one column: the section name at the left, one line per field at the right
    tabs    one tab per section and per related list, for records with much to read
    panel   the content in a main column and the state of the record (status, people, dates) in a side card

detail_dialog shows a short record in a modal over its list; list_screen(detail="modal") brings it.

The record is var<Key>Id. The title, the subtitle and the status are told once, in the heading (the status goes in the
side card of panel). A record with related rows cannot be deleted: IDs are Max(ID) + 1, so rows left behind would join
the next record.

State, besides the entity's own: var<Key>Tab (record and name of the open tab, so another record starts at the first).
"""
import importlib

import app_kit as kit
import pa_build as pb
import tpl_base as base
from app_kit import H, P, T, V, alert_dialog, avatar, card_props, child, fit, height_of, icon_button, overlay, rule, tab_bar
from tpl_base import both, fx_text, q, set_props, slug, stretch, total
from tpl_entity import _OPEN as OPEN, TONES, WRITE_MODE, Entity, check_condition

ICONS = {}      # every icon it uses is already in app_kit.ICONS

# The texts of the entity (tpl_entity.default_texts) are accepted too: delete, delete_title, missing...
TEXTS = {
    **base.TEXTS,
    "return": "Volver a la lista",     # when the record no longer exists
    "home": base.TEXTS["return"],      # without permission: that button leaves for the entry screen, like exit
    "edit_action": "Editar",
    "open_tab": "pestaña abierta",     # follows the name of the open tab in its Tooltip
    "missing_info": "Es posible que otra persona lo haya eliminado.",
    "delete_record": "Se eliminará {name}. {note}",
    "linked": ("No se puede eliminar todavía",
               "{name} tiene información vinculada: {links}. Elimínala o vincúlala a otro registro y vuelve a intentarlo."),
    "linked_item": "{count} en {list}",
    "linked_unread": "{list}, que no se pudo leer",      # the screen reads its lists and this one failed
    "linked_closed": "registros que no puedes ver",      # the rows of the lists that are closed to the person
    "count": ("{count} {one}", "{count} {many}"),
    "add_line": "Agregar {one}",
    "total": "Total",
}

PHONE = kit.NARROW                        # a label goes over its value and the heading stacks
MEDIUM = "App.Width < 900"                # a section name goes over its fields
STACKED = "App.Width < 1000"              # the side card goes under the main column
SIDE = ("person", "date")                 # the types of the side card, besides the status
SIDE_W = 320
BORDER = (2, 2, 2, 2)                     # Studio cuts a border that touches the edge of its parent
COLUMNS = 5                               # of a related list, with its status, when the app does not choose them
LIMIT = 6                                 # of the ones it chooses, as in a table of the list template
ROWS = 8                                  # a longer related list scrolls inside its card


def _column(width):
    return f"Min({width}, Parent.Width - 2 * {base.GUTTER})"


def _source(item):
    return f"{OPEN}.{item.name}"


def _toned(item):
    """A choice with colors of its own shows as a badge; one with plain options reads as text."""
    return item.kind == "choice" and any(tone != "neutral" for tone in item.options.values())


def _bind(e, roots):
    """The formulas say openRecord; each one gets the record of var<Key>Id once."""
    for node in (n for root in roots for n in base.walk(root)):
        for key, value in node["props"].items():
            if OPEN in value:
                node["props"][key] = f"=With({{{OPEN}: {e.record()}}}, {value[1:]})"
    return roots


# ---------------------------------------------------------------- one field

def _value(item):
    """The value of a field as text that wraps, quiet when it is blank; a person with the avatar, a choice as a badge."""
    name, blank = slug(item), f"IsBlank({_source(item)})"
    text = set_props(P("lblValue" + name, "=" + item.display(OPEN)),
                     Color=f"If({blank}, varTheme.Color.Muted, varTheme.Color.Ink)")
    high = height_of(text)
    if item.kind == "person":
        found = f"With({{rowMail: Lower(Trim({_source(item)}))}}, LookUp(colUsuarios, Lower(Trim(Correo)) = rowMail, Color))"
        mark, least = child(avatar("Value" + name, item.display(OPEN), 28, 12, found), 0, "Center"), 28
    elif _toned(item):
        mark, least = child(base.choice_badge(item, 0, 0, "Parent.Width", OPEN), 0, "Center"), 26
        set_props(text, Visible=blank)
        high = f"If({text['name']}.Visible, {high}, 0)"     # Studio may keep an old height in a hidden text
    else:
        return text
    set_props(mark, Visible=f"!{blank}")
    return H("conValue" + name, [mark, child(text, 1, "Center")], 8, h=f"Max({least}, {high}) + 4", pad=BORDER)


def _cell(item):
    """The label over the value."""
    value = stretch(_value(item))
    if item.kind == "long":     # a comfortable line on a wide screen
        child(value, 0, "Start", w="Min(720, Parent.Width)")
    return fit(V("conData" + slug(item), [stretch(P("lblName" + slug(item), item.label, "Caption")), value], 4))


def _line(item):
    """The label at the left of the value; over it on a phone."""
    label, value = P("lblName" + slug(item), item.label, "Muted"), _value(item)
    set_props(child(label, 0, w=f"If({PHONE}, Parent.Width, 180)"),
              AlignInContainer=f"If({PHONE}, AlignInContainer.Stretch, AlignInContainer.Start)")
    set_props(child(value, f"If({PHONE}, 0, 1)"),
              AlignInContainer=f"If({PHONE}, AlignInContainer.Stretch, AlignInContainer.Start)")
    a, b = height_of(label), height_of(value)
    return stretch(pb.auto("conData" + slug(item), [label, value],
                           f"=If({PHONE}, LayoutDirection.Vertical, LayoutDirection.Horizontal)", f"If({PHONE}, 4, 24)",
                           h=f"If({PHONE}, {a} + {b} + 4, Max({a}, {b})) + 24", align="Start", pad=(12, 0, 12, 0)))


def _grid(name, fields, columns):
    """The fields in rows of some columns, one under the other on a phone. A long text takes the whole row."""
    groups, row = [], []
    for item in fields:
        if item.kind == "long" or len(row) == columns:
            groups.append(row)
            row = []
        if item.kind == "long":
            groups.append([item])
        else:
            row.append(item)
    out = []
    for i, group in enumerate([g for g in [*groups, row] if g], 1):
        cells = [_cell(item) for item in group]
        if group[0].kind == "long":
            out.append(stretch(cells[0]))
            continue
        for node in cells:
            set_props(child(node, f"If({PHONE}, 0, 1)"),
                      AlignInContainer=f"If({PHONE}, AlignInContainer.Stretch, AlignInContainer.Start)")
        heights = [height_of(node) for node in cells]
        wide = f"Max({', '.join(heights)})" if len(heights) > 1 else heights[0]
        # Empty places keep the columns aligned from one row to the next.
        free = [set_props(child(pb.manual(f"conFree{name}x{i}x{n}", [], w=1, h=1), 1), Visible=f"!({PHONE})")
                for n in range(columns - len(cells))]
        out.append(stretch(pb.auto(
            f"conCells{name}x{i}", cells + free, f"=If({PHONE}, LayoutDirection.Vertical, LayoutDirection.Horizontal)",
            f"If({PHONE}, 20, 24)", h=f"If({PHONE}, {' + '.join(heights)} + {20 * (len(cells) - 1)}, {wide})",
            align="Start")))
    return out


# ---------------------------------------------------------------- heading

def _told(item):
    """A value of the heading, where fields have no label: a blank one says which field it is."""
    return f"If(IsBlank({_source(item)}), {q(item.label + ': ')}, \"\") & {item.display(OPEN)}"


def _heading(e, status, form, texts, only_phone=False):
    """Name, status and subtitle of the record at the left; delete and edit at the right, or below on a phone."""
    title = set_props(P("lblTitle", "=" + e.title.display(OPEN), "Title"), Size=f"If({base.SMALL}, 22, 26)", PaddingLeft="2")
    kids, meta, heights = [stretch(title)], [], []
    if status:
        chip = child(base.choice_badge(status, 0, 0, "Parent.Width * 0.6", OPEN), 0, "Start")
        words, label = _told(status), chip["children"][-1]
        kit._rename([chip], {chip["name"]: "conStatus", label["name"]: "lblStatus"})
        set_props(chip, Width=f"Min(Parent.Width * 0.6, Len({words}) * 7 + 24)")
        set_props(label, AccessibleLabel=words, Text="With({cellText: " + words + "}, "
                  + pb.ellipsis("cellText", "(Parent.Width - 20) / 7")[1:] + ")")
        if only_phone:
            set_props(chip, Visible=STACKED)
        meta.append(chip)
        heights.append(f"If({STACKED}, 26, 0)" if only_phone else "26")
    if e.subtitle and e.subtitle is not e.title:
        words = _told(e.subtitle)
        if e.subtitle.kind in ("number", "date", "bool"):      # the value alone does not say what it is
            words = f"{q(e.subtitle.label + ': ')} & {e.subtitle.display(OPEN)}"
        meta.append(child(P("lblSubtitle", "=" + words, "Muted"), 1, "Center"))
        heights.append("lblSubtitle.Height")
    if meta:
        row = H("conMeta", meta, 12, h=(f"Max({', '.join(heights)})" if len(heights) > 1 else heights[0]) + " + 4", pad=BORDER)
        kids.append(stretch(row))
        if only_phone and len(meta) == 1 and status:       # beside the side card there is nothing to tell here
            set_props(row, Visible=STACKED)
    names = child(fit(V("conTitles", kids, 8)), f"If({PHONE}, 0, 1)")
    set_props(names, AlignInContainer=f"If({PHONE}, AlignInContainer.Stretch, AlignInContainer.Start)")

    delete, edit = e.texts["delete"], texts["edit_action"]
    buttons = [(e.can_delete, base.button_width(delete, 112),
                ("Delete", "Del", delete, e.open_delete(OPEN), "dangerOutline"))]
    if form:
        buttons.append((e.can_edit, base.button_width(edit, 104), ("Edit", "EditInk", edit, e.open_edit(OPEN, form), "outline")))
    nodes = [set_props(child(icon_button(*args, width), 0, "Center"), Visible=can) for can, width, args in buttons]
    limit = f"If({PHONE}, Parent.Width, Parent.Width / 2)"
    crowded = sum(width + 8 for _, width, _ in buttons) > base.SAFE_BUTTON
    for i, node in enumerate(nodes if crowded else ()):
        # Its half of the row, or what the other button leaves free.
        others = "".join(f" - If({can}, {width + 8}, 0)" for n, (can, width, _) in enumerate(buttons) if n != i)
        base.cap_button(node, f"Max((Parent.Width - {8 * len(buttons)}) / {len(buttons)}, Parent.Width - 8{others})", 0)
    red = TONES["danger"][0]        # Danger.Base is under 4.5:1 on its pressed fill
    set_props(next(n for n in base.walk(nodes[0]) if n["name"] == "btnDelete"), Color=red, HoverColor=red, PressedColor=red)
    room = " + ".join(f"If({can}, {width + 8}, 0)" for can, width, _ in buttons)
    actions = child(H("conActions", nodes, 8, h=40, w=f"Min({room}, {limit})" if crowded else room, pad=(2, 2, 2, 2)), 0)
    set_props(actions, Visible=" || ".join(f"({can})" for can, _, _ in buttons),
              AlignInContainer="AlignInContainer.Start")
    high = height_of(names)
    return stretch(pb.auto(
        "conHeading", [names, actions], f"=If({PHONE}, LayoutDirection.Vertical, LayoutDirection.Horizontal)", 16,
        h=f"If({PHONE}, {high} + If(conActions.Visible, 56, 0), Max({high}, 40))", align="Start"))


# ---------------------------------------------------------------- related lists

class _Related:
    """One list of rows that belong to the open record."""

    def __init__(self, e, number, given):
        needed = {"entity", "field", "title"}
        if not isinstance(given, dict) or not needed <= set(given) <= needed | {"allowed", "columns", "edit", "total", "blocking"}:
            raise ValueError('related takes dict(entity=..., field="...", title="..."), and optionally allowed="...", '
                             'columns=[...], edit=True, total="..." and blocking=[...]')
        self.entity, self.title, self.number = given["entity"], given["title"], number
        if not isinstance(self.entity, Entity):
            raise ValueError("related: entity must be the result of entity()")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("related: title must be a text")
        self.link = self.entity.field(given["field"])
        if self.link.kind not in ("record", "number"):
            raise ValueError(f"related: {self.link.name} must be a record or number field: it holds the ID of the record")
        parent = self.link.parent
        if parent and (parent.key, parent.collection) != (e.key, e.collection):
            raise ValueError(f"related: {self.link.name} points to {parent.key}, not to {e.key}")
        if self.link is self.entity.title:
            raise ValueError(f"related: {self.link.name} is the title of its rows; choose another title")
        self.allowed = check_condition("related: allowed", given["allowed"]) if "allowed" in given else ""
        self.columns = self._chosen(given["columns"]) if "columns" in given else self._usual()
        self.edit, self.inner = bool(given.get("edit")), list(given.get("blocking", ()))
        worked = [f.name for f in self.entity.fields if f.calc]
        total_of = given.get("total", worked[-1] if worked and self.edit else None)
        self.sum = self.entity.field(total_of) if total_of else None
        if self.sum and self.sum.kind != "number":
            raise ValueError(f"related: total {total_of!r} is not a number field")
        # The lines written here always belong to the open record, so their form does not ask which one.
        self.lines = self.entity.under(self.link.name, e.var("Id")) if self.edit else None
        self.condition = f"{self.link.name} = {e.var('Id')}"
        self.items = f"Filter({self.entity.collection}, {self.condition})"
        self.count = total(self.items)
        # What blocks a delete: a list that was not read may hold rows, so it blocks too.
        self.later = self.entity.table.unread if self.entity.source.later else ""
        self.blocking = f"If({self.later}, 1, {self.count})" if self.later else self.count

    def _usual(self):
        """The title, the subtitle, the next fields and the status at the end."""
        r = self.entity
        status = r.status if r.status not in (r.title, self.link) else None
        lead = [r.title] + [f for f in (r.subtitle,) if f and f not in (r.title, self.link, status)]
        rest = [f for f in r.fields if f not in (*lead, self.link, status) and f.kind != "long"]
        return [*lead, *rest][:COLUMNS - bool(status)] + ([status] if status else [])

    def _chosen(self, names):
        """The fields the app names, in its order; the title leads when it is not among them."""
        valid = {f.name: f for f in self.entity.fields if f is not self.link}
        if not isinstance(names, (list, tuple)):
            raise ValueError("related: columns must be a list of field names")
        for name in names:
            if not isinstance(name, str) or name not in valid:
                raise ValueError(f"related: columns cannot show {name!r}; use {', '.join(valid)}")
        if len(set(names)) != len(names):
            raise ValueError("related: columns repeats a field")
        title = self.entity.title
        chosen = ([] if title.name in names else [title]) + [valid[name] for name in names]
        if len(chosen) > LIMIT:
            raise ValueError(f"related: columns takes up to {LIMIT} fields, with the title")
        return chosen

    def card(self, texts):
        """The rows in a table that folds on a phone, or a line that says there are none."""
        r, tag, columns = self.entity, f"Rel{self.number}", self.columns
        status = r.status if r.status in columns and r.status is not r.title else None
        gallery = "gal" + tag
        row, cells, places = base.table_row(columns, r.title, status, gallery + ".Width", 44 if self.edit else 16)
        edge = set_props(pb.rect("rctLine", 0, f"{row} - 1", gallery + ".Width", 1, "#E5E5E5"), Fill="varTheme.Color.Border")
        cells.append(edge)
        if self.edit:       # the whole row opens the line; who cannot edit it only reads
            go = pb.image("imgGo", "=varIcons.Chevron", f"{gallery}.Width - 36", f"({row} - 16) / 2", 16, 16, "")
            press = overlay("btnGo", self.lines.open_edit("ThisItem", "modal"), w=f"{gallery}.Width - 2 - {kit.row_gutter(gallery, row, 2)}", h=f"{row} - 4", x=2, y=2,
                            r="varTheme.Radius.M")
            set_props(press, Tooltip=q(r.texts["edit"]))
            cells += [set_props(node, Visible=r.can_edit) for node in (go, press)]
        kit._rename(cells, {n["name"]: n["name"] + tag for c in cells for n in base.walk(c)})

        heads = [base.clip(kit.TX(f"lblHead{slug(f)}{tag}", "", "Caption", left, 10, width,
                                  align="Right" if f.kind == "number" and f is not r.title else "Left"), q(f.label), 6.8)
                 for f, (left, width) in zip(columns, places("Parent.Width"))]
        head = set_props(stretch(pb.manual("conHead" + tag, heads, h=38)), Fill="varTheme.Color.Soft",
                         Visible=f"!({base.FOLD}) && {self.count} > 0")
        gal = pb.gallery(gallery, f"=Sort({self.items}, ID, SortOrder.Descending)", row, None, None, None,
                         f"Min({self.count}, {ROWS}) * ({row})", cells, label=self.title)
        set_props(stretch(gal), ShowScrollbar=f"{self.count} > {ROWS}", Selectable="false")
        none = stretch(fit(V("conNone" + tag, [stretch(P("lblNone" + tag, "=" + base.waiting_text(r, texts, q(r.texts["empty"]))
                                                               if r.source.later else r.texts["empty"], "Muted"))],
                             pad=(20, 16, 20, 16))))
        set_props(none, Visible=f"{self.count} = 0")
        foot = []
        if self.sum:
            value = T(f"lblSum{tag}", "=" + self.sum._shown(f"Sum({self.items}, {self.sum.name})"), "Subheading", align="Right")
            row = H("conSum" + tag, [child(T(f"lblSumName{tag}", texts["total"], "Label"), 1, "Center"), child(value, 1, "Center")], 12, h=48, pad=(8, 16, 8, 16))
            foot = [set_props(stretch(row), Fill="varTheme.Color.Soft", Visible=f"{self.count} > 0")]
        return stretch(fit(card_props(V("con" + tag, [head, gal, *foot, none], 0, pad=(2, 2, 2, 2)))))

    def dialog(self):
        """The layer of the form of one line: it stays open to write several in a row."""
        return importlib.import_module("tpl_form").form_dialog(self.lines, delete=True, related=self.inner, again=True)

    def closing(self):
        """What the screen runs when it opens, so a line left open elsewhere does not appear."""
        return [importlib.import_module("tpl_form").close_dialog(self.lines), self.lines.close_delete()]

    def add(self, texts):
        """The button that starts a line."""
        words = texts["add_line"].replace("{one}", self.entity.texts["count_one"])
        node = icon_button(f"AddRel{self.number}", "PlusInk", words, self.lines.open_new("modal"), "outline", base.button_width(words, 112))
        return set_props(child(node, 0, "Center"), Visible=self.entity.can_edit)

    def words(self, texts):
        """How many rows, in the words of their entity."""
        names = self.entity.texts
        shown = [t.replace("{one}", names["count_one"]).replace("{many}", names["count_many"]) for t in texts["count"]]
        return set_props(base.count_label(f"lblCountRel{self.number}", self.items, shown), Visible=f"{self.count} > 0")

    def block(self, texts, heading=True):
        """The card under its title and count."""
        words = self.words(texts)
        top = [stretch(P(f"lblRel{self.number}", self.title, "Subheading"))] if heading else []
        if self.edit:
            name = child(P(f"lblRel{self.number}", self.title, "Subheading") if heading else words, 1, "Center")
            top, words = [stretch(H(f"conTopRel{self.number}", [name, self.add(texts)], 12, h=kit.CONTROL + 4, pad=BORDER))], words if heading else None
        block = stretch(fit(V(f"conBlockRel{self.number}", [*top, *([words] if words else []), self.card(texts)], 8, pad=BORDER)))
        return set_props(block, Visible=self.allowed) if self.allowed else block


# ---------------------------------------------------------------- delete

def _delete_layers(e, related, leave, texts):
    """The question before deleting, or the reason why the record cannot be deleted yet."""
    missing, close = f"IsBlank({e.record()}.ID)", e.close_delete()
    opened = f"{e.var('Delete')} && !{missing}"     # someone else deleted it: the page says so, without a question
    name = "With({recordName: " + e.title.display(OPEN) + "}, " + pb.ellipsis("recordName", "80")[1:] + ")"
    action, shown, layers = e.remove(leave), opened, []
    if related:
        linked = " + ".join(r.blocking for r in related)
        shown = f"{opened} && {linked} = 0"
        title, body = texts["linked"]
        def part(r):
            """What the reason says of one list: how many rows, or only that there are some when it is closed."""
            told = fx_text(texts["linked_item"], count="rowCount", list=q(r.title))
            if r.allowed:
                told = f"{r.allowed}, {told}, {q(texts['linked_closed'])}"
            told = f'With({{rowCount: {r.count}}}, If(rowCount = 0, "", {told}))'
            return f"If({r.later}, {fx_text(texts['linked_unread'], list=q(r.title))}, {told})" if r.later else told

        filled = f"Filter([{', '.join(map(part, related))}], !IsBlank(Value))"
        if sum(bool(r.allowed) for r in related) > 1:
            filled = f"Distinct({filled}, Value)"       # several closed lists are told once
        links = f'Concat({filled}, Value, ", ")'
        # Rows may arrive while the question is open, so the count is made again before the write.
        action = f"If({linked} > 0, {kit.toast('error', q(title))}, {action})"
        done = kit.button("btnLinkedDone", texts["close"], close, "outline", base.button_width(texts["close"], 104, False))
        card = kit.dialog_card("LinkedCard", [
            base.wrap_title(kit.dialog_head("Linked", title, "", close)),
            stretch(P("lblLinked", "=" + fx_text(body, name=name, links=links), "Secondary")), child(done, 0, "End")], 440)
        layers.append(kit.layer("LinkedRows", f"{opened} && {linked} > 0", [card], True, close))
    action = f"If({missing}, {close}, {action})"       # also for a second click, after the first one deleted it
    ask = alert_dialog("Ask", shown, q(e.texts["delete_title"]),
                       fx_text(texts["delete_record"], name=name, note=q(e.texts["delete_body"])),
                       e.texts["delete"].replace('"', '""'), action, close)
    for node in base.walk(ask):
        if node["name"] == "btnAskConfirm":
            set_props(node, DisplayMode=WRITE_MODE)
        elif node["name"] == "btnAskCancel":
            set_props(node, Text=q(e.texts["cancel"]))
    return [ask, *layers]


# ---------------------------------------------------------------- layouts

class _Context:
    """What a layout needs: the entity, its status when the heading or the side card tells it, and the rest by section."""

    def __init__(self, e, related, form, texts):
        self.e, self.related, self.form, self.texts = e, related, form, texts
        self.status = e.status if e.status not in (e.title, e.subtitle) else None
        told = {f.name for f in (e.title, e.subtitle, e.status) if f}
        self.sections = self.without(lambda f: f.name in told)
        if not self.sections and not related:       # nothing else to read: the heading's fields, with their labels
            self.sections = self.without(lambda f: f is self.status)

    def without(self, skip):
        left = [(title, [f for f in fields if not skip(f)]) for title, fields in self.e.sections()]
        return [(title, fields) for title, fields in left if fields]

    def heading(self, status=True, **kw):
        return _heading(self.e, self.status if status else None, self.form, self.texts, **kw)


def _single(ctx):
    """A document: every section under a rule, its name at the left and its fields, one per line, at the right."""
    out = [ctx.heading()]
    for i, (title, fields) in enumerate(ctx.sections, 1):
        name = child(P(f"lblSection{i}", title, "Subheading"), 0, w=f"If({MEDIUM}, Parent.Width, 208)")
        lines = []
        for n, item in enumerate(fields):
            lines += [rule(f"rctRow{i}x{n}")] if n else []
            lines.append(_line(item))
        body = child(fit(V(f"conLines{i}", lines, 0)), f"If({MEDIUM}, 0, 1)")
        for node in (name, body):
            set_props(node, AlignInContainer=f"If({MEDIUM}, AlignInContainer.Stretch, AlignInContainer.Start)")
        a, b = height_of(name), height_of(body)
        # The name starts at the first line of text, 12 px inside the row of its field.
        set_props(name, PaddingTop=f"If({MEDIUM}, 0, 12)")
        row = pb.auto(f"conSection{i}", [name, body],
                      f"=If({MEDIUM}, LayoutDirection.Vertical, LayoutDirection.Horizontal)", f"If({MEDIUM}, 4, 32)",
                      h=f"If({MEDIUM}, {a} + {b} + 4, Max({a}, {b}))", align="Start")
        out.append(stretch(fit(V(f"conPart{i}", [rule(f"rctSection{i}"), stretch(row)], 12))))
    return [*out, *(r.block(ctx.texts) for r in ctx.related)]


def _tabs(ctx):
    """One part at a time. With a single part there is nothing to choose, so it shows without tabs."""
    names = [*(title for title, _ in ctx.sections), *(r.title for r in ctx.related)]
    if len(set(names)) != len(names):
        raise ValueError(f"two tabs have the same name: {names}; change a section or the title of a related list")
    state = ctx.e.var("Id")[:-2] + "Tab"
    closing = [r for r in ctx.related if r.allowed]         # their tabs exist only for who can see the rows
    first = q(names[0])
    if not ctx.sections and closing:                        # the first list that is open
        cases = [(r.allowed, q(r.title)) for r in ctx.related]
        last = next((i for i, (rule, _) in enumerate(cases) if not rule), len(cases) - 1)
        first = cases[last][1]
        if last:
            first = f"If({', '.join(f'{rule}, {name}' for rule, name in cases[:last])}, {first})"

    def current_tab(own=None):
        """The name of the open tab. A tab that closed while it was open no longer counts; own is a list that checks its
        condition by itself."""
        kept = "".join(f" && !({state}.Name = {q(r.title)} && {base.negate(r.allowed)})" for r in closing if r is not own)
        return f"If({state}.Row = {ctx.e.var('Id')}{kept}, {state}.Name, {first})"

    current = current_tab()
    parts = []
    for i, (title, fields) in enumerate(ctx.sections, 1):
        parts.append(stretch(fit(card_props(V(f"conTab{i}", _grid(i, fields, 3), 24, pad=(24, 24, 24, 24))))))
    parts += [r.block(ctx.texts, heading=False) for r in ctx.related]
    if len(parts) == 1:
        # A related list alone still needs its name.
        return [ctx.heading(), *(parts if ctx.sections else [ctx.related[0].block(ctx.texts)])]
    bar = tab_bar("Tabs", [name.replace('"', '""') for name in names], current,
                  lambda name: f'Set({state}, {{Row: {ctx.e.var("Id")}, Name: "{name}"}})',
                  open_text=ctx.texts["open_tab"])
    for i, (name, part) in enumerate(zip(names, parts)):
        button = next(n for n in base.walk(bar) if n["name"] == f"btnTabs{i}")
        set_props(button, Text=q(name))
        rows = next((r for r in closing if r.title == name), None)
        here = f"{current_tab(rows)} = {q(name)}"
        set_props(part, Visible=both(rows.allowed, here) if rows else here)
        if rows:
            set_props(next(n for n in bar["children"] if n["name"] == f"conTabs{i}"), Visible=rows.allowed)
    top = stretch(fit(V("conTabBar", [bar, rule("rctTabs")], 0)))
    always = len(names) - len(closing)
    if not always or always == 1 and ctx.sections:          # one part left, and it needs no name: no tabs
        set_props(top, Visible=" || ".join(r.allowed for r in closing))
    return [ctx.heading(), top, *parts]


def _panel(ctx):
    """What the record says at the left; where it stands (status, people, dates) in a card at the right. The related
    lists go under both, so on a phone the card comes before a long list."""
    e, told = ctx.e, {f.name for f in (ctx.e.title, ctx.e.subtitle) if f}
    side = [f for f in e.fields if f is ctx.status] + [
        f for kind in SIDE for f in e.fields if f.kind == kind and f.name not in told]
    names = told | {f.name for f in side}
    main = ctx.without(lambda f: f.name in names)
    lists = [r.block(ctx.texts) for r in ctx.related]
    if not side:                                # no side card: the content takes the page
        return [ctx.heading(), *(_part(i, *section) for i, section in enumerate(ctx.sections, 1)),
                *lists]
    if not main:                                # only the side facts: one card as wide as the page
        facts = _grid("Facts", side, 3)
        return [ctx.heading(status=False), stretch(fit(card_props(V("conFacts", facts, 24, pad=(24, 24, 24, 24))))), *lists]

    left = [_part(i, title, fields) for i, (title, fields) in enumerate(main, 1)]
    column = child(fit(V("conMain", left, 32)), f"If({STACKED}, 0, 1)")
    facts = []
    for n, item in enumerate(side):
        cell, line = stretch(_cell(item)), rule(f"rctSide{n}")
        if item is ctx.status:      # stacked, the heading tells it
            for node in (cell, line):
                set_props(node, Visible=f"!({STACKED})")
        facts += [cell, line]
    facts.pop()
    card = child(fit(card_props(V("conSide", facts, 16, pad=(20, 20, 20, 20)))), 0,
                 w=f"If({STACKED}, Parent.Width, {SIDE_W})")
    if side == [ctx.status]:
        set_props(card, Visible=f"!({STACKED})")
    for node in (column, card):
        set_props(node, AlignInContainer=f"If({STACKED}, AlignInContainer.Stretch, AlignInContainer.Start)")
    a, b = height_of(column), height_of(card)
    stacked = a if side == [ctx.status] else f"{a} + {b} + 32"
    return [ctx.heading(only_phone=True), rule("rctHeading"), stretch(pb.auto(
        "conColumns", [column, card], f"=If({STACKED}, LayoutDirection.Vertical, LayoutDirection.Horizontal)",
        f"If({STACKED}, 32, 40)", h=f"If({STACKED}, {stacked}, Max({a}, {b})) + 4", align="Start", pad=BORDER)), *lists]


def _part(i, title, fields):
    """A section on the page, without a box: its name and two columns of fields."""
    return stretch(fit(V(f"conSection{i}", [stretch(P(f"lblSection{i}", title, "Subheading")), *_grid(i, fields, 2)], 20)))


LAYOUTS = {"single": (_single, 960), "tabs": (_tabs, 1120), "panel": (_panel, 1200)}      # width of the page

# ---------------------------------------------------------------- dialog

def open_view(entity, record):
    """Show a record ("ThisItem") in detail_dialog."""
    return f"Set({entity.var('Id')}, {record}.ID); Set({entity.var('View')}, true)"


def close_view(entity):
    """Close detail_dialog and its question. The screens that hold it run this in OnVisible."""
    return f"Set({entity.var('View')}, false); {entity.close_delete()}"


def detail_dialog(entity, *, form="screen", texts=None):
    """A record, read only, in a modal over its list: for a short one without related rows, which would leave a screen of
    its own almost empty. One node for the layers of the screen; list_screen(detail="modal") adds it by itself.

    entity   the result of entity()
    form     where the record is edited: "screen" (scr<Key>Form), "modal" (form_dialog on this screen) or None
    texts    replacements for TEXTS and for the texts of the entity, by key

    open_view(entity, "ThisItem") opens it. The screen runs close_view(entity) in OnVisible.
    """
    if form not in ("screen", "modal", None):
        raise ValueError('form must be "screen", "modal" or None')
    if not isinstance(entity, Entity):
        raise ValueError(f"entity must be the result of entity(), not {entity!r}")
    base.check_state()
    texts = base.merge_texts({**TEXTS, **entity.texts}, texts)
    e = entity.with_texts({key: texts[key] for key in entity.texts})
    ctx, close = _Context(e, [], form, texts), close_view(e)
    subtitle = "=" + _told(e.subtitle) if e.subtitle and e.subtitle is not e.title else ""
    head = base.wrap_title(kit.dialog_head("ViewHead", "=" + e.title.display(OPEN), subtitle, close))
    parts = [child(base.choice_badge(ctx.status, 0, 0, "Parent.Width", OPEN), 0, "Start")] if ctx.status else []
    for i, (title, fields) in enumerate(ctx.sections, 1):
        name = [stretch(P(f"lblSection{i}", title, "Subheading"))] if len(ctx.sections) > 1 else []
        parts += [rule(f"rctSection{i}"), stretch(fit(V(f"conSection{i}", [*name, *_grid(i, fields, 2)], 16)))]
    body = set_props(child(fit(V("conViewBody", parts, 20, pad=BORDER)), 1, "Stretch"), LayoutOverflowY="LayoutOverflow.Scroll")

    delete, edit = e.texts["delete"], texts["edit_action"]
    erase = icon_button("Delete", "Del", delete, e.open_delete(OPEN), "dangerOutline", base.button_width(delete, 112))
    red = TONES["danger"][0]
    set_props(next(n for n in base.walk(erase) if n["name"] == "btnDelete"), Color=red, HoverColor=red, PressedColor=red)
    buttons, can = [(erase, e.can_delete)], [e.can_delete]
    if form:
        change = icon_button("Edit", "EditInk", edit, f"Set({e.var('View')}, false); {e.open_edit(OPEN, form)}", "outline",
                             base.button_width(edit, 104))
        buttons.append((change, e.can_edit))
        can.append(e.can_edit)
    for node, rule_ in buttons:
        base.cap_button(node, f"(Parent.Width - 40) / {len(buttons)}")
        set_props(child(node, 0, "Center"), Visible=rule_)
    actions = H("conViewActions", [node for node, _ in buttons], 8, h=56, pad=(10, 16, 10, 16), justify="End")
    set_props(child(actions, 0, "Stretch"), Fill="varTheme.Color.Soft")
    actions["props"].update(pb.radius("varTheme.Radius.M"))

    done = kit.button("btnViewReturn", texts["close"], close, "outline", base.button_width(texts["close"], 104, False))
    gone = base.empty_state(f"IsBlank({OPEN}.ID)", q(e.texts["missing"]), q(texts["missing_info"]), art="search", action=done)
    here = "!conEmpty.Visible"
    set_props(body, Visible=here)
    set_props(actions, Visible=both(" || ".join(f"({c})" for c in can), here))
    card = kit.dialog_card("ViewCard", [head, body, actions, gone], kit.DIALOG_W)
    set_props(card, LayoutOverflowY="LayoutOverflow.Hide")      # the fields scroll; the title and the buttons stay
    layers = _delete_layers(e, [], close, texts)
    _bind(e, [card, *layers])
    root = kit.layer("View", e.var("View"), [card, *layers], True, close)
    base.kit_texts([root], texts)
    own_names = importlib.import_module("tpl_form")._own_names
    return base.mark([own_names(root, e.key, "View")], "detail")[0]


ABOUT = dict(
    purpose="one record, read only, on its own screen or in a dialog (detail_dialog), with the way to edit or delete it",
    layouts=tuple(LAYOUTS),
    example="""
        detail_screen(
            orders, layout="panel",      # orders and lines = entity(...); PedidoID is a record field of lines
            related=[dict(entity=lines, field="PedidoID", title="Entregas")],
            roles=[("Lector", "Consulta"), ("Editor", "Operaciones"), ("Admin", "Administración")])
    """)


def detail_screen(entity, *, layout="single", related=(), form="screen", allowed="hasAccess", back=None,
                  exit="Navigate(scrWelcome)", nav=None, roles, texts=None):
    """The screen of one record (scr<Key>Detail), which the list opens with var<Key>Id.

    entity   the result of entity(); its sections group the fields
    layout   "single" (a document in one column), "tabs" (a tab per section and per related list; without tabs when
             there is only one) or "panel" (main column plus a side card with status, people and dates)
    related  lists of rows that belong to the record, read only: dict(entity=lines, field="PedidoID", title="Entregas").
             field is the record field of lines that points to this entity, or a number field with its ID. While it has rows in any of these lists
             the record cannot be deleted, so name every collection that points to it. Optional in each dict:
             allowed, a condition like the one below: who does not meet it sees neither the rows nor their number, and
             the delete stays blocked; columns, up to 6 field names in order (the title leads when it is not there), to
             leave out what repeats the record; edit=True, to add, change and delete the rows here, in a dialog that stays
             open for the next one (the lines of an order); total, a number field added up under the table, by default the
             last calculated one of editable rows; blocking, the related lists that block the delete of one of these rows
    form     where the record is edited: "screen" (scr<Key>Form), "modal" (form_dialog on this screen) or None
    allowed  who opens the screen: a condition, everyone with access by default. Use the one of the list, such as
             "opensOrders" with app_state(formulas={"opensOrders": screen_access("Pedidos")})
    back     the formula that leaves the screen, also after deleting; the default is the list, Navigate(scr<Key>List)
    nav      the menu of the app, navigation([...]), the same one of the list
    exit     the formula of "Salir de la app" in the profile menu; an app without scrWelcome passes its own
    roles    [("Lector", label), ("Editor", label), ("Admin", label)]; only the labels are shown
    texts    replacements for TEXTS and for the texts of the entity, by key; with form="modal" also for tpl_form.TEXTS
    """
    if layout not in LAYOUTS:
        raise ValueError(f"layout must be one of {sorted(LAYOUTS)}")
    if form not in ("screen", "modal", None):
        raise ValueError('form must be "screen", "modal" or None')
    if not isinstance(entity, Entity):
        raise ValueError(f"entity must be the result of entity(), not {entity!r}")
    check_condition("allowed", allowed)
    base.check_roles(roles)
    dialog = importlib.import_module("tpl_form") if form == "modal" else None
    given, own = dict(texts or {}), {**TEXTS, **entity.texts}
    inner = {key: value for key, value in given.items() if dialog and key in dialog.TEXTS}
    texts = base.merge_texts(own, {key: value for key, value in given.items() if key in own or key not in inner})
    e = entity.with_texts({key: texts[key] for key in entity.texts})
    lists = [_Related(e, i, item) for i, item in enumerate(related, 1)]
    leave = back or f"Navigate({e.screen('List')})"

    draw, width = LAYOUTS[layout]
    parts = draw(_Context(e, lists, form, texts))
    for part in parts:
        shown, here = part["props"].get("Visible", "")[1:], "!conEmpty.Visible"
        set_props(part, Visible=both(shown, here) if shown else here)
    out = kit.button("btnMissing", texts["return"], leave, "outline", base.button_width(texts["return"], 104, False))
    gone = card_props(base.empty_state(f"IsBlank({OPEN}.ID)", q(e.texts["missing"]), q(texts["missing_info"]), art="search",
                                       action=out))
    sections = [child(part, 0, "Center", w=_column(width)) for part in (*parts, gone)]
    layers = _delete_layers(e, lists, leave, texts)
    _bind(e, [*sections, *layers])
    written = [r for r in lists if r.edit]
    if len({r.entity.key for r in written}) < len(written):
        raise ValueError("related: the same rows can be edited in one list only")
    reads = base.entry_reads(e, texts, allowed, [r.entity for r in lists],
                             [p for r in written for p in (*base.parents_of(r.entity), *(one["entity"] for one in r.inner)) if p.key != e.key], notice=False)
    on_visible = [*([reads] if reads else []), e.close_delete(), *(step for r in written for step in r.closing())]
    layers += [r.dialog() for r in written]
    if dialog:
        layers.append(dialog.form_dialog(e, texts=inner))
        on_visible.append(dialog.close_dialog(e))
    return base.shell(e.screen("Detail"), e.key + "Detail", template="detail", back=leave, roles=roles,
                      texts={**texts, "return": texts["home"]}, sections=sections, allowed=allowed, layers=layers,
                      gap=24, exit=exit, on_visible="; ".join(on_visible), nav=nav, active=e.key + "List",
                      column=_column(width))
