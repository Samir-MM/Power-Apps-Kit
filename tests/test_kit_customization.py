"""The shared kit follows the app's own look: radii, font, canvas, person color, role label and brand color."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import app_kit as kit  # noqa: E402
import contrast_check as contrast  # noqa: E402
import pa_build as pb  # noqa: E402
import shadcn  # noqa: E402

CORNERS = ("RadiusTopLeft", "RadiusTopRight", "RadiusBottomLeft", "RadiusBottomRight")


def walk(node):
    yield node
    for kid in node["children"]:
        yield from walk(kid)


def named(node, name):
    return next(n for n in walk(node) if n["name"] == name)


def register(light=None, dark=None, **look):
    """Register a theme the way an app does before it builds any control."""
    return pb.app_startup(kit.theme_mode({**kit.LIGHT_PALETTE, **(light or {})}, **look),
                          kit.theme_mode({**kit.DARK_PALETTE, **(dark or {})}, **look),
                          kit.ICONS, kit.LIGHT_HEX, kit.DARK_HEX)


class KitCase(unittest.TestCase):
    def setUp(self):
        register()
        self.addCleanup(register)

    def radii(self, node):
        values = {node["props"].get(corner) for corner in CORNERS}
        self.assertEqual(len(values), 1, node["name"])
        return values.pop()


class ProjectScripts(unittest.TestCase):
    def test_page_padding_stays_for_the_build_scripts_of_projects(self):
        self.assertEqual("If(App.Width >= 640, 24, 16)", kit.PAD)


class LibraryRadius(KitCase):
    def test_a_number_is_written_as_before(self):
        self.assertEqual(shadcn.component("Button", "Save", theme={"radius": 4})[0]["props"]["RadiusTopLeft"], "=4")
        self.assertEqual(shadcn.component("Card", "Info", theme={"panelRadius": 0})[0]["props"]["RadiusTopLeft"], "=0")

    def test_a_formula_is_accepted_for_controls_and_panels(self):
        for text in ("varTheme.Radius.M", "=varTheme.Radius.M", "If(App.Width < 640, 8, 12)"):
            with self.subTest(text=text):
                theme = {"radius": text, "panelRadius": text}
                self.assertEqual(self.radii(shadcn.component("Button", "Save", theme=theme)[0]), "=" + text.lstrip("="))
                self.assertEqual(self.radii(shadcn.component("Card", "Info", theme=theme)[0]), "=" + text.lstrip("="))

    def test_any_other_value_raises(self):
        for key in ("radius", "panelRadius"):
            for value in (-1, 1.5, None, True, "", "  ", "=", "8", "8px", "-varTheme.Radius.M", ["8"]):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    shadcn.component("Button", "Save", theme={key: value})


class ThemeMode(KitCase):
    def test_the_defaults_keep_the_record(self):
        mode = kit.theme_mode(kit.LIGHT_PALETTE)
        self.assertEqual(mode["Font"], "Font.'Segoe UI'")
        self.assertEqual(mode["Radius"], {"S": 6, "M": 8, "L": 12})
        self.assertEqual(mode["Color"]["Background"], mode["Color"]["Surface"])
        self.assertEqual(mode, kit.theme_mode(kit.LIGHT_PALETTE, radii=(6, 8, 12), font="Segoe UI", canvas=None))

    def test_custom_radii_font_and_canvas(self):
        mode = kit.theme_mode(kit.LIGHT_PALETTE, radii=(0, 14, 24), font="Lato", canvas="#FAF6EF")
        self.assertEqual(mode["Radius"], {"S": 0, "M": 14, "L": 24})
        self.assertEqual(mode["Font"], "Font.Lato")
        self.assertEqual(mode["Color"]["Background"], "RGBA(250, 246, 239, 1)")
        base = kit.theme_mode(kit.LIGHT_PALETTE)
        for key in ("Font", "Radius"):
            mode.pop(key), base.pop(key)
        mode["Color"].pop("Background"), base["Color"].pop("Background")
        self.assertEqual(mode, base)

    def test_invalid_looks_raise(self):
        for look in ({"radii": (6, 8)}, {"radii": (6, -8, 12)}, {"radii": ("6", 8, 12)}, {"font": ""},
                     {"font": "Bad'Font"}, {"canvas": "white"}, {"canvas": "#FFF"}):
            with self.subTest(look=look), self.assertRaises(ValueError):
                kit.theme_mode(kit.LIGHT_PALETTE, **look)


class AdapterRadii(KitCase):
    def adapters(self):
        inputs = [kit.text_input(f"txtField{i}", '""', "", "Name") for i in range(6)]
        launch, panel = kit.release_history(2)
        yield from (
            kit.button("btnSave", "Save", "Back()"), kit.icon_button("Add", "Back", "Add", "Back()"),
            kit.icon_only("Edit", "Back", "Edit", "Back()"), kit.text_input("txtName", '""', "", "Name"),
            kit.text_input("txtNotes", '""', "", "Notes", multiline=True),
            kit.dropdown("drpState", '["A"]', '"A"', "State"), kit.date_input("dteDay", "Today()", "Day"),
            kit.search_box("Search", "Search", "Search"), kit.tab_bar("Tabs", ["One"], "varTab", lambda t: "Back()"),
            kit.dialog_card("Dialog", [kit.T("lblBody", "Body")]),
            kit.alert_dialog("Alert", "varAsk", '"Title"', '"Body"', "Yes", "Back()", "Back()"),
            kit.theme_choice(), kit.form_actions("Cancel", "Back()", "Save", "Back()"),
            kit.return_button("Return", "Return", "Back()"),
            kit.nav_item("HomeTab", next(iter(kit.ICONS)), "Home", "false", True, 120),
            kit.profile_trigger(), kit.profile_menu(), launch, panel,
            kit.filter_panel("Few", "Few", inputs[:1], "Back()", "Back()", "varFew", "Set(varFew, false)"),
            kit.filter_panel("Many", "Many", inputs, "Back()", "Back()", "varMany", "Set(varMany, false)"),
        )

    def test_no_adapter_writes_a_literal_scale_radius(self):
        for root in self.adapters():
            for node in walk(root):
                for corner in CORNERS:
                    value = node["props"].get(corner)
                    if value in ("=6", "=8", "=12"):
                        self.assertEqual(node["props"]["Height"], f"={2 * int(value[1:])}", node["name"])

    def test_each_role_keeps_its_step(self):
        alert = kit.alert_dialog("Alert", "varAsk", '"Title"', '"Body"', "Yes", "Back()", "Back()")
        for node, step in ((kit.button("btnSave", "Save", "Back()"), "M"), (kit.theme_choice(), "M"),
                           (named(alert, "conAlertCard"), "L"), (named(alert, "btnAlertConfirm"), "M"),
                           (named(kit.profile_trigger(), "btnProfileOpen"), "M"), (kit.profile_trigger(), "M"),
                           (named(kit.release_history(1)[1], "conNewsPanel"), "L"),
                           (kit.nav_item("HomeTab", next(iter(kit.ICONS)), "Home", "false", True, 120), "M")):
            with self.subTest(node=node["name"]):
                self.assertEqual(self.radii(node), f"=varTheme.Radius.{step}")

    def test_pills_and_circles_stay_numeric(self):
        badge = kit.badge("State", '"Open"', "=varTheme.Color.Ink", "=varTheme.Color.Soft", "=varTheme.Color.Border")
        self.assertEqual(self.radii(badge), "=13")
        self.assertEqual(self.radii(named(kit.release_history(1)[1], "conReleaseKind1")), "=12")
        self.assertEqual(self.radii(kit.avatar("Me", "varMe.FullName")), "=16.0")


class Profile(KitCase):
    def test_the_defaults_read_role_and_module_color(self):
        previous, kit.PROFILE_COLOR = kit.PROFILE_COLOR, "myAccount.Color"
        try:
            for node, face in ((kit.profile_trigger(), "avaAccount"), (kit.profile_menu(), "avaMeAv")):
                self.assertIn("Coalesce(myAccount.Color,", named(node, face)["props"]["Fill"])
        finally:
            kit.PROFILE_COLOR = previous
        self.assertEqual(named(kit.profile_trigger(), "lblAccountRole")["props"]["Text"], "=varRole")
        self.assertNotIn("myAccount", named(kit.profile_trigger(), "avaAccount")["props"]["Fill"])

    def test_custom_role_text_and_color(self):
        label = 'Switch(varRole, "Admin", "Coordinación", "")'
        for text in (label, "=" + label):
            trigger = kit.profile_trigger("false", role_fx=text, color_fx="varPerson.Tint")
            self.assertEqual(named(trigger, "lblAccountRole")["props"]["Text"], "=" + label)
        self.assertIn("Coalesce(varPerson.Tint,", named(trigger, "avaAccount")["props"]["Fill"])
        self.assertIn("Coalesce(varPerson.Tint,",
                      named(kit.profile_menu(color_fx="varPerson.Tint"), "avaMeAv")["props"]["Fill"])


class FormActions(KitCase):
    def save(self, text):
        return named(kit.form_actions("Cancelar", "Back()", text, "Back()"), "conSave")

    def test_a_literal_is_as_wide_as_its_text_needs(self):
        need = kit.label_width.width("Guardar") + 22 + 2 * kit.label_width.SIDE
        self.assertLess(abs(float(self.save("Guardar")["props"]["Width"][1:]) - need), 2)

    def test_a_formula_is_sized_for_its_longest_text(self):
        fx = '=If(IsBlank(varOrderId), "Crear", "Guardar cambios")'
        node = self.save(fx)
        self.assertEqual(named(node, "btnSave")["props"]["Text"], fx)
        self.assertEqual(node["props"]["Width"], self.save("Guardar cambios")["props"]["Width"])

    def test_escaped_quotes_count_once_and_the_width_is_capped(self):
        self.assertEqual(self.save('=If(a, "Ok", "Cerrar ""A""")')["props"]["Width"], self.save('Cerrar "A"')["props"]["Width"])
        self.assertEqual(self.save(f'="{"x" * 80}"')["props"]["Width"], "=208")

    def test_a_formula_without_texts_takes_the_maximum(self):
        self.assertEqual(self.save("=varSaveText")["props"]["Width"], "=208")


