"""Works out the size and place of the controls of a built screen at one App.Width, from their own formulas.

It covers what the templates use: AutoLayout rows and columns, manual containers and texts that wrap. Text widths are
estimated by characters, so a figure that depends on a text is approximate; Studio decides.
"""
import math
import re

TOKEN = re.compile(r'"(?:[^"]|"")*"|\d+(?:\.\d+)?|[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*|&&|\|\||<>|<=|>=|\S')
SWAP = {"&&": " and ", "||": " or ", "!": " not ", "<>": "!=", "=": "==", "true": "True", "false": "False"}
CHAR = 0.55     # width of a character over the size of the text


class Text(str):
    """A text that joins with &, as in Power Fx."""

    def __and__(self, other):
        return Text(str(self) + str(other))

    def __rand__(self, other):
        return Text(str(other) + str(self))


def _if(*args):
    for i in range(0, len(args) - 1, 2):
        if args[i]:
            return args[i + 1]
    return args[-1] if len(args) % 2 else None


CALLS = {"If": _if, "Min": min, "Max": max, "Len": len, "Int": math.floor, "Coalesce": lambda *a: next(x for x in a if x is not None),
         "IsBlank": lambda x: x is None, "RoundDown": lambda x, n: math.trunc(x), "RoundUp": lambda x, n: math.ceil(x)}


class Layout:
    """values gives what a formula cannot know here: a name ("varOrderStep"), a property ("lblUnsaved.Visible") or the
    text of a control ("lblTitle.Text")."""

    def __init__(self, screen, width, height=740, **values):
        self.values = {k.replace("__", "."): v for k, v in values.items()}
        self.app = {"Width": width, "Height": height}
        self.nodes, self.up, self.memo = {}, {}, {}

        def add(node, parent):
            self.nodes[node["name"]], self.up[node["name"]] = node, parent
            for kid in node["children"]:
                add(kid, node)
        for root in screen["children"]:
            add(root, None)

    # ------------------------------------------------ formulas

    def fx(self, node, formula):
        out = []
        for token in TOKEN.findall(formula.lstrip("=")):
            if token[0] == '"':
                out.append(f"Text({token[1:-1].replace(chr(34) * 2, chr(34))!r})")
            elif token in SWAP:
                out.append(SWAP[token])
            elif re.match(r"[A-Za-z_]", token) and token not in CALLS:
                out.append(f"get({token!r})")
            else:
                out.append(token)
        return eval("".join(out), {"Text": Text, "get": lambda name: self.name(node, name), **CALLS})

    def name(self, node, path):
        if path in self.values:
            return self.values[path]
        head, _, prop = path.partition(".")
        if head == "App":
            return self.app[prop]
        if head == "Self":
            return self.get(node, prop)
        if head == "Parent":
            parent = self.up[node["name"]]
            return self.get(parent, prop) if parent else self.app[prop]
        if head in self.nodes and prop:
            return self.get(self.nodes[head], prop)
        if "." in path:
            return Text(path)           # an enum such as LayoutDirection.Vertical
        raise NameError(f"{path} in {node['name']}: give its value")

    def get(self, node, prop):
        node = self.nodes[node] if isinstance(node, str) else node
        key = f"{node['name']}.{prop}"
        if key in self.values:
            return self.values[key]
        if key not in self.memo:
            special = {"Width": self._width, "Height": self._height}.get(prop)
            given = node["props"].get(prop)
            self.memo[key] = (special(node) if special else self.fx(node, given) if given is not None
                              else {"Visible": True}.get(prop, 0))
        return self.memo[key]

    # ------------------------------------------------ sizes

    def _vertical(self, box):
        return str(self.get(box, "LayoutDirection")).endswith("Vertical")

    def _room(self, box, prop):
        a, b = ("Left", "Right") if prop == "Width" else ("Top", "Bottom")
        return self.get(box, prop) - self.get(box, "Padding" + a) - self.get(box, "Padding" + b)

    def _placed(self, node, prop):
        """The size the parent row or column gives, or None when the control keeps its own."""
        box = self.up[node["name"]]
        if box is None or "LayoutDirection" not in box["props"]:
            return None
        if (prop == "Height") == self._vertical(box):           # along the direction
            portions = self.get(node, "FillPortions")
            if not portions:
                return None
            shown = [k for k in box["children"] if self.get(k, "Visible")]
            free = self._room(box, prop) - self.get(box, "LayoutGap") * (len(shown) - 1)
            free -= sum(self.get(k, prop) for k in shown if not self.get(k, "FillPortions"))
            return max(0, free) * portions / sum(self.get(k, "FillPortions") for k in shown)
        align = str(self.get(node, "AlignInContainer") or self.get(box, "LayoutAlignItems"))
        return self._room(box, prop) if align.endswith("Stretch") else None

    def _width(self, node):
        placed = self._placed(node, "Width")
        if placed is not None:
            return placed
        if "Width" not in node["props"]:
            raise ValueError(f"{node['name']} has no width at App.Width {self.app['Width']}")
        return self.fx(node, node["props"]["Width"])

    def _height(self, node):
        placed = self._placed(node, "Height")
        if placed is not None:
            return placed
        if node["props"].get("AutoHeight") == "=true":
            return self.lines(node) * round(self.get(node, "Size") * 1.4)
        return self.fx(node, node["props"]["Height"])

    def lines(self, node):
        """How many lines a text takes in its width, breaking between words."""
        node = self.nodes[node] if isinstance(node, str) else node
        room = (self.get(node, "Width") - self.get(node, "PaddingLeft")) / (self.get(node, "Size") * CHAR)
        count, used = 1, 0
        for word in str(self.get(node, "Text")).split():
            if used and used + 1 + len(word) > room:
                count, used = count + 1, len(word)
            else:
                used += len(word) + bool(used)
        return count

    def cut(self, name, text):
        """What the control shows of a text: pa_build.ellipsis shortens it to the characters it counts."""
        node = self.nodes[name]
        found = re.search(r"RoundDown\(Coalesce\((.*?), 0\), 0\)", node["props"]["Text"])
        room = math.trunc(self.fx(node, found[1])) if found else len(text)
        return text if len(text) <= room else text[:room - 1] + "…"

    def bottom(self, name):
        return self.get(name, "Y") + self.get(name, "Height")
