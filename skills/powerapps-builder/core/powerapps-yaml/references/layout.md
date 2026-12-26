# Layout: from HTML/CSS to containers

All layout is built with `GroupContainer@1.5.0`. Each row of the mapping table below is deterministic, so a program can apply it with no AI. Verified in Studio on 2026-12-14.

## Container variants

Start with horizontal or vertical `AutoLayout` and compose rows and columns. Choose `GridLayout` when multiple rows must share column tracks or a cell spans tracks. Use `ManualLayout` only for real overlap, exact X/Y positioning or the zero-size end marker described below. A fixed size, rounded corners, a gallery template or a screenshot alone never requires manual positioning. Keep the manual boundary around the specific layers and arrange the foreground with auto or grid layout.

| Variant | Use for | Children are placed by |
|---|---|---|
| `AutoLayout` | rows and columns (CSS flexbox) | `LayoutDirection`, `LayoutGap`, `FillPortions`, `AlignInContainer` |
| `GridLayout` | CSS grid | `LayoutGridColumns`/`Rows` on the parent, `LayoutGrid*Start`/`End` on each child |
| `ManualLayout` | overlays and absolute positions | each child's `X`, `Y`, `Width`, `Height` |

## CSS → properties

| CSS on the element | Power Apps |
|---|---|
| `display:flex; flex-direction:row` | `Variant: AutoLayout`, `LayoutDirection: =LayoutDirection.Horizontal` |
| `flex-direction:column` | `LayoutDirection: =LayoutDirection.Vertical` |
| `gap: 16px` | `LayoutGap: =16` |
| `padding: 8px 16px` | `PaddingTop/Bottom: =8`, `PaddingLeft/Right: =16` |
| `align-items` | `LayoutAlignItems: =LayoutAlignItems.Start/Center/End/Stretch` |
| `justify-content` | `LayoutJustifyContent: =LayoutJustifyContent.Start/Center/End/SpaceBetween` |
| `flex-wrap: wrap` | `LayoutWrap: =true` |
| `overflow-y: auto` | `LayoutOverflowY: =LayoutOverflow.Scroll` |
| child `flex: 1` (or `flex: 2`) | child `FillPortions: =1` (or `=2`); the space is shared in proportion |
| child fixed `width: 220px` | child `FillPortions: =0` and `Width: =220` |
| child `align-self` | child `AlignInContainer: =AlignInContainer.Start/Center/End/Stretch` |
| child `min-/max-width/height` | child `LayoutMinWidth`, `LayoutMaxWidth`, `LayoutMinHeight`, `LayoutMaxHeight` |
| `display:grid; grid-template-columns: repeat(3,1fr)` | `Variant: GridLayout`, `LayoutGridColumns: =3`, `LayoutGridRows: =n` |
| child `grid-column: 1 / 3` | child `LayoutGridColumnStart: =1`, `LayoutGridColumnEnd: =3` (End is exclusive, as in CSS) |
| `position:absolute; left; top` | parent `Variant: ManualLayout`, child `X`, `Y` |
| `background` | `Fill: =RGBA(r, g, b, 1)` |
| `border: 1px solid c` | `BorderThickness: =1`, `BorderStyle: =BorderStyle.Solid`, `BorderColor: =RGBA(...)` |
| `border-radius: 8px` | `RadiusTopLeft/TopRight/BottomLeft/BottomRight: =8` |
| `box-shadow: none` | `DropShadow: =DropShadow.None` |
| `display:none` at a breakpoint | `Visible: =scrName.Size >= ScreenSize.Large` |

## Rules Studio enforces silently

- Set the four `Radius*` properties and `DropShadow: =DropShadow.None` on every container. Studio's defaults add rounding and a shadow.
- A container inside an `AutoLayout` container needs `LayoutMinHeight: =0` and `LayoutMinWidth: =0`. Without them it renders about 100 px tall and clips its siblings. On a root container, Studio drops these properties harmlessly.
- Containers default to `FillPortions` 1 inside an `AutoLayout` parent, which ignores `Width`. Give fixed-size children `FillPortions: =0`.
- Inside a horizontal row, children stretch to the row height unless `AlignInContainer` is `Center`, `Start` or `End`.
- In a row whose `LayoutDirection` is a formula, give each container with a fixed `Width` its own `AlignInContainer` (`Start`, `Center` or `End`). Without it the container stretches, and Studio loaded it 0 px wide: the save button of two forms was invisible although its `Width` said 165 (2026-12-22). Any edit in Studio recalculates the width and hides the defect.
- For a compact status pill inside a horizontal row, set `AlignInContainer: =AlignInContainer.Center` **on the pill itself**, `FillPortions: =0`, the desired width and height, and four radii of half its height. Set `LayoutAlignItems: =LayoutAlignItems.Center` inside the pill to center the label. Studio showed a 30 px pill filling its 63 px row even with both parent and inner content centered. Verify equal whitespace above and below and separation from the divider. The strict validator checks filled, fully rounded child containers with a known height.
- The root container takes the whole screen with `X: =0`, `Y: =0`, `Width: =Parent.Width` and `Height: =Parent.Height`.
- `ModernText` with `AutoHeight: =true` sizes itself to its text. Never also set `Height`, or long text gets a scrollbar.
- In a fixed-width horizontal row (a pill button: text + icon), give the `ModernText` `FillPortions: =0` and a `Width`. With `FillPortions: =1` it took the whole row and pushed the next sibling out of view (verified 2026-12-14).
- Use one `ModernText` per color. A differently colored word needs its own control.
- Classic controls (`Classic/Button`, `Classic/CheckBox`, ...) take `Size` in points: for a text measured in px use `Size: =px * 0.75`. `ModernText` `Size` 10 and `Classic/Button` `Size` 7.5 rendered at the same height (2026-12-15).
- A vertical `AutoLayout` container of `ModernText` lines without `Width` needs `LayoutAlignItems: =LayoutAlignItems.Stretch`; otherwise each line keeps its default narrow width and wraps (2026-12-15: a two-word greeting showed only its last word).
- Stack lines of text (a time over its duration, a title over its subtitle) in a vertical `AutoLayout` container with `LayoutGap`, never with absolute `Y` values. Placed with `Y` 17 px apart, two `ModernText` lines overlapped in Studio (2026-12-15).

## Long pages (landing pages, websites)

