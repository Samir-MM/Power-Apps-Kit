# Reading the catalog

Open `catalog/catalog.json` relative to the `powerapps-yaml` skill. It contains three sections.

- `index` lists the control type, exact YAML version, status, insertion path and property counts.
- `context` holds the screen and parent layout properties.
- `controls` maps exact Power Apps names to full records. Preserve slashes in names such as `Classic/Button`.

Read only the entry needed. From the skill directory, for example, run

```bash
python3 -c 'import json, sys; print(json.dumps(json.load(open("catalog/catalog.json", encoding="utf-8"))["controls"][sys.argv[1]], indent=2, ensure_ascii=False))' 'Classic/Button'
```

Each record contains these fields.

| Field | Meaning |
|---|---|
| `yaml` | Exact `Control:` value to write |
| `variants` | Allowed `Variant:` values; empty means no Variant |
| `node_keys` | Node keys the control requires next to `Control` |
| `family` | `modern` or `classic` |
| `status` | `preview` controls may change name or properties |
| `visual` | What renders when color and border properties are set |
| `notes` | Facts seen in Studio; read them before using the control |
| `example` | A snippet that pasted with zero errors |
| `parent_context` | Which extra child properties apply under AutoLayout or GridLayout parents (listed under `context`) |
| `output_properties` | Readable from formulas (`ctl.Selected`, `ctl.Value`), never set in YAML |
| `properties.<Name>.type` | `Text`, `Number`, `Color`, `Boolean`, `enum:<Enum>`, `Table`, `Record`, ... |
| `properties.<Name>.values` | Enum members; write them as `=<enum>.<Member>` |
| `properties.<Name>.default` | Studio's default (dropped from copies); omit the property to keep it |
| `properties.<Name>.verified` | `true`: the property was pasted and accepted by Studio |
| `properties.<Name>.variants` | The property only exists in these variants |

A property without `verified: true` was never pasted, and `validate.py` warns when one is used. Only four remain, and they cannot be verified without a connected data source:

| Control | Property | Why it is unverified | What to do |
|---|---|---|---|
| `Form`, `FormViewer` | `DataSource` | Needs a data source connected to the app (Excel, SharePoint, Dataverse); an inline `Table()` is not accepted as a form source | Leave it out of the YAML. Tell the user to connect the source and set it in Studio. |
| `Form`, `FormViewer` | `Item` | Needs a record from that data source | Same. Typically `=galOrders.Selected` once the source is connected. |

The form's fields (data cards) are also not in the catalog. Studio generates them when `DataSource` is set. Paste a form as an empty shell (`Variant`, `Layout`, size and style only) and list the manual steps in your answer. To build an editable form entirely in YAML, use input controls (`ModernTextInput`, `ModernDropdown`, ...) inside containers, plus a button whose `OnSelect` runs `Patch(...)`.

The `context` section holds the screen properties and the parent-context properties (`AlignInContainer`, `FillPortions`, `LayoutMin*`/`Max*`, `LayoutGrid*Start`/`End`).

Property names and types come from the local control definitions. Versions, defaults, enum members, visuals and notes come from pasting into Studio. The generated JSON is read-only. Catalog maintainers use the full project and the builder skill’s flow B.

## Modern or classic

Choose per control, not per screen (user rule, 2026-12-15: a radio in the job form kept Fluent blue because it was modern).

| The design | Use | Why |
|---|---|---|
| Plain, close to the Fluent look, little styling | Modern (`ModernTextInput`, `ModernDropdown`, `ModernRadio`, `ModernToggle`, `ModernDatePicker`, `ModernButton`) | Accessible defaults, less YAML |
| Styled to a brand: exact fills, borders, radii, selection and hover colors, transparent inputs | Classic (`Classic/TextInput`, `Classic/DropDown`, `Classic/Radio`, `Classic/Toggle`, `Classic/Button`) | Classic controls expose `HoverFill`, `PressedFill`, `FocusedBorderColor`, `RadioSelectionFill`, `ChevronFill`, `SelectionFill`, `TrueFill`, `HandleFill`; modern ones follow the theme palette |
| The user names a control | That control | Their call |

Classic controls take `Size` in points (px × 0.75).

Classic controls confirmed in Studio (2026-12-15):

