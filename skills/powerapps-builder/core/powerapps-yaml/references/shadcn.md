# Component library (`library/components/shadcn.py`)

227 ready-made components in a shadcn/ui style. Every template is validated and was reviewed in Studio. Every control of an app comes from here (`GUIDE.md`, "Library components only"). Customize color, size and style through `theme`, `variant`, `size`, `width`, `height` and `overrides`. A control is built by hand only when no component can be used, composed, adapted or customized for its role, marked `pa_build.custom(node, reason)` with the components tried.

The library is built on `build/pa_build.py` (`shadcn` imports it), so its output follows the same house rules and passes `validate.py --strict`.

## Use it from a work script

```python
import sys
sys.path.insert(0, "<skill-root>/core/powerapps-yaml")
import kit_paths  # puts build/, validate/ and library/ on sys.path
import shadcn

nodes = shadcn.component("Checkbox", "ScrOrdersTerms", layout=True,
                         theme={"primary": "varTheme.Color.Primary.Base"})
print(shadcn.emit(nodes))
```

Append the returned nodes to the screen tree built with `pa_build`, then run `validate.py --strict` on the file.

## `shadcn.component`

```python
shadcn.component(name, instance, *, variant=None, size=None, text=None, action=None,
                 width=None, height=None, theme=None, overrides=None, layout=False, versions=None, data=None, path=None)
```

It returns `[main, *screen_layers]`. `main` is the component root. The extra nodes are layers that must sit at screen level, after the root container (scrims, popovers, toast cards).

| Argument | Meaning |
|---|---|
| `name` | A library name from the index below, or an alias (`CardGrid`, `TableRows`, `TimeInput`, `FloatingActionButton`). |
| `instance` | Unique PascalCase id made of the screen and the role, for example `ScrOrdersSave`. It replaces the `Sd` marker in every control name and formula, so two instances never collide (`btnScrOrdersSaveAction`). A name that is not PascalCase raises `ValueError`. |
| `variant` | A named variant (see below). |
| `size` | `"sm"`, `"md"` or `"lg"` = height 32, 36 or 44. Only roots of type `Classic/Button`, `Classic/TextInput`, `ModernDropdown` and `ModernCombobox` accept it, and not multiline inputs (use `height`). `ButtonIcon` also gets that width. |
| `text`, `action` | Button label and `OnSelect` formula. Only for a component whose root is a `Classic/Button`. `text` is quoted for you; `action` is a Power Fx formula without the leading `=`. |
| `width`, `height` | Pixels for the root. Unless `layout=True`, the width is capped at `Parent.Width - 32` and the root is centered with `X`/`Y` formulas. |
| `theme` | Color, radius and font tokens (see the next section). |
| `overrides` | `{templateName: {Property: "=formula"}}`. Use the template name as the `--describe` tree prints it (for example `chkSdOpt`), before scoping. Every value must start with `=`. An unknown template name raises `KeyError`. |
| `layout` | `True` turns the root into an auto-layout child: centered, `Width` capped at `Parent.Width - 4`, `FillPortions: =0`, zero minimum sizes. Use it inside a horizontal or vertical container. Anchored components (`DropdownMenu`, `Popover`, `DropdownMenuRow`, `HoverCard`, `SplitButtonJoined`, `DateFilter`) also need `path`; without it, place them directly on the screen. |
| `data` | `{table: "Power Fx expression"}`. Replaces the sample rows of a boards component (see "Your own data"). An unknown table raises `KeyError` with the options. |
| `path` | Only for anchored components: the names of every container around the trigger, from the screen down, for example `["conOrdersMain", "conOrdersBar"]`. The popover opens under the trigger. It does not follow a container that scrolls. |

Sidebars, navigation menus and `Shell*` roots ignore the centering and take `child(main, "Stretch")` when `layout=True`.

### Variants

`variant` resolves through `shadcn.resolve_variant(name, variant)` to a library entry: `component("Button", "ScrOrdersSave", variant="outline")` builds `ButtonOutline`. The CLI accepts the same `--variant`. An unknown variant raises `ValueError` listing the options. `--describe` prints the options of a component first.