BRAND_LIGHT = dict(primary="#C2410C", primaryText="#9A3412", ink="#0B1F3A", danger="#C81E1E", dangerHover="#A31515")
BRAND_DARK = dict(primary="#EA580C", primaryText="#FDBA74", ink="#F1F5FA")


class BrandColor(KitCase):
    """Navigation takes its tints, label and glyph from the registered theme."""

    def nav(self, active=True, compact=False):
        node = kit.nav_item("HomeTab", "Users", "Home", "false", active, 120, compact)
        return node, named(node, "btnHomeTab")["props"], named(node, "imgHomeTab")["props"]["Image"]

    def test_without_a_brand_everything_is_neutral(self):
        node, target, image = self.nav()
        self.assertEqual(node["props"]["Fill"], "=If(varDarkMode,RGBA(94,94,100,0.18),RGBA(63,63,70,0.18))")
        self.assertEqual((target["HoverFill"], target["PressedFill"]), ("=If(varDarkMode,RGBA(94,94,100,0.05),RGBA(63,63,70,0.05))", "=If(varDarkMode,RGBA(94,94,100,0.10),RGBA(63,63,70,0.10))"))
        self.assertEqual(target["Color"], "=If(varDarkMode,varTheme.Color.Primary.Text,RGBA(52,52,57,1))")
        self.assertIn("A6A6AA", image)
        self.assertIn("343439", image)
        rest = self.nav(active=False)[1]
        self.assertEqual((rest["HoverFill"], rest["PressedFill"]), ("=If(varDarkMode,RGBA(94,94,100,0.10),RGBA(63,63,70,0.10))", "=If(varDarkMode,RGBA(94,94,100,0.16),RGBA(63,63,70,0.16))"))

    def test_a_brand_replaces_every_neutral(self):
        register(BRAND_LIGHT, BRAND_DARK)
        for active in (True, False):
            for compact in (True, False):
                node, target, image = self.nav(active, compact)
                text = str([n["props"] for n in walk(node)])
                for own in ("63,63,70", "94,94,100", kit.NEUTRAL[1:]):
                    self.assertNotIn(own, text)
        node, target, image = self.nav()
        self.assertEqual(node["props"]["Fill"], "=If(varDarkMode,RGBA(234,88,12,0.18),RGBA(194,65,12,0.18))")
        self.assertEqual(target["HoverFill"], "=If(varDarkMode,RGBA(234,88,12,0.05),RGBA(194,65,12,0.05))")
        self.assertIn("FDBA74", image)

    def test_glyphs_follow_the_ink(self):
        register(BRAND_LIGHT, BRAND_DARK)
        for node in (kit.return_button("Return", "Return", "Back()"), self.nav(active=False)[0]):
            image = next(n for n in walk(node) if n["control"].startswith("Image@"))["props"]["Image"]
            self.assertIn("F1F5FA", image)
            self.assertIn("0B1F3A", image)

    def test_the_tint_survives_emission(self):
        register(BRAND_LIGHT, BRAND_DARK)
        text = "\n".join(pb._emit(self.nav()[0], 0))
        self.assertIn("RGBA(194,65,12,0.05)", text)
        self.assertNotIn("RGBA(100, 100, 100, 0.12)", text)

    def test_selected_destination_contrast(self):
        for look in ({}, {"light": BRAND_LIGHT, "dark": BRAND_DARK}):
            register(**look)
            node, target, _ = self.nav()
            for mode, theme in (("Light", pb.THEME), ("Dark", pb.THEME_DARK)):
                def color(fx):
                    fx = fx.lstrip("=")
                    if fx.startswith("If("):
                        dark, light = re.fullmatch(r"If\(varDarkMode,(.*?\)|[\w.]+),(RGBA\(.*\))\)", fx).groups()
                        fx = dark if mode == "Dark" else light
                    return contrast.literal(theme["Color"]["Primary"]["Text"] if fx.startswith("varTheme") else fx)
                for bar in ("Surface", "Soft"):
                    chip = contrast.over(color(node["props"]["Fill"]), contrast.literal(theme["Color"][bar]))
                    for state in (chip, *(contrast.over(color(target[k]), chip) for k in ("HoverFill", "PressedFill"))):
                        self.assertGreaterEqual(contrast.ratio(color(target["Color"]), state), 4.5, (mode, bar))