A page taller than the screen is one root `AutoLayout` container (vertical, `LayoutOverflowY: =LayoutOverflow.Scroll`, `LayoutAlignItems: =LayoutAlignItems.Center`) holding one container per section:

- Each section: `FillPortions: =0`, `Width: =Min(Parent.Width - 48, 1200)` (centered content with a maximum width) and a fixed `Height: =If(scrName.Size >= ScreenSize.Large, wide, narrow)` that adds up its parts (padding + header + gaps + rows).
- Card grids are `AutoLayout` rows whose `LayoutDirection` switches with the same condition; cards take `FillPortions: =1`, and the row's narrow height is `n * cardHeight + gaps`.
- Use an auto-layout hero or call to action. When its text must overlap a background, wrap just the layers in `ManualLayout`: photo `Image` (URL), SVG gradient tint, then the content. Center content with `X: =(Parent.Width - Self.Width) / 2`.
- Copy each section's own background from the reference: landing pages often alternate white sections with gray ones and use gray cards on white. Do not default every section to gray.
- Text width: a `ModernText` with a fixed `Width` wraps as soon as the string is wider, and a big price like "$29" then breaks into "$2" over "9". Size the label from the font: about 0.6 em per glyph for a monospace font (Courier New), 0.55 em for Lato and other proportional fonts, +8 % for bold, plus 8 px of slack. `pa_build.text_width(s, size, font, bold)` returns that; `validate.py` warns when a literal one-line text does not fit its `Width`. When the width cannot be known, give the label the whole row (`Width: =Parent.Width - n`) and align it instead.
- Text spacing: two `AutoHeight` texts stacked in one column (a name and its role, a title and its subtitle, a number and its caption) start at least `Size + 10` px apart, measured from the first text's `Y` and `Size` (2026-12-15: a 14 px name at `Y` 6 and its role at `Y` 26 touched; a 36 px number with its caption 48 px below looked right). `pa_build.next_y(y, size)` returns that; `validate.py` warns below it. A vertical `AutoLayout` stack with `LayoutGap` 2–6 spaces lines by itself.
- Center two labels such as a price and its unit with a horizontal `AutoLayout`, `LayoutJustifyContent.Center` and a gap.
- Repeated rows (price features, transactions, expense lists) are a blank `Gallery` (`Variant: Vertical`, `TemplatePadding: =0`, `ShowScrollbar: =false` when all rows fit) over a `Table(...)`; keep each template child inside `TemplateSize`.

## Dynamic dimensions

### End marker for AutoLayout

Prefer this pattern for optional sections or rows of unequal sizes. A single empty `ManualLayout` marker is an explicit exception to the container preference. Use a gallery for repeated data. Keep the marker inside the stack whose local coordinate you need.

1. Arrange the real children in a non-wrapping `AutoLayout` with `LayoutJustifyContent.Start` and the desired `LayoutGap`. Each participating child needs an independent size on the measured axis and `FillPortions: =0`. Avoid a child reading the dimension being inferred, including through stretch, percentages or remaining space.
2. Append an empty, transparent, borderless `ManualLayout` named for the section, for example `conProductsEnd`. Set `FillPortions`, both layout minima and the measured dimension to zero. Keep it visible so it participates in layout. Do not set its X or Y. The other dimension may be 1. Keep it last when adding controls.
3. For a vertical stack set `Height: =conProductsEnd.Y`. For a horizontal stack set `Width: =conProductsEnd.X`. If nested in AutoLayout, give the measured stack `FillPortions: =0` and `AlignInContainer: =AlignInContainer.Start`. In the horizontal Studio test the ancestor's Start alignment alone left Width at 360 instead of 295.
4. The marker includes leading padding and a final gap when content is present. Add trailing padding separately if required. To omit the final gap use `Max(Self.PaddingTop, conProductsEnd.Y - Self.LayoutGap) + Self.PaddingBottom` or its horizontal equivalent. Check empty, hidden and restored states.

In a uniform gallery template, the same marker can measure the inner stack. Size the gallery template from an independent common measurement or equivalent fixed geometry. A single template size cannot model different record heights. Test a variable-height gallery separately when records differ. Never introduce a loop between template size and its children.

### Wrapped rows and horizontal tiles

Use comma-separated Power Fx in YAML. Use the same filtered data expression as Items and repeat the formula assigned to WrapCount. The paste catalog rejects reading `gal.WrapCount` and `Self.TemplateSize`. `Self.AllItemsCount` counts loaded items only ([Microsoft Learn](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/controls/control-gallery)). Prefer CountRows on the source when the viewport can limit loading. Check delegation for remote tables.

A gallery wider than its container is cut at the right by Studio, and the browser preview hardly shows it: 6 px cut the last column of a matrix (2026-12-22). Give it the width of its container and divide that width among the columns. `validate.py` measures it at 390, 820 and 1366 px. [Studio]

A list that scrolls loses the last 12 px of each row: Studio draws the scrollbar there and cuts the card, its border and its focus frame (2026-12-23). The browser preview does not show it. End the row 14 px or more before the right edge while the list scrolls, and move its right-hand tags and icons with it: `app_kit.row_gutter(gallery, row)` gives that space only when the rows do not fit. `validate.py` warns about row buttons that end under the bar. [Studio]

**Vertical height.** With 2 columns, TemplateSize 40 and TemplatePadding 4, five items need three rows and a 136 px viewport. Use the same positive integer column count for wrapping and division. The outer padding model has one more space than rows. No items means zero content height.

```yaml
WrapCount: =2
TemplateSize: =40
TemplatePadding: =4
Height: |-
  =With({rowsN: RoundUp(CountRows(colProducts) / Max(1, 2), 0)},
      If(rowsN = 0, 0, rowsN * 40 + (rowsN + 1) * Self.TemplatePadding))
```

To cap at five rows, use `Min(5, rowsN)` in both terms and enable scrolling when the uncapped row count exceeds five. Keep all records in Items. Prefer the independent 40 above. In Studio an unbounded calculation reading Self.TemplateHeight during paste produced an enormous height despite no formula errors. An independent 40 and a separate bounded diagnostic both produced 136.

**Horizontal sizing.** Choose one direction. Never derive Width from TemplateWidth while TemplateSize also depends on Width.

