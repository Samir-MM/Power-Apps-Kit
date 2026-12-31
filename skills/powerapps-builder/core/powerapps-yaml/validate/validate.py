#!/usr/bin/env python3
"""Check Power Apps paste YAML against the verified catalog before pasting it in Studio.

Usage: python3 validate.py [--strict] FILE [FILE ...]
Use --strict before copying to reject warnings as well as errors.
Uses libyaml when PyYAML has it, which parses about six times faster.

Accepts both paste formats: a list of controls, or a `Screens:` block.
Prints `file:line: error|warning: message` and exits 1 when any error is found.
Errors are things Studio rejects or shows as a red X; warnings break house rules
(layout rules, naming) that Studio accepts.
Needs PyYAML (pip install pyyaml).
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
import kit_paths  # noqa: E402,F401  every code folder of the kit on sys.path
import argparse
import ast
import difflib
import json
import operator
import re
import sys
from pathlib import Path

import yaml

import filter_policy
import icons as icon_library
import label_width
import sizes
import preview
import project_tree

CATALOG = Path(__file__).resolve().parent.parent / "catalog/catalog.json"
# libyaml is about six times faster; both loaders give the same nodes and line marks.
LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)

# Identifiers that look valid but do not exist; each was a real mistake.
KNOWN_BAD = {
    "App.ActiveScreenSize": "does not exist; read the screen's Size (scrName.Size) and compare with ScreenSize.Small..ExtraLarge",
}
NODE_KEYS = {"Control", "Variant", "Properties", "Children", "Layout", "IsLocked", "Group", "ComponentName", "ComponentLibraryUniqueName"}
PLAIN_FORMULA = re.compile(r"^(\s*)([A-Za-z][\w.]*): (=.*)$")
SIMPLE_ENUM = re.compile(r"^=('?[A-Za-z][\w.]*'?)\.([A-Za-z0-9]\w*)$")
NAME = re.compile(r"^[a-z][a-z0-9]*[A-Z0-9][A-Za-z0-9]*$")
AUTOLAYOUT_VARIANTS = {"AutoLayout"}
GRID_VARIANTS = {"GridLayout"}


class Report:
    every = False        # --all: name every control of a review item

    def __init__(self, path):
        self.path, self.errors, self.warnings = path, 0, 0
        # Design-system records set in a screen's OnVisible: {"varTheme": {"Text": {"Title": {"Size": "24"}}}}
        self.tokens = {}
        self.reviews = {}
        self.focus_roles = None  # None: no manifest next to the file, judge a gallery by its own properties
        self.templates = {}  # control name -> screen template that drew it, from the components manifest
        self.brand_actions = set()
        self.results = {}
        self.ran = set()     # "control.property" that check_running_app already reported
        self.found = None    # a list: the findings wait there and summary() prints them grouped

    def review(self, section, reason, name):
        self.reviews.setdefault((section, reason), []).append(name)

    def run(self, section, check, *args):
        # Exclude findings already assigned by a nested section.
        def unassigned():
            return self.errors + self.warnings - sum(self.results.values())
        before = unassigned()
        check(*args)
        self.results[section] = self.results.get(section, 0) + unassigned() - before

    def summary(self):
        for (section, reason), names in self.reviews.items():
            some = names if self.found is None or self.every else names[:8]
            self.note(0, f"{section}: {reason} ({len(names)}): " + ", ".join(some)
                      + (f" and {len(names) - len(some)} more (--all names them)" if len(some) < len(names) else ""))
        self.flush()
        other = self.errors + self.warnings - sum(self.results.values())
        status = {"YAML/layout": "FAIL" if other else "PASS"}
        for section, count in self.results.items():
            status[section] = "FAIL" if count else "REVIEW" if any(k == section for k, _ in self.reviews) else "PASS"
        print(" | ".join(f"{k}: {v}" for k, v in status.items()) + " | Studio: PENDING")

    def number(self, value):
        return _literal(value, self.tokens)

    def error(self, line, msg):
        self.errors += 1
        self.tell("error", line, msg)

    def warn(self, line, msg):
        self.warnings += 1
        self.tell("warning", line, msg)

    def note(self, line, msg):
        """Information that never fails a check, even with --strict."""
        self.tell("note", line, msg)

    def tell(self, severity, line, msg):
        if self.found is None:
            print(f"{self.path}:{line}: {severity}: {msg}")
        else:
            self.found.append((severity, line, msg))

    def flush(self):
        """Prints what was found. The same finding on three or more controls is one line, with every control and its line."""
        kinds = {}
        for severity, line, msg in self.found or ():
            kind = re.sub(r"\d+", "#", re.sub(r"'[^']*'", "''", msg)) if "'" in msg else (line, msg)
            kinds.setdefault((severity, kind), []).append((line, msg))
        for (severity, _), same in kinds.items():
            for line, msg in same if len(same) < 3 else same[:1]:
                print(f"{self.path}:{line}: {severity}: {msg}")
            if len(same) >= 3:
                others = [re.search("'([^']*)'", msg)[1] + (f":{line}" if line else "") for line, msg in same[1:]]
                print(f"    the same {severity} on {len(others)} more: {', '.join(others)}")


def load_catalog():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    return catalog["controls"], catalog["context"]


def line_of(node):
    return node.start_mark.line + 1


def mapping(node, rep, what):
    """Return [(key, key_node, value_node)] and report duplicate keys (Studio: PA1001)."""
    if not isinstance(node, yaml.MappingNode):
        rep.error(line_of(node), f"{what} must be a mapping")
        return []
    seen, items = {}, []
    for k, v in node.value:
        if k.value in seen:
            rep.error(line_of(k), f"duplicate key '{k.value}' (first at line {seen[k.value]}); Studio rejects the paste with PA1001")
        seen[k.value] = line_of(k)
        items.append((k.value, k, v))
    return items


EXIT_SIGNOUT = re.compile(r"\bExit\s*\(\s*true\s*\)", re.IGNORECASE)


def check_raw_lines(text, rep):
    """One-line formulas that YAML misreads: ': ' breaks parsing, ' #' starts a comment.
    Also: Exit(true) is forbidden because it signs the user out of Microsoft on the device."""
    for i, line in enumerate(text.splitlines(), 1):
        if EXIT_SIGNOUT.search(line):
            rep.error(i, "Exit(true) signs the user out of Microsoft on this device; use Exit() to close the app")
        m = PLAIN_FORMULA.match(line)
        if not m:
            continue
        value = m.group(3)
        if " #" in value:
            rep.error(i, f"'{m.group(2)}' contains ' #', which YAML reads as a comment; write the formula as a |- block")
        elif ": " in value:
            rep.error(i, f"'{m.group(2)}' contains ': ' on one line; write the formula as a |- block")


def check_value(prop, spec, value_node, rep, where):
    value = value_node.value if isinstance(value_node, yaml.ScalarNode) else None
    line = line_of(value_node)
    if value is None:
        rep.error(line, f"{where}.{prop} must be a formula string")
        return
    if not value.startswith("="):
        rep.error(line, f"{where}.{prop} must start with '=' (got {value[:30]!r})")
        return
    for bad, why in KNOWN_BAD.items():
        if bad in value:
            rep.error(line, f"{where}.{prop}: {bad} {why}")
    if spec and spec.get("enum"):
        m = SIMPLE_ENUM.match(value.strip())
        if m and m.group(1).strip("'").split(".")[0] == spec["enum"].strip("'").split(".")[0]:
            if spec.get("values") and m.group(2) not in [str(v) for v in spec["values"]]:
                rep.error(line, f"{where}.{prop}: {m.group(2)} is not a member of {spec['enum']} ({', '.join(map(str, spec['values']))})")


def allowed_props(entry, variant, parent_kind, context):
    props = {}
    for name, spec in entry["properties"].items():
        if spec.get("variants") and variant not in spec["variants"]:
            continue
        props[name] = spec
    # Studio accepts parent-context properties under any parent and drops the ones
    # that do not apply, so all are allowed; the parent decides which take effect.
    for ctx in entry.get("parent_context") or []:
        props.update(context["parent_context_properties"][ctx])
    return props


def check_control(name, key_node, node, parent_kind, parent_type, catalog, context, rep, names):
    controls = catalog
    if name in names:
        rep.error(line_of(key_node), f"control name '{name}' is already used at line {names[name]}; names are unique in the whole app")
    names[name] = line_of(key_node)
    if not NAME.match(name):
        rep.warn(line_of(key_node), f"'{name}' does not follow the naming rule: lowercase type prefix + PascalCase name, for example btnSave")
    fields = {k: (kn, v) for k, kn, v in mapping(node, rep, f"control '{name}'")}
    for k, (kn, _) in fields.items():
        if k not in NODE_KEYS:
            rep.error(line_of(kn), f"'{name}': unknown node key '{k}' (did you mean to put it under Properties?)")
    if "Control" not in fields:
        rep.error(line_of(key_node), f"'{name}' has no Control key")
        return
    ctl_node = fields["Control"][1]
    ctl = ctl_node.value
    ctype, _, version = ctl.partition("@")
    entry = controls.get(ctype)
    if entry is None:
        rep.error(line_of(ctl_node), f"'{name}': control type '{ctype}' is not in the verified catalog")
        return
    want = entry["yaml"].partition("@")[2]
    if version != want:
        rep.error(line_of(ctl_node), f"'{name}': {ctype} version is {version or 'missing'}, the verified version is {want}")
    if entry.get("status") == "preview":
        rep.warn(line_of(ctl_node), f"'{name}': {ctype} is a preview control; its name or properties may change")
    variant = fields["Variant"][1].value if "Variant" in fields else None
    if variant is not None and entry.get("variants") and variant not in entry["variants"]:
        rep.error(line_of(fields["Variant"][1]), f"'{name}': Variant '{variant}' is not one of {', '.join(entry['variants'])}")
    for key, value in (entry.get("node_keys") or {}).items():
        if key not in fields:
            rep.error(line_of(key_node), f"'{name}': {ctype} needs the node key {key}: {value} next to Control (Studio: PA1011)")
    props = allowed_props(entry, variant, parent_kind, context)
    set_props = {}
    if "Properties" in fields:
        for prop, kn, vn in mapping(fields["Properties"][1], rep, f"'{name}'.Properties"):
            set_props[prop] = vn
            base = prop.split(".")[0]
            if prop not in props and not ("." in prop and base in props and props[base]["type"] in ("Table", "DataSource")):
                rep.error(line_of(kn), f"'{name}': {ctype} has no property '{prop}' here (Studio: PA2108)")
                continue
            own = entry["properties"].get(prop)
            if own is not None and not own.get("verified"):
                rep.warn(line_of(kn), f"'{name}': {ctype}.{prop} is not verified in Studio (needs a connected data source); set it in Studio instead")
            check_value(prop, props.get(prop), vn, rep, name)
    check_house_rules(name, ctype, variant, set_props, parent_kind, fields, rep, key_node)
    kind = "auto" if variant in AUTOLAYOUT_VARIANTS else "grid" if variant in GRID_VARIANTS else None
    if "Children" in fields:
        children = fields["Children"][1]
        if entry.get("children") is None and ctype not in ("GroupContainer", "Gallery", "Form", "FormViewer", "ModernCardGallery"):
            rep.warn(line_of(children), f"'{name}': {ctype} is not known to hold children")
        walk_list(children, kind, ctype, catalog, context, rep, names)


def text_width(text, size, font="", bold=False):
    """Rough one-line width in px. Monospace glyphs are 0.6 em; proportional ones average about 0.55 em."""
    per_char = 0.6 if "Courier" in font else 0.55
    return len(text) * size * per_char * (1.08 if bold else 1)


RESERVED_NAMES = {"Parent", "Self", "ThisItem", "ThisRecord", "And", "Or", "Not", "In", "Exactin", "As"}


def check_reserved_columns(name, props, rep, line):
    """A record column named Parent, Self, ThisItem... clashes with the Power Fx keyword (Studio 2026-12-15:
    Filter(Table({..., Parent: ""}), Parent = "") compared the parent control with text and every row showed errors)."""
    for prop, node in props.items():
        formula = re.sub(r'"(?:[^"]|"")*"', '""', str(node.value))
        for column in set(re.findall(r"[{,]\s*([A-Za-z_]\w*)\s*:", formula)) & RESERVED_NAMES:
            rep.error(line, f"'{name}'.{prop}: a column named '{column}' clashes with the Power Fx keyword {column}; rename it (for example Section, Owner, Item)")


def check_text_fits(name, ctype, props, rep, line):
    """A fixed-width one-line text whose string is wider than its Width wraps onto a second line."""
    if ctype != "ModernText":
        return
    raw = {k: str(props[k].value).strip() for k in ("Text", "Width", "Size") if k in props}
    text = re.fullmatch(r'="((?:[^"]|"")*)"', raw.get("Text", ""))
    width, size = rep.number(raw.get("Width")), rep.number(raw.get("Size"))
    if not (text and width and size):
        return
    font = str(props["Font"].value) if "Font" in props else ""
    bold = "Bold" in str(props["FontWeight"].value) if "FontWeight" in props else False
    pads = sum(float(str(props[k].value).strip("= ")) for k in ("PaddingLeft", "PaddingRight")
               if k in props and re.fullmatch(r"=\s*\d+(\.\d+)?\s*", str(props[k].value)))
    need = text_width(text.group(1).replace('""', '"'), size, font, bold) + pads + 8
    if need > width:
        rep.warn(line, f"'{name}': \"{text.group(1)}\" at Size {size:g} needs about {need:.0f} px but Width is {width:g}; it wraps onto a second line (references/layout.md, Text width)")


def check_house_rules(name, ctype, variant, props, parent_kind, fields, rep, key_node):
    line = line_of(key_node)
    if ctype == "GroupContainer":
        missing = [p for p in ("RadiusTopLeft", "RadiusTopRight", "RadiusBottomLeft", "RadiusBottomRight", "DropShadow") if p not in props]
        if missing:
            rep.warn(line, f"'{name}': containers should set {', '.join(missing)} (Studio's defaults add rounding and a shadow)")
        if parent_kind == "auto" and not {"LayoutMinHeight", "LayoutMinWidth"} <= props.keys():
            rep.warn(line, f"'{name}': a container inside an auto-layout container needs LayoutMinHeight: =0 and LayoutMinWidth: =0")
    default = props.get("Default")
    if ctype == "ModernDropdown" and default is not None and re.fullmatch(r"=\s*\{\s*Value\s*:\s*Blank\(\s*\)\s*\}\s*", str(default.value)):
        rep.error(line_of(default), f"'{name}'.Default: Studio rejects {{Value: Blank()}}, a value without a type that does not match Items; "
                                    'to start empty write {Value: ""} (Studio 2026-12-28)')
    image = props.get("Image")
    if ctype == "Image" and image is not None and "data:image/svg+xml" in str(image.value) and "EncodeUrl(" not in str(image.value):
        rep.warn(line, f"'{name}': an SVG data URI without EncodeUrl breaks at the first '#' (colors); use build/svg_to_image.py")
    if ctype == "ModernText" and "Height" in props and props.get("AutoHeight") is not None and props["AutoHeight"].value.strip() == "=true":
        rep.warn(line, f"'{name}': AutoHeight=true ignores Height; remove Height")
    if (ctype == "ModernText" and props.get("AutoHeight") is not None and props["AutoHeight"].value.strip() == "=true"
            and "Size" in props and "varTheme" in str(props["Size"].value)):
        rep.error(line, f"'{name}': AutoHeight=true with a token Size: the token is blank while Studio lays out the "
                        "pasted screen, so the text clips or scrolls. Give a wrapping text a literal Size "
                        "(references/design-system.md)")
    value = rep.number(props["Size"].value) if "Size" in props else None
    if value is not None:
        floor = 9 if ctype.startswith("Classic/") else 12
        if value < floor:
            unit = "pt (12 px)" if floor == 9 else "px"
            rep.warn(line, f"'{name}': Size {value:g} is below the {floor} {unit} minimum for readable UI text (references/layout.md, UI sizes)")
    check_text_fits(name, ctype, props, rep, line)
    check_reserved_columns(name, props, rep, line)
    if parent_kind == "auto" and ctype == "GroupContainer" and "Width" in props and "FillPortions" not in props:
        rep.warn(line, f"'{name}': a container inside an auto-layout container defaults to FillPortions 1, which ignores Width; add FillPortions: =0")


def walk_list(node, parent_kind, parent_type, catalog, context, rep, names):
    if not isinstance(node, yaml.SequenceNode):
        rep.error(line_of(node), "Children must be a list of '- name:' items")
        return
    for item in node.value:
        items = mapping(item, rep, "list item")
        if len(items) != 1:
            rep.error(line_of(item), "each list item must hold exactly one control: '- name:'")
            continue
        name, kn, vn = items[0]
        check_control(name, kn, vn, parent_kind, parent_type, catalog, context, rep, names)


def check_screens(node, catalog, context, rep, names):
    screen_props = context["screen"]["properties"]
    for sname, kn, sn in mapping(node, rep, "Screens"):
        if sname in names:
            rep.error(line_of(kn), f"screen name '{sname}' is already used at line {names[sname]}")
        names[sname] = line_of(kn)
        if not sname.startswith("scr"):
            rep.warn(line_of(kn), f"screen '{sname}' should be named scrSomething")
        if isinstance(sn, yaml.ScalarNode) or (isinstance(sn, yaml.MappingNode) and not sn.value):
            continue
        fields = {k: (k2, v) for k, k2, v in mapping(sn, rep, f"screen '{sname}'")}
        for k, (k2, _) in fields.items():
            if k not in ("Properties", "Children"):
                rep.error(line_of(k2), f"screen '{sname}': unknown key '{k}'")
        if "Properties" in fields:
            for prop, pk, pv in mapping(fields["Properties"][1], rep, f"'{sname}'.Properties"):
                if prop not in screen_props:
                    rep.error(line_of(pk), f"screen '{sname}' has no property '{prop}' (screen properties: {', '.join(screen_props)})")
                    continue
                check_value(prop, screen_props[prop], pv, rep, sname)
        if "Children" in fields:
            walk_list(fields["Children"][1], None, "Screen", catalog, context, rep, names)


UNPARSED = object()


def _on_one_line(root):
    """Every rule reads a formula the same way, however it is laid out: build/format_fx.py breaks the long ones in lines."""
    pending = [root]
    while pending:
        node = pending.pop()
        if isinstance(node, yaml.MappingNode):
            pending += [value for _, value in node.value]
        elif isinstance(node, yaml.SequenceNode):
            pending += node.value
        elif isinstance(node, yaml.ScalarNode) and node.value.startswith("=") and "\n" in node.value:
            if "Copy(\n" not in node.value:      # the setup screen: its text is compared with the files, line by line
                node.value = _joined(node.value)
    return root


def _joined(formula):
    parts = re.split(r'("(?:[^"]|"")*")', _strip_comments(formula))
    code = [part if i % 2 else re.sub(r"\s*\n\s*", "\n", part) for i, part in enumerate(parts)]
    for i in range(0, len(code), 2):
        code[i] = re.sub(r"(?<=[({\[])\n|\n(?=[)}\]])", "", code[i]).replace("\n", " ")
    return "".join(code).rstrip()


def parse(text, rep):
    """Compose the document once; every check reads this tree. Returns UNPARSED after reporting a parse error."""
    try:
        return _on_one_line(yaml.compose(text, Loader=LOADER))
    except yaml.YAMLError:
        pass
    try:  # the pure-Python parser words its errors the same way on every machine
        return yaml.compose(text, Loader=yaml.SafeLoader)
    except yaml.YAMLError as err:
        mark = getattr(err, "problem_mark", None)
        rep.error(mark.line + 1 if mark else 0, f"YAML does not parse: {getattr(err, 'problem', err)}")
    return UNPARSED


INTERACTIVE = re.compile(r"^(Classic/(Button|TextInput|Toggle|DropDown|ComboBox|Radio|CheckBox|Slider|DatePicker)"
                         r"|Modern(Button|TextInput|NumberInput|Dropdown|Combobox|DatePicker|Toggle|Checkbox|Radio|"
                         r"TabList|Avatar|Slider))$")


def check_components(path, types, rep, required):
    """Every control comes from the component library (library/components/shadcn.py), customized through theme, variant, size
    and overrides. pa_build.write_screens writes <app>.components.json with each library control and each custom one
    with its reason. A whole app (Screens:) must have it; a control in neither is invented by hand, and a custom
    interactive control must name the library components tried ("tried: ...") (Studio 2026-12-18:
    hand-made toggles, tabs and buttons that Studio drew wrong)."""
    manifest_path = Path(path).with_suffix("").with_suffix(".components.json")
    if not manifest_path.exists():
        if required:
            rep.error(0, f"no components manifest ({manifest_path.name}): build the app with pa_build.write_app or "
                         "write_screens from library components (shadcn.component) so the manifest proves every "
                         "control comes from the library")
        return
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        rep.error(0, f"{manifest_path.name} does not parse ({err})")
        return
    rep.focus_roles = {n: entry["focus_role"] for n, entry in manifest.items()
                       if isinstance(entry, dict) and "focus_role" in entry}
    rep.brand_actions = {n for n, entry in manifest.items() if isinstance(entry, dict) and entry.get("brand_action")}
    rep.templates = {n: entry["template"] for n, entry in manifest.items()
                     if isinstance(entry, dict) and entry.get("template")}
    custom = []
    for name, ctype in sorted(types.items()):
        if not INTERACTIVE.match(ctype):
            continue
        entry = manifest.get(name) or {}
        if entry.get("lib"):
            continue
        reason = entry.get("custom")
        if not reason:
            rep.error(0, f"'{name}' ({ctype}) is not a component-library control: build it with shadcn.component(...) "
                         "and customize only its theme, variant, size and overrides (GUIDE.md, Library components only)")
        elif "tried:" not in reason:
            rep.error(0, f"custom control '{name}' ({ctype}): the library covers this type; use its component, or "
                         "name the components tried and why none fits in the reason ('tried: ...')")
        else:
            custom.append((name, ctype, reason))
    for name, ctype, reason in custom:
        rep.note(0, f"custom control '{name}' ({ctype}): {reason}")


def validate(path, catalog, context, require_components=False, source=None, lists=None, grouped=False, every=False):
    rep = Report(path)
    if grouped:
        rep.found, rep.every = [], every
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        rep.error(0, f"cannot read file ({getattr(err, 'strerror', None) or err})")
        return rep
    check_raw_lines(text, rep)
    root = parse(text, rep)
    if root is UNPARSED:
        return rep
    load_tokens(root, rep)
    rep.run("Startup", check_startup, path, text, rep, source, lists)
    names = {}
    if root is None:
        rep.error(1, "file is empty")
    elif isinstance(root, yaml.MappingNode):
        top = mapping(root, rep, "document")
        if [k for k, _, _ in top] != ["Screens"]:
            rep.error(1, "a mapping document must have the single top key 'Screens:'")
        for k, _, v in top:
            if k == "Screens":
                check_screens(v, catalog, context, rep, names)
    else:
        walk_list(root, None, "Screen", catalog, context, rep, names)
    check_nested_equals(root, rep)
    types = control_types(root)
    rep.run("Contrast", check_contrast, root, types, rep)
    rep.run("Architecture", check_screen_contract, root, types, rep)
    rep.run("Modals", check_modal_layers, root, types, rep)
    rep.run("Power Fx", check_select_targets, text, types, catalog, rep)
    check_svgs_and_icons(text, rep)
    check_library_icons(text, rep)
    check_profile_photos(text, rep)
    check_containment(root, rep)
    check_children_fit(root, rep)
    check_row_alignment(root, rep)
    check_switching_row(root, rep)
    check_scroll_end(root, rep)
    check_bottom_space(root, rep)
    check_navigation(root, rep)
    check_sparse_screens(root, rep)
    check_modal_size(root, rep)
    check_fluid_inputs(root, rep)
    check_toggle_text(root, types, rep)
    check_nested_galleries(root, types, rep)
    check_cross_size(root, rep)
    check_token_refs(text, rep)
    check_app_names(path, text, rep)
    rep.run("Power Fx", check_missing_names, path, root, rep, source, lists)
    rep.run("Power Fx", check_studio_reads, text, types, rep)
    check_forms_and_grids(text, rep)
    check_theme_modes(text, rep)
    rep.run("Architecture", check_toasts, path, root, rep)
    rep.run("Architecture", check_users_access, path, root, rep)
    rep.run("YAML/layout", check_wide_pills, root, rep)
    rep.run("YAML/layout", check_button_room, root, rep)
    check_shared_positions(root, rep)
    rep.run("YAML/layout", check_stretched_galleries, root, rep)
    rep.run("Power Fx", check_fixed_conditions, path, root, rep)
    rep.run("Power Fx", check_running_app, path, root, rep)
    check_row_index(root, rep)
    check_blank_text(root, rep)
    whole_app = isinstance(root, yaml.MappingNode) and body_get(root, "Screens") is not None
    rep.run("Architecture", check_components, path, types, rep, require_components or whole_app)
    if rep.templates:
        rep.run("Architecture", check_template_looks, _control_index(root), rep)
    rep.run("Architecture", check_table_finish, _control_index(root), types, rep)
    rep.run("Accessibility", check_brand_targets, root, rep)
    rep.run("YAML/layout", check_menu_opener, root, rep)
    rep.run("YAML/layout", check_print, root, rep)
    rep.run("Performance", check_performance, root, rep, path, source, lists)
    return rep


MAX_SCREEN_CONTROLS = 300  # App Checker's performance tip; Microsoft calls it guidance, not a hard limit
MAX_APP_CONTROLS = 500  # community figure only: reported as a note
MAX_FORMULA = 100_000  # house threshold; Microsoft says almost every app with a slow Studio has a formula over 256,000
WRITES = ("Collect(", "ClearCollect(", "Remove(")  # Patch( is checked apart: its record form writes nothing
RECORD_PATCH = re.compile(r"(ThisItem|ThisRecord|Self|Parent|(var|loc)[A-Z]\w*)\b|[{(]|\w+\(")
LOCAL_SOURCE = re.compile(r"(col|var|loc)[A-Z]|Table\(|Sequence\(|ThisItem|ThisRecord|Self\b|Parent\b|\[")
LOCAL_WRAPPERS = {"Table", "Sequence"}
# The first argument, with any wrapping calls: Filter(Sort(Tareas, ...)) gives wrappers ['Sort'] and source 'Tareas'
PER_ROW_CALL = re.compile(r"\b(LookUp|Filter|First|CountIf|Sum)\(\s*((?:\w+\(\s*)*)([^,()]*)")
SEARCH_INPUTS = {"Classic/TextInput": ("DelayOutput", "=true"), "ModernCombobox": ("DelayOutput", "=true"),
                 "ModernTextInput": ("TriggerOutput", "=TriggerOutput.Delayed")}


def _writes_per_row(body):
    """True when a ForAll body writes to a source: Collect, Remove or Patch on a source.
    Patch(Index(rows, Value), {N: Value}) or Patch(ThisRecord, {...}) only merges records."""
    if any(w in body for w in WRITES):
        return True
    for m in re.finditer(r"\bPatch\(\s*", body):
        if not RECORD_PATCH.match(body, m.end()):
            return True
    return False


def _per_row_source(m):
    """(source, is_local) of a PER_ROW_CALL match, looking through wrapping calls."""
    wrappers = re.findall(r"\w+", m.group(2))
    source = m.group(3).strip() or (wrappers[-1] if wrappers else "")
    local = any(w in LOCAL_WRAPPERS for w in wrappers) or bool(LOCAL_SOURCE.match(source))
    return source, local


def _calls_inside(formula, fname):
    """Bodies of every fname( ... ) call, with balanced parentheses."""
    out, i = [], 0
    while (i := formula.find(fname + "(", i)) >= 0:
        depth, j = 0, i + len(fname)
        while j < len(formula):
            depth += formula[j] == "("
            depth -= formula[j] == ")"
            if depth == 0:
                break
            j += 1
        out.append(formula[i + len(fname) + 1:j])
        i = j
    return out


def _controls(children, screen, in_gallery=None):
    """(screen, name, type, {prop: (line, formula)}, nearest gallery name or None, gallery depth, key node)."""
    pending = [(children, in_gallery, 0)]
    while pending:
        node, gal, depth = pending.pop()
        if not isinstance(node, yaml.SequenceNode):
            continue
        for item in node.value:
            if not (isinstance(item, yaml.MappingNode) and len(item.value) == 1):
                continue
            key, body = item.value[0]
            ctype = (body_value(body, "Control") or "").partition("@")[0]
            props = {}
            pn = body_get(body, "Properties")
            if isinstance(pn, yaml.MappingNode):
                props = {k.value: (line_of(k), v.value) for k, v in pn.value if isinstance(v, yaml.ScalarNode)}
            level = depth + (ctype == "Gallery")
            yield screen, key.value, ctype, props, gal, level, key
            pending.append((body_get(body, "Children"), key.value if ctype == "Gallery" else gal, level))


def check_accessibility(ctls, rep):
    """Check literal omissions. Runtime visibility and actual keyboard order need Studio."""
    classic_inputs = {"Classic/TextInput", "Classic/Toggle", "Classic/ComboBox", "Classic/DatePicker",
                      "Classic/DropDown", "Classic/Radio", "Classic/Slider"}
    buttons = {(name, gallery) for _, name, kind, props, gallery, *_ in ctls
               if kind == "Classic/Button" and "OnSelect" in props
               and props.get("Visible", (0, "=true"))[1].lower() != "=false"
               and rep.number(props.get("TabIndex", (0, "=0"))[1]) != -1}
    parent = {name: gallery for _, name, kind, _, gallery, *_ in ctls if kind == "Gallery"}
    with_buttons = set()
    for _, gallery in buttons:  # a button also counts for the galleries around its own
        while gallery and gallery not in with_buttons:
            with_buttons.add(gallery)
            gallery = parent.get(gallery)
    interactive_rows = {gallery for _, _, kind, props, gallery, *_ in ctls
                        if gallery and ("OnSelect" in props or "OnChange" in props or kind in classic_inputs)}
    underlines = {n[3:] for _, n, kind, props, *_ in ctls
                  if kind == "Rectangle" and "Visible" in props and "Fill" in props and n.startswith("rct")}
    scrollable = {n for _, n, kind, props, *_ in ctls if kind == "Gallery"
                  and props.get("ShowScrollbar", (0, "=true"))[1] != "=false"}
    for _, name, kind, props, gallery, _, key in ctls:
        p = {k: v.strip() for k, (_, v) in props.items()}
        def empty(k):
            return bool(re.fullmatch(r'(?:=\s*(?:"\s*"|Blank\(\))?)?', p.get(k, ""), re.I))

        def issue(prop, reason):
            rep.warn(props.get(prop, (line_of(key),))[0], f"{name}.{prop}: {reason}")

        if kind == "Classic/Button" and p.get("Text", "").lower() in ('="system"', '="sistema"'):
            if re.search(r"(theme|darkmode)", name + p.get("OnSelect", ""), re.I):
                issue("OnSelect", "offer Light and Dark only, avoid a simulated System theme")
        if kind == "Classic/Button" and gallery in scrollable and p.get("Width") in (
                f"={gallery}.Width", "=Parent.Width", "=Parent.TemplateWidth"):
            if rep.number(p.get("FocusedBorderThickness")):
                rep.review("Accessibility", "full-width row near scrollbar: reserve a right gutter", name)
        if kind == "Classic/Button" and gallery in scrollable and "OnSelect" in p:
            # A literal right margin: X + Width = gallery width - margin. Studio draws the bar over the last 12 px.
            inset = re.fullmatch(rf"=\s*{gallery}\.(?:Template)?Width\s*-\s*(\d+(?:\.\d+)?)", p.get("Width", ""))
            left = rep.number(p.get("X", "=0"))
            if inset and left is not None and float(inset.group(1)) - left < 14:
                issue("Width", f"the row ends {float(inset.group(1)) - left:g} px from the right of '{gallery}', under its scrollbar, "
                               "and Studio cuts it; leave 14 px or more while the list scrolls (references/layout.md)")
        image = kind in ("Image", "Rectangle", "Classic/Icon")
        action = image and not empty("OnSelect") and p.get("OnSelect") != "=false"
        if action:
            proxy = re.fullmatch(r"=\s*Select\s*\(\s*(\w+)\s*\)", p["OnSelect"], re.I)
            if proxy and (proxy[1], gallery) in buttons:
                if (rep.number(p.get("TabIndex", "=-1")) or 0) >= 0:
                    issue("TabIndex", "duplicate keyboard stop for the same button")
                else:
                    issue("OnSelect", "forwarded icon lacks keyboard access. Place a decorative image under one transparent button")
                continue
        if kind in ("Classic/Button", "Classic/CheckBox") and empty("Text") and empty("Tooltip"):
            issue("Tooltip", "name the transparent action, preferably with record context")
        if (kind in classic_inputs or kind in ("ModernText", "Gallery", "ModernDropdown",
                     "ModernCombobox", "ModernDatePicker", "ModernTextInput") or action) and empty("AccessibleLabel"):
            if kind != "ModernText" or not empty("Text"):
                issue("AccessibleLabel", "missing accessible name")
        if kind == "Classic/Toggle" and p.get("ShowLabel", "").lower() == "=false":
            rep.review("Accessibility", "ShowLabel=false: verify an adjacent visible label and announced state", name)
        if action or kind in classic_inputs or kind in ("Gallery", "Classic/Button", "Classic/CheckBox"):
            tab = p.get("TabIndex", "=-1" if action or kind == "Gallery" else "=0")
            role = (rep.focus_roles or {}).get(name)
            no_frame = rep.number(p.get("FocusedBorderThickness")) == 0
            if rep.focus_roles is None and kind == "Gallery" and no_frame and rep.number(p.get("TabIndex")) == -1:
                role = "child-actions" if name in with_buttons else "read-only"
            if kind == "Gallery" and role in ("read-only", "child-actions"):
                if (no_frame and rep.number(tab) == -1 and p.get("Selectable") == "=false"
                        and not p.get("OnSelect")
                        and (name in with_buttons if role == "child-actions"
                             else name not in scrollable and name not in interactive_rows)):
                    rep.review("Accessibility", "unframed gallery: check all rows fit and actions remain reachable", name)
                    continue
                issue("TabIndex", "gallery focus exception requires expanded content and matching child actions")
            if rep.number(tab) == -1:
                issue("TabIndex", "missing keyboard stop")
            elif (rep.number(tab) or 0) > 0:
                issue("TabIndex", "use natural keyboard order (0)")
            if no_frame and (
                    (kind == "Classic/Button" and role == "underline-tab" and name[3:] in underlines
                     and not empty("OnSelect") and not empty("Text")) or
                    (kind == "Classic/Toggle" and role == "compact-switch" and p.get("ShowLabel") == "=false"
                     and not empty("OnChange") and not empty("AccessibleLabel"))):
                rep.review("Accessibility", "intentional borderless control: test keyboard focus in Studio", name)
                continue
            if no_frame or re.fullmatch(
                    r"=(?:Color\.Transparent|RGBA\([^)]*,\s*0\s*\))", p.get("FocusedBorderColor", ""), re.I):
                issue("FocusedBorderThickness", "invisible keyboard focus")


def _assignments(text):
    """(variable, value) of every Set, UpdateContext and Navigate of a formula or of a whole code file."""
    code = _code_only(text)
    if ";;" in code or ";" in code and not re.search(r"(?<!\d),|,(?!\d)", code):      # written for a decimal comma
        code = _invariant(code)
    for body in _calls_inside(code, "Set"):
        args = _split_args(body)
        if len(args) > 1:
            yield args[0].strip(), args[1]
    for func, index in (("UpdateContext", 0), ("Navigate", 2)):
        for body in _calls_inside(code, func):
            args = _split_args(body)
            if len(args) > index and args[index].strip().startswith("{"):
                yield from parse_record(args[index].strip())[0].items()


def _has_type(value, typed):
    """False for a value that is only Blank(), directly, through If, Switch or Coalesce, or through such a variable."""
    value = value.strip() if isinstance(value, str) else "{"
    if re.fullmatch(r"Blank\s*\(\s*\)", value):
        return False
    call = re.match(r"(If|Switch|Coalesce)\(", value)
    if call and _calls_inside(value, call[1])[0] == value[call.end():-1]:
        args = _split_args(value[call.end():-1])
        if call[1] != "Coalesce":
            first = 1 if call[1] == "If" else 2
            args = args[first::2] + (args[-1:] if (len(args) - first) % 2 == 0 and len(args) > first else [])
        return any(_has_type(arg, typed) for arg in args)
    return typed.get(value.lower(), True)


def check_untyped(formulas, startup, path, rep):
    """Studio takes the type of a variable from the values it receives, and Blank() has none: it marked every Set of such a
    variable in a pasted app (2026-12-28). The value can also come from App.Formulas or from another file of the app."""
    values, first = {}, {}

    def read(text, line=None):
        for name, value in _assignments(text):
            values.setdefault(name.lower(), []).append(value)
            if line:
                first.setdefault(name.lower(), (name, line))

    def untyped():
        typed = dict.fromkeys(values, False)
        while found := [n for n in typed if not typed[n] and any(_has_type(v, typed) for v in values[n])]:
            typed.update(dict.fromkeys(found, True))
        return [first[n] for n in first if not typed[n]]

    for *_, line, f, _ in formulas:
        read(f, line)
    read(startup, 1)
    if path and untyped():
        here = Path(path)
        sidecar = here.with_suffix("").with_suffix(".Formulas.txt")
        if sidecar.is_file():
            read(sidecar.read_text(encoding="utf-8", errors="replace"))
        for other in sorted(here.parent.glob("*.pa.yaml")):
            if other == here or _own_startup(other):
                continue
            try:
                events = yaml.parse(other.read_text(encoding="utf-8"), Loader=LOADER)
                for event in events:
                    if isinstance(event, yaml.ScalarEvent) and event.value.startswith("="):
                        read(event.value)
            except (OSError, UnicodeDecodeError, yaml.YAMLError):
                continue
    for name, line in sorted(untyped(), key=lambda item: (item[1], item[0])):
        rep.warn(line, f"variable '{name}' only receives Blank(), so Studio cannot tell its type and marks an error wherever it "
                       "is set: give it a value somewhere, or remove it")


def check_usage(formulas, startup, path, rep):
    # App properties outside the paste package can consume variables. Report candidates only.
    exprs = [startup, *(f for *_, f, _ in formulas)]
    if path and "// App.Formulas required" in startup:
        sidecar = Path(path).with_suffix("").with_suffix(".Formulas.txt")
        if sidecar.is_file():
            exprs.append(sidecar.read_text(encoding="utf-8", errors="replace"))
    code = "\n".join(_code_only(f) for f in exprs)
    writes = re.compile(r"\bSet\s*\(\s*(\w+)\s*[,;]", re.I)
    reads = set(re.findall(r"\b\w+\b", writes.sub("", code).lower()))
    for name in sorted(set(writes.findall(code))):
        if name.lower() not in reads:
            rep.review("Performance", "Set without a visible read: check other App properties", name)
    initial = re.findall(r"\b(?:ClearCollect|Collect)\s*\(\s*(\w+)\s*[,;]", _code_only(startup), re.I)
    for name in sorted(set(initial)):
        writes_to = re.findall(r"\b(?:ClearCollect|Collect|Clear|Patch|RemoveIf|Remove|UpdateIf|Update|LoadData)"
                               rf"\s*\(\s*{re.escape(name)}\s*[,;)]", code, re.I)
        if len(writes_to) == 1:
            rep.review("Performance", "single initialization: consider App.Formulas for immutable local data", name)


def check_structure(groups, rep):
    """Find repeated large subtrees by type/variant and ordered children, independent of scope prefixes."""
    shapes = {}
    def visit(children, screen):
        shape, size = [], 0
        if isinstance(children, yaml.SequenceNode):
            for item in children.value:
                if not isinstance(item, yaml.MappingNode) or len(item.value) != 1:
                    continue
                key, body = item.value[0]
                nested, count = visit(body_get(body, "Children"), screen)
                sig = (body_value(body, "Control"), body_value(body, "Variant"), nested)
                if count >= 9:
                    shapes.setdefault(sig, []).append((screen, key.value, count + 1))
                shape.append(sig)
                size += count + 1
        return tuple(shape), size
    for screen, _, children, _ in groups:
        visit(children, screen)
    for occurrences in shapes.values():
        if len(occurrences) > 1:
            rep.review("Architecture", "repeated layouts: compare before reuse, preserve visual fidelity",
                       f"{occurrences[0][1]} ({occurrences[0][2]} controls x {len(occurrences)})")


def check_performance(root, rep, path=None, source=None, lists=None):
    """Microsoft's canvas performance guidance (references/layout.md, Performance)."""
    screens = body_get(root, "Screens")
    if isinstance(screens, yaml.MappingNode):
        groups = [(k.value, line_of(k), body_get(s, "Children"), s) for k, s in screens.value]
    else:
        groups = [("this snippet", 1, root, None)]
    rep.run("Architecture", check_structure, groups, rep)
    owner, all_controls, total = {}, [], 0
    for sname, sline, children, snode in groups:
        ctls = list(_controls(children, sname))
        rep.run("Accessibility", check_accessibility, ctls, rep)
        if re.fullmatch(r"(?:Screen|Pantalla)\d+", sname, re.I):
            rep.review("Accessibility", "rename or remove unused default screen", sname)
        # Studio flagged even 181 controls in Catalog. Use a review band, never claim its score.
        templates = sum(gal is not None for _, _, _, _, gal, *_ in ctls)
        # A reproducible stress scenario, counting each template descendant once per row.
        expanded = len(ctls) + 4 * templates
        if len(ctls) >= 180 or expanded > MAX_SCREEN_CONTROLS:
            rep.review("Performance", "complexity risk: raw / five-row scenario, verify in Studio",
                       f"{sname} {len(ctls)}/{expanded}")
        all_controls += ctls
        total += len(ctls)
        for c in ctls:
            owner[c[1]] = sname
        if len(ctls) > MAX_SCREEN_CONTROLS:
            rep.warn(sline, f"{sname}: {len(ctls)} controls, above {MAX_SCREEN_CONTROLS}. Verify Studio complexity "
                     "and profile repeated layouts. Preserve the approved UI and interactions.")
        if snode is not None:
            sp = body_get(snode, "Properties")
            if isinstance(sp, yaml.MappingNode):
                for k, v in sp.value:
                    if isinstance(v, yaml.ScalarNode):
                        all_controls.append((sname, sname, "Screen", {k.value: (line_of(k), v.value)}, None, 0, k))
    if total > MAX_APP_CONTROLS and len(groups) > 1:
        rep.note(1, f"{total} controls in the app; community articles suggest about {MAX_APP_CONTROLS} (no Microsoft source)")
    formulas = [(s, n, ct, prop, line, f, gal) for s, n, ct, props, gal, _, _ in all_controls for prop, (line, f) in props.items()]
    every = "\n".join(f for *_, f, _ in formulas)
    for s, n, ct, props, gal, level, key in all_controls:
        if ct == "Gallery" and level > 2:
            rep.error(line_of(key), f"'{n}': a gallery nested {level} levels deep; Power Apps allows two levels (references/layout.md, Performance)")
        if ct == "Gallery":
            size = props.get("TemplateSize", (None, ""))[1].replace(" ", "")
            if re.fullmatch(r"=0(\.0+)?", size):
                rep.error(props["TemplateSize"][0], f"'{n}': TemplateSize 0 makes the gallery draw every row; give it the row height")
            if props.get("DelayItemLoading", (None, ""))[1].replace(" ", "").lower() == "=false":
                rep.warn(props["DelayItemLoading"][0], f"'{n}': DelayItemLoading off loads every row before the screen shows; keep the default true")
        if ct in SEARCH_INPUTS:
            want_prop, want = SEARCH_INPUTS[ct]
            if props.get(want_prop, (None, ""))[1].replace(" ", "") != want.replace(" ", ""):
                reads = re.findall(rf"\b{re.escape(n)}\.(?:Text|SearchText|Value)\b", every)
                filters = re.search(rf"(Filter|Search|LookUp|StartsWith)\([^\n]*\b{re.escape(n)}\.(?:Text|SearchText|Value)\b", every)
                if filters or len(reads) >= 20:
                    rep.warn(line_of(key), f"'{n}': its text filters data on every key press; set {want_prop}: {want} (references/layout.md, Performance)")
        if ct == "Image" and gal:
            img = props.get("Image", (None, ""))[1]
            if re.match(r'\s*="https?://', img) or re.search(r"ThisItem\.\w*(Image|Photo|Picture|Foto|Imagen)\b", img):
                rep.warn(props["Image"][0], f"'{n}': a remote or source image in every gallery row; use thumbnails (references/layout.md, Performance)")
    for s, n, ct, prop, line, f, gal in formulas:
        if ct == "Image" and prop == "Image":
            for problem in _svg_motion(f):
                rep.warn(line, f"'{n}'.Image: {problem} (references/motion.md)")
        # The setup screen copies the formulas of the app as one plain text: long to read, with nothing to work out.
        if len(f) > (2 * MAX_FORMULA if re.match(r"=\s*(?:IfError\(\s*)?Copy\(\s*\"", f) else MAX_FORMULA):
            rep.warn(line, f"'{n}'.{prop}: a formula of {len(f):,} characters; split it (Microsoft finds formulas near 256,000 characters in almost every app with a slow Studio)")
        for body in _calls_inside(_code_only(f), "ForAll"):       # not the code that a text only shows
            if _writes_per_row(body):
                rep.warn(line, f"'{n}'.{prop}: ForAll writes once per row; use Collect(colY, ForAll(...)) or Patch(source, ForAll(...))")
                break
        if re.search(r"CountRows\(\s*\w+\.AllItems\s*\)", f):
            rep.warn(line, f"'{n}'.{prop}: CountRows(gallery.AllItems) loads every row; use gallery.AllItemsCount")
        if gal and not prop.startswith("On"):       # an action runs for the row that is clicked
            for m in PER_ROW_CALL.finditer(f):
                row_source, local = _per_row_source(m)
                if not local:
                    rep.warn(line, f"'{n}'.{prop}: {m.group(1)} on {row_source} inside a gallery runs once per row; load it once into a collection")
                    break
        if (prop == "OnVisible" or prop == "Items" or "ForAll(" in f) and re.search(r"\b\w+\.Run\(", f):
            rep.warn(line, f"'{n}'.{prop}: a Power Automate flow that loads data costs about 0.6 s per call; read the source directly")
        if isinstance(screens, yaml.MappingNode):
            for m in re.finditer(r"\b([a-z]{2,4}[A-Z]\w*)\.", f):
                other = owner.get(m.group(1))
                if other and other != s:
                    rep.warn(line, f"'{n}'.{prop} reads '{m.group(1)}' on {other}; pass the value with Navigate's context record or a global variable")
                    break
    sources = {n: _source_of(props.get("Items", (None, ""))[1]) for _, n, ct, props, *_ in all_controls if ct == "Gallery"}
    for s, n, ct, prop, line, f, gal in formulas:
        if gal and prop == "OnChange" and sources.get(gal):
            src = sources[gal]
            if re.search(rf"\b(Patch|Collect|Remove|ClearCollect)\(\s*{re.escape(src)}\b", f):
                rep.warn(line, f"'{n}'.OnChange writes to {src}, the source of {gal}: every change reloads the gallery and can loop; "
                         "save from a button or after the row loses focus")
    rep.run("Power Fx", check_powerfx, formulas, all_controls, rep)
    if source:
        check_source(formulas, source, lists or [], rep)
    onstart = Path(path).with_suffix("").with_suffix(".OnStart.txt") if path else None
    startup = onstart.read_text(encoding="utf-8", errors="replace") if onstart and onstart.is_file() else ""
    rep.run("Startup", check_collection_loads, formulas, startup, rep)
    if isinstance(screens, yaml.MappingNode):
        check_usage(formulas, startup, path, rep)
        check_untyped(formulas, startup, path, rep)


