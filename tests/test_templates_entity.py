"""The entity model of the screen templates: definitions, the Power Fx of every field type, writes and sample rows."""
import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path[:0] = [str(CORE), str(CORE / "library/templates")]
import kit_paths  # noqa: E402,F401
import app_kit as kit  # noqa: E402
import pa_build as pb  # noqa: E402
import tpl_source  # noqa: E402
import validate  # noqa: E402
from tpl_entity import entity, field_def, seed_records  # noqa: E402

STATES = {"Pendiente": "warning", "En ruta": "info", "Entregado": "success"}
PEOPLE = [{"Nombre": "Ana Ríos", "Correo": "ana@example.com", "Base": "Callao", "Rol": "Editor", "Activo": True,
           "Color": "#0F766E"}]
OPEN = "LookUp(colPedidos, ID = varOrderId)"


def order_fields():
    return [
        field_def("Codigo", "Código", "text", required=True, unique=True, max_length=20),
        field_def("Cliente", "Cliente", "text", required=True),
        field_def("Estado", "Estado", "choice", required=True, options=STATES),
        field_def("Entrega", "Fecha de entrega", "date"),
        field_def("Peso", "Peso (kg)", "number", minimum=0, maximum=99.5),
        field_def("Responsable", "Responsable", "person"),
        field_def("Urgente", "Urgente", "bool"),
        field_def("Notas", "Notas", "long", section="Observaciones"),
    ]


def make_orders(**changes):
    options = dict(key="Order", collection="colPedidos", singular="pedido", plural="pedidos", gender="m",
                   title="Codigo", subtitle="Cliente", status="Estado", fields=order_fields(),
                   can_edit="varRank >= 2", can_delete="isAdmin")
    return entity(**{**options, **changes})


def one(kind, **options):
    """The bound field of an entity whose second field has the given type."""
    fields = [field_def("Nombre", "Nombre", "text"), field_def("Dato", "Dato", kind, **options)]
    return make_orders(title="Nombre", subtitle=None, status=None, fields=fields).field("Dato")


def register(**look):
    return dict(light=kit.theme_mode(kit.LIGHT_PALETTE, **look), dark=kit.theme_mode(kit.DARK_PALETTE, **look),
                icons=kit.ICONS, light_hex=kit.LIGHT_HEX, dark_hex=kit.DARK_HEX)


def walk(node):
    yield node
    for kid in node["children"]:
        yield from walk(kid)


def names(entity_):
    nodes = [f.control() for f in entity_.fields] + [f.badge() for f in entity_.fields if f.kind == "choice"]
    return {n["name"].casefold() for root in nodes for n in walk(root)}


class Case(unittest.TestCase):
    def setUp(self):
        pb.app_startup(*register().values())
        self.orders = make_orders()

    def balanced(self, formula):
        bare = re.sub(r'"(?:[^"]|"")*"', '""', formula)
        for a, b in ("()", "[]", "{}"):
            self.assertEqual(bare.count(a), bare.count(b), formula)
        self.assertEqual(formula.count('"') % 2, 0, formula)
        self.assertFalse(formula.startswith("="), formula)
        return formula


