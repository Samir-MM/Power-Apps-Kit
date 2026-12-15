#!/usr/bin/env python3
"""Build skills/powerapps-yaml/catalog/<Control>.json from Studio evidence.

Evidence lives in scripts/evidence/:
  <batch><mode>.sent.yaml / <batch><mode>.back.yaml  probe pasted / copied back
  manifest.yaml                                      per-control facts and notes
A property counts as verified when its control's probe pasted with zero
formula errors, or when the manifest lists the error it produced.
Defaults: a value Studio dropped on copy-back equals the property's default.
"""
import json
import re
from pathlib import Path

import yaml

from probe import Yaml12Loader, fx_enum

SKILLS = Path(__file__).resolve().parents[2]
EVIDENCE = Path(__file__).resolve().parent / "evidence"
VENDOR = SKILLS / "powerapps-yaml/vendor/appforge/control-properties.yml"
OUT = SKILLS / "powerapps-yaml/catalog"
PROBE_NAME = re.compile(r"^prb(?P<type>.+?)(?P<mode>[ABV]|E\d+)$")


class UniqueKeyLoader(Yaml12Loader):
    """SafeLoader that rejects duplicate mapping keys, as Studio does (PA1001)."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in seen:
                raise ValueError(f"duplicate key {key!r} at line {key_node.start_mark.line + 1}")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def load(path):
    try:
        return yaml.load(path.read_text(), Loader=UniqueKeyLoader) or []
    except ValueError as err:
        raise SystemExit(f"{path.name}: {err}")


def nodes(doc, recursive=False):
    if isinstance(doc, dict):  # a `Screens:` document: walk each screen's children
        for screen in (doc.get("Screens") or {}).values():
            yield from nodes((screen or {}).get("Children") or [], recursive)
        return
    for item in doc:
        for name, node in item.items():
            yield name, node
            if recursive:
                yield from nodes(node.get("Children") or [], recursive=True)


def collect_examples(ok_batches):
    """Properties used by non-probe controls in batches that pasted with no errors."""
    used = {}
    for batch in ok_batches:
        for name, node in nodes(load(EVIDENCE / f"{batch}.sent.yaml"), recursive=True):
            ctype = node["Control"].split("@")[0]
            used.setdefault(ctype, set()).update((node.get("Properties") or {}).keys())
    return used


def collect_probes(ok_batches):
    """Return {control_type: {mode: (sent_props, back_props or None)}}.

    A batch listed in ok_batches pasted with zero errors; without a copy-back
    file its controls count as pasted but give no default information."""
    result = {}
    for sent_file in sorted(EVIDENCE.glob("*.sent.yaml")):
        batch = sent_file.name.split(".")[0]
        back_file = sent_file.with_name(sent_file.name.replace(".sent.", ".back."))
        if back_file.exists():
            back = {n: (b.get("Properties") or {}) for n, b in nodes(load(back_file))}
        elif batch in ok_batches:
            back = {n: dict(node.get("Properties") or {}) for n, node in nodes(load(sent_file))}
        else:
            back = {}
        for name, node in nodes(load(sent_file)):
            m = PROBE_NAME.match(name)
            if not m:
                continue
            ctype = node["Control"].split("@")[0]
            key = f'{m["mode"][0]}|{node.get("Variant", "")}|{m["mode"]}'
            result.setdefault(ctype, {})[key] = (node.get("Properties") or {}, back.get(name))
    return result


def main():
    vendor = load(VENDOR)
    enums, vcontrols = vendor["enums"], vendor["controls"]
    extra = load(EVIDENCE / "extra-controls.yaml")
    enums.update(extra["enums"])
    vcontrols.update(extra["controls"])
    overrides = load(EVIDENCE / "type-overrides.yaml")["controls"]
    for ctype, props in overrides.items():
        vcontrols[ctype]["input_properties"].update(props)
    manifest = load(EVIDENCE / "manifest.yaml")
    probes = collect_probes(manifest.get("ok_batches", []))
    examples = collect_examples(manifest.get("ok_batches", []))
    OUT.mkdir(parents=True, exist_ok=True)
    index = []
    for ctype, facts in sorted(manifest["controls"].items()):
        ventry = vcontrols.get(ctype, {})
        vprops = dict(ventry.get("input_properties", {}))
        variant_only = {}
        for variant, extra_props in (ventry.get("variant_input_properties") or {}).items():
            for prop, ptype in extra_props.items():
                vprops.setdefault(prop, ptype)
                variant_only.setdefault(prop, []).append(variant)
        runs = probes.get(ctype, {})
        errors = facts.get("errors", {}) or {}
        props = {}
        for prop, ptype in sorted({**vprops, **(facts.get("extra_properties") or {})}.items()):
            entry = {"type": ptype.replace("@enum:", "enum:")}
            if ptype.startswith("@text:"):
                entry = {"type": "Text", "values": ptype[len("@text:"):].split("|")}
            elif ptype.startswith("@column:"):
                entry = {"type": "ColumnName", "default": '="%s"' % ptype[len("@column:"):],
                         "verified": True, "verified_by": "insert"}
            if ptype.startswith("@enum:"):
                key = ptype[len("@enum:"):]
                entry["enum"] = fx_enum(key)
                entry["values"] = enums.get(key, [])
            pasted = [m for m, (sent, back) in runs.items() if prop in sent and back is not None]
            if pasted or prop in examples.get(ctype, ()):
                entry["verified"] = prop not in errors
            if "enum" in entry:
                tested = {sent[prop].split(".", 1)[1].strip("'") for sent, back in runs.values()
                          if back is not None and prop in sent}
                entry["values_verified"] = [v for v in entry["values"] if str(v) in tested]
            for key, (sent, back) in runs.items():
                if key[0] in "AB" and back is not None and prop in sent and prop not in back:
                    entry["default"] = sent[prop]
            if prop in variant_only and prop not in ventry.get("input_properties", {}):
                entry["variants"] = sorted(variant_only[prop])
            if prop in errors:
                entry["error"] = errors[prop]
            props[prop] = entry
        for prop, value in (facts.get("defaults") or {}).items():
            props.setdefault(prop, {})["default"] = value
        doc = {
            "control": ctype,
            "yaml": facts["yaml"],
            "variants": facts.get("variants", []),
            "node_keys": facts.get("node_keys", {}),
            "children": facts.get("children"),
            "family": facts.get("family", "modern"),
            "status": facts.get("status", "verified"),
            "insert": facts.get("insert"),
            "verified_at": facts.get("verified_at"),
            "parent_context": vcontrols.get(ctype, {}).get("parent_context", []),
            "output_properties": vcontrols.get(ctype, {}).get("output_properties", []),
            "visual": facts.get("visual"),
            "notes": facts.get("notes", []),
            "example": facts.get("example"),
            "properties": props,
        }
        (OUT / f"{ctype.replace('/', '-')}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=str) + "\n")
        verified = sum(1 for p in props.values() if p.get("verified"))
        index.append({"control": ctype, "yaml": facts["yaml"], "status": doc["status"],
                      "insert": doc["insert"], "properties": len(props), "verified": verified})
    screen = manifest.get("screen", {})
    for prop in screen.get("properties", {}).values():
        if prop.get("enum"):
            prop.setdefault("values", enums.get(prop["enum"], []))
    context = {"parent_context_properties": {
        ctx: {p: {"type": t.replace("@enum:", "enum:"), **({"enum": fx_enum(t[6:]), "values": enums.get(t[6:], [])} if t.startswith("@enum:") else {})}
              for p, t in props.items()}
        for ctx, props in vendor["parent_context_properties"].items()},
        "screen": screen}
    (OUT / "context.json").write_text(json.dumps(context, indent=1, ensure_ascii=False, default=str) + "\n")
    (OUT / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False, default=str) + "\n")
    for row in index:
        print(f"{row['yaml']:<32} {row['verified']}/{row['properties']} {row['status']}")


if __name__ == "__main__":
    main()
