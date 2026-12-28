"""Panels of the app kit: split button, anchored card, action menu, record stepper, drawer and date filter."""
import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import app_kit as kit  # noqa: E402
import pa_build as pb  # noqa: E402
import preview  # noqa: E402
import tpl_source  # noqa: E402
import validate  # noqa: E402

NODE = shutil.which("node")
PATH = ["conMain", "conTop"]
TEXTS = dict(label="Date", month="Month", year="Year", previous="Previous month", next="Next month", weeks="Weeks of the month",
             week="Days of the week", records="orders", chosen="chosen", hint="A dot marks days with orders", clear="Clear date")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


ORDERS = tpl_source.Table("colOrders", tpl_source.Source("Orders", sample=True), (("Name", "text"), ("At", "date")), "Order",
                          saves=False, removes=False)


def register():
    return pb.app_startup(kit.theme_mode(kit.LIGHT_PALETTE), kit.theme_mode(kit.DARK_PALETTE), {**kit.ICONS, **kit.PANEL_ICONS},
                          kit.LIGHT_HEX, kit.DARK_HEX, loads=[tpl_source.Load(ORDERS,
        "ClearCollect(Orders, {ID: 1, Name: \"One\", At: DateAdd(Now(), -40, TimeUnit.Days)}, {ID: 2, Name: \"Two\", At: Now()}, {ID: 3, Name: \"Three\", At: Now()})")])


def walk(node):
    yield node
    for kid in node["children"]:
        yield from walk(kid)


def named(node, name):
    return next(n for n in walk(node) if n["name"] == name)


def split(**kw):
    return kit.split_button("New", "New order", 'Set(varPanel, "new")', "Choose the kind", 'Set(varPanel, "menu")', 128, **kw)


def menu():
    visible, close = kit.modal_mode("varPanel", "menu")
    return kit.action_menu("Kind", visible, close, "New order of kind", [("Retail", "Users"), ("Web", "Mail")],
                           'Set(varKind, ThisItem.Value); Set(varPanel, "new")', [*PATH, "conNewSplit"])


def stepper(rows="colOrders", **kw):
    return kit.record_stepper("Order", rows, "varOrderId", "Previous order", "Next order", "of", **kw)


def side(**kw):
    visible, close = kit.modal_mode("varPanel", "new", "view")
    options = dict(close_tip="Close")
    options.update(kw)
    bodies = {'varPanel = "new"': [kit.P("lblNew", "New order", "Body")], 'varPanel = "view"': [kit.P("lblView", "Order", "Body")]}
    return kit.drawer("Order", visible, close, "File", "Order", bodies, **options)


def dates(**kw):
    visible, close = kit.modal_mode("varPanel", "date")
    options = dict(rows="colOrders", column="At", months=MONTHS, weekdays="MTWTFSS", language="en-US", texts=TEXTS)
    options.update(kw)
    return kit.date_filter("When", "varDay", "varMonth", "colDays", visible, 'Set(varPanel, "date")', close, [*PATH, "conWhen"], **options)


def screen(ordered=None, **date_options):
    """One screen that uses every panel. ordered: rows of a stepper that follows the order shown."""
    trigger, month = dates(**date_options)
    gap = kit.spacer("conTopSpace")
    top = kit.child(kit.H("conTop", [kit.child(trigger), gap, split()], 8, h=44, pad=(2, 2, 2, 2)), 0, "Stretch")
    steps = kit.child(kit.H("conSteps", stepper(ordered or "Sort(colOrders, ID, SortOrder.Descending)", as_shown=bool(ordered)), 8, h=44, pad=(2, 2, 2, 2)), 0, "Stretch")
    footer = kit.form_actions("Cancel", 'Set(varPanel, "")', "Save", 'Set(varPanel, "")')
    main = kit.child(kit.V("conMain", [top, steps], 12, pad=(16, 16, 16, 16)), 1, "Stretch")
    root = kit.V("conRoot", [main], 0, x=0, y=0, w="Parent.Width", h="Parent.Height")
    root["props"]["Fill"] = "=varTheme.Color.Background"
    page = pb.screen("scrOrders", [root, menu(), side(footer=footer, footer_visible='varPanel = "new"'), month], subject="Orders")
    page["fill"] = "=varTheme.Color.Background"
    return page


