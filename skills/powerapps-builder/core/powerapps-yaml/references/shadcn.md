# Component library (`library/components/shadcn.py`)

224 ready-made components in a shadcn/ui style. Every template is validated and was reviewed in Studio. Every control of an app comes from here (`GUIDE.md`, "Library components only"). Customize color, size and style through `theme`, `variant`, `size`, `width`, `height` and `overrides`. A control is built by hand only when no component can be used, composed, adapted or customized for its role, marked `pa_build.custom(node, reason)` with the components tried.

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

**Every component has its "use it when" and "not when"** in `python3 library/components/choose.py <words of the need>`, for example `choose.py aprobar solicitudes`; `--job compare` lists all the ones of a job. For an app with several sections read `complex-ui.md` first. The table below is only for the ones that are confused most.

Start from what the person does with the data. Only the names listed under `Your own data` take `data`.

| The screen needs | Use | Not this one |
|---|---|---|
| Two or more figures with icon, trend and period | `KpiGrid` | `KpiCard` for a single figure. No figures nobody asked for |
| The key facts at the top of a record's detail | `RecordStrip` | `DataCardDetails` in a side column or a card of a list |
| A short card of facts with an actions menu | `DataCardDetails` | `DataCard` for a project card without a menu |
| A home page that leads to modules | `LauncherGrid`; `LauncherGridCompact` when the title says enough or space is short | A navigation bar for moving between sections all the time |
| How a total splits into a few categories | `SegmentedBar` | `RankedBars` to compare many categories, `Progress` for one percentage |
| Any other chart | See "Charts" | The native `BarChart`, `LineChart` and `PieChart` |
| Two filters whose active values stay in view | `FilterBarChips` | `FilterBar` for status only; `app_kit.filter_panel` for more fields |
| Files of several types to recognize at a glance | `AttachmentTypes` | `Attachment` or `AttachmentMultiple` to pick and upload files |
| Parents and children: areas, folders, accounts | `Tree` | `Accordion` or `Collapsible` for one level of text |
| Records by group with subtotals | `TableGrouped` | `DataTable` to search and sort without groups |
| Many records to compare, sort and select | `TableCompact` | `DataTable` with search and pages; `TableList` for a few rows without sorting |
| Look at a record without leaving its list | `RecordPreview` | `Drawer` to edit or to show free content; a full page when the record has tabs or long forms |
| Go through the records from an open one | `RecordStepper` | `Pagination` to change the page of a list |
| Keep the records of one day | `DateFilter` | `DatePicker` to fill in a date of a form; `EventCalendar` to see the events |
| One main action with less used variants | `SplitButtonJoined` | `SplitButton` when the main action and the menu are apart; `DropdownMenu` when no action is the main one |
| Work that moves through stages | `KanbanBoard` | `TableGrouped` when nobody changes the stage; `Stepper` for the stage of one record |
| Events of a month and the agenda of a day | `EventCalendar` | `Calendar` without events, `DatePicker` to fill in a date |
| Tasks with start, end and progress | `Gantt` (read-only) | `Timeline` for a history of changes |
| Book a day and a free time | `SlotPicker` | `DatePicker` with `TimePicker` when any time is valid |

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