class Definitions(Case):
    def test_field_errors_name_the_problem(self):
        cases = [
            (("Dato", "Dato", "money"), {}, "type"),
            (("Mi dato", "Dato", "text"), {}, "one-word"),
            (("", "Dato", "text"), {}, "one-word"),
            (("ID", "Dato", "text"), {}, "reserved"),
            (("ThisItem", "Dato", "text"), {}, "reserved"),
            (("Dato", " ", "text"), {}, "label"),
            (("Dato", "=Dato", "text"), {}, "label"),
            (("Dato", "Dato", "choice"), {}, "options"),
            (("Dato", "Dato", "choice"), {"options": []}, "options"),
            (("Dato", "Dato", "choice"), {"options": ["A", "A"]}, "repeated"),
            (("Dato", "Dato", "choice"), {"options": {"A": "purple"}}, "tone"),
            (("Dato", "Dato", "text"), {"options": ["A"]}, "options"),
            (("Dato", "Dato", "text"), {"minimum": 1}, "minimum"),
            (("Dato", "Dato", "number"), {"minimum": 5, "maximum": 1}, "minimum"),
            (("Dato", "Dato", "number"), {"maximum": float("nan")}, "maximum"),
            (("Dato", "Dato", "number"), {"max_length": 4}, "max_length"),
            (("Dato", "Dato", "text"), {"max_length": 0}, "max_length"),
            (("Dato", "Dato", "bool"), {"required": True}, "required"),
            (("Dato", "Dato", "date"), {"unique": True}, "unique"),
            (("Dato", "Dato", "choice"), {"options": ["A"], "initial": "B"}, "initial"),
            (("Dato", "Dato", "text"), {"initial": 3}, "initial"),
            (("Dato", "Dato", "text"), {"initial": " "}, "initial"),
            (("Dato", "Dato", "text"), {"initial": "abcd", "max_length": 3}, "initial"),
            (("Dato", "Dato", "text"), {"initial": "a", "unique": True}, "initial"),
            (("Dato", "Dato", "number"), {"initial": "3"}, "initial"),
            (("Dato", "Dato", "number"), {"initial": 3, "maximum": 2}, "initial"),
            (("Dato", "Dato", "date"), {"initial": "24/12/2026"}, "initial"),
            (("Dato", "Dato", "person"), {"initial": "Ana"}, "initial"),
            (("Dato", "Dato", "bool"), {"initial": "Sí"}, "initial"),
        ]
        for args, options, words in cases:
            with self.subTest(args=args, options=options), self.assertRaisesRegex(ValueError, words):
                field_def(*args, **options)

    def test_entity_errors_name_the_problem(self):
        text = field_def("Codigo", "Código", "text")
        cases = [
            ({"key": "order"}, "key"), ({"key": "Mi Orden"}, "key"), ({"key": "Órden"}, "key"),
            ({"key": "User"}, "key"), ({"key": "OrderField"}, "key"),
            ({"collection": "Pedidos"}, "collection"), ({"collection": "colUsuarios"}, "collection"),
            ({"gender": "x"}, "gender"), ({"singular": ""}, "singular"), ({"plural": ""}, "plural"),
            ({"title": "Nada"}, "title"), ({"subtitle": "Nada"}, "subtitle"), ({"status": "Nada"}, "status"),
            ({"status": "Cliente"}, "choice"), ({"fields": []}, "fields"),
            ({"fields": [text, text]}, "repeated"),
            ({"fields": [text, field_def("codigo", "Otro", "text")], "subtitle": None, "status": None}, "repeated"),
            ({"fields": [text, field_def("Código", "Otro", "text")], "subtitle": None, "status": None}, "repeated"),
            ({"can_edit": "=isAdmin"}, "can_edit"), ({"can_delete": ""}, "can_delete"),
            ({"texts": {"nope": "x"}}, "nope"),
            ({"texts": {"choose": "Pendiente"}}, "Pendiente"),
        ]
        for changes, words in cases:
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, words):
                make_orders(**changes)

    def test_lookups(self):
        self.assertEqual(self.orders.title.name, "Codigo")
        self.assertEqual(self.orders.subtitle.name, "Cliente")
        self.assertEqual(self.orders.status.name, "Estado")
        self.assertIsNone(make_orders(subtitle=None, status=None).status)
        self.assertEqual(self.orders.var("Id"), "varOrderId")
        self.assertEqual(self.orders.screen("Detail"), "scrOrderDetail")
        for call in (lambda: self.orders.field("Nada"), lambda: self.orders.var("Open"),
                     lambda: self.orders.screen("Edit")):
            with self.assertRaises(ValueError):
                call()
        with self.assertRaisesRegex(ValueError, "'estado'.*Codigo, Cliente, Estado"):
            self.orders.field("estado")

    def test_sections_keep_the_order_and_a_default(self):
        self.assertEqual([(s, [f.name for f in fs]) for s, fs in self.orders.sections()],
                         [("Datos generales", ["Codigo", "Cliente", "Estado", "Entrega", "Peso", "Responsable",
                                               "Urgente"]), ("Observaciones", ["Notas"])])

    def test_one_definition_serves_two_entities(self):
        shared = [field_def("Nombre", "Nombre", "text")]
        a = make_orders(fields=shared, title="Nombre", subtitle=None, status=None)
        b = make_orders(key="Visit", collection="colVisitas", fields=shared, title="Nombre", subtitle=None, status=None)
        self.assertIn("varOrderId", a.title.default())
        self.assertIn("varVisitId", b.title.default())


class Texts(Case):
    def test_gender_and_number(self):
        visit = make_orders(singular="cita", plural="citas", gender="f")
        self.assertEqual(self.orders.texts["new"], "Nuevo pedido")
        self.assertEqual(visit.texts["new"], "Nueva cita")
        self.assertEqual(self.orders.texts["delete_title"], "¿Eliminar este pedido?")
        self.assertEqual(visit.texts["delete_title"], "¿Eliminar esta cita?")
        self.assertEqual((self.orders.texts["created"], visit.texts["created"]), ("Pedido agregado.", "Cita agregada."))
        self.assertEqual(visit.texts["empty"], "Todavía no hay citas")

    def test_every_text_can_be_replaced(self):
        english = {key: f"EN {key}" for key in self.orders.texts}
        english["date_format"] = "mm/dd/yyyy"
        e = self.orders.with_texts(english)
        self.assertEqual(e.texts, english)
        self.assertEqual(self.orders.texts["new"], "Nuevo pedido")   # the original stays
        with self.assertRaisesRegex(ValueError, "Pendiente"):
            self.orders.with_texts({"choose": "Pendiente"})
        formulas = [e.save(), e.remove(), *(f.error() for f in e.fields), *(f.display("ThisItem") for f in e.fields),
                    *(f.default() for f in e.fields)]
        literals = {t for x in formulas for t in re.findall(r'"([^"]*)"', x)}
        data = {*STATES, "error", "success", "", " (", ")", "[$-en-US]mm/dd/yyyy", "[$-en-US]#,##0", "[$-en-US]#,##0.######"}
        self.assertEqual({t for t in literals if not t.startswith("EN ")} - data, set())

    def test_quotes_are_escaped(self):
        e = self.orders.with_texts({"created": 'Listo "ya"'})
        self.assertIn('"Listo ""ya"""', self.balanced(e.save()))
        field = one("text", hint='Ej. "A"')
        self.assertIn('="Ej. ""A"""', [n["props"].get("HintText") for n in walk(field.control())])