def write(folder, **options):
    path = Path(folder) / "App.pa.yaml"
    init = register()
    with contextlib.redirect_stdout(io.StringIO()):
        pb.write_app([screen(**options)], path, init, palette=kit.LIGHT_HEX)
    return path


class PanelCase(unittest.TestCase):
    def setUp(self):
        register()

    def has(self, node, **props):
        for key, value in props.items():
            self.assertEqual(node["props"].get(key), "=" + value, f"{node['name']}.{key}")


class SplitButton(PanelCase):
    def test_only_the_outer_corners_are_rounded(self):
        joined = f"If({kit.NARROW}, varTheme.Radius.M, 0)"
        self.has(named(split(), "btnNew"), RadiusTopLeft="varTheme.Radius.M", RadiusBottomLeft="varTheme.Radius.M",
                 RadiusTopRight=joined, RadiusBottomRight=joined)
        self.has(named(split(), "btnNewMore"), RadiusTopRight="varTheme.Radius.M", RadiusBottomRight="varTheme.Radius.M",
                 RadiusTopLeft=joined, RadiusBottomLeft=joined)

    def test_a_phone_keeps_only_the_main_action(self):
        node = split()
        for name in ("conNewMore", "rctNewSplit"):
            self.has(named(node, name), Visible=f"!({kit.NARROW})")
        self.assertNotIn("Visible", named(node, "btnNew")["props"])
        self.has(node, Width=f"If({kit.NARROW}, 128, 167)", AlignInContainer="AlignInContainer.Center")

    def test_each_part_has_its_action(self):
        self.has(named(split(), "btnNew"), OnSelect='Set(varPanel, "new")', Text='"New order"')
        self.has(named(split(), "btnNewMore"), OnSelect='Set(varPanel, "menu")', Tooltip='"Choose the kind"')
        self.has(named(split(key="CheckWhite"), "imgNewMore"), Image="varIcons.CheckWhite")


class Anchored(PanelCase):
    def test_under_the_last_container_and_inside_the_screen(self):
        card = kit.anchored(kit.V("conCard", []), PATH, 300)
        self.has(card, Width="Min(300, Parent.Width - 24)",
                 X="Max(12, Min(Parent.Width - Self.Width - 12, conMain.X+conTop.X + conTop.Width - Self.Width))",
                 Y="Max(12, Min(Parent.Height - Self.Height - 12, conMain.Y+conTop.Y + conTop.Height + 8))")


class ActionMenu(PanelCase):
    def test_one_row_per_variant(self):
        node = menu()
        self.assertEqual(node["name"], "conKindMenu")
        self.has(node, Visible='varPanel = "menu"')
        self.has(named(node, "galKind"), Items='Table({Value: "Retail", Icon: varIcons.Users}, {Value: "Web", Icon: varIcons.Mail})', Height="80")
        self.has(named(node, "btnKind"), OnSelect='Set(varKind, ThisItem.Value); Set(varPanel, "new")', Tooltip='"New order of kind: " & ThisItem.Value')
        self.has(named(node, "btnKindMenuScrim"), OnSelect='Set(varPanel, "")')
        self.assertIn("conNewSplit.Height + 8", named(node, "conKindCard")["props"]["Y"])

    def test_quotes_in_the_texts_are_escaped(self):
        node = kit.action_menu("Kind", "varOpen", "Set(varOpen, false)", 'The "kind"', [('A "b"', "Users")], "Set(varOpen, false)", PATH)
        self.assertIn('Value: "A ""b"""', named(node, "galKind")["props"]["Items"])
        self.has(named(node, "btnKind"), Tooltip='"The ""kind"": " & ThisItem.Value')


