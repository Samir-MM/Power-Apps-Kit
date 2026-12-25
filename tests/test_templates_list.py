"""The record list template: three layouts, search, filters, sort, states and what opening or creating a record does."""
import re
import sys
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_templates_base import LOOKS, PEOPLE, ROLES, WIDTHS, TemplateCase, kit, named, nodes, pb, state, templates  # noqa: E402
import tpl_base as base  # noqa: E402
import tpl_list  # noqa: E402
from layout_sim import Layout  # noqa: E402
from tpl_entity import entity, field_def, seed_records  # noqa: E402

STATES = {"Pendiente": "warning", "En ruta": "info", "Entregado": "success"}
LAYOUTS = ("table", "cards", "compact")
FIVE = ("Estado", "Responsable", "Urgente", "Entrega")            # a date is two inputs: year and month
LONG_TITLE = "Órdenes de mantenimiento preventivo de la planta y sus sedes"
SIX = ("Estado", "Prioridad", "Responsable", "Urgente", "Entrega")


def order_fields():
    return [
        field_def("Codigo", "Código", "text", required=True, unique=True, max_length=20),
        field_def("Cliente", "Cliente", "text", required=True),
        field_def("Estado", "Estado", "choice", options=STATES),
        field_def("Entrega", "Fecha de entrega", "date"),
        field_def("Peso", "Peso (kg)", "number", minimum=0),
        field_def("Responsable", "Responsable", "person"),
        field_def("Urgente", "Urgente", "bool"),
        field_def("Notas", "Notas", "long", section="Observaciones"),
        field_def("Prioridad", "Prioridad", "choice", options=["Alta", "Baja"]),
    ]


def make_orders(**changes):
    options = dict(key="Order", collection="colPedidos", singular="pedido", plural="pedidos", gender="m", title="Codigo",
                   subtitle="Cliente", status="Estado", fields=order_fields())
    return entity(**{**options, **changes})


def make_visits():
    return entity(key="Visit", collection="colCitas", singular="cita", plural="citas", gender="f", title="Motivo",
                  can_edit="varRank >= 1 || isAdmin", fields=[
                      field_def("Motivo", "Motivo", "text", required=True),
                      field_def("Área", "Área", "choice", options=["Norte", "Sur"]),
                      field_def("Fecha", "Fecha", "date"), field_def("Entrega", "Entrega", "date")])


ROW = dict(Codigo="P-1", Cliente="Comercial Andina", Estado="Pendiente", Entrega="2026-12-21", Peso=12.5,
           Responsable=PEOPLE[0]["Correo"], Urgente=True, Notas="Frágil", Prioridad="Alta")


def screen_of(record, **kw):
    return templates.list_screen(record, **{**dict(roles=ROLES), **kw})


def stub(name):
    """The screen another template will build, so Navigate has somewhere to go."""
    return pb.screen(name, [kit.V("conRoot", [kit.T("lblTitle", "Destino", "Title")], x=0, y=0, w="Parent.Width",
                                  h="Parent.Height", pad=(24, 24, 24, 24)), *kit.toast_layer()],
                     fill="=varTheme.Color.Background", subject=name[3:])


def props(screen, name):
    return named(screen, name)["props"]


def spare(screen, gallery, width):
    """The px left under the page when the gallery has more rows than fit; below zero the page scrolls too."""
    sim = Layout(screen, width, height=1000, hasAccess=True, isAdmin=True, varRank=3, lblCount__Text="8",
                 conEmpty__Visible=False, lblEmpty__Height=0, lblEmptyHint__Height=0, btnFirst__Visible=False,
                 btnClear__Visible=False)
    limit = props(screen, gallery)["ShowScrollbar"].rsplit(">", 1)[1].lstrip("= ")
    sim.values[gallery + ".Height"] = sim.fx(sim.nodes[gallery], limit)
    page = sim.nodes["conPage"]
    shown = [n for n in page["children"] if sim.get(n, "Visible")]
    used = sum(sim.get(n, "Height") for n in shown) + sim.get(page, "LayoutGap") * (len(shown) - 1)
    return sim.get(page, "Height") - used - sim.get(page, "PaddingTop") - sim.get(page, "PaddingBottom")


class ListCase(TemplateCase):
    def setUp(self):
        self.orders, self.visits = make_orders(), make_visits()
        self.init = self.start()

    def start(self, look=None):
        return state(look, loads=[seed_records(self.orders, [ROW]), seed_records(self.visits, [])])

    def check(self, *screens, init=None):
        text = "\n".join(v for s in screens for n in nodes(s) for v in n["props"].values())
        targets = sorted(set(re.findall(r"Navigate\((scr\w+)\)", text)) - {s["name"] for s in screens})
        return self.assert_valid(init or self.init, *screens, *map(stub, targets))


