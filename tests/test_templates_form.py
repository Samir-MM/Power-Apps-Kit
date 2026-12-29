"""The create and edit templates: the page, the steps and the dialog of one entity, in two looks."""
import contextlib
import io
import json
import re
import sys
import tempfile
import textwrap
import unittest
from unittest import mock
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_paths  # noqa: E402,F401
import app_kit as kit  # noqa: E402
import pa_build as pb  # noqa: E402
import templates  # noqa: E402
import tpl_base as base  # noqa: E402
import tpl_form  # noqa: E402
import validate  # noqa: E402
from layout_sim import Layout  # noqa: E402
from tpl_entity import WRITE_MODE, entity, field_def, seed_records  # noqa: E402

LOOKS = {
    "sharp": dict(light=dict(primary="#C2410C", primaryHover="#9A3412", primarySoft="#FFF1E7", primaryText="#9A3412",
                             primaryEdge="#FBC9A4"),
                  dark=dict(primary="#C2410C", primaryHover="#9A3412", primarySoft="#3A1D0D", primaryText="#FDBA74",
                            primaryEdge="#7C3A14"), radii=(4, 6, 8)),
    "soft": dict(light=dict(ink="#22302E", text2="#435452", muted="#5F6A66", soft="#F6F2EB", edge="#E8E0D4",
                            primary="#0F766E", primaryHover="#0B5C56", primarySoft="#E2F3F0", primaryText="#0B5C56",
                            primaryEdge="#B5DDD7"),
                 dark=dict(primary="#0F766E", primaryHover="#0B5C56", primarySoft="#12332F", primaryText="#7FE3D3",
                           primaryEdge="#1F5750"), canvas=("#FAF6EF", "#151311"), radii=(10, 14, 20), font="Lato"),
}
ROLES = [("Lector", "Consulta"), ("Editor", "Despachador"), ("Admin", "Coordinación")]
STATES = {"Pendiente": "warning", "En ruta": "info", "Entregado": "success"}
PEOPLE = [dict(Nombre="Ana Ríos", Correo="ana@example.com", Sede="Norte", Rol="Editor", Activo=True, Color="#0F766E")]
KINDS = {"text", "long", "number", "date", "choice", "person", "bool"}


def make_orders(**changes):
    """The example entity of the plan."""
    options = dict(
        key="Order", collection="colPedidos", singular="pedido", plural="pedidos", gender="m", title="Codigo",
        subtitle="Cliente", status="Estado", fields=[
            field_def("Codigo", "Código", "text", required=True, unique=True, max_length=20),
            field_def("Cliente", "Cliente", "text", required=True),
            field_def("Estado", "Estado", "choice", options=STATES, initial="Pendiente"),
            field_def("Entrega", "Fecha de entrega", "date"),
            field_def("Peso", "Peso (kg)", "number", minimum=0),
            field_def("Responsable", "Responsable", "person"),
            field_def("Urgente", "Urgente", "bool"),
            field_def("Notas", "Notas", "long", section="Observaciones"),
        ], can_edit="varRank >= 2", can_delete="isAdmin")
    return entity(**{**options, **changes})


def make_visits(**changes):
    options = dict(
        key="Visit", collection="colCitas", singular="cita", plural="citas", gender="f", title="Paciente", fields=[
            field_def("Paciente", "Paciente", "text", required=True),
            field_def("Fecha", "Fecha", "date", required=True, section="Agenda"),
            field_def("Medico", "Profesional", "person", required=True, section="Agenda"),
            field_def("Costo", "Costo", "number", required=True, maximum=900, section="Pago"),
        ], can_edit="hasAccess || isAdmin")
    return entity(**{**options, **changes})


def state(look="sharp", *entities):
    return base.app_state(base.app_look(**LOOKS[look]), people=PEOPLE, extra_field=("Sede", ["Norte", "Sur"]),
                          tester={"Sede": "Sur"}, loads=[seed_records(e, []) for e in entities])


def nodes(root):
    roots = root["children"] if "on_visible" in root else [root]
    return [n for r in roots for n in base.walk(r)]


def named(root, name):
    return next(n for n in nodes(root) if n["name"] == name)


def prop(root, name, key):
    return named(root, name)["props"][key]


def host(e, kind, dialog=None):
    """A screen that opens the dialog, as the list and the detail do."""
    new = kit.button("btnNew", e.texts["new"], e.open_new("modal"), "primary", 200, 40)
    edit = kit.button("btnEdit", e.texts["edit"], e.open_edit(f"First({e.collection})", "modal"), "outline", 200, 40)
    other = "Detail" if kind == "List" else "List"
    go = kit.button("btnGo", "Ver", f"Navigate({e.screen(other)})", "outline", 120, 40)
    return base.shell(e.screen(kind), e.key + kind, template="host", back="Back()", roles=ROLES,
                      texts=base.merge_texts(base.TEXTS, None), layers=[dialog or tpl_form.form_dialog(e)],
                      on_visible=tpl_form.close_dialog(e),
                      sections=[base.title_row(kind, "", new), *(kit.child(n, 0, "Start") for n in (edit, go))])


