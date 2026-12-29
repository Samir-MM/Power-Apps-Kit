"""Create and edit template: one form for new and existing records of an entity, as a screen or as a dialog.

    page    sections as cards, two fields per row on wide screens
    steps   one section at a time, with progress; each step is checked before the next one opens

form_dialog is the same form in a modal, for the screens that open it with entity.open_new("modal"). The record is
var<Key>Id (blank when creating). Every way out asks first when something changed: lblUnsaved holds that answer, and
var<Key>Leave opens the question. On the screen var<Key>Exit tells which way out asked: back or the exit of the menu.
"""
import re

import app_kit as kit
import pa_build as pb
import tpl_base as base
import tpl_detail
from app_kit import H, P, T, V, alert_dialog, card_props, child, fit, height_of, icon_button, layer, rule
from tpl_base import both, fx_text, negate, q, set_props, stretch
from tpl_entity import _OPEN as OPEN, TONES, WRITE_MODE, Entity, check_condition

ICONS = {}      # every icon it uses is already in app_kit.ICONS

# The texts of the entity (tpl_entity.default_texts) are accepted too: new, edit, save, missing, no_edit...
TEXTS = {
    **base.TEXTS,
    "save_edit": "Guardar cambios",
    "save_short": "Guardar",          # where the other two do not fit in the footer
    "missing_info": "Es posible que otra persona lo haya eliminado.",
    "unsaved": "Cambios sin guardar",
    "fix": "Revisa los campos marcados en rojo.",
    "leave": ("¿Salir sin guardar?", "Perderás los cambios que hiciste en este formulario."),
    "leave_confirm": "Salir sin guardar",
    "leave_cancel": "Seguir editando",
    "step": "Paso {step} de {total}",
    "next": "Siguiente",
    "previous": "Atrás",
    "save_again": "Guardar y agregar más",      # only with again=True
    # Only with delete=True: the words of the detail.
    **{key: tpl_detail.TEXTS[key] for key in ("delete_record", "linked", "linked_item", "linked_unread", "linked_closed")},
}

NARROW = "App.Width < 760"                # one field per row
STACKED = kit.NARROW                      # the footer buttons go one under the other
COLUMN = f"Min(880, Parent.Width - 2 * {base.GUTTER})"     # the form keeps a readable width on a large screen


# ---------------------------------------------------------------- state and formulas

def _leave_var(e):
    return f"var{e.key}Leave"


def _saved_var(e):
    return f"var{e.key}Saved"


def close_dialog(entity):
    """Close the dialog and its question, without asking. The screens that hold form_dialog run it in OnVisible."""
    return f"{entity.close()}; Set({_leave_var(entity)}, false)"


def _prepare(entity, texts):
    """(entity, texts) with the replacements applied to the texts of the template and of the entity."""
    if not isinstance(entity, Entity):
        raise ValueError(f"entity must be the result of entity(), not {entity!r}")
    base.check_state()
    merged = base.merge_texts({**TEXTS, **entity.texts}, texts)
    return entity.with_texts({key: merged[key] for key in entity.texts}), merged


def _by_mode(e, new, edit):
    return f"=If(IsBlank({e.var('Id')}), {q(new)}, {q(edit)})"


def _missing(e):
    return f"!IsBlank({e.var('Id')}) && IsBlank({e.record()}.ID)"


def _changed(f):
    """True when the input differs from what it started with. A blank and an empty text are the same, and a dropdown
    that holds nothing has not changed."""
    start, typed = f.default(OPEN), f.typed()
    if f.kind in ("choice", "person", "record"):
        return f"With({{startValue: {start}}}, Coalesce({typed}, startValue) <> startValue)"
    if f.kind in ("date", "bool"):
        return f"{typed} <> {start}"
    return f'Coalesce({typed}, "") <> ' + (f'Coalesce({start}, "")' if f.kind == "number" else start)


def _dirty(e):
    """True with changes that can still be saved: a record that no longer exists has nothing to lose."""
    changes = " || ".join(_changed(f) for f in e.fields if f.typable)
    return f"With({{{OPEN}: {e.record()}}}, (IsBlank({e.var('Id')}) || !IsBlank({OPEN}.ID)) && ({changes}))"