| Family | Variants |
|---|---|
| Button | badge, secondary, outline, ghost, transparent, link, destructive, disabled, loading, small, large, icon, with-icon |
| Badge | secondary, destructive, outline, ghost, success, warning, info |
| Alert | destructive, success, warning, info |
| Toast | success, warning, info, error |
| Drawer | bottom, left, right, center, filter, comments, actions |
| Sheet | left, top, bottom, right |
| Dialog | info, unsaved, confirmtext, bulk, progress, rating |
| Card, Item, Empty, Message | muted (Card also action) |
| Input | muted, disabled, floating |
| Textarea, Select | muted, disabled |
| Accordion | multiple, steps, settings |
| Toggle | ghost, favorite, list |
| Tabs | vertical, counts |
| Table | list, grid, compact |
| SplitButton | joined |
| LauncherGrid | compact |
| FilterBar | chips |
| Attachment | multiple, types |
| DataCard | details |
| Others | Stepper vertical, Slider bubble, Tooltip help, Rating feedback, Progress label/circle, Field invalid, Password reveal, RadioGroup vertical, Switch card, Checkbox card, Questionnaire multiple, NavigationMenu dropdown, Sidebar collapsible, Pagination numbered, Skeleton list |

## Which one to use

227 entries in 29 sections. Start from what the person does with the data and ask for it: `python3 library/components/choose.py <words of the need>`, for example `choose.py aprobar solicitudes`, answers what to use, when not and what to use instead; `--job compare` lists all the ones of a job. For an app with several sections read `complex-ui.md` first.

What a component is and does: `python3 library/components/shadcn.py NAME --describe`; without a name it lists them all by section. Names that are variants (`ButtonOutline`) can also be built as `component("Button", ..., variant="outline")`. Only the names under "Your own data" take `data`.

### Which chart

| The question | Use | Tapping |
|---|---|---|
| How did it change over time? | `TrendChart` | A point shows its figure; the pills change the period |
| How do a few periods compare? | `ColumnChartSingle` | A column shows its figure |
| How does each period compare with the previous one? | `ColumnChart` | A pair shows its figure and its change |
| What is each period made of? | `StackedBars` | A bar shows its parts |
| On which days is there activity? | `ActivityHeatmap` | A week shows its total |
| Which state was it in, reading after reading? | `TimelineBars` | A state stays and the others fade |
| How does a total split? (up to five parts) | `DonutChart` | A part shows its figure in the center |
| Who is first? Long names | `RankedBars` | A row stays and the others fade |
| Which way does a figure go? | `Sparkline` | |
| How far is the goal? | `GaugeChart` | |

## Theme

`theme` is a dict. A color value is either `"#RRGGBB"` or a token formula such as `"varTheme.Color.Primary.Base"` (a leading `=` is optional). An unknown key raises `KeyError`; a malformed hex raises `ValueError`.

| Key | Meaning |
|---|---|
| `ink` | Main text and icon color. |
| `surface` | Card, input and panel fill. |
| `edge` | Borders and dividers. |
| `soft` | Secondary or hover surface. |
| `muted` | Secondary text. |
| `primary` | Primary button and selected-state fill. |
| `hover` | Primary hover and pressed fill. |
| `danger` | Destructive fill and error color. |
| `radius` | Integer. Replaces the control radii (6, 7, 8, 10, 12, 14). |
| `panelRadius` | Integer. Same, for `GroupContainer` panels. |
| `font` | Font expression written to every control that has a `Font` property (for example `varTheme.Font`). |
| `onPrimary` | Text color on `primary`, success, info and warning fills (default white). |
| `onDanger` | Text color on the `danger` fill (default white). |

Color keys replace the library's default palette inside every property of the instance, so a component keeps its own hover and selected relationships. Theme the screen once with `shadcn.design`:

```python
ui = shadcn.design(primary="varTheme.Color.Primary.Base", hover="varTheme.Color.Primary.Hover",
                   surface="varTheme.Color.Surface", edge="varTheme.Color.Border",
                   ink="varTheme.Color.Ink", danger="varTheme.Color.Danger.Base",
                   radius=8, font="varTheme.Font")
nodes = ui("Button", "ScrOrdersSave", text="Save", action="Set(varOrderSaved, true)", size="md")
```

`design(**defaults)` returns a factory with the same signature as `component`; a per-call `theme` overrides the shared defaults key by key. Tokens style controls only; they never size what Studio lays out at paste time (`design-system.md`, "Paste time").

## Your own data

The components of `shadcn_boards.py`, `shadcn_panels.py`, `shadcn_charts.py`, `shadcn_diagrams.py` and `shadcn_activity.py` take their rows through `data`, so a template needs no edits to show real records:

```python
shadcn.component("KanbanBoard", "ScrTasksBoard", layout=True, theme={"primary": "varTheme.Color.Primary.Base"},
                 data={"tasks": "colTasks",
                       "stages": 'Table({Idx: 1, Stage: "Open", Tone: "info"}, {Idx: 2, Stage: "Done", Tone: "success"})'})
```

Give the expression the same columns. Rename the ones of your source with `RenameColumns` or build them with `ForAll`.

| Component | Table | Columns |
|---|---|---|
| `KpiGrid` | `kpis` | `Glyph`, `Label`, `Value`, `Trend`, `Direction`, `Tone`, `Period` |
| `RecordStrip` | `facts` | `Idx`, `Label`, `Value`, `Glyph`, `Tone`, `CanCopy` |
| `LauncherGrid` | `links` | `Id`, `Title`, `Detail`, `Glyph`, `Accent` |
| `LauncherGridCompact` | `links` | `Id`, `Title`, `Detail`, `Glyph`, `Accent` |
| `DataCardDetails` | `details` | `Glyph`, `Value`, `Hint`, `Tag`, `Tone` |
| `SegmentedBar` | `parts` | `Idx`, `Label`, `Amount`, `Hex` |
| `TrendChart` | `points` | `Idx`, `Label`, `Amount`, `Previous` |
| `TrendChart` | `spans` | `Label`, `Take` (how many of the last points) |
| `ColumnChart` | `columns` | `Idx`, `Label`, `Amount`, `Previous` |
| `ColumnChartSingle` | `columns` | `Idx`, `Label`, `Amount` |
| `StackedBars` | `periods` | `Idx`, `Label` |
| `StackedBars` | `parts` | `Idx`, `Label`, `Hex` |
| `StackedBars` | `amounts` | `Period`, `Part` (the `Idx` of each), `Amount` |
| `ActivityHeatmap` | `records` | `Day`, `Amount` |
| `TimelineBars` | `bars` | `Idx`, `State`, `Amount`, `Label` (blank without an axis text) |
| `TimelineBars` | `states` | `Idx`, `Label`, `Hex` |
| `DonutChart` | `slices` | `Idx`, `Label`, `Amount`, `Hex` |
| `RankedBars` | `rows` | `Idx`, `Label`, `Amount` |
| `Sparkline` | `trail` | `Idx`, `Amount` |
| `GaugeChart` | `goal` | `Label`, `Amount`, `Target` (one row) |
| `FilterBarChips` | `projects` | `Title`, `Stage`, `Area` |
| `AttachmentTypes` | `files` | `Name`, `SizeText` |
| `Tree` | `nodes` | `Title`, `Path` |
| `TableGrouped` | `accounts` | `Id`, `Title`, `Owner`, `Region`, `Stage`, `Tone`, `Amount` |
| `KanbanBoard` | `stages` | `Idx`, `Stage`, `Tone` |
| `KanbanBoard` | `tasks` | `Id`, `Title`, `Stage`, `Owner`, `Due`, `Priority`, `Tone` |
| `EventCalendar` | `events` | `Id`, `Title`, `Day`, `Slot`, `Place`, `Tone` |
| `Gantt` | `plan` | `Id`, `Title`, `Owner`, `StartOn`, `EndOn`, `Done`, `Tone` |
| `ArchitectureDiagram` | `nodes` | `Id`, `Title`, `Detail`, `Kind`, `Col`, `Row`, `Origins`, `Zone`, `ZoneColor` |
| `ArchitectureDiagram` | `kinds` | `Kind`, `Glyph` |
| `ArchitectureDiagram` | `editable` | Not a table: a true or false formula. False leaves it to read |
| `ArchitectureDiagramPaper` | `nodes` | the same as in `ArchitectureDiagram` |
| `ArchitectureDiagramPaper` | `kinds` | the same as in `ArchitectureDiagram` |
| `ActivityHistory` | `changes` | `Id` (from 1), `Date` (with its time), `Person`, `Kind`, `Detail` |
| `ActivityHistory` | `kinds` | `Kind`, `Group` (its tab), `Glyph`, `Color` (`"#1D4ED8"`), `Comment` (true draws the text in a box) |
| `SlotPicker` | `slots` | `Slot` |
| `SlotPicker` | `booked` | `Day`, `Slot` |
| `SplitButtonJoined` | `options` | `Title`, `Glyph` |
| `DateFilter` | `records` | `Day` |
| `RecordStepper` | `rows` | `Id` |
| `RecordPreview` | `records` | `Id`, `Name`, `Detail`, `Stage`, `Tone`, `Tag` |
| `RecordPreview` | `kpis` | `Idx`, `Label`, `Value`, `Note`, `Tone` |
| `RecordPreview` | `facts` | `Idx`, `Label`, `Value`, `CanCopy` |
| `RecordPreview` | `related` | `Id`, `Code`, `Title`, `Stage`, `Tone`, `Kind`, `Priority`, `PriorityTone`, `Owner`, `Due` |
| `RecordPreview` | `activity` | `Idx`, `Title`, `Stamp`, `Glyph` |
| `TableCompact` | `rows` | `Id`, `Title`, `Contact`, `Owner`, `Stage`, `Tone`, `Amount`, `Day` |

