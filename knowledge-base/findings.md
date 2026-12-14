# Findings

Facts proven in the user's tenant or in the official docs. One dated line per fact, with its source. Unproven claims go in `unverified-claims.md`.

## Paste works

- 2026-12-08 (Studio): pasting Live YAML into a new app works. A screen with `ModernText@1.0.2` and `ModernButton@1.0.0` pasted and rendered.
- 2026-12-08 (Studio): `screens/Dashboard.pa.yaml` pasted and rendered containers, modern text and button.
- 2026-12-09 (Studio): `screens/Login.pa.yaml` pasted and the user confirmed it looks the same as `design/login.html`. It uses containers, modern text, modern text input, a classic button and an HTML control. Per-control details are in `controls-reference.md`.

## Ground truth: what Studio generates today

User copied this from Studio for a new screen with a text and a button:

```yaml
Screens:
  Screen1:
    Children:
      - Text1:
          Control: ModernText@1.0.2
          Properties:
            X: =40
            Y: =40
      - Button1:
          Control: ModernButton@1.0.0
          Properties:
            X: =60
            Y: =60
```

User copied this for a text input:

```yaml
Screens:
  Screen1:
    Children:
      - TextInput1:
          Control: ModernTextInput@1.1.4
          Properties:
            X: =40
            Y: =40
```

- Default property values are omitted. Only changed properties are written.
- When unsure about a control name or version, ask the user to add that control in Studio and copy the code.

## HTML text control (`HtmlViewer`)

User copied this from Studio on a blank screen (2026-12-09):

```yaml
Screens:
  Screen2:
    Children:
      - HtmlText2:
          Control: HtmlViewer@2.1.0
          Properties:
            X: =40
            Y: =40
```

- The docs call it the "HTML text control" and the property `HtmlText`. Source: `canvas-apps/controls/control-html-text.md`. The docs do not mention the YAML name `HtmlViewer`, so that name comes from Studio only.
- Use it for decorative backgrounds (circles, gradients) written as HTML with inline styles, instead of stacking many containers.
- Docs rule: the control assumes `HtmlText` is relatively positioned. For absolute positioning, wrap the content in `<div style='position:relative'>...</div>`.
- Docs rule: default browser styling may be removed for some elements, so write styles inline.
- Tested 2026-12-09: gradients, `border-radius`, `box-shadow` and `opacity` render. See `controls-reference.md`.

## Control versions

| Control | Current in Studio | Seen in old exported apps |
|---|---|---|
| Text | `ModernText@1.0.2` | `Text@0.0.51` |
| Button | `ModernButton@1.0.0` | `Button@0.0.45` |
| Text input | `ModernTextInput@1.1.4` | not seen |
| HTML text | `HtmlViewer@2.1.0` | not seen |
| Container | `GroupContainer@1.5.0` (works) | `GroupContainer@1.5.0` |
| Classic button | `Classic/Button@2.2.0` (works) | not seen |
| Gallery | not yet checked | `Gallery@2.15.0` |
| Image | not yet checked | `Image@2.2.3` |
| Rectangle | not yet checked | `Rectangle@2.3.0` |
| Check box | not yet checked | `Classic/CheckBox@2.1.0` (classic) |

- 2026-12-08 (observed): real exported screens write control versions. This contradicts the video claim that versions are not written.
- Use the versions Studio generates now. Do not copy versions from old apps without checking.

## Modern vs classic controls

- Use modern controls (Fluent 2) for new screens. Source: `canvas-apps/controls/modern-controls/overview-modern-controls.md`.
- Classic controls carry a `Classic/` prefix in YAML. Modern ones do not.
- The modern Table control is deprecated. Use Data Grid. Same source.
- Old exported apps mix both kinds.
- Modern Text and Button properties were renamed: `FontColor`→`Color`, `FontSize`→`Size`, `Weight`→`FontWeight`. Sources: `modern-control-text.md`, `modern-control-button.md`. Old apps use the old names.
- Modern Button appearance values are `ButtonAppearance.Primary` and similar, not `'ButtonCanvas.Appearance'.Primary`.
- Text input properties per docs: `Default`, `Placeholder`, `Type` (`TextInputType.Password`), `Required`, `DisplayMode`, `Appearance`, `Fill`, `BorderColor`, `Size`, `Color`. Source: `modern-control-text-input.md`. Pasted and accepted: `Placeholder`, `Appearance`, `BorderColor`, `BorderThickness`, radii.

