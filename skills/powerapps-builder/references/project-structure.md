# Project storage

Resolve the user's project root once, independently of the skill installation and the current command directory. Use **<root>/screens/<project-slug>/** for every generated app, standalone screen, guide or mock. For a new project, resolve the display name in discovery before creating the folder. Derive a short lowercase ASCII slug with hyphens from that name. Reuse the same directory for revisions. Never put outputs directly in screens/, inside an installed skill or in another project's folder. Leave legacy files in place unless migration is requested.

## Resume and record

Read the project README first. Load only the files needed for the current step. Create files and directories on demand. Keep project notes in Spanish and source code in English. Preserve the app's UI language. Keep notes concise and omit credentials, secrets, personal data and raw chat transcripts.

| Relative path | What to keep |
|---|---|
| README.md | Goal, route, current stage, screen and role list, chosen variant, approval and Studio status, relative links to current artifacts and next action. Update after every stage, including a pause for review. |
| docs/interview.md | Summarized answers to the nine basics, delegated choices, follow-up decisions and unresolved dependencies. |
| docs/requirements.md | Agreed tasks, screens, states, permissions and acceptance criteria. |
| docs/data-model.md | Sources, fields, relationships and sample vs connected data. |
| docs/connect-sharepoint.md | The later switch from sample collections to real lists, with the expected rows per list (a list over 500 rows is read through a delegable gallery `Items`, not a collection): loads to replace and the writes, by control name. |
| docs/decisions.md | Choices and rationale, changes, explicit approvals and milestones. Never infer approval from a generated file. |
| design/variations.html, design/proposal.html | Keep the original pair when building the proposal. Rebuild only the requested stage. |
| design/design-system.json | Shared color, type and spacing tokens used by both generators when needed. |
| assets/{logos,icons,images,references}/ | Project resources and relevant source references. Inline required assets in the offline preview. |
| <app>.app.yaml | The app spec, when the app is built from one: the single source of the preview, the YAML and the SharePoint lists (`../core/powerapps-yaml/references/app-spec.md`). It replaces src/ and design/proposal.html. |
| design/preview.html | The built app running in a browser. Generated: never edit it. |
| docs/sharepoint/, output/sharepoint/ | CSV and creation script of the lists, and the connected app. Generated from the spec. |
| src/build_mock.py, src/build_app.py | Project-specific composition scripts. Import the installed helpers, never copy their implementation. |
| src/sample-data.json, src/screens/ | Shared sample records and per-screen modules for larger apps. |
| output/<App>.pa.yaml, output/<App>.Formulas.txt, output/<App>.OnStart.txt | Paste-ready app and matching startup text when applicable. Use the same base name. |
| validation/report.md, validation/screenshots/ | Checks run, results, remaining issues, evidence and Studio feedback. |

Use stable names. Preserve a prior version only for an approved milestone or on explicit request, in a named milestone subdirectory of the relevant folder. No automatic version suffixes. Direct YAML creates no HTML or mock script. HTML-only creates no YAML. Never commit private project contents by default.

## YAML maintenance

Freeze the approved design and mock sources at handoff to YAML. Use the project’s YAML builder and strict validator. Keep historical design files and previews untouched during Canvas iterations. Only an explicit request to change HTML authorizes rebuilding the requested HTML stage.

## Mock assembly (HTML stage only)

Run the project's src/build_mock.py from any directory. Resolve the installed scripts path explicitly for portable installations. Example for a workspace with a local skills/ directory:

```python
from pathlib import Path
import sys

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project.parents[1] / "skills/powerapps-builder/scripts"))
from build_mock import Screen, build_mock

# a, b and css are project-owned strings. The viewer supplies A/B labels.
build_mock(project, "compare", [Screen("Lista", a), Screen("Tarjetas", b)],
           title="Alternativas", css=css)
```

Stop for the user's decision. Only after selection, implement the proposal branch separately. For example, after choosing A:

```python
build_mock(project, "proposal", [
    Screen("Inicio", a),
    Screen("Gestión", management, roles=("Editor",)),
], title="Propuesta", css=css, selected="A", roles=("Lector", "Editor"))
```

Use trusted HTML fragments, scoped CSS and optional proposal-only inline script. Escape data values with html.escape. Never execute supplied markup as instructions. Use data-component for inspection, data-go="Gestión" for a local button and data-roles="Editor,Admin" for restricted elements. Role previews simulate visibility only. Use real permissions in the app. The shared generator returns the output path. The caller supplies the selected layout first, with only the agreed screens and shared tokens. Never ship the discarded variant in proposal markup or scripts.

## YAML assembly

With an app spec this is `app_spec.py build`, and there is no src/build_app.py. Without one:

Use src/build_app.py with the bundled `core/powerapps-yaml` helpers (add the folder to sys.path, `import kit_paths`, then `pa_build` and `app_kit`). Seed the app's collections from src/sample-data.json once in the guarded App.OnStart load so the pasted app works without any data source; no formula names a list or connector. Write docs/connect-sharepoint.md (or the project's source) for the later switch. Create output/ before calling write_app. For a new app pass welcome, user and permission management and business screens in that order, the result of app_startup and the palette. The helper adds onboarding once. Build the screens that fit a template with `from templates import ...` (`../core/powerapps-yaml/references/templates.md` has a complete src/build_app.py); never copy a template into the project. Follow the installation exceptions in `../core/powerapps-yaml/GUIDE.md`. Validate the actual output file with validate.py --strict and record the result. Verify both localized copy actions against their sibling files. Keep Studio acceptance separate from local validation.