def check_demo_admin(startup, rep):
    """Only inspect literal local role fixtures. A connected directory must never grant demo access."""
    for seed in _calls_inside(re.sub(r"(?i)\bclearcollect\s*\(", "ClearCollect(", startup), "ClearCollect"):
        if not re.match(r"\s*col(?:Usuarios|Users)\s*[,;]\s*(?:(?:Filter\s*\(\s*)?Table\s*\(|\{)", seed, re.I):
            continue
        records = re.findall(r"\{([^{}]*)\}", seed)
        if not any(re.search(r'\bRol\s*:\s*"', row, re.I) and re.search(r"\bCorreo\s*:", row, re.I)
                   for row in records):
            continue
        required = (r"\bCorreo\s*:\s*User\(\)\.Email\b", r'\bRol\s*:\s*"Admin"')
        if any(re.search(r"\bActivo\s*:", row, re.I) for row in records):
            required += (r"\bActivo\s*:\s*true\b",)   # only schemas with an Activo column
        if not any(all(re.search(pattern, row, re.I) for pattern in required) for row in records):
            rep.warn(1, "local demo role seed missing the signed-in Admin. Use app_kit.local_demo_users(rows)")


def check_collection_loads(formulas, startup, rep):
    """Compare executable screen events with the localized OnStart, never the guide's Copy strings."""
    check_demo_admin(startup, rep)
    owners = {}
    target = re.compile(r"\bClearCollect\s*\(\s*(\w+)\s*[,;]", re.I)
    code = _code_only(startup)
    if re.search(r"\bNavigate\s*\(", code, re.I):
        rep.error(1, "Navigate in OnStart; set App.StartScreen instead")
    if re.search(r"\b\w+\.Run\s*\(", code):
        rep.warn(1, "OnStart calls a flow; defer it to the feature that needs it")
    if re.search(r"\b(?:ClearCollect|Collect)\s*\(", code, re.I):
        if not re.search(r"\bIfError\s*\(|\bCargar[A-Z]\w*\(", code):      # the load functions answer false
            rep.warn(1, "OnStart loads collections without IfError; handle failure before enabling access")
        if not re.search(r"\bIf\s*\(\s*(?:!|Not\s*\(|IsBlank\s*\(|IsEmpty\s*\()", code, re.I):
            rep.warn(1, "OnStart can overwrite session data on rerun; guard shared initialization")
    for match in target.finditer(code):
        key = match[1].lower()
        if key in owners:
            rep.warn(1, f"OnStart initializes {match[1]} more than once")
        owners[key] = "App.OnStart"
        if re.match(r"\s*\w+\s*\)", code[match.end():]):
            rep.warn(1, f"OnStart copies a whole source into {match[1]}; check row limits and use delegable Items for large lists")

    def reads(text):
        """The ClearCollect calls that read the columns of a list. Repeating one refreshes it; it resets no edits."""
        return {re.sub(r"[\s;,]", "", body) for body in _calls_inside(text, "ClearCollect")
                if re.match(r"\s*\w+\s*[,;]\s*ShowColumns\(\s*(?!col[A-Z])\w+\s*[,;]", body)}
    shared, loaded = set(owners), reads(code)
    for screen, _, kind, prop, line, formula, _ in formulas:
        if kind != "Screen" or prop != "OnVisible":
            continue
        for visible in _split_args(_code_only(formula).lstrip("="), separator=";"):
            for match in target.finditer(visible):
                key = match[1].lower()
                previous = owners.setdefault(key, screen)
                if previous != screen and not (reads(visible) and reads(visible) <= loaded):
                    rep.warn(line, f"{screen}.OnVisible resets {match[1]} already initialized by {previous}; "
                             "give shared collections one owner and preserve edits on navigation")
                elif re.match(r"\s*(?:Table\s*\(|\{|\[)", visible[match.end():], re.I) and not re.search(
                        r"\bIf\s*\(", visible[:match.start()], re.I):
                    rep.warn(line, f"{screen}.OnVisible reseeds {match[1]} on every visit; guard local samples or move shared data to OnStart")
            # Imperative reads do not automatically recalculate when OnStart finishes.
            if shared and not re.search(r"^If\s*\(\s*(?:Coalesce\s*\(\s*)?varLoaded\b", visible, re.I):
                for name in re.findall(r"\b(?:First|Last|LookUp|Filter|CountRows|IsEmpty|Max|Min|Sort|SortByColumns)\s*\(\s*(\w+)\s*(?=[,)])", visible, re.I):
                    if name.lower() in shared:
                        rep.warn(line, f"{screen}.OnVisible reads {name} from OnStart; guard with varLoaded or use a reactive formula")
                        break


def _source_of(items):
    """The collection or list a gallery's Items reads first: =colX, =Filter(colX, ...), =Sort(colX, ...)."""
    m = re.match(r"\s*=\s*(?:(?:Filter|Sort|SortByColumns|Search|FirstN|ShowColumns|AddColumns)\(\s*)*([A-Za-z_]\w*)", items or "")
    return m.group(1) if m and m.group(1) not in ("Table", "Sequence", "ForAll") else None


RESERVED_VARIABLES = {"ActiveScreen", "DesignHeight", "DesignWidth", "Height", "MinScreenHeight", "MinScreenWidth",
                      "SizeBreakpoints", "StudioVersion", "TestCaseId", "Testing", "TestSuiteId", "Theme", "Width"}
SOURCE_WRITE = re.compile(r"\b(Patch|Remove|RemoveIf|UpdateIf|SubmitForm)\(\s*([A-Za-z_][\w.]*)")


def _split_args(body, separator=","):
    """Top-level arguments of a call body, splitting on the separator outside (), {}, [] and strings."""
    args, depth, cur, quote = [], 0, [], False
    for ch in body:
        if ch == '"':
            quote = not quote
        elif not quote and ch in "({[":
            depth += 1
        elif not quote and ch in ")}]":
            depth -= 1
        if ch == separator and depth == 0 and not quote:
            args.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        args.append("".join(cur))
    return [a.strip() for a in args]



def _code_only(formula):
    """Hide executable-looking text but keep distinct literals distinct for call comparisons."""
    literals = {}

    def mask(match):
        return '"%d"' % literals.setdefault(match.group(), len(literals))

    return re.sub(r'"(?:[^"]|"")*"', mask, _strip_comments(formula))


