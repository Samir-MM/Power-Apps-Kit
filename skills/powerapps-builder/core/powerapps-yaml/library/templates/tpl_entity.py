"""Entity model shared by the list, detail and form templates: one definition gives the display texts, inputs, rules,
writes and sample rows of a record type.

    orders = entity(key="Order", collection="colPedidos", singular="pedido", plural="pedidos", gender="m",
                    title="Codigo", status="Estado", fields=[field_def("Codigo", "Código", "text", required=True), ...])
    orders.title.display("ThisItem")   # Power Fx text      orders.save("Back()")   # Power Fx for OnSelect

Every method that returns Power Fx returns it without the leading "=". Methods that return a control give an app_kit
node, so the theme must be registered first (pa_build.app_startup).

State per entity: var<Key>Id (open record, blank when creating), var<Key>Form (dialog open), var<Key>Tried,
var<Key>Delete (confirmation open) and var<Key>Step. Writes also set varSaving: the button that runs save() or
remove() needs DisplayMode = WRITE_MODE.
"""
import math
import re
import sys
import unicodedata
from dataclasses import dataclass, field as _member, replace
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import kit_paths  # noqa: E402,F401  every code folder of the kit on sys.path
import app_kit as kit  # noqa: E402
import tpl_money  # noqa: E402
import tpl_source  # noqa: E402

KINDS = ("text", "long", "number", "date", "choice", "person", "bool", "record")
SEARCHABLE = ("text", "long", "choice", "person", "record")
WRITE_MODE = "If(varSaving, DisplayMode.Disabled, DisplayMode.Edit)"

_COLOR = "varTheme.Color."
# tone -> (text, fill, edge). The red text takes the darker token in Light to stay above 4.5:1 on its soft fill.
TONES = {
    "neutral": (_COLOR + "Muted", _COLOR + "Soft", _COLOR + "Border"),
    "primary": (_COLOR + "Primary.Text", _COLOR + "Primary.Soft", _COLOR + "Primary.Edge"),
    **{tone.lower(): tuple(f"{_COLOR}{tone}.{part}" for part in ("Text", "Fill", "Edge"))
       for tone in ("Info", "Success", "Warning")},
    "danger": (f"If(varDarkMode, {_COLOR}Danger.Base, {_COLOR}Danger.Hover)", _COLOR + "Danger.Soft",
               _COLOR + "DangerPressed"),
}

# Column names Power Fx or the kit already uses.
_RESERVED = {"id", "parent", "self", "thisitem", "thisrecord", "and", "or", "not", "in", "exactin", "as", "true", "false"}
# Words between the key and the field in a control name. A key cannot contain them, so Order + LineCodigo and
# OrderLine + Codigo never give the same name.
_MARKERS = ("field", "error", "chip")
_PREFIX = {"text": "txt", "long": "txt", "number": "txt", "date": "dte", "choice": "drp", "person": "drp", "bool": "tgl",
           "record": "cmb"}
_OPEN = "openRecord"                                  # the open record inside save() and invalid()
_PERSON = 'Nombre & " (" & Correo & ")"'              # one person in the dropdown; the mail keeps it unique
_LOCALE = "[$-en-US]"                                 # names the placeholders of a format, not the output language
_TYPED = {"text": "x", "long": "x", "number": 0, "date": "2000-01-01", "choice": "x", "person": "x", "bool": False,
          "record": 0}


def _lit(text):
    """A Power Fx text literal."""
    return '"' + text.replace('"', '""') + '"'


def _inner(text):
    """Text for the app_kit parameters that add the quotes themselves."""
    return text.replace('"', '""')


def _num(value):
    return format(Decimal(repr(value)), "f")


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_text(value):
    return isinstance(value, str) and bool(value.strip())


