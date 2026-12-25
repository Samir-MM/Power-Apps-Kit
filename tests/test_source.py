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
from format_fx import format_fx  # noqa: E402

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
    COLUMNS = (("Nombre", "text"), ("EquipoID", "record"), ("Activo", "bool"), ("Compra", "date"))

    def table(self, **options):
        return tpl_source.Table("colPiezas", tpl_source.Source("Piezas", **options), self.COLUMNS, "Pieza", (("CambiarEstado", "Activo"),))

    def test_the_functions_of_a_table(self):
        made = {name: code for name, (_, code) in self.table().functions().items()}
        self.assertEqual(list(made), ["CargarPiezas", "GuardarPieza", "CambiarEstado", "EliminarPieza"])
        self.assertTrue(made["GuardarPieza"].startswith(
            "GuardarPieza(idRegistro: Number, nombre: Text, equipoID: Number, activo: Boolean, compra: Date): Boolean = {"))
        for name, code in made.items():
            self.assertIn("Piezas", re.sub("colPiezas|" + name, "", code))
            self.assertEqual(format_fx(format_fx(code)), format_fx(code))

    def test_only_the_sample_list_numbers_its_rows(self):
        number = "ID: Coalesce(idRegistro, Max(Piezas, ID) + 1)"
        self.assertIn(number, self.table(sample=True).functions()["GuardarPieza"][1])
        self.assertNotIn(number, self.table().functions()["GuardarPieza"][1])

    def test_a_call_gives_the_columns_in_order(self):
        values = {"Compra": "d", "Activo": "true", "Nombre": '"x"', "EquipoID": "7"}
        self.assertEqual(self.table().save("varId", values), 'GuardarPieza(varId, "x", 7, true, d)')
        with self.assertRaises(ValueError):
            self.table().change("CambiarOtro", "varId", "1")

    def test_columns_that_give_the_same_parameter_are_refused(self):
        table = tpl_source.Table("colX", tpl_source.Source("X"), (("Año", "text"), ("Ano", "text")), "X")
        with self.assertRaises(ValueError):
            table.functions()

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
        start = (self.folder / "output/sharepoint/Taller.Formulas.txt").read_text(encoding="utf-8")
        for name in ("Usuarios", "Pantallas", "Equipos", "RevisionesTaller"):
            self.assertRegex(start, rf"ShowColumns\(\s*Filter\(\s*{name};|ForAll\(\s*{name} As fila;")
        start += (self.folder / "output/sharepoint/Taller.OnStart.txt").read_text(encoding="utf-8")
        self.assertNotIn("Demo only", start)
        self.assertNotIn("ana@example.com", start)

    def test_only_the_large_list_is_read_in_pages(self):
        start = (self.folder / "output/sharepoint/Taller.Formulas.txt").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"Filter\(\s*(\w+);\s*NumeroFila", start)), {"Equipos"})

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


@unittest.skipUnless(NODE, "needs Node")
class ConnectedByHand(unittest.TestCase):
    """What a maker does in Studio with the sample app: the steps written at the top of App.Formulas, and nothing else."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        app = app_spec.Spec(spec_file(folder.name))
        assert not app.problems, app.problems
        path, _ = app_spec.write(app, Path(folder.name))
        cls.app = preview.read_app(path)

    def play(self, steps, connect=True):
        app = dict(self.app)
        if connect:
            app["start"], removed = re.subn(r"// =+ DATOS DE EJEMPLO.*?(?=// =+ CARGA)", "", app["start"], flags=re.S)
            self.assertEqual(removed, 1)
            app["formulas"], removed = re.subn(r"\n *// Solo para los datos de ejemplo[^\n]*\n[^\n]*", "", app["formulas"])
            self.assertEqual(removed, 3)       # Usuarios, Equipos and Revisiones
        lists = dict(Equipos=[dict(ID=5, Codigo="EQ-5", Estado="Activo", Encargado=None, Compra=None, Horas=1, Notas=None)], Revisiones=[],
                     Pantallas=[dict(ID=1, Pantalla="Equipos", Descripcion="", RolMinimo="Lector", Fijo=False)],
                     Usuarios=[dict(ID=1, Nombre="Persona de prueba", Correo="tester@example.com", Area="Planta", Rol="Admin", Activo=True, Color="#0F766E"),
                               dict(ID=4, Nombre="Ana Soto", Correo="ana@example.com", Area="Planta", Rol="Lector", Activo=True, Color="#0F766E")])
        script = HARNESS.replace("process.argv[2]", json.dumps(str(CORE / "build/preview.js")))
        done = subprocess.run([NODE, "-e", script], input=json.dumps(dict(app=app, lists=lists if connect else {}, steps=steps)),
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        result = json.loads(done.stdout)
        self.assertEqual(result["issues"], [])
        return result

    BOTH = "({ list: app.vars.Usuarios, local: app.vars.colUsuarios })"
    ADD = """app.open(screen("Users")); press("btnUsersNew"); type("txtUsersName", "Eva Paz"); type("txtUsersMail", "Eva@example.com");
        press("btnUsersSave"); """

    def test_the_steps_are_at_the_top_of_the_formulas(self):
        head = self.app["formulas"][:900]
        self.assertIn("Usuarios, Pantallas, Equipos, Revisiones", head)
        self.assertIn("Agrégate en la lista Usuarios", head)

    def test_a_person_is_added_to_the_list(self):
        for connect in (True, False):
            with self.subTest(connect=connect):
                got = self.play(self.ADD + self.BOTH, connect)
                for rows in got["out"].values():
                    self.assertEqual((rows[-1]["Nombre"], rows[-1]["Correo"], rows[-1]["Activo"]), ("Eva Paz", "eva@example.com", True))
                    self.assertEqual(rows[-1]["ID"], max(row["ID"] for row in rows))
                self.assertEqual([kind for kind, _ in got["notes"]], ["success"])

    def test_a_person_is_edited_and_deactivated_in_the_list(self):
        got = self.play("""app.open(screen("Users")); app.vars.varEditingUser = app.vars.colUsuarios[1]; app.vars.varUserOpen = true;
            type("txtUsersName", "Ana Soto Ruiz"); press("btnUsersSave");
            app.vars.varUserToDisable = app.vars.colUsuarios[1]; press("btnUsersOffConfirm"); """ + self.BOTH)
        for rows in got["out"].values():
            self.assertEqual([(row["ID"], row["Nombre"], row["Activo"]) for row in rows],
                             [(1, "Persona de prueba", True), (4, "Ana Soto Ruiz", False)])

    def test_the_notice_says_why_the_list_refused(self):
        got = self.play("""app.open(screen("Users")); app.vars.varEditingUser = app.vars.colUsuarios[1]; app.vars.varUserOpen = true;
            app.vars.Usuarios = app.vars.Usuarios.slice(0, 1); press("btnUsersSave");
            [app.vars.colToasts.at(-1).Kind, app.vars.colToasts.at(-1).Detail, app.vars.varUserOpen]""")
        self.assertEqual(got["out"], ["error", "El registro ya no existe en la lista.", True])


if __name__ == "__main__":
    unittest.main()