class DangerConfirm(KitCase):
    def confirm(self):
        node = kit.alert_dialog("Alert", "varAsk", '"Title"', '"Body"', "Yes", "Back()", "Back()")
        return named(node, "btnAlertConfirm")["props"]

    def test_the_fill_is_the_theme_token(self):
        props = self.confirm()
        self.assertEqual(props["Fill"], "=varThemes.Light.Color.Danger.Hover")
        self.assertEqual(pb.THEME["Color"]["Danger"]["Hover"], "RGBA(185, 28, 28, 1)")   # today's red
        register({"dangerHover": "#7A1FA2"})
        self.assertIn("RGBA(101, 26, 134, 1)", self.confirm()["HoverFill"])

    def test_white_text_is_readable_in_both_modes(self):
        props = self.confirm()
        fill = pb.THEME["Color"]["Danger"]["Hover"]
        for value in (fill, props["HoverFill"], props["PressedFill"]):
            self.assertGreaterEqual(contrast.ratio(contrast.WHITE, contrast.literal(value)), 4.5)


class DangerButton(KitCase):
    """The filled danger button takes its red from the same place as the confirm button of alert_dialog."""

    def looks(self):
        node = kit.icon_button("Drop", "Users", "Drop", "Back()", "danger")
        return kit.button("btnDrop", "Drop", "Back()", "danger")["props"], named(node, "btnDrop")["props"]

    def test_it_matches_the_alert_dialog(self):
        for palette in ({}, {"dangerHover": "#7A1FA2"}):
            register(palette)
            alert = kit.alert_dialog("Alert", "varAsk", '"Title"', '"Body"', "Yes", "Back()", "Back()")
            confirm = named(alert, "btnAlertConfirm")["props"]
            for props in self.looks():
                for key in ("Fill", "HoverFill", "PressedFill"):
                    self.assertEqual(props[key], confirm[key], key)

    def test_the_white_label_is_readable_in_both_modes(self):
        for props in self.looks():
            self.assertEqual(props["Color"], "=varTheme.Color.White")
            for mode, theme in (("Light", pb.THEME), ("Dark", pb.THEME_DARK)):
                for key in ("Fill", "HoverFill", "PressedFill"):
                    fx = props[key].lstrip("=")
                    record = {"varTheme.": theme, "varThemes.Light.": pb.THEME, "varThemes.Dark.": pb.THEME_DARK}
                    for prefix, value in record.items():
                        if fx.startswith(prefix):
                            for part in fx[len(prefix):].split("."):
                                value = value[part]
                            fx = value
                            break
                    self.assertGreaterEqual(contrast.ratio(contrast.WHITE, contrast.literal(fx)), 4.5, (mode, key))

    def test_the_other_danger_kinds_keep_their_look(self):
        for kind in ("dangerOutline", "dangerGhost"):
            self.assertNotIn("varThemes", str(kit.button("btnDrop", "Drop", "Back()", kind)["props"]))

    def test_red_text_is_readable_on_its_red_tint(self):
        for theme, step in ((pb.THEME, "Hover"), (pb.THEME_DARK, "Base")):         # the two sides of DANGER_TEXT
            ink = contrast.literal(theme["Color"]["Danger"][step])
            surface = contrast.literal(theme["Color"]["Surface"])
            for tint in (theme["Color"]["Danger"]["Soft"], theme["Color"]["Surface"]):
                self.assertGreaterEqual(contrast.ratio(ink, contrast.over(contrast.literal(tint), surface)), 4.5, (step, tint))
        for kind in ("dangerOutline", "dangerGhost"):
            props = kit.button("btnDrop", "Drop", "Back()", kind)["props"]
            for key in ("Color", "HoverColor", "PressedColor"):
                self.assertEqual(props[key], "=" + kit.DANGER_TEXT, (kind, key))


