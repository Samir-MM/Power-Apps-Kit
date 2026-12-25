"""The record detail template: three layouts, related lists, delete with linked rows, edit and the missing record."""
import re
import sys
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_templates_base import LOOKS, ROLES, TemplateCase, kit, named, nodes, state, templates  # noqa: E402
from test_templates_list import ROW, STATES, make_orders, stub  # noqa: E402
import tpl_base as base  # noqa: E402
from layout_sim import Layout  # noqa: E402
import tpl_detail  # noqa: E402
import tpl_form  # noqa: E402
from tpl_entity import WRITE_MODE, entity, field_def, seed_records  # noqa: E402

LAYOUTS = ("single", "tabs", "panel")
FORMS = ("screen", "modal", None)
RECORD = "LookUp(colPedidos, ID = varOrderId)"


def make_lines(**changes):
    options = dict(key="Line", collection="colEntregas", singular="entrega", plural="entregas", gender="f", title="Guia",
                   subtitle="Destino", status="Estado", fields=[
                       field_def("Guia", "Guía", "text", required=True), field_def("Destino", "Destino", "text"),
                       field_def("PedidoID", "Pedido", "number"), field_def("Fecha", "Fecha", "date"),
                       field_def("Bultos", "Bultos", "number"), field_def("Chofer", "Chofer", "person"),
                       field_def("Estado", "Estado", "choice", options=STATES)])
    return entity(**{**options, **changes})


def make_bills():
    return entity(key="Bill", collection="colFacturas", singular="factura", plural="facturas", gender="f", title="Numero",
                  fields=[field_def("Numero", "Número", "text"), field_def("PedidoID", "Pedido", "number")])


def small(*names, **changes):
    """The example order with only these fields."""
    options = dict(subtitle=None, status=None, fields=[f for f in make_orders().fields if f.name in names])
    return make_orders(**{**options, **changes})


def props(screen, name):
    return named(screen, name)["props"]


def names_of(root):
    return {n["name"] for n in (nodes(root) if "on_visible" in root else base.walk(root))}


class DetailCase(TemplateCase):
    def setUp(self):
        self.orders, self.lines, self.bills = make_orders(), make_lines(), make_bills()
        self.two = [dict(entity=self.lines, field="PedidoID", title="Entregas"),
                    dict(entity=self.bills, field="PedidoID", title="Facturas")]
        self.init = self.start()

    def start(self, look=None, order=None):
        return state(look, loads=[seed_records(order or self.orders, [ROW] if order is None else []),
                                  seed_records(self.lines, [dict(Guia="G-1", PedidoID=1)]), seed_records(self.bills, [])])

    def detail(self, record=None, layout="single", **kw):
        return templates.detail_screen(record or self.orders, **{**dict(layout=layout, roles=ROLES), **kw})

    def check(self, *screens, init=None):
        text = "\n".join(v for s in screens for n in nodes(s) for v in n["props"].values())
        targets = sorted(set(re.findall(r"Navigate\((scr\w+)\)", text)) - {s["name"] for s in screens})
        return self.assert_valid(init or self.init, *screens, *map(stub, targets))


class Access(DetailCase):
    def test_the_app_can_limit_who_opens_the_detail(self):
        rule = templates.screen_access("Pedidos")
        screen = self.detail(allowed=rule, form="modal", related=self.two)
        self.assertEqual(props(screen, "conPage")["Visible"], "=" + rule)
        self.assertEqual(props(screen, "conNoAccess")["Visible"], f"=!({rule})")
        for name in ("conAsk", "conLinkedRows", "conOrderDialog"):
            self.assertTrue(props(screen, name)["Visible"].startswith(f"={rule} && "), name)
        self.check(screen)
        for wrong in ("", "=isAdmin", None):
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, "allowed"):
                self.detail(allowed=wrong)


