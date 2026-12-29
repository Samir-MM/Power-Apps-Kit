"""The template foundation, the Welcome and Users templates and the public templates module.

The screens are built with two looks that share nothing: small radii with an orange brand, and large radii with a teal
brand, a warm canvas and another font.
"""
import contextlib
import importlib.util
import io
import json
import re
import subprocess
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
import tpl_list  # noqa: E402
import tpl_users  # noqa: E402
import tpl_welcome  # noqa: E402
from tpl_entity import KINDS, entity, field_def, seed_records  # noqa: E402
import validate  # noqa: E402
from layout_sim import Layout  # noqa: E402

SHARP = dict(
    light=dict(ink="#0B1F3A", text2="#2F4560", muted="#52657E", soft="#EEF2F7", edge="#D9E1EB", edgeStrong="#B8C5D6",
               primary="#C2410C", primaryHover="#9A3412", primarySoft="#FFF1E7", primaryText="#9A3412",
               primaryEdge="#FBC9A4", danger="#C81E1E", dangerHover="#A31515"),
    dark=dict(ink="#F1F5FA", text2="#CBD6E4", muted="#9DB0C8", surface="#0F1C2E", soft="#17273D", subtle="#122136",
              edge="#24384F", edgeStrong="#3B536F", onInk="#0B1F3A", primary="#C2410C", primaryHover="#9A3412",
              primarySoft="#3A1D0D", primaryText="#FDBA74", primaryEdge="#7C3A14"),
    canvas=("#FFFFFF", "#0A1422"), radii=(4, 6, 8), font="Segoe UI")
SOFT = dict(
    light=dict(ink="#22302E", text2="#435452", muted="#5F6A66", soft="#F6F2EB", subtle="#FBF8F3", edge="#E8E0D4",
               edgeStrong="#D2C7B6", primary="#0F766E", primaryHover="#0B5C56", primarySoft="#E2F3F0",
               primaryText="#0B5C56", primaryEdge="#B5DDD7"),
    dark=dict(ink="#F4F0E9", text2="#D8D1C6", muted="#B0A99D", surface="#1F1D1A", soft="#2A2723", subtle="#24211E",
              edge="#38342E", edgeStrong="#544E45", onInk="#1F1D1A", primary="#0F766E", primaryHover="#0B5C56",
              primarySoft="#12332F", primaryText="#7FE3D3", primaryEdge="#1F5750"),
    canvas=("#FAF6EF", "#151311"), radii=(10, 14, 20), font="Lato")
LOOKS = {"sharp": SHARP, "soft": SOFT}
ROLES = [("Lector", "Consulta"), ("Editor", "Despachador"), ("Admin", "Coordinación")]
WIDTHS = (360, 768, 1024, 1440)
EXTRA = ("Sede", ["Norte", "Sur"])
SCREENS = [dict(Pantalla="Inicio", Descripcion="Entrada", RolMinimo="Lector", Fijo=True),
           dict(Pantalla="Pedidos", Descripcion="Registro de pedidos", RolMinimo="Editor", Fijo=False)]
VERSIONS = [dict(Version="1.1", Fecha="2026-12-21", Tipo="Mejorado", Cambios=["Roles por pantalla."]),
            dict(Version="1.0", Fecha="2026-12-14", Tipo="Nuevo", Cambios=["Primera entrega."])]
VISUAL = dict(svg="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 80 60'><rect width='80' height='60' fill='#F8FAFC'/></svg>",
              fill="#0B1F3A", alt="Mapa")
START = "Navigate(scrUsers)"
NAV_ITEMS = [dict(key="Users", title="Usuarios", icon="users", action="Navigate(scrUsers)", visible="isAdmin"),
             dict(key="Help", title="Ayuda", icon="headset", action='Launch("mailto:soporte@example.com")',
                  visible="hasAccess")]


def person(name, role, active=True):
    return {"Nombre": name, "Correo": name.lower().replace(" ", ".") + "@example.com", "Sede": "Norte", "Rol": role,
            "Activo": active, "Color": "#0F766E"}


PEOPLE = [person("Rosa Quispe", "Admin"), person("Marco Salinas", "Editor"), person("Nadia Flores", "Lector", False)]


def state(look=None, **kw):
    options = dict(people=PEOPLE, extra_field=EXTRA, tester={"Sede": "Sur", "Color": "#4F46E5"}, versions=VERSIONS,
                   screens=SCREENS)
    options.update(kw)
    return base.app_state(base.app_look(**(look or SHARP)), **options)


def welcome(layout="split", **kw):
    options = dict(app_name="Prueba", tagline="Todo en su lugar.", layout=layout, roles=ROLES, start=START,
                   logo_icon="LogoMark", versions=2, facts=[("Sede", "myAccount.Sede")],
                   request_access='Launch("mailto:soporte@example.com")', visual=VISUAL if layout == "split" else None)
    options.update(kw)
    return templates.welcome_screen(**options)


def users(layout="table", **kw):
    options = dict(title="Usuarios", subtitle="Personas y roles", layout=layout, roles=ROLES, extra_field=EXTRA)
    options.update(kw)
    return templates.users_screen(**options)


def nodes(screen):
    return [n for root in screen["children"] for n in base.walk(root)]


def named(screen, name):
    return next(n for n in nodes(screen) if n["name"] == name)


def write(init, screens, folder):
    path = Path(folder) / "App.pa.yaml"
    with contextlib.redirect_stdout(io.StringIO()):
        pb.write_app(screens, path, init, palette=kit.LIGHT_HEX)
    return path


