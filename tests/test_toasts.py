"""The toasts of an app (app_kit.toast, toast_layer), the table header and the validator rules that ask for them."""
import contextlib
import io
from pathlib import Path
import sys
import shutil
import tempfile
import unittest
import unittest.mock

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import app_kit as kit  # noqa: E402
import pa_build as pb  # noqa: E402
import tpl_base as base  # noqa: E402
import validate  # noqa: E402

NOTIFY = 'Notify("Guardado", NotificationType.Success)'
SAVED = kit.toast("success", '"Guardado"', '"Detalle"')


def state():
    """The startup of an app, which registers the theme the controls read."""
    return base.app_state(base.app_look({}, {}), people=[], extra_field=("Sede", ["Norte"]), tester={"Sede": "Norte", "Color": "#0F766E"})


def setUpModule():
    state()


def findings(action, extra=(), whole=True, extra_children=(), other=None):
    init = state()
    page = kit.V("conPage", [kit.child(kit.button("btnSave", "Guardar", action, "outline", 160, 40), 0, "Start"), *extra_children],
                 12, x=0, y=0, w="Parent.Width", h="Parent.Height", pad=(24, 24, 24, 24))
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "App.pa.yaml"
        with contextlib.redirect_stdout(io.StringIO()):
            screens = [pb.screen("scrHome", [page, *extra], fill="=varTheme.Color.Background", subject="Home")]
            if other is not None:
                title = kit.V("conPage", [kit.T("lblTitle", "Otra", "Title")], x=0, y=0, w="Parent.Width", h="Parent.Height", pad=(24, 24, 24, 24))
                screens.append(pb.screen("scrOther", [title, *other], fill="=varTheme.Color.Background", subject="Other"))
            pb.write_app(screens, path, init,
                         palette=kit.LIGHT_HEX)
        if not whole:
            (Path(folder) / "App.OnStart.txt").unlink()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            validate.main(["--strict", str(path)])
    return out.getvalue()


class Toast(unittest.TestCase):
    def test_the_action_returns_true_and_closes_itself(self):
        self.assertEqual(SAVED, 'MostrarAviso("success", "Guardado", "Detalle")')
        function = pb.LIBRARY_FUNCTIONS["MostrarAviso"][1]
        self.assertTrue(function.startswith("MostrarAviso(tipo: Text, titulo: Text, detalle: Text): Boolean") and function.endswith("; true }"))
        self.assertIn(f"DateAdd(Now(), {kit.TOAST_SECONDS}, TimeUnit.Seconds)", function)

    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises((ValueError, KeyError, AssertionError)):
            kit.toast("danger", '"x"')

    def test_an_error_waits_for_the_person(self):
        timer, gallery = kit.toast_layer()
        self.assertIn('"error"', str(timer["props"]))
        self.assertIn("LastN(colToasts, 3)", gallery["props"]["Items"])

    def test_the_card_is_not_a_banner(self):
        gallery = kit.toast_layer()[1]
        self.assertEqual(gallery["props"]["Width"], f"=Min({kit.TOAST_WIDTH + 16}, Parent.Width - 16)")
        self.assertNotIn("reads as a banner", findings(SAVED, extra=kit.toast_layer()))
        timer, wide = kit.toast_layer()
        wide["props"]["Width"] = "=Min(432, Parent.Width - 16)"
        self.assertIn("reads as a banner", findings(SAVED, extra=[timer, wide]))


class Hero(unittest.TestCase):
    def test_words_share_the_left_edge_and_fit_their_content(self):
        copy = kit.hero_copy("Pedidos", "Los pedidos del equipo.", ['"7 pedidos"', 'If(isAdmin, "2 por revisar", "")'], show_stats="hasAccess")
        row, words = copy["children"]
        self.assertEqual([n["name"] for n in words["children"]], ["lblHeroTitle", "lblHeroBody"])
        self.assertIn("lblHeroTitle.Height", copy["props"]["Height"])
        self.assertTrue(row["props"]["Visible"].endswith("&& hasAccess"))
        self.assertNotIn("PaddingLeft", row["props"])
        for pill in row["children"]:
            self.assertIn("Len(", pill["props"]["Width"])
            self.assertIn("> 0", pill["props"]["Visible"])

    def test_a_pill_wider_than_its_text(self):
        def pill(width):
            text = pb.label_mid("lblFigures", "7 pedidos", 0, 0, 100, 26, 12, "#FFFFFF", "Semibold", "Center")
            return kit.child(kit.H("conFigures", [kit.child(text, 1)], w=width, h=28, r=14, fill="#0F766E"), 0, "Start")
        self.assertIn("does not line up", findings("Set(varA, 1)", extra_children=[pill("Min(460, Parent.Width - 6)")]))
        self.assertNotIn("does not line up", findings("Set(varA, 1)", extra_children=[pill(100)]))


