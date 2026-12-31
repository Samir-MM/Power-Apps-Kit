"""The architecture diagram (shadcn_diagrams.py) and the screen that saves something as PDF (app_kit.print_sheet).

tests/test_boards.py already covers what every component with data shares: data swaps, strict validation, reference and guides."""
import contextlib
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path

import test_boards as shared
from test_boards import NODE, app_kit, nodes, ui
import pa_build as pb
import shadcn_diagrams as diagrams
import test_toasts
import validate

PRINT, SIZE = "=Print()", "=If(scrOne.Printing, 1123, App.Width)"


def named(component, control):
    return next(n for n in nodes(component) if n["name"] == control)


class Look(unittest.TestCase):
    def test_the_paper_variant(self):
        self.assertEqual(ui.resolve_variant("ArchitectureDiagram", "paper"), "ArchitectureDiagramPaper")

    def test_the_paper_has_no_buttons_and_does_not_follow_the_window(self):
        self.assertFalse([n["name"] for n in nodes("ArchitectureDiagramPaper") if n["control"].startswith("Classic/Button@")])
        self.assertNotIn("Parent.Width", named("ArchitectureDiagramPaper", "galTCells")["props"]["Width"])

    def test_the_paper_keeps_its_colors_in_a_dark_app(self):
        card = lambda **options: next(n for r in ui.component("ArchitectureDiagramPaper", "T", **options) for n in walk(r) if n["name"] == "conTNode")
        self.assertEqual(card(theme=shared.DARK)["props"]["Fill"], '=ColorValue("#FFFFFF")')

    def test_zones_are_rectangles_on_paper(self):
        # A browser leaves out the fill of a container when it prints (Studio, 2026-12-31).
        self.assertTrue(named("ArchitectureDiagramPaper", "recTZone")["control"].startswith("Rectangle@"))


def walk(node):
    yield node
    for kid in node["children"]:
        yield from walk(kid)


