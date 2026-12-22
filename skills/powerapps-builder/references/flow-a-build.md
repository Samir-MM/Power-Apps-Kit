# Flow A: design and build a screen

For a reference image, an approved mock, a standalone screen or one that no template fits. An app of records starts from a spec instead (`../core/powerapps-yaml/references/app-spec.md`) and only needs the interview. Paths are relative to this folder. Stages are recorded as in `project-structure.md`.

## 1. Agree on the screen

1. Read the request, the project and any image. Look facts up yourself. Tell a design to reproduce from a screenshot of a defect: a defect continues the project without discovery.
2. Interview the user in the format of [user-messages.md](user-messages.md#interview): the first round before generating HTML, a spec or YAML, then the rounds the app needs. Follow only the relevant branches.
3. Close with its summary and ask for confirmation unless they already gave it. Later changes reopen only what they touch.

A faithful copy settles colors, branding and language; a reference or a logo alone does not. An app without a logo is valid. For a standalone screen ask its title and the scope of that screen.

## 2. Read the reference image

- Leave out what surrounds the design: device frame, shadow, backdrop.
- A faithful replica has only what the reference shows: no extra sidebar, top bar or menu. An adaptation applies the agreed changes to that base.
- Crop each section, enlarge it 3x and note background, card fill and border, icon colors, monospace numbers and what is centered.
- Measure proportions: scale = target width / reference width, and every height is reference height × scale. Then apply the minimums in `../core/powerapps-yaml/references/layout.md`, "UI sizes".

## 3. Compare two layouts (only if chosen)

`design/variations.html`, from `../scripts/build_mock.py` (`project-structure.md` has the script): two static layouts of the **same** key screen, with the same data, role and brand, materially different in hierarchy. Side by side at the same scale, never stacked, only the width control works. Say the trade-off of each, recommend one, ask, and **stop**.

The winner is built as the app (step 4), never as a second mock.

### Rules of a mock

- Draw each element as the library component that will build it and name it in `data-component`. Use only what YAML can reproduce: flex and grid boxes, solid colors, borders, radii, SVG gradients. An element the library cannot build is settled with the user before showing it.
- Without another style or reference: ink `#0A0A0A`, surface `#FFFFFF`, edge `#E5E5E5`, soft `#F5F5F5`, muted `#737373`, one accent, radius 8, 1 px borders, 8 px grid, two or three text sizes, generous space.
- Lucide icons only. Follow `../core/powerapps-yaml/references/ux-principles.md`.
- Give the work area the remaining height; no empty band at the bottom, no filler.
- Before showing it run `python3 ../scripts/check_mock.py <variations.html>` to 0 problems (both variants, every width: overflow, contrast, console). Then open it: last row, long labels, short window.

## 4. Convert

reference → tokens → template or library components → `pa_build` layout → `validate.py --strict`. The rules are in `../core/powerapps-yaml/GUIDE.md`.

- For each agreed screen check first whether a template fits (`../core/powerapps-yaml/references/templates.md`); choose its layout from the brief or the mock, never always the same.
- Theme colors, sizes, radii and icons measured from the reference go into Light and Dark sets (`../core/powerapps-yaml/references/design-system.md`). If it shows one mode, choose the other yourself.
- The project's `src/` holds only palette, icons, data, roles and screens; adapters live in `app_kit.py`. Write the app with `write_app(..., palette=...)`: welcome, users, then business screens.
- Property names and enums come from the catalog. CSS boxes map with the table in `../core/powerapps-yaml/references/layout.md`. Start charts and gradient cards from `../core/powerapps-yaml/patterns/`.
- An icon button that deletes tints its background with `Color.DangerHover` and `DangerPressed`, never `ColorFade`, and opens the confirmation; the dialog's button deletes.
- Excel: tables in OneDrive through Excel Online (Business); formulas show errors until connected, and nothing delegates.

## 5. Validate

`python3 ../core/powerapps-yaml/validate/validate.py --strict output/<App>.pa.yaml`, to 0 errors and 0 warnings.

## 6. Preview and approval

`python3 ../core/powerapps-yaml/build/preview.py output/<App>.pa.yaml` writes `design/preview.html`: the built app running in a browser. Compare it with the enlarged crops at every width, go through each flow (every form saves and can be cancelled, each delete asks first), then ask for approval and **stop**. Report what its bar counts as not reproduced.

- Every region appears in the reference or was asked for.
- Section and card heights equal reference × scale; backgrounds, fills and borders match.
- Gray icons stay gray; gradients are sampled from the reference; monospace text keeps its font.
- Centered things are centered with formulas; fixed-width labels fit their longest text.
- The section below the header does not depend on a nested or conditional height. Lists were tried below, at and above their cap.

## 7. Paste and compare

- Once approved, hand it over with the [final report](user-messages.md#final-report).
- `Screens:` block: select any screen in the tree view and paste. Control list: click the canvas and paste. The user pastes; use a browser on Studio only when they ask.
- Ask for a screenshot and, on a red error, for what the App checker lists. List every difference, fix the generator and paste into a new screen.
- In the preview try 600, 900 and 1200 px and a phone. Performance: `../core/powerapps-yaml/references/layout.md`, "Before handing over".
- It is done when the user confirms it.
