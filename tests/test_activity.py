"""The history of a record (shadcn_activity.py): its groups, tabs, folding, long comments and pages.

tests/test_boards.py already covers what every component with data shares: data swaps, strict validation, reference and guides."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import test_boards as shared
from test_boards import NODE, nodes
import pa_build as pb
import shadcn_activity as activity
import validate


class Look(unittest.TestCase):
    def test_a_row_has_one_mark(self):
        # A circle with initials beside the icon competed with it.
        circles = [n["name"] for n in nodes("ActivityHistory") if n["props"].get("RadiusTopLeft") == "=18"]
        self.assertEqual(circles, ["conTKind"])

    def test_the_buttons_are_over_the_text(self):
        kids = [n["name"] for n in next(n for n in nodes("ActivityHistory") if n["name"] == "galTRows")["children"]]
        self.assertEqual(kids[-2:], ["btnTPart", "btnTChange"])

    def test_the_focus_border_of_a_button_is_not_cut(self):
        # A button at X 0 lost its left border at the edge of the gallery in Studio (2026-12-31).
        rows = next(n for n in nodes("ActivityHistory") if n["name"] == "galTRows")["children"]
        at = {n["name"]: n["props"] for n in rows}
        for name in ("btnTPart", "btnTChange"):
            self.assertEqual((at[name]["X"], at[name]["Width"]), ("=2", "=galTRows.Width - 4"))
        self.assertEqual((at["lblTPart"]["X"], at["conTKind"]["X"]), ("=8", "=8"))


class TwoLines(unittest.TestCase):
    """A text of two lines that is a few pixels short shows a scrollbar in Studio (38 for Size 13, 2026-12-31)."""

    def warned(self, height, wrap="=true"):
        label = pb.label_mid("lblOne", '="Two lines"', 0, 0, 200, height, 13, "#171717")
        label["props"].update(Wrap=wrap)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "One.pa.yaml"
            pb.write_screens([pb.screen("scrOne", [label])], path)
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.suppress(SystemExit):
                validate.main(["--strict", str(path)])
        return "just below two lines" in out.getvalue()

    def test_a_height_just_below_two_lines_is_reported(self):
        self.assertTrue(self.warned(38))
        self.assertTrue(self.warned("If(App.Width > 700, 38, 22)"))

    def test_one_line_two_lines_and_no_wrap_are_fine(self):
        self.assertEqual([self.warned(22), self.warned(39), self.warned(42), self.warned("If(App.Width > 700, 42, 22)"), self.warned(38, "=false")], [False] * 5)


@unittest.skipUnless(NODE, "needs Node")
class Behavior(unittest.TestCase):
    run_app = shared.Behavior.run_app

    def history(self, code):
        return self.run_app("ActivityHistory", """
            const rows = () => get('galTRows', 'Items'), names = () => rows().filter(r => r.Id === 0).map(r => r.Person);
            const ids = () => rows().filter(r => r.Id > 0).map(r => r.Id), at = id => rows().findIndex(r => r.Id === id);
            const tabs = () => get('galTTabs', 'Items').map(t => t.Group || 'Todo');
            const tab = name => press('btnTTab', row('galTTabs', tabs().indexOf(name)));
            """ + code)

    def test_groups_go_from_today_back_to_each_month(self):
        names, ids = self.history("return [names(), ids()];")
        self.assertIn(names[:2], (["Hoy", "Ayer"], ["Ayer", "Últimos 7 días"]))      # just after midnight, 20 minutes ago is yesterday
        self.assertIn("Últimos 7 días", names)
        self.assertGreaterEqual(len(names), 4)
        self.assertEqual(ids, [1, 2, 3, 4, 5, 6, 7, 8])

    def test_a_tab_leaves_its_kinds_and_only_one_is_marked(self):
        got = self.history("""const marked = () => tabs().filter((t, i) => get('recTTab', 'Visible', row('galTTabs', i)));
            const before = marked(); tab('Plan'); return [tabs(), before, marked(), ids()];""")
        self.assertEqual(got, [["Todo", "Notas", "Plan", "Archivos", "Gestión"], ["Todo"], ["Plan"], [1, 5, 7]])

    def test_a_group_folds_and_opens(self):
        got = self.history("""const g = rows().findIndex(r => r.Id === 0 && r.Person === 'Últimos 7 días');
            const all = ids().length; press('btnTPart', row('galTRows', g)); const folded = ids(); press('btnTPart', row('galTRows', g));
            return [all, folded.includes(4), names().length > 0, ids().length];""")
        self.assertEqual(got, [8, False, True, 8])

    def test_only_a_long_text_opens(self):
        got = self.history("""app.width = 500; const can = id => get('btnTChange', 'Visible', row('galTRows', at(id)));
            const open = [can(1), can(2)]; press('btnTChange', row('galTRows', at(2)));
            const shown = get('conTRead', 'Visible'), text = get('lblTReadText', 'Text'); press('btnTReadClose');
            return [open, shown, text.endsWith('otra pantalla.'), get('conTRead', 'Visible')];""")
        self.assertEqual(got, [[False, True], True, True, False])

    def test_the_button_adds_a_page(self):
        got = self.history(f"""app.vars.varTMost = 3; app.memo.clear(); const few = ids().length, shown = get('btnTMore', 'Visible');
            press('btnTMore'); return [few, shown, ids().length, get('btnTMore', 'Visible')];""")
        self.assertEqual(got, [3, True, 8, False])
        self.assertEqual(activity.PAGE, 15)


if __name__ == "__main__":
    unittest.main()