class Validation(ListCase):
    def test_every_layout_look_and_filter_count(self):
        for look_name, look in LOOKS.items():
            init = self.start(look)
            for layout in LAYOUTS:
                for filters in ((), FIVE, SIX):
                    with self.subTest(look=look_name, layout=layout, filters=len(filters)):
                        self.check(screen_of(self.orders, layout=layout, filters=filters), init=init)

    def test_every_form_and_detail_value(self):
        for layout in LAYOUTS:
            for form in ("screen", "modal", None):
                for detail in (True, False):
                    with self.subTest(layout=layout, form=form, detail=detail):
                        self.check(screen_of(self.orders, layout=layout, form=form, detail=detail, filters=["Estado"]))

    def test_two_entities_in_one_app(self):
        for form in ("screen", "modal"):
            with self.subTest(form):
                one = screen_of(self.orders, form=form, filters=FIVE)
                two = screen_of(self.visits, layout="compact", form=form, filters=["Área", "Fecha", "Entrega"])
                self.check(one, two)
                state_names = [{v for n in nodes(s) for p in n["props"].values()
                                for v in re.findall(r"\bvar(?:Order|Visit)\w*", p)} for s in (one, two)]
                self.assertTrue(all(state_names))
                self.assertFalse(state_names[0] & state_names[1])

    def test_with_the_form_screen_of_each_entity(self):
        self.check(screen_of(self.orders, detail=False, filters=FIVE), templates.form_screen(self.orders, roles=ROLES),
                   screen_of(self.visits, layout="cards"), templates.form_screen(self.visits, roles=ROLES))

    def test_a_minimal_entity(self):
        tiny = make_orders(subtitle=None, status=None, fields=[field_def("Codigo", "Código", "text")])
        init = state(loads=[seed_records(tiny, [])])
        for layout in LAYOUTS:
            with self.subTest(layout):
                self.check(screen_of(tiny, layout=layout), init=init)

    def test_every_type_as_a_column_and_as_the_title(self):
        every = ["Estado", "Prioridad", "Entrega", "Peso", "Responsable"]
        self.check(screen_of(self.orders, columns=every))
        self.check(screen_of(self.orders, columns=["Urgente", "Notas", "Cliente"]))
        self.check(screen_of(self.orders, layout="cards", columns=["Urgente", "Notas", "Prioridad", "Responsable"]))
        self.check(screen_of(self.orders, layout="compact", columns=["Responsable", "Peso"]))
        for title in ("Peso", "Entrega", "Responsable", "Prioridad"):
            with self.subTest(title):
                self.check(screen_of(make_orders(title=title), layout="cards"))


    def test_the_status_as_the_title_and_long_options(self):
        same = make_orders(title="Estado", subtitle="Estado")
        long = make_orders(fields=[f if f.name != "Estado" else field_def("Estado", "Estado", "choice", options=[
            "Pendiente de aprobación por la gerencia de operaciones", "Listo"]) for f in order_fields()])
        for layout in LAYOUTS:
            with self.subTest(layout):
                self.check(screen_of(same, layout=layout))
                self.check(screen_of(long, layout=layout))
                if layout != "compact":
                    self.assertIn("…", props(screen_of(long, layout=layout), "lblOrderChipEstado")["Text"])