class Display(Case):
    def shown(self, name, record="ThisItem"):
        return self.balanced(self.orders.field(name).display(record))

    def test_each_type(self):
        self.assertEqual(self.shown("Codigo"), 'Coalesce(ThisItem.Codigo, "Sin dato")')
        self.assertEqual(self.shown("Notas"), 'Coalesce(ThisItem.Notas, "Sin dato")')
        self.assertEqual(self.shown("Estado"), 'Coalesce(ThisItem.Estado, "Sin dato")')
        self.assertEqual(self.shown("Entrega"), 'With({shownValue: ThisItem.Entrega}, If(IsBlank(shownValue), '
                                                '"Sin dato", Text(shownValue, "[$-en-US]dd/mm/yyyy")))')
        self.assertIn('Text(shownValue, "[$-en-US]#,##0"), Text(shownValue, "[$-en-US]#,##0.######")', self.shown("Peso"))
        self.assertIn('"Sin dato", shownValue, "Sí", "No"', self.shown("Urgente"))
        person = self.shown("Responsable")
        self.assertIn("LookUp(colUsuarios, Lower(Trim(Correo)) = Lower(Trim(shownValue)), Nombre), shownValue)", person)
        self.assertIn('"Sin dato"', person)

    def test_the_date_format_is_a_text_of_the_entity(self):
        self.assertEqual(self.orders.texts["date_format"], "dd/mm/yyyy")
        american = self.orders.with_texts({"date_format": "mm/dd/yyyy"})
        self.assertIn('Text(shownValue, "[$-en-US]mm/dd/yyyy")', american.field("Entrega").display("ThisItem"))
        by_date = make_orders(title="Entrega", texts={"date_format": "yyyy-mm-dd"})
        self.assertIn("yyyy-mm-dd", by_date.search("Trim(txtSearch.Text)"))      # the search reads what the row shows

    def test_the_open_record_is_the_default_and_is_read_once(self):
        for field in self.orders.fields:
            with self.subTest(field=field.name):
                self.assertEqual(field.display().count(OPEN + "." + field.name), 1)

    def test_badge_tones_come_from_the_theme(self):
        node = self.orders.status.badge(record="ThisItem")
        props = node["props"]
        self.assertIn('"Pendiente", varTheme.Color.Warning.Fill', props["Fill"])
        self.assertIn('"Entregado", varTheme.Color.Success.Edge', props["BorderColor"])
        self.assertIn('"En ruta", varTheme.Color.Info.Text', node["children"][-1]["props"]["Color"])
        self.assertNotIn("RGBA", props["Fill"] + props["BorderColor"])
        plain = one("choice", options=["A", "B"]).badge()
        self.assertEqual(plain["props"]["Fill"], "=varTheme.Color.Soft")
        with self.assertRaisesRegex(ValueError, "choice"):
            self.orders.field("Codigo").badge()