def _next(e, sections):
    """Open the next step when the current one can be saved."""
    step, tried = e.var("Step"), e.var("Tried")
    rules = ", ".join(f"{i}, {e._invalid(fields)}" for i, (_, fields) in enumerate(sections[:-1], 1))
    go = f"If(Switch({step}, {rules}, false), Set({tried}, true), Set({tried}, false); Set({step}, {step} + 1))"
    return f"With({{{OPEN}: {e.record()}}}, {go})" if OPEN in go else go


def _save(e, after, sections=()):
    """entity.save. With steps, a save that finds a problem also opens the first step that has one."""
    save = e.save(after)
    rules = [(i, rule) for i, rule in enumerate((e._invalid(fields) for _, fields in sections), 1) if rule != "false"]
    if rules:
        failed = f"Set({e.var('Tried')}, true)"
        if save.count(failed) != 1:
            raise ValueError("entity.save no longer marks the failed attempt once; review tpl_form._save")
        found = ", ".join(f"{rule}, {i}" for i, rule in rules)
        save = save.replace(failed, f"{failed}; Set({e.var('Step')}, If({found}, {len(sections)}))")
    return save


# ---------------------------------------------------------------- fields

def _rows(name, controls, wide=True):
    """The controls of a section as rows: two short fields side by side, a long one alone. wide=False keeps one column.
    controls is [(field, node)]."""
    rows, waiting = [], []

    def flush():
        if not waiting:
            return
        first, second = waiting[0], waiting[1] if len(waiting) > 1 else None
        row = f"{name}x{len(rows) + 1}"
        gap = child(pb.manual("conGap" + row, [], w=1, h=1), 1)
        for node in waiting:
            child(node, f"If({NARROW}, 0, 1)")
            set_props(node, AlignInContainer=f"If({NARROW}, AlignInContainer.Stretch, AlignInContainer.Start)")
        heights = [height_of(node) for node in waiting]
        high = f"If({NARROW}, {' + '.join(heights)} + 20, Max({', '.join(heights)}))" if second else heights[0]
        kids = [first, second or set_props(gap, Visible=f"!({NARROW})")]
        rows.append(stretch(pb.auto("conRow" + row, kids, f"=If({NARROW}, LayoutDirection.Vertical, "
                                    "LayoutDirection.Horizontal)", f"If({NARROW}, 20, 24)", h=high, align="Start")))
        waiting.clear()

    for item, node in controls:
        if wide and item.kind != "long":
            waiting.append(node)
            if len(waiting) == 2:
                flush()
        else:
            flush()
            rows.append(stretch(node))
    flush()
    return rows


def _section(i, title, controls, note=None, wide=True):
    """Heading, note of the required fields and rows of one section."""
    heading = [T(f"lblSection{i}", title, "Subheading")] if title else []
    if note:
        heading.append(P(f"lblNote{i}", note, "Caption"))
    head = [stretch(fit(V(f"conHead{i}", heading, 4)))] if heading else []
    return [*head, *_rows(i, controls, wide)]


def _controls(sections):
    """[(title, [(field, node)])] and the error texts of each section, by name."""
    built = [(title, [(f, f.control()) for f in fields]) for title, fields in sections]
    # A field with rules is label, input and error text.
    errors = [[node["children"][2]["name"] for f, node in controls if f.has_rules] for _, controls in built]
    return built, errors


def _required(fields):
    return any(f.required for f in fields)


# ---------------------------------------------------------------- footer, summary and question

def _summary(texts, errors, step=None):
    """The line that says there is something to fix, for a form longer than the screen. None without rules."""
    groups = [(i, " || ".join(f"{name}.Visible" for name in names)) for i, names in enumerate(errors, 1) if names]
    if not groups:
        return None
    shown = " || ".join(f"({step} = {i} && ({found}))" if step else found for i, found in groups)
    return set_props(P("lblFix", texts["fix"], "Label"), Visible=shown, Color=TONES["danger"][0])


def _page_width(app):
    """COLUMN in px at an App.Width."""
    return min(880, app - 2 * max(16, min(32, int(app * 0.025))))


