---
name: powerapps-screen-builder
description: "Trigger: build a Power Apps screen, dashboard, mock to YAML, verify or add a control to the catalog. Run the build and verify flows for Power Apps YAML."
metadata:
  author: "montalvansamir5"
  version: "1.0"
---

## Activation Contract

Load when the user asks to build a Power Apps canvas screen (flow A) or to verify, add or update a control in the `powerapps-yaml` catalog (flow B). Invoked manually. Always load `../powerapps-yaml/SKILL.md` too: it holds the rules this skill applies.

## Portable use

For screen creation, install both skills as sibling folders and use Python 3 with PyYAML. No repository history or maintenance files are needed. Paths in this file are relative to this skill unless noted.

## Conversation defaults

- Every screen is responsive from the start. Never ask which devices, screen sizes or breakpoints to target. Honor dimensions supplied by the user and check other widths too.
- A new reference image triggers one choice in the user's language, unless the user already chose a route. In Spanish ask “¿Prefieres revisar una maqueta HTML primero o generar directamente el YAML?” Offer “Maqueta HTML” and “YAML directo”. Wait for the answer before generating either artifact. A screenshot reporting a defect is feedback, not a new route choice.
- Direct YAML skips the HTML file and its approval. Both routes measure the reference, build responsively, validate and compare against the reference. From scratch ask only for missing functional requirements and follow the requested output. Default to YAML from scratch. Create HTML only if requested or chosen. Respect the requested screen count and do not invent branding, logos or demo pages.

## Hard Rules

- Studio is the only proof. Never call a screen or a control done before Studio accepted the paste with zero errors and the user (flow A) or a copy-back (flow B) confirmed it.
- Never publish the app. Never save it unless the user asks.
- Never hand-edit `../powerapps-yaml/catalog/catalog.json`. Maintainers regenerate it through flow B.
- Prefer horizontal/vertical `AutoLayout` or `GridLayout`. Use `ManualLayout` only for actual overlap, exact X/Y placement or a zero-size end marker. Review the reason for each use before copying.
- A mock (HTML) may only use what the catalog can reproduce; mark anything else before the user approves it.
- Copy YAML on macOS with `LC_ALL=en_US.UTF-8 pbcopy < file`; check an accented word with `pbpaste`.
- Record unresolved Studio issues in the work folder. In the full project use `development/gotchas.md` until the fix is verified and promoted to a rule.

## Decision Gates

| Request | Flow |
|---|---|
| "Build / design a screen, dashboard, form" | A |
| A control, property or version is missing or wrong in the catalog | B, then continue A |
| Studio rejected a paste | Fix it; if no rule covered it, add one (B step 6) |

## Execution Steps

Flow A — build a screen (`references/flow-a-build.md`):
1. Infer purpose, screens, data and UI language. Ask only for consequential missing details.
2. Apply the conversation defaults above. Measure any reference. Only the mock route needs HTML and approval.
3. Convert it with `powerapps-yaml` (layout table, catalog, patterns, `../powerapps-yaml/scripts/pa_build.py` for long screens); one `.pa.yaml` per app. Share the design system across screens.
4. Run `../powerapps-yaml/scripts/validate.py --strict <file>` and copy to the clipboard only after zero errors and zero warnings.
5. Check every section against the enlarged reference with the checklist in flow A step 6.
6. The user pastes; compare their screenshot with the reference, approved mock or stated requirements, list every difference, fix, repeat.

Flow B — verify a control (`references/flow-b-verify.md`):
1. Record the exact version, insert path and Studio copy.
2. Run property, enum and visual probes in the full development project.
3. Compare the copies, rebuild the catalog from evidence and run the regression tests.

## Output Contract

Flow A: the screen files, validator result, paste instructions and the remaining differences (none when done). Flow B: controls verified, properties dropped or rejected, new rules, and the commit.

## References

- `references/flow-a-build.md`, `references/flow-b-verify.md`