def _slug(name):
    """ASCII letters and digits of a column name, for control names."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    plain = re.sub(r"[^A-Za-z0-9]", "", plain)
    return plain[:1].upper() + plain[1:]


def default_texts(singular, plural, gender):
    """Every text the entity shows, in neutral Spanish. {limit} is replaced by the limit of the field and {label} by its
    label. date_format is how a date is written, with d, m and y."""
    male = gender == "m"
    this, one, o = ("este", "un", "o") if male else ("esta", "una", "a")
    name = singular[:1].upper() + singular[1:]
    return {
        "new": f"Nuev{o} {singular}", "edit": f"Editar {singular}", "save": f"Guardar {singular}", "cancel": "Cancelar",
        "delete": "Eliminar", "delete_title": f"¿Eliminar {this} {singular}?",
        "delete_body": "Esta acción no se puede deshacer.",
        "created": f"{name} agregad{o}.", "updated": "Cambios guardados.", "deleted": f"{name} eliminad{o}.",
        "save_failed": "No se pudo guardar. Inténtalo de nuevo.",
        "delete_failed": "No se pudo eliminar. Inténtalo de nuevo.",
        "no_edit": "No tienes permiso para guardar cambios.", "no_delete": f"No tienes permiso para eliminar {this} {singular}.",
        "missing": f"{this.capitalize()} {singular} ya no existe.",
        "search": f"Buscar {singular}", "empty": f"Todavía no hay {plural}", "no_matches": "Sin resultados",
        "count_one": singular, "count_many": plural,
        "section": "Datos generales", "blank": "Sin dato", "yes": "Sí", "no": "No",
        "choose": "Sin seleccionar", "unassigned": "Sin asignar",
        "date_format": "dd/mm/yyyy",
        "required_note": "Los campos con * son obligatorios.", "required_label": "{label}, obligatorio",
        "required": "Completa este campo.",
        "required_date": "Elige una fecha.", "required_choice": "Elige una opción.",
        "required_person": "Elige una persona.", "number": "Escribe un número válido.",
        "minimum": "El valor mínimo es {limit}.", "maximum": "El valor máximo es {limit}.",
        "max_length": "Máximo de caracteres: {limit}.", "unique": f"Ya existe {one} {singular} con este valor.",
    }


def record_list(name, items, start, placeholder, label):
    """Library Combobox for one pick among many rows: it filters while the person types. items is a table {ID, Value} and
    start the row, {ID, Value}, it opens with; an ID of 0 is no row. placeholder is what an empty box shows."""
    box = kit._unplace(kit.lib("Combobox", name)[0])
    box["props"].pop("Width", None)
    box["props"].update({
        "Items": "=" + items, "ItemDisplayText": "=ThisItem.Value", "SelectMultiple": "=false", "IsSearchable": "=true",
        "DefaultSelectedItems": f"=Filter([{start}], ID <> 0)", "InputTextPlaceholder": "=" + placeholder,
        "AccessibleLabel": f'="{label}"', "Height": f"={kit.FIELD}"})
    return kit.child(box, 0, "Stretch")


def check_condition(name, value):
    """A Power Fx condition given as a parameter, checked."""
    if not _is_text(value) or value.startswith("="):
        raise ValueError(f"{name} must be a condition without the leading =")
    return value


# ---------------------------------------------------------------- fields

# What a dialog of two columns holds without turning into a long scroll. validate.py asks about the same number.
MODAL_FIELDS, MODAL_LONG = 14, 2


@dataclass(frozen=True)
class Field:
    """One column of an entity. Build it with field_def; the entity binds its own copy (owner)."""
    name: str
    label: str
    kind: str
    required: bool = False
    unique: bool = False
    max_length: int = None
    minimum: float = None
    maximum: float = None
    options: dict = None          # value -> tone, choice only
    section: str = None
    hint: str = ""
    initial: str = None           # Power Fx literal a new record starts with
    style: object = None          # tpl_money.Style of an amount or a percentage, number only
    calc: str = None              # operation over other number fields, "Cantidad * Precio": nobody types it
    fixed: str = None             # the value this form always writes, a formula: the parent of a line (Entity.under)
    parent: object = _member(default=None, repr=False, compare=False)     # the entity a record field points to
    owner: object = _member(default=None, repr=False, compare=False)

    def _name(self, prefix, marker="Field"):
        return f"{prefix}{self.owner.key}{marker}{_slug(self.name)}"

    @property
    def input(self):
        """Name of the input control."""
        return self._name(_PREFIX[self.kind])

    def _stored(self, record=None):
        return f"{record or self.owner.record()}.{self.name}"

    def _start(self, record=None):
        """The stored value, or the initial one while a new record is open."""
        stored = self._stored(record)
        return stored if self.initial is None else f"If(IsBlank({self.owner.var('Id')}), {self.initial}, {stored})"

    # ------------------------------------------------ reading a record

    def display(self, record=None):
        """Text formula of the field in a record ("ThisItem"; the open record by default)."""
        return self._shown(self._stored(record))

    def _shown(self, source):
        """The text of the value that source gives."""
        texts = self.owner.texts
        blank = _lit(texts["blank"])
        if self.style:
            return f"With({{shownValue: {source}}}, If(IsBlank(shownValue), {blank}, {self.style.text('shownValue')}))"
        if self.kind in ("text", "long", "choice"):
            return f"Coalesce({source}, {blank})"
        shown = {
            "date": f"Text(shownValue, {_lit(_LOCALE + texts['date_format'])})",
            # "#,##0.######" alone writes "12." for a whole number.
            "number": 'If(shownValue = RoundDown(shownValue, 0), Text(shownValue, "[$-en-US]#,##0"), '
                      'Text(shownValue, "[$-en-US]#,##0.######"))',
            "bool": f"shownValue, {_lit(texts['yes'])}, {_lit(texts['no'])}",
            "person": "Coalesce(LookUp(colUsuarios, Lower(Trim(Correo)) = Lower(Trim(shownValue)), Nombre), shownValue)",
            "record": self.parent and self._named("shownValue", self.parent.title._shown(self.parent.title.name)),
        }[self.kind]
        return f"With({{shownValue: {source}}}, If(IsBlank(shownValue), {blank}, {shown}))"

    # ------------------------------------------------ the parent of a record field

    def _named(self, link, text):
        """text, a formula over the row of the parent whose ID is link, or the words for a parent that is gone."""
        return f"Coalesce(LookUp({self.parent.collection}, ID = {link}, {text}), {_lit(self.parent.texts['missing'])})"

    def _choice(self):
        """How a parent reads in the list to choose from: its title, with the subtitle when two titles may be the same."""
        title, subtitle = self.parent.title, self.parent.subtitle
        text = title._shown(title.name)
        if subtitle and subtitle is not title and not title.unique:
            text += f' & If(IsBlank({subtitle.name}), "", " · " & {subtitle._shown(subtitle.name)})'
        return text

    def row_of(self, link):
        """The row {ID, Value} of record_list for the parent whose ID is link, a name; ID 0 without one."""
        return f"{{ID: Coalesce({link}, 0), Value: If(Coalesce({link}, 0) = 0, \"\", {self._named(link, self._choice())})}}"

    @property
    def _hits(self):
        return "hits" + _slug(self.name)

    def _found(self, text):
        """The parents whose title contains the text."""
        title = self.parent.title
        rule = f"!IsBlank({text}) && {title.matches(text, shared=True)}"
        return title.scope(text, f"Filter({self.parent.collection}, {rule})")

    def scope(self, text, formula):
        """formula with the parents that contain the text found once, for matches(shared=True)."""
        return f"With({{{self._hits}: {self._found(text)}}}, {formula})" if self.kind == "record" else formula

    def sort_value(self, name=None):
        """What a row sorts by: the options in their order, a person by name, a parent by its title."""
        name = name or self.name
        if self.kind == "choice":
            return f"Switch({name}, {', '.join(f'{_lit(o)}, {i}' for i, o in enumerate(self.options, 1))})"
        if self.kind == "person":
            return (f"With({{rowMail: Lower(Trim({name}))}}, "
                    "Coalesce(LookUp(colUsuarios, Lower(Trim(Correo)) = rowMail, Nombre), rowMail))")
        if self.kind == "record":
            return (f"With({{rowLink: {name}}}, LookUp({self.parent.collection}, ID = rowLink, "
                    f"{self.parent.title.sort_value()}))")
        return name

    @property
    def sort_kind(self):
        """The type of what it sorts by."""
        return self.parent.title.sort_kind if self.kind == "record" else self.kind

    def badge(self, record=None):
        """Badge of a choice field, colored with the tone of its value."""
        if self.kind != "choice":
            raise ValueError(f"field {self.name}: badge needs a choice field")
        source = self._stored(record)

        def color(part):
            other = TONES["neutral"][part]
            cases = "".join(f", {_lit(value)}, {TONES[tone][part]}" for value, tone in self.options.items()
                            if tone != "neutral")
            return f"=Switch({source}{cases}, {other})" if cases else "=" + other
        return kit.badge(self._name("", "Chip"), self.display(record), color(0), color(1), color(2))

    def matches(self, text, shared=False):
        """True when the row of a Filter contains the text. A type out of SEARCHABLE compares the text it shows.
        shared reads the parents that scope() found, instead of finding them again in every row."""
        if self.kind == "record":
            return f"{self.name} in {self._hits if shared else self._found(text)}.ID"
        if self.kind == "number":       # 12,345 is also found as 12345
            return f'{text} in ({self._shown(self.name)} & " " & {self.name})'
        if self.kind not in SEARCHABLE:
            return f"{text} in ({self._shown(self.name)})"
        if self.kind != "person":
            return f"{text} in {self.name}"
        return (f"With({{rowMail: Lower(Trim({self.name}))}}, "
                f'{text} in (LookUp(colUsuarios, Lower(Trim(Correo)) = rowMail, Nombre) & " " & rowMail))')

    # ------------------------------------------------ the input

    @property
    def _placeholder(self):
        return _lit(self.owner.texts["unassigned" if self.kind == "person" else "choose"])

    def default(self, record=None):
        """What the input starts with: the open record's value, or the initial value or empty state when creating."""
        source = self._start(record)
        if self.kind == "date":
            return source
        if self.kind == "record":
            return f"Coalesce({source}, 0)"
        if self.kind == "number":
            return f"Text({source})"      # no format: the same separators Value() reads back
        if self.kind == "bool":
            return f"Coalesce({source}, false)"
        if self.kind == "person":
            return (f"With({{storedMail: Lower(Trim({source}))}}, Coalesce(LookUp(colUsuarios, "
                    f"Lower(Trim(Correo)) = storedMail, {_PERSON}), storedMail, {self._placeholder}))")
        return f"Coalesce({source}, {self._placeholder if self.kind == 'choice' else _lit('')})"

    def typed(self):
        """What the input holds now, comparable with default()."""
        if self.fixed:
            return self.fixed
        if self.kind in ("choice", "person"):
            return f"{self.input}.Selected.Value"
        if self.kind == "record":
            return f"{self.input}.Selected.ID"
        return self.input + {"date": ".SelectedDate", "bool": ".Value"}.get(self.kind, ".Text")

    def value(self, record=None):
        """What save() writes. A dropdown that holds nothing (its value is not an option) keeps the value it started with."""
        if self.fixed:
            return self.fixed
        if self.calc:
            return tpl_money.calc_formula(self.calc, {name: f"Coalesce({self.owner.field(name).value(record)}, 0)"
                                                      for name in self.sources}, self._digits)
        typed = self.typed()
        if self.kind in ("date", "bool"):
            return typed
        if self.kind == "text":
            return f"Trim({typed})"
        if self.kind == "long":
            return f"TrimEnds({typed})"   # Trim would also join the spaces inside the text
        if self.kind == "number":
            return f"IfError(Value(Trim({typed})), Blank())"
        if self.kind == "record":
            name = self._picked_name
            return f"With({{{name}: {self._picked(record)}}}, If({name} = 0, Blank(), {name}))"
        name = picked = "pickedValue"
        if self.kind == "person":
            name = "picked" + _slug(self.name)    # two people in one save() are two different lookups
            picked = f"Coalesce(LookUp(colUsuarios, {_PERSON} = {name}, Correo), {name})"
        return (f"With({{{name}: Coalesce({typed}, {self._start(record)})}}, "
                f"If({name} = {self._placeholder}, Blank(), {picked}))")

    @property
    def typable(self):
        """False for a value the person does not type: worked out from others, or fixed by the screen."""
        return not (self.calc or self.fixed)

    @property
    def sources(self):
        """The fields a calc reads."""
        return tpl_money.calc_names(self.calc, [f.name for f in self.owner.fields if f.kind == "number" and not f.calc])

    @property
    def _digits(self):
        return 2 if not self.style or self.style.digits is None else self.style.digits

    @property
    def _picked_name(self):
        return "picked" + _slug(self.name)

    def _picked(self, record=None):
        """The ID a record field will save, 0 for none."""
        return f"Coalesce({self.typed()}, {self._start(record)}, 0)"

    def _checks(self, record=None):
        """(condition, message formula) of every rule, in the order they are told."""
        if not self.typable:
            return
        texts, value, typed = self.owner.texts, self.value(record), self.typed()
        filled = f"!IsBlank({value})"

        def limit(key, number):
            before, found, after = texts[key].partition("{limit}")
            return f"{_lit(before)} & {_num(number)} & {_lit(after)}" if found else _lit(before)
        if self.required:
            empty = f"IsBlank({value})"
            if self.kind == "number":
                empty = f"IsBlank(Trim({typed}))"
            elif self.kind in ("choice", "person"):
                empty = f"Coalesce({typed}, {self._start(record)}, {self._placeholder}) = {self._placeholder}"
            elif self.kind == "record":
                empty = f"{self._picked_name} = 0"
            key = "required_choice" if self.kind == "record" else f"required_{self.kind}"
            yield empty, _lit(texts.get(key, texts["required"]))
        if self.kind == "record":       # someone may have deleted it while the form was open
            name = self._picked_name        # error() gives it
            yield (f"{name} <> 0 && CountIf({self.parent.collection}, ID = {name}) = 0",
                   _lit(self.parent.texts["missing"]))
        if self.kind == "number":
            yield f"!IsBlank(Trim({typed})) && IsBlank({value})", _lit(texts["number"])
        if self.minimum is not None:
            yield f"{filled} && {value} < {_num(self.minimum)}", limit("minimum", self.minimum)
        if self.maximum is not None:
            yield f"{filled} && {value} > {_num(self.maximum)}", limit("maximum", self.maximum)
        if self.max_length is not None:
            yield f"Len({value}) > {self.max_length}", limit("max_length", self.max_length)
        if self.unique:
            same = (f"{self.name} = {value}" if self.kind == "number"
                    else f"Lower(Trim({self.name})) = Lower({value})")
            yield (f"{filled} && !IsBlank(LookUp({self.owner.collection}, {same} && "
                   f"ID <> Coalesce({self.owner.var('Id')}, -1), ID))", _lit(texts["unique"]))

    @property
    def has_rules(self):
        return any(True for _ in self._checks())

    def error(self, record=None):
        """Text formula with the first problem of what the input holds, blank when it can be saved."""
        checks = ", ".join(f"{condition}, {message}" for condition, message in self._checks(record))
        if self.kind == "record":
            return f"With({{{self._picked_name}: {self._picked(record)}}}, If({checks}))"
        return f"If({checks})" if checks else '""'

    def control(self, flex=0):
        """Label, input and error text as one app_kit field. The error shows after the first save attempt."""
        spoken = self.owner.texts["required_label"].replace("{label}", self.label) if self.required else self.label
        shown_label = self.label + (f" ({self.style.symbol})" if self.style else "") + (" *" if self.required else "")
        if self.calc:
            return self._worked_out(shown_label, flex)
        label, start = _inner(spoken), self.default()
        shown = self._name("lbl", "Error")
        invalid = f"{shown}.Visible" if self.has_rules else None
        if self.kind in ("text", "long", "number"):
            box = kit.text_input(self.input, start, _inner(self.hint), label, h=96 if self.kind == "long" else kit.FIELD,
                                 multiline=self.kind == "long", number=self.kind == "number", invalid=invalid)
        elif self.kind == "date":
            box = kit.date_input(self.input, start, label, invalid=invalid)
            if not self.required:
                box["props"]["IsEditable"] = "=true"     # the calendar alone cannot go back to no date
        elif self.kind == "bool":
            box = kit.child(kit.toggle(self.input, start, self.label, "false"), 0, "Start")
            box["props"].update(TrueText="=" + _lit(self.owner.texts["yes"]), FalseText="=" + _lit(self.owner.texts["no"]))
        elif self.kind == "record":
            # An empty box keeps the parent it started with, so it goes on saying which one.
            row = self.row_of("storedLink")
            box = record_list(self.input, self._items(), "storedRow", self._placeholder, label)
            for prop, value in (("DefaultSelectedItems", box["props"]["DefaultSelectedItems"][1:]),
                                ("InputTextPlaceholder", f"If(storedRow.ID = 0, {self._placeholder}, storedRow.Value)")):
                box["props"][prop] = f"=With({{storedLink: {self._start()}}}, With({{storedRow: {row}}}, {value}))"
        else:
            box = kit.dropdown(self.input, self._items(), start, label)
        if invalid and self.kind in ("choice", "person", "record"):
            edge = box["props"]["BorderColor"].lstrip("=")
            box["props"]["BorderColor"] = f"=If({invalid}, varTheme.Color.Danger.Base, {edge})"
        problem = None
        if invalid:
            problem = kit.error_text(shown, "=" + self.error(), f"{self.owner.var('Tried')} && !IsBlank(Self.Text)")
            problem["props"]["Color"] = "=" + TONES["danger"][0]     # Danger.Base is under 4.5:1 on a tinted canvas
        return kit.field(self._name(""), shown_label, box, flex=flex, extra=problem)

    def _worked_out(self, label, flex):
        """The live result of a calc, in the place of an input: a gray box, because nobody types it."""
        text = kit.TX(self._name("lbl", "Field") + "Value", "=" + self._shown(self.value()), "Body", 12, 0, "Parent.Width - 24")
        text["props"]["Y"] = "=(Parent.Height - Self.Height) / 2"
        box = kit.pb.manual(self._name("con", "Field") + "Box", [text], h=kit.FIELD)
        box["props"]["Fill"] = "=varTheme.Color.Soft"
        box["props"].update(kit.pb.radius("varTheme.Radius.M"))
        return kit.field(self._name(""), label, kit.child(box, 0, "Stretch"), flex=flex)

    def _items(self):
        if self.kind == "choice":
            return "[" + ", ".join([self._placeholder, *map(_lit, self.options)]) + "]"
        if self.kind == "record":
            title = self.parent.title
            rows = f"ForAll(Sort({self.parent.collection}, {title.sort_value()}), {{ID: ID, Value: {self._choice()}}})"
            if self.required:
                return rows
            return f"Ungroup(Table({{Rows: Table({{ID: 0, Value: {self._placeholder}}})}}, {{Rows: {rows}}}), Rows)"
        # Active people plus the stored one, who may be inactive or gone. Split gives one Value column.
        return (f"With({{storedMail: Lower(Trim({self._start()}))}}, Split({self._placeholder} & "
                "Concat(Sort(Filter(colUsuarios, Activo || Lower(Trim(Correo)) = storedMail), Nombre), "
                f"Char(10) & {_PERSON}) & If(IsBlank(storedMail) || !IsBlank(LookUp(colUsuarios, "
                'Lower(Trim(Correo)) = storedMail, ID)), "", Char(10) & storedMail), Char(10)))')


