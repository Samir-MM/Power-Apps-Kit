"""Exercise actual kit output with the same regressions seen after pasting in Studio."""
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/powerapps-builder/core/powerapps-yaml"))
import kit_paths  # noqa: E402,F401
import app_kit as kit
import shadcn
import validate


class YAMLIterationTests(unittest.TestCase):
    def setUp(self):
        self.workspace = tempfile.TemporaryDirectory()
        self.addCleanup(self.workspace.cleanup)
        self.path = Path(self.workspace.name) / "output" / "App.pa.yaml"
        theme = patch.object(kit.pb, "THEME", kit.theme_mode(kit.LIGHT_PALETTE))
        theme.start()
        self.addCleanup(theme.stop)

    def check(self, text):
        root = yaml.compose(text)
        report = Mock(path=self.path)
        types = validate.control_types(root)
        validate.check_screen_contract(root, types, report)
        validate.check_modal_layers(root, types, report)
        return [c.args[1] for c in report.warn.call_args_list]

    def panels(self):
        nodes = []
        for key in ("Period", "Filters"):
            visible, close = kit.modal_mode("varMode", key)
            trigger = kit.icon_button(key, "Search", key, f'Set(varMode,"{key}")', "outline")
            if key == "Period":
                options = '["Todos",' + ",".join(f'"{m}"' for m in kit.MONTHS) + ']'
                select = kit.dropdown("drpMes", options, kit.month_name("varFilter.Mes"), "Mes")
                applied = "Mes: " + kit.month_code("drpMes.Selected.Value") + ", Prioridad: varFilter.Prioridad"
                cleared = 'Mes: "", Prioridad: varFilter.Prioridad'
            else:
                select = kit.dropdown("drpPrioridad", '["Todos","P1"]', '"Todos"', "Prioridad")
                applied = "Mes: varFilter.Mes, Prioridad: drpPrioridad.Selected.Value"
                cleared = 'Mes: varFilter.Mes, Prioridad: ""'
            def commit(record):
                return "Set(varFilter,{" + record + "}); " + close
            panel = kit.filter_popover(key, key, [select], commit(applied), commit(cleared),
                                       visible, close, ancestors=())
            panel["props"]["Visible"] = "=hasAccess && (" + visible + ")"
            nodes.extend([trigger, panel])
        nodes.append(kit.T("lblFilterSummary", "=" + kit.month_name("varFilter.Mes")))
        return shadcn.emit(nodes)

    def test_filter_panels(self):
        text = self.panels()
        self.assertEqual(self.check(text), [])
        for old, new, reason in (
            ("conPeriod.X", "16", "anchor"),
            ("conFilters.Y", "Parent.Height / 2", "anchor"),
            ("=varTheme.Color.Transparent", "=varTheme.Color.Scrim", "transparent"),
            ('"Todos", "Enero"', '"Todos", "1"', "Spanish month"),
            ('"Febrero", "2"', '"Febrero", "3"', "round-trip"),
            ('Mes: "", Prioridad: varFilter.Prioridad', 'Mes: "", Prioridad: ""', "preserve"),
            ('Set(varMode, "")', 'Set(varMode, "Period")', "dismiss"),
        ):
            with self.subTest(reason=reason, old=old):
                self.assertIn(old, text)
                self.assertIn(reason, str(self.check(text.replace(old, new))))

    def test_a_dropdown_that_starts_empty_keeps_the_type_of_its_items(self):
        """Seen in Studio 2026-12-28: {Value: Blank()} does not match Items with texts."""
        text = shadcn.emit([kit.dropdown("drpPerson", "activePeople", "Blank()", "Person")])
        self.assertIn('{Value: ""}', text)
        controls, context = validate.load_catalog()
        for value, wrong in (('""', False), ("Blank()", True), ("If(varNew, Blank(), varName)", False)):
            report = validate.Report("App.pa.yaml")
            report.found = []
            validate.walk_list(yaml.compose(text.replace('{Value: ""}', "{Value: " + value + "}")), None, None, controls, context, report, {})
            self.assertEqual("Studio rejects {Value: Blank()}" in str(report.found), wrong, value)

    def menu(self, count, style="modal", key="Filters", hidden=False):
        visible, close = kit.modal_mode("varMode", key)
        trigger = kit.icon_button(key, "Search", key, f'Set(varMode,"{key}")', "outline")
        fields = [kit.dropdown(f"drp{key}Field{i}", '["1","2","3","4","5","6"]', '"1"', "Choice")
                  for i in range(count)]
        if hidden:
            fields[-1]["props"]["Visible"] = "=false"
        fields[:2] = [kit.child(kit.H("con" + key + "Pair", fields[:2], h=44))]
        panel = kit.filter_panel(key, key, fields, close, close, visible, close,
                                 ancestors=(), large_panel=style)
        return shadcn.emit([trigger, panel])

    def test_threshold_counts_fields_per_menu(self):
        for count, style, expected in ((1, "drawer", "Popup"), (5, "modal", "Popup"),
                                       (5, "drawer", "Popup"), (6, "drawer", "Drawer"),
                                       (6, "modal", "Modal"), (9, "drawer", "Drawer")):
            with self.subTest(count=count, style=style):
                text = self.menu(count, style)
                self.assertIn("conFilters" + expected + ":", text)
                self.assertEqual(self.check(text), [])
        text = self.menu(6, hidden=True) + self.menu(4, key="Period")
        self.assertIn("conFiltersPopup:", text)
        self.assertIn("conPeriodPopup:", text)
        self.assertEqual(self.check(text), [])

    def test_strict_generated_filter_screens(self):
        self.path.parent.mkdir()
        for count, style in ((5, "drawer"), (6, "modal"), (6, "drawer")):
            with self.subTest(count=count, style=style):
                visible, close = kit.modal_mode("varMenu", "Filters")
                trigger = kit.icon_button("Filters", "Search", "Filtros", 'Set(varMenu,"Filters")', "outline")
                trigger["props"].update(X="=12", Y="=12")
                fields = [kit.field(f"Field{i}", f"Field {i}", kit.dropdown(
                    f"drpField{i}", '["Todos","Otro"]', '"Todos"', f"Field {i}"), flex=0)
                    for i in range(count)]
                panel = kit.filter_popover("Filters", "Filtros", fields, close, close, visible, close,
                                           ancestors=(), large_panel=style)
                kit.pb.write_screen("scrProof", [trigger, panel], self.path)
                result = subprocess.run([sys.executable, validate.__file__, "--strict", self.path],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_validator_rejects_both_wrong_thresholds(self):
        for style in ("modal", "drawer"):
            large = self.menu(6, style).replace("Control: ModernDropdown@", "Control: ModernText@", 1)
            self.assertIn("5 filter fields", str(self.check(large)))
        small = self.menu(6, hidden=True).replace("Visible: =false", "Visible: =true")
        self.assertIn("6 filter fields", str(self.check(small)))

    def test_form_convention_ignores_navigation(self):
        for established, wrong in (("Drawer", "modal"), ("Modal", "drawer")):
            edit = kit.layer("Edit" + established, "varEdit", [
                kit.dropdown("drpEdit", '["A"]', '"A"', "Edit")], True, "Set(varEdit,false)")
            precedent = shadcn.emit([edit])
            precursor = precedent + self.menu(6, wrong)
            self.assertIn("6 filter fields", str(self.check(precursor)))
            self.assertEqual(self.check(precursor.replace("Edit" + established, "NavDrawer")), [])
            self.assertEqual(self.check(precedent + self.menu(6, established.lower())), [])

    def test_profile_and_history(self):
        text = shadcn.emit([kit.profile_trigger(), kit.profile_menu()])
        self.assertEqual(self.check(text), [])
        self.assertIn("double chevron", str(self.check(text.replace("varIcons.UpDown", "varIcons.Chevron"))))
        self.assertIn("both themes", str(self.check(text.replace("btnUmDark", "btnMissing"))))
        text = shadcn.emit(kit.release_history(2))
        self.assertEqual(self.check(text), [])
        self.assertIn("release body", str(self.check(text.replace("lblReleaseBody2.Height", "180"))))

    def test_direct_local_fixture(self):
        sample = 'ClearCollect(colUsuarios, {Correo: "demo@example.com", Rol: "Admin", Activo: true})'
        report = Mock()
        validate.check_demo_admin(sample, report)
        report.warn.assert_called_once()
        for source in (kit.local_demo_users([]), "ClearCollect(colUsuarios, UsuariosSharePoint)"):
            report = Mock()
            validate.check_demo_admin(source, report)
            report.warn.assert_not_called()

    def test_yaml_checks_do_not_create_or_rewrite_prototype(self):
        text = """Screens:
  scrWelcome:
    Children:
      - drpUser:
          Control: ModernDropdown
          Properties:
            AccessibleLabel: '="Cuenta de ejemplo"'
"""
        design = self.path.parent.parent / "design"
        self.check(text)
        self.assertFalse(design.exists())
        design.mkdir()
        reference = design / "variations.html"
        reference.write_text("Approved mock")
        before = reference.stat().st_mtime_ns
        self.assertIn("demo selector", str(self.check(text)))
        decisions = self.path.parent.parent / "docs/decisions.md"
        decisions.parent.mkdir()
        decisions.write_text("The user approved the selector: Cuenta de ejemplo", encoding="utf-8")
        self.assertNotIn("demo selector", str(self.check(text)))
        self.assertEqual(reference.read_text(), "Approved mock")
        self.assertEqual(reference.stat().st_mtime_ns, before)
