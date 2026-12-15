---
name: powerapps-screen-builder
description: "Trigger: build a Power Apps screen, dashboard, mock to YAML, verify or add a control to the catalog. Run the build and verify flows for Power Apps YAML."
license: MIT
metadata:
  author: "montalvansamir5"
  version: "1.0"
---

## Activation Contract

Load when the user asks to build a Power Apps canvas screen (flow A) or to verify, add or update a control in the `powerapps-yaml` catalog (flow B). Invoked manually. Always load `../powerapps-yaml/SKILL.md` too: it holds the rules this skill applies.

## Hard Rules

- Studio is the only proof. Never call a screen or a control done before Studio accepted the paste with zero errors and the user (flow A) or a copy-back (flow B) confirmed it.
- Never publish the app. Never save it unless the user asks.
- Never edit `catalog/*.json` by hand: change `scripts/evidence/manifest.yaml` or the evidence files, then run `scripts/build_catalog.py`.
- A mock (HTML) may only use what the catalog can reproduce; mark anything else before the user approves it.
- Copy YAML on macOS with `LC_ALL=en_US.UTF-8 pbcopy < file`; check an accented word with `pbpaste`.
- A new problem goes to `../powerapps-yaml/gotchas.md` only until its fix is verified; then it becomes a rule and the entry is deleted.

## Decision Gates

| Request | Flow |
|---|---|
| "Build / design a screen, dashboard, form" | A |
| A control, property or version is missing or wrong in the catalog | B, then continue A |
| Studio rejected a paste | Fix it; if no rule covered it, add one (B step 6) |

## Execution Steps

Flow A — build a screen (`references/flow-a-build.md`):
1. Agree on purpose, screens, data and breakpoints in a few questions.
2. Write an HTML mock in the work folder using only catalog-reproducible elements; get approval.
3. Convert it with `powerapps-yaml` (layout table, catalog, patterns); one `.pa.yaml` per screen.
4. Run `../powerapps-yaml/scripts/validate.py` until zero errors; copy to the clipboard.
5. The user pastes; compare their screenshot with the mock, list every difference, fix, repeat.

Flow B — verify a control (`references/flow-b-verify.md`):
1. Insert the control in Studio, copy it, record Type@version and the insert path.
2. `scripts/probe.py gen --mode A` and `--mode B`; paste each, copy back, `probe.py cmp`.
3. `probe.py enums`; paste, check zero errors.
4. `probe.py gen --mode V`; paste and screenshot to record what renders.
5. Add the control and batch to `scripts/evidence/manifest.yaml`; run `build_catalog.py`.
6. Turn each new finding into a catalog note, reference rule or validator check; add a test to `scripts/test_validate.py` for each new validator check and run it.

## Output Contract

Flow A: the screen files, validator result, paste instructions and the remaining differences (none when done). Flow B: controls verified, properties dropped or rejected, new rules, and the commit.

## References

- `references/flow-a-build.md`, `references/flow-b-verify.md`
- `scripts/probe.py`, `scripts/build_catalog.py`, `scripts/test_validate.py`, `scripts/evidence/`
