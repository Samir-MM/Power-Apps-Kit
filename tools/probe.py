#!/usr/bin/env python3
"""Generate and compare Studio verification probes for Power Apps controls.

gen:  python3 tools/probe.py gen --mode A --out probe.yaml Type@ver[:Variant] ...
      Writes one control per argument with every input property from the
      appforge catalog set to a probe value. Mode A and B use different values
      so a property dropped in both runs has no detectable non-default value.
cmp:  python3 tools/probe.py cmp probe.yaml copied.yaml
      Compares what was pasted with what Studio copied back. A property that
      Studio dropped holds its default value; one that it rewrote is listed.
"""
import argparse
import json
import re
import sys
from pathlib import Path


import yaml

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "skills/powerapps-yaml/vendor/appforge/control-properties.yml"

SKIP_TYPES = {"Table", "Record", "Image", "Media", "Polymorphic", "OptionSetValue",
              "Date", "DateTime", "Time", "Hyperlink", "Currency"}
SKIP_PROPS = {"X", "Y", "Width", "Height"}


OVERRIDES = Path(__file__).resolve().parent / "evidence/type-overrides.yaml"


class Yaml12Loader(yaml.SafeLoader):
    """SafeLoader with YAML 1.2 booleans: only true/false, so enum members like Off stay text."""


Yaml12Loader.yaml_implicit_resolvers = {
    first: [(tag, rx) for tag, rx in resolvers if tag != "tag:yaml.org,2002:bool"]
    for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()}
