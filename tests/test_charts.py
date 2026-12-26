"""The ten chart components: their formulas run with full, single and empty tables, and their data can be replaced."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/powerapps-builder/core/powerapps-yaml"))
import kit_paths  # noqa: E402,F401
import preview  # noqa: E402
import shadcn as ui  # noqa: E402

NAMES = [name for group in ui.charts.groups for column in group for name in column.split()]
TABLES = ("Table(", "ForAll(")


def walk(nodes):
    for n in nodes:
        yield n
        yield from walk(n["children"])


def records(formula):
    """The fields of every With record: [{name: value}]."""
    for m in re.finditer(r"With\(\{", formula):
        depth, start, quoted, fields = 0, m.end(), False, []
        for i in range(m.end(), len(formula)):
            c = formula[i]
            if c == '"':
                quoted = not quoted
            elif quoted:
                continue
            elif c in "([{":
                depth += 1
            elif c in ")]}":
                if c == "}" and depth == 0:
                    fields.append(formula[start:i])
                    break
                depth -= 1
            elif c == "," and depth == 0:
                fields.append(formula[start:i])
                start = i + 1
        yield dict(re.split(r":\s*", f.strip(), maxsplit=1) for f in fields)


class Charts(unittest.TestCase):
    def test_ten_charts_and_no_native_one(self):
        self.assertEqual(len(NAMES), 10)
        for name in ("BarChart", "LineChart", "PieChart", "AreaChart"):
            self.assertNotIn(name, ui.library)
        for name in ui.library:
            for n in walk(ui.library[name][2]):
                self.assertNotRegex(n["control"], r"^(BarChart|LineChart|PieChart)@", name)

    def test_a_record_never_reads_its_own_fields(self):
        """Power Fx does not see a field of With inside the same record: the bars of TimelineBars vanished."""
        for name in NAMES:
            for n in walk(ui.component(name, "Case")):
                for prop, formula in n["props"].items():
                    for fields in records(formula):
                        for field, value in fields.items():
                            code = re.sub(r'"[^"]*"', '""', value)
                            for other in set(fields) - {field}:
                                self.assertNotRegex(code, rf"(?<![\w.]){other}\b(?!\s*:)", f"{name} {n['name']}.{prop}: {field}")

    def test_formulas_run_with_all_one_and_no_rows(self):
        for rows in (None, 1, 0):
            kids = []
            for name in NAMES:
                tables = {k: f"FirstN({v}, {rows})" for k, v in ui.boards.samples[name].items() if v.startswith(TABLES)}
                kids.append(ui.component(name, "Case" + name, layout=True, data=tables if rows is not None else None)[0])
            root = ui.p.auto("conCases", kids, "V", 12, x=0, y=0, w="Parent.Width", h="Parent.Height")
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "cases.pa.yaml"
                ui.p.write_screen("scrCases", [root], path)
                found = preview.check(path)
            if found is None:
                self.skipTest("Node is not installed")
            self.assertEqual(found["problems"], [], rows)

    def test_the_frame_of_a_pressed_button_is_never_cut(self):
        """Studio cut the focus frame of the buttons that touched the edge of their gallery cell (2026-12-25)."""
        for name in NAMES:
            for g in walk(ui.component(name, "Case")):
                if not g["control"].startswith("Gallery@"):
                    continue
                for n in g["children"]:
                    if n["control"].startswith("Classic/Button@"):
                        for prop in ("X", "Y"):
                            self.assertGreaterEqual(int(n["props"][prop].strip("= ")), 2, f"{name} {n['name']}.{prop}")
                        self.assertNotIn("Transparent", n["props"]["FocusedBorderColor"], name)
                        if "Pick" in n["name"]:
                            for prop, edge in (("Width", "X"), ("Height", "Y")):
                                room = int(re.search(r"- (\d+)$", n["props"][prop])[1])
                                self.assertGreaterEqual(room, 2 * int(n["props"][edge].strip("= ")), f"{name} {n['name']}.{prop}")

    def test_the_heatmap_has_no_position_studio_can_move(self):
        """Studio moved the weeks from X 34, Y 20 to 0, 0 while it pasted, over the names of months and days (2026-12-25)."""
        nodes = {n["name"].split("Heat", 1)[-1]: n for n in walk(ui.component("ActivityHeatmap", "Case"))}
        for part in ("Art", "Hits"):
            self.assertFalse({"X", "Y"} & set(nodes[part]["props"]), part)
        self.assertIn('"Lun"', nodes["Week"]["props"].get("Image", "") or nodes["Hits"]["children"][0]["props"]["Image"])

    def test_the_validator_warns_about_buttons_that_leave_the_drawing(self):
        def said(**props):
            place = dict(X="=44", Y="=0", Width="=Min(Parent.Width - 44, 3 * recBand.Width)", Height="=Parent.Height", TemplateSize="=recBand.Width")
            hits = ui.p.gallery("galHits", "=Sequence(3)", 40, 0, 0, 120, 100, [])
            hits["variant"] = "Horizontal"
            hits["props"].update(place, **props)
            art = ui.p.image("imgArt", '="data:image/svg+xml;utf8," & EncodeUrl(Concat(Sequence(3), "<g/>"))', 0, 0, "Parent.Width", "Parent.Height", "Art")
            band = ui.p.rect("recBand", 0, 0, 40, 1, "#FFFFFF")
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "case.pa.yaml"
                ui.p.write_screen("scrCase", [ui.p.manual("conPlot", [band, art, hits], 0, 0, 400, 200)], path)
                done = subprocess.run([sys.executable, str(ROOT / "skills/powerapps-builder/core/powerapps-yaml/validate/validate.py"), str(path)],
                                      capture_output=True, text=True, encoding="utf-8")
            return done.stdout
        drift, moved = "moves them away from the marks", "Studio moves it to"
        fine = said()
        self.assertNotIn(drift, fine)
        self.assertNotIn(moved, fine)
        self.assertIn(drift, said(TemplateSize="=Self.Width / 3"))
        self.assertIn(moved + " X 0", said(Width="=3 * recBand.Width"))
        self.assertIn(moved + " Y 0", said(Y="=20", Height="=7 * recBand.Width"))

    def test_buttons_and_marks_read_the_same_whole_width(self):
        """With a fraction of a pixel per mark, the buttons drifted away from the months in Studio (2026-12-25)."""
        for name, key in (("TrendChart", "Trend"), ("ColumnChart", "Columns"), ("ColumnChartSingle", "Bars"), ("StackedBars", "Stacked")):
            nodes = list(walk(ui.component(name, "Case")))
            (ruler,) = (n for n in nodes if n["name"].endswith(key + "Band"))
            (hits,) = (n for n in nodes if n["name"].endswith(key + "Hits"))
            (art,) = (n for n in nodes if n["name"].endswith(key + "Art"))
            band = ruler["name"] + ".Width"
            self.assertIn("RoundDown(", ruler["props"]["Width"])
            self.assertEqual(hits["props"]["TemplateSize"], "=" + band)
            self.assertIn(band, art["props"]["Image"])

    def test_your_data_replaces_every_sample(self):
        for name in NAMES:
            samples = ui.boards.samples[name]
            code = ui.emit(ui.component(name, "Case", data={k: f"col{k.title()}" for k in samples}))
            for key, sample in samples.items():
                self.assertIn(f"col{key.title()}", code, name)
                if sample.startswith(TABLES):
                    self.assertNotIn(sample[:60], code.replace("\n", " "), name)

    def test_numbers_reach_the_svg_with_a_decimal_point(self):
        for name in NAMES:
            for n in walk(ui.component(name, "Case")):
                formula = n["props"].get("Image", "")
                for value in re.findall(r"\b(?:x|y|x1|x2|y1|y2|cx|cy|r|width|height)='\" & (.{0,6})", formula):
                    self.assertTrue(value.startswith("Text("), f"{name} {n['name']}: {value}")


if __name__ == "__main__":
    unittest.main()