class Structure(ListCase):
    def test_the_three_layouts_are_different_structures(self):
        built = {layout: screen_of(self.orders, layout=layout) for layout in LAYOUTS}
        names = {layout: {n["name"] for n in nodes(s)} for layout, s in built.items()}
        self.assertIn("conHead", names["table"])
        self.assertIn("conCard", names["cards"])
        self.assertIn("conDot", names["compact"])
        for own, layout in (("conHead", "table"), ("conCard", "cards"), ("conDot", "compact")):
            for other in set(LAYOUTS) - {layout}:
                self.assertNotIn(own, names[other])
        self.assertIn("WrapCount", props(built["cards"], "galRecords"))
        self.assertNotIn("WrapCount", props(built["compact"], "galRecords"))

    def test_rows_stay_light(self):
        for layout, most in (("table", 12), ("cards", 18), ("compact", 9)):
            row = named(screen_of(self.orders, layout=layout), "galRecords")["children"]
            self.assertLessEqual(sum(1 for kid in row for _ in base.walk(kid)), most, layout)

    def test_template_size_has_no_comma_and_no_token(self):
        for layout in LAYOUTS:
            size = props(screen_of(self.orders, layout=layout), "galRecords")["TemplateSize"]
            self.assertNotIn(",", size)
            self.assertNotIn("varTheme", size)

    def test_the_title_leads_the_table_and_columns_are_checked(self):
        screen = screen_of(self.orders, columns=["Peso", "Estado"])
        heads = [n["name"] for n in named(screen, "conHead")["children"] if n["name"].startswith("btnHead")]
        self.assertEqual(heads, ["btnHeadCodigo", "btnHeadPeso", "btnHeadEstado"])
        for kw in (dict(columns=["Nada"]), dict(columns=["Peso", "Peso"]), dict(columns="Peso"),
                   dict(columns=["Cliente", "Estado", "Entrega", "Peso", "Responsable", "Urgente"]),
                   dict(layout="cards", columns=["Entrega", "Peso", "Responsable", "Urgente", "Prioridad"]),
                   dict(layout="compact", columns=["Entrega", "Peso", "Urgente"])):
            with self.subTest(kw), self.assertRaises(ValueError):
                screen_of(self.orders, **kw)

    def test_cut_values_keep_the_full_label(self):
        for layout in LAYOUTS:
            screen = screen_of(self.orders, layout=layout)
            for name in ("lblTitleValue", "lblSubtitleValue") if layout != "table" else ("lblCellCodigo", "lblCellCliente"):
                node = props(screen, name)
                self.assertIn("…", node["Text"])
                self.assertNotIn("…", node["AccessibleLabel"])
                self.assertIn("ThisItem.", node["AccessibleLabel"])

    def test_the_sort_menu_shows_its_longest_text(self):
        english = {"sort_recent": "Newest", "sort_text": ("{field}: A-Z", "{field}: Z-A"),
                   "sort_number": ("{field}: low", "{field}: high"), "sort_date": ("{field}: old", "{field}: new"),
                   "sort_choice": ("{field}: first", "{field}: last"), "sort_bool": ("{field}: no", "{field}: yes")}
        fields = [field_def("Codigo", "Código", "text"), field_def("Compromiso", "Fecha comprometida", "date"),
                  field_def("Estado", "Estado", "choice", options=STATES)]
        for name, record, texts in (("example", self.orders, {}), ("short", self.orders, english),
                                    ("long", make_orders(fields=fields, subtitle=None), {})):
            for layout in LAYOUTS:
                for filters in ((), ("Estado",)):
                    screen = screen_of(record, layout=layout, filters=filters, texts=texts)
                    options = re.findall(r'"((?:[^"]|"")*)"', props(screen, "drpSort")["Items"])
                    longest = max(options, key=len)
                    for width in (360, 390, 768, 800, 1024, 1360):
                        if layout == "table" and width >= 800:
                            continue                # the header sorts
                        with self.subTest(name, layout=layout, filters=filters, width=width):
                            sim = Layout(screen, width, hasAccess=True, isAdmin=True, varRank=3, lblCount__Text="8",
                                         conEmpty__Visible=False)
                            size = sim.get("drpSort", "Size") or 14
                            self.assertGreaterEqual(size, 11)
                            # 44 px: the side paddings and the arrow
                            self.assertGreaterEqual(sim.get("drpSort", "Width") - 44, len(longest) * size * 0.52 - 0.01)
                            row = sim.nodes["conActions"]
                            column = str(sim.get(row, "LayoutDirection")).endswith("Vertical")
                            for prop, along in (("Width", not column), ("Height", column)):
                                sizes = [sim.get(n, prop) for n in row["children"]]
                                used = sum(sizes) + 8 * (len(sizes) - 1) if along else max(sizes)
                                self.assertLessEqual(used, sim.get(row, prop) - 4 + 0.01, prop)
                            self.assertGreaterEqual(sim.get("conSearch", "Width"), 240)
                            tools = sim.nodes["conTools"]
                            if str(sim.get(tools, "LayoutDirection")).endswith("Vertical"):
                                used = sum(sim.get(n, "Height") for n in tools["children"]) + 16
                                self.assertAlmostEqual(used + sim.get(tools, "PaddingTop") + sim.get(tools, "PaddingBottom"),
                                                       sim.get(tools, "Height"), delta=4)

    def test_the_date_stays_in_the_second_line_of_a_phone(self):
        record = make_orders()
        screen = screen_of(record, columns=["Codigo", "Cliente", "Responsable", "Peso", "Entrega", "Estado"])
        more = props(screen, "lblMore")
        ends = more["Text"].split("cellEnd: ", 1)[1].split("}, With(", 1)[0]
        self.assertIn("ThisItem.Entrega", ends)             # apart from the texts, even as the fourth value
        self.assertNotIn("ThisItem.Cliente", ends)
        self.assertRegex(more["Text"], r"& cellEnd\)\)$")       # whole, after the texts
        sim = Layout(screen, 390, cellEnd="28/12/2026")
        sim.values["Self.Width"] = 296
        room = re.search(r"RoundDown\(Coalesce\((.*), 0\), 0\)\)}, If\(slotChars", more["Text"])[1]
        slots = int(sim.fx({"name": "lblMore"}, room))
        self.assertLessEqual((slots + 3 + len("28/12/2026")) * 6.8, 296)
        self.assertGreater(slots, 20)
        self.assertIn("ThisItem.Entrega", more["AccessibleLabel"])
        self.check(screen)

    def test_a_number_leaves_space_before_the_next_column(self):
        CHIP = self.orders.status.badge("ThisItem")["name"]

        def gap(columns, width=1360):
            screen = screen_of(self.orders, columns=columns)
            sim = Layout(screen, width)
            sim.values["galRecords.Width"] = sim.values["conHead.Width"] = width - 72
            left = lambda name: sim.fx(sim.nodes[name], sim.nodes[name]["props"]["X"])
            wide = lambda name: sim.fx(sim.nodes[name], sim.nodes[name]["props"]["Width"])
            self.assertEqual(props(screen, "lblCellPeso")["Align"], "=Align.Right")
            return screen, left, wide
        for width in (820, 1360):
            screen, left, wide = gap(["Codigo", "Cliente", "Peso", "Estado"], width)
            end = left("lblCellPeso") + wide("lblCellPeso")
            self.assertGreaterEqual(left(CHIP), end + 28)
            # the header ends where the numbers end: its button keeps 8 px of padding
            self.assertAlmostEqual(left("btnHeadPeso") + wide("btnHeadPeso") - 8, end, delta=1)
            self.assertAlmostEqual(left("btnHeadEstado") + 8, left(CHIP), delta=1)
        _, left, wide = gap(["Codigo", "Cliente", "Peso"])
        self.assertAlmostEqual(left("lblCellPeso") + wide("lblCellPeso"), 1360 - 72 - 44 - 14, delta=2)    # last: no gap
        self.check(gap(["Codigo", "Peso", "Cliente", "Estado"])[0])

    def test_a_long_title_never_makes_the_page_scroll(self):
        """With more rows than fit, the gallery takes the space the title really leaves."""
        for layout in LAYOUTS:
            for title in ("Pedidos", LONG_TITLE):
                for subtitle in (None, "Hoy"):
                    screen = screen_of(self.orders, layout=layout, title=title, subtitle=subtitle, filters=["Estado"])
                    for width in WIDTHS:
                        with self.subTest(layout=layout, title=title[:8], subtitle=subtitle, width=width):
                            self.assertIn(spare(screen, "galRecords", width), range(25))