def _save_size(texts, room, taken):
    """(condition to write the short text or None, width of the button). room gives the width of the footer at an
    App.Width and taken what the paddings, the unsaved mark and the other buttons use when they share its line."""
    long = max(base.button_width(texts[key], 96) for key in ("save", "save_edit"))
    short = base.button_width(texts["save_short"], 96)
    fits = next((app for app in range(640, 1441) if room(app) - taken >= long), None)      # 640 is where it unstacks
    if fits is None:
        return "true", short
    if fits > 640:
        return f"App.Width < {fits}", f"If(App.Width < {fits}, {short}, {long})"
    # Stacked, the button is as wide as the row; 320 px is the narrowest phone.
    return (None if long <= room(320) - 32 else STACKED), long


def _footer(e, texts, leave, save, room, following=None, again=None):
    """Unsaved mark, cancel and save. room is the width of the row in px at an App.Width. following is the action of the
    next step: it adds the step buttons. again is the save that leaves the form open for one more record."""
    row = kit.form_actions(texts["cancel"], leave, _by_mode(e, texts["save"], texts["save_edit"]), save)
    cancel, done = row["children"]
    previous = base.button_width(texts["previous"], 88, False)
    taken = (32 + 16 + int(cancel["props"]["Width"][1:]) + int(kit.text_width(texts["unsaved"], 12)) + 9
             + (previous + 8 if following else 0))
    more = base.button_width(texts["save_again"], 120, False)
    taken += more + 8 if again else 0
    short, width = _save_size(texts, room, taken)
    set_props(done, Width=width)
    if short:
        label, full = q(texts["save_short"]), _by_mode(e, texts["save"], texts["save_edit"])[1:]
        set_props(done["children"][0], Text=label if short == "true" else f"If({short}, {label}, {full})", Tooltip=full)
    set_props(next(n for n in done["children"] if n["name"] == "btnSave"), DisplayMode=WRITE_MODE)
    mark = set_props(T("lblUnsaved", texts["unsaved"], "Caption"), Visible=_dirty(e))
    buttons, extra = [cancel, done], ""
    if following:
        step, last = e.var("Step"), len(e.sections())
        back = kit.button("btnPrevious", texts["previous"], f"Set({e.var('Tried')}, false); Set({step}, {step} - 1)",
                          "outline", previous)
        ahead = icon_button("Next", "ArrowWhite", texts["next"], following, "primary",
                            base.button_width(texts["next"], 124), right=True)
        set_props(back, Visible=f"{step} > 1")
        set_props(ahead, Visible=f"{step} < {last}")
        set_props(done, Visible=f"{step} = {last}")
        buttons, extra = [cancel, back, ahead, done], f" + If({step} > 1, 44, 0)"
    if again:
        creating = f"IsBlank({e.var('Id')})"
        keep = kit.button("btnSaveAgain", texts["save_again"], again, "outline", more)
        set_props(next(n for n in base.walk(keep) if n["name"] == "btnSaveAgain"), DisplayMode=WRITE_MODE)
        set_props(keep, Visible=creating)
        buttons, extra = [cancel, keep, done], f" + If({creating}, 44, 0)"
    for node in buttons:
        set_props(child(node), AlignInContainer=f"If({STACKED}, AlignInContainer.Stretch, AlignInContainer.Center)")
    child(mark, f"If({STACKED}, 0, 1)")
    # Stretch gives it a width when stacked: without one Studio uses its default and cuts the text.
    set_props(mark, AlignInContainer=f"If({STACKED}, AlignInContainer.Stretch, AlignInContainer.Center)")
    row["children"] = [mark, *buttons]
    # Stacked: two buttons of 36 px, their gap and the padding, plus the mark and the third button when they show.
    set_props(row, LayoutDirection=f"If({STACKED}, LayoutDirection.Vertical, LayoutDirection.Horizontal)",
              Height=f"If({STACKED}, 104 + If(lblUnsaved.Visible, lblUnsaved.Height + 8, 0){extra}, 60)")
    row["props"].update(pb.radius("varTheme.Radius.M"))
    return row


def _question(e, texts, leave):
    """Asks before losing changes. leave is what happens when the person accepts."""
    stay, (title, body) = f"Set({_leave_var(e)}, false)", texts["leave"]
    ask = alert_dialog("Leave", _leave_var(e), q(title), q(body), texts["leave_confirm"].replace('"', '""'),
                       f"{stay}; {leave}", stay)
    for node in base.walk(ask):
        if node["name"] == "btnLeaveCancel":
            set_props(node, Text=q(texts["leave_cancel"]))
    return ask


