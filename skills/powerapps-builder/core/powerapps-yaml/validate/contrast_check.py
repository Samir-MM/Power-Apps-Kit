"""Static sRGB contrast checks for Canvas controls. Unknown pixels require Studio review."""

from collections import Counter
import re

CLEAR = (0, 0, 0, 0)
WHITE = (255, 255, 255, 1)


def over(fg, bg):
    if fg is None or (bg is None and fg[3] < 1):
        return None
    if fg[3] == 1:
        return fg
    return tuple(fg[i] * fg[3] + bg[i] * (1 - fg[3]) for i in range(3)) + (1,)


def luminance(rgb):
    channels = (x / 255 for x in rgb[:3])
    linear = (x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in channels)
    return sum(c * weight for c, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


def ratio(a, b):
    lo, hi = sorted((luminance(a), luminance(b)))
    return (hi + 0.05) / (lo + 0.05)


def literal(expr):
    value = expr.strip().lstrip("=").lower()
    if value in ("color.transparent", "transparent"):
        return CLEAR
    if value in ("color.white", "white"):
        return WHITE
    if value in ("color.black", "black"):
        return (0, 0, 0, 1)
    value = re.sub(r'^colorvalue\(\s*"(.*?)"\s*\)$', r"\1", value)
    if re.fullmatch(r"#[0-9a-f]{6}([0-9a-f]{2})?", value):
        raw = bytes.fromhex(value[1:])
        return (*raw[:3], raw[3] / 255 if len(raw) == 4 else 1)
    if re.fullmatch(r"rgba\([\d.,\s]+\)", value):
        try:
            channels = tuple(float(c) for c in value[5:-1].split(","))
        except ValueError:
            return None
        if len(channels) == 4 and all(0 <= c <= 255 for c in channels[:3]) and 0 <= channels[-1] <= 1:
            return channels


def resolve(expr, tokens, mode, selected, split, props, depth=0):
    if not isinstance(expr, str) or depth > 8:
        return ""
    expr = expr.strip().lstrip("=").strip()
    if expr.startswith("Self."):
        return resolve(props.get(expr[5:], ""), tokens, mode, selected, split, props, depth + 1)
    if re.fullmatch(r"\w+(?:\.\w+)+", expr) and expr.split(".")[0] in tokens:
        key, *parts = expr.split(".")
        value = tokens[key]
        for record in tokens.values():
            if isinstance(record, dict) and record.get("Light") is value and mode in record:
                value = record[mode]
                break
        for part in parts:
            value = value.get(part) if isinstance(value, dict) else None
        return resolve(value, tokens, mode, selected, split, props, depth + 1)
    if expr.lower().startswith("if(") and expr.endswith(")"):
        args = split(expr[3:-1])
        if len(args) == 3:
            condition, yes, no = args
            if re.fullmatch(r"!?\w*DarkMode", condition, re.I):
                use = (mode == "Dark") != condition.startswith("!")
            elif re.search(r"selected|isactive|varUserMenu|current\w*\.|var\w*Row\b", condition, re.I):
                use = selected != (condition.startswith("!") or "<>" in condition)
            else:
                return ""
            return resolve(yes if use else no, tokens, mode, selected, split, props, depth + 1)
    return expr


def exclusive(a, b):
    """True when two Visible formulas test one expression against different literals (=X = "a" vs =X = "b")."""
    pattern = re.compile(r'=\s*([\w.]+)\s*=\s*"([^"]*)"\s*')
    ma, mb = pattern.fullmatch(a.strip()), pattern.fullmatch(b.strip())
    return bool(ma and mb and ma[1] == mb[1] and ma[2] != mb[2])


def audit(index, types, roots, rep, split):
    """Walk paint order. In manual groups, carry the backing plate and the last transparent hit target."""
    counts = Counter()
    unknown = set()
    failures = {}
    lowest = {}
    change = {}
    unchanged = set()
    navigation_issues = set()
    destinations = {kid for parent, (_, _, children, _) in index.items()
                    if parent.endswith("TopBar") for kid in children}

    def compare_state(name, state, before, after, same_content):
        if before is None or after is None:
            return
        delta = ratio(before, after)
        change[state] = min(change.get(state, 21), delta)
        if before == after and same_content:
            unchanged.add((name, state))

    def walk(names, background, mode, selected, manual=False):
        bg = background
        for pos, name in enumerate(names):
            if name not in index:
                continue
            p, variant, kids, line = index[name]
            kind = types.get(name)
            if p.get("Visible", "").lower() == "=false":
                continue

            def value(prop, default="", source=p):
                return resolve(source.get(prop, default), rep.tokens, mode, selected, split, source)

            def color(prop, default="Color.Transparent", source=p):
                return literal(value(prop, default, source))

            fill = color("Fill")
            base = over(fill, bg)

            def measure(role, state, ink, surface, minimum, review=False):
                if ink is None or surface is None:
                    unknown.add(name)
                    return
                score = ratio(over(ink, surface), surface)
                group = state + (" icon" if role.startswith("icon") else "")
                counts[group] += 1
                lowest[group] = min(lowest.get(group, 21), score)
                if score + 1e-9 < minimum:
                    key = (line, name, role, state, review)
                    if key not in failures or score < failures[key][0]:
                        failures[key] = (score, mode, selected, minimum)

            # Full-size backgrounds in a manual group, including the backing plate of ButtonWithIcon.
            width = p.get("Width", "").replace(" ", "")
            plate = manual and (
                name.endswith("IconFill")
                or (
                    kind in ("Rectangle", "Image")
                    and p.get("X", "=0") == "=0"
                    and p.get("Y", "=0") == "=0"
                    and width.endswith(".Width")
                    and (kind == "Rectangle" or p.get("Height") == "=Parent.Height")
                )
            )
            if selected and re.search(r"selected|current\w*\.|var\w*Row\b", p.get("Fill", ""), re.I):
                unselected = literal(resolve(p["Fill"], rep.tokens, mode, False, split, p))
                compare_state(name, "selected", over(unselected, bg), base, False)
            if plate:
                bg = None if kind == "Image" else base
                if kind == "Image":
                    unknown.add(name)
                continue
            # An icon centered on a conditional backing plate is visible only in its true branch.
            if manual and kind == "Image" and pos and names[pos - 1] in index:
                plate_props = index[names[pos - 1]][0]
                expression = plate_props.get("Fill", "")
                if expression.startswith("=If(") and expression.endswith(")"):
                    args = split(expression[4:-1])
                    if len(args) == 3 and p.get("Visible") == "=" + args[0] and names[pos - 1][3:] == name[3:]:
                        base = over(literal(resolve(args[1], rep.tokens, mode, selected, split, plate_props)), bg)
            tinted_nav = False
            if kind == "GroupContainer" and (re.search(r"(Tab|NavLink)(Mini)?$", name)
                    or (name in destinations and name.endswith(("Admin", "AdminMini")))):
                target = next((index[k][0] for k in kids if types.get(k) == "Classic/Button"), None)
                if target:
                    primary = literal(value("Primary", "varTheme.Color.Primary.Base"))
                    for state in ("HoverFill", "PressedFill"):
                        tint = color(state, source=target)
                        if primary and tint and (primary[:3] != tint[:3] or not 0 < tint[3] < 1):
                            navigation_issues.add((line, f"{name} {state} must use a translucent primary tint"))
                    marker = next((index[k][0] for k in kids if k.endswith("Indicator")), None)
                    tinted_nav = bool(fill and 0 < fill[3] < 1)
                    if tinted_nav and primary and (fill[:3] != primary[:3] or not 0.10 < fill[3] <= 0.30):
                        navigation_issues.add((line, f"{name} selected tint must be stronger than the default primary hover"))
                    if marker or tinted_nav:
                        desktop = index.get("btn" + name[3:].removesuffix("Mini"), (target,))[0]
                        expected = color("Fill", source=marker) if marker else color("Color", source=desktop)
                        svg = next((value("Image", source=index[k][0]) for k in kids if types.get(k) == "Image"), "")
                        strokes = re.findall(r"""(?:stroke|fill)=['"](#\w{6})['"]""", svg)
                        if not expected or not strokes or any(literal(c) != expected for c in strokes):
                            navigation_issues.add((line, f"{name} {mode} active icon must match its selection indicator"))
                        if not name.endswith("Mini") and any(color(k, source=target) != expected for k in
                                                            ("Color", "HoverColor", "PressedColor")):
                            navigation_issues.add((line, f"{name} {mode} active text must match its selection indicator"))
            if kind == "Rectangle" and name.endswith("Indicator"):
                measure("active navigation", "indicator", fill, bg, 3)
                for other in names[pos + 1:]:
                    if types.get(other) == "Classic/Button":
                        for prefix in ("Hover", "Pressed"):
                            tint = color(prefix + "Fill", source=index[other][0])
                            measure("active navigation", prefix.lower() + " indicator",
                                    over(tint, base), over(tint, bg), 3)
                        break
            if kind == "Gallery":
                base = over(color("TemplateFill"), base)
            for k in kids:
                # For a translucent selection the foreground glyph and bold text carry
                # the state. Measure both on their actual composite in the child walk.
                if types.get(k) != "Classic/Button" or fill == CLEAR or tinted_nav:
                    continue
                target = index[k][0]
                if target.get("OnSelect") == "=false" or (selected and "selected" in p.get("Fill", "").lower()):
                    for prefix in ("", "Hover", "Pressed"):
                        tint = color(prefix + "Fill", source=target)
                        measure(
                            "active navigation",
                            prefix.lower() + " indicator" if prefix else "indicator",
                            over(tint, base),
                            bg,
                            3,
                        )
            if kids:
                walk(kids, base, mode, selected, variant == "ManualLayout" or kind == "Gallery")
            control = kind in ("Classic/Button", "Classic/TextInput", "Classic/DropDown", "Classic/ComboBox")
            if control and "FocusedBorderColor" in p and p.get("FocusedBorderThickness") != "=0":
                # Modal scrims cover several controls, so the actual adjacent pixels vary.
                scrim = (
                    p.get("Text") == '=""'
                    and width.endswith(".Width")
                    and (p.get("Height") == "=Parent.Height" or name.endswith("Outside"))
                )
                measure("focus ring", "focus", color("FocusedBorderColor"), None if scrim else base, 3)
            if control and "SelectionColor" in p and "SelectionFill" in p:
                measure("selection", "selection", color("SelectionColor"), over(color("SelectionFill"), base), 4.5)
            if kind == "Image":
                svg = value("Image")
                pixels = set(re.findall(r"""(?:stroke|fill)=['"](#\w{6})['"]""", svg))
                # A drawing that also takes colors from the theme has parts on parts: no single ink over the page.
                themed = re.search(r"""(?:stroke|fill)=['"]"\s*&""", svg)
                if len(pixels) != 1 or themed:
                    unknown.add(name)
                    continue
                ink = literal(pixels.pop())
                need, role = 3, "icon"
            elif kind in ("ModernText", "Classic/Label", "Label") or control:
                if p.get("Text") == '=""' and kind != "Classic/TextInput":
                    continue
                if "Color" not in p:
                    # Studio paints the control's default text color, which the catalog does not record: a missing
                    # Color is not transparent (that measured 1.00:1). Review it in Studio instead.
                    unknown.add(name)
                    continue
                ink = color("Color")
                if ink == CLEAR and kind == "Classic/Button" and p.get("Tooltip"):
                    continue
                size = value("Size")
                px = float(size) if re.fullmatch(r"\d+(\.\d+)?", size) else 0
                if kind != "ModernText":
                    px *= 4 / 3
                bold = value("FontWeight").endswith(".Bold")
                need, role = (3 if px >= (18.66 if bold else 24) else 4.5), "text"
            else:
                continue
            if selected:
                measure(role, "selected", ink, base, need)
            else:
                measure(role, "normal", ink, base, need)
            if control:
                for prefix in ("Hover", "Pressed", "Disabled"):
                    if prefix + "Color" in p or prefix + "Fill" in p:
                        fg = color(prefix + "Color") if prefix + "Color" in p else ink
                        surface = over(color(prefix + "Fill"), bg) if prefix + "Fill" in p else base
                        measure(role, prefix.lower(), fg, surface, need, prefix == "Disabled")
                        if prefix != "Disabled" and prefix + "Fill" in p:
                            same_border = p.get(prefix + "BorderColor", p.get("BorderColor")) == p.get(
                                "BorderColor"
                            )
                            compare_state(name, prefix.lower(), base, surface, fg == ink and same_border)
            elif manual:
                for other in names[pos + 1 :]:
                    if types.get(other) != "Classic/Button":
                        continue
                    target = index[other][0]
                    if target.get("Visible") == "=false" or ".Width" not in target.get("Width", ""):
                        continue
                    if exclusive(p.get("Visible", ""), target.get("Visible", "")):
                        continue   # never shown together (gallery section row vs. item row)
                    if color("Fill", source=target) != CLEAR:
                        continue
                    for prefix in ("Hover", "Pressed"):
                        tint = color(prefix + "Fill", source=target)
                        if tint != CLEAR:
                            measure(
                                role + " under " + other,
                                prefix.lower(),
                                over(tint, over(ink, base)),
                                over(tint, base),
                                need,
                            )
                    break

    for mode in ("Light", "Dark"):
        for selected in (False, True):
            for names, screen_fill in roots:
                surface = literal(resolve(screen_fill, rep.tokens, mode, selected, split, {}))
                walk(names, over(surface, WHITE), mode, selected)
    rep.note(
        0,
        "Contrast: minimum ratios across light/dark and selection branches: "
        + (", ".join(f"{key} {lowest[key]:.2f}:1 ({n})" for key, n in counts.items()) or "no static pairs"),
    )
    for (line, name, role, state, review), (score, mode, selected, limit) in failures.items():
        message = (
            f"{name} {role} {state} {mode}{' (selected branch)' if selected else ''} {score:.2f}:1 < {limit}:1"
        )
        if review:
            rep.review("Contrast", "disabled state", message)
        else:
            rep.warn(line, "contrast " + message)
    for line, message in sorted(navigation_issues):
        rep.warn(line, message)
    if change:
        rep.note(
            0,
            "Contrast: minimum background change from rest (diagnostic): "
            + ", ".join(f"{k} {v:.2f}:1" for k, v in change.items()),
        )
    for name, state in sorted(unchanged):
        rep.review("Contrast", "same text, border and fill on interaction, check feedback", f"{name} {state}")
    for name in sorted(unknown):
        rep.review("Contrast", "unresolved backgrounds, formulas or images: inspect in Studio", name)
    if not counts:
        rep.review("Contrast", "no measurable static colors", str(rep.path))
