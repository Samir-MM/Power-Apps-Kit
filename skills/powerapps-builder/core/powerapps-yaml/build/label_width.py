"""Width of a one-line button label in Segoe UI Semibold, the font Studio draws it in.

One average per letter is off by up to a quarter ("Filtros" needs 39 px at 14 px, not 50), so a label placed with it
sits to one side of its button."""
import re

from sizes import ICON_GAP, SIDE  # noqa: F401  read by the callers of this module

# hundredths of the text size -> the characters with that advance
_ADVANCE = {
    24: ',.:;·',
    26: "'ijlí",
    27: ' ',
    28: '|',
    29: 'I`Í',
    30: '!¡',
    33: '()[]{}',
    34: 'f',
    36: 't',
    37: 'r',
    38: '°',
    40: '-1J\\',
    41: '/',
    42: '_',
    43: '*s',
    44: '"?¿',
    46: 'z',
    47: 'cç',
    49: 'L',
    50: 'Fx–',
    51: 'vy',
    52: 'EakáÉãâàÊ',
    53: 'eéê',
    54: '7S',
    55: 'T',
    56: '$0235689',
    58: '4PYhnuúüñ',
    59: '#Z',
    60: 'Bbdgopqóõô',
    61: 'K',
    62: 'CRXÇ',
    64: 'V',
    67: 'AÁÃÂÀ',
    69: '+<=>^~',
    70: 'GUÚÜ',
    72: '&D',
    74: 'H',
    76: 'OQwÓÕÔ',
    77: 'NÑ',
    81: '…',
    84: '%',
    89: 'm',
    92: 'M',
    95: '@',
    97: 'W',
    100: '—',
}
_EM = {char: width / 100 for width, chars in _ADVANCE.items() for char in chars}


def width(text, size=14):
    """Width in px of the text at this size in px."""
    return sum(_EM.get(char, 0.58) for char in text) * size


def literal(formula):
    """The text of a formula that is only a quoted string, else None."""
    found = re.fullmatch(r'=\s*"((?:[^"]|"")*)"\s*', formula)
    return found[1].replace('""', '"') if found else None


def in_formula(formula, size_points):
    """Power Fx for the width in px of the Text of this control. Exact for a literal; for a formula, its length times
    the average letter of the longest text written in it."""
    text = literal(formula)
    if text is not None:
        return f"{width(text, size_points / 0.75):.0f}"
    parts = [part for part in re.findall(r'"((?:[^"]|"")*)"', formula) if re.search(r"[^\W\d]", part)]
    sample = max(parts, key=len, default="")
    if sample and "&" in formula:
        sample += "000"   # what is joined to the text is usually a number, and digits are wider than letters
    each = width(sample, 1) / 0.75 / len(sample) if sample else 0.72
    return f"Len(Self.Text) * Self.Size * {each:.2f}"
