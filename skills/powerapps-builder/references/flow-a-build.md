# Flow A: design and build a screen

For a reference image or video, an approved mock, a standalone screen or one that no template fits. An app of records starts from a spec instead (`../core/powerapps-yaml/references/app-spec.md`) and only needs the interview and step 2. Paths are relative to this folder. Stages are recorded as in `project-structure.md`.

## 1. Agree on the screen

1. Read the request, the project and any image. Look facts up yourself. Tell a design to reproduce from a screenshot of a defect: a defect continues the project without discovery or inventory.
2. Interview the user in the format of [user-messages.md](user-messages.md#interview): the first round before generating HTML, a spec or YAML, then the rounds the app needs. Follow only the relevant branches.
3. Write the inventory (step 2) and run `python3 ../scripts/check_inventory.py --plan <project>/docs/inventory.yaml` to 0 problems.
4. Send the [summary to confirm](user-messages.md#summary-to-confirm) with its differences, and **stop**. Later changes reopen only what they touch.

A faithful copy settles colors, branding and language; a reference or a logo alone does not. An app without a logo is valid. For a standalone screen ask its title and the scope of that screen.

## 2. Inventory

`docs/inventory.yaml` lists, view by view, every element with its component and what each click opens. `python3 ../scripts/check_inventory.py --help` has the format. Keep it in proportion: a one-screen request has one view, plus one for each panel that opens.

| Source | Where the views come from |
|---|---|
| Video | One frame per second (`ffmpeg -i <video> -vf fps=1 s%03d.png`) and every click with what it opens: panel, menu, calendar or page. Two frames far apart hide the panel between them. Then one sharp frame per view (`ffmpeg -ss <second> -i <video> -frames:v 1 view.png`) |
| Image | Everything visible, crop by crop. It does not show what a click opens: propose it, or ask when it changes the scope |
| Description | The tasks of the brief, one by one, plus the look chosen in the interview. Open that link, image or product and note its structure; if you cannot see it, say so and ask for a capture |

- **Library first.** For each element ask by what the person does with it, `python3 ../core/powerapps-yaml/library/components/choose.py <need>`, read when to use each answer and when not, then look in `app-kit.md`, and write that name in `component`. `--plan` prints the same lines for all the chosen ones: read them again. `custom: <reason>` only when neither has it.
- **Several sections, roles or a dashboard:** read `../core/powerapps-yaml/references/complex-ui.md` before the inventory. It has the recipe by kind of work and what goes in each zone.
- **No silent simplification.** A simpler control than the reference, a part left out or a click that will do something else is a `difference`, in one sentence for the user.
- Names: the plan accepts an empty `control`, but `screen`, `click` and `opens` need the name you will give them. After each build fill in and correct them: `write_app` numbers the screens by their order (`scrOrders` becomes `scr2Orders`, and `scr3Orders` when another goes before).

### Measure the reference

- Leave out what surrounds the design: device frame, shadow, backdrop.
- A faithful replica has only what the reference shows: no extra sidebar, top bar or menu. An adaptation applies the agreed changes to that base.
- Crop each section, enlarge it 3x and note background, card fill and border, icon colors, monospace numbers and what is centered.
- Write down five measures before building: table row height, body text size and weight, chip height, sidebar width and the gray of its selected item. They decide whether the result looks like the reference (`../core/powerapps-yaml/references/ux-principles.md`, "Professional finish").
- Measure proportions: scale = target width / reference width, and every height is reference height × scale. Then apply the minimums in `../core/powerapps-yaml/references/layout.md`, "UI sizes".

## 3. Compare two layouts (only if chosen)

`design/variations.html`, from `../scripts/build_mock.py` (`project-structure.md` has the script): two static layouts of the **same** key screen, with the same data, role and brand, materially different in hierarchy. Side by side at the same scale, never stacked, only the width control works. Say the trade-off of each, recommend one, ask, and **stop**.

The winner goes straight into the complete app (step 4), never into a second mock.

### Rules of a mock

- Draw each element as the library component that will build it and name it in `data-component`. Use only what YAML can reproduce: flex and grid boxes, solid colors, borders, radii, SVG gradients. An element the library cannot build is settled with the user before showing it.
- What the reference leaves open: ink `#0A0A0A`, surface `#FFFFFF`, edge `#E5E5E5`, soft `#F5F5F5`, muted `#737373`, one accent, radius 8, 1 px borders, 8 px grid, two or three text sizes, generous space.
- Lucide icons only. Follow `../core/powerapps-yaml/references/ux-principles.md`.
- Give the work area the remaining height; no empty band at the bottom, no filler.
- Before showing it run `python3 ../scripts/check_mock.py <variations.html>` to 0 problems (both variants, every width: overflow, contrast, console). Then open it: last row, long labels, short window.

## 4. Build the complete app

Every agreed screen and every panel, in one `src/build_app.py`. Start with the densest screen, because its corrections serve the rest.

reference → tokens → template or library components → `pa_build` layout. The rules are in `../core/powerapps-yaml/GUIDE.md`.

- For each agreed screen check first whether a template fits (`../core/powerapps-yaml/references/templates.md`); choose its layout from the brief or the mock, never always the same.
- Theme colors, sizes, radii and icons measured from the reference go into Light and Dark sets (`../core/powerapps-yaml/references/design-system.md`). If it shows one mode, choose the other yourself.
- The project's `src/` holds only palette, icons, data, roles and screens; adapters live in `app_kit.py`. Write the app with `write_app(..., palette=..., lang="es" or "en", decimal_comma=True or False)`, the language people will see and the decimals of the user's Power Apps: welcome, users, then business screens.
- Property names and enums come from the catalog. CSS boxes map with the table in `../core/powerapps-yaml/references/layout.md`. Charts are library components (`../core/powerapps-yaml/references/shadcn.md`, "Charts"). Start gradient cards from `../core/powerapps-yaml/patterns/`.
- An icon button that deletes tints its background with `Color.DangerHover` and `DangerPressed`, never `ColorFade`, and opens the confirmation; the dialog's button deletes.
- Excel: tables in OneDrive through Excel Online (Business); formulas show errors until connected, and nothing delegates.

## 5. Check it

The complete app passes all of this before the user sees the HTML. From the project folder, with `<skill>` as the folder of `SKILL.md`:

```bash
python3 <skill>/core/powerapps-yaml/validate/validate.py --strict output/<App>.pa.yaml    # 0 errors, 0 warnings
python3 <skill>/core/powerapps-yaml/build/preview.py output/<App>.pa.yaml                 # design/preview.html
python3 <skill>/scripts/check_inventory.py design/preview.html docs/inventory.yaml       # nothing missing, hidden or cut
python3 <skill>/scripts/compare_reference.py design/preview.html <reference.png> --name <view> --crop X,Y,W,H --click <control>   # each view
```

- Look yourself at what `check_inventory.py` leaves "by eye".
- `compare_reference.py` writes a picture with both sides at the same size. List the differences in density, weight, color, lines, chips and alignment, fix the generator and repeat until what remains is a decision (brand, data, a function left out).
- Without an image to copy, go through `../core/powerapps-yaml/references/ux-principles.md`, "Professional finish", instead.
- Go through each flow at every width: every form saves and can be cancelled, each delete asks first. That the flows work does not prove that it looks right.
- In the preview try 600, 900 and 1200 px and a phone. Performance: `../core/powerapps-yaml/references/layout.md`, "Before handing over".
- Every region appears in the reference or was asked for.
- Section and card heights equal reference × scale; backgrounds, fills and borders match.
- Gray icons stay gray; gradients are sampled from the reference; monospace text keeps its font.
- Centered things are centered with formulas; fixed-width labels fit their longest text.
- The section below the header does not depend on a nested or conditional height. Lists were tried below, at and above their cap.

## 6. Show the HTML for approval

Give the link to `design/preview.html`, the complete app with every screen and panel, ask for its approval and **stop**. Once approved, go to step 7.

- Say that it is the only approval: the complete app they receive for Studio is this same one. `build/preview.py` draws the HTML from the YAML in `output/`, so there is nothing left to design or build.
- Say what its bar counts as not reproduced, which differences remain, and that the HTML is not Studio: fonts, date pickers and some sizes may change.
- If they ask for a change, change the generator, build again, repeat step 5 and show the HTML again.

## 7. Hand over and compare in Studio

- Hand over the complete app, all its files at once, with the [final report](user-messages.md#final-report).
- `Screens:` block: select any screen in the tree view and paste. Control list: click the canvas and paste. The user pastes; use a browser on Studio only when they ask.
- Ask for a screenshot and, on a red error, for what the App checker lists. List every difference, fix the generator and paste into a new screen.
- It is done when the user confirms it.