The components of `shadcn_boards.py`, `shadcn_panels.py` and `shadcn_charts.py` take their rows through `data`, so a template needs no edits to show real records:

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
| `TrendChart` | `accent` | A hex text, not a table: the color of the marks |
| `TrendChart` | `better` | `"subir"` or `"bajar"`: the direction that is good news |
| `TrendChart` | `motion` | True or false, not a table: the chart draws itself when it arrives (`motion.md`) |
| `TrendChart` | `unit` | A text, not a table: what goes before an amount, such as `"S/ "`, or `""` |
| `ColumnChart` | `columns` | `Idx`, `Label`, `Amount`, `Previous` |
| `ColumnChart` | `accent` | A hex text, not a table: the color of the marks |
| `ColumnChart` | `better` | `"subir"` or `"bajar"`: the direction that is good news |
| `ColumnChart` | `motion` | True or false, not a table: the chart draws itself when it arrives (`motion.md`) |
| `ColumnChartSingle` | `columns` | `Idx`, `Label`, `Amount` |
| `ColumnChartSingle` | `accent` | A hex text, not a table: the color of the marks |
| `ColumnChartSingle` | `motion` | True or false, not a table: the chart draws itself when it arrives (`motion.md`) |
| `StackedBars` | `periods` | `Idx`, `Label` |
| `StackedBars` | `parts` | `Idx`, `Label`, `Hex` |
| `StackedBars` | `amounts` | `Period`, `Part` (the `Idx` of each), `Amount` |
| `ActivityHeatmap` | `records` | `Day`, `Amount` |
| `ActivityHeatmap` | `accent` | A hex text, not a table: the color of the marks |
| `TimelineBars` | `bars` | `Idx`, `State`, `Amount`, `Label` (blank without an axis text) |
| `TimelineBars` | `states` | `Idx`, `Label`, `Hex` |
| `DonutChart` | `slices` | `Idx`, `Label`, `Amount`, `Hex` |
| `RankedBars` | `rows` | `Idx`, `Label`, `Amount` |
| `RankedBars` | `accent` | A hex text, not a table: the color of the marks |
| `RankedBars` | `unit` | A text, not a table: what goes before an amount, such as `"S/ "`, or `""` |
| `Sparkline` | `trail` | `Idx`, `Amount` |
| `Sparkline` | `accent` | A hex text, not a table: the color of the marks |
| `Sparkline` | `better` | `"subir"` or `"bajar"`: the direction that is good news |
| `GaugeChart` | `goal` | `Label`, `Amount`, `Target` (one row) |
| `GaugeChart` | `accent` | A hex text, not a table: the color of the marks |
| `FilterBarChips` | `projects` | `Title`, `Stage`, `Area` |
| `AttachmentTypes` | `files` | `Name`, `SizeText` |
| `Tree` | `nodes` | `Title`, `Path` |
| `TableGrouped` | `accounts` | `Id`, `Title`, `Owner`, `Region`, `Stage`, `Tone`, `Amount` |
| `KanbanBoard` | `stages` | `Idx`, `Stage`, `Tone` |
| `KanbanBoard` | `tasks` | `Id`, `Title`, `Stage`, `Owner`, `Due`, `Priority`, `Tone` |
| `EventCalendar` | `events` | `Id`, `Title`, `Day`, `Slot`, `Place`, `Tone` |
| `Gantt` | `plan` | `Id`, `Title`, `Owner`, `StartOn`, `EndOn`, `Done`, `Tone` |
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

- `Tone` is `"success"`, `"info"`, `"warning"`, `"danger"` or `""` (neutral). `Hex` is a color text. `Glyph` is an icon of the Lucide library as an image text.
- `Path` in `Tree` is the position of the node, with a slash after each level: `"1/"`, `"1/2/"`, `"1/2/1/"`. Sort the source by it.
- `Idx` gives the order. `Id` must be unique.
- Moves in `KanbanBoard`, bookings in `SlotPicker` and removed files in `AttachmentTypes` stay in local collections (`colSdMoves` and similar). Add the `Patch` or `Remove` of your source to that button's `OnSelect` with `overrides`.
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

## Component index

Generated from `shadcn.library`: 224 entries in 27 sections. Component notes inside `shadcn.py` stay in Spanish; the descriptions here are English summaries. Names that are variants (for example `ButtonOutline`) can also be built as `component("Button", ..., variant="outline")`.

### Basics

