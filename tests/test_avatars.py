"""People are shown as initials in their own color, never as profile photos."""
import contextlib
import io
import itertools
import math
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
        fx = app_kit.random_avatar_color("varUserColor")
        self.assertIn("Hex <> curColor", fx)
        self.assertIn("RandBetween(1, CountRows(colorPool))", fx)

    def test_palette_lists_every_color(self):
        table = app_kit.avatar_palette()
        self.assertTrue(all(c in table for c in app_kit.AVATAR_COLORS))

    def test_every_tint_looks_different_and_reads(self):
        """OKLab distance x 100 between the pastels people see, and 4.5:1 for the initials in both modes."""
        def fade(hex_, share):
            rgb = [int(hex_[i:i + 2], 16) for i in (1, 3, 5)]
            return [v + (255 - v) * share if share > 0 else v * (1 + share) for v in rgb]

        def linear(rgb):
            return [v / 3294.6 if v <= 10.31 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rgb]

        def oklab(rgb):
            r, g, b = linear(rgb)
            l, m, s = (x ** (1 / 3) for x in (0.4122 * r + 0.5363 * g + 0.0514 * b, 0.2119 * r + 0.6807 * g + 0.1074 * b,
                                             0.0883 * r + 0.2817 * g + 0.6300 * b))
            return (0.2105 * l + 0.7936 * m - 0.0041 * s, 1.9780 * l - 2.4286 * m + 0.4506 * s, 0.0259 * l + 0.7828 * m - 0.8087 * s)

        def contrast(a, b):
            low, high = sorted(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in (linear(a), linear(b)))
            return (high + 0.05) / (low + 0.05)

        colors, tint = app_kit.AVATAR_COLORS, app_kit.AVATAR_TINT
        self.assertGreaterEqual(len(set(colors)), 24)
        for one, other in itertools.combinations(colors, 2):
            self.assertGreater(100 * math.dist(oklab(fade(one, tint)), oklab(fade(other, tint))), 2.5, (one, other))
        for one in colors:
            self.assertGreater(contrast(fade(one, -0.3), fade(one, tint)), 4.5, one)
            self.assertGreater(contrast(fade(one, 0.75), fade(one, -0.55)), 4.5, one)


if __name__ == "__main__":
    unittest.main()