- Known gallery width → set `TemplateSize` with comma-free arithmetic and a fixed count: `(Self.Width - 5 * Self.TemplatePadding) / 4`. Studio reads `TemplateSize` with the user's list separator when a screen is pasted: with Spanish regional settings `If(varX, 56, 178)` failed with "Comma" where "ParenClose" was expected (2026-12-18), while `galStats.Width / 4` came back unchanged. `validate.py` errors on a comma in `TemplateSize`. For a gallery occupying the entire parent, substitute `Parent.Width` after subtracting any parent insets or siblings. The minimum template is 1. Hide the empty gallery or give its viewport zero extent.
- Known horizontal template width → set `Width` to `With({n: Self.AllItemsCount}, If(n > 0, n * Self.TemplateWidth + (n + 1) * Self.TemplatePadding, 0))`. Use the source count for partial loading.
- Fixed columns with outer padding → for three columns of 90 and padding 4 reserve `3 * 90 + (3 + 1) * 4` = 286. The interior-only formula `3 * 90 + Max(0, 3 - 1) * 4` = 278 is appropriate for three controls with two internal gaps. A wrapped gallery of width 278 actually reported TemplateWidth 87.3333. Do not assume it has 90 px tiles.

**Studio evidence.** The sizing test used an empty Studio app. With gap 4, five 36 px rows measured 200 and five 55 px columns measured 295. Hiding children 3 and 4 in Play measured 120 and 177. Both 420 px width variants yielded four 100 px tiles. Four fixed 90 px tiles yielded 380. The probe uses a bounded height diagnostic and independent template values. These numbers test the cases above, not arbitrary data sources.

## Capped lists

For a list capped at five visible rows, give the vertical card and gallery `FillPortions: =0`. Use the same filtered local table in all formulas. For example, with a 46 px tab bar, 10 px gap, 28 px top padding and 18 px bottom padding the fixed part is 102 px.

| Property | Example |
|---|---|
| Gallery Items | `=Filter(colAssets, IsLoss = varLoss)` |
| TemplateSize and TemplatePadding | `=64` and `=0` |
| Gallery Height | `=64 * Min(5, CountRows(Filter(colAssets, IsLoss = varLoss)))` |
| Gallery ShowScrollbar | `=CountRows(Filter(colAssets, IsLoss = varLoss)) > 5` |
| Card Height | `=102 + 64 * Min(5, CountRows(Filter(colAssets, IsLoss = varLoss)))` |

Cap only the visible height. Applying `FirstN(..., 5)` to Items would make later records unreachable. Avoid measuring loaded gallery rows or reading a child container height to size its parent. Keep the template row in horizontal auto layout, inside a vertical stack if a divider is needed. Reset the gallery when changing filters so the first row is visible. If the list can be empty, handle that state and account for any message or removed gap in the height.

Check 3, 5 and 8 rows. The gallery should measure 192, 320 and 320 px with scrolling only in the last case. Scroll to row 8, then switch to 3 rows and verify the card shrinks. This example assumes local data. Verify delegation and count accuracy before applying it to a remote source.

## Containment

Studio keeps every child inside its container. A child larger than the container, or placed past its bottom, is moved and cut back, not clipped (2026-12-15). So:

- A `ManualLayout` card's `Height` must cover every child's `Y + Height`. In a responsive column, give cards a fixed `Height` (or `FillPortions` inside a column whose own `Height` is fixed) and put the scroll on the root container, never squeeze content to the screen height.
- Never size a control larger than its parent to hide something (the old `Parent.Width + 20` trick does not work inside a container).
- Center with formulas, never computed numbers: `X: =(Parent.Width - Self.Width) / 2`, `Y: =(Parent.Height - Self.Height) / 2`; over a sibling, `X: =btnName.X + (btnName.Width - Self.Width) / 2` (`design-system.md`). Center a child vertically with `Y: =(Parent.Height - Self.Height) / 2`; for a one-line label set `AutoHeight: =false`, `Height: =Parent.Height` and `VerticalAlign: =VerticalAlign.Middle`.

## UI sizes

A replica copied at the mock's pixel sizes (8–10 px text, 10–12 px icons) looked tiny and hard to read on a real screen. Use these minimums and scale the mock up to meet them:

| Element | Minimum | Usual |
|---|---|---|
| Caption, chip, tag, helper text | 12 px | 12–13 |
| Body text, list rows, inputs | 14 px | 14–15 |
| Card title | 15 px | 16–18 |
| Page title | 20 px | 26 (21 on a phone) |
| Standalone icon | 16 px | 16–20 (24–40 when it sits in a round badge) |
| Button, search, toolbar menu height | 32 px | 36 |
| Form field, nav item, date picker height | 32 px | 40 |
| Person picture | 24 px | 28–40 |
| Table row, one line of text | 36 px | 44–48 |
| List row height (two lines of text) | 52 px | 60–64 |
| Card padding | 16 px | 16–20 |
| Page side margin | 16 px | 24–32 |

Density comes from heights, gaps and margins, never from smaller text: a screen that feels big loses padding, and its content stays at 14 px. `build/sizes.py` holds these sizes: the components and the validator read them there, and the validator warns about a text button that is not 36 to 44 px high or leaves less than 16 px beside its label.

Sizes are px for `ModernText`, `ModernTextInput` and `ModernDatePicker`; classic controls take points, so write `px * 0.75` (14 px → 10.5). `validate/validate.py` warns below these minimums.

## Collapsible navigation

Only for a custom menu: the library `Sidebar` is not a gallery yet (`shadcn.md`). Every piece is a real control driven by a global variable, so it works before any data is connected.