# ---------------------------------------------------------------- delete, for an entity without a detail

def _delete_button(e, name):
    """The button that asks, for who can delete a record that exists. Returns (button, when it shows)."""
    label = e.texts["delete"]
    button = icon_button(name, "Del", label, e.open_delete(e.record()), "dangerOutline", base.button_width(label, 112))
    red = TONES["danger"][0]        # as in the detail
    set_props(next(n for n in base.walk(button) if n["name"] == "btn" + name), Color=red, HoverColor=red, PressedColor=red)
    return button, both(e.can_delete, f"!IsBlank({e.var('Id')})")


def _delete_layers(e, delete, related, leave, texts):
    """The question of the detail and its reason for a record with related rows. None without delete."""
    if not delete:
        if related:
            raise ValueError("related blocks the delete: pass delete=True too")
        return []
    lists = [tpl_detail._Related(e, i, item) for i, item in enumerate(related, 1)]
    layers = tpl_detail._bind(e, tpl_detail._delete_layers(e, lists, leave, texts))
    confirm = next(n for root in layers for n in base.walk(root) if n["name"] == "btnAskConfirm")
    # The first click closes the question, so a second one does not run leave again.
    set_props(confirm, OnSelect=f"If({e.var('Delete')}, {confirm['props']['OnSelect'][1:]})")
    return layers


# ---------------------------------------------------------------- screen

def _progress(e, texts, sections):
    """Where the person is: a line of text and one bar per step, with its name on wide screens."""
    step = e.var("Step")
    bars = []
    for i, (title, _) in enumerate(sections, 1):
        bar = set_props(pb.rect(f"rctStep{i}", None, None, None, 4, "#E5E5E5"),
                        Fill=f"If({step} >= {i}, varTheme.Color.Primary.Base, varTheme.Color.BorderStrong)")
        name = base.clip(T(f"lblStep{i}", "", "Secondary"), q(title), 7.6)
        set_props(name, Visible=f"!({NARROW})", Color=f"If({step} = {i}, varTheme.Color.Ink, varTheme.Color.Muted)")
        bars.append(child(fit(V(f"conStep{i}", [child(bar, 0, "Stretch"), stretch(name)], 8)), 1, "Start"))
    line = stretch(H("conStepBars", bars, 8, h=height_of(bars[0]), align="Start"))
    where = T("lblStep", "=" + fx_text(texts["step"], step=step, total=str(len(sections))), "Caption")
    return fit(V("conSteps", [where, line], 8))


def _page(e, texts, leave, after):
    built, errors = _controls(e.sections())
    cards = []
    for i, (title, controls) in enumerate(built, 1):
        note = texts["required_note"] if i == 1 and _required(e.fields) else None
        cards.append(fit(card_props(V(f"conSection{i}", _section(i, title, controls, note), 20, pad=(24, 24, 24, 24)))))
    return [*cards, _summary(texts, errors), _footer(e, texts, leave, _save(e, after), _page_width)]


def _steps(e, texts, leave, after):
    sections, step = e.sections(), e.var("Step")
    if len(sections) < 2:
        raise ValueError(f"entity {e.key}: the steps layout needs fields in at least two sections")
    built, errors = _controls(sections)
    cards = []
    for i, (title, controls) in enumerate(built, 1):
        note = texts["required_note"] if _required(sections[i - 1][1]) else None
        card = fit(card_props(V(f"conSection{i}", _section(i, title, controls, note), 20, pad=(24, 24, 24, 24))))
        cards.append(set_props(card, Visible=f"{step} = {i}"))
    return [_progress(e, texts, sections), *cards, _summary(texts, errors, step),
            _footer(e, texts, leave, _save(e, after, sections), _page_width, _next(e, sections))]


LAYOUTS = {"page": _page, "steps": _steps}

ABOUT = dict(
    purpose="create and edit a record, on its own screen or in a dialog (form_dialog)",
    layouts=tuple(LAYOUTS),
    example="""
        form_screen(
            orders, layout="page",       # orders = entity(...)
            roles=[("Lector", "Consulta"), ("Editor", "Operaciones"), ("Admin", "Administración")])
    """)


