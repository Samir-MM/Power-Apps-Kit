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
