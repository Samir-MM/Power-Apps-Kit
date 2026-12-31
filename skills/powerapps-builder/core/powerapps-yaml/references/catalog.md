# Reading the catalog

The catalog says what can be written: controls, properties and versions. Which component to use, when and when not, is in `python3 library/components/choose.py <need>` and `complex-ui.md`.

Open `catalog/catalog.json` from the internal YAML directory. It contains three sections.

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

Property names and types come from the local control definitions. Versions, defaults, enum members, visuals and notes come from pasting into Studio. The generated JSON is read-only. A control missing here is reported to the maintainer, who verifies it in Studio and adds it.

## Modern or classic

The component library decides first (`references/shadcn.md`): its components already pick the modern or classic control per part (`Checkbox`, `Switch`, `Button`, `Select`, `Combobox`, `DatePicker`, `Tabs`) and take brand colors, radii and fonts from `theme`. The choice below applies only to a custom control: one no library component can be used, composed, adapted or customized for (`GUIDE.md`, "Library components only").

Choose per control, not per screen: a radio kept Fluent blue in a brand-styled form because it was modern. Use the modern control (`Modern*`) by default; use the classic one only when the design needs something the modern control lacks, and say why in your answer.

| The design | Use | Why |
|---|---|---|
| Plain, close to the Fluent look, little styling | Modern (`ModernTextInput`, `ModernDropdown`, `ModernRadio`, `ModernToggle`, `ModernDatePicker`, `ModernButton`) | Accessible defaults, less YAML |
| Styled to a brand: exact fills, borders, radii, selection and hover colors, transparent inputs | Classic (`Classic/TextInput`, `Classic/Radio`, `Classic/Toggle`, `Classic/Button`); dropdowns stay `ModernDropdown` (below) | Classic controls expose `HoverFill`, `PressedFill`, `FocusedBorderColor`, `RadioSelectionFill`, `ChevronFill`, `SelectionFill`, `TrueFill`, `HandleFill`; modern ones follow the theme palette |
| The user names a control | That control | Their call |

Controls with no modern counterpart or a fixed need:

| Need | Use |
|---|---|
| A button with an exact fill color | `Classic/Button` (ModernButton only has `BasePaletteColor`, which renders a shade) |
| Charts | The chart components of the library (`shadcn.md`, "Charts"). The native `BarChart`, `LineChart` and `PieChart` are only for reading an app that already has them |
| Shapes | `Rectangle`, `Circle`, `Triangle`, ... (classic only) |
| Media | `Image`, `Video`, `Audio`, `AddMedia`, `PDFViewer` (classic only) |
| Rich HTML | `HtmlViewer` (see its notes for sizing) |
| A standalone icon (not inside a button) or vector art | `Image` with an SVG data URI, generated by `build/svg_to_image.py`; `Classic/Icon` only offers a small built-in set |

Classic controls take `Size` in points (px × 0.75).

Classic controls confirmed in Studio (2026-12-15):

- Dropdowns and choice lists are modern by default: `ModernDropdown` for one pick, `ModernCombobox` for several (`SelectMultiple: =true`) or a searchable pick. Their open list has a border and a shadow; the classic list looked flat. They take `Radius*` themselves; wrap a control in a rounded container with the border only when it has no radius properties.
- The modern open list stays white in a dark theme and its items use `Color`. So the theme has a `Field` group (`Fill`, `Text`, `Border`) per mode: dark text in both modes, and in dark mode a light box fill, like a light pill on a dark screen. Confirmed in Studio (2026-12-15).
- `Classic/DropDown` only when the user asks for it: it has no `Radius*` (box it in a rounded container, borderless, 1 px inside), its `Fill` also paints the open list (never transparent), and in a dark theme set `HoverColor` and `PressedColor` too, or the hovered text turns black.
- `Classic/Radio` with `Layout.Horizontal` needs `Height` 44 or more, or it shows a scrollbar.
- `Classic/TextInput` takes the four `Radius*` itself.

## Element role → control

Classify every element of the design before writing YAML. Use the library component for the role (last column; `references/shadcn.md`), themed with the screen tokens. The raw control in the second column is what that component is built on, and is used directly only as a custom control with its reason (`GUIDE.md`, "Library components only"): a screen built only from text, images and HTML looks right but does nothing. The control is chosen by what the user does with the element, not by how it looks.

