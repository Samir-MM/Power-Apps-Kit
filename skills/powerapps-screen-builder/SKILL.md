---
name: powerapps-screen-builder
description: "Trigger: build a Power Apps screen, dashboard, or mock to YAML. Run the screen build flow for Power Apps YAML."
metadata:
  author: "montalvansamir5"
  version: "2.0"
---

## Activation Contract

Load when the user asks to build a Power Apps canvas screen (flow A). Invoked manually. Always load `../powerapps-yaml/SKILL.md` too: it holds the rules this skill applies.

## Portable use

Install both folders side by side; this skill links to `../powerapps-yaml/`. Use Python 3 with PyYAML. Paths in this file are relative to this skill unless noted.

## Conversation defaults

Responsive by default, the HTML-or-YAML choice for a new reference image, and the direct YAML route are defined once in `../powerapps-yaml/SKILL.md`, "Conversation".

## Hard Rules

- Studio is the only proof. Never call a screen done before Studio accepted the paste with zero errors and the user confirmed it.
- Never publish the app. Never save it unless the user asks.
- Never hand-edit `../powerapps-yaml/catalog/catalog.json`. Maintainers regenerate it.
- `ManualLayout` restrictions: `../powerapps-yaml/SKILL.md`, "Layout", and the opening of `../powerapps-yaml/references/layout.md`.
- A mock (HTML) is composed from the library components (`../powerapps-yaml/scripts/shadcn.py`) in the default shadcn/ui style unless the user asks for another style; it may only use what the library and catalog can reproduce; mark anything else before the user approves it. Show it in the presentation viewer (centered frame, pill groups for screens, roles, controls and width): `references/flow-a-build.md`, step 3.
- Copy YAML on macOS with `LC_ALL=en_US.UTF-8 pbcopy < file`; check an accented word with `pbpaste`.
- Record unresolved Studio issues in the work folder.
- A control or property not in the catalog is not used. Report it so the maintainer verifies it in Studio and adds it to the catalog.

## Decision Gates

| Request | Action |
|---|---|
| "Build / design a screen, dashboard, form" | Build a screen |
| A control, property or version is missing or wrong in the catalog | Do not use it; report it to the maintainer, then continue with verified controls |
| Studio rejected a paste | Fix it and report the case to the maintainer |

## Execution Steps

Build a screen (`references/flow-a-build.md`):
1. Infer purpose, screens, data and UI language. Ask only for consequential missing details.
2. Apply the conversation defaults. Measure any reference. Only the mock route needs HTML and approval.
3. Convert it with `powerapps-yaml`, in this order: reference → design tokens (`varTheme`, `varIcons`) → library components → `pa_build` for layout and structure → `validate.py --strict`. Build from library components first (`shadcn.component(...)`, themed with the screen tokens, see `../powerapps-yaml/references/shadcn.md`) and fall back to raw catalog controls only when no component fits. Then use the layout table, catalog, patterns and `../powerapps-yaml/scripts/pa_build.py` (shadcn builds on it) for the rest; one `.pa.yaml` per app. Share the design system across screens.
4. Run `../powerapps-yaml/scripts/validate.py --strict <file>` and copy to the clipboard only after zero errors and zero warnings.
5. Check every section against the enlarged reference with the checklist in `references/flow-a-build.md` step 6.
6. The user pastes; compare their screenshot with the reference, approved mock or stated requirements, list every difference, fix, repeat.

## Output Contract

The screen files, validator result, paste instructions, the remaining differences (none when done) and any control reported to the maintainer.

## References

- `references/flow-a-build.md`
- `../powerapps-yaml/references/shadcn.md` — the component library (`references/flow-a-build.md` step 4)