class TemplateCase(unittest.TestCase):
    def setUp(self):
        self.init = state()

    def folder(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return tmp.name

    def assert_valid(self, init, *screens):
        path = write(init, screens, self.folder())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = validate.main(["--strict", str(path)])
        self.assertIn("0 error(s), 0 warning(s)", out.getvalue(),
                      "\n".join(x for x in out.getvalue().splitlines() if ": note:" not in x))
        self.assertFalse(code)
        return path


class Look(unittest.TestCase):
    def test_a_partial_palette_completes_the_default_one(self):
        look = base.app_look({"primary": "#C2410C"}, {"primary": "#C2410C"})
        self.assertEqual(set(look), {"light", "dark", "light_hex", "dark_hex"})
        tints = kit.brand_tints("#C2410C", kit.LIGHT_PALETTE["surface"], False)
        self.assertEqual(look["light"], kit.theme_mode({**kit.LIGHT_PALETTE, **tints, "primary": "#C2410C"}))
        for name in ("Success", "Danger", "Warning", "Info"):       # the tones say something: they never follow the brand
            self.assertEqual(look["light"]["Color"][name], kit.theme_mode(kit.LIGHT_PALETTE)["Color"][name])
        self.assertEqual(look["light_hex"]["Accent"], "#C2410C")

    def test_canvas_radii_and_font_reach_both_modes(self):
        look = base.app_look(**SOFT)
        for mode, canvas in (("light", "250, 246, 239"), ("dark", "21, 19, 17")):
            self.assertEqual(look[mode]["Radius"], {"S": 10, "M": 14, "L": 20})
            self.assertEqual(look[mode]["Font"], "Font.Lato")
            self.assertEqual(look[mode]["Color"]["Background"], f"RGBA({canvas}, 1)")
        self.assertEqual(look["dark_hex"]["Canvas"], "#151311")

    def test_mistakes_raise(self):
        for args in (dict(light={"primry": "#000000"}, dark={}), dict(light={}, dark={}, canvas="#FFFFFF"),
                     dict(light={}, dark={}, radii=(1, 2))):
            with self.subTest(args), self.assertRaises(ValueError):
                base.app_look(**args)

    def test_a_color_that_is_not_hex_is_named(self):
        for args, name in ((dict(light={"primary": "blue"}, dark={}), "primary"),
                           (dict(light={}, dark={"ink": "#12F"}), "ink"), (dict(light={}, dark={"focus": 3}), "focus"),
                           (dict(light={}, dark={}, canvas=("#FFFFFF", "black")), "canvas")):
            with self.subTest(args), self.assertRaisesRegex(ValueError, f"{name}.*#RRGGBB"):
                base.app_look(**args)
        base.app_look({"hover": "RGBA(0, 0, 0, 0.1)"}, {})        # a tint is a formula, not a hex color


class State(TemplateCase):
    def test_the_shared_state_is_defined(self):
        self.assertLessEqual({"varMe", "myEmail", "myAccount", "varRole", "varRank", "hasAccess", "isAdmin", "appVersions",
                              "latestVersions", "appAvatarColors"}, set(self.init.formulas))
        self.assertRegex(self.init.onstart, r"ClearCollect\(\s*Usuarios,")
        self.assertIn("CargarUsuarios() && CargarPantallas()", self.init.onstart)
        self.assertEqual(list(self.init.functions)[:3], ["CargarUsuarios", "GuardarUsuario", "CambiarAccesoUsuario"])
        self.assertNotIn("CargarPantallas", state(screens=()).functions)

    def test_the_app_adds_loads_and_formulas(self):
        init = state(loads=[kit.seed("colPedidos", [{"Codigo": "P-1"}])], formulas={"openOrders": "CountRows(colPedidos)"})
        self.assertIn("colPedidos", init.onstart)
        self.assertEqual(init.formulas["openOrders"], "CountRows(colPedidos)")
        for name in ("isAdmin", "ISADMIN"):
            with self.assertRaises(ValueError):
                state(formulas={name: "true"})

    def test_every_template_icon_is_registered_and_the_app_wins(self):
        mark = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 8 8'><rect width='8' height='8' fill='#123456'/></svg>",
                "White")
        text = state(icons={"LogoMark": mark}).formulas["varIconSets"]
        for name in (*kit.ICONS, *base.ICONS, *tpl_welcome.ICONS, *tpl_users.ICONS):
            self.assertRegex(text, rf"\b{name}: ")
        self.assertIn("123456", text)

    def test_no_versions_and_no_people_keep_the_columns(self):
        init = state(versions=(), people=[])
        self.assertIn("Fecha", init.formulas["appVersions"])
        self.assert_valid(init, welcome(versions=0), users())

    def test_mistakes_raise(self):
        for kw in (dict(tester={}), dict(extra_field=("Dos palabras", ["A"])), dict(people=[{"Nombre": "Ana"}]),
                   dict(people=[person("Ana Paz", "Jefe")])):
            with self.subTest(kw), self.assertRaises(ValueError):
                state(**kw)

    def test_a_row_with_a_missing_key_is_named(self):
        for option, rows in (("screens", SCREENS), ("versions", VERSIONS)):
            for key in rows[0]:
                broken = [rows[0], {k: v for k, v in rows[1].items() if k != key}]
                with self.subTest(option, key=key), self.assertRaisesRegex(ValueError, rf"{option} lacks \['{key}'\]"):
                    state(**{option: broken})
        state(screens=[{**SCREENS[0], "Orden": 1}])        # a column more is the app's business

    def test_a_formula_only_looks_up_screens_with_a_row(self):
        access = tpl_users.screen_access
        for formula, rows, shown in (
                (access("Pedido"), SCREENS, ("opensOrders", "'Pedido'", "'Inicio', 'Pedidos'")),
                ('!IsBlank(LookUp( colPantallas, Pantalla="pedidos" ))', SCREENS, ("opensOrders", "'pedidos'")),
                (f'{access("Pedidos")} || {access("Ventas")}', SCREENS, ("opensOrders", "'Ventas'")),
                (access("Pedidos"), (), ("opensOrders", "'Pedidos'", "none"))):
            with self.subTest(formula, rows=len(rows)):
                with self.assertRaises(ValueError) as caught:
                    state(screens=rows, formulas={"opensOrders": formula})
                for part in shown:
                    self.assertIn(part, str(caught.exception))

    def test_a_formula_with_a_known_screen_or_another_table_is_kept(self):
        quoted = 'Pedidos "VIP"'
        rows = [*SCREENS, dict(SCREENS[1], Pantalla=quoted)]
        formulas = {"opensOrders": tpl_users.screen_access("Pedidos"), "opensVip": tpl_users.screen_access(quoted),
                    "lastVisit": 'LookUp(colVisitas, Pantalla = "Otra", Fecha)'}
        init = state(screens=rows, formulas=formulas)
        self.assertLessEqual(formulas.items(), init.formulas.items())

    def test_the_parent_of_every_sample_record_exists(self):
        clients = entity(key="Client", collection="colClientes", singular="cliente", plural="clientes", gender="m",
                         title="Nombre", fields=[field_def("Nombre", "Nombre", "text")])
        visits = entity(key="Visit", collection="colVisitas", singular="visita", plural="visitas", gender="f", title="Motivo",
                        fields=[field_def("Motivo", "Motivo", "text"),
                                field_def("ClienteID", "Cliente", "record", entity=clients)])
        parents = seed_records(clients, [dict(ID=7, Nombre="Ana"), dict(Nombre="Luz")])
        good = seed_records(visits, [dict(Motivo="Alta", ClienteID=7), dict(Motivo="Baja", ClienteID=8), dict(Motivo="Sin")])
        bad = seed_records(visits, [dict(Motivo="Alta", ClienteID=7), dict(Motivo="Control", ClienteID=1)])
        for loads in ([parents, good], [good, parents], iter([good, parents])):
            self.assertIn("colVisitas", str(state(loads=loads)))
        second, first = ("Visit row 2 (Control)", "the ID 1,"), ("Visit row 1 (Alta)", "the ID 7,")
        for loads, shown in (([parents, bad], second), ([bad, parents], second), ([bad], first),
                             ([seed_records(clients, []), bad], first)):
            with self.subTest(shown, loads=len(loads)):
                with self.assertRaises(ValueError) as caught:
                    state(loads=loads)
                for part in (*shown, "ClienteID", "colClientes"):
                    self.assertIn(part, str(caught.exception))
        # Rows the app loads by hand cannot be read here, so they are not judged.
        state(loads=[bad, kit.seed("colClientes", [dict(Id=1, Nombre="Ana")])])

    def test_the_extra_field_is_a_column_with_its_options(self):
        for wrong in ("Sede", ("Sede",), ("Sede", "Norte"), ("Sede", []), ("Sede", ["Norte", " "]), ("Sede", ["Norte", 3]),
                      ("Rol", ["Lector", "Editor"]), ("nombre", ["A"]), ("Color", ["A"]), ("Activo", ["A"]), ("id", ["A"])):
            with self.subTest(wrong):
                for call in (lambda: state(extra_field=wrong), lambda: users(extra_field=wrong)):
                    with self.assertRaisesRegex(ValueError, "extra_field"):
                        call()

    def test_people_have_their_own_mail_and_a_hex_color(self):
        twin = dict(person("Rosa Quispe", "Lector"), Correo=" ROSA.quispe@example.com ")
        with self.assertRaisesRegex(ValueError, "rosa.quispe@example.com"):
            state(people=[*PEOPLE, twin])
        with self.assertRaisesRegex(ValueError, "Color.*#RRGGBB"):
            state(people=[dict(PEOPLE[0], Color="teal")])
        with self.assertRaisesRegex(ValueError, "Color.*#RRGGBB"):
            state(tester={"Sede": "Sur", "Color": "teal"})
        state(people=[dict(PEOPLE[0], Color="")])        # blank: the avatar takes a color from the name

    def test_the_load_notice_can_be_replaced(self):
        notice = "No se pudieron cargar los datos. Vuelve a abrir la aplicación."
        self.assertIn(f'Notify("{notice}", NotificationType.Error)', self.init.onstart)
        init = state(texts={"load_failed": 'Data did not load. "Reopen" the app.'})
        self.assertNotIn(notice, init.onstart)
        self.assertIn('Notify("Data did not load. ""Reopen"" the app.", NotificationType.Error)', init.onstart)
        self.assert_valid(init, welcome(), users())
        with self.assertRaises(ValueError):
            state(texts={"hello": "x"})

    def test_a_screen_before_the_state_says_what_to_do(self):
        with mock.patch.object(pb, "THEME", {}):
            for call in (welcome, users):
                with self.assertRaisesRegex(ValueError, "app_state"):
                    call()


