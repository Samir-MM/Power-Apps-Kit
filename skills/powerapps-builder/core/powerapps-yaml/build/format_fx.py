"""Lays out a Power Fx formula so that a person can read it in Studio.

    format_fx("If(a, Set(varB, 1); Set(varC, 2))")

One statement per line, one argument per line when a call does not fit, and a long condition starts every line with its
operator. Only spaces and line breaks change: when the words of the result differ from the original, or the formula holds
something this file does not read (an interpolated text, a comment in the middle of an expression), it returns the
formula as it came. Works on invariant separators (comma and semicolon).
"""
import re

WIDTH = 100
STEP = "    "
TOKEN = re.compile(r"""\s*("(?:[^"]|"")*"|'(?:[^']|'')*'|//[^\n]*|/\*.*?\*/|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|\w+
                       |&&|\|\||<>|<=|>=|:=|[(){}\[\],;.:!@&=<>+*/^%-])""", re.X | re.S)
CLOSE = {"(": ")", "{": "}", "[": "]"}
SPACED = {"&&", "||", "=", "<>", "<=", ">=", "<", ">", "&", "+", "*", "/", "^", ":="}
WORDS = {"in", "exactin", "As", "and", "or", "And", "Or"}
BREAKS = ("||", "&&", "&")      # where a long expression breaks, the loosest first


class _Unread(ValueError):
    pass


def _tokens(text):
    out, at = [], 0
    text = text.rstrip()
    while at < len(text):
        m = TOKEN.match(text, at)
        if not m:
            raise _Unread(text[at:at + 20])
        out.append(m[1])
        at = m.end()
    return out


class _Group:
    """What goes between two brackets: arguments, each one a list of statements, each one a list of tokens and groups."""

    def __init__(self, sign):
        self.sign, self.args = sign, [[[]]]


def _tree(tokens):
    stack = [_Group("")]
    for token in tokens:
        top = stack[-1]
        if token in CLOSE:
            inner = _Group(token)
            top.args[-1][-1].append(inner)
            stack.append(inner)
        elif token in CLOSE.values():
            if len(stack) == 1 or CLOSE[top.sign] != token:
                raise _Unread("brackets")
            stack.pop()
        elif token == ",":
            if len(stack) == 1:
                raise _Unread("a comma outside brackets")
            top.args.append([[]])
        elif token == ";":
            top.args[-1].append([])
        else:
            if token.startswith(("//", "/*")) and any(not _is_note(x) for x in top.args[-1][-1]):
                raise _Unread("a comment inside an expression")
            top.args[-1][-1].append(token)
    if len(stack) != 1:
        raise _Unread("brackets")
    return stack[0].args[0]


def _is_note(part):
    return isinstance(part, str) and part.startswith(("//", "/*"))


def _chain_is_flat(chain):
    return len([s for s in chain if s]) < 2 and not (len(chain) > 1) and all(_flat_ok(p) for s in chain for p in s)


def _flat_ok(part):
    if isinstance(part, _Group):
        return all(_chain_is_flat(chain) for chain in part.args)
    return not _is_note(part) and "\n" not in part


def _glue(before, part, first):
    """The space between two neighbors of an expression."""
    if first:
        return ""
    if isinstance(part, _Group):
        if part.sign == "(" and isinstance(before, str) and re.fullmatch(r"\w+|'.*'", before, re.S) and before not in WORDS:
            return ""
        return "" if before in ("!", ".", "-u", "@") else " "
    if part in (".", ":") or before in (".", "!", "@", "-u") or part == "@":
        return ""
    return " "


def _signs(parts):
    """The parts, with a minus that belongs to one value told apart from a subtraction."""
    out = []
    for part in parts:
        if part == "-" and (not out or isinstance(out[-1], str) and (out[-1] in SPACED or out[-1] in WORDS or out[-1] in ("-", "-u", ":"))):
            part = "-u"
        out.append(part)
    return out


def _flat(parts):
    out, before = "", None
    for i, part in enumerate(_signs(parts)):
        text = part if isinstance(part, str) else part.sign + ", ".join(
            "; ".join(_flat(s) for s in chain) for chain in part.args) + CLOSE[part.sign]
        out += _glue(before, part, i == 0) + ("-" if text == "-u" else text)
        before = part
    return out