## YAML format (from two real exported screens)

Format is Power Apps source code (`*.pa.yaml`), the only Active schema. Source: `canvas-apps/power-apps-yaml.md`. `pac canvas pack/unpack` are deprecated and use the retired `.fx.yaml` format, so do not build on them.

- Root `Screens:` > screen name > optional `Properties:` (for example `OnVisible`) > `Children:` (list).
- Each control: `- Name:` then `Control: Type@version`, optional `Variant:` (`AutoLayout`, `ManualLayout`, gallery layouts) and optional `Group:`, then `Properties:`, then `Children:`.
- Every formula value starts with `=`. Multi-line formulas use `|-` blocks, or a double-quoted string with `\n` escapes.
- An empty property is written `=` with nothing after it.
- Gallery templates are its `Children`. They use `ThisItem`, `Parent.TemplateWidth`, `Parent.TemplateHeight`.
- Controls refer to each other by name (`tblProductos_8.Selected`) and to themselves with `Self`.
- Custom components appear as `Control: CanvasComponent` + `ComponentName: new.X`. They come from a component library and are not available in a blank app.
- Real apps depend on things outside the screen: theme variables (`myTheme`, `myIcons`), data sources, collections, other screens. A screen pasted alone into a blank app shows name errors until those exist.

## Open problems

- 2026-12-08: in `Dashboard.pa.yaml`, a vertical scrollbar appeared inside every modern Text that had a fixed `Height`. Fix applied in `Login.pa.yaml` (`AutoHeight: =true`, no `Height`) and no scrollbar appeared. Not re-pasted in the Dashboard yet.
- 2026-12-09: the label of the classic button looks slightly larger than modern text of the same `Size`.

## Layout lessons from the Login paste (2026-12-09)

- The overlay trick works: a `ManualLayout` container with an HTML control and a content container, both at `X: =0`, `Y: =0` and parent size, shows the content on top.
- Small containers need `LayoutMinHeight: =0` and `LayoutMinWidth: =0`, or Studio renders them larger than their `Height` and `Width`. Old exported apps set these everywhere. Confirmed in Studio 2026-12-09.
- See `validator-errors.md` for the open items.

## Login second paste (2026-12-09)

- Confirmed (Studio): `HtmlViewer@2.1.0` renders `radial-gradient`, `linear-gradient`, `border-radius`, `box-shadow` and `opacity` when the HTML root uses pixel sizes from `Self.Width` and `Self.Height`. `width:100%;height:100%` rendered nothing.
- Confirmed (Studio): `LayoutMinHeight: =0` and `LayoutMinWidth: =0` fixed the oversized logo and form clipping.
- Observed: `HtmlViewer` showed a vertical scrollbar when the HTML box was exactly `Self.Height`. Subtracting 6 px did not remove it. Fix confirmed 2026-12-09: make the control 20 px larger than its clipped parent.
- Observed: `ModernButton` with `BasePaletteColor: =RGBA(17, 17, 17, 1)` renders mid gray, not black. The docs list no `Fill` for it. Solution that worked: the classic button `Classic/Button@2.2.0` with `Fill`.
- Observed: containers inside a horizontal auto-layout container stretch to the row height despite `Height`. Set `AlignInContainer: =AlignInContainer.Center` on them.

## Clipboard encoding (2026-12-09)

- Observed (Studio): accents pasted as `sesi√≥n`, `electr√≥nico`. The file was valid UTF-8, but `pbcopy` read it as MacRoman because the shell has no `LANG` or `LC_ALL`.
- Rule: always copy with `LC_ALL=en_US.UTF-8 pbcopy < file`, then check with `LC_ALL=en_US.UTF-8 pbpaste | grep -c "<accented word>"`.
- Measured (Studio screenshot): the default `ModernButton` primary color is `RGB(49, 106, 183)` = `#316ab7`. The mock uses the same value.
