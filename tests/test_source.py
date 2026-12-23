"""The app over SharePoint lists: its files, and its writes run against lists held in memory (needs Node)."""
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from spec_app import CORE, app_spec, run, spec_file  # noqa: E402
import preview  # noqa: E402
import tpl_source  # noqa: E402

NODE = shutil.which("node")
# Runs the generated app with lists instead of a connection, then the steps of a test.
HARNESS = """
const { App } = require(process.argv[2]);
const input = JSON.parse(require("fs").readFileSync(0, "utf8"));
const notes = [], lists = input.lists;
class Connected extends App {
  restart() { this.lists = this.lists || structuredClone(lists); super.restart(); }
  name(name, c) { return !c.scope.some(r => name in r) && !(name in this.vars) && this.lists[name] ? this.vars[name] = this.lists[name] : super.name(name, c); }
}
const app = new Connected(input.app, { notify: (text, kind) => notes.push([kind, text]) });
const screen = part => [...app.screens.keys()].find(n => n.endsWith(part));
const press = name => app.run(app.nodes.get(name), [], "OnSelect");
const type = (name, value) => app.state.set(name, value);
const out = eval(input.steps);
for (const t of app.vars.colToasts || []) notes.push([t.Kind, t.Title]);
console.log(JSON.stringify({ out, notes, issues: [...app.issues] }));
"""


class Formulas(unittest.TestCase):
    def test_without_a_source_nothing_names_a_list(self):
        for made in (tpl_source.create("colX", "rec"), tpl_source.update("colX", "row", "rec"), tpl_source.remove("colX", "varId")):
            self.assertNotIn("Defaults(", made)
            self.assertIn("colX", made)

    def test_a_source_refuses_a_size_beyond_its_pages(self):
        with self.assertRaises(ValueError):
            tpl_source.Source("Equipos", tpl_source.LARGEST + 1)


class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        path = spec_file(cls.folder, ("    title: Codigo\n", "    title: Codigo\n    size: 2000\n"),
                         ("    title: Folio\n", "    title: Folio\n    sharepoint: RevisionesTaller\n"))
        cls.code, cls.out = run("sharepoint", path)
        cls.docs = cls.folder / "docs"
        cls.guide = (cls.docs / "connect-sharepoint.md").read_text(encoding="utf-8")
        cls.script = (cls.docs / "sharepoint/create-lists.ps1").read_text(encoding="utf-8-sig")

    def test_the_connected_app_passes_strict_validation(self):
        self.assertEqual(self.code, 0, self.out)
        start = (self.folder / "output/sharepoint/Taller.OnStart.txt").read_text(encoding="utf-8")
        for name in ("Usuarios", "Pantallas", "Equipos", "RevisionesTaller"):
            self.assertRegex(start, rf"ShowColumns\((?:Filter\()?{name};")
        self.assertNotIn("Demo only", start)
        self.assertNotIn("ana@example.com", start)

    def test_only_the_large_list_is_read_in_pages(self):
        start = (self.folder / "output/sharepoint/Taller.OnStart.txt").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"Filter\((\w+); NumeroFila", start)), {"Equipos"})

    def test_a_list_comes_after_the_one_it_points_to(self):
        names = re.findall(r"^## (.+)$", self.guide, re.M)[-4:]
        self.assertEqual(names, ["Usuarios", "Pantallas", "Equipos", "RevisionesTaller"])

    def test_csv_rows_point_to_the_position_of_their_parent(self):
        with (self.docs / "sharepoint/RevisionesTaller.csv").open(encoding="utf-8-sig") as file:
            self.assertEqual(list(csv.DictReader(file)), [{"Folio": "R-1", "EquipoID": "2", "Conforme": "Sí"}])

    def test_the_script_only_creates(self):
        self.assertLess(self.script.index("throw"), self.script.index("New-PnPList"))
        self.assertNotRegex(self.script, r"Remove-PnP|-Force|Set-PnPList\b")
        self.assertIn("$ids['Equipos:20']", self.script)
        samples = self.script.index("if ($WithSamples)")
        self.assertGreater(self.script.index("'EQ-1'"), samples)
        self.assertLess(self.script.index("'Equipos'; 'Descripcion'"), samples)

    def test_a_field_name_sharepoint_owns_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = spec_file(folder, ("      Notas: {type: long}", "      Created: {type: long}"))
            self.assertEqual(app_spec.Spec(path).problems, [])
            self.assertIn("rename the field", app_spec.Spec(path, sharepoint=True).problems[0][2])