class Inputs(Case):
    def test_each_type_uses_its_library_control(self):
        kinds = {"Codigo": "Classic/TextInput", "Estado": "ModernDropdown", "Entrega": "ModernDatePicker",
                 "Peso": "Classic/TextInput", "Responsable": "ModernDropdown", "Urgente": "Classic/Toggle",
                 "Notas": "Classic/TextInput"}
        for name, control in kinds.items():
            with self.subTest(name=name):
                field = self.orders.field(name)
                inputs = [n for n in walk(field.control()) if n["name"] == field.input]
                self.assertEqual([n["control"].split("@")[0] for n in inputs], [control])
                self.assertTrue(inputs[0].get("lib"))
        notes = next(n for n in walk(self.orders.field("Notas").control()) if n["name"].startswith("txt"))
        self.assertEqual(notes["props"]["Mode"], "=TextMode.MultiLine")

    def test_the_error_text_reads_on_a_tinted_canvas(self):
        error = next(n for n in walk(self.orders.field("Codigo").control()) if n["name"] == "lblOrderErrorCodigo")
        self.assertIn("varTheme.Color.Danger.Hover", error["props"]["Color"])

    def test_label_marks_required_and_the_error_waits_for_the_first_attempt(self):
        nodes = {n["name"]: n["props"] for n in walk(self.orders.field("Codigo").control())}
        self.assertEqual(nodes["lblOrderFieldCodigo"]["Text"], '="Código *"')
        self.assertEqual(nodes["txtOrderFieldCodigo"]["AccessibleLabel"], '="Código, obligatorio"')
        self.assertEqual(nodes["lblOrderErrorCodigo"]["Visible"], "=varOrderTried && !IsBlank(Self.Text)")
        self.assertEqual(nodes["lblOrderErrorCodigo"]["Text"], "=" + self.orders.field("Codigo").error())
        self.assertIn("lblOrderErrorCodigo.Visible", nodes["txtOrderFieldCodigo"]["BorderColor"])
        for name in ("Estado", "Entrega"):   # the dropdown adapter has no invalid parameter of its own
            field = make_orders(fields=[f if f.name != "Entrega" else field_def("Entrega", "Entrega", "date", required=True)
                                        for f in order_fields()]).field(name)
            box = next(n for n in walk(field.control()) if n["name"] == field.input)
            self.assertIn("Error" + name + ".Visible", box["props"]["BorderColor"])
        optional = {n["name"] for n in walk(self.orders.field("Urgente").control())}
        self.assertNotIn("lblOrderErrorUrgente", optional)

    def test_screen_readers_hear_which_inputs_are_required(self):
        def spoken(field):
            return next(n for n in walk(field.control()) if n["name"] == field.input)["props"]["AccessibleLabel"]
        for kind, options in (("text", {}), ("long", {}), ("number", {}), ("date", {}), ("choice", {"options": ["A"]}),
                              ("person", {})):
            with self.subTest(kind):
                self.assertEqual(spoken(one(kind, required=True, **options)), '="Dato, obligatorio"')
                self.assertEqual(spoken(one(kind, **options)), '="Dato"')
        english = make_orders(texts={"required_label": "{label} (required)"})
        self.assertEqual(spoken(english.title), '="Código (required)"')

    def test_a_date_that_is_not_required_can_be_emptied(self):
        box = next(n for n in walk(self.orders.field("Entrega").control()) if n["name"].startswith("dte"))
        self.assertEqual(box["props"]["IsEditable"], "=true")

    def test_defaults(self):
        def default(name):
            return self.balanced(self.orders.field(name).default())
        self.assertEqual(default("Codigo"), f'Coalesce({OPEN}.Codigo, "")')
        self.assertEqual(default("Peso"), f"Text({OPEN}.Peso)")
        self.assertEqual(default("Entrega"), f"{OPEN}.Entrega")
        self.assertEqual(default("Urgente"), f"Coalesce({OPEN}.Urgente, false)")
        self.assertEqual(default("Estado"), f'Coalesce({OPEN}.Estado, "Sin seleccionar")')
        self.assertIn('"Sin asignar"', default("Responsable"))

    def test_a_new_record_starts_with_the_initial_value(self):
        new = "If(IsBlank(varOrderId), "
        for kind, options, literal in (
                ("text", {"initial": 'Sede "A"'}, '"Sede ""A"""'), ("long", {"initial": "Uno\nDos"}, '"Uno" & Char(10) & "Dos"'),
                ("number", {"initial": 2.5}, "2.5"), ("date", {"initial": "2026-12-24"}, "Date(2026, 12, 24)"),
                ("date", {"initial": date(2026, 12, 24)}, "Date(2026, 12, 24)"), ("bool", {"initial": True}, "true"),
                ("choice", {"options": ["A", "B"], "initial": "B"}, '"B"'),
                ("person", {"initial": "ana@example.com"}, '"ana@example.com"')):
            with self.subTest(kind=kind):
                field = one(kind, **options)
                self.assertIn(f"{new}{literal}, {OPEN}.Dato)", self.balanced(field.default()))
                props = next(n for n in walk(field.control()) if n["name"] == field.input)["props"]
                start = props.get("DefaultDate") or props["Default"]
                self.assertIn(literal, start)
                if kind == "person":        # the initial person is offered even when the account is inactive
                    self.assertIn(new + literal, props["Items"])

    def test_a_dropdown_that_holds_nothing_saves_the_initial_value(self):
        field = one("choice", options=["A", "B"], initial="B", required=True)
        self.assertIn(f'If(IsBlank(varOrderId), "B", {OPEN}.Dato)', field.value())
        self.assertIn(f'If(IsBlank(varOrderId), "B", {OPEN}.Dato)', field.error())
        self.assertNotIn("varOrderId), ", one("choice", options=["A", "B"]).default())    # without it, as before

    def test_people_are_the_active_ones_plus_the_stored_one(self):
        field = self.orders.field("Responsable")
        items = next(n for n in walk(field.control()) if n["name"] == field.input)["props"]["Items"]
        self.balanced(items[1:])
        self.assertIn("Filter(colUsuarios, Activo || Lower(Trim(Correo)) = storedMail)", items)
        self.assertIn('Nombre & " (" & Correo & ")"', items)

    def test_values(self):
        def value(name):
            return self.balanced(self.orders.field(name).value())
        self.assertEqual(value("Codigo"), "Trim(txtOrderFieldCodigo.Text)")
        self.assertEqual(value("Notas"), "TrimEnds(txtOrderFieldNotas.Text)")
        self.assertEqual(value("Peso"), "IfError(Value(Trim(txtOrderFieldPeso.Text)), Blank())")
        self.assertEqual(value("Entrega"), "dteOrderFieldEntrega.SelectedDate")
        self.assertEqual(value("Urgente"), "tglOrderFieldUrgente.Value")
        self.assertEqual(value("Estado"), f"With({{pickedValue: Coalesce(drpOrderFieldEstado.Selected.Value, {OPEN}."
                                          'Estado)}, If(pickedValue = "Sin seleccionar", Blank(), pickedValue))')
        self.assertIn('LookUp(colUsuarios, Nombre & " (" & Correo & ")" = pickedResponsable, Correo), pickedResponsable)',
                      value("Responsable"))


class Errors(Case):
    def test_rules_by_field(self):
        code = self.balanced(self.orders.field("Codigo").error())
        self.assertIn('IsBlank(Trim(txtOrderFieldCodigo.Text)), "Completa este campo."', code)
        self.assertIn('Len(Trim(txtOrderFieldCodigo.Text)) > 20, "Máximo de caracteres: " & 20 & "."', code)
        self.assertIn("LookUp(colPedidos, Lower(Trim(Codigo)) = Lower(Trim(txtOrderFieldCodigo.Text)) && "
                      "ID <> Coalesce(varOrderId, -1), ID)", code)
        self.assertIn('"Ya existe un pedido con este valor."', code)
        weight = self.balanced(self.orders.field("Peso").error())
        number = self.orders.field("Peso").value()
        self.assertIn(f"!IsBlank(Trim(txtOrderFieldPeso.Text)) && IsBlank({number})", weight)
        self.assertIn(f"!IsBlank({number}) && {number} < 0", weight)
        self.assertIn(f"!IsBlank({number}) && {number} > 99.5", weight)
        self.assertIn('"El valor máximo es " & 99.5 & "."', weight)
        self.assertIn('"Elige una opción."', self.orders.field("Estado").error())
        self.assertIn('"Elige una fecha."', one("date", required=True).error())
        self.assertIn('"Elige una persona."', one("person", required=True).error())
        self.assertIn('"Escribe un número válido."', one("number").error())

    def test_optional_fields_without_rules_have_no_error(self):
        for name in ("Entrega", "Responsable", "Urgente", "Notas"):
            self.assertEqual(self.orders.field(name).error(), '""')

    def test_an_optional_unique_value_may_be_blank_and_numbers_compare_as_numbers(self):
        self.assertIn("!IsBlank(Trim(txtOrderFieldDato.Text)) && !IsBlank(LookUp(", one("text", unique=True).error())
        self.assertIn("LookUp(colPedidos, Dato = IfError(", one("number", unique=True).error())

    def test_invalid_covers_the_chosen_fields(self):
        every = self.balanced(self.orders.invalid())
        for name in ("Codigo", "Cliente", "Estado", "Peso"):
            self.assertIn(f"OrderField{name}.", every)
        self.assertEqual(every.count(OPEN), 1)
        step = self.orders.invalid([self.orders.field("Cliente")])
        self.assertNotIn("Codigo", step)
        self.assertNotIn(OPEN, step)
        self.assertEqual(self.orders.invalid([self.orders.field("Notas")]), "false")


