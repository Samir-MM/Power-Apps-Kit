# Power Apps with Claude Code

Goal: build Power Apps canvas apps by writing YAML (one file per screen) that the user pastes into Power Apps Studio. No MCP server.

## How to work

1. Read first, then write. Before writing any YAML, read `knowledge-base/controls-reference.md` and `knowledge-base/findings.md`.
2. Plan with `Ideas/ideation-guide.md` before designing.
3. Design the screens as a plain HTML page first, in `design/`. Changing HTML is cheaper than changing Power Apps.
4. Convert the approved design to YAML, one file per screen, saved in `screens/`.
5. Copy it to the clipboard (see "Copying YAML") and let the user paste it into a blank screen in Studio.
6. Studio is the only validator. Compare the user's screenshot with the mock, list every difference, fix the YAML, and record errors in `knowledge-base/validator-errors.md` and new facts in `controls-reference.md` or `findings.md`.
7. The user saves the app in Studio. Never claim an app is finished before Studio accepted it.

## Rules

- Use modern controls with the exact names and versions in `controls-reference.md`. Exception: when a modern control lacks a property (the modern button has no `Fill`), use the classic one listed there.
- If a control name, version or property is unknown, ask the user to add that control in Studio and copy its code. Do not guess. If you must try something from memory, say so and log it in `unverified-claims.md`.
- Layout rules that Studio punishes if missed:
  - Every `GroupContainer`: `LayoutMinHeight: =0`, `LayoutMinWidth: =0`, the four `Radius*`, `DropShadow: =DropShadow.None`.
  - Every `ModernText`: `AutoHeight: =true` and no fixed `Height` (a fixed one shows a scrollbar). One color per text control.
  - Children of a horizontal auto-layout row: `AlignInContainer: =AlignInContainer.Center` if they must keep their `Height`.
  - `HtmlViewer`: root sized in pixels from `Self.Width`/`Self.Height`, control 20 px larger than its clipped parent. Details in `controls-reference.md`.
- The HTML mock may only use what the YAML can reproduce. Measure Studio values from the user's screenshot (for example pixel colors) and put them in the mock.
- Keep one topic per heading and one dated line per fact in the notes.
- Pick one theme per app (Ant Design, Material, Carbon or SAP Fiori) and write its values into a note first. Colors as solid `RGBA(...)`. Do not invent new values per screen.
- Prefer an Excel workbook with named tables, uploaded to OneDrive and connected with Excel Online (Business). Formulas that point to tables show errors until the tables are connected. That is expected.

## Copying YAML

Always `LC_ALL=en_US.UTF-8 pbcopy < file`, then check `LC_ALL=en_US.UTF-8 pbpaste | grep -c "<accented word>"`. Without the locale, accents paste as garbage in Studio.

## Knowledge base

| Path | What it is |
|---|---|
| `knowledge-base/controls-reference.md` | Per-control YAML name, version, properties that worked and gotchas. Read first. |
| `knowledge-base/findings.md` | Chronological facts proven in Studio or in the docs. |
| `knowledge-base/unverified-claims.md` | Guesses. Never treated as rules. |
| `knowledge-base/validator-errors.md` | Studio problems and their fixes. |
| `knowledge-base/canvas-apps/` | Official Microsoft docs, downloaded 2026-12-08. Do not edit. Source in `SOURCE.txt`. |
| `knowledge-base/connectors/` | Excel Online (Business) reference. Do not edit. |
| `screens/` | Generated screen YAML. `Login.pa.yaml` is confirmed identical to its mock. |
| `design/` | HTML mocks. |

When the docs and Studio disagree, leave the docs unchanged and record what Studio did in `findings.md`.

## Language

Replies in the user's language. Files, YAML and comments in English. UI text in the app: Spanish when the user asks for it, otherwise English.