def field_def(name, label, kind, *, required=False, unique=False, max_length=None, minimum=None, maximum=None,
              options=None, section=None, hint="", initial=None, entity=None, style=None, calc=None):
    """One field of an entity.

    name: column of the collection. kind: text, long, number, date, choice, person (stores the mail), bool or record
    (another record: stores its ID, a number, and shows its title).
    entity: the entity a record field points to, record only. The form offers its rows by title, with the subtitle when
    the title is not unique.
    options: a list of texts, or a dict text -> tone (neutral, primary, info, success, warning, danger); choice only.
    minimum, maximum: number only. max_length: text and long. unique: text and number. section groups fields in forms.
    initial: the value a new record starts with (a date as YYYY-MM-DD, a person as their mail, a record as its ID). It follows the rules of
    the field and does not apply to a unique one. Without it a new record starts blank.
    style: how a number reads, tpl_money.currency("PEN") or tpl_money.PERCENT. calc: number only, an operation over other number fields of
    the record ("Cantidad * Precio"); the form shows the result and the save writes it.
    """
    def fail(message):
        raise ValueError(f"field {name!r}: {message}")
    if not isinstance(name, str) or not re.fullmatch(r"[^\W\d_]\w*", name) or not _slug(name)[:1].isalpha():
        fail("the name must be a one-word column name that starts with a letter")
    if name.casefold() in _RESERVED:
        fail("the name is reserved")
    if not _is_text(label) or label.startswith("="):
        fail("the label must be a text, not a formula")
    if kind not in KINDS:
        fail(f"unknown type {kind!r}; use one of {', '.join(KINDS)}")
    if (kind == "record") != isinstance(entity, Entity) or (entity is not None and kind != "record"):
        fail("entity is the result of entity() for the parent; a record needs it and no other type takes it")
    if section is not None and not _is_text(section):
        fail("section must be a text")
    if required and kind == "bool":
        fail("required does not apply to a bool, which always has a value")
    if unique and kind not in ("text", "number"):
        fail("unique applies to text and number")
    if max_length is not None and (kind not in ("text", "long") or type(max_length) is not int or max_length < 1):
        fail("max_length is a positive integer for text and long")
    for key, number in (("minimum", minimum), ("maximum", maximum)):
        if number is not None and (kind != "number" or not _is_number(number)):
            fail(f"{key} is a number and applies to number fields")
    if minimum is not None and maximum is not None and minimum > maximum:
        fail("minimum is greater than maximum")
    if kind != "choice" and options is not None:
        fail("options apply to choice")
    if kind == "choice":
        if not isinstance(options, (list, tuple, dict)) or not options or not all(map(_is_text, options)):
            fail("a choice needs options: a list of texts or a dict text -> tone")
        if len(set(options)) != len(options):
            fail("repeated options")
        options = dict(options) if isinstance(options, dict) else dict.fromkeys(options, "neutral")
        for value, tone in options.items():
            if tone not in TONES:
                fail(f"unknown tone {tone!r} for {value!r}; use one of {', '.join(TONES)}")
    if kind != "number" and (style is not None or calc is not None):
        fail("style and calc apply to number fields")
    if calc is not None and (required or unique or initial is not None or minimum is not None or maximum is not None):
        fail("a calc is worked out by the app: it takes no required, unique, min, max or initial")
    made = Field(name, label, kind, required, unique, max_length, minimum, maximum, options, section, hint, style=style,
                 calc=calc, parent=entity)
    if initial is None:
        return made
    if unique:
        fail("initial does not apply to a unique field: two new records would repeat it")
    if isinstance(initial, str) and not initial.strip():
        fail("initial is blank; leave it out")
    try:
        start = _seed_value(made, initial)
    except ValueError as problem:
        fail(f"initial {problem}")
    return replace(made, initial=_num(start) if kind in ("number", "record") else kit._fx(start))


