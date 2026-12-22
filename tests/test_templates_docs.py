"""references/templates.md: its example app builds and passes strict validation, and the skill routes to it."""
import contextlib
import io
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/powerapps-builder"
CORE = SKILL / "core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import app_kit  # noqa: E402
import templates  # noqa: E402
import validate  # noqa: E402

DOC = CORE / "references/templates.md"
WRITE = "pb.write_app("                  # the line of the example that writes the app


def doc():
    return DOC.read_text(encoding="utf-8")


def blocks():
    """The python blocks marked as runnable, by name: a comment <!-- run: name --> stands above each one."""
    return dict(re.findall(r"<!-- run: (\w+) -->\n```python\n(.*?)```", doc(), re.S))


class Example(unittest.TestCase):
    def build(self, script):
        """Run the script as the src/build_app.py of a new project and validate what it writes."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        source = Path(tmp.name) / "src/build_app.py"
        source.parent.mkdir()
        self.assertIn("<skill-root>", script)
        source.write_text(script.replace("<skill-root>", str(SKILL)), encoding="utf-8")
        run = subprocess.run([sys.executable, str(source)], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        built = list(Path(tmp.name).glob("output/*.pa.yaml"))
        self.assertEqual(len(built), 1)
        for suffix in (".Formulas.txt", ".OnStart.txt"):
            self.assertTrue(built[0].with_suffix("").with_suffix(suffix).is_file())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = validate.main(["--strict", str(built[0])])
        self.assertIn("0 error(s), 0 warning(s)", out.getvalue(),
                      "\n".join(x for x in out.getvalue().splitlines() if ": note:" not in x))
        self.assertFalse(code)
        return re.findall(r"^  (scr\w+):", built[0].read_text(encoding="utf-8"), re.M)

    def test_the_app_builds_and_passes_strict_validation(self):
        screens = self.build(blocks()["app"])
        self.assertEqual([re.sub(r"^scr\d+", "", s) for s in screens],
                         ["WelcomeSetup", "Welcome", "Users", "OrderList", "OrderDetail", "OrderForm"])

    def test_the_custom_screen_joins_the_same_app(self):
        app, custom = blocks()["app"], blocks()["custom"]
        self.assertEqual(app.count(WRITE), 1)
        before, after = app.split(WRITE)
        joined = before + custom + "\n" + WRITE + after.replace("screens,", "[*screens, summary],", 1)
        self.assertIn("Summary", "".join(self.build(joined)))

    def test_the_access_matrix_as_the_document_connects_it(self):
        rows = re.search(r"screens=\[dict\(Pantalla=.*?\)\]", doc())[0]
        rule = re.search(r'formulas=\{"opensOrders": .*?\}', doc())[0]
        app = blocks()["app"]
        for old, new in (("app_state, ", "app_state, screen_access, "), ("look, extra_field", f"look, {rows}, {rule}, extra_field"),
                         ('visible="hasAccess"', 'visible="opensOrders"'),
                         ("extra_field=SITES),\n    list", "extra_field=SITES, access_matrix=True),\n    list")):
            self.assertEqual(app.count(old), 1, old)
            app = app.replace(old, new)
        for name in ("list_screen(orders, ", "detail_screen(orders, ", "form_screen(orders, "):
            self.assertEqual(app.count(name), 1, name)
            app = app.replace(name, name + 'allowed="opensOrders", ')
        # The entry that creates a record asks for the matrix too, or it opens a form without permission.
        new = re.search(r'visible="(opensOrders && [^"]+)"', doc())
        self.assertIsNotNone(new, "the document gives the condition of a new record with the matrix")
        entry = f'dict(key="New", title="Nuevo", icon="plus", action=orders.open_new(), visible="{new[1]}"),'
        self.build(app.replace("nav = navigation([", "nav = navigation([" + entry, 1))


class Reference(unittest.TestCase):
    def test_it_is_short_and_names_every_public_function(self):
        text = doc()
        self.assertLessEqual(len(text.splitlines()), 150)
        for name in templates.__all__:
            self.assertRegex(text, rf"\b{name}\b")

    def test_it_says_when_a_dialog_does_not_fit_and_that_related_lists_follow_the_matrix(self):
        line = {x.split("**")[1]: x for x in doc().splitlines() if x.startswith("- **")}
        self.assertRegex(line["Related rows"], r'four.*`form="screen"`.*300 controls')
        self.assertRegex(line["Access matrix"], r"`allowed` of the list, detail and form.*`related`")
        self.assertRegex(line["Entity"], r"sample.*`ID`")

    def test_it_lists_the_layouts_of_every_template(self):
        rows = {m[1]: m[2] for m in re.finditer(r"^\| `(\w+)` \|(.*)$", doc(), re.M)}
        self.assertEqual(set(templates.TEMPLATES), set(rows))
        for line in templates._index():
            name, layouts = re.match(r"(\w+)\s+(\w+(?:, \w+)*)", line).groups()
            for layout in layouts.split(", "):
                with self.subTest(template=name, layout=layout):
                    self.assertIn(f"`{layout}`", rows[name])


    def test_the_icons_it_offers_exist_in_the_color_it_says(self):
        line = next(x for x in doc().splitlines() if x.startswith("- **Icons**"))
        tinted, white = re.search(r"tinted, (.*?); white, for a primary button, (.*?)\. The rest", line).groups()
        for names, color in ((tinted, "PrimaryText"), (white, "White")):
            keys = re.findall(r"`(\w+)`", names)
            self.assertGreaterEqual(len(keys), 4)
            self.assertEqual({app_kit.ICONS[key][1] for key in keys}, {color})


class Routing(unittest.TestCase):
    def test_every_entry_point_leads_to_the_reference(self):
        for path in (SKILL / "SKILL.md", CORE / "GUIDE.md", SKILL / "references/flow-a-build.md",
                     SKILL / "references/project-structure.md"):
            with self.subTest(path.name):
                text = path.read_text(encoding="utf-8")
                self.assertIn("references/templates.md", text)
        guide = (CORE / "GUIDE.md").read_text(encoding="utf-8")
        self.assertNotIn("Keep radius 8", guide)


if __name__ == "__main__":
    unittest.main()