Some charts also take single values in `data`, not tables:

| Value | Charts | What it is |
|---|---|---|
| `accent` | `TrendChart`, `ColumnChart`, `ColumnChartSingle`, `ActivityHeatmap`, `RankedBars`, `Sparkline`, `GaugeChart` | A hex text: the color of the marks |
| `better` | `TrendChart`, `ColumnChart`, `Sparkline` | `"subir"` or `"bajar"`: the direction that is good news |
| `motion` | `TrendChart`, `ColumnChart`, `ColumnChartSingle` | True or false: the chart draws itself when it arrives (`motion.md`) |
| `unit` | `TrendChart`, `RankedBars` | What goes before an amount, such as `"S/ "`, or `""` |

- `Tone` is `"success"`, `"info"`, `"warning"`, `"danger"` or `""` (neutral). `Hex` is a color text. `Glyph` is an icon of the Lucide library as an image text.
- `Path` in `Tree` is the position of the node, with a slash after each level: `"1/"`, `"1/2/"`, `"1/2/1/"`. Sort the source by it.
- `Idx` gives the order. `Id` must be unique.
- Moves in `KanbanBoard`, bookings in `SlotPicker` and removed files in `AttachmentTypes` stay in local collections (`colSdMoves` and similar). Add the `Patch` or `Remove` of your source to that button's `OnSelect` with `overrides`.
- `ArchitectureDiagram` places each element by `Col` and `Row` (1 to 10, never two in one cell). `Origins` holds the `Id` of the elements its arrows come from, between bars: `"|2|5|"`, or `"|"` for none. The lines draw themselves. Elements with the same `Zone` share a box, so keep them together in the grid; `ZoneColor` is `azul`, `verde`, `morado`, `naranja`, `rojo` or `gris`. Give `kinds` your own logos: a `Kind` and its image.
- What people change in `ArchitectureDiagram` stays in `col<Instance>Nodes`, and `var<Instance>Edited` turns true. To keep it in your list, override `btnSdSave` and `btnSdDrop` with your save and delete functions, leave that variable alone and close with `Set(var<Instance>Open, false)`; the diagram then reads your source again. The values of the form: `txtSdTitle`, `txtSdDetail`, `drpSdKind`, `drpSdCol`, `drpSdRow`, `txtSdZone`, `varSdOrigins` and `lblSdTone` (the color). `varSdNode.Id` is blank for a new element. The color belongs to the zone: write it on all its elements. When one is deleted, take its `Id` out of the `Origins` of the others.
- `ArchitectureDiagramPaper` goes inside `app_kit.print_sheet` (`print-pdf.md`).
- `ActivityHistory` puts the changes in order and groups them: Hoy, Ayer, Últimos 7 días and then each month by its name, with the year when it is another one. The tabs come from the `Group` of `kinds`, five or fewer. It shows 15 changes and adds 15 with its button. Pass only the changes of the open record: `data={"changes": "Filter(colHistorial, ...)"}`; a list keeps one row for each change, written by the function that saves the record. To open the section of a change when it is touched, override `btnSdChange`: its `Visible` and its `OnSelect`.
- Give the shortcuts of `LauncherGrid` and the menu of `DataCardDetails` their real action: `overrides={"btnSdLink": {"OnSelect": "=Navigate(...)"}}` and `btnSdItem`. The samples only store the choice or show a notice.
- In the notes below `<Instance>` is the `instance` you give. `SplitButtonJoined` stores the chosen `Title` in `var<Instance>Choice`; give `btnSdMain` and `btnSdOption` their real action.
- `DateFilter` stores the day in `var<Instance>Day`, blank for all. Filter your list with `Filter(colOrders, IsBlank(var<Instance>Day) || Day = var<Instance>Day)`. `Day` must be a date without time (`DateValue`). The months go from the first record to the last one and include today, so due dates work.
- `RecordStepper` keeps the order of `rows` and stores the `Id` in `var<Instance>Id`. Give it the table as the list shows it, already sorted and filtered.
- `RecordPreview` brings its own list. To open it from another table, add only its layers, `shadcn.component(...)[1:]`, and open it from the row: `Set(var<Instance>Id, ThisItem.Id); Set(var<Instance>Open, true)`. Replace its five tables together: `kpis`, `facts`, `related` and `activity` hold the rows of the open record, so filter them by `var<Instance>Id`. An empty `related` or `activity` shows its text. Give `btnSdFull` and `btnSdRelated` their real destination.
- `TableCompact` stores the pressed row in `var<Instance>Row`, the selection in `col<Instance>Picked` (`Id`) and the order in `var<Instance>Sort` and `var<Instance>Down`. It starts in the order of `rows`. It shows up to ten rows and scrolls the rest; `height` changes that. Give `btnSdRow` and `btnSdExport` their real action.