class Validation(DetailCase):
    def test_every_layout_look_and_related_list(self):
        for look_name, look in LOOKS.items():
            init = self.start(look)
            for layout in LAYOUTS:
                for related in ((), self.two[:1], self.two):
                    with self.subTest(look=look_name, layout=layout, related=len(related)):
                        self.check(self.detail(layout=layout, related=related), init=init)

    def test_every_form_value(self):
        for layout in LAYOUTS:
            for form in FORMS:
                with self.subTest(layout=layout, form=form):
                    self.check(self.detail(layout=layout, form=form, related=self.two))

    def test_records_with_few_fields(self):
        cases = {
            "one": small("Codigo"), "two": small("Codigo", "Estado", status="Estado"),
            "four": small("Codigo", "Cliente", "Estado", "Entrega", subtitle="Cliente", status="Estado"),
            "heading only": small("Codigo", "Cliente", "Estado", subtitle="Cliente", status="Estado"),
            "no side": small("Codigo", "Peso", "Notas"), "status as title": small("Estado", title="Estado", status="Estado"),
        }
        for name, record in cases.items():
            init = self.start(order=record)
            for layout in LAYOUTS:
                # What changes with a related list is where the few fields go: two cases show it.
                for related in ((), self.two[:1]) if name in ("one", "four") else ((),):
                    with self.subTest(name, layout=layout, related=len(related)):
                        screen = self.detail(record, layout, related=related)
                        self.check(screen, init=init)
                        for item in record.fields:      # every field is told somewhere
                            self.assertIn(f"openRecord.{item.name}", str([n["props"] for n in nodes(screen)]))

    def test_many_fields_with_long_labels_and_options(self):
        kinds = ("text", "date", "choice", "person", "number", "bool", "long")
        wide = make_orders(fields=[*make_orders().fields, *(
            field_def(f"Dato{i}", f"Un dato con un nombre bastante largo número {i}", kind, section=f"Grupo {i // 6}",
                      options={"Pendiente de aprobación por la gerencia de operaciones": "warning", "Listo": "success"}
                      if kind == "choice" else None) for i, kind in enumerate(kinds * 2))])
        init = self.start(order=wide)
        for layout in LAYOUTS:
            with self.subTest(layout):
                self.check(self.detail(wide, layout, related=self.two), init=init)

    def test_the_five_templates_of_one_entity_in_one_app(self):
        for form in ("screen", "modal"):
            with self.subTest(form):
                self.check(templates.list_screen(self.orders, form=form, roles=ROLES),
                           self.detail(form=form, related=self.two), templates.list_screen(self.lines, roles=ROLES),
                           self.detail(self.lines, "panel"),
                           *([templates.form_screen(self.orders, roles=ROLES)] if form == "screen" else []))

    def test_a_list_twice_and_a_list_of_the_same_entity(self):
        tree = make_orders(fields=[*make_orders().fields, field_def("PadreID", "Origen", "number")])
        twice = [dict(entity=self.lines, field="PedidoID", title="Entregas"),
                 dict(entity=self.lines, field="Bultos", title="Otras"), dict(entity=tree, field="PadreID", title="Copias")]
        for layout in LAYOUTS:
            with self.subTest(layout):
                self.check(self.detail(tree, layout, related=twice), init=self.start(order=tree))

    def test_quotes_stay_valid(self):
        fields = [field_def("Codigo", 'Código "interno"', "text"), field_def("Peso", "Peso", "number", section='Zona "A"'),
                  field_def("Notas", "Notas", "long", section='Zona "B"')]
        quoted = make_orders(fields=fields, subtitle=None, status=None, texts={"delete": 'Borrar "ya"', "cancel": 'No "aún"'})
        related = [dict(entity=self.lines, field="PedidoID", title='Las "entregas"')]
        for layout in LAYOUTS:
            self.check(self.detail(quoted, layout, related=related, texts={"linked": ('"No"', '{name} "tiene" {links}')}),
                       init=self.start(order=quoted))


