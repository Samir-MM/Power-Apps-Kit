---
name: powerapps-screen-builder
description: "Builds a Power Apps canvas app, screen or dashboard as YAML: guides the requirements, compares two static HTML mocks, expands the chosen one and converts it with powerapps-yaml. Use when the user asks to build or design a Power Apps canvas app, screen, dashboard or mock, or to reproduce a reference image in Power Apps."
metadata:
  author: "montalvansamir5"
  version: "2.3"
---

## Activation Contract

Load when the user asks to build a Power Apps canvas screen (flow A). Invoked manually. Use the paired skill for conversation defaults, library rules and YAML generation.

## Portable use

Install both folders side by side; this skill links to `../powerapps-yaml/`. Use Python 3 with PyYAML. Paths in this file are relative to this skill unless noted.

## Project storage

Follow `references/project-structure.md` for every project. Work only under `<workspace-root>/screens/<project-slug>/`. Read README.md first and update it after each stage. Create only needed folders. Store summarized interview and agreements in docs/, scripts and sample data in src/, resources in assets/, HTML in design/, YAML and OnStart text in output/, checks and evidence in validation/. Keep existing projects in place. Direct YAML skips mock generation.

## Conversation defaults

For a new build, follow `references/flow-a-build.md` step 1 before generating anything. Resolve open decisions in rounds. Keep the route across revisions. Use responsive layouts by default.

For new apps, include onboarding with App.Formulas and App.OnStart → welcome/login → user and permission management → business screens in the brief. Apply [the shared entry flow](../powerapps-yaml/references/design-system.md#new-app-entry-flow) to both routes, including role-based navigation and scope exceptions.

## Hard Rules

- Studio is the only proof. Never call a screen done before Studio accepted the paste with zero errors and the user confirmed it.
- Never publish the app. Never save it unless the user asks.
- Never hand-edit `../powerapps-yaml/catalog/catalog.json`. Maintainers regenerate it.
- `ManualLayout` restrictions: `../powerapps-yaml/SKILL.md`, "Layout", and the opening of `../powerapps-yaml/references/layout.md`.
- HTML uses documented components and the shared `scripts/build_mock.py` generator in step 3. Compare two static versions of the same key screen side by side with width controls only. Wait for a choice before building the proposal. Wait for proposal approval before converting it to YAML.
- Every proposal follows `../powerapps-yaml/references/ux-principles.md` and passes `scripts/check_mock.py` with 0 problems before it is shown for approval.
- Copy YAML on macOS with `LC_ALL=en_US.UTF-8 pbcopy < file`; check an accented word with `pbpaste`.
- Record unresolved Studio issues in the work folder.
- A control or property not in the catalog is not used. Report it so the maintainer verifies it in Studio and adds it to the catalog.

## Decision Gates

| Request | Action |
|---|---|
| "Build / design a screen, dashboard, form" | Run discovery, then follow the chosen route |
| A control, property or version is missing or wrong in the catalog | Do not use it; report it to the maintainer, then continue with verified controls |
| Studio rejected a paste | Fix it and report the case to the maintainer |

## Execution Steps

Build a screen (`references/flow-a-build.md`):
1. Inspect the request and references (steps 1–2). Interview in dependency order and confirm the brief. Direct YAML goes to conversion (flow A step 4).
2. HTML only (step 3). Validate A/B, present both and stop. Once selected, reuse the winner for all agreed screens, validate and stop for review. End here for HTML-only work.
3. Convert it with `powerapps-yaml`, in this order: reference → design tokens (`varTheme`, `varIcons`) → library components → `pa_build` for layout and structure → `validate.py --strict`. Every interactive control is a library component (`shadcn.component(...)`), customized only with the app's theme, variant, size, text, data and actions (hard rule, `../powerapps-yaml/SKILL.md`, "Library components only"); a control is built by hand only when no component can be used, composed, adapted or customized for its role, marked `pa_build.custom(node, reason)` with the components tried. Then use the layout table, catalog, patterns and `../powerapps-yaml/scripts/pa_build.py` (shadcn builds on it) for the rest; one `.pa.yaml` per app. Share the design system across screens.
4. Run `../powerapps-yaml/scripts/validate.py --strict <file>` and copy to the clipboard only after zero errors and zero warnings.
5. Check every section against the enlarged reference with the checklist in `references/flow-a-build.md` step 6.
6. The user pastes; compare their screenshot with the reference, approved mock or stated requirements, list every difference, fix, repeat.

## Output Contract

During discovery return the current round or the brief for confirmation. For HTML return the preview link, checks, limitations and the decision needed at that stage. For YAML start the final report with the absolute path of the `.pa.yaml`, `.Formulas.txt` and `.OnStart.txt` as clickable Markdown links, so the person can open them, then the validator result with the controls per screen and any performance warning, paste instructions, the remaining differences (none when done) and any control reported to the maintainer.

## References

- `references/flow-a-build.md`
- `../powerapps-yaml/references/shadcn.md` — the component library (`references/flow-a-build.md` step 4)
- `../powerapps-yaml/references/ux-principles.md` — UX rules for every screen
- `scripts/check_mock.py` — browser check of a proposal: overflow, contrast in Light and Dark, delete confirmations, console errors (needs Playwright and Pillow)