class Search(ListCase):
    def test_the_search_has_a_fixed_width_beside_the_filters(self):
        for layout in tpl_list.LAYOUTS:
            screen = screen_of(self.orders, layout=layout, filters=("Estado",))
            box, field = props(screen, "conSearch"), props(screen, "txtSearch")
            self.assertEqual(box["AlignInContainer"], "=AlignInContainer.Center", layout)
            self.assertEqual(box["LayoutMinWidth"], "=0")
            self.assertTrue(box["Width"].endswith(", 280)"), box["Width"])
            self.assertTrue(field["Width"].endswith(", 274)"), field["Width"])
            self.assertEqual(box["Width"].split(",")[0], field["Width"].split(",")[0])      # both change together


class Data(ListCase):
    def test_items_filter_first_and_sort_after(self):
        screen = screen_of(self.orders, filters=FIVE)
        items = props(screen, "galRecords")["Items"]
        self.assertTrue(items.startswith("=With({shownRows: Filter(colPedidos, "), items[:80])
        self.assertIn(self.orders.search("Trim(txtSearch.Text)"), items)
        for part in ("varOrderFilter.Estado", "varOrderFilter.Responsable_Mail", "varOrderFilter.Urgente",
                     "varOrderFilter.Entrega_Year", "varOrderFilter.Entrega_Month"):
            self.assertIn(part, items)
            if not part.endswith("_Mail"):
                self.assertIn(f"(IsBlank({part}) || ", items)      # an empty filter keeps every row
        self.assertIn("Sort(shownRows, Entrega, SortOrder.Descending)", items)

    def test_the_count_never_sorts(self):
        for layout in LAYOUTS:
            screen = screen_of(self.orders, layout=layout, filters=FIVE)
            for name, prop in (("lblCount", "Text"), ("galRecords", "Height")):
                value = props(screen, name)[prop]
                self.assertIn("CountIf(colPedidos, ", value)
                self.assertNotIn("Sort(", value)

    def test_the_filter_runs_three_times_per_search(self):
        """The rows, their height and the count. The rest reads the height of the gallery."""
        for layout in LAYOUTS:
            with self.subTest(layout):
                screen = screen_of(self.orders, layout=layout, filters=FIVE)
                runs = [(n["name"], p) for n in nodes(screen) for p, v in n["props"].items()
                        for _ in re.findall(r"(?:Filter|CountIf)\(colPedidos, \(IsBlank\(Trim\(txtSearch", v)]
                self.assertEqual(sorted(runs), [("galRecords", "Height"), ("galRecords", "Items"), ("lblCount", "Text")])
                self.assertEqual(props(screen, "conEmpty")["Visible"], "=galRecords.Height = 0")
                self.assertTrue(props(screen, "galRecords")["ShowScrollbar"].startswith("=Self.Height >= Max(264, "))

    def test_a_title_that_is_not_text_can_be_searched(self):
        for kind in ("number", "date", "bool"):
            alone = entity(key="Reading", collection="colLecturas", singular="lectura", plural="lecturas", gender="f",
                           title="Valor", fields=[field_def("Valor", "Valor", kind)])
            with self.subTest(kind):
                screen = screen_of(alone)
                self.assertIn("Trim(txtSearch.Text) in (", props(screen, "galRecords")["Items"])
                self.check(screen, init=state(loads=[seed_records(alone, [])]))

    def test_sort_default(self):
        self.assertIn('Coalesce(varOrderSort, "Más recientes")', props(screen_of(self.orders), "galRecords")["Items"])
        for sort, label in (("Codigo", "Código: A a Z"), (("Entrega", "desc"), "Fecha de entrega: más reciente primero"),
                            (("Peso", "asc"), "Peso (kg): menor a mayor")):
            self.assertIn(f'Coalesce(varOrderSort, "{label}")',
                          props(screen_of(self.orders, sort=sort), "galRecords")["Items"])
        for sort in ("Nada", ("Peso", "down"), "Notas", 3):
            with self.subTest(sort), self.assertRaises(ValueError):
                screen_of(self.orders, sort=sort)

    def test_a_choice_sorts_in_the_order_of_its_options(self):
        self.assertIn('Sort(shownRows, Switch(Estado, "Pendiente", 1, "En ruta", 2, "Entregado", 3)',
                      props(screen_of(self.orders), "galRecords")["Items"])

    def test_the_table_sorts_from_its_header_and_the_menu_covers_phones(self):
        screen = screen_of(self.orders)
        action = props(screen, "btnHeadEntrega")["OnSelect"]
        self.assertIn("Set(varOrderSort, If(", action)
        self.assertIn("más antigua primero", action)
        self.assertEqual(props(screen, "drpSort")["Visible"], "=App.Width < 800")
        for layout in ("cards", "compact"):
            self.assertNotIn("Visible", props(screen_of(self.orders, layout=layout), "drpSort"))

    def test_the_header_tells_the_current_order(self):
        current = 'Coalesce(varOrderSort, "Más recientes")'
        self.assertEqual(props(screen_of(self.orders), "btnHeadCodigo")["Tooltip"],
                         f'=If({current} = "Código: A a Z" || {current} = "Código: Z a A", "Orden actual: " & {current}, '
                         '"Ordenar por Código")')