class NavigationBar(KitCase):
    def test_a_primary_that_differs_per_mode_validates_without_navigation_warnings(self):
        init = register(BRAND_LIGHT, BRAND_DARK)
        items = [kit.nav_item("HomeTab", "Users", "Inicio", "Set(varTab, 1)", True, 120),
                 kit.nav_item("TeamTab", "Users", "Equipo", "Set(varTab, 2)", False, 120)]
        self.assertIn("If(varDarkMode,", items[0]["props"]["Fill"])
        bar = kit.child(kit.H("conTopBar", items, 8, h=64, pad=(8, 16, 8, 16), fill="=varTheme.Color.Surface"), 0, "Stretch")
        body = kit.V("conBody", [kit.T("lblTitle", "Inicio", "Title")], 8, pad=(24, 24, 24, 24))
        root = kit.V("conRoot", [bar, kit.child(body, 1)], x=0, y=0, w="Parent.Width", h="Parent.Height")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Nav.pa.yaml"
            pb.write_app([pb.screen("scrHome", [root], fill="=varTheme.Color.Background", subject="Home")], path, init,
                         palette=kit.LIGHT_HEX)
            run = subprocess.run([sys.executable, "-B", str(CORE / "validate/validate.py"), "--strict", str(path)],
                                 capture_output=True, text=True)
        self.assertIn("0 error(s), 0 warning(s)", run.stdout, run.stdout)


