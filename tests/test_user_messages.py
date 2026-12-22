"""references/user-messages.md: the format of the interview and the final report, and the routes that use it."""
import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/powerapps-builder"
DOC = SKILL / "references/user-messages.md"


def templates():
    return dict(re.findall(r"<!-- ((?:interview|report|summary)[^>]*?) -->\n```markdown\n(.*?)```", DOC.read_text(encoding="utf-8"), re.S))


class Interview(unittest.TestCase):
    def test_seven_numbered_questions_in_three_blocks(self):
        for name in ("interview: new", "interview: image"):
            text = templates()[name]
            questions = re.findall(r"^(\d)\. (.+)$", text, re.M)
            self.assertEqual([number for number, _ in questions], list("1234567"), name)
            for _, question in questions:
                self.assertRegex(question, r"^\*\*[^?*]+\?\*\*$", "one bold question per number")
            self.assertEqual(re.findall(r"^\*\*(THE \w+)\*\*$", text, re.M), ["THE APP", "THE DESIGN", "THE DATA"])
            self.assertIn('"ok"', text)


class Report(unittest.TestCase):
    def test_the_files_are_linked_in_the_order_they_are_pasted(self):
        rows = re.findall(r"^\| (\d) \| \[\w+\]\(</absolute/path/output/<App>(\.\S+?)>\)", templates()["report: new"], re.M)
        self.assertEqual(rows, [("1", ".pa.yaml"), ("2", ".Formulas.txt"), ("3", ".OnStart.txt")])

    def test_the_result_comes_first_and_studio_is_pending(self):
        first, second = templates()["report: new"].splitlines()[:2]
        self.assertIn("ready to paste", first)
        self.assertIn("Not tested in Studio yet", second)


class Routes(unittest.TestCase):
    def test_every_route_links_to_a_section_that_exists(self):
        headings = {h.lower().replace(" ", "-") for h in re.findall(r"^#+ (.+)$", DOC.read_text(encoding="utf-8"), re.M)}
        for name in ("SKILL.md", "references/flow-a-build.md", "core/powerapps-yaml/GUIDE.md"):
            text = (SKILL / name).read_text(encoding="utf-8")
            links = re.findall(r"\]\(([^)#]*user-messages\.md)#([\w-]+)\)", text)
            self.assertEqual({anchor for _, anchor in links}, {"interview", "final-report"}, name)
            for path, anchor in links:
                self.assertEqual(((SKILL / name).parent / path).resolve(), DOC.resolve())
                self.assertIn(anchor, headings)
            self.assertNotIn("first-round-checklist", text)


if __name__ == "__main__":
    unittest.main()
