# Flow A: build a screen

Resolve relative paths below from this reference directory. Run commands with absolute paths to the working files. On systems without `pbcopy`, hand over the validated UTF-8 file or use the native clipboard.

## 1. Agree on the screen

Conversation defaults (responsive, no device questions, HTML mock or direct YAML): `../../powerapps-yaml/SKILL.md`, "Conversation". Choose breakpoints from the content and test narrow, medium and wide layouts. Infer the purpose, data and language where possible. Use inline sample data until a real source is connected. For a guide alone use installation_guide without a navigation target.

Excel: upload a workbook with named tables to OneDrive and add it with Excel Online (Business). Formulas that point to tables show errors until the tables are connected; that is expected. Excel does not delegate (see `../../powerapps-yaml/references/powerfx.md`).

## 2. Read the reference image

When the user gives a picture of the design, measure it before writing anything (a landing page built by eye had every card and section too short, white and gray backgrounds swapped, blue icons that were gray, and off-center prices):

- Build only what the reference shows. Do not add app chrome it does not have (a sidebar, a top bar, a menu, an account popover) (an invoice page once came back with a sidebar the reference never had). Add navigation only when the user asks for a whole app or names the extra piece.
- Crop each section, enlarge it 3x and look at it. Note per section: its background (white, gray, gradient), each card's fill and border, icon colors, which numbers use a monospace font, what is centered.
- Measure proportions, not pixels: scale = target width / reference content width (for example 1200 / 357). Every height is reference height × scale: sections, cards, photos, gaps. A card's height/width ratio must match the reference.
- Apply measured values to the selected output; then apply the minimum sizes in `../../powerapps-yaml/references/layout.md`.

## 3. HTML mock (only if chosen)

Skip this entire step, including approval, on the direct YAML route.

- Plain HTML and CSS, one file per app, screens as sections.
- Use only what the YAML can reproduce: flex and grid boxes, solid colors, borders, radii, the catalog's controls. A gradient that fills a card becomes an `Image` with an SVG gradient; any other decorative shape goes in an `HtmlViewer`. Mark each as such.
- Draw standalone icons (not inside a button) as inline SVG from a real icon set that matches the design (Fluent, Material, Lucide, ...). Keep each icon's SVG: it becomes an `Image` control.
- Use Studio's real defaults (catalog `default` values, `ModernButton` primary color `#316ab7`), not invented ones.
- Mark every element with its role (button, input, date, check, avatar, static text, decoration) using the table "Element role → control" in `../../powerapps-yaml/references/catalog.md`. Leave out the presentation backdrop around a mockup.
- Get the user's approval before converting.

## 4. Convert

The chain is: reference → design tokens (`varTheme`, `varIcons`) → library components → `pa_build` for layout and structure (shadcn uses it) → `validate.py --strict`.

- **Library components first.** Build every element with a matching role from `shadcn.component(name, instance, layout=True, theme={...})`, themed with the screen tokens (`primary`, `surface`, `edge`, `ink`, `font`, `radius`; values may be token formulas such as `"varTheme.Color.Brand.Base"`), and fall back to raw catalog controls only when no component fits. Checkboxes, switches, buttons, inputs, selects, tabs, menus and dialogs are all in `../../powerapps-yaml/scripts/shadcn.py`; a bare `Classic/CheckBox` looks foreign next to the library's. Arguments, theme keys, variants and the component index: `../../powerapps-yaml/references/shadcn.md`. Run `python3 ../../powerapps-yaml/scripts/shadcn.py NAME --describe` to see a template before using it.

Start with the design system (`../../powerapps-yaml/references/design-system.md`): text styles, colors, radii, spacing and sizes measured from the reference go into a Light and a Dark set (`Set(varThemes, {Light, Dark})` then `Set(varTheme, If(varDarkMode, ...))`), the icons into `varIconSets` the same way, with one shared initialization block per app. Follow `../../powerapps-yaml/references/design-system.md` for the default installation guide with the app palette, App.OnStart and adding screens to an existing app. Choose the dark colors yourself when the reference shows one mode. Every control then reads tokens. With `pa_build`: `use_themes`, `icon_sets`, `tok`, `tv`, `icon`.