class Rules(unittest.TestCase):
    def test_notify_in_a_whole_app(self):
        self.assertIn("Notify shows the system bar", findings(NOTIFY))
        self.assertNotIn("Notify shows", findings(NOTIFY, whole=False))          # a piece of the library
        self.assertNotIn("Notify shows", findings('Set(varText, "Notify(1)")'))  # only a text

    def test_the_startup_and_the_guide_keep_notify(self):
        self.assertNotIn("Notify shows", findings(f'IfError(Copy("ClearCollect"), {NOTIFY})'))
        self.assertIn("Notify shows", findings(f"IfError(Copy(varText), {NOTIFY})"))

    def test_a_screen_writes_through_the_data_functions(self):
        write = 'Patch(colUsuarios, LookUp(colUsuarios, ID = 1), {Activo: false})'
        self.assertIn("call GuardarUsuario or CambiarAccesoUsuario", findings(write))
        self.assertNotIn("only a copy of the list", findings("CambiarAccesoUsuario(1, false)"))
        self.assertIn("gives 1 values to CambiarAccesoUsuario(), which takes 2", findings("CambiarAccesoUsuario(1)"))
        self.assertIn("App.Formulas has no such function", findings("GuardarFactura(1)"))

    def test_a_toast_needs_its_layer(self):
        self.assertIn("raises a toast but", findings(SAVED))
        out = findings(SAVED, kit.toast_layer())
        self.assertNotIn("raises a toast but", out)
        self.assertIn("0 error(s), 0 warning(s)", out)

    def test_a_header_is_laid_out_by_its_row(self):
        cells = [("lblName", "Nombre", "Parent.Width * 0.5"), ("lblRole", "Rol", None)]
        self.assertNotIn("X is a share", findings(SAVED, kit.toast_layer(), extra_children=[kit.header_row("conHead", cells)]))
        old = pb.manual("conOld", [kit.TX("lblRole", "Rol", "Caption", "Parent.Width * 0.82", 10, 60)], h=38)
        self.assertIn("'lblHomeRole': X is a share", findings(SAVED, kit.toast_layer(), extra_children=[kit.child(old, 0, "Stretch")]))

    def test_a_fixed_place_in_a_table_of_the_row(self):
        def out(formula):
            return findings(SAVED, kit.toast_layer(), extra_children=[kit.child(kit.T("lblPerson", formula, "Body"), 0, "Stretch")])
        bad = out("=Index(ThisItem.People, 2).Name")
        self.assertRegex(bad, r"'lblHomePerson'\.Text: .*use Last\(FirstN\(")
        self.assertEqual(bad.count("'lblHomePerson'.Text"), 1)      # told once, by the run or by the reading
        with unittest.mock.patch.object(validate.preview.shutil, "which", return_value=None):
            self.assertIn("'lblHomePerson'.Text: Index(ThisItem.People, 2) is an error", out("=Index(ThisItem.People, 2).Name"))
        for good in ("=Last(FirstN(ThisItem.People, 2)).Name", "=If(CountRows(ThisItem.People) >= 2, Index(ThisItem.People, 2).Name)"):
            self.assertNotIn("in a row with fewer records", out(good))

    def test_a_layer_without_its_timer_or_under_something(self):
        timer, gallery = kit.toast_layer()
        self.assertIn("nothing closes the toasts", findings(SAVED, [gallery]))
        over = pb.manual("conOver", [], x=0, y=0, w=40, h=40)
        self.assertIn("'conHomeOver' is drawn over the toasts", findings(SAVED, [timer, gallery, over]))
        self.assertNotIn("drawn over", findings(SAVED, [over, timer, gallery]))
        self.assertNotIn("drawn over", findings(SAVED, [gallery, timer]))      # a timer covers nothing

    def test_a_toast_raised_before_leaving(self):
        layer = kit.toast_layer()
        self.assertIn("leaves for scr2Other, which does not show it", findings(f"{SAVED}; Navigate(scrOther)", layer, other=[]))
        self.assertNotIn("leaves for", findings(f"{SAVED}; Navigate(scrOther)", layer, other=kit.toast_layer()))
        # The toast of one branch says nothing about the other one, which leaves without saving.
        self.assertNotIn("leaves for", findings(f"If(varLeave, Navigate(scrOther), {SAVED})", layer, other=[]))


class Library(unittest.TestCase):
    def test_a_copy_button_answers_with_a_toast(self):
        strip = kit.lib("RecordStrip", "conFacts")
        actions = [n["props"].get("OnSelect", "") for root in strip for n in kit._walk(root)]
        self.assertFalse([a for a in actions if "Notify(" in a])
        self.assertTrue(any(a.startswith('=Copy(ThisItem.Value); MostrarAviso("info", "Copiado"') for a in actions), actions)


