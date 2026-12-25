"""The app spec: its reader, its messages and the app it builds."""
import re
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
from spec_app import CORE, SPEC, app_spec, run, spec_file  # noqa: E402
import spec_reader  # noqa: E402

DOC = CORE / "references/app-spec.md"


def plain(node):
    value = node.value
    if isinstance(value, dict):
        return {key: plain(item) for key, item in value.items()}
    return [plain(item) for item in value] if isinstance(value, list) else value


class Reader(unittest.TestCase):
    def test_it_reads_what_yaml_reads(self):
        for name, text in {"spec": SPEC, "guide": example()}.items():
            with self.subTest(name):
                tree, problems = spec_reader.read(text)
                self.assertEqual(problems, [])
                self.assertEqual(plain(tree), trimmed(yaml.load(text, Loader=yaml.BaseLoader)))

    def test_a_repeated_key_is_a_problem_with_its_line(self):
        _, problems = spec_reader.read("app: One\ntagline: x\napp: Two\n")
        self.assertEqual([line for line, _ in problems], [3])


def trimmed(value):
    """Without the line break YAML leaves at the end of a block text."""
    if isinstance(value, dict):
        return {key: trimmed(item) for key, item in value.items()}
    return [trimmed(item) for item in value] if isinstance(value, list) else value.rstrip("\n")


def example():
    return re.search(r"```yaml\n(app:.*?)```", DOC.read_text(encoding="utf-8"), re.S)[1]