| Name | What it is |
|---|---|
| `Card` | Card with title, text and a daily-goal example. |
| `Button` | Primary button. |
| `Alert` | Inline notice with icon, title and description. |
| `Drawer` | Overlay panel with a goal editor and Save and Cancel. |
| `DrawerBottom` | Panel that slides from the bottom; Save, Cancel and outside click close it. |
| `DrawerRight` | Panel that slides from the right; Save, Cancel and outside click close it. |
| `DrawerLeft` | Panel that slides from the left; Save, Cancel and outside click close it. |
| `ButtonOutline` | Button with a border and no fill. |
| `ButtonSecondary` | Soft-filled secondary button. |
| `ButtonDestructive` | Red button for destructive actions. |
| `ButtonGhost` | Button with no fill or border until hover. |
| `ButtonIcon` | Square icon-only button (the Add icon by default). |
| `ButtonGroup` | Two joined buttons. |
| `Badge` | Text-only status tag. |
| `BadgeSecondary` | Soft-filled status tag. |
| `BadgeDestructive` | Red status tag. |
| `Status` | Status tag with a colored dot before the text. |
| `Separator` | Horizontal divider. |
| `Label` | Field label. |
| `Typography` | Title, body and help text hierarchy. |
| `Kbd` | Keyboard shortcut hint. |
| `Avatar` | Initials of the current user. |
| `Spinner` | Loading indicator. |
| `Progress` | Progress bar; bind Value to the real progress. |
| `Skeleton` | Static loading placeholder. |
| `Empty` | Empty state with an action. |
| `AlertDestructive` | Inline error message. |
| `Toast` | Floating notice; stacks up to three for five seconds, with undo and close. |

### Forms

| Name | What it is |
|---|---|
| `Input` | Single-line text input. |
| `Password` | Password input. |
| `Textarea` | Multi-line text input. |
| `SearchInput` | Search box with a clear button. |
| `InputGroup` | Input with a prefix, such as a currency amount. |
| `Field` | Input with label and validation message. |
| `NumberInput` | Number input with increment and decrement. |
| `Select` | Modern dropdown styled like shadcn; the open list is drawn by the platform. |
| `Combobox` | Searchable single pick. |
| `ComboboxMultiple` | Searchable multiple pick. |
| `Checkbox` | Check box drawn as a rounded square with an SVG tick. |
| `Switch` | On/off switch. |
| `RadioGroup` | Radio list. |
| `Slider` | Value slider. |
| `Rating` | One to five stars. |
| `DatePicker` | Date picker. |
| `DateRangePicker` | Start and end date pickers; the end is limited by the start. |
| `FileUpload` | Local multi-file attachment with removal; no storage. |
| `FormSection` | Form block with name and status fields. |

### Navigation and interaction

| Name | What it is |
|---|---|
| `Toggle` | Two-state toggle button. |
| `Tooltip` | Help text shown on click. |
| `Breadcrumb` | Clickable path. |
| `Tabs` | Tab list that switches the content below. |
| `TabsSegmented` | Segmented control that switches a scale or view. |
| `Sidebar` | Left navigation with a decorative brand row, expandable projects and profile. `sidebar(switcher=True)` adds the workspace switcher only when requested. |
| `ScrollArea` | Scrollable list. |
| `NavigationMenu` | Top bar with logo, links, submenus, notifications and a primary action. |
| `Collapsible` | Independent expandable sections. |
| `Accordion` | Three expandable entries; opening one closes the others. |
| `Pagination` | Page buttons with previous and next. |
| `Carousel` | Previous and next through cards. |
| `Stepper` | Stages with progress. |

### Windows and menus

| Name | What it is |
|---|---|
| `Dialog` | Centered dialog with an input and Save. |
| `AlertDialog` | Confirm or cancel dialog; deletes nothing. Required before every destructive action. |
| `Sheet` | Side panel with a status choice. |
| `DropdownMenu` | Anchored action menu with an outside catcher. |
| `Popover` | Anchored interactive panel with an outside catcher. |
| `Command` | Filterable command list. |

### Data and tracking

