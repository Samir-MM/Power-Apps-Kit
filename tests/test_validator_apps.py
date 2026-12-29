"""Validator rules for folders with several apps, profile photo reports and the literal looks of screen templates."""
import contextlib
import io
import json
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import app_kit  # noqa: E402
import shadcn  # noqa: E402
import validate  # noqa: E402


def capture(check, *args):
    """Run one check and return its warning lines."""
    rep = validate.Report("t.pa.yaml")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        check(*args, rep)
    lines = [line for line in out.getvalue().splitlines() if ": warning: " in line]
    assert len(lines) == rep.warnings
    return lines


class DialogSize(unittest.TestCase):
    def check(self, check, variant, props, kid=""):
        lines = ["- conCard:", f"    Variant: {variant}", "    Properties:", *(f'      {k}: "{v}"' for k, v in props.items()),
                 "    Children:", "    - txtA:", "        Properties:", f'          Width: "{kid or "=10"}"']
        return capture(check, validate.yaml.compose("\n".join(lines)))

    def test_a_dialog_needs_a_maximum_height(self):
        card = dict(Y="=Max((Parent.Height - Self.Height) / 2, 16)", Width="=Min(640, Parent.Width - 32)")
        for height, bad in (("=Min(lblA.Height + 48, Parent.Height - 32)", 1),
                            ("=Min(If(App.Width < 640 && lblA.Visible, lblA.Height, 90), Parent.Height - 32)", 1),
                            ("=Min(lblA.Height + 48, 640, Parent.Height - 32)", 0),
                            ("=Min(lblA.Height, If(App.Width < 640, Parent.Height - 32, 640), Parent.Height - 32)", 0)):
            with self.subTest(height):
                self.assertEqual(len(self.check(validate.check_modal_size, "AutoLayout", {**card, "Height": height})), bad)

    def test_the_kit_gives_every_dialog_the_same_maximum(self):
        self.assertEqual((app_kit.DIALOG_W, app_kit.DIALOG_H), (validate.MODAL_MAX,) * 2)
        self.assertIn("640), Parent.Height - 32)", app_kit.dialog_card("Card", [])["props"]["Height"])

    def test_top_and_bottom_sheets_have_the_same_maximum(self):
        for name in ("SheetTop", "SheetBottom"):
            panel = shadcn.component(name, "T")[1]["children"][1]["props"]
            self.assertIn(f", {validate.MODAL_MAX}, Parent.Height - 4)", panel["Height"], name)

    def test_an_input_that_follows_a_container_with_a_minimum_is_reported(self):
        fluid = dict(LayoutMinWidth="=240", Width="=Min(400, Parent.Width - 331)")
        for props, kid, bad in ((fluid, "=Parent.Width - 6", 1), ({**fluid, "LayoutMinWidth": "=0"}, "=Parent.Width - 6", 0),
                                ({**fluid, "Width": "=280"}, "=Parent.Width - 6", 0), (fluid, "=274", 0)):
            with self.subTest(props=props, kid=kid):
                self.assertEqual(len(self.check(validate.check_fluid_inputs, "ManualLayout", props, kid)), bad)


class LibraryRules(unittest.TestCase):
    """Rules learned while reviewing the boards components in Studio."""

    def tree(self, code):
        root = validate.yaml.compose(textwrap.dedent(code))
        return root, validate.control_types(root)

    def test_a_gallery_inside_a_flexible_height_gallery_is_reported(self):
        for variant, bad in (("VariableHeight", 1), ("Vertical", 0)):
            root, types = self.tree(f"""\
                - galGroups:
                    Control: Gallery@2.15.0
                    Variant: {variant}
                    Children:
                    - conGroup:
                        Control: GroupContainer@1.5.0
                        Children:
                        - galRows:
                            Control: Gallery@2.15.0
                            Variant: Vertical
                """)
            with self.subTest(variant):
                self.assertEqual(len(capture(validate.check_nested_galleries, root, types)), bad)

    def test_a_search_with_its_own_limit_may_sit_in_a_wide_column(self):
        for width, bad in (("=Min(340, Parent.Width - 4)", 0), ("=Min(Parent.Width - 4, 340)", 0), ("=320", 0),
                           ("=Min(900, Parent.Width - 4)", 1), ("=Parent.Width - 4", 1)):
            root, types = self.tree(f"""\
                - conColumn:
                    Control: GroupContainer@1.5.0
                    Variant: AutoLayout
                    Properties:
                      FillPortions: "=1"
                    Children:
                    - txtFind:
                        Control: Classic/TextInput@2.3.2
                        Properties:
                          HintText: '="Buscar"'
                          Width: "{width}"
                """)
            with self.subTest(width):
                found = [line for line in capture(validate.check_screen_contract, root, types) if "unbounded search" in line]
                self.assertEqual(len(found), bad)

    def test_a_stretched_search_ignores_its_width(self):
        root, types = self.tree("""\
            - conColumn:
                Control: GroupContainer@1.5.0
                Variant: AutoLayout
                Properties:
                  FillPortions: "=1"
                Children:
                - txtFind:
                    Control: Classic/TextInput@2.3.2
                    Properties:
                      HintText: '="Buscar"'
                      Width: "=320"
                      AlignInContainer: "=AlignInContainer.Stretch"
            """)
        self.assertTrue(any("unbounded search" in line for line in capture(validate.check_screen_contract, root, types)))