class Spec(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_the_example_of_the_guide_builds_clean(self):
        path = spec_file(self.folder, text=example())
        code, out = run("build", path)
        self.assertEqual(code, 0, out)

    def test_the_size_of_a_record_decides_between_dialog_and_screen(self):
        def screens(*changes):
            app = app_spec.Spec(spec_file(self.folder, *changes))
            self.assertEqual(app.problems, [])
            return {re.sub(r"^scr\d*", "", s["name"]) for s in app.screens}
        # A machine has related checks, so its detail is a screen; nothing else needs one.
        short = {"Welcome", "Users", "MachineList", "MachineDetail", "CheckList"}
        machine = ("    delete: Editor\n    form: page\n", "    delete: Editor\n")
        check = ("    form: page\n    detail: {layout: single}\n", "")
        self.assertEqual(screens(machine, check), short)
        self.assertEqual(screens(machine), short | {"CheckForm", "CheckDetail"})      # the user asked for screens
        many = "".join(f"      Dato{i}: {{type: text}}\n" for i in range(12))
        self.assertEqual(screens(machine, check, ("      Conforme: {type: bool}\n", "      Conforme: {type: bool}\n" + many)),
                         short | {"CheckForm", "CheckDetail"})

    def test_a_record_with_related_rows_cannot_open_in_a_dialog(self):
        path = spec_file(self.folder, ("    title: Codigo\n", "    title: Codigo\n    detail: {layout: modal}\n"))
        code, out = run("build", path)
        self.assertNotEqual(code, 0)
        self.assertIn("Machine has related rows (Revisiones)", out)

    def test_build_writes_the_app_and_its_two_startup_files(self):
        code, _ = run("build", spec_file(self.folder), "--out", self.folder / "made")
        self.assertEqual(code, 0)
        names = {p.name for p in (self.folder / "made").iterdir()}
        self.assertLessEqual({"Taller.pa.yaml", "Taller.Formulas.txt", "Taller.OnStart.txt"}, names)
        app = yaml.safe_load((self.folder / "made/Taller.pa.yaml").read_text(encoding="utf-8"))
        self.assertEqual([re.sub(r"\d", "", name) for name in app["Screens"]],
                         ["scrWelcomeSetup", "scrWelcome", "scrUsers", "scrMachineList", "scrMachineDetail", "scrMachineForm",
                          "scrCheckList", "scrCheckDetail", "scrCheckForm"])

    def test_the_setup_screen_connects_sharepoint_with_the_list_of_users(self):
        for language, heads in (("es", ("borra los datos de ejemplo", "agrega tu lista de SharePoint", "cambia Usuarios por",
                                        "borra la línea del ID", "Haz lo mismo con")),
                                ("en", ("delete the sample data", "add your SharePoint list", "change Usuarios to",
                                        "delete the ID line", "Do the same with"))):
            with self.subTest(language):
                out = self.folder / f"connect-{language}"
                code, said = run("build", spec_file(self.folder, ("app: Taller\n", f"app: Taller\nlanguage: {language}\n")),
                                 "--out", out)
                self.assertEqual(code, 0, said)
                text = (out / "Taller.pa.yaml").read_text(encoding="utf-8")
                setup = text[:text.index("scr1Welcome:")]
                places = [setup.index(head) for head in heads]
                self.assertEqual(places, sorted(places))
                for line in ("- Rol: fila.Rol", "+ Rol: fila.Rol.Value", "- Rol: rol"):
                    self.assertIn(f'"{line}"', setup)
                self.assertIn("Sí o no: Activo" if language == "es" else "Yes or no: Activo", setup)
                self.assertIn("vuelve a abrir la app" if language == "es" else "reopen the app", setup)
                self.assertIn("- ID: Coalesce(…)", setup)
                # The name of the maker's list, where the app reads, saves and deletes.
                mark, own = (";", "TuLista") if language == "es" else (",", "YourList")
                for use in ("ForAll({} As fila", "Patch({}"):
                    self.assertIn("- " + use.format("Usuarios") + mark, setup)
                    self.assertIn("+ " + use.format(own) + mark, setup)
                self.assertIn("+ Rol: {Value: rol}", setup)
                self.assertIn("Pantallas, Equipos, Revisiones", setup)
                # The functions of each list go together, under its name.
                formulas = (out / "Taller.Formulas.txt").read_text(encoding="utf-8")
                title = "LISTA" if language == "es" else "LIST"
                parts = formulas.split(f"// ---------- {title}: ")[1:]
                self.assertEqual([part.split()[0] for part in parts], ["Usuarios", "Pantallas", "Equipos", "Revisiones"])
                for function in ("CargarEquipos(", "GuardarEquipo(", "EliminarEquipo("):
                    self.assertIn("\n" + function, parts[2])

    def test_the_language_of_the_app_reaches_its_setup_screen(self):
        for language, words in ((None, "Copiar Formulas"), ("es", "Copiar Formulas"), ("en", "Copy Formulas")):
            with self.subTest(language):
                change = [("app: Taller\n", f"app: Taller\nlanguage: {language}\n")] if language else []
                out = self.folder / f"made-{language}"
                code, said = run("build", spec_file(self.folder, *change), "--out", out)
                self.assertEqual(code, 0, said)
                self.assertIn(f'Text: ="{words}"', (out / "Taller.pa.yaml").read_text(encoding="utf-8"))
        code, said = run("check", spec_file(self.folder, ("app: Taller\n", "app: Taller\nlanguage: fr\n")))
        self.assertEqual(code, 1)
        self.assertIn("'fr' is not valid", said)

    def test_the_decimals_of_studio_decide_the_separators_of_the_code(self):
        for language, decimals, comma in (("es", None, True), ("es", "point", False), ("en", None, False), ("en", "comma", True)):
            with self.subTest(language=language, decimals=decimals):
                keys = f"app: Taller\nlanguage: {language}\n" + (f"decimals: {decimals}\n" if decimals else "")
                out = self.folder / f"made-{language}-{decimals}"
                code, said = run("build", spec_file(self.folder, ("app: Taller\n", keys)), "--out", out)
                self.assertEqual(code, 0, said)
                self.assertEqual((out / "Taller.Formulas.txt").read_text(encoding="utf-8").rstrip().endswith(";;"), comma)
        code, said = run("check", spec_file(self.folder, ("app: Taller\n", "app: Taller\ndecimals: dot\n")))
        self.assertEqual(code, 1)
        self.assertIn("'dot' is not valid", said)

    def test_every_mistake_is_reported_at_once_with_its_line_and_nothing_is_written(self):
        path = spec_file(self.folder, ("icon: wrench", "icon: wrnch"), ("{type: person}", "{type: persona}"),
                         ("title: Folio", "title: Folios"), ("| EQ-2 | sí", "| EQ-9 | sí"))
        code, out = run("build", path)
        self.assertEqual(code, 1)
        lines = path.read_text(encoding="utf-8").splitlines()
        reported = [lines[int(m) - 1] for m in re.findall(r"app\.yaml:(\d+):", out)]
        for wrong in ("wrnch", "persona", "title: Folios"):
            self.assertTrue(any(wrong in line for line in reported), (wrong, out))
        self.assertIn("nothing was written", out)
        self.assertEqual(list(self.folder.iterdir()), [path])

    def test_check_and_summary_write_nothing(self):
        path = spec_file(self.folder)
        for command in ("check", "summary"):
            code, out = run(command, path)
            self.assertEqual(code, 0, out)
        for word in ("Taller", "Equipos", "Código", "Técnico"):
            self.assertIn(word, out)
        self.assertEqual(list(self.folder.iterdir()), [path])

    def test_the_welcome_takes_no_menu_and_every_section_needs_a_way_in(self):
        with tempfile.TemporaryDirectory() as folder:
            for change, message in (
                    (("  layout: centered\n", "  layout: centered\n  entries: []\n"), "Write the destinations in nav"),
                    (("  - {title: Revisiones, icon: clipboard-check, open: Check}\n", ""), None),
                    (("  - {title: Equipos, icon: wrench, open: Machine}\n", ""), "nothing opens Machine"),
                    (("  - {title: Usuarios, icon: users, open: users}\n", ""), "nothing opens the users screen"),
                    (("icon: wrench", "icon: wrenchx"), "is not a Lucide icon")):
                with self.subTest(change[0]):
                    code, out = run("check", spec_file(folder, change))
                    self.assertEqual(code, 1 if message else 0, out)
                    self.assertIn(message or "no problems", out)

    def test_without_nav_or_access_the_app_still_has_both(self):
        start, end = SPEC.index("nav:"), SPEC.index("users:\n")
        text = SPEC[:start] + SPEC[end:]
        start, end = text.index("access:"), text.index("entities:")
        with tempfile.TemporaryDirectory() as folder:
            app = app_spec.Spec(spec_file(folder, text=text[:start] + text[end:]))
            self.assertEqual(app.problems, [])
            self.assertEqual([item["title"] for item in app.nav], ["Equipos", "Revisiones", "Usuarios"])
            self.assertEqual([row["Pantalla"] for row in app.matrix], ["Bienvenida", "Equipos", "Revisiones", "Usuarios"])
            page = next(s for s in app.screens if s["name"] == "scrUsers")
            names = {n["name"] for root in page["children"] for n in app_spec.tpl_base.walk(root)}
            self.assertLessEqual({"galUsers", "galAccess", "conHead"}, names)

    def test_a_size_no_list_screen_can_read_is_refused(self):
        for size in ("9000", "0", "2.5"):
            with self.subTest(size):
                app = app_spec.Spec(spec_file(self.folder, ("    title: Codigo\n", f"    title: Codigo\n    size: {size}\n")))
                self.assertIn("whole number from 1 to 5000", app.problems[0][2])


if __name__ == "__main__":
    unittest.main()