class Parents(ListCase):
    """A field of kind record: rows show, find, filter and sort by the title of the parent."""

    def setUp(self):
        super().setUp()
        self.lines = self.make_lines(self.orders)
        self.start_lines = state(loads=[seed_records(self.orders, [ROW]), seed_records(self.lines, [
            dict(Guia="G-1", PedidoID=1), dict(Guia="G-2")])])

    @staticmethod
    def make_lines(parent, **changes):
        options = dict(key="Line", collection="colEntregas", singular="entrega", plural="entregas", gender="f", title="Guia",
                       fields=[field_def("Guia", "Guía", "text", required=True),
                               field_def("PedidoID", "Pedido", "record", entity=parent), field_def("Fecha", "Fecha", "date")])
        return entity(**{**options, **changes})

    def test_every_place_and_layout_is_valid(self):
        for layout in LAYOUTS:
            for form in ("screen", "modal"):
                with self.subTest(layout=layout, form=form):
                    self.check(screen_of(self.lines, layout=layout, form=form, columns=["PedidoID"], filters=["PedidoID"],
                                         sort="PedidoID"), init=self.start_lines)
        for role in ("title", "subtitle"):
            with self.subTest(role):
                self.check(screen_of(self.make_lines(self.orders, **{role: "PedidoID"}), layout="cards"), init=self.start_lines)

    def test_the_id_is_never_shown(self):
        for layout in LAYOUTS:
            screen = screen_of(self.lines, layout=layout, columns=["PedidoID"], filters=["PedidoID"])
            for node in nodes(screen):
                for key in ("Text", "AccessibleLabel", "Tooltip"):
                    value = node["props"].get(key, "")
                    if "ThisItem.PedidoID" in value:
                        self.assertIn("LookUp(colPedidos, ID = shownValue, ", value, (node["name"], key))

    def test_a_key_press_looks_the_parents_up_once(self):
        screen = screen_of(self.lines, columns=["PedidoID"], filters=["PedidoID"])
        for name, key in (("galRecords", "Items"), ("galRecords", "Height"), ("lblCount", "Text")):
            value = props(screen, name)[key]
            with self.subTest(name, key=key):
                self.assertTrue(value.startswith("=With({hitsPedidoID: Filter(colPedidos, "), value[:80])
                rule = re.search(r"(?:Filter|CountIf)\(colEntregas, .*?varLineFilter.PedidoID_Key\)", value, re.S)[0]
                self.assertNotIn("LookUp", rule)

    def test_it_sorts_by_the_title(self):
        items = props(screen_of(self.lines, sort="PedidoID"), "galRecords")["Items"]
        self.assertIn("With({rowLink: PedidoID}, LookUp(colPedidos, ID = rowLink, Codigo))", items)
        self.assertIn('"Pedido: A a Z"', items)
        by_date = self.make_lines(make_orders(title="Entrega"))
        self.assertIn('"Pedido: más antigua primero"', props(screen_of(by_date, sort="PedidoID"), "galRecords")["Items"])

    def test_the_filter_is_a_searchable_list_of_titles(self):
        screen = screen_of(self.lines, filters=["PedidoID"])
        menu = named(screen, "cmbFilterPedidoID")
        self.assertTrue(menu["control"].startswith("ModernCombobox@"))
        self.assertIn("LookUp(colPedidos, ID = ", menu["props"]["Items"])
        self.assertIn("PedidoID_Key: Coalesce(cmbFilterPedidoID.Selected.ID, 0)", props(screen, "btnApplyFilters")["OnSelect"])
        self.assertIn("Reset(cmbFilterPedidoID)", props(screen, "btnFilters")["OnSelect"])


