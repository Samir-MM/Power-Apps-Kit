"""Text from a spec or a command line never becomes code: PowerShell, Power Fx, Python or a path outside the project."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from spec_app import CORE, app_spec, run, spec_file  # noqa: E402
import preview  # noqa: E402
import spec_reader  # noqa: E402


class Spec(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())

    def test_a_line_break_in_a_name_stays_inside_the_script_comment(self):
        path = spec_file(self.folder, ("app: Taller\n", 'app: "Taller\\nWrite-Host PWNED\\n#"\n'),
                         ("    names: [equipo, equipos, m]\n", '    names: [equipo, "equipos\\nWrite-Host PWNED", m]\n'))
        code, out = run("sharepoint", path)
        self.assertEqual(code, 0, out)
        script = next(self.folder.rglob("create-lists.ps1")).read_text(encoding="utf-8-sig")
        self.assertFalse([line for line in script.splitlines() if line.lstrip().startswith("Write-Host PWNED")])

    def test_support_must_be_a_mail_address(self):
        app = app_spec.Spec(spec_file(self.folder))
        app.support = 'x@y.com" & Launch("https://example.com") & "'
        app.action("Ayuda")
        self.assertIn("is not a mail address", app.problems[-1][2])
        app.support = "soporte@example.com"
        self.assertTrue(app.action("Ayuda").startswith('Launch("mailto:soporte@example.com?subject=" & EncodeUrl('))

    def test_a_custom_screen_outside_the_project_does_not_run(self):
        marker = self.folder.parent / f"{self.folder.name}-ran"
        (self.folder.parent / f"{self.folder.name}.py").write_text(
            f"from pathlib import Path\nPath({str(marker)!r}).touch()\ndef f(app):\n    return {{'name': 'scrX'}}\n", encoding="utf-8")
        path = spec_file(self.folder, ("users:\n", f"custom:\n  - {{screen: scrX, python: '../{self.folder.name}.py:f'}}\nusers:\n"))
        problems = app_spec.Spec(path).problems
        self.assertFalse(marker.exists())
        self.assertTrue(any("outside" in message for _, _, message in problems), problems)

    def own_screen(self):
        """A spec with a screen of its own that leaves a file behind when its Python runs."""
        marker = self.folder / "ran.txt"
        (self.folder / "own.py").write_text(
            "from pathlib import Path\nimport app_kit as kit\nimport pa_build as pb\n"
            f"Path({str(marker)!r}).touch()\n\n\ndef own(app):\n"
            "    title = kit.V('conRoot', [kit.T('lblTitle', 'Propia', 'Title'), kit.T('lblRoles', str(len(app.roles)), 'Body')],\n"
            "                  x=0, y=0, w='Parent.Width', h='Parent.Height', pad=(24, 24, 24, 24))\n"
            "    return pb.screen('scrOwn', [title], fill='=varTheme.Color.Background', subject='Own')\n", encoding="utf-8")
        return marker, spec_file(self.folder, ("users:\n", "custom:\n  - {screen: scrOwn, python: 'own.py:own'}\nusers:\n"))

    def test_the_python_of_a_project_never_runs_without_permission(self):
        for command in ("check", "summary", "preview", "build", "sharepoint"):
            with self.subTest(command):
                marker, path = self.own_screen()
                code, out = run(command, path)
                self.assertEqual(code, 1, out)
                self.assertFalse(marker.exists())
                self.assertRegex(out, r"taller\.app\.yaml:\d+: custom\[1\]: own\.py is Python code .* add --allow-custom")
                self.assertIn("1 problem; nothing was written", out)
                self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ["own.py", "taller.app.yaml"])

    def test_with_permission_the_screen_joins_the_app(self):
        for command in ("check", "summary", "preview", "build", "sharepoint"):
            with self.subTest(command):
                marker, path = self.own_screen()
                code, out = run(command, path, "--allow-custom")
                self.assertEqual(code, 0, out)
                self.assertTrue(marker.exists())
                marker.unlink()
        built = [p.read_text(encoding="utf-8") for p in self.folder.rglob("*.pa.yaml")]
        self.assertEqual(len(built), 2)
        self.assertTrue(all("Own:" in text for text in built))

    def test_permission_does_not_open_the_rest_of_the_disk(self):
        (self.folder.parent / f"{self.folder.name}.py").write_text("raise SystemExit('ran')\n", encoding="utf-8")
        path = spec_file(self.folder, ("users:\n", f"custom:\n  - {{screen: scrX, python: '../{self.folder.name}.py:f'}}\nusers:\n"))
        problems = app_spec.Spec(path, allow_custom=True).problems
        self.assertTrue(any("outside" in message for _, _, message in problems), problems)

    def test_a_logo_outside_the_project_is_refused(self):
        path = spec_file(self.folder, ('  light: {primary: "#0F766E"}\n', '  light: {primary: "#0F766E"}\n  logo: ../../../etc/hostname\n'))
        self.assertTrue(any("outside" in message for _, _, message in app_spec.Spec(path).problems))

    def test_news_that_is_not_a_list_is_a_problem(self):
        path = spec_file(self.folder, ("users:\n", "news: hola\nusers:\n"))
        self.assertTrue(any(where == "news" for _, where, _ in app_spec.Spec(path).problems))

    def test_a_name_without_ascii_letters_still_names_the_files(self):
        self.assertEqual(app_spec.ascii_name("应用") or "App", "App")


class Reader(unittest.TestCase):
    def test_a_bad_quoted_key_is_a_problem_not_a_crash(self):
        _, problems = spec_reader.read('"\\q": 1\n')
        self.assertTrue(problems)


class Preview(unittest.TestCase):
    def test_only_a_pa_yaml_file_has_a_preview(self):
        with self.assertRaises(ValueError):
            preview.read_app(Path(tempfile.mkdtemp()) / "App.yaml")

    def test_the_app_data_cannot_close_its_script(self):
        page = preview.page(dict(title="<!--<script></script>", screens=[]))
        data = page.split('id="app">')[1].split("</script>")[0]
        self.assertNotIn("<", data)


if __name__ == "__main__":
    unittest.main()