class Actions(Case):
    def test_save(self):
        save = self.balanced(self.orders.save("Navigate(scrOrderList)"))
        self.assertEqual(save.count(OPEN), 1)
        order = ["!(varRank >= 2)", "IsBlank(openRecord.ID)", "Set(varOrderTried, true)", "Set(varSaving, true)",
                 "If(GuardarPedido(varOrderId, ", "Navigate(scrOrderList)",
                 'MostrarAviso("error", "No se pudo guardar. Inténtalo de nuevo.", varErrorDatos)', "Set(varSaving, false)"]
        places = [save.index(part) for part in order]
        self.assertEqual(places, sorted(places))
        given = re.search(r"GuardarPedido\((.*)\),\n", save).group(1)
        self.assertEqual(given, ", ".join(["varOrderId", *(field.value("openRecord") for field in self.orders.fields)]))
        self.assertNotRegex(save, r"\bPatch\(|\bCollect\(")       # the screens write only through the data functions
        self.assertIn("Set(varOrderForm, false)", self.orders.save())

    def test_a_second_click_on_save_cannot_create_another_record(self):
        for after in (None, "Back()"):
            save = self.balanced(self.orders.save(after))
            keep = "If(IsBlank(openRecord.ID), Set(varOrderId, Max(colPedidos, ID)))"
            self.assertEqual(save.count(keep), 1)
            places = [save.index(part) for part in ("If(GuardarPedido(", '"Pedido agregado."', keep,
                                                    after or "Set(varOrderForm, false)", '"No se pudo guardar', "Set(varSaving, false)")]
            self.assertEqual(places, sorted(places))      # only after a write that worked, and before leaving
            # The message is chosen by the record that was open: the variable already holds the new one.
            self.assertIn('MostrarAviso("success", If(IsBlank(openRecord.ID), "Pedido agregado.", "Cambios guardados."), "")', save)
            self.assertEqual(save.count("Set(varOrderTried, true)"), 1)      # tpl_form._save replaces this statement
        self.assertIn("Set(varOrderId, Blank())", self.orders.open_new("modal"))

    def test_remove(self):
        remove = self.balanced(self.orders.remove("Navigate(scrOrderList)"))
        order = ["!(isAdmin)", "Set(varSaving, true)", "If(EliminarPedido(varOrderId)", '"Pedido eliminado."',
                 "Set(varOrderDelete, false)", "Navigate(scrOrderList)", "varErrorDatos", "Set(varSaving, false)"]
        places = [remove.index(part) for part in order]
        self.assertEqual(places, sorted(places))

    def test_open_for_create_and_edit(self):
        new, edit = self.balanced(self.orders.open_new()), self.balanced(self.orders.open_edit("ThisItem"))
        self.assertIn("Set(varOrderId, Blank())", new)
        self.assertIn("Set(varOrderId, ThisItem.ID)", edit)
        for formula in (new, edit):
            self.assertTrue(formula.startswith("If(varRank >= 2, "))
            self.assertIn("Set(varOrderTried, false)", formula)
            self.assertNotIn("varOrderStep", formula)    # only a form with steps reads it, and it sets it
            self.assertTrue(formula.endswith("Navigate(scrOrderForm))"))
            self.assertNotIn("Reset(", formula)      # the inputs live on another screen
        modal = self.balanced(self.orders.open_edit("ThisItem", form="modal"))
        self.assertLess(modal.index("Set(varOrderId"), modal.index("Reset("))
        self.assertIn("Set(varOrderForm, true)", modal)
        self.assertNotIn("Navigate", modal)
        with self.assertRaises(ValueError):
            self.orders.open_new(form="drawer")

    def test_reset_covers_every_input(self):
        self.assertEqual(self.orders.reset().split("; "), [f"Reset({f.input})" for f in self.orders.fields])

    def test_delete_confirmation(self):
        self.assertEqual(self.orders.open_delete("ThisItem"),
                         "If(isAdmin, Set(varOrderId, ThisItem.ID); Set(varOrderDelete, true))")
        self.assertEqual(self.orders.close_delete(), "Set(varOrderDelete, false)")

    def test_search_reads_text_like_fields_only(self):
        found = self.balanced(self.orders.search("Trim(txtSearch.Text)"))
        self.assertTrue(found.startswith("(IsBlank(Trim(txtSearch.Text)) || "))
        for part in ("in Codigo", "in Cliente", "in Estado", "in Notas", "Lower(Trim(Responsable))"):
            self.assertIn(part, found)
        for part in ("Peso", "Entrega", "Urgente"):
            self.assertNotIn(part, found)

    def test_the_title_is_always_searchable_by_the_text_it_shows(self):
        text = "Trim(txtSearch.Text)"
        for name, shown in (("Peso", 'Text(shownValue, "[$-en-US]#,##0")'), ("Entrega", '"[$-en-US]dd/mm/yyyy"'),
                            ("Urgente", '"Sí", "No"')):
            with self.subTest(name):
                found = self.balanced(make_orders(title=name).search(text))
                self.assertIn(f"With({{shownValue: {name}}}, ", found)
                self.assertIn(shown, found)
                self.assertNotIn("varOrderId", found)       # it reads the row, not the open record
                self.assertIn("in Cliente", found)
        for kind in ("number", "date", "bool"):
            alone = entity(key="Reading", collection="colLecturas", singular="lectura", plural="lecturas", gender="f",
                           title="Valor", fields=[field_def("Valor", "Valor", kind)])
            self.assertIn(f" || {text} in (", self.balanced(alone.search(text)))
        # 12345 is shown as 12,345: both ways of typing it find the record.
        self.assertIn(' & " " & Peso)', make_orders(title="Peso").search(text))


