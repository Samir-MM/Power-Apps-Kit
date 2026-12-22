"""Panel components (shadcn_panels.py): joined split button, date filter, record stepper, record preview and compact table.

tests/test_boards.py already covers what every component with data shares (data swaps, strict validation in light and dark,
theme, reference and guides), because these are registered in the same table of samples."""
import unittest

import test_boards as shared
from test_boards import NODE, nodes, ui

NAMES = ["SplitButtonJoined", "DateFilter", "RecordStepper", "RecordPreview", "TableCompact"]


def named(name, control):
    return next(n for n in nodes(name) if n["name"] == control)


class Registered(unittest.TestCase):
    def test_they_take_data_and_have_a_test_screen(self):
        shown = {n for group in ui.boards.groups for column in group for n in column.split()}
        for name in NAMES:
            self.assertIn(name, ui.library)
            self.assertIn(name, ui.boards.samples)
            self.assertIn(name, shown)

    def test_variants_and_the_defaults_stay(self):
        self.assertEqual(ui.resolve_variant("SplitButton", "joined"), "SplitButtonJoined")
        self.assertEqual(ui.resolve_variant("SplitButton", None), "SplitButton")
        self.assertEqual(ui.resolve_variant("Table", "compact"), "TableCompact")
        self.assertEqual(ui.resolve_variant("Table", None), "Table")

    def test_a_nested_trigger_needs_the_path_of_its_popover(self):
        # The panel of UserMenu stays in the corner of the screen.
        for name in sorted(ui.anchored_names - {"UserMenu"}):
            with self.subTest(name), self.assertRaises(ValueError):
                ui.component(name, "Own", layout=True)
            root, *layers = ui.component(name, "Own", layout=True, path=["conMain", "conTop"])
            code = ui.emit(layers)
            self.assertNotIn("X", root["props"])
            for axis in "XY":
                self.assertIn(f"(conMain.{axis} + conTop.{axis} + {root['name']}.{axis})", code)
                self.assertNotRegex(code.replace(f"conTop.{axis} + {root['name']}.{axis}", ""), rf"\b{root['name']}\.{axis}\b")

    def test_path_is_only_for_anchored_components(self):
        with self.assertRaises(ValueError):
            ui.component("Button", "Own", layout=True, path=["conMain"])

    def test_tables_that_contain_another_are_replaced_too(self):
        own = {key: f"colOwn{key.title()}" for key in ("records", "facts", "kpis", "related", "activity")}
        for data in (own, dict(reversed(own.items()))):
            code = ui.emit(ui.component("RecordPreview", "Own", data=data))
            for table in own.values():
                self.assertIn(table, code)
            self.assertNotIn("Elena Ruiz", code)


class Look(unittest.TestCase):
    def test_only_the_outer_corners_of_the_joined_button_are_round(self):
        main, more = named("SplitButtonJoined", "btnTMain")["props"], named("SplitButtonJoined", "btnTMore")["props"]
        self.assertEqual([main["Radius" + c] for c in ("TopLeft", "BottomLeft", "TopRight", "BottomRight")], ["=7", "=7", "=0", "=0"])
        self.assertEqual([more["Radius" + c] for c in ("TopLeft", "BottomLeft", "TopRight", "BottomRight")], ["=0", "=0", "=7", "=7"])

    def test_studio_has_no_reason_to_move_a_row_while_it_pastes(self):
        # Studio replaces the X or Y of a control that falls outside its parent with a fixed number (2026-12-22).
        for name in NAMES:
            for node in nodes(name):
                if node["control"].startswith("Gallery"):
                    self.assertNotRegex(node["props"].get("Width", ""), r"^=\d+$", f"{name}: {node['name']}")
        for key in ("Title", "Contact", "Owner", "Stage", "Day"):
            self.assertTrue(named("TableCompact", f"btnTSort{key}")["props"]["X"].startswith("=Max(0, "), key)
        for key in ("Stage", "Under", "Title", "Amount"):
            self.assertTrue(named("TableCompact", f"lblT{key}")["props"]["Y"].startswith("=If(recTRowSize.Width > 42, "), key)

    def test_the_days_count_their_records_once(self):
        for node in nodes("DateFilter"):
            if node["name"] in ("btnTDay", "conTDayDot", "galTDays"):
                self.assertFalse(any("CountIf" in v for v in node["props"].values()), node["name"])
        self.assertNotIn("WrapCount", ui.emit(ui.component("DateFilter", "T")))

    def test_one_bold_column_and_rows_of_42(self):
        row = named("TableCompact", "galTRows")
        self.assertEqual(row["props"]["TemplateSize"], "=recTRowSize.Width")
        self.assertRegex(named("TableCompact", "recTRowSize")["props"]["Width"], r"64, 42\)$")
        bold = [n["name"] for n in row["children"] if n["control"].startswith("ModernText") and n["name"] != "lblTStage"
                and "Semibold" in n["props"]["FontWeight"]]
        self.assertEqual(bold, ["lblTTitle"])


