# Flow B: verify a control

Run from this skill's folder. Needs Python 3 with PyYAML and a blank app in Studio that you may change.

## 1. Ground truth

Insert the control in Studio (Insert menu; turn on the modern controls toggle to see the classic list), select it, copy it, and save the copy as `scripts/evidence/inserted-<topic>.yaml`. Record the exact `Control:` Type@version, the `Variant` and the insert path. A control missing from the appforge vendor file goes in `scripts/evidence/extra-controls.yaml`.

## 2. Property probes (A and B)

```bash
python3 scripts/probe.py gen --mode A --out scripts/evidence/bNA.sent.yaml Type@ver[:Variant] ...
```

Paste it into an empty screen. Click the canvas, select all, copy, and save it as `bNA.back.yaml`. Do not copy right after pasting, because the formula bar may hold the focus. Then compare:

```bash
python3 scripts/probe.py cmp scripts/evidence/bNA.sent.yaml scripts/evidence/bNA.back.yaml
```

Repeat with `--mode B`, which uses different values. A property that both runs dropped was ignored. One that was kept or rewritten is verified, and the copy-back value is the format Studio wants. If Studio shows an error, remove the offending property, note why, and paste again. A wrong type goes in `scripts/evidence/type-overrides.yaml`.

## 3. Enum probe (E)

```bash
python3 scripts/probe.py enums --out scripts/evidence/bNE.sent.yaml Type@ver ...
```

This writes one control per enum member. Paste it; it must show zero errors. A red X means the member is invalid, so fix it and paste again.

## 4. Visual probe (V)

Run `probe.py gen --mode V` and paste. Take a screenshot and write a `visual` line saying which colors, borders and radii render as set.

## 5. Record and build

Add the control to `scripts/evidence/manifest.yaml` with `yaml`, `insert`, `verified_at`, `visual`, `notes`, `status: preview` when Studio marks it so, and an `example` of a few lines that pasted. Add the batch to `ok_batches`. Then run:

```bash
python3 scripts/build_catalog.py
python3 -m unittest scripts/test_validate.py
```

## 6. Turn findings into rules

Every surprise becomes one of these, never a loose note:
- a catalog `notes` line, for facts about one control;
- a rule in `../powerapps-yaml/references/*.md`, for format or layout facts;
- a check in `../powerapps-yaml/scripts/validate.py` plus a failing test case in `scripts/test_validate.py`, when a program can detect it.

Commit each verified block on its own (conventional commit, local only).