class CenteredRows(KitCase):
    """Studio stretches a container inside a row unless the container itself is centered (screenshot, 2026-12-21)."""
    CENTER = "=AlignInContainer.Center"

    def align(self, row, name="conInner"):
        """The alignment as written in the YAML."""
        block = "\n".join(pb._emit(row, 0)).split(f"- {name}:")[1].split("- con")[0]
        found = re.search(r"AlignInContainer: (.*)", block)
        return found and found[1]

    def test_a_container_with_height_is_centered(self):
        inner = kit.V("conInner", [], h=44)
        row = kit.H("conRow", [inner], h=64)
        self.assertEqual(inner["props"]["AlignInContainer"], self.CENTER)
        self.assertEqual(self.align(row), self.CENTER)

    def test_child_after_the_row_gives_the_same_result(self):
        before = kit.H("conRow", [kit.child(kit.V("conInner", []), 1, h=44)], h=64)
        inner = kit.V("conInner", [])
        after = kit.H("conRow", [inner], h=64)
        kit.child(inner, 1, h=44)
        self.assertEqual(self.align(before), self.CENTER)
        self.assertEqual(self.align(after), self.CENTER)
        kit.child(inner, 1, "Start")
        self.assertEqual(self.align(after), "=AlignInContainer.Start")

    def test_everything_else_is_left_alone(self):
        formula = "=If(App.Width < 640, LayoutDirection.Vertical, LayoutDirection.Horizontal)"
        cases = {
            "own alignment": (kit.H("conRow", [kit.child(kit.V("conInner", [], h=44), 0, "Stretch")]),
                              "=AlignInContainer.Stretch"),
            "no height": (kit.H("conRow", [kit.V("conInner", [])]), None),
            "vertical": (pb.auto("conRow", [kit.V("conInner", [], h=44)], "V", align="Center"), None),
            "stretch row": (kit.H("conRow", [kit.V("conInner", [], h=44)], align="Stretch"), None),
            "formula": (pb.auto("conRow", [kit.V("conInner", [], h=44)], formula, align="Center"), None),
        }
        for label, (row, expected) in cases.items():
            with self.subTest(label):
                self.assertEqual(self.align(row), expected)
        leaf = kit.T("lblName", "Name", "Label")
        kit.H("conRow", [leaf])
        self.assertNotIn("AlignInContainer", leaf["props"])

    def test_emission_does_not_change_the_node(self):
        inner = kit.V("conInner", [])
        row = kit.H("conRow", [inner])
        inner["props"]["Height"] = "=44"
        self.assertEqual(self.align(row), self.CENTER)
        self.assertNotIn("AlignInContainer", inner["props"])