class Helpers(TemplateCase):
    def test_role_formulas(self):
        self.assertEqual(base.rank("varRole"), 'Switch(varRole, "Admin", 3, "Editor", 2, "Lector", 1, 0)')
        self.assertEqual(base.role_label("varRole", ROLES, "Nada"),
                         'Switch(varRole, "Lector", "Consulta", "Editor", "Despachador", "Admin", "Coordinación", "Nada")')
        self.assertEqual(base.role_key("drpRole.Selected.Value", ROLES),
                         'Switch(drpRole.Selected.Value, "Consulta", "Lector", "Despachador", "Editor", "Coordinación", "Admin")')
        for roles in (ROLES[:2], ROLES[::-1], [(key, "Igual") for key, _ in ROLES], [(key, "") for key, _ in ROLES]):
            with self.assertRaises(ValueError):
                base.check_roles(roles)
        for roles in (["Lector", "Editor", "Admin"], dict(ROLES), None, [("Lector", 1), ("Editor", 2), ("Admin", 3)]):
            with self.subTest(roles), self.assertRaisesRegex(ValueError, "roles needs three different labels"):
                base.check_roles(roles)

    def test_texts_become_formulas(self):
        self.assertEqual(base.fx_text("Editar a {name}", name="ThisItem.Nombre"), '"Editar a " & ThisItem.Nombre')
        self.assertEqual(base.fx_text('Dice "hola" {other}', name="x"), '"Dice ""hola"" {other}"')
        self.assertEqual(base.fx_text("{name}", name="x"), "x")
        self.assertEqual(base.fx_text("", name="x"), '""')

    def test_texts_are_checked(self):
        defaults = {"one": "Uno", "pair": ("A", "B")}
        self.assertEqual(base.merge_texts(defaults, {"one": "One"}), {"one": "One", "pair": ("A", "B")})
        for wrong in ({"two": "x"}, {"one": 3}, {"pair": "A"}, {"pair": ("A",)}):
            with self.subTest(wrong), self.assertRaises(ValueError):
                base.merge_texts(defaults, wrong)

    def test_total_counts_without_the_table(self):
        self.assertEqual(base.total("Filter(colPedidos, Activo)"), "CountIf(colPedidos, Activo)")
        self.assertEqual(base.total("colPedidos"), "CountRows(colPedidos)")
        with self.assertRaises(ValueError):
            base.total("Sort(Filter(colPedidos, Activo), Fecha)")

    def test_step_has_no_comma(self):
        fx = base.below(800)
        self.assertNotIn(",", fx)
        for width, expected in ((320, 1), (799, 1), (800, 0), (2560, 0)):
            self.assertEqual(int(eval(fx[4:-1].replace("App.Width", str(width)))), expected, width)

    def test_clip_keeps_the_full_label(self):
        node = base.clip(kit.T("lblName", ""), "ThisItem.Nombre", 8)
        self.assertEqual(node["props"]["AccessibleLabel"], "=ThisItem.Nombre")
        self.assertIn("Self.Width / 8", node["props"]["Text"])

    def test_writes_run_once_at_a_time(self):
        write_, read = kit.button("btnSave", "Guardar", "Patch(colPedidos, varRow, {A: 1})"), kit.button("btnGo", "Ir", "Back()")
        base.guard_writes([write_, read])
        first = dict(write_["props"])
        self.assertTrue(first["OnSelect"].startswith("=Set(varSaving, true);"))
        self.assertTrue(first["OnSelect"].endswith("Set(varSaving, false)"))
        self.assertIn("If(varSaving, DisplayMode.Disabled", first["DisplayMode"])
        self.assertEqual(read["props"]["OnSelect"], "=Back()")
        base.guard_writes([write_])          # a write that already holds the guard is left alone
        self.assertEqual(write_["props"], first)

    def test_going_back_runs_once_per_visit(self):
        words = kit.button("btnWords", "Ir", 'Notify("Back() no"); Back(ScreenTransition.None)')
        screen = base.shell("scrThing", "Thing", template="thing", back="Back()", roles=ROLES, sections=[words],
                            texts=base.merge_texts(base.TEXTS, None), on_visible="Set(varX, 1)")
        once = "If(!varThingLeft, Set(varThingLeft, true); {})"
        self.assertEqual(named(screen, "btnBack")["props"]["OnSelect"], "=" + once.format("Back()"))
        self.assertEqual(named(screen, "btnWords")["props"]["OnSelect"],
                         '=Notify("Back() no"); ' + once.format("Back(ScreenTransition.None)"))
        self.assertEqual(screen["on_visible"], "Set(varUserMenu, false); Set(varThingLeft, false); Set(varX, 1)")
        # Opening a screen by its name twice ends in the same place: nothing to guard.
        named_way = base.shell("scrThing", "Thing", template="thing", back="Navigate(scrHome)", roles=ROLES, sections=[],
                               texts=base.merge_texts(base.TEXTS, None))
        self.assertNotIn("varThingLeft", str(named_way))

    def test_every_kind_of_field_has_its_weight(self):
        # A copy of the module alone, before any template can add to it.
        spec = importlib.util.spec_from_file_location("fresh_base", base.__file__)
        fresh = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fresh)
        self.assertEqual(set(fresh.WEIGHTS), set(KINDS))
        self.assertEqual(fresh.WEIGHTS["record"], fresh.WEIGHTS["text"])

    def test_kit_texts_replace_whole_literals_once(self):
        node = kit.T("lblA", '="Cerrar" & "Cerrar todo" & "Cancelar"')
        base.kit_texts([node], {"close": "Cancelar", "cancel": 'No "ya"'}, {"close": "Cerrar", "cancel": "Cancelar"})
        self.assertEqual(node["props"]["Text"], '="Cancelar" & "Cerrar todo" & "No ""ya"""')

    def test_kit_texts_never_touch_the_data_of_a_layer(self):
        words = ["Cancelar", "Cerrar", "Cerrar ventana"]
        items = "[" + ", ".join(map(base.q, words)) + "]"
        kids = [kit.dialog_head("Ask", "Cerrar", "Cancelar", 'Set(varA, "Cerrar")'),
                kit.field("Kind", "Cancelar", kit.dropdown("drpKind", items, '"Cancelar"', "Cerrar")),
                kit.button("btnAskCancel", "Cancelar", 'Set(varA, "Cancelar")', "outline")]
        layer = kit.layer("Ask", "varOpen", [kit.dialog_card("AskCard", kids)], True, 'Set(varA, "Cerrar")')
        before = {n["name"]: dict(n["props"]) for n in base.walk(layer)}
        base.kit_texts([layer], {"cancel": "Cancel", "close": "Close", "close_layer": "Close window"})
        changed = {(n["name"], k): v for n in base.walk(layer) for k, v in n["props"].items() if before[n["name"]][k] != v}
        self.assertEqual(changed, {("btnAskCancel", "Text"): '="Cancel"', ("btnAskClose", "Text"): '="Close"',
                                   ("btnAskClose", "Tooltip"): '="Close"', ("btnAskScrim", "Tooltip"): '="Close window"'})

    def test_title_row_aligns_each_child(self):
        action = kit.button("btnNew", "Nuevo", "Back()")
        row = base.title_row("Pedidos", "Todos", action)
        self.assertIn("If(", row["props"]["LayoutDirection"])
        for kid in row["children"]:
            self.assertIn("AlignInContainer.", kid["props"]["AlignInContainer"])
        self.assertEqual(len(base.title_row("Pedidos", "Todos")["children"]), 1)

    def test_the_shell_hides_everything_without_permission(self):
        dialog = kit.layer("Ask", "varA || varB", [kit.dialog_card("AskCard", [kit.T("lblAsk", "Hola")])], True, "Set(varA, false)")
        screen = base.shell("scrThing", "Thing", template="thing", back="Back()", roles=ROLES, allowed="varRank >= 2",
                            texts=base.merge_texts(base.TEXTS, None), sections=[base.title_row("Cosa", "")], layers=[dialog])
        self.assertEqual(named(screen, "conPage")["props"]["Visible"], "=varRank >= 2")
        self.assertEqual(named(screen, "conNoAccess")["props"]["Visible"], "=!(varRank >= 2)")
        self.assertEqual(dialog["props"]["Visible"], "=varRank >= 2 && (varA || varB)")
        self.assertEqual({n.get("template") for n in nodes(screen)}, {"thing"})

    def test_the_foundation_names_no_template(self):
        code = (CORE / "library/templates/tpl_base.py").read_text(encoding="utf-8")
        for word in ("scrUsers", "varUserOpen", "varNewsOpen", "conPanel"):
            self.assertNotIn(word, code)
        self.assertEqual(code.count("scrWelcome"), 1)      # only as the default of exit, the entry screen of the app

    def test_the_menu_leaves_the_app_apart_from_back(self):
        def leaves(**kw):
            screen = base.shell("scrThing", "Thing", template="thing", back="Back()", roles=ROLES, sections=[],
                                texts=base.merge_texts(base.TEXTS, None), **kw)
            return [named(screen, name)["props"]["OnSelect"] for name in ("btnBack", "btnReturn", "btnExit")]
        close = "=Set(varUserMenu,false); "
        # Without permission the button says "Volver al inicio": it goes where the menu goes, not one screen back.
        back = "=If(!varThingLeft, Set(varThingLeft, true); Back())"
        self.assertEqual(leaves(), [back, "=Navigate(scrWelcome)", close + "Navigate(scrWelcome)"])
        self.assertEqual(leaves(exit="Exit()"), [back, "=Exit()", close + "Exit()"])

    def test_a_long_title_wraps_and_its_button_stays_in_the_row(self):
        long = "Órdenes de mantenimiento preventivo"
        label = "Nueva orden de mantenimiento preventivo"
        for width in WIDTHS:
            action = kit.icon_button("New", "Plus", label, "Back()", "primary", base.button_width(label, 164))
            screen = base.shell("scrThing", "Thing", template="thing", back="Back()", roles=ROLES,
                                texts=base.merge_texts(base.TEXTS, None), sections=[base.title_row(long, "Todas", action)])
            sim = Layout(screen, width, hasAccess=True)
            with self.subTest(width):
                self.assertEqual(named(screen, "lblTitle")["props"].get("AutoHeight"), "=true")
                stacked, row = width < 540, sim.get("conTitleRow", "Width") - 4
                used = sim.get("conNew", "Width") + (0 if stacked else sim.get("conTitles", "Width") + 12)
                self.assertLessEqual(used, row + 0.01)
                self.assertGreaterEqual(sim.get("conTitles", "Width"), 180)
                tall = sim.get("lblTitle", "Height") + 4 + sim.get("lblSubtitle", "Height")
                self.assertGreaterEqual(sim.get("conTitleRow", "Height"), tall + (12 + kit.CONTROL if stacked else 0))
                shown = sim.cut("btnNew", label)
                self.assertEqual(shown == label, width >= 768)
                self.assertLessEqual(int(kit.text_width(shown)) + 50, sim.get("conNew", "Width"))
                self.assertEqual(named(screen, "btnNew")["props"]["Tooltip"], f'="{label}"')

    def test_a_short_button_keeps_its_fixed_width(self):
        action = kit.icon_button("New", "Plus", "Nuevo pedido", "Back()", "primary", 164)
        base.title_row("Pedidos", "", action)
        self.assertEqual(action["props"]["Width"], "=164")


