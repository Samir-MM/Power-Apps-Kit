"""The HTML preview: the page it writes and the engine that runs the app (the engine tests need Node)."""
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from spec_app import CORE, app_spec, run, spec_file  # noqa: E402
import preview  # noqa: E402

NODE = shutil.which("node")


def engine(code, data=None):
    """What code returns, with App and parse at hand and the app in data."""
    script = (f"const {{ App, parse, str }} = require({json.dumps(str(CORE / 'build/preview.js'))});"
              "const data = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
              f"console.log(JSON.stringify((() => {{ {code} }})() ?? null));")
    done = subprocess.run([NODE, "-e", script], input=json.dumps(data), capture_output=True, text=True)
    if done.returncode:
        raise AssertionError(done.stderr[-2000:])
    return json.loads(done.stdout)


class Page(unittest.TestCase):
    def test_preview_writes_only_the_page(self):
        with tempfile.TemporaryDirectory() as folder:
            path = spec_file(folder)
            code, out = run("preview", path)
            self.assertEqual(code, 0, out)
            self.assertEqual({p.relative_to(folder).as_posix() for p in Path(folder).rglob("*") if p.is_file()},
                             {"taller.app.yaml", "design/preview.html"})
            page = (Path(folder) / "design/preview.html").read_text(encoding="utf-8")
        self.assertNotIn("http://", page.replace("http://www.w3.org", ""))
        data = page.split('id="app">')[1].split("</script>")[0]
        self.assertEqual(json.loads(data)["roles"], {"Lector": "Consulta", "Editor": "Técnico", "Admin": "Jefatura"})

    def test_a_list_of_controls_is_refused(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stderr(io.StringIO()) as err:
            path = Path(folder) / "x.pa.yaml"
            path.write_text("Screens:\n", encoding="utf-8")
            self.assertEqual(preview.main([str(path)]), 1)
        self.assertIn("no Screens: block", err.getvalue())


@unittest.skipUnless(NODE, "needs Node")
class Formulas(unittest.TestCase):
    CASES = {
        '="a" & 1 + 2': "a3",
        "=If(false, 1, true, 2, 3)": 2,
        '=Switch("b", "a", 1, "b", 2, 9)': 2,
        "=Coalesce(Blank(), \"\", 5)": 5,
        "=With({a: 2}, a * 3)": 6,
        "=Sum(Filter([1, 2, 3], Value > 1), Value)": 5,
        "=CountRows(ForAll([1, 2] As one, one.Value))": 2,
        '=Concat(Sort([3, 1, 2], Value, SortOrder.Descending), Value, "-")': "3-2-1",
        '=IfError(1 / 0, "error")': "error",
        '=Text(1234.5, "#,##0.00")': "1,234.50",
        '=Text(0.61, "0%")': "1%",
        '=Text(414, "0.##", "en-US")': "414.",
        '=Text(414.5, "0.##", "en-US")': "414.5",
        '=Text(Date(2026, 1, 5), "dd/mm/yyyy")': "05/01/2026",
        "=RoundUp(7 / 5, 0)": 2,
        '=LookUp([{ID: 1, N: "x"}], ID = 1).N': "x",
        '="B" in "abc"': True,
        '="B" exactin "abc"': False,
        "=DateDiff(Date(2026, 1, 1), Date(2026, 3, 1))": 59,
    }

    def test_power_fx_gives_the_known_result(self):
        app = {"local": False, "lang": "es", "formulas": "", "start": "", "screens": [{"name": "scr1A", "props": {}, "children": []}]}
        got = engine("const app = new App(data.app); return data.cases.map(f => { try { return app.eval(parse(f), app.context()); }"
                     " catch (e) { return 'FAILED ' + e.message; } });", {"app": app, "cases": list(self.CASES)})
        for (formula, expected), value in zip(self.CASES.items(), got):
            with self.subTest(formula):
                self.assertEqual(value, expected)

    def test_layout_shares_the_space_like_an_auto_layout_container(self):
        def box(name, props, *children, type="GroupContainer", variant="AutoLayout"):
            return dict(name=name, type=type, variant=variant, props=props, children=list(children))
        row = box("conRow", {"Width": "=Parent.Width", "Height": "=100", "LayoutDirection": "=LayoutDirection.Horizontal", "LayoutGap": "=10",
                             "PaddingLeft": "=20", "PaddingRight": "=20", "LayoutAlignItems": "=LayoutAlignItems.Stretch"},
                  box("conA", {"Width": "=100", "FillPortions": "=0"}), box("conHidden", {"Width": "=300", "FillPortions": "=0", "Visible": "=false"}),
                  box("conB", {"FillPortions": "=1"}))
        app = {"local": False, "lang": "es", "formulas": "", "start": "", "screens": [{"name": "scr1A", "props": {}, "children": [row]}]}
        got = engine("const app = new App(data); return ['conA', 'conB'].map(n => ['X', 'Width', 'Height'].map(p => app.get(app.nodes.get(n), [], p)));", app)
        self.assertEqual(got, [[20, 100, 100], [130, 1366 - 150, 100]])

    def test_a_formula_it_cannot_run_is_listed_and_the_rest_works(self):
        app = {"local": True, "lang": "es", "formulas": "good = 1;;\nbad = Unknown(1; 2);;\nlast = good + 1;;", "start": "Set(varA; last)",
               "screens": [{"name": "scr1A", "props": {"OnVisible": "=Set(varB, bad)"}, "children": []}]}
        got = engine("const app = new App(data); return [app.vars.varA, [...app.issues]];", app)
        self.assertEqual(got[0], 2)
        self.assertEqual([where for where, _ in got[1]], ["scr1A.OnVisible"])
        self.assertIn("Unknown()", got[1][0][1])


@unittest.skipUnless(NODE, "needs Node")
class WholeApp(unittest.TestCase):
    """The generated app, used the way a person would."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        app = app_spec.Spec(spec_file(folder.name))
        path, _ = app_spec.write(app, Path(folder.name))
        cls.app = preview.read_app(path)

    def play(self, steps):
        return engine("""const notes = [], app = new App(data, { notify: (text, kind) => notes.push(kind) });
            const screen = part => [...app.screens.keys()].find(n => n.endsWith(part));
            const press = (name, rows = []) => app.run(app.nodes.get(name), rows, "OnSelect");""" + steps, self.app)

    def test_every_control_of_every_screen_and_width_has_a_size_and_no_formula_fails(self):
        bad = self.play("""const bad = [];
            for (const width of [390, 820, 1366]) for (const [name, screen] of app.screens) {
              app.width = width; app.open(name);
              const walk = (nodes, rows) => nodes.forEach(node => {
                if (!app.shown(node, rows)) return;
                for (const p of Object.keys(node.props)) if (!/^On|^ItemDisplay/.test(p)) app.get(node, rows, p);
                for (const p of ["X", "Y", "Width", "Height"]) if (!Number.isFinite(Number(app.get(node, rows, p)))) bad.push([node.name, p]);
                if (node.type === "Gallery") (app.get(node, rows, "Items") || []).forEach((item, index) => walk(node.children, [...rows, { gallery: node, item, index }]));
                else walk(node.children, rows);
              });
              walk(screen.children, []);
            }
            return [bad, [...app.issues]];""")
        self.assertEqual(bad, [[], []])

    def test_create_validates_then_saves(self):
        got = self.play("""app.open(screen("MachineForm")); press("btnMachineFormSave"); const before = app.vars.colEquipos.length;
            app.state.set("txtMachineFormMachineFieldCodigo", "EQ-9"); press("btnMachineFormSave");
            return [before, app.vars.colEquipos.length, app.vars.colEquipos.at(-1).ID, app.vars.colToasts.map(t => t.Kind)];""")
        self.assertEqual(got, [2, 3, 21, ["success"]])

    def test_a_toast_goes_after_its_five_seconds_and_an_error_waits(self):
        got = self.play("""const RealDate = Date; let ahead = 0;
            globalThis.Date = class extends RealDate { constructor(...a) { super(...(a.length ? a : [RealDate.now() + ahead])); } static now() { return RealDate.now() + ahead; } };
            app.open(screen("MachineForm")); app.state.set("txtMachineFormMachineFieldCodigo", "EQ-9"); press("btnMachineFormSave");
            app.vars.colToasts.push({ ...app.vars.colToasts[0], Id: 99, Kind: "error" });
            const timer = [...app.nodes.values()].find(n => n.type === "Timer"), kinds = () => app.vars.colToasts.map(t => t.Kind), out = [];
            for (const ms of [4000, 2000]) { ahead += ms; app.run(timer, [], "OnTimerEnd"); out.push(kinds()); }
            globalThis.Date = RealDate;
            return [out, [...app.issues]];""")
        self.assertEqual(got, [[["success", "error"], ["error"]], []])

    def test_the_role_changes_what_can_be_done(self):
        got = self.play("""return ["Admin", "Lector"].map(role => { app.restart(role); app.open(screen("MachineList"));
            for (let n = app.nodes.get("btnMachineListNew"); n; n = n.parent) if (!app.shown(n, [])) return false;
            return true; });""")
        self.assertEqual(got, [True, False])


if __name__ == "__main__":
    unittest.main()
