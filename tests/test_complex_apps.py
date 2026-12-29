"""Complex apps from a spec: the side menu, the home, amounts, the lines of a record and lists read by the screen that shows them."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from spec_app import CORE, SPEC as SMALL, app_spec, run, spec_file  # noqa: E402
from spec_complex import SPEC as LARGE  # noqa: E402
from test_preview import NODE, engine  # noqa: E402
import app_kit as kit  # noqa: E402
import motion  # noqa: E402
import preview  # noqa: E402
import tpl_money  # noqa: E402
import validate  # noqa: E402


def problems(*changes, text=LARGE):
    """What the spec says after some changes."""
    with tempfile.TemporaryDirectory() as folder:
        return [f"{where}: {message}" for _, where, message in app_spec.Spec(spec_file(folder, *changes, text=text)).problems]


class Built(unittest.TestCase):
    """One build for the checks of the text and of the running app."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.app = app_spec.Spec(spec_file(folder.name, text=LARGE))
        assert not cls.app.problems, cls.app.problems
        path, _ = app_spec.write(cls.app, Path(folder.name))
        cls.path, cls.yaml = path, path.read_text(encoding="utf-8")
        cls.formulas = path.with_name(path.name.replace(".pa.yaml", ".Formulas.txt")).read_text(encoding="utf-8")
        cls.start = path.with_name(path.name.replace(".pa.yaml", ".OnStart.txt")).read_text(encoding="utf-8")
        cls.data = preview.read_app(path)

    def play(self, steps):
        return engine("""const app = new App(data, { notify() {}, launch() {}, copy() {}, measure: () => 20 });
            const screen = part => [...app.screens.keys()].find(n => n.endsWith(part));
            const value = f => app.eval(parse("=" + f), app.context());
            const type = (name, v) => { app.state.set(app.id(app.nodes.get(name), []), v); app.memo.clear(); };
            const press = (name, rows = []) => app.run(app.nodes.get(name), rows, "OnSelect");""" + steps, self.data)


class Frame(Built):
    def test_it_validates_without_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            path = spec_file(folder, text=LARGE)
            code, out = run("sharepoint", path)
        # A large record passes the 300 controls of the house, which is a warning to look at and not an error.
        self.assertIn("lists ->", out)
        self.assertIn(code, (0, 1))

    def test_the_menu_is_written_once_and_every_screen_reads_it(self):
        self.assertEqual(self.formulas.count("appMenu ="), 1)
        self.assertGreater(self.yaml.count("Filter(appMenu, Show)"), 8)

    def test_a_small_app_keeps_its_bar_its_start_and_no_home(self):
        with tempfile.TemporaryDirectory() as folder:
            app = app_spec.Spec(spec_file(folder))
            path, _ = app_spec.write(app, Path(folder))
            text = path.read_text(encoding="utf-8")
            start = path.with_name(path.name.replace(".pa.yaml", ".OnStart.txt")).read_text(encoding="utf-8")
        for name in ("appMenu", "conNavSide", "scrHome", "appMovimiento", "@keyframes"):
            self.assertNotIn(name, text)
        self.assertIn("CargarEquipos()", start)
        self.assertIn("CargarRevisiones()", start)

    def test_lists_are_read_by_the_screens_and_not_at_the_start(self):
        self.assertNotIn("CargarFacturas()", self.start)
        self.assertIn("CargarFacturas()", self.yaml)