# ---------------------------------------------------------------- entity

@dataclass(frozen=True)
class Entity:
    """A record type. Build it with entity()."""
    key: str
    collection: str
    fields: tuple
    title: Field
    subtitle: Field
    status: Field
    can_edit: str
    can_delete: str
    texts: dict
    source: object = None         # the tpl_source.Source behind the collection; a sample one stands in for the list

    STATE = ("Id", "Form", "Tried", "Delete", "Step", "View")
    SCREENS = ("List", "Detail", "Form")

    def var(self, suffix):
        """State variable, e.g. var("Id") -> varOrderId."""
        if suffix not in self.STATE:
            raise ValueError(f"unknown state {suffix!r}; use one of {', '.join(self.STATE)}")
        return f"var{self.key}{suffix}"

    def screen(self, kind):
        """Screen name, e.g. screen("Detail") -> scrOrderDetail."""
        if kind not in self.SCREENS:
            raise ValueError(f"unknown screen {kind!r}; use one of {', '.join(self.SCREENS)}")
        return f"scr{self.key}{kind}"

    def field(self, name):
        for item in self.fields:
            if item.name == name:
                return item
        raise ValueError(f"entity {self.key}: no field {name!r}; use one of {', '.join(f.name for f in self.fields)}")

    def under(self, link, value):
        """A copy for the lines of an open record: the field link is not asked, it always writes value, a formula with
        the ID of that record."""
        self.field(link)
        return _bind(replace(self, fields=tuple(replace(f, fixed=value) if f.name == link else f for f in self.fields)))

    def sections(self):
        """[(section, [fields])] in the order the sections first appear, without the ones that nobody has to say."""
        groups = {}
        for item in (f for f in self.fields if f.fixed is None):
            groups.setdefault(item.section or self.texts["section"], []).append(item)
        return list(groups.items())

    def brief(self):
        """True when the record is short enough to read and edit in a dialog over the list (MODAL_FIELDS)."""
        return len(self.fields) <= MODAL_FIELDS and sum(f.kind == "long" for f in self.fields) <= MODAL_LONG

    def with_texts(self, texts):
        """A copy with some texts replaced (keys of default_texts)."""
        unknown = sorted(set(texts or {}) - set(self.texts))
        if unknown:
            raise ValueError(f"entity {self.key}: unknown texts {', '.join(unknown)}")
        merged = {**self.texts, **(texts or {})}
        for item in self.fields:
            if merged["choose"] in (item.options or ()):
                raise ValueError(f"entity {self.key}: {merged['choose']!r} is an option of {item.name!r} and also the "
                                 "text for no choice; replace texts['choose']")
        return _bind(replace(self, texts=merged))

    @property
    def table(self):
        """The data functions of the entity (tpl_source.Table)."""
        return tpl_source.Table(self.collection, self.source, tuple((f.name, f.kind) for f in self.fields),
                                tpl_source.pascal(self.texts["count_one"]) or self.key, refreshes=self.source.later or not self.source.paged)

    # ------------------------------------------------ reading

    def record(self):
        """The open record, blank when creating or when it no longer exists."""
        return f"LookUp({self.collection}, ID = {self.var('Id')})"

    def search(self, text, shared=False):
        """Condition for Filter or CountIf over the collection: the title, whatever its type, and the fields with words.
        text is a formula such as Trim(txtSearch.Text). shared goes with search_scope(text, <the formula that filters>),
        which looks the parents of the record fields up once and not once per row."""
        found = "".join(f" || {f.matches(text, shared)}" for f in self.fields
                        if f is self.title or f.kind in SEARCHABLE)
        return f"(IsBlank({text}){found})"

    def search_scope(self, text, formula):
        """formula, with the parents that search(text, shared=True) needs. The same formula without record fields."""
        for item in self.fields:
            formula = item.scope(text, formula)
        return formula

    # ------------------------------------------------ opening and closing

    def reset(self):
        """Return every input to its default. Only on the screen that holds the inputs, after var<Key>Id is set."""
        return "; ".join(f"Reset({f.input})" for f in self.fields if f.typable)

    def _open(self, record_id, form):
        if form not in ("screen", "modal"):
            raise ValueError('form must be "screen" or "modal"')
        show = (f"{self.reset()}; Set({self.var('Form')}, true)" if form == "modal"
                else f"Navigate({self.screen('Form')})")
        return (f"If({self.can_edit}, Set({self.var('Id')}, {record_id}); Set({self.var('Tried')}, false); "
                f"Set({self.var('Step')}, 1); {show})")

    def open_new(self, form="screen"):
        """Start a new record. "screen" navigates to scr<Key>Form, whose OnVisible runs reset(); "modal" resets the
        inputs of the dialog on the same screen and opens it."""
        return self._open("Blank()", form)

    def open_edit(self, record, form="screen"):
        """Edit a record ("ThisItem"). form as in open_new."""
        return self._open(f"{record}.ID", form)

    def close(self):
        """Close the dialog without saving."""
        return f"Set({self.var('Form')}, false); Set({self.var('Tried')}, false)"

    def open_delete(self, record):
        """Ask before deleting a record."""
        return f"If({self.can_delete}, Set({self.var('Id')}, {record}.ID); Set({self.var('Delete')}, true))"

    def close_delete(self):
        return f"Set({self.var('Delete')}, false)"

    # ------------------------------------------------ rules and writes

    def _invalid(self, fields):
        errors = [f.error(_OPEN) for f in fields if f.has_rules]
        if not errors:
            return "false"
        return f"!IsBlank({errors[0] if len(errors) == 1 else 'Coalesce(' + ', '.join(errors) + ')'})"

    def invalid(self, fields=None):
        """True when any of the fields (all by default) cannot be saved."""
        rule = self._invalid(self.fields if fields is None else fields)
        return f"With({{{_OPEN}: {self.record()}}}, {rule})" if _OPEN in rule else rule

    def _notify(self, key, kind, detail='""'):
        return kit.toast(kind.lower(), _lit(self.texts[key]), detail)

    def save(self, after=None):
        """Create or update the open record. after runs only when it was saved; it closes the dialog by default.
        var<Key>Id then holds the saved record, so a second click on Save updates it instead of creating another."""
        opened, texts = self.var("Id"), self.texts
        rule = self._invalid(self.fields)
        told = f"If(IsBlank({_OPEN}.ID), {_lit(texts['created'])}, {_lit(texts['updated'])})"
        invalid = "" if rule == "false" else f"    {rule}, Set({self.var('Tried')}, true),\n"
        write = self.table.save(opened, {f.name: f.value(_OPEN) for f in self.fields})
        return (f"With({{{_OPEN}: {self.record()}}}, If(\n"
                f"    !({self.can_edit}), {self._notify('no_edit', 'Error')},\n"
                f"    !IsBlank({opened}) && IsBlank({_OPEN}.ID), {self._notify('missing', 'Error')},\n"
                f"{invalid}"
                "    Set(varSaving, true);\n"
                f"    If({write},\n"
                f"    {kit.toast('success', told)};\n"
                f"    If(IsBlank({_OPEN}.ID), Set({opened}, Max({self.collection}, ID)));\n    {after or self.close()},\n"
                f"    {self._notify('save_failed', 'Error', tpl_source.ERROR)});\n"
                "    Set(varSaving, false)))")

    def remove(self, after=None):
        """Delete the open record and close the confirmation. after runs only when it was deleted."""
        return (f"If(!({self.can_delete}), {self._notify('no_delete', 'Error')},\n"
                "    Set(varSaving, true);\n"
                f"    If({self.table.remove(self.var('Id'))},\n"
                f"    {self._notify('deleted', 'Success')}; {self.close_delete()}; Set({self.var('Id')}, Blank())"
                f"{'; ' + after if after else ''},\n"
                f"    {self._notify('delete_failed', 'Error', tpl_source.ERROR)});\n"
                "    Set(varSaving, false))")


