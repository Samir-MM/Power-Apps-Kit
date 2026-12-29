#!/usr/bin/env python3
"""Which component of the library to use, when, and when not. The data is usage.txt: one line for each component.

Usage:
  python3 library/components/choose.py aprobar solicitudes      the best ones for what the person does, in Spanish or English
  python3 library/components/choose.py --job compare            every component for one job
  python3 library/components/choose.py KanbanBoard Gantt        what the guide says of these ones
  python3 library/components/choose.py --jobs                   the jobs

"spec" is the key of the app spec that already draws it (references/app-spec.md): use that and not the component.
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path
from typing import NamedTuple

JOBS = {
    "navigate": "move between sections, parts and records",
    "act": "run an action",
    "capture": "write or attach a value",
    "choose": "pick among options",
    "filter": "narrow a list",
    "compare": "look at many records together",
    "read": "look at one record, or at a text",
    "summarize": "a few figures",
    "chart": "a figure drawn against time, parts or names",
    "state": "say how something is",
    "plan": "work with dates, tasks and decisions",
    "inform": "tell something without stopping the person",
    "wait": "while something loads",
    "confirm": "over the page: a question, a short task or a panel",
    "converse": "messages and steps",
    "files": "documents of a record",
    "structure": "the frame of a screen and its blocks",
    "mail": "the body of an HTML mail",
}
# Words that say nothing about the choice.
EMPTY = set("a al algo and app con de del el en for la las lo los mi muchas muchos mucho no of or para por que se si sin su the to un una unos ver with y".split())


class Usage(NamedTuple):
    name: str
    job: str
    use: str
    avoid: str
    instead: tuple
    words: str
    spec: str = ""

    def text(self):
        out = f"{self.name}  [{self.job}]\n  use it when: {self.use}\n  not when: {self.avoid} -> {', '.join(self.instead)}"
        return out + (f"\n  spec: {self.spec}" if self.spec else "")


def read(path=Path(__file__).with_name("usage.txt")):
    """{component: Usage}, in the order of the file."""
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            cells = [c.strip() for c in line.split("|")]
            out[cells[0]] = Usage(*cells[:4], tuple(a.strip() for a in cells[4].split(",")), *cells[5:7])
    return out


def words(text):
    """The words of a text, without accents, case or plural."""
    plain = unicodedata.normalize("NFKD", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)).encode("ascii", "ignore").decode().lower()
    return {re.sub(r"(?<=[^aeiou\W])es$|(?<=[a-z]{3})s$", "", w) for w in re.findall(r"[a-z0-9]+", plain) if w not in EMPTY}


def best(need, most=6, usage=None):
    """The components that fit a need best. A word that few components say weighs more than one that many do."""
    asked, scored = words(need), []
    said = {one: words(one.words) | words(one.name) for one in (usage or read()).values()}

    def same(a, w):
        return a == w or len(a) > 4 and len(w) > 4 and a[:5] == w[:5]
    for i, (one, own) in enumerate(said.items()):
        score = 0
        for a in asked:
            if any(same(a, w) for w in own):
                score += 3 / sum(any(same(a, w) for w in others) for others in said.values()) ** 0.5
            elif a in words(one.use):
                score += 0.3
        if score:
            scored.append((-score, i, one))
    top = min(scored)[0] if scored else 0
    return [one for score, _, one in sorted(scored)[:most] if score <= top / 3]       # the far ones only distract


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("need", nargs="*")
    parser.add_argument("--job", choices=JOBS)
    parser.add_argument("--jobs", action="store_true")
    args = parser.parse_args(argv)
    usage = read()
    if args.jobs:
        print("\n".join(f"{job:10} {text}: {sum(u.job == job for u in usage.values())}" for job, text in JOBS.items()))
        return 0
    if args.job:
        found = [u for u in usage.values() if u.job == args.job]
    elif args.need and all(name in usage for name in args.need):
        found = [usage[name] for name in args.need]
    elif args.need:
        found = best(" ".join(args.need), usage=usage)
    else:
        parser.print_help()
        return 2
    if not found:
        print("Nothing fits those words. Say what the person does with the data, or look at one job: --jobs", file=sys.stderr)
        return 1
    print("\n".join(u.text() for u in found))
    return 0


if __name__ == "__main__":
    sys.exit(main())