def form(e, layout="page", **kw):
    return templates.form_screen(e, layout=layout, roles=ROLES, **kw)


class FormCase(unittest.TestCase):
    def setUp(self):
        self.orders, self.visits = make_orders(), make_visits()
        self.init = state("sharp", self.orders, self.visits)

    def write(self, init, *screens):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "App.pa.yaml"
        with contextlib.redirect_stdout(io.StringIO()):
            pb.write_app(screens, path, init, palette=kit.LIGHT_HEX)
        return path

    @staticmethod
    def start_page(screens):
        """The rest of the app: the screen that the forms return to, which opens a record of each entity."""
        keys = sorted({m for s in screens for n in nodes(s) for v in n["props"].values() for m in re.findall(r"\bvar(Order|Visit)Id\b", v)})
        return pb.screen("scrWelcome", [kit.V("conStart", [kit.T("lblStart", "Inicio", "Title")], x=0, y=0, w="Parent.Width",
                                              h="Parent.Height", pad=(24, 24, 24, 24))],
                         fill="=varTheme.Color.Background", subject="Welcome",
                         on_visible="; ".join(f"Set(var{key}Id, Blank())" for key in keys))

    def assert_valid(self, init, *screens):
        path, out = self.write(init, *screens, self.start_page(screens)), io.StringIO()
        with contextlib.redirect_stdout(out):
            code = validate.main(["--strict", str(path)])
        self.assertIn("0 error(s), 0 warning(s)", out.getvalue(),
                      "\n".join(x for x in out.getvalue().splitlines() if ": note:" not in x))
        self.assertFalse(code)
        return path

    def balanced(self, root):
        for node in nodes(root):
            for key, value in node["props"].items():
                bare = re.sub(r'"(?:[^"]|"")*"', "", value)
                self.assertNotIn('"', bare, (node["name"], key))
                for a, b in ("()", "[]", "{}"):
                    self.assertEqual(bare.count(a), bare.count(b), (node["name"], key, value))


class Valid(FormCase):
    def test_every_form_look_and_two_entities_are_valid(self):
        self.assertEqual({f.kind for f in self.orders.fields}, KINDS)
        for look in LOOKS:
            init = state(look, self.orders, self.visits)
            for layout in tpl_form.LAYOUTS:
                with self.subTest(look=look, layout=layout):
                    self.assert_valid(init, form(self.orders, layout), form(self.visits, layout))
            with self.subTest(look=look, layout="dialog"):
                self.assert_valid(init, host(self.orders, "List"), host(self.orders, "Detail"),
                                  host(self.visits, "List"), host(self.visits, "Detail"))

    def test_one_field_and_many_fields_are_valid(self):
        small = make_visits(fields=[field_def("Paciente", "Paciente", "text")])
        large = make_orders(fields=[*make_orders().fields, *(
            field_def(f"Dato{i}", f"Dato número {i}", kind, options=["A", "B"] if kind == "choice" else None,
                      section=f"Grupo {i // 3}") for i, kind in enumerate(sorted(KINDS) * 2))])
        init = state("soft", small, large)
        self.assert_valid(init, form(small), form(large))
        self.assert_valid(init, host(small, "List"), host(large, "List"), host(small, "Detail"), host(large, "Detail"))
        self.assert_valid(init, form(large, "steps"))

    def test_every_control_is_marked(self):
        for layout in tpl_form.LAYOUTS:
            self.assertEqual({n.get("template") for n in nodes(form(self.orders, layout))}, {"form"})
        self.assertEqual({n.get("template") for n in nodes(tpl_form.form_dialog(self.orders))}, {"form"})

    def test_formulas_are_balanced(self):
        quoted = dict(new='Nuevo "pedido"', save='Guardar "ya"', cancel='No "guardar"', unsaved='"Sin" guardar',
                      leave=('¿"Salir"?', 'Se "pierde"'), leave_confirm='Salir "ya"', leave_cancel='"Seguir"', next='"Sigue"')
        for root in (form(self.orders, texts=quoted), form(self.orders, "steps", texts=quoted),
                     tpl_form.form_dialog(self.orders, texts=quoted)):
            self.balanced(root)
        self.assert_valid(self.init, form(self.orders, "steps", texts=quoted))

    def test_bad_calls_raise(self):
        single = make_visits(fields=[field_def("Paciente", "Paciente", "text")])
        for call in (lambda: form(self.orders, "grid"), lambda: form(single, "steps"),
                     lambda: form(self.orders, texts={"nope": "x"}), lambda: tpl_form.form_dialog(self.orders, texts={"nope": "x"}),
                     lambda: templates.form_screen(self.orders, roles=ROLES[:1])):
            with self.assertRaises(ValueError):
                call()
        for call in (lambda: form("Order"), lambda: tpl_form.form_dialog("Order"), lambda: form(None)):
            with self.assertRaisesRegex(ValueError, r"entity must be the result of entity\(\)"):
                call()
        with mock.patch.object(pb, "THEME", {}):
            for call in (lambda: form(self.orders), lambda: tpl_form.form_dialog(self.orders)):
                with self.assertRaisesRegex(ValueError, "app_state"):
                    call()