def _unchecked_writes(formula):
    """Check each write in masked code. Errors(source) covers only that source's latest write."""
    writes = {m.start(): m for m in SOURCE_WRITE.finditer(formula) if _is_source(m.group(2))}
    if not writes:
        return
    checked, latest, stack = set(), {}, []
    # Only value arguments of IfError are protected, never the replacement or default.
    for token in re.finditer(r"\b(\w+)\s*\(|[({\[)}\],]", formula):
        pos, name = token.start(), token.group(1)
        if pos in writes:
            latest[writes[pos].group(2)] = pos
            for func, arg, pending in stack:
                if func == "IsError":
                    checked.add(pos)
                elif func == "IfError" and arg % 2 == 0:
                    pending.append(pos)
        if name == "Errors":
            source = re.match(r"\s*([A-Za-z_][\w.]*)\s*[,)]", formula[token.end():])
            if source and source.group(1) in latest:
                checked.add(latest[source.group(1)])
        if name or token.group() in "([{":
            stack.append((name, 0, []))
        elif stack and token.group() == ",":
            func, arg, pending = stack[-1]
            # A following comma confirms this value has a replacement.
            checked.update(pending)
            stack[-1] = (func, arg + 1, [])
        elif stack:
            stack.pop()
    for pos, write in writes.items():
        if pos not in checked:
            yield write


def _literal_type(value):
    v = value.strip()
    if re.fullmatch(r"-?\d+(\.\d+)?", v):
        return "number"
    if re.fullmatch(r'"(?:[^"]|"")*"', v):
        return "text"
    if v in ("true", "false"):
        return "boolean"
    if v.startswith("{"):
        return "record"
    if v.startswith("Table(") or v.startswith("["):
        return "table"
    return None


def _is_source(name):
    """A data source rather than a collection, variable, record or control property."""
    return not LOCAL_SOURCE.match(name) and "." not in name and name not in ("Defaults", "First", "LookUp", "Last", "Index")


def check_left_counts(code, name, line, rep):
    """Inspect nested invariant calls after masking strings and comments."""
    for match in re.finditer(r"\bLeft\s*\(", code, re.I):
        depth = 1
        start = match.end()
        for end in range(start, len(code)):
            depth += (code[end] == "(") - (code[end] == ")")
            if depth == 0:
                break
        if depth:
            continue
        args = _split_args(code[start:end])
        if len(args) != 2:
            continue
        count = args[1]
        if re.fullmatch(r"\+?\d+(?:\.\d+)?", count):
            continue
        guard = re.fullmatch(r"Max\s*\((.*)\)", count, re.I | re.S)
        if guard and _calls_inside("Max(" + guard[1] + ")", "Max") == [guard[1]]:
            if any(re.fullmatch(r"\d+(?:\.\d+)?", arg) for arg in _split_args(guard[1])):
                continue
        if "-" in count or re.search(r"\b(?:Width|Height|TemplateWidth|TemplateHeight)\b", count, re.I):
            rep.warn(line, f"{name}: Left length may become negative during layout. Use Max(0, count) or pa_build.ellipsis")


def check_powerfx(formulas, controls, rep):
    """Microsoft's Power Fx guidance (references/powerfx.md, Writing Power Fx and Concurrency)."""
    set_types, set_names, context_names = {}, {}, {}
    for _, n, _, prop, line, f, _ in formulas:
        percent = re.search(r'"(?:\[\$-[\w-]+\])?[#0,.]*[#0]%"', _strip_comments(f))
        if percent:
            rep.warn(line, f"'{n}'.{prop}: the format {percent[0]} does not multiply by 100, so 0.61 shows 1%; write "
                           'Text(100 * share, "0") & "%"')
    formulas = [(s, n, ct, prop, line, _code_only(f), gal) for s, n, ct, prop, line, f, gal in formulas]
    for s, n, ct, prop, line, f, gal in formulas:
        check_left_counts(f, f"{n}.{prop}", line, rep)
        for body in _calls_inside(f, "Set"):
            args = _split_args(body)
            if not args:
                continue
            name = args[0]
            set_names.setdefault(name, line)
            if name in RESERVED_VARIABLES:
                rep.error(line, f"'{n}'.{prop}: '{name}' is a reserved name and cannot be a variable")
            elif not re.match(r"(var|gbl)[A-Z]", name):
                rep.warn(line, f"'{n}'.{prop}: global variable '{name}' needs the var prefix (references/powerfx.md, Writing Power Fx)")
            kind = _literal_type(args[1]) if len(args) > 1 else None
            if kind:
                seen = set_types.setdefault(name, (kind, line))
                if seen[0] != kind:
                    rep.error(line, f"'{n}'.{prop}: '{name}' was set to a {seen[0]} at line {seen[1]} and to a {kind} here; a variable keeps one type")
        for func, index in (("UpdateContext", 0), ("Navigate", 2)):
            for body in _calls_inside(f, func):
                args = _split_args(body)
                if len(args) <= index or not args[index].startswith("{"):
                    continue
                record, _ = parse_record(args[index])
                for name in record:
                    context_names.setdefault(name, line)
                    if name in RESERVED_VARIABLES:
                        rep.error(line, f"'{n}'.{prop}: '{name}' is a reserved name and cannot be a variable")
                    elif func == "UpdateContext" and not name.startswith("loc"):
                        rep.warn(line, f"'{n}'.{prop}: context variable '{name}' needs the loc prefix")
        for m in re.finditer(r"\bClearCollect\(\s*([A-Za-z_]\w*)", f):
            if not m.group(1).startswith("col"):
                rep.warn(line, f"'{n}'.{prop}: collection '{m.group(1)}' needs the col prefix")
        for body in _calls_inside(f, "Concurrent"):
            if not prop.startswith("On"):
                rep.error(line, f"'{n}'.{prop}: Concurrent runs only in behavior formulas (On...)")
            args = _split_args(body)
            if len(args) < 2:
                rep.warn(line, f"'{n}'.{prop}: Concurrent with one argument runs nothing in parallel")
            for i, a in enumerate(args):
                for name in re.findall(r"\b(?:Set|ClearCollect|Collect)\(\s*([A-Za-z_]\w*)", a):
                    if any(re.search(rf"\b{re.escape(name)}\b", b) for j, b in enumerate(args) if j != i):
                        rep.error(line, f"'{n}'.{prop}: '{name}' is set in one Concurrent argument and read in another; "
                                  "chain dependent steps with ; inside one argument")
                        break
        for m in re.finditer(r"\bClear\(\s*(\w+)\s*\)\s*;\s*Collect\(\s*(\w+)", f):
            if m.group(1) == m.group(2):
                rep.warn(line, f"'{n}'.{prop}: Clear({m.group(1)}); Collect({m.group(1)}, ...) is ClearCollect({m.group(1)}, ...)")
        for body in _calls_inside(f, "ForAll"):
            if "ForAll(" in body:
                rep.warn(line, f"'{n}'.{prop}: ForAll inside a ForAll; flatten it or prepare the inner table first")
                break
        if re.search(r"\bIf\(\s*IsBlank\(\s*([^()]+?)\s*\)\s*,\s*[^,]+,\s*\1\s*\)|\bIf\(\s*(?:!|Not\()\s*IsBlank\(\s*([^()]+?)\s*\)\)?\s*,\s*\2\s*,", f):
            rep.warn(line, f"'{n}'.{prop}: If(IsBlank(x), ...) that falls back to a value is Coalesce(x, fallback)")
        calls = re.findall(r"\b(?:LookUp|Filter)\([^()]*\)", f)
        repeated = {c for c in calls if calls.count(c) > 1}
        if repeated:
            rep.warn(line, f"'{n}'.{prop}: {sorted(repeated)[0].split('(')[0]} repeats in one formula; name it once with With({{x: ...}}, ...)")
        fields = re.findall(r"\bSet\(\s*\w+\s*,\s*([\w.]+\([^()]*\))\.\w+", f)
        if any(fields.count(c) > 1 for c in fields):
            rep.warn(line, f"'{n}'.{prop}: several Set calls read fields of the same call; store the record once and read its fields")
        if re.search(r"\bCountRows\(\s*Filter\(\s*col[A-Z]", f):
            rep.note(line, f"'{n}'.{prop}: CountRows(Filter(col...)) reads better as CountIf(col..., condition)")
        for m in re.finditer(r"\bLoadData\(\s*(\w+)", f):
            if not re.search(rf"\bClear\(\s*{re.escape(m.group(1))}\s*\)", f[:m.start()]):
                rep.warn(line, f"'{n}'.{prop}: LoadData adds to {m.group(1)}; run Clear({m.group(1)}) first or rows repeat")
        for write in _unchecked_writes(f):
            rep.warn(line, f"'{n}'.{prop}: {write.group(1)} on {write.group(2)} is not checked; keep the result and handle it with "
                     "IfError, and refresh and retry on ErrorKind.Conflict (references/powerfx.md, Concurrency)")
    for name, line in context_names.items():
        if name in set_names:
            rep.warn(line, f"context variable '{name}' has the name of a global variable and hides it on that screen")
    for s, n, ct, props, gal, level, key in controls:
        onselect = _code_only(props.get("OnSelect", (None, ""))[1])
        writes = [m for m in SOURCE_WRITE.finditer(onselect) if _is_source(m.group(2))]
        if not writes:
            continue
        flags = [v for v in re.findall(r"\bSet\(\s*(\w+)\s*,\s*true\s*\)", onselect)
                 if re.search(rf"\bSet\(\s*{v}\s*,\s*false\s*\)", onselect)]
        mode = props.get("DisplayMode", (None, ""))[1]
        if not any(re.search(rf"\b{v}\b", mode) for v in flags):
            rep.warn(line_of(key), f"'{n}': it writes to {writes[0].group(2)} and stays clickable while saving; set a flag around the write "
                     "and disable the button with it (references/powerfx.md, Concurrency)")


DELEGATION = {
    "sharepoint": [
        (re.compile(r"\bEndsWith\("), "EndsWith"),
        (re.compile(r"\s+in\s+|\bexactin\b", re.I), "in"),
        (re.compile(r"\bNot\(|!\s*[A-Za-z(]"), "Not"),
        (re.compile(r"\bIsBlank\("), "IsBlank (write col = Blank())"),
        (re.compile(r"\bID\s*(<>|<=|>=|<|>)"), "ID with a comparison other than ="),
        (re.compile(r"\bStartsWith\(\s*[\w.]*\.Value\b"), "StartsWith on a Choice or Lookup subfield"),
    ],
    "dataverse": [],
    "sql": [
        (re.compile(r"\bIsBlank\("), "IsBlank (use col = Blank() for NULL only; check empty strings separately)"),
        (re.compile(r"\b[A-Za-z_]\w*\s+in\s+\""), "col in \"x\" (only \"x\" in col delegates)"),
        (re.compile(r"\bStartsWith\(\s*\""), "StartsWith with the text first (write StartsWith(col, \"x\"))"),
    ],
}
ANY_SOURCE = [
    (re.compile(r"\b(Text|Value|Lower|Upper|Len|Mid|Left|If|Rand)\("), "a function inside the predicate"),
    (re.compile(r"(?<![<>=!])&(?!&)"), "& inside the predicate"),
    (re.compile(r"(^|,)\s*(\"[^\"]*\"|\d+(\.\d+)?)\s*(=|<>|<=|>=|<|>)\s*[A-Za-z_]"), "the column on the right of the comparison"),
]
SOURCE_LABEL = {"sharepoint": "SharePoint", "dataverse": "Dataverse", "sql": "SQL Server"}


def check_source(formulas, kind, lists, rep):
    """--source: formulas that stop delegating once these collections become lists or tables of that source."""
    label = SOURCE_LABEL[kind]
    counted = set()

    def is_list(name):
        return name in lists if lists else re.match(r"col[A-Z]", name or "") is not None
    for s, n, ct, prop, line, f, gal in formulas:
        f = _code_only(f)
        if kind == "sharepoint":
            for m in re.finditer(r"\bSearch\(\s*([A-Za-z_]\w*)", f):
                if is_list(m.group(1)):
                    rep.warn(line, f"'{n}'.{prop}: Search on {m.group(1)} does not delegate to SharePoint; use StartsWith in a Filter")
            for m in re.finditer(r"\bMax\(\s*([A-Za-z_]\w*)\s*,\s*ID\s*\)", f):
                if is_list(m.group(1)):
                    rep.warn(line, f"'{n}'.{prop}: Max({m.group(1)}, ID) does not delegate and gives two people the same ID; "
                             "use Patch(List, Defaults(List), {...}) and read the ID from its result")
        if kind == "dataverse":
            for m in re.finditer(r"\bCountRows\(\s*([A-Za-z_]\w*)\s*\)", f):
                if is_list(m.group(1)) and m.group(1) not in counted:
                    counted.add(m.group(1))
                    rep.warn(line, f"'{n}'.{prop}: CountRows({m.group(1)}) returns a cached count in Dataverse; use CountIf({m.group(1)}, true) under 50,000 rows")
        for fname in ("Filter", "LookUp", "CountIf", "RemoveIf"):
            for body in _calls_inside(f, fname):
                args = _split_args(body)
                if not (args and is_list(args[0])):
                    continue
                predicate = ", ".join(args[1:])
                for pattern, what in DELEGATION[kind] + ANY_SOURCE:
                    if pattern.search(predicate):
                        rep.warn(line, f"'{n}'.{prop}: {fname} on {args[0]} with {what} does not delegate to {label} "
                                 "(references/powerfx.md, Delegation)")
                        break
        for m in re.finditer(r"\bClearCollect\(\s*(\w+)\s*,\s*([A-Za-z_]\w*)\s*\)", f):
            if LOCAL_SOURCE.match(m.group(2)):
                continue
            rep.warn(line, f"'{n}'.{prop}: ClearCollect({m.group(1)}, {m.group(2)}) loads only the first 500 rows (the data row limit) "
                     f"of a {label} source; read a large one through a delegable gallery Items")


NESTED_EQUALS = re.compile(r"[{,]\s*('(?:[^']|'')+'|[A-Za-z_]\w*)\s*:\s*=")


EMBEDDED_EQUALS = re.compile(r"[(,&]\s*=(?![=>])")
SVG_OPTIONAL_DECIMALS = re.compile(r'"(?:\[\$-[\w-]+\])?[#0,]*\.#+"')
SVG_NUMBER = re.compile(r"\b(x|y|x1|y1|x2|y2|cx|cy|r|rx|ry|width|height)='\" & (?!Text\()")


def check_nested_equals(root, rep):
    """Only the start of a formula takes '='. A record field written as `Color: =RGBA(...)` (a helper that returns a
    whole property value, pasted inside a record) is a syntax error that breaks the whole formula; in OnVisible it
    leaves the theme unset and every control shows a red X (Studio 2026-12-18)."""
    pending = [(None, root)]
    while pending:
        key, node = pending.pop()
        if isinstance(node, yaml.MappingNode):
            pending.extend((k.value, v) for k, v in node.value)
        elif isinstance(node, yaml.SequenceNode):
            pending.extend((None, v) for v in node.value)
        elif isinstance(node, yaml.ScalarNode) and key and node.value.startswith("=="):
            rep.error(line_of(node), f"'{key}': starts with '=='; a formula takes one '=' (a helper that already "
                                     "returns '=...' was prefixed again)")
        elif isinstance(node, yaml.ScalarNode) and key and node.value.startswith("="):
            formula = re.sub(r'"(?:[^"]|"")*"', '""', _strip_comments(node.value[1:]))
            m = NESTED_EQUALS.search(formula)
            if m:
                rep.error(line_of(node), f"'{key}': '{m.group(1)}: =' inside the formula; only the formula itself "
                                         f"starts with '=', write '{m.group(1)}: value'")
            elif EMBEDDED_EQUALS.search(formula):
                rep.error(line_of(node), f"'{key}': a '=' right after '(', ',' or '&' inside the formula: a value that "
                                         "already starts with '=' was pasted into another formula (Studio: invalid "
                                         "number of arguments, Len(=\"...\"), 2026-12-18); drop that '='")
            quotes = _strip_comments(node.value[1:]).replace('""', "").count('"')
            unbalanced = [f"{a}{b}" for a, b in ("()", "[]", "{}") if formula.count(a) != formula.count(b)]
            if quotes % 2 or unbalanced:
                rep.error(line_of(node), f"'{key}': the formula is cut or unbalanced ("
                          + ("an unclosed string" if quotes % 2 else "unbalanced " + ", ".join(unbalanced))
                          + "); Studio shows it cut and in red (2026-12-18: a '#' inside a Python string ended the "
                            "generator's line and dropped the rest of the formula)")
            if key == "OnVisible" and re.search(r"\bNavigate\s*\(", formula):
                rep.error(line_of(node), "'OnVisible': Navigate in OnVisible is refused by Studio (navigation would "
                                         "always leave the screen). Gate access in the buttons and menu that open the "
                                         "screen, and use ScreenTransition.Fade there (2026-12-18)")
            if "data:image/svg" in node.value:
                m = SVG_NUMBER.search(node.value)
                if m:
                    rep.warn(line_of(node), f"'{key}': SVG attribute {m.group(1)}= takes a number joined as text; with "
                                            "a decimal-comma locale it becomes '12,5' and the drawing breaks (text "
                                            "letters scattered, bars missing). Write Text(n, \"0.0\", \"en-US\") "
                                            "(2026-12-18)")
                m = SVG_OPTIONAL_DECIMALS.search(node.value)
                if m:
                    rep.warn(line_of(node), f"'{key}': the format {m[0]} writes a whole number as '12.', which an SVG "
                                            "attribute refuses, and the shape disappears. Write Text(n, \"0.0\", "
                                            "\"en-US\") (Studio 2026-12-22)")


def control_types(root):
    """{control name: type without version} for every control in the tree, at any depth."""
    screens = body_get(root, "Screens")
    pending = [body_get(s, "Children") for _, s in screens.value] if isinstance(screens, yaml.MappingNode) else [root]
    types = {}
    while pending:
        node = pending.pop()
        if not isinstance(node, yaml.SequenceNode):
            continue
        for item in node.value:
            if isinstance(item, yaml.MappingNode) and len(item.value) == 1:
                key, body = item.value[0]
                ctl = body_value(body, "Control")
                if isinstance(key.value, str) and ctl:
                    types[key.value] = ctl.partition("@")[0]
                pending.append(body_get(body, "Children"))
    return types


def check_studio_reads(text, types, rep):
    """Formulas Studio rejects or rewrites (seen in Studio 2026-12-15):
    - ModernTextInput gives what the user typed as .Text; .Value is "El nombre no es válido".
    - A Gallery's WrapCount and TemplateSize cannot be read in a formula; repeat the formula instead.
    - A Gallery's TemplateSize must not read varTheme: when the screen is pasted, OnVisible has not run,
      TemplateSize is 0 and Studio fits every template child inside it, rewriting their Y to a constant."""
    lines = text.split("\n")
    inputs = {name for name, ctype in types.items() if ctype == "ModernTextInput"}
    current, control = None, None
    for i, line in enumerate(lines, 1):
        m = re.match(r"^\s*- (\w+):\s*$", line)
        if m:
            current = m.group(1)
            continue
        c = re.match(r"^\s*Control: (\S+)", line)
        if c:
            control = c.group(1)
            continue
        for name in inputs:
            if re.search(rf"\b{name}\.Value\b", line):
                rep.error(i, f"'{name}.Value': a ModernTextInput gives what was typed as '{name}.Text'")
        if current in inputs and re.search(r"\bSelf\.Value\b", line):
            rep.error(i, f"'Self.Value' in {current}: a ModernTextInput gives what was typed as 'Self.Text'")
        for m2 in re.finditer(r"\b(\w+)\.(WrapCount|TemplateSize)\b", line):
            rep.error(i, f"'{m2.group(0)}' cannot be read in a formula; write the {m2.group(2)} formula itself")
        if (control or "").startswith("Gallery") and re.match(r"^\s*TemplateSize:", line) and "varTheme" in line:
            rep.error(i, "Gallery TemplateSize reads varTheme: it is 0 when the screen is pasted and Studio rewrites "
                         "every template child's Y to fit; use numbers for gallery geometry")


def _shape_diff(a, b, path):
    if not (isinstance(a, dict) and isinstance(b, dict)):
        return []
    out = [f"{path}.{k}" for k in sorted(set(a) ^ set(b))]
    for k in set(a) & set(b):
        out += _shape_diff(a[k], b[k], f"{path}.{k}")
    return out


def check_theme_modes(text, rep):
    """Every design system has a Light and a Dark set with the same keys (house rule): the theme button
    then switches with Set(varTheme, If(varDarkMode, varThemes.Dark, varThemes.Light)) and no control changes."""
    for i, line in enumerate(text.split("\n"), 1):
        if re.search(r"Set\(\s*varTheme\s*,\s*$", line) or re.search(r"Set\(\s*varTheme\s*,\s*\{", line):
            rep.warn(i, "varTheme is one fixed record: write Set(varThemes, {Light: {...}, Dark: {...}}) and "
                        "Set(varTheme, If(varDarkMode, varThemes.Dark, varThemes.Light)) (references/design-system.md)")
    for var, rec in rep.tokens.items():
        if isinstance(rec, dict) and "Light" in rec and "Dark" in rec:
            for path in _shape_diff(rec["Light"], rec["Dark"], var):
                rep.error(0, f"'{path}' exists in only one of Light and Dark: both modes need the same keys")


def check_forms_and_grids(text, rep):
    """House choices confirmed in Studio (2026-12-15):
    - Data entry is plain inputs + Patch; a Form/FormViewer only when the user asks for one by name.
    - A wrapped gallery does not shrink tiles below a minimum width (WrapCount 29 drew 11 columns)."""
    for i, line in enumerate(text.split("\n"), 1):
        if re.match(r"^\s*Control: (Form|FormViewer)@", line):
            rep.warn(i, "Form control: build data entry from inputs saved with Patch unless the user asked for a "
                        "Form by name (references/layout.md, 'Modals and forms')")
        if re.match(r"^\s*Control: Classic/DropDown@", line):
            rep.warn(i, "Classic/DropDown: use ModernDropdown (one pick) or ModernCombobox (several) unless the user "
                        "asked for the classic one; its open list has no border or shadow (references/catalog.md)")
        m = re.match(r"^\s*WrapCount: =(\d+)\s*$", line)
        if m and int(m.group(1)) > 10:
            rep.warn(i, f"WrapCount {m.group(1)}: Studio draws fewer columns than asked when tiles get narrow "
                        "(29 drew 11); draw a dense grid as one SVG Image built with Concat")


def _own_startup(file):
    return Path(file).with_suffix("").with_suffix(".OnStart.txt").is_file()


def _screens(root):
    """(screen name, [its controls as _controls gives them]) of a Screens: file."""
    screens = body_get(root, "Screens") if isinstance(root, yaml.MappingNode) else None
    for key, body in screens.value if isinstance(screens, yaml.MappingNode) else ():
        props = body_get(body, "Properties")
        own = {k.value: (line_of(k), v.value) for k, v in props.value
               if isinstance(v, yaml.ScalarNode)} if isinstance(props, yaml.MappingNode) else {}
        yield key, own, list(_controls(body_get(body, "Children"), key.value))


TOAST_MAX = 400


def check_wide_pills(root, rep):
    """A colored pill much wider than its centered text: the text starts far from the pill's edge, so it never lines up
    with the title under it (the entry screen of two apps in use, 2026-12-23)."""
    pending = [body_get(body, "Children") for _, body in getattr(body_get(root, "Screens"), "value", ())]
    while pending:
        node = pending.pop()
        for item in node.value if isinstance(node, yaml.SequenceNode) else ():
            if not (isinstance(item, yaml.MappingNode) and len(item.value) == 1):
                continue
            key, body = item.value[0]
            kids = body_get(body, "Children")
            pending.append(kids)
            props = body_get(body, "Properties")
            get = lambda name: body_value(props, name) or "" if isinstance(props, yaml.MappingNode) else ""
            only = kids.value if isinstance(kids, yaml.SequenceNode) else []
            if len(only) != 1 or not isinstance(only[0], yaml.MappingNode):
                continue
            text = only[0].value[0][1]
            shown = body_get(text, "Properties")
            height, radius = rep.number(get("Height")), rep.number(get("RadiusTopLeft"))
            if not (height and radius and height <= 44 and radius >= height / 2 and get("Fill")
                    and (body_value(text, "Control") or "").startswith("ModernText")
                    and isinstance(shown, yaml.MappingNode) and "Align.Center" in (body_value(shown, "Align") or "")):
                continue
            wide = re.fullmatch(r"=\s*(?:Min\(\s*)?(\d+)\b[^&]*", get("Width"))
            if wide and "Len(" not in get("Width") and int(wide[1]) >= 300:
                rep.warn(line_of(key), f"'{key.value}': a pill {wide[1]} px wide with centered text does not line up with what is "
                                       "under it; size it from its text, one pill per figure (app_kit.hero_copy, badge)")


def check_button_room(root, rep):
    """The size of the buttons (build/sizes.py). A centered label almost touching the edges looks cramped, and a button of
    another height breaks the row (review of the compact sizes, 2026-12-23). The width is measured only for a literal
    label in a button of known width, with its icon when it has one; the height only for a filled or outlined button."""
    def walk(node, parent_width, stretch=False, parent_height=None):
        items = [item.value[0] for item in getattr(node, "value", ()) if isinstance(item, yaml.MappingNode) and item.value]
        props = {key.value: body_get(body, "Properties") for key, body in items}
        get = lambda name, prop: body_value(props[name], prop) or "" if isinstance(props[name], yaml.MappingNode) else ""
        for key, body in items:
            name, width = key.value, rep.number(get(key.value, "Width"))
            inside = re.fullmatch(r"=\s*Parent\.Width(?:\s*-\s*(\d+))?\s*", get(name, "Width"))
            if inside and parent_width:
                width = parent_width - int(inside[1] or 0)
            align = get(name, "AlignInContainer")
            if "Stretch" in align or (stretch and (not align or "SetByContainer" in align)) \
                    or (rep.number(get(name, "FillPortions")) or 0) > 0:
                width = None   # the container decides
            high = rep.number(get(name, "Height"))
            within = re.fullmatch(r"=\s*Parent\.Height(?:\s*-\s*(\d+))?\s*", get(name, "Height"))
            tall = parent_height if within else high   # the icon button is 2 px inside its frame
            shown = not re.search(r"Transparent|,\s*0\s*\)\s*$", get(name, "Color"))
            drawn = (rep.number(get(name, "BorderThickness")) or 0) > 0 or "Primary" in get(name, "Fill")
            if ((body_value(body, "Control") or "").startswith("Classic/Button@") and tall and shown and drawn
                    and label_width.literal(get(name, "Text")) and rep.number(get(name, "Size")) == 10.5
                    and not sizes.CONTROL <= tall <= sizes.CONTROL_TALLEST and tall < 48):
                rep.warn(line_of(key), f"'{name}' is {tall:g} px high; the buttons of the kit are {sizes.CONTROL} px, and "
                                       f"{sizes.CONTROL_TALLEST} at most (references/layout.md, UI sizes)")
            text = label_width.literal(get(name, "Text"))
            size = rep.number(get(name, "Size"))
            placed = "Align.Center" in get(name, "Align") or get(name, "PaddingLeft").startswith("=Max(")
            if ((body_value(body, "Control") or "").startswith("Classic/Button@") and text and width and size and placed
                    and shown and not (high and high >= 48)):
                icons = [rep.number(get(other, "Width")) or 16 for other in props
                         if other != name and f"{name}.PaddingLeft" in get(other, "X")]
                need = label_width.width(text, size / 0.75) + sum(icons) + label_width.ICON_GAP * len(icons)
                if (width - need) / 2 < sizes.SIDE_LEAST:
                    rep.warn(line_of(key), f"'{name}': \"{text}\" leaves {max(0, int((width - need) / 2))} px on each side of a button "
                                           f"{width:g} px wide; make it at least {need + 2 * label_width.SIDE:.0f} px wide")
            walk(body_get(body, "Children"), width, "Stretch" in get(name, "LayoutAlignItems")
                 and "Direction.Vertical" in get(name, "LayoutDirection"), high)
    for _, body in getattr(body_get(root, "Screens"), "value", ()):
        walk(body_get(body, "Children"), None)