class RecordStepper(PanelCase):
    def test_newest_first(self):
        back, forth, where = stepper()
        self.assertIn("Last(Filter(colOrders, ID > varOrderId))", named(back, "btnOrderPrev")["props"]["OnSelect"])
        self.assertIn("First(Filter(colOrders, ID < varOrderId))", named(forth, "btnOrderNext")["props"]["OnSelect"])
        self.has(where, Text='Text(CountRows(Filter(colOrders, ID >= varOrderId))) & " of " & Text(CountRows(colOrders))')
        self.has(named(back, "imgOrderPrev"), Image="varIcons.PrevInk")

    def test_oldest_first_and_another_key(self):
        back, forth, where = stepper(id_column="Code", descending=False)
        self.assertIn("Last(Filter(colOrders, Code < varOrderId))", named(back, "btnOrderPrev")["props"]["OnSelect"])
        self.assertIn("Set(varOrderId, target.Code)", named(forth, "btnOrderNext")["props"]["OnSelect"])
        self.assertIn("Code <= varOrderId", where["props"]["Text"])


    def test_the_order_shown_by_the_table(self):
        back, forth, where = stepper("ordersSorted", as_shown=True)
        for node in (named(back, "btnOrderPrev"), named(forth, "btnOrderNext"), where):
            code = "".join(node["props"].values())
            self.assertIn("With({shownRows: ordersSorted}", code)
            self.assertNotIn("Filter(", code)


class Drawer(PanelCase):
    def test_the_body_scrolls_between_a_fixed_head_and_footer(self):
        foot = kit.child(kit.H("conFoot", [], h=60), 0, "Stretch")
        card = named(side(footer=foot, footer_visible='varPanel = "new"'), "conOrderCard")
        self.assertEqual([k["name"] for k in card["children"]], ["conOrderHead", "rctOrderLine", "conOrderBody", "conOrderBody1", "conFoot"])
        for name, mode in (("conOrderBody", "new"), ("conOrderBody1", "view")):
            self.has(named(card, name), LayoutOverflowY="LayoutOverflow.Scroll", FillPortions="1", Visible=f'varPanel = "{mode}"')
        self.has(foot, Visible='varPanel = "new"')
        self.assertNotIn("LayoutOverflowY", card["props"])

    def test_it_floats_and_covers_a_phone(self):
        gap = f"If({kit.NARROW}, 0, 12)"
        self.has(named(side(w=640), "conOrderCard"), Width="Min(640, Parent.Width)", X=f"Parent.Width - Self.Width - {gap}", Y=gap,
                 Height=f"Parent.Height - 2 * {gap}")

    def test_the_head_can_be_replaced(self):
        head = kit.child(kit.H("conOwn", [], h=64), 0, "Stretch")
        names = [n["name"] for n in walk(side(head=head, close_tip=None))]
        self.assertIn("conOwn", names)
        self.assertNotIn("conOrderHead", names)

    def test_the_close_button_needs_its_text(self):
        self.has(named(side(), "btnOrderClose"), Tooltip='"Close"', OnSelect='Set(varPanel, "")')
        with self.assertRaises(ValueError):
            side(close_tip=None)


class DateFilter(PanelCase):
    def test_the_button_shows_the_chosen_day(self):
        trigger, _ = dates()
        self.has(named(trigger, "btnWhen"), Text='If(IsBlank(varDay), "Date", Text(varDay, "[$-en-US]d mmm yyyy", "en-US"))',
                 BorderColor="If(IsBlank(varDay), varTheme.Color.Border, varTheme.Color.Primary.Base)")
        self.has(named(trigger, "imgWhen"), Image="varIcons.CalendarInk")
        self.assertTrue(named(trigger, "btnWhen")["props"]["OnSelect"].endswith('; Set(varPanel, "date")'))

    def test_a_month_is_a_gallery_of_weeks(self):
        _, month = dates()
        self.has(named(month, "galWhenWeeks"), Items="Sequence(6, 0)")
        week = named(month, "galWhenDays")
        self.assertEqual(week["variant"], "Horizontal")
        self.has(week, Items="Filter(colDays, Week = ThisItem.Value)", TemplateSize="galWhenWeeks.Width / 7")
        self.assertEqual([named(month, f"lblWhenWeekday{i}")["props"]["Text"] for i in range(7)], [f'="{c}"' for c in "MTWTFSS"])

    def test_records_are_counted_once_per_month(self):
        trigger, month = dates()
        self.assertIn("CountIf(colOrders, At >= cellDay && At < DateAdd(cellDay, 1, TimeUnit.Days))", named(trigger, "btnWhen")["props"]["OnSelect"])
        for node in walk(named(month, "galWhenWeeks")):
            self.assertFalse(any("CountIf" in v for v in node["props"].values()), node["name"])
        self.has(named(month, "conWhenDayDot"), Visible="ThisItem.Total > 0", Fill="varTheme.Color.Primary.Base")

    def test_today_is_outlined_and_the_chosen_day_filled(self):
        self.has(named(dates()[1], "btnWhenDay"), BorderThickness="If(ThisItem.Day = Today(), 1, 0)",
                 Fill="If(varDay = ThisItem.Day, varTheme.Color.Primary.Base, varTheme.Color.Transparent)")

    def test_the_years_end_today_unless_future_ones_are_allowed(self):
        def limits(**kw):
            month = dates(**kw)[1]
            return named(month, "drpWhenYear")["props"]["Items"], named(month, "btnWhenMonthForth")["props"]["DisplayMode"]
        years, stop = limits()
        self.assertEqual(years, "=Table({Value: Text(Year(Today()) - 2)}, {Value: Text(Year(Today()) - 1)}, {Value: Text(Year(Today()) - 0)})")
        self.assertIn("varMonth >= Date(Year(Today()), Month(Today()), 1)", stop)
        years, stop = limits(years_back=0, years_ahead=2)
        self.assertEqual(years, "=Table({Value: Text(Year(Today()) - 0)}, {Value: Text(Year(Today()) + 1)}, {Value: Text(Year(Today()) + 2)})")
        self.assertIn("varMonth >= Date(Year(Today()) + 2, 12, 1)", stop)
        for wrong in (-1, True, 1.5):
            with self.subTest(wrong), self.assertRaises(ValueError):
                dates(years_ahead=wrong)

    def test_missing_or_unknown_texts_raise(self):
        for change in (dict(texts={k: v for k, v in TEXTS.items() if k != "hint"}), dict(texts={**TEXTS, "other": "x"}),
                       dict(months=MONTHS[:11]), dict(weekdays="MTW")):
            with self.subTest(change), self.assertRaises(ValueError):
                dates(**change)


