# Power Apps YAML guide

Use this guide for generation, review and Studio paste fixes. Resolve paths and run commands from this guide's directory with Python 3 and PyYAML. Keep generated files in the user's workspace.

## Project storage

Follow `../../references/project-structure.md` for every project: one folder per project under `<workspace-root>/screens/<project-slug>/`, with its README, docs, src, output and validation. Direct YAML skips mock generation.

## Approval and adaptive layout

- During initial conversion compare each generated screen against the approved HTML, including the signed-in welcome, top bar, profile and row actions. Exclude viewer controls. Keep installation tooling on its own creator screen.
- For local demos with roles, use `app_kit.local_demo_users(rows)` in the guarded OnStart loads. Include User().FullName and User().Email as the active Admin in the initial collection. Exclude matching fixtures by normalized email. Keep in-session edits on re-entry. Never grant an automatic role with connected or production data. Remove demo initialization before connecting a directory and enforce permissions at source.
- Keep a single entry action on Welcome when navigation already offers administration. Exit from a local profile returns to Welcome through the unsaved-change guard. Use a high-contrast active destination with matching icon and text in both themes.
- Use parent dimensions and shared adaptive gutters across the header and working area. Constrain reading blocks locally. Stack list and detail on narrow screens. Check 390, 820, 1280 and 1710 px plus short viewports. Distinguish loading, failed startup, permission denial and missing selection. Provide a bounded contextual action and never substitute an unrelated record.
- For Catálogo-style tables use a tinted selected row, a keyboard-accessible row target behind the icon actions, named tooltips and a confirmation before deactivation. Keep the user's own account protected.
- For a fixed local release list use `app_kit.release_history(len(versions))` with appVersions and latestVersions. It uses auto-layout for each date and wrapped body. For a dynamic source bind WhatsNew with the versions argument. Check one line, multiple lines, wrapped text, the last separator and a short viewport. The panel should end at the final change plus its ordinary padding.

### YAML revisions

Keep HTML and preview sources read-only after conversion. On a Studio correction use the latest request, the generated properties and Studio evidence. Run only YAML generation and validation. Do not synchronize the prototype, report stale screenshots as verification or require HTML to pass YAML validation. Return to HTML only on explicit request.

### Navigation and sizing defaults

- Use `filter_panel` for each period or filter menu. Count inputs inside each menu, including nested rows. One to five fields use a popover. Six or more use the existing app pattern for similar panels. Pass `large_panel="drawer"` or `large_panel="modal"` consistently. For mixed apps follow the closest equivalent workflow. The fallback is a modal. A navigation drawer or confirmation alone does not establish a form pattern. Pass the actual ancestor chain. Check the trigger offsets, available viewport, transparent outside dismissal, X, Apply and group-only Clear. Display Spanish month names in the selector, reopened defaults and summary via `month_name`. Preserve the source month identifier with `month_code`.
- Use flat `nav_item` destinations in a top bar. Match the icon to the foreground. Keep the surface clear and unoutlined at rest. Use a rounded translucent primary fill slightly stronger than hover for the active section, a matching icon and bold label, no underline, distinct translucent primary hover and press shades and a keyboard focus ring. Check the emitted YAML after icon layering.
- In a ticket picker use a secondary outlined `return_button` with a visible arrow to return to the list. Reserve cancellation for the form. Keep a Soft footer behind the Surface cancel button and the primary save action.
- Use `search_toolbar` for search with a period and filter group. Keep the count on the left. Let the toolbar fill the remaining width with FillPortions on desktop and Stretch in a column. Use LayoutJustifyContent.End with a 6–12 px visible gap. Bound only the field and actions. Match the right padding of the title row and avoid an extra inset after the final action. Measure from the input edge, since a wider wrapper can conceal a gap. Stack on phones. Leave at least 2 px inside the frame for the focus outline.