def check_toasts(path, root, rep):
    """An app tells its results with its own toasts (app_kit.toast), not with the bar of Notify. Only a whole app is
    judged, the one with its App.OnStart beside it, without its installation guide: the demos of the library use Notify as a stand-in action."""
    if not _own_startup(Path(path).resolve()):
        return
    showing, leaves = {}, []
    bodies = {k.value: v for k, v in getattr(body_get(root, "Screens"), "value", ())}
    timers = lambda controls: {name for _, name, kind, *_ in controls if kind == "Timer"}
    for key, own, controls in _screens(root):
        rows = [(key.value, own), *((name, props) for _, name, _, props, *_ in controls)]
        raises = shows = None
        layer = clock = None
        for name, props in rows:
            for prop, (line, formula) in props.items():
                code = _code_only(formula)
                # The installation guide copies the startup as one long literal, before the app has its theme and icons.
                guide = re.match(r'=\s*IfError\(\s*Copy\(\s*"', formula)
                if re.search(r"\bNotify\s*\(", code) and not guide:
                    rep.warn(line, f"'{name}'.{prop}: Notify shows the system bar; use app_kit.toast(kind, title, detail) "
                                   "and toast_layer() on the screen (references/app-kit.md, Toasts)")
                if re.search(r"\bCollect\s*\(\s*colToasts\b|\bMostrarAviso\s*\(", code):
                    raises = raises or (line, name)
                if prop == "Items" and re.search(r"\bcolToasts\b", code):
                    shows, layer = True, name
                    width_line, width = props.get("Width", (line, ""))
                    if max(map(int, re.findall(r"\b\d+\b", width)), default=0) > TOAST_MAX:
                        rep.warn(width_line, f"'{name}': a toast wider than {TOAST_MAX} px reads as a banner and covers the page; "
                                             "use toast_layer() as it is (references/app-kit.md, Toasts)")
                if prop == "OnTimerEnd" and re.search(r"\bRemoveIf\s*\(\s*colToasts\b", code):
                    clock = True
                told = re.search(r"\bCollect\s*\(\s*colToasts\b|\bMostrarAviso\s*\(", code)
                if told:             # what comes before the toast is another branch: leaving without saving
                    leaves += [(line, name, target) for target in re.findall(r"\bNavigate\s*\(\s*(\w+)", code[told.end():])]
        showing[_screen_key(key.value)] = key.value if not shows else None
        if shows and not clock:
            rep.warn(line_of(key), f"{key.value}: nothing closes the toasts of '{layer}'; add the timer of toast_layer() "
                                   "(references/app-kit.md, Toasts)")
        top = [item.value[0][0].value for item in getattr(body_get(body, "Children"), "value", ())
               if isinstance(item, yaml.MappingNode) and item.value] if (body := bodies.get(key.value)) is not None else []
        if shows and layer in top:
            above = [name for name in top[top.index(layer) + 1:] if name not in timers(controls)]
            if above:
                rep.warn(line_of(key), f"{key.value}: '{above[0]}' is drawn over the toasts of '{layer}'; put *toast_layer() last "
                                       "(references/app-kit.md, Toasts)")
        if raises and not shows:
            rep.warn(raises[0], f"'{raises[1]}' raises a toast but {key.value} does not show it; add *toast_layer() at the "
                                "end of the screen (references/app-kit.md, Toasts)")
    for line, name, target in leaves:
        if showing.get(_screen_key(target)):
            rep.warn(line, f"'{name}' raises a toast and leaves for {showing[_screen_key(target)]}, which does not show it; add "
                           "*toast_layer() there (references/app-kit.md, Toasts)")


PEOPLE_LIST = re.compile(r"\b(?:col|app)(?:Usuarios|Users)\b")
ACCESS_LIST = re.compile(r"\bcol(?:Pantallas|Screens|Accesos?|Access|Permisos|Permissions)\b")


def check_users_access(path, root, rep):
    """The screen that manages people also says which role opens each screen. A hand-built one came without that table and
    nobody could see or change the access of a role (2026-12-27). Only a whole app is judged, by what its screens hold: a
    gallery of people and an action that writes them, not a picker of people in a form."""
    if not _own_startup(Path(path).resolve()):
        return
    writes = re.compile(r"\b(?:Guardar|Crear|Actualizar|CambiarAcceso)(?:Usuario|User)\s*\(|"
                        r"\b(?:Patch|Collect)\s*\(\s*(?:col)?(?:Usuarios|Users)\b")
    for key, _, controls in _screens(root):
        people = access = None
        manages = False
        for _, name, _, props, *_ in controls:
            for prop, (line, formula) in props.items():
                code = _code_only(formula)
                if prop == "Items":
                    people = people or (PEOPLE_LIST.search(code) and (line, name))
                    access = access or ACCESS_LIST.search(code)
                manages = manages or bool(prop.startswith("On") and writes.search(code))
        if people and manages and not access:
            rep.warn(people[0], f"{key.value}: '{people[1]}' manages the users but the screen has no table of access by screen; add it "
                                "below, one row per screen and one column per role: users_screen(access_matrix=True), or a gallery of "
                                "colPantallas in a screen of your own (references/design-system.md, New app entry flow)")


def check_shared_positions(root, rep):
    """X that starts at a share of the parent, outside a gallery. Studio replaced =Parent.Width * 0.82 with 1125.86 while pasting the
    header of a table, and that number is an error where decimals use a comma (Studio 2026-12-22)."""
    for _, _, controls in _screens(root):
        for _, name, _, props, gallery, *_ in controls:
            line, formula = props.get("X", (0, ""))
            if gallery is None and re.match(r"=\s*\(?\s*Parent\.Width\s*\*\s*\(?\s*0?\.\d", formula):
                rep.warn(line, f"'{name}': X is a share of Parent.Width and Studio can turn it into a fixed number while "
                               "pasting; lay the cells out in a horizontal AutoLayout row (app_kit.header_row)")


def check_stretched_galleries(root, rep):
    """A gallery with a Width of its own in a column that stretches it. Studio read the 320 while pasting and moved
    everything in the row to X 1: the amounts of a ranking covered the names (Studio 2026-12-28)."""
    def walk(children, column, stretch):
        for item in children.value if isinstance(children, yaml.SequenceNode) else ():
            if not (isinstance(item, yaml.MappingNode) and len(item.value) == 1):
                continue
            key, body = item.value[0]
            pn = body_get(body, "Properties")
            props = {k.value: (line_of(k), v.value) for k, v in pn.value if isinstance(v, yaml.ScalarNode)} \
                if isinstance(pn, yaml.MappingNode) else {}
            said = lambda prop: props.get(prop, (0, ""))[1].replace(" ", "")  # noqa: E731
            own = said("AlignInContainer") or "=AlignInContainer.SetByContainer"
            if (column and "Width" in props and (body_value(body, "Control") or "").startswith("Gallery")
                    and (own.endswith(".Stretch") or own.endswith(".SetByContainer") and stretch) and "(" not in own):
                rep.warn(props["Width"][0], f"'{key.value}' is stretched and has a Width: Studio reads it while pasting and moves "
                                            "what the row has inside; delete the Width (references/layout.md)")
            walk(body_get(body, "Children"), said("LayoutDirection") == "=LayoutDirection.Vertical",
                 said("LayoutAlignItems") == "=LayoutAlignItems.Stretch")
    screens = body_get(root, "Screens") if isinstance(root, yaml.MappingNode) else None
    for _, body in screens.value if isinstance(screens, yaml.MappingNode) else ():
        walk(body_get(body, "Children"), False, False)


FIXED_CONDITION = re.compile(r"\b(Filter|LookUp|CountIf|SumIf|RemoveIf|UpdateIf)\s*\(")


def check_fixed_conditions(path, root, rep):
    """Filter(table, false): Studio warns that the condition is a literal value and does not refer to the table (2026-12-28)."""
    base, places = Path(path).with_suffix(""), []
    for screen, own, controls in _screens(root):
        for name, props in [(screen.value, own), *((name, props) for _, name, _, props, *_ in controls)]:
            places += [(line, f"'{name}'.{prop}", formula) for prop, (line, formula) in props.items() if formula.startswith("=")]
    for name in ("Formulas", "OnStart"):
        file = base.with_suffix(f".{name}.txt")
        if file.is_file():
            places.append((1, f"App.{name}", _invariant(_strip_comments(file.read_text(encoding="utf-8")))))
    for line, where, formula in places:
        if not re.search(r"\b(?:true|false)\b", formula):
            continue
        code = _code_only(formula)
        for call in FIXED_CONDITION.finditer(code):
            depth, end = 1, call.end()
            while end < len(code) and depth:
                depth += (code[end] in "([{") - (code[end] in ")]}")
                end += 1
            args = _split_args(code[call.end():end - 1])
            if len(args) > 1 and args[1] in ("true", "false"):
                rep.warn(line, f"{where}: {call[1]}(..., {args[1]}) does not look at the rows and Studio warns; for an empty table "
                               "with its columns use FirstN(table, 0) (references/powerfx.md)")


def check_running_app(path, root, rep):
    """Calculate the whole app as Studio does, also the hidden controls, on its own sample data and at three widths. It
    finds what no reading of one formula shows: Index past the end in some rows, or a gallery 6 px wider than its page,
    which Studio cut at the right (Studio 2026-12-22). Needs Node; without it the rest of the file still checks."""
    file = Path(path).resolve()
    if not (_own_startup(file) and body_get(root, "Screens") is not None):
        return
    result = preview.check(file)
    if result is None:
        rep.note(0, "the app was not run: install Node to find the errors that only appear with data, and the galleries "
                    "Studio would cut")
        return
    lines = {name: (line_of(key), props) for _, _, controls in _screens(root) for _, name, _, props, _, _, key in controls}
    for where, message in result["problems"]:
        name, _, prop = where.partition(".")
        line, props = lines.get(name, (1, {}))
        rep.ran.add(where)
        fix = (" A row with fewer records fails even if the control is hidden; use Last(FirstN(rows, n)) (references/powerfx.md)"
               if message.startswith("Index") else "")
        rep.warn(props.get(prop, (line,))[0], f"'{name}'.{prop}: fails when the app runs: {message}.{fix}")
    for name, low in result["low"]:
        rep.warn(lines.get(name, (1,))[0], f"'{name}' ends {low['over']:g} px below its row in '{low['box']}' at {low['width']} px wide. "
                                          "Studio moves it while pasting, also when it is hidden; take its Y from the row height "
                                          "(references/layout.md)")
    for name, cut in result["cut"]:
        rep.warn(lines.get(name, (1,))[0], f"'{name}' passes the right edge of '{cut['box']}' by {cut['over']:g} px at {cut['width']} px "
                                          "wide, and Studio cuts it; its Width must fit in its container (references/layout.md)")


def check_blank_text(root, rep):
    """Coalesce(x, "") gives blank, not "", when x is empty: compared with a plain value, an untouched form asked to
    discard its changes (2026-12-22)."""
    empty = r'Coalesce\((?:[^()"]|\([^()]*\))*,\s*""\s*\)'
    for screen, own, controls in _screens(root):
        for name, props in [(screen.value, own), *((name, props) for _, name, _, props, *_ in controls)]:
            for prop, (line, formula) in props.items():
                if '""' not in formula or "Coalesce" not in formula:
                    continue
                for m in re.finditer(rf"({empty})\s*<>\s*(?!\s*(?:Coalesce\(|\"[^\"]))|(?<![\w)])([\w.]+)\s*<>\s*{empty}", formula):
                    rep.warn(line, f"'{name}'.{prop}: {m[0].strip()[:80]}: Coalesce(x, \"\") is blank when x is empty, so two empty "
                                   'texts count as different; compare them as text: a & "" <> b & "" (references/powerfx.md)')
                    break


def check_row_index(root, rep):
    """Index with a fixed place in a table of the row. A row with fewer records is an error, also when Visible hides the
    control: "the second argument of Index must be between 1 and 1" (Studio 2026-12-22)."""
    for _, _, controls in _screens(root):
        for _, name, _, props, *_ in controls:
            for prop, (line, formula) in props.items():
                code = _code_only(formula)
                found = re.search(r"\bIndex\s*\(\s*((?:ThisItem|ThisRecord)\.\w+)\s*[,;]\s*(\d+)\s*\)", code)
                if f"{name}.{prop}" in rep.ran:      # check_running_app already told it
                    continue
                if found and not re.search(r"\bCountRows\s*\(\s*" + re.escape(found[1]) + r"\s*\)", code):
                    rows, place = found.groups()
                    rep.warn(line, f"'{name}'.{prop}: Index({rows}, {place}) is an error in a row with fewer records, even if "
                                   f"the control is hidden; use Last(FirstN({rows}, {place})) (references/powerfx.md)")


def check_app_names(path, text, rep):
    """Control names are unique across the whole app. Studio renames a pasted duplicate to name_1 and every formula
    that says name then reads the other screen's control (Studio 2026-12-15: a gallery and a search box
    pointed at two other screens, and the grid vanished). Other .pa.yaml files in the same folder stand in for
    the rest of the app, except when both files have their own <stem>.OnStart.txt: those are two separate apps."""
    mine = {m.group(1): text.count("\n", 0, m.start()) + 1 for m in APP_NAME.finditer(text)}
    here = Path(path).resolve()
    is_app = _own_startup(here)
    for other in sorted(here.parent.glob("*.pa.yaml")):
        if other == here or (is_app and _own_startup(other)):
            continue
        for name in sorted(set(mine) & names_in(other)):
            rep.warn(mine[name], f"'{name}' also exists in {other.name}; Studio renames the pasted one to {name}_1 and formulas that use '{name}' read the other screen's control. Include the screen's subject in the name (for example galProjectsGrid)")


APP_NAME = re.compile(r"^\s*- ([A-Za-z_]\w*):\s*$", re.M)
_NAMES = {}  # sibling file -> control names; each sibling is read once per run, however many files are checked


def names_in(path):
    if path not in _NAMES:
        try:
            _NAMES[path] = set(APP_NAME.findall(path.read_text(encoding="utf-8")))
        except (OSError, UnicodeDecodeError):
            _NAMES[path] = set()
    return _NAMES[path]


def _strip_comments(formula):
    out, i, n = [], 0, len(formula)
    while i < n:
        if formula[i] == '"':
            j = i + 1
            while j < n and not (formula[j] == '"' and formula[j + 1:j + 2] != '"'):
                j += 2 if formula[j] == '"' else 1
            out.append(formula[i:j + 1])
            i = j + 1
        elif formula.startswith("//", i):
            i = formula.find("\n", i) if "\n" in formula[i:] else n
        elif formula.startswith("/*", i):
            i = formula.find("*/", i) + 2 if "*/" in formula[i:] else n
        else:
            out.append(formula[i])
            i += 1
    return "".join(out)


def parse_record(formula, i=0):
    """Parse a Power Fx record literal starting at formula[i] == '{'. Leaves stay raw text; returns (dict, end)."""
    record, i, depth_open = {}, i + 1, "([{"
    while i < len(formula):
        while i < len(formula) and formula[i] in " \t\r\n,":
            i += 1
        if i < len(formula) and formula[i] == "}":
            return record, i + 1
        m = re.match(r"('(?:[^']|'')+'|[A-Za-z_]\w*)\s*:\s*", formula[i:])
        if not m:
            return record, len(formula)
        key, i = m.group(1).strip("'"), i + m.end()
        if formula[i:i + 1] == "{":
            record[key], i = parse_record(formula, i)
            continue
        start, depth = i, 0
        while i < len(formula):
            ch = formula[i]
            if ch == '"':
                i += 1
                while i < len(formula) and not (formula[i] == '"' and formula[i + 1:i + 2] != '"'):
                    i += 2 if formula[i] == '"' else 1
            elif ch in depth_open:
                depth += 1
            elif ch in ")]}":
                if depth == 0:
                    break
                depth -= 1
            elif ch == "," and depth == 0:
                break
            i += 1
        record[key] = formula[start:i].strip()
    return record, i


def _invariant(code):
    """Restore invariant separators outside strings so parse_record sees normal field boundaries."""
    return re.sub(r'"(?:[^"]|"")*"|;;|;|(?<=\d),(?=\d)',
                  lambda m: {";;": ";", ";": ",", ",": "."}.get(m[0], m[0]), code)


FX_FUNCTION = re.compile(r"\s*([A-Za-z_]\w*)\s*\(([^()]*)\)\s*:\s*\w+\s*=(?!=)\s*")
BEHAVIOR = re.compile(r"\b(Set|UpdateContext|Clear|ClearCollect|Collect|Patch|Remove|RemoveIf|Navigate|Notify|Concurrent)\s*\(", re.I)
# Seen in Studio 2026-12-28 inside IfError(..., Set(...)): these three are rejected; Collect is accepted.
GIVES_TABLE = re.compile(r"(Remove|RemoveIf|UpdateIf)\s*\(")
# The functions that the kit writes in App.Formulas (library/templates/tpl_source.py, app_kit.toast).
DATA_WRITE = re.compile(r"\b(?:Patch|Collect|ClearCollect|Remove|RemoveIf|Update|UpdateIf|Clear)\s*\(\s*(col[A-Z]\w*)")
KIT_FUNCTION = re.compile(r"(?:Cargar|Actualizar|Guardar|Cambiar|Eliminar)[A-Z]\w*|MostrarAviso|RolPermite")


def check_startup(path, text, rep, source, lists):
    """Validate the generated App.Formulas / App.OnStart pair and the setup clipboard."""
    base = Path(path).with_suffix("")
    definitions = base.with_suffix(".Formulas.txt")
    startup = base.with_suffix(".OnStart.txt")
    guide = bool(re.search(r'Text: ="(?:Copiar|Copy) Formulas"', text))
    init = startup.read_text(encoding="utf-8") if startup.is_file() else ""
    startup_contract = guide or "// App.Formulas required" in text or "// App.Formulas required" in init
    if not definitions.is_file():
        if startup_contract:
            rep.error(1, f"missing {definitions.name}")
            if not startup.is_file():
                rep.error(1, f"missing {startup.name}")
        elif re.search(r"Set\(\s*var\w*(Themes|IconSets)\s*[,;]", _code_only(init)):
            rep.note(1, "Consider app_startup for shared theme and icon records in App.Formulas")
        return
    if not startup_contract:
        # A legacy rebuild can leave an old generated sidecar beside a new single-block app.
        return
    raw = definitions.read_text(encoding="utf-8")
    if not init.strip():
        rep.error(1, f"missing or empty {startup.name}")
    for name, code in ((definitions.name, raw), (startup.name, init)):
        loose = re.search(r"#\w*", _code_only(code))
        if loose:
            rep.error(1, f"{name}: {loose[0]} is outside quotes and Studio rejects the whole formula; write a color as text "
                         '("#1A2B3C") or with ColorValue("#1A2B3C")')
    if guide or re.search(r'Text: ="(?:(?:Copiar|Copy) OnStart|Configura tu app|Set up your app)"', text):
        for key, content in (("Formulas", raw), ("OnStart", init)):
            button = re.search(rf'Text: ="(?:Copiar|Copy) {key}"(?P<props>.*?)(?=\n *- \w+:|\Z)', text, re.S)
            lines = ['"' + line.replace('"', '""') + '"' for line in content.splitlines()]
            expected = "Copy(\n" + " & Char(10) &\n".join(lines) + "\n),"
            if not button or expected not in re.sub(r"\n +", "\n", button["props"]):
                rep.error(1, f"setup copy action does not match .{key}.txt")
    code = _strip_comments(raw).strip()
    localized = code.endswith(";;")
    if localized:
        code = _invariant(code)
    if not code.endswith(";"):
        rep.error(1, f"{definitions.name}: expected terminated named formulas")
    masked = _code_only(code)
    if code.count('"') % 2 or any(masked.count(a) != masked.count(b) for a, b in ("()", "[]", "{}")):
        rep.error(1, f"{definitions.name}: unbalanced named formula")
    names = set()
    for statement in _split_args(code, ";"):
        head = FX_FUNCTION.match(statement)
        if head:      # Name(a: Text): Boolean = { actions }
            if head[1].lower() in names:
                rep.error(1, f"duplicate function {head[1]}")
            names.add(head[1].lower())
            body = statement[head.end():].strip()
            if BEHAVIOR.search(_code_only(body)) and not (body.startswith("{") and body.endswith("}")):
                rep.error(1, f"App.Formulas {head[1]}: a function with actions needs its body between {{ }}")
            for call in _calls_inside(_code_only(body), "IfError"):
                args = [arg.strip() for arg in _split_args(call)]
                if len(args) != 2:
                    continue
                table, other = (_split_args(arg, ";")[-1].strip() for arg in args)      # the last action gives the type
                action = GIVES_TABLE.match(table)
                if action and re.match(r"Set\s*\(", other):
                    rep.error(1, f"App.Formulas {head[1]}: Studio rejects IfError({action[1]}(...), Set(...)), a table and a boolean; "
                                 "end the second part with ; Blank()")
            continue
        if BEHAVIOR.search(_code_only(statement)):
            rep.error(1, "App.Formulas contains a behavior action outside a function")
        assignment = re.fullmatch(r"\s*([a-zA-Z_]\w*)\s*=\s*(.+)", statement.strip(), re.S)
        if not assignment:
            rep.error(1, "App.Formulas expects Name = expression")
            continue
        name, expr = assignment.groups()
        if name.lower() in names:
            rep.error(1, f"duplicate named formula {name}")
        names.add(name.lower())
        if source:
            check_source([("App", "App.Formulas", "", name, 1, expr, None)],
                         source, lists or [], rep)
        if expr.startswith("{"):
            rep.tokens[name] = parse_record(expr)[0]
        alias = re.fullmatch(r"If\(\w+, (\w+)\.Dark, \1\.Light\)", expr)
        if alias:
            modes = rep.tokens.get(alias[1], {})
            if not all(isinstance(modes.get(key), dict) for key in ("Light", "Dark")):
                rep.error(1, f"{alias[1]} must define Light and Dark records")
            else:
                rep.tokens[name] = modes["Light"]
    for name in re.findall(r"\bSet\(\s*(\w+)\s*[,;]", _code_only(init) + "\n" + _code_only(text), re.I):
        if name.lower() in names:
            rep.error(1, f"Set cannot overwrite named formula {name}")


APP_VALUE = re.compile(r"(?:col|var)[A-Z0-9_]\w*")
SCREEN_NAME = re.compile(r"scr[A-Z0-9_]\w*")
FX_TOKEN = re.compile(r"""\$?"|'(?:[^']|'')*'|\w+|\S""")
# Arguments after the first are read with the columns of the row in scope.
ROW_SCOPE = {"filter", "lookup", "forall", "sort", "sortbycolumns", "search", "addcolumns", "dropcolumns", "showcolumns",
             "renamecolumns", "groupby", "ungroup", "summarize", "sum", "average", "max", "min", "stdevp", "varp", "countif",
             "concat", "distinct", "removeif", "updateif", "with"}
COLUMN_NAMES = {"addcolumns", "dropcolumns", "showcolumns", "renamecolumns", "groupby", "ungroup"}
SAME_RECORD = {"", "if", "switch", "iferror", "coalesce", "patch"}  # the record they return is one of their arguments
# Bare names of Power Fx itself: words, records and functions without parentheses, columns that functions return and the
# enum values that old apps write without their enum.
FX_NAMES = {name.lower() for name in RESERVED_NAMES | RESERVED_VARIABLES} | set("""
    true false null blank app host thisgroup connection location acceleration compass firsterror allerrors
    value result fullmatch startmatch submatches email fullname image entraobjectid kind message source observed details
    name displayname absoluteuri id key url
    ascending descending milliseconds seconds minutes hours days months quarters years none fade cover uncover coverright
    uncoverright left right center justify top middle bottom bold semibold normal lighter solid dashed dotted edit view new
    disabled contains""".split())
# Enums and objects read as Name.Value. Any other unknown Name.Value is a choice or a connector: outside data.
FX_NAMES |= {name.lower() for name in """
    Align AlignInContainer Appearance AvatarColor AvatarGroupLayout AvatarGroupOverflowIndicator AvatarShape
    BadgeAppearance BadgeIconPosition BadgeIntent BadgeShape BarcodeType BorderStyle ButtonAppearance ButtonLayout
    Calendar Clock Color DataSourceInfo DatePickerFormat DateTimeFormat DateTimeZone DecimalPrecision Direction
    DisplayMode DropShadow Environment ErrorKind Font FontWeight FormMode FormPattern GridStyle Icon IconStyle
    ImagePlacement ImagePosition ImageRotation JSONFormat LabelPosition Layout LayoutAlignItems LayoutDirection
    LayoutJustifyContent LayoutOverflow LinkAppearance Live LoadingSpinner LoadingSpinnerColor Match MatchOptions
    MetricCardHighlightPosition MetricCardTrendType NotificationType OptionLayout Orientation Overflow Pagination
    PDFPasswordState PenMode PersonaTextAlignment PersonaTextPosition PresenceBadge ProgressBarColor ProgressColor
    ProgressShape ProgressThickness RatingStep RecordInfo RemoveFlags ScreenSize ScreenTransition SelectedState
    SliderSize SortOrder SpinnerAppearance SpinnerLabelPosition SpinnerSize StartOfWeek TabListAppearance TabSize
    TeamsTheme TextFormat TextInputType TextMode TextPosition TextRole Theme Themes TimeUnit ToggleLabelPosition
    TraceOptions TraceSeverity Transition TriggerOutput ValidationState VerticalAlign VirtualKeyboardMode Zoom""".split()}
