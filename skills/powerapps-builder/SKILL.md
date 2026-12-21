---
name: powerapps-builder
description: "Build Power Apps canvas apps, screens, forms, dashboards and HTML mockups from a brief or reference image. Also use for direct .pa.yaml generation, review, validation, Studio paste errors, control properties, Power Fx, delegation and performance."
metadata:
  author: "montalvansamir5"
  version: "3.5"
---

## Activation Contract

Choose the workflow from the request. Only new builds need discovery. For technical requests, skip design approval and mockups. Read [the YAML guide](core/powerapps-yaml/GUIDE.md) before generating or editing YAML and load only the relevant references from its decision table.

## Portable use

Install the entire `powerapps-builder` folder. Use Python 3 with PyYAML. Resolve paths here from the installed skill directory. The guide and its technical references use `core/powerapps-yaml/` as their base unless specified otherwise.

## Project storage

Follow `references/project-structure.md` for every project. Work only under `<workspace-root>/screens/<project-slug>/`. Read README.md first and update it after each stage. Create only needed folders. Store summarized interview and agreements in docs/, scripts and sample data in src/, resources in assets/, HTML in design/, YAML and OnStart text in output/, checks and evidence in validation/. Keep existing projects in place. Direct YAML skips mock generation.

## Conversation defaults