- Top bars and sidebars share `profile_trigger()` and `profile_menu()` from app_kit. Keep radius 8 on both the outer container and the focus target. Bind varMe, varRole and the app theme. Keep the double chevron on compact screens. Use `sidebar=True` for a bottom-left anchor. Pass a guarded exit action on dirty forms.
- Show permitted primary destinations in the header with a current indicator. Avoid a second back row for those destinations. Use contextual cancellation and protect unsaved changes.
- Apply `bounded_search(search_box(...))` to the outer input group, normally 340 px in tables and 360 px in toolbars. Subtract neighboring controls and padding. The inner field can fill that group.
- Use `form_actions` for short trailing save and cancel controls, sized to their labels and icons up to 208 px. Stack them when narrow. Reserve full-width actions for intentional cases like the welcome screen.
- For a queue, cap content height by remaining viewport space after header, tools, active filters and padding. Allow internal scrolling and keep detail reachable on phones. Test the last item with 20 or more rows, then filter down to one and zero rows.

## Mandatory contrast checks

Every YAML validation runs `contrast_check.py` through `validate.py`. Read the Contrast section, including unresolved items. Verify the light and dark variants, normal, selected, hover, pressed, focus and disabled states. Test the opaque color or alpha blend against the immediate surface, including the plate under an icon and the hit target over it. Preserve contrast during interaction.

- Use 4.5 to 1 for ordinary text and 3 to 1 for large text, functional icons, focus rings and active navigation indicators. Measurable failures block strict validation. Disabled controls are measured for review.
- Compare each state with rest as a separate diagnostic. Check unchanged colors for a different visible cue. Avoid relying on a faint tint alone to distinguish the active destination.
- The static resolver handles literals, theme records, common conditional selections and monochrome SVGs. It cannot render the player. Inspect unresolved formulas, image backgrounds, overlays, dynamic records and native control states in Studio before claiming visual approval.

## Library components only

**Hard rule: every control comes from the component library (`library/components/shadcn.py`), customized only to the app's style: colors, font and radius through `theme`, plus `variant`, `size`, text, data and actions.** Never draw a button, input, select, date picker, switch, check box, badge, avatar, tab, dialog or row action by hand. A control is built by hand only when no library component can be used, composed, adapted or customized for that role; it is built with `pa_build`, marked `pa_build.custom(node, "reason")`, and the reason names the library components tried and why none fits. `pa_build.write_app` / `write_screens` write `<app>.components.json` (each control's library component, or its custom reason). `validate.py --strict` requires that manifest for a whole app (`Screens:`), fails on an interactive control missing from it, lists every custom control, and fails on a custom control of a type the library covers when its reason does not name what was tried (catalogo-iniciativas, 2026-12-18: a hand-made kit drew toggles, tabs and buttons wrong in Studio).

The library (`library/components/shadcn.py`, reference `references/shadcn.md`) is Studio-tested: every template is validated and customizable in color, size and style. Instantiate each element with `shadcn.component(name, instance, theme={...})`, themed with the screen tokens. Containers, galleries and layout come from `pa_build`; every control inside them comes from the library. The same naming, layout and strict validation rules apply to the assembled screen.

- `python3 library/components/shadcn.py` lists the components; `python3 library/components/shadcn.py NAME --describe` shows one template's tree.
- Build an app on `library/components/app_kit.py` (`references/app-kit.md`): the theme structure, icons, layout primitives and one adapter per library component, each with the fixes Studio taught. Import it, never copy it; the app keeps only its palette, icons, data and roles. A new adapter goes into `app_kit.py` with a test.
- Import it from a work script (`sys.path.insert(0, "<skill-root>/core/powerapps-yaml"); import kit_paths; import shadcn`) and give each instance a unique screen + role prefix (`ScrOrdersSave`). Bind the theme, dimensions, data and actions; never paste sample business actions or records into a working app.
- Pick a variant with `--variant` or `shadcn.component(variant=...)`. Create a shared `shadcn.design(...)` factory for colors, fonts and radii before composing several controls.
- Component behavior (dialogs, drawers, accordion, navigation, toast, popover, user menu, table selection, records, specialized inputs, email) is in `references/shadcn.md`, "Behavior and composition notes". Preserve the user's requested design and accessibility.

### Interaction defaults for generated screens

- Apply `shadcn.interaction_style(node)` to custom gallery and classic button nodes. Use `shadcn.table_target` only for records in table views. Use `shadcn.child(badge, "Center")` for table badges. Details: `references/shadcn.md`.
- App navigation uses `Sidebar` on the left and `NavigationMenu` at the top; floating notices use `Toast`; an avatar opens `UserMenu`; rows use `TableList`, `TableGrid` or `CardList`; an app layout starts from a `Shell*` root.