class ToggleText(unittest.TestCase):
    def test_a_visible_text_needs_its_size(self):
        for props, bad in (({}, 1), ({"ShowLabel": "=true"}, 1), ({"ShowLabel": "=false"}, 0), ({"Size": "=10.5"}, 0)):
            lines = ["- tglA:", "    Control: Classic/Toggle@2.1.0", "    Properties:", '      Width: "=104"',
                     *(f'      {k}: "{v}"' for k, v in props.items())]
            with self.subTest(props):
                root = validate.yaml.compose("\n".join(lines))
                self.assertEqual(len(capture(validate.check_toggle_text, root, {"tglA": "Classic/Toggle"})), bad)

    def test_the_toggle_of_the_kit_has_it(self):
        self.assertIn("Size", app_kit.toggle("tglA", "false", "Urgente", "false")["props"])


class SparseScreens(unittest.TestCase):
    """A short record on its own screen is a review, never a failure: the user may want the screen."""

    def reviewed(self, name, *kinds):
        lines = ["Screens:", "  scr1OrderList:", "    Children: []", f"  {name}:", "    Children:"]
        for i, kind in enumerate(kinds):
            lines += [f"      - ctl{i}:", f"          Control: {kind}@1.0.0"]
        rep = validate.Report("t.pa.yaml")
        validate.check_sparse_screens(validate.yaml.compose("\n".join(lines)), rep)
        self.assertEqual((rep.errors, rep.warnings), (0, 0))
        return [names for (section, _), names in rep.reviews.items() if section == "UX"]

    def test_a_short_form_and_a_short_detail_are_reviewed(self):
        self.assertEqual(self.reviewed("scr2OrderForm", *["Classic/TextInput"] * 5), [["scr2OrderForm"]])
        self.assertEqual(self.reviewed("scr2OrderDetail", *["ModernText"] * 20), [["scr2OrderDetail"]])

    def test_long_records_related_rows_and_other_screens_are_not(self):
        self.assertEqual(self.reviewed("scr2OrderForm", *["Classic/TextInput"] * 15), [])
        self.assertEqual(self.reviewed("scr2OrderDetail", "ModernText", "Gallery"), [])
        self.assertEqual(self.reviewed("scr2Settings", "Classic/TextInput"), [])

    def test_the_limit_is_the_one_of_the_templates(self):
        import tpl_entity
        self.assertEqual(validate.MODAL_FIELDS, tpl_entity.MODAL_FIELDS)


class Navigation(unittest.TestCase):
    """The welcome starts the app; the menu lives on the screens."""

    def found(self, **screens):
        lines = ["Screens:"]
        for name, actions in screens.items():
            lines += [f"  {name}:", "    Children:"]
            for i, action in enumerate(actions):
                lines += [f"      - btn{name}{i}:", "          Control: Classic/Button@2.2.0", "          Properties:",
                          f"            OnSelect: ={action}"]
        return "".join(capture(validate.check_navigation, validate.yaml.compose("\n".join(lines))))

    def test_a_welcome_with_destinations_is_reported(self):
        go = ["Navigate(scrOrders)", "Navigate(scrUsers)"]
        out = self.found(scr1Welcome=go, scr2Orders=go, scr3Users=go)
        self.assertIn("works as a menu", out)
        self.assertNotIn("only from the welcome", out)

    def test_a_screen_nobody_reaches_from_inside_is_reported(self):
        out = self.found(scr1Welcome=["Navigate(scrOrders)"], scr2Orders=["Back()"], scr3Users=["Navigate(scrOrders)"])
        self.assertEqual(out, "")
        out = self.found(scr1Welcome=["If(isAdmin, Navigate(scrUsers), Navigate(scrOrders))"],
                         scr2Orders=["Navigate(scrWelcome)"], scr3Users=["Navigate(scrOrders)"])
        self.assertIn("'scrUsers' opens only from the welcome", out)
        self.assertNotIn("works as a menu", out)

    def test_an_app_with_one_screen_needs_no_navigation(self):
        self.assertEqual(self.found(scr1Welcome=["Navigate(scrOrders)"], scr2Orders=["Back()"]), "")


class AppNames(unittest.TestCase):
    TEXT = "Screens:\n  scrA:\n    Children:\n      - lblTitle:\n          Control: ModernText@1.0.2\n"

    def compare(self, *with_startup):
        """Warnings for One.pa.yaml beside Two.pa.yaml; with_startup names the files that have their own OnStart."""
        with tempfile.TemporaryDirectory() as tmp:
            for stem in ("One", "Two"):
                (Path(tmp) / f"{stem}.pa.yaml").write_text(self.TEXT, encoding="utf-8")
            for stem in with_startup:
                (Path(tmp) / f"{stem}.OnStart.txt").write_text("Set(varLoaded, true)", encoding="utf-8")
            return capture(validate.check_app_names, Path(tmp) / "One.pa.yaml", self.TEXT)

    def test_two_apps_with_their_own_startup_are_not_compared(self):
        self.assertEqual(self.compare("One", "Two"), [])

    def test_screens_of_one_app_are_still_compared(self):
        for startup in ((), ("One",), ("Two",), ("App",)):
            with self.subTest(startup=startup):
                lines = self.compare(*startup)
                self.assertEqual(len(lines), 1)
                self.assertIn("'lblTitle' also exists in Two.pa.yaml", lines[0])


