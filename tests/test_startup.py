"""Regression tests for the generated setup, including both Studio locales."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import pa_build as pb
import icons

PALETTE = dict(Canvas="#FFFFFF", Surface="#EEEEEE", Ink="#111111", Accent="#008043")
ICON = icons.svg("dot")  # every icon comes from the Lucide library


class ScopeNames(unittest.TestCase):
    def test_every_name_takes_the_subject_once(self):
        """One pass over the text: a name inside another, in a text or already with the subject stays as it is."""
        text = """- lblTitle:
    Text: =lblTitle.Text & lblTitleNote.Text & "lblTitle" & varlblTitle & galOrdersRows.Selected.lblTitle
- lblTitleNote:
- galOrdersRows:
- conRow:
    Width: =conRow.Width + Parent.conRowWide"""
        self.assertEqual(pb.scope_names(text, "Orders"), """- lblOrdersTitle:
    Text: =lblOrdersTitle.Text & lblOrdersTitleNote.Text & "lblOrdersTitle" & varlblTitle & galOrdersRows.Selected.lblOrdersTitle
- lblOrdersTitleNote:
- galOrdersRows:
- conOrdersRow:
    Width: =conOrdersRow.Width + Parent.conRowWide""")


class StartupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "Demo.pa.yaml"
        self.definitions = self.path.with_name("Demo.Formulas.txt")
        self.init = self.path.with_name("Demo.OnStart.txt")

    def startup(self):
        return pb.app_startup({"Size": 12.5}, {"Size": 14}, {"Dot": (ICON, "Accent")},
                              PALETTE, PALETTE, formulas={"captionText": '"A, B; ""ok"" 1.2"'})

    def build(self, localized=True, setup=True):
        startup = self.startup()
        page = pb.screen("scrHome", [pb.image("imgHome", pb.icon("Dot"), 0, 0, 32, 32, "Dot")])
        pb.write_app([page], self.path, startup, setup=setup, decimal_comma=localized, palette=PALETTE)

    def check(self, error=None):
        result = subprocess.run([sys.executable, str(CORE / "validate/validate.py"), "--strict", str(self.path)],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1 if error else 0, result.stdout + result.stderr)
        if error:
            self.assertIn(error, result.stdout)

    def check_loads(self, *collections):
        """Nothing is reported except that these collections are loaded without data functions (check_data_pattern)."""
        result = subprocess.run([sys.executable, str(CORE / "validate/validate.py"), "--strict", str(self.path)],
                                text=True, capture_output=True)
        self.assertIn(f"0 error(s), {len(collections)} warning(s)", result.stdout)
        for collection in collections:
            self.assertIn(f"App.OnStart fills {collection}", result.stdout)

    def test_locales_and_copy(self):
        for localized in (True, False):
            self.build(localized)
            self.check()
            definitions = self.definitions.read_text()
            self.assertIn("Size: 12,5" if localized else "Size: 12.5", definitions)
            self.assertIn('"A, B; ""ok"" 1.2"' + (";;" if localized else ";") + "\n", definitions)
            self.assertIn("varAppBuild", self.init.read_text())
            self.assertNotIn("varThemes", self.init.read_text())
            self.assertEqual(pb.apply_mode("true"), "Set(varDarkMode, true)")
            screens = yaml.safe_load(self.path.read_text())["Screens"]
            self.assertEqual(list(screens), ["scr0HomeSetup", "scr1Home"])
            self.assertNotIn("OnVisible", screens["scr0HomeSetup"]["Properties"])
            self.assertIn("Navigate(scr1Home,", self.path.read_text())

    def test_a_color_outside_quotes_is_an_error(self):
        self.build(False, setup=False)
        raw = self.definitions.read_text()
        self.definitions.write_text(raw + '\nloudColor = #F76B15;')
        self.check("#F76B15 is outside quotes")
        self.definitions.write_text(raw + '\nloudColor = "#F76B15";')
        self.check()

    def test_a_classic_switch_is_read_by_value(self):
        for read, error in (("Checked", "is a classic control and has no Checked"), ("Value", None)):
            switch = pb.node("tglPaid", "Classic/Toggle@2.1.0", {
                "X": "=0", "Y": "=40", "Width": "=104", "Height": "=32", "Size": "=11", "AccessibleLabel": '="Paid"', "Default": "=false"})
            shown = pb.line("lblHome", "Paid", 14)
            shown["props"]["Visible"] = f"=tglPaid.{read}"
            pb.write_app([pb.screen("scrHome", [switch, shown])], self.path, self.startup(), decimal_comma=False, palette=PALETTE)
            result = subprocess.run([sys.executable, str(CORE / "validate/validate.py"), "--strict", str(self.path)], text=True, capture_output=True)
            self.assertEqual("has no Checked" in result.stdout, bool(error), result.stdout)

    def test_shared_loads_run_only_in_onstart(self):
        for localized in (False, True):
            startup = pb.app_startup({}, {}, {}, {}, {}, loads=[
                'ClearCollect(colItems, Table({ID: 1, Name: "A; B, C"}))',
                'ClearCollect(colRoles, Table({ID: 1}))'])
            page = pb.screen("scrHome", [pb.line("lblHome", "Ready", 14)], on_visible="Set(varLocal, false)")
            pb.write_app([page], self.path, startup, decimal_comma=localized, palette=PALETTE)
            self.check_loads("colItems", "colRoles")
            init = self.init.read_text()
            self.assertNotIn("varAppBuild", init)
            self.assertEqual(init.count("ClearCollect("), 2)
            self.assertIn('"A; B, C"', init)
            self.assertIn("!Coalesce(varLoaded", init)
            self.assertIn("!Coalesce(varLoading", init)
            self.assertIn("Set(varLoadFailed", init)
            self.assertIn("IfError(", init)
            self.assertIn("false;true))" if localized else "false,true))", re.sub(r"\s", "", init))
            screens = yaml.safe_load(self.path.read_text())["Screens"]
            self.assertEqual(screens["scr1Home"]["Properties"]["OnVisible"], "=Set(varLocal, false)")

    def test_duplicate_seeds_and_unguarded_reentry(self):
        seed = 'ClearCollect(colItems, Table({ID: 1}))'
        def build(action, second=None, loads=()):
            pages = [pb.screen("scrHome", [pb.line("lblHome", "Home", 14)], on_visible=action)]
            if second:
                pages.append(pb.screen("scrNext", [pb.line("lblNext", "Next", 14)], on_visible=second))
            pb.write_app(pages, self.path, pb.app_startup({}, {}, {}, {}, {}, loads=loads),
                         setup=False, palette=PALETTE)
        guarded = f"If(!varDone, {seed})"
        build(guarded, guarded)
        self.check("already initialized by scr1Home")
        build(guarded, loads=[seed])
        self.check("already initialized by App.OnStart")
        build("Set(varSelected, First(colItems))", loads=[seed])
        self.check("reads colItems from OnStart")
        build("If(varLoaded, Set(varSelected, First(colItems)))", loads=[seed])
        self.check_loads("colItems")
        build('Set(varText, "ClearCollect(colItems, Table())") /* ClearCollect(colItems, Table()) */', loads=[seed])
        self.check_loads("colItems")
        build('If(varLoaded, Set(varX, true)); Set(varY, First(SortByColumns(colItems, "ID")))', loads=[seed])
        self.check("reads colItems from OnStart")
        build('If(varOpen, Set(varOpen, false)); ' + seed)
        self.check("reseeds colItems")
        build('Set(varLocal, true)', seed)
        self.check("reseeds colItems")

    def test_invalid_loads(self):
        for loads in ("ClearCollect(colItems, Table())", [" "]):
            with self.assertRaises(ValueError):
                pb.app_startup({}, {}, {}, {}, {}, loads=loads)
        with self.assertRaises(ValueError):
            pb.app_startup({}, {}, {}, {}, {}, loads=["Set(varX, true)"], formulas={"varLoaded": "false"})

    def test_standalone_guide(self):
        pb.write_guide(self.startup(), self.path, palette=PALETTE)
        self.check()
        self.assertNotIn("Navigate(", self.path.read_text())
        self.assertIn("Copiar Formulas", self.path.read_text())
        self.assertIn("Copiar OnStart", self.path.read_text())

    def test_the_setup_screen_follows_the_language_of_the_app(self):
        page = pb.screen("scrHome", [pb.image("imgHome", pb.icon("Dot"), 0, 0, 32, 32, "Dot")])
        startup = self.startup()
        pb.write_app([page], self.path, startup, palette=PALETTE, lang="en")
        self.check()
        text = self.path.read_text()
        for words in ("Set up your app", "Copy Formulas", "Copy OnStart", "Open the app"):
            self.assertIn(words, text)
        for words in ("Copiar", "Configura", "Pega ", "Abrir la app", "No se pudo"):
            self.assertNotIn(words, text)
        # A Studio in English separates with commas and one semicolon.
        self.assertNotIn(";;", self.definitions.read_text() + self.init.read_text())
        self.init.write_text("Set(varOther, true)")
        self.check("does not match .OnStart.txt")

    def test_the_language_only_proposes_the_separators(self):
        page = pb.screen("scrHome", [pb.image("imgHome", pb.icon("Dot"), 0, 0, 32, 32, "Dot")])
        pb.write_app([page], self.path, self.startup(), palette=PALETTE, lang="en", decimal_comma=True)
        self.check()
        self.assertIn(";;", self.definitions.read_text())
        with self.assertRaises(ValueError):
            pb.write_app([page], self.path, self.startup(), palette=PALETTE, lang="fr")

    def test_standalone_guide_in_english(self):
        pb.write_guide(self.startup(), self.path, palette=PALETTE, lang="en")
        self.check()
        self.assertIn("Copy Formulas", self.path.read_text())
        self.assertNotIn("Copiar", self.path.read_text())

    def test_missing_and_stale_files(self):
        self.build()
        self.init.write_text("Set(varOther; true)")
        self.check("does not match .OnStart.txt")
        self.definitions.unlink()
        self.check("missing Demo.Formulas.txt")

    def test_missing_sidecars_are_rejected_without_setup_guide(self):
        self.build(setup=False)
        self.definitions.unlink()
        self.init.unlink()
        self.check("missing Demo.Formulas.txt")

    def test_legacy_app_overwrite_ignores_stale_formulas_sidecar(self):
        self.build()
        legacy = pb.app_onstart({"Font": "Font.Lato"}, {"Font": "Font.Lato"}, {}, PALETTE, PALETTE)
        pb.write_app([pb.screen("scrHome", [pb.line("lblHome", '"Home"', 14)])],
                     self.path, legacy, palette=PALETTE)
        self.check()

    def test_orphan_sidecar_does_not_change_token_diagnostic(self):
        self.build()
        legacy = pb.app_onstart({"Font": "Font.Lato"}, {"Font": "Font.Lato"}, {}, PALETTE, PALETTE)
        page = pb.screen("scrHome", [pb.line("lblHome", "=varTheme.Missing", 14)])
        pb.write_app([page], self.path, legacy, palette=PALETTE)
        result = subprocess.run([sys.executable, str(CORE / "validate/validate.py"), "--strict", str(self.path)],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("not defined in the varTheme record set in OnVisible", result.stdout)
        self.assertNotIn("not defined in the varTheme record set in App.Formulas", result.stdout)

    def test_invalid_definitions_without_setup(self):
        self.build(setup=False)
        self.check()
        good = self.definitions.read_text()
        for extra, error in [('varTheme = 1;;', 'duplicate named formula'),
                             ('bad = Set(varX; 1);;', 'behavior action'),
                             ('bad = 1', 'expected terminated')]:
            self.definitions.write_text(good + "\n" + extra)
            self.check(error)
        self.definitions.write_text(good)
        self.init.write_text('Set(varTheme; 2)')
        self.check('cannot overwrite')

    def test_reserved_and_legacy(self):
        with self.assertRaises(ValueError):
            pb.app_startup({}, {}, {}, {}, {}, formulas={"varDarkMode": "true"})
        pb.app_onstart({}, {}, {}, {}, {})
        self.assertIn("Set(varTheme,", pb.apply_mode())

    def test_gallery_keeps_source_mode_and_checks_named_predicates(self):
        startup = pb.app_startup({"Size": 12}, {"Size": 14}, {}, PALETTE, PALETTE,
                                 formulas={"varRows": "Filter(colOrders, ID > 5)"})
        label = pb.line("lblStatus", '=LookUp(colStatus, ID = ThisItem.ID).Title', 14)
        gallery = pb.gallery("galOrders", "=varRows", 56, 0, 0, 320, 400, [label])
        pb.write_app([pb.screen("scrHome", [gallery])], self.path, startup, setup=False)
        result = subprocess.run([sys.executable, str(CORE / "validate/validate.py"), "--source", "sharepoint",
                                 str(self.path)], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("App.Formulas", result.stdout)
        self.assertIn("does not delegate to SharePoint", result.stdout)

    def test_theme_does_not_inherit_previous_apps_font(self):
        themed = {"Font": "Font.Arial"}
        pb.app_startup(themed, themed, {}, PALETTE, PALETTE)
        self.build()
        self.assertEqual(pb.FONT, "=Font.Lato")