@unittest.skipUnless(NODE, "needs Node")
class Writes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        app = app_spec.Spec(spec_file(folder.name, ("    title: Codigo\n", "    title: Codigo\n    size: 2000\n")), sharepoint=True)
        assert not app.problems, app.problems
        path, _ = app_spec.write(app, cls.folder)
        cls.app = preview.read_app(path)

    def play(self, steps, machines=3):
        rows = [dict(ID=i, Codigo=f"EQ-{i}", Estado="Activo", Encargado=None, Compra=None, Horas=1, Notas=None, NumeroFila=i)
                for i in range(1, machines + 1)]
        rows[-1]["NumeroFila"] = None       # added by hand in SharePoint
        lists = dict(Equipos=rows, Revisiones=[], Pantallas=[dict(ID=1, Pantalla="Equipos", Descripcion="", RolMinimo="Lector", Fijo=False)],
                     Usuarios=[dict(ID=1, Nombre="Persona de prueba", Correo="tester@example.com", Area="Planta", Rol="Admin", Activo=True, Color="#0F766E")])
        script = HARNESS.replace("process.argv[2]", json.dumps(str(CORE / "build/preview.js")))
        done = subprocess.run([NODE, "-e", script],
                              input=json.dumps(dict(app=self.app, lists=lists, steps=steps)), capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        result = json.loads(done.stdout)
        self.assertEqual(result["issues"], [])
        return result

    def test_every_page_of_a_large_list_is_read_once(self):
        got = self.play("[app.vars.varLoaded, app.vars.colEquipos.length, new Set(app.vars.colEquipos.map(r => r.ID)).size]", 1203)
        self.assertEqual(got["out"], [True, 1203, 1203])

    FORM = """app.open(screen("MachineForm")); %s press("btnMachineFormSave");
        ({ list: app.vars.Equipos, local: app.vars.colEquipos })"""

    def test_a_new_record_takes_the_id_of_the_list(self):
        got = self.play(self.FORM % 'type("txtMachineFormMachineFieldCodigo", "EQ-77");')
        saved, local = got["out"]["list"][-1], got["out"]["local"][-1]
        self.assertEqual((saved["ID"], saved["Codigo"], saved["Estado"], saved["NumeroFila"]), (4, "EQ-77", "Activo", 4))
        self.assertEqual((local["ID"], local["Codigo"]), (4, "EQ-77"))
        self.assertEqual(got["notes"][0][0], "success")

    def test_an_invalid_record_reaches_neither(self):
        got = self.play(self.FORM % "")
        self.assertEqual((len(got["out"]["list"]), len(got["out"]["local"])), (3, 3))

    DELETE = """app.vars.varMachineId = 2; app.open(screen("MachineDetail")); %s
        press("btnMachineDetailAskConfirm"); ({ list: app.vars.Equipos.map(r => r.ID), local: app.vars.colEquipos.map(r => r.ID).sort() })"""

    def test_a_delete_leaves_both(self):
        got = self.play(self.DELETE % "")
        self.assertEqual(got["out"], {"list": [1, 3], "local": [1, 3]})
        self.assertEqual(got["notes"][0][0], "success")

    def test_a_refused_delete_keeps_the_record_and_says_so(self):
        got = self.play(self.DELETE % 'const keep = app.vars.Equipos; Object.defineProperty(app.vars, "Equipos", { get: () => keep, set() {} });')
        self.assertEqual(got["out"], {"list": [1, 2, 3], "local": [1, 2, 3]})
        self.assertEqual([kind for kind, _ in got["notes"]], ["error"])


if __name__ == "__main__":
    unittest.main()