- **Name variables so that blank means the design's first look.** Variables start blank (false). A menu group drawn open in the design uses an inverted name (`varMenuOptimizeClosed`, open while blank); one drawn closed uses `varMenu<Group>Open`. The selected item uses `Coalesce(varMenuActive, "Home")`. No `OnVisible` is needed.
- **Sidebar width:** a vertical `AutoLayout` container with `FillPortions: =0` and `Width: =If(varCollapsed, 72, 256)`. Fold it automatically on small screens by testing `(varSidebarCollapsed || scrX.Size < ScreenSize.Medium)` everywhere instead of the variable alone.
- **Menu row:** use a horizontal `AutoLayout` for the icon, label, count and chevron. Set the label, count and chevron to `Visible: =!collapsed`, and center the remaining icon when collapsed. If a single hover and click must cover the row, use a small `ManualLayout` wrapper with the horizontal content first and a transparent full-width `Classic/Button` last. Give that button a tooltip for the folded state.
- **Build the menu as one gallery** (see "Performance"): columns `Key`, `Label`, `Icon` (SVG data URI), `Badge`, `IsGroup`, `Parent`; `Items: =Filter(Table(...), Parent = "" || (!collapsed && Switch(Parent, "Optimize", !varMenuOptimizeClosed, ...)))`; `Height: =Self.AllItemsCount * 38`; the row button runs `If(ThisItem.IsGroup, Switch(ThisItem.Key, "Optimize", Set(varMenuOptimizeClosed, !varMenuOptimizeClosed), ...), Set(varMenuActive, ThisItem.Key))`. Sub-items get `PaddingLeft` 70 and a guide line `Visible: =ThisItem.Parent <> ""`. The bullets below describe the same parts drawn as separate controls.
- **Expand and collapse:** the group button runs `Set(varMenuXOpen, !varMenuXOpen)`; the chevron `Image` switches its SVG with `If(varMenuXOpen, down, right)`; the sub-items sit in their own container right after the row, `Visible: =varMenuXOpen && !collapsed`, with a 1 px guide line at the left.
- **Hidden children in an AutoLayout container** give their space back, so the rows below move up when a group closes (confirmed in Studio 2026-12-15).
- **User menu:** a block above the user row, `Visible: =varUserMenuOpen && !collapsed`, toggled by the avatar and the chevron button.

## Modals and forms

Recipe confirmed in Studio Play mode (2026-12-15): the row menu opened and its actions patched the row, the form validated, saved with `Patch`, notified and reopened empty.

- **Layer:** a `ManualLayout` container placed after the root container in the screen's children (later children draw on top), `X: =0`, `Y: =0`, `Width: =Parent.Width`, `Height: =Parent.Height`, `Visible: =!IsBlank(varEmpId)` or `=varJobOpen`. Blank means closed, so the design's first look needs no `OnVisible`.
- **Scrim:** the layer's first child, a `Classic/Button` covering it with `Fill` and `HoverFill` `RGBA(11, 11, 35, 0.45)`, no text, `OnSelect` that clears the variable. It blocks clicks on the screen below.
- **Text modes:** bind the outer layer to explicit values, e.g. `varTxMode = "Transferir" || varTxMode = "Solicitar"`. Use the same direct `Set(varTxMode, "")` for every dismissal. Keep resets and cleanup from reopening the layer. For a single Boolean use `Set(varOpen, false)`. Never use a no-op backdrop. The strict check recognizes kit-sized layers, literal close labels and direct resets for simple gates. Complex expressions, click interception and runtime state require Play.
- **Play test:** on each affected screen start closed, open each mode and try each available exit separately, reopening each time. Confirm the layer disappears and a control underneath works. Navigate away and back and repeat. Record screen, mode, exit and result. If stuck, inspect the actual state and the outer layer's Visible before and after the click. If the state stays open, check whether OnSelect fired, overlapping controls, DisplayMode, variable scope and other writers. If the layer is hidden, look for a second visible layer. Keep the cause unconfirmed until reproduced. Avoid blanket OnVisible resets that break intentional cross-screen opening.
- **Card:** a vertical `AutoLayout` container inside the overlay, centered with `X: =(Parent.Width - Self.Width) / 2`, `Y: =Max((Parent.Height - Self.Height) / 2, 16)`, `Width: =Min(560, Parent.Width - 32)`, a close button in its top right corner and `DropShadow: =DropShadow.Bold`.
- **Row actions:** the row's ⋮ button sets `varEmpId` to `ThisItem.Id`; the card reads the row with `LookUp(colTeam, Id = varEmpId)`. Its options are one gallery over `Table({Key, Label, Icon, Danger})` whose button runs `With({emp: LookUp(...)}, Switch(ThisItem.Key, "assign", Patch(colTeam, emp, {...}), "remove", Remove(colTeam, emp), ...)); Set(varEmpId, Blank())`. A label can depend on the row (`If(emp.Status = "On project", "Mark as free", "Assign")`).
- **Form fields:** each field is a container holding a `Text.Label` label and its input (8 px gap), inputs 40 px tall and 1 px inside the container, two per row with `Width: =((Parent.Width - 48) - 16) / 2`. Choose the controls as in `references/catalog.md`, "Modern or classic". Read them as `ModernTextInput.Text`, `ModernNumberInput.Value`, `ModernDropdown.Selected.Value`, `ModernRadio.Selected.Value`, `ModernToggle.Checked` and `ModernDatePicker.SelectedDate`; the classic set as `Classic/TextInput.Text`, `Classic/Radio.Selected.Value` and `Classic/Toggle.Value`. A `Classic/Toggle` that shows its text needs `Size` as the inputs: without it Studio writes "No" larger than the other fields.
- **Height from the content, with a maximum:** a modal card, a popover menu and a form section never take a hand-added fixed height: it clips the last row, leaves a scrollbar or leaves empty space at the bottom (Studio 2026-12-18). Its `Height` is its padding plus each visible child's height plus the gaps, `If(child.Visible, child.Height + gap, 0)` per child, capped for a modal: `Min(<content>, If(App.Width < 640, Parent.Height - 32, 640), Parent.Height - 32)`. A modal is at most 640 px tall and 640 px wide on a computer; a longer one scrolls its fields and keeps the title and the buttons in place (`kit.dialog_card` does it, `validate.py` warns). Read a text or control child by name; inline a container child's own height formula instead of `con….Height`, because an AutoLayout container whose height reads a nested container's height can collapse (`validate.py` warns). A field's error text adds height only while it is visible.
- **Save:** `If(IsBlank(Trim(txtTitle.Text)), Set(varTried, true), Patch(colPosts, Defaults(colPosts), {...}); <toast>; Set(varOpen, false); Set(varTried, false); Reset(txtTitle); ...)`. Seed a shared collection once in App.OnStart so `Defaults` has its columns; with a real source the same `Patch` targets the table. The user writes the real data source; the screen only needs the right shape.
- **Validation:** an error label under the field with `Visible: =varTried && IsBlank(Trim(txtTitle.Text))`, and the input's `ValidationState: =If(varTried && IsBlank(Trim(Self.Text)), "Error", "None")`.
- **Why not a Form control:** `Form`/`FormViewer` need a connected source to paste and bring their own layout, so the design cannot be matched. Use one only when the user asks for it by name.

