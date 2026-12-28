"""The users template: who opens each screen (the access matrix), the mail as identity and the app's own column."""
import contextlib
import inspect
import io
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_templates_base import NAV_ITEMS, ROLES, WIDTHS, TemplateCase, named, nodes, state, templates, users, welcome, write  # noqa: E402
from test_templates_list import LONG_TITLE, ROW, make_orders, spare  # noqa: E402
from tpl_entity import seed_records  # noqa: E402
import validate  # noqa: E402

NEW = "IsBlank(varEditingUser.ID)"


def props(screen, name):
    return named(screen, name)["props"]


class Access(TemplateCase):
    """screen_access is what connects the matrix with the screens."""

    def opens(self, minimum, rank, has_access=True):
        """The condition worked out for the RolMinimo stored (None: the screen is not in colPantallas)."""
        def switch(key, *cases):
            return dict(zip(cases[:-1:2], cases[1:-1:2])).get(key, cases[-1])
        rule = templates.screen_access("Pedidos").replace("&&", "and")
        rule = rule.replace('LookUp(colPantallas, Pantalla = "Pedidos", RolMinimo)', "stored")
        rule = re.sub(r"With\(\{(\w+): (.*)\}, (.*)\)$", r"(lambda \1: \3)(\2)", rule)
        return eval(rule, dict(Switch=switch, stored=minimum, varRank=rank, hasAccess=has_access))

    def test_a_role_enters_from_the_minimum_of_the_screen_on(self):
        for minimum, open_to in (("Lector", [1, 2, 3]), ("Editor", [2, 3]), ("Admin", [3]), (None, []), ("Otro", [])):
            with self.subTest(minimum):
                self.assertEqual([rank for rank in (1, 2, 3) if self.opens(minimum, rank)], open_to)
        self.assertFalse(self.opens("Lector", 3, has_access=False))

    def test_the_name_is_quoted_and_checked(self):
        self.assertIn('Pantalla = "Ver ""todo"""', templates.screen_access('Ver "todo"'))
        for wrong in ("", "  ", None, 3):
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, "screen_access"):
                templates.screen_access(wrong)

    def test_the_matrix_never_locks_the_administrators_out(self):
        screen = users(access_matrix=True)
        self.assertEqual(props(screen, "conPage")["Visible"], "=isAdmin")       # not the matrix
        writes = [n["props"]["OnSelect"] for n in nodes(screen) if "CambiarRolPantalla(" in n["props"].get("OnSelect", "")]
        self.assertEqual(len(writes), 2)                                       # Lector and Editor; Admin is fixed
        self.assertNotIn("btnCellAdmin", {n["name"] for n in nodes(screen)})

    def test_a_nav_item_and_the_matrix_in_one_app(self):
        nav = templates.navigation([NAV_ITEMS[0], dict(NAV_ITEMS[1], visible=templates.screen_access("Pedidos"))])
        self.assert_valid(self.init, welcome(), users(access_matrix=True, nav=nav))

    def test_the_matrix_decides_every_way_into_a_record(self):
        """The entry, the list, the detail and the form of one screen of the matrix, in one app."""
        orders, rule = make_orders(), templates.screen_access("Pedidos")
        nav = templates.navigation([NAV_ITEMS[0], dict(key="OrderList", title="Pedidos", icon="package",
                                                       action="Navigate(scrOrderList)", visible=rule)])
        pages = [templates.list_screen(orders, allowed=rule, nav=nav, roles=ROLES),
                 templates.detail_screen(orders, allowed=rule, nav=nav, roles=ROLES),
                 templates.form_screen(orders, allowed=rule, roles=ROLES)]
        for screen in pages:        # a link or a Navigate lands on the notice, never on the data
            self.assertTrue(props(screen, "conPage")["Visible"].startswith("=" + rule), screen["name"])
        self.assert_valid(state(loads=[seed_records(orders, [ROW])]), welcome(),
                          users(access_matrix=True, nav=nav), *pages)