class Screens(TemplateCase):
    def test_the_split_welcome_shows_figures_over_the_tagline(self):
        node = welcome(stats=['"7 pedidos"', '"2 por revisar"'])
        names = [n["name"] for root in node["children"] for n in base.walk(root)]
        self.assertTrue({"conHeroStat1", "conHeroStat2", "lblHeroTitle"} <= set(names))
        for wrong in (dict(layout="centered", stats=['"7"']), dict(stats=['"7"'] * 4)):
            with self.assertRaises(ValueError):
                welcome(**wrong)

    def test_every_layout_and_look_is_valid(self):
        for look_name, look in LOOKS.items():
            # The two screens share no control, so each app checks one variant of each.
            for entry, layout in (("split", "table"), ("centered", "table"), ("split", "cards"), ("centered", "cards")):
                with self.subTest(look=look_name, welcome=entry, users=layout):
                    self.assert_valid(state(look), welcome(entry), users(layout))

    def test_a_template_works_alone(self):
        own = pb.screen("scrHome", [kit.V("conRoot", [kit.T("lblTitle", "Inicio", "Title")], x=0, y=0, w="Parent.Width",
                                          h="Parent.Height", pad=(24, 24, 24, 24))],
                        fill="=varTheme.Color.Background", subject="Home")
        alone = users(back="Navigate(scrHome)", exit="Navigate(scrHome)")
        self.assertNotIn("scrWelcome", "".join(v for n in nodes(alone) for v in n["props"].values()))
        self.assert_valid(self.init, own, alone)
        self.assert_valid(self.init, welcome("centered", start=kit.toast("info", '"Hola"')))

    def test_every_control_is_marked_except_the_app_fill(self):
        path = self.assert_valid(self.init, welcome(), users(access_matrix=True))
        manifest = json.loads(path.with_suffix("").with_suffix(".components.json").read_text(encoding="utf-8"))
        text = path.read_text(encoding="utf-8")
        for screen, mark in (("scr1Welcome", "welcome"), ("scr2Users", "users")):
            block = text.split(f"  {screen}:\n")[1].split("\n  scr")[0]
            names = set(re.findall(r"^\s+- (\w+):$", block, re.M))
            missing = {n for n in names if manifest.get(n, {}).get("template") != mark}
            fills = {n for n in missing if n.endswith("IconFill")}   # drawn by pa_build, the validator maps them
            self.assertEqual(missing - fills, {"conWelcomePanel"} if mark == "welcome" else set())
        self.assertEqual(manifest["btnUsersNew"]["template"], "users")
        self.assertIn("lib", manifest["btnUsersNew"])

    def test_the_look_comes_from_the_theme(self):
        for screen in (welcome(), welcome("centered"), users(access_matrix=True), users("cards")):
            for node in nodes(screen):
                for corner in pb.radius(0):
                    value = node["props"].get(corner)
                    if value in ("=6", "=8", "=12"):
                        self.assertEqual(node["props"]["Height"], f"={2 * int(value[1:])}", node["name"])

    def test_the_account_shows_the_label_and_the_stored_color(self):
        previous = kit.PROFILE_COLOR
        screen = users()
        self.assertEqual(kit.PROFILE_COLOR, previous)
        self.assertEqual(named(screen, "lblAccountRole")["props"]["Text"], "=" + base.role_label("varRole", ROLES, "Sin acceso"))
        for face in ("avaAccount", "avaMeAv"):
            self.assertIn("Coalesce(myAccount.Color,", named(screen, face)["props"]["Fill"])

    def test_the_search_shows_a_short_hint_and_reads_the_full_label(self):
        for layout in tpl_users.LAYOUTS:
            props = named(users(layout), "txtSearch")["props"]
            self.assertEqual(props["HintText"], '="Buscar usuario"')
            self.assertEqual(props["AccessibleLabel"], '="Buscar por nombre, correo, sede o rol"')

    def test_the_release_tag_follows_the_control_corners(self):
        self.assertEqual(named(welcome(), "conReleaseKind1")["props"]["RadiusTopLeft"], "=varTheme.Radius.M")

    ACCESS = dict(varLoaded=True, hasAccess=True, isAdmin=True, varLoadFailed=False, varLoading=False,
                  conNews__Width=158)

    def test_the_release_notes_button_never_covers_the_brand(self):
        name = "Gestión de pedidos"
        for width in WIDTHS:
            for layout in tpl_welcome.LAYOUTS:
                with self.subTest(width=width, layout=layout):
                    sim = Layout(welcome(layout, versions=1, app_name=name), width, **self.ACCESS)
                    left = sim.get("conNews", "X")
                    if layout == "centered":
                        top = sim.get("conRoot", "PaddingTop")
                        right = width / 2 + 24       # the logo; the name starts 56 px lower
                    else:
                        top = sim.get("conPanel", "PaddingTop")
                        right = sim.get("conPanel", "PaddingLeft") + 48 + len(name) * 16 * 0.55
                    self.assertTrue(right <= left or top >= sim.bottom("conNews"), (right, left, top))

    def test_without_release_notes_the_brand_keeps_its_place(self):
        for width in WIDTHS:
            sim = Layout(welcome("split", versions=0), width, **self.ACCESS)
            self.assertEqual(sim.get("conPanel", "PaddingTop"), 40 if width >= 900 else 24)
        self.assertTrue(named(welcome("centered", versions=0), "conRoot")["props"]["PaddingTop"].startswith("=Max(24, "))

    def test_the_welcome_has_one_way_in_and_no_menu(self):
        for layout in tpl_welcome.LAYOUTS:
            screen = welcome(layout)
            ways = [n["name"] for n in nodes(screen) if "Navigate(" in n["props"].get("OnSelect", "")]
            self.assertEqual(ways, ["btnStart"], layout)
            self.assertEqual(named(screen, "conStart")["props"]["Visible"], "=hasAccess")
            self.assertFalse([n for n in nodes(screen) if n["control"].startswith("Gallery")])

    def test_the_start_opens_the_first_screen_the_person_may_see(self):
        action = base.start_action(base.navigation([*NAV_ITEMS, dict(NAV_ITEMS[0], key="Other", visible="varRank >= 2")]))
        self.assertTrue(action.startswith('If(isAdmin, Navigate(scrUsers), varRank >= 2, Navigate(scrUsers), MostrarAviso("warning", '))
        self.assertNotIn("Launch", action)

    def test_the_navigation_is_on_the_screen_and_fits_or_folds(self):
        state()
        nav = base.navigation(NAV_ITEMS)
        for layout in tpl_users.LAYOUTS:
            screen = users(layout, nav=nav)
            names = {n["name"] for n in nodes(screen)}
            self.assertNotIn("btnBack", names)
            self.assertEqual(named(screen, "btnUsersNavLink")["props"]["OnSelect"], "=false")
            self.assertIn("Launch(", named(screen, "btnHelpNavEntry")["props"]["OnSelect"])
            self.assertEqual(named(screen, "conUsersNavLink")["props"]["Visible"], "=isAdmin")
            for width in WIDTHS:
                sim = Layout(screen, width, **self.ACCESS)
                shown, folded = sim.get("conNavLinks", "Visible"), sim.get("conNavOpen", "Visible")
                self.assertNotEqual(shown, folded, width)
                self.assertEqual(folded, width < 720)
        self.assert_valid(self.init, welcome(), users(nav=nav))
        for broken in ([], [NAV_ITEMS[0]] * 2, [dict(NAV_ITEMS[0], title="")], [dict(NAV_ITEMS[0], key="Mis datos")]):
            with self.assertRaises(ValueError):
                base.navigation(broken)

    def test_identity_rows_stay_centered(self):
        """The user asked for it on the prototype: Studio stretched the texts and they sat above the avatar."""
        screen = welcome()
        for name in ("conIdText", "conIdFact1", "conIdFact2"):
            self.assertEqual(named(screen, name)["props"]["AlignInContainer"], "=AlignInContainer.Center", name)

    def test_users_leaves_the_app_apart_from_back(self):
        for kw, expected in (({}, "Navigate(scrWelcome)"), ({"exit": "Exit()"}, "Exit()")):
            screen = users(back="Navigate(scrHome)", **kw)
            self.assertEqual(named(screen, "btnBack")["props"]["OnSelect"], "=Navigate(scrHome)")
            self.assertTrue(named(screen, "btnExit")["props"]["OnSelect"].endswith("; " + expected))

    def test_writes_check_the_permission_and_the_guard(self):
        writes = [n for s in (users(access_matrix=True), users("cards")) for n in nodes(s)
                  if re.search(r"\b(Guardar|Cambiar)\w+\(", n["props"].get("OnSelect", ""))]
        self.assertGreaterEqual(len(writes), 8)
        for node in writes:
            action = node["props"]["OnSelect"]
            self.assertIn("isAdmin", action, node["name"])
            self.assertIn("Set(varSaving, true)", action, node["name"])
            self.assertIn("varErrorDatos", action, node["name"])       # the notice carries the error of the list

    def test_invalid_calls_raise(self):
        for call in (lambda: welcome("grid"), lambda: welcome(visual=None), lambda: welcome(start=""),
                     lambda: welcome(texts={"hello": "x"}), lambda: welcome(roles=ROLES[:1]),
                     lambda: users("grid"), lambda: users(roles=ROLES[:1]), lambda: users(extra_field=("Dos palabras", ["A"])),
                     lambda: users(extra_field=("Sede", [])), lambda: users(texts={"hello": "x"})):
            with self.assertRaises(ValueError):
                call()

    def test_the_welcome_names_what_is_missing(self):
        for key in ("svg", "fill"):
            with self.subTest(key), self.assertRaisesRegex(ValueError, f"visual.*{key}"):
                welcome(visual={k: v for k, v in VISUAL.items() if k != key})

    def test_the_release_notes_need_releases(self):
        with self.assertRaisesRegex(ValueError, "versions.*2"):
            welcome(versions=3)
        state(versions=())
        with self.assertRaisesRegex(ValueError, "versions.*0"):
            welcome(versions=1)
        welcome(versions=0)