## Popover menus

A menu that drops from a control (account menu under the avatar, column or "more" menus) keeps the screen visible: no scrim color.

- **Layer:** the same full-screen `ManualLayout` layer as a modal, after the root container, `Visible: =varProfileOpen`. The anchor toggles it (`OnSelect: =Set(varProfileOpen, !varProfileOpen)`) and shows it is open (`BorderThickness: =If(varProfileOpen, 2, 0)` on the avatar).
- **Catcher:** the layer's first child is a `Classic/Button` over the whole screen with `Fill`, `HoverFill` and `PressedFill` all `RGBA(0, 0, 0, 0)` and `OnSelect` that closes the menu. It is invisible and makes any click outside the menu close it, the way a web dropdown does. Without it the menu only closes from its own items.
- **Card:** placed under the anchor in screen coordinates (sidebar width + page padding for `X`; top padding + anchor `Y` + its height + 8 for `Y`), 260-300 px wide, white, 1 px border, `Radius*` 12-14, `DropShadow: =DropShadow.Regular`.
- **Content:** a header (name 15 semibold, email 12 muted), dividers as 1 px `Rectangle`s, the plain items as one gallery over `Table({Label, Icon})` (icon first, then a 36 px transparent button over the row, see "Clickable rows"), a segmented icon switch for the theme (Light / Dark, both bound to the active theme), a row with a value and a chevron grouped in its own container, a primary button and "Sign out" last. Every item closes the menu after its action.
- **Scrolling page:** the layer sits over the screen, so if the page scrolls the anchor moves and the menu does not. Anchor menus to controls that do not scroll, or close the menu when the page changes.

## Clickable rows and grouping

A menu row had no hover because its icon, texts and chevron were drawn after (on top of) the button.

- **Order:** later children draw on top and take the mouse. In a row made of an icon, texts and a transparent button, the button is the LAST child, covering the row; the content underneath stays visible through it. `validate.py` warns when a control lies on top of a transparent button.
- **Hover tint:** the button's `HoverFill` and `PressedFill` are translucent (`RGBA(11, 11, 35, 0.05)` / `0.10` on light, white at 0.07 / 0.12 on dark), never an opaque gray that hides the row. `pa_build.overlay_button` writes it.
- **Overlay in a gallery row:** the order is background, texts and images, the transparent row button, then the row's action buttons, so the texts never catch the click and the actions stay clickable (the rows could not be selected, Studio 2026-12-18). `validate.py` warns when a text or image follows a row button sized `=gal….Width`.
- **A whole card is one target:** the card's overlay covers the full card; a separate action on the card (an "Open" link) is drawn after it.
- **Row actions are icon-only:** 32 × 32 icon buttons with a tooltip in the app's language (Edit, Delete), never a label in a 36 px button: it wraps into "Edi / tar".
- **A disabled overlay is transparent:** a disabled `Classic/Button` paints Studio's grey `DisabledFill` over what it covers (the Admin column of the access matrix showed grey boxes). Clear `DisabledFill`, `DisabledBorderColor` and `DisabledColor`; `pa_build.overlay_button` writes them.
- **Studio moves what falls outside while it pastes:** it evaluates X and Y once with the sizes of that moment, and when the control does not fit its parent it replaces the formula with a fixed number (X -6 became 0; Y 34 in a row of 42 px became 20; X 38 inside a hidden menu became 1; Studio 2026-12-22; a gallery at X 34, Y 20 whose size came from other controls became 0, 0 and covered the axis texts, 2026-12-25). Give a stretched gallery no `Width`, keep X at 0 or more in every branch (`Max(0, ...)`), and read a Y that depends on the row from the row height, not from the gallery width. Put axis texts in rows and columns of an `AutoLayout`, or in the first column of the gallery, not under a gallery moved with X and Y.
- **A label can be the button:** when the row is an icon plus one text, the button carries the text itself (`Align.Left`, `PaddingLeft` past the icon) and is placed after the icon.
- **Group each row:** the parts of one row or field (icon, texts, chevron, button; label and input) go in a named horizontal or vertical `AutoLayout` container. Use a small `ManualLayout` wrapper only to overlay a full-row button on that content (`conProfileLanguage`, `conJobTitle`) so the Tree view shows the row as one item and it moves as one. Round icon buttons are a container holding the circle color, the icon and the button.

## Data-driven SVG (heatmap, gauge, legend)

An SVG drawing that shows data is a formula over a collection or variable, written so a person can swap the data source without touching the markup:

```
=With(
    {
        rows: 6,       // cells per column
        cell: 24,      // distance between cells, px
        side: 20,      // side of a cell, px
        level1: 1, level2: 10, level3: 20, level4: 30   // Count needed for each color level
    },
    "data:image/svg+xml;utf8," & EncodeUrl(
        "<svg xmlns='http://www.w3.org/2000/svg' preserveAspectRatio='none' viewBox='0 0 " & ... & "'>" &
        Concat(colHeat, "<rect x='" & RoundDown((ThisRecord.Index - 1) / rows, 0) * cell & "' ... fill='" &
            If(ThisRecord.Count >= level4, varTheme.Hex.Heat4, ...) & "'/>") &
        "</svg>"
    )
)
```

- Parameters and thresholds at the top in a `With` record, one per line with a `//` comment; the markup below only uses them.
- Data comes from a collection whose columns are listed in a comment where it is loaded (`colHeat: Index 1..174, Count`), with the line that builds it from a real source, for example a SharePoint list: `ClearCollect(colHeat, ForAll(Sequence(174), With({day: DateAdd(Today(), Value - 174)}, {Index: Value, Count: CountRows(Filter(Contributions, Date = day))})))`.
- Read columns as `ThisRecord.Column` inside `Concat`; colors come from `varTheme.Hex` so the drawing follows the mode.
- A gauge or progress arc reads one variable (`value: varTurnover`) and draws with `pathLength='100'` and `stroke-dasharray`.

**Numbers joined into SVG text are written with `Text(n, "0.0", "en-US")`.** A plain `& x &` follows the user's locale: with Studio in Spanish 12.5 becomes "12,5", `x='12,5'` is read as a list of positions, the letters scatter and bars vanish (Studio 2026-12-18). Never `"0.#"` or `"0.##"`: a whole number comes out as `12.`, the SVG refuses it and the shape vanishes (Studio 2026-12-22). `validate.py` warns on an SVG attribute joined without `Text(`.