## Accessibility and Studio checks

- Preserve visual fidelity first. Prefer shared formulas and reusable builders for identical UI. Compare spacing, hierarchy, typography, hover, focus, hit areas, overlays and scrolling at desktop, tablet and mobile widths in both themes. A repeated tree is a candidate for inspection. Python reuse alone does not reduce the number of controls in Studio.
- Use a localized meaningful name for every action, gallery and input. Supply the gallery's purpose through `gallery(..., label="Iniciativas")`. Review automatically split control names and replace technical wording. ModernText defaults to `=Self.Text`. Override truncated text with the full value. Use `AccessibleLabel` only on supported types. Classic/Button uses Text or Tooltip for transparent actions. Include record context in row actions. Keep decorative image descriptions empty. Give informative images a useful description.
- Default to a discreet 1 px focus ring. Match neutral controls to Color.Focus, destructive actions to their danger palette and filled controls to a contrasting foreground. Keep selection styling independent. Check visibility in both themes and TabIndex 0 on keyboard targets. A covered decorative icon has no action. In a compound button use one transparent Classic/Button on top of a decorative image. Use the library vector_button wrapper to keep any opaque fill below the image. Never forward an icon click with Select(button) or add a second keyboard stop. Preserve button bounds and verify both hover and pressed contrast. Test clicking the icon and button surface, Tab and Shift+Tab, Enter/Space, screen reader names and modal dismissal. Check focus against parent edges, including gallery rows and transparent targets. Fix confirmed clipping while preserving layout. Hover alone is insufficient.
- The brand block (logo, app title, subtitle) in a top bar, nav bar or sidebar is decorative: no overlay button, hover or keyboard stop. Add one only when the user asks, with `pa_build.brand_action(node, reason)` (`references/ux-principles.md`, section 3).
- The default focus ring has limited exceptions. Use app_kit.tab_bar for underlined tabs and toggle(external_label=True) for compact switches. These keep TabIndex 0 without the rectangular focus border. This reduces keyboard focus visibility and Studio may report it. Test with Tab and Shift+Tab. If focus is hard to follow, prefer an inset ring. Keep the selection underline and adjacent switch label.
- Use expanded_gallery only when every row fits, selection is off and no scrolling is needed. Keep its AccessibleLabel. For actionable cards use child_actions=True with focusable child buttons. Retain the normal focus ring on those buttons. Do not remove keyboard access from scrolling galleries. For profile buttons and user rows use inset_target with 2 px clearance plus a right gutter for scrollbars.
- For responsive text use `pa_build.ellipsis("ThisItem.Nombre", "(Parent.Width - 84) / 8")` and expose the full text as AccessibleLabel. The measured width can be zero during paste, startup or resize. Clamp the final Left count after subtracting the ellipsis. Test zero, narrow and wide layouts.
- Use a visible toggle label. Reserve room for state text or use `toggle(..., external_label=True)` beside a visible caption when the approved design needs a compact switch. Verify the accessible name and state. Record the possible ShowLabel recommendation.
- Use `app_kit.sample_table(rows)` for immutable demo data in named formulas. Use `seed` only for mutable collections. Confirm reads outside the generated files before removing state. Preserve remote refresh, delegation, error handling and snapshot semantics.
- The report separates static failures from review items. REVIEW is advisory even with --strict. Inspect the flagged controls. In Studio run App Checker again, expand Accessibility and Performance and record categories, counts and affected controls. Check for a leftover Screen1 before suggesting removal. Keep Studio pending until verified and never claim the heuristics reproduce its score.

## Conversation