class DeleteWithoutDetail(ListCase):
    def bills(self):
        return entity(key="Bill", collection="colFacturas", singular="factura", plural="facturas", gender="f", title="Numero",
                      fields=[field_def("Numero", "Número", "text"), field_def("PedidoID", "Pedido", "number")])

    def test_the_dialog_deletes_when_there_is_no_detail(self):
        for form, detail, there in (("modal", False, True), ("modal", True, False), ("screen", False, False)):
            screen = screen_of(self.orders, form=form, detail=detail)
            text = str([n["props"] for n in nodes(screen)])
            with self.subTest(form=form, detail=detail):
                self.assertEqual("EliminarPedido(" in text, there)
                self.assertEqual("Set(varOrderDelete, false)" in screen["on_visible"], there)

    def test_linked_rows_block_it(self):
        bills = self.bills()
        init = state(loads=[seed_records(self.orders, [ROW]), seed_records(bills, [])])
        for layout in LAYOUTS:
            screen = screen_of(self.orders, layout=layout, form="modal", detail=False,
                               related=[dict(entity=bills, field="PedidoID", title="Facturas")])
            self.assertIn("CountIf(colFacturas, PedidoID = varOrderId) > 0", str([n["props"] for n in nodes(screen)]))
            self.check(screen, init=init)

    def test_related_without_a_delete_raises(self):
        related = [dict(entity=self.bills(), field="PedidoID", title="Facturas")]
        for kw in ({"form": "modal"}, {"form": "screen", "detail": False}, {"form": None, "detail": False}):
            with self.subTest(kw), self.assertRaisesRegex(ValueError, "related"):
                screen_of(self.orders, related=related, **kw)


class Filters(ListCase):
    def test_the_panel_follows_the_number_of_inputs(self):
        for filters, panel in ((("Estado",), "conFiltersPopup"), (FIVE, "conFiltersPopup"), (SIX, "conFiltersModal")):
            names = {n["name"] for n in nodes(screen_of(self.orders, filters=filters))}
            self.assertEqual({n for n in names if re.fullmatch("conFilters(Popup|Modal)", n)}, {panel})
        names = {n["name"] for n in nodes(screen_of(self.orders))}
        self.assertFalse({n for n in names if "Filters" in n})

    def test_the_button_counts_and_clear_empties(self):
        screen = screen_of(self.orders, filters=FIVE)
        text = props(screen, "btnFilters")["Text"]
        self.assertEqual(text.count("If(IsBlank(varOrderFilter."), 5 * text.count("activeCount:"))
        self.assertIn("Set(varOrderFilter, Blank())", props(screen, "btnResetFilters")["OnSelect"])
        apply = props(screen, "btnApplyFilters")["OnSelect"]
        for column in ("Estado", "Responsable", "Responsable_Mail", "Urgente", "Entrega_Year", "Entrega_Month"):
            self.assertRegex(apply, rf"\b{column}: ")

    def test_opening_the_panel_drops_unapplied_choices(self):
        action = props(screen_of(self.orders, filters=["Estado", "Entrega"]), "btnFilters")["OnSelect"]
        for name in ("drpFilterEstado", "drpFilterEntregaYear", "drpFilterEntregaMonth"):
            self.assertIn(f"Reset({name})", action)

    def test_mistakes_raise(self):
        for kw in (dict(filters=["Codigo"]), dict(filters=["Peso"]), dict(filters=["Nada"]), dict(filters="Estado"),
                   dict(filters=["Estado", "Estado"]), dict(filters=["Estado"], texts={"all": "Pendiente"}),
                   dict(filters=["Urgente"], texts={"all": "No"}), dict(filters=["Responsable"], texts={"all": "Sin asignar"})):
            with self.subTest(kw), self.assertRaises(ValueError):
                screen_of(self.orders, **kw)