MATCH_GROUP = re.compile(r"\(\?<([A-Za-z_]\w*)>")
CAMEL_NAME = re.compile(r"[a-z][a-z0-9]*[A-Z]\w*")
SCALAR_SIGNS = set("&|!=<>+-*/^%")
SCALAR_WORDS = {"and", "or", "not", "in", "exactin"}
# A list, a connector or a media file cannot be the argument of these functions, nor the value of these properties.
SCALAR_CALLS = {"not", "and", "or", "len", "upper", "lower", "trim", "mid", "round", "roundup", "rounddown", "int", "mod",
                "abs", "sqrt", "datediff", "dateadd", "startswith", "endswith", "substitute", "encodeurl", "colorvalue",
                "colorfade", "rgba", "notify"}
SCALAR_PROPERTY = re.compile(r"Visible|DisplayMode|Text|Tooltip|HintText|AccessibleLabel|X|Y|Size|Width|Height|TabIndex|"
                             r"FillPortions|Color|Fill|\w+(?:Color|Fill|Thickness|Width|Height)|(?:Padding|Radius|Layout)\w+")
CONDITIONS = {"filter", "lookup", "countif", "removeif"}  # after the table
BRANCHES = {"if", "switch", "iferror", "coalesce"}  # they return one of their arguments


def _fx_tokens(code):
    """(kind, text) of a formula without comments; kind is text, name or sym. The code inside {} of $"..." is a group."""
    i, holes, inside = 0, [], False  # holes: open braces per interpolated text; inside: reading the text itself
    while i < len(code):
        if inside:
            i = re.compile(r'(?:[^"{]|""|\{\{)*').match(code, i).end()
            if code[i:i + 1] == "{":
                yield "sym", "("
            else:
                holes.pop()
            i, inside = i + 1, False
            continue
        m = FX_TOKEN.search(code, i)
        if not m:
            return
        tok, i = m.group(), m.end()
        if tok == '$"':
            holes.append(0)
            inside = True
        elif tok == '"':
            m = re.compile(r'((?:[^"]|"")*)"?').match(code, i)
            i = m.end()
            yield "text", m.group(1)
        elif tok == "}" and holes and not holes[-1]:
            inside = True
            yield "sym", ")"
        else:
            if holes and tok in "{}":
                holes[-1] += 1 if tok == "{" else -1
            named = tok[0] == "'" and len(tok) > 1 or re.match(r"\w", tok)
            yield ("name", tok.strip("'")) if named else ("sym", tok)


# A name with the prefix of a control, read through a property that only controls have.
CONTROL_NAME = re.compile(r"(?:con|cont|lbl|rct|rec|img|btn|gal|txt|drp|cmb|dte|dat|tgl|chk|rad|sld|num|tmr|htm|ava|shp|ico|frm)[A-Z]")
CONTROL_READS = {"Visible", "X", "Y", "Width", "Height", "Selected", "SelectedItems", "SelectedDate", "AllItems", "AllItemsCount",
                 "Fill", "Text", "Value", "DisplayMode"}


class _AppNames:
    """Names that the formulas of an app define and read. Compared without case, like the rest of this file."""

    def __init__(self):
        self.defined, self.fields, self.screens = set(), set(), {}
        self.reads = []  # (name, is a Navigate target, (line, place), gallery, read with a row in scope)
        self.others = []  # the same for a name without a prefix; the second value tells that only a scalar fits there
        self.spelling = {}  # lower case -> as written where it is defined
        self.functions = {}  # name -> how many values it takes
        self.bodies = {}  # name -> its code
        self.actions = []  # (line, place, code) of what a person does
        self.calls = []  # (name of a kit function, how many values it is given, (line, place))
        self.outside = False  # LoadData brings columns that no formula shows
        self.galleries = {}  # gallery -> (names its Items declares with As, enclosing gallery)

    def define(self, name):
        self.defined.add(name.lower())
        self.spelling.setdefault(name.lower(), name)

    def add(self, code, place, gallery=None, scalar=False, params=()):
        """Walk one formula in invariant separators. Returns the names declared with As outside any call.
        scalar: the property takes no table, record or media file. params: names the formula can read, or None when it
        can read names that the file does not show."""
        tokens = [("sym", "")] * 3 + list(_fx_tokens(code)) + [("sym", "")]
        frames, declared = [], set()

        def role():
            """What the keys of a record written here define: a With frame, "app" (context variables) or None."""
            top = frames[-1] if frames else None
            if top is None or top.kind != "(":
                return None
            if top.func == "with":
                return None if top.arg else top
            if top.func in ("updatecontext", "navigate"):
                return "app" if top.arg == (2 if top.func == "navigate" else 0) else None
            return top.role if top.func in SAME_RECORD else None

        def only_scalar(i):
            """No list, connector, choice or media file can be written at this token."""
            prev, follow = tokens[i - 1], tokens[i + 1]
            if follow[1] == ".":  # rctLine.Height: only a control has these; a list or a connector does not
                return bool(tokens[i + 2][0] == "name" and tokens[i + 2][1] in CONTROL_READS and CONTROL_NAME.match(tokens[i][1]))
            if (prev[0] == "sym" and prev[1] in SCALAR_SIGNS or follow[0] == "sym" and follow[1] in SCALAR_SIGNS
                    or follow[0] == "name" and follow[1].lower() in SCALAR_WORDS
                    or prev[0] == "name" and prev[1].lower() in ("and", "or", "not")):
                return True
            for f in reversed(frames):
                if f.func in CONDITIONS and f.arg:
                    return True
                if f.kind != "(" or f.func not in BRANCHES and f.func not in SCALAR_CALLS and f.func:
                    return False
                if f.func in SCALAR_CALLS or f.func in ("if", "switch") and not f.arg:
                    return True
            return scalar

        for i in range(3, len(tokens) - 1):
            (kind, tok), (before, prev), follow = tokens[i], tokens[i - 1], tokens[i + 1][1]
            top = frames[-1] if frames else None
            func, arg = (top.func, top.arg) if top else (None, 0)
            if kind == "text":
                if func in ROW_SCOPE and arg:  # older apps pass column names as texts
                    self.fields.add(tok.lower())
                if "(?<" in tok:
                    self.fields.update(name.lower() for name in MATCH_GROUP.findall(tok))
            elif kind == "sym":
                if tok in ("(", "{", "["):
                    call = prev.lower() if tok == "(" and before == "name" else "" if tok == "(" else None
                    frames.append(argparse.Namespace(kind=tok, func=call, arg=0, role=role(), names=set(), later=set(),
                                                     name=prev if call else "", empty=follow == ")"))
                elif tok in (")", "}", "]") and frames:
                    done = frames.pop()
                    if KIT_FUNCTION.fullmatch(done.name):
                        self.calls.append((done.name, 0 if done.empty else done.arg + 1, place))
                elif tok == "," and top:
                    top.arg += 1
                    top.names |= top.later
            elif prev == "." or follow == "(":
                self.outside = self.outside or follow == "(" and tok.lower() == "loaddata"
            elif prev == "@" and tokens[i - 2][1] == "[" and (tokens[i - 3][0] == "name" or tokens[i - 3][1] in (")", "]")):
                continue  # Table[@Column]
            elif before == "name" and prev.lower() == "as":
                next((f.names for f in reversed(frames) if f.func), declared).add(tok.lower())
                if func == "summarize":
                    self.fields.add(tok.lower())
            elif follow == ":" and top and top.kind == "{":
                target = top.role
                if target == "app":
                    self.define(tok)
                else:
                    (target.later if target else self.fields).add(tok.lower())
            elif func in ("set", "collect", "clearcollect") and prev == "(":
                self.define(tok)
            elif func in COLUMN_NAMES and arg and (func != "addcolumns" or arg % 2):
                self.fields.add(tok.lower())
            elif not any(tok.lower() in f.names for f in frames):
                target = any(f.func == "navigate" and not f.arg for f in frames) and (
                    SCREEN_NAME.fullmatch(tok) or func == "navigate" and prev == "(" and follow in (",", ")"))
                value = APP_VALUE.fullmatch(tok)
                if value or target:
                    row = any(f.func in ROW_SCOPE and f.arg for f in frames)
                    self.reads.append((tok, not value, place, gallery, row))
                elif (params is not None and tok.lower() not in FX_NAMES and tok.lower() not in params
                      and tok.isidentifier() and not any(f.func == "type" for f in frames)):
                    row = gallery is not None or any(f.func in ROW_SCOPE and f.arg for f in frames)
                    self.others.append((tok, only_scalar(i), place, gallery, row))
        return declared

    def add_file(self, root):
        """Every formula of a paste file: a Screens: block or a list of controls."""
        screens = body_get(root, "Screens") if isinstance(root, yaml.MappingNode) else None
        groups = [(k.value, k, s) for k, s in screens.value] if isinstance(screens, yaml.MappingNode) else [("", None, None)]
        for screen, key, node in groups:
            children = root
            if key is not None:
                self.screens[_screen_key(screen)] = screen
                children, props = body_get(node, "Children"), body_get(node, "Properties")
                for k, v in props.value if isinstance(props, yaml.MappingNode) else ():
                    if isinstance(v, yaml.ScalarNode) and v.value.startswith("="):
                        self.add(_strip_comments(v.value[1:]), (line_of(k), f"'{screen}'.{k.value}"))
            for _, name, ctype, props, gallery, *_ in _controls(children, screen):
                self.define(name)
                # An instance of a component can read the parameters of its component by name.
                params = None if not ctype or "Component" in ctype else ()
                if ctype == "Gallery":
                    self.galleries[name] = (set(), gallery)
                for prop, (line, formula) in props.items():
                    if formula.startswith("="):
                        inner = name if ctype == "Gallery" else gallery
                        if prop.startswith("On"):
                            self.actions.append((line, f"'{name}'.{prop}", _code_only(formula)))
                        declared = self.add(_strip_comments(formula[1:]), (line, f"'{name}'.{prop}"), inner,
                                            bool(SCALAR_PROPERTY.fullmatch(prop)), params)
                        if ctype == "Gallery" and prop == "Items":
                            self.galleries[name][0].update(declared)

    def add_formulas(self, raw):
        """The named formulas of a .Formulas.txt file, in either separator style."""
        code = _strip_comments(raw).strip()
        for statement in _split_args(_invariant(code) if code.endswith(";;") else code, ";"):
            head = FX_FUNCTION.match(statement)
            if head:
                params = [name.strip().lower() for name in re.findall(r"([^,:]+):", head[2])]
                self.functions[head[1]] = len(params)
                self.bodies[head[1]] = _code_only(statement[head.end():])
                # A list or a column of it can be named only here, so nothing is asked about the other names.
                self.add(statement[head.end():].strip()[1:-1] if statement.rstrip().endswith("}") else statement[head.end():],
                         (1, f"App.Formulas {head[1]}"), params=None)
                continue
            named = re.match(r"([A-Za-z_]\w*)\s*=(?!=)", statement)
            if named:
                self.define(named[1])
            # A function or a type of the user (Name(x: Number): Number = ..., Name := Type(...)) has names of its own.
            self.add(statement[named.end():] if named else statement,
                     (1, f"App.Formulas {named[1]}" if named else "App.Formulas"), params=() if named else None)

    def has(self, name, target):
        return name.lower() in self.defined or target and _screen_key(name) in self.screens

    def _declared(self, name, gallery):
        while gallery:
            declared, gallery = self.galleries[gallery]
            if name.lower() in declared:
                return True
        return False

    def missing(self):
        """{(name, is a Navigate target): [(line, place)]} for the reads that nothing here defines."""
        found = {}
        for name, target, place, gallery, row in self.reads:
            if not (self.has(name, target) or row and name.lower() in self.fields or self._declared(name, gallery)):
                found.setdefault((name, target), []).append(place)
        return found

    def unknown(self, external):
        """({name: places}, {name: places}) of the names without a prefix that nothing here defines: the sure ones and
        the near misses. A list, a connector, a choice or a media file is in no file of the app, so where one fits only a
        near miss of a defined name counts. Any other name there means that the app reads outside data (as external
        does), and then a name read with a row in scope can be a column of it."""
        reads = [read for read in self.others if read[0].lower() not in self.fields and not self.has(read[0], True)
                 and not self._declared(read[0], read[3])]
        near = {name: self.near(name) for name in {read[0] for read in reads}}
        external = external or self.outside or any(not scalar and not near[name] for name, scalar, *_ in reads)
        sure, close = {}, {}
        for name, scalar, place, _, row in reads:
            if not (row and external) and (scalar or near[name]):
                (sure if scalar else close).setdefault(name, []).append(place)
        return sure, close

    def near(self, name):
        """The defined name that is one letter away. Only for a name such as opensOrders, which lists rarely have,
        and never for a plural: a list openOrders and a formula openOrder can live together."""
        if len(name) < 6 or not name[0].islower():
            return None
        return next((known for known in self.spelling.values() if CAMEL_NAME.fullmatch(known) and _one_edit(name, known)
                     and not re.fullmatch(r"(\w*[^s])(?: \1s|s \1)", f"{name} {known}")), None)

    def suggest(self, name):
        known = {**{key: key for key in self.fields}, **self.spelling, **{s.lower(): s for s in self.screens.values()}}
        match = difflib.get_close_matches(name.lower(), known, 1, 0.8)
        return f" (did you mean '{known[match[0]]}'?)" if match else ""


def _one_edit(a, b):
    """a and b differ in one letter that changes, is missing or is extra, or in two neighbors that swap."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    x, y = a[i:], b[i:]
    return x[1:] == y[1:] or x[1:] == y or x == y[1:] or x[:2] == y[:2][::-1] and x[2:] == y[2:]


def _screen_key(name):
    """write_app numbers the screens (scrHome -> scr1Home): both names are the same screen."""
    return re.sub(r"^scr\d+(?=[a-z_])", "scr", name.lower())


def check_data_pattern(start, app, by_table, rep):
    """The data of every app has one shape: App.OnStart fills the sample lists (Equipos) in one block that the maker deletes, and
    App.Formulas reads and writes them (CargarEquipos, GuardarEquipo). An app whose OnStart filled colEquipos and whose buttons
    wrote it had no place to put the name of the SharePoint list, and was connected button by button (2026-12-28)."""
    filled = {}
    for body in _calls_inside(re.sub(r"(?i)\bclearcollect\s*\(", "ClearCollect(", start), "ClearCollect"):
        target = re.match(r"\s*(col[A-Z]\w*)\s*,\s*(.*)", body, re.S)
        if target and target[1] != "colToasts" and not re.fullmatch(r"\[\s*\]|Table\(\s*\)", target[2].strip()):
            filled[target[1]] = []
    for line, place, code in app.actions:
        for collection in set(DATA_WRITE.findall(code)) & set(filled):
            if collection not in by_table and place != "App.OnStart":
                filled[collection].append((line, place))
    for collection, places in filled.items():
        name = collection[3:]
        writers = list(dict.fromkeys(place for _, place in sorted(places)))
        wrote = f", and {', '.join(writers[:3])}{f' and {len(writers) - 3} more' if len(writers) > 3 else ''} write it" if writers else ""
        rep.warn(min(places)[0] if places else 1,
                 f"App.OnStart fills {collection}{wrote}: there is no single place to connect its SharePoint list. Put the sample rows in "
                 f"{name}, in the block DATOS DE EJEMPLO, and read and write them with functions of App.Formulas, Cargar{name}() and "
                 "Guardar...(): tpl_source.Table with tpl_source.Load (references/app-kit.md, Data functions)")


def check_missing_names(path, root, rep, source, lists):
    """A name that nothing defines breaks the app in Studio, and it passed --strict with 0/0 (templates check, D1,
    2026-12-21): Navigate to a screen that is not in the file, a col* that nothing creates, a var* that nothing sets.
    Only for a Screens: file with its own .OnStart.txt; a snippet can read names of the app that receives it.
    A name without a prefix (opensOrdrs) is checked only when the named formulas are there to compare with. It is an
    error where only a value fits, because nothing outside the files can define it, and a warning where a list or a
    connector also fits and a defined name is one letter away (2026-12-21)."""
    if not (_own_startup(path) and isinstance(root, yaml.MappingNode) and body_get(root, "Screens") is not None):
        return
    here = Path(path).resolve()
    base = here.with_suffix("")
    app = _AppNames()
    app.add_file(root)
    raw = base.with_suffix(".OnStart.txt").read_text(encoding="utf-8", errors="replace")
    start = _strip_comments(raw)
    masked = _code_only(raw)
    # ;; exists only in localized code. A single localized statement has ; and no comma, except in decimals.
    if ";;" in masked or ";" in masked and not re.search(r"(?<!\d),|,(?!\d)", masked):
        start = _invariant(start)
    app.add(start, (1, "App.OnStart"))
    definitions = base.with_suffix(".Formulas.txt")
    unused, active = None, False
    if definitions.is_file():
        active = "// App.Formulas required" in raw
        target = app if active else _AppNames()
        target.add_formulas(definitions.read_text(encoding="utf-8", errors="replace"))
        unused = None if active else target
    if active:
        for name, given, (line, place) in app.calls:
            wanted = app.functions.get(name)
            if wanted is None:
                rep.error(line, f"{place} calls {name}(), and App.Formulas has no such function (references/app-kit.md, Data functions)")
            elif wanted != given:
                rep.error(line, f"{place} gives {given} values to {name}(), which takes {wanted}")
        by_table = {}      # collection -> the functions that write it
        for name, body in app.bodies.items():
            for collection in DATA_WRITE.findall(body):
                if not name.startswith(("Cargar", "Mostrar")):
                    by_table.setdefault(collection, []).append(name)
        for line, place, code in app.actions:
            for collection in sorted(set(DATA_WRITE.findall(code)) & set(by_table)):
                rep.warn(line, f"{place} writes {collection}, which is only a copy of the list: call {' or '.join(by_table[collection])} "
                               "(references/app-kit.md, Data functions)")
        check_data_pattern(start, app, by_table, rep)
    missing = app.missing()
    if source:  # these collections are lists or tables of the source, which no file of the app creates
        connected = {c.lower() for c in lists or ()}
        missing = {key: places for key, places in missing.items()
                   if not (key[0].startswith("col") and (not connected or key[0].lower() in connected))}
    # Nothing shows the columns of a list, nor those of a collection that is missing here.
    unseen = bool(source) or any(name.startswith("col") for name, _ in missing)
    sure, close = app.unknown(unseen) if active else ({}, {})
    if not (missing or sure or close):
        return
    neighbors = []
    for other in sorted(here.parent.glob("*.pa.yaml")):  # the rest of the app, as in check_app_names
        if other != here and not _own_startup(other):
            try:
                tree = _on_one_line(yaml.compose(other.read_text(encoding="utf-8"), Loader=LOADER))
            except (OSError, UnicodeDecodeError, yaml.YAMLError):
                continue
            names = _AppNames()
            names.add_file(tree)
            neighbors.append((other.name, names))
    kinds = {**missing, **{(name, "sure"): places for name, places in sure.items()},
             **{(name, "near"): places for name, places in close.items() if name not in sure}}
    for (name, target), places in sorted(kinds.items(), key=lambda item: (min(item[1]), item[0][0], str(item[0][1]))):
        places = sorted(set(places))
        used = ", ".join(place for _, place in places[:5]) + (f" and {len(places) - 5} more" if len(places) > 5 else "")
        line = places[0][0]
        file = next((file for file, names in neighbors if names.has(name, target)), None)
        if file:
            rep.note(line, f"'{name}' is defined in {file}, not here: paste both files in the app. Used by {used}")
        elif target == "sure":
            if not any(name.lower() in names.fields for _, names in neighbors):
                rep.error(line, f"'{name}' is not a control, variable, named formula or column of the app"
                                f"{app.suggest(name)}. Used by {used}")
        elif target == "near":
            rep.warn(line, f"nothing in the app defines '{name}'; did you mean '{app.near(name)}'? If it is a list or a "
                           f"connector, ignore this. Used by {used}")
        elif unused and unused.has(name, target):
            rep.warn(line, f"'{name}' is defined only in {definitions.name}, and {base.name}.OnStart.txt does not start with "
                           f"'// App.Formulas required': the file can be an old one. Used by {used}")
        elif target:
            rep.error(line, f"Navigate to '{name}', a screen that is not in the file (screens here: "
                            f"{', '.join(app.screens.values())}){app.suggest(name)}. Used by {used}")
        elif name.startswith("col"):
            rep.error(line, f"collection '{name}' is read and nothing in the app creates it (ClearCollect, Collect, Set or a "
                            f"named formula){app.suggest(name)}. Used by {used}")
        else:
            rep.error(line, f"variable '{name}' is read and nothing in the app sets it (Set, UpdateContext, Navigate's context "
                            f"record or a named formula){app.suggest(name)}. Used by {used}")


def load_tokens(root, rep):
    """Collect Set(var, {record}) design systems from every screen's OnVisible (references/design-system.md).
    Takes the composed tree, or the YAML text itself."""
    if isinstance(root, str):
        try:
            root = _on_one_line(yaml.compose(root, Loader=LOADER))
        except yaml.YAMLError:
            root = None
    rep.tokens = tokens = {}
    screens = body_get(root, "Screens")
    owners = {}
    for key, screen in (screens.value if isinstance(screens, yaml.MappingNode) else []):
        name = key.value
        formula = _strip_comments(body_value(body_get(screen, "Properties"), "OnVisible") or "")
        for m in re.finditer(r"Set\(\s*([A-Za-z_]\w*)\s*,\s*(?=\{)", formula):
            var = m.group(1)
            record = tokens[var] = parse_record(formula, m.end())[0]
            if re.fullmatch(r"var\w*(?:Themes?|Icons?|IconSets?)", var, re.I):
                old_name, old_record = owners.setdefault(var.lower(), (name, record))
                if old_name != name and record != old_record:
                    rep.warn(1, f"{old_name} and {name} assign different {var} records in OnVisible. "
                                "Merge shared definitions into one initializer or use distinct names.")
        # Set(varTheme, If(varDarkMode, varThemes.Dark, varThemes.Light)): varTheme has the keys of each mode.
        for m in re.finditer(r"Set\(\s*(\w+)\s*,\s*If\(\s*\w+\s*,\s*(\w+)\.(\w+)\s*,\s*\2\.(\w+)\s*\)\s*\)", formula):
            source = tokens.get(m.group(2))
            if isinstance(source, dict) and isinstance(source.get(m.group(4)), dict):
                tokens[m.group(1)] = source[m.group(4)]


def token_value(tokens, var, path):
    node = tokens.get(var)
    for part in path:
        if not isinstance(node, dict) or part not in node:
            return KeyError
        node = node[part]
    return node


ARITHMETIC = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _arithmetic(node):
    """Evaluate numbers joined by + - * / and parentheses. Anything else, ** included, is not a size."""
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _arithmetic(node.operand)
        return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.BinOp) and type(node.op) in ARITHMETIC:
        return ARITHMETIC[type(node.op)](_arithmetic(node.left), _arithmetic(node.right))
    raise ValueError("not plain arithmetic")


def _literal(value, tokens):
    """A number from '=14', or from design tokens and arithmetic ('=varTheme.Text.Body.Size * 0.75')."""
    if value is None:
        return None
    expr = str(value).strip()
    if not expr.startswith("=") or len(expr) > 200:
        return None
    expr = expr[1:]
    for var in tokens:
        def sub(m, var=var):
            leaf = token_value(tokens, var, m.group(1).split("."))
            return leaf if isinstance(leaf, str) and re.fullmatch(r"-?\d+(\.\d+)?", leaf) else "\x00"
        expr = re.sub(rf"\b{var}\.([A-Za-z_][\w.]*)", sub, expr)
    if not re.fullmatch(r"[\d.\s+\-*/()]+", expr):
        return None
    try:
        return _arithmetic(ast.parse(expr.strip(), mode="eval").body)
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError, RecursionError):
        return None


def check_token_refs(text, rep):
    """A reference to a design token that the record does not define is a Studio error (typo in a token path)."""
    lines = text.splitlines()
    for var, record in rep.tokens.items():
        for n, line in enumerate(lines, 1):
            if line.lstrip().startswith("OnVisible"):
                continue
            for m in re.finditer(rf"\b{var}\.([A-Za-z_][\w.]*)", line):
                path = m.group(1).rstrip(".").split(".")
                node, walked = record, []
                for part in path:
                    if not isinstance(node, dict):
                        break
                    if part not in node:
                        definitions = Path(rep.path).with_suffix("").with_suffix(".Formulas.txt")
                        formulas_active = definitions.is_file() and (
                            "// App.Formulas required" in text or re.search(r'Text: ="(?:Copiar|Copy) Formulas"', text))
                        origin = "App.Formulas" if formulas_active else "OnVisible"
                        rep.error(n, f"'{var}.{'.'.join(walked + [part])}' is not defined in the {var} record set in {origin} (keys here: {', '.join(node)})")
                        break
                    node, walked = node[part], walked + [part]


def check_repeated_rows(seq, rep):
    """Rows drawn one by one (lblTeamAndikaName, lblTeamSarahName, ... plus ...Role) belong in a Gallery.

    A name like lblTeamAndikaName is split into words; when two different name patterns vary over the same
    set of three or more words, those controls form repeated rows (2026-12-15).
    """
    names = [item.value[0][0] for item in seq.value if isinstance(item, yaml.MappingNode) and item.value]
    patterns = {}
    for key in names:
        words = re.findall(r"[A-Z][a-z]*|\d+", re.sub(r"^[a-z]+", "", key.value))
        for i in range(1, len(words)):
            pattern = tuple(words[:i]) + ("*",) + tuple(words[i + 1:])
            patterns.setdefault(pattern, {})[words[i]] = key
    by_values = {}
    for pattern, values in patterns.items():
        # A sortable table header is a button and its sort icon per column; columns differ in width, so no Gallery fits.
        if len(values) >= 3 and pattern[-1] != "Sort":
            by_values.setdefault(frozenset(values), []).append(pattern)
    reported = set()
    for values, found in by_values.items():
        keys = {patterns[f][v].value for f in found for v in values}
        if len(found) >= 2 and len(keys & reported) * 2 < len(keys):
            reported |= keys
            first = min((patterns[found[0]][v] for v in values), key=lambda k: k.start_mark.line)
            shown = ", ".join("".join(w if w != "*" else "<row>" for w in f) for f in found[:3])
            rep.warn(first.start_mark.line + 1,
                     f"{len(values)} rows repeat the same controls ({shown}); draw one row in a Gallery over Table(...) instead (references/catalog.md, Element role)")


def check_text_spacing(seq, rep):
    """Two stacked AutoHeight texts in one column need room for the first line (Studio 2026-12-15:
    a 14 px name at Y 6 and its role at Y 26 touched, while a 36 px number with its caption 48 px below looked
    right). The next text starts at least Size + 10 px below."""
    lines = []
    for item in seq.value:
        if not isinstance(item, yaml.MappingNode) or not item.value:
            continue
        key, body = item.value[0]
        control = body_value(body, "Control") or ""
        props = body_get(body, "Properties")
        values = {k.value: v.value for k, v in props.value if isinstance(v, yaml.ScalarNode)} \
            if isinstance(props, yaml.MappingNode) else {}
        x, y, size = rep.number(values.get("X")), rep.number(values.get("Y")), rep.number(values.get("Size"))
        if control.startswith("ModernText@") and values.get("AutoHeight") == "=true" and None not in (x, y, size):
            lines.append((y, x, size, key))
    lines.sort(key=lambda line: line[0])
    for i, (y1, x1, size1, key1) in enumerate(lines):
        for y2, x2, _size2, key2 in lines[i + 1:]:
            need = size1 + 10
            if abs(x2 - x1) <= 4 and 0 < y2 - y1 < need:
                rep.warn(key2.start_mark.line + 1,
                         f"'{key2.value}' starts {y2 - y1:g} px below '{key1.value}' (Size {size1:g}); stacked texts need about {need:.0f} px or they touch (references/layout.md, Text spacing)")
                break


def check_hover_hides_icon(items, rep):
    """A clear button drawn over its icon hides it when its hover color is solid (2026-12-22).
    The kit's Hover, Pressed and Row tokens are translucent."""
    for i, (key, ctl, values, (bx, by, _, bh)) in enumerate(items):
        fill, hover = values.get("Fill") or "", values.get("HoverFill") or ""
        clear = "Transparent" in fill or re.search(r"RGBA\([^)]*,\s*0\s*\)", fill)
        solid = re.fullmatch(r"=\s*(varTheme\.Color\.(?!Transparent\s*$|(?:Danger|Row|Nav)?(?:Hover|Pressed)\s*$|Row)[\w.]+|RGBA\([^)]*,\s*1\s*\))", hover)
        if not (ctl.startswith("Classic/Button@") and clear and solid) or None in (bx, by, bh):
            continue
        width = rep.number(values.get("Width"))
        for under, uctl, _, (x, y, w, h) in items[:i]:
            if uctl.startswith("Image@") and None not in (x, y, w, h) and bx <= x and by <= y and y + h <= by + bh \
                    and (x + w <= bx + width if width is not None else x < 48):
                rep.warn(key.start_mark.line + 1, f"'{key.value}': its solid HoverFill hides the icon '{under.value}' below it; "
                                                  "use a transparent or translucent HoverFill and PressedFill")
                break


