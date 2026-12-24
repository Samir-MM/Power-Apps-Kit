"""The drawings of the empty states and the shared heights."""
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"))
import kit_paths  # noqa: E402,F401
import app_kit as kit  # noqa: E402
import label_width  # noqa: E402
import sizes  # noqa: E402
import validate  # noqa: E402
import yaml  # noqa: E402


def drawn(formula, palette):
    """The SVG that a formula of kit.art writes with one theme."""
    joined = re.sub(r'" & varTheme\.Hex\.(\w+) & "', lambda m: palette[m[1]].strip('"'), formula)
    return re.search(r'EncodeUrl\("(.*)"\)$', joined)[1]


class Illustrations(unittest.TestCase):
    def test_every_case_is_a_valid_drawing_in_both_modes(self):
        for case in kit.ART:
            for palette in (kit.LIGHT_PALETTE, kit.DARK_PALETTE):
                with self.subTest(case, surface=palette["surface"]):
                    svg = drawn(kit.art(case), kit.theme_mode(palette)["Hex"])
                    ET.fromstring(svg)
                    self.assertNotIn("&", svg)
                    self.assertIn(palette["danger" if case == "error" else "primary"], svg)
                    self.assertIn(f"fill='{palette['surface']}'", svg)

    def test_two_cases_share_one_control(self):
        node = kit.illustration("imgNone", ("IsEmpty(colOrders)", "first", "search"))
        image = node["props"]["Image"]
        self.assertTrue(image.startswith("=If(IsEmpty(colOrders), "))
        self.assertIn(kit.art("first"), image)
        self.assertIn(kit.art("search"), image)
        self.assertEqual(node["props"]["AccessibleLabel"], '=""')

    def test_an_unknown_case_is_refused(self):
        with self.assertRaisesRegex(ValueError, "search"):
            kit.art("nothing")


class Density(unittest.TestCase):
    def test_controls_are_compact_and_the_text_keeps_its_size(self):
        height = lambda node: node["props"]["Height"]
        self.assertEqual(height(kit.button("btnGo", "Go", "false")), "=36")
        self.assertEqual(height(kit.icon_button("Go", "Plus", "Go", "false")), "=36")
        self.assertEqual(height(kit.text_input("txtName", '""', "", "Name")), "=40")
        self.assertEqual(height(kit.date_input("dteDay", "Today()", "Day")), "=40")
        text = kit.theme_mode(kit.LIGHT_PALETTE)["Text"]
        self.assertEqual([text[k]["Size"] for k in ("Title", "Body", "Label", "Caption")], [26, 14, 14, 12])


class ButtonRoom(unittest.TestCase):
    def test_a_narrow_button_grows_and_a_wide_one_stays(self):
        wide = lambda node: float(node["props"]["Width"][1:])
        need = label_width.width("Agregar contacto")
        self.assertGreaterEqual(wide(kit.button("btnGo", "Agregar contacto", "false", w=80)), need + 40)
        self.assertGreaterEqual(wide(kit.icon_button("Go", "Plus", "Agregar contacto", "false", w=80)), need + 22 + 40)
        self.assertEqual(wide(kit.button("btnGo", "OK", "false", w=120)), 120)
        self.assertEqual(kit.button("btnGo", "OK", "false", w="Parent.Width")["props"]["Width"], "=Parent.Width")

    def test_icon_and_label_are_centered_together(self):
        for right in (False, True):
            con = kit.icon_button("Go", "Plus", "Filtros", "false", w=122, right=right)
            pad = con["children"][0]["props"]["PaddingLeft"]
            text = round(label_width.width("Filtros"))
            self.assertIn(f"(Self.Width {'-' if right else '+'} 22 - {text}) / 2", pad)

    def test_a_formula_uses_the_letters_of_its_longest_text(self):
        self.assertEqual(label_width.in_formula('="Say ""hi"""', 10.5), f"{label_width.width('Say \"hi\"'):.0f}")
        thin = label_width.in_formula('="Filtros" & varCount', 10.5)
        broad = label_width.in_formula('="MMMM" & varCount', 10.5)
        self.assertRegex(thin, r"^Len\(Self\.Text\) \* Self\.Size \* 0\.5\d$")
        self.assertRegex(broad, r"\* 1\.\d+$")

    def warnings(self, width, color="=Color.White", height=36):
        node = {"btnGo": {"Control": "Classic/Button@2.2.0", "Properties": {
            "Text": '="Agregar contacto"', "Color": color, "Size": "=10.5", "Align": "=Align.Center", "Width": f"={width}", "Height": f"={height}", "BorderThickness": "=1"}}}
        rep = validate.Report("fixture")
        validate.check_button_room(yaml.compose(yaml.safe_dump({"Screens": {"scrOne": {"Children": [node]}}})), rep)
        return rep.warnings

    def test_the_validator_warns_about_a_cramped_label(self):
        self.assertEqual(self.warnings(120), 1)
        self.assertEqual(self.warnings(150), 0)

    def test_the_validator_warns_about_a_button_of_another_height(self):
        for height, expected in ((30, 1), (32, 1), (36, 0), (44, 0), (46, 1)):
            self.assertEqual(self.warnings(160, height=height), expected, height)

    def test_the_components_read_the_shared_sizes(self):
        text = kit.theme_mode(kit.LIGHT_PALETTE)["Text"]
        self.assertEqual({name: text[name]["Size"] for name in sizes.TEXT}, sizes.TEXT)
        self.assertEqual((kit.CONTROL, kit.FIELD, kit.NAV), (sizes.CONTROL, sizes.FIELD, sizes.NAV))

    def test_a_button_its_container_stretches_is_not_measured(self):
        button = {"btnGo": {"Control": "Classic/Button@2.2.0", "Properties": {
            "Text": '="Agregar contacto"', "Size": "=10.5", "Align": "=Align.Center", "Width": "=100"}}}
        for align, expected in (("Stretch", 0), ("Start", 1)):
            card = {"conCard": {"Control": "GroupContainer@1.5.0", "Children": [button], "Properties": {
                "LayoutDirection": "=LayoutDirection.Vertical", "LayoutAlignItems": f"=LayoutAlignItems.{align}"}}}
            rep = validate.Report("fixture")
            validate.check_button_room(yaml.compose(yaml.safe_dump({"Screens": {"scrOne": {"Children": [card]}}})), rep)
            self.assertEqual(rep.warnings, expected, align)

    def test_the_hidden_label_of_an_icon_only_button_is_not_measured(self):
        self.assertEqual(self.warnings(30, "=RGBA(0,0,0,0)"), 0)
        self.assertEqual(self.warnings(30, "=varTheme.Color.Transparent"), 0)


if __name__ == "__main__":
    unittest.main()
