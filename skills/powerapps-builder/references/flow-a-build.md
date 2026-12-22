# Flow A: design and build a screen

For a reference image, an approved mock, a standalone screen or one that no template fits. An app of records starts from a spec instead (`../core/powerapps-yaml/references/app-spec.md`) and only needs the checklist below. Paths are relative to this folder. Stages are recorded as in `project-structure.md`.

## 1. Agree on the screen

1. Read the request, the project and any image. Look facts up yourself. Tell a design to reproduce from a screenshot of a defect: a defect continues the project without discovery.
2. Ask every open question of the round together, numbered, with a recommended option and its reason, and wait. Round 1: the checklist. Round 2: workflow, exceptions, empty and error states. Round 3: records, fields, volume (which lists pass 500 rows), validation, roles and who manages them. Skip what is settled, follow only the relevant branches, and point out contradictions, such as a reader who must edit.
3. Close with a short brief: name, colors, logo, language, route, scope, main task, roles, data and what the user delegated. Ask for confirmation unless they already gave it. Later changes reopen only what they touch.

### First-round checklist

Resolve the nine before generating HTML, a spec or YAML. Ask in the user's language, only what is missing, the name first. For a standalone screen ask its title and the scope of that screen.

| # | From scratch | Replica |
|---|---|---|
| 1 | What should the app be called? | What should this app be called? |
| 2 | What problem should it solve and what is the main task? | Reproduce the reference faithfully or adapt and improve it? |
| 3 | Who will use it? | Keep the original colors or use your brand palette? |
| 4 | Do you have brand colors or should I propose a palette? | Keep the original branding or use your own logo and identity? |
| 5 | Do you have a logo or brand guidelines to follow? | Keep the original language or translate the UI? To which language? |
| 6 | Which language should the UI use? | Only the screens shown or a complete app? |
| 7 | Which modules or features are essential? | Which actions and workflows must work? |
| 8 | Which data source should we use, or should we start with sample data? | Connect an existing source or use sample data? |
| 9 | Review an HTML mock first or generate YAML directly? | Review an HTML mock first or generate YAML directly? |

- Silence is not delegation. "You decide" is, for one item or for all: state what you chose.
- A title inside a screenshot may be a page heading: offer it as the name and let the user confirm.
- A faithful copy settles colors, branding and language. A reference or a logo alone does not. An app without a logo is valid.
- Item 9 for an app made from a spec: the preview is always there, so do not ask.

## 2. Read the reference image

- Leave out what surrounds the design: device frame, shadow, backdrop.
- A faithful replica has only what the reference shows: no extra sidebar, top bar or menu. An adaptation applies the agreed changes to that base.
- Crop each section, enlarge it 3x and note background, card fill and border, icon colors, monospace numbers and what is centered.
- Measure proportions: scale = target width / reference width, and every height is reference height × scale. Then apply the minimums in `../core/powerapps-yaml/references/layout.md`, "UI sizes".

## 3. HTML mock (only if chosen)

### A. Compare, then stop

`design/variations.html`, from `../scripts/build_mock.py` (`project-structure.md` has the script): two static layouts of the **same** key screen, with the same data, role and brand, materially different in hierarchy. Side by side at the same scale, never stacked, only the width control works. Say the trade-off of each, recommend one, ask, and **stop**.

### B. Expand the choice

`design/proposal.html`, reusing the winner's markup and tokens: only the agreed screens, with enough interaction to review the flow. Every "New", "Add" or pencil opens a form that validates, saves to the sample data and can be cancelled. Ask for approval and stop. Show the maker's setup separately, with nothing to copy.

### Rules of a mock

- Draw each element as the library component that will build it and name it in `data-component`. Use only what YAML can reproduce: flex and grid boxes, solid colors, borders, radii, SVG gradients. An element the library cannot build is settled with the user before showing it.
- Without another style or reference: ink `#0A0A0A`, surface `#FFFFFF`, edge `#E5E5E5`, soft `#F5F5F5`, muted `#737373`, one accent, radius 8, 1 px borders, 8 px grid, two or three text sizes, generous space.
- Lucide icons only. Mark destructive controls with `data-destructive` and the dark theme button with `data-theme-mode="dark"`. Follow `../core/powerapps-yaml/references/ux-principles.md`.
- Give the work area the remaining height; no empty band at the bottom, no filler.
- Before showing it run `python3 ../scripts/check_mock.py <proposal.html>` to 0 problems (every role, screen and width: overflow, contrast, confirmations, console). Then open it: last row, long labels, short window, and each delete cancelled by Cancel, backdrop and Esc.

## 4. Convert

reference → tokens → template or library components → `pa_build` layout → `validate.py --strict`. The rules are in `../core/powerapps-yaml/GUIDE.md`.

- For each agreed screen check first whether a template fits (`../core/powerapps-yaml/references/templates.md`); choose its layout from the brief or the mock, never always the same.
- Theme colors, sizes, radii and icons measured from the reference go into Light and Dark sets (`../core/powerapps-yaml/references/design-system.md`). If it shows one mode, choose the other yourself.
- The project's `src/` holds only palette, icons, data, roles and screens; adapters live in `app_kit.py`. Write the app with `write_app(..., palette=...)`: welcome, users, then business screens.
- Property names and enums come from the catalog. CSS boxes map with the table in `../core/powerapps-yaml/references/layout.md`. Start charts and gradient cards from `../core/powerapps-yaml/patterns/`.
- An icon button that deletes tints its background with `Color.DangerHover` and `DangerPressed`, never `ColorFade`, and opens the confirmation; the dialog's button deletes.
- Excel: tables in OneDrive through Excel Online (Business); formulas show errors until connected, and nothing delegates.

## 5. Validate and copy

```bash
python3 ../core/powerapps-yaml/validate/validate.py --strict "$SCREEN_FILE" &&
  LC_ALL=en_US.UTF-8 pbcopy < "$SCREEN_FILE"
```

## 6. Check against the reference

`python3 ../core/powerapps-yaml/build/preview.py <App>.pa.yaml` runs the built app in a browser: compare it with the enlarged crops at every width before handing over.

- Every region appears in the reference or was asked for.
- Section and card heights equal reference × scale; backgrounds, fills and borders match.
- Gray icons stay gray; gradients are sampled from the reference; monospace text keeps its font.
- Centered things are centered with formulas; fixed-width labels fit their longest text.
- The section below the header does not depend on a nested or conditional height. Lists were tried below, at and above their cap.

## 7. Paste and compare

- `Screens:` block: select any screen in the tree view and paste. Control list: click the canvas and paste. The user pastes; use a browser on Studio only when they ask.
- Ask for a screenshot and, on a red error, for what the App checker lists. List every difference, fix the generator and paste into a new screen.
- In the preview try 600, 900 and 1200 px and a phone. Performance: `../core/powerapps-yaml/references/layout.md`, "Before handing over".
- It is done when the user confirms it.