- Dropdowns and choice lists are modern by default (user rule, 2026-12-15): `ModernDropdown` for one pick, `ModernCombobox` for several (`SelectMultiple: =true`) or a searchable pick. Their open list has a border and a shadow; the classic list looked flat. They take `Radius*` themselves; wrap a control in a rounded container with the border only when it has no radius properties.
- The modern open list stays white in a dark theme and its items use `Color`. So the theme has a `Field` group (`Fill`, `Text`, `Label`) per mode: dark text in both modes, and in dark mode a light box fill, like a light pill on a dark screen. Confirmed in Studio (2026-12-15).
- `Classic/DropDown` only when the user asks for it: it has no `Radius*` (box it in a rounded container, borderless, 1 px inside), its `Fill` also paints the open list (never transparent), and in a dark theme set `HoverColor` and `PressedColor` too, or the hovered text turns black.
- `Classic/Radio` with `Layout.Horizontal` needs `Height` 44 or more, or it shows a scrollbar.
- `Classic/TextInput` takes the four `Radius*` itself.

## Element role → control

Classify every element of the design before writing YAML (feedback on the Huddly replica, 2026-12-15: a screen built only from text, images and HTML looks right but does nothing). The control is chosen by what the user does with the element, not by how it looks.

| The element in the design | Control | Notes |
|---|---|---|
| Button, pill button, nav or tab item, clickable chip, "View all →" link | `Classic/Button` when the fill must be exact (dark, white, brand), else `ModernButton` | Give it `OnSelect`, even a placeholder such as `Set(varNavTab, "Home")`. An icon button is the `Image` first and a transparent `Classic/Button` after it on top, so hover and click cover the icon (`layout.md`, "Clickable rows") |
| Selected state of a nav bar or segmented control | One `Classic/Button` per item, `Fill`/`Color` from a variable | `Fill: =If(Coalesce(varNavTab, "Home") = "Home", dark, transparent)` |
| A row of tabs that switches the content below (Overview, Tasks, Files…) | `ModernTabList` with `Items: =Table({Value: "Overview"}, …)`, `Appearance: =TabListAppearance.Transparent`, a 1 px `Rectangle` under it for the baseline | Each content block gets `Visible: =Coalesce(tabX.Selected.Value, "Overview") = "Overview"`; `Coalesce` covers the moment before any tab is chosen. Counts go in the label (`"Tasks · 24"`). Confirmed in Studio 2026-12-15 |
| Collapsible sidebar, expandable menu group, user menu | `Classic/Button` rows with a variable; see `references/layout.md`, "Collapsible navigation" | |
| Search box, chat box, any place where the user writes | `ModernTextInput` (`Placeholder`, `Fill`, `Radius*`, `BorderThickness: =0`) | A chat bar is a rounded container holding a borderless transparent text input plus icon buttons |
| A date shown as a chip or button | `ModernDatePicker` styled with `Fill`, `BorderColor`, `Radius*` | |
| Check circle or check box next to a task | `Classic/CheckBox` (`Text` is the task) on top of a round `GroupContainer` | The check box has no radius: make its box invisible (`CheckboxBackgroundFill` and `CheckboxBorderColor` = `RGBA(0, 0, 0, 0)`, `CheckmarkFill` = the tick color) and draw the circle with a 16×16 container placed under the box, `Radius*` 8, `Fill: =If(chkX.Value, checkedColor, White)`, `BorderColor: =If(chkX.Value, checkedColor, grey)` |
| The signed-in user's profile picture (top bar) | `ModernAvatar`, `Badge: =PresenceBadge.None`, `Radius*` = half its size | The only place for an avatar control. Without `Badge: =PresenceBadge.None` Studio draws a green presence dot; without radii its border is square (2026-12-15) |
| A real photo in the design (hero, portrait, product, background) | `Image` with a URL text, `ImagePosition: =ImagePosition.Fill`, the card radii | Pick a similar free photo on the Unsplash CDN (`="https://images.unsplash.com/photo-<id>?w=1600&q=80"`, `w=` sized to the slot) and check it answers 200 with `curl` before using it; never write an id from memory unchecked. A broken URL shows the gray placeholder. For production, move photos to the app's media or SharePoint |
| Other people (attendees, owners, participants in a list) | `Image` with an SVG (`scripts/svg_to_image.py`), or a photo URL (`="https://i.pravatar.cc/96?img=<1-70>"`, radii = half the size) when the design shows photos | Not `ModernAvatar`/`ModernAvatarGroup`: they are pictures of people, not the user's profile. `ModernAvatarGroup` with `Items: =Table(...)` and `ItemName: =ThisItem.name` showed formula errors in Studio (2026-12-15) |
| Clickable standalone icon (bell, mic, send) | `Image` with an SVG and `OnSelect` | |
| An icon drawn over a text input (search glass) | `Image` without `OnSelect` | `Select()` works only on controls that have `OnSelect`; `Select(txtSearch)` on a text input is a formula error (2026-12-15) |
| Rows or tiles with the same structure (team members, key/value info rows, goals with checks, stat tiles, menu items, project lists, tasks) | One blank `Gallery` over `Table({...}, ...)`: draw the first row once, read each part with `ThisItem.<Column>` | Feedback 2026-12-15: four team rows drawn control by control should have been a gallery. Use `Vertical` for lists and `Horizontal` for a row of tiles (`TemplateSize: =galX.Width / n`). Put per-row colors, icons (SVG data URI text), widths and flags in columns (`Ink: "#C2410C"` → `Color: =ColorValue(ThisItem.Ink)`; `IsChip: true` → `Visible: =ThisItem.IsChip`). A menu with groups is one gallery whose `Items` filters out closed sub-items. `validate.py` warns when it finds rows drawn one by one |
| Pop-up with options for a row (⋮ menu), confirmation, create or edit dialog | Modal: a full-screen `ManualLayout` layer after the root container with a scrim `Classic/Button` and a centered card | See `references/layout.md`, "Modals and forms". Confirmed in Studio Play mode (TalentSync, 2026-12-15) |
| Dropdown menu under a control (account menu from the avatar, "more" menu) | Popover: the modal layer with a fully transparent catcher button instead of a dark scrim, and the card under its anchor | See `references/layout.md`, "Popover menus" |
| A form to create or edit a record | Plain inputs (`ModernTextInput`, `ModernDropdown`, `ModernNumberInput`, `ModernRadio`, `ModernToggle`, `ModernDatePicker`) and a button running `Patch(col, Defaults(col), {...})` | Not `Form`/`FormViewer` unless the user asks for one by name: they need a connected source and their own layout. `validate.py` warns on them |
| Dense grid of cells (contribution heatmap, month calendar, seat map) | One `Image` with an SVG built by `Concat` over a collection, `ImagePosition: =ImagePosition.Stretch` | A gallery with `WrapCount: =29` drew 11 columns in Studio (2026-12-15) |
| Gauge, ring or progress arc | `Image` with an SVG arc whose `stroke-dasharray` reads a variable (`pathLength='100'`) | |
| Static text, numbers, status chips that do nothing | `ModernText` | |
| Gradient or sky background that fills a card | `Image` placed first in the card at `X: =0`, `Y: =0`, `Width: =Parent.Width`, `Height: =Parent.Height`, `ImagePosition: =ImagePosition.Stretch`, card radii, with an SVG `viewBox='0 0 100 100' preserveAspectRatio='none'` of stacked `<rect>`s filled by `linearGradient` / `radialGradient` | Confirmed in Studio 2026-12-15 (`patterns/gradient-card.pa.yaml`). An `HtmlViewer` that fills a container always shows a scrollbar or a 20 px gap, because Studio cuts every child back to its container's size |
| Glows and decorative shapes that do not fill their container | `HtmlViewer` behind the content | |

## Choosing between modern and classic

Use the modern control (`Modern*`) by default. Use the classic one only when the design needs something the modern control lacks, and say why in your answer:

| Need | Use |
|---|---|
| A button with an exact fill color | `Classic/Button` (ModernButton only has `BasePaletteColor`, which renders a shade) |
| Charts | `BarChart`, `LineChart`, `PieChart` + `Legend` (no modern chart exists) |
| Shapes | `Rectangle`, `Circle`, `Triangle`, ... (classic only) |
| Media | `Image`, `Video`, `Audio`, `AddMedia`, `PDFViewer` (classic only) |
| Rich HTML | `HtmlViewer` (see its notes for sizing) |
| A standalone icon (not inside a button) or vector art | `Image` with an SVG data URI, generated by `scripts/svg_to_image.py`; `Classic/Icon` only offers a small built-in set |