def _bind(made):
    """Give every field its entity, so the same field_def can serve several entities."""
    fields = tuple(replace(f, owner=made) for f in made.fields)
    # The fields point at `made`, which is completed in place: frozen only protects the callers.
    by_name = {f.name: f for f in fields}
    object.__setattr__(made, "fields", fields)
    for role in ("title", "subtitle", "status"):
        role_field = getattr(made, role)
        object.__setattr__(made, role, by_name[role_field.name] if role_field else None)
    return made


def entity(*, key, collection, singular, plural, gender, title, fields, subtitle=None, status=None,
           can_edit="varRank >= 2", can_delete="isAdmin", texts=None, source=None):
    """Define a record type once for its list, detail and form.

    key: one ASCII word that prefixes variables, controls and screens. collection: the col... it reads and writes.
    title, subtitle, status: field names (status is a choice). can_edit, can_delete: Power Fx conditions.
    texts replaces any key of default_texts. source: tpl_source.Source, the SharePoint list behind the collection; with
    it load_records(entity) replaces seed_records in app_state. Without it a sample collection has the name of the list,
    colPedidos -> Pedidos, so the maker can put the real one in its place.
    """
    def fail(message):
        raise ValueError(f"entity {key!r}: {message}")
    if not isinstance(key, str) or not re.fullmatch("[A-Z][A-Za-z0-9]*", key):
        fail("key must be one ASCII word in PascalCase, such as Order")
    if key.casefold() == "user" or any(marker in key.casefold() for marker in _MARKERS):
        fail(f"key cannot be User (the Users template has its own state) or contain {', '.join(_MARKERS)}")
    if not isinstance(collection, str) or not re.fullmatch("col[A-Z][A-Za-z0-9]*", collection):
        fail("collection must be a name such as colPedidos")
    if collection.casefold() in ("colusuarios", "colpantallas"):
        fail("this collection belongs to the shared state")
    if gender not in ("m", "f"):
        fail('gender must be "m" or "f"')
    for name, value in (("singular", singular), ("plural", plural)):
        if not _is_text(value):
            fail(f"{name} must be a text")
    for name, value in (("can_edit", can_edit), ("can_delete", can_delete)):
        if not _is_text(value) or value.startswith("="):
            fail(f"{name} must be a condition without the leading =")
    fields = tuple(fields)
    if not fields or not all(isinstance(f, Field) for f in fields):
        fail("fields needs at least one field_def")
    seen = {}
    for item in fields:
        slug = _slug(item.name).casefold()
        if slug in seen:
            fail(f"repeated field name {item.name!r} (accents and case do not tell two fields apart)")
        seen[slug] = item
    by_name = {f.name: f for f in fields}
    for role, name in (("title", title), ("subtitle", subtitle), ("status", status)):
        if (name is not None or role == "title") and name not in by_name:
            fail(f"{role} {name!r} is not one of its fields")
    for item in fields:
        if item.calc:
            try:
                tpl_money.calc_names(item.calc, [f.name for f in fields if f.kind == "number" and not f.calc])
            except ValueError as problem:
                fail(f"field {item.name!r}: {problem}")
    if status is not None and by_name[status].kind != "choice":
        fail(f"status {status!r} must be a choice field")
    return Entity(key, collection, fields, by_name[title], by_name.get(subtitle), by_name.get(status), can_edit,
                  can_delete, default_texts(singular, plural, gender),
                  source or tpl_source.Source(collection[3:], sample=True)).with_texts(texts)


