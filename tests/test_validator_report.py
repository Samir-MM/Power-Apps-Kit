"""How validate.py prints what it finds: one line per kind, naming every control."""
import contextlib
import io
import sys
import unittest
from pathlib import Path

CORE = Path(__file__).parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import validate  # noqa: E402


def printed(action, grouped=True, every=False):
    rep = validate.Report("t.pa.yaml")
    if grouped:
        rep.found, rep.every = [], every
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        action(rep)
        rep.summary()
    return out.getvalue().splitlines()[:-1], rep


class Grouped(unittest.TestCase):
    def test_three_of_a_kind_are_one_finding_that_names_each_control(self):
        lines, rep = printed(lambda rep: [rep.warn(10 * i, f"'con{i}' is {i} px tall") for i in (1, 2, 3)])
        self.assertEqual(lines, ["t.pa.yaml:10: warning: 'con1' is 1 px tall", "    the same warning on 2 more: con2:20, con3:30"])
        self.assertEqual(rep.warnings, 3)

    def test_different_findings_and_severities_stay_apart(self):
        def two_kinds(rep):
            for i in (1, 2, 3):
                rep.error(i, f"'con{i}' has no size")
                rep.warn(i, f"'con{i}' has no size")
            rep.warn(9, "'con9' touches the edge")
        lines, _ = printed(two_kinds)
        self.assertEqual(len(lines), 5)
        self.assertEqual(sum(": error: " in line for line in lines), 1)

    def test_a_message_without_a_control_is_never_folded(self):
        lines, _ = printed(lambda rep: [rep.warn(i, "duplicate key") for i in range(1, 5)])
        self.assertEqual(len(lines), 4)

    def test_review_items_name_the_first_controls_and_all_on_request(self):
        def review(rep):
            for i in range(12):
                rep.review("Accessibility", "inspect", f"btn{i}")
        self.assertRegex(printed(review)[0][0], r"\(12\): btn0, .*btn7 and 4 more \(--all")
        self.assertTrue(printed(review, every=True)[0][0].endswith("btn11"))


if __name__ == "__main__":
    unittest.main()