## Apps with several screens

One `Screens:` block may hold several screens; Studio creates them all in one paste (`pa_build.write_app` for a new app).

- **Names:** each screen scopes its control names with its own subject (`conTalentSidebar`, `conPeopleSidebar`), so the same builder draws the shared sidebar on every screen.
- **Navigation:** `Navigate(scrPeople, ScreenTransition.Fade)` from nav items, "Details" links and row actions; the active nav item is fixed per screen (`ThisItem.Key = "people"`). Never `Navigate` in `OnVisible`: Studio refuses it ("la navegación no se puede usar aquí…", 2026-12-18). Restrict a screen by hiding the menu item and the buttons that open it for roles below its level; when its record is missing, pick a default record instead of leaving.
- **Shared state:** collections and variables are global. Seed shared demo data once through the guarded App.OnStart payload. Keep screen-only data lazy and preserve edits on re-entry. All reads and writes go to those collections, never to a list or connector, so the app works as soon as it is pasted (`../GUIDE.md`, "The app works the moment it is pasted"). Keep user edits across navigation. Pass the selection in a variable (`Set(varPeopleId, emp.Id); Navigate(scrPeople, ...)`), and open another screen's modal by setting its variable before navigating (`Set(varJobOpen, true); Navigate(scrTalent, ...)`).
- **Theme:** share one definition of `varThemes` and `varIconSets`. See `design-system.md` for the entry point and default setup screen for new apps.
- **Paste:** select a screen in the Tree view and paste; remove earlier copies of these screens first, or Studio renames the duplicates with `_1`.

## Text that must fit

- **One line:** a fixed-height `ModernText` writes `Wrap: =false` (`pa_build.text` does for token sizes): a long value that wraps inside a one-line box shows a scrollbar.
- **Two lines in a card:** a fixed height of 2 × line height, and the value clamped to the characters that fit, `If(Len(t) > n, Left(t, n - 1) & "…", t)` with `n` from the width. An overflowing `ModernText` scrolls instead of clipping.
- **Wrapping text:** `AutoHeight: =true` with a literal `Size`, never a token Size (`validate.py` errors; `design-system.md`).
- **Icon and label in one button:** estimate the label at 0.52 × size per character and keep 6–8 px between icon and text; never paste a formula that starts with `=` into `Len(...)` (`validate.py` errors on `(=`).
- **Tabs:** draw the selected tab's line (a 2 px primary bar under a ghost button per tab). `ModernTabList` with `TabListAppearance.Transparent` showed no selection line in Studio (2026-12-18). The underlined tab variant omits the clipped rectangular frame. Keep TabIndex 0 and review keyboard focus in Play. Selection alone does not identify focus.
- **Actions in a header row:** set `AlignInContainer` on each action; without it the button can stretch to the row height (a 70 px button).
- **Toolbars:** search, filter tabs and a state filter share one row when the screen is wide enough (`App.Width >= 1280`): the search is fixed at 280 px (`tpl_base.search_field`), the tabs keep their own width, the state filter is fixed. Narrower screens stack them. A search box never takes the whole row while its filters sit on another (2026-12-18).
- **Search box:** a search input shows the search icon inside on the left (an image over the input, the input with `PaddingLeft` about 38).

## Borders at a container edge

Studio cuts the side of a border that touches its parent's edge (2026-12-15: the top of a `Classic/Button` at `Y: =0` and the outer side of bordered cards in an `AutoLayout` column with no padding; 2026-12-18: the bottom of a `ModernDropdown` in a 40 px row with no padding, the right side of text inputs with 1 px of padding, the left side of a selected sidebar pill at X 1 of its gallery row).

- In an `AutoLayout` parent, give **2 px** of padding on every side when a child has a border, modern controls included, and add it to the parent's height. Auto-layout splits widths into fractions, so 1 px is not enough.
- In a gallery row, start a bordered child at **2 px** and shrink it by 4.
- In a `ManualLayout` parent, start a bordered container or classic control at 1–2 px, not 0 (a modern input at 0,0 keeps its border there).
- Library components keep their own inset (`X: =1`, `Width: =Parent.Width - 2`). An adapter that strips it and stretches the control must give the parent that padding.
- A line between two areas (sidebar and content) is a 1 px `Rectangle` with `FillPortions: =0` and `AlignInContainer: =AlignInContainer.Stretch`, not a container border.

- A border counts even when it is not always drawn: a formula (`BorderThickness: =If(selected, 1, 0)`, the selected sidebar pill) and a focus ring (`FocusedBorderThickness` above 0: Studio draws it after a click and keeps it while the control has focus; the breadcrumb button lost its right side, 2026-12-19). Both need the same room.
- Buttons over a drawing (a chart in an SVG) take a **whole number of px per mark**, and the drawing reads that same number: with a fraction, Studio moved the buttons of a gallery away from the marks, more with each column (2026-12-25). `shadcn_charts.py` keeps it in a hidden rectangle. `validate.py` warns when the `TemplateSize` of a gallery over a drawing divides, and when Studio could move that gallery to 0 while it is pasted.
- A `VariableHeight` gallery does not grow around a nested gallery: Studio drew the inner rows on top of their header (2026-12-21). For grouped rows use one flat `Vertical` gallery with a row per group and a row per record (`TableGrouped`). `validate.py` warns.
- Keep a visible focus indicator on transparent targets. Inspect edge clipping in Studio Play. Preserve pointer coverage and geometry. Give the action a meaningful Tooltip.

`validate.py` warns on all of these.

## Widths in a form column

A child with `AlignInContainer` Start, Center or End is not stretched: in a vertical `AutoLayout` it needs its own `Width`, or Studio gives it a default width and it does not line up with its siblings (Studio 2026-12-19: a name field was narrower than the dropdown row under it). A form field takes no alignment of its own: it stretches to the column, and in a row of fields the row's `LayoutAlignItems` decides. `validate.py` warns.

## Heights of stacked sections

A container that holds sections takes its height from them with `fit_expr` (padding, every visible child and the gaps between them), never from a hand-written sum. A hand sum once forgot the padding and one 16 px gap: 18 px short, so the last list was cut and the page lost its bottom padding. When a formula must pick one of several panels (`Switch` on the selected tab), write the fixed part from the same terms the container uses: padding, each fixed child, each gap.