class Seeds(Case):
    ROW = {"Codigo": "P-1", "Cliente": "Bodega Sol", "Estado": "Pendiente", "Entrega": "2026-12-24", "Peso": 12.5,
           "Responsable": "ana@example.com", "Urgente": True, "Notas": "Frágil\nTocar timbre"}

    def test_a_complete_row_is_the_kit_seed(self):
        load = seed_records(self.orders, [self.ROW])
        expected = kit.seed("Pedidos", [{**self.ROW, "Notas": ["Frágil", "Tocar timbre"], "Id": 1}])
        self.assertEqual(load, expected)
        self.assertEqual(seed_records(self.orders, [{**self.ROW, "Entrega": date(2026, 12, 24)}]), load)

    def test_missing_values_are_blank_and_false(self):
        load = seed_records(self.orders, [self.ROW, {"Codigo": "P-2", "Cliente": "Luz", "Estado": "Entregado"}])
        self.assertIn('{ID: 2, Codigo: "P-2", Cliente: "Luz", Estado: "Entregado", Entrega: Blank(), Peso: Blank(), '
                      "Responsable: Blank(), Urgente: false, Notas: Blank()}", load)
        self.assertNotIn("Filter(", load)

    def test_a_column_without_values_still_has_a_type(self):
        for rows in ([], [{"Codigo": "P-2", "Cliente": "Luz", "Estado": "Entregado"}]):
            load = self.balanced(seed_records(self.orders, rows))
            self.assertIn("{ID: 0, ", load)
            self.assertIn("Entrega: Date(2000, 1, 1), Peso: 0, ", load)
            self.assertIn("ID > 0)", load)

    def test_ids_can_be_given(self):
        load = seed_records(self.orders, [{**self.ROW, "ID": 7}, {**self.ROW, "Codigo": "P-2"}])
        self.assertIn("{ID: 7,", load)
        self.assertIn("{ID: 8,", load)

    def test_bad_rows_name_the_row_and_the_field(self):
        for change, words in [
            ({"Otro": 1}, "Otro"), ({"Codigo": None}, "Codigo"), ({"Codigo": " "}, "Codigo"), ({"Codigo": 3}, "Codigo"),
            ({"Codigo": "x" * 21}, "Codigo"), ({"Codigo": "2026-01-01"}, "Codigo"), ({"Estado": "Perdido"}, "Estado"),
            ({"Entrega": "24/12/2026"}, "Entrega"), ({"Entrega": "2026-02-30"}, "Entrega"), ({"Peso": "12"}, "Peso"),
            ({"Peso": True}, "Peso"), ({"Peso": -1}, "Peso"), ({"Peso": 100}, "Peso"), ({"Responsable": "Ana"}, "Responsable"),
            ({"Urgente": "Sí"}, "Urgente"), ({"ID": 0}, "ID"),
        ]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, f"row 1.*{words}"):
                seed_records(self.orders, [{**self.ROW, **change}])
        with self.assertRaisesRegex(ValueError, "row 2.*Codigo"):
            seed_records(self.orders, [self.ROW, {**self.ROW, "Codigo": "p-1 "}])
        with self.assertRaisesRegex(ValueError, "row 2.*ID"):
            seed_records(self.orders, [{**self.ROW, "ID": 2}, {**self.ROW, "Codigo": "P-2", "ID": 2}])


