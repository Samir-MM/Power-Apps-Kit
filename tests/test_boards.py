"""Boards, planning views and record summaries (shadcn_boards.py): data swaps, theme and behavior in the preview engine."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import app_kit  # noqa: E402
import preview  # noqa: E402
import shadcn as ui  # noqa: E402

NAMES = list(ui.boards.samples)
NODE = shutil.which("node")
FULL = ["Centro", "Grupo Lima", "Nexo", "Norte", "Andina S.A.", "Costa Verde", "Sur", "Sierra Sur"]
DARK = dict(ink="#FAFAFA", surface="#171717", soft="#262626", edge="#404040", muted="#A3A3A3", primary="#2563EB",
            hover="#1D4ED8")


def strict(folder, page, **options):
    """validate.py --strict over the fourteen components, each on its own screen with the page color."""
    paths = []
    for name in NAMES:
        path = Path(folder) / f"{name}.pa.yaml"
        ui.p.write_screens([ui.p.screen("scr" + name, ui.component(name, "T" + name, **options), page)], path)
        paths.append(str(path))
    return subprocess.run([sys.executable, "-B", str(CORE / "validate/validate.py"), "--strict", *paths],
                          capture_output=True, text=True).stdout


class Templates(unittest.TestCase):
    def test_every_sample_table_is_replaced_everywhere(self):
        for name, tables in ui.boards.samples.items():
            self.assertTrue(tables, name)
            data = {key: f"colOwn{key.title()}" for key in tables}
            code = "\n".join(v for n in ui.component(name, "Own", data=data) for v in values(n))
            for key, sample in tables.items():
                self.assertNotIn(sample, code, f"{name}.{key}")
                self.assertIn(data[key], code, f"{name}.{key}")

    def test_unknown_table_names_the_options(self):
        with self.assertRaisesRegex(KeyError, "stages.*tasks"):
            ui.component("KanbanBoard", "Own", data={"cards": "colTasks"})
        with self.assertRaises(KeyError):
            ui.component("Button", "Own", data={"rows": "colTasks"})

    def test_strict_in_light_and_dark(self):
        for page, options in (("#FAFAFA", {}), ("#0A0A0A", {"theme": DARK})):
            with self.subTest(page=page), tempfile.TemporaryDirectory() as folder:
                self.assertIn("0 error(s), 0 warning(s)", strict(folder, page, **options))

    def test_secondary_text_follows_the_theme(self):
        for name in NAMES:
            code = ui.emit(ui.component(name, "Own", theme=DARK))
            self.assertNotIn(ui.SUBTLE[1:], code, name)

    def test_calendars_do_not_wrap_seven_tiles(self):
        # Studio keeps wrapped tiles at about 50 px or more: a phone would lose a day of the week.
        for name in ("EventCalendar", "SlotPicker"):
            code = ui.emit(ui.component(name, "Own"))
            self.assertNotIn("WrapCount: =7", code)
            self.assertIn("Sequence(7, (ThisItem.Value - 1) * 7 + 1)", code)

    def test_the_reference_lists_every_component_and_table(self):
        text = (CORE / "references/shadcn.md").read_text(encoding="utf-8")
        self.assertIn(f"{len(ui.library)} entries in {len({entry[0] for entry in ui.library.values()})} sections", text)
        for name, tables in ui.boards.samples.items():
            for key in tables:
                if key in ("accent", "better", "motion", "unit"):      # single values: one row for all the charts that take it
                    self.assertRegex(text, rf"\| `{key}` \| [^|]*`{name}`")
                else:
                    self.assertIn(f"| `{name}` | `{key}` |", text)

    def test_the_guides_say_when_to_use_every_component(self):
        usage = (CORE / "library/components/usage.txt").read_text(encoding="utf-8")
        roles = (CORE / "references/catalog.md").read_text(encoding="utf-8")
        for name in NAMES:
            self.assertIn(f"\n{name} |", usage)
            self.assertIn(f"`{name}`", roles, name)

    def test_the_kit_adapter_passes_the_data(self):
        nodes = app_kit.lib("KanbanBoard", "Tasks", data={"tasks": "colTasks"})
        self.assertIn("colTasks", ui.emit(nodes if isinstance(nodes, list) else [nodes]))

    def test_no_gallery_draws_a_frame_of_its_own(self):
        # Studio frames the whole gallery after a click between its rows (review of 2026-12-21).
        for name in NAMES:
            for node in nodes(name):
                if node["control"].startswith("Gallery@"):
                    self.assertEqual(node["props"]["FocusedBorderThickness"], "=0", node["name"])
                    self.assertEqual(node["props"]["TabIndex"], "=-1", node["name"])

    def test_grouped_rows_are_one_flat_gallery(self):
        galleries = [n for n in nodes("TableGrouped") if n["control"].startswith("Gallery@")]
        self.assertEqual([n["variant"] for n in galleries], ["Vertical"])

    def test_the_card_hover_covers_the_card_under_its_move_buttons(self):
        card = next(n for n in nodes("KanbanBoard") if n["name"] == "conTTask")
        order = [n["name"] for n in card["children"]]
        target = card["children"][order.index("btnTTask")]
        self.assertEqual(target["props"]["Height"], "=Parent.Height - 4")
        self.assertEqual(order[order.index("btnTTask") + 1:], ["conTBack", "conTForward"])

    def test_the_cards_end_before_the_scrollbar(self):
        """Studio draws the bar over the last 12 px of the row: it covered the date and the arrows of the cards (2026-12-31)."""
        for component, card, gallery in (("KanbanBoard", "conTTask", "galTCards"), ("EventCalendar", "conTEvent", "galTAgenda")):
            width = next(n for n in nodes(component) if n["name"] == card)["props"]["Width"]
            self.assertEqual(width, f"={gallery}.Width - If({gallery}.AllItemsCount * {gallery}.TemplateHeight > {gallery}.Height, 12, 0) - 4")

    def test_variants(self):
        for family, variant, name in (("LauncherGrid", "compact", "LauncherGridCompact"), ("FilterBar", "chips", "FilterBarChips"),
                                      ("Attachment", "types", "AttachmentTypes"), ("DataCard", "details", "DataCardDetails")):
            self.assertEqual(ui.resolve_variant(family, variant), name)


def nodes(name):
    def walk(node):
        yield node
        for kid in node["children"]:
            yield from walk(kid)
    for root in ui.component(name, "T"):
        yield from walk(root)


def values(node):
    yield from node["props"].values()
    for kid in node["children"]:
        yield from values(kid)


@unittest.skipUnless(NODE, "needs Node")
class Behavior(unittest.TestCase):
    def run_app(self, name, code):
        """code runs with app, find(name) and press(name, ...rows) over one screen holding the component."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "One.pa.yaml"
            ui.p.write_screens([ui.p.screen("scrOne", ui.component(name, "T"))], path)
            data = preview.read_app(path)
        script = (f"const {{ App }} = require({json.dumps(str(CORE / 'build/preview.js'))});"
                  "const data = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
                  "const app = new App(data, {notify(){}, launch(){}, copy(){}, measure: () => 20});"
                  "app.width = 1366; app.height = 768;"
                  "const all = nodes => nodes.flatMap(n => [n, ...all(n.children)]);"
                  "const find = name => all(app.screen.children).find(n => n.name === name);"
                  "const row = (gallery, index, rows = []) => { const g = find(gallery);"
                  " return [...rows, { gallery: g, item: app.get(g, rows, 'Items')[index], index }]; };"
                  "const get = (name, prop, rows = []) => { app.memo.clear(); return app.get(find(name), rows, prop); };"
                  "const press = (name, rows = []) => { app.memo.clear(); app.run(find(name), rows, 'OnSelect'); app.memo.clear(); };"
                  f"console.log(JSON.stringify((() => {{ {code} }})()));")
        done = subprocess.run([NODE, "-e", script], input=json.dumps(data), capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr[-1500:])
        return json.loads(done.stdout)

    def test_a_card_moves_to_the_next_stage_and_back(self):
        count = "[0, 1].map(i => get('galTCards', 'Items', row('galTLanes', i)).map(t => t.Id))"
        before, after, back = self.run_app("KanbanBoard", f"""
            const before = {count}; press('btnTForward', row('galTCards', 0, row('galTLanes', 0)));
            const after = {count}; press('btnTBack', row('galTCards', 0, row('galTLanes', 1)));
            return [before, after, {count}];""")
        self.assertEqual((before, after, back), ([[1, 2], [3]], [[2], [1, 3]], [[1, 2], [3]]))

    def test_a_group_folds_and_keeps_its_subtotal(self):
        self.assertEqual(self.run_app("TableGrouped", """
            const names = () => get('galTLines', 'Items').map(r => r.Name), r = row('galTLines', 0), a = names();
            press('btnTFold', r); const b = names(), sum = get('lblTSubtotal', 'Text', r);
            press('btnTFold', r); return [a, b, names(), sum.replace(/\\D/g, '')];"""),
                         [FULL, ["Centro", *FULL[3:]], FULL, "71000"])

    def test_closing_a_branch_hides_every_level_below(self):
        self.assertEqual(self.run_app("Tree", """
            const n = () => get('galTNodes', 'Items').length, a = n();
            press('btnTNode', row('galTNodes', 0)); const b = n();
            press('btnTNode', row('galTNodes', 0)); return [a, b, n()];"""), [9, 5, 9])

    def test_a_booked_time_is_disabled(self):
        self.assertEqual(self.run_app("SlotPicker", """
            const off = i => get('btnTSlot', 'DisplayMode', row('galTSlots', i)), a = [off(0), off(1)];
            press('btnTSlot', row('galTSlots', 0)); const ready = get('btnTBook', 'DisplayMode');
            press('btnTBook'); return [...a, ready, off(0)].map(x => x.split('.')[1]);"""),
                         ["Edit", "Disabled", "Edit", "Disabled"])

    def test_past_days_and_weekends_cannot_be_booked(self):
        self.assertEqual(self.run_app("SlotPicker", """
            press('btnTLater'); const month = new Date(new Date().getFullYear(), new Date().getMonth() + 1, 1);
            const wrong = [];
            for (let w = 0; w < 6; w++) for (let d = 0; d < 7; d++) {
              const r = row('galTPicks', d, row('galTPicksWeeks', w));
              if (!get('btnTPick', 'Visible', r)) continue;
              if ((get('btnTPick', 'DisplayMode', r) === 'DisplayMode.Edit') !== (d < 5)) wrong.push([w, d]);
            }
            press('btnTPrior'); press('btnTPrior');
            for (let w = 0; w < 6; w++) for (let d = 0; d < 7; d++)
              if (get('btnTPick', 'DisplayMode', row('galTPicks', d, row('galTPicksWeeks', w))) !== 'DisplayMode.Disabled') wrong.push(['past', w, d]);
            return wrong;"""), [])

    def test_month_starts_on_monday_and_agenda_follows_the_day(self):
        self.assertEqual(self.run_app("EventCalendar", """
            const day = (w, d) => row('galTDays', d, row('galTDaysWeeks', w));
            const numbers = [0,1,2,3,4,5].flatMap(w => [0,1,2,3,4,5,6].map(d => +get('lblTDay', 'Text', day(w, d))));
            const first = numbers.indexOf(1), monday = (new Date(new Date().getFullYear(), new Date().getMonth(), 1).getDay() + 6) % 7;
            const today = get('galTAgenda', 'Items').length >= 3;
            press('btnTDay', day(Math.floor((first + 3) / 7), (first + 3) % 7));
            return [first === monday, numbers.length, today, get('galTAgenda', 'Items').some(e => e.Id === 1)];"""),
                         [True, 42, True, True])

    def test_horizontal_galleries_report_their_tile_width(self):
        wide, tile = self.run_app("KanbanBoard", "return [get('galTLanes', 'TemplateWidth'), get('recTStep', 'Width')];")
        self.assertEqual(wide, tile)

    def test_a_screen_can_have_its_own_size(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sheet.pa.yaml"
            ui.p.write_screens([ui.p.screen("scrSheet", [], width="If(scrSheet.Printing, 1123, App.Width)", height="794"), ui.p.screen("scrPlain", [])], path)
            sheet, plain = path.read_text(encoding="utf-8").split("  scrPlain:")
        self.assertIn("Width: =If(scrSheet.Printing, 1123, App.Width)", sheet)
        self.assertIn("Height: =794", sheet)
        self.assertNotIn("Width:", plain)


if __name__ == "__main__":
    unittest.main()