## A row and its children

A child taller than the room its row gives it (row height minus top and bottom padding) is cut at the bottom: a 68 px row with two 72 px fields hid the bottom border of every dropdown (Studio 2026-12-18). Take the row's height from its children (`Max(height_of(a), height_of(b))`, `fit`). `validate.py` errors when a row has a literal height and a child's height is known (numbers, other controls' heights, `If`, `Max`, `Min`). The same check found the cut in four library components (TimePicker, DataTable header, TableList, ShellMobile) and they were fixed.

## The end of a scrolling page

Studio drops `PaddingBottom` at the end of a scroll: the last section of every page touched the bottom of the screen with `PaddingBottom: =32` (2026-12-18). A page that fills the screen (`Height: =Parent.Height` or `FillPortions` above 0) and scrolls keeps `PaddingBottom` at 2 or less (2 keeps a bordered child whole) and ends with `pa_build.scroll_end(name, h)`, an empty spacer; the gap before it adds to `h`. `validate.py` warns otherwise. Containers sized to their content are not checked.

## Icon buttons

The library emits a decorative icon beneath the original transparent button. When a background is needed, a passive layer preserves the original inset, radius and selected fill. Use translucent hover and pressed fills so the icon stays visible. Studio flags a foreground image forwarding Select with TabIndex -1, and TabIndex 0 duplicates the stop. Row actions are 36 px with an 18 px icon.

## Drawings from data

Draw timelines, flows and charts that come from data with controls: a gallery per series (rows, ticks, steps), texts, and containers for bars and cards. An SVG built in a formula (`"data:image/svg+xml;utf8, " & EncodeUrl(...)`) came out piled up in Studio (2026-12-18: every bar on one row, labels cut at the top), and nothing in Studio shows why. A gallery whose item width comes from data reads it from a hidden control (`TemplateSize: =rctStepW.Width`), because `TemplateSize` cannot hold commas. This covers drawings whose parts hold controls or are placed one by one (steps, cards). Charts come from the library (`shadcn.md`, "Charts"): one SVG with the size of its control in pixels, with transparent buttons over it. A dense grid of cells (heatmap, month calendar), a gauge or a legend stays one SVG, as in "Data-driven SVG", with every number joined through `Text(n, "0.0", "en-US")`.

## Performance

What makes expand, collapse and tab switching feel slow is the number of controls that recalculate and get laid out again, not the variable itself. Microsoft's guidance:

- Fewer controls: repeated rows in one `Gallery` instead of one set of controls per row ([code optimization](https://learn.microsoft.com/en-us/power-apps/guidance/coding-guidelines/code-optimization), [top performance issues](https://learn.microsoft.com/en-us/power-platform/architecture/key-concepts/performance/top-issues)). One screen went from 250 to 133 controls this way.
- A menu group that opens is a filter on the menu gallery's `Items`, not a hidden container: one gallery re-filters instead of dozens of controls changing `Visible`. With "Enhanced performance for hidden controls" (on in apps since December 2022) a control hidden at start is only rendered when it is shown ([speed up app load](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/fast-app-page-load)).
- Keep formulas of many controls off one shared expression where a gallery can hold it once; avoid references to controls on other screens ([large apps](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/working-with-large-apps)).
- Judge speed in Play mode or the published app; Studio's edit mode is slower.

### Limits and thresholds

Each row says whether Microsoft documents it as a hard limit, as guidance, or whether only the community repeats it. Guidance is not a rule that Studio enforces.

| Criterion | Threshold | Kind | Source |
|---|---|---|---|
| Controls per screen | about 300 | Studio evaluates estimated complexity. The validator warns above 300 raw controls and reports lower review bands separately | [App checker performance tips](https://www.microsoft.com/en-us/power-platform/blog/?p=5922) (2019) |
| Controls per app | about 500 | Community only, no current Microsoft source | community articles |
| Nested galleries | two levels at most | Microsoft limit; avoid nesting at all where a filter does the job. `validate.py` errors on a third level | [Gallery control](https://learn.microsoft.com/power-apps/maker/canvas-apps/controls/control-gallery), [app design guidelines](https://learn.microsoft.com/en-us/power-apps/guidance/coding-guidelines/app-design-guidelines) |
| Data row limit for queries that do not delegate | 500 by default, 1 to 10,000 | Microsoft limit (`references/powerfx.md`, "Delegation") | [Delegation overview](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/delegation-overview) (2026) |
| Rows a gallery loads at a time | pages of 100 | Microsoft guidance: ask a source for about 100 to 200 rows per screen | [Small data payloads](https://learn.microsoft.com/en-nz/power-apps/maker/canvas-apps/small-data-payloads) |
| Local cache collection | under 500 records | Microsoft guidance, for lookups that would otherwise call the source once per row | [Code optimization](https://learn.microsoft.com/en-us/power-apps/guidance/coding-guidelines/code-optimization) |
| One formula | far below 256,000 characters | Microsoft guidance: almost every app with a slow Studio has one | [Large apps](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/working-with-large-apps) |
| Media in the app | 200 MB in all, 64 MB per file | Microsoft limit; prefer SVG to PNG and remove unused media | [Multimedia files](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/add-images-pictures-audio-video) |
| A Power Automate call | about 0.6 s of fixed cost | Microsoft guidance: never fill collections through a flow | [Speed up app load](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/fast-app-page-load) |

### Rules without a number (Microsoft guidance)

- Choose `App.StartScreen` independently of OnStart. Keep navigation out of OnStart and OnVisible. Install shared constants and reactive theme and icon records in App.Formulas. Initialize mutable defaults and required shared sample data once in OnStart.
- A gallery keeps `DelayItemLoading: =true` (the catalog default) and shows `LoadingSpinner: =LoadingSpinner.Data`; its `TemplateSize` is never 0, which makes it draw every row.
- A text input that many formulas read (Microsoft names 20 references) waits for the user: `DelayOutput: =true` on `Classic/TextInput` and `ModernCombobox`, `TriggerOutput: =TriggerOutput.Delayed` on `ModernTextInput`.
- Repeated buttons or rows are one gallery; layered images are one `Image` whose formula picks the picture.
- Store `galX.Selected` in a variable when other screens need it, use `galX.AllItemsCount` instead of `CountRows(galX.AllItems)`, and never `Patch` the gallery's own source from an `OnChange` inside it.
- `Collect(colY, ForAll(colX, ...))` and `Patch(source, ForAll(...))`, not `ForAll(colX, Collect(colY, ...))`; `Concurrent` only for independent calls.
- No call per row: a `LookUp`, `Filter` or `First` against a data source inside a gallery template runs once per row (50 rows, 51 calls). Load the lookup table once into a collection, or use a server view ([top performance issues](https://learn.microsoft.com/en-us/power-platform/architecture/key-concepts/performance/top-issues)).
- No reads across screens: pass data with the context record of `Navigate` or a global variable, never by reading a control on another screen (App Checker reports it as inefficient delay loading).
- Images in a gallery are small: Dataverse thumbnails (about 1 KB), never a full SharePoint image per row; the full image only on the detail screen ([efficient calculations](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/efficient-calculations)).
- Once real sources are connected: independent loads go inside one `Concurrent` (the wait is the slowest load, not the sum), `ShowColumns` brings only the columns the app uses, and no collection is filled through Power Automate ([Concurrent](https://learn.microsoft.com/en-us/power-platform/power-fx/reference/function-concurrent)).

`validate.py` checks most of these: errors for a third gallery level, `TemplateSize: =0` and `Navigate` in the app's `.OnStart.txt`; warnings for `DelayItemLoading: =false`, a text input that filters without delayed output, `ForAll` that writes per row, `CountRows(gal.AllItems)`, a source call or remote image inside a gallery, a read of another screen's control, a flow that loads data, an `OnChange` inside a gallery that writes to the gallery's own source, a formula over 100,000 characters and data loads in OnStart; a note above 500 controls in an app. `validate.py --source sharepoint` (or `dataverse`, `sql`; with `--lists colA,colB`, or every `col*` collection by default; `--sharepoint` still works) also warns on formulas that stop delegating once the collections become that source: the connector's own limits in `references/powerfx.md`, "Delegation", a function, `&` or the column on the right inside a predicate, `ClearCollect(colX, Source)`, and on SharePoint `Max(List, ID)`.

The local complexity review starts at 180 raw controls because Studio flagged a screen with 181. It also flags a five-row scenario above 300. That scenario adds four copies of each template descendant once, without multiplying nested galleries. It estimates possible rendering work, not the Studio score. Large repeated layouts are ordered type and variant matches of at least ten nodes. Compare bindings and behavior before extracting components. Preserve visual quality over counts.

### Before handing over

- App Checker (stethoscope), Performance section: no warnings left, or each one explained.
- Monitor while clicking through the main task: no call that repeats per row, no flow that fills a collection.
- Settings > General > Data row limit = 1 while testing: every query that does not delegate then shows one row. Set it back afterwards.
- Settings > "Preload app for enhanced performance" on, unless the app holds sensitive media: preloaded resources sit on an endpoint without authentication.
- Judge speed in Play mode or the published app.

## Responsive

### Check section heights before pasting

A dashboard can show the top bar and metrics while the body is blank. In one dashboard the body used `Max(conMain.Height, conAside.Height)`, and the columns added heights of conditionally visible cards. This is a risk pattern. The Studio screenshot alone does not establish the cause.

- Give the body a height from the available screen space and the space its contents need. For example, `Height: =If(Self.Width >= 1090, Max(564, Parent.Height - 204), 1136)` assumes a parent with known height, 204 px reserved outside the body, and two sections needing 1136 px when stacked. Measure these values for each screen, including narrower breakpoints. Set `FillPortions: =0` for a fixed-height section inside a vertical stack and let the outer stack scroll.
- Alternatively use `FillPortions` within a parent whose height is already known. Keep the sizing direction from the parent to the columns. Test the initial state with blank variables as well as expanded and collapsed states.
- `validate.py --strict` blocks a direct `Height` reference from an `AutoLayout` to a descendant container with nonconstant height, conditional visibility or flexible portions. Fixed visible cards and unrelated siblings are allowed. This static check cannot evaluate arbitrary Power Fx or prove rendering. In Studio, check the first section below the header and the final card at the target size and each breakpoint.

### Dashboard structure

A replica of a desktop design must still fill the screen (a fixed 980×700 frame stayed a small box in the middle of a large screen). The usual dashboard shape:

1. `conRoot` (`AutoLayout`, vertical, the whole screen, `PaddingLeft/Right` 24–32, `LayoutGap` 16, `LayoutOverflowY: =LayoutOverflow.Scroll`).
2. A top bar row (`FillPortions: =0`, fixed `Height`): brand group `FillPortions: =1`, nav fixed width, right group `FillPortions: =1` with `LayoutJustifyContent: =LayoutJustifyContent.End`, so the nav stays centered.
3. A body row (`FillPortions: =1`) with a main column (`FillPortions: =2`) and a side column (`FillPortions: =1`). Below Large switch it with `LayoutDirection: =If(scrName.Size >= ScreenSize.Large, LayoutDirection.Horizontal, LayoutDirection.Vertical)` and give the columns a fixed `Height` there.
4. Use vertical `AutoLayout` cards inside the column. Use `FillPortions: =0` with a content-based height or 1 to take remaining space. Align rows with `LayoutJustifyContent.SpaceBetween` and stretch full-width children. Use `GridLayout` for shared tracks.

### Breakpoints

1. In Studio, set Settings > Display > App layout = **Adaptable**. This app setting is not part of the YAML; tell the user to set it.
2. Read the breakpoint from the screen: `scrName.Size` is 1 Small (< 600 px), 2 Medium (< 900), 3 Large (< 1200) or 4 ExtraLarge. Compare it with `ScreenSize.Small` .. `ScreenSize.ExtraLarge`.
3. Columns per breakpoint: `=Switch(scrName.Size, ScreenSize.Small, 1, ScreenSize.Medium, 2, 4)`. Card width in a wrapping row: `=(Parent.Width - paddingLeftRight - gap * (n - 1)) / n`, with `FillPortions: =0`.
4. Hide the sidebar below Large and show a hamburger icon that toggles a variable: `Visible: =scrName.Size >= ScreenSize.Large || varMenuOpen`.
5. Check the canvas at Studio's size buttons (600×768, 900×768, 1200×768) and in the preview with a phone preset.
