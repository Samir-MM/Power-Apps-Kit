"""The inventory of a reference: what it must say before building, and what the built app must show for it."""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SKILL = Path(__file__).parents[1] / "skills/powerapps-builder"
sys.path[:0] = [str(SKILL / "core/powerapps-yaml"), str(SKILL / "scripts")]
import kit_paths  # noqa: E402,F401
import app_kit  # noqa: E402
import check_inventory as inventory  # noqa: E402
import pa_build as pb  # noqa: E402
import preview  # noqa: E402
import shadcn  # noqa: E402

BROWSER = importlib.util.find_spec("playwright") is not None

GOOD = """
source: video
reference: [demo.mp4]
views:
  - name: orders
    screen: scrOrders
    evidence: "0:03"
    elements:
      - what: button with a chevron
        control: btnMenu
        component: SplitButton
        difference: The menu has no icons.
      - what: map
        component: "custom: no component draws a map"
    actions:
      - click: btnMenu
        opens: conMenu
        evidence: "0:05"
"""


class Workspace(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        (self.root / "docs").mkdir()
        (self.root / "demo.mp4").write_text("x")

    def write(self, text):
        path = self.root / "docs/inventory.yaml"
        path.write_text(textwrap.dedent(text), encoding="utf-8")
        return path

    def main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = inventory.main([str(a) for a in args])
        return code, out.getvalue()

    def plan(self, text):
        return self.main("--plan", self.write(text))


class Plan(Workspace):
    def refused(self, old, new, *expected):
        self.assertIn(old, GOOD)
        code, out = self.plan(GOOD.replace(old, new, 1))
        self.assertEqual(code, 1, out)
        for text in expected:
            self.assertIn(text, out)
        self.assertNotIn("Traceback", out)

    def test_a_complete_inventory_prints_its_table_and_apart_its_differences(self):
        code, out = self.plan(GOOD)
        self.assertEqual(code, 0, out)
        table, differences = out.split("Differences")
        self.assertIn("button with a chevron", table)
        self.assertIn("SplitButton", table)
        self.assertNotIn("no icons", table)
        self.assertIn("orders: button with a chevron: The menu has no icons.", differences)

    def test_without_differences_it_says_so(self):
        self.assertIn("Differences: none", self.plan(GOOD.replace("The menu has no icons.", '""'))[1])

    def test_names_come_from_the_live_library_and_kit(self):
        for name in ("SplitButton", "SplitButtonJoined", "SplitButton joined", "CardGrid", "split_button", "app_kit.split_button"):
            with self.subTest(name):
                self.assertEqual(self.plan(GOOD.replace("component: SplitButton", f"component: {name}"))[0], 0)
        shadcn.library["BrandNew"] = shadcn.library["Button"]
        self.addCleanup(shadcn.library.pop, "BrandNew")
        self.assertEqual(self.plan(GOOD.replace("component: SplitButton", "component: BrandNew"))[0], 0)
        app_kit.brand_new = type(app_kit.button)(app_kit.button.__code__, vars(app_kit), "brand_new")
        self.addCleanup(delattr, app_kit, "brand_new")
        self.assertEqual(self.plan(GOOD.replace("component: SplitButton", "component: brand_new"))[0], 0)

    def test_an_unknown_component_is_refused_with_the_closest_name(self):
        self.refused("component: SplitButton", "component: SplitButon", "orders", "button with a chevron", "SplitButon", "SplitButton")
        self.refused("component: SplitButton", "component: SplitButton glued", "SplitButton glued")

    def test_a_kit_helper_that_draws_nothing_is_not_a_component(self):
        for name in ("rgba", "_press", "modal_mode", "lib"):
            with self.subTest(name):
                self.refused("component: SplitButton", f"component: {name}", name)

    def test_custom_needs_its_reason(self):
        self.refused('"custom: no component draws a map"', '"custom: "', "orders", "map", "reason")
        self.refused('"custom: no component draws a map"', "custom: a map", "quote")

    def test_evidence_is_required_everywhere(self):
        self.refused('    evidence: "0:03"\n', "", "orders", "evidence")
        self.refused('        evidence: "0:05"\n', "", "orders", "btnMenu", "evidence")
        self.refused('"0:05"', '" "', "btnMenu", "evidence")
        self.refused('"0:05"', "1:05", "evidence", "quotes")       # YAML reads 65
        self.refused('"0:03"', "at the start", "orders", "second of the video")

    def test_a_brief_gives_a_sentence_as_evidence_and_needs_no_reference(self):
        text = GOOD.replace("source: video", "source: description").replace("reference: [demo.mp4]\n", "").replace('"0:03"', "They see the orders")
        self.assertEqual(self.plan(text)[0], 0)

    def test_an_unknown_key_names_its_place(self):
        self.refused("        difference:", "        diference:", "orders", "button with a chevron", "diference")
        self.refused("    screen:", "    scren:", "orders", "scren")
        self.refused("        opens:", "        open:", "orders", "btnMenu", "'open'")
        self.refused("source:", "sources: 1\nsource:", "sources")

    def test_a_repeated_key_is_not_lost_in_silence(self):
        self.refused("    actions:", "    elements: []\n    actions:", "elements", "twice")

    def test_missing_parts_are_refused(self):
        self.refused("source: video", "source: film", "film")
        self.refused("reference: [demo.mp4]", "reference: []", "reference")
        self.refused("reference: [demo.mp4]", "reference: [other.mp4]", "other.mp4", "does not exist")
        self.refused("      - what: map\n        component:", "      - component:", "orders", "what")
        self.refused("        component: SplitButton\n", "", "orders", "button with a chevron", "component")
        self.refused("control: btnMenu", "control: btn Menu", "btn Menu")
        self.refused("screen: scrOrders", "screen: ''", "orders", "screen")
        self.refused("screen: scrOrders", "screen: scrOrders\n    size: [1440]", "orders", "size")
        self.refused("screen: scrOrders", "screen: scrOrders\n    open: btnMenu", "orders", "open")
        self.refused("opens: conMenu", "opens: scrOrders", "orders", "already")

    def test_nothing_to_check_is_a_failure(self):
        for text in ("", "- a", "source: description", "source: description\nviews: []", "source: description\nviews: [x]",
                     "source: description\nviews:\n  - {name: a, screen: scrA, evidence: b}",
                     "source: description\nviews:\n  - {name: a, screen: scrA, evidence: b, elements: []}"):
            with self.subTest(text):
                code, out = self.plan(text)
                self.assertEqual(code, 1, out)
                self.assertNotIn("Traceback", out)

    def test_two_views_with_one_name_are_refused(self):
        view = GOOD.split("views:\n")[1]
        code, out = self.plan(GOOD + view)
        self.assertEqual(code, 1)
        self.assertIn("two views", out)

    def test_a_url_is_a_reference(self):
        self.assertEqual(self.plan(GOOD.replace("demo.mp4", "https://example.com/a"))[0], 0)

    def test_a_missing_inventory_or_preview_is_an_error(self):
        code, out = self.main("--plan", self.root / "no.yaml")
        self.assertEqual(code, 1)
        self.assertIn("no.yaml", out)
        code, out = self.main(self.root / "preview.html", self.write(GOOD))
        self.assertEqual(code, 1)
        self.assertIn("preview.html", out)
        self.assertNotIn("Traceback", out)

    def test_clickable_things_without_actions_are_a_note(self):
        quiet = GOOD.split("    actions:")[0]
        code, out = self.plan(quiet)
        self.assertEqual(code, 0)
        self.assertIn("note: orders", out)
        self.assertNotIn("note:", self.plan(GOOD)[1])
        still = quiet.replace("component: SplitButton", "component: Badge").replace('"custom: no component draws a map"', "avatar")
        self.assertNotIn("note:", self.plan(still)[1])

    def test_what_will_not_be_built_needs_its_difference(self):
        lost = GOOD.replace("click: btnMenu\n        opens: conMenu", 'click: ""\n        opens: ""')
        self.assertEqual(self.plan(lost)[0], 1)
        code, out = self.plan(lost + "        difference: There is no menu.\n")
        self.assertEqual(code, 0, out)
        self.assertIn("There is no menu.", out)


def orders():
    """A screen with a scrolling page, a cut control, a covered one, a menu, a table and a button to another screen."""
    def button(name, y, action, x=20, w=120):
        return pb.button(name, name, x, y, w, 40, 14, "#FFFFFF", "#15834B", action)
    save = shadcn.component("ButtonOutline", "Save")[0]
    save["name"] = "btnSave"
    save["props"].update(X="=600", Y="=20", OnSelect="=false")
    page = pb.auto("conPage", [pb.text("lblTop", "Top", 0, 0, 200), pb.manual("conTall", [], w=200, h=1500),
                               pb.text("lblFold", "Below the fold", 0, 0, 200)], "V", 8, x=20, y=400, w=300, h=200)
    page["props"]["LayoutOverflowY"] = "=LayoutOverflow.Scroll"
    closed = pb.manual("conClosed", [pb.text("lblLost", "Out of its box", 0, 300, 200)], x=400, y=400, w=200, h=100)
    rows = pb.gallery("galRows", "=Table({ID: 1}, {ID: 2}, {ID: 3})", 40, 700, 400, 300, 90,
                      [pb.text("lblRow", "=Text(ThisItem.ID)", 0, 0, 100), pb.button("btnRow", "x", 110, 0, 100, 38, 14, "#000000", "#FFFFFF", "Set(varRow, ThisItem.ID)")])
    under = pb.text("lblUnder", "Under the menu", 40, 150, 100)
    menu = pb.manual("conMenu", [pb.text("lblMenu", "Menu", 0, 0, 100), button("btnClose", 60, "Set(varMenu, false)", 110, 80)], x=20, y=100, w=200, h=100, fill="#FFFFFF")
    menu["props"]["Visible"] = "=varMenu"
    third = pb.manual("conThird", [], x=300, y=100, w=100, h=50, fill="#EEEEEE")
    third["props"]["Visible"] = "=varRow = 3"
    off = button("btnOff", 300, "Set(varMenu, true)", 300)
    off["props"]["DisplayMode"] = "=DisplayMode.Disabled"
    cover = pb.manual("conCover", [], x=780, y=20, w=200, h=60, fill="#FFFFFF")
    return [button("btnMenu", 20, "Set(varMenu, true)"), button("btnNext", 20, "Navigate(scrDetail)", 160), button("btnDead", 20, "false", 300),
            save, page, closed, rows, off, pb.text("lblCut", "Cut by the window", 1380, 200, 200), pb.text("lblAway", "Away", 2000, 200, 200),
            pb.text("lblCovered", "Covered", 800, 30, 100), cover, under, menu, third]


@unittest.skipUnless(BROWSER, "needs playwright")
class Built(Workspace):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.app = Path(temp.name) / "Demo.pa.yaml"
        detail = [pb.text("lblDetail", "Detail", 0, 0, 200), pb.button("btnBack", "Back", 0, 40, 100, 40, 14, "#000000", "#FFFFFF", "Navigate(scrOrders)")]
        pb.write_screens([pb.screen("scrOrders", orders()), pb.screen("scrDetail", detail)], cls.app)
        cls.page = preview.write(cls.app, cls.app.with_name("Demo.preview.html"))

    def check(self, **views):
        """One run for all the views: {name: what it says of each one}. A view is a dict with elements, actions or other keys."""
        made = []
        for name, view in views.items():
            elements = [{"what": f"the {control}", "control": control, "component": "custom: a test"} | extra
                        for control, extra in view.pop("elements", [("btnMenu", {})])]
            actions = [{"click": click, "opens": opens, "evidence": "said"} for click, opens in view.pop("actions", [])]
            made.append({"name": name, "screen": "scrOrders", "evidence": "said", **view, "elements": elements, "actions": actions})
        code, out = self.main(self.page, self.write(json.dumps({"source": "description", "views": made})))
        said = {name: [line for line in out.splitlines() if line.startswith(name + ": ")] for name in views}
        self.assertEqual(code, int(any(said.values())), out)
        self.assertIn(f"{sum(map(len, said.values()))} problem(s)", out)
        return said

    def expect(self, cases):
        """cases: {name: (view, texts of its only problem, or nothing when it passes)}"""
        said = self.check(**{name: view for name, (view, *_) in cases.items()})
        for name, (_, *texts) in cases.items():
            with self.subTest(name):
                self.assertEqual(len(said[name]), 1 if texts else 0, said[name])
                for text in texts:
                    self.assertIn(text, said[name][0])

    def test_everything_in_place_passes(self):
        self.expect({"all": ({"elements": [("btnMenu", {}), ("lblFold", {}), ("conPage", {}), ("lblRow:2", {}), ("galRows", {}), ("btnOff", {})],
                              "actions": [("btnMenu", "conMenu"), ("btnNext", "scrDetail"), ("btnRow:2", "conThird")]},)})

    def test_an_element_that_is_missing_hidden_cut_or_covered_fails(self):
        self.expect({f"v{i}": ({"elements": [(control, {})]}, f"the {control}", reason) for i, (control, reason) in enumerate({
            "btnMenuu": "not in the app", "conMenu": "hidden", "lblDetail": "scrDetail", "lblCut": "cut", "lblAway": "outside",
            "lblLost": "conClosed", "lblCovered": "conCover", "lblRow:7": "row 7"}.items())})

    def test_the_size_of_the_view_decides_what_is_cut(self):
        self.expect({"wide": ({"elements": [("lblCut", {})], "size": [1600, 900]},),
                     "narrow": ({"elements": [("btnNext", {})], "size": [250, 900]}, "the btnNext", "cut")})

    def test_a_view_opens_with_its_clicks(self):
        self.expect({"menu": ({"elements": [("conMenu", {})], "open": ["btnMenu"]},),
                     "detail": ({"elements": [("lblDetail", {})], "open": ["btnNext"], "screen": "scrDetail"},),
                     "typo": ({"open": ["btnMenuu"]}, "btnMenuu"), "off": ({"open": ["btnOff"]}, "btnOff", "disabled"),
                     "elsewhere": ({"open": ["btnNext"]}, "scrDetail", "scrOrders"), "nowhere": ({"screen": "scrNone"}, "scrNone", "not in the app", "scrOrders, scrDetail")})

    def test_an_action_that_does_not_open_what_it_says_fails(self):
        self.expect({f"v{i}": ({"actions": [(click, opens)]}, click, reason) for i, (click, opens, reason) in enumerate((
            ("btnDead", "conMenu", "does not open conMenu"), ("btnDead", "scrDetail", "does not open scrDetail"), ("btnNext", "conMenu", "conMenu"),
            ("btnMenu", "conPage", "before the click"), ("btnRow:0", "conThird", "conThird"), ("btnGone", "conMenu", "btnGone is not"),
            ("btnMenu", "conGone", "conGone is not"), ("lblCovered", "conMenu", "conCover")))})

    def test_a_click_that_closes_names_what_was_covered(self):
        self.expect({"closes": ({"open": ["btnMenu"], "actions": [("btnClose", "lblUnder")]},),
                     "stays": ({"open": ["btnMenu"], "actions": [("lblMenu", "lblUnder")]}, "does not open lblUnder", "behind conMenu")})

    def test_what_the_build_does_not_record_is_named_to_compare_by_eye(self):
        view = {"name": "orders", "screen": "scrOrders", "evidence": "said", "elements": [
            {"what": "the menu button", "control": "btnMenu", "component": "button"}, {"what": "a row", "control": "lblRow:2", "component": "TX"},
            {"what": "save", "control": "btnSave", "component": "ButtonOutline"}, {"what": "a map", "component": "avatar", "difference": "Not built."},
            {"what": "a badge", "control": "lblCut", "component": "badge"}]}
        code, out = self.main(self.page, self.write(json.dumps({"source": "description", "views": [view]})))
        self.assertEqual(code, 1, out)
        note = [line for line in out.splitlines() if "by eye" in line or line.startswith("- ")]
        self.assertEqual(note[1:], ["- orders: btnMenu (button), lblRow:2 (TX)"], out)
        self.assertIn("2 element(s)", note[0])

    def test_actions_do_not_affect_each_other(self):
        self.expect({"twice": ({"actions": [("btnMenu", "conMenu")] * 2},)})

    def test_a_simpler_component_than_the_declared_one_fails(self):
        self.expect({"same": ({"elements": [("btnSave", {"component": "ButtonOutline"})]},),
                     "family": ({"elements": [("btnSave", {"component": "Button"})]},),
                     "simpler": ({"elements": [("btnSave", {"component": "SplitButton"})]}, "SplitButton", "ButtonOutline"),
                     "by hand": ({"elements": [("btnMenu", {"component": "Calendar"})]}, "Calendar", "nothing of the library")})

    def test_an_element_without_control_needs_a_difference(self):
        self.expect({"silent": ({"elements": [("", {})]}, "no control"), "said": ({"elements": [("", {"difference": "It is not built."})]},)})

    def test_a_page_that_is_not_a_preview_is_an_error(self):
        other = self.root / "other.html"
        other.write_text("<p>x</p>")
        code, out = self.main(other, self.write(GOOD))
        self.assertEqual(code, 1)
        self.assertIn("not a preview", out)


class Note(Workspace):
    def app(self):
        project = self.root / "screens/demo"
        (project / "output").mkdir(parents=True)
        path = project / "output/Demo.pa.yaml"
        pb.write_screens([pb.screen("scrDemo", [pb.text("lblA", "A", 0, 0, 100)])], path)
        return project, path

    def preview(self, path):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = preview.main([str(path)])
        return code, out.getvalue(), err.getvalue()

    def test_the_preview_of_a_project_without_inventory_prints_one_note(self):
        project, path = self.app()
        code, out, err = self.preview(path)
        self.assertEqual((code, out.strip(), err.count("note:")), (0, str(project / "design/preview.html"), 1))
        self.assertIn("docs/inventory.yaml", err)
        (project / "docs").mkdir()
        (project / "docs/inventory.yaml").write_text("source: video")
        self.assertEqual(self.preview(path)[2], "")

    def test_a_file_outside_screens_has_no_note(self):
        path = self.root / "Demo.pa.yaml"
        pb.write_screens([pb.screen("scrDemo", [pb.text("lblA", "A", 0, 0, 100)])], path)
        self.assertEqual(self.preview(path)[2], "")


if __name__ == "__main__":
    unittest.main()
