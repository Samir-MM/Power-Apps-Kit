# Changelog

Get the latest version with `npx skills update powerapps-builder -g`. Older versions: see [Upgrading](#upgrading).

## [5.9.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.9.0) - 2026-12-31

### Added

- **Architecture diagram** (`ArchitectureDiagram`): the parts of a system in a grid, with their icon, arrows that draw themselves and colored zones. People touch a free cell to add an element and an element to change it. `ArchitectureDiagramPaper` is the same diagram to print.
- **Activity history** (`ActivityHistory`): what happened to a record, grouped by day and by month, with an icon for each kind of change, tabs to filter, groups that fold and long comments that open whole. The library has 227 components.
- **Save a screen as PDF:** `references/print-pdf.md` says when `Print()` is enough, why it needs a screen of its own and what a browser leaves out. `app_kit.print_sheet` writes that screen, and the validator warns about one that prints without being prepared for it.

### Fixed

- The move buttons and dates of `KanbanBoard` and the agenda of `EventCalendar` stay clear of the scrollbar.
- The text of the red delete buttons can be read in the dark theme.
- `validate.py` warns about a text that wraps in a height just below two lines, which shows a small scrollbar in Studio.
- The preview lets you choose several items in a list that accepts more than one, and answers `Print()`.

## [5.8.1](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.8.1) - 2026-12-29

### Added

- **The menu button stays where its menu opens.** With the side menu hidden, some apps showed the button that brings it back at the far right of the bar. The validator now reports it and the guide says where it goes.

## [5.8.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.8.0) - 2026-12-28

For apps with several sections, roles and lists. An app of one or two screens comes out with the same screens and controls as before; only the tones of its brand change.

### Added

- **The skill knows when to use each component, and when not.** The 224 have their entry: `python3 library/components/choose.py aprobar solicitudes` finds the ones that fit a need and says what to use instead when they do not. `references/complex-ui.md` has the recipes by kind of work and what goes in each part of a screen, and `check_inventory.py --plan` repeats the rule of every component you chose.
- **Home** (`home` in the app spec): figures, the records that wait for the person, and charts chosen by the type of the field. Each person sees only what comes from the lists that they open. In Python, `home_screen`.
- **Side menu** (`menu: side`, and `group` in `nav`): on its own from seven sections or with groups. It turns into a menu over the page in a narrow window.
- **Lines of a record:** the products of an order are written inside the order, one after another, with their total (`detail.related.<Entity>.edit`). An entity that points to another and has no section in the menu gets it by itself.
- **Amounts:** field types `money` and `percent`, `currency` for the app (`PEN` writes `S/ 1,840.00`) and `calc` for a value worked out from others (`Cantidad * Precio`). The interview asks for the currency.
- **Animation, only where it says something:** the tick of a saved notice and the charts of the home draw themselves once. `references/motion.md` separates what Microsoft documents, what makers have shown and what nobody confirmed, and `motion: no` turns it off. Every drawing is complete without moving.
- The tests run on GitHub with each pull request.

### Changed

- **One brand color is enough** (`brand: {color: "#4338CA"}`): the kit works out a readable one for each mode and its tints. Before, with another brand, rows under the pointer, chosen rows and some labels stayed green. The information tone is blue instead of violet.
- **The kit has no color of its own.** The green it brought is now a neutral gray, and the color comes from the interview. An app in Python that never gave a `primary` to `app_look` will look gray when you build it again: give it its color.
- **An app with more than three lists reads each one when somebody opens a screen that shows it**, and not all of them at the start. `reads: start` keeps the old way.
- `TrendChart` and `RankedBars` take the currency (`unit`), and the charts write their figures with the font of the app.

### Removed

- `shadcn.md` no longer repeats what `choose.py` and `shadcn.py NAME --describe` answer: the index of the 224 components and the table of when to use each one. The lists of checks of `validate.py` in `layout.md` and `powerfx.md` are gone too: its messages say them. An agent reads some 20 KB less.

### Fixed

- The red outline and red ghost buttons had text under 4.5:1 over their own tint in the light theme. The color is fixed once in `app_kit` and not in each template.
- The lists of the home show one date and the amount: two dates without a header did not say which one was the due date.
- `calc` accepts a number with an exponent (`Precio * 1e3`), and `from pa_build import *` works again.
- A spec without users, without fields, with a parent that does not exist or with a mail and no `support` says what is missing instead of stopping with a Python error.
- `sharepoint` refuses a sample text that a spreadsheet would run as a formula.
- The preview page runs only its own script.
- The final report says to delete the setup screen and set the start screen before sharing an app.
- **Studio moved the content of some rows while pasting:** in `RankedBars` the amounts covered the names. A gallery that fills its column no longer carries a `Width`, and the second line of a folded row takes its place from the row height. `validate.py` reports both, and also `Filter(table, false)`, which Studio marks with a warning.
- `Formulas.txt` and `OnStart.txt` say in their first lines in which property each one goes: pasting the same text in both gives hundreds of errors.
- A form without steps no longer sets a variable that nothing reads.
- `validate.py` warns about what an SVG cannot do inside an image: scripts, `:hover`, outside files and endless animations.

## [5.7.1](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.7.1) - 2026-12-28

### Changed

- **Every app has the same data pattern.** The sample rows are in one block of App.OnStart that you delete, and App.Formulas has the functions that read and write each list, so connecting SharePoint is writing its name there. It was already so in the apps made from a spec or from the templates; now it is a rule for those built by hand too, and `validate.py` warns when App.OnStart fills what the screens read (`colPedidos`) and names the buttons that write it. An older app gets that warning the next time you validate it: `references/app-kit.md`, Data functions, says how to convert it.

## [5.7.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.7.0) - 2026-12-28

### Security

- `create-lists.ps1` keeps every text of the spec inside its quotes, also with the curly quotes that Word and macOS write. A name such as `Men’s` no longer breaks the script.
- The kit does not write through links inside a project: it stops, names the link and writes nothing. Links above the folder of the app are followed as before.
- **Only administrators can edit the lists of users and access.** The script leaves `Usuarios` and `Pantallas` read-only for the members and visitors of the site; its owners and `-AdminMail` edit them. The setup screen, App.Formulas and `connect-sharepoint.md` say how to do it by hand. Lists you already created do not change: review their permissions.
- **Each person receives only the lists their role uses.** App.OnStart asks `RolPermite` before it reads a list, and somebody without access reads none. A spec takes it from `access`; in Python, `seed_records(...).only(...)`.

### Performance

- Building an app is about five times faster (4.5 s to 0.9 s in the app of the tests), with the same files.
- A list is not read twice when the app opens: entering its screen reads it again only after 2 minutes (`Actualizar...`).
- Saving and deleting read the row of the list once instead of twice.
- A list that reaches the data row limit of the app warns on its screen. Before, the rows over 500 were missing without a word. The number is `filasMaximas`, in App.Formulas, and the words are the new key `row_limit` of `texts`.

### Fixed

- Studio marked two errors in App.Formulas for each list that deletes records (`EliminarEquipo`): `Remove` gives a table and `Set` a boolean inside the same `IfError`. It was already so in 5.6.0. `validate.py` now reports it. To fix an app you already pasted, end that `Set(varErrorDatos, FirstError.Message)` with `; Blank()` (`;; Blank()` with decimal comma). `RemoveIf` and `UpdateIf` in functions written by hand fail the same way and are reported too.
- Studio marked an error in a dropdown that starts empty with `{Value: Blank()}`. `app_kit.dropdown` now writes `{Value: ""}`, and `validate.py` reports the old form in screens built by hand.
- The final report asks to open the App checker of Studio after pasting: these errors do not stop the app from opening and could go unseen.

Apps you already pasted keep working; these changes arrive the next time you build them.

## [5.6.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.6.0) - 2026-12-28

- **The users screen always says who opens each screen.** Below the people there is now a table of access by screen, one row per screen and one column per role, and its checks change the menu and the screens. `users_screen` brings it by default and asks for `screens` in `app_state`; pass `access_matrix=False` to leave it out.
- The validator warns when a screen manages the users and has no table of access by screen, also in screens built by hand.
- `SlotPicker` shows its sample bookings on weekends too: they were on a day that the agenda does not open.
- The validator warns when a variable only ever receives `Blank()`: Studio cannot tell its type and marks an error wherever it is set.

## [5.5.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.5.0) - 2026-12-25

- **Ten charts with style**: `TrendChart`, `ColumnChart`, `ColumnChartSingle`, `StackedBars`, `ActivityHeatmap`, `TimelineBars`, `DonutChart`, `RankedBars`, `Sparkline` and `GaugeChart`. They draw your tables, follow the filter, show the figure of the mark you tap and adapt to phones and to dark mode.
- **The native charts are out of the library**: `BarChart`, `LineChart`, `PieChart`, `AreaChart` and `pa_build.chart` no longer exist. The validator still reads apps that have native charts.
- The validator warns when the buttons over a drawing can drift from its marks or be moved by Studio while you paste.

## [5.4.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.4.0) - 2026-12-25

- **Formulas you can read.** The generated Power Fx has one step per line, one argument per line when it is long, and full names. App.Formulas and App.OnStart are split into titled sections, with the data first and the theme and icons last.
- **Your SharePoint lists take the place of the sample data in one spot.** Loading, saving and deleting are functions of App.Formulas (`CargarUsuarios`, `GuardarUsuario`, `EliminarPedido`), and no screen names a list. The steps to connect are at the top of App.Formulas. Before, replacing the collection changed what you read but not where the app saved.
- **The setup screen teaches how to connect SharePoint.** It draws where App, Formulas and OnStart are in Studio. Beside it, it shows where the name of your list goes in the functions that read, save and delete, with the lines to delete in red and the ones to write in green. The example is the list of users, which every app has, and App.Formulas puts the functions of each list under its name. Each copy button is now in its step.
- **An error says why.** When a list refuses a change, the notice shows its message.
- The validator reads those functions, checks each call to them and warns about a screen that writes only the collection. The preview runs them.
- Your own Python: `tpl_source.create`, `update` and `remove` are replaced by `tpl_source.Table`, and `tpl_base.source_of` by `table_of`. `app_kit.toast` now needs an app built with `app_startup`.

## [5.3.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.3.0) - 2026-12-24

- **Denser screens.** The text of the content stays at 14 px and the rest takes less room: buttons, searches and filters are 36 px high instead of 40, menu rows 40 instead of 44, one-line table rows 48, the top bar 60, the page title 26 px and the side margin 32 at most. An app takes the new sizes the next time it is built; fixed heights written in its own code stay as they are.
- **Button labels are centered and have room.** The icon and the label were placed with one average letter width, so "Filters" sat to the left. They now use the real widths of Segoe UI, with at least 20 px on each side. The validator warns when a label has less than 16 px, and when a text button is not 36 to 44 px high. The sizes live in one file, `build/sizes.py`, that the components and the validator read.
- **The preview draws labels as wide as Studio** on a computer without Segoe UI, where the replacement font made every button look tighter.
- **Empty states have a drawing.** `app_kit.illustration` draws a stack of cards for five cases (nothing matches, nothing yet, all done, load error, no permission) in the colors of the app, light and dark. The list, users, detail and form templates and the screen without permission use it.
- **Toasts are narrower**: 356 px instead of 416, with the same height. The validator warns about wider ones.
- **The words of the welcome screen share one left edge.** `app_kit.hero_copy` puts one pill per figure, the title and the explanation together at the bottom of the picture, with a smaller title. The `split` welcome uses it and takes figures in `stats`. The validator warns about pills much wider than their text.
- **24 profile colors instead of 12**, chosen so their pastel tints look different. Colors already stored keep working.

## [5.2.2](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.2.2) - 2026-12-23

- **Lists that scroll keep their rows whole.** Studio draws the scrollbar over the end of each row and cuts the card. `app_kit.row_gutter` leaves the space, the layout guide explains it and the validator warns about rows that end under the bar. The list and users templates, `RecordPreview`, `TableCompact` and `TableGrouped` had the defect and are fixed.

## [5.2.1](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.2.1) - 2026-12-22

- **The Python of a project runs only with your permission.** The `custom` screens of a spec need `--allow-custom` in every command of `app_spec.py`. Without it the file is named and never run. If your project has `custom` screens, add the option.
- The skill reads the Python of a project that came from someone else, and asks you before running it. It never runs the SharePoint script: you do.
- The README says what the kit does on your computer.

## [5.2.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.2.0) - 2026-12-22

- **Notices with the style of your app.** Saving, deleting or failing now shows a toast at the bottom right instead of the gray bar of Power Apps. It closes after 5 seconds; an error waits until you close it. Every template has it, and `app_kit.toast` and `toast_layer` add it to your own screens.
- The validator warns about `Notify` in the screens of an app, a toast no screen shows, and a control placed at a share of its parent, which Studio can turn into a fixed number.
- The validator also warns about `Index` with a fixed place in a table of the row, an error in the rows with fewer records.
- **The validator runs your app.** With Node installed it calculates every formula with the sample data, hidden controls included, at phone, tablet and desktop width. It finds formulas that fail only in some rows and galleries that Studio would cut at the right.
- The validator also finds formulas that read a control that no longer exists (`rctLine.Height`), an empty text compared with `Coalesce(x, "")`, and toasts that get lost, never close or stay under a dialog.
- The copy buttons of library components answer with a toast. The guide explains how to move an existing app to toasts and what to join when a screen passes 300 controls.
- The headers of the users table are laid out by their row, so Studio does not break them.
- The preview runs timers and counts hours, minutes and seconds.
- Apps you already pasted keep working. When you build or validate one again, the validator can show new warnings: the guide says how to solve them (`references/app-kit.md`, Toasts).

## [5.1.5](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.1.5) - 2026-12-22

- `examples/` has the YAML of the demos: customer service, personal finance and the components sheet, for Power Apps with decimal comma or decimal point.
- The README links each demo with its reference design and its YAML, and shows the finance demo next to its reference.
- The skill works the same as in 5.1.4.

## [5.1.4](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.1.4) - 2026-12-22

- **The code you paste matches your Power Apps.** The interview asks if it writes decimals as 1,5 or 1.5, because the separators of a formula depend on the language of your browser. In a spec: `decimals: comma` or `decimals: point`. Without it, the result is the same as in 5.1.3.
- The README shows the components and links the reference design under the demo.

## [5.1.3](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.1.3) - 2026-12-22

- **You paste one file.** The final message hands over the YAML and sends you to `scr0WelcomeSetup`, the screen inside your app that copies Formulas and OnStart. The two text files stay as a backup.
- **The setup screen speaks English too.** Write `language: en` in the spec, or `lang="en"` in `write_app`. It also proposes the separators of the copied code: before, they were always the ones of a Studio in Spanish. Apps in Spanish do not change.
- The README is in Spanish, shorter and in plain words, with a diagram of the process. English is in `README.en.md`. The upgrade notes are at the end of this file.

## [5.1.2](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.1.2) - 2026-12-22

### Install

- One command installs the skill in Claude Code and Codex: `npx skills add Samir-MM/Power-Apps-Kit -g -a claude-code codex`.
- The README starts with a demo, the installation, a first prompt and the limits.

### Security

- `create-lists.ps1` keeps app and list names inside its comments: a line break in `app:` or a plural can no longer add a PowerShell command.
- `support:` must be a mail address, and the mail action quotes it, so it cannot add Power Fx to the app.
- A `custom` screen and a `brand.logo` must be inside the project folder; `app_spec.py check` no longer runs a Python file outside it.
- `compare_reference.py --name` takes a slug only, and the preview escapes every `<` in its app data.
- The preview's formula engine looks up functions, variables and named formulas only among its own names.

### Fixes

- Percentages: a format such as `"0%"` does not multiply by 100 in Power Apps (0.61 shows `1%`). The preview now shows the same and the validator warns.
- `SegmentedBar` shows its colored bar in Power Apps: its widths were written as `414.`, which an SVG refuses. The preview shows that point too, and the validator warns about formats such as `"0.##"` inside an SVG.
- The validator stops a color written outside quotes in App.Formulas or App.OnStart, and `.Checked` read from a classic switch or checkbox, whose state is `.Value`.
- `check_inventory.py` says that the preview is missing before it asks for playwright.
- The component check after building finds the `.components.json` of an app with a name of several words.
- An app name without ASCII letters writes `App.*` instead of hidden files; a preview needs a `<App>.pa.yaml`.
- `apply_mode()` no longer writes `varIconSets` when no icon sets were registered.
- `news:` that is not a list and a bad quoted key in a spec are problems with their line, not crashes; a very long height formula no longer crashes the validator.
- New `tests/test_hostile_input.py`.

### Skill text

- The `description` says when to use the skill.
- Names and data of real projects are gone from `layout.md` and `ux-principles.md`.
- Fixed contradictions: the selected nav item (gray in a sidebar, tinted in a top bar), dropdowns in branded forms, the search width, tabs, field labels.
- Fixed broken or garbled lines in `templates.md`, `project-structure.md`, `app-kit.md`, `design-system.md`, `layout.md` (a lost "Breakpoints" heading) and the `shadcn.component` signature. Removed `data-reveal`, which nothing implements.
- Removed two unused imports.
- Removed `patterns/responsive-shell.pa.yaml` and `patterns/screen-navigation.pa.yaml`: they failed `--strict` and the guide said not to use them. `gradient-card.pa.yaml` now passes `--strict`.

## [5.1.1](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.1.1) - 2026-12-22

- `SplitButtonJoined`, `DateFilter`, `RecordStepper`, `RecordPreview` and `TableCompact` are confirmed in Studio (2026-12-22).
- Fixed what Studio moved while pasting them: icons over the names in the menu of `SplitButtonJoined`, and column titles on top of each other and labels off center in `TableCompact`. Their galleries take the width of their container. `layout.md` explains the cause.

## [5.1](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.1) - 2026-12-22

### Right from the start

- An inventory comes before every new build. `docs/inventory.yaml` lists what the video, image or brief shows, the component of each element and what each click opens. `scripts/check_inventory.py --plan` checks it before building, and the same script checks the built preview against it: missing, hidden or cut controls, another component, clicks that open something else.
- Nothing is simplified in silence: the summary the user confirms says what will not be the same as the reference.
- One approval, then the whole app: the user approves the HTML of the complete app, already checked, and receives that same app in YAML to paste in Studio.
- For an app that starts from a description, the interview proposes real products as the visual reference. It still has seven questions.
- Five new components: `SplitButtonJoined`, `DateFilter`, `RecordStepper`, `RecordPreview` and `TableCompact`. They pass strict validation in light and dark colors; Studio has not confirmed them yet.
- `app_kit.py` adds `split_button`, `anchored`, `action_menu`, `record_stepper`, `drawer` and `date_filter`. See `references/app-kit.md`, "Panels".
- `build/preview.py` prints a note when a project has no inventory.

### Private projects

- The skill, the validator and the catalog no longer name any app, client or brand: each fact says what Studio did. A test checks it against the local projects of whoever runs it.

### Professional finish

- `scripts/compare_reference.py` puts a reference image and the same view of the built app side by side, at the same size, and measures the table rows of both. Flow A requires it before a preview is shown.
- `references/ux-principles.md` adds "Professional finish": density, weight, neutral color, lines instead of boxes, shaped data, working table tools and floating panels, with numbers. `layout.md` separates table rows of one line (40 to 44 px) from rows of two lines.
- The validator warns about table rows of one line taller than 48 px, several bold columns per row, and a solid hover color that hides the icon of its button. Sortable table headers no longer count as repeated rows.
- The preview draws inputs without a border when their thickness is 0, and names its test user in the app's language.
- `form_actions` aligns its save button, which Studio could load 0 px wide and invisible. The validator warns about any fixed-width container that stretches in a row whose direction is a formula.
- The icon of a disabled button no longer gets the gray square Studio paints behind disabled images.
- Flow A reads a reference video second by second, so panels that open between two views are not missed.
- `check_mock.py` uses the installed Chrome or Edge when Playwright has no browser of its own.

## [5.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v5.0) - 2026-12-21

### Projects

- **Breaking:** every app in `screens/` follows one tree, defined in `build/project_tree.py`: `src/` is the original, `design/preview.html` is approved, `output/` is pasted. `project_tree.py new "<App>"` creates the folder and `check` reviews one app or all of them.
- **Breaking:** the app spec is `src/app.spec.yaml`. Its commands write beside `src/`, and the files it names start at the project folder.
- **Breaking:** the HTML proposal is gone. An A/B comparison (`design/variations.html`) is followed by the app itself in `design/preview.html`. `build_mock.py` and `check_mock.py` only handle the comparison.
- The YAML builders, the preview and the mock refuse a path in `screens/` outside the tree and write nothing. `screens/_archive/` and folders outside `screens/` are free.
- `validate.py` adds a `Project` result: files or captures outside the tree, two originals or none, more than one app, a missing README, or an output edited by hand.

### Messages to the user

- `references/user-messages.md` fixes the format of the interview and the final report. The interview has seven plain questions, with examples and recommendations, and "ok" accepts what is recommended.
- The final report gives the result, the three files with links in the order they are pasted and what to check in Studio. After a fix it lists only the files to paste again.

### Components

- Ten new components: `KpiGrid`, `RecordStrip`, `LauncherGrid` (also `compact`), `SegmentedBar`, `Tree`, `TableGrouped`, `KanbanBoard`, `EventCalendar`, `Gantt` and `SlotPicker`. Kanban cards move with buttons, and the Gantt is read-only.
- New variants: `FilterBar` chips, `Attachment` types and `DataCard` details.
- `shadcn.component(..., data={...})` replaces the sample rows of these components with your own tables. See `references/shadcn.md`, "Your own data".
- They pass strict validation in light and dark colors. They were reviewed in Studio.
- `references/shadcn.md`, "Which one to use", and `references/catalog.md` say when each one fits.
- `SheetTop` and `SheetBottom` are at most 640 px tall, like the dialogs; what does not fit scrolls.
- A gallery whose rows have buttons can leave the focus ring to them, also when it scrolls (`expanded_gallery(child_actions=True)`), so Studio no longer frames it after a click.

### Validator

- Warns about a gallery inside a flexible-height gallery: Studio overlaps its rows.
- No longer warns about a search with its own maximum width inside a wide column.

### Preview

- `build/preview.py` draws horizontal galleries side by side and gives each row of a flexible-height gallery its own height.

## [4.1](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v4.1) - 2026-12-21

### App spec

- One short file describes an app of records: brand, people, roles, entities, fields and sample rows. `library/spec/app_spec.py` checks it, sums it up in plain words and builds the app. Every mistake is reported at once with its line. See `references/app-spec.md`.
- `app_spec.py preview` writes `design/preview.html`: the generated app running in the browser, with its own Power Fx, forms, roles, themes and widths. There is no separate mock to write or keep. `build/preview.py` does it for any built app.
- `app_spec.py sharepoint` writes the same app over SharePoint lists, a connection guide, one CSV per list and a PnP PowerShell script that only creates. Writes reach the list before the app shows them, and lists over 500 rows are read in delegated pages.

### Documentation

- `SKILL.md`, `GUIDE.md` and `flow-a-build.md` went from 77,000 to 20,000 characters. What strict validation enforces is no longer explained there.
- `validate.py` prints the same finding on several controls once and names each control and line. Review items name the first eight; `--all` names every one.
- `validate.py` no longer warns about lookups in a button of a gallery row, code shown as text, or a list refreshed on entry with the same read as OnStart.

### Screen templates

- `library/templates` builds whole screens with one call each: welcome (`split`, `centered`), users (`table`, `cards`), record list (`table`, `cards`, `compact`), record detail (`single`, `tabs`, `panel`, with related lists) and create/edit (`page`, `steps`, or a dialog). They read the app's theme, texts and roles, and share one entity definition per record type.
- `templates.py` lists the templates, and `templates.py <name>` prints the parameters, text keys and an example. `references/templates.md` holds a complete app.
- `screen_access` connects the access matrix of the users screen to the screens and menu items it controls.
- A short record (up to 14 fields) is created, edited and, without related rows, read in a modal over its list. An app spec chooses it when `form` and `detail.layout` are left out; `list_screen(detail="modal")` does it in Python. A screen of its own is for longer records, related tables or when the user asks.
- The app's logo is in the bar of every screen, not only in the welcome.
- The welcome greets, says the role and has one button that starts the app. The menu (`navigation`, or `nav` in an app spec) is in the bar of the lists, details and users, and folds into a button on narrow screens.
- Users are a table by default, and an app spec always adds the table of access by role.

### Customization

- `theme_mode` takes corner radii, a font and a page color. The adapters and `shadcn.component` read `varTheme.Radius.*` instead of fixed corners.
- Navigation tints, icons and the red confirmation button follow the app's own theme.
- `profile_trigger` and `profile_menu` accept a role label and a stored person color, and `form_actions` a formula as the save text.
- People show as initials in their own color, never as a profile photo.
- A container with its own height inside a centered row is now centered. Studio stretched it to the row height.

### Dialogs, search and switches (confirmed in Studio)

- Dialogs are at most 640 px wide and 640 px tall on a computer: the fields scroll, and the title and the buttons stay. On a tall monitor a form took more than 1100 px.
- The search of a list and of the users has a fixed width of 280 px next to the filters. Studio drew its input at the minimum width of the container, without the left border and with a gap before the filters.
- The "Sí / No" text of a switch has the size of the other fields and sits next to it.

### Strict validation

- `validate.py` warns about a dialog without a maximum height and about an input that follows a container with a minimum and a formula width. It also warns about a switch text without `Size`, and asks for a review of dialogs wider than 640 px.
- Two apps in one folder, each with its own `.OnStart.txt`, no longer report each other's control names as duplicates.
- New errors in a complete app: `Navigate` to a screen that is not in the file, and collections or variables that nothing defines.
- New review: a detail or form screen with 14 fields or fewer, which fits in a modal. It never fails the check.
- New warnings: a welcome that works as a menu, a screen that opens only from the welcome, profile photos, containers that stretch in a centered row, and literal colors or corners in a template screen.
- Repeated rows inside a gallery that is already nested are allowed, since a third gallery level is not.

## [4.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v4.0) - 2026-12-21

### Folder layout

- `core/powerapps-yaml` groups code by role: `library/components` (shadcn components and app kit), `library/icons`, `build`, `validate`. Build scripts add `core/powerapps-yaml` to `sys.path` and `import kit_paths` first. The old `scripts/` folder is gone.
- The root `components/` export is removed: it duplicated the library. Studio test groups moved to the maintainer tools.

### Icon library

- Every Lucide icon (2199 from lucide-static 1.94.0, ISC license) ships in `library/icons/lucide.json`. `library/icons/icons.py` searches it by name and tag, resolves old names and prints an SVG or a pasteable `Image` control.
- The app kit and the component library take their icons from the library. Hand-drawn approximations are gone.
- Strict validation fails any icon-sized SVG that is not a library icon. Color and stroke width may change, the shapes may not. A Power Apps control's native icon stays allowed.

### Accessibility fixes in the component library

- Filled primary and destructive buttons draw the keyboard focus ring in their foreground color. Gray measured 1.09:1 on a brand blue and 1.36:1 on red.
- The accordion arrow stays visible while pressed: the button over it uses a translucent tint instead of an opaque fill.
- Secondary text on soft surfaces and tinted rows (`Table`, `DataTable`, `FilterBar`, `FilterPanel`, the `Muted` variants) uses a darker gray that keeps 4.5:1 on hover and press.
- Multi-select rows (`ActionBar`, `ChecklistProgress`, `SwitchList`, `DialogBulk`) draw the check under one transparent row button. The icon no longer forwards the click.
- The `DataTable` search grows to 360 px at most.
- Text without a `Color` property is listed for Studio review instead of failing as transparent.
- All 199 components and the demo pass strict validation, and the maintainer suite runs with no failures.

## [3.7](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.7) - 2026-12-21

### Release history that survives the paste

- `WhatsNew` no longer uses a variable-height gallery. Studio compressed its fixed vertical positions on paste, so dates, changes and versions overlapped. Each version is now an auto-layout row sized by its own text, newest first, up to eight, and the panel scrolls.
- Strict validation fails any gallery of versions (texts reading `ThisItem.Cambios`) and points to the `WhatsNew` component or `app_kit.release_history`.

### Contrast and local startup

- Layered contrast ignores a label and an overlay button that are never visible together, such as section and item rows in one navigation gallery.
- `app_kit.local_demo_users(rows, extra=...)` adds literal fields the user table has and adds `Activo: true` only when the fixtures have an `Activo` column. The demo Admin check follows the same rule.

### Upgrading from 3.6

- Replace the full skill folder with the contents of `powerapps-builder.zip`. Apps that customized the old `galNewsVersions` gallery must style the new `conNewsRelease<N>` rows instead; regenerate and paste their screens again.

## [3.6](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.6) - 2026-12-21

### Filter menus

- Each menu with one to five fields opens in an anchored popover. From six fields onward, use a modal or drawer consistent with the app. The builder and validator count nested inputs and ignore static hidden groups.
- Spanish month names round-trip through the selector, applied filters and summary. Clearing a group preserves other criteria.

### Canvas generation and validation

- Keep approved HTML unchanged when iterating on YAML unless an HTML update is explicitly requested.
- Share responsive search toolbars, profile controls, tinted navigation, form actions and content-sized release history. Local sample apps seed the signed-in tester as Admin. Remove demo seeding before connecting live data.
- Strict validation checks layered contrast across themes and interaction states, plus filter placement, navigation, responsive sizing and local startup. Verify dynamic colors and final behavior in Studio.

### Decorative brand block

- The logo, app title and subtitle in top bars, nav bars and sidebars are visual only by default: no button, hover or keyboard stop. `Sidebar`, `NavigationMenu` and every shell drop their brand buttons; `sidebar(switcher=True)` keeps the workspace switcher when requested.
- Strict validation fails an action over the brand block unless it is marked with `pa_build.brand_action(node, reason)` after the user asks for it.

### Upgrading from 3.5

- Replace the full skill folder with the contents of `powerapps-builder.zip`. Existing `filter_popover` calls remain compatible. Use `filter_panel(..., large_panel="drawer")` for apps with drawer-based forms.

## [3.5](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.5) - 2026-12-20

### Focus by component

- Underlined tabs and compact switches with external labels keep their keyboard stops and omit the rectangular focus border. This can make keyboard focus harder to see. Test Tab and Shift+Tab in Studio Play and use an inset ring where needed.
- Fully expanded KPI and card galleries can omit the outer focus frame. Keep card actions keyboard accessible. Scrollable galleries retain their own focus target.
- Use `app_kit.inset_target` to leave room for profile and row borders. The optional gutter reserves space for a scrollbar.

### Theme menu and validation

- `app_kit.theme_choice` offers Light and Dark. Both the selection and the action use the same mode flag.
- The component manifest records focus exceptions. The validator checks their conditions, reports keyboard review items and flags simulated System theme choices.

### Upgrading from 3.4

- Replace the installed `powerapps-builder` folder with the one in `powerapps-builder.zip`. Regenerate screens and their component manifest together. Run strict validation and check the result in Studio.
- These component changes require no new App.Formulas or App.OnStart definitions for apps already using the current 3.4 theme.

## [3.4](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.4) - 2026-12-20

### Accessibility and keyboard navigation

- Focus borders now default to 1 px. Neutral filters use a muted color derived from each theme, while primary and destructive buttons use contrasting component colors. To apply this update to an existing v3.4 app, regenerate the screens and refresh App.Formulas. This styling change leaves App.OnStart unchanged.
- Generated screens now include accessible text and gallery labels, visible focus indicators for both themes and keyboard support for interactive controls.
- Compound buttons place decorative icons beneath one keyboard target. The original button keeps its bounds and action. Opaque fills use a separate background when needed.
- Compact toggles can retain an external caption with `external_label=True`.

### Responsive text and startup

- `pa_build.ellipsis` guards against negative lengths in Power Fx `Left` while a responsive layout is loading or resizing.
- `app_kit.sample_table` supports read-only demo tables in App.Formulas. Startup with shared loads omits the unused build marker.

### Validation and design review

- The validator reports accessibility, Power Fx, startup, modal, architecture and performance findings separately. It flags icon click forwarding and potentially negative text lengths.
- Review items highlight unused state, static collection candidates, repeated layouts and gallery complexity. Preserve visual fidelity and verify interactions in Studio before restructuring a screen. Local estimates do not reproduce the Studio score.

### Upgrading from 3.3

- Replace the installed `powerapps-builder` folder with the one in `powerapps-builder.zip`. Regenerate screens and install the matching App.Formulas and App.OnStart blocks together. Run OnStart and check the entry screen.
- Rerun App Checker and test keyboard navigation, focus, clicks on icons and responsive text in Studio Play.

## [3.3](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.3) - 2026-12-20

### New project interviews

- New designs and replicas each have nine starting questions. The builder asks for the app name first when missing, reuses answers already supplied and records decisions you delegate.
- Direct YAML follows the same discovery process. Revisions and defect screenshots keep the existing project context.

### Shared startup data

- Pass an ordered list of startup expressions to `pa_build.app_startup(..., loads=[...])`. The generator initializes shared collections once in App.OnStart and keeps the load out of the entry screen.
- Use `varLoading`, `varLoaded` and `varLoadFailed` to show progress, gate access and handle a failed load. Keep optional data on demand and use delegable queries for large sources.
- Strict validation flags repeated ClearCollect targets, unguarded sample resets and common OnVisible reads that can run before startup completes.

### Upgrading from 3.2

- Replace the installed `powerapps-builder` folder with the folder in `powerapps-builder.zip`. Existing app generators can adopt `loads` incrementally.
- When migrating an app, remove duplicate screen seeds, regenerate the screens and install the matching App.Formulas and App.OnStart blocks. Verify cold start, retry and navigation after edits in Studio Play.

## [3.2](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.2) - 2026-12-20

### Modal visibility and dismissal

- Use `app_kit.modal_mode("varTxMode", "Transferir", "Solicitar")` to generate an explicit visibility formula and one close action for Cancel, X and the backdrop.
- Strict validation now flags standard modal layers that are always visible, accept any nonempty text mode, or have missing or inconsistent dismissal actions. Regression tests cover two screens sharing the same mode.
- Verify each exit in Studio Play. Reopen the dialog, navigate away and back, and confirm the screen underneath accepts clicks. Static checks cannot verify runtime behavior.

### Upgrading from 3.1

- Replace the installed `powerapps-builder` folder with the folder in `powerapps-builder.zip`.
- Existing calls to `app_kit.layer` must supply a close action, including layers with transparent backdrops. For a Boolean flag, use `close="Set(varOpen, false)"`.

## [3.1](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.1) - 2026-12-20

### Renamed the skill to `powerapps-builder`

- Use `powerapps-builder` for complete canvas apps, individual screens, HTML previews, YAML validation and Power Fx reviews. The internal YAML tools remain bundled.
- Extract `powerapps-builder.zip` into your skills directory. Move the previous `powerapps-screen-builder` folder outside that directory to avoid duplicate entries.
- Replace `skills/powerapps-screen-builder/` with `skills/powerapps-builder/` in existing scripts. The paths inside the folder are unchanged.

## [3.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.0) - 2026-12-20

### One skill for design and technical work

- Install and invoke only `powerapps-screen-builder`. It now includes the YAML guide, Studio control catalog, component library, patterns and validation tools.
- Start a new build from a brief or reference image, choose HTML previews or request YAML directly. Existing YAML fixes, validation and Power Fx reviews skip design discovery and mockups.

### Upgrading from 2.x

- Move the standalone `powerapps-yaml` folder outside your skills directory and replace `powerapps-screen-builder` with the complete 3.0 folder.
- Update build script imports from `skills/powerapps-yaml/scripts` to `skills/powerapps-screen-builder/core/powerapps-yaml/scripts`. From the installed builder directory, run `python3 core/powerapps-yaml/scripts/validate.py --strict <file>`.

## [2.4](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v2.4) - 2026-12-20

This release covers all changes since [v2.0](https://github.com/Samir-MM/Power-Apps-Kit/compare/v2.0...v2.4).

### Added

- Build apps with the shared `app_kit.py` module. It provides light and dark themes, Lucide icons, layout helpers and adapters for the component library.
- Preview screen proposals in the offline HTML viewer. Use `build_mock.py` and `check_mock.py` to generate and check the mockups before building YAML.
- Show users the current app version and its release history with the new `WhatsNew` component.
- Run delegation checks with `validate.py --source sharepoint`, `--source dataverse` or `--source sql`. Use `--lists` to identify collections that will become remote lists. The `--sharepoint` alias still works.
- Detect unchecked writes, conflicting operations in `Concurrent`, gallery update loops and repeated data calls per row. The Power Fx guide now covers conflict handling, offline storage and delegation by data source.
- Catch malformed formulas and SVGs, unknown icon keys, clipped rows and missing space for focus rings or conditional borders. The validator also warns about lost bottom padding on scrolling screens.

### Changed

- **New app setup** now produces two files. Paste `.Formulas.txt` into `App.Formulas` for shared themes, icons and derived values, and `.OnStart.txt` into `App.OnStart` for mutable defaults. The setup guide provides separate copy actions, including in guide-only builds. Existing single-block installs can keep using `app_onstart`.
- Build screens from library components and start app layouts with a `Shell*` component. Whole-app validation now requires a component manifest and an explanation for custom controls.
- Number screens in flow order, with the setup guide first. Build numbers let the entry screen detect outdated theme and icon data.
- Delay text input updates to reduce repeated filtering. The build workflow now asks for list sizes to help choose between local collections and delegable queries.

### Fixed

- Correct row heights and spacing in time pickers, tables, mobile layouts and scrolling screens. Invisible click targets no longer draw focus rings over visible controls.
- Avoid false warnings for nested local data sources and record-only `Patch` calls. Correct variable scope checks and handling of quoted Power Fx literals.
- Check that both startup files match the guide’s copy actions and keep behavior formulas out of named definitions. Detect missing files even without a guide and ignore stale formula files in legacy builds.

## [2.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v2.0) - 2026-12-18

### Added

- Ship 198 Studio-tested components adapted from shadcn/ui, with theme tokens, standalone `.pa.yaml` exports and an offline browser in `components/shadcn/Catalogo.html`.
- Build screens from a reference image using design tokens, `shadcn.component()` and `pa_build`. Install the two skills side by side so the builder can load the YAML catalog and tools.
- Add strict offline validation for formula syntax, gallery template sizes, text heights and padded auto-layout containers.

### Breaking changes

Seven library components changed names. Update direct calls using the table below. The `Drawer` variant `center` and the `Toggle` variant `list` still resolve to the renamed components.

| Previous name | New name |
| --- | --- |
| `IconButton` | `ButtonIcon` |
| `ToggleGroup` | `TabsSegmented` |
| `ToggleList` | `SwitchList` |
| `DrawerCenter` | `DialogForm` |
| `ContextMenu` | `DropdownMenuRow` |
| `NestedDropdown` | `DropdownMenuNested` |
| `MultiSelect` | `ComboboxMultiple` |

## [1.0.1](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v1.0.1) - 2026-12-17

- Fix relative links in the screen builder’s `flow-a-build.md`, including the control catalog reference.

## [1.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v1.0) - 2026-12-17

- Introduce `powerapps-screen-builder` for creating and verifying canvas screens and `powerapps-yaml` for the control catalog, patterns and validation tools.

## Upgrading

- **Without Node.js** — Download the repository and copy the whole `skills/powerapps-builder` folder into `~/.claude/skills/` (Claude Code) or `~/.codex/skills/` (Codex).
- **Browser checks (optional)** — `python3 -m pip install playwright pillow` and `python3 -m playwright install chromium`.
- **Upgrading from 3.x** — Replace the whole `powerapps-builder` folder. `core/powerapps-yaml/scripts` is gone: build scripts add `core/powerapps-yaml` to `sys.path` and `import kit_paths` before `pa_build`, `app_kit`, `shadcn` or `icons`. Run the validator from `core/powerapps-yaml/validate/validate.py`.
- **Upgrading from 3.0 or earlier** — Move `powerapps-screen-builder` and any standalone `powerapps-yaml` outside the skills directory before installing the new folder. Update build scripts to use `skills/powerapps-builder/scripts` for mockups and `skills/powerapps-builder/core/powerapps-yaml` (then `import kit_paths`) for YAML. The [YAML guide](skills/powerapps-builder/core/powerapps-yaml/GUIDE.md), catalog, patterns and tools are bundled with the builder.
- **Upgrading a project** — `python3 core/powerapps-yaml/build/project_tree.py check /path/to/project/screens` lists what to move and where. Move `<app>.app.yaml` to `src/app.spec.yaml`, keep one app per folder and build again.
