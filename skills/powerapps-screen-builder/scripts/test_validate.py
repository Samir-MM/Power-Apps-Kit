"""Tests for powerapps-yaml/scripts/validate.py.

Each failing case is a mistake that Studio really rejected during verification.
Run: python3 -m unittest scripts/test_validate.py
"""
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
VALIDATE = SKILLS / "powerapps-yaml/scripts/validate.py"
EVIDENCE = Path(__file__).resolve().parent / "evidence"


def run(yaml_text):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "screen.yaml"
        path.write_text(textwrap.dedent(yaml_text).lstrip())
        proc = subprocess.run([sys.executable, str(VALIDATE), str(path)], capture_output=True, text=True)
    return proc.returncode, proc.stdout


class FailingCases(unittest.TestCase):
    def assertError(self, yaml_text, needle):
        code, out = run(yaml_text)
        self.assertEqual(code, 1, out)
        self.assertIn(needle, out)

    def test_unknown_property(self):
        self.assertError("""
            - lblTitle:
                Control: ModernText@1.0.2
                Properties:
                  FontColor: =RGBA(0, 0, 0, 1)
            """, "has no property 'FontColor'")

    def test_invented_identifier(self):
        self.assertError("""
            - lblSize:
                Control: ModernText@1.0.2
                Properties:
                  Text: =App.ActiveScreenSize
            """, "App.ActiveScreenSize")

    def test_colon_space_on_one_line(self):
        self.assertError("""
            Screens:
              scrHome:
                Properties:
                  CopilotContext: ={ScreenName: Self.Name}
            """, "contains ': ' on one line")

    def test_hash_on_one_line(self):
        self.assertError("""
            - lblOrder:
                Control: ModernText@1.0.2
                Properties:
                  Text: ="Order #" & 1
            """, "' #'")

    def test_duplicate_key(self):
        self.assertError("""
            - lblTitle:
                Control: ModernText@1.0.2
                Properties:
                  Text: ="a"
                  Text: ="b"
            """, "duplicate key 'Text'")

    def test_duplicate_name(self):
        self.assertError("""
            - lblTitle:
                Control: ModernText@1.0.2
            - lblTitle:
                Control: ModernText@1.0.2
            """, "already used")

    def test_form_needs_layout(self):
        self.assertError("""
            - frmOrder:
                Control: Form@2.4.4
                Variant: Classic
            """, "needs the node key Layout")

    def test_invalid_enum_member(self):
        self.assertError("""
            - lblLive:
                Control: Label@2.5.1
                Properties:
                  Live: =Live.False
            """, "False is not a member of Live")

    def test_wrong_version(self):
        self.assertError("""
            - btnSave:
                Control: ModernButton@9.9.9
            """, "the verified version is")

    def test_unknown_control(self):
        self.assertError("""
            - xyzThing:
                Control: NotAControl@1.0.0
            """, "not in the verified catalog")

    def test_unknown_screen_property(self):
        self.assertError("""
            Screens:
              scrHome:
                Properties:
                  Visible: =true
            """, "has no property 'Visible'")


class WarningCases(unittest.TestCase):
    def test_unverified_form_datasource_warns(self):
        code, out = run("""
            - frmOrder:
                Control: Form@2.4.4
                Variant: Classic
                Layout: Vertical
                Properties:
                  DataSource: =Orders
            """)
        self.assertEqual(code, 0, out)
        self.assertIn("Form.DataSource is not verified", out)


class PassingCases(unittest.TestCase):
    def test_verified_screens_pass(self):
        for name in ("s1", "r1", "d7"):
            text = (EVIDENCE / f"{name}.sent.yaml").read_text()
            code, out = run(text)
            self.assertEqual(code, 0, f"{name}: {out}")

    def test_dotted_chart_keys_and_block_record_pass(self):
        code, out = run("""
            Screens:
              scrHome:
                Properties:
                  CopilotContext: |-
                    ={ScreenName: Self.Name}
                Children:
                  - chtSales:
                      Control: BarChart@2.4.0
                      Properties:
                        Items: =Table({Month: "Jan", Sales: 1})
                        Items.Labels: =Month
                        Items.Series1: =Sales
            """)
        self.assertEqual(code, 1, out)  # Items on one line holds ': ', which must be a block
        self.assertIn("'Items' contains ': '", out)
        self.assertNotIn("Items.Labels", out)


if __name__ == "__main__":
    unittest.main()