class RunningApp(unittest.TestCase):
    """What only shows when the app is calculated, each one a defect that reached Studio or the user."""

    def out(self, *children):
        return findings(SAVED, kit.toast_layer(), extra_children=children)

    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_a_hidden_control_that_fails_in_a_short_row(self):
        text = "=Index(Filter([1, 2], Value > 1), 2).Value"
        label = kit.child(kit.T("lblTone", text, "Body"), 0, "Stretch")
        label["props"]["Visible"] = "=false"
        self.assertIn("'lblHomeTone'.Text: fails when the app runs: Index out of the table", self.out(label))

    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_a_gallery_wider_than_its_container(self):
        def rows(extra, visible=None):
            g = pb.gallery("galRows", "=[1, 2]", 40, None, None, None, 80, [kit.TX("lblRow", "=ThisItem.Value", "Body", 8, 8, 60)], label="Filas")
            kit.child(g, 0, "Start", w=f"Parent.Width - 48{extra}")
            if visible:
                g["props"]["Visible"] = visible
            box = kit.V("conBox", [g], 0, h=100, pad=(0, 24, 0, 24))
            return kit.child(box, 0, "Stretch")
        self.assertIn("'galHomeRows' passes the right edge of 'conHomeBox' by", self.out(rows(" + 60")))
        self.assertNotIn("passes the right edge", self.out(rows("")))
        self.assertNotIn("passes the right edge", self.out(rows(" + 60", "=App.Width > 2000")))      # never shown at that size

    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_a_control_lower_than_its_row(self):
        """Studio moves it while pasting, also when it is hidden at that width (a second line at Y 39 became 30)."""
        def rows(y):
            line = kit.TX("lblSecond", "=ThisItem.Value", "Caption", 8, y, 60)
            line["props"]["Visible"] = "=App.Width < 800"
            return kit.child(pb.gallery("galRows", "=[1, 2]", "48 + If(App.Width < 800, 20, 0)", None, None, None, 140, [line], label="Filas"), 0, "Stretch")
        self.assertIn("'lblHomeSecond' ends", self.out(rows(39)))
        self.assertNotIn("'lblHomeSecond' ends", self.out(rows("48 + If(App.Width < 800, 20, 0) - 29")))

    def test_a_stretched_gallery_with_a_width(self):
        """Studio read the 320 while pasting and moved what the row had inside to X 1."""
        def rows(width):
            g = kit.child(pb.gallery("galRows", "=[1, 2]", 40, None, None, None, 80, [kit.TX("lblRow", "=ThisItem.Value", "Body", 8, 8, 60)], label="Filas"), 0, "Stretch")
            if width:
                g["props"]["Width"] = width
            return g
        with unittest.mock.patch.object(pb, "_stretched", return_value=False):
            self.assertIn("'galHomeRows' is stretched and has a Width", self.out(rows("=320")))
        self.assertNotIn("is stretched and has a Width", self.out(rows("=320")))        # the builder leaves it out
        self.assertNotIn("is stretched and has a Width", self.out(rows(None)))

    def test_a_filter_with_a_fixed_condition(self):
        self.assertIn("Filter(..., false) does not look at the rows", self.out(
            kit.child(kit.T("lblNone", "=CountRows(Filter([1, 2], false))", "Body"), 0, "Stretch")))
        self.assertNotIn("does not look at the rows", self.out(
            kit.child(kit.T("lblNone", "=CountRows(Filter([1, 2], Value > 1)) & If(true, \"a, false)\", \"\")", "Body"), 0, "Stretch")))

    def test_each_text_says_where_it_goes(self):
        """The text of App.Formulas pasted in App.OnStart gave 348 errors, all of them names that do not exist."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "App.pa.yaml"
            with contextlib.redirect_stdout(io.StringIO()):
                pb.write_app([pb.screen("scrHome", kit.toast_layer(), fill="=varTheme.Color.Background", subject="Home")], path, state(), setup=False)
            for name in ("Formulas", "OnStart"):
                first = (Path(folder) / f"App.{name}.txt").read_text(encoding="utf-8").splitlines()[:2]
                self.assertTrue(any(f"Pega este texto en App.{name}" in line for line in first), first)

    def test_without_node_the_file_still_checks(self):
        with unittest.mock.patch.object(validate.preview.shutil, "which", return_value=None):
            out = findings(SAVED, kit.toast_layer())
        self.assertIn("the app was not run: install Node", out)
        self.assertIn("0 error(s), 0 warning(s)", out)

    def test_a_control_that_no_longer_exists(self):
        bad = kit.child(kit.T("lblSize", '="" & rctLine.Height', "Body"), 0, "Stretch")
        self.assertIn("'rctLine' is not a control", self.out(bad))
        good = kit.child(kit.T("lblSize", '="" & btnHomeSave.Height', "Body"), 0, "Stretch")
        self.assertNotIn("is not a control", self.out(good))

    def test_an_empty_text_compared_with_coalesce(self):
        def out(formula):
            return self.out(kit.child(kit.T("lblDirty", formula, "Body"), 0, "Stretch"))
        self.assertIn("two empty texts count as different", out('=If(Coalesce(varName, "") <> varOld, "a", "b")'))
        self.assertIn("two empty texts count as different", out('=If(varOld <> Coalesce(varName, ""), "a", "b")'))
        for good in ('=If(Coalesce(varName, "") <> Coalesce(varOld, ""), "a", "b")', '=If(varName & "" <> varOld & "", "a", "b")',
                     '=If(Coalesce(varName, "") <> "Admin", "a", "b")'):
            self.assertNotIn("count as different", out(good), good)


if __name__ == "__main__":
    unittest.main()