- One `.pa.yaml` per screen, as a `Screens:` block. For a new app, use `write_app(..., palette=app_palette)` with one shared `app_onstart` block. Include one unbranded guide first and only the requested business screens. Honor an explicit screen set or opt-out. Never duplicate a guide when extending an app.
- For a control no library component covers, classify it as modern or classic before writing (`../../powerapps-yaml/references/catalog.md`, "Modern or classic"); make every visible theme control switch the mode.
- Group each row or field in a named container; the transparent button of a clickable row goes last (`../../powerapps-yaml/references/layout.md`, "Clickable rows and grouping").
- For a screen with more than a few dozen controls, write a short Python script in the work folder that imports `../../powerapps-yaml/scripts/pa_build.py` (containers, text, buttons, SVG images, photos, gradients, charts, galleries, `write_screen`). Its helpers already apply the house rules, so the script only holds sizes, colors and texts, and a fix is one edit and a rerun.
- Destructive icon actions (delete, remove) keep their icon `Image` and tint the background red on hover and press: the transparent overlay button on top gets `HoverFill` and `PressedFill` from translucent danger tokens (`Color.DangerHover` = the danger color at alpha 0.12, `Color.DangerPressed` at 0.22). Never `ColorFade` for an overlay button's hover: it stays opaque and hides the icon underneath. A `Classic/Icon` that turns the glyph red is not used; it also has no corner radius. The tokens are defined in `../../powerapps-yaml/references/design-system.md`, "Theme structure".
- Map each CSS box with the table in `../../powerapps-yaml/references/layout.md`.
- Start from `../../powerapps-yaml/patterns/` when one fits (responsive shell, navigation, charts, SVG icons, gradient card).
- Take every property name and enum member from `../../powerapps-yaml/catalog/catalog.json` under `controls["<Type>"]`.
- Turn each standalone icon into an `Image` with `python3 ../../powerapps-yaml/scripts/svg_to_image.py icon.svg --name imgX --color '#RRGGBB' --width N --height N`. Inside an auto-layout container drop the `X` and `Y` lines (see `../../powerapps-yaml/patterns/svg-icons.pa.yaml`).
- Build a gradient that fills a card as an `Image` with a stretched SVG gradient, copied from `../../powerapps-yaml/patterns/gradient-card.pa.yaml`.
- Fill the whole screen: root `AutoLayout` container, columns sized by `FillPortions`, cards sized from their content and data, scroll on the root (`../../powerapps-yaml/references/layout.md`, "Responsive" and "Containment").
- Scale the layout up to the minimums in `../../powerapps-yaml/references/layout.md`, "UI sizes".

## 5. Validate and copy

Set `SCREEN_FILE` to the generated YAML file’s absolute path.

```bash
python3 ../../powerapps-yaml/scripts/validate.py --strict "$SCREEN_FILE" &&
  LC_ALL=en_US.UTF-8 pbcopy < "$SCREEN_FILE"
```

## 6. Check against the reference before handing over

Go section by section through the enlarged crops and answer each line; fix before copying:

- Check the section below the header and metrics. Its height must be independent of flexible or conditionally visible nested containers.
- Check each `ManualLayout` against the restrictions in `../../powerapps-yaml/SKILL.md`, "Layout". For a capped gallery test below, at and above the limit, including shrinking after scrolling.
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
- Centered things use the centering formulas in `../../powerapps-yaml/references/design-system.md`, "Centering", not eyeballed numbers.
- Every group of rows with the same structure is one gallery.
- No bordered card or button touches its container's edge (`../../powerapps-yaml/references/layout.md`, "Borders at a container edge").
- Every clickable element is a real control (`../../powerapps-yaml/references/catalog.md`, "Element role → control").
- UI minimums in `../../powerapps-yaml/references/layout.md`, "UI sizes", are met.
- `validate.py --strict` reports zero errors and zero warnings (see `../../powerapps-yaml/SKILL.md`, "Hand-over").

## 7. Paste and compare

- A `Screens:` block: in the Tree view, select any screen, then paste. A control list: click the screen canvas, then paste.
- The user pastes: hand the YAML over. Drive a browser to test it in Studio only when the user explicitly asks for it. If a control shows a red error, ask for what the App checker (stethoscope icon) lists.
- Ask for a screenshot. List every difference from the reference, approved mock or requirements (position, size, color, text, scrollbars), fix the YAML, and paste again into a new screen.
- Responsive: check Studio's size buttons (600, 900, 1200 px) and a phone preset in the preview.
- Done only when the user confirms the screen matches the selected design.
