"""Run from the repository root with python3 -m unittest discover -s tests."""
import contextlib
import importlib.util
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/powerapps-builder/core/powerapps-yaml/validate/validate.py"
spec = importlib.util.spec_from_file_location("powerfx_validator", SCRIPT)
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)
import shadcn  # noqa: E402  (validate.py put the kit folders on sys.path)


def diagnostics(formula, source=None, prop="OnSelect"):
    formulas = [("scrTest", "btnTest", "Classic/Button", prop, 1, "=" + formula, None)]
    report = validator.Report("test.yaml")
    with contextlib.redirect_stdout(io.StringIO()) as output:
        validator.check_powerfx(formulas, [], report)
        if source:
            validator.check_source(formulas, source, [], report)
    return output.getvalue()


class PowerFx(unittest.TestCase):
    def test_left_during_layout(self):
        for count in ("-1", "slots - 1", "RoundDown((Parent.Width - 84) / 8, 0) - 1",
                      "Max(0, slots) - 1", "Max(0, slots) - Min(2, slots)"):
            self.assertIn("Left length", diagnostics(f'left (Coalesce(ThisItem.Name, "A, B"), {count})'))
        for count in ("25", "Max(0, slots - 1)", "Max(RoundDown(Parent.Width - 1, 0), 0)"):
            self.assertNotIn("Left length", diagnostics(f"Left(ThisItem.Name, {count})"))
        self.assertEqual(diagnostics('"Left(name, -1)" // Left(name, -1)'), "")

    def test_a_percent_format_does_not_multiply(self):
        for text in ('Text(varShare, "0%")', 'Text(varShare, "[$-en-US]0.0%", "en-US")'):
            self.assertIn("does not multiply by 100", diagnostics(text, prop="Text"))
        for text in ('Text(100 * varShare, "0") & "%"', '"100%"', '"Sube 10%"'):
            self.assertNotIn("does not multiply", diagnostics(text, prop="Text"), text)

    def test_svg_numbers_never_use_optional_decimals(self):
        def warnings(pattern):
            text = f"""imgBar:\n  Image: |-\n    ="data:image/svg+xml;utf8," & EncodeUrl("<rect x='" & Text(varX, "{pattern}", "en-US") & "'/>")\n"""
            report = validator.Report("test.yaml")
            with contextlib.redirect_stdout(io.StringIO()) as output:
                validator.check_nested_equals(validator.yaml.compose(text), report)
            return output.getvalue()
        for pattern in ("0.#", "0.##", "#,##0.##"):
            self.assertIn("the shape disappears", warnings(pattern), pattern)
        for pattern in ("0", "0.0", "0.00"):
            self.assertEqual(warnings(pattern), "", pattern)
        for node in shadcn.component("SegmentedBar", "TestParts"):
            self.assertNotIn('"0.##"', str(node))

    def test_each_write_needs_its_own_check(self):
        patch = 'Patch(Orders, Defaults(Orders), {Title: "A"})'
        for formula in [
            f'IfError(Refresh(Orders), Notify("Error")); {patch}',
            f'IfError({patch}, false); {patch}',
            f'IfError(Refresh(Orders), {patch})',
            f'IfError(Refresh(Orders), false, {patch})',
            f'{patch}; IsError(varOther)',
            f'{patch}; Errors(Users)',
            f'Errors(Orders); {patch}',
            f'{patch}; {patch}; Errors(Orders)',
        ]:
            with self.subTest(formula=formula):
                self.assertEqual(diagnostics(formula).count("is not checked"), 1)
        for formula in [f'IfError({patch}, false)', f'IsError({patch})',
                        f'{patch}; Errors(Orders)', f'IfError({patch}, false, Remove(Orders, varRow), false)']:
            self.assertEqual(diagnostics(formula), "", formula)

    def test_sql_blank_direction(self):
        message = diagnostics("Filter(colOrders, IsBlank(Title))", "sql")
        self.assertIn("col = Blank()", message)
        self.assertNotIn("<> Blank()", message)

    def test_literal_identity(self):
        for fn in ("LookUp", "Filter"):
            call = f'{fn}(colOrders, Status = "Open")'
            self.assertEqual(diagnostics(call + ";" + call.replace("Open", "Closed")), "")
            self.assertIn("repeats", diagnostics(call + ";" + call))

    def test_context_only_uses_top_level_keys(self):
        for template in ("Navigate(scrDetail, ScreenTransition.None, %s)", "UpdateContext(%s)"):
            self.assertEqual(diagnostics(template % "{locItem: {Width: 10}}"), "")
            self.assertIn("reserved", diagnostics(template % "{locItem: {X: 1}, Width: 10}"))

    def test_delegation_ignores_instructions_and_comments(self):
        for source, expr in [("sharepoint", "Max(colOrders, ID)"),
                             ("dataverse", "CountRows(colOrders)"),
                             ("sql", "Filter(colOrders, IsBlank(Title))")]:
            self.assertEqual(diagnostics(f'Notify("Copy ""{expr}"""); /* {expr} */ true', source), "")
            self.assertIn("warning", diagnostics(expr, source))
        self.assertIn("warning", diagnostics('Filter(colOrders, Title in "abc")', "sql"))

    def test_other_powerfx_checks(self):
        for formula, message in [
            ("Set(Width, 1)", "reserved"), ('Set(varA, 1); Set(varA, "x")', "one type"),
            ("Concurrent(Set(varA, 1), Set(varB, varA))", "read in another"),
            ("Set(x, 1)", "prefix"), ("UpdateContext({x: 1})", "prefix"),
            ("ClearCollect(items, Table())", "prefix"),
            ("Set(varX, 1); UpdateContext({varX: 2})", "hides"),
            ("Concurrent(Set(varX, 1))", "one argument"),
            ("Clear(colA); Collect(colA, 1)", "ClearCollect"),
            ("ForAll(colA, ForAll(colB, 1))", "inside a ForAll"),
            ("If(IsBlank(varX), 0, varX)", "Coalesce"),
            ("Set(varA, User().Email); Set(varB, User().FullName)", "same call"),
            ('LoadData(colA, "cache")', "Clear"),
            ("CountRows(Filter(colA, true))", "CountIf"),
        ]:
            with self.subTest(formula=formula):
                self.assertIn(message, diagnostics(formula))
        self.assertIn("behavior", diagnostics("Concurrent(A(), B())", prop="Text"))

    def test_strict_button_and_sharepoint_alias(self):
        template = shadcn.emit(shadcn.component("ButtonSecondary", "SdButtonSecondary"))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "button.pa.yaml"

            def run(action, *options, disabled=False):
                props = "OnSelect: |-\n        =" + action
                if disabled:
                    props = "DisplayMode: =If(varSaving, DisplayMode.Disabled, DisplayMode.Edit)\n      " + props
                path.write_text(template.replace('OnSelect: =Notify("Duplicar")', props))
                return subprocess.run([sys.executable, str(SCRIPT), "--strict", *options, str(path)],
                                      text=True, capture_output=True)

            save = 'Set(varSaving, true); IfError(Patch(Orders, Defaults(Orders), {Title: "A"}), false); Set(varSaving, false)'
            self.assertIn("stays clickable", run(save).stdout)
            self.assertEqual(run(save, disabled=True).returncode, 0)
            action = "Set(varNext, Max(colOrders, ID))"
            old = run(action, "--sharepoint")
            self.assertIn("does not delegate", old.stdout)
            self.assertEqual(old.returncode, 1)
            self.assertEqual(old.stdout, run(action, "--source", "sharepoint").stdout)