class Records(Case):
    """field_def(kind="record"): the ID of the parent is stored and its title is shown."""

    def lines(self, parent=None, required=True, **options):
        return entity(key="Line", collection="colEntregas", singular="entrega", plural="entregas", gender="f", title="Guia",
                      fields=[field_def("Guia", "Guía", "text", required=True),
                              field_def("PedidoID", "Pedido", "record", entity=parent or self.orders, required=required,
                                        **options)])

    def test_the_definition_is_checked(self):
        cases = [({}, "entity"), ({"entity": "colPedidos"}, "entity"), ({"entity": self.orders, "minimum": 1}, "minimum"),
                 ({"entity": self.orders, "unique": True}, "unique"), ({"entity": self.orders, "options": ["A"]}, "options"),
                 ({"entity": self.orders, "initial": 0}, "initial"), ({"entity": self.orders, "initial": "P-1"}, "initial")]
        for options, words in cases:
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, words):
                field_def("PedidoID", "Pedido", "record", **options)
        with self.assertRaisesRegex(ValueError, "entity"):
            field_def("PedidoID", "Pedido", "number", entity=self.orders)

    def test_it_shows_the_title_and_says_when_the_parent_is_gone(self):
        shown = self.balanced(self.lines().field("PedidoID").display("ThisItem"))
        self.assertEqual(shown, 'With({shownValue: ThisItem.PedidoID}, If(IsBlank(shownValue), "Sin dato", '
                                'Coalesce(LookUp(colPedidos, ID = shownValue, Coalesce(Codigo, "Sin dato")), '
                                '"Este pedido ya no existe.")))')
        visits = make_orders(title="Entrega", texts={"date_format": "mm/dd/yyyy", "missing": "Gone."})
        shown = self.balanced(self.lines(visits).field("PedidoID").display("ThisItem"))
        self.assertIn('"[$-en-US]mm/dd/yyyy"', shown)       # the parent's own words and format
        self.assertIn('"Gone."', shown)

    def test_a_parent_can_be_named_by_its_own_parent(self):
        lines = self.lines()
        notes = entity(key="Note", collection="colNotas", singular="nota", plural="notas", gender="f", title="EntregaID",
                       fields=[field_def("EntregaID", "Entrega", "record", entity=make_orders(
                           key="Trip", collection="colViajes", title="PedidoID", subtitle=None, status=None,
                           fields=[lines.field("PedidoID")]))])
        shown = self.balanced(notes.title.display("ThisItem"))
        self.assertLess(shown.index("LookUp(colViajes"), shown.index("LookUp(colPedidos"))
        found = self.balanced(notes.search("Trim(txtSearch.Text)"))
        self.assertIn("EntregaID in ", found)

    def test_the_input_is_the_searchable_list_of_the_library(self):
        node = next(n for n in walk(self.lines().field("PedidoID").control()) if n["name"] == "cmbLineFieldPedidoID")
        self.assertTrue(node["control"].startswith("ModernCombobox@"))
        props = node["props"]
        self.assertEqual((props["SelectMultiple"], props["IsSearchable"]), ("=false", "=true"))
        self.assertIn("ForAll(Sort(colPedidos, Codigo), {ID: ID, Value: ", props["Items"])
        self.assertNotIn("Cliente", props["Items"])             # the code is unique: it needs nothing else
        self.assertEqual(props["AccessibleLabel"], '="Pedido, obligatorio"')
        self.assertIn("lblLineErrorPedidoID.Visible", props["BorderColor"])

    def test_the_subtitle_joins_a_title_that_may_repeat(self):
        clients = make_orders(title="Cliente", subtitle="Codigo")
        self.assertIn('" · "', self.lines(clients).field("PedidoID")._items())
        self.assertNotIn('" · "', self.lines(make_orders(title="Cliente", subtitle=None)).field("PedidoID")._items())
        self.assertNotIn('" · "', self.lines(clients).field("PedidoID").display("ThisItem"))

    def test_only_an_optional_one_can_be_left_out(self):
        self.assertNotIn("ID: 0", self.lines().field("PedidoID")._items())
        self.assertIn('{ID: 0, Value: "Sin seleccionar"}', self.lines(required=False).field("PedidoID")._items())

    def test_it_saves_the_number_of_the_row(self):
        for required in (True, False):
            value = self.balanced(self.lines(required=required).field("PedidoID").value("openRecord"))
            self.assertIn("Coalesce(cmbLineFieldPedidoID.Selected.ID, openRecord.PedidoID, 0)", value)
            self.assertIn("Blank()", value)

    def test_save_refuses_a_parent_that_does_not_exist(self):
        for required in (True, False):
            lines = self.lines(required=required)
            error = self.balanced(lines.field("PedidoID").error("openRecord"))
            self.assertIn("pickedPedidoID <> 0 && CountIf(colPedidos, ID = pickedPedidoID) = 0", error)
            self.assertIn('"Este pedido ya no existe."', error)
            self.assertEqual('"Elige una opción."' in error, required)
            save = self.balanced(lines.save())
            self.assertLess(save.index("CountIf(colPedidos"), save.index("Set(varSaving, true)"))

    def test_the_search_finds_the_parents_once_and_not_once_per_row(self):
        text = "Trim(txtSearch.Text)"
        lines = self.lines()
        rule, scope = lines.search(text, shared=True), lines.search_scope(text, "FORMULA")
        self.assertIn("PedidoID in hitsPedidoID.ID", rule)
        self.assertNotIn("LookUp", rule)
        self.assertEqual(self.balanced(scope), f"With({{hitsPedidoID: Filter(colPedidos, !IsBlank({text}) && "
                                               f"{text} in Codigo)}}, FORMULA)")
        self.assertIn(f"PedidoID in Filter(colPedidos, !IsBlank({text}) && {text} in Codigo).ID", lines.search(text))
        self.assertEqual(self.orders.search_scope(text, "FORMULA"), "FORMULA")
        self.assertEqual(self.orders.search(text, shared=True), self.orders.search(text))

    def test_sample_rows_hold_the_id(self):
        good = {"Guia": "G-1", "PedidoID": 3}
        self.assertIn("PedidoID: 3", seed_records(self.lines(), [good]))
        self.assertIn("PedidoID: 0", seed_records(self.lines(required=False), [{"Guia": "G-1"}]))      # typed, no value
        for wrong in (0, -1, 1.5, 2.0, True, "3", "P-1"):
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, "row 1.*PedidoID"):
                seed_records(self.lines(), [{**good, "PedidoID": wrong}])
        with self.assertRaisesRegex(ValueError, "PedidoID is required"):
            seed_records(self.lines(), [{"Guia": "G-1"}])


