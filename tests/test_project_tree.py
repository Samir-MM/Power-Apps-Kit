"""The folder of an app: what may be written in screens/, what the validator refuses and the command that creates it."""
import contextlib
import io
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from spec_app import CORE, run, spec_file  # noqa: E402
import pa_build as pb  # noqa: E402
import preview  # noqa: E402
import project_tree  # noqa: E402
import validate  # noqa: E402

STRUCTURE = CORE.parents[1] / "references/project-structure.md"


def screens():
    root = pb.auto("conDemoRoot", [pb.line("lblDemoTitle", "Hola", 18)], "V", x=0, y=0, w="Parent.Width", h="Parent.Height",
                   align="Stretch")
    return [pb.screen("scrDemo", [root])]


class Workspace(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def files(self):
        return sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file())

    def app(self, source="python"):
        project = project_tree.new("Demo", self.root, source)
        (project / project_tree.SOURCES[source]).write_text("# source\n")
        (project / "output").mkdir()
        pb.write_screens(screens(), project / "output/Demo.pa.yaml")
        return project

    def problems(self, project):
        return list(project_tree.check_project(project))

    def put(self, path, text="x"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path


class Create(Workspace):
    def test_new_creates_a_folder_named_after_the_app(self):
        project = project_tree.new("Catálogo de Líneas", self.root)
        self.assertEqual(project, self.root / "screens/catalogo-de-lineas")
        self.assertIn("# Catálogo de Líneas", (project / "README.md").read_text(encoding="utf-8"))
        self.assertIn("src/app.spec.yaml", (project / "README.md").read_text(encoding="utf-8"))
        self.assertTrue((project / "src").is_dir())

    def test_new_from_inside_screens_does_not_nest(self):
        self.assertEqual(project_tree.new("Demo", self.root / "screens"), self.root / "screens/demo")

    def test_an_existing_app_is_never_overwritten(self):
        readme = project_tree.new("Demo", self.root) / "README.md"
        readme.write_text("mine")
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(project_tree.main(["new", "demo", "--root", str(self.root)]), 1)
        self.assertIn("already exists", err.getvalue())
        self.assertEqual(readme.read_text(), "mine")

    def test_new_from_inside_an_app_does_not_nest(self):
        inside = project_tree.new("Demo", self.root)
        self.assertEqual(project_tree.new("Otra", inside / "src"), self.root / "screens/otra")

    def test_new_refuses_a_workspace_it_could_not_control(self):
        with self.assertRaises(project_tree.TreeError):
            project_tree.new("Demo", self.root / "src")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_a_name_without_letters_is_refused(self):
        with self.assertRaises(project_tree.TreeError):
            project_tree.new("¡!", self.root)


class Write(Workspace):
    def refused(self, path, write):
        with self.assertRaises(project_tree.TreeError) as error:
            write(path)
        self.assertEqual(list(self.root.rglob("*")), [], "nothing is written")
        return str(error.exception)

    def test_every_yaml_writer_refuses_a_path_outside_the_tree(self):
        writers = {
            "write_app": lambda p: pb.write_app(screens(), p, "Set(varX, 1)"),
            "write_screens": lambda p: pb.write_screens(screens(), p),
            "write_screen": lambda p: pb.write_screen("scrDemo", screens()[0]["children"], p),
        }
        for name, write in writers.items():
            with self.subTest(name):
                self.assertIn("loose", self.refused(self.root / "screens/Demo.pa.yaml", write))
                self.assertIn("output/", self.refused(self.root / "screens/demo/Demo.pa.yaml", write))
                self.assertIn("lowercase", self.refused(self.root / "screens/Mi App/output/Demo.pa.yaml", write))

    def test_preview_refuses_a_path_outside_the_tree(self):
        self.refused(self.root / "screens/demo/preview.html", lambda p: preview.write("missing.pa.yaml", p))

    def test_outside_screens_nothing_changes(self):
        for folder in ("anywhere", "screens/_archive/old", "web/src/screens/home"):
            path = self.root / folder / "Demo.pa.yaml"
            path.parent.mkdir(parents=True)
            pb.write_screens(screens(), path)
            self.assertEqual(sorted(p.name for p in path.parent.iterdir()), ["Demo.components.json", "Demo.pa.yaml"])
            self.assertIsNone(project_tree.check_file(path))

    def test_a_link_does_not_avoid_the_tree(self):
        (self.root / "real").mkdir()
        (self.root / "screens").symlink_to(self.root / "real", target_is_directory=True)
        self.assertIsNotNone(project_tree.locate(self.root / "screens/demo/x.txt"))
        other = self.root / "other/screens/demo"
        other.mkdir(parents=True)
        (self.root / "link").symlink_to(other, target_is_directory=True)
        with self.assertRaises(project_tree.TreeError):
            project_tree.check_write(self.root / "link/loose.html")

    def test_the_same_folder_in_other_letters_is_controlled(self):
        (self.root / "screens").mkdir()
        same = (self.root / "Screens").exists()     # a disk that ignores case, as in macOS and Windows
        self.assertEqual(project_tree.locate(self.root / "Screens/loose.pa.yaml") is not None, same)

    def test_a_trial_in_docs_is_written_without_a_record(self):
        path = self.root / "screens/demo/docs/trial.yaml"
        path.parent.mkdir(parents=True)
        pb.write_screens(screens(), path)
        self.assertFalse((path.parent / project_tree.SEAL).exists())

    def test_a_screens_folder_inside_an_app_is_part_of_it(self):
        self.assertEqual(project_tree.project_dir(self.root / "screens/demo/src/app/screens/list.py"), self.root / "screens/demo")


class Check(Workspace):
    def test_a_clean_app_has_no_findings(self):
        project = self.app()
        for file in ("src/app/kit.py", "assets/logo.png", "docs/sharepoint/Pedidos.csv", "validation/report.md",
                     "validation/tests/test_app.py", "validation/screenshots/home.png", "design/variations.html",
                     ".DS_Store", "src/__pycache__/x.pyc"):
            self.put(project / file)
        self.assertEqual(self.problems(project), [])

    def test_the_inventory_of_the_reference_has_its_place(self):
        project = self.app()
        self.put(project / "docs/inventory.yaml")
        self.assertEqual(self.problems(project), [])
        self.assertIn("    inventory.yaml ", project_tree.tree())
        self.put(project / "inventory.yaml")
        found = self.problems(project)
        self.assertEqual(len(found), 1, found)
        self.assertIn("inventory.yaml", found[0])

    def test_files_outside_the_tree_say_where_they_go(self):
        for file, home in (("logos/a.svg", "assets/"), ("notes.md", "docs/"), ("design/proposal.html", "docs/"),
                           ("Demo.pa.yaml", "output/"), ("demo.app.yaml", "src/app.spec.yaml"), ("validation/run.log", "validation/tests/")):
            with self.subTest(file):
                project = self.app()
                self.put(project / file)
                found = self.problems(project)
                self.assertEqual(len(found), 1, found)
                self.assertIn(file.rpartition("/")[2], found[0])
                self.assertIn(f"Goes in {home}", found[0])
                self.setUp()

    def test_captures_live_in_one_place(self):
        project = self.app()
        for folder in ("validation", "src/app", "docs"):
            self.put(project / folder / "shot.png")
        self.assertEqual(sum("validation/screenshots/" in m for m in self.problems(project)), 3)

    def test_an_app_has_exactly_one_original(self):
        project = self.app()
        self.put(project / project_tree.SPEC)
        self.assertIn("two originals", self.problems(project)[0])
        for source in project_tree.SOURCES.values():
            (project / source).unlink()
        self.assertIn("the original is missing", self.problems(project)[0])

    def test_a_folder_holds_one_app(self):
        project = self.app()
        pb.write_screens(screens(), project / "output/Other.pa.yaml")
        self.assertTrue(any("2 apps (Demo, Other)" in m for m in self.problems(project)))

    def test_a_manual_edit_of_the_output_is_noticed(self):
        project = self.app()
        path = project / "output/Demo.pa.yaml"
        text = path.read_text(encoding="utf-8")
        path.write_bytes(text.replace("\n", "\r\n").encode())       # line endings are not an edit
        self.assertEqual(self.problems(project), [])
        path.write_text(text.replace("Hola", "Chau"), encoding="utf-8")
        self.assertEqual(self.problems(project), ["output/Demo.pa.yaml was edited by hand: make the change in src/ and build again"])
        pb.write_screens(screens(), path)
        self.assertEqual(self.problems(project), [])
        path.unlink()
        self.assertIn("is missing: build again", self.problems(project)[0])

    def test_an_output_nobody_built_is_noticed(self):
        project = self.app()
        (project / "output" / project_tree.SEAL).unlink()
        self.assertTrue(all("no build record" in m for m in self.problems(project)))
        self.assertEqual(len(self.problems(project)), 2)

    def test_write_app_records_its_final_files(self):
        project = self.app()
        pb.write_app(screens(), project / "output/Demo.pa.yaml", "Set(varX, 1)", setup=False)     # renames the screens after writing them
        self.assertEqual(self.problems(project), [])

    def test_the_readme_is_required(self):
        project = self.app()
        (project / "README.md").unlink()
        self.assertIn("README.md is missing", self.problems(project)[0])

    def test_the_command_checks_every_app_and_what_is_loose(self):
        self.app()
        self.put(self.root / "screens/build.py")
        self.put(self.root / "screens/_archive/anything.txt")
        self.put(self.root / "screens/Mi App/README.md")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(project_tree.main(["check", str(self.root / "screens")]), 1)
        self.assertIn("loose in screens/: build.py", out.getvalue())
        self.assertIn("Mi App: 'Mi App' is not an app folder name", out.getvalue())
        self.assertNotIn("anything", out.getvalue())
        self.assertNotIn("demo:", out.getvalue())


    def test_the_command_finds_the_app_of_a_folder_inside_it(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(project_tree.main(["check", str(self.app() / "output")]), 0, out.getvalue())


class Validator(Workspace):
    def validate(self, *paths):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = validate.main(["--strict", *map(str, paths)])
        return code, out.getvalue()

    def test_strict_validation_covers_the_folder(self):
        path = self.app() / "output/Demo.pa.yaml"
        code, out = self.validate(path)
        self.assertEqual(code, 0, out)
        self.assertIn("Project: PASS", out)
        self.put(self.root / "screens/demo/shot.png")
        self.put(self.root / "screens/loose_build.py")
        code, out = self.validate(path)
        self.assertEqual(code, 1)
        self.assertIn("Project: FAIL", out)
        self.assertIn("shot.png", out)
        self.assertIn("loose_build.py", out)

    def test_a_missing_file_is_reported_not_a_crash(self):
        code, out = self.validate(self.root / "screens/demo/output/Demo.pa.yaml")
        self.assertEqual(code, 1)
        self.assertIn("cannot read file", out)

    def test_a_yaml_outside_screens_is_validated_as_before(self):
        path = self.root / "Demo.pa.yaml"
        pb.write_screens(screens(), path)
        self.put(self.root / "shot.png")
        code, out = self.validate(path)
        self.assertEqual(code, 0, out)
        self.assertNotIn("Project", out)


class Spec(Workspace):
    def spec(self, folder):
        folder.mkdir(parents=True, exist_ok=True)
        return spec_file(folder).replace(folder / "app.spec.yaml")

    def test_a_spec_in_src_builds_in_its_project(self):
        project = project_tree.new("Taller", self.root)
        path = self.spec(project / "src")
        for command in ("build", "preview", "sharepoint"):
            code, out = run(command, path)
            self.assertEqual(code, 0, out)
        self.assertEqual(self.problems(project), [])
        self.assertTrue((project / "design/preview.html").is_file())
        self.assertTrue((project / "output/Taller.pa.yaml").is_file())
        self.assertTrue((project / "output/sharepoint/Taller.pa.yaml").is_file())
        self.assertTrue((project / "docs/connect-sharepoint.md").is_file())
        self.assertEqual([p.name for p in (project / "src").iterdir()], ["app.spec.yaml"])

    def test_a_spec_in_another_place_of_the_project_is_refused(self):
        path = self.spec(self.root / "screens/taller")
        code, out = run("build", path)
        self.assertEqual(code, 1)
        self.assertIn("src/app.spec.yaml", out)
        self.assertEqual(self.files(), ["screens/taller/app.spec.yaml"])

    def test_a_spec_outside_screens_writes_beside_itself_also_in_src(self):
        path = self.spec(self.root / "repo/src")
        self.put(path.parent / "logo.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"/>')
        plain = path.read_text(encoding="utf-8")
        path.write_text(plain.replace("brand:\n", "brand:\n  logo: logo.svg\n"), encoding="utf-8")
        code, out = run("check", path)      # the logo is found beside the spec
        self.assertEqual(code, 0, out)
        path.write_text(plain, encoding="utf-8")
        code, out = run("build", path)
        self.assertEqual(code, 0, out)
        self.assertTrue((path.parent / "output/Taller.pa.yaml").is_file())

    def test_the_preview_of_the_connected_app_does_not_replace_the_approved_one(self):
        project = project_tree.new("Taller", self.root)
        path = self.spec(project / "src")
        for command in ("preview", "sharepoint"):
            self.assertEqual(run(command, path)[0], 0)
        approved = (project / "design/preview.html").read_bytes()
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(preview.main([str(project / "output/sharepoint/Taller.pa.yaml")]), 1)
        self.assertIn("--out", err.getvalue())
        self.assertEqual((project / "design/preview.html").read_bytes(), approved)

    def test_files_named_by_the_spec_start_at_the_project(self):
        project = project_tree.new("Taller", self.root)
        path = self.spec(project / "src")
        self.put(project / "assets/logo.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"/>')
        path.write_text(path.read_text(encoding="utf-8").replace("brand:\n", "brand:\n  logo: assets/logo.svg\n"), encoding="utf-8")
        code, out = run("check", path)
        self.assertEqual(code, 0, out)


class Documents(unittest.TestCase):
    def test_the_documented_tree_is_the_one_in_the_code(self):
        block = re.search(r"<!-- tree -->\n```text\n(.*?)\n```", STRUCTURE.read_text(encoding="utf-8"), re.S)
        self.assertEqual(block[1], project_tree.tree())

    def test_the_command_runs_on_its_own(self):
        done = subprocess.run([sys.executable, "-B", str(CORE / "build/project_tree.py"), "tree"], capture_output=True, text=True)
        self.assertEqual(done.stdout.strip(), project_tree.tree())


if __name__ == "__main__":
    unittest.main()