@unittest.skipUnless(NODE, "needs Node")
class Running(Built):
    def test_nothing_fails_on_any_screen_and_width(self):
        bad = self.play("""const bad = [];
            for (const width of [390, 1024, 1366]) for (const [name, screen] of app.screens) {
              app.width = width; app.vars.varOrderId = 1; app.open(name);
              const walk = (nodes, rows) => nodes.forEach(node => {
                if (!app.shown(node, rows)) return;
                for (const p of Object.keys(node.props)) if (!/^On|^ItemDisplay/.test(p)) app.get(node, rows, p);
                for (const p of ["X", "Y", "Width", "Height"]) if (!Number.isFinite(Number(app.get(node, rows, p)))) bad.push([node.name, p]);
                if (node.type === "Gallery") (app.get(node, rows, "Items") || []).forEach((item, index) => walk(node.children, [...rows, { gallery: node, item, index }]));
                else walk(node.children, rows);
              });
              walk(screen.children, []);
            }
            return [bad, [...app.issues]];""")
        self.assertEqual(bad, [[], []])

    def test_the_home_reads_its_lists_and_counts_them(self):
        got = self.play("""app.open(screen("Home"));
            return value("homeFigures").map(f => [f.Label, f.Value]).concat(value("homeChart2").map(p => [p.Label, p.Amount]),
              value("homeChart3").map(p => [p.Label, p.Amount]));""")
        got = dict(got)
        self.assertEqual((got["Por aprobar"], got["Facturas por pagar"], got["Incidencias abiertas"]), ("1", "S/ 930", "1"))
        self.assertEqual(got["Rechazado"], 1)
        self.assertEqual(got["Aceros Lima"], 19500)

    def test_the_ranking_goes_from_more_to_less(self):
        rows = self.play("""app.open(screen("Home")); return value("homeChart3").map(p => p.Amount);""")
        self.assertEqual(rows, sorted(rows, reverse=True))

    def test_lines_are_written_one_after_another_inside_their_record(self):
        got = self.play("""app.vars.varOrderId = 1; app.open(screen("OrderDetail"));
            const f = "OrderDetailLineField", d = "btnOrderDetailLineDialog";
            const fill = (name, much, price) => { type("txt" + f + "Descripcion", name); type("cmb" + f + "ProductoID", [value("First(cmb" + f + "ProductoID.Items)")]);
              type("txt" + f + "Cantidad", much); type("txt" + f + "Precio", price); };
            press("btnOrderDetailAddRel1"); fill("Perno", "3", "1.50");
            const shown = value("lbl" + f + "SubtotalValue.Text"); press(d + "SaveAgain");
            const open = value("varLineForm"), row = value("Last(colLineas)");
            press(d + "SaveAgain"); const kept = value("CountRows(colLineas)");
            fill("Tuerca", "2", "2"); press(d + "Save");
            return [shown, open, row.PedidoID, row.Subtotal, kept, value("varLineForm"), value("lblOrderDetailSumRel1.Text")];""")
        self.assertEqual(got, ["S/ 4.50", True, 1, 4.5, 4, False, "S/ 7,008.50"])

    def test_the_form_of_a_line_does_not_ask_for_its_record(self):
        names = self.play("return [...app.nodes.keys()].filter(n => n.includes('OrderDetailLineField'));")
        self.assertFalse([n for n in names if "Pedido" in n])