class Generic(PanelCase):
    def test_no_text_of_an_app_inside(self):
        """Every visible text comes from the arguments (the scrim's own tooltip belongs to layer)."""
        found = " ".join(v for root in screen()["children"] for n in walk(root) if not n["name"].endswith("Scrim") for v in n["props"].values())
        self.assertIsNone(re.search(r"[áéíóúñ¿]|\b(de|Cerrar|Mes|Fecha|Quitar)\b", found))

    def test_the_default_icon_set_is_unchanged(self):
        self.assertFalse(set(kit.PANEL_ICONS) & set(kit.ICONS))

    def test_an_app_with_every_panel_passes_strict_validation(self):
        for options in ({}, dict(ordered="Sort(colOrders, Name)", years_ahead=2)):
            with self.subTest(options), tempfile.TemporaryDirectory() as folder:
                path = write(folder, **options)
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    code = validate.main(["--strict", str(path)])
                self.assertIn("0 error(s), 0 warning(s)", out.getvalue(), "\n".join(x for x in out.getvalue().splitlines() if ": note:" not in x))
                self.assertFalse(code)


@unittest.skipUnless(NODE, "needs Node")
class Behavior(unittest.TestCase):
    def play(self, code, width=1366, **options):
        with tempfile.TemporaryDirectory() as folder:
            data = preview.read_app(write(folder, **options))
        script = (f"const {{ App }} = require({json.dumps(str(CORE / 'build/preview.js'))});"
                  "const data = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
                  "const app = new App(data, {notify(){}, launch(){}, copy(){}, measure: () => 20});"
                  f"app.width = {width}; app.height = 768;"
                  "app.open(Object.values(data.screens ?? {}).map(s => s.name).find(n => /Orders$/.test(n)) ?? app.screen.name);"
                  "const all = nodes => nodes.flatMap(n => [n, ...all(n.children)]);"
                  "const find = name => all(app.screen.children).find(n => n.name === name.replace(/^([a-z]+)/, '$1Orders'));"
                  "const row = (gallery, index, rows = []) => { const g = find(gallery);"
                  " return [...rows, { gallery: g, item: app.get(g, rows, 'Items')[index], index }]; };"
                  "const get = (name, prop, rows = []) => { app.memo.clear(); return app.get(find(name), rows, prop); };"
                  "const press = (name, rows = []) => { app.memo.clear(); app.run(find(name), rows, 'OnSelect'); app.memo.clear(); };"
                  f"console.log(JSON.stringify((() => {{ {code} }})()));")
        done = subprocess.run([NODE, "-e", script], input=json.dumps(data), capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr[-1500:])
        return json.loads(done.stdout)

    def test_the_stepper_stops_at_both_ends(self):
        self.assertEqual(self.play("""
            app.vars.varOrderId = 3;
            const now = () => [get('btnOrderPrev', 'DisplayMode'), get('btnOrderNext', 'DisplayMode')].map(x => String(x).split('.').pop()).concat(get('lblOrderWhere', 'Text'));
            const a = now(); press('btnOrderNext'); const b = now(); press('btnOrderNext'); const c = now(); press('btnOrderPrev');
            return [a, b, c, now()];"""),
            [["Disabled", "Edit", "1 of 3"], ["Edit", "Edit", "2 of 3"], ["Edit", "Disabled", "3 of 3"], ["Edit", "Edit", "2 of 3"]])

    def test_the_stepper_follows_a_table_sorted_by_another_column(self):
        # By name: One (1), Three (3), Two (2). An ID outside the list has no neighbors.
        self.assertEqual(self.play("""
            app.vars.varOrderId = 1;
            const now = () => [get('btnOrderPrev', 'DisplayMode'), get('btnOrderNext', 'DisplayMode')].map(x => String(x).split('.').pop()).concat(get('lblOrderWhere', 'Text'));
            const a = now(); press('btnOrderNext'); const b = [app.vars.varOrderId, ...now()]; press('btnOrderNext'); const c = [app.vars.varOrderId, ...now()];
            press('btnOrderPrev'); const d = app.vars.varOrderId; app.vars.varOrderId = 9; return [a, b, c, d, now()];""", ordered="Sort(colOrders, Name)"),
            [["Disabled", "Edit", "1 of 3"], [3, "Edit", "Edit", "2 of 3"], [2, "Edit", "Disabled", "3 of 3"], 3, ["Disabled", "Disabled", "0 of 3"]])

    def test_a_future_month_can_be_opened(self):
        self.assertEqual(self.play("""
            press('btnWhen'); const start = new Date(app.vars.varMonth), off = () => String(get('btnWhenMonthForth', 'DisplayMode')).split('.').pop();
            let steps = 0; while (off() === 'Edit' && steps < 40) { press('btnWhenMonthForth'); steps++; }
            const end = new Date(app.vars.varMonth); return [steps === 23 - start.getMonth(), end.getMonth(), end.getFullYear() - start.getFullYear()];""",
                                   years_ahead=1), [True, 11, 1])

    def test_the_menu_opens_and_a_variant_replaces_it(self):
        self.assertEqual(self.play("""
            const open = () => [get('conKindMenu', 'Visible'), get('conOrderDrawer', 'Visible')], a = open();
            press('btnNewMore'); const b = open(); press('btnKind', row('galKind', 1));
            return [a, b, open(), app.vars.varKind];"""), [[False, False], [True, False], [False, True], "Web"])

    def test_a_day_is_chosen_and_cleared(self):
        self.assertEqual(self.play("""
            press('btnWhen');
            const days = app.vars.colDays, total = days.reduce((n, d) => n + d.Total, 0) >= 2;
            const at = days.findIndex(d => d.Total === 2), cell = () => row('galWhenDays', at % 7, row('galWhenWeeks', Math.floor(at / 7)));
            const opened = get('conWhenCalendar', 'Visible'), outline = get('btnWhenDay', 'BorderThickness', cell());
            press('btnWhenDay', cell()); const shut = get('conWhenCalendar', 'Visible'), text = get('btnWhen', 'Text') !== 'Date';
            press('btnWhen'); press('btnWhenClearDay');
            return [days.length, total, opened, outline, shut, text, get('btnWhen', 'Text')];"""), [42, True, True, 1, False, True, "Date"])

    def test_the_arrows_change_the_month(self):
        self.assertEqual(self.play("""
            press('btnWhen'); const month = () => new Date(app.vars.varMonth).getMonth(), a = month();
            const last = String(get('btnWhenMonthForth', 'DisplayMode')).split('.').pop();
            press('btnWhenMonthBack'); const b = month(); press('btnWhenMonthForth'); return [(a - b + 12) % 12, month() === a, last];"""), [1, True, "Disabled"])


if __name__ == "__main__":
    unittest.main()