# ---------------------------------------------------------------- sample rows

def _seed_value(item, value):
    """The value as app_kit.seed takes it. Raises ValueError with the reason when it breaks a rule."""
    if value is None or (isinstance(value, str) and not value.strip()):
        if item.required:
            raise ValueError("is required")
        return False if item.kind == "bool" else None
    if item.kind == "bool":
        if not isinstance(value, bool):
            raise ValueError("must be True or False")
        return value
    if item.kind == "record":
        if type(value) is not int or value < 1:
            raise ValueError("must be the ID of a record: a positive whole number")
        return value
    if item.kind == "number":
        if not _is_number(value):
            raise ValueError("must be a number")
        if item.minimum is not None and value < item.minimum or item.maximum is not None and value > item.maximum:
            raise ValueError("is out of range")
        return value
    if item.kind == "date":
        try:
            return (value if type(value) is date else date.fromisoformat(value)).isoformat()
        except (TypeError, ValueError):
            raise ValueError("must be a date as YYYY-MM-DD") from None
    if not isinstance(value, str):
        raise ValueError("must be a text")
    if item.kind == "choice" and value not in item.options:
        raise ValueError(f"{value!r} is not one of its options")
    if item.kind == "person" and not re.fullmatch(r"[^\s@]+@[^\s@]+", value):
        raise ValueError("must be the mail of a person")
    if item.max_length is not None and len(value) > item.max_length:
        raise ValueError(f"is longer than {item.max_length} characters")
    lines = value.split("\n")
    if any(re.fullmatch(r"\d{4}-\d{2}-\d{2}", line) for line in lines):
        raise ValueError("app_kit.seed would turn this text into a date; write it another way")
    if len(lines) > 1 and item.kind != "long":
        raise ValueError("must be one line")
    return lines if len(lines) > 1 else value


