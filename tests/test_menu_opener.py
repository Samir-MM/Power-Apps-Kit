"""The button that shows a side menu sits at the left, where the menu opens."""
import contextlib
import io
import sys
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import validate  # noqa: E402

GROUP, BUTTON = "GroupContainer@1.5.0", "Classic/Button@2.2.0"
OPEN = "=If(App.Width >= 1024, Set(varHidden, false), Set(varOpen, true))"


def node(name, control=GROUP, variant=None, children=(), **props):
    return {name: {"Control": control, **({"Variant": variant} if variant else {}), "Properties": props, "Children": list(children)}}


def burger(action=OPEN, **props):
    return node("conBurger", variant="ManualLayout", FillPortions="=0", children=[node("btnBurger", BUTTON, OnSelect=action)], **props)


def title(portions="=1"):
    return node("lblTitle", "ModernText@1.0.2", FillPortions=portions)


def bar(*children, variant="AutoLayout", **props):
    return node("conBar", variant=variant, children=children, **{"LayoutDirection": "=LayoutDirection.Horizontal", **props})


def menu(**props):
    return node("conSide", variant="AutoLayout", children=[node("btnItem", BUTTON, OnSelect="=Set(varOpen, false); Navigate(scrTwo)")],
                **{"X": "=0", "Width": "=If(App.Width >= 1024, 248, 288)", "Visible": "=App.Width >= 1024 || varOpen", **props})


class MenuOpener(unittest.TestCase):
    def errors(self, *children, screens=True):
        rep, out = validate.Report("t.pa.yaml"), io.StringIO()
        tree = {"Screens": {"scrOne": {"Children": list(children)}}} if screens else list(children)
        with contextlib.redirect_stdout(out):
            validate.check_menu_opener(validate.yaml.compose(validate.yaml.safe_dump(tree, sort_keys=False)), rep)
        self.assertEqual(rep.errors, out.getvalue().count("'btnBurger': opens the menu of the left edge"))
        return rep.errors

    def test_the_button_after_a_title_that_grows_is_an_error(self):
        for portions in ("=1", "=If(App.Width < 640, 0, 1)"):
            self.assertEqual(self.errors(bar(title(portions), burger()), menu()), 1, portions)
        self.assertEqual(self.errors(bar(title(), burger()), menu(), screens=False), 1)

    def test_the_button_first_or_after_a_fixed_logo_is_right(self):
        self.assertEqual(self.errors(bar(burger(), title()), menu()), 0)
        self.assertEqual(self.errors(bar(title("=0"), burger(), title()), menu()), 0)

    def test_the_other_ways_to_send_it_to_the_right(self):
        self.assertEqual(self.errors(bar(burger(), LayoutJustifyContent="=LayoutJustifyContent.End"), menu()), 1)
        self.assertEqual(self.errors(bar(title("=0"), burger(), LayoutJustifyContent="=LayoutJustifyContent.SpaceBetween"), menu()), 1)
        self.assertEqual(self.errors(bar(burger(X="=Parent.Width - 56"), variant="ManualLayout"), menu()), 1)
        self.assertEqual(self.errors(bar(burger(X="=12"), variant="ManualLayout"), menu()), 0)

    def test_a_toggle_and_a_menu_inside_a_layer(self):
        layer = node("conLayer", variant="ManualLayout", X="=0", Width="=Parent.Width", Visible="=varOpen", children=[menu(X="=16", Visible="=true")])
        self.assertEqual(self.errors(bar(title(), burger("=Set(varOpen, !varOpen)")), layer), 1)

    def test_what_opens_elsewhere_or_is_no_menu_is_left_alone(self):
        self.assertEqual(self.errors(bar(title(), burger()), menu(X="=Parent.Width - 300")), 0)      # a menu of the right edge
        self.assertEqual(self.errors(bar(title(), burger("=Set(varFilters, true)")), menu()), 0)     # another panel
        self.assertEqual(self.errors(bar(title(), burger("=Set(varOpen, false)")), menu()), 0)       # it only closes
        inside = menu()
        inside["conSide"]["Children"].append(bar(title(), burger()))
        self.assertEqual(self.errors(inside), 0)      # the button that hides the menu, in the menu


if __name__ == "__main__":
    unittest.main()