class Dialog(FormCase):
    def test_the_texts_never_change_an_option(self):
        words = ["Cancelar", "Cerrar", "Cerrar ventana"]
        e = make_orders(fields=[field_def("Codigo", "Código", "text"), field_def("Accion", "Cerrar", "choice", options=words)],
                        title="Codigo", subtitle=None, status=None)
        english = {"cancel": "Cancel", "close": "Close", "close_layer": "Close window"}
        def data(root):
            return {(n["name"], k): v for n in nodes(root) for k, v in n["props"].items() if "Accion" in n["name"]}
        plain, changed = tpl_form.form_dialog(e), tpl_form.form_dialog(e, texts=english)
        self.assertEqual(data(changed), data(plain))
        self.assertIn('"Cerrar ventana"', prop(changed, "drpOrderFieldAccion", "Items"))
        self.assertEqual(prop(changed, "btnOrderDialogCancel", "Text"), '="Cancel"')
        self.assertEqual(prop(changed, "btnOrderDialogScrim", "Tooltip"), '="Close window"')
        self.assertEqual(prop(changed, "btnOrderDialogHeadClose", "Tooltip"), '="Close"')
        # The list puts the dialog and its filters in layers of the screen.
        screen = templates.list_screen(e, form="modal", filters=["Accion"], roles=ROLES, texts=english)
        self.assertEqual(data(tpl_form.form_dialog(e)), {k: v for k, v in data(screen).items() if k in data(plain)})
        self.assertIn('"Cerrar ventana"', prop(screen, "drpFilterAccion", "Items"))

    def test_the_copies_on_two_screens_have_their_own_names_and_share_the_state(self):
        path = self.assert_valid(self.init, host(self.orders, "List"), host(self.orders, "Detail"))
        text = path.read_text(encoding="utf-8")
        blocks = re.split(r"^  scr\d*Order(?:List|Detail):$", text, flags=re.M)[1:]
        blocks[-1] = re.split(r"^  scr\w+:$", blocks[-1], flags=re.M)[0]      # the installation guide follows
        self.assertEqual(len(blocks), 2)
        names = [re.findall(r"^\s+- (\w+):$", block, re.M) for block in blocks]
        every = [n.casefold() for group in names for n in group]
        self.assertEqual(len(every), len(set(every)))
        inputs = [{n for n in group if "OrderField" in n and n.startswith(("txt", "drp", "dte", "tgl"))} for group in names]
        self.assertEqual([len(group) for group in inputs], [len(self.orders.fields)] * 2)
        for block, own, other in ((blocks[0], *inputs), (blocks[1], *inputs[::-1])):
            self.assertTrue(all(re.search(rf"\b{n}\.", block) for n in own))      # each copy reads its own inputs
            self.assertFalse([n for n in other if re.search(rf"\b{n}\b", block)])
        # The guard of Back() belongs to each host screen, not to the dialog.
        used = [set(re.findall(r"\bvarOrder(?!(?:List|Detail)Left\b)\w+", block)) for block in blocks]
        self.assertEqual(used[0], used[1])
        self.assertLessEqual({"varOrderId", "varOrderForm", "varOrderTried", "varOrderLeave"}, used[0])

    def test_two_dialogs_fit_on_one_screen(self):
        a, b = ({n["name"].casefold() for n in nodes(tpl_form.form_dialog(e))} for e in (self.orders, self.visits))
        self.assertEqual(a & b, set())
        for e in (self.orders, self.visits):
            names = [n["name"].casefold() for n in nodes(tpl_form.form_dialog(e))]
            self.assertEqual(len(names), len(set(names)))
            self.assertTrue(all(e.key.casefold() in n for n in names))

    def test_cancel_x_and_backdrop_share_one_action(self):
        dialog = tpl_form.form_dialog(self.orders)
        self.assertEqual(dialog["props"]["Visible"], "=varOrderForm")
        actions = {prop(dialog, n, "OnSelect") for n in
                   ("btnOrderDialogScrim", "btnOrderDialogHeadClose", "btnOrderDialogCancel")}
        self.assertEqual(actions, {"=If(lblOrderDialogUnsaved.Visible, Set(varOrderLeave, true), "
                                   + tpl_form.close_dialog(self.orders) + ")"})

    def test_the_fields_scroll_between_a_fixed_head_and_footer(self):
        dialog = tpl_form.form_dialog(self.orders)
        self.assertIn("Parent.Height - 32", prop(dialog, "conOrderDialogCard", "Height"))
        self.assertEqual(prop(dialog, "conOrderDialogBody", "LayoutOverflowY"), "=LayoutOverflow.Scroll")
        self.assertEqual(prop(dialog, "conOrderDialogBody", "FillPortions"), "=1")
        self.assertEqual(prop(dialog, "conOrderDialogSaveRow", "FillPortions"), "=0")

    def test_a_missing_record_or_a_lost_permission_replaces_the_fields(self):
        dialog = tpl_form.form_dialog(self.orders)
        shown = prop(dialog, "conOrderDialogEmpty", "Visible")
        self.assertIn("!(varRank >= 2)", shown)
        self.assertIn("!IsBlank(varOrderId) && IsBlank(LookUp(colPedidos, ID = varOrderId).ID)", shown)
        for name in ("Body", "SaveRow"):
            self.assertEqual(prop(dialog, "conOrderDialog" + name, "Visible"), "=!conOrderDialogEmpty.Visible")

    def test_the_host_resets_the_dialog(self):
        self.assertEqual(tpl_form.close_dialog(self.orders),
                         "Set(varOrderForm, false); Set(varOrderTried, false); Set(varOrderLeave, false)")