@unittest.skipUnless(NODE, "needs Node")
class Behavior(unittest.TestCase):
    run_app = shared.Behavior.run_app

    def edit(self, code):
        return self.run_app("ArchitectureDiagram", """
            const cells = () => get('galTCells', 'Items'), at = (c, r) => cells().findIndex(x => x.Col === c && x.Row === r);
            const cell = (c, r) => cells()[at(c, r)], open = (c, r) => press('btnTNode', row('galTCells', at(c, r)));
            """ + code)

    def test_lines_arrive_at_their_element(self):
        got = self.edit("return [[2,1],[3,2],[2,2],[1,1]].map(([c, r]) => { const x = cell(c, r); return [x.Tips, x.GoesLeft, x.GoesRight, x.GoesUp, x.GoesDown]; });")
        self.assertEqual(got[0], ["left", True, True, False, False])
        self.assertEqual(sorted(got[1][0].split("|")), ["left", "up"])
        self.assertEqual(got[2][0], "left")
        self.assertEqual(got[3], ["", False, True, False, True])

    def test_a_zone_covers_its_elements(self):
        got = self.edit("return [cell(2, 1), cell(3, 1), cell(4, 1)].map(x => [x.Zone || '', !!x.ZoneLeft, !!x.ZoneRight]);")
        self.assertEqual(got, [["Aplicación", True, False], ["Aplicación", False, True], ["", False, False]])

    def test_a_new_element_comes_from_the_one_before_it(self):
        self.assertEqual(self.edit("open(5, 1); return [app.vars.varTOrigins, get('drpTCol', 'Default').Value, get('drpTRow', 'Default').Value];"), ["|4|", "5", "1"])

    def test_a_removed_element_leaves_with_its_arrows(self):
        got = self.edit("open(3, 2); press('btnTRemove'); press('btnTDrop'); return [cell(3, 2).Id ?? null, cell(4, 2).Origins, cell(4, 2).Tips, app.vars.varTOpen];")
        self.assertEqual(got, [None, "|", "", False])

    def test_an_arrow_is_added_and_the_element_saved(self):
        got = self.edit("""open(4, 1); const i = get('galTFrom', 'Items').findIndex(x => x.Id === 6); press('btnTFrom', row('galTFrom', i));
            press('btnTSave'); return [cell(4, 1).Title, cell(4, 1).Origins, cells().filter(x => x.Id).length];""")
        self.assertEqual(got, ["Correo", "|3|6|", 7])

    def test_the_color_belongs_to_the_zone(self):
        got = self.edit("open(2, 2); press('btnTColor', row('galTColors', 1)); press('btnTSave'); return [2, 3, 4].map(c => cell(c, 2).ZoneColor);")
        self.assertEqual(got, ["verde"] * 3)

    def test_to_read_it_has_no_free_cells(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "One.pa.yaml"
            ui.p.write_screens([ui.p.screen("scrOne", ui.component("ArchitectureDiagram", "T", data={"editable": "false"}))], path)
            self.assertNotIn("!false", path.read_text(encoding="utf-8"))


class Sheet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_toasts.state()

    def sheet(self, **options):
        return app_kit.print_sheet("scrSheet", "Pedido", "Detalle", app_kit.UI("ArchitectureDiagramPaper", "Paper", layout=True), "Back()", **options)

    def test_it_takes_the_size_of_the_page_only_while_it_prints(self):
        self.assertTrue(self.sheet()["width"].startswith("If(scrSheet.Printing, 1123, "))
        self.assertIn("RoundDown(1123 * 794 / 1123, 0)", self.sheet()["height"])
        self.assertTrue(self.sheet(portrait=True)["width"].startswith("If(scrSheet.Printing, 794, "))
        self.assertIn(diagrams.sheet_width("colNodes"), self.sheet(width=diagrams.sheet_width("colNodes"))["width"])

    def test_an_app_with_the_diagram_and_its_sheet(self):
        """The example of references/print-pdf.md, built and validated as a whole app."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "App.pa.yaml"
            write_app(path)
            text, out = path.read_text(encoding="utf-8"), io.StringIO()
            with contextlib.redirect_stdout(out):
                validate.main(["--strict", str(path)])
        self.assertEqual(warnings(text), [])
        self.assertRegex(text, r"Width: \|?-?\s*=If\(\s*scr\d*Sheet\.Printing")
        self.assertEqual([line for line in out.getvalue().splitlines() if re.search(r": (error|warning): ", line)], [])


def write_app(path):
    kit, init = app_kit, test_toasts.state()
    to_pdf = kit.button("btnToPdf", "PDF", "Navigate(scrSheet, ScreenTransition.None)", "outline", 88)
    to_pdf["props"]["Visible"] = "=App.Width >= 640"
    diagram, *layers = kit.UI("ArchitectureDiagram", "System", layout=True)
    page = kit.V("conPage", [kit.child(to_pdf, 0, "Start"), diagram], 12, x=0, y=0, w="Parent.Width", h="Parent.Height", pad=(24, 24, 24, 24))
    nodes_ = "If(varSystemEdited, colSystemNodes, " + ui.boards.samples["ArchitectureDiagram"]["nodes"] + ")"
    sheet = kit.print_sheet("scrSheet", "Arquitectura del sistema", '="Al " & Text(Today(), "dd/mm/yyyy")',
                            kit.UI("ArchitectureDiagramPaper", "SheetDiagram", layout=True, data={"nodes": nodes_}),
                            "Navigate(scrHome, ScreenTransition.None)", width=diagrams.sheet_width(nodes_))
    with contextlib.redirect_stdout(io.StringIO()):
        pb.write_app([pb.screen("scrHome", [page, *layers], fill="=varTheme.Color.Background", subject="Home"), sheet], path, init, palette=kit.LIGHT_HEX)


def warnings(text):
    rep, out = validate.Report("t.pa.yaml"), io.StringIO()
    with contextlib.redirect_stdout(out):
        validate.check_print(validate.yaml.compose(text), rep)
    return re.findall(r"missing (.+?) while", out.getvalue())


def screen(button=PRINT, visible=None, **size):
    bar = {"conBar": {"Control": "GroupContainer@1.5.0", "Properties": {"Visible": visible} if visible else {},
                      "Children": [{"btnPrint": {"Control": "Classic/Button@2.2.0", "Properties": {"OnSelect": button}}}]}}
    return validate.yaml.safe_dump({"Screens": {"scrOne": {"Properties": size, "Children": [bar]}}}, sort_keys=False)


class Validator(unittest.TestCase):
    def test_a_screen_that_prints_as_it_is(self):
        self.assertEqual(warnings(screen()), ["Width and Height of the sheet and buttons hidden"])
        self.assertEqual(warnings(screen(visible="=!scrOne.Printing")), ["Width and Height of the sheet"])
        self.assertEqual(warnings(screen(Width=SIZE, Height=SIZE)), ["buttons hidden"])

    def test_a_prepared_screen_and_one_that_does_not_print(self):
        self.assertEqual(warnings(screen(visible="=!scrOne.Printing", Width=SIZE, Height=SIZE)), [])
        for other in ('=Notify("Print()")', "=scrTwo.Print()", "=Set(varPrint, true)"):
            self.assertEqual(warnings(screen(other)), [], other)


if __name__ == "__main__":
    unittest.main()