class ProfilePhotos(unittest.TestCase):
    @staticmethod
    def screen(*controls):
        return "Screens:\n  scrA:\n    Children:\n" + "".join(controls)

    @staticmethod
    def avatar(name):
        return f"      - {name}:\n          Control: ModernAvatar@1.1.2\n          Properties:\n            Text: =varA\n"

    def test_one_warning_names_the_controls_and_the_count(self):
        lines = capture(validate.check_profile_photos, self.screen(*(self.avatar(f"avaRow{i}") for i in range(7))))
        self.assertEqual(len(lines), 1)
        self.assertIn("(7)", lines[0])
        for i in range(5):
            self.assertIn(f"avaRow{i}", lines[0])
        self.assertNotIn("avaRow5", lines[0])
        self.assertIn("and 2 more", lines[0])
        self.assertTrue(lines[0].startswith("t.pa.yaml:5: "), lines[0])

    def test_each_kind_is_its_own_warning(self):
        image = '      - imgMe:\n          Control: Image@2.2.3\n          Properties:\n            Image: |-\n              =If(true,\n                User().Image)\n'
        lines = capture(validate.check_profile_photos, self.screen(self.avatar("avaA"), self.avatar("avaB"), image))
        self.assertEqual(len(lines), 2)
        self.assertIn("ModernAvatar", lines[0])
        self.assertIn("(2): avaA, avaB", lines[0])
        self.assertIn("(1): imgMe", lines[1])

    def test_the_owner_is_the_enclosing_control(self):
        """Properties written after Children belong to the parent, and a screen property to the screen."""
        text = ("Screens:\n  scrA:\n    Children:\n      - conCard:\n          Children:\n            - lblInside:\n"
                "                Control: ModernText@1.0.2\n          Properties:\n            Tooltip: =User().Image\n"
                "  scrB:\n    Properties:\n      OnVisible: =Set(varPhoto, User().Image)\n")
        lines = capture(validate.check_profile_photos, text)
        self.assertEqual(len(lines), 1)
        self.assertIn("(2): conCard, scrB", lines[0])