def _split(parts, sign):
    out = [[]]
    for part in parts:
        if part == sign:
            out.append([part])
        else:
            out[-1].append(part)
    return out


def _statement(parts, pad, room):
    """One statement as text. pad: its indentation; room: characters its last line must leave free."""
    notes = [p for p in parts if _is_note(p)]
    if notes:
        rest = parts[len(notes):]
        return ("\n" + pad).join([*notes, *([_statement(rest, pad, room)] if rest else [])])
    whole = all(_flat_ok(p) for p in parts)
    if whole and len(pad) + len(_flat(parts)) + room <= WIDTH:
        return _flat(parts)
    for sign in BREAKS:
        if sign in parts:
            pieces = _split(parts, sign)
            return ("\n" + pad).join(
                piece[0] + " " + _statement(piece[1:], pad, room + 3) if i else _statement(piece, pad, room)
                for i, piece in enumerate(pieces))
    signed = _signs(parts)
    groups = [p for p in signed if isinstance(p, _Group)]
    must = {id(g) for g in groups if not _flat_ok(g)}
    if not must and groups:       # the longest one gives the most room
        must = {id(max(groups, key=lambda g: len(_flat([g]))))}
    out, before = "", None
    for i, part in enumerate(signed):
        text = part if isinstance(part, str) else _open(part, pad, before) if id(part) in must else _flat([part])
        out += _glue(before, part, i == 0) + ("-" if text == "-u" else text)
        before = part
    return out


def _is_row(chain):
    """A record of plain values, such as a row of sample data."""
    return (len(chain) == 1 and len(chain[0]) == 1 and isinstance(chain[0][0], _Group) and chain[0][0].sign == "{"
            and _flat_ok(chain[0][0]) and not any(isinstance(p, _Group) and p.sign != "(" for a in chain[0][0].args for s in a for p in s))


def _open(group, pad, name=None):
    """The group with its arguments in lines of their own. name: the function it belongs to."""
    inner = pad + STEP
    if group.args == [[[]]]:
        return group.sign + CLOSE[group.sign]
    if len(group.args) > 1 and all(map(_is_row, group.args)):      # a table reads better with one row per line
        lines = [_flat(chain[0]) for chain in group.args]
    elif group.sign == "[" and all(len(chain) == 1 and all(isinstance(p, str) for p in chain[0]) for chain in group.args):
        lines = _filled([_flat(chain[0]) for chain in group.args], inner)
    else:
        lines = [_chain(chain, inner) for chain in group.args]
        if name == "Switch":      # value and result together
            lines = lines[:1] + _pairs(lines[1:], inner)
    return group.sign + "\n" + ",\n".join(inner + line for line in lines) + "\n" + pad + CLOSE[group.sign]


def _pairs(lines, pad):
    out = []
    for i in range(0, len(lines), 2):
        pair = ", ".join(lines[i:i + 2])
        fits = "\n" not in pair and len(pad) + len(pair) < WIDTH
        out += [pair] if fits else lines[i:i + 2]
    return out


def _filled(values, pad):
    """Short values share a line."""
    out = []
    for value in values:
        if out and len(pad) + len(out[-1]) + len(value) + 3 < WIDTH:
            out[-1] += ", " + value
        else:
            out.append(value)
    return out


def _chain(chain, pad):
    ends = chain[-1] == [] and len(chain) > 1
    steps = chain[:-1] if ends else chain
    return (";\n" + pad).join(_statement(step, pad, 1) for step in steps) + (";" if ends else "")


def format_fx(formula, pad=""):
    """The same formula, laid out. pad: the indentation of the lines after the first one."""
    lead = "=" if formula.startswith("=") else ""
    body = formula[len(lead):]
    if '$"' in body or not body.strip():
        return formula
    try:
        before = _tokens(body)
        made = _chain(_tree(before), pad)
        return lead + made if _tokens(made) == before else formula
    except _Unread:
        return formula