class Texts(TemplateCase):
    SHOWN = ("Text", "Tooltip", "AccessibleLabel", "HintText", "OnSelect")

    def literals(self, screen):
        """Quoted words a person can read or hear."""
        found = set()
        for node in nodes(screen):
            for prop in self.SHOWN:
                value = node["props"].get(prop, "")
                if prop == "OnSelect":
                    value = " ".join(re.findall(r'MostrarAviso\("\w+", (.*?), (?:""|varErrorDatos)\)', value, re.S))
                found |= set(re.findall(r'"((?:[^"]|"")*)"', value))
        return {t for t in found if re.search(r"[^\W\d_]{2}", t)}

    def test_every_text_can_be_replaced(self):
        def english(texts):
            def mark(value):
                holes = "".join(re.findall(r"\{\w+\}", value))
                return f"§{holes}"
            return {k: tuple(map(mark, v)) if isinstance(v, tuple) else mark(v) for k, v in texts.items()}

        app = {"Prueba", "Todo en su lugar.", "Usuarios", "Personas y roles", "Sede", "Mapa", "Norte", "Sur"}
        app |= {word for role in ROLES for word in role}
        app |= {"Nuevo", "Corregido", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "error"}      # stored values and a lookup string
        for build, module in ((welcome, tpl_welcome), (users, tpl_users)):
            for layout in module.LAYOUTS:
                kw = {"access_matrix": True} if build is users else {}
                with self.subTest(layout):
                    screen = build(layout, texts=english(module.TEXTS), **kw)
                    self.assertEqual({t for t in self.literals(screen) - app if "§" not in t}, set())

    def test_quotes_in_texts_stay_valid(self):
        quote = {"request": 'Pedir "acceso"', "greeting": '"Hola" {name}'}
        self.assert_valid(self.init, welcome(texts=dict(quote, start='Abrir "todo"')),
                          users(texts={"new": 'Crear "usuario"', "edit_tip": 'Editar "{name}"'}))

    def test_an_english_app_is_valid(self):
        texts = {"back": "Back to start", "count": ("{count} person", "{count} people"), "new": "New person", "extra": "Site"}
        screen = users(texts=texts)
        self.assertIn('peopleCount & " person"', str(named(screen, "lblCount")["props"]).replace("rowCount", "peopleCount"))
        self.assertEqual(named(screen, "lblHeadExtra")["props"]["Text"], '="Site"')
        self.assert_valid(self.init, welcome(), screen)


