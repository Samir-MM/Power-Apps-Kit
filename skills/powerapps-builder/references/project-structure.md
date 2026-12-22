# Project storage

One app is one folder in `<root>/screens/`, where `<root>` is the user's project, whatever folder a command runs in. Resolve the display name in discovery, then create the folder with the command, never by hand:

```bash
python3 core/powerapps-yaml/build/project_tree.py new "Order Desk" --root <root>                  # built from a spec
python3 core/powerapps-yaml/build/project_tree.py new "Order Desk" --root <root> --source python  # built with components
python3 core/powerapps-yaml/build/project_tree.py check <root>/screens/order-desk                 # or <root>/screens
```

## The tree

<!-- tree -->
```text
screens/<app>/
  README.md             what it is, its state and the next step (required)
  src/
    app.spec.yaml       the original: exactly one of these two
    build_app.py        the original of an app no spec can describe
    app/                its modules and custom screens
    build_mock.py       only when there is a variations.html
    mock/               styles and pieces of variations.html
    design-system.json  tokens shared by both generators
    sample-data.json    sample records
  assets/               logos, images, references
  design/
    variations.html     optional: options A and B
    preview.html        the whole app, to approve (generated)
  output/
    <App>.*             what is pasted in Studio (generated)
    sharepoint/
      <App>.*           the same app over SharePoint (generated)
  docs/                 requirements, decisions, data, SharePoint
    inventory.yaml      what the reference shows and what each click opens
  validation/
    report.md           checks and Studio feedback
    tests/              scripts and their logs
    screenshots/        the only place for captures
```

`build/project_tree.py` is its only definition; a test keeps this copy equal. Create a file or a folder only when it has content.

- **One original.** `src/app.spec.yaml`, or `src/build_app.py` for an app no spec can describe. Never both. A spec names its files from the project folder: `logo: assets/logo.svg`.
- **Nobody edits `output/` or `design/preview.html`.** Change the original and build again. The builders record what they wrote in `output/.build.json`; do not write that file yourself.
- **One app per folder**, also for demos and for a corrected version of the same app: same folder, same name.
- **Nothing loose in `screens/`.** Work with no app goes to `screens/_archive/`, which is not checked. Temporary scripts, captures and trials go outside the project.
- **A generator that changes the files after `write_app`** calls `project_tree.seal(path)` at the end.

The builders refuse to write anywhere else in `screens/`, and `validate.py --strict` reports `Project: FAIL` for a file outside the tree, two originals or none, two apps, a missing README or an edited output. Fix the folder; never hand over with that failure, and never move the YAML out of `screens/` to avoid it. A project from an earlier version is reorganized the first time it is changed: tell the user, move files, delete none.

## What to write in it

Read the project README first and only the files the current step needs. Notes are in Spanish, code in English, the UI in the app's language. Leave out credentials, personal data and chat transcripts.

| Path | What to keep |
|---|---|
| README.md | Goal, original, current stage, screens and roles, approval and Studio status, links and next action. Update it after every stage, also before a pause |
| docs/interview.md, docs/requirements.md | Each interview question with its answer, and the delegated choices; agreed tasks, screens, states, permissions and acceptance criteria |
| docs/inventory.yaml | Everything the video, image or brief shows, view by view: each element with its component, what each click opens and, in `difference`, what will not be equal. `scripts/check_inventory.py --plan` checks it before building, and `scripts/check_inventory.py design/preview.html docs/inventory.yaml` checks the built app against it; its header has the format |
| docs/data-model.md | Sources, fields, relationships, sample and connected data |
| docs/connect-sharepoint.md | The later switch from sample collections to lists: expected rows (over 500, a delegable gallery `Items`), loads to replace and the writes, by control name |
| docs/decisions.md | Choices and reasons, changes and explicit approvals. Never infer an approval from a generated file |
| validation/report.md | Checks run, results, controls per screen, open issues and what the user saw in Studio |

Keep an earlier version only for an approved milestone or on request, in `docs/`. Never commit private project contents by default.

## Comparing two layouts

Only in flow A, when the look is open. `src/build_mock.py` writes `design/variations.html`:

```python
from pathlib import Path
import sys

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project.parents[1] / "skills/powerapps-builder/scripts"))   # or the installed skill
from build_mock import Screen, build_mock

# a, b and css are project-owned strings. The viewer adds the A/B labels.
build_mock(project, "compare", [Screen("Lista", a), Screen("Tarjetas", b)], title="Alternativas", css=css)
```

Use trusted HTML, scoped CSS and `html.escape` for data. Stop for the user's choice. Then build the app itself: there is no second mock.

## YAML assembly

With an app spec this is `app_spec.py build`, and there is no src/build_app.py. Without one:

Use src/build_app.py with the bundled `core/powerapps-yaml` helpers (add the folder to sys.path, `import kit_paths`, then `pa_build` and `app_kit`). Seed the app's collections from src/sample-data.json once in the guarded App.OnStart load so the pasted app works without any data source; no formula names a list or connector. Write docs/connect-sharepoint.md (or the project's source) for the later switch. Create output/ before calling write_app, and run `build/preview.py output/<App>.pa.yaml` for design/preview.html. For a new app pass welcome, user and permission management and business screens in that order, the result of app_startup and the palette. The helper adds onboarding once. Build the screens that fit a template with `from templates import ...` (`../core/powerapps-yaml/references/templates.md` has a complete src/build_app.py); never copy a template into the project. Follow the installation exceptions in `../core/powerapps-yaml/GUIDE.md`. Validate the actual output file with validate.py --strict and record the result. Verify both localized copy actions against their sibling files. Keep Studio acceptance separate from local validation.