class Structure(DetailCase):
    def test_the_three_layouts_are_different_structures(self):
        built = {layout: names_of(self.detail(layout=layout, related=self.two)) for layout in LAYOUTS}
        for own, layout in (("conLines1", "single"), ("conTabs", "tabs"), ("conSide", "panel")):
            for other, names in built.items():
                (self.assertIn if other == layout else self.assertNotIn)(own, names)

    def test_every_field_is_told_once(self):
        for layout in LAYOUTS:
            shown = [n["name"] for n in nodes(self.detail(layout=layout)) if n["name"].startswith("lblValue")]
            self.assertEqual(len(shown), len(set(shown)))
            told = {"lblValue" + base.slug(f) for f in self.orders.fields if f.name not in ("Codigo", "Cliente", "Estado")}
            self.assertEqual(set(shown) - {"lblValueEstado"}, told, layout)
            self.assertEqual("lblValueEstado" in shown, layout == "panel")

    def test_values_are_text_and_never_inputs(self):
        for layout in LAYOUTS:
            for node in nodes(self.detail(layout=layout, related=self.two)):
                self.assertNotRegex(node["control"], "TextInput|DropDown|ComboBox|DatePicker|Toggle", node["name"])

    def test_long_values_wrap_and_blank_ones_are_quiet(self):
        for layout in LAYOUTS:
            screen = self.detail(layout=layout)
            for name in ("lblTitle", "lblValueNotas"):
                self.assertEqual(props(screen, name)["AutoHeight"], "=true")
                self.assertNotIn("…", props(screen, name)["Text"])
            value = props(screen, "lblValueNotas")
            self.assertIn('"Sin dato"', value["Text"])
            self.assertIn("If(IsBlank(openRecord.Notas), varTheme.Color.Muted, varTheme.Color.Ink)", value["Color"])
            self.assertIn("!IsBlank(openRecord.Responsable)", props(screen, "avaValueResponsable")["Visible"])

    def test_a_blank_status_or_subtitle_is_told_with_its_name(self):
        for layout in LAYOUTS:
            screen = self.detail(layout=layout)
            chip = 'If(IsBlank(openRecord.Estado), "Estado: ", "") & Coalesce(openRecord.Estado, "Sin dato")'
            for name, key in (("lblStatus", "Text"), ("lblStatus", "AccessibleLabel"), ("conStatus", "Width")):
                self.assertIn(chip, props(screen, name)[key], (layout, name, key))
            self.assertIn('If(IsBlank(openRecord.Cliente), "Cliente: ", "") & Coalesce(openRecord.Cliente, "Sin dato")',
                          props(screen, "lblSubtitle")["Text"])
            for name in ("conStatus", "lblSubtitle", "conMeta"):      # never gone because of a blank
                self.assertNotIn("IsBlank", props(screen, name).get("Visible", ""), (layout, name))
        # The side card tells the status when it is beside the content.
        only = self.detail(small("Codigo", "Estado", "Peso", status="Estado"), "panel")
        self.assertEqual(props(only, "conMeta")["Visible"], "=App.Width < 1000")

    def test_the_height_of_a_badge_row_leaves_a_hidden_text_out(self):
        for layout in LAYOUTS:
            orders = self.orders if layout == "panel" else make_orders(status=None)
            screen = self.detail(orders, layout)
            text = "lblValueEstado"
            self.assertEqual(props(screen, "conValueEstado")["Height"],
                             f"=Max(26, If({text}.Visible, {text}.Height, 0)) + 4")
            self.assertEqual(props(screen, "conValueResponsable")["Height"], "=Max(28, lblValueResponsable.Height) + 4")

    def test_a_formula_looks_the_record_up_once(self):
        for layout in LAYOUTS:
            for node in nodes(self.detail(layout=layout, related=self.two)):
                for key, value in node["props"].items():
                    self.assertLessEqual(value.count(RECORD), 1, (node["name"], key))
                    if "openRecord" in value:
                        self.assertIn("{openRecord: " + RECORD, value, (node["name"], key))

    def test_tabs_hold_a_section_or_a_list_and_belong_to_the_record(self):
        screen = self.detail(layout="tabs", related=self.two)
        titles = ["Datos generales", "Observaciones", "Entregas", "Facturas"]
        self.assertEqual([props(screen, f"btnTabs{i}")["Text"] for i in range(4)], [f'="{t}"' for t in titles])
        current = 'If(varOrderTab.Row = varOrderId, varOrderTab.Name, "Datos generales")'
        for name, title in zip(("conTab1", "conTab2", "conBlockRel1", "conBlockRel2"), titles):
            self.assertEqual(props(screen, name)["Visible"], f'={current} = "{title}" && !conEmpty.Visible')
        self.assertEqual(props(screen, "btnTabs2")["OnSelect"], '=Set(varOrderTab, {Row: varOrderId, Name: "Entregas"})')

    def test_one_part_needs_no_tabs(self):
        screen = self.detail(small("Codigo", "Peso"), "tabs")
        self.assertNotIn("conTabs", names_of(screen))
        self.assertEqual(props(screen, "conTab1")["Visible"], "=!conEmpty.Visible")
        self.assertIn("lblRel1", names_of(self.detail(small("Codigo"), "tabs", related=self.two[:1])))

    def test_the_side_card_holds_status_people_and_dates(self):
        screen = self.detail(layout="panel")
        side = names_of(named(screen, "conSide"))
        self.assertEqual({n for n in side if n.startswith("conData")}, {"conDataEstado", "conDataResponsable", "conDataEntrega"})
        self.assertFalse(side & names_of(named(screen, "conMain")))
        for prop, wide in (("Width", "320"), ("AlignInContainer", "AlignInContainer.Start")):
            self.assertTrue(props(screen, "conSide")[prop].startswith("=If(App.Width < 1000, "))
            self.assertTrue(props(screen, "conSide")[prop].endswith(wide + ")"))
        self.assertIn("App.Width < 1000", props(screen, "conStatus")["Visible"])      # stacked, the heading tells it
        self.assertEqual(props(screen, "conDataEstado")["Visible"], "=!(App.Width < 1000)")

    def test_related_lists_go_after_the_side_card(self):
        page = [n["name"] for n in named(self.detail(layout="panel", related=self.two), "conPage")["children"]]
        self.assertEqual(page[:5], ["conHeading", "rctHeading", "conColumns", "conBlockRel1", "conBlockRel2"])

    def test_four_fields_leave_no_empty_column(self):
        four = small("Codigo", "Cliente", "Estado", "Entrega", subtitle="Cliente", status="Estado")
        for related in ((), self.two):
            names = names_of(self.detail(four, "panel", related=related))
            self.assertIn("conFacts", names)
            self.assertFalse(names & {"conSide", "conMain", "conStatus"})


