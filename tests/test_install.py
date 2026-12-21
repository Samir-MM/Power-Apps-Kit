"""Exercise the public skill as a standalone installation."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

SKILLS = Path(__file__).resolve().parents[1] / "skills"
NAME = "powerapps-builder"


class Installation(unittest.TestCase):
    def test_single_entry_point(self):
        manifest = (SKILLS / NAME / "SKILL.md").read_text()
        self.assertEqual(yaml.safe_load(manifest.split("---", 2)[1])["name"], NAME)
        self.assertEqual(list(SKILLS.rglob("SKILL.md")), [SKILLS / NAME / "SKILL.md"])

    def test_isolated_build_and_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            skill = workspace / "installed skills" / NAME
            shutil.copytree(SKILLS / NAME, skill, ignore=shutil.ignore_patterns("__pycache__"))
            core = skill / "core/powerapps-yaml"
            self.assertTrue((core / "GUIDE.md").is_file())
            generate = """
import sys
from pathlib import Path
skill = Path(sys.argv[1])
sys.path[:0] = [str(skill / "scripts"), str(skill / "core/powerapps-yaml")]
import kit_paths  # noqa: E402,F401
from build_mock import Screen, build_mock
import app_kit
import pa_build as pb

preview = build_mock(Path.cwd() / "screens" / "demo", "compare", [Screen("A", "<p>One</p>"), Screen("B", "<p>Two</p>")],
                     title="Demo", css="")
assert preview.is_file()
title = pb.line("lblDemoTitle", "Café", 18)
root = pb.auto("conDemoRoot", [title], "V", x=0, y=0, w="Parent.Width", h="Parent.Height", align="Stretch")
pb.write_screen("scrDemo", [root], "demo.pa.yaml")
"""
            subprocess.run([sys.executable, "-B", "-c", generate, skill], cwd=workspace, check=True)
            result = subprocess.run(
                [sys.executable, "-B", core / "validate/validate.py", "--strict", "demo.pa.yaml"],
                cwd=workspace, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("0 error(s), 0 warning(s)", result.stdout)
