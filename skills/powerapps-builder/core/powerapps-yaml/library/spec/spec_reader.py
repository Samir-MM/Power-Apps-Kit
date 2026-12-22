"""Reads the small part of YAML an app spec uses, with the standard library only, and keeps the line of every value.

Maps by indentation, "- " lists, [flow] lists, {flow} maps, "quoted" and 'quoted' texts, | blocks and # comments.
Every scalar stays the text that was written (as yaml.BaseLoader): the schema gives the type, so 1.10, no, 08:30 and
2026-12-21 never change on the way. What YAML reads another way is refused, so the file is also valid YAML.
"""

import json
import re

KEY = re.compile(r'("(?:[^"\\]|\\.)*"|\'(?:[^\']|\'\')*\'|[^\s"\'\[\]{},#&*!|>%@`-][^:#]*?|-[^\s:][^:#]*?)\s*:(?=\s|$)')
UNSAFE = tuple("&*!|>%@`]},")


class Node:
    """kind is text, list or map; value is a str, [Node] or {name: Node}; keys holds the line of each name."""

    def __init__(self, kind, value, line):
        self.kind, self.value, self.line, self.keys = kind, value, line, {}

    def plain(self):
        if self.kind == "map":
            return {name: node.plain() for name, node in self.value.items()}
        return [node.plain() for node in self.value] if self.kind == "list" else self.value


