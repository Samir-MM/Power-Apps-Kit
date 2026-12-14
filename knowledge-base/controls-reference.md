# Controls reference (verified in Studio)

One section per control. Only what Studio accepted in the user's tenant. Official property docs live in `canvas-apps/controls/`. Date format: YYYY-MM-DD.

## ModernText

- YAML: `Control: ModernText@1.0.2` (copied from Studio, 2026-12-08).
- Works: `Text`, `Size`, `Color`, `FontWeight` (`FontWeight.Semibold`), `Align` (`Align.Center`), `VerticalAlign`, `AutoHeight`, `AlignInContainer`, `FillPortions`, `Width`, `Fill`.
- Renamed from the old control: `FontColor`→`Color`, `FontSize`→`Size`, `Weight`→`FontWeight`.
- Gotcha: a fixed `Height` showed a scrollbar inside each text. `AutoHeight: =true` and no `Height` fixed it (2026-12-09).
- Limit: one color per control. A colored link inside a sentence needs a separate text control.

## ModernButton

- YAML: `Control: ModernButton@1.0.0` (copied from Studio, 2026-12-08).
- Works: `Text`, `Appearance: =ButtonAppearance.Primary`, `Height`, `Width`, radius properties, `Size`, `Color`.
- Limit: no `Fill`. `BasePaletteColor` builds a palette, and black comes out gray. Default color measured: `#316ab7`.
- Need a custom button color? Use the classic button below.

## Classic button

- YAML: `Control: Classic/Button@2.2.0` (written from memory, accepted by Studio, 2026-12-09).
- Works: `Text`, `Fill`, `Color`, `HoverFill`, `PressedFill`, `BorderThickness`, `Size`, `FontWeight`, `Height`, `RadiusTopLeft` and the other three radii, `AlignInContainer`.
- Observed: the label looked a little larger than modern text of the same `Size`.

## ModernTextInput

- YAML: `Control: ModernTextInput@1.1.4` (copied from Studio, 2026-12-08).
- Works: `Placeholder`, `Appearance: =Appearance.Outline`, `Height`, `BorderColor`, `BorderThickness`, the four radii, `AlignInContainer`.
- Docs list but not yet pasted: `Type` (`TextInputType.Password`, `Multiline`, `Search`), `Default`, `Required`, `DisplayMode`.

## HtmlViewer (HTML text)

- YAML: `Control: HtmlViewer@2.1.0` (copied from Studio, 2026-12-09). Property: `HtmlText`.
- Works inside it: `linear-gradient`, `radial-gradient`, `border-radius`, `box-shadow`, `opacity`, absolute positioning inside a `position:relative` root.
- Rule 1: size the root with pixels from the control: `"<div style='position:relative;width:" & (Self.Width - 20) & "px;height:" & (Self.Height - 20) & "px;overflow:hidden;...'>"`. `width:100%;height:100%` rendered nothing.
- Rule 2: it shows a vertical scrollbar if the content fits exactly. Make the control 20 px larger than its parent (`Width: =Parent.Width + 20`, `Height: =Parent.Height + 20`) so the scrollbar falls outside the clipped parent container.
- Use it for decorative backgrounds instead of stacking containers.

## GroupContainer

- YAML: `Control: GroupContainer@1.5.0` with `Variant: AutoLayout` or `ManualLayout`. Version taken from old exported apps. Works in new screens (2026-12-09).
- Always set `LayoutMinHeight: =0` and `LayoutMinWidth: =0`. Without them Studio renders small containers about 100 px tall and clips siblings.
- Always set the four `Radius*` properties and `DropShadow: =DropShadow.None`.
- Inside a horizontal AutoLayout container, children stretch to the row height and ignore `Height`. Set `AlignInContainer: =AlignInContainer.Center`.
- Overlay trick: a `ManualLayout` container holding a background control and a content container, both at `X: =0`, `Y: =0` and the parent's size, shows the content on top of the background.
- Circles: a container with equal `Width` and `Height` and `Radius*` of half that value.

## Not yet seen in Studio

Dropdown, Data Grid, Date picker, Gallery (modern), Checkbox (modern), Icon, Image. Ask the user to add the control and copy its code before using it.