class Related(DetailCase):
    def test_the_rows_of_the_open_record_and_nothing_else(self):
        for layout in LAYOUTS:
            screen = self.detail(layout=layout, related=self.two)
            self.assertEqual(props(screen, "galRel1")["Items"],
                             "=Sort(Filter(colEntregas, PedidoID = varOrderId), ID, SortOrder.Descending)")
            row = named(screen, "galRel1")
            self.assertFalse([n["name"] for n in base.walk(row) if "OnSelect" in n["props"]])      # read only
            self.assertNotIn("ThisItem.PedidoID", str([n["props"] for n in base.walk(row)]))

    def test_the_empty_state_and_the_count(self):
        screen = self.detail(related=self.two)
        count = "CountIf(colEntregas, PedidoID = varOrderId)"
        self.assertEqual(props(screen, "conNoneRel1")["Visible"], f"={count} = 0")
        self.assertEqual(props(screen, "conHeadRel1")["Visible"], f"=!(App.Width < 800) && {count} > 0")
        self.assertEqual(props(screen, "lblNoneRel1")["Text"], '="Todavía no hay entregas"')
        self.assertIn('rowCount & " entregas"', props(screen, "lblCountRel1")["Text"])

    def test_a_long_list_scrolls_inside(self):
        gallery = props(self.detail(related=self.two), "galRel1")
        self.assertIn("Min(CountIf(colEntregas, PedidoID = varOrderId), 8)", gallery["Height"])
        self.assertEqual(gallery["ShowScrollbar"], "=CountIf(colEntregas, PedidoID = varOrderId) > 8")
        self.assertNotIn(",", gallery["TemplateSize"])

    def test_the_subtitle_of_the_rows_can_be_any_type(self):
        for name in ("Estado", "Chofer", "Fecha", "Bultos"):
            for status in ("Estado", None):
                with self.subTest(name, status=status):
                    lines = make_lines(subtitle=name, status=status)
                    screen = self.detail(related=[dict(entity=lines, field="PedidoID", title="Entregas")])
                    self.assertEqual(self.heads(screen).count(name), 1)
                    self.check(screen)

    def heads(self, screen):
        return [n["name"][len("lblHead"):-len("Rel1")] for n in named(screen, "conHeadRel1")["children"]]

    def chosen(self, names):
        return self.detail(related=[{**self.two[0], "columns": names}])

    def test_the_app_chooses_the_columns_of_the_rows(self):
        self.assertEqual(self.heads(self.detail(related=self.two)), ["Guia", "Destino", "Fecha", "Bultos", "Estado"])
        for names, shown in ((["Guia", "Estado", "Fecha"], ["Guia", "Estado", "Fecha"]),
                             (["Fecha", "Chofer"], ["Guia", "Fecha", "Chofer"]), ([], ["Guia"])):
            with self.subTest(names):
                screen = self.chosen(names)
                self.assertEqual(self.heads(screen), shown)
                row = str([n["props"] for n in base.walk(named(screen, "galRel1"))])
                for absent in {"Destino", "Estado", "Fecha", "Chofer", "Bultos"} - set(shown):
                    self.assertNotIn("ThisItem." + absent, row)
                self.check(screen)

    def test_wrong_columns_say_which_ones_are_valid(self):
        with self.assertRaises(ValueError) as wrong:
            self.chosen(["Nada"])
        for valid in ("Guia", "Destino", "Fecha", "Bultos", "Chofer", "Estado"):
            self.assertIn(valid, str(wrong.exception))
        self.assertNotIn("PedidoID", str(wrong.exception))        # it would repeat the parent in every row
        for names in ("Fecha", ["Fecha", "Fecha"], ["PedidoID"], [3], [["Fecha"]], 3, None):
            with self.subTest(names), self.assertRaisesRegex(ValueError, "columns"):
                self.chosen(names)
        many = make_lines(fields=[*make_lines().fields, field_def("Placa", "Placa", "text")])
        with self.assertRaisesRegex(ValueError, "columns"):
            self.detail(related=[dict(entity=many, field="PedidoID", title="Entregas",
                                      columns=["Destino", "Fecha", "Bultos", "Chofer", "Estado", "Placa"])])

    def closed(self, layout="single", **kw):
        rule = templates.screen_access("Pedidos")
        return self.detail(layout=layout, related=[{**self.two[0], "allowed": rule}, self.two[1]], **kw), rule

    def test_closed_rows_hide_their_section(self):
        for layout in ("single", "panel"):
            screen, rule = self.closed(layout)
            self.assertEqual(props(screen, "conBlockRel1")["Visible"], f"={rule} && !conEmpty.Visible")
            self.assertEqual(props(screen, "conBlockRel2")["Visible"], "=!conEmpty.Visible")
            self.check(screen)
        either = self.detail(related=[{**self.two[0], "allowed": "isAdmin || varRank = 2"}])
        self.assertEqual(props(either, "conBlockRel1")["Visible"], "=(isAdmin || varRank = 2) && !conEmpty.Visible")

    def test_a_closed_tab_is_not_offered_and_cannot_stay_open(self):
        screen, rule = self.closed("tabs")
        shown = {props(screen, f"btnTabs{i}")["Text"]: props(screen, f"conTabs{i}").get("Visible") for i in range(4)}
        self.assertEqual(shown, {'="Datos generales"': None, '="Observaciones"': None, '="Entregas"': "=" + rule,
                                 '="Facturas"': None})
        self.assertTrue(props(screen, "conBlockRel1")["Visible"].startswith(f"={rule} && "))
        # The tab that was open before the permission changed no longer counts.
        self.assertIn(f'!(varOrderTab.Name = "Entregas" && !({rule}))', props(screen, "conTab1")["Visible"])
        self.assertNotIn("Visible", props(self.detail(layout="tabs", related=self.two), "conTabs2"))
        self.check(screen)

    def test_the_tab_bar_goes_when_one_part_is_left(self):
        one = self.detail(small("Codigo", "Peso"), "tabs", related=[{**self.two[0], "allowed": "isAdmin"}])
        self.assertEqual(props(one, "conTabBar")["Visible"], "=isAdmin && !conEmpty.Visible")
        lists = [{**self.two[0], "allowed": "isAdmin"}, {**self.two[1], "allowed": "varRank = 2"}]
        none = self.detail(small("Codigo"), "tabs", related=lists)        # no section: the first open list starts
        self.assertEqual(props(none, "conTabBar")["Visible"], "=(isAdmin || varRank = 2) && !conEmpty.Visible")
        self.assertIn('If(isAdmin, "Entregas", "Facturas")', props(none, "conBlockRel2")["Visible"])
        self.check(one, init=self.start(order=small("Codigo", "Peso")))
        self.check(none, init=self.start(order=small("Codigo")))

    def test_the_condition_of_the_rows_is_checked(self):
        for wrong in ("", "=isAdmin", None, True):
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, "allowed"):
                self.detail(related=[{**self.two[0], "allowed": wrong}])

    def linked(self, parent=None, **changes):
        """Lines that point to their order with a field of kind record."""
        fields = [f if f.name != "PedidoID" else field_def("PedidoID", "Pedido", "record", entity=parent or self.orders)
                  for f in make_lines().fields]
        return make_lines(fields=fields, **changes)

    def test_the_link_can_be_a_record(self):
        lines = self.linked()
        for layout in LAYOUTS:
            for form in FORMS:
                with self.subTest(layout=layout, form=form):
                    screen = self.detail(layout=layout, form=form, related=[dict(entity=lines, field="PedidoID", title="Entregas")])
                    self.assertEqual(props(screen, "galRel1")["Items"],
                                     "=Sort(Filter(colEntregas, PedidoID = varOrderId), ID, SortOrder.Descending)")
                    self.assertNotIn("PedidoID", self.heads(screen))
                    self.check(screen, templates.detail_screen(lines, layout=layout, form=form, roles=ROLES))

    def test_the_link_must_point_to_the_entity_of_the_detail(self):
        lines = self.linked(parent=self.bills)
        with self.assertRaisesRegex(ValueError, "PedidoID.*Bill.*Order"):
            self.detail(related=[dict(entity=lines, field="PedidoID", title="Entregas")])
        # The same entity with other words is still the same entity.
        self.detail(texts={"delete": "Quitar"}, related=[dict(entity=self.linked(), field="PedidoID", title="Entregas")])

    def test_the_parent_is_told_by_its_title(self):
        lines = self.linked(subtitle="PedidoID")
        screen = templates.detail_screen(lines, layout="panel", roles=ROLES)
        self.assertIn("LookUp(colPedidos, ID = shownValue, ", props(screen, "lblSubtitle")["Text"])
        self.assertIn('"Este pedido ya no existe."', props(screen, "lblSubtitle")["Text"])

    def test_mistakes_raise(self):
        good = self.two[0]
        for item in ("Entregas", dict(entity=self.lines, field="PedidoID"), {**good, "extra": 1}, {**good, "field": "Nada"},
                     {**good, "field": "Destino"}, {**good, "title": ""}, {**good, "entity": "colEntregas"}):
            with self.subTest(item), self.assertRaises(ValueError):
                self.detail(related=[item])
        with self.assertRaises(ValueError):       # the link would be the title of its rows
            self.detail(related=[{**good, "entity": make_lines(title="PedidoID")}])
        with self.assertRaises(ValueError):       # two tabs with one name
            self.detail(layout="tabs", related=[{**good, "title": "Observaciones"}])