class SampleRows(tpl_source.Load):
    """The load of seed_records: the sample rows of the list, with what app_state needs to check that every parent exists:
    collection, ids (of its rows) and links [(record, field, collection of the parent, ID of the parent)]."""


def seed_records(entity, rows):
    """The app_kit.seed load of the entity's collection for app_startup(loads=...), after checking every row.

    rows: dicts by field name, with an optional ID. A missing value is blank (False for a bool). A record field holds the
    ID of its parent, so give the parents an explicit ID; app_state checks that they exist, with every load at hand.
    """
    clean, ids, used, links = [], set(), {}, []
    for number, row in enumerate(rows, 1):
        def fail(message):
            raise ValueError(f"{entity.key} row {number}: {message}")
        unknown = [name for name in row if name != "ID" and name not in {f.name for f in entity.fields}]
        if unknown:
            fail(f"{', '.join(unknown)} is not a field")
        row_id = row.get("ID", max(ids, default=0) + 1)
        if type(row_id) is not int or row_id < 1 or row_id in ids:
            fail("ID must be a positive integer that no other row has")
        ids.add(row_id)
        out = {"Id": row_id}
        for item in entity.fields:
            try:
                value = _seed_value(item, row.get(item.name))
            except ValueError as problem:
                fail(f"{item.name} {problem}")
            if item.unique and value is not None:
                same = value if item.kind == "number" else " ".join(value.split()).casefold()
                if same in used.setdefault(item.name, set()):
                    fail(f"{item.name} repeats a value and is unique")
                used[item.name].add(same)
            if item.kind == "record" and value is not None:
                name = row.get(entity.title.name)
                links.append((f"{entity.key} row {number} ({name})", item.name, item.parent.collection, value))
            out[item.name] = value
        for item in entity.fields:
            if item.calc:
                out[item.name] = tpl_money.calc_value(item.calc, out, item._digits)
        clean.append(out)
    load = SampleRows(entity.table, _seed(entity, clean))
    load.ids, load.links = ids, links
    return load


def load_records(entity):
    """The app_state loads that fill the collection of an entity with a source."""
    if entity.source.sample:
        raise ValueError(f"entity {entity.key}: load_records needs a source; seed_records gives sample rows")
    return [tpl_source.Load(entity.table)]


def _seed(entity, clean):
    """The rows already checked, in the collection that stands in for the list."""
    if clean and all(any(row[f.name] is not None for row in clean) for f in entity.fields):
        return kit.seed(entity.source.name, clean)
    # A column with only blanks has no type and Studio rejects the first write: a typed row gives it one.
    typed = {"Id": 0, **{f.name: _TYPED[f.kind] for f in entity.fields}}
    return f"ClearCollect(\n    {entity.source.name},\n    Filter({kit.sample_table([typed, *clean])}, ID > 0)\n)"