| Name | What it is |
|---|---|
| `Table` | Three-row table. |
| `DataTable` | Searchable, sortable table with selectable rows. |
| `FilterBar` | List filtered by status. |
| `Item` | Row with a detail action. |
| `DataCard` | Project card with detail. |
| `KpiCard` | KPI card with amount and variation. |
| `Timeline` | Change history. |

### Additional patterns

| Name | What it is |
|---|---|
| `InputOTP` | Six-digit code input; no authentication. |
| `Message` | Message in an activity thread. |
| `CodeBlock` | Static Power Fx snippet. |
| `AvatarGroup` | Initials in a gallery. |
| `ImageUpload` | Local image picker with preview. |
| `FormWizard` | Multi-step form with summary. |
| `Calendar` | Month calendar with navigation; use DatePicker to pick dates. |
| `FilterPanel` | Search plus status filter with reset. |

### Attachments, menus and questionnaires

| Name | What it is |
|---|---|
| `Attachment` | Single native attachment with removal; kept locally. |
| `DropdownMenuRow` | Row menu opened from a three-dot button. |
| `HoverCard` | Card opened by click, not hover; click outside closes it. |
| `Menubar` | File, Edit and View menus. |
| `Questionnaire` | Single answer question with submit. |

### Action and state variants

| Name | What it is |
|---|---|
| `ButtonTransparent` | Transparent button. |
| `ButtonLink` | Link-style button. |
| `ButtonDisabled` | Static disabled button. |
| `ButtonLoading` | Static loading button. |
| `ButtonWithIcon` | Button with a leading icon. |
| `ButtonSmall` | 32 px button. |
| `ButtonLarge` | 44 px button. |
| `AlertSuccess` | Success notice. |
| `BadgeSuccess` | Success status tag. |
| `ToastSuccess` | Success toast with icon, closes after five seconds. |
| `AlertWarning` | Warning notice. |
| `BadgeWarning` | Warning status tag. |
| `ToastWarning` | Warning toast. |
| `AlertInfo` | Info notice. |
| `BadgeInfo` | Info status tag. |
| `ToastInfo` | Info toast. |
| `ToastError` | Error toast. |
| `BadgeOutline` | Tag with no fill. |
| `BadgeGhost` | Tag with no fill or border. |
| `CardMuted` | Secondary surface with no border. |
| `ItemMuted` | Secondary surface with no border. |
| `EmptyMuted` | Secondary surface with no border. |
| `MessageMuted` | Secondary surface with no border. |
| `CardAction` | Card with a bottom action. |
| `ProgressLabel` | Progress bar with a percentage label. |

### Input and selection variants

| Name | What it is |
|---|---|
| `InputMuted` | Input on a secondary background. |
| `InputDisabled` | Disabled input. |
| `TextareaMuted` | Multi-line input on a secondary background. |
| `TextareaDisabled` | Disabled multi-line input. |
| `SelectMuted` | Dropdown on a secondary background. |
| `SelectDisabled` | Disabled dropdown. |
| `FieldInvalid` | Field showing an error until corrected. |
| `PasswordReveal` | Password input with a show/hide button. |
| `RadioGroupVertical` | Vertical radio list. |
| `SwitchCard` | Switch inside a card. |
| `CheckboxCard` | Check box inside a card. |
| `QuestionnaireMultiple` | Multiple-answer question with submit. |
| `AttachmentMultiple` | Up to five attachments with a counter. |

### Navigation variants

| Name | What it is |
|---|---|
| `AccordionMultiple` | Accordion that allows several open entries. |
| `SheetLeft` | Side panel from the left with filters. |
| `SheetTop` | Panel from the top with filters. |
| `SheetBottom` | Panel from the bottom with filters. |
| `ToggleGhost` | Toggle without border. |
| `DialogInfo` | Detail dialog that opens and closes. |
| `DialogForm` | Centered form dialog; Cancel and outside click discard changes. |

### Extended navigation