def form_screen(entity, *, layout="page", delete=False, related=(), allowed="hasAccess", back=None,
                exit="Navigate(scrWelcome)", roles, texts=None):
    """The screen that creates and edits a record (scr<Key>Form). entity.open_new() and open_edit(record) open it.

    entity   the result of entity(); its sections group the fields
    layout   "page" (one card per section) or "steps" (one section at a time; needs two sections or more)
    delete   True adds the delete of the detail, for who can delete: for an entity whose list has detail=False
    related  with delete=True, the rows that block it, as in detail_screen
    allowed  who opens the screen: a condition, everyone with access by default. Use the one of the list, such as
             "opensOrders" with app_state(formulas={"opensOrders": screen_access("Pedidos")}). The entity's
             can_edit is asked too
    back     the formula that leaves the screen, also after saving; the default is the previous screen, Back()
    exit     the formula of "Salir de la app" in the profile menu; an app without scrWelcome passes its own
    roles    [("Lector", label), ("Editor", label), ("Admin", label)]; only the labels are shown
    texts    replacements for TEXTS and for the texts of the entity, by key
    """
    if layout not in LAYOUTS:
        raise ValueError(f"layout must be one of {sorted(LAYOUTS)}")
    check_condition("allowed", allowed)
    base.check_roles(roles)
    e, texts = _prepare(entity, texts)
    out, allowed = back or "Back()", both(allowed, e.can_edit)
    leaving = f"var{e.key}Exit"

    def ask(to, leaves_app):
        return f"If({both(allowed, 'lblUnsaved.Visible')}, Set({leaving}, {leaves_app}); Set({_leave_var(e)}, true), {to})"
    leave = ask(out, "false")

    named = [f.display(OPEN) for f in (e.title, e.subtitle) if f]
    dot = ' & " · " & '
    heading = base.title_row(_by_mode(e, e.texts["new"], e.texts["edit"]),
                             f"=With({{{OPEN}: {e.record()}}}, {dot.join(named)})",
                             **dict(zip(("action", "shown"), _delete_button(e, "Delete"))) if delete else {})
    subtitle = next(n for n in base.walk(heading) if n["name"] == "lblSubtitle")
    set_props(subtitle, Visible=f"!IsBlank({e.var('Id')})")
    # A second click on Save, queued while the first one ran, would leave twice: once saved, the button does nothing.
    saved = _saved_var(e)
    parts = [heading, *(part for part in LAYOUTS[layout](e, texts, leave, f"Set({saved}, true); {out}") if part)]
    done = next(n for part in parts for n in base.walk(part) if n["name"] == "btnSave")
    set_props(done, OnSelect=f"If(!{saved}, {done['props']['OnSelect'][1:]})")
    for part in parts:
        shown = part["props"].get("Visible", "")[1:]
        here = "!conEmpty.Visible"
        set_props(part, Visible=both(shown, here) if shown else here)

    leave_missing = kit.button("btnMissing", texts["back"], out, "outline", base.button_width(texts["back"], 104, False))
    gone = card_props(base.empty_state(_missing(e), q(e.texts["missing"]), q(texts["missing_info"]), art="search",
                                       action=leave_missing))
    # The footer is one more card, on the Soft fill that validate.py asks behind a secondary action.
    card_props(next(part for part in parts if part["name"] == "conSaveRow"), fill="varTheme.Color.Soft")
    sections = [child(part, 0, "Center", w=COLUMN) for part in (*parts, gone)]
    reads = base.entry_reads(e, texts, allowed, [r["entity"] for r in related], notice=False)
    return base.shell(
        e.screen("Form"), e.key + "Form", template="form", back=leave, roles=roles, texts=texts, sections=sections,
        allowed=allowed, exit=ask(exit, "true"),
        layers=[_question(e, texts, f"If({leaving}, {exit}, {out})"), *_delete_layers(e, delete, related, out, texts)],
        on_visible=f"{reads + '; ' if reads else ''}Set({saved}, false); Set({e.var('Step')}, 1); Set({e.var('Tried')}, false); "
                   f"Set({_leave_var(e)}, false); {e.close_delete() + '; ' if delete else ''}{e.reset()}")


# ---------------------------------------------------------------- dialog