- Every screen is responsive from the start. Never ask which devices, screen sizes or breakpoints to target. Honor dimensions supplied by the user and check other widths too.
- For a new design or replica, complete the [first-round checklist](../../references/flow-a-build.md#first-round-checklist), including name and branding. If the output route is open, include “¿Prefieres revisar una maqueta HTML primero o generar directamente el YAML?” in that round, translated as needed. A defect screenshot continues the existing route.
- Default style: without a requested style or reference, every screen and mock uses the component library's shadcn/ui look (neutral palette, one accent, radius 8, 1px borders, subtle shadows, generous spacing), adapted to the user's colors. Details: `../../references/flow-a-build.md`, step 3.
- Direct YAML skips the HTML file and its approval. Both routes measure the reference, build responsively, validate and compare against the reference. Direct YAML still requires the same discovery and brief as HTML. Create HTML only if requested or chosen. Respect the requested screen count and do not invent branding, logos or demo pages.

## Hard Rules

**Catalog and format**

- Use only controls in the `index` of `catalog/catalog.json`, with the exact `yaml` Type@version. A control or property not in the catalog is unverified: do not use it; report it so the maintainer verifies it in Studio and adds it to the catalog.
- Use only properties listed under `controls["<Type>"]` for that control and variant, plus the parent-context and screen properties under `context` in the same file. Never guess a property name from memory (for example `FontColor` does not exist on `ModernText`; it is `Color`).
- Every value is a formula starting with `=`. Use a `|-` block when the formula contains `": "` or `" #"`.
- Name every screen and control with a type prefix in camelCase, unique in the app, with the screen's subject in it (`lblProjectsTitle`, not `lblTitle`): Studio renames a pasted duplicate to `_1` and formulas then read the other screen's control (`references/yaml-format.md`). Never name a record column `Parent`, `Self`, `ThisItem` or `ThisRecord`: it clashes with the keyword (`references/powerfx.md`).
- Build screens only. The App node (`OnStart`, `Formulas`, `StartScreen`) cannot be pasted.
- Data entry is built from plain input controls saved with `Patch`, never a `Form`/`FormViewer`, unless the user explicitly asks for a Form control (`references/layout.md`, "Modals and forms"). A requested Form is pasted as an empty shell: its `DataSource` and `Item` need a connected source the user sets in Studio.

**A replica must work, not only look right**

- Classify every element with the table "Element role → control" in `references/catalog.md` before writing YAML. Anything a user clicks, types into, picks or checks is that real control (button, text input, date picker, check box, tab list, avatar), even with placeholder logic. `ModernText`, `Image` and `HtmlViewer` are only for static text, icons and decoration.
- Rows or tiles that share a structure (people, info rows, checklists, stats, menu items, task lists) are one `Gallery` over `Table(...)` with the row drawn once. Fewer controls keep the screen fast (`references/layout.md`, "Performance").
- Performance (`references/layout.md`, "Performance"): review raw and template counts against Studio complexity, preserving visual fidelity, never a third level of nested galleries (Power Apps allows two, `validate.py` errors), `App.StartScreen` and never `Navigate` in `OnStart`, delayed output on text inputs that many formulas read, and no formula near 256,000 characters. Each row there says whether it is a Microsoft limit, Microsoft guidance or community lore.
- Confirmations and blocking create or edit forms are modals: a full-screen `ManualLayout` layer placed after the root container, `Visible` from a variable, a scrim `Classic/Button` that closes it and a centered card (`references/layout.md`, "Modals and forms").
- Use a Boolean open flag for one mode. For text modes generate both formulas with `visible, close = app_kit.modal_mode("varTxMode", "Transferir", "Solicitar")`. Pass `visible` to `layer` and reuse `close` for its backdrop, header X and Cancel. Avoid any-nonempty checks such as `Coalesce(varTxMode, "") <> ""`. Strict validation flags this as a preventive rule. It does not establish the cause of a failed dismissal. Follow the Play test in "Modals and forms".
- Follow `references/ux-principles.md` on every screen. The goal: functional, useful, professional apps with a premium finish, a steady spacing rhythm and an order any user understands. It covers one pattern per job, nothing clickable that does nothing, an `AlertDialog` before every destructive action and red for destructive controls, return to Welcome on local demo exit, WCAG 2.2 AA contrast in Light and Dark, space used to the edges, every state designed, and the user's words in the copy.
- Before handing YAML over, check the Studio failures of 2026-12-18 (`references/layout.md`): no `Navigate` in `OnVisible`; SVG numbers through `Text(n, "0.#", "en-US")`; heights of modals, menus and forms from their content, never a fixed guess; one-line texts with `Wrap: =false` and two-line texts clamped; row buttons after the texts and before the actions; icon-only row actions; a drawn indicator only on underlined content tabs. Top-bar destinations use a selected tint. Reuse the library's tested sizes (`Switch` is 54 × 32, a smaller `Classic/Toggle` misplaces its knob) instead of new ones.
- A dropdown menu anchored to a control (account menu under the avatar, "more" menu) is a popover with no dark overlay: the same full-screen layer with a fully transparent catcher button that closes it on an outside click, and the card placed under its anchor (`references/layout.md`, "Popover menus").
- Use two equal-width theme choices (Light and Dark) with app_kit.theme_choice. Never simulate System by applying Light. Dropdowns are `ModernDropdown` (one pick) or `ModernCombobox` (several or searchable), not `Classic/DropDown`, styled with `varTheme.Field.*` (their open list is always white: dark text in both modes, light box in dark mode); a horizontal classic radio is 44 px tall (`references/catalog.md`, "Modern or classic").
- Choose modern or classic per control (`references/catalog.md`, "Modern or classic"): the library decides; for a custom control (see "Library components only"), modern when the design is plain Fluent, classic when it needs brand styling or something the modern control lacks (exact fills, radii, selection colors).
- A row with an icon, texts and an action: the transparent button is the last child, on top, with a translucent hover tint; each row or field is grouped in its own named container (`references/layout.md`, "Clickable rows and grouping").
- An SVG that shows data (heatmap, gauge, legend) is a `With({...parameters with comments...}, ...)` formula over a documented collection or variable, so a person can point it at a real source (`references/layout.md`, "Data-driven SVG").
- **The app works offline with sample data after setup.** Mutable data uses collections (`colOrders`, `colUsers`) seeded with the sample data once through `app_startup(..., loads=[app_kit.seed("colOrders", orders), app_kit.seed("colUsers", users)])` in App.OnStart. Never reference a SharePoint list, Dataverse table or connector in a formula: the person creates the lists later. Every record has an `ID` like a SharePoint item; new rows use `Collect(colX, Patch(rec, {ID: Coalesce(Max(colX, ID), 0) + 1}))`. When the app has roles, the load adds the person who pastes it as Admin, marked `// Demo only`, so every screen can be tried. Ship `docs/connect-sharepoint.md` with the later switch, checked with `validate.py --source sharepoint` (or `dataverse`, `sql`): create the lists, the expected rows per list, and the table of writes with the control names that hold them. `ClearCollect` never delegates, so `ClearCollect(colX, X)` loads only the first 500 rows (or the data row limit) with no error: it is the switch only for a list that stays under 500 rows. A larger list is read where it is shown, a gallery whose `Items` is a delegable `Filter` on the list, and written with `Patch` to the list (`references/powerfx.md`, "Delegation"). The switch also changes how rows are written (`references/powerfx.md`, "Concurrency"): a new row is `Patch(List, Defaults(List), {...})` and its `ID` is read from the result, because `Max(List, ID)` does not delegate and two people saving at once get the same ID; every `Patch` and `Remove` result is checked with `IfError`, and on `ErrorKind.Conflict` the app runs `Refresh` and tries again (SharePoint detects conflicts; Dataverse keeps the last write); a save button is disabled while its `Patch` runs.
- An app of several screens is one `Screens:` block; screens link with `Navigate`, share collections and variables, and each scopes its control names with its own subject (`references/layout.md`, "Apps with several screens").
- A dense grid of cells (contribution heatmap, calendar month) is one `Image` with an SVG built by `Concat` over a collection, not a wrapped gallery: Studio kept `WrapCount: =29` and drew 11 columns.
- Expand, collapse, selection and tabs run on global variables whose blank value is the design's first look (`references/layout.md`, "Collapsible navigation").
- Build the app UI only: a photo, gradient or device frame around a mockup is presentation, not part of the screen.

**Layout**

- A fixed-height pill or badge in a horizontal row needs its own `AlignInContainer: =AlignInContainer.Center` and `FillPortions: =0`. Set the pill's `LayoutAlignItems` to Center separately for its contents. Use `pa_build.pill` for these containers.

- Prefer horizontal and vertical `AutoLayout` for the screen, cards, fields, gallery rows and ordinary groups. Use `GridLayout` for aligned rows and columns or cells spanning tracks. Reserve `ManualLayout` for overlapping layers, exact X/Y positions or an empty end marker to measure a stack. Limit it to the smallest such group and keep the content inside in auto or grid layout. Review each manual container before handover.
- For content-sized stacks, prefer an empty visible end marker with zero size on the measured axis. Read its Y for vertical height or X for horizontal width. Keep measured children independent of that dimension. Use explicit Start alignment on the measured stack. For wrapped galleries calculate rows with RoundUp, account for outer padding, guard empty data and keep one dimension independent. Follow `references/layout.md`, “Dynamic dimensions”, and `pa_build.measured_stack`, `gallery_extent`, `tile_width`.
- For lists that grow to a row limit, derive both the card height and gallery viewport from the same filtered data count, capped at the requested limit. Keep every record in the gallery and show its scrollbar only above the cap. Test below, at and above the limit (see `references/layout.md`, “Capped lists”).

- Every screen is responsive and uses the whole screen: a root `AutoLayout` container at `X: =0`, `Y: =0`, `Width: =Parent.Width`, `Height: =Parent.Height`, with rows and columns sized by `FillPortions`. Never paste a fixed-size frame centered on the screen.
- Every `GroupContainer`: four `Radius*`, `DropShadow: =DropShadow.None`; inside an AutoLayout parent also `LayoutMinHeight: =0`, `LayoutMinWidth: =0`. Every `ModernText`: `AutoHeight: =true`, no `Height`; the one exception is a one-line text whose `Size` is a token, which takes `AutoHeight: =false` and `Height` = 1.5 × `Size` (`references/design-system.md`, "Paste time"; `validate.py` warns below that).
- Size each `AutoLayout` section independently of nested containers with dynamic height, conditional visibility or flexible sizing. Use a height per breakpoint or a share of a parent with known height. Keep page scrolling on the outer layout and capped list scrolling in the gallery (see `references/layout.md`, “Responsive”).
- When an overlay or exact positioning requires a `ManualLayout` card, make it as tall as its content (Studio moves overflowing children inside, where they pile up); the root container scrolls.
- Leave room for borders: no bordered control touches its parent's edge; 2 px of padding in auto-layout and gallery rows, modern controls included (`references/layout.md`, "Borders at a container edge").
- Stacked sections take their height from `fit_expr`, never from a hand-written sum; timelines, flows and charts drawn from data are galleries and containers, not formula-built SVG; a dense grid of cells, a gauge or a legend stays one data-driven SVG with every number joined through `Text(n, "0.#", "en-US")` (`references/layout.md`, "Drawings from data" and "Data-driven SVG").
- A row never gets less height than its tallest child; a page that fills the screen and scrolls keeps `PaddingBottom` at 2 or less and ends with `pa_build.scroll_end`; a formula is never cut or unbalanced. `validate.py` errors or warns on each (`references/layout.md`).
- Nothing touches the bottom edge: no auto-layout with space at the top and 2 px or less at the bottom, unless it is a scrolling page that ends with `scroll_end`. Borders that appear when selected or focused need room like any border; transparent hit targets also need visible keyboard focus.
- `pa_build.write_app` numbers the screens in flow order: the setup guide first (`scr0WelcomeSetup`), then `scr1Welcome`, `scr2Catalog`… Studio lists pasted screens by name. Name screens without a number; the build adds it. The guide is built from library components too.
- For new apps use `app_startup` before building controls. Deliver `.Formulas.txt` and `.OnStart.txt` alongside the YAML. Install both blocks in Studio before opening the business screens. A build stamp cannot update App.Formulas automatically.
- Every literal SVG must be well-formed XML and every `varIcons.Key` a control reads must exist in the icon sets: `validate.py` errors on both (an empty image in Studio).
- A child aligned Start, Center or End needs its own size on the cross axis (Width in a column). Form fields take no own alignment, so they stretch to the column like their siblings.
- Measure a reference image per section before building (`powerapps-builder`, flow A step 2): heights, backgrounds, icon colors and fonts come from it, scaled by width.

**Default entry flow for new apps**

- For a new app, follow [the shared entry flow](references/design-system.md#new-app-entry-flow). Emit one unbranded onboarding guide with separate Copiar Formulas and Copiar OnStart buttons, welcome/login, user and permission management, then business screens. Restrict management to authorized users. Use `pa_build.write_app(..., palette=app_palette)` and the bundled `installation_guide` template. Do not add a guide to a standalone screen, an explicit exact screen set or an existing app. A guide-only request produces just the guide. No invented brands, demo pages or extra HTML.
- Put shared records, icons, logos, and derived values in App.Formulas. Use `formulas={"name": "expression"}` for app-specific definitions. App.OnStart owns mutable defaults and small required shared collections. Follow [startup loading](references/design-system.md#startup-loading). Keep navigation, remote writes and local screen state out of both copy actions. Preserve legacy `app_onstart` only for existing single-block installs.
- Map the app’s actual Canvas, Surface, Ink and Accent hex values into the guide at generation time, including the illustration and buttons. No fixed brand palette or startup dependency. Read `references/design-system.md` for the installation workflow and checks.

**Design system**

- Define Light and Dark with identical keys. Controls read `varTheme` and `varIcons`. Theme buttons call `apply_mode()` to update only the mode. Never assign a named formula with Set. See `references/design-system.md` for setup and migration.
- Tokens style controls; they never size what Studio lays out at paste time. When a screen is pasted `OnVisible` has not run yet, so a gallery `TemplateSize` or a template child's geometry that reads `varTheme` is 0 and Studio rewrites the children's `Y` to constants. Gallery geometry uses numbers (`references/design-system.md`, "Paste time").
- Center with formulas, never computed numbers: `X: =(Parent.Width - Self.Width) / 2`, `Y: =(Parent.Height - Self.Height) / 2`.

**Text, icons and color**

- UI minimums (`references/layout.md`, "UI sizes"): text 12 px or larger (body 14), icons 16 px or larger, click targets 32 px or taller. Classic controls take `Size` in points (px × 0.75).
- A fixed-width label is wide enough for its text in its font (0.6 em per glyph monospace, 0.55 proportional, +8 % bold, +8 px); stacked texts in one column start at least `Size + 10` px apart (`references/layout.md`, "Text width" and "Text spacing").
- **Icon library only (hard rule).** Every icon comes from the Lucide icon library (`library/icons/icons.py`, all of https://lucide.dev, ISC license in `library/icons/LICENSE`) or is the native icon of a Power Apps control (the `Icon` property of a modern Button, Badge or Icon). Never draw or copy an icon path by hand: `validate.py` errors on an icon-sized SVG (square viewBox of 32 units or less) that is not a library icon. Find one with `python3 library/icons/icons.py search <word>`; use `icons.svg(name)` or `app_kit.lucide_icon(name)` in a build, or `python3 library/icons/icons.py image <name> --name imgX --color '#RRGGBB'` for one control. Color and stroke width may change; the shapes may not. A standalone icon is an `Image`, never `Classic/Icon`; set its color (`currentColor` renders black). Logos, charts and illustrations use their own larger canvas.
- A gradient that fills a card is an `Image` with a stretched SVG gradient, never an `HtmlViewer` (it shows a scrollbar there). A real photo is an `Image` with a URL checked with `curl`.

**Hand-over**

- The flow is: design system, YAML, `validate.py`, hand the YAML over for the user to paste. The skill never depends on a browser: do not open one on your own initiative; the catalog notes and validator checks already carry what Studio proved. Only when the user explicitly asks you to test it in Studio, and a browser tool is available, paste it into a blank app, read the App checker and fix what it lists.
- Run `python3 validate/validate.py --strict <file>` before copying or handing YAML over. Resolve errors and warnings first. When a section depends on a nested height, change the sizing formula and rerun the check. It checks catalog names, house rules, containment, text width and spacing, borders at edges, repeated rows, `Select()` targets, reserved column names and Microsoft's performance guidance (controls per screen, nested galleries, `TemplateSize` 0, delayed loading and output, `ForAll` writes, calls per gallery row, reads across screens, flows that load data, `Navigate` in the `.OnStart.txt`). It also checks the Power Fx guidance in `references/powerfx.md` (reserved or retyped variables, prefixes, `Concurrent`, unchecked writes, save buttons that stay clickable, `Clear` then `Collect`, nested `ForAll`, `LoadData` without `Clear`). Before the switch to a data source run it with `--source sharepoint`, `dataverse` or `sql` to list the formulas that would stop delegating.

## Decision Gates

| Need | Read |
|---|---|
| Node format, screens, naming, clipboard | `references/yaml-format.md` |
| Layout, CSS → containers, responsive, sizes, spacing, borders, performance | `references/layout.md` |
| Which control for an element; a control's properties, enums, defaults, notes | `references/catalog.md`, `catalog/catalog.json` → `controls["<Type>"]` |
| Formulas, navigation, delegation, reserved names | `references/powerfx.md` |
| Theme tokens, icon set, centering, where the design system lives | `references/design-system.md` |
| Reusable components, fields, menus, dialogs, tables, charts | `references/shadcn.md`, `library/components/shadcn.py` |
| A starting point | `patterns/charts.pa.yaml`, `gradient-card.pa.yaml`, `svg-icons.pa.yaml` (each pasted with zero errors and passing `validate.py --strict`); an app shell starts from a library `Shell*` component |
| An icon | `python3 library/icons/icons.py search <word>`, then `icons.py image <name> --name imgX --color '#RRGGBB'` |
| A logo or illustration from an SVG file | `python3 build/svg_to_image.py file.svg --name imgX` |
| A screen with more than a few dozen controls | `build/pa_build.py` (helpers with the house rules; `write_screen` emits a `Screens:` block) |
| A Studio error | `references/yaml-format.md` (Studio messages), then the Studio error details and the relevant control notes |

## Execution Steps

1. Pick the paste format: a control list (adds to an open screen) or a `Screens:` block (creates screens).
2. Reuse an existing app’s global definitions when adding screens. For a new app write one design system first (`references/design-system.md`): text styles, colors, radii, spacing and the icon set, from the reference.
3. Classify the elements (roles, repeated rows → galleries, interactive states → variables) and pick the library component for each role (`references/shadcn.md`); a role with no usable component is a custom control with its reason.
4. Lay out with `GroupContainer` from `references/layout.md`; start from a pattern or a confirmed screen when one fits.
5. For each control, look up its exact type in `catalog/catalog.json` under `controls`, read `notes`, and copy property names and enum members from it. For a long screen write a short script with `build/pa_build.py`.
6. Write the file, run `python3 validate/validate.py --strict <file>`, and fix until it reports zero errors and zero warnings.
7. For responsive screens, tell the user to set Settings > Display > App layout = Adaptable.

## Output Contract

Return the `.pa.yaml` file path and both generated .txt paths when applicable, the paste format and where to paste it, the validator result line, what is new and not yet seen in Studio, and any manual Studio step (Adaptable layout, data connection).

## References

- `catalog/catalog.json` — generated, Studio-verified control data (do not edit by hand)
- `references/yaml-format.md`, `references/layout.md`, `references/catalog.md`, `references/powerfx.md`, `references/design-system.md`
- `references/ux-principles.md` — how a generated app behaves and reads: consistency, destructive actions, contrast, layout, states, copy
- `patterns/` — verified pieces: charts, SVG icons, gradient card. `responsive-shell.pa.yaml` and `screen-navigation.pa.yaml` are Studio evidence from before the component library (layout and screen properties); they draw controls by hand and fail `--strict` for lack of a components manifest, so never start an app from them
- `validate/validate.py` — offline paste validator
- `build/pa_build.py` — Python helpers that emit valid YAML
- `library/components/app_kit.py` (`references/app-kit.md`) — the shared app kit: theme structure, icons, layout primitives and one adapter per library component; an app imports it
- `library/components/shadcn.py` (`references/shadcn.md`) — the component library
- `library/icons/icons.py` and `library/icons/lucide.json` — the icon library: every Lucide icon, search, SVG and `Image` output, and the recognition `validate.py` uses
- `build/svg_to_image.py` — any SVG file (logo, illustration) → a pasteable `Image` control with an inline data URI
