#!/usr/bin/env python3
"""Check Power Apps paste YAML against the verified catalog before pasting it in Studio.

Usage: python3 validate.py FILE [FILE ...]

Accepts both paste formats: a list of controls, or a `Screens:` block.
Prints `file:line: error|warning: message` and exits 1 when any error is found.
Errors are things Studio rejects or shows as a red X; warnings break house rules
(layout rules, naming) that Studio accepts.
Needs PyYAML (pip install pyyaml).
"""
import json
import re
import sys
from pathlib import Path

import yaml

CATALOG = Path(__file__).resolve().parent.parent / "catalog"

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
    def __init__(self, path):
        self.path, self.errors, self.warnings = path, 0, 0

    def error(self, line, msg):
        self.errors += 1
        print(f"{self.path}:{line}: error: {msg}")

    def warn(self, line, msg):
        self.warnings += 1
        print(f"{self.path}:{line}: warning: {msg}")


def load_catalog():
    controls = {}
    for f in CATALOG.glob("*.json"):
        if f.stem in ("index", "context"):
            continue
        doc = json.loads(f.read_text())
        controls[doc["control"]] = doc
    context = json.loads((CATALOG / "context.json").read_text())
    return controls, context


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


def check_raw_lines(text, rep):
    """One-line formulas that YAML misreads: ': ' breaks parsing, ' #' starts a comment."""
    for i, line in enumerate(text.splitlines(), 1):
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


def check_house_rules(name, ctype, variant, props, parent_kind, fields, rep, key_node):
    line = line_of(key_node)
    if ctype == "GroupContainer":
        missing = [p for p in ("RadiusTopLeft", "RadiusTopRight", "RadiusBottomLeft", "RadiusBottomRight", "DropShadow") if p not in props]
        if missing:
            rep.warn(line, f"'{name}': containers should set {', '.join(missing)} (Studio's defaults add rounding and a shadow)")
        if parent_kind == "auto" and not {"LayoutMinHeight", "LayoutMinWidth"} <= props.keys():
            rep.warn(line, f"'{name}': a container inside an auto-layout container needs LayoutMinHeight: =0 and LayoutMinWidth: =0")
    if ctype == "ModernText" and "Height" in props and props.get("AutoHeight") is not None and props["AutoHeight"].value.strip() == "=true":
        rep.warn(line, f"'{name}': AutoHeight=true ignores Height; remove Height")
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


def validate(path, catalog, context):
    rep = Report(path)
    text = Path(path).read_text(encoding="utf-8")
    check_raw_lines(text, rep)
    try:
        root = yaml.compose(text, Loader=yaml.SafeLoader)
    except yaml.YAMLError as err:
        mark = getattr(err, "problem_mark", None)
        rep.error(mark.line + 1 if mark else 0, f"YAML does not parse: {getattr(err, 'problem', err)}")
        return rep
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
    return rep


def main(argv):
    if not argv:
        print(__doc__.strip())
        return 2
    catalog, context = load_catalog()
    errors = warnings = 0
    for path in argv:
        rep = validate(path, catalog, context)
        errors += rep.errors
        warnings += rep.warnings
    print(f"{errors} error(s), {warnings} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