def check_hover_order(seq, rep):
    """A transparent button that makes a row clickable must be the LAST sibling over that row: a control drawn after it
    lies on top, takes the mouse, and the row loses its hover and click (Studio 2026-12-15)."""
    items = []
    for item in seq.value:
        if not isinstance(item, yaml.MappingNode) or not item.value:
            continue
        key, body = item.value[0]
        props = body_get(body, "Properties")
        values = {k.value: v.value for k, v in props.value if isinstance(v, yaml.ScalarNode)} \
            if isinstance(props, yaml.MappingNode) else {}
        box = [rep.number(values.get(k)) for k in ("X", "Y", "Width", "Height")]
        items.append((key, body_value(body, "Control") or "", values, box))
    check_hover_hides_icon(items, rep)
    for i, (key, ctl, values, box) in enumerate(items):
        fill = values.get("Fill") or ""
        clear = "Transparent" in fill or re.search(r"RGBA\([^)]*,\s*0\s*\)", fill)
        if not (ctl.startswith("Classic/Button@") and clear and values.get("OnSelect")):
            continue
        if None in box:
            # A row overlay sized by formula (=galX.Width, =Parent.Width) covers the whole row: a text or image
            # drawn after it takes the click (the rows could not be selected, Studio 2026-12-18)
            if re.search(r"\.Width\s*$", values.get("Width") or "") and rep.number(values.get("X") or "=0") == 0:
                for later, lctl, _v, _b in items[i + 1:]:
                    if lctl.startswith(("ModernText@", "Image@")) and _v.get("Visible", "").strip().lower() != "=false":
                        rep.warn(later.start_mark.line + 1,
                                 f"'{later.value}' lies on top of the row button '{key.value}' and takes its click; "
                                 f"put '{key.value}' after the row's texts and images, before its action buttons "
                                 "(references/layout.md, Clickable rows)")
                        break
            continue
        bx, by, bw, bh = box
        for later, _ctl, _values, (x, y, w, h) in items[i + 1:]:
            if None in (x, y, w, h):
                continue
            if bx <= x and by <= y and x + w <= bx + bw and y + h <= by + bh:
                rep.warn(later.start_mark.line + 1,
                         f"'{later.value}' lies on top of the transparent button '{key.value}' and takes its hover and click; put '{key.value}' after it (references/layout.md, Clickable rows)")
                break


def body_get(mapping_node, key):
    if isinstance(mapping_node, yaml.MappingNode):
        for k, v in mapping_node.value:
            if k.value == key:
                return v
    return None


def body_value(mapping_node, key):
    node = body_get(mapping_node, key)
    return node.value if isinstance(node, yaml.ScalarNode) else None


def _control_index(root):
    """{name: (properties dict, variant, [child names])} for every control in the tree."""
    index = {}
    pending = [body_get(s, "Children") for _, s in body_get(root, "Screens").value] \
        if isinstance(body_get(root, "Screens"), yaml.MappingNode) else [root]
    while pending:
        seq = pending.pop()
        if not isinstance(seq, yaml.SequenceNode):
            continue
        for item in seq.value:
            if isinstance(item, yaml.MappingNode) and len(item.value) == 1:
                key, body = item.value[0]
                props = body_get(body, "Properties")
                values = {k.value: v.value for k, v in props.value if isinstance(v, yaml.ScalarNode)} \
                    if isinstance(props, yaml.MappingNode) else {}
                kids = body_get(body, "Children")
                names = [i.value[0][0].value for i in kids.value if isinstance(i, yaml.MappingNode) and i.value] \
                    if isinstance(kids, yaml.SequenceNode) else []
                index[key.value] = (values, body_value(body, "Variant"), names, key.start_mark.line + 1)
                pending.append(kids)
    return index


def check_contrast(root, types, rep):
    import contrast_check
    screens = body_get(root, "Screens")
    groups = [(body_get(s,"Children"),body_value(body_get(s,"Properties"),"Fill") or "=Color.White")
              for _,s in screens.value] if isinstance(screens,yaml.MappingNode) else [(root,"=Color.White")]
    roots = [([item.value[0][0].value for item in seq.value if isinstance(item,yaml.MappingNode) and item.value],fill)
             for seq,fill in groups if isinstance(seq,yaml.SequenceNode)]
    contrast_check.audit(_control_index(root),types,roots,rep,_split_args)


def _filter_layout(index, types):
    """Infer conventions from editing panels. Navigation drawers and alerts are unrelated."""
    def describe(key):
        props, _, kids, _ = index.get(key, ({}, None, [], None))
        return types.get(key, ""), props, kids

    panels, patterns = {}, set()
    for name, (props, variant, kids, line) in index.items():
        if types.get(name) != "GroupContainer":
            continue
        match = filter_policy.PANEL.fullmatch(name)
        if not match and not (variant == "ManualLayout" and props.get("Height") == "=Parent.Height"
                              and props.get("Width") == "=Parent.Width"):
            continue
        count = filter_policy.field_count(kids, describe)
        if match:
            panels[name] = (match.groups(), count)
        elif count and not re.search(r"Nav|Sidebar|Profile|Confirm|Alert", name):
            if name.endswith("Drawer"):
                patterns.add("drawer")
            elif name.endswith(("Modal", "Dialog")):
                patterns.add("modal")
    return panels, next(iter(patterns)) if len(patterns) == 1 else None


def _check_filter_panel(name, index, rep, panel, pattern):
    """Check presentation per menu, then the kit's dismissal and shared state bindings."""
    (prefix, key, suffix), count = panel
    props, _, kids, line = index[name]
    anchor = "con" + prefix + key
    card = index.get(anchor + "Card", ({},))[0]
    outside = index.get(kids[0], ({},))[0] if kids else {}
    transparent = {"=varTheme.Color.Transparent", "=Color.Transparent", "=RGBA(0,0,0,0)"}
    clear = all(outside.get(k, outside.get("Fill", "")).replace(" ", "") in transparent
                for k in ("Fill", "HoverFill", "PressedFill"))
    anchored = all(anchor + "." + axis in card.get(axis, "") for axis in ("X", "Y"))
    actual = {"Popup": "popover", "Popover": "popover", "Modal": "modal",
              "Dialog": "modal", "Drawer": "drawer"}.get(suffix)
    if actual is None:
        actual = "popover" if anchored or clear else "drawer" if card.get("Height") == "=Parent.Height" else "modal"
    expected = filter_policy.presentation(count, pattern or "modal")
    if count and actual != expected and (pattern or "popover" in (actual, expected)):
        choice = expected if pattern or expected == "popover" else "modal or drawer"
        rep.warn(line, f"'{name}': {count} filter fields in this menu require a {choice}, found {actual}")
    if actual == "popover":
        if not clear:
            rep.warn(line, f"'{name}': filter popovers need a transparent outside target in every state")
        if (anchor not in index or anchor + "Card" not in kids or not anchored
                or "Parent.Width" not in card.get("Width", "") or "Parent.Height" not in card.get("Height", "")
                or card.get("LayoutOverflowY") != "=LayoutOverflow.Scroll"):
            rep.warn(line, f"'{name}': anchor the popover to {anchor}, cap it to the viewport and allow scrolling")
    elif card:
        if clear or anchored or card.get("LayoutOverflowY") != "=LayoutOverflow.Scroll":
            rep.warn(line, f"'{name}': use a scrollable {actual} with a dimmed backdrop")
    if key not in ("Period", "Filters"):
        return
    mode = re.search(r'(\w+)\s*=\s*"' + key + '"', props.get("Visible", ""))
    actions = {}
    for part in ("Apply", "Reset"):
        control = "btn" + prefix + part + key
        actions[part] = index.get(control, ({},))[0].get("OnSelect", "").lstrip("= ")
        if not actions[part] or (mode and not _dismisses(actions[part], mode[1], ('""', 'Blank()'))):
            rep.warn(line, f"'{name}': {part} must be available and dismiss its own panel")
    # When both groups share a record, each update must retain the other group's values.
    other = "Filters" if key == "Period" else "Period"
    sibling = index.get("btn" + prefix + "Apply" + other, ({},))[0].get("OnSelect", "")
    def update(action):
        match = re.search(r"\bSet\(\s*(\w+)\s*,\s*(?=\{)", action, re.I)
        if not match:
            return None, {}
        return match[1], parse_record(action, match.end())[0]
    variable, fields = update(sibling)
    if variable:
        preserve = {k for k, v in fields.items() if isinstance(v, str) and ".Selected." in v}
        for part, action in actions.items():
            dest, record = update(action)
            clear_all = re.search(r"\bSet\(\s*" + re.escape(variable) + r"\s*,\s*Blank\(\)\s*\)", action, re.I)
            if clear_all or (dest == variable and any(record.get(k) != f"{variable}.{k}" for k in preserve)):
                rep.warn(line, f"'{name}': {part} must preserve the other filter group's fields")
    month = "drp" + prefix + "Mes"
    if key != "Period" or month not in index:
        return
    dropdown = index[month][0]
    items = dropdown.get("Items", "")
    if not items.startswith("=[") or dropdown.get("ItemDisplayText", "=ThisItem.Value") != "=ThisItem.Value":
        return  # Connected sources and localized tables can render custom display fields.
    labels = re.findall(r'"([^"]*)"', items)
    spanish_months = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
    if [v.casefold() for v in labels[-12:]] != spanish_months:
        rep.warn(line, f"'{month}': display all twelve Spanish month names instead of numeric IDs")
    elif "Switch(" in dropdown.get("Default", "") or "Switch(" + month + ".Selected.Value" in actions["Apply"]:
        summary = index.get("lbl" + prefix + "FilterSummary", ({},))[0].get("Text", "")
        for i, label in enumerate(labels[-12:], 1):
            pair = f'"{i}","{label}"'
            reverse = f'"{label}","{i}"'
            if (pair not in re.sub(r"\s", "", dropdown.get("Default", ""))
                    or reverse not in re.sub(r"\s", "", actions["Apply"])
                    or (summary and pair not in re.sub(r"\s", "", summary))):
                rep.warn(line, f"'{month}': month code {i} must round-trip through default, apply and summary")
                break


def _check_profile(name, index, rep):
    """Check paired account and menu adapters without matching unrelated account controls."""
    prefix = name[3:-len("AccountHit")]
    _, _, kids, line = index[name]
    if "btn" + prefix + "ProfileOpen" not in kids:
        return
    def prop(kind, suffix, key):
        return index.get(kind + prefix + suffix, ({},))[0].get(key, "")
    if (not prop("lbl", "Account", "Text") or not prop("lbl", "AccountRole", "Text")
            or "UpDown" not in prop("img", "Chevron", "Image")):
        rep.warn(line, f"'{name}': include the signed-in name, role and double chevron")
    if (not prop("lbl", "MeName", "Text") or not prop("lbl", "MeMail", "Text")
            or not all(prop("btn", suffix, "OnSelect") for suffix in ("UmLight", "UmDark", "Exit"))):
        rep.warn(line, f"'{name}': pair profile_trigger with profile_menu including both themes and exit")


def _own_limit(props, most=400):
    """True when a control caps its own width in px, whatever its container measures."""
    if props.get("AlignInContainer") == "=AlignInContainer.Stretch" or props.get("FillPortions", "=0") != "=0":
        return False
    width = props.get("Width", "")
    parts = _first_call(width, "Min") or [width.lstrip("= ")]
    return any(part.strip().isdigit() and int(part) <= most for part in parts)


def check_screen_contract(root, types, rep):
    """Check reusable change rows and common drifts from the approved app surface."""
    index = _control_index(root)
    project = Path(rep.path).parent.parent
    compared, agreed = project / "design" / "variations.html", None
    panels, pattern = _filter_layout(index, types)
    for name, (props, variant, kids, line) in index.items():
        kind = types.get(name)
        if name in panels:
            _check_filter_panel(name, index, rep, panels[name], pattern)
        if kind == "GroupContainer" and name.endswith("AccountHit"):
            _check_profile(name, index, rep)
        if kind == "GroupContainer" and re.search(r"Release\d+$", name):
            for k in kids:
                if k in index and re.search(r"ReleaseBody\d+$", k):
                    body = index[k][0]
                    if (body.get("AutoHeight") != "=true" or body.get("Wrap") == "=false"
                            or k + ".Height" not in props.get("Height", "")
                            or props.get("LayoutGap", "=0") in ("=0", "=1", "=2")):
                        rep.warn(line, f"'{name}': let the wrapped release body determine the row height and spacing")
        if kind == "Gallery" and name.endswith("Queue") and props.get("ShowScrollbar") == "=false":
            rep.warn(line, f"'{name}': expose the scrollbar so users can reach the last ticket")
        if kind == "GroupContainer" and name.endswith("TopBar"):
            clear = {"=varTheme.Color.Transparent", "=Color.Transparent", "=RGBA(0,0,0,0)"}
            for link in kids:
                if link not in index:
                    continue
                frame, _, layers, at = index[link]
                for target in layers:
                    if types.get(target) != "Classic/Button":
                        continue
                    bp = index[target][0]
                    if not (bp.get("OnSelect") == "=false" or re.search(r"(Tab|Admin|NavLink)(Mini)?$", target)):
                        continue
                    base = frame.get("Fill", "=Color.Transparent").replace(" ", "")
                    tint = r"RGBA\(\d+,\d+,\d+,0\.\d+\)"   # one tint, or one per mode when the primary color differs
                    selected = bool(re.fullmatch(rf"=(?:{tint}|If\(\w*DarkMode,{tint},{tint}\))", base))
                    if ((base not in clear and not selected) or
                            bp.get("Fill", "=Color.Transparent").replace(" ", "") not in clear or
                            any(x.get("BorderThickness", "=0") != "=0" for x in (frame, bp))
                            or any(k.endswith(("Indicator", "IconFill")) for k in layers)):
                        rep.warn(at, f"'{link}': use flat navigation without solid fills, outlines or underlines")
                    hover = bp.get("HoverFill", "").replace(" ", "")
                    if not hover or hover in clear or hover == bp.get("PressedFill", "").replace(" ", ""):
                        rep.warn(at, f"'{link}': distinguish navigation hover and pressed states")
                    if bp.get("OnSelect") == "=false" and not selected:
                        rep.warn(at, f"'{link}': mark the current destination with a stronger primary tint")
        if kind == "GroupContainer" and name.endswith("Tools"):
            title = name[:-len("Tools")] + "TitleRow"
            if title in index and any(k.endswith("SearchRow") for k in kids):
                if props.get("PaddingRight", "=0") != index[title][0].get("PaddingRight", "=0"):
                    rep.warn(line, f"'{name}': align the last filter with the title action's right edge")
            if any(k.endswith("SearchRow") for k in kids[:-1]):
                rep.warn(line, f"'{name}': place the count before the trailing search and filters")
        if kind == "GroupContainer" and name.endswith("SearchRow") and len(kids) >= 2:
            gap = props.get("LayoutGap", "=0").lstrip("=")
            adjacent = (variant != "ManualLayout"
                        and props.get("LayoutJustifyContent") == "=LayoutJustifyContent.End"
                        and gap.isdigit() and 4 <= int(gap) <= 12
                        and all(index[k][0].get("FillPortions", "=0") == "=0" for k in kids if k in index))
            if not adjacent:
                rep.warn(line, f"'{name}': group the field and filters in trailing AutoLayout with search_toolbar")
            if variant == "AutoLayout":
                actions = index[kids[-1]][0] if kids[-1] in index else {}
                if (props.get("AlignInContainer") != "=AlignInContainer.Stretch"
                        or props.get("FillPortions", "=0") == "=0"
                        or props.get("Width", "").lower().startswith("=min(")
                        or actions.get("PaddingRight", "=0") != "=0"
                        or actions.get("LayoutJustifyContent") != "=LayoutJustifyContent.End"):
                    rep.warn(line, f"'{name}': stretch the toolbar to the content edge and bound only its children")
        if kind == "Classic/Button" and (name.endswith("ReturnInbox") or
                                         props.get("Text", "").lower() == '="volver a la bandeja"'):
            plate = index.get("con" + name[3:] + "IconFill", ({},))[0]
            image = index.get("img" + name[3:], ({},))[0]
            if any(x.get("Fill") == "=varTheme.Color.Primary.Base" for x in (plate, props)):
                rep.warn(line, f"'{name}': use secondary navigation so the review action remains primary")
            if not image.get("Image") or image.get("Visible") == "=false":
                rep.warn(line, f"'{name}': include a visible back arrow with return_button")
        if kind == "GroupContainer" and any(
                types.get(k) == "Classic/TextInput" and index[k][0].get("HintText", "").lower().startswith(('="buscar', '="search'))
                for k in kids):
            if variant == "ManualLayout":
                for k in kids:
                    if types.get(k) != "Classic/TextInput":
                        continue
                    field = index[k][0]
                    x, y = (field.get(axis, "=0").lstrip("=") for axis in ("X", "Y"))
                    inset = re.fullmatch(r"=Parent.Width\s*-\s*(\d+)", field.get("Width", ""))
                    if (x.isdigit() and (int(x) < 2 or (inset and int(inset[1])-int(x) < 2))
                            or y.isdigit() and int(y) < 2):
                        rep.warn(line, f"'{name}': leave at least 2 px around search for keyboard focus")
            width = props.get("Width", "").lower().replace(" ", "")
            if all(_own_limit(index[k][0]) for k in kids if types.get(k) == "Classic/TextInput"):
                continue  # a wide column may hold a search that caps itself
            if (props.get("AlignInContainer") == "=AlignInContainer.Stretch"
                    or props.get("FillPortions") == "=1" or width in ("=parent.width", "=app.width")
                    or (width.lstrip("=").isdigit() and int(width[1:]) > 400)):
                rep.warn(line, f"'{name}': unbounded search. Use bounded_search with a 340–360 px desktop limit")
        if kind == "GroupContainer" and name.endswith(("SaveRow", "FormActions")):
            if kids and props.get("Fill") != "=varTheme.Color.Soft":
                rep.warn(line, f"'{name}': use a Soft form footer behind the secondary action")
            if (props.get("LayoutJustifyContent") != "=LayoutJustifyContent.End" or
                    any(index[k][0].get("FillPortions") == "=1" for k in kids if k in index)):
                rep.warn(line, f"'{name}': use form_actions for trailing, content-sized save and cancel buttons")
        if kind == "Classic/Button" and name.endswith("ProfileOpen"):
            if any(props.get("Radius" + corner, "=0") == "=0"
                   for corner in ("TopLeft", "TopRight", "BottomLeft", "BottomRight")):
                rep.warn(line, f"'{name}': use profile_trigger with a rounded focus and pressed target")
        if kind == "Gallery" and name.endswith("Queue") and not re.search(
                r"(App|Parent)\.Height|FillPortions", props.get("Height", ""), re.I
        ) and props.get("FillPortions") != "=1":
            rep.warn(line, f"'{name}': size the queue to the available viewport height and enable scrolling")
        if types.get(name) == "Gallery" and any(
                "thisitem.cambios" in index[k][0].get("Text", "").lower() for k in kids if k in index):
            # Studio compressed the absolute Y of the texts in a variable-height version gallery on paste: dates
            # and changes overlapped (Studio 2026-12-21). Versions are auto-layout rows.
            rep.error(line, f"'{name}': a gallery of versions overlaps in Studio. Use the WhatsNew component "
                            "(auto-layout rows, versions=) or app_kit.release_history")
        if not name.endswith(("Page", "Root")) or types.get(name) != "GroupContainer":
            continue
        left, right = [re.sub(r"\s+", "", props.get(k, "")).lower() for k in ("PaddingLeft", "PaddingRight")]
        if left == right and re.search(r"\((parent|app)\.width-\d{3,4}\)/2", left):
            rep.warn(line, f"'{name}': fixed desktop page cap. Use adaptive gutters for the workspace "
                           "and constrain only reading sections")
    screens = body_get(root, "Screens")
    if not isinstance(screens, yaml.MappingNode) or not compared.is_file():
        return
    for screen, body in screens.value:
        if not re.search("Welcome|Bienvenida", screen.value, re.I):
            continue
        for _, name, kind, props, _, _, key in _controls(body_get(body, "Children"), screen.value):
            if kind not in ("ModernDropdown", "ModernCombobox", "Classic/DropDown", "Classic/ComboBox"):
                continue
            label = props.get("AccessibleLabel", (0, ""))[1].strip('= "').lower()
            if label not in ("cuenta de ejemplo", "usuario de prueba", "simular rol", "demo account"):
                continue
            if agreed is None:
                agreed = "\n".join(f.read_text(encoding="utf-8", errors="replace").lower()
                                   for f in (compared, project / "docs" / "decisions.md") if f.is_file())
            if label not in agreed:
                rep.warn(line_of(key), f"'{name}': demo selector missing from the approved welcome. "
                                       "Use User() with local sample roles, or record in docs/decisions.md that the user approved it")


def _modal_state(visible):
    """Recognize the kit's Boolean, selected-record and explicit text-mode gates."""
    var = r"([A-Za-z_]\w*)"
    if re.fullmatch(var, visible):
        return visible, ("false",)
    selected = re.fullmatch(r"!\s*IsBlank\s*\(\s*" + var + r"\s*\)", visible, re.I)
    if selected:
        return selected[1], ("Blank()",)
    mode = var + r'\s*=\s*"(?:[^"]|"")+"'
    if re.fullmatch(mode + r'(?:\s*\|\|\s*\1\s*=\s*"(?:[^"]|"")+")*', visible):
        return re.match(var, visible)[1], ('""', 'Blank()')
    return None


def _dismisses(action, variable, reset):
    """Require an unconditional reset. A later write can reopen the layer."""
    last = None
    for statement in _split_args(action, separator=";"):
        if not re.search(r"\bSet\s*\(\s*" + re.escape(variable) + r"\s*,", _code_only(statement), re.I):
            continue
        call = re.fullmatch(r"Set\s*\((.*)\)", statement, re.I | re.S)
        args = _split_args(call[1]) if call else []
        last = None
        if len(args) == 2 and args[0] == variable:
            last = re.sub(r"\s+", "", args[1]).lower() if '"' not in args[1] else args[1]
    return last in [value.lower() for value in reset]


def check_modal_layers(root, types, rep):
    """Check full-screen kit layers, excluding ordinary row hit targets."""
    index = _control_index(root)

    def covers(props):
        return props.get("Width") == "=Parent.Width" and props.get("Height") == "=Parent.Height"

    for name, (props, variant, kids, line) in index.items():
        if variant != "ManualLayout" or not covers(props):
            continue
        scrims = [k for k in kids if k in index and types.get(k) == "Classic/Button" and covers(index[k][0])]
        if not scrims and not re.search(r"(Layer|Modal|Overlay|Dialog)$", name, re.I):
            continue
        visible = _strip_comments(props.get("Visible", "")).lstrip("= ").strip()
        if not visible or visible.lower() == "true":
            rep.warn(line, f"'{name}': modal layer always visible; bind Visible to its open state")
        if re.fullmatch(r'(?:Coalesce\s*\(\s*\w+\s*,\s*""\s*\)|\w+)\s*<>\s*""', visible, re.I):
            rep.warn(line, f"'{name}': modal Visible accepts any nonempty mode; use explicit allowed modes "
                           "or a Boolean open flag and verify dismissal in Studio Play")
        if not scrims or scrims[0] != kids[0]:
            rep.warn(line, f"'{name}': place a full-size Classic/Button first behind the modal card")
        state = _modal_state(visible)
        if state is None and filter_policy.PANEL.fullmatch(name):
            guarded = re.search(r'&&\s*\((\w+\s*=\s*"(?:Period|Filters)")\)\s*$', visible)
            if guarded:
                state = _modal_state(guarded[1])
        pending = kids.copy()
        seen = set()
        while pending:
            key = pending.pop()
            if key in seen or key not in index:
                continue
            seen.add(key)
            values, _, children, at = index[key]
            pending.extend(children)
            if types.get(key) not in ("Classic/Button", "Button", "Classic/Icon"):
                continue
            labels = {values.get(p, "").strip().lower() for p in ("Text", "Tooltip", "AccessibleLabel")}
            if key not in scrims and not labels.intersection({'="cerrar"', '="cancelar"', '="close"',
                                                             '="cancel"', '="×"', '="x"'}) and not key.endswith(("Cancel", "Close")):
                continue
            action = _strip_comments(values.get("OnSelect", "")).lstrip("= ").strip()
            if action.lower() in ("", "false", "true", "blank()") or values.get("DisplayMode") == "=DisplayMode.Disabled":
                rep.warn(at, f"'{name}.{key}': missing or inactive modal close action")
            elif state and not _dismisses(action, *state):
                rep.warn(at, f"'{name}.{key}': cannot verify modal dismissal; directly reset {state[0]} "
                             f"to {' or '.join(state[1])} in OnSelect and test in Studio Play")