class SecondClick(FormCase):
    ONCE = "If(!varOrderFormLeft, Set(varOrderFormLeft, true); Back())"

    def test_every_way_back_runs_once(self):
        for layout in tpl_form.LAYOUTS:
            screen = form(self.orders, layout, delete=True)
            for name in ("btnBack", "btnCancel", "btnLeaveConfirm", "btnMissing", "btnSave", "btnAskConfirm"):
                action = prop(screen, name, "OnSelect")
                self.assertEqual((action.count("Back()"), action.count(self.ONCE)), (1, 1), name)
            # Asking about the changes is not leaving: the question can be closed and asked again.
            asks = "If(hasAccess && varRank >= 2 && lblUnsaved.Visible, Set(varOrderExit, false); Set(varOrderLeave, true), "
            self.assertEqual(prop(screen, "btnCancel", "OnSelect"), f"={asks}{self.ONCE})")
            self.assertNotIn("Left", prop(screen, "btnLeaveCancel", "OnSelect"))
            self.assertIn("Set(varOrderFormLeft, false)", screen["on_visible"])
            self.assert_valid(self.init, screen)

    def test_a_second_click_on_save_does_not_leave_again(self):
        for layout in tpl_form.LAYOUTS:
            for back in (None, "Navigate(scrOrderList)"):
                with self.subTest(layout=layout, back=back):
                    screen = form(self.orders, layout, back=back)
                    save = prop(screen, "btnSave", "OnSelect")
                    self.assertTrue(save.startswith("=If(!varOrderSaved, With("), save[:60])
                    done = f"Set(varOrderSaved, true); {back or self.ONCE}"
                    self.assertEqual(save.count(done), 1)
                    self.assertGreater(save.index(done), save.index('MostrarAviso("success"'))     # only when it saved
                    self.assertIn("Set(varOrderSaved, false)", screen["on_visible"])

    def test_the_dialog_keeps_its_own_way(self):
        self.assertNotIn("varOrderSaved", str([n["props"] for n in nodes(tpl_form.form_dialog(self.orders))]))


