"""The Lucide icon library and the rule that every icon comes from it."""
import contextlib
import io
import subprocess
import sys
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import icons  # noqa: E402
import validate  # noqa: E402
import pa_build as pb  # noqa: E402
from svg_to_image import convert  # noqa: E402

HAND_MADE = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><path d='M3 6h18M8 6V4h8v2'/></svg>"


def library_errors(text):
    rep = validate.Report("t.pa.yaml")
    with contextlib.redirect_stdout(io.StringIO()) as out:
        validate.check_library_icons(text, rep)
    return rep.errors, out.getvalue()


class Library(unittest.TestCase):
    def test_every_lucide_icon_is_available_with_its_aliases(self):
        self.assertGreaterEqual(len(icons.names()), 2000)
        self.assertEqual(icons.resolve("trash-2"), "trash")
        self.assertIn("<path d='M3 6h18'/>", icons.svg("trash-2"))
        self.assertTrue((CORE / "library/icons/LICENSE").read_text().startswith("ISC License"))

    def test_unknown_name_suggests_close_icons(self):
        with self.assertRaises(KeyError) as err:
            icons.resolve("chevron")
        self.assertIn("chevron-down", str(err.exception))

    def test_search_uses_names_and_tags(self):
        self.assertEqual(icons.search("trash")[0], "trash")
        self.assertIn("trash", icons.search("garbage"))

    def test_recognizes_an_icon_whatever_its_color_and_stroke(self):
        svg = icons.svg("chevron-down", 1.5).replace("currentColor", "#737373")
        self.assertEqual(icons.match(svg), "chevron-down")
        self.assertIsNone(icons.match(HAND_MADE))

    def test_command_line_prints_an_image_control(self):
        out = subprocess.run([sys.executable, str(CORE / "library/icons/icons.py"), "image", "mail", "--name", "imgMail",
                              "--color", "#0F6CBD"], text=True, capture_output=True, check=True).stdout
        self.assertIn("- imgMail:", out)
        self.assertIn("stroke='#0F6CBD'", out)
        bad = subprocess.run([sys.executable, str(CORE / "library/icons/icons.py"), "svg", "nope-icon"],
                             text=True, capture_output=True)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("is not a Lucide icon", bad.stderr)


class ValidatorRule(unittest.TestCase):
    def test_hand_made_icon_is_an_error(self):
        count, out = library_errors("Image: " + convert(HAND_MADE, "#171717"))
        self.assertEqual(count, 1)
        self.assertIn("not a Lucide library icon", out)

    def test_library_icon_passes_with_literal_or_formula_color(self):
        self.assertEqual(library_errors("Image: " + convert(icons.svg("mail"), "#171717"))[0], 0)
        dynamic = "Image: =" + pb.svg_colored(icons.svg("mail"), 'If(varDarkMode, "#FAFAFA", "#0A0A0A")')
        self.assertEqual(library_errors(dynamic)[0], 0)

    def test_charts_and_illustrations_are_not_icons(self):
        chart = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 120'><path d='M0 0L300 120'/></svg>"
        self.assertEqual(library_errors("Image: " + convert(chart))[0], 0)

    def test_shared_kit_and_component_library_use_library_icons(self):
        import app_kit
        import shadcn
        for key, (svg, _) in app_kit.ICONS.items():
            if icons.is_icon_svg(svg):
                self.assertTrue(icons.match(svg), key)
        for name in shadcn.library:
            with self.subTest(name=name):
                self.assertEqual(library_errors(shadcn.emit(shadcn.component(name, "Sd" + name)))[0], 0)


if __name__ == "__main__":
    unittest.main()