def _static_height(name, index, rep, seen=()):
    """Largest height a control can take when it is made of numbers, other controls' heights, If, Max and Min;
    None when it depends on anything else (data, screen size)."""
    import ast as _ast
    if name not in index or name in seen:
        return None
    formula = index[name][0].get("Height", "")
    literal = rep.number(formula)
    if literal is not None:
        return literal
    expr = formula.lstrip("=").strip()
    if not expr or '"' in expr or "{" in expr:
        return None
    try:
        tree = _ast.parse(expr, mode="eval").body
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None

    def ev(n):
        if isinstance(n, _ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, _ast.BinOp) and isinstance(n.op, (_ast.Add, _ast.Sub, _ast.Mult, _ast.Div)):
            a, b = ev(n.left), ev(n.right)
            if a is None or b is None:
                return None
            if isinstance(n.op, _ast.Sub) and not isinstance(n.right, _ast.Constant):
                return None   # a subtracted height is not an upper bound
            return {_ast.Add: a + b, _ast.Sub: a - b, _ast.Mult: a * b,
                    _ast.Div: a / b if b else None}[type(n.op)]
        if isinstance(n, _ast.UnaryOp) and isinstance(n.op, _ast.USub):
            v = ev(n.operand)
            return None if v is None else -v
        if isinstance(n, _ast.Attribute) and n.attr == "Height" and isinstance(n.value, _ast.Name):
            return _static_height(n.value.id, index, rep, seen + (name,))
        if isinstance(n, _ast.Call) and isinstance(n.func, _ast.Name):
            args = [ev(a) for a in n.args]
            if n.func.id == "If" and len(n.args) == 3 and args[1] is not None and args[2] is not None:
                return max(args[1], args[2])
            if n.func.id in ("Max", "Min") and args and None not in args:
                return max(args) if n.func.id == "Max" else min(args)
        return None

    try:
        return ev(tree)
    except RecursionError:
        return None


def check_children_fit(root, rep):
    """A child taller than the room its auto-layout row gives it is cut at the bottom (Studio
    2026-12-18: a 68 px row held two 72 px fields and every dropdown lost its bottom border)."""
    index = _control_index(root)
    for name, (values, variant, kids, line) in index.items():
        if variant not in AUTOLAYOUT_VARIANTS or values.get("LayoutDirection") != "=LayoutDirection.Horizontal":
            continue
        height = rep.number(values.get("Height", ""))
        if height is None:
            continue
        pads = sum(rep.number(values.get(k, "=0")) or 0 for k in ("PaddingTop", "PaddingBottom"))
        for kid in kids:
            h = _static_height(kid, index, rep)
            if h is not None and h > height - pads + 0.5:
                rep.error(index[kid][3], f"'{kid}': is {h:g} px tall and its row '{name}' gives it {height - pads:g} "
                                         f"(Height {height:g} minus padding); Studio cuts its bottom. Take the row's "
                                         "height from its children (pa_build fit / fit_expr)")


def check_row_alignment(root, rep):
    """A container in a horizontal row stretches to the row height unless it sets AlignInContainer itself, even when
    the row centers its items: its content then sits at the top (Studio 2026-12-21; references/layout.md). Empty spacers are skipped."""
    index, types = _control_index(root), control_types(root)
    for name, (values, variant, kids, _line) in index.items():
        if (variant not in AUTOLAYOUT_VARIANTS or values.get("LayoutDirection") != "=LayoutDirection.Horizontal"
                or values.get("LayoutAlignItems") != "=LayoutAlignItems.Center"):
            continue
        sizes = [_static_height(name, index, rep),
                 *(rep.number(values.get(k, "=0")) for k in ("PaddingTop", "PaddingBottom"))]
        if None in sizes:
            continue
        inner = sizes[0] - sizes[1] - sizes[2]
        for kid in kids:
            own, _layout, content, line = index[kid]
            if not content or types.get(kid) != "GroupContainer" or own.get("AlignInContainer") not in (
                    None, "=AlignInContainer.SetByContainer"):
                continue
            if (own.get("LayoutDirection") == "=LayoutDirection.Vertical"
                    and own.get("LayoutJustifyContent") == "=LayoutJustifyContent.Center"):
                continue
            height = rep.number(own.get("Height"))
            if height is not None and inner - height >= 4:
                rep.warn(line, f"'{kid}' is {height:g} px tall but stretches to the {inner:g} px of its row '{name}', so "
                               "its content sits at the top; set AlignInContainer: =AlignInContainer.Center on "
                               f"'{kid}' (app_kit.child(node, fp, \"Center\"))")


def check_switching_row(root, rep):
    """A container of literal Width that stretches in a row whose LayoutDirection is a formula loaded 0 px wide, so the
    save button of two forms was invisible (Studio 2026-12-22; references/layout.md)."""
    index, types = _control_index(root), control_types(root)
    for name, (values, variant, kids, _line) in index.items():
        if variant not in AUTOLAYOUT_VARIANTS or "If(" not in values.get("LayoutDirection", ""):
            continue
        for kid in kids:
            own, line = index[kid][0], index[kid][3]
            if (types.get(kid) == "GroupContainer" and own.get("FillPortions") == "=0"
                    and re.fullmatch(r"=\d+(\.\d+)?", own.get("Width", ""))
                    and own.get("AlignInContainer") in (None, "=AlignInContainer.SetByContainer",
                                                        "=AlignInContainer.Stretch")):
                rep.warn(line, f"'{kid}' has a fixed Width and stretches in '{name}', whose LayoutDirection is a "
                               "formula; Studio can load it 0 px wide, so it is invisible. Set AlignInContainer to "
                               "Start, Center or End on it (app_kit.child(node, fp, \"End\"))")


def check_print(root, rep):
    """Print() prints the whole open screen, buttons included, at the size of the window (Studio 2026-12-31). A screen that
    calls it is made for that: it takes the size of a sheet and hides its buttons while Printing is true."""
    def formulas(body):
        props = body_get(body, "Properties")
        yield from ((key.value, value) for key, value in (props.value if isinstance(props, yaml.MappingNode) else ()) if isinstance(value, yaml.ScalarNode))
        children = body_get(body, "Children")
        for item in children.value if isinstance(children, yaml.SequenceNode) else ():
            if isinstance(item, yaml.MappingNode) and item.value:
                yield from formulas(item.value[0][1])

    screens = body_get(root, "Screens")
    for key, body in screens.value if isinstance(screens, yaml.MappingNode) else ():
        own = list(formulas(body))
        calls = [value for _, value in own if re.search(r"(?<![\w.])Print\(\s*\)", _code_only(value.value))]
        if not calls:
            continue
        waits = rf"(?:\b{re.escape(key.value)}|\bParent|\bSelf)\.Printing\b"
        size = [body_value(body_get(body, "Properties"), side) or "" for side in ("Width", "Height")]
        lacks = [text for text, missing in (
            ("Width and Height of the sheet", not all(re.search(waits, value) for value in size)),
            ("buttons hidden", not any(name == "Visible" and re.search(waits, value.value) for name, value in own))) if missing]
        if lacks:
            rep.warn(calls[0].start_mark.line + 1, f"'{key.value}' calls Print() and is not prepared for it: missing {' and '.join(lacks)} "
                     f"while {key.value}.Printing is true. Print from a screen of its own: app_kit.print_sheet (references/print-pdf.md)")


def check_scroll_end(root, rep):
    """The end of a scrolling page keeps no bottom padding in Studio: the last section touched the bottom of every
    page while PaddingBottom was 32 (Studio 2026-12-18). A page that fills the screen and scrolls ends
    with a spacer instead (pa_build.scroll_end). Containers sized to their content are not checked."""
    for name, (values, variant, kids, line) in _control_index(root).items():
        fills = values.get("Height") == "=Parent.Height" or values.get("FillPortions", "=0") not in ("=0", "=0.0")
        if variant in AUTOLAYOUT_VARIANTS and values.get("LayoutOverflowY") == "=LayoutOverflow.Scroll" and fills \
                and (rep.number(values.get("PaddingBottom", "=0")) or 0) > 2 and len(kids) > 1:
            rep.warn(line, f"'{name}': scrolls and relies on PaddingBottom for the space after its last child; "
                           "Studio drops it at the end of the scroll. Set PaddingBottom to 0 and end with a spacer of "
                           "that height")


def _svg_markup(text, start):
    """The SVG that starts at text[start] as the image will draw it: doubled quotes undone and every value a formula
    concatenates in (" & expr & ") replaced by 0. None when the markup does not close inside the formula."""
    out, i, n = [], start, len(text)
    while i < n:
        if text.startswith("</svg>", i):
            return "".join(out) + "</svg>"
        c = text[i]
        if c != '"':
            out.append(c)
            i += 1
            continue
        if text.startswith('""', i):
            out.append('"')
            i += 2
            continue
        # the string ends: skip the formula up to the next ' & "' at depth 0
        i, depth = i + 1, 0
        while i < n:
            c = text[i]
            if c == '"':
                end = text.find('"', i + 1)
                while end != -1 and text.startswith('""', end):
                    end = text.find('"', end + 2)
                if end == -1:
                    return None
                i = end + 1
                continue
            if c in "([{":
                depth += 1
            elif c in ")]}":
                depth -= 1
                if depth < 0:
                    return None
            elif c == "&" and depth == 0:
                m = re.compile(r'&\s*"').match(text, i)
                if m:
                    out.append("0")
                    i = m.end()
                    break
            i += 1
        else:
            return None
    return None


def check_library_icons(text, rep):
    """Every icon comes from the Lucide library (icons.py) or is the native icon of a Power Apps control. An
    icon-sized SVG (square viewBox of 32 units or less) whose shapes are not a library icon was drawn by hand."""
    for m in re.finditer(r"<svg\b", text):
        markup = _svg_markup(text, m.start())
        if not markup or not icon_library.is_icon_svg(markup) or icon_library.match(markup):
            continue
        rep.error(text.count("\n", 0, m.start()) + 1,
                  "an icon SVG is not a Lucide library icon (drawn by hand). Take it from the icon library: "
                  "python3 library/icons/icons.py search <word>, then icons.svg(name) or app_kit.lucide_icon(name); "
                  "or use the native Icon property of a Power Apps control")


PROFILE_PHOTO = re.compile(r"User\(\)\.Image|pravatar\.cc|\bModernAvatar(?:Group)?@")


def _owner_at(lines, row):
    """Name of the control, or of the screen, whose properties hold lines[row]. Works on fragments: None when no
    header encloses the line."""
    indent = len(lines[row]) - len(lines[row].lstrip())
    in_properties = False
    for line in reversed(lines[:row]):
        depth = len(line) - len(line.lstrip())
        if not line.strip() or depth >= indent:
            continue
        indent = depth
        header = re.match(r"\s*(- )?([A-Za-z_]\w*):\s*(?:#.*)?$", line)
        if header and (header[1] or in_properties):
            return header[2]
        in_properties = bool(header) and header[2] == "Properties"
    return None


def check_profile_photos(text, rep):
    """People are shown as initials in their own color (app_kit.avatar), never as photos: ModernAvatar shows the
    profile picture and ignored Fill in Studio (Studio 2026-12-21). One warning per kind of match."""
    lines, kinds = text.split("\n"), {}
    for m in PROFILE_PHOTO.finditer(text):
        kinds.setdefault(m[0], []).append(text.count("\n", 0, m.start()))
    for kind, rows in kinds.items():
        names = list(dict.fromkeys(filter(None, (_owner_at(lines, row) for row in rows))))
        where = ": " + ", ".join(names[:5]) if names else ""
        if len(names) > 5:
            where += f" and {len(names) - 5} more"
        rep.warn(rows[0] + 1,
                 f"'{kind}' shows a profile photo ({len(rows)}){where}; show people as initials with their stored color "
                 "(app_kit.avatar(name, name_fx, size, text, color_fx), Color column from app_kit.random_avatar_color)")


LOOK_TOKENS = {
    "Fill": "varTheme.Color.Surface, Soft, Primary.Base or another varTheme.Color fill",
    "Color": "varTheme.Color.Ink, Text2, Muted, White or varTheme.Text.<Style>.Color",
    "BorderColor": "varTheme.Color.Border, BorderStrong or Primary.Edge",
}
RADIUS_TOKENS = {6: "varTheme.Radius.S", 8: "varTheme.Radius.M", 12: "varTheme.Radius.L"}
LITERAL_HEX = re.compile(r'"(#(?:[0-9A-Fa-f]{3,4}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8}))"')
LITERAL_RGBA = re.compile(r"\bRGBA\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*,([^()]*)\)")
# A color kept with the person, or one picked from a list by the person's name (app_kit.avatar).
PERSON_COLOR = re.compile(r"\bCoalesce\(\s*(?!varTheme\b)[\w.]*Color\s*,|\bIndex\(\s*\[")


def _without_person_colors(formula):
    """Drop each ColorValue(...) that reads a person's color: its literals are data or a fallback, not a look."""
    out, start = [], 0
    for m in re.finditer(r"\bColorValue\(", formula):
        if m.start() < start:
            continue
        depth, quote, end = 1, False, m.end()
        while end < len(formula) and depth:
            c = formula[end]
            quote ^= c == '"'
            depth += 0 if quote else (c == "(") - (c == ")")
            end += 1
        if PERSON_COLOR.search(formula, m.end(), end):
            out.append(formula[start:m.start()])
            start = end
    return "".join(out) + formula[start:]


def _literal_color(formula, scrim):
    """The first literal color of a formula that is a look, or None. Transparent colors are allowed, and so is a dark
    translucent one when the control is a scrim."""
    formula = _without_person_colors(_strip_comments(formula))
    for m in LITERAL_RGBA.finditer(formula):
        alpha = _literal("=" + m[4].strip().rstrip("%"), {})
        if alpha == 0 or (scrim and alpha is not None and alpha < 1 and max(map(float, m.group(1, 2, 3))) <= 40):
            continue
        return m[0]
    found = LITERAL_HEX.search(formula)
    return found and found[1]


def _literal_radii(formula):
    """Theme-sized radii written as numbers: =8, or a branch of If(..., 8, 12)."""
    expr = _strip_comments(formula).strip().removeprefix("=").strip()
    if expr.startswith("If(") and expr.endswith(")"):
        return {r for arg in _split_args(expr[3:-1]) for r in _literal_radii(arg)}
    value = _literal("=" + expr, {})
    return {int(value)} if value in RADIUS_TOKENS else set()


def check_template_looks(index, rep):
    """A screen template takes its look from varTheme, so that every app keeps its own style. Only controls marked
    with "template" in the components manifest are checked: custom screens of the same app may differ."""
    for name, (values, _variant, _children, line) in index.items():
        template = rep.templates.get(name)
        if not template and name.startswith("con") and name.endswith("IconFill"):
            # pa_build draws the fill of a button with an icon as a layer that the manifest does not list.
            template = rep.templates.get("btn" + name[3:-len("IconFill")])
        if not template:
            continue
        width, height = (re.sub(r"\s", "", values.get(k) or "") for k in ("Width", "Height"))
        scrim = width in ("=Parent.Width", "=App.Width") and height in ("=Parent.Height", "=App.Height")
        for prop, tokens in LOOK_TOKENS.items():
            literal = _literal_color(values.get(prop) or "", scrim and prop == "Fill")
            if literal:
                rep.warn(line, f"'{name}' (template '{template}') has the literal {literal} in {prop}; "
                               f"use {tokens} so the app's theme applies")
        sizes = [n for n in (rep.number(values.get("Width")), rep.number(values.get("Height"))) if n is not None]
        radii = {r for prop, value in values.items() if "Radius" in prop for r in _literal_radii(value)
                 if not sizes or 2 * r < min(sizes)}  # half the size is a pill or a circle
        if radii:
            rep.warn(line, f"'{name}' (template '{template}') has a literal radius of "
                           f"{', '.join(map(str, sorted(radii)))}; use "
                           f"{', '.join(RADIUS_TOKENS[r] for r in sorted(radii))} so the app's theme applies")


def _svg_motion(formula):
    """What an SVG written in a formula cannot do inside an Image control, and what its animation lacks."""
    if "<svg" not in formula.lower():
        return
    if re.search(r"<script\b|\son(?:load|click|begin|mouse\w+)\s*=", formula, re.I):
        yield "an image never runs the script of its SVG; use a formula, or CSS @keyframes to move it"
    if re.search(r":hover\b", formula):
        yield "an image does not feel the pointer: :hover inside its SVG never applies; put a button over it"
    if re.search(r"<image\b[^>]*href=['\"]+https?:|@import\b|url\(\s*['\"]*https?:", formula, re.I):
        yield "an image does not load outside files: the picture or the font of its SVG stays empty"
    if re.search(r"<animate(?:Transform|Motion)?\b|<set\b", formula, re.I):
        yield "SMIL animation; write it with the CSS of library/components/motion.py, which has the still drawing and the reduced motion rule"
    if "@keyframes" in formula:
        if "prefers-reduced-motion" not in formula:
            yield "the animation ignores who asked for less motion; use library/components/motion.py"
        if re.search(r"animation[^;}]*\binfinite\b", formula):
            yield "an animation without end; for a wait use the Spinner of the library (app_kit.spinner)"


def check_svgs_and_icons(text, rep):
    """Every SVG written as a literal must be well-formed XML: Studio shows nothing for a broken one. Every
    varIcons.Key a control reads must be defined in the icon sets this file loads (an icon added to a control but
    not to the sets shows nothing either)."""
    import xml.etree.ElementTree as ET
    for m in re.finditer(r"<svg[\s\S]*?</svg>", text):
        svg = m.group(0)
        if re.search(r'"\s*&\s*\w|\w\s*&\s*"', svg):
            continue  # built from data with & (a color or a value): checked when the formula runs
        svg = svg.replace('""', '"')
        try:
            ET.fromstring(svg)
        except ET.ParseError as e:
            rep.error(text.count("\n", 0, m.start()) + 1, f"an SVG is not well-formed XML ({e}); Studio shows no image")
    defined = set(rep.tokens.get("varIcons", {})) | set(re.findall(r"\b(\w+):\s*\"data:image/svg\+xml", text))
    if not defined:
        return
    for m in re.finditer(r"\bvarIcons\.(\w+)", text):
        if m.group(1) not in defined:
            rep.error(text.count("\n", 0, m.start()) + 1, f"'varIcons.{m.group(1)}' is not in the icon sets this "
                                                          "file loads; the image stays empty. Add it to the icon set")
            defined.add(m.group(1))  # once per key


def check_cross_size(root, rep):
    """A child aligned Start, Center or End is not stretched across its parent: it needs its own size on that axis.
    Without Width in a column, Studio gives it a default width and it does not line up with its stretched siblings
    (the name field of a form was narrower than the dropdown row under it, 2026-12-19)."""
    index = _control_index(root)
    for name, (values, variant, kids, line) in index.items():
        direction = values.get("LayoutDirection")
        if variant not in AUTOLAYOUT_VARIANTS or direction not in ("=LayoutDirection.Vertical",
                                                                   "=LayoutDirection.Horizontal"):
            continue
        cross = "Width" if direction.endswith("Vertical") else "Height"
        for kid in kids:
            kv, _, _, kline = index.get(kid, ({}, None, [], 0))
            align = kv.get("AlignInContainer", "")
            sized = cross in kv or (cross == "Height" and kv.get("AutoHeight") == "=true")
            if align.split(".")[-1] in ("Start", "Center", "End") and not sized:
                rep.warn(kline, f"'{kid}': is aligned {align.split('.')[-1]} in '{name}' and has no {cross}; Studio "
                                f"gives it a default {cross.lower()}, so it does not line up with its siblings. Use "
                                f"AlignInContainer.Stretch, or give it a {cross}")


def check_navigation(root, rep):
    """The welcome greets and starts the app; the menu lives inside, on the screens (house rule)."""
    screens = body_get(root, "Screens")
    if not isinstance(screens, yaml.MappingNode):
        return
    reached, lines = {}, {}      # screen -> the screens with a control that opens it
    for screen, body in screens.value:
        name = re.sub(r"^scr\d+", "scr", screen.value)
        lines[name] = line_of(screen)
        if name.endswith("WelcomeSetup"):
            continue
        ways, first = {}, None
        for _, control, _, props, _, _, key in _controls(body_get(body, "Children"), screen.value):
            action = _code_only(props.get("OnSelect", (0, ""))[1])
            targets = {re.sub(r"^scr\d+", "scr", t) for t in re.findall(r"\bNavigate\s*\(\s*'?(\w+)", action)} - {name}
            for target in targets:
                reached.setdefault(target, set()).add(name)
            if targets:
                ways[control] = targets
                first = first or line_of(key)
                if "ThisItem" in action:
                    ways[control + " (rows)"] = targets
        if re.search("Welcome|Bienvenida", name) and len(ways) > 1:
            rep.warn(first, f"'{screen.value}' works as a menu ({', '.join(ways)}): the welcome has one button that starts "
                            "the app; move the destinations to the navigation of the screens")
    entry = {n for n in lines if re.search("Welcome|Bienvenida", n)}
    inside = [n for n in lines if n not in entry]
    for name in inside if len(inside) > 1 else ():
        if reached.get(name) and reached[name] <= entry:
            rep.warn(lines[name], f"'{name}' opens only from the welcome: once inside nobody can reach it. Add it to the "
                                  "navigation of the other screens")


MODAL_MAX = 640        # px, the same number as DIALOG_W and DIALOG_H in library/components/app_kit.py


def _first_call(formula, function):
    """The arguments of formula when it is one call to function; None when it is anything else."""
    call = re.fullmatch(r"=\s*" + function + r"\s*\((.*)\)\s*", formula, re.S)
    return [part.strip() for part in _split_args(call[1])] if call else None


def check_modal_size(root, rep):
    """A dialog as tall as the monitor is hard to read: it needs a maximum in px and its fields scroll (user rule,
    2026-12-21). Capped only at Parent.Height it took 1135 px on a tall screen."""
    for name, (props, variant, _, line) in _control_index(root).items():
        height = _first_call(props.get("Height", ""), "Min")
        if variant != "AutoLayout" or not height or "Self.Height" not in props.get("Y", ""):
            continue
        screen = [part for part in height if re.fullmatch(r"(?:Parent|App)\.Height\s*-\s*\d+", part)]
        fixed = [part for part in height if re.fullmatch(r"\d+", part)
                 or re.fullmatch(r"If\s*\(.*,\s*\d+\s*\)", part, re.S) and "App.Width" in part and ".Visible" not in part]
        if screen and not fixed:
            rep.warn(line, f"'{name}': the dialog grows as tall as the screen; add a maximum, Min(<content>, {MODAL_MAX}, "
                           f"{screen[0]}), and let its fields scroll")
        width = [int(part) for part in _first_call(props.get("Width", ""), "Min") or () if part.isdigit()]
        if width and min(width) > MODAL_MAX:
            rep.review("UX", f"dialog wider than {MODAL_MAX} px: keep it only for a table or a preview", name)


def check_fluid_inputs(root, rep):
    """Studio drew the search input at the LayoutMinWidth of its container, 240 of 400 px, with the left border cut and a
    gap before the next tool (Studio 2026-12-21)."""
    index = _control_index(root)
    for name, (props, variant, kids, line) in index.items():
        least = rep.number(props.get("LayoutMinWidth", "")) or 0
        if variant != "ManualLayout" or least <= 0 or rep.number(props.get("Width", "")) is not None:
            continue
        for kid in kids:
            if kid in index and re.fullmatch(r"=\s*Parent\.Width(\s*-\s*\d+)?", index[kid][0].get("Width", "")):
                rep.warn(line, f"'{name}': LayoutMinWidth {least:g} with a Width formula, and '{kid}' follows Parent.Width; "
                               "Studio can draw it at the minimum, cut and apart from its neighbor. Set LayoutMinWidth: =0 "
                               "and give both a fixed width while the row is horizontal")
                break


def check_nested_galleries(root, types, rep):
    """Studio does not grow the rows of a flexible-height gallery around a gallery inside them: it drew the accounts of
    TableGrouped on top of their group (2026-12-21)."""
    index = _control_index(root)
    for name, (_, variant, kids, line) in index.items():
        if types.get(name) != "Gallery" or variant != "VariableHeight":
            continue
        pending = list(kids)
        while pending:
            kid = pending.pop()
            if types.get(kid) == "Gallery":
                rep.warn(line, f"'{name}': its rows do not grow around the gallery '{kid}', so Studio overlaps them. Use one "
                               "flat Vertical gallery with a row per group and a row per record (TableGrouped)")
                break
            pending += index[kid][2] if kid in index else []


def check_table_finish(index, types, rep):
    """What made a data table look like a toy beside its reference (2026-12-22): rows of one line 52 px tall or
    more, and several bold columns per row. A table is a gallery with four texts or more placed in columns."""
    for name, (values, _, kids, line) in index.items():
        row = rep.number(values.get("TemplateSize"))
        if types.get(name) != "Gallery" or row is None or rep.number(values.get("WrapCount")) not in (None, 1):
            continue
        texts = [index[k][0] for k in kids if types.get(k) in ("ModernText", "Text") and k in index and not k.startswith("ava")]
        columns = {re.sub(r"\s", "", t.get("X") or "") for t in texts}
        if len(columns) < 4:
            continue
        # A text in the lower half is a second line; a Y that changes with the width may be one.
        tops = [rep.number(t.get("Y")) for t in texts]
        if row > 48 and all(top is not None and top < row / 2 for top in tops):
            rep.warn(line, f"'{name}': rows of one line are {row:g} px tall; a data table reads as professional at 40 to 44 px "
                           "(references/ux-principles.md, Professional finish)")
        bold = [t for t in texts if re.fullmatch(r"=\s*(FontWeight\.(Semibold|Bold)|varTheme\.Text\.(Label|Title|Heading|Subheading)\.Weight)",
                                                 t.get("FontWeight") or "")]
        if len(bold) > 1:
            rep.warn(line, f"'{name}': {len(bold)} columns are bold in every row; keep the data in regular weight and at most one "
                           "column bold (references/ux-principles.md, Professional finish)")


def check_toggle_text(root, types, rep):
    """Without Size, Studio writes the text of a toggle larger than the other fields (Studio 2026-12-21). Its state is Value:
    Checked belongs to the modern controls, and reading it saves blank without a warning."""
    controls = _control_index(root)
    classic = {name for name, kind in types.items() if kind in ("Classic/Toggle", "Classic/CheckBox")}
    for name, (props, _, _, line) in controls.items():
        for prop, formula in props.items():
            for read in re.finditer(r"\b(\w+)\.Checked\b", _code_only(str(formula))):
                if read[1] in classic:
                    rep.error(line, f"'{name}'.{prop}: '{read[1]}' is a classic control and has no Checked; read {read[1]}.Value")
        if types.get(name) == "Classic/Toggle" and "Size" not in props \
                and props.get("ShowLabel", "=true").replace(" ", "").lower() != "=false":
            rep.warn(line, f"'{name}': the text of the toggle has no Size and Studio draws it larger than the other fields; "
                           "set Size as in the inputs, or ShowLabel: =false beside a visible label")


MODAL_FIELDS = 14      # the same number as library/templates/tpl_entity.py
FIELD_INPUTS = {"Classic/TextInput", "Classic/Toggle", "Classic/ComboBox", "Classic/DatePicker", "Classic/DropDown",
                "Classic/Radio", "Classic/Slider", "Classic/CheckBox", "ModernTextInput", "ModernCombobox",
                "ModernDropdown", "ModernDatePicker", "ModernCheckbox", "ModernRadio", "ModernSlider", "ModernNumberInput",
                "ModernToggle", "RichTextEditor"}