def _own_names(root, key, word="Dialog"):
    """Put the entity's key in every name, so two dialogs, or a dialog and its screen, never share one. word tells the
    dialogs of one entity apart."""
    names = {}
    for node in base.walk(root):
        prefix, rest = re.match(r"([a-z]+)(\w*)", node["name"]).groups()
        if not re.match(rf"{key}(Field|Error)", rest):
            names[node["name"]] = f"{prefix}{key}{'' if rest.startswith(word) else word}{rest}"
    pattern = re.compile(r"\b(" + "|".join(sorted(names, key=len, reverse=True)) + r")\b")
    for node in base.walk(root):
        node["name"] = names.get(node["name"], node["name"])
        for prop, value in node["props"].items():
            # Only references change: a quoted text may hold the same word.
            node["props"][prop] = "".join(part if part.startswith('"') else pattern.sub(lambda m: names[m[0]], part)
                                          for part in re.split(r'("(?:[^"]|"")*")', value))
    return root


def form_dialog(entity, *, delete=False, related=(), again=False, texts=None):
    """The same form in a modal: one node for the layers of the screens that open it with entity.open_new("modal") or
    entity.open_edit(record, "modal"). It may be on several screens; the state var<Key>... is one.

    entity   the result of entity()
    delete   True adds the delete of the detail at the end of the fields; list_screen does it with detail=False
    related  with delete=True, the rows that block it, as in detail_screen
    again    True adds "save and add another", for the lines of a record: the form stays open, empty, for the next one
    texts    replacements for TEXTS and for the texts of the entity, by key

    The screen runs close_dialog(entity) in OnVisible, so a dialog left open elsewhere does not appear; with delete, also
    entity.close_delete().
    """
    e, texts = _prepare(entity, texts)
    # A question without its record hides by itself: closing the dialog forgets it, or the next record would ask.
    done = close_dialog(e) + (f"; {e.close_delete()}" if delete else "")
    close = f"If(lblUnsaved.Visible, Set({_leave_var(e)}, true), {done})"
    sections = e.sections()
    built, errors = _controls(sections)
    wide = sum(f.kind != "long" for f in e.fields) > 3      # a short form reads better in one narrow column

    parts = []
    for i, (title, controls) in enumerate(built, 1):
        if i > 1:
            parts.append(rule(f"rctSection{i}"))
        group = V(f"conSection{i}", _section(i, title if len(built) > 1 else None, controls, wide=wide), 20)
        parts.append(stretch(fit(group)))
    if delete:
        erase, can = _delete_button(e, "Erase")
        parts += [set_props(rule("rctErase"), Visible=can), set_props(child(erase, 0, "Start"), Visible=can)]
    body = child(fit(V("conDialogBody", parts, 20)), 1, "Stretch")
    set_props(body, LayoutOverflowY="LayoutOverflow.Scroll")

    denied = negate(e.can_edit)
    leave = kit.button("btnDialogReturn", texts["close"], done, "outline", base.button_width(texts["close"], 104, False))
    state = base.empty_state(
        f"{denied} || ({_missing(e)})", f"If({denied}, {q(e.texts['no_edit'])}, {q(e.texts['missing'])})",
        f"If({denied}, {q(texts['denied'][1])}, {q(texts['missing_info'])})", art="search", action=leave)

    note = texts["required_note"] if _required(e.fields) else ""
    head = base.wrap_title(kit.dialog_head("DialogHead", _by_mode(e, e.texts["new"], e.texts["edit"]), note, close))
    limit = kit.DIALOG_W if wide or again else 520
    following = f"Set({e.var('Id')}, Blank()); Set({e.var('Tried')}, false); {e.reset()}"
    content = [body, _summary(texts, errors),
               _footer(e, texts, close, _save(e, done), lambda app: min(limit, app - 32) - 48,
                       again=_save(e, following) if again else None)]
    for part in filter(None, content):
        shown, here = part["props"].get("Visible", "")[1:], "!conEmpty.Visible"
        set_props(part, Visible=both(shown, here) if shown else here)
    card = kit.dialog_card("DialogCard", [head, *filter(None, content), state], limit)
    set_props(card, LayoutOverflowY="LayoutOverflow.Hide")      # the fields scroll; the title and the buttons stay
    root = layer("Dialog", e.var("Form"), [card, _question(e, texts, done),
                                             *_delete_layers(e, delete, related, close_dialog(e), texts)], True, close)
    base.kit_texts([root], texts)
    return base.mark([_own_names(root, e.key)], "form")[0]