class Actions(ListCase):
    def test_opening_a_record(self):
        go = props(screen_of(self.orders), "btnRecord")["OnSelect"]
        self.assertEqual(go, "=Set(varOrderId, ThisItem.ID); Navigate(scrOrderDetail)")
        for form in ("screen", "modal"):
            hit = props(screen_of(self.orders, detail=False, form=form), "btnRecord")
            self.assertEqual(hit["OnSelect"], "=" + self.orders.open_edit("ThisItem", form))
            self.assertEqual(hit["Visible"], "=varRank >= 2")
        for layout in LAYOUTS:
            names = {n["name"] for n in nodes(screen_of(self.orders, layout=layout, detail=False, form=None))}
            self.assertFalse(names & {"btnRecord", "imgOpen"})

    def test_the_menu_leaves_the_app_apart_from_back(self):
        for kw, expected in (({}, "Navigate(scrWelcome)"), ({"exit": "Exit()"}, "Exit()")):
            screen = screen_of(self.orders, back="Navigate(scrHome)", **kw)
            self.assertEqual(props(screen, "btnBack")["OnSelect"], "=Navigate(scrHome)")
            self.assertTrue(props(screen, "btnExit")["OnSelect"].endswith("; " + expected))

    def test_create_needs_a_form_and_the_permission(self):
        for form in ("screen", "modal"):
            screen = screen_of(self.orders, form=form)
            self.assertEqual(props(screen, "btnNew")["OnSelect"], "=" + self.orders.open_new(form))
            self.assertEqual(props(screen, "conNew")["Visible"], "=varRank >= 2")
        self.assertNotIn("btnNew", {n["name"] for n in nodes(screen_of(self.orders, form=None))})

    def test_a_hidden_create_button_leaves_no_space(self):
        self.assertIn("If(varRank >= 2, 52, 4)", props(screen_of(self.orders), "conTitleRow")["Height"])

    def test_a_short_record_opens_in_a_dialog(self):
        screen = screen_of(self.orders, form="modal", detail="modal", texts={"edit_action": "Change"})
        every = {n["name"]: n["props"] for n in nodes(screen)}
        view = every[next(name for name in every if name.endswith("OrderView"))]
        self.assertIn("varOrderView", view["Visible"])
        self.assertIn("Set(varOrderView, false)", screen["on_visible"])
        actions = [p.get("OnSelect", "") for p in every.values()]
        self.assertTrue(any("Set(varOrderId, ThisItem.ID); Set(varOrderView, true)" in a for a in actions))
        self.assertFalse(any("Navigate(scrOrderDetail)" in a for a in actions))
        self.assertTrue(any("Set(varOrderView, false); If(" in a and "Set(varOrderForm, true)" in a for a in actions))
        self.assertIn('="Change"', [p.get("Text") for p in every.values()])
        self.assertFalse(any("openRecord" in v and "With(" not in v for p in every.values() for v in p.values()))
        with self.assertRaises(ValueError):
            screen_of(self.orders, detail="dialog")

    def test_the_bar_shows_the_logo_of_the_app(self):
        def logos():
            return [n["name"] for n in nodes(screen_of(self.orders)) if "BarLogo" in n["name"]]
        self.addCleanup(state)
        state()
        self.assertEqual(logos(), [])
        state(icons={"LogoMark": ('<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#F97316"/></svg>', "White")})
        self.assertEqual(len(logos()), 1)

    def test_the_dialog_comes_only_with_the_modal(self):
        def dialogs(screen):
            return [n for n in nodes(screen) if "varOrderForm" in n["props"].get("Visible", "")]
        self.assertTrue(dialogs(screen_of(self.orders, form="modal")))
        self.assertFalse(dialogs(screen_of(self.orders, form="screen")))
        self.assertIn("Set(varOrderForm, false)", screen_of(self.orders, form="modal")["on_visible"])

    def test_the_texts_of_the_dialog_can_be_replaced_from_the_list(self):
        screen = screen_of(self.orders, form="modal", texts={"unsaved": "Unsaved changes", "clear": "Clear all"})
        shown = " ".join(v for n in nodes(screen) for v in n["props"].values())
        self.assertIn("Unsaved changes", shown)
        self.assertIn('"Clear all"', shown)
        for form in ("modal", "screen"):
            with self.assertRaises(ValueError):
                screen_of(self.orders, form=form, texts={"hello": "x"})
        with self.assertRaises(ValueError):       # without the dialog its texts are unknown
            screen_of(self.orders, form="screen", texts={"unsaved": "x"})

    def test_the_empty_state_tells_no_records_from_no_matches(self):
        screen = screen_of(self.orders, filters=["Estado"])
        for name in ("lblEmpty", "lblEmptyHint"):
            self.assertIn("IsEmpty(colPedidos)", props(screen, name)["Text"])
        self.assertIn("Todavía no hay pedidos", props(screen, "lblEmpty")["Text"])
        self.assertEqual(props(screen, "btnFirst")["Visible"], "=IsEmpty(colPedidos) && varRank >= 2")
        clear = props(screen, "btnClear")
        self.assertEqual(clear["Visible"], "=!IsEmpty(colPedidos)")
        self.assertEqual(clear["OnSelect"], "=Reset(txtSearch); Set(varOrderFilter, Blank())")
        self.assertNotIn("btnFirst", {n["name"] for n in nodes(screen_of(self.orders, form=None))})

    def test_an_or_in_the_permission_keeps_its_meaning(self):
        self.assertEqual(props(screen_of(self.visits), "btnFirst")["Visible"],
                         "=IsEmpty(colCitas) && (varRank >= 1 || isAdmin)")

    def test_the_app_can_limit_who_opens_the_list(self):
        rule = templates.screen_access("Pedidos")
        for allowed, shut in ((rule, f"=!({rule})"), ("isAdmin || varRank > 1", "=!(isAdmin || varRank > 1)")):
            screen = screen_of(self.orders, allowed=allowed, filters=["Estado"], form="modal")
            self.assertEqual(props(screen, "conPage")["Visible"], "=" + allowed)       # New and the rows are inside
            self.assertEqual(props(screen, "conNoAccess")["Visible"], shut)
            for layer in [n for n in screen["children"] if n["name"] != "conRoot" and "Order" in n["props"]["Visible"]]:
                self.assertIn(allowed, layer["props"]["Visible"], layer["name"])
            self.check(screen)
        for wrong in ("", "=isAdmin", None):
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, "allowed"):
                screen_of(self.orders, allowed=wrong)

    def test_loading_failed_and_no_access(self):
        screen = screen_of(self.orders)
        self.assertEqual(props(screen, "conPage")["Visible"], "=hasAccess")
        for word in ("varLoadFailed", "varLoading", "!varLoaded"):
            self.assertIn(word, props(screen, "lblDenied")["Text"])

    def test_bad_options_raise(self):
        for kw in (dict(layout="grid"), dict(form="page"), dict(texts={"hello": "x"}), dict(roles=ROLES[:1])):
            with self.subTest(kw), self.assertRaises(ValueError):
                screen_of(self.orders, **kw)
        with self.assertRaisesRegex(ValueError, r"entity must be the result of entity\(\)"):
            screen_of("Order")
        for form in ("screen", "modal"):
            with self.assertRaisesRegex(ValueError, r"'new'.*entity\(texts="):
                screen_of(self.orders, form=form, texts={"new": "Crear"})
        with self.assertRaises(ValueError):       # two fields with one label give two equal sort options
            screen_of(make_orders(fields=[*order_fields(), field_def("Otro", "Cliente", "text")]),
                      columns=["Cliente", "Otro"])