class TemplateLooks(unittest.TestCase):
    MARK = {"control": "GroupContainer@1.5.0", "template": "welcome"}

    def check(self, props, *, mark=True, name="conCard", manifest=None):
        """Warnings about literal looks from a complete validation of one control."""
        lines = [f"- {name}:", "    Control: GroupContainer@1.5.0", "    Variant: ManualLayout", "    Properties:"]
        for key, value in props.items():
            lines += [f"      {key}: |-", textwrap.indent(value, " " * 8)]
        catalog, context = validate.load_catalog()
        if manifest is None:
            manifest = {name: self.MARK if mark else {"custom": "fixture"}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "App.pa.yaml"
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            (Path(tmp) / "App.components.json").write_text(json.dumps(manifest), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                validate.validate(path, catalog, context)
        return [line for line in out.getvalue().splitlines() if ": warning: " in line and "template" in line]

    def test_literal_colors_name_the_control_and_the_tokens(self):
        for prop, value, token in (
                ("Fill", "=RGBA(11, 31, 58, 1)", "varTheme.Color.Surface"),
                ("Fill", '=ColorValue("#0B1F3A")', "varTheme.Color.Surface"),
                ("Fill", "=If(varDarkMode, varTheme.Color.Soft, RGBA(0, 90, 40, 0.5))", "varTheme.Color.Surface"),
                ("BorderColor", "=RGBA(217, 225, 235, 1)", "varTheme.Color.Border")):
            with self.subTest(value=value):
                lines = self.check({prop: value})
                self.assertEqual(len(lines), 1, lines)
                self.assertIn("'conCard'", lines[0])
                self.assertIn(prop, lines[0])
                self.assertIn(token, lines[0])
                self.assertIn("'welcome'", lines[0])

    def test_text_color_points_to_the_text_tokens(self):
        index = {"lblA": ({"Color": "=RGBA(0, 0, 0, 1)"}, None, [], 3)}
        rep = validate.Report("t.pa.yaml")
        rep.templates = {"lblA": "users"}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            validate.check_template_looks(index, rep)
        self.assertEqual(rep.warnings, 1)
        self.assertIn("varTheme.Color.Ink", out.getvalue())
        self.assertIn(":3: ", out.getvalue())

    def test_literal_radius(self):
        corners = ("RadiusTopLeft", "RadiusTopRight", "RadiusBottomLeft", "RadiusBottomRight")
        for value, token in (("=6", "S"), ("=8", "M"), ("=12", "L"), ("=12.0", "L"), ("=If(App.Width < 640, 0, 12)", "L")):
            with self.subTest(value=value):
                lines = self.check({"Width": "=300", "Height": "=200", **dict.fromkeys(corners, value)})
                self.assertEqual(len(lines), 1, lines)  # one per control, not one per corner
                self.assertIn(f"varTheme.Radius.{token}", lines[0])

    def test_allowed_looks(self):
        name_color = app_kit._name_color("ThisItem.Nombre")
        stored = ('=With({avColor: ColorValue(Coalesce(ThisItem.Color, "#475569"))}, '
                  "If(varDarkMode, ColorFade(avColor, -0.55), ColorFade(avColor, 0.75)))")
        for props in (
                {"Fill": "=varTheme.Color.Primary.Base", "BorderColor": "=varTheme.Color.Border"},
                {"Fill": "=RGBA(0,0,0,0)"}, {"Fill": "=RGBA(255, 255, 255, 0.0)"}, {"Fill": "=RGBA(0, 0, 0, 0%)"},
                {"Fill": "=If(varOn, varTheme.Color.Soft, RGBA(0, 0, 0, 0))"},
                {"Fill": "=RGBA(10, 10, 10, 0.45)", "Width": "=Parent.Width", "Height": "=Parent.Height"},
                {"Fill": stored}, {"Fill": f"=ColorValue({name_color})"},
                {"Fill": "=varTheme.Color.Soft // was RGBA(1, 2, 3, 1)"},
                {"RadiusTopLeft": "=varTheme.Radius.M"}, {"RadiusTopLeft": "=0"}, {"RadiusTopLeft": "=17"},
                {"RadiusTopLeft": "=12", "Width": "=80", "Height": "=24"},
                {"RadiusTopLeft": "=6", "Width": "=12", "Height": "=12"}):
            with self.subTest(props=props):
                self.assertEqual(self.check(props), [])

    def test_a_look_that_only_resembles_an_allowed_one_is_flagged(self):
        for props in (
                {"Fill": "=RGBA(10, 10, 10, 0.45)", "Width": "=300", "Height": "=200"},
                {"Fill": "=RGBA(15, 118, 110, 0.45)", "Width": "=Parent.Width", "Height": "=Parent.Height"},
                {"Fill": '=ColorValue(If(varDarkMode, "#0A0A0A", "#0F766E"))'},
                {"Fill": '=ColorValue(Coalesce(varTheme.Hex.Primary, "#0F766E"))'},
                {"Fill": '=If(ThisItem.Activo, ColorValue(ThisItem.Color), RGBA(1, 2, 3, 1))'},
                {"RadiusTopLeft": "=12", "Width": "=164", "Height": "=48"},
                {"RadiusTopLeft": "=8", "Width": "=Parent.Width", "Height": "=Self.Width"}):
            with self.subTest(props=props):
                self.assertEqual(len(self.check(props)), 1)

    def test_svg_text_is_allowed(self):
        rep = validate.Report("t.pa.yaml")
        rep.templates = {"imgA": "welcome"}
        svg = "=\"data:image/svg+xml;utf8,\" & EncodeUrl(\"<svg fill='#0F766E'/>\")"
        validate.check_template_looks({"imgA": ({"Image": svg}, None, [], 1)}, rep)
        self.assertEqual(rep.warnings, 0)

    def test_only_marked_controls_are_checked(self):
        look = {"Fill": "=RGBA(11, 31, 58, 1)", "RadiusTopLeft": "=8"}
        self.assertEqual(self.check(look, mark=False), [])
        # The template mark is on another control of the same app: a custom screen keeps its own look.
        self.assertEqual(self.check(look, manifest={"conCard": {"lib": "Card"}, "conOther": self.MARK}), [])

    def test_the_fill_layer_of_an_icon_button_keeps_the_mark(self):
        """pa_build draws the fill of a button with an icon as con<Name>IconFill, which the manifest never lists."""
        look = {"Fill": "=RGBA(11, 31, 58, 1)"}
        mark = {"btnSave": {"lib": "ButtonWithIcon", "template": "form"}}
        self.assertEqual(len(self.check(look, name="conSaveIconFill", manifest=mark)), 1)


class RowAlignment(unittest.TestCase):
    """A container without its own AlignInContainer stretches in a centered row, so its content sits at the top
    (41 px in a 72 px row, Studio 2026-12-21)."""

    def check(self, child=None, row=None, control="GroupContainer@1.5.0", variant="AutoLayout", content=True):
        row = {"Height": "=72", "LayoutDirection": "=LayoutDirection.Horizontal",
               "LayoutAlignItems": "=LayoutAlignItems.Center", **(row or {})}
        child = {"Height": "=41", "LayoutDirection": "=LayoutDirection.Vertical", **(child or {})}

        def props(values, pad):
            return [f"{pad}{k}: {v}" for k, v in values.items() if v is not None]

        text = "\n".join([
            "- conRow:", "    Control: GroupContainer@1.5.0", "    Variant: AutoLayout", "    Properties:",
            *props(row, " " * 6), "    Children:", "      - conIdText:", f"          Control: {control}",
            *([f"          Variant: {variant}"] if variant else []), "          Properties:", *props(child, " " * 12),
            *(["          Children:", "            - lblIdName:", "                Control: ModernText@1.0.2"]
              if content else [])])
        return capture(validate.check_row_alignment, validate.parse(text, validate.Report("t.pa.yaml")))

    def test_a_stretched_container_is_flagged(self):
        lines = self.check()
        self.assertEqual(len(lines), 1)
        for part in ("'conIdText'", "'conRow'", "41", "72", "AlignInContainer.Center", 'app_kit.child(node, fp, "Center")'):
            self.assertIn(part, lines[0])
        self.assertIn(":9: ", lines[0])  # the child's line

    def test_other_forms_of_the_same_defect(self):
        for case in ({"variant": "ManualLayout"},
                     {"child": {"AlignInContainer": "=AlignInContainer.SetByContainer"}},
                     {"child": {"LayoutJustifyContent": "=LayoutJustifyContent.Start"}},
                     # In a horizontal child, justify moves the content sideways, not down.
                     {"child": {"LayoutDirection": "=LayoutDirection.Horizontal",
                                "LayoutJustifyContent": "=LayoutJustifyContent.Center"}},
                     {"row": {"Height": "=45"}},
                     {"row": {"Height": "=Max(60, 72)"}}):
            with self.subTest(case=case):
                self.assertEqual(len(self.check(**case)), 1)

    def test_correct_or_unknown_rows_pass(self):
        for case in ({"child": {"AlignInContainer": "=AlignInContainer.Center"}},
                     {"child": {"AlignInContainer": "=AlignInContainer.Stretch"}},
                     {"child": {"LayoutJustifyContent": "=LayoutJustifyContent.Center"}},
                     {"content": False},  # an empty spacer
                     {"child": {"Height": None}}, {"child": {"Height": "=Parent.Height"}},
                     {"control": "ModernText@1.0.2", "variant": None, "child": {"LayoutDirection": None}},
                     {"control": "Gallery@2.15.0", "variant": "Vertical", "child": {"LayoutDirection": None}},
                     {"row": {"LayoutDirection": "=LayoutDirection.Vertical"}},
                     {"row": {"LayoutAlignItems": "=LayoutAlignItems.Start"}}, {"row": {"LayoutAlignItems": None}},
                     {"row": {"Height": "=Parent.Height"}}, {"row": {"Height": None}},
                     {"row": {"Height": "=44"}},  # 3 px of difference
                     {"row": {"Height": "=60", "PaddingTop": "=8", "PaddingBottom": "=8"}},
                     {"row": {"PaddingTop": "=If(App.Width < 640, 8, 16)"}}):
            with self.subTest(case=case):
                self.assertEqual(self.check(**case), [])


class NameCase(unittest.TestCase):
    ACTIVE = "// App.Formulas required\n"

    def check(self, formula=None, *, prop="OnSelect", start="Set(varLoaded, true)", formulas=None, screens=None,
              children=None, top="Screens", siblings=None, source=None, lists=()):
        """(errors, other lines) for an app whose button btnGo holds the formula. start=None: no start-up file."""
        controls = children or [{"btnGo": {"Control": "Classic/Button@2.2.0",
                                           "Properties": {prop: f"={formula}"} if formula else {}}}]
        root = {name: {"Children": []} for name in (screens or ("scrHome", "scr2Detail"))}
        root[next(iter(root))] = {"Children": controls}
        text = json.dumps({"Screens": root} if top == "Screens" else controls, ensure_ascii=False)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "App.pa.yaml"
            files = {"App.pa.yaml": text, "App.OnStart.txt": start, "App.Formulas.txt": formulas, **(siblings or {})}
            for name, content in files.items():
                if content is not None:
                    (Path(tmp) / name).write_text(content, encoding="utf-8")
            rep = validate.Report("t.pa.yaml")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                validate.check_missing_names(base, validate.parse(text, rep), rep, source, lists)
        lines = out.getvalue().splitlines()
        errors = [line for line in lines if ": error: " in line]
        self.assertEqual(len(errors), rep.errors)
        return errors, [line for line in lines if line not in errors]

    def assertMissing(self, name, formula=None, where=("'btnGo'.OnSelect",), **app):
        errors, rest = self.check(formula, **app)
        self.assertEqual((len(errors), rest), (1, []), errors)
        for part in (f"'{name}'", *where):
            self.assertIn(part, errors[0])

    def assertDefined(self, formula=None, **app):
        self.assertEqual(self.check(formula, **app), ([], []))


class MissingNames(NameCase):
    """Apps with undefined names passed --strict with 0/0 (templates check, D1, 2026-12-21)."""

    # What must be reported

    def test_navigate_to_a_screen_that_is_not_in_the_file(self):
        for formula in ("Navigate(scrGhost)", "Navigate(scrGhost, ScreenTransition.Fade)", "Navigate('scrGhost')",
                        "If(true, Navigate(scrHome), Navigate(scrGhost))", "Navigate(If(true, scrHome, scrGhost))"):
            with self.subTest(formula=formula):
                self.assertMissing("scrGhost", formula)

    def test_collection_that_nothing_creates(self):
        for formula in ("CountRows(colGhost)", "Clear(colGhost)", "Patch(colGhost, {ID: 1})", "Remove(colGhost, First(colGhost))",
                        "ClearCollect(colCopy, colGhost)", "First(colGhost).varAny", "CountRows('colGhost')"):
            with self.subTest(formula=formula):
                self.assertMissing("colGhost", formula)

    def test_variable_that_nothing_sets(self):
        for formula in ("Notify(varGhost)", "If(varGhost >= 2, Reset(btnGo))", "Set(varCopy, varGhost)", "Notify(varGhost.Name)",
                        "Notify([@varGhost])", 'Notify($"Hola {varGhost}")', "Patch(Table(), {Name: varGhost})"):
            with self.subTest(formula=formula):
                self.assertMissing("varGhost", formula)

    def test_reads_in_other_places(self):
        self.assertMissing("varGhost", "varGhost", where=("'btnGo'.Visible",), prop="Visible")
        self.assertMissing("colGhost", start="Set(varRows, CountRows(colGhost))", where=("App.OnStart",))
        self.assertMissing("colGhost", start=self.ACTIVE + "Set(varLoaded, true)",
                           formulas="varMe = User();\nrows = Filter(colGhost, ID > 1);", where=("App.Formulas",))
        self.assertMissing("colGhost", start=self.ACTIVE + "Set(varLoaded; true);;\nSet(varA; 1,5)",
                           formulas="varMe = User();;\nrows = Filter(colGhost; ID > 1,5);;", where=("App.Formulas",))

    def test_one_error_per_name_lists_the_controls(self):
        button = lambda i: {f"btnGo{i}": {"Control": "Classic/Button@2.2.0", "Properties": {"OnSelect": "=Notify(varGhost)"}}}
        self.assertMissing("varGhost", children=[button(i) for i in range(7)], where=("'btnGo0'.OnSelect", "2 more"))

    def test_a_local_name_ends_with_its_call(self):
        for formula in ("With({varGhost: 1}, varGhost); Notify(varGhost)", "With({varGhost: varGhost}, 1)",
                        "ForAll([1] As varGhost, varGhost.Value); Notify(varGhost)",
                        "Set(varT, {varGhost: 1}); Notify(varGhost)"):
            with self.subTest(formula=formula):
                self.assertMissing("varGhost", formula)

    # What defines a name

    def test_screens_of_the_file(self):
        self.assertDefined("Navigate(scrHome); Navigate(scr2Detail); Navigate(scrDetail); Navigate(scr1Home); Back()")

    def test_behavior_functions_define_names(self):
        for formula in ("Set(varA, 1); Notify(varA)", "Notify(varA); Set(varA, varA + 1)", "Collect(colA, {ID: 1}); Clear(colA)",
                        "ClearCollect(colA, [1]); First(colA)", "Set(colA, [1]); First(colA)",
                        "UpdateContext({varA: 1, varB: {C: 2}}); Notify(varA & varB.C)",
                        "UpdateContext(If(true, {varA: 1}, {varB: 1})); Notify(varA & varB)",
                        "Navigate(scr2Detail, ScreenTransition.None, {varA: 1}); Notify(varA)",
                        "Concurrent(ClearCollect(colA, [1]), Set(varA, 1)); Notify(varA & First(colA).Value)"):
            with self.subTest(formula=formula):
                self.assertDefined(formula)

    def test_startup_files_define_names(self):
        self.assertDefined("Notify(varA & First(colA).ID)", start="Set(varA, 1);\nClearCollect(colA, {ID: 1})")
        self.assertDefined("Notify(varA & First(colA).ID)", start="Set(varA; 1,5);;\nClearCollect(colA; {ID: 1; varB: 2})")
        for start, formulas in (("Set(varL, varMe.Email)", "varMe = User();\ncolB = Table({ID: 1});"),
                                ("Set(varL; varMe.Email)", "varMe = User();;\ncolB = Table({ID: 1,5});;")):
            with self.subTest(formulas=formulas):
                self.assertDefined("Notify(varMe.Email & First(colB).ID)", start=self.ACTIVE + start, formulas=formulas)

    def test_locals_are_not_variables(self):
        for formula in ("With({varA: 1, colB: [1]}, varA + First(colB).Value)", "With(If(true, {varA: 1}, {varA: 2}), varA)",
                        "ForAll([1] As varRow, varRow.Value)", "Filter([1] As varRow, varRow.Value = 1)",
                        "With({varA: 1}, ForAll([1], With({varB: varA}, varA + varB)))"):
            with self.subTest(formula=formula):
                self.assertDefined(formula)
        text = lambda name, fx: {name: {"Control": "ModernText@1.0.2", "Properties": {"Text": fx}}}
        inner = {"galIn": {"Control": "Gallery@2.15.0", "Properties": {"Items": "=varRow.Lines As varLine"},
                           "Children": [text("lblIn", "=varRow.ID & varLine.ID")]}}
        self.assertDefined(children=[{"galOut": {"Control": "Gallery@2.15.0", "Properties": {"Items": "=[1] As varRow"},
                                                 "Children": [inner]}}])

    # What is not a read

    def test_texts_comments_and_fields_are_not_reads(self):
        for formula in ('Notify("varGhost colGhost Navigate(scrGhost)")', 'Copy("Set(varGhost, ""colGhost"")" & Char(10) & "varGhost")',
                        "Reset(btnGo) // varGhost", "/* Navigate(scrGhost) */ Reset(btnGo)", "Set(varT, {varGhost: 1, colGhost: 2})",
                        "Notify(ThisItem.varGhost & Parent.colGhost)", 'Notify($"varGhost {Text(1)} colGhost")',
                        "Set(varT, Filter(Table({varGhost: 1}), varGhost = 1))", "Set(varT, AddColumns([1], varGhost, Value))",
                        'Set(varT, Filter(AddColumns([1], "varGhost", 1), varGhost = 1))', "Set(varT, ShowColumns([1], colGhost))",
                        "Set(varT, First(Table({ID: 1})[@varGhost]))", "Set(column, 1); Notify(various & color)"):
            with self.subTest(formula=formula):
                self.assertDefined(formula)

    def test_only_apps_with_their_own_startup_are_checked(self):
        for app in ({"start": None}, {"top": "list"}):
            with self.subTest(app=app):
                self.assertDefined("Navigate(scrGhost); Notify(varGhost)", **app)

    # Names that another file may define

    def test_a_file_of_the_same_app_defines_names(self):
        other = "Screens:\n  scrOther:\n    Properties:\n      OnVisible: =Set(varOther, 1)\n"
        formula = "Navigate(scrOther); Notify(varOther)"
        errors, rest = self.check(formula, siblings={"Other.pa.yaml": other})
        self.assertEqual(errors, [])
        self.assertEqual(len(rest), 2)
        for line in rest:
            self.assertIn(": note: ", line)
            self.assertIn("Other.pa.yaml", line)
        # With its own start-up, the neighbor is another app.
        errors, _ = self.check(formula, siblings={"Other.pa.yaml": other, "Other.OnStart.txt": "Set(varX, 1)"})
        self.assertEqual(len(errors), 2)

    def test_formulas_that_onstart_does_not_require_is_a_warning(self):
        errors, rest = self.check("Notify(varOld)", formulas="varOld = 1;")
        self.assertEqual((errors, len(rest)), ([], 1))
        self.assertIn(": warning: ", rest[0])
        self.assertIn("App.Formulas.txt", rest[0])

    def test_connected_lists_are_not_collections_of_the_app(self):
        self.assertDefined("CountRows(colGhost)", source="sharepoint")
        self.assertDefined("CountRows(colGhost)", source="sharepoint", lists=["colGhost"])
        self.assertMissing("colGhost", "CountRows(colGhost)", source="sharepoint", lists=["colOther"])
        self.assertMissing("varGhost", "Notify(varGhost)", source="sharepoint")

    def test_validate_runs_the_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "App.pa.yaml"
            file.write_text("Screens:\n  scrHome:\n    Properties:\n      OnVisible: =Navigate(scrGhost)\n", encoding="utf-8")
            file.with_name("App.OnStart.txt").write_text("Set(varLoaded, true)", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                validate.validate(file, *validate.load_catalog())
        self.assertRegex(out.getvalue(), r":4: error: .*'scrGhost'.*'scrHome'\.OnVisible")


class DataPattern(NameCase):
    """An app whose OnStart filled colOrders and whose buttons wrote it had no place to name its SharePoint list: it was
    connected button by button (2026-12-28)."""
    LOAD = ("CargarOrders(): Boolean = { !IsError(ClearCollect(colOrders, ForAll(Orders As fila, {ID: fila.ID}))) };\n"
            "GuardarOrder(idRegistro: Number): Boolean = { Patch(colOrders, Defaults(colOrders), {ID: idRegistro}); true };")

    def found(self, start, formula="Set(varA, 1)", formulas="hasAccess = true;"):
        errors, rest = self.check(formula, start=self.ACTIVE + start, formulas=formulas)
        self.assertEqual(errors, [])
        return rest

    def test_rows_loaded_into_what_the_screens_read_are_reported(self):
        for start in ("ClearCollect(colOrders, Table({ID: 1}))", "ClearCollect(colOrders, {ID: 1})", "clearcollect(colOrders, {ID: 1})",
                      "Set(varLoaded, IfError(ClearCollect(colOrders, Table({ID: 1})); true, false))", "ClearCollect(colOrders, Orders)",
                      "ClearCollect(colOrders; Table({ID: 1; Name: \"a\"}));;\nSet(varA; 1)"):
            with self.subTest(start=start):
                rest = self.found(start)
                self.assertEqual(len(rest), 1, rest)
                self.assertIn("App.OnStart fills colOrders: there is no single place to connect its SharePoint list", rest[0])

    def test_the_buttons_that_write_it_are_named(self):
        rest = self.found("ClearCollect(colOrders, Table({ID: 1}))", "Patch(colOrders, First(colOrders), {ID: 2})")
        self.assertEqual(len(rest), 1, rest)
        self.assertIn("fills colOrders, and 'btnGo'.OnSelect write it", rest[0])

    def test_the_pattern_is_clean(self):
        self.assertEqual(self.found("ClearCollect(Orders, Table({ID: 1}));\nSet(varLoaded, CargarOrders())", "GuardarOrder(2)", self.LOAD), [])

    def test_the_notices_and_empty_collections_are_not_data(self):
        for start in ("ClearCollect(colToasts, Table({Id: 1}))", "ClearCollect(colLines, Table())", "ClearCollect(colLines, [])"):
            with self.subTest(start=start):
                self.assertEqual(self.found(start), [])


class BareNames(NameCase):
    """A mistyped named formula passed --strict with 0/0 (templates check, N1, 2026-12-21)."""
    FORMULAS = ('opensOrders = true;\nhasAccess = true;\nmyAccount = LookUp(colPeople, Mail = User().Email);\n'
                'latestRows = Table({ID: 1, Name: "a"});')
    START = NameCase.ACTIVE + 'Set(colPeople, Table({ID: 1, Mail: "a", Role: "x"}))'

    def check(self, formula=None, **app):
        return super().check(formula, **{"formulas": self.FORMULAS, "start": self.START, "prop": "Visible", **app})

    def assertTypo(self, name, meant, formula, warning=False, **app):
        errors, rest = self.check(formula, **app)
        found, other = (rest, errors) if warning else (errors, rest)
        self.assertEqual((len(found), other), (1, []), (errors, rest))
        for part in (f"'{name}'", f"'btnGo'.{app.get('prop', 'Visible')}", *([f"did you mean '{meant}'?"] if meant else [])):
            self.assertIn(part, found[0])

    # An operand, a condition or the whole value of a scalar property cannot be a list, a connector or a file.
    def test_a_mistyped_name_where_only_a_value_fits_is_an_error(self):
        for formula in ("opensOrdrs", "opensOrdrs && hasAccess", "!opensOrdrs", "Not(opensOrdrs)", "If(opensOrdrs, true)",
                        "If(true, opensOrdrs, false)", "(opensOrdrs)", "hasAccess And opensOrdrs",
                        "With({a: 1}, a = 1 && opensOrdrs)", "CountRows(Filter(colPeople, opensOrdrs)) > 0"):
            with self.subTest(formula=formula):
                self.assertTypo("opensOrdrs", "opensOrders", formula)
        self.assertTypo("somethingElse", None, "somethingElse && true")
        self.assertTypo("opensOrdrs", "opensOrders", '$"Hola {opensOrdrs}"', prop="Text")

    def test_the_message_lists_every_place_once(self):
        errors, _ = self.check("opensOrdrs && opensOrdrs")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].count("'btnGo'.Visible"), 1)

    # There a list, a connector, a choice or a media file fits: only a near miss is reported.
    def test_a_near_miss_where_a_list_also_fits_is_a_warning(self):
        for formula, name, meant in (("CountRows(latestRws)", "latestRws", "latestRows"),
                                     ("Set(varA, myAcount.Mail)", "myAcount", "myAccount"),
                                     ("Set(varA, {Ok: hasAcces})", "hasAcces", "hasAccess"),
                                     ("Set(varA, latsetRows)", "latsetRows", "latestRows"),
                                     ("Set(varA, latestxows)", "latestxows", "latestRows")):
            with self.subTest(formula=formula):
                self.assertTypo(name, meant, formula, warning=True, prop="OnSelect")
        self.assertTypo("latestRws", "latestRows", "latestRws", warning=True, prop="Items")

    def test_names_outside_the_files_are_left_alone(self):
        for formula, prop in (("CountRows(Pedidos)", "OnSelect"), ("Patch(Pedidos, Defaults(Pedidos), {Title: 1})", "OnSelect"),
                              ("Set(varA, Office365Users.MyProfileV2().mail)", "OnSelect"), ("logoMarca", "Image"),
                              ("Pedidos", "Items"), ("Set(varA, 'Status (Accounts)'.Active)", "OnSelect"),
                              ("Set(varA, latestRow)", "OnSelect")):  # a list whose name is the singular
            with self.subTest(formula=formula):
                self.assertDefined(formula, prop=prop)

    def test_a_column_the_validator_cannot_see_is_silent(self):
        for formula in ("CountRows(Filter(Pedidos, Estado = 1)) > 0", "CountRows(Filter(Pedidos, opensOrdrs)) > 0",
                        "With(LookUp(Pedidos, ID = 1), Cliente = 1)",
                        "CountRows(Pedidos) > 0 && CountRows(Filter(colPeople, Estado = 1)) > 0"):
            with self.subTest(formula=formula):
                self.assertDefined(formula)
        self.assertDefined("CountRows(Filter(colPeople, Estado = 1)) > 0", source="sharepoint", lists=["colOther"])
        self.assertDefined('LoadData(colPeople, "x"); Set(varA, LookUp(colPeople, Estado = 1))', prop="OnSelect")
        # The missing collection is the error; its columns are unknown.
        self.assertMissing("colGhost", "CountRows(Filter(colGhost, Estado = 1)) > 0", where=("'btnGo'.Visible",))
        self.assertTypo("Estado", None, "CountRows(Filter(colPeople, Estado = 1)) > 0")
        self.assertTypo("opensOrdrs", "opensOrders", "opensOrdrs && true", source="sharepoint")

    def test_silent_without_the_start_up_files(self):
        self.assertDefined("opensOrdrs", formulas=None)
        self.assertDefined("opensOrdrs", start='ClearCollect(colPeople, {Mail: "a"})')  # an old Formulas file
        self.assertDefined("opensOrdrs", start=None)

    def test_known_names(self):
        for formula in ("opensOrders && hasAccess && true", "btnGo.Visible && App.Width > 10", "App.ActiveScreen = scrHome",
                        "Self.Width > Parent.Width", "With({total: 1}, total > 0)", "First(latestRows).Name = 1",
                        "CountRows(Filter(latestRows, Name = 1 And ID in [1, 2])) > 0", "Sum(Sequence(3), Value) > 1",
                        "CountRows(ForAll(colPeople As person, person.Mail)) > 1", "With(First(colPeople), Role = 1)",
                        "With(User(), Email = 1)", "DateDiff(Today(), Now(), Days) > 1", "Connection.Connected",
                        'CountRows(Filter(MatchAll("a", "(?<word>a)"), word = "a" || FullMatch = "a")) > 0',
                        "CountRows(AddColumns(colPeople, extra, Mail & 1)) > 0", 'IfError(1 / 0, FirstError.Message = "a")',
                        "CountRows(Summarize(colPeople, Role, CountRows(ThisGroup) As total)) > 0", "Max(1.5, 2e3) > 10"):
            with self.subTest(formula=formula):
                self.assertDefined(formula)

    def test_enums_are_not_outside_data(self):
        """An unknown enum would count as a connector and silence every name read inside a gallery or a filter."""
        enums, pending = set(), [validate.load_catalog()]
        while pending:
            item = pending.pop()
            if isinstance(item, dict):
                enums |= {item["enum"]} if isinstance(item.get("enum"), str) else set()
            pending += item.values() if isinstance(item, dict) else item if isinstance(item, (list, tuple)) else ()
        self.assertGreater(len(enums), 20)
        self.assertEqual({name for name in enums if name.isidentifier() and name.lower() not in validate.FX_NAMES}, set())
        self.assertTypo("opensOrdrs", "opensOrders", "Set(varA, SortOrder.Ascending & Align.Left); "
                        "Set(varA, CountRows(Filter(colPeople, opensOrdrs)))", prop="OnSelect")

    def test_functions_and_types_of_the_formulas_file(self):
        self.assertDefined("Double(1) > 1", formulas=self.FORMULAS + "\nDouble(amount: Number): Number = amount * 2;"
                           "\nPerson := Type({Name: Text});")

    def test_a_component_instance_can_use_names_of_its_component(self):
        self.assertDefined(children=[{"cmpMenu": {"Control": "CanvasComponent", "ComponentName": "Menu",
                                                  "Properties": {"OnPick": "=If(pickedRow > 1, Back())"}}}])

    def test_a_neighbor_file_defines_names(self):
        other = "Screens:\n  scrOther:\n    Properties:\n      OnVisible: =Set(pickedRow, 1)\n"
        errors, rest = self.check("pickedRow > 1", siblings={"Other.pa.yaml": other})
        self.assertEqual((errors, len(rest)), ([], 1))
        self.assertIn("Other.pa.yaml", rest[0])

    def test_a_variable_also_gets_the_suggestion(self):
        self.assertTypo("varLoadd", "varLoaded", "varLoadd", start=self.START + "; Set(varLoaded, true)")


if __name__ == "__main__":
    unittest.main()