@unittest.skipUnless(NODE, "needs Node")
class Behavior(unittest.TestCase):
    run_app = shared.Behavior.run_app
    TABLE = """const names = () => get('galTRows', 'Items').map(r => r.Id), off = n => String(get(n, 'DisplayMode')).split('.').pop();"""

    def test_the_menu_opens_chooses_and_closes(self):
        self.assertEqual(self.run_app("SplitButtonJoined", """
            const open = () => !!get('conTOverlay', 'Visible'), a = open(); press('btnTMore'); const b = open();
            press('btnTOption', row('galTOptions', 1)); return [a, b, open(), app.vars.varTChoice];"""),
                         [False, True, False, "Duplicar el último"])

    def test_a_day_is_chosen_and_cleared(self):
        self.assertEqual(self.run_app("DateFilter", """
            press('btnTDate'); const days = app.vars.colTDays, at = days.findIndex(d => d.Total === 2);
            const cell = () => row('galTDays', at % 7, row('galTWeeks', Math.floor(at / 7)));
            const a = [days.length, get('conTOverlay', 'Visible'), get('conTDayDot', 'Visible', cell()), get('btnTDay', 'BorderThickness', cell())];
            press('btnTDay', cell()); const b = [get('conTOverlay', 'Visible'), get('btnTDate', 'Text') !== 'Fecha'];
            press('btnTDate'); press('btnTClear'); return [...a, ...b, get('btnTDate', 'Text')];"""),
                         [42, True, True, 1, False, True, "Fecha"])

    def test_the_months_reach_the_last_record(self):
        self.assertEqual(self.run_app("DateFilter", """
            press('btnTDate'); const off = n => String(get(n, 'DisplayMode')).split('.').pop(); let next = 0, back = 0;
            while (off('btnTForth') === 'Edit' && next < 20) { press('btnTForth'); next++; }
            while (off('btnTBack') === 'Edit' && back < 20) { press('btnTBack'); back++; }
            return [next, back];"""), [1, 3])

    def test_the_stepper_stops_at_both_ends(self):
        self.assertEqual(self.run_app("RecordStepper", """
            const off = n => String(get(n, 'DisplayMode')).split('.').pop(), now = () => [off('btnTPrev'), off('btnTNext'), get('lblTWhere', 'Text')];
            const a = now(); for (let i = 0; i < 3; i++) press('btnTNext'); const b = now(); press('btnTPrev'); return [a, b, now()];"""),
                         [["Disabled", "Edit", "1 de 4"], ["Edit", "Disabled", "4 de 4"], ["Edit", "Edit", "3 de 4"]])

    def test_a_row_opens_the_preview_and_the_arrows_change_it(self):
        self.assertEqual(self.run_app("RecordPreview", """
            const open = () => !!get('conTOverlay', 'Visible'), a = open(); press('btnTPerson', row('galTPeople', 1));
            const seen = () => [get('lblTName', 'Text'), get('lblTWhere', 'Text'), get('galTFacts', 'Items')[0].Value], b = [open(), ...seen()];
            press('btnTNext'); const c = seen(); press('btnTClose'); return [a, b, c, open()];"""),
                         [False, [True, "Diego Paz", "2 de 4", "diego@example.com"], ["Ana Flores", "3 de 4", "ana@example.com"], False])

    def test_headers_sort_numbers_as_numbers(self):
        up, down, name, start = self.run_app("TableCompact", self.TABLE + """
            const amounts = () => get('galTRows', 'Items').map(r => r.Amount), start = names();
            press('btnTSortAmount'); const a = amounts(); press('btnTSortAmount'); const b = amounts();
            press('btnTSortTitle'); return [a, b, get('galTRows', 'Items').map(r => r.Title), start];""")
        self.assertEqual((up, down), (sorted(up), sorted(up, reverse=True)))
        self.assertEqual(name, sorted(name))
        self.assertEqual(start, sorted(start))

    def test_rows_are_selected_one_by_one_all_and_none(self):
        self.assertEqual(self.run_app("TableCompact", self.TABLE + """
            const said = () => [!!get('conTPicked', 'Visible'), get('lblTPicked', 'Text')], a = said()[0];
            press('btnTPick', row('galTRows', 0)); const b = said(); press('btnTPick', row('galTRows', 2)); const c = said();
            press('btnTPick', row('galTRows', 0)); const d = said(); press('btnTAll'); const e = said(); press('btnTAll');
            return [a, b, c, d, e, said()[0]];"""),
                         [False, [True, "1 seleccionado"], [True, "2 seleccionados"], [True, "1 seleccionado"], [True, "8 seleccionados"], False])


if __name__ == "__main__":
    unittest.main()