class Spec(unittest.TestCase):
    def test_what_is_missing_is_told_and_never_a_crash(self):
        users = SMALL[SMALL.index("users:\n  title"):SMALL.index("access:")]
        cases = {"no support": (("support: soporte@example.com\n", ""), ("nav:\n", "nav:\n  - {title: Ayuda, icon: mail, mail: Ayuda}\n")),
                 "no users": ((users, ""),),
                 "unknown parent": (("of: Machine", "of: Machin"),),
                 "split without drawing": (("layout: centered", "layout: split"),)}
        for name, changes in cases.items():
            with self.subTest(name):
                self.assertTrue(problems(*changes, text=SMALL))
        for text in ("", "hola", "app: [1, 2]\n"):
            with self.subTest(text):
                self.assertTrue(problems(text=text))

    def test_the_home_explains_its_mistakes(self):
        for change, said in {
            ("icon: wallet", "icon: walet"): "Lucide",
            ("where: {Estado: En aprobación}}\n    - {title: Facturas", "where: {Estado: Nada}}\n    - {title: Facturas"): "no option",
            ("by: Fecha, sum: Total", "by: Codigo, sum: Total"): "groups by",
            ("by: Estado}", "by: Estado, as: trend}"): "drawn as",
            ("sum: Monto", "sum: Vence"): "not a number",
        }.items():
            with self.subTest(change[1]):
                self.assertIn(said, " ".join(problems(change)))

    def test_ideas_are_only_for_what_an_app_does_not_use(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(list(app_spec.ideas(app_spec.Spec(spec_file(folder)))), [])
            self.assertEqual(list(app_spec.ideas(app_spec.Spec(spec_file(folder, text=LARGE)))), [])
            start, end = LARGE.index("home:\n"), LARGE.index("users:\n  title")
            without = app_spec.Spec(spec_file(folder, (LARGE[start:end], ""), ("Precio: {type: money, min: 0}\n      ProveedorID", "Precio: {type: number, min: 0}\n      ProveedorID"), text=LARGE))
            told = " ".join(app_spec.ideas(without))
        self.assertRegex(told, r"no home.*Precio looks like an amount")

    def test_a_sample_text_that_a_spreadsheet_would_run_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            app = app_spec.Spec(spec_file(folder, ("Reposición de stock", "=HYPERLINK(1)"), text=LARGE), sharepoint=True)
            self.assertIn("starts like a formula", " ".join(m for *_, m in app.problems))


class WaitingColumns(unittest.TestCase):
    def test_a_row_shows_one_date_and_the_amount(self):
        from templates import Waiting, entity, field_def
        bill = entity(key="Bill", collection="colBills", singular="bill", plural="bills", gender="m", title="Number", status="State", fields=[
            field_def("Number", "Number", "text"), field_def("Issued", "Issued", "date"), field_def("Due", "Due", "date"),
            field_def("Method", "Method", "text"), field_def("State", "State", "choice", options={"Open": "warning", "Paid": "success"}),
            field_def("Total", "Total", "number", style=tpl_money.currency("PEN"))])
        made = Waiting(title="Unpaid", entity=bill, open="Back()", all="Back()", where={"State": "Open"}, sort="Due")
        self.assertEqual([f.name for f in made.columns], ["Number", "Due", "Total", "Method"])


class Calc(unittest.TestCase):
    def test_a_number_with_an_exponent_is_not_a_field(self):
        self.assertEqual(tpl_money.calc_formula("Precio * 1e3", {"Precio": "p"}), "IfError(Round(p * 1e3, 2), 0)")


class Names(unittest.TestCase):
    def test_pa_build_exports_only_what_exists(self):
        import pa_build
        self.assertEqual([name for name in pa_build.__all__ if not hasattr(pa_build, name)], [])


class Look(unittest.TestCase):
    def test_one_brand_color_gives_readable_ones_in_both_modes(self):
        for color in ("#FFD400", "#4338CA", "#111111", "#7FE3D3", "#C2410C"):
            with self.subTest(color):
                primary = kit.readable_primary(color)
                self.assertGreaterEqual(kit.contrast(primary, "#FFFFFF"), 4.5)      # white text on the buttons
                tints = kit.brand_tints(primary, "#FFFFFF", False)
                self.assertGreaterEqual(kit.contrast(tints["primaryText"], tints["primarySoft"]), 4.5)

    def test_any_color_gives_an_app_that_validates_with_nothing_of_another_brand(self):
        brand = 'brand:\n  light: {primary: "#0F766E"}\n  dark: {primary: "#0F766E"}\n'
        neutral = {tuple(bytes.fromhex(p[k][1:])) for p in (kit.LIGHT_PALETTE, kit.DARK_PALETTE) for k in ("primary", "primaryHover")}
        for color in ("#FFD400", "#0EA5E9", "#E11D48", "#111827", "#A3E635", "#F5F5F5"):
            with self.subTest(color), tempfile.TemporaryDirectory() as folder:
                app = app_spec.Spec(spec_file(folder, (brand, f'brand: {{color: "{color}"}}\n')))
                path, _ = app_spec.write(app, Path(folder))
                done = subprocess.run([sys.executable, str(CORE / "validate/validate.py"), "--strict", str(path)], capture_output=True, text=True)
                self.assertIn("0 error(s), 0 warning(s)", done.stdout + done.stderr)
                text = path.with_name(path.name.replace(".pa.yaml", ".Formulas.txt")).read_text(encoding="utf-8")
                for r, g, b in neutral:
                    self.assertNotRegex(text, rf"RGBA\({r}[,;] {g}[,;] {b}[,;]")

    def test_an_amount_has_its_currency_and_the_separators_of_its_country(self):
        self.assertEqual(tpl_money.currency("PEN").before, "S/ ")
        self.assertIn("en-US", tpl_money.currency("PEN").text("x"))
        self.assertIn("de-DE", tpl_money.currency("COP").text("x"))

    def test_a_calculated_field_only_takes_sums_and_products(self):
        self.assertEqual(tpl_money.calc_names("Cantidad * Precio", ["Cantidad", "Precio"]), ["Cantidad", "Precio"])
        for bad in ("Cantidad * Otro", "Set(x, 1)", "Cantidad *", '"a" & Precio'):
            with self.subTest(bad), self.assertRaises(ValueError):
                tpl_money.calc_names(bad, ["Cantidad", "Precio"])


class Motion(unittest.TestCase):
    def test_every_drawing_is_complete_without_moving_and_stops_for_who_asks(self):
        for drawing in (motion.check("#16A34A", "token"), motion.bar("0.2", "0.6", "#16A34A", "#E5E5E5", "token")):
            self.assertEqual(list(validate._svg_motion(drawing)), [])
            self.assertIn("prefers-reduced-motion", drawing)
            self.assertIn("If(appMovimiento", drawing)
            still = re.sub(r"<(?:circle|path|rect)[^>]*class=[^>]*>", "", drawing)
            self.assertRegex(still, r"<(circle|path|rect)")

    def test_the_validator_names_what_an_image_never_does(self):
        for svg, said in {"<svg><script>x</script></svg>": "script", "<svg><style>a:hover{fill:red}</style></svg>": "pointer",
                          "<svg><animate attributeName='r'/></svg>": "SMIL", "<svg><image href='https://a.example/x.png'/></svg>": "outside files",
                          "<svg><style>a{animation:b 1s infinite}@keyframes b{}</style></svg>": "without end"}.items():
            with self.subTest(said):
                self.assertIn(said, " ".join(validate._svg_motion(f'="{svg}"')))


if __name__ == "__main__":
    unittest.main()
