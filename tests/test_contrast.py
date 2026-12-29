"""Test the contrast pass with synthetic snippets and actual theme aliases."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import unittest
import yaml

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import contrast_check as contrast
import validate


class ContrastTests(unittest.TestCase):
    def inspect(self, controls, tokens=None):
        root = yaml.compose(yaml.safe_dump(controls))
        rep = validate.Report("fixture")
        rep.tokens = tokens or {}
        stream = StringIO()
        with redirect_stdout(stream):
            rep.run("Contrast", validate.check_contrast, root, validate.control_types(root), rep)
            rep.summary()
        return stream.getvalue()

    def button(self, **changes):
        props = dict(Text='="Open"', Color="=Color.Black", Fill="=Color.White")
        props.update(changes)
        return {"btnExample": {"Control": "Classic/Button", "Properties": props}}

    def test_text_without_color_is_reviewed_not_failed(self):
        # Studio paints a default text color the catalog does not record; it used to be measured as transparent
        label = [{"lblPlain": {"Control": "Label", "Properties": {"Text": '="One"'}}}]
        out = self.inspect(label)
        self.assertNotIn("contrast lblPlain", out)
        self.assertIn("unresolved backgrounds, formulas or images: inspect in Studio (1): lblPlain", out)
        clear = [{"lblClear": {"Control": "Label", "Properties": {"Text": '="One"', "Color": "=Color.Transparent"}}}]
        self.assertIn("contrast lblClear text normal", self.inspect(clear))

    def test_filled_buttons_ring_in_their_foreground(self):
        import shadcn
        for name in ("Button", "ButtonDestructive"):
            props = shadcn.component(name, "Ring" + name)[0]["props"]
            self.assertEqual(props["FocusedBorderColor"], props["Color"], name)
        self.assertEqual(shadcn.component("ButtonOutline", "RingOutline")[0]["props"]["FocusedBorderColor"],
                         "=RGBA(115, 115, 115, 1)")

    def test_active_icon_and_brand_tint(self):
        tokens = {"varTheme": {"Color": {"Primary": {"Base": "#0F766E"}}}}
        marker = {"rctTabIndicator": {"Control": "Rectangle", "Properties": {"Fill": "=Color.Black"}}}
        image = {"imgTab": {"Control": "Image", "Properties": {"Image": "<svg stroke='#FFFFFF'/>"}}}
        target = self.button(HoverFill="=RGBA(37,99,235,0.12)", PressedFill="=RGBA(15,118,110,0.16)",
                             HoverColor="=Color.Black", PressedColor="=Color.Black", Fill="=Color.Transparent")
        group = [{"conInboxTab": {"Control": "GroupContainer", "Children": [marker, image, target]}}]
        bad = self.inspect(group, tokens)
        self.assertIn("active icon must match", bad)
        self.assertIn("HoverFill must use a translucent primary tint", bad)
        image["imgTab"]["Properties"]["Image"] = "<svg stroke='#000000'/>"
        target["btnExample"]["Properties"]["HoverFill"] = "=RGBA(15,118,110,0.10)"
        good = self.inspect(group, tokens)
        self.assertNotIn("active icon must match", good)
        self.assertNotIn("must use a translucent primary tint", good)

    def test_admin_role_picker_is_not_a_navigation_destination(self):
        tokens = {"varTheme": {"Color": {"Primary": {"Base": "#0F766E"}}}}
        role = {"conUsersRoleAdmin": {"Control": "GroupContainer", "Children": [
            self.button(HoverFill="=RGBA(0,0,0,0.1)", PressedFill="=RGBA(0,0,0,0.2)")
        ]}}
        self.assertNotIn("translucent primary tint", self.inspect([role], tokens))
        header = {"conUsersTopBar": {"Control": "GroupContainer", "Children": [role]}}
        self.assertIn("translucent primary tint", self.inspect([header], tokens))

    def test_indicator_under_interaction_layer(self):
        marker = {"rctNavIndicator": {"Control": "Rectangle", "Properties": {"Fill": "=Color.Black"}}}
        result = self.inspect([marker, self.button(Fill="=Color.Transparent", HoverFill="=RGBA(255,255,255,0.9)")])
        self.assertIn("rctNavIndicator active navigation hover indicator", result)
        self.assertNotIn("rctNavIndicator active navigation indicator Light", result)

    def test_luminance_and_blending(self):
        self.assertEqual(contrast.ratio((0, 0, 0), contrast.WHITE), 21)
        gray = contrast.over((0, 0, 0, 0.5), contrast.WHITE)
        self.assertAlmostEqual(contrast.ratio(gray, contrast.WHITE), 3.97665, places=4)

    def test_hover_focus_pressed_and_disabled(self):
        text = self.inspect(
            [
                self.button(
                    HoverFill="=Color.Black",
                    PressedColor="=Color.White",
                    FocusedBorderColor="=Color.White",
                    DisabledColor="=Color.White",
                )
            ]
        )
        for state in ("hover", "pressed", "focus"):
            self.assertIn(state + " Light 1.00:1", text)
        self.assertIn("disabled state", text)
        self.assertIn("Contrast: FAIL", text)

    def test_selected_branch_only(self):
        log = self.inspect([self.button(Fill="=If(ThisItem.IsSelected,Color.Black,Color.White)")])
        self.assertIn("text selected Light", log)
        self.assertNotIn("text normal Light", log)

    def test_dark_inherited_background(self):
        light = {"Surface": "Color.White"}
        tokens = {"varThemes": {"Light": light, "Dark": {"Surface": "Color.Black"}}, "varTheme": light}
        controls = [
            {
                "conFrame": {
                    "Control": "GroupContainer",
                    "Properties": {"Fill": "=varTheme.Surface"},
                    "Children": [self.button(Fill="=Color.Transparent")],
                }
            }
        ]
        self.assertIn("text normal Dark 1.00:1", self.inspect(controls, tokens))

    def test_translucent_target_over_icon(self):
        controls = [
            {
                "conFrame": {
                    "Control": "GroupContainer",
                    "Variant": "ManualLayout",
                    "Properties": {"Fill": "=Color.White"},
                    "Children": [
                        {
                            "imgGlyph": {
                                "Control": "Image",
                                "Properties": {"Image": """="<svg stroke='#000000'/>" """},
                            }
                        },
                        self.button(
                            Text='=""',
                            Width="=Parent.Width",
                            Fill="=Color.Transparent",
                            HoverFill="=RGBA(255,255,255,0.8)",
                        ),
                    ],
                }
            }
        ]
        self.assertIn("icon under btnExample hover", self.inspect(controls))

    def test_a_drawing_with_theme_colors_is_not_a_single_ink(self):
        # its white glyph sits on its own badge, not on the page
        page = lambda svg: [{"conPage": {"Control": "GroupContainer", "Properties": {"Fill": "=Color.White"}, "Children": [
            {"imgNone": {"Control": "Image", "Properties": {"Image": svg}}}]}}]
        self.assertIn("contrast imgNone icon", self.inspect(page("<svg stroke='#FFFFFF'/>")))
        mixed = """="<svg><circle fill='" & varTheme.Hex.Primary & "'/><path stroke='#FFFFFF'/></svg>\""""
        self.assertNotIn("contrast imgNone icon", self.inspect(page(mixed)))

    def test_unknown_background_requires_review(self):
        self.assertIn("Contrast: REVIEW", self.inspect([self.button(Fill="=ThisItem.Fill")]))

    def test_indicator_against_container(self):
        controls = [
            {
                "conTab": {
                    "Control": "GroupContainer",
                    "Properties": {"Fill": '=ColorValue("#fafafa")'},
                    "Children": [self.button(Fill="=Color.Transparent", OnSelect="=false")],
                }
            }
        ]
        self.assertIn("active navigation indicator", self.inspect(controls))

    def test_no_visible_hover_change_is_reported(self):
        log = self.inspect([self.button(HoverFill="=Color.White", HoverColor="=Color.Black")])
        self.assertIn("hover 1.00:1", log)
        self.assertIn("check feedback", log)
