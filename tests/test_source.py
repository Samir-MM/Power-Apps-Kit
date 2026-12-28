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
import validate  # noqa: E402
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

    def test_a_write_reads_its_row_once(self):
        made = {name: code for name, (_, code) in self.table().functions().items()}
        for name, reads in (("GuardarPieza", 1), ("CambiarEstado", 1), ("EliminarPieza", 2)):      # and once more to confirm the delete
            self.assertEqual(len(re.findall(r"LookUp\(Piezas\b", made[name])), reads, name)

    def test_both_sides_of_the_delete_have_one_type(self):
        """Seen in Studio: Remove gives a table and Set a boolean, and IfError refuses the pair."""
        self.assertIn("IfError(Remove(Piezas, filaActual), Set(varErrorDatos, FirstError.Message); Blank())",
                      self.table().functions()["EliminarPieza"][1])

    def test_the_validator_reports_a_delete_that_studio_rejects(self):
        with tempfile.TemporaryDirectory() as folder:
            code, out = run("build", spec_file(folder))
            self.assertEqual(code, 0, out)
            path = next(Path(folder).rglob("*.Formulas.txt"))
            fixed = path.read_text(encoding="utf-8")
            broken = re.sub(r"(Set\(varErrorDatos[;,] FirstError\.Message\));+\s*Blank\(\)(?=\s*\)\s*\)\s*\);)", r"\1", fixed)
            for text, wrong in ((fixed, False), (broken, True)):
                path.write_text(text, encoding="utf-8")
                done = subprocess.run([sys.executable, str(CORE / "validate/validate.py"), str(next(Path(folder).rglob("*.pa.yaml")))],
                                      capture_output=True, text=True, encoding="utf-8")
                self.assertEqual("EliminarEquipo: Studio rejects IfError(Remove" in done.stdout, wrong, done.stdout[-1500:])

    def test_the_last_action_of_each_side_gives_its_type(self):
        """Seen in Studio 2026-12-28: Remove, RemoveIf and UpdateIf are refused beside Set; Collect is accepted."""
        error = "Set(varErrorDatos, FirstError.Message)"
        cases = {"RemoveIf(Piezas, Area = zona)": True, "UpdateIf(Piezas, Area = zona, {Area: otra})": True,
                 "Set(varPaso, 1); RemoveIf(Piezas, Area = zona)": True, "Collect(Piezas, {Area: zona})": False,
                 "RemoveIf(Piezas, Area = zona); Collect(Piezas, {Area: zona})": False}
        with tempfile.TemporaryDirectory() as folder:
            code, out = run("build", spec_file(folder))
            self.assertEqual(code, 0, out)
            page = next(Path(folder).rglob("*.pa.yaml"))
            path = next(Path(folder).rglob("*.Formulas.txt"))
            original, text = path.read_text(encoding="utf-8"), page.read_text(encoding="utf-8")
            comma = original.rstrip().endswith(";;")
            for action, wrong in cases.items():
                for end, reported in (("", wrong), ("; Blank()", False)):
                    made = f"ProbarZona(zona: Text, otra: Text): Boolean = {{ IfError({action}, {error}{end}); true }};"
                    if comma:
                        made = made.replace(";", ";;").replace(",", ";")
                    path.write_text(original.rstrip() + "\n" + made + "\n", encoding="utf-8")
                    report = validate.Report(str(page))
                    report.found = []
                    validate.check_startup(page, text, report, None, [])
                    self.assertEqual("ProbarZona: Studio rejects IfError" in str(report.found), reported, action + end)

    def test_who_reads_a_list(self):
        load = lambda *uses: tpl_source.Load(self.table()).only(*uses).gate
        self.assertIsNone(tpl_source.Load(self.table()).gate)
        self.assertEqual(load(), 'RolPermite("", "Lector")')
        self.assertEqual(load(("Piezas", "Editor"), ("", "Lector")), 'RolPermite("", "Lector")')
        self.assertEqual(load(("Piezas", "Editor"), ("Piezas", "Lector"), ("El \"taller\"", "Admin")),
                         'RolPermite("Piezas", "Lector") || RolPermite("El ""taller""", "Admin")')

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
        self.assertNotRegex(self.script, r"Remove-PnP|-Force|Set-PnPList\b(?! -Identity \$List -BreakRoleInheritance)|-RemoveRole|-ResetRoleInheritance")
        self.assertIn("$ids['Equipos:20']", self.script)
        samples = self.script.index("if ($WithSamples)")
        self.assertGreater(self.script.index("'EQ-1'"), samples)
        self.assertLess(self.script.index("'Equipos'; 'Descripcion'"), samples)

    def test_only_administrators_edit_the_lists_of_the_roles(self):
        self.assertEqual(re.findall(r"^Protect-List '(\w+)'", self.script, re.M), ["Usuarios", "Pantallas"])
        for name in ("Usuarios", "Pantallas"):      # after the list exists and before its rows
            self.assertLess(self.script.index(f"New-PnPList -Title '{name}'"), self.script.index(f"Protect-List '{name}'"))
            self.assertLess(self.script.index(f"Protect-List '{name}'"), self.script.index(f"\nAdd-Row '{name}'"))
        first = self.script.index("New-PnPList")
        for found in ("$owners = ", "$readers = ", "$admin = ", "Get-PnPRoleDefinition"):      # it fails before creating
            self.assertLess(self.script.index(found), first)
        body = self.script[self.script.index("function Protect-List"):self.script.index("$ids = ")]
        self.assertEqual(re.findall(r"-(Group|User) (\S+) -AddRole (\S+)", body),
                         [("Group", "$owners", "$full"), ("Group", "$group", "$read"), ("User", "$admin.LoginName", "$edit")])
        self.assertIn("Usuarios y Pantallas: solo las editan los administradores", self.guide)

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