## Charts

An app has these ten charts and no other: the native ones cannot take this style. Each one is a card with its title, its figure and its legend.

Which one answers which question is in "Which chart".

```python
shadcn.component("TrendChart", "ScrHomeSales", layout=True, theme={"ink": "varTheme.Color.Ink"},
                 data={"points": "colSales", "accent": "varTheme.Hex.Primary"},
                 overrides={"lblSdTrendTitle": {"Text": '="Sales"'}})
```

- **Data:** the columns are in "Your own data". `Idx` goes from 1 without gaps, in the order of the chart. Amounts are zero or more; only `TrendChart` draws negatives. A blank `Previous` in every row removes the comparison.
- **Colors of the marks** are hex texts, never `varTheme.Color`: `accent` in `TrendChart`, both column charts, `ActivityHeatmap`, `RankedBars`, `Sparkline` and `GaugeChart`, and the `Hex` column in the others. Take them from `varTheme.Hex` to follow the mode. `theme` colors the card and its texts.
- **`better`** in `TrendChart`, `ColumnChart` and `Sparkline`: `'"subir"'` paints a rise in green; `'"bajar"'` paints a fall in green, for costs, errors or open tickets.
- **Texts, currency and formats** change with `overrides` (`--describe` lists the controls).
- `TrendChart` starts its axis above zero when every amount is far from it; the other charts start at zero.
- **Chosen mark:** `var<Instance>Point`, `Column`, `Period`, `Week`, `State`, `Slice` and `Rank` hold its `Idx` (the week number in the heatmap), or blank. Use them to filter the rest of the screen.
- Tooltips are the native ones of a button. `motion` is off unless a formula turns it on; the drawing is complete without it (`motion.md`).