class Delete(FormCase):
    """An entity without a detail deletes from its form, with the question of the detail."""

    def linked(self):
        return [dict(entity=make_visits(fields=[field_def("Paciente", "Paciente", "text"), field_def("PedidoID", "Pedido", "number")]),
                     field="PedidoID", title="Citas")]

    def test_it_is_the_question_of_the_detail(self):
        for related in ((), self.linked()):
            detail = templates.detail_screen(self.orders, roles=ROLES, related=related, back="Back()")
            screen = form(self.orders, delete=True, related=related)
            names = [n["name"] for n in base.walk(named(detail, "conAsk"))]
            names += [n["name"] for n in base.walk(named(detail, "conLinkedRows"))] if related else []
            for name in names:
                for key in ("Text", "Visible", "OnSelect", "DisplayMode"):
                    if (name, key) != ("btnAskConfirm", "OnSelect") and key in named(detail, name)["props"]:
                        self.assertEqual(prop(screen, name, key).replace("(hasAccess && varRank >= 2)", "hasAccess").replace(
                            "hasAccess && varRank >= 2", "hasAccess"), prop(detail, name, key), (name, key))
            whole = prop(detail, "btnAskConfirm", "OnSelect")[1:].replace("varOrderDetailLeft", "varOrderFormLeft")
            self.assertEqual(prop(screen, "btnAskConfirm", "OnSelect"), f"=If(varOrderDelete, {whole})")

    def test_only_who_can_and_only_an_open_record(self):
        screen = form(self.orders, delete=True)
        self.assertEqual(prop(screen, "conDelete", "Visible"), "=isAdmin && !IsBlank(varOrderId)")
        self.assertIn("If(isAdmin, ", prop(screen, "btnDelete", "OnSelect"))
        self.assertIn("Set(varOrderDelete, false)", screen["on_visible"])
        dialog = tpl_form.form_dialog(self.orders, delete=True)
        self.assertEqual(prop(dialog, "conOrderDialogErase", "Visible"), "=isAdmin && !IsBlank(varOrderId)")
        self.assertIn("EliminarPedido(", prop(dialog, "btnOrderDialogAskConfirm", "OnSelect"))
        self.assertIn("Set(varOrderForm, false)", prop(dialog, "btnOrderDialogAskConfirm", "OnSelect"))

    def test_closing_the_dialog_also_forgets_a_question_that_was_open(self):
        # Without its record the question hides by itself, and it must not wait for the next one.
        for delete in (True, False):
            dialog = tpl_form.form_dialog(self.orders, delete=delete)
            for name in ("btnOrderDialogCancel", "btnOrderDialogReturn", "btnOrderDialogSave", "btnOrderDialogLeaveConfirm"):
                self.assertEqual("Set(varOrderDelete, false)" in prop(dialog, name, "OnSelect"), delete, name)

    def test_it_is_off_by_default_and_related_needs_it(self):
        for root in (form(self.orders), form(self.orders, "steps"), tpl_form.form_dialog(self.orders)):
            self.assertNotIn("EliminarPedido(", str([n["props"] for n in nodes(root)]))
        for call in (form, tpl_form.form_dialog):
            with self.assertRaisesRegex(ValueError, "related"):
                call(self.orders, related=self.linked())

    def test_screens_and_dialogs_are_valid(self):
        related = self.linked()
        init = state("soft", self.orders, related[0]["entity"])
        for layout in tpl_form.LAYOUTS:
            self.assert_valid(init, form(self.orders, layout, delete=True, related=related))
        self.assert_valid(init, templates.list_screen(self.orders, form="modal", detail=False, related=related, roles=ROLES))

    def test_the_words_can_be_replaced(self):
        words = {"delete": 'Quitar "ya"', "delete_record": "Se irá {name}. {note}", "linked": ("Aún no", "{name}: {links}")}
        for root in (form(self.orders, delete=True, related=self.linked(), texts=words),
                     tpl_form.form_dialog(self.orders, delete=True, related=self.linked(), texts=words)):
            self.balanced(root)
            shown = str([n["props"] for n in nodes(root)])
            for word in ('Quitar ""ya""', "Se irá ", "Aún no"):
                self.assertIn(word, shown)


class Parents(FormCase):
    """A field of kind record in the page, the steps and the dialog."""

    def test_every_form_is_valid(self):
        for required in (True, False):
            lines = make_visits(fields=[field_def("Paciente", "Paciente", "text", required=True),
                                        field_def("PedidoID", "Pedido", "record", entity=self.orders, required=required),
                                        field_def("Nota", "Nota", "text", section="Otros")])
            init = state("sharp", self.orders, lines)
            for layout in tpl_form.LAYOUTS:
                self.assert_valid(init, form(lines, layout))
            self.assert_valid(init, host(lines, "List"), host(lines, "Detail"))

    def test_the_unsaved_mark_compares_the_id(self):
        lines = make_visits(fields=[field_def("Paciente", "Paciente", "text"),
                                    field_def("PedidoID", "Pedido", "record", entity=self.orders)])
        self.assertIn("Coalesce(cmbVisitFieldPedidoID.Selected.ID, startValue) <> startValue",
                      prop(form(lines), "lblUnsaved", "Visible"))