class OpenTab(KitCase):
    """The open tab was told only by color and a line (templates check, N9, 2026-12-21)."""

    def parts(self, **kw):
        bar = kit.tab_bar("Tabs", ["Datos", "Entregas"], "varTab", lambda t: f'Set(varTab, "{t}")', **kw)
        return [tab["children"] for tab in bar["children"]]

    def test_the_open_tab_says_so(self):
        for (button, line), label in zip(self.parts(), ("Datos", "Entregas")):
            self.assertEqual(button["props"]["Tooltip"],
                             f'=If(varTab = "{label}", Self.Text & ", " & "pestaña abierta", "")')
            self.assertEqual(line["props"]["AccessibleLabel"], f"={button['name']}.Tooltip")
            self.assertEqual(line["props"]["Visible"], f'=varTab = "{label}"')

    def test_the_text_can_be_replaced(self):
        for text, formula in (("selected", '"selected"'), ('the "open" one', '"the ""open"" one"'), ("=varOpenText", "varOpenText")):
            with self.subTest(text=text):
                self.assertIn(f'Self.Text & ", " & {formula}, "")', self.parts(open_text=text)[0][0]["props"]["Tooltip"])

    def test_the_rest_of_the_tab_is_unchanged(self):
        button, line = self.parts()[0]
        self.assertEqual((button["focus_role"], button["props"]["FocusedBorderThickness"]), ("underline-tab", "=0"))
        self.assertNotIn("OnSelect", line["props"])


class RegisteredModes(KitCase):
    def test_both_modes_are_kept(self):
        register(BRAND_LIGHT, BRAND_DARK)
        self.assertIn("194, 65, 12", pb.THEME["Color"]["Primary"]["Base"])
        self.assertIn("234, 88, 12", pb.THEME_DARK["Color"]["Primary"]["Base"])

    def test_a_single_theme_serves_both_modes(self):
        pb.use_theme(kit.theme_mode({**kit.LIGHT_PALETTE, **BRAND_LIGHT}))
        self.assertEqual(pb.THEME_DARK, pb.THEME)

    def test_only_translucent_pairs_pass_through_an_icon_button(self):
        for hover, kept in (("=If(varDarkMode,RGBA(1,2,3,0.10),RGBA(4,5,6,0.10))", True),
                            ("=If(varDarkMode,RGBA(1,2,3,1),RGBA(4,5,6,0.10))", False),
                            ("=If(varDarkMode,RGBA(1,2,3,0.10),RGBA(4,5,6,1))", False)):
            node = kit.icon_button("Add", "Users", "Add", "Back()", "ghost")
            named(node, "btnAdd")["props"]["HoverFill"] = hover
            with self.subTest(hover):
                self.assertEqual(hover[1:] in "\n".join(pb._emit(node, 0)), kept)


if __name__ == "__main__":
    unittest.main()