class Delete(DetailCase):
    COUNT = "CountIf(colEntregas, PedidoID = varOrderId) + CountIf(colFacturas, PedidoID = varOrderId)"
    ASKING = f"varOrderDelete && !IsBlank({RECORD}.ID)"

    def confirmed(self, action):
        """The write of the question: nothing when the record is gone, so nobody reads that it was deleted."""
        return f"=If(IsBlank({RECORD}.ID), Set(varOrderDelete, false), {action})"

    def test_the_question_closes_when_the_record_is_gone(self):
        for related in ((), self.two):
            screen = self.detail(related=related)
            for name in ("conAsk", "conLinkedRows")[:1 + bool(related)]:
                self.assertTrue(props(screen, name)["Visible"].startswith(f"=hasAccess && {self.ASKING}"), name)
            action = props(screen, "btnAskConfirm")["OnSelect"]
            self.assertTrue(action.startswith(self.confirmed("")[:-1]), action[:120])
            self.check(screen)

    def test_it_asks_names_the_record_and_returns_to_the_list(self):
        screen = self.detail()
        self.assertEqual(props(screen, "btnDelete")["OnSelect"], "=With({openRecord: " + RECORD + "}, "
                         + self.orders.open_delete("openRecord") + ")")
        self.assertEqual(props(screen, "conDelete")["Visible"], "=isAdmin")
        self.assertEqual(props(screen, "conAsk")["Visible"], f"=hasAccess && {self.ASKING}")
        self.assertIn("openRecord.Codigo", props(screen, "lblAskBody")["Text"])
        action = props(screen, "btnAskConfirm")
        self.assertEqual(action["OnSelect"], self.confirmed(self.orders.remove("Navigate(scrOrderList)")))
        self.assertEqual(action["DisplayMode"], "=" + WRITE_MODE)
        for name in ("btnAskCancel", "btnAskScrim"):
            self.assertEqual(props(screen, name)["OnSelect"], "=Set(varOrderDelete, false)")
        self.assertIn("Set(varOrderDelete, false)", screen["on_visible"])
        self.assertNotIn("conLinkedRows", names_of(screen))

    def test_a_record_with_related_rows_gets_the_reason_instead(self):
        for layout in LAYOUTS:
            screen = self.detail(layout=layout, related=self.two)
            self.assertEqual(props(screen, "conAsk")["Visible"], f"=hasAccess && {self.ASKING} && {self.COUNT} = 0")
            self.assertEqual(props(screen, "conLinkedRows")["Visible"], f"=hasAccess && {self.ASKING} && {self.COUNT} > 0")
            body = props(screen, "lblLinked")["Text"]
            for part in ('rowCount & " en " & "Entregas"', 'rowCount & " en " & "Facturas"', "openRecord.Codigo"):
                self.assertIn(part, body)
            self.assertFalse([n["name"] for n in base.walk(named(screen, "conLinkedRows"))
                              if "RemoveIf" in n["props"].get("OnSelect", "")])

    def test_closed_rows_block_the_delete_without_their_number(self):
        given = [{**self.two[0], "allowed": "isAdmin"}, {**self.two[1], "allowed": "varRank = 2"}]
        screen = self.detail(related=given)
        self.assertEqual(props(screen, "conAsk")["Visible"], f"=hasAccess && {self.ASKING} && {self.COUNT} = 0")
        self.assertEqual(props(screen, "conLinkedRows")["Visible"], f"=hasAccess && {self.ASKING} && {self.COUNT} > 0")
        self.assertIn(f'If({self.COUNT} > 0, MostrarAviso("error", ', props(screen, "btnAskConfirm")["OnSelect"])
        body = props(screen, "lblLinked")["Text"]
        for rule, title in (("isAdmin", "Entregas"), ("varRank = 2", "Facturas")):
            # The number and the name of the list only for who can open it.
            self.assertIn(f'If(rowCount = 0, "", {rule}, rowCount & " en " & "{title}", "registros que no puedes ver")', body)
        self.assertIn("Concat(Distinct(Filter([", body)     # said once for all the closed lists
        self.check(screen)
        self.assertNotIn("registros que no puedes ver", props(self.detail(related=self.two), "lblLinked")["Text"])
        words = self.detail(related=given, texts={"linked_closed": "more records"})
        self.assertIn('"more records"', props(words, "lblLinked")["Text"])

    def test_the_count_is_made_again_before_the_write(self):
        action = props(self.detail(related=self.two), "btnAskConfirm")["OnSelect"]
        self.assertTrue(action.startswith(self.confirmed(f'If({self.COUNT} > 0, MostrarAviso("error", ')[:-1]), action[:160])
        self.assertLess(action.index(self.COUNT), action.index("EliminarPedido("))
        self.assertEqual(action.count("EliminarPedido("), 1)
        self.assertTrue(action.endswith(self.orders.remove("Navigate(scrOrderList)") + "))"))