WIDE_CONTENT = {"Gallery", "ModernCardGallery", "ModernDataGrid", "Table", "Form", "FormViewer", "BarChart", "LineChart",
                "PieChart", "PDFViewer", "HtmlViewer"}      # content that needs the width of a screen
RECORD_SCREEN = re.compile(r"(Form|Formulario|Detail|Detalle|Edit|Editar|New|Nuev[oa])$")


def check_sparse_screens(root, rep):
    """A short record on a screen of its own leaves it almost empty: a dialog over the list is the default (user rule,
    2026-12-21). The user may want the screen, so this is a review and never a warning."""
    screens = body_get(root, "Screens")
    if not isinstance(screens, yaml.MappingNode) or len(screens.value) < 2:
        return
    for screen, body in screens.value:
        if not RECORD_SCREEN.search(screen.value):
            continue
        top, content = body_get(body, "Children"), []
        for item in top.value if isinstance(top, yaml.SequenceNode) else ():
            # The layers (menus, questions) are the children that hide by themselves.
            name = item.value[0][1] if isinstance(item, yaml.MappingNode) and item.value else None
            if name is not None and body_get(body_get(name, "Properties"), "Visible") is None:
                content.append(item)
        kinds = [ctype for _, _, ctype, *_ in _controls(yaml.SequenceNode(top.tag, content), screen.value)] if content else []
        if WIDE_CONTENT & set(kinds):
            continue
        inputs = sum(k in FIELD_INPUTS for k in kinds)
        texts = sum(k in ("ModernText", "Label") for k in kinds)
        # A read-only value takes two texts, its label and itself; the heading and the states take about ten.
        if 0 < inputs <= MODAL_FIELDS or not inputs and 0 < texts <= 2 * MODAL_FIELDS + 10:
            rep.review("UX", f"a screen for {MODAL_FIELDS} fields or fewer: open it in a modal over the list, unless the "
                             "user asked for a screen", screen.value)


def check_bottom_space(root, rep):
    """Nothing touches the bottom edge: an auto-layout with space at the top (8 px or more) and 2 px or less at the
    bottom leaves its last child (or a stretched background) on the bottom edge (Studio 2026-12-18). A scrolling page may
    keep PaddingBottom at 2 or less when it ends with an always-visible pa_build.scroll_end spacer."""
    index = _control_index(root)
    for name, (values, variant, kids, line) in index.items():
        if variant not in AUTOLAYOUT_VARIANTS or not kids:
            continue
        top, bottom = rep.number(values.get("PaddingTop", "=0")), rep.number(values.get("PaddingBottom", "=0"))
        if top is None or bottom is None or top < 8 or bottom > 2:
            continue
        last = index.get(kids[-1], ({}, None, [], 0))[0]
        spacer = last.get("Fill", "").replace(" ", "") == "=RGBA(0,0,0,0)" and last.get("Visible", "=true") == "=true"
        if values.get("LayoutOverflowY") == "=LayoutOverflow.Scroll" and spacer:
            continue
        rep.warn(line, f"'{name}': PaddingBottom {bottom:g} with PaddingTop {top:g}; its last child touches "
                       "the bottom edge. Give the bottom the same space as the top, or end a scrolling page with an "
                       "always-visible pa_build.scroll_end spacer")


def check_auto_height_dependencies(name, body, rep):
    """Flag an AutoLayout sized from its own dynamic containers."""
    height = body_get(body_get(body, "Properties"), "Height")
    if not isinstance(height, yaml.ScalarNode):
        return
    formula = re.sub(r'"(?:[^"]|"")*"', '""', _strip_comments(height.value))
    refs = {m.group(1).casefold() for m in re.finditer(
        r"(?<![\w.])'?([a-z_]\w*)'?\s*\.\s*Height\b", formula, re.I)}
    refs.difference_update({"self", "parent"})
    if not refs:
        return

    risky = []
    pending = [body_get(body, "Children")]
    while pending:
        children = pending.pop()
        if not isinstance(children, yaml.SequenceNode):
            continue
        for item in children.value:
            if not isinstance(item, yaml.MappingNode) or not item.value:
                continue
            key, child = item.value[0]
            pending.append(body_get(child, "Children"))
            if not isinstance(key.value, str) or key.value.casefold() not in refs:
                continue
            if not (body_value(child, "Control") or "").startswith("GroupContainer@"):
                continue
            props = body_get(child, "Properties")
            visible = body_value(props, "Visible") or "=true"
            portions = body_value(props, "FillPortions") or "=0"
            if (rep.number(body_value(props, "Height")) is None or rep.number(portions) != 0
                    or visible.strip().lower() != "=true"):
                risky.append(key.value + ".Height")
    if risky:
        rep.warn(line_of(height), f"'{name}': AutoLayout Height depends on nested containers "
                 f"({', '.join(risky)}). The section may collapse. Choose an independent height "
                 "per breakpoint and allow parent scrolling (references/layout.md, Responsive)")


BRAND = re.compile(r"logo(?!ut)|brand", re.I)


def check_brand_targets(root, rep):
    """The brand block (logo, app title, subtitle) in a top bar, nav bar or sidebar is decorative by default
    (Studio 2026-12-21: a transparent button over the logo and title opened the welcome screen,
    so the block showed a hover and a keyboard stop the user did not ask for). An action there needs
    pa_build.brand_action(node, reason) after the user asks for it, such as a workspace switcher."""

    def items(seq):
        if isinstance(seq, yaml.SequenceNode):
            for item in seq.value:
                if isinstance(item, yaml.MappingNode) and item.value:
                    yield item.value[0]

    def is_logo(key, body):
        control = body_value(body, "Control") or ""
        image = body_value(body_get(body, "Properties"), "Image") or ""
        return control.startswith("Image@") and bool(BRAND.search(key.value) or BRAND.search(image))

    def holds_logo(key, body):
        return is_logo(key, body) or any(holds_logo(k, b) for k, b in items(body_get(body, "Children")))

    def has_action(body):
        return action(body) or any(has_action(b) for _, b in items(body_get(body, "Children")))

    def brand_only(key, body):
        # The brand group itself: a logo with no actions inside (a drawer or page that also holds a logo is not).
        return holds_logo(key, body) and not has_action(body)

    def action(body):
        value = (body_value(body_get(body, "Properties"), "OnSelect") or "").strip()
        return value not in ("", "=", "=false", "=Blank()")

    def overlay(body):
        props = body_get(body, "Properties")
        text = (body_value(props, "Text") or '=""').replace(" ", "")
        color = (body_value(props, "Color") or "").replace(" ", "")
        hidden = text in ('=""', "=") or color == "=Color.Transparent" or re.fullmatch(r"=RGBA\([^)]*,0\)", color)
        return bool(hidden) and "Parent.Width" in (body_value(props, "Width") or "")

    def walk(node):
        if isinstance(node, yaml.MappingNode):
            for k, v in node.value:
                if k.value == "Children":
                    siblings = list(items(v))
                    still = [(key, body) for key, body in siblings if not action(body)]
                    # A brand group holds the logo, its title and subtitle and decorative icons, nothing else
                    # (a promo card or a drawer that also shows the logo is a different target).
                    logo = any(brand_only(key, body) for key, body in still) and all(
                        brand_only(key, body) or (body_value(body, "Control") or "").startswith(("ModernText@", "Text@", "Label@", "Classic/Label@", "Image@", "Classic/Icon@"))
                        for key, body in still)
                    for key, body in siblings:
                        if not action(body) or key.value in rep.brand_actions:
                            continue
                        if is_logo(key, body) or (logo and overlay(body)):
                            rep.error(line_of(key), f"'{key.value}': the brand block (logo, app title, subtitle) "
                                      "is decorative by default; remove this action, or mark it with "
                                      "pa_build.brand_action(node, reason) only when the user asked for it "
                                      "(references/ux-principles.md, section 3)")
                walk(v)
        elif isinstance(node, yaml.SequenceNode):
            for v in node.value:
                walk(v)

    walk(root)


def check_menu_opener(root, rep):
    """The button that shows a navigation menu sits where the menu opens (user review, 2026-12-29: with the side menu
    hidden, the title of the bar took the free width and pushed the button to the far right, away from its menu).
    A menu is a container on the left edge that shows with a variable and navigates; its button is any other that
    turns that variable on."""

    def items(body):
        children = body_get(body, "Children")
        for item in children.value if isinstance(children, yaml.SequenceNode) else ():
            if isinstance(item, yaml.MappingNode) and item.value:
                yield item.value[0]

    def value(body, name):
        return body_value(body_get(body, "Properties"), name) or ""

    def navigates(body):
        return "Navigate(" in value(body, "OnSelect") or any(navigates(child) for _, child in items(body))

    def on_the_left(body):
        x = rep.number(value(body, "X") or None)
        return x is not None and x <= 32 and value(body, "Width").replace(" ", "") not in ("", "=Parent.Width", "=App.Width")

    def menus(body, shown=""):
        """(condition that shows it, container) of every menu on the left edge; a layer passes its condition to its card."""
        for _, child in items(body):
            if not (body_value(child, "Control") or "").startswith("GroupContainer@"):
                continue
            seen = f"{shown} {value(child, 'Visible')}"
            if on_the_left(child) and re.search(r"\bvar\w+", seen) and navigates(child):
                yield seen, child
            else:
                yield from menus(child, seen)

    def pushed(body, index, siblings):
        """What sends this child of a horizontal row, or of a manual container, to the right."""
        child = siblings[index][1]
        if body_value(body, "Variant") == "ManualLayout":
            return "its X counts from the right edge" if re.match(r"=\(?\s*(Parent|App)\.Width\s*-(?!\s*Self\.Width\s*\)\s*/)", value(child, "X")) else ""
        if value(body, "LayoutDirection") != "=LayoutDirection.Horizontal":
            return ""
        justify = value(body, "LayoutJustifyContent")
        if justify.endswith(".End") or (index and justify.endswith(".SpaceBetween")):
            return f"LayoutJustifyContent is {justify.rsplit('.', 1)[-1]}"
        for key, before in siblings[:index]:
            if value(before, "FillPortions").replace(" ", "") not in ("", "=0"):
                return f"'{key.value}' takes the free width before it"
        return ""

    def openers(body, found, reason=""):
        siblings = list(items(body))
        for index, (key, child) in enumerate(siblings):
            if any(child is menu for _, menu in found):
                continue
            why = reason or pushed(body, index, siblings)
            for name, target in re.findall(r"\bSet\(\s*(var\w+)\s*,\s*(true|!\s*var\w+)\s*\)", value(child, "OnSelect")) if why else ():
                if target.lstrip("! ") in ("true", name) and any(re.search(rf"\b{name}\b", shown) for shown, _ in found):
                    rep.error(line_of(key), f"'{key.value}': opens the menu of the left edge from the right of its bar ({why}). "
                              "Put it first in the row, before the title (references/ux-principles.md, section 3)")
                    break
            openers(child, found, why)

    screens = body_get(root, "Screens")
    for body in [s for _, s in screens.value] if isinstance(screens, yaml.MappingNode) else [yaml.MappingNode("", [(yaml.ScalarNode("", "Children"), root)])]:
        found = list(menus(body))
        if found:
            openers(body, found)


def check_row_pills(body, rep):
    """A rounded badge can stretch to its row height even when the row centers its contents."""
    props = body_get(body, "Properties")
    if body_value(props, "LayoutDirection") != "=LayoutDirection.Horizontal":
        return
    children = body_get(body, "Children")
    if not isinstance(children, yaml.SequenceNode):
        return
    height = rep.number(body_value(props, "Height"))
    if height is not None:
        height -= sum(rep.number(body_value(props, k)) or 0 for k in ("PaddingTop", "PaddingBottom"))
    for item in children.value:
        if not isinstance(item, yaml.MappingNode) or not item.value:
            continue
        key, child = item.value[0]
        if not (body_value(child, "Control") or "").startswith("GroupContainer@"):
            continue
        badge = body_get(child, "Properties")
        h = rep.number(body_value(badge, "Height"))
        if not h or h <= 0 or (height is not None and height <= h):
            continue
        if not body_value(badge, "Fill") or body_value(badge, "Visible") == "=false":
            continue
        corners = ("TopLeft", "TopRight", "BottomLeft", "BottomRight")
        if any((rep.number(body_value(badge, "Radius" + corner)) or 0) < h / 2 for corner in corners):
            continue
        alignment = body_value(badge, "AlignInContainer")
        if alignment in (None, "=AlignInContainer.Stretch", "=AlignInContainer.SetByContainer"):
            rep.warn(line_of(key), f"'{key.value}': a {h:g} px pill can stretch to the full row height. "
                     "Set AlignInContainer: =AlignInContainer.Center on the pill itself "
                     "(references/layout.md, Rules Studio enforces silently)")


def check_paste_geometry(key, ctl, values, edge, rep):
    """Geometry Studio gets wrong at paste time (Studio 2026-12-18, Spanish regional settings):
    - Gallery TemplateSize is read with the user's list separator: If(x, 56, 178) failed with "Comma" where
      "ParenClose" was expected, while the same commas worked in every other property. Comma-free formulas
      (galStats.Width / 4) came back from Studio unchanged.
    - A one-line ModernText shorter than 1.5 x its Size shows a small scrollbar (catalog note on ModernText). So does one
      that wraps and is a few pixels short of two lines: 38 for Size 13 (Studio 2026-12-31).
    - Width =Parent.Width inside a padded AutoLayout parent covers the padding: the selected menu row of the
      sidebar touched its right edge."""
    line = key.start_mark.line + 1
    template = values.get("TemplateSize")
    if (ctl.startswith("Gallery@") and template and "varTheme" not in template
            and "," in re.sub(r'"(?:[^"]|"")*"', '""', template)):
        rep.error(line, f"'{key.value}': TemplateSize must have no commas; Studio reads it with the user's list "
                        f"separator when the screen is pasted, so {template.strip()} fails where ';' separates "
                        "arguments. Use a number or comma-free arithmetic (galX.Width / 4); size a variable "
                        "layout with Height or Visible")
    if ctl.startswith("ModernText@") and (values.get("AutoHeight") or "").strip() != "=true":
        height, size = rep.number(values.get("Height")), rep.number(values.get("Size"))
        if height is not None and size is not None and height < 1.5 * size - 0.01:
            rep.warn(line, f"'{key.value}': Height {height:g} is below 1.5 x Size {size:g} ({1.5 * size:g} px), "
                           "so the text shows a scrollbar; make it taller or set AutoHeight")
        elif size and (values.get("Wrap") or "").strip() == "=true":
            # the height itself, or the ones an If chooses from
            branches = [height] if height is not None else [float(n) for n in re.findall(r",\s*(\d+(?:\.\d+)?)\s*(?=[,)])", values.get("Height") or "")]
            short = [n for n in branches if 1.7 <= n / (1.5 * size) < 2 - 0.001]
            if short:
                rep.warn(line, f"'{key.value}': Height {short[0]:g} is just below two lines of Size {size:g} ({3 * size:g} px), "
                               "so a text that wraps shows a scrollbar; make it taller or set AutoHeight")
    if edge is not None and edge[0] == "AutoLayout":
        _, pname, (top, right, bottom, left) = edge
        for prop, whole, pad in (("Width", "=Parent.Width", right + left), ("Height", "=Parent.Height", top + bottom)):
            if (values.get(prop) or "").replace(" ", "") == whole and pad > 0:
                rep.warn(line, f"'{key.value}': {prop} {whole} ignores the {pad:g} px of padding of '{pname}' and "
                               f"reaches its edge; subtract the padding ({prop}: =Parent.{prop} - {pad:g}). A gallery without "
                               f"{prop} does not stretch to its parent (Studio 2026-12-18)")


def check_gallery_over_drawing(seq, rep):
    """Buttons of a gallery over an SVG drawn by a formula (Studio 2026-12-25, charts):
    - With a fraction of a pixel per row, Studio moved the buttons away from the marks, more with each one.
    - A gallery at X 34, Y 20 whose size came from other controls did not fit while it was pasted: it stayed at 0, 0."""
    drawing = None
    for item in seq.value:
        if not isinstance(item, yaml.MappingNode) or not item.value or not isinstance(item.value[0][1], yaml.MappingNode):
            continue
        key, body = item.value[0]
        parts = {k.value: v for k, v in body.value}
        props = parts.get("Properties")
        values = {k.value: str(v.value) for k, v in props.value} if isinstance(props, yaml.MappingNode) else {}
        control = str(getattr(parts.get("Control"), "value", ""))
        if control.startswith("Image@") and "data:image/svg" in values.get("Image", "") and "Concat(" in values["Image"]:
            drawing = key.value
        if drawing is None or not control.startswith("Gallery@"):
            continue
        line = key.start_mark.line + 1
        if "/" in values.get("TemplateSize", ""):
            rep.warn(line, f"'{key.value}': its rows lie over the drawing '{drawing}' and TemplateSize divides, so a fraction of a "
                           "pixel moves them away from the marks. Work out a whole width in a hidden rectangle (RoundDown) and read "
                           "it in both (references/layout.md, Clickable rows and grouping)")
        for place, size in (("X", "Width"), ("Y", "Height")):
            formula = re.sub(r"\s+", "", values.get(size, ""))
            if ((rep.number(values.get(place)) or 0) > 0 and re.search(r"\b(?!Parent\.|Self\.)\w+\.(?:Width|Height)\b", formula)
                    and not formula.startswith(f"=Min(Parent.{size}-")):
                rep.warn(line, f"'{key.value}': {place} {values[place].lstrip('= ')} over the drawing '{drawing}' with a {size} read from other controls; "
                               f"when it does not fit while it is pasted, Studio moves it to {place} 0. Start with Min(Parent.{size} - "
                               f"{values[place].lstrip('= ')}, ...), or place the texts and the gallery in an AutoLayout")


def check_containment(root, rep):
    """Studio moves a child that passes its container's bottom back inside, so rows pile up (2026-12-15)."""

    def get(mapping_node, key):
        if isinstance(mapping_node, yaml.MappingNode):
            for k, v in mapping_node.value:
                if k.value == key:
                    return v
        return None

    def scalar(node):
        return node.value if isinstance(node, yaml.ScalarNode) else None

    def walk(seq, parent, parent_edge=None, galleries=0):
        if not isinstance(seq, yaml.SequenceNode):
            return
        # Inside a gallery that is already nested, a third gallery level is not allowed (Microsoft limit), so a few
        # repeated slots are the only way to draw the rows there (an access matrix, 2026-12-21).
        if galleries < 2:
            rep.run("Architecture", check_repeated_rows, seq, rep)
        check_text_spacing(seq, rep)
        check_hover_order(seq, rep)
        if parent_edge is not None and parent_edge[0] == "ManualLayout":
            check_gallery_over_drawing(seq, rep)
        for item in seq.value:
            if not isinstance(item, yaml.MappingNode) or not item.value:
                continue
            key, body = item.value[0]
            props = get(body, "Properties")
            values = {k.value: scalar(v) for k, v in props.value} if isinstance(props, yaml.MappingNode) else {}
            edge = parent_edge
            ctl = scalar(get(body, "Control")) or ""
            check_paste_geometry(key, ctl, values, edge, rep)
            # Every bordered control loses the side that touches its parent's edge: containers and classic controls,
            # and modern ones too (Studio 2026-12-18: a ModernDropdown lost its bottom border in a
            # 40 px row, and 1 px of padding still cut the right side of text inputs). Leave 2 px.
            def may_draw(key):
                # A literal above 0, or a formula (a border that appears when selected: If(on, 1, 0)).
                v = values.get(key)
                return v is not None and ((rep.number(v) or 0) > 0 or (rep.number(v) is None and v.strip() != "="))
            bordered = may_draw("BorderThickness") or (
                ctl.startswith(("ModernDropdown@", "ModernCombobox@", "ModernDatePicker@", "ModernTextInput@"))
                and values.get("BorderThickness") is None)
            def edge_issue(line, message):
                if bordered:
                    rep.warn(line, message)
                else:
                    rep.review("Accessibility", "focus-only border near edge: inspect clipping in Play", key.value)
            if edge is not None and (bordered or may_draw("FocusedBorderThickness")):
                kind, pname, pads = edge
                if kind == "AutoLayout" and min(pads) < 2:
                    edge_issue(key.start_mark.line + 1,
                             f"'{key.value}': has a border and its auto-layout parent '{pname}' has less than 2 px of padding on a side; Studio cuts the border where it touches the parent's edge. Give '{pname}' 2 px of padding on every side and add it to its height")
                elif kind == "Gallery":
                    # A gallery template clips its row: a pill at X 1 lost its left border (2026-12-18)
                    x, y = rep.number(values.get("X")), rep.number(values.get("Y"))
                    if (x is not None and x < 2) or (y is not None and y < 2):
                        edge_issue(key.start_mark.line + 1,
                                 f"'{key.value}': has a border less than 2 px from the left or top of the gallery row '{pname}'; Studio cuts the border on that edge. Move it 2 px inside and shrink it by 4")
                elif kind == "ManualLayout" and ctl.startswith(("GroupContainer@", "Classic/")):
                    # A fixed X/Y of 1 keeps the border (the library's ButtonWithIcon at X 1 showed it whole), and a
                    # modern input at 0,0 of a manual container kept it (2026-12-15); auto-layout splits widths into
                    # fractions and needs 2
                    x, y = rep.number(values.get("X")), rep.number(values.get("Y"))
                    if x == 0 or y == 0:
                        edge_issue(key.start_mark.line + 1,
                                 f"'{key.value}': has a border at X 0 or Y 0 of '{pname}'; Studio cuts the border on that edge. Move it 1-2 px inside")
            if parent is not None:
                y, h = rep.number(values.get("Y")), rep.number(values.get("Height"))
                if y is not None and h is not None and y + h > parent[1] + 0.5:
                    rep.error(key.start_mark.line + 1,
                              f"'{key.value}': Y {y:g} + Height {h:g} passes the bottom of '{parent[0]}' (Height {parent[1]:g}); Studio moves it back inside and it overlaps its siblings")
                size = rep.number(values.get("Size"))
                # At paste time OnVisible has not run, so a text sized by a token is blank and takes 32 px; Studio
                # then moves it up to fit (a subtitle at Y 30 in a 52 px header came back at Y 20, Studio 2026-12-15).
                if (y is not None and h is None and values.get("AutoHeight") == "=true"
                        and "varTheme" in str(values.get("Size")) and y + 32 > parent[1] + 0.5):
                    rep.warn(key.start_mark.line + 1,
                             f"'{key.value}': its Size is a token, blank when the screen is pasted, so Studio sizes it 32 px; Y {y:g} + 32 passes the bottom of '{parent[0]}' (Height {parent[1]:g}) and Studio moves it up onto the text above. Make '{parent[0]}' at least {y + 32:g} px tall (references/design-system.md, Paste time)")
                if y is not None and h is None and values.get("AutoHeight") == "=true" and size is not None:
                    pads = sum(rep.number(values.get(k)) or 0 for k in ("PaddingTop", "PaddingBottom"))
                    estimate = size * 1.3 + pads
                    if y + estimate > parent[1] + 0.5:
                        rep.warn(key.start_mark.line + 1,
                                 f"'{key.value}': one line of Size {size:g} at Y {y:g} needs about {estimate:.0f} px and passes the bottom of '{parent[0]}' (Height {parent[1]:g})")
            variant = scalar(get(body, "Variant"))
            if variant in AUTOLAYOUT_VARIANTS and ctl.startswith("GroupContainer@"):
                check_auto_height_dependencies(key.value, body, rep)
                check_row_pills(body, rep)
            height = rep.number(values.get("Height"))
            if (scalar(get(body, "Control")) or "").startswith("Gallery@"):
                height = rep.number(values.get("TemplateSize"))
                variant = "Gallery"
            def least(v):
                # A literal, or the floor of a Max(N, ...) formula (the setup guide centers its card that way)
                n = rep.number(v)
                if n is None and v:
                    m = re.match(r"\s*=?\s*Max\(\s*(\d+(?:\.\d+)?)\s*,", str(v))
                    n = float(m[1]) if m else None
                return n or 0
            pads = [least(values.get(k)) for k in ("PaddingTop", "PaddingRight", "PaddingBottom", "PaddingLeft")]
            edge = (variant, key.value, pads) if variant in ("AutoLayout", "ManualLayout", "Gallery") else None
            walk(get(body, "Children"),
                 (key.value, height) if variant in ("ManualLayout", "Gallery") and height is not None else None,
                 edge, galleries + (variant == "Gallery"))

    screens = get(root, "Screens")
    if isinstance(screens, yaml.MappingNode):
        for _, screen in screens.value:
            walk(get(screen, "Children"), None)
    else:
        walk(root, None)


def check_select_targets(text, types, catalog, rep):
    """Select(x) is a formula error when x has no OnSelect (seen in Studio 2026-12-15)."""
    if "Select(" not in text:
        return
    for i, line in enumerate(text.splitlines(), 1):
        for m in re.finditer(r"\bSelect\(\s*(\w+)\s*\)", line):
            ctype = types.get(m.group(1))
            entry = catalog.get(ctype) if ctype else None
            if entry is not None and "OnSelect" not in entry["properties"]:
                rep.error(i, f"Select({m.group(1)}): {ctype} has no OnSelect, so Studio shows a formula error")


def main(argv):
    parser = argparse.ArgumentParser(
        prog="validate.py", description=__doc__.strip().splitlines()[0],
        epilog="Prints `file:line: error|warning: message`; a finding repeated on several controls is one line that names them all. Exits 1 when any error is found, 2 on bad arguments.")
    parser.add_argument("--strict", action="store_true", help="also fail on warnings; use it before copying to Studio")
    parser.add_argument("--all", action="store_true", help="name every control of each review item, not only the first ones")
    parser.add_argument("--require-components", action="store_true",
                        help="also require the components manifest for a list-of-controls snippet (a Screens: app always needs it)")
    parser.add_argument("--source", choices=("sharepoint", "dataverse", "sql"),
                        help="warn on formulas that stop delegating once collections become lists or tables of this source")
    parser.add_argument("--sharepoint", action="store_true", help="the same as --source sharepoint")
    parser.add_argument("--lists", default="", metavar="COLS",
                        help="with --source: comma-separated collections that become lists or tables (default: every col* collection)")
    parser.add_argument("files", nargs="+", metavar="FILE", help="paste YAML: a list of controls or a Screens: block")
    args = parser.parse_args(argv)
    catalog, context = load_catalog()
    errors = warnings = 0
    projects = set()
    for path in args.files:
        source = args.source or ("sharepoint" if args.sharepoint else None)
        lists = [c.strip() for c in args.lists.split(",") if c.strip()]
        rep = validate(path, catalog, context, args.require_components, source, lists, grouped=True, every=args.all)
        project = project_tree.project_dir(path)
        if project not in projects or project is None:    # once per app, however many of its files are checked
            projects.add(project)
            findings = project_tree.check_file(path)
            if findings is not None:
                rep.run("Project", lambda: [rep.error(0, message) for message in findings])
        rep.summary()
        errors += rep.errors
        warnings += rep.warnings
    print(f"{errors} error(s), {warnings} warning(s)")
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