class SeveralEntities(Case):
    def test_nothing_is_shared_even_with_nested_keys(self):
        """Order + LineCodigo and OrderLine + Codigo would both be txtOrderLineCodigo without the marker."""
        fields = [field_def(n, n, "choice", options=["A"]) for n in ("Codigo", "LineCodigo", "ErrorCodigo", "Code")]
        built = [make_orders(key=key, fields=fields, title="Codigo", subtitle=None, status=None)
                 for key in ("Order", "OrderLine", "Orderline2", "OrderForm")]
        for i, a in enumerate(built):
            for b in built[i + 1:]:
                self.assertEqual(names(a) & names(b), set())
                self.assertEqual({a.var(s) for s in a.STATE} & {b.var(s) for s in b.STATE}, set())

    def test_names_of_one_entity_are_unique(self):
        nodes = [n["name"].casefold() for f in self.orders.fields for n in walk(f.control())]
        nodes += [n["name"].casefold() for n in walk(self.orders.status.badge())]
        self.assertEqual(len(nodes), len(set(nodes)))


class StrictValidation(Case):
    """Scratch screens with every control, action and badge, in two looks."""

    def scratch(self, e, subject, form):
        go = [kit.child(kit.button("btnSave", e.texts["save"], e.save(), "primary", 180, 40), 0, "Start"),
              kit.child(kit.button("btnRemove", e.texts["delete"], e.remove(), "danger", 180, 40), 0, "Start"),
              kit.child(kit.button("btnNew", e.texts["new"], e.open_new("modal"), "outline", 180, 40), 0, "Start"),
              kit.child(kit.button("btnEdit", e.texts["edit"], e.open_edit(f"First({e.collection})", "modal"),
                                   "outline", 180, 40), 0, "Start"),
              kit.child(kit.button("btnDelete", e.texts["delete_title"], e.open_delete(f"First({e.collection})"),
                                   "outline", 240, 40), 0, "Start")]
        for node in go[:2]:
            node["props"]["DisplayMode"] = "=If(varSaving, DisplayMode.Disabled, DisplayMode.Edit)"
        shown = [kit.T(f"lblShown{i}", "=" + f.display(), "Body") for i, f in enumerate(e.fields)]
        count = kit.T("lblCount", f'="" & CountIf({e.collection}, {e.search("Trim(txtFind.Text)")})', "Caption")
        badges = [kit.child(f.badge(), 0, "Start") for f in e.fields if f.kind == "choice"]
        state = kit.T("lblState", f"=If({e.var('Form')} || {e.var('Delete')}, \"\" & {e.var('Tried')}, \"\")", "Caption")
        controls = [kit.child(f.control(), 0, "Stretch") for f in e.fields]
        find = kit.child(kit.bounded_search(kit.search_box("Find", e.texts["search"], e.texts["search"])), 0)
        page = kit.V("conPage", [find, count, state,
                                 *shown, *badges, *controls, *go, pb.scroll_end("rctEnd", 24)], 12,
                     x=0, y=0, w="Parent.Width", h="Parent.Height", pad=(24, 24, 2, 24))
        page["props"]["LayoutOverflowY"] = "=LayoutOverflow.Scroll"
        return pb.screen(form, [page, *kit.toast_layer()], fill="=varTheme.Color.Background", subject=subject)

    def test_every_control_and_action_passes(self):
        visits = make_orders(key="Visit", collection="colVisitas", singular="cita", plural="citas", gender="f",
                             can_edit="hasAccess", fields=[
                                 *order_fields(), field_def("Área", 'Área "clave"', "choice", options=["Norte", "Sur"]),
                                 field_def("Apoyo", "Apoyo", "person", required=True),
                                 field_def("Tono", "Tono", "choice", options={
                                     "a": "neutral", "b": "primary", "c": "info", "d": "success", "e": "warning",
                                     "f": "danger"}),
                                 field_def("Numero", "Número", "number", required=True, unique=True)])
        people = tpl_source.Table("colUsuarios", tpl_source.Source("Usuarios", sample=True), tuple(
            (name, "bool" if name == "Activo" else "text") for name in PEOPLE[0]), "Usuario", saves=False, removes=False)
        for look in ({}, dict(radii=(0, 4, 20), font="Georgia", canvas="#F4F4F0")):
            theme = register(**look)
            if look:
                theme["dark"] = kit.theme_mode(kit.DARK_PALETTE, radii=look["radii"], font=look["font"])
            with self.subTest(look=look), tempfile.TemporaryDirectory() as tmp:
                init = pb.app_startup(*theme.values(), loads=[
                    tpl_source.Load(people, kit.local_demo_users(PEOPLE, "Usuarios", {"Base": "Callao", "Color": "#3B5B92"})),
                    seed_records(self.orders, [Seeds.ROW]), seed_records(visits, [])],
                    formulas={"myAccount": "LookUp(colUsuarios, Correo = User().Email)", "isAdmin": "varRank = 3",
                              "varRank": 'If(myAccount.Rol = "Admin", 3, 1)', "hasAccess": "varLoaded && varRank > 0"})
                path = Path(tmp) / "Scratch.pa.yaml"
                pb.write_app([self.scratch(self.orders, "OrderForm", "scrOrderForm"),
                              self.scratch(visits, "VisitForm", "scrVisitForm")], path, init,
                             palette={k: kit.LIGHT_HEX[k] for k in ("Canvas", "Surface", "Ink", "Accent")})
                manifest = json.loads((Path(tmp) / "Scratch.components.json").read_text(encoding="utf-8"))
                self.assertFalse([n for n, entry in manifest.items() if "Field" in n and entry.get("custom")])
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    code = validate.main(["--strict", str(path)])
                self.assertEqual(code, 0, out.getvalue())
                self.assertIn("0 error(s), 0 warning(s)", out.getvalue())


if __name__ == "__main__":
    unittest.main()