class Actions(DetailCase):
    def test_edit_opens_the_screen_or_the_dialog(self):
        for form in ("screen", "modal"):
            screen = self.detail(form=form)
            self.assertIn(self.orders.open_edit("openRecord", form), props(screen, "btnEdit")["OnSelect"])
            self.assertEqual(props(screen, "conEdit")["Visible"], "=varRank >= 2")
            self.assertEqual("conOrderDialog" in names_of(screen), form == "modal")
            self.assertEqual(tpl_form.close_dialog(self.orders) in screen["on_visible"], form == "modal")
        self.assertNotIn("btnEdit", names_of(self.detail(form=None)))

    def test_the_ways_out(self):
        for kw, back, leave in (({}, "Navigate(scrOrderList)", "Navigate(scrWelcome)"),
                                (dict(back="Navigate(scrHome)", exit="Exit()"), "Navigate(scrHome)", "Exit()")):
            screen = self.detail(**kw)
            for name in ("btnBack", "btnMissing"):
                self.assertEqual(props(screen, name)["OnSelect"], "=" + back, name)
            self.assertEqual(props(screen, "btnReturn")["OnSelect"], "=" + leave)
            self.assertEqual(props(screen, "btnReturn")["Text"], '="Volver al inicio"')
            self.assertEqual(props(screen, "btnMissing")["Text"], '="Volver a la lista"')
            self.assertEqual(props(screen, "btnExit")["OnSelect"], "=Set(varUserMenu,false); " + leave)
            self.assertTrue(props(screen, "btnAskConfirm")["OnSelect"].endswith(self.orders.remove(back) + ")"))

    def test_long_names_and_actions_stay_in_the_heading(self):
        long = {"delete": "Eliminar orden de mantenimiento", "edit_action": "Editar orden de mantenimiento"}
        title = "Orden de mantenimiento preventivo de la planta norte"
        for name, texts in (("both", long), ("one", {"delete": long["delete"]}), ("none", {})):
            screen = self.detail(texts=texts)
            for width in (360, 768, 1024, 1440):
                for can_edit in (True, False):
                    sim = Layout(screen, width, hasAccess=True, isAdmin=True, varRank=3 if can_edit else 1,
                                 conEmpty__Visible=False, conStatus__Visible=True, lblSubtitle__Visible=True,
                                 lblTitle__Text=title, lblSubtitle__Text="Comercial Andina", conStatus__Width=90)
                    sim.values["conHeading.Visible"] = True
                    with self.subTest(name, width=width, can_edit=can_edit):
                        self.assertEqual(props(screen, "lblTitle")["AutoHeight"], "=true")
                        buttons = ["conDelete", "conEdit"] if can_edit else ["conDelete"]
                        used = sum(sim.get(b, "Width") for b in buttons) + 8 * (len(buttons) - 1) + 4
                        actions, row = sim.get("conActions", "Width"), sim.get("conHeading", "Width")
                        self.assertLessEqual(used, actions + 0.01)
                        self.assertLessEqual(actions, row if width < 640 else row / 2)
                        tall = sim.get("lblTitle", "Height") + (60 if width < 640 else 0)
                        self.assertGreaterEqual(sim.get("conHeading", "Height"), tall)
                        for button in buttons:
                            label = str(sim.fx({"name": "x"}, props(screen, "btn" + button[3:]).get("Tooltip", '=""')))
                            shown = sim.cut("btn" + button[3:], label)
                            self.assertLessEqual(int(kit.text_width(shown)) + 50, sim.get(button, "Width"))
        self.assertEqual(props(self.detail(), "conActions")["Width"], "=If(isAdmin, 122, 0) + If(varRank >= 2, 112, 0)")

    def test_long_names_are_valid_in_every_template(self):
        orders = make_orders(singular="orden de mantenimiento preventivo", texts={"delete": "Eliminar orden de mantenimiento"})
        init = self.start(order=orders)
        long = {"edit_action": "Editar orden de mantenimiento"}
        for form in ("screen", "modal"):
            pages = [templates.list_screen(orders, form=form, roles=ROLES),
                     self.detail(orders, "panel", form=form, related=self.two, texts=long)]
            if form == "screen":
                pages.append(templates.form_screen(orders, roles=ROLES))
            self.check(*pages, init=init)

    def test_the_title_of_the_linked_rows_wraps(self):
        title = props(self.detail(related=self.two), "lblLinkedTitle")
        self.assertEqual((title.get("AutoHeight"), title.get("Wrap")), ("=true", None))

    def test_the_entity_is_checked(self):
        with self.assertRaisesRegex(ValueError, r"entity must be the result of entity\(\)"):
            self.detail("Order")

    def test_a_missing_record_replaces_the_page(self):
        for layout in LAYOUTS:
            screen = self.detail(layout=layout, related=self.two)
            self.assertEqual(props(screen, "conEmpty")["Visible"], "=With({openRecord: " + RECORD + "}, IsBlank(openRecord.ID))")
            self.assertEqual(props(screen, "lblEmpty")["Text"], '="Este pedido ya no existe."')
            for part in named(screen, "conPage")["children"]:
                if part["name"] not in ("conEmpty", "rctPageEnd"):
                    self.assertIn("!conEmpty.Visible", part["props"]["Visible"], part["name"])

    def test_bad_options_raise(self):
        for kw in (dict(layout="grid"), dict(form="page"), dict(texts={"hello": "x"}), dict(roles=ROLES[:1]),
                   dict(texts={"unsaved": "x"})):
            with self.subTest(kw), self.assertRaises(ValueError):
                self.detail(**kw)