class PublicModule(TemplateCase):
    def run_python(self, *args, **kw):
        return subprocess.run([sys.executable, "-B", *map(str, args)], capture_output=True, text=True, **kw)

    def test_the_index_has_one_line_per_ready_template(self):
        run = self.run_python(CORE / "library/templates/templates.py")
        self.assertEqual(run.returncode, 0, run.stderr)
        lines = {line.split()[0]: line for line in run.stdout.splitlines()}
        self.assertLessEqual({"welcome", "users"}, set(lines))
        self.assertIn("split, centered", lines["welcome"])
        self.assertIn("table, cards", lines["users"])

    def test_a_name_prints_signature_parameters_and_example(self):
        for name, words in (("welcome", ("welcome_screen(", "request_access", "Example")),
                            ("users", ("users_screen(", "access_matrix", "Example")), ("app_state", ("app_state(", "tester"))):
            run = self.run_python(CORE / "library/templates/templates.py", name)
            self.assertEqual(run.returncode, 0, run.stderr)
            for word in words:
                self.assertIn(word, run.stdout)
        run = self.run_python(CORE / "library/templates/templates.py", "nothing")
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("welcome", run.stderr)

    def test_the_examples_build_valid_screens(self):
        for module in (tpl_welcome, tpl_users, tpl_list):
            with self.subTest(module.__name__):
                names = ("welcome_screen", "users_screen", "list_screen", "entity", "field_def", "start_action")
                state()
                nav = base.navigation([NAV_ITEMS[0], dict(NAV_ITEMS[0], key="OrderList", title="Pedidos",
                                                          action="Navigate(scrOrderList)")])
                scope = {**{name: getattr(templates, name) for name in names},
                         "nav": nav[:1] if module is tpl_welcome else nav}
                example = eval(textwrap.dedent(module.ABOUT["example"]), scope)
                other = users() if module is tpl_welcome else welcome()
                pages = [example, other] if module is tpl_welcome else [other, example]
                orders = templates.entity(key="Order", collection="colPedidos", singular="pedido", plural="pedidos", gender="m",
                                          title="Codigo", fields=[templates.field_def("Codigo", "Código", "text", required=True),
                                                                  templates.field_def("Cliente", "Cliente", "text"),
                                                                  templates.field_def("Estado", "Estado", "text"),
                                                                  templates.field_def("Entrega", "Entrega", "date")])
                loads = [templates.seed_records(orders, [{"Codigo": "P-1"}])] if module is tpl_list else []
                if module is tpl_list:  # the screens of the other templates that the example opens
                    pages += [pb.screen(name, [kit.V("conRoot", [kit.T("lblTitle", "Destino", "Title")], x=0, y=0,
                                                     w="Parent.Width", h="Parent.Height", pad=(24, 24, 24, 24))],
                                        fill="=varTheme.Color.Background", subject=name[3:])
                              for name in ("scrOrderDetail", "scrOrderForm", "scrUsers")]
                self.assert_valid(state(extra_field=("Sede", ["Lima"]), loads=loads), *pages)

    def test_missing_templates_do_not_break_the_module(self):
        with self.assertRaises(AttributeError):
            templates.no_such_name
        ready = "import kit_paths, sys, templates; print(sorted(m for m in sys.modules if m.startswith('tpl_')))"
        run = self.run_python("-c", ready, cwd=CORE)
        self.assertEqual(run.stdout.strip(), "[]", run.stderr)

    def test_a_project_keeps_its_own_modules(self):
        """Apps already have users.py and welcome.py beside their build script."""
        folder = Path(self.folder())
        for name in ("users", "welcome"):
            (folder / f"{name}.py").write_text("OWNER = 'project'\n", encoding="utf-8")
        (folder / "build_app.py").write_text(
            f"import sys\nsys.path.insert(0, {str(CORE)!r})\nimport kit_paths, users, welcome\n"
            "from templates import users_screen, welcome_screen\n"
            "print(users.OWNER, welcome.OWNER, users_screen.__module__, welcome_screen.__module__)\n", encoding="utf-8")
        run = self.run_python(folder / "build_app.py")
        self.assertEqual(run.stdout.strip(), "project project tpl_users tpl_welcome", run.stderr)


if __name__ == "__main__":
    unittest.main()
