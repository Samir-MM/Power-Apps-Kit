---
name: powerapps-yaml
description: "Trigger: Power Apps YAML, pa.yaml, canvas screen, paste into Studio, control properties. Write Power Apps screen YAML from a Studio-verified control catalog."
license: MIT
metadata:
  author: "montalvansamir5"
  version: "1.0"
---

## Activation Contract

Load when writing, reviewing or fixing Power Apps canvas YAML that a person pastes into Power Apps Studio: screens, controls, containers, responsive layout, screen properties or navigation. Invoked manually.

## Hard Rules

- Use only controls in `catalog/index.json`, with the exact `yaml` Type@version. A control or property not in the catalog is unverified: do not use it; run flow B of `powerapps-screen-builder` first.
- Use only properties listed in `catalog/<Type>.json` for that control and variant, plus the parent-context and screen properties in `catalog/context.json`. Never guess a property name from memory (for example `FontColor` does not exist on `ModernText`; it is `Color`).
- Every value is a formula starting with `=`. Use a `|-` block when the formula contains `": "` or `" #"`.
- Use modern controls unless the catalog's choice table says a classic one is needed (`references/catalog.md`).
- Name every screen and control with a type prefix in camelCase, unique in the app (`references/yaml-format.md`).
- Every `GroupContainer`: four `Radius*`, `DropShadow: =DropShadow.None`; inside an AutoLayout parent also `LayoutMinHeight: =0`, `LayoutMinWidth: =0`. Every `ModernText`: `AutoHeight: =true`, no `Height`.
- `Form`/`FormViewer` `DataSource` and `Item` (and the form's data cards) are unverifiable without a connected data source: paste forms as empty shells and tell the user to connect the source in Studio (`references/catalog.md`).
- Build screens only. The App node (`OnStart`, `Formulas`, `StartScreen`) cannot be pasted.
- Run `python3 scripts/validate.py <file>` before handing YAML over. Zero errors is required; fix every warning or say why it stays.

## Decision Gates

| Need | Read |
|---|---|
| Node format, screens, naming, clipboard | `references/yaml-format.md` |
| Layout, CSS → containers, responsive | `references/layout.md` |
| A control's properties, enums, defaults, notes | `catalog/<Type>.json`, `references/catalog.md` |
| Formulas, navigation, delegation | `references/powerfx.md` |
| A starting point | `patterns/*.pa.yaml` (each pasted with zero errors) |
| A Studio error | `references/yaml-format.md` (Studio messages), then `gotchas.md` |

## Execution Steps

1. Pick the paste format: a control list (adds to an open screen) or a `Screens:` block (creates screens).
2. Lay out with `GroupContainer` from `references/layout.md`; start from a pattern when one fits.
3. For each control, open its catalog JSON, read `notes`, and copy property names and enum members from it.
4. Write the file, run `scripts/validate.py`, and fix until it reports zero errors.
5. For responsive screens, tell the user to set Settings > Display > App layout = Adaptable.

## Output Contract

Return the `.pa.yaml` file path, the paste format and where to paste it, the validator result line, and any manual Studio step (Adaptable layout, data connection).

## References

- `catalog/` — generated, Studio-verified control data (do not edit by hand)
- `references/yaml-format.md`, `references/layout.md`, `references/catalog.md`, `references/powerfx.md`
- `patterns/` — verified screens: responsive shell, navigation, charts
- `gotchas.md` — open problems without a rule yet
- `vendor/appforge/` — MIT source of property names and types