class Words(DetailCase):
    def test_every_text_can_be_replaced(self):
        def mark(value):
            return tuple(map(mark, value)) if isinstance(value, tuple) else "§" + "".join(re.findall(r"\{\w+\}", value))
        english = {k: mark(v) for k, v in {**tpl_form.TEXTS, **tpl_detail.TEXTS, **self.orders.texts}.items()}
        lines = self.lines.with_texts({k: "§" for k in self.lines.texts})
        related = [dict(entity=lines, field="PedidoID", title="§Entregas")]
        data = {w for pair in ROLES for w in pair} | set(STATES) | {"Alta", "Baja", "Observaciones", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "error"}
        data |= {f.label + end for e in (self.orders, lines) for f in e.fields for end in ("", " *", ": ")}
        for layout in LAYOUTS:
            for form in ("modal", "screen"):
                texts = english if form == "modal" else {k: v for k, v in english.items()
                                                         if k in tpl_detail.TEXTS or k in self.orders.texts}
                screen = self.detail(layout=layout, form=form, related=related, texts=texts)
                found = set()
                for node in nodes(screen):
                    for key in ("Text", "Tooltip", "AccessibleLabel", "HintText", "OnSelect", "TrueText", "FalseText"):
                        value = node["props"].get(key, "")
                        if key == "OnSelect":
                            value = " ".join(re.findall(r'MostrarAviso\("\w+", (.*?), (?:""|varErrorDatos)\)', value, re.S))
                        found |= set(re.findall(r'"((?:[^"]|"")*)"', value))
                left = {t for t in found if re.search(r"[^\W\d_]{2}", t) and "§" not in t and "$-en-US" not in t}
                self.assertEqual(left - data, set(), (layout, form))

    def test_a_subtitle_that_is_not_a_text_says_what_it_is(self):
        self.assertIn('"Peso (kg): " & ', props(self.detail(make_orders(subtitle="Peso")), "lblSubtitle")["Text"])

    def test_the_public_module_describes_the_template(self):
        out = "\n".join(templates._describe("detail"))
        for word in ("detail_screen(", "related", "Example"):
            self.assertIn(word, out)
        self.assertEqual(tpl_detail.ABOUT["layouts"], LAYOUTS)
        scope = dict(detail_screen=templates.detail_screen, orders=self.orders, lines=self.lines)
        self.check(eval(textwrap.dedent(tpl_detail.ABOUT["example"]), scope))

    def test_every_control_is_marked_and_no_app_is_named(self):
        self.assertEqual({n.get("template") for n in nodes(self.detail(related=self.two))}, {"detail"})
        code = Path(tpl_detail.__file__).read_text(encoding="utf-8")
        for word in ("RGBA(", "colPedidos", "varRank"):
            self.assertNotIn(word, code)


if __name__ == "__main__":
    unittest.main()
