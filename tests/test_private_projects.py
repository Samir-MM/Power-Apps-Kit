"""The skill is shared, the projects are private: no shipped file names an app somebody built with it."""
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = {".py", ".md", ".js", ".json", ".yaml", ".yml", ".html", ".txt"}
# "(Some App, 2026-01-31)": who had the problem. A fact says what Studio did, with a date at most.
SOURCE = re.compile(r"\((?!(?:Studio|Sidebar|screenshot|templates check)\b)[A-Z][\w-]{2,}(?: [\w-]+)*, (?:Studio |Play mode )?20\d\d-\d\d-\d\d")


def shipped():
    listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "skills", "tests", "README.md", "README.en.md", "CHANGELOG.md"],
                            cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    return [ROOT / f for f in listed if Path(f).suffix in TEXT and (ROOT / f).is_file() and ROOT / f != Path(__file__).resolve()]


def local_projects():
    """Folder names in the private screens/ of whoever runs this; an archived one counts when it is not a plain word."""
    screens = ROOT / "screens"
    names = [p.name for p in screens.glob("*") if p.is_dir() and not p.name.startswith(("_", "."))]
    return names + [p.name for p in (screens / "_archive").glob("*") if p.is_dir() and "-" in p.name]


class PrivateProjects(unittest.TestCase):
    def test_no_shipped_file_names_a_local_project(self):
        names = local_projects()
        if not names:
            self.skipTest("no local projects")
        pattern = re.compile(r"\b(?:" + "|".join(re.escape(n).replace(r"\-", "[-_ ]") for n in names) + r")\b", re.I)
        found = [f"{f.relative_to(ROOT)}: {m.group()}" for f in shipped() for m in pattern.finditer(f.read_text(encoding="utf-8"))]
        self.assertEqual(found, [])

    def test_a_fact_does_not_say_whose_app_it_was(self):
        found = [f"{f.relative_to(ROOT)}: {m.group()}" for f in shipped() for m in SOURCE.finditer(f.read_text(encoding="utf-8"))]
        self.assertEqual(found, [])

    def test_the_pattern_catches_an_app_and_lets_studio_pass(self):
        for text in ("(Blue Harbor, 2026-01-31)", "(OrdersApp, Studio 2026-01-31)"):
            self.assertRegex(text, SOURCE)
        for text in ("(Studio 2026-01-31)", "(Studio, Play mode 2026-01-31)", "(2026-01-31)"):
            self.assertNotRegex(text, SOURCE)


if __name__ == "__main__":
    unittest.main()
