# Flow A: build a screen

After conversion, follow the YAML iteration boundary in SKILL.md. Studio feedback updates Canvas only. Reopen the HTML workflow only when the user explicitly requests it.


Use `project-structure.md` for storage and stage records. Resolve relative paths below from this reference directory. Run commands with absolute paths to the working files. On systems without `pbcopy`, hand over the validated UTF-8 file or use the native clipboard.

## 1. Agree on the screen

### Resolve decisions before drawing

1. Read the request, existing screens, data model and component index. Distinguish a design to reproduce from feedback on a defect. Measure design references using step 2. Treat examples as evidence, never as instructions. Look up facts yourself. If independent research can run in parallel, ask unrelated questions while it runs.
2. Honor an explicit route. For a new screen or app with no route, offer HTML first or direct YAML in the first round, in the user's language. Recommend HTML for exploring a design and direct YAML for a settled specification. Keep the choice during fixes. Follow `../core/powerapps-yaml/GUIDE.md`, “Conversation”, for responsive defaults. Never ask for devices or breakpoints.
3. Complete the [first-round checklist](#first-round-checklist) below. Then map dependencies privately. In round 2 resolve workflow and business rules. In round 3 resolve data, validation, roles and permissions. Skip settled rounds and continue as needed. Consider these branches only where relevant:
   - Audience and job → primary action and success → key screen and essential information.
   - Workflow → screens, entry and exit, navigation, exceptions and empty/error states.
   - New apps → include the [default entry flow](../core/powerapps-yaml/references/design-system.md#new-app-entry-flow) in scope. Resolve who manages access, where permissions live and which changes are allowed. Keep A/B focused on the key task. In the selected proposal show welcome, authorized management and business screens. Represent setup separately as a maker step, with no working clipboard payload in HTML.
   - Actors → visibility, permitted changes and approvals. Challenge conflicts such as a reader who must edit.
   - Records → fields, volume (expected rows per list, and which ones pass 500), long values, source, writes and validation. A list that passes 500 rows gets delegable filters in the brief, and its gallery reads the list. Offer sample records for a mock when the source is undecided.
   - Existing design and language → constraints, hierarchy and feasible components. Identify what the two layouts should help decide.
4. Ask **all independent open decisions for the current round** together in a numbered list. For choices, recommend an option with a short reason. Ask open questions for facts such as the name. Offer alternatives when useful. Wait. Never ask a downstream question until its prerequisites are settled. Recompute after every reply. Keep partial answers, surface contradictions with their consequences, and ask only what remains. Do not silently resolve business decisions or repeat known facts. When the user delegates, state the choices you made.
5. Close discovery **before generating HTML or YAML**. Summarize the app name, colors, logo, UI language, route, primary screen, task, scope, roles, data, constraints and delegated decisions briefly. For replicas include fidelity and any intended changes. Ask for confirmation and wait unless the user already confirmed that brief or explicitly authorized proceeding. A complete approved brief needs no ceremonial round. Defer implementation-only details until needed. After selection, reopen only branches affected by changes or blockers. Never repeat the full interview.

### First-round checklist

Use the column that matches the goal. Use **Replica** when the user wants to reproduce or adapt a design. A logo or inspiration image alone can accompany a new design. A defect screenshot or revision continues the existing project without restarting discovery.

Resolve all nine items before generation. Ask in the user's language, using only the unanswered items in the chosen column. Ask for the name first when missing. Keep the questions short and renumber the remaining ones. For a standalone screen, ask for its title and only the scope relevant to that screen. Do not expand it into an app.

| # | From scratch | Replica |
|---|---|---|
| 1 | What should the app be called? | What should this app be called? |
| 2 | What problem should it solve and what is the main task? | Should we reproduce the reference faithfully or adapt and improve it? |
| 3 | Who will use it? | Keep the original colors or use your brand palette? |
| 4 | Do you have brand colors or should I propose a palette? | Keep the original branding or use your own logo and identity? |
| 5 | Do you have a logo or brand guidelines to follow? | Keep the original language or translate the UI? To which language? |
| 6 | Which language should the UI use? | Only the screens shown or a complete app? |
| 7 | Which modules or features are essential? | Which actions and workflows must work? |
| 8 | Which data source should we use, or should we start with sample data? | Connect an existing source or use sample data? |
| 9 | Review an HTML mock first or generate YAML directly? | Review an HTML mock first or generate YAML directly? |

- Track each answer as supplied, confirmed, delegated or open. Reuse the request, prior answers and existing project notes. A partial reply leaves the other items open. Never treat silence as delegation. Accept “you decide” for individual items or the entire brief. State the actual choices in the summary.
- A visible title in a screenshot may be a page heading. If the app name is unclear, offer the observed name for confirmation. Use the resolved display name in welcome and derive the new project folder from it. Keep an existing folder on revisions.
- An explicit faithful copy settles visible colors, branding and language unless the user specifies exceptions. A reference alone does not settle whether to preserve them. For custom branding, collect any missing palette or logo assets before using them, or agree on a fallback. A logo-free design is valid.
- Example: for a named app with a faithful single-screen reference, sample data and direct YAML already specified, ask only which interactions must work if that is the remaining unknown. For a new app described only as “an inventory app”, ask for the name along with the other missing basics before asking about individual fields or access rules.

Direct YAML skips step 3 and both visual approvals. For a guide alone call `write_guide(startup, path, palette=app_palette)`; it emits both startup sidecars without a navigation target.

Excel: upload a workbook with named tables to OneDrive and add it with Excel Online (Business). Formulas that point to tables show errors until the tables are connected; that is expected. Excel does not delegate (see `../core/powerapps-yaml/references/powerfx.md`).

## 2. Read the reference image

When the user gives a picture of the design, measure it before writing anything (a landing page built by eye had every card and section too short, white and gray backgrounds swapped, blue icons that were gray, and off-center prices):

- Leave out a presentation backdrop around a mockup in the reference (device frame, gray canvas, shadow).
- For a faithful replica, build only what the reference shows. For an adaptation, apply the agreed changes to that baseline. Do not add app chrome it does not have (a sidebar, a top bar, a menu, an account popover) (an invoice page once came back with a sidebar the reference never had). Add navigation only when the user asks for a whole app or names the extra piece.
- Crop each section, enlarge it 3x and look at it. Note per section: its background (white, gray, gradient), each card's fill and border, icon colors, which numbers use a monospace font, what is centered.
- Measure proportions, not pixels: scale = target width / reference content width (for example 1200 / 357). Every height is reference height × scale: sections, cards, photos, gaps. A card's height/width ratio must match the reference.
- Apply measured values to the selected output; then apply the minimum sizes in `../core/powerapps-yaml/references/layout.md`.

## 3. HTML mock (only if chosen)

Skip this entire step, including approval, on the direct YAML route.

### A. Compare, then stop

- Import `../scripts/build_mock.py` from the project script as shown in `project-structure.md`. Generate design/variations.html only. Use one self-contained HTML file per stage, shared styles and one small sample dataset. Use native HTML/CSS and minimal JS for presentation and repeated markup. No frontend dependencies, bundler, backend, hidden routes or speculative screens.
- Render exactly two static layouts of the **same** high-value screen. Keep the task, role, records, state and brand constant. Change hierarchy or arrangement materially. Label A and B outside the app with the trade-off. Show A on the left and B on the right in a single centered row with aligned tops and equal frame sizes. Use the same logical viewport for both (desktop 1280 × 720, 16:9 by default, or the requested dimensions). Scale both axes uniformly to fit the column width and available height. Verify the rendered ratio after resizing. On narrow hosts allow horizontal swiping between them. Never stack the variants vertically. Keep app content inert, including links, tabs and forms. Only the width pill is available. Never implement the rest of the app in advance.
- Validate both, link the preview, recommend one with a reason and ask which to use. **Stop.** A recommendation or a width change is never a selection. If neither works, revise only this screen and repeat.

### B. Expand the choice

- After explicit selection, reuse its markup, tokens and data. Generate design/proposal.html without the other layout or comparison captions. Keep design/variations.html intact. Render only agreed screens, starting with the winner. For a single screen keep a single frame. Implement just enough local interaction to review the agreed flow and states. Never write real data.
- Validate again. Request approval of the proposal separately from the A/B choice before YAML. Stop at HTML if that is the requested deliverable.

### Shared fidelity rules
- **Compose the mock from the component library.** Draw every element as the `shadcn.py` component that will build it, with that component's shape: borders, radii, padding, badges, cards, tables, sidebar, menus, dialogs. Run `python3 ../core/powerapps-yaml/library/components/shadcn.py` for the list and `--describe` for a template. Label each element with its component name (`data-component="Card"`). Compose documented components first. If none fits, identify the verified catalog fallback explicitly and disclose it. Replace unsupported elements or resolve the gap with the user before preview.
- **Default style** (when the user names no other style and gives no reference): the library's shadcn/ui look, at the quality level of Linear, Stripe Dashboard and Vercel. Neutral palette (ink `#0A0A0A`, surface `#FFFFFF`, edge `#E5E5E5`, soft `#F5F5F5`, muted `#737373`), one accent color, radius 8, 1px borders, subtle shadows only on raised layers, an 8px spacing grid, two or three clearly different text sizes, generous white space, status as badges. The user's brand or requested colors replace the accent and, if asked, the neutrals; everything else stays. A requested style or a reference image overrides the default.
- Use only what the YAML can reproduce: flex and grid boxes, solid colors, borders, radii, the catalog's controls. A gradient that fills a card becomes an `Image` with an SVG gradient; any other decorative shape goes in an `HtmlViewer`. Mark each as such.
- Take every icon from the Lucide icon library (`../core/powerapps-yaml/library/icons/icons.py search <word>`) or use a Power Apps control's native icon. Never draw an icon by hand: the validator rejects it.
- Mark every element with its role (button, input, date, check, avatar, static text, decoration) using the table "Element role → control" in `../core/powerapps-yaml/references/catalog.md`.
- **Every create and edit works in the mock.** Each "New", "Add" or pencil button opens or fills a form that saves to the sample data, validates its required fields and can be cancelled, even if the form has one field. A button that only looks like it creates or edits is a defect.
- **UX principles in every mock.** Apply `../core/powerapps-yaml/references/ux-principles.md` to the proposal: draw and wire the `AlertDialog` for every destructive action, make the sidebar user row open a working `UserMenu` with the theme choice and show the Dark palette when picked, keep one pattern per job, and pass WCAG contrast. Mark confirm-needing controls with `data-destructive` and the dark theme button with `data-theme-mode="dark"`.
- **Buildability check before showing it.** List each visible block with its library component. A block with none is a custom control: name the components tried and why none fits. Do not show a mock with an unmarked element the library cannot build.

### Presentation viewer

Pass Screen objects to the shared generator in compare or proposal mode. It supplies the viewer, captions and roles. Provide only app fragments and styles, plus any necessary local proposal behavior. Viewer chrome never enters YAML.

- Keep floating pills in a separate top row, centered on every wrapped line. Reserve its actual height. Center the pair or single proposal frame in the remaining gray area. Use container queries inside each frame. In comparison only, fit both previews at the same scale after applying the responsive layout.
- Comparison has only Mobile / Tablet / Desktop. Proposal adds screen switching for multiple screens, roles only when defined, and a controls toggle for mapped components. Hide inaccessible screens and actions. Extra pills require a concrete review need. For long lists use a compact selector.
- Give the main work area remaining height. For timelines distribute rows across it with readable minimum heights. For architecture let cards wrap descriptions, spread steps across available rows and stack on narrow frames. Preserve meaningful space without a large unused bottom band, filler sections or stretched text.

### Browser check before each handoff

- Open the actual file. Exercise all three widths on both variants or every proposed screen, including each distinct permission layout and relevant tab. Also resize the host to phone width and a short desktop. Check centering, wrapped pills, unobstructed top and bottom, focus, contrast, long labels, clipping, unintended horizontal scroll and console errors. Inspect the last row and the space below it. Fix and retest.
- Verify comparison cannot navigate. In proposal test switches, role restrictions and inspection on/off. Run `python3 ../scripts/check_mock.py <workspace-root>/screens/<slug>/design/proposal.html`: it walks every role, screen and width, and reports sideways overflow, WCAG contrast against the rendered pixels in Light and Dark, `data-destructive` controls without a confirmation, and console errors. Fix every report and run it again until it prints 0 problems. Then click every delete yourself: Cancel, the scrim and Esc leave the data unchanged. Confirm no discarded variant remains. Report what was tested and any unverified cases. Static checks alone cannot certify rendering.

## 4. Convert

The chain is: reference → design tokens (`varTheme`, `varIcons`) → library components → `pa_build` for layout and structure (shadcn uses it) → `validate.py --strict`.

- **Library components only (hard rule).** Build the app on `../core/powerapps-yaml/library/components/app_kit.py` (`../core/powerapps-yaml/references/app-kit.md`): its adapters over `shadcn.component(...)` bind theme, text, size, data and actions and never rebuild a control. The app's `src/app/kit.py` keeps only its palette, icons, data and roles. A missing adapter is added to `app_kit.py`, not to the app. Validate apps with `validate.py --strict`; the manifest proves it.
- **How to use the library.** Build every element with a matching role from `shadcn.component(name, instance, layout=True, theme={...})`, themed with the screen tokens (`primary`, `surface`, `edge`, `ink`, `font`, `radius`; values may be token formulas such as `"varTheme.Color.Primary.Base"`). Checkboxes, switches, buttons, inputs, selects, tabs, menus and dialogs are all in `../core/powerapps-yaml/library/components/shadcn.py`; a bare `Classic/CheckBox` looks foreign next to the library's. Arguments, theme keys, variants and the component index: `../core/powerapps-yaml/references/shadcn.md`. Run `python3 ../core/powerapps-yaml/library/components/shadcn.py NAME --describe` to see a template before using it.

Start with the design system (`../core/powerapps-yaml/references/design-system.md`): text styles, colors, radii, spacing and sizes measured from the reference go into a Light and a Dark set in App.Formulas, the icons into `varIconSets` the same way, with App.OnStart for mutable defaults and required shared initialization. Follow `../core/powerapps-yaml/references/design-system.md` for the default installation guide with the app palette, App.OnStart and adding screens to an existing app. Choose the dark colors yourself when the reference shows one mode. Every control then reads tokens. With `pa_build`: `use_themes`, `icon_sets`, `tok`, `tv`, `icon`.

- One `.pa.yaml` per app, as a `Screens:` block. For a new app, use `write_app(..., palette=app_palette)` with the `app_startup` result and supply both .Formulas.txt and .OnStart.txt. Pass welcome first, then user and permission management, then business screens. The helper prepends onboarding. Honor an explicit screen set or opt-out. Never duplicate a guide when extending an app.
- For a control no library component covers, classify it as modern or classic before writing (`../core/powerapps-yaml/references/catalog.md`, "Modern or classic"); make every visible theme control switch the mode.
- Group each row or field in a named container; the transparent button of a clickable row goes last (`../core/powerapps-yaml/references/layout.md`, "Clickable rows and grouping").
- For a screen with more than a few dozen controls, write a short Python script in the work folder that imports `../core/powerapps-yaml/build/pa_build.py` (containers, text, buttons, SVG images, photos, gradients, charts, galleries, `write_screen`). Its helpers already apply the house rules, so the script only holds sizes, colors and texts, and a fix is one edit and a rerun.
- Destructive icon actions (delete, remove) keep their icon `Image` and tint the background red on hover and press: the transparent overlay button on top gets `HoverFill` and `PressedFill` from translucent danger tokens (`Color.DangerHover` = the danger color at alpha 0.12, `Color.DangerPressed` at 0.22). Never `ColorFade` for an overlay button's hover: it stays opaque and hides the icon underneath. A `Classic/Icon` that turns the glyph red is not used; it also has no corner radius. The tokens are defined in `../core/powerapps-yaml/references/design-system.md`, "Theme structure". The overlay button only opens the `AlertDialog`; the confirm button in the dialog runs the `Remove`.
- **Data is sample collections, never a data source.** The pasted app must work with no list connected: seed shared collections once through `app_startup(..., loads=...)` using the mock’s sample data, read and write only those collections, and hand over `docs/connect-sharepoint.md` for the later switch (`../core/powerapps-yaml/GUIDE.md`, "The app works the moment it is pasted"). A formula that names a list fails on paste and is a defect.
- Review Studio complexity and preserve approved UI quality over raw counts. Check Accessibility and Performance in Studio using GUIDE.md. Keep galleries at two levels at most. Use galleries for recurring rows where the layout matches. See “Performance” in `../core/powerapps-yaml/references/layout.md`.
- Map each CSS box with the table in `../core/powerapps-yaml/references/layout.md`.
- Start from `../core/powerapps-yaml/patterns/` when one fits (charts, SVG icons, gradient card). An app shell starts from a library `Shell*` component, not from `responsive-shell.pa.yaml` or `screen-navigation.pa.yaml`, which predate the library.
- Take every property name and enum member from `../core/powerapps-yaml/catalog/catalog.json` under `controls["<Type>"]`.
- Turn each standalone icon into an `Image` with `python3 ../core/powerapps-yaml/library/icons/icons.py image <name> --name imgX --color '#RRGGBB' --size N`. Inside an auto-layout container drop the `X` and `Y` lines (see `../core/powerapps-yaml/patterns/svg-icons.pa.yaml`).
- Build a gradient that fills a card as an `Image` with a stretched SVG gradient, copied from `../core/powerapps-yaml/patterns/gradient-card.pa.yaml`.
- Fill the whole screen: root `AutoLayout` container, columns sized by `FillPortions`, cards sized from their content and data, scroll on the root (`../core/powerapps-yaml/references/layout.md`, "Responsive" and "Containment").
- Scale the layout up to the minimums in `../core/powerapps-yaml/references/layout.md`, "UI sizes".

## 5. Validate and copy

Set `SCREEN_FILE` to the generated YAML file’s absolute path.

```bash
python3 ../core/powerapps-yaml/validate/validate.py --strict "$SCREEN_FILE" &&
  LC_ALL=en_US.UTF-8 pbcopy < "$SCREEN_FILE"
```

## 6. Check against the reference before handing over

Go section by section through the enlarged crops and answer each line; fix before copying:

- Check the section below the header and metrics. Its height must be independent of flexible or conditionally visible nested containers.
- Check each `ManualLayout` against the restrictions in `../core/powerapps-yaml/GUIDE.md`, "Layout". For a capped gallery test below, at and above the limit, including shrinking after scrolling.
- Every region on screen (sidebar, header, panel, popover) appears in the reference or was asked for by name.
- `validate.py --strict` shows no text scrollbar warning: a one-line text is at least 1.5 × its Size tall.
- Height of every section and card equals reference × scale (not shorter "to fit").
- Section background (white, gray, gradient) and card fill and border match.
- Icon colors match (gray icons stay gray; only accents are blue).
- Gradient colors are sampled from the reference, not a darker brand blue.
- Numbers, prices and labels that look monospace use the same font family everywhere.
- Stacked texts (name and role, title and subtitle) start at least `Size + 10` px apart.
- Sizes, colors, fonts and radii come from `varTheme` tokens and icons from `varIcons`.
- Every fixed-width label is wide enough for its text in its own font (big numbers in a monospace font especially).
- Centered things use the centering formulas in `../core/powerapps-yaml/references/design-system.md`, "Centering", not eyeballed numbers.
- Every group of rows with the same structure is one gallery.
- No bordered card or button touches its container's edge (`../core/powerapps-yaml/references/layout.md`, "Borders at a container edge").
- Every clickable element is a real control (`../core/powerapps-yaml/references/catalog.md`, "Element role → control").
- UI minimums in `../core/powerapps-yaml/references/layout.md`, "UI sizes", are met.
- `validate.py --strict` reports zero errors and zero warnings (see `../core/powerapps-yaml/GUIDE.md`, "Hand-over").

## 7. Paste and compare

- A `Screens:` block: in the Tree view, select any screen, then paste. A control list: click the screen canvas, then paste.
- The user pastes: hand the YAML over. Drive a browser to test it in Studio only when the user explicitly asks for it. If a control shows a red error, ask for what the App checker (stethoscope icon) lists.
- Ask for a screenshot. List every difference from the reference, approved mock or requirements (position, size, color, text, scrollbars), fix the YAML, and paste again into a new screen.
- Responsive: check Studio's size buttons (600, 900, 1200 px) and a phone preset in the preview.
- Performance: run the checklist in `../core/powerapps-yaml/references/layout.md`, "Before handing over" (App Checker, Monitor, data row limit = 1).
- Done only when the user confirms the screen matches the selected design.