@unittest.skipUnless(NODE, "needs Node")
class Reads(unittest.TestCase):
    """Which lists reach the browser of each person, and when."""

    ACCESS = ("  - {screen: Equipos, description: Inventario, role: Lector, opens: Machine}\n",
              "  - {screen: Equipos, description: Inventario, role: %s, opens: Machine}\n"
              "  - {screen: Revisiones, description: Control, role: %s, opens: Check}\n")
    # Every read of a list, in order: the harness gives the lists as variables, so they are counted at the source.
    WATCH = HARNESS.replace("const notes = []", "const reads = []; const notes = []").replace(
        "restart() { this.lists = this.lists || structuredClone(lists); super.restart(); }",
        "restart() { this.lists = this.lists || structuredClone(lists); super.restart(); }\n"
        "  eval(tree, c) { if (tree.k === 'call' && tree.name === 'ClearCollect' && /^col(?!Toasts)/.test(tree.args[0].name)) reads.push(tree.args[0].name.slice(3)); return super.eval(tree, c); }")

    @classmethod
    def setUpClass(cls):
        cls.apps = {}

    def app(self, machine, check, *changes):
        key = (machine, check, changes)
        if key not in self.apps:
            with tempfile.TemporaryDirectory() as folder:
                spec = app_spec.Spec(spec_file(folder, (self.ACCESS[0], self.ACCESS[1] % (machine, check)), *changes), sharepoint=True)
                assert not spec.problems, spec.problems
                path, _ = app_spec.write(spec, Path(folder))
                self.apps[key] = preview.read_app(path)
        return self.apps[key]

    def play(self, app, role, steps="reads", machines=1, active=True):
        lists = dict(Equipos=[dict(ID=i, Codigo=f"EQ-{i}", Estado="Activo", Encargado=None, Compra=None, Horas=1, Notas=None) for i in range(1, machines + 1)],
                     Revisiones=[dict(ID=1, Folio="R-1", EquipoID=1, Conforme=True)],
                     Pantallas=[dict(ID=i, Pantalla=name, Descripcion="", RolMinimo=rank, Fijo=False) for i, (name, rank) in enumerate(self.matrix.items(), 1)],
                     Usuarios=[dict(ID=1, Nombre="Persona de prueba", Correo="Tester@example.com ", Area="Planta", Rol=role, Activo=active, Color="#0F766E")])
        script = self.WATCH.replace("process.argv[2]", json.dumps(str(CORE / "build/preview.js")))
        done = subprocess.run([NODE, "-e", script], input=json.dumps(dict(app=app, lists=lists, steps=steps)), capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        result = json.loads(done.stdout)
        self.assertEqual(result["issues"], [])
        return result

    def roles(self, machine, check, *changes, **options):
        """{role: the lists it receives when the app opens}"""
        self.matrix = {"Equipos": machine, "Revisiones": check}
        app = self.app(machine, check, *changes)
        return {role: [name for name in self.play(app, role, **options)["out"] if name not in ("Usuarios", "Pantallas")]
                for role in ("Lector", "Editor", "Admin")}

    def test_each_role_receives_the_lists_of_its_screens(self):
        """Who opens the checks needs the machines for their titles, and who deletes a machine counts its checks."""
        both, parent = ["Equipos", "Revisiones"], ["Equipos"]
        self.assertEqual(self.roles("Admin", "Admin"), {"Lector": [], "Editor": [], "Admin": both})
        self.assertEqual(self.roles("Admin", "Editor"), {"Lector": [], "Editor": both, "Admin": both})
        self.assertEqual(self.roles("Lector", "Admin"), {"Lector": parent, "Editor": both, "Admin": both})      # Editor deletes machines
        self.assertEqual(self.roles("Lector", "Lector"), dict.fromkeys(("Lector", "Editor", "Admin"), both))

    def test_somebody_without_access_receives_nothing(self):
        for options in (dict(role="Nadie"), dict(role="Admin", active=False)):
            with self.subTest(options):
                self.matrix = {"Equipos": "Lector", "Revisiones": "Lector"}
                got = self.play(self.app("Lector", "Lector"), steps="[reads, app.vars.varLoaded]", **options)
                self.assertEqual(got["out"], [["Usuarios", "Pantallas"], True])

    def test_a_block_on_deleting_counts_rows_the_person_cannot_open(self):
        self.matrix = {"Equipos": "Lector", "Revisiones": "Admin"}
        got = self.play(self.app("Lector", "Admin"), "Editor", """app.vars.varMachineId = 1; app.open(screen("MachineDetail"));
            press("btnMachineDetailAskConfirm"); app.vars.Equipos.length""")
        self.assertEqual((got["out"], [kind for kind, _ in got["notes"]]), (1, ["error"]))

    def test_the_formulas_of_a_project_keep_their_lists(self):
        with tempfile.TemporaryDirectory() as folder:
            spec = app_spec.Spec(spec_file(folder, (self.ACCESS[0], self.ACCESS[1] % ("Admin", "Admin")),
                                           ("tagline:", 'formulas: {totalEquipos: "CountRows(colEquipos)"}\ntagline:')), sharepoint=True)
            self.assertEqual(spec.problems, [])
            self.assertIn('If(RolPermite("", "Lector"), CargarEquipos(), true)', spec.init.onstart)
            self.assertIn('If(RolPermite("Revisiones", "Lector") || RolPermite("Equipos", "Editor"), CargarRevisiones(), true)', spec.init.onstart)

    def test_a_list_is_read_again_only_after_a_while(self):
        self.matrix = {"Equipos": "Lector", "Revisiones": "Lector"}
        got = self.play(self.app("Lector", "Lector"), "Admin", """reads.length = 0; const enter = () => { app.open(screen("MachineList")); return reads.length; };
            const soon = enter(); app.vars.varLeidoEquipos = new Date(Date.now() - 3 * 60000); [soon, enter(), enter()]""")
        self.assertEqual(got["out"], [0, 1, 1])

    def test_a_list_at_the_row_limit_says_so(self):
        self.matrix = {"Equipos": "Lector", "Revisiones": "Lector"}
        app = self.app("Lector", "Lector")
        for rows, told in ((499, []), (500, [["warning", "Se muestran solo los primeros 500 registros"]])):
            with self.subTest(rows):
                got = self.play(app, "Lector", 'app.open(screen("MachineList")); 0', machines=rows)
                self.assertEqual(got["notes"], told)


if __name__ == "__main__":
    unittest.main()
