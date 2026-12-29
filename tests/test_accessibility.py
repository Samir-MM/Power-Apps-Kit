"""Regression coverage for Studio checker findings and the limits of static checks."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import MappingProxyType
import re
import sys
import tempfile
import unittest

import yaml

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import pa_build as pb
import app_kit as kit
import validate as val


class QualityTests(unittest.TestCase):
    def inspect_controls(self, controls, roles=MappingProxyType({})):
        root = yaml.compose(yaml.safe_dump(controls))
        rep = val.Report("demo")
        rep.focus_roles = roles  # None: no manifest
        capture = StringIO()
        with redirect_stdout(capture):
            val.check_performance(root, rep)
            rep.summary()
        return rep, capture.getvalue()

    def test_missing_names_focus_and_keyboard(self):
        rep, log = self.inspect_controls([
            {"lblName": {"Control": "ModernText", "Properties": {"Text": '="Title"'}}},
            {"galOrders": {"Control": "Gallery", "Properties": {"FocusedBorderThickness": "=0"}}},
            {"btnClose": {"Control": "Classic/Button", "Properties": {"Text": '=""', "TabIndex": "=-1"}}},
            {"imgDecor": {"Control": "Image", "Properties": {"AccessibleLabel": '=""'}}},
        ])
        self.assertEqual(rep.warnings, 6, log)
        for term in ("lblName.AccessibleLabel", "galOrders.TabIndex", "galOrders.FocusedBorderThickness",
                     "galOrders.AccessibleLabel", "btnClose.Tooltip", "btnClose.TabIndex", "Studio: PENDING"):
            self.assertIn(term, log)
        self.assertNotIn("imgDecor", log)

    def test_semantics_without_mutation(self):
        label = pb.line("lblRow", "=ThisItem.Title", 14)
        self.assertEqual(pb.accessible_props(label)["AccessibleLabel"], "=Self.Text")
        gallery = pb.gallery("galOrders", "=colOrders", 40, 0, 0, 200, 180, [label], label="Pedidos")
        original = gallery["props"].copy()
        p = pb.accessible_props(gallery)
        self.assertEqual(p["AccessibleLabel"], '="Pedidos"')
        self.assertEqual(p["TabIndex"], "=0")
        self.assertEqual(p["FocusedBorderThickness"], "=1")
        self.assertEqual(gallery["props"], original)

    def test_one_stop_per_action(self):
        icon = pb.image("imgOpen", "=varIcon", 4, 4, 16, 16, "", onselect="Select(btnOpen)")
        button = pb.overlay_button("btnOpen", 0, 0, 24, 24, "Set(varOpen,true)", "#FFFFFF", tip="Abrir")
        siblings = [button, icon]
        forwarded = pb.accessible_props(icon, siblings)
        self.assertEqual(forwarded["TabIndex"], "=-1")
        self.assertEqual(forwarded["AccessibleLabel"], "=btnOpen.Tooltip")
        self.assertEqual(forwarded["OnSelect"], "=Select(btnOpen)")
        self.assertEqual(pb.accessible_props(icon)["TabIndex"], "=0")
        icon["covered"] = True
        self.assertNotIn("OnSelect", pb.accessible_props(icon, [icon, button]))
        rep, log = self.inspect_controls([{"imgOpen": {"Control": "Image", "Properties": forwarded}},
                                          {"btnOpen": {"Control": "Classic/Button", "Properties": pb.accessible_props(button)}}])
        self.assertEqual(rep.warnings, 1, log)
        self.assertIn("forwarded icon", log)
        forwarded["TabIndex"] = "=0"
        _, log = self.inspect_controls([{"imgOpen": {"Control": "Image", "Properties": forwarded}},
                                        {"btnOpen": {"Control": "Classic/Button", "Properties": pb.accessible_props(button)}}])
        self.assertIn("duplicate keyboard stop", log)

    def test_button_icon_layers(self):
        button = pb.button("btnSave", "Guardar", 1, 1, 120, 36, 14, "#FFFFFF", "#0F766E", "Set(varSaved,true)")
        icon = pb.image("imgSave", "=varIcon", 8, 10, 16, 16, "", onselect="Select(btnSave)")
        icon["button_icon"] = True
        frame = pb.manual("conSave", [button, icon], w=122, h=38)
        bg, picture, hit = pb._icon_layers(frame)
        self.assertEqual(bg["props"]["Fill"], button["props"]["Fill"])
        for key in ("X", "Y", "Width", "Height", *pb.radius(0)):
            self.assertEqual(bg["props"][key], button["props"][key])
        self.assertNotIn("OnSelect", picture["props"])
        self.assertEqual(hit["props"]["OnSelect"], button["props"]["OnSelect"])
        self.assertEqual(hit["props"]["Fill"], "=RGBA(0, 0, 0, 0)")
        self.assertIn("OnSelect", icon["props"])
        button["props"]["Fill"] = "=RGBA(0,0,0,0)"
        self.assertEqual(len(pb._icon_layers(frame)), 2)

    def test_focus_uses_palette_and_preserves_custom_style(self):
        for palette in (kit.LIGHT_PALETTE, kit.DARK_PALETTE):
            focus = kit.theme_mode(palette)["Color"]["Focus"]
            self.assertEqual(focus, kit.rgba(pb._mix(palette["muted"], palette["surface"], .2)))
            self.assertEqual(kit.theme_mode(dict(palette, focus="#123456"))["Color"]["Focus"], kit.rgba("#123456"))
        node = pb.button("btnCheck", "Check", 0, 0, 80, 32, 14, "#FFFFFF", "#111111", "Set(varOk,true)")
        self.assertEqual(pb.accessible_props(node)["FocusedBorderThickness"], "=1")
        node["props"].update(FocusedBorderThickness="=3", FocusedBorderColor="=Color.Red")
        self.assertEqual(pb.accessible_props(node)["FocusedBorderThickness"], "=3")
        self.assertEqual(pb.accessible_props(node)["FocusedBorderColor"], "=Color.Red")

    def test_toggle_and_pure_table(self):
        for external, show in [(True, "=false"), (False, "=true")]:
            p = kit.toggle("tglWork", "true", "Laborables", "Set(varWork, Self.Value)", external_label=external)["props"]
            self.assertEqual(p["ShowLabel"], show)
            if external:
                self.assertEqual(p["Width"], "=54")
        table = kit.sample_table([{"Id": 7, "Fecha": "2026-12-01"}])
        self.assertIn("ID: 7, Fecha: Date(2026, 12, 1)", table)
        self.assertNotIn("Collect", table)

    def test_expanded_gallery_exception_is_scoped(self):
        gal = kit.expanded_gallery(pb.gallery("galStats", "=colStats", 40, 0, 0, 300, 120, [], label="Stats"))
        props = pb.accessible_props(gal)
        self.assertEqual((props["TabIndex"], props["FocusedBorderThickness"]), ("=-1", "=0"))
        controls = [{"galStats": {"Control": "Gallery", "Properties": props}}]
        roles = {"galStats": "read-only"}
        self.assertEqual(self.inspect_controls(controls, roles)[0].warnings, 0)
        self.assertGreater(self.inspect_controls(controls)[0].warnings, 0)
        props["ShowScrollbar"] = "=true"
        self.assertGreater(self.inspect_controls(controls, roles)[0].warnings, 0)
        gal["props"]["OnSelect"] = "=Set(varX, true)"
        with self.assertRaises(ValueError):
            pb.accessible_props(gal)

    def test_a_row_must_end_before_the_scrollbar(self):
        def log(width, x="=6", bar="=true"):
            button = {"btnRow": {"Control": "Classic/Button", "Properties": {
                "Text": '=""', "Tooltip": '="Open"', "OnSelect": "=true", "X": x, "Width": width}}}
            return self.inspect_controls([{"galList": {"Control": "Gallery", "Children": [button], "Properties": {
                "ShowScrollbar": bar, "AccessibleLabel": '="List"'}}}])[1]
        text = "under its scrollbar"
        self.assertIn(text, log("=galList.Width - 12"))
        self.assertNotIn(text, log("=galList.Width - 12", bar="=false"))
        self.assertNotIn(text, log("=galList.Width - 26"))
        self.assertNotIn(text, log("=Parent.Width - 1", x="=0"))      # its parent may be a container of the row
        self.assertNotIn(text, log(f"=galList.Width - 6 - {kit.row_gutter('galList', 96)}"))

    def test_scrolling_gallery_leaves_focus_to_its_buttons(self):
        def rows(kids, **extra):
            gal = kit.expanded_gallery(pb.gallery("galCards", "=colCards", 40, 0, 0, 300, 120, kids, label="Cards"),
                                       child_actions=True)
            gal["props"].update(ShowScrollbar="=true", **extra)
            return {"galCards": {"Control": "Gallery", "Properties": pb.accessible_props(gal), "Children": kids}}
        button = {"btnCard": {"Control": "Classic/Button", "Properties": {
            "Text": "=ThisItem.Title", "OnSelect": "=Set(varCard, ThisItem.ID)", "TabIndex": "=0",
            "FocusedBorderThickness": "=1"}}}
        inner = {"galInner": {"Control": "Gallery", "Children": [button], "Properties": {
            "AccessibleLabel": '="Inner"', "Selectable": "=false", "TabIndex": "=-1", "FocusedBorderThickness": "=0"}}}
        roles = {"galCards": "child-actions", "galInner": "child-actions"}
        for kids in ([button], [inner]):
            rep, log = self.inspect_controls([rows(kids)], roles)
            self.assertEqual(rep.warnings, 0, log)
        self.assertGreater(self.inspect_controls([rows([])], roles)[0].warnings, 0)

    def test_an_expanded_read_only_gallery_may_hold_one_with_buttons(self):
        button = {"btnCard": {"Control": "Classic/Button", "Properties": {
            "Text": "=ThisItem.Title", "OnSelect": "=Set(varCard, ThisItem.ID)", "TabIndex": "=0",
            "FocusedBorderThickness": "=1"}}}
        quiet = {"Selectable": "=false", "TabIndex": "=-1", "FocusedBorderThickness": "=0", "ShowScrollbar": "=false"}
        inner = {"galInner": {"Control": "Gallery", "Children": [button],
                              "Properties": {"AccessibleLabel": '="Inner"', **quiet}}}
        outer = {"galOuter": {"Control": "Gallery", "Children": [inner],
                              "Properties": {"AccessibleLabel": '="Outer"', **quiet}}}
        rep, log = self.inspect_controls([outer], {"galOuter": "read-only", "galInner": "child-actions"})
        self.assertEqual(rep.warnings, 0, log)

    def test_without_a_manifest_a_plain_gallery_gets_one_warning(self):
        plain = {"galPlain": {"Control": "Gallery", "Children": [], "Properties": {"AccessibleLabel": '="Plain"'}}}
        rep, log = self.inspect_controls([plain], None)
        self.assertEqual(rep.warnings, 1, log)
        self.assertIn("missing keyboard stop", log)

    def test_only_real_theme_choices(self):
        seg = kit.theme_choice()
        buttons = [item["children"][0]["props"] for item in seg["children"]]
        self.assertEqual([p["Text"] for p in buttons], ['="Claro"', '="Oscuro"'])
        for button, mode in zip(buttons, ("false", "true")):
            self.assertIn(f"Set(varDarkMode, {mode})", button["OnSelect"])
            self.assertIn(f"= {mode}", button["Fill"])
        _, log = self.inspect_controls([{"btnThemeSystem": {"Control": "Classic/Button", "Properties":
            {"Text": '="Sistema"', "OnSelect": "=Set(varDarkMode, false)"}}}])
        self.assertIn("simulated System", log)

    def test_borderless_tabs_keep_keyboard_navigation(self):
        tab = kit.tab_bar("Test", ["Overview"], "varTab", lambda _: 'Set(varTab, "Overview")')
        button, bar = tab["children"][0]["children"]
        props = pb.accessible_props(button)
        self.assertEqual((props["FocusedBorderThickness"], props["TabIndex"]), ("=0", "=0"))
        controls = [{button["name"]: {"Control": "Classic/Button", "Properties": props}},
                    {bar["name"]: {"Control": "Rectangle", "Properties": bar["props"]}}]
        roles = {button["name"]: button["focus_role"]}
        rep, log = self.inspect_controls(controls, roles)
        self.assertEqual(rep.warnings, 0, log)
        self.assertIn("intentional borderless", log)
        self.assertGreater(self.inspect_controls(controls[:1], roles)[0].warnings, 0)
        props["TabIndex"] = "=-1"
        self.assertGreater(self.inspect_controls(controls, roles)[0].warnings, 0)

    def test_usage_ignores_quoted_and_commented_code(self):
        rep = val.Report("demo")
        init = 'Set(varOld; 1);; Set(varRead; 2);; ClearCollect(colStatic; Table());; ClearCollect(colEdit; Table())'
        action = '=If(varRead, Patch(colEdit, ThisItem, {})); Notify("varOld"); // Clear(colStatic)'
        val.check_usage([("scr", "btn", "Classic/Button", "OnSelect", 1, action, None)], init, None, rep)
        self.assertEqual(sorted(n for names in rep.reviews.values() for n in names), ["colStatic", "varOld"])

    def untyped(self, *actions, startup="", path=None):
        rep, log = val.Report("demo"), StringIO()
        with redirect_stdout(log):
            val.check_untyped([("scr", "btn", "Classic/Button", "OnSelect", i, "=" + a, None) for i, a in enumerate(actions, 1)],
                              startup, path, rep)
        return re.findall(r"variable '(\w+)' only receives", log.getvalue())

    def test_a_variable_that_only_receives_blank_has_no_type(self):
        leave = "Set(varLeave, Blank())"
        for want, actions in [
                (["varLeave"], [leave, "Set(varLeave; Blank());; Set(varOpen; false)"]),
                (["locItem"], ["UpdateContext({locItem: Blank(), locOpen: true})"]),
                (["varLeave"], ["Set(varLeave, If(varOpen, Blank()))"]),
                (["varLeave"], ["Set(varLeave, Switch(varTab, 1, Blank(), 2, Blank(), Blank()))"]),
                (["varLeave", "varCopy"], [leave, "Set(varCopy, varLeave)"]),
                ([], [leave, 'Set(varLeave, "scrHome")']),
                ([], [leave, "Set(varleave, ThisItem)"]),
                ([], ["Set(varLeave, If(varOpen, Blank(), 1))"]),
                ([], ["Set(varLeave, Switch(varTab, 1, Blank(), 7))"]),
                ([], [leave, "Set(varLeave, LookUp(colA, ID = 1))"]),
                ([], ["UpdateContext({locItem: Blank()})", "Navigate(scrB, ScreenTransition.None, {locItem: 2})"])]:
            with self.subTest(actions=actions):
                self.assertEqual(self.untyped(*actions), want)
        self.assertEqual(self.untyped("Notify(varLeave)", startup="Set(varLeave; Blank());; Set(varOpen; 1)"), ["varLeave"])

    def test_the_type_can_come_from_another_file_of_the_app(self):
        with tempfile.TemporaryDirectory() as tmp:
            here = Path(tmp) / "Home.pa.yaml"
            self.assertEqual(self.untyped("Set(varItem, Blank())", path=here), ["varItem"])
            (Path(tmp) / "List.pa.yaml").write_text("Screens:\n  scrList:\n    Properties:\n      OnVisible: =Set(varItem, First(colItems))\n")
            self.assertEqual(self.untyped("Set(varItem, Blank())", path=here), [])
            (Path(tmp) / "Home.Formulas.txt").write_text("Abrir(id: Number): Void = {\n    Set(varOther; id)\n};;")
            self.assertEqual(self.untyped("Set(varOther, Blank())", path=here), [])

    def test_structure_and_gallery_scenario(self):
        def rows(prefix):
            return [{f"con{prefix}{i}": {"Control": "GroupContainer"}} for i in range(32)]
        controls = [{"gal" + key: {"Control": "Gallery", "Children": rows(key),
                                  "Properties": {"AccessibleLabel": '="Pedidos"', "TabIndex": "=0"}}}
                    for key in ("A", "B")]
        rep, log = self.inspect_controls(controls)
        self.assertEqual(rep.errors + rep.warnings, 0, log)
        self.assertIn("five-row scenario", log)
        self.assertIn("repeated layouts", log)



class BrandBlockTests(unittest.TestCase):
    """The logo and app title in a top bar, nav bar or sidebar are decorative unless the user asks otherwise."""

    def brand(self, action=None, text='=""'):
        kids = [
            {"imgBrand": {"Control": "Image@2.2.3", "Properties": {"Image": "=varIcons.LogoMark"}}},
            {"lblBrand": {"Control": "Text@0.0.51", "Properties": {"Text": '="Pedidos internos"'}}},
        ]
        if action:
            kids.append({"btnHome": {"Control": "Classic/Button@2.2.0", "Properties": {
                "Text": text, "Width": "=Parent.Width - 4", "OnSelect": action}}})
        return [{"conHome": {"Control": "GroupContainer@1.5.0", "Variant": "ManualLayout", "Children": kids}}]

    def check(self, controls, allowed=()):
        rep = val.Report("demo")
        rep.brand_actions = set(allowed)
        with redirect_stdout(StringIO()) as log:
            val.check_brand_targets(yaml.compose(yaml.safe_dump(controls)), rep)
        return rep, log.getvalue()

    def test_overlay_over_brand_is_an_error(self):
        rep, log = self.check(self.brand('=Navigate(scrWelcome)'))
        self.assertEqual(rep.errors, 1, log)
        self.assertIn("'btnHome': the brand block", log)

    def test_overlay_with_transparent_tip_text_is_an_error(self):
        controls = self.brand('=Navigate(scrWelcome)', text='="Inicio"')
        controls[0]["conHome"]["Children"][-1]["btnHome"]["Properties"]["Color"] = "=RGBA(0, 0, 0, 0)"
        self.assertEqual(self.check(controls)[0].errors, 1)

    def test_clickable_logo_is_an_error(self):
        controls = self.brand()
        controls[0]["conHome"]["Children"][0]["imgBrand"]["Properties"]["OnSelect"] = "=Navigate(scrWelcome)"
        self.assertEqual(self.check(controls)[0].errors, 1)

    def test_decorative_brand_passes(self):
        self.assertEqual(self.check(self.brand())[0].errors, 0)

    def test_requested_brand_action_passes(self):
        rep, _ = self.check(self.brand('=Set(varPopup, "Workspace")'), allowed={"btnHome"})
        self.assertEqual(rep.errors, 0)

    def test_labeled_button_beside_brand_is_kept(self):
        self.assertEqual(self.check(self.brand('=Navigate(scrNew)', text='="Nuevo"'))[0].errors, 0)

    def test_manifest_carries_brand_action(self):
        node = pb.brand_action(pb.overlay_button("btnHome", 0, 0, 10, 10, "Back()", "=Color.Transparent",
                                                 "=Color.Transparent", 0, "Inicio"), "workspace switcher requested")
        out = {}
        pb._manifest(dict(node, control="Classic/Button"), None, out)
        self.assertEqual(out["btnHome"]["brand_action"], "workspace switcher requested")
        with self.assertRaises(ValueError):
            pb.brand_action(node, "")

    def test_library_brand_blocks_are_decorative(self):
        import shadcn as ui
        names = []

        def walk(n):
            names.append(n["name"])
            for c in n.get("children", []):
                walk(c)
        for n in ui.navigation():
            walk(n)
        walk(ui.sidebar())
        self.assertNotIn("btnSdBrand", names)
        self.assertNotIn("btnSdWorkspace", names)
        self.assertNotIn("btnSdMiniSpace", names)
        names.clear()
        walk(ui.sidebar(switcher=True))
        self.assertIn("btnSdWorkspace", names)


if __name__ == "__main__":
    unittest.main()