| Name | What it is |
|---|---|
| `UserMenu` | Rounded identity, role, email, theme and exit. |
| `WhatsNew` | Novedades: button with the current version (top right) that opens the list of versions with their kind and changes. Use `component("WhatsNew", "News", versions="latestVersions")` for ordered Version, Fecha, Tipo and Cambios. This binds the variable-height rows, separators and independent wrapped-text measurement together. |
| `NavigationMenuDropdown` | Same top menu as NavigationMenu, as a separate entry. |
| `SidebarCollapsible` | Compact sidebar with groups and profile. |
| `PaginationNumbered` | Direct page numbers plus previous and next. |
| `SkeletonList` | Three static loading rows with avatar and two lines. |

### Conversation and activity

| Name | What it is |
|---|---|
| `Bubble` | Incoming and outgoing chat bubbles. |
| `Marker` | Conversation divider with a date. |
| `MessageScroller` | Message list with show-history and jump-to-end actions; no streaming. |
| `Trace` | Expandable stages of an operation to inspect the result. |

### Layout adaptations

| Name | What it is |
|---|---|
| `AspectRatio` | Responsive 16:9 image. |
| `NativeSelect` | Language picker built on ModernDropdown; the platform draws its menu. |
| `Resizable` | Left panel width adjusted with buttons instead of dragging. |

### Capture and selection

| Name | What it is |
|---|---|
| `PeoplePicker` | Searchable person picker over a local directory. |
| `UserChip` | Person chip that can be removed and restored. |
| `TimePicker` | 24-hour time with minute precision (two Selected.Value pickers). |
| `PhoneInput` | Prefix picker plus 7 to 12 digit validation. |
| `CurrencyInput` | Amount with local format and currency switch, no conversion. |
| `SignaturePad` | Draw and clear a signature; the image is PenInput.Image. |

### Actions and navigation

| Name | What it is |
|---|---|
| `SplitButton` | Primary action plus a menu of alternatives. |
| `DropdownMenuNested` | Two-level menu. |
| `MegaMenu` | Two groups of destinations side by side. |
| `SpeedDial` | Floating bottom-right button with three actions (reads varSdChoice). |
| `ActionBar` | Bulk-selection bar with clear and archive. |

### Record views

| Name | What it is |
|---|---|
| `TableList` | Compact row list; selection by ID. |
| `TableGrid` | Cards in one or two columns by width; selection by ID (alias CardGrid). |
| `CardList` | Full-width detailed record cards; selection by ID. |

### Progress and indicators

| Name | What it is |
|---|---|
| `ProgressCircle` | SVG ring bound to a slider. |
| `CountUpNumber` | Number that counts up to a target. |
| `ChecklistProgress` | Checklist with overall progress. |
| `StepperVertical` | Vertical stages. |
| `AnnouncementBar` | Manual or five-second rotating announcements with pause. |
| `KpiSpotlight` | Manual or five-second rotating KPIs with pause. |

### Functional variants

| Name | What it is |
|---|---|
| `TabsCounts` | Tabs with counters. |
| `TabsVertical` | Vertical tabs. |
| `SliderBubble` | Slider with a value bubble. |
| `InputFloating` | Input whose label floats up when typing. |
| `RatingFeedback` | Rating with an optional comment. |
| `ButtonBadge` | Button with a counter badge and mark-as-read. |
| `ToggleFavorite` | Favorite toggle. |
| `SwitchList` | Independent switches per channel. |

### Panels and confirmations

| Name | What it is |
|---|---|
| `DrawerFilter` | Filter panel saving criteria in varSdFilters. |
| `DrawerComments` | Panel for adding local comments. |
| `DrawerActions` | Bottom sheet to pick an action. |
| `DialogUnsaved` | Save, keep or discard a local draft. |
| `DialogConfirmText` | Confirmation by typing an exact text. |
| `DialogBulk` | Confirm the checked items. |
| `DialogProgress` | Four-second progress demo. |
| `DialogRating` | Rating with an optional comment. |
| `TooltipHelp` | Contextual help with example and outside close. |