## Components manifest

`shadcn.component` marks every node it returns with its library name. `pa_build.write_screens` and `write_app` write `<app>.components.json` next to the YAML: `{control name: {"lib": "Button"} | {"custom": "reason"}, "control": "Type@version"}`, with the screen-scoped names. Mark a control the library does not cover with `pa_build.custom(node, "why no component fits")`. `validate.py` requires the manifest for a whole app (`Screens:`; `--require-components` also requires it for a snippet). An interactive control (button, input, select, date picker, toggle, check box, radio, tab list, avatar) missing from it is an error. The report lists every custom control; a custom control of a type the library covers needs a reason that names the components tried (`tried:`), or it is an error.

App adapters keep their own names: build the component, rename its root and internal references, then set only text, data, actions, sizes and theme colors. They live in `library/components/app_kit.py` (`references/app-kit.md`); an app imports them.

## Command line

```bash
python3 library/components/shadcn.py                      # every component, grouped by section
python3 library/components/shadcn.py Checkbox --describe  # variants, note, control tree
python3 library/components/shadcn.py Checkbox --instance ScrOrdersTerms \
    --theme '{"primary": "varTheme.Color.Primary.Base", "radius": 4}'   # prints the YAML
```

Options for printing YAML: `--instance` (default `Sd<Name>`), `--width`, `--height`, `--size`, `--variant`, `--text`, `--action`, `--theme` (JSON) and `--primary` (shortcut for `theme.primary`). The CLI prints one component; a screen is assembled from a work script.

## Public helpers

- `shadcn.emit(nodes)` renders nodes to YAML text (one string, trailing newline).
- `shadcn.design(**defaults)` is the themed factory above.
- `shadcn.resolve_variant(name, variant)` maps a name and variant to a library entry.
- `shadcn.interaction_style(node)` gives galleries and classic buttons a visible focus indicator and keyboard access.
- `shadcn.table_target(name, width, height, action, tip, selected)` is the 1 px inset hit button for a record in a table, list, grid or card.
- `shadcn.child(node, align="Stretch", flex=0)` turns a node into an auto-layout child with the given alignment and `FillPortions`.
- `shadcn.library` maps each name to `(section, note, nodes)`; `shadcn.variants` maps each family to its variant names.

## Behavior and composition notes

Bind real data and actions to the template; never paste sample records or sample business actions into a working app. Add a new template only for a meaningful change to structure, data or behavior.