Yaml12Loader.add_implicit_resolver(
    "tag:yaml.org,2002:bool", re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"), list("tTfF"))


def load12(text):
    return yaml.load(text, Loader=Yaml12Loader)


def load_catalog():
    cat = load12(CATALOG.read_text())
    extra = yaml.safe_load((Path(__file__).resolve().parent / "evidence/extra-controls.yaml").read_text())
    cat["enums"].update(extra["enums"])
    cat["controls"].update(extra["controls"])
    if OVERRIDES.exists():
        for ctype, props in (yaml.safe_load(OVERRIDES.read_text())["controls"] or {}).items():
            cat["controls"][ctype]["input_properties"].update(props)
    return cat


# Namespaces whose enums are only reachable by their full, quoted name in Power Fx.
QUOTED_ENUM_NAMESPACES = {"PowerAppsOneGrid"}


def fx_enum(name):
    """Power Fx spelling of a catalog enum name."""
    if "." not in name:
        return name
    if name.split(".")[0] in QUOTED_ENUM_NAMESPACES:
        return f"'{name}'"
    return name.split(".")[-1]


VISUAL_COLORS = {"Fill": "=RGBA(255, 235, 59, 1)", "Color": "=RGBA(25, 80, 220, 1)",
                 "BorderColor": "=RGBA(230, 0, 0, 1)"}
VISUAL_NUMBERS = {"BorderThickness": "=3", "Size": "=18"}


def visual_value(prop, ptype, enums):
    if prop in ("DisplayMode", "Visible"):
        return None
    if ptype == "Color":
        return VISUAL_COLORS.get(prop, "=RGBA(0, 160, 80, 1)")
    if ptype == "Number":
        if prop.startswith("Radius"):
            return "=12"
        if prop.startswith("Padding"):
            return "=10"
        return VISUAL_NUMBERS.get(prop)
    if ptype == "Text" and prop in ("Text", "Placeholder", "Label", "HintText"):
        return '="Probe V"'
    if ptype.startswith("@enum:") and prop == "BorderStyle":
        return "=BorderStyle.Solid"
    return None


def probe_value(prop, ptype, mode, enums):
    if mode == "V":
        return visual_value(prop, ptype, enums)
    a = mode == "A"
    if ptype == "Number":
        return "=7" if a else "=11"
    if ptype == "Text":
        if prop in ("ContentLanguage", "Language"):
            return '="es-ES"' if a else '="en-US"'
        return '="probe A"' if a else '="probe B"'
    if ptype == "Boolean":
        return "=true" if a else "=false"
    if ptype == "Color":
        return "=RGBA(255, 0, 0, 1)" if a else "=RGBA(0, 128, 0, 1)"
    if ptype.startswith("@text:"):
        values = ptype[len("@text:"):].split("|")
        return '="%s"' % (values[0] if a else values[-1])
    if ptype.startswith("@column:"):
        return None
    if ptype == "Event":
        return '=Notify("probe")'
    if ptype.startswith("@enum:"):
        key = ptype[len("@enum:"):]
        values = enums.get(key)
        if not values:
            return None
        return enum_formula(key, values[0] if a else values[-1])
    return None


# Controls whose node needs a `Layout` key next to `Variant` (Studio error PA1011 without it).
NODE_LAYOUT = {"Form": "Vertical", "FormViewer": "Vertical"}


def input_props(entry, variant):
    """Base input properties plus those of the given variant."""
    props = dict(entry.get("input_properties", {}))
    props.update((entry.get("variant_input_properties") or {}).get(variant or "", {}))
    return props


def enum_formula(key, value):
    value = str(value)
    if not (value[0].isalpha() or value[0] == "_") or not value.replace("_", "").isalnum():
        value = f"'{value}'"
    return f"={fx_enum(key)}.{value}"


def gen_enums(args):
    """One copy per middle enum index, so every enum value is pasted once."""
    cat = load_catalog()
    enums, controls = cat["enums"], cat["controls"]
    out = []
    for spec in args.controls:
        variant = None
        if ":" in spec:
            spec, variant = spec.split(":", 1)
        ctype = spec.split("@")[0]
        eprops = {p: t[len("@enum:"):] for p, t in input_props(controls[ctype], variant).items()
                  if t.startswith("@enum:") and enums.get(t[len("@enum:"):]) and p not in args.exclude}
        longest = max((len(enums[k]) for k in eprops.values()), default=0)
        for k in range(1, longest - 1):
            props = {"X": "=40", "Y": "=40"}
            for prop, key in sorted(eprops.items()):
                values = enums[key]
                if k < len(values) - 1:
                    props[prop] = enum_formula(key, values[k])
            node = {"Control": spec}
            if variant:
                node["Variant"] = variant
            if ctype in NODE_LAYOUT:
                node["Layout"] = NODE_LAYOUT[ctype]
            node["Properties"] = props
            out.append({f"prb{ctype.replace('/', '')}{variant or ''}E{k}": node})
    Path(args.out).write_text(yaml.safe_dump(out, sort_keys=False, allow_unicode=True, width=1000))
    print(f"wrote {len(out)} controls to {args.out}")


def gen(args):
    cat = load_catalog()
    enums, controls = cat["enums"], cat["controls"]
    out, skipped = [], {}
    for i, spec in enumerate(args.controls):
        variant = None
        if ":" in spec:
            spec, variant = spec.split(":", 1)
        ctype = spec.split("@")[0]
        entry = controls.get(ctype)
        if entry is None:
            sys.exit(f"not in catalog: {ctype}")
        props = {"X": f"={40 + (i % 4) * 340}", "Y": f"={40 + (i // 4) * 170}",
                 "Width": "=320", "Height": "=150"}
        for prop, ptype in sorted(input_props(entry, variant).items()):
            if prop in SKIP_PROPS or prop in args.exclude:
                continue
            value = probe_value(prop, ptype, args.mode, enums)
            if value is None:
                if args.mode == "V":
                    continue
                skipped.setdefault(ctype, []).append(f"{prop}:{ptype}")
                continue
            props[prop] = value
        node = {"Control": spec}
        if variant:
            node["Variant"] = variant
        if ctype in NODE_LAYOUT:
            node["Layout"] = NODE_LAYOUT[ctype]
        node["Properties"] = props
        out.append({f"prb{ctype.replace('/', '')}{variant or ''}{args.mode}": node})
    Path(args.out).write_text(yaml.safe_dump(out, sort_keys=False, allow_unicode=True, width=1000))
    if skipped:
        Path(args.out + ".skipped.json").write_text(json.dumps(skipped, indent=1))
    print(f"wrote {len(out)} controls to {args.out}")


def flat(doc):
    result = {}
    for item in doc or []:
        for name, node in item.items():
            result[name] = (node.get("Control"), node.get("Properties", {}) or {})
    return result


def cmp(args):
    sent = flat(yaml.safe_load(Path(args.sent).read_text()))
    back = flat(yaml.safe_load(Path(args.back).read_text()))
    report = {}
    for name, (ctype, props) in sent.items():
        if name not in back:
            report[name] = {"missing": True}
            continue
        bprops = back[name][1]
        dropped = sorted(p for p in props if p not in bprops)
        changed = {p: [props[p], bprops[p]] for p in props
                   if p in bprops and str(bprops[p]) != str(props[p])}
        added = {p: bprops[p] for p in bprops if p not in props}
        report[name] = {"control": back[name][0], "kept": len(props) - len(dropped),
                        "dropped": dropped, "changed": changed, "added": added}
    print(json.dumps(report, indent=1, ensure_ascii=False))


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gen")
    g.add_argument("--mode", choices=["A", "B", "V"], default="A")
    g.add_argument("--out", required=True)
    g.add_argument("--exclude", type=lambda v: v.split(","), default=[])
    g.add_argument("controls", nargs="+")
    e = sub.add_parser("enums")
    e.add_argument("--out", required=True)
    e.add_argument("--exclude", type=lambda v: v.split(","), default=[])
    e.add_argument("controls", nargs="+")
    c = sub.add_parser("cmp")
    c.add_argument("sent")
    c.add_argument("back")
    args = p.parse_args()
    {"gen": gen, "enums": gen_enums, "cmp": cmp}[args.cmd](args)


if __name__ == "__main__":
    main()