### Reusable workflows

| Name | What it is |
|---|---|
| `ApprovalCard` | Approve, reject or revert a local request. |
| `TaskCard` | Reassign an owner and mark a task done. |
| `FormDynamic` | Fields change with the request type. |
| `AccordionSteps` | Groups that advance to the next stage. |
| `AccordionSettings` | Groups with independent preference changes. |

### HTML email

| Name | What it is |
|---|---|
| `EmailLineItems` | HTML email preview with line items; use HtmlText as the body. |
| `EmailTicket` | HTML email preview with status, priority and history. |
| `EmailReminder` | HTML email preview highlighting the due date and time. |

### Screen shells

| Name | What it is |
|---|---|
| `ShellSidebar` | Full-screen responsive shell with a left sidebar. |
| `ShellCollapsible` | Full-screen responsive shell with a collapsible sidebar. |
| `ShellTopNav` | Full-screen responsive shell with a top navigation bar. |
| `ShellMobile` | Full-screen responsive shell with bottom mobile navigation. |
| `ShellPortal` | Full-screen responsive shell for a portal with search. |
| `ShellSplit` | Full-screen responsive master-detail shell. |

### Summaries and shortcuts

| Name | What it is |
|---|---|
| `KpiGrid` | Metrics with icon, value, trend and period, in one to four columns. |
| `RecordStrip` | Key facts of a record in columns, for a detail header; marked values can be copied. |
| `LauncherGrid` | Shortcuts with a colored icon, title and description. |
| `LauncherGridCompact` | Shortcuts with icon and title only. |
| `DataCardDetails` | Card with header, actions menu and rows of icon and value. |
| `SegmentedBar` | A total split by category, with percentages and legend. |

### Charts

| Name | What it is |
|---|---|
| `TrendChart` | Smooth line and area with the previous period dashed and a period picker. |
| `ColumnChart` | Two columns per period: this one beside the previous one. |
| `ColumnChartSingle` | One column per period. |
| `StackedBars` | Stacked columns with totals, a split bar and a legend with figures. |
| `ActivityHeatmap` | Activity by day and week, with streak, total and busiest day. |
| `TimelineBars` | Many thin bars colored by state, with the share of each state. |
| `DonutChart` | Parts of a total with the figure in the center. |
| `RankedBars` | Horizontal bars from the largest to the smallest. |
| `Sparkline` | A figure with its change and a small trend line. |
| `GaugeChart` | Progress towards a goal on a half circle of marks. |

### Filtered and hierarchical lists

| Name | What it is |
|---|---|
| `FilterBarChips` | Two filters whose active values are chips, removed one by one or all at once. |
| `AttachmentTypes` | Files with a colored tag by extension. |
| `Tree` | Hierarchy of any depth; branches open and close. |
| `TableGrouped` | Grouped table with subtotals; groups fold and rows are selectable. |

### Boards and planning

| Name | What it is |
|---|---|
| `KanbanBoard` | Cards by stage, moved with arrow buttons (no drag and drop). |
| `EventCalendar` | Month of events with the agenda of the chosen day; dots on narrow screens. |
| `Gantt` | Read-only plan by dates with progress and a line for today. |
| `SlotPicker` | Pick a working day and a free time, then book it. |

### Panels and records

| Name | What it is |
|---|---|
| `SplitButtonJoined` | One button with a divider and a chevron: the main action and a menu of its variants. |
| `DateFilter` | Button that filters by day: a month with a dot on the days with records. |
| `RecordStepper` | Previous, next and position of the open record, in the order of your table. |
| `RecordPreview` | Side panel opened by a row: person, figures, facts, related record and activity, with a stepper. |
| `TableCompact` | Dense edge-to-edge table: 42 px rows, sorting by column, multiple selection with a count, cards on phones. |