class Page(FormCase):
    def test_title_and_save_text_follow_the_open_record(self):
        for root, prefix in ((form(self.orders), ""), (form(self.orders, "steps"), ""),
                             (tpl_form.form_dialog(self.orders), "OrderDialog")):
            title = "lblOrderDialogHeadTitle" if prefix else "lblTitle"
            self.assertEqual(prop(root, title, "Text"), '=If(IsBlank(varOrderId), "Nuevo pedido", "Editar pedido")')
            self.assertEqual(prop(root, f"btn{prefix}Save", "Text"),
                             '=If(IsBlank(varOrderId), "Guardar pedido", "Guardar cambios")')

    def sims(self, e, width, **values):
        """(layout, prefix of the names) of the page, the steps and both dialogs of an entity while creating."""
        small = make_visits(fields=[field_def("Paciente", "Paciente", "text", required=True)], singular=e.texts["count_one"])
        for root, prefix, key in ((form(e), "", "Order"), (form(e, "steps"), "", "Order"),
                                  (tpl_form.form_dialog(e), "OrderDialog", "Order"),
                                  (tpl_form.form_dialog(small), "VisitDialog", "Visit")):
            known = {f"var{key}Id": None, f"var{key}Step": 2, f"con{prefix}Empty.Visible": False, "hasAccess": True,
                     f"lbl{prefix}Unsaved.Visible": True, f"lbl{prefix}Fix.Visible": False, "lblSubtitle.Text": "", "varRank": 3, **values}
            yield Layout(root if "on_visible" in root else {"children": [root]}, width, **known), prefix

    def test_every_save_text_fits_its_button(self):
        for singular in ("pedido", "orden de mantenimiento", "orden de mantenimiento preventivo"):
            e = make_orders(singular=singular)
            for width in (320, 360, 640, 768, 1024, 1440):
                for i, (sim, prefix) in enumerate(self.sims(e, width)):
                    with self.subTest(singular, width=width, form=i):
                        text = str(sim.get(f"btn{prefix}Save", "Text"))
                        self.assertIn(text, (e.texts["save"], "Guardar"))
                        room = sim.get(f"con{prefix}Save", "Width")
                        self.assertGreaterEqual(room, int(kit.text_width(text)) + 56)
                        row = sim.get(f"con{prefix}SaveRow", "Width") - 32
                        if width >= 640:
                            mark = sim.get(f"lbl{prefix}Unsaved", "Width")
                            self.assertGreaterEqual(mark, int(kit.text_width("Cambios sin guardar", 12)))
                            room += mark + sim.get(f"btn{prefix}Cancel", "Width")
                        self.assertLessEqual(room, row + 0.01)
        # A normal name keeps its own text everywhere; a long one only where it fits.
        self.assertNotIn('"Guardar"', prop(form(make_orders()), "btnSave", "Text"))
        shown = {w: str(next(self.sims(e, w))[0].get("btnSave", "Text")) for w in (360, 768, 1024, 1440)}
        self.assertEqual(shown, {360: "Guardar", 768: e.texts["save"], 1024: e.texts["save"], 1440: e.texts["save"]})

    def test_the_short_save_text_can_be_replaced(self):
        e = make_orders(singular="orden de mantenimiento preventivo")
        self.assertIn('"Save"', prop(form(e, texts={"save_short": "Save"}), "btnSave", "Text"))

    def test_a_long_title_wraps(self):
        e = make_orders(singular="orden de mantenimiento preventivo")
        for width in (360, 768, 1024, 1440):
            for i, (sim, prefix) in enumerate(self.sims(e, width)):
                with self.subTest(width=width, form=i):
                    title = "lblTitle" if not prefix else f"lbl{prefix}HeadTitle"
                    box = "conTitleRow" if not prefix else f"con{prefix}HeadHead"
                    node = sim.nodes[title]["props"]
                    self.assertEqual((node.get("AutoHeight"), node.get("Wrap")), ("=true", None))
                    self.assertEqual(sim.lines(title) > 1, width == 360)
                    self.assertGreaterEqual(sim.get(box, "Height"), sim.get(title, "Height"))

    def test_the_unsaved_mark_has_a_width_on_a_phone(self):
        for width in (360, 768, 1024, 1440):
            for sim, prefix in self.sims(make_orders(), width):
                self.assertGreaterEqual(sim.get(f"lbl{prefix}Unsaved", "Width"), 128, (width, prefix))

    def test_opening_starts_clean(self):
        opened = form(self.orders)["on_visible"]
        self.assertNotIn("varOrderStep", opened)
        self.assertIn("Set(varOrderStep, 1)", form(self.orders, layout="steps")["on_visible"])
        for part in ("Set(varOrderTried, false)", "Set(varOrderLeave, false)", self.orders.reset()):
            self.assertIn(part, opened)

    def test_sections_are_cards_and_long_fields_take_the_row(self):
        screen = form(self.orders)
        self.assertEqual([prop(screen, f"lblSection{i}", "Text") for i in (1, 2)], ['="Datos generales"', '="Observaciones"'])
        self.assertEqual(prop(screen, "conSection1", "RadiusTopLeft"), "=varTheme.Radius.L")
        first = named(screen, "conRow1x1")
        self.assertIn("LayoutDirection.Vertical, LayoutDirection.Horizontal", first["props"]["LayoutDirection"])
        self.assertEqual([k["name"] for k in first["children"]], ["conOrderFieldCodigo", "conOrderFieldCliente"])
        notes = named(screen, "conOrderFieldNotas")
        self.assertEqual(notes["props"]["AlignInContainer"], "=AlignInContainer.Stretch")
        self.assertIn(notes, named(screen, "conSection2")["children"])

    def test_every_field_is_there_once(self):
        for root in (form(self.orders), form(self.orders, "steps"), tpl_form.form_dialog(self.orders)):
            names = [n["name"] for n in nodes(root)]
            self.assertEqual([names.count(f.input) for f in self.orders.fields], [1] * len(self.orders.fields))

    def test_saving_goes_back_and_runs_once(self):
        for back, expected in ((None, "Back()"), ("Navigate(scrOrderList)", "Navigate(scrOrderList)")):
            screen = form(self.orders, back=back)
            save = prop(screen, "btnSave", "OnSelect")
            success = save.index('MostrarAviso("success"')
            self.assertGreater(save.index(expected), success)
            self.assertLess(save.index('MostrarAviso("error"'), success)
            self.assertEqual(save.count("Set(varSaving, true)"), 1)
            self.assertEqual(prop(screen, "btnSave", "DisplayMode"), "=" + WRITE_MODE)

    def test_the_page_needs_the_permission(self):
        self.assertEqual(prop(form(self.orders), "conPage", "Visible"), "=hasAccess && varRank >= 2")
        self.assertEqual(prop(form(self.visits), "conPage", "Visible"), "=hasAccess && (hasAccess || isAdmin)")

    def test_the_app_can_limit_who_opens_the_form(self):
        rule = templates.screen_access("Pedidos")
        for layout in tpl_form.LAYOUTS:
            screen = form(self.orders, layout, allowed=rule)
            self.assertEqual(prop(screen, "conPage", "Visible"), f"={rule} && varRank >= 2")
            self.assertEqual(prop(screen, "conNoAccess", "Visible"), f"=!({rule} && varRank >= 2)")
        self.assertEqual(prop(form(self.orders, allowed="isAdmin || varRank > 1"), "conPage", "Visible"),
                         "=(isAdmin || varRank > 1) && varRank >= 2")
        for wrong in ("", "=isAdmin", None):
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, "allowed"):
                form(self.orders, allowed=wrong)

    def test_a_missing_record_hides_the_form(self):
        for layout in tpl_form.LAYOUTS:
            screen = form(self.orders, layout)
            self.assertEqual(prop(screen, "conEmpty", "Visible"),
                             "=!IsBlank(varOrderId) && IsBlank(LookUp(colPedidos, ID = varOrderId).ID)")
            self.assertEqual(prop(screen, "lblEmpty", "Text"), '="Este pedido ya no existe."')
            for name in ("conSection1", "conSaveRow"):
                self.assertIn("!conEmpty.Visible", prop(screen, name, "Visible"))
            self.assertEqual(prop(screen, "btnMissing", "OnSelect"), "=" + SecondClick.ONCE)

    def test_the_error_summary_reads_the_error_texts(self):
        shown = prop(form(self.orders), "lblFix", "Visible")
        for name in ("Codigo", "Cliente", "Peso"):
            self.assertIn(f"lblOrderError{name}.Visible", shown)
        self.assertNotIn("ErrorNotas", shown)
        free = make_visits(fields=[field_def("Paciente", "Paciente", "text")])
        self.assertNotIn("lblFix", [n["name"] for n in nodes(form(free))])


