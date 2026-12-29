# Complex interfaces: which component, when, and when not

Read this when an app has four lists or more, several roles that work in it all day, a first screen with figures, or records with lines. **An app of one or two screens does not need it**: the defaults of the spec already fit, and adding a home, a side menu or charts to it makes it worse.

A complex app is not one with more components. It is one where each person finds the next thing to do sooner.

## Choose by what the person does

1. Write the question that each screen answers, in one sentence: "which orders wait for me", "is this supplier getting more expensive". A block that answers no question does not go in.
2. For each block, look the component up by the job, in the words of the person:

   ```bash
   python3 library/components/choose.py aprobar solicitudes      # the best ones, with when and when not
   python3 library/components/choose.py --job compare            # everything for one job; --jobs lists them
   ```

3. Read its **not when** before its **use it when**. If it applies, take the one after the arrow.
4. If it says `spec:`, that key of the app spec draws it, with its states, roles and data: never build it by hand.
5. Write the name in the inventory. `check_inventory.py --plan` prints the same two lines for each component chosen, so read them again there.

All 224 components have their entry. `catalog.json` is another thing: the properties of the controls of Power Apps, which say what can be written and not what should be used.

## How the frame grows

| The app has | Menu | First screen | Lists |
|---|---|---|---|
| 1 or 2 lists | top bar (by default) | the list itself | read at the start |
| 3 to 6 lists | top bar | the list everybody opens; `home` when two roles look for different things | read by screen from the fourth on (by default) |
| 7 or more sections, or families of them | `menu: side`, with `group` | `home` | read by screen |
| Several apps or services | a portal: `LauncherGrid`, `ShellPortal` | the portal | each app its own |

## What goes in each zone

| Zone | One of these | At most | Never |
|---|---|---|---|
| Bar | the name of the app, the menu, the account | one row | actions of the page |
| Heading of the page | the title, a line that says how things are, the main action | one main action | two filled buttons |
| Figures | `KpiGrid` | four, each with an action behind it | a figure that nobody would act on |
| What waits for the person | the lists of `home.waiting` | three lists of five rows | the whole table: it is one tap away |
| Charts | `TrendChart`, `DonutChart`, `RankedBars` | two per row, four per page | two charts that answer the same question |
| Table | `DataTable` or `TableCompact` | six columns; the rest is in the record | a chart inside each row, except `Sparkline` |
| Record | `RecordStrip`, then `Tabs` | six tabs | the same value twice |
| Over the page | one panel or one dialog | one at a time | a dialog that opens a dialog, except its confirmation |

Order inside a page: what waits for the person, then what explains it, then what is only consulted.

## Recipes

The first column is the kind of work, not the name of the app. Spec keys are in `app-spec.md`.

| Work | Menu and home | Main list | Record | What makes it feel complete |
|---|---|---|---|---|
| **Orders, quotes, expenses** (a record with lines) | side menu by family; figures by amount of the month; "waiting for approval" first | table with number, party, date, amount, status | tabs; the lines are written inside (`related.<Lines>.edit`), with their total | `calc` for the subtotal, `type: money`, save and add another |
| **Requests and approvals** | home with what waits for me (`where: {Responsable: me}`) | table filtered by status | single page with the facts to decide, then the `Timeline` | the decision and its reason in the same place; the person who asked sees where it is (`Stepper`) |
| **Tickets, incidents** | home by priority and age | `TableCompact` with a side `RecordPreview`, or `ShellSplit` for a whole day of work | panel with who, since when and state | go to the next one without returning to the list (`RecordStepper`) |
| **Inventory, assets** | figures of what is under its minimum | `DataTable` with a search by code; `TableGrid` when the picture identifies it | `DataCardDetails` and the movements as a related list | the movement is the record that people write, never the stock by hand |
| **Projects, plans** | home with what is late | `KanbanBoard` when people move the stage, `Gantt` to read dates | tabs: summary, tasks, documents | `ChecklistProgress` for the tasks of one record |
| **Bookings, shifts** | the calendar is the first screen | `EventCalendar` | dialog with the booking | `SlotPicker` shows only the free times |
| **Work in the field** (phone) | `ShellMobile`, two to five sections | `CardList` | one page, big buttons | photo and signature at the end; `DrawerBottom` near the thumb |
| **Management** (only reading) | one page of figures and charts | `RankedBars` that open the detail | the list behind each figure | every figure can be opened: a number without its rows is not believed |

A recipe of the spec is built with the spec. What it does not draw (board, calendar, plan, split view) is a screen of your own: `custom` in the spec, or flow A.

## What does not go together

- `KpiGrid` with `KpiSpotlight` or `CountUpNumber`: one of them says the figure, the others repeat it.
- A side menu with `Breadcrumb` in an app of two levels, or with `NavigationMenu` for the same sections.
- `DonutChart` beside `SegmentedBar` of the same total. `StackedBars` when there are more than four categories.
- `Dialog` to edit a record that has lines or tabs: it needs a page.
- `DropdownMenuRow` when tapping the row already does its only action.
- `Carousel` or `Accordion` around something that everybody has to read.
- `Badge` in more than one column of a table: only the status has color.

## Before calling it done

- Each role enters, and its first screen shows something to do or says that nothing waits.
- From any figure or chart, the rows behind it are one tap away.
- The page is understood with the text covered: one title, one main action, one color of accent.
- With no rows, with one row and with two hundred rows the page still looks designed.
- At 1366, 1024 and 390 px. With a side menu the page has 240 px less.
- Up to some 300 controls per screen (the validator says it). Over that, move a tab or a panel to a screen of its own before taking features away, and tell the user.