class Words(ListCase):
    def test_the_heading_comes_from_the_entity_or_the_app(self):
        self.assertEqual(props(screen_of(self.orders), "lblTitle")["Text"], '="Pedidos"')
        self.assertEqual(props(screen_of(self.orders, title="Despachos", subtitle="Hoy"), "lblSubtitle")["Text"], '="Hoy"')

    def test_every_text_can_be_replaced(self):
        def mark(key, value):
            return f"§{key}" + "§".join(["", *re.findall(r"\{\w+\}", value)])
        texts = {k: tuple(mark(f"{k}{i}", v) for i, v in enumerate(value)) if isinstance(value, tuple) else mark(k, value)
                 for k, value in tpl_list.TEXTS.items()}
        words = {k: f"§{k}" for k in self.orders.texts}
        own = self.orders.with_texts(words)
        app = {"Pedidos"} | {f.label for f in own.fields} | {"Responsable: "} | set(STATES) | {"Alta", "Baja"}
        app |= {word for role in ROLES for word in role} | {"error", "ABCDEFGHIJKLMNOPQRSTUVWXYZ"}
        for layout in LAYOUTS:
            with self.subTest(layout):
                screen = screen_of(own, layout=layout, texts=texts, filters=SIX)
                shown = " ".join(n["props"].get(p, "") for n in nodes(screen)
                                 for p in ("Text", "Tooltip", "AccessibleLabel", "HintText", "Items", "Default"))
                found = {t for t in re.findall(r'"((?:[^"]|"")*)"', shown) if re.search(r"[^\W\d_]{2}", t)}
                left = {t for t in found - app if "§" not in t and "$-en-US" not in t}
                self.assertEqual(left, set())

    def test_quotes_stay_valid(self):
        fields = [field_def("Codigo", 'Código "interno"', "text"), field_def("Estado", 'Estado "real"', "choice",
                                                                          options={'En "ruta"': "info"})]
        quoted = make_orders(fields=fields, subtitle=None, singular='pedido "x"')
        self.check(screen_of(quoted, title='Mis "pedidos"', filters=["Estado"], texts={"filters": 'Filtros "ya"'}),
                   init=state(loads=[seed_records(quoted, [])]))

    def test_the_example_builds(self):
        scope = {name: getattr(templates, name) for name in ("list_screen", "entity", "field_def")}
        scope["nav"] = templates.navigation([dict(key="OrderList", title="Pedidos", icon="package",
                                                  action="Navigate(scrOrderList)", visible="hasAccess")])
        screen = eval(textwrap.dedent(tpl_list.ABOUT["example"]), scope)
        self.assertEqual(tpl_list.ABOUT["layouts"], LAYOUTS)
        self.check(screen)


if __name__ == "__main__":
    unittest.main()