class Reader:
    def __init__(self, text):
        self.problems, self.lines, self.at = [], text.lstrip("\ufeff").splitlines(), 0

    def fail(self, line, message):
        self.problems.append((line, message))

    # ---------------------------------------------------------------- lines
    def peek(self):
        """(indent, text) of the next line that says something, or None."""
        while self.at < len(self.lines):
            text = self.lines[self.at]
            if text.strip() and not text.lstrip().startswith("#"):
                if "\t" in text[: len(text) - len(text.lstrip())]:
                    self.fail(self.at + 1, "indent with spaces, not tabs")
                    text = text.replace("\t", "  ")
                return len(text) - len(text.lstrip()), text.strip()
            self.at += 1
        return None

    def document(self):
        node = self.block(0) if self.peek() else Node("map", {}, 1)
        while self.peek():
            self.fail(self.at + 1, "this line is not aligned with the ones above")
            self.at += 1
        return node

    def block(self, indent):
        is_list = self.peek()[1].startswith("- ") or self.peek()[1] == "-"
        node = Node("list" if is_list else "map", [] if is_list else {}, self.at + 1)
        while self.peek() and self.peek()[0] >= indent:
            here, text = self.peek()
            line = self.at + 1
            if here > indent:
                self.fail(line, "this line is indented more than the ones it belongs with")
                self.at += 1
            elif is_list:
                if not text.startswith("-"):
                    break
                inside = text[1:].lstrip()
                if KEY.match(inside):  # "- name: value" opens a map whose names align after the dash
                    self.lines[self.at] = " " * (here + len(text) - len(inside)) + inside
                    node.value.append(self.block(here + len(text) - len(inside)))
                else:
                    node.value.append(self.value(inside, line, here))
            else:
                found = KEY.match(text)
                if not found:
                    self.fail(line, f"expected 'name: value', found {text[:40]!r}")
                    self.at += 1
                    continue
                name = self.unquote(found[1], line)
                value = self.value(text[found.end() :].strip(), line, here)
                self.put(node, name, value, line)
        return node

    def put(self, node, name, value, line):
        if name in node.value:
            self.fail(line, f"{name!r} is already in line {node.keys[name]}")
        node.value[name], node.keys[name] = value, line

    # ---------------------------------------------------------------- values
    def value(self, text, line, indent):
        """The value that starts in the current line, which this consumes with the ones it needs."""
        self.at += 1
        if re.fullmatch(r"\|-?(\s+#.*)?", text):
            return self.literal(line, indent)
        if not text or text.startswith("#"):
            nested = self.peek()
            if nested and (nested[0] > indent or nested[0] == indent and nested[1].startswith("- ")):
                return self.block(nested[0])
            if text:
                self.fail(line, f'everything after # is a comment; write the value in quotes: "{text}"')
            return Node("text", "", line)
        if text[0] in "[{\"'":
            while True:
                try:
                    node, end = self.flow(text, 0, line)
                except IndexError:  # not closed yet: it goes on in the next line
                    if text[0] in "[{" and self.at < len(self.lines):
                        text += "\n" + self.lines[self.at].strip()
                        self.at += 1
                        continue
                    self.fail(line, f"{text[0]} is never closed")
                    return Node("text", "", line)
                except ValueError as problem:
                    self.fail(line, str(problem))
                    return Node("text", "", line)
                rest = text[end:].strip()
                if rest and not rest.startswith("#"):
                    self.fail(line, f"unexpected text after the value: {rest[:30]!r}")
                return node
        text = re.split(r"\s#", text)[0].rstrip()
        if text.startswith(UNSAFE) or re.search(r":(\s|$)", text):
            self.fail(line, f"write this value in quotes: {text[:40]!r}")
        return Node("text", text, line)

    def literal(self, line, indent):
        start = self.at
        while self.at < len(self.lines) and (
            not self.lines[self.at].strip() or len(self.lines[self.at]) - len(self.lines[self.at].lstrip()) > indent
        ):
            self.at += 1
        rows = self.lines[start : self.at]
        margin = min((len(row) - len(row.lstrip()) for row in rows if row.strip()), default=0)
        node = Node("text", "\n".join(row[margin:] for row in rows).rstrip(), line)
        node.block = start + 1  # the line of its first row
        return node

    def unquote(self, text, line):
        if text[:1] == '"':
            try:
                return json.loads(text)
            except ValueError:
                self.fail(line, f"cannot read {text[:40]}")
                return text.strip('"')
        return text[1:-1].replace("''", "'") if text[:1] == "'" else text

    def flow(self, text, at, first):
        """(node, end) of the value at a position of a text that may span lines. IndexError: it is not closed."""

        def skip(i):
            while text[i].isspace():
                i += 1
            if text[i] == "#":
                raise ValueError('a comment cannot go inside [ ] or { }, and a color needs quotes: "#0F766E"')
            return i

        line = first + text.count("\n", 0, at)
        if text[at] in "\"'":
            found = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\']|\'\')*\'').match(text, at)
            if not found:
                raise IndexError
            return Node("text", self.unquote(found[0], line), line), found.end()
        if text[at] not in "[{":
            found = re.compile(r"(?:[^,\[\]{}:\n]|:(?!\s))*").match(text, at)
            if found.end() == len(text):
                raise IndexError
            value = found[0].strip()
            if value.startswith(UNSAFE) or " #" in value:
                raise ValueError(f"write this value in quotes: {value!r}")
            return Node("text", value, line), found.end()
        is_list, close = text[at] == "[", "]" if text[at] == "[" else "}"
        node = Node("list" if is_list else "map", [] if is_list else {}, line)
        at = skip(at + 1)
        while text[at] != close:
            here = first + text.count("\n", 0, at)
            if is_list:
                item, at = self.flow(text, at, first)
                node.value.append(item)
            else:
                name, at = self.flow(text, at, first)
                at = skip(at)
                if text[at] != ":" or name.kind != "text":
                    raise ValueError(f"expected 'name: value' inside {{ }}, near {str(name.plain())[:30]!r}")
                item, at = self.flow(text, skip(at + 1), first)
                self.put(node, name.value, item, here)
            at = skip(at)
            if text[at] not in "," + close:
                raise ValueError(f"expected , or {close} near {text[at:at + 20]!r}")
            if text[at] == ",":
                at = skip(at + 1)
        return node, at + 1


def read(text):
    """(root node, [(line, message)])"""
    reader = Reader(text)
    return reader.document(), reader.problems