| The element in the design | Control | Notes | Library component (preferred) |
|---|---|---|---|
| Button, pill button, nav or tab item, clickable chip, "View all →" link | `Classic/Button` when the fill must be exact (dark, white, brand), else `ModernButton` | Give it `OnSelect`, even a placeholder such as `Set(varNavTab, "Home")`. An icon button is the `Image` first and a transparent `Classic/Button` after it on top, so hover and click cover the icon (`layout.md`, "Clickable rows") | `Button` (variants `outline`, `secondary`, `ghost`, `link`, `destructive`), `ButtonIcon`, `ButtonGroup`, `SplitButton` |
| Selected state of a nav bar or segmented control | One `Classic/Button` per item, `Fill`/`Color` from a variable | `Fill: =If(Coalesce(varNavTab, "Home") = "Home", dark, transparent)` | `TabsSegmented` |
| A row of tabs that switches the content below (Overview, Tasks, Files…) | A ghost button per tab and a 2 px bar under the selected one (`app_kit.tab_bar`); `ModernTabList` only when the user asks for it | Each content block gets `Visible: =Coalesce(tabX.Selected.Value, "Overview") = "Overview"`; `Coalesce` covers the moment before any tab is chosen. Counts go in the label (`"Tasks · 24"`). Confirmed in Studio 2026-12-15. In a pasted app (2026-12-18) the selected tab showed bold with no line under it, so generated apps draw the tabs instead (ghost button per tab and a 2 px bar, `app_kit.tab_bar`; `references/layout.md`, "Text that must fit") | `Tabs` (variants `counts`, `vertical`) |
| Collapsible sidebar, expandable menu group, user menu | `Classic/Button` rows with a variable; see `references/layout.md`, "Collapsible navigation" | | `Sidebar`, `SidebarCollapsible`, `Collapsible`, `UserMenu` |
| Search box, chat box, any place where the user writes | `ModernTextInput` (`Placeholder`, `Fill`, `Radius*`, `BorderThickness: =0`) | A chat bar is a rounded container holding a borderless transparent text input plus icon buttons | `SearchInput`, `Input`, `Textarea`, `InputGroup`, `Field` |
| A date shown as a chip or button | `ModernDatePicker` styled with `Fill`, `BorderColor`, `Radius*` | | `DatePicker`, `DateRangePicker` |
| Check circle or check box next to a task | `Classic/CheckBox` (`Text` is the task) on top of a round `GroupContainer` | The check box has no radius: make its box invisible (`CheckboxBackgroundFill`, `CheckboxBorderColor` and `CheckmarkFill` = `RGBA(0, 0, 0, 0)`) and draw the circle with a 16×16 container placed under the box, `Radius*` 8, `Fill: =If(chkX.Value, checkedColor, White)`, `BorderColor: =If(chkX.Value, checkedColor, grey)`. Draw the tick too, as a white SVG `Image` inside that container, centered with `(Parent.Width - Self.Width) / 2` and `Visible: =chkX.Value`: the native checkmark sat low and right of the drawn box (2026-12-18). The library `Checkbox` in `shadcn.py` does this | `Checkbox`, `ChecklistProgress` |
| Any person: the signed-in user, members, contacts, owners, attendees | `app_kit.avatar(name, name_fx, size, text, color_fx)`: a round `ModernText` with the initials (first letters of the first two words), filled with a light tint of the person's color and the initials in its deep tone (dark shade and light text in dark mode) | Never a photo: no `ModernAvatar`, `User().Image` or photo URLs (`validate.py` warns). `ModernAvatar` shows the profile picture and ignored `Fill` in Studio (blue chip with dark initials, 2026-12-21). Every table of people has a `Color` text column with a hex from `app_kit.AVATAR_COLORS`, set at random on create (`app_kit.random_avatar_color()` over the `appAvatarColors` formula from `avatar_palette()`); the shared profile row reads it through `app_kit.PROFILE_COLOR`. A form that creates a person shows a live preview of the initials badge with a button to draw another color | `Avatar`, `AvatarGroup`, `UserChip` |
| A real photo in the design (hero, portrait, product, background) | `Image` with a URL text, `ImagePosition: =ImagePosition.Fill`, the card radii | Pick a similar free photo on the Unsplash CDN (`="https://images.unsplash.com/photo-<id>?w=1600&q=80"`, `w=` sized to the slot) and check it answers 200 with `curl` before using it; never write an id from memory unchecked. A broken URL shows the gray placeholder. For production, move photos to the app's media or SharePoint | `AspectRatio` |
| Clickable standalone icon (bell, mic, send) | `Image` with an SVG and `OnSelect` | | `ButtonIcon` |
| An icon drawn over a text input (search glass) | `Image` without `OnSelect` | `Select()` works only on controls that have `OnSelect`; `Select(txtSearch)` on a text input is a formula error (2026-12-15) | none |
| Rows or tiles with the same structure (team members, key/value info rows, goals with checks, stat tiles, menu items, project lists, tasks) | One blank `Gallery` over `Table({...}, ...)`: draw the first row once, read each part with `ThisItem.<Column>` | Four team rows drawn control by control should be a gallery. Use `Vertical` for lists and `Horizontal` for a row of tiles (`TemplateSize: =galX.Width / n`). Put per-row colors, icons (SVG data URI text), widths and flags in columns (`Ink: "#C2410C"` → `Color: =ColorValue(ThisItem.Ink)`; `IsChip: true` → `Visible: =ThisItem.IsChip`). A menu with groups is one gallery whose `Items` filters out closed sub-items. `validate.py` warns when it finds rows drawn one by one | `TableList`, `TableGrid`, `CardList`, `DataTable`, `Item`; figures `KpiGrid`; facts of a record `RecordStrip`, `DataCardDetails`; files `AttachmentTypes` |
| Home page with shortcuts to modules | One gallery of cards, each under one transparent `Classic/Button` | | `LauncherGrid`, `LauncherGridCompact` |
| Records under group headings, or levels that open and close | One flat `Vertical` gallery with a row per group and a row per record | Never a gallery inside a `VariableHeight` gallery: Studio overlaps the rows (2026-12-21) | `TableGrouped`, `Tree` |
| Dense table to sort, compare and select | A `Vertical` gallery under a row of header buttons; a hidden rectangle gives the row height | One `Sort` per column inside a `Switch` keeps numbers in order and can be delegated | `TableCompact` |
| Quick look at a record beside its list | A full-screen layer with a panel on the right; its tables read the `Id` of the open record | The previous and next buttons follow the order of the list | `RecordPreview`, `RecordStepper` |
| Board of cards by stage | A `Horizontal` gallery of stages with a gallery of cards inside | Power Apps does not drag controls: buttons move the card | `KanbanBoard` |
| Month with events, or days and times to book | A gallery of weeks with a `Horizontal` gallery of seven days inside | Each day is a real button. Wrapped tiles do not shrink under about 50 px, so a phone would lose a day | `EventCalendar`, `SlotPicker`; to filter by day `DateFilter` |
| Plan with bars between two dates | A gallery of rows, each bar placed by its dates | Read-only | `Gantt` |
| Parts of a system joined by arrows, inside zones | One gallery of cells: each cell draws its element and its part of the lines | Never an SVG written by a formula: its parts piled up in Studio (2026-12-18). Elements move by column and row, not by dragging | `ArchitectureDiagram`; on paper `ArchitectureDiagramPaper` |
| What happened to a record, by day and by month | One gallery with rows of one height: the name of a group is a row too, with `Id` 0 | Never a gallery for each group. One mark in each row, the icon of the kind of change: a second circle with initials competes with it | `ActivityHistory`; a short one, `Timeline` |
| Filters in use shown as removable chips | One container per chip, as wide as its text | | `FilterBarChips` |
| A total split into parts | One `Image` with an SVG, and a gallery for the legend | | `SegmentedBar` |
| Pop-up with options for a row (⋮ menu), confirmation, create or edit dialog | Modal: a full-screen `ManualLayout` layer after the root container with a scrim `Classic/Button` and a centered card | See `references/layout.md`, "Modals and forms". Confirmed in Studio Play mode (2026-12-15) | `DropdownMenuRow`, `Dialog`, `AlertDialog`, `DialogForm` |
| Dropdown menu under a control (account menu from the avatar, "more" menu) | Popover: the modal layer with a fully transparent catcher button instead of a dark scrim, and the card under its anchor | See `references/layout.md`, "Popover menus" | `DropdownMenu`, `Popover`, `UserMenu`, `HoverCard`; with a main action `SplitButtonJoined` |
| A form to create or edit a record | Plain inputs (`ModernTextInput`, `ModernDropdown`, `ModernNumberInput`, `ModernRadio`, `ModernToggle`, `ModernDatePicker`) and a button running `Patch(col, Defaults(col), {...})` | Not `Form`/`FormViewer` unless the user asks for one by name: they need a connected source and their own layout. `validate.py` warns on them | `Input`, `Select`, `Combobox`, `NumberInput`, `RadioGroup`, `Switch`, `DatePicker`, `FormSection`, `FormWizard` |
| Dense grid of cells (contribution heatmap, month without events, seat map) | One `Image` with an SVG built by `Concat` over a collection, `ImagePosition: =ImagePosition.Stretch` | A gallery with `WrapCount: =29` drew 11 columns in Studio (2026-12-15) | `ActivityHeatmap`, `Calendar` |
| A chart | One `Image` with an SVG in the pixels of the control, transparent buttons over it to choose, native controls for figures and legend | Never the native charts | `TrendChart`, `ColumnChart`, `ColumnChartSingle`, `StackedBars`, `TimelineBars`, `DonutChart`, `RankedBars`, `Sparkline` |
| Gauge, ring or progress arc | `Image` with an SVG arc whose `stroke-dasharray` reads a variable (`pathLength='100'`) | | `GaugeChart`, `ProgressCircle`, `Progress` |
| Static text, numbers, status chips that do nothing | `ModernText` | | `Badge`, `Status`, `Typography`, `Label` |
| Gradient or sky background that fills a card | `Image` placed first in the card at `X: =0`, `Y: =0`, `Width: =Parent.Width`, `Height: =Parent.Height`, `ImagePosition: =ImagePosition.Stretch`, card radii, with an SVG `viewBox='0 0 100 100' preserveAspectRatio='none'` of stacked `<rect>`s filled by `linearGradient` / `radialGradient` | Confirmed in Studio 2026-12-15 (`patterns/gradient-card.pa.yaml`). An `HtmlViewer` that fills a container always shows a scrollbar or a 20 px gap, because Studio cuts every child back to its container's size | none |
| Glows and decorative shapes that do not fill their container | `HtmlViewer` behind the content | | none |