- **Variants and states.** Use the classic counterpart when a modern control cannot reproduce the needed states and the classic one keeps the interaction; otherwise use the closest modern control. Check hover, pressed, focus and selection in Play mode when Studio validation is requested.
- **Dialogs and drawers.** Prefer `DialogForm` for centered forms and `Dialog` for short prompts. Fit the panel to its child heights and gaps with equal top and bottom padding, and vertical overflow on short screens. `DrawerBottom`, `DrawerRight`, `DrawerLeft` and `DialogForm` use immediate button-driven state, without timers.
- **Accordion.** Three entries by default. Test switching and collapsing after paste.
- **Navigation.** `Sidebar` on the left, `NavigationMenu` at the top. Keep their anchored dimensions and put dropdown layers above the screen content. Bind menu destinations to real screens. Reuse `Sidebar` and `SidebarCollapsible` on side screens. In `ShellTopNav`, `ShellPortal` and `ShellSplit` keep `NavigationMenu` with its close and option layers above the content, on the theme's primary brand background. Keep global navigation distinct from record rows.
- **Control budget.** `Sidebar` and `SidebarCollapsible` hold 77 controls and `ShellSidebar` and `ShellCollapsible` 87, because each menu item is its own set of controls: about a quarter of the 300 per screen that Microsoft suggests. Keep the rest of the screen lean. Rebuilding the menu as one gallery is pending until it is tested in Studio.
- **Brand block.** The logo, app title and subtitle in `Sidebar`, `NavigationMenu` and every shell are visual only: no button, hover, chevron or keyboard stop. Add an action there only when the user asks, marked with `pa_build.brand_action(node, reason)`; `validate.py --strict` fails any other.
- **Sidebar groups.** Give group headings 12 px inside the hover area on both sides, including the chevron, and reserve room for scrollbars.
- **Toast.** One hidden `Timer` and three cards placed last at screen level. Each expires after five seconds. Use icons only for success, info, warning and error. Keep the event undo action specific to the app.
- **Popover.** An anchored interactive panel with a transparent outside catcher.
- **UserMenu.** An avatar opens an anchored `UserMenu`. Use the shared rounded identity with avatar, name, role and double chevron. The menu shows name, email, Claro, Oscuro and Salir de la app. Bind the actual role and theme in apps.
- **Gallery and button focus.** Apply `interaction_style(node)` to custom gallery and classic button nodes.
- **Table selection.** Use `table_target` only for records in table views (rows, lists, grids or cards). Inset it 1 px on every side inside the cell, excluding separators, and bind selection to a stable record key. A gallery or grid alone does not imply a table. KPI and dashboard summary cards have no hover or selection; keep any explicit actions.
- **Table badges.** Center badges vertically in a full-row-height cell: `shadcn.child(badge, "Center")` with fixed height and zero `FillPortions`, and center the cell and its contents.
- **Records.** `TableList` for compact rows, `TableGrid` (alias `CardGrid`) for one or two columns, `CardList` for full-width cards. Use unique keys when changing the sample records. In `TableGrid`, `CardGrid` and `CardList` bind `X`, `Y`, `Width`, `Height` and the four radii of the interaction button to the visible card of the same row, so hover, press, focus and selection follow its outline when the theme or column count changes. `TableList` keeps its margin for the separator.
- **Screen shells.** Pick a `Shell*` root for an app layout; each fills one full screen.
- **Icon actions.** Reuse `vector_button` from `shadcn_base.py`, or `glyph` with an overlaid button. Keep a single keyboard stop and a readable label, center the SVG on the control and change its path with the state. Keep characters that are part of figures, key combinations and punctuation as text.
- **Specialized inputs.** `PeoplePicker` uses a local directory with `FullLabel` and `MailText`; replace `Items` with the app's authorized directory. `UserChip` removes or restores an assignment. `SignaturePad` keeps the image in `PenInput.Image`; persistence depends on your source. `TimePicker` returns two two-digit texts to combine with `Time` and `Value`. `PhoneInput` checks length and digits only, with no national validation. `CurrencyInput` applies the regional format and switches the label without converting the amount.
- **Business actions.** Buttons assign sample variables or collections; connect the real operations and authorization in the app. The `DialogProgress` bar is a four-second demonstration.
- **Cards.** For employee, asset and contact records combine `Avatar`, `Card` and `Badge`. For inspections combine `ChecklistProgress`, `ImageUpload` and `SignaturePad`. Adjust shadow, border and color with the theme or instance properties.

### Sending HTML email

`EmailLineItems` (orders with quantities, unit price, subtotals and total), `EmailTicket` (status, priority and history) and `EmailReminder` (due date and time) show their HTML with fixed examples. Before sending, replace the example links with authorized destinations, update the dates, substitute the data and wrap variable content in `EncodeHTML` before concatenating it. For several line items use `Concat` over your lines and `Sum` for the total. With the Office 365 Outlook connection a button can send the preview body:

```powerfx
Office365Outlook.SendEmailV2(recipient, subject, htmSdEmailTicketPreview.HtmlText)
```

Replace recipient and subject with validated values. For scheduled sends or work outside the session use Power Automate with the same HTML. Check the rendering in the target mail clients. See [SendEmailV2](https://learn.microsoft.com/en-us/connectors/office365/#send-an-email-(v2)).
