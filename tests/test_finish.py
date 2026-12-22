"""The professional finish: the validator's table rules and the side-by-side comparison with a reference."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).parents[1] / "skills/powerapps-builder"
sys.path[:0] = [str(SKILL / "core/powerapps-yaml"), str(SKILL / "scripts")]
import kit_paths  # noqa: E402,F401
import pa_build as pb  # noqa: E402
import validate  # noqa: E402


def findings(row=42, weights=("Normal",) * 5, second_line=False, columns=5):
    kids = []
    for i in range(columns):
        kids.append(pb.text(f"lblCell{i}", f"Cell {i}", 100 * i + 8, 8, 80, 14, "#17191C", weights[i]))
    if second_line:
        kids.append(pb.text("lblUnder", "Under", 8, 32, 80, 12, "#59606A"))
    gallery = pb.gallery("galRows", "=Table({ID: 1})", row, 0, 0, 700, 400, kids, label="Rows")
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "demo.pa.yaml"
        pb.write_screen("scrDemo", [pb.manual("conRoot", [gallery], x=0, y=0, w="Parent.Width", h="Parent.Height")], str(path))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            validate.main(["--strict", str(path)])
    return [line for line in out.getvalue().splitlines() if "Professional finish" in line]


class TableFinish(unittest.TestCase):
    def test_a_dense_regular_table_passes(self):
        self.assertEqual(findings(), [])

    def test_tall_rows_of_one_line_are_reported(self):
        self.assertEqual(len(findings(row=56)), 1)
        self.assertIn("56 px", findings(row=56)[0])

    def test_rows_with_two_lines_may_be_tall(self):
        self.assertEqual(findings(row=56, second_line=True), [])

    def test_one_bold_column_passes_and_two_do_not(self):
        self.assertEqual(findings(weights=("Semibold",) + ("Normal",) * 4), [])
        self.assertIn("2 columns are bold", findings(weights=("Semibold",) * 2 + ("Normal",) * 3)[0])

    def test_a_solid_hover_over_an_icon_is_reported(self):
        def warned(hover):
            tab = pb.button("btnTab", "Tickets", 0, 0, 120, 40, 14, "#17191C", "#FFFFFF", "Set(varTab, 1)")
            tab["props"].update(Fill="=RGBA(0, 0, 0, 0)", HoverFill=hover)
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "demo.pa.yaml"
                kids = [pb.image("imgTab", "=varIcons.Ticket", 10, 12, 16, 16, ""), tab]
                pb.write_screen("scrDemo", [pb.manual("conTabs", kids, x=0, y=0, w=300, h=40)], str(path))
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    validate.main([str(path)])
            return "hides the icon 'imgTab'" in out.getvalue()
        self.assertTrue(warned("=RGBA(240, 241, 243, 1)"))
        self.assertTrue(warned("=varTheme.Color.Soft"))
        for clear in ("=RGBA(240, 241, 243, 0)", "=varTheme.Color.Transparent", "=varTheme.Color.Hover", "=varTheme.Color.RowHover"):
            self.assertFalse(warned(clear), clear)

    def test_a_short_list_is_not_a_table(self):
        self.assertEqual(findings(row=56, weights=("Semibold",) * 3, columns=3), [])

    def test_sortable_headers_are_not_repeated_rows(self):
        kids = []
        for i, key in enumerate(("Name", "Mail", "Phone", "Date")):
            kids += [pb.button(f"btnPeople{key}", key, 100 * i, 0, 80, 32, 14, "#17191C", "#FFFFFF", "Set(varSort, 1)"),
                     pb.image(f"imgPeople{key}Sort", "=varIcons.Sort", 100 * i + 84, 10, 12, 12, "")]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "demo.pa.yaml"
            pb.write_screen("scrDemo", [pb.manual("conHead", kids, x=0, y=0, w=700, h=40)], str(path))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                validate.main([str(path)])
        self.assertNotIn("rows repeat the same controls", out.getvalue())


class SwitchingRow(unittest.TestCase):
    """Studio loaded a stretched 165 px container at 0 px in a row whose LayoutDirection is a formula (2026-12-22)."""

    def check(self, direction="=If(App.Width<460,LayoutDirection.Vertical,LayoutDirection.Horizontal)", width="=165",
              align=None, portions="=0", control="GroupContainer@1.5.0"):
        own = {"Width": width, "Height": "=36", "FillPortions": portions, "AlignInContainer": align}
        text = "\n".join([
            "- conRow:", "    Control: GroupContainer@1.5.0", "    Variant: AutoLayout", "    Properties:",
            f"      LayoutDirection: {direction}", "    Children:", "      - conSave:", f"          Control: {control}",
            "          Properties:", *(f"            {k}: {v}" for k, v in own.items() if v)])
        rep, out = validate.Report("t.pa.yaml"), io.StringIO()
        with contextlib.redirect_stdout(out):
            validate.check_switching_row(validate.parse(text, rep), rep)
        return [line for line in out.getvalue().splitlines() if "conSave" in line]

    def test_a_stretched_fixed_container_is_flagged(self):
        for align in (None, "=AlignInContainer.SetByContainer", "=AlignInContainer.Stretch"):
            with self.subTest(align=align):
                self.assertEqual(len(self.check(align=align)), 1)

    def test_what_studio_draws_passes(self):
        for case in ({"align": "=AlignInContainer.End"}, {"direction": "=LayoutDirection.Horizontal"},
                     {"width": "=If(App.Width < 640, Parent.Width - 4, 260)"}, {"portions": "=1"}, {"width": None},
                     {"control": "Classic/Button@2.2.0"}):
            with self.subTest(case=case):
                self.assertEqual(self.check(**case), [])

    def test_the_form_footer_aligns_its_save_button(self):
        import app_kit
        row = app_kit.form_actions("Cancel", "=false", "Save", "=true")
        save = next(kid for kid in row["children"] if kid["name"] == "conSave")
        self.assertEqual(save["props"]["AlignInContainer"], "=AlignInContainer.End")

    def test_the_icon_of_a_disabled_button_has_no_gray_square(self):
        import app_kit
        for control in (app_kit.icon_only("Prev", "Close", "Previous", "=true", "outline"), app_kit.icon_button("Go", "Close", "Go", "=true")):
            icon = next(kid for kid in control["children"] if kid["control"].startswith("Image"))
            self.assertEqual(icon["props"]["DisabledFill"], "=RGBA(0, 0, 0, 0)")


try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None


@unittest.skipUnless(Image, "needs Pillow")
class Compare(unittest.TestCase):
    def table(self, row, thick=1):
        image = Image.new("RGB", (600, 500), "white")
        draw = ImageDraw.Draw(image)
        for y in range(60, 480, row):
            draw.line((0, y, 600, y), fill="#E4E6EA", width=thick)
        return image

    def test_row_height_is_measured_from_the_hairlines(self):
        import compare_reference
        self.assertEqual([compare_reference.row_height(self.table(n)) for n in (40, 56)], [40, 56])
        self.assertEqual(compare_reference.row_height(self.table(40, 2)), 40)
        self.assertIsNone(compare_reference.row_height(Image.new("RGB", (600, 500), "white")))

    def test_both_sides_keep_their_size(self):
        import compare_reference
        self.assertEqual(compare_reference.side_by_side(self.table(40), self.table(56)).size, (1224, 500))


if __name__ == "__main__":
    unittest.main()
