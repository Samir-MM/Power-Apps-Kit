---
name: powerapps-builder
description: "Build Power Apps canvas apps, screens, forms, dashboards and HTML mockups from a brief or reference image. Also use for direct .pa.yaml generation, review, validation, Studio paste errors, control properties, Power Fx, delegation and performance."
metadata:
  author: "montalvansamir5"
  version: "5.0"
---

Install the whole `powerapps-builder` folder; use Python 3 with PyYAML. Paths start here; the YAML guide and its references start at `core/powerapps-yaml/`.

## Choose the route

| Request | Do | Read |
|---|---|---|
| A new app of records: lists, details, forms, users, roles | **App spec**: one short file; the kit writes the preview, the YAML and the SharePoint lists | `core/powerapps-yaml/references/app-spec.md`, and nothing else until something is missing |
| A reference image, an approved mock, a standalone screen, a dashboard, or a screen no template fits | **Flow A**: discovery, design, YAML | `references/flow-a-build.md`, then `core/powerapps-yaml/GUIDE.md` |
| Fix a paste error, or change existing YAML | Diagnose the control or formula, change its generator, validate again | `core/powerapps-yaml/GUIDE.md` and the one reference its table names |
| Validate or review YAML | `python3 core/powerapps-yaml/validate/validate.py --strict <file>`; report, do not edit. With a known source add `--source sharepoint`, `dataverse` or `sql` | the reference each finding names |
| Power Fx, delegation, performance | Answer from the reference | `core/powerapps-yaml/references/powerfx.md`, `layout.md` |
| Real data for an app made from a spec | `app_spec.py sharepoint` | `core/powerapps-yaml/references/app-spec.md` |

Technical requests skip discovery and mockups. A project that already has `src/build_app.py` keeps it. Which screens have a template: `core/powerapps-yaml/references/templates.md`.

## New apps

1. **Discovery.** Send the [interview](references/user-messages.md#interview) before generating anything, whatever the route: its format is fixed, only what is missing is asked, all together, and you wait. Close with its summary and wait for the confirmation. Never invent a name or choose colors in silence; when the user delegates, say what you chose.
2. **Approval.** The user approves what they can see. That is `design/preview.html`, the real app running in a browser: `app_spec.py preview` from a spec, `build/preview.py` in flow A, where an A/B comparison can come first. Stop after each one, and never write a separate mock of the app.
3. **Build and validate** to 0 errors and 0 warnings.
4. **Studio.** The user pastes and sends what they see. Fix the spec or the generator, never the output, and validate again.

Every new app has the guide with App.Formulas and App.OnStart → welcome → users and permissions → business screens (`core/powerapps-yaml/references/design-system.md#new-app-entry-flow`), is responsive without asking for devices, and runs on sample data as soon as it is pasted.

After YAML starts, stay in YAML: `design/variations.html` is a read-only reference, reopened only when the user asks for it by name. The preview is rebuilt from the app at any time.

## Hard rules

- **Studio is the only proof.** Never call a screen done before Studio accepted the paste and the user confirmed it. Report untested paths as pending.
- Never publish an app; never save it unless asked.
- Controls, properties and versions come from the catalog; controls from the component library; icons from the Lucide library. Something missing is reported to the maintainer, not invented. Never edit `catalog.json` by hand.
- People are initials with their stored color, never a photo (`app_kit.avatar`).
- The approved design comes first: never flatten, shrink or split screens just to lower a control count.
- Screens follow `core/powerapps-yaml/references/ux-principles.md`: one pattern per job, nothing dead, a confirmation before every destructive action, every state designed.
- Demo roles and the automatic Admin exist only in the sample app. Hidden controls do not protect data.
- Never add a demo account, role selector, brand or screen nobody asked for.
- When maintaining this kit, work in the repository copy, and put a recurring fix in the template, component or validator with a test.

## Projects

One folder per app, created with `python3 core/powerapps-yaml/build/project_tree.py new "<App name>" --root <workspace-root>` and never by hand. `references/project-structure.md` has its tree. Read its README first and update it after each stage.

- `src/` holds the one original; `output/` and `design/preview.html` are generated and never edited.
- Put nothing else in `screens/`: trials and temporary captures go outside the project.
- `Project: FAIL` in the validator means the folder left the tree. Do not hand over until it passes.

## Final report

Use the [final report](references/user-messages.md#final-report) as it is: result, the three files with clickable absolute links in the order they are pasted, at most three things to check in Studio. Technical detail goes to `validation/report.md`. After a fix, only the files to paste again. Reviews and questions: the answer first, then findings and checks.
