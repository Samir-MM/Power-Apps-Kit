# Layout: from HTML/CSS to containers

All layout is built with `GroupContainer@1.5.0`. Each row of the mapping table below is deterministic, so a program can apply it with no AI. Verified in Studio on 2026-12-14 (`patterns/responsive-shell.pa.yaml`).

## Container variants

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
- The root container takes the whole screen with `X: =0`, `Y: =0`, `Width: =Parent.Width` and `Height: =Parent.Height`.
- `ModernText` with `AutoHeight: =true` sizes itself to its text. Never also set `Height`, or long text gets a scrollbar.
- Use one `ModernText` per color. A differently colored word needs its own control.

## Responsive

1. In Studio, set Settings > Display > App layout = **Adaptable**. This app setting is not part of the YAML; tell the user to set it.
2. Read the breakpoint from the screen: `scrName.Size` is 1 Small (< 600 px), 2 Medium (< 900), 3 Large (< 1200) or 4 ExtraLarge. Compare it with `ScreenSize.Small` .. `ScreenSize.ExtraLarge`.
3. Columns per breakpoint: `=Switch(scrName.Size, ScreenSize.Small, 1, ScreenSize.Medium, 2, 4)`. Card width in a wrapping row: `=(Parent.Width - paddingLeftRight - gap * (n - 1)) / n`, with `FillPortions: =0`.
4. Hide the sidebar below Large and show a hamburger icon that toggles a variable: `Visible: =scrName.Size >= ScreenSize.Large || varMenuOpen`.
5. Check the canvas at Studio's size buttons (600×768, 900×768, 1200×768) and in the preview with a phone preset.