For every new build, including a replica, HTML-only mock or direct YAML, use the [first-round checklist](references/flow-a-build.md#first-round-checklist) before generation. Resolve all nine basics. Ask for the app name first if missing, then the other unanswered basics in the same numbered round. Never invent a name from a filename or silently choose colors. Reuse supplied answers and make delegated choices explicit. Follow up on workflow, then data and permissions, and confirm the brief. Keep the route across revisions. Use responsive layouts by default.

For new apps, include onboarding with App.Formulas and App.OnStart → welcome/login → user and permission management → business screens in the brief. Apply [the shared entry flow](core/powerapps-yaml/references/design-system.md#new-app-entry-flow) to both routes, including role-based navigation and scope exceptions.

## Hard Rules

- Preserve the approved visual design, interaction, responsive behavior and professional finish before optimizing control counts. Never flatten containers, remove layout markers, shrink targets or split flows just to reduce a score. Compare both themes and all breakpoints before accepting a structural change.
- Follow GUIDE.md, “Accessibility and Studio checks”. Give actions meaningful names, a visible, subtle 1 px keyboard focus indicator matched to the component and theme and one keyboard stop per action. Review every REVIEW section. In Studio rerun App Checker, inspect Accessibility and Performance, and record results separately from strict validation. Report any untested paths.
- Theme menus offer Light and Dark only. Inset profile and picker targets to keep all four focus edges visible. Follow GUIDE.md for explicit focus exceptions on expanded galleries, underlined tabs and compact switches. Disclose keyboard visibility tradeoffs and retest in Studio.
- Use pa_build.ellipsis for width-dependent truncation. Never let a negative count reach Left. Render compound icons as decorative images under a single keyboard-accessible button. Check the icon center, button edge and keyboard in Studio Play.
- Put read-only sample tables and reused pure expressions in App.Formulas. Keep mutable collections in guarded loads. Check actual consumers before removing unused state or moving a data source.

- Shared startup collections have one owner. Pass ordered `loads` to `pa_build.app_startup` and gate dependent actions on `varLoaded`. Keep screen state and guarded on-demand loads in OnVisible. Verify cold start, failure, re-entry and edit persistence in Studio.
- Studio is the only proof. Never call a screen done before Studio accepted the paste with zero errors and the user confirmed it.
- For each modal on each screen, use one shared close action and explicit open states (GUIDE.md). In Studio Play, verify initial visibility, open each mode, dismiss separately via Cancel, X and backdrop where present, reopen and navigate away and back. Confirm the underlying screen accepts clicks. Report untested paths as pending even after clean strict validation.
- Never publish the app. Never save it unless the user asks.
- Never hand-edit `core/powerapps-yaml/catalog/catalog.json`. Maintainers regenerate it.
- `ManualLayout` restrictions: `core/powerapps-yaml/GUIDE.md`, "Layout", and the opening of `core/powerapps-yaml/references/layout.md`.
- HTML uses documented components and the shared `scripts/build_mock.py` generator in step 3. Compare two static versions of the same key screen side by side with width controls only. Wait for a choice before building the proposal. Wait for proposal approval before converting it to YAML.
- Every proposal follows `core/powerapps-yaml/references/ux-principles.md` and passes `scripts/check_mock.py` with 0 problems before it is shown for approval.
- Copy YAML on macOS with `LC_ALL=en_US.UTF-8 pbcopy < file`; check an accented word with `pbpaste`.
- Record unresolved Studio issues in the work folder.
- A control or property not in the catalog is not used. Report it so the maintainer verifies it in Studio and adds it to the catalog.

## Decision Gates

| Request | Action |
|---|---|
| "Build / design a screen, dashboard, form" | Run discovery, then follow the chosen route |
| A control, property or version is missing or wrong in the catalog | Do not use it; report it to the maintainer, then continue with verified controls |
| Generate YAML from a specification or image | For new builds complete discovery first. Direct YAML skips HTML and visual approvals. Measure any reference before conversion |
| Validate or review existing YAML | Run `python3 core/powerapps-yaml/scripts/validate.py --strict <file>` and report findings without editing |
| Fix YAML or a Studio paste error | Diagnose the failing control or formula, make the requested correction and rerun strict validation. Report unresolved Studio issues |
| Review Power Fx, delegation or performance | Read `core/powerapps-yaml/references/powerfx.md` or `core/powerapps-yaml/references/layout.md` as needed. For YAML with a known source, add `--source sharepoint`, `--source dataverse` or `--source sql` to validation |

## Execution Steps

Build a screen (`references/flow-a-build.md`):
1. Inspect the request and references (steps 1–2). Interview in dependency order and confirm the brief. Direct YAML goes to conversion (flow A step 4).
2. HTML only (step 3). Validate A/B, present both and stop. Once selected, reuse the winner for all agreed screens, validate and stop for review. End here for HTML-only work.
3. Convert it using the internal YAML guide, in this order: reference → design tokens (`varTheme`, `varIcons`) → library components → `pa_build` for layout and structure → `validate.py --strict`. Every interactive control is a library component (`shadcn.component(...)`), customized only with the app's theme, variant, size, text, data and actions (hard rule, `core/powerapps-yaml/GUIDE.md`, "Library components only"); a control is built by hand only when no component can be used, composed, adapted or customized for its role, marked `pa_build.custom(node, reason)` with the components tried. Then use the layout table, catalog, patterns and `core/powerapps-yaml/scripts/pa_build.py` (shadcn builds on it) for the rest; one `.pa.yaml` per app. Share the design system across screens.
4. Run `core/powerapps-yaml/scripts/validate.py --strict <file>` and copy to the clipboard only after zero errors and zero warnings.
5. Check every section against the enlarged reference with the checklist in `references/flow-a-build.md` step 6.
6. The user pastes; compare their screenshot with the reference, approved mock or stated requirements, list every difference, fix, repeat.

## Output Contract

For technical requests, report findings, changes and checks relevant to the request. Link only files that exist.

During discovery return the current round or the brief for confirmation. For HTML return the preview link, checks, limitations and the decision needed at that stage. For a new app delivered as YAML start the final report with the absolute path of the `.pa.yaml`, `.Formulas.txt` and `.OnStart.txt` as clickable Markdown links, so the person can open them, then the validator result with the controls per screen and any performance warning, paste instructions, the remaining differences (none when done) and any control reported to the maintainer.

## References

- `references/flow-a-build.md`
- `core/powerapps-yaml/references/shadcn.md` — the component library (`references/flow-a-build.md` step 4)
- `core/powerapps-yaml/references/ux-principles.md` — UX rules for every screen
- `scripts/check_mock.py` — browser check of a proposal: overflow, contrast in Light and Dark, delete confirmations, console errors (needs Playwright and Pillow)
