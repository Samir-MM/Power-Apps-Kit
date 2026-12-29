"""references/user-messages.md: the format of the interview and the final report, and the routes that use it."""
import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/powerapps-builder"
DOC = SKILL / "references/user-messages.md"


def templates():
    return dict(re.findall(r"<!-- ((?:interview|report|summary)[^>]*?) -->\n```markdown\n(.*?)```", DOC.read_text(encoding="utf-8"), re.S))


class Interview(unittest.TestCase):
    def test_nine_numbered_questions_in_three_blocks(self):
        for name in ("interview: new", "interview: image"):
            text = templates()[name]
            questions = re.findall(r"^(\d)\. (.+)$", text, re.M)
            self.assertEqual([number for number, _ in questions], list("123456789"), name)
            for _, question in questions:
                self.assertRegex(question, r"^\*\*[^?*]+\?\*\*$", "one bold question per number")
            self.assertEqual(re.findall(r"^\*\*(THE \w+)\*\*$", text, re.M), ["THE APP", "THE DESIGN", "THE DATA"])
            self.assertIn('"ok"', text)
            # The separators of the code to paste depend on it, whatever the language of the app.
            decimals = text[text.index("\n8. "):]
            self.assertIn("1,5 or 1.5", decimals)
            self.assertIn("Recommended:", decimals)
            self.assertRegex(text, r"\n9\. \*\*In which currency")


    def test_a_description_gets_a_visual_reference_that_ok_accepts(self):
        look = re.search(r"\*\*THE DESIGN\*\*\n5\. (.*?)\n6\. ", templates()["interview: new"], re.S)[1]
        self.assertIn("Recommended: like <", look)
        self.assertIn("a link or an image", look)
        self.assertIn("palette", look)


class BeforeBuilding(unittest.TestCase):
    def test_the_summary_tells_what_will_not_be_equal(self):
        self.assertIn("**What will not be the same:**", templates()["summary"])

    def test_the_summary_announces_one_approval_and_then_the_complete_app(self):
        text = templates()["summary"]
        places = [text.find(part) for part in ("Do you confirm it?", "the complete app in HTML", "approve", "the same complete app", "Studio")]
        self.assertNotIn(-1, places)
        self.assertEqual(places, sorted(places))


class Report(unittest.TestCase):
    def test_one_file_is_pasted_and_the_setup_screen_does_the_rest(self):
        text = templates()["report: new"]
        linked = re.findall(r"\(</absolute/path/output/<App>(\.\S+?)>\)", text)
        self.assertEqual(linked, [".pa.yaml", ".Formulas.txt", ".OnStart.txt"])
        setup = text.index("scr0WelcomeSetup")
        self.assertLess(text.index(".pa.yaml"), setup)
        backup = text.index("If a copy button fails")
        self.assertLess(setup, backup)
        self.assertLess(backup, text.index(".Formulas.txt"))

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
            self.assertLessEqual({"interview", "final-report"}, {anchor for _, anchor in links}, name)
            for path, anchor in links:
                self.assertEqual(((SKILL / name).parent / path).resolve(), DOC.resolve())
                self.assertIn(anchor, headings)
            self.assertNotIn("first-round-checklist", text)

    def test_flow_a_goes_in_the_agreed_order(self):
        text = (SKILL / "references/flow-a-build.md").read_text(encoding="utf-8")
        steps = ["user-messages.md#interview", "check_inventory.py --plan", "user-messages.md#summary-to-confirm",
                 "## 3. Compare two layouts", "## 4. Build the complete app", "## 5. Check it", "validate.py --strict output/",
                 "check_inventory.py design/preview.html", "compare_reference.py design/preview.html",
                 "## 6. Show the HTML for approval", "**stop**. Once approved", "## 7. Hand over", "user-messages.md#final-report"]
        places = [text.find(step) for step in steps]
        self.assertNotIn(-1, places, steps)
        self.assertEqual(places, sorted(places))

    def test_the_skill_approves_the_complete_app_before_studio(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        steps = ["1. **Discovery.**", "2. **Inventory.**", "3. **Build and check**", "4. **Approval.**", "5. **Studio.**"]
        places = [text.find(step) for step in steps]
        self.assertNotIn(-1, places)
        self.assertEqual(places, sorted(places))

    def test_no_instruction_has_a_key_screen_stage(self):
        # The two layouts of the optional comparison draw the same key screen: that is the only use of the term.
        found = [(doc.name, line) for doc in SKILL.rglob("*.md") for line in doc.read_text(encoding="utf-8").splitlines()
                 if re.search(r"key[-\s]screen", line, re.I)]
        self.assertEqual([name for name, _ in found], ["flow-a-build.md"], found)
        self.assertIn("two static layouts of the **same** key screen", found[0][1])

    def test_a_spec_has_its_inventory_before_the_build(self):
        text = (SKILL / "core/powerapps-yaml/references/app-spec.md").read_text(encoding="utf-8")
        order = text[text.index("Order:"):].split("\n\n")[0]
        places = [order.find(step) for step in ("check_inventory.py --plan", "summary", "user confirms", "preview and build",
                                                 "`check_inventory.py` on the preview", "user approves", "paste in Studio")]
        self.assertNotIn(-1, places)
        self.assertEqual(places, sorted(places))

    def test_every_link_of_the_instructions_works(self):
        for doc in (SKILL / "SKILL.md", *(SKILL / "references").glob("*.md"), SKILL / "core/powerapps-yaml/GUIDE.md",
                    *(SKILL / "core/powerapps-yaml/references").glob("*.md")):
            text = re.sub(r"```.*?```", "", doc.read_text(encoding="utf-8"), flags=re.S)
            for path, anchor in re.findall(r"\]\((?!https?:|<)([^)#\s]*)(?:#([\w-]+))?\)", text):
                target = (doc.parent / path).resolve() if path else doc
                self.assertTrue(target.exists(), f"{doc.name}: {path}")
                if anchor:
                    found = re.findall(r"^#+ (.+)$", target.read_text(encoding="utf-8"), re.M)
                    self.assertIn(anchor, {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in found}, f"{doc.name}: {path}")


if __name__ == "__main__":
    unittest.main()