class Mail(TemplateCase):
    """The records store the mail, so it identifies the person and stays."""

    def test_it_is_read_only_when_editing_and_says_why(self):
        screen = users()
        self.assertEqual(props(screen, "txtMail")["DisplayMode"], f"=If({NEW}, DisplayMode.Edit, DisplayMode.View)")
        hint = props(screen, "lblMailLocked")
        self.assertEqual(hint["Visible"], f"=!{NEW}")
        self.assertIn("no se puede cambiar", hint["Text"])
        self.assertEqual(props(users(texts={"mail_locked": "Fixed"}), "lblMailLocked")["Text"], '="Fixed"')
        self.assertIn("lblMailLocked", props(screen, "conMailField")["Height"])     # the field makes room for it
        for name in ("txtName", "drpRole", "drpExtra"):
            self.assertNotIn("DisplayMode.View", props(screen, name).get("DisplayMode", ""))

    def test_saving_a_person_keeps_the_stored_mail(self):
        save = props(users(), "btnSave")["OnSelect"]
        self.assertIn(f"If({NEW}, Lower(Trim(txtMail.Text)), varEditingUser.Correo)", save)

    def test_its_rules_apply_only_to_a_new_person(self):
        """A stored mail that breaks a rule cannot be corrected here, so it must not block the other changes."""
        screen = users()
        rule = (f"({NEW} && (IsBlank(Trim(txtMail.Text)) || !IsMatch(Trim(txtMail.Text), Match.Email) || "
                "!IsBlank(LookUp(colUsuarios, Lower(Trim(Correo)) = Lower(Trim(txtMail.Text)), ID))))")
        self.assertIn(rule, props(screen, "btnSave")["OnSelect"])
        self.assertEqual(props(screen, "lblMailError")["Visible"], f"=varUserTried && {rule}")

    def test_both_layouts_stay_valid(self):
        for layout in ("table", "cards"):
            with self.subTest(layout):
                self.assert_valid(self.init, welcome(), users(layout))


class Space(TemplateCase):
    def test_a_long_title_never_makes_the_page_scroll(self):
        for layout in ("table", "cards"):
            for title in ("Usuarios", LONG_TITLE):
                screen = users(layout, title=title, access_matrix=False)      # the space of the people alone
                for width in WIDTHS:
                    with self.subTest(layout=layout, title=title[:8], width=width):
                        self.assertIn(spare(screen, "galUsers", width), range(25))


class Column(TemplateCase):
    def test_the_column_of_the_app_has_no_default(self):
        self.assertIs(inspect.signature(templates.users_screen).parameters["extra_field"].default, inspect.Parameter.empty)
        with self.assertRaisesRegex(TypeError, "extra_field"):
            templates.users_screen(title="Usuarios", subtitle="", roles=[])


class Documentation(unittest.TestCase):
    def test_the_condition_of_a_screen_is_named_once(self):
        """screen_access written in several places repeats a lookup, and the validator warns about it in a welcome."""
        for function in (templates.screen_access, templates.list_screen, templates.detail_screen, templates.form_screen):
            with self.subTest(function.__name__):
                self.assertIn('app_state(formulas={"opensOrders": screen_access("Pedidos")})', " ".join(function.__doc__.split()))


class AccessTable(TemplateCase):
    """The validator asks for the access matrix in the screen that manages people."""
    WARNING = "has no table of access by screen"

    def report(self, change=None, whole=True, **kw):
        path = write(self.init, [welcome(), users(**kw)], self.folder())
        if change:
            path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")
        if not whole:
            path.with_suffix("").with_suffix(".OnStart.txt").unlink()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            validate.main(["--strict", str(path)])
        return out.getvalue()

    def test_a_users_screen_without_it_is_a_warning(self):
        for layout in ("table", "cards"):
            with self.subTest(layout):
                self.assertEqual(self.report(layout=layout, access_matrix=False).count(self.WARNING), 1)
                self.assertNotIn(self.WARNING, self.report(layout=layout))

    def test_a_screen_built_by_hand_with_other_lists_is_judged_too(self):
        def renamed(text):
            return text.replace("Items: =Filter(colUsuarios", "Items: =Filter(appUsuarios")
        self.assertIn(self.WARNING, self.report(renamed, access_matrix=False))

    def test_people_that_are_only_shown_or_one_loose_screen_are_not_judged(self):
        def read_only(text):
            return text.replace("GuardarUsuario(", "VerUsuario(").replace("CambiarAccesoUsuario(", "VerUsuario(")
        self.assertNotIn(self.WARNING, self.report(read_only, access_matrix=False))
        self.assertNotIn(self.WARNING, self.report(whole=False, access_matrix=False))

if __name__ == "__main__":
    unittest.main()
