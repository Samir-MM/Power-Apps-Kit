"""People are shown as initials in their own color, never as profile photos."""
import contextlib
import io
import sys
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import validate  # noqa: E402
import app_kit  # noqa: E402


def warnings_of(text):
    rep = validate.Report("t.pa.yaml")
    with contextlib.redirect_stdout(io.StringIO()):
        validate.check_profile_photos(text, rep)
    return rep.warnings


class Avatars(unittest.TestCase):
    def test_profile_photos_are_flagged(self):
        for source in ("Image: =User().Image", 'Image: ="https://i.pravatar.cc/96?img=3"',
                       "Control: ModernAvatar@1.1.2", "Control: ModernAvatarGroup@1.0.0"):
            with self.subTest(source=source):
                self.assertEqual(warnings_of(source), 1)

    def test_initials_badge_passes(self):
        self.assertEqual(warnings_of("Text: =varMe.FullName"), 0)

    def test_avatar_uses_the_stored_color_with_a_name_fallback(self):
        node = app_kit.avatar("Row", "ThisItem.Nombre", 36, 13, "ThisItem.Color")
        props = node["props"]
        self.assertIn("Coalesce(ThisItem.Color,", props["Fill"])
        self.assertIn("ColorFade", props["Color"])
        self.assertNotIn("First(", props["Text"])  # runs once per gallery row otherwise
        self.assertEqual(props["AccessibleLabel"], "=ThisItem.Nombre")

    def test_random_color_skips_the_current_one(self):
        fx = app_kit.random_avatar_color("varUsColor")
        self.assertIn("Hex <> curColor", fx)
        self.assertIn("RandBetween(1, CountRows(colorPool))", fx)

    def test_palette_lists_every_color(self):
        table = app_kit.avatar_palette()
        self.assertTrue(all(c in table for c in app_kit.AVATAR_COLORS))


if __name__ == "__main__":
    unittest.main()