class Unsaved(FormCase):
    def test_every_way_out_asks_first(self):
        for layout in tpl_form.LAYOUTS:
            screen = form(self.orders, layout, back="Navigate(scrOrderList)")
            ask = ("If(hasAccess && varRank >= 2 && lblUnsaved.Visible, Set(varOrderExit, {}); "
                   "Set(varOrderLeave, true), {})")
            for name in ("btnBack", "btnCancel"):
                self.assertEqual(prop(screen, name, "OnSelect"), "=" + ask.format("false", "Navigate(scrOrderList)"), name)
            self.assertEqual(prop(screen, "btnReturn", "OnSelect"), "=" + ask.format("true", "Navigate(scrWelcome)"))
            self.assertEqual(prop(screen, "btnExit", "OnSelect"),
                             "=Set(varUserMenu,false); " + ask.format("true", "Navigate(scrWelcome)"))
            self.assertEqual(prop(screen, "btnLeaveCancel", "OnSelect"), "=Set(varOrderLeave, false)")
            self.assertEqual(prop(screen, "btnLeaveCancel", "Text"), '="Seguir editando"')

    def test_after_confirming_each_way_out_goes_to_its_own_place(self):
        for kw, back, leave in (({}, SecondClick.ONCE, "Navigate(scrWelcome)"),
                                (dict(back="Navigate(scrOrderList)", exit="Exit()"), "Navigate(scrOrderList)", "Exit()")):
            screen = form(self.orders, **kw)
            self.assertEqual(prop(screen, "btnLeaveConfirm", "OnSelect"),
                             f"=Set(varOrderLeave, false); If(varOrderExit, {leave}, {back})")
            save = prop(screen, "btnSave", "OnSelect")          # saving never leaves the app
            self.assertIn(back, save)
            self.assertNotIn(leave, save)

    def test_every_field_is_compared_with_its_start(self):
        for root, name in ((form(self.orders), "lblUnsaved"), (tpl_form.form_dialog(self.orders), "lblOrderDialogUnsaved")):
            dirty = prop(root, name, "Visible")
            self.assertEqual(dirty.count("LookUp(colPedidos, ID = varOrderId)"), 1)
            for f in self.orders.fields:
                self.assertIn(f.typed(), dirty)
                self.assertIn(f.default("openRecord"), dirty)
            # A record that is gone cannot be saved, so leaving it does not ask.
            self.assertIn("(IsBlank(varOrderId) || !IsBlank(openRecord.ID)) && ", dirty)

    def test_a_blank_text_and_an_empty_dropdown_are_not_changes(self):
        dirty = prop(form(self.orders), "lblUnsaved", "Visible")
        self.assertIn('Coalesce(txtOrderFieldCliente.Text, "") <> Coalesce(openRecord.Cliente, "")', dirty)
        self.assertIn('Coalesce(txtOrderFieldPeso.Text, "") <> Coalesce(Text(openRecord.Peso), "")', dirty)
        self.assertIn("Coalesce(drpOrderFieldEstado.Selected.Value, startValue) <> startValue", dirty)


