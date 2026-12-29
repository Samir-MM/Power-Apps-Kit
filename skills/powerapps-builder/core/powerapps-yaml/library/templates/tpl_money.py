"""How an app writes amounts and percentages, and the fields that are worked out from others.

The column always holds a plain number: 1840 is S/ 1,840.00 and 35 is 35 %. Only what people read changes, so a filter,
a sum and SharePoint work with the number. The separators are the ones of the currency's country, written with a fixed
language ("en-US" or "de-DE"), because the format of the language of each browser would change from one person to another.
"""
import ast
import re
from dataclasses import dataclass

POINT, COMMA = "en-US", "de-DE"         # 1,840.50 and 1.840,50


@dataclass(frozen=True)
class Style:
    """What goes around a number. digits: decimals, always written; None writes only the ones it has (percentages)."""
    before: str = ""
    after: str = ""
    language: str = POINT
    digits: int = 2

    @property
    def symbol(self):
        return (self.before + self.after).strip()

    def text(self, value, digits=None):
        """Power Fx text of value, a formula. digits replaces the ones of the style, such as 0 in a big figure."""
        digits = self.digits if digits is None else digits
        def shown(pattern):
            return f'Text(Abs(amountValue), "[$-en-US]{pattern}", "{self.language}")'
        if digits is None:
            number = f'If(amountValue = RoundDown(amountValue, 0), {shown("#,##0")}, {shown("#,##0.##")})'
        else:
            number = shown("#,##0" + ("." + "0" * digits if digits else ""))
        before = f'"{self.before}" & ' if self.before else ""
        after = f' & "{self.after}"' if self.after else ""
        return f'With({{amountValue: {value}}}, If(amountValue < 0, "-", "") & {before}{number}{after})'


# code -> (before, after, separators, decimals)
CURRENCIES = {code: Style(*parts) for code, parts in {
    "PEN": ("S/ ", "", POINT, 2), "USD": ("US$ ", "", POINT, 2), "EUR": ("", " €", COMMA, 2), "MXN": ("MX$ ", "", POINT, 2),
    "COP": ("COP ", "", COMMA, 0), "CLP": ("CLP ", "", COMMA, 0), "ARS": ("AR$ ", "", COMMA, 2), "BRL": ("R$ ", "", COMMA, 2),
    "BOB": ("Bs ", "", COMMA, 2), "UYU": ("$U ", "", COMMA, 2), "PYG": ("₲ ", "", COMMA, 0), "CRC": ("₡", "", COMMA, 2),
    "GTQ": ("Q", "", POINT, 2), "HNL": ("L ", "", POINT, 2), "DOP": ("RD$ ", "", POINT, 2), "PAB": ("B/. ", "", POINT, 2),
    "GBP": ("£", "", POINT, 2)}.items()}
PERCENT = Style("", " %", POINT, None)


def currency(code):
    if code not in CURRENCIES:
        raise ValueError(f"the kit has no currency {code!r}; use one of: {', '.join(CURRENCIES)}")
    return CURRENCIES[code]


# ---------------------------------------------------------------- a field worked out from others

_ALLOWED = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Name, ast.Load, ast.Constant, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.USub)


def calc_names(expression, numbers):
    """The field names of an operation such as "Cantidad * Precio", checked: only number fields, numbers, + - * / ( )."""
    try:
        tree = ast.parse(expression.strip(), mode="eval")
    except (SyntaxError, ValueError):
        raise ValueError(f"calc {expression!r} is not an operation such as Cantidad * Precio") from None
    names = []
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED) or isinstance(node, ast.Constant) and (
                isinstance(node.value, bool) or not isinstance(node.value, (int, float))):
            raise ValueError(f"calc {expression!r} can only use number fields, numbers, + - * / and parentheses")
        if isinstance(node, ast.Name) and node.id not in names:
            if node.id not in numbers:
                raise ValueError(f"calc uses {node.id!r}, which is not a number field of this record; use {', '.join(numbers) or 'none'}")
            names.append(node.id)
    if not names:
        raise ValueError(f"calc {expression!r} does not use any field")
    return names


def calc_formula(expression, values, digits=2):
    """The same operation in Power Fx. values: field name -> formula of its number. A division by zero gives 0."""
    body = re.sub(r"(?<![\w.])[^\W\d]\w*", lambda m: values[m[0]], expression.strip())
    return f"IfError(Round({body}, {digits}), 0)"


def calc_value(expression, values, digits=2):
    """The same operation with the numbers of a sample row."""
    def run(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return values.get(node.id) or 0
        if isinstance(node, ast.UnaryOp):
            return -run(node.operand)
        a, b = run(node.left), run(node.right)
        return a + b if isinstance(node.op, ast.Add) else a - b if isinstance(node.op, ast.Sub) else a * b if isinstance(
            node.op, ast.Mult) else a / b
    try:
        made = round(run(ast.parse(expression.strip(), mode="eval").body), digits)
    except ZeroDivisionError:
        return 0
    return int(made) if made == int(made) else made
