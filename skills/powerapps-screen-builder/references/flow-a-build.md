# Flow A: build a screen

Resolve relative paths below from this reference directory. Run commands with absolute paths to the working files. On systems without `pbcopy`, hand over the validated UTF-8 file or use the native clipboard.

## 1. Agree on the screen

Conversation defaults (responsive, no device questions, HTML mock or direct YAML): `../../powerapps-yaml/SKILL.md`, "Conversation". Choose breakpoints from the content and test narrow, medium and wide layouts. Infer the purpose, data and language where possible. Use inline sample data until a real source is connected. For a guide alone use installation_guide without a navigation target.

Excel: upload a workbook with named tables to OneDrive and add it with Excel Online (Business). Formulas that point to tables show errors until the tables are connected; that is expected. Excel does not delegate (see `../../powerapps-yaml/references/powerfx.md`).

## 2. Read the reference image

When the user gives a picture of the design, measure it before writing anything (a landing page built by eye had every card and section too short, white and gray backgrounds swapped, blue icons that were gray, and off-center prices):

- Leave out a presentation backdrop around a mockup in the reference (device frame, gray canvas, shadow).
- Build only what the reference shows. Do not add app chrome it does not have (a sidebar, a top bar, a menu, an account popover) (an invoice page once came back with a sidebar the reference never had). Add navigation only when the user asks for a whole app or names the extra piece.
- Crop each section, enlarge it 3x and look at it. Note per section: its background (white, gray, gradient), each card's fill and border, icon colors, which numbers use a monospace font, what is centered.
- Measure proportions, not pixels: scale = target width / reference content width (for example 1200 / 357). Every height is reference height × scale: sections, cards, photos, gaps. A card's height/width ratio must match the reference.
- Apply measured values to the selected output; then apply the minimum sizes in `../../powerapps-yaml/references/layout.md`.

## 3. HTML mock (only if chosen)

Skip this entire step, including approval, on the direct YAML route.

- Plain HTML and CSS, one file per app.
- **Compose the mock from the component library.** Draw every element as the `shadcn.py` component that will build it, with that component's shape: borders, radii, padding, badges, cards, tables, sidebar, menus, dialogs. Run `python3 ../../powerapps-yaml/scripts/shadcn.py` for the list and `--describe` for a template. Label each element with its component name (`data-component="Card"`). An element with no matching component is marked "raw control" or "not reproducible" and named to the user before approval.
- **Default style** (when the user names no other style and gives no reference): the library's shadcn/ui look, at the quality level of Linear, Stripe Dashboard and Vercel. Neutral palette (ink `#0A0A0A`, surface `#FFFFFF`, edge `#E5E5E5`, soft `#F5F5F5`, muted `#737373`), one accent color, radius 8, 1px borders, subtle shadows only on raised layers, an 8px spacing grid, two or three clearly different text sizes, generous white space, status as badges. The user's brand or requested colors replace the accent and, if asked, the neutrals; everything else stays. A requested style or a reference image overrides the default.
- Use only what the YAML can reproduce: flex and grid boxes, solid colors, borders, radii, the catalog's controls. A gradient that fills a card becomes an `Image` with an SVG gradient; any other decorative shape goes in an `HtmlViewer`. Mark each as such.
- Draw standalone icons (not inside a button) as inline SVG from a real icon set that matches the design (Lucide by default). Keep each icon's SVG: it becomes an `Image` control.
- Mark every element with its role (button, input, date, check, avatar, static text, decoration) using the table "Element role → control" in `../../powerapps-yaml/references/catalog.md`.
- **Buildability check before showing it.** List each visible block with its component (or raw control). Fix or mark every block without one. Do not show a mock with an unmarked element the library cannot build.

### Presentation viewer

The mock is shown in a viewer, not as a bare page:

- A light gray backdrop (`#F4F4F5`). The active screen sits centered on it as a white frame at the target width, with a soft shadow and a radius. Show one screen at a time.
- Floating pill groups over the backdrop, outside the frame:
  - **Screens** (one pill per screen) switch the screen shown.
  - **Roles** (one pill per role, only when the app has roles) show the screen as that role sees it: hidden buttons, read-only fields.
  - **Controls** toggles an outline and a small label on every element with its component name.
  - **Width** (narrow, medium, wide) resizes the frame to check the responsive layout.
- The viewer is presentation only: the backdrop, frame, shadow and pills are never converted to YAML. Only the content inside the frame is.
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