class Steps(FormCase):
    def test_one_section_at_a_time_with_progress(self):
        screen = form(self.visits, "steps")
        for i in (1, 2, 3):
            self.assertEqual(prop(screen, f"conSection{i}", "Visible"), f"=varVisitStep = {i} && !conEmpty.Visible")
            self.assertIn(f"varVisitStep >= {i}", prop(screen, f"rctStep{i}", "Fill"))
        self.assertEqual(prop(screen, "lblStep", "Text"), '="Paso " & varVisitStep & " de " & 3')
        self.assertEqual(prop(screen, "btnPrevious", "Visible"), "=varVisitStep > 1")
        self.assertEqual(prop(screen, "conNext", "Visible"), "=varVisitStep < 3")
        self.assertEqual(prop(screen, "conSave", "Visible"), "=varVisitStep = 3")

    def test_next_checks_only_the_current_step(self):
        action = prop(form(self.visits, "steps"), "btnNext", "OnSelect")
        first, second = action.index("txtVisitFieldPaciente"), action.index("dteVisitFieldFecha")
        self.assertLess(action.index("1, "), first)
        self.assertLess(first, second)
        self.assertNotIn("txtVisitFieldCosto", action)              # the last step is checked by save
        self.assertLess(action.index("Set(varVisitTried, true)"), action.index("Set(varVisitStep, varVisitStep + 1)"))
        self.assertIn("Set(varVisitTried, false); Set(varVisitStep, varVisitStep + 1)", action)

    def test_a_failed_save_opens_the_step_with_the_problem(self):
        save = prop(form(self.visits, "steps"), "btnSave", "OnSelect")
        self.assertIn("Set(varVisitTried, true); Set(varVisitStep, If(", save)
        self.assertEqual(save.count("LookUp(colCitas, ID = varVisitId)"), 1)
        self.assertNotIn("Set(varVisitStep", prop(form(self.visits), "btnSave", "OnSelect"))

    def test_the_summary_tells_only_the_current_step(self):
        shown = prop(form(self.visits, "steps"), "lblFix", "Visible")
        self.assertIn("varVisitStep = 1 && (lblVisitErrorPaciente.Visible)", shown)
        self.assertIn("varVisitStep = 2 && (lblVisitErrorFecha.Visible || lblVisitErrorMedico.Visible)", shown)


class Texts(FormCase):
    def test_every_text_can_be_replaced(self):
        def mark(value):
            return tuple(map(mark, value)) if isinstance(value, tuple) else "§" + "".join(re.findall(r"\{\w+\}", value))
        english = {k: mark(v) for k, v in {**tpl_form.TEXTS, **self.orders.texts}.items()}
        data = {w for pair in ROLES for w in pair} | set(STATES) | {f.label for f in self.orders.fields}
        data |= {f.label + " *" for f in self.orders.fields} | {"Observaciones", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "error"}
        for root in (form(self.orders, texts=english), form(self.orders, "steps", texts=english),
                     tpl_form.form_dialog(self.orders, texts=english)):
            found = set()
            for node in nodes(root):
                for key in ("Text", "Tooltip", "AccessibleLabel", "HintText", "OnSelect", "Items", "TrueText", "FalseText"):
                    value = node["props"].get(key, "")
                    if key == "OnSelect":
                        value = " ".join(re.findall(r'MostrarAviso\("\w+", (.*?), (?:""|varErrorDatos)\)', value, re.S))
                    found |= set(re.findall(r'"((?:[^"]|"")*)"', value))
            shown = {t for t in found if re.search(r"[^\W\d_]{2}", t) and "§" not in t}
            self.assertEqual(shown - data, set())

    def test_the_entity_texts_are_the_default(self):
        e = make_orders(texts={"cancel": "Descartar", "edit": "Cambiar pedido"})
        screen = form(e)
        self.assertEqual(prop(screen, "btnCancel", "Text"), '="Descartar"')
        self.assertIn("Cambiar pedido", prop(screen, "lblTitle", "Text"))

    def test_the_public_module_describes_the_template(self):
        out = "\n".join(templates._describe("form"))
        for word in ("form_screen(", "form_dialog(", "Example"):
            self.assertIn(word, out)
        self.assertTrue(any(line.startswith("form") and "page, steps" in line for line in templates._index()))
        scope = {n: getattr(templates, n) for n in ("form_screen", "form_dialog", "entity", "field_def")}
        scope["orders"] = self.orders
        self.assert_valid(self.init, eval(textwrap.dedent(tpl_form.ABOUT["example"]), scope))

    def test_the_template_names_no_app(self):
        code = (CORE / "library/templates/tpl_form.py").read_text(encoding="utf-8")
        for word in ("RGBA(", "colPedidos"):
            self.assertNotIn(word, code)


if __name__ == "__main__":
    unittest.main()
