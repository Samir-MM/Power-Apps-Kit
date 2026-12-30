# UX principles

The single source for how a generated app should feel and behave. Apply these rules to the A/B comparison and to the YAML. `GUIDE.md` lists them by name only. Sources: rules confirmed in Studio and the product-UI criteria of the impeccable and frontend-design skills, kept only where they fit Power Apps.

## The goal

Every app is functional, useful and professional, with a premium finish: calm surfaces, a steady spacing rhythm and an order any user understands at first sight. Each screen answers one question: what is this, what can I do here, and what happens next. When a rule below is unclear, choose the option that makes the screen easier to read for someone who has never seen it.

- **Spacing rhythm:** use one scale, 4, 8, 12, 16, 20, 24, 32, 48 px. Inside a group the spaces are small (8 to 12), between fields 20, between groups 32, between page sections 24 to 32. Never a value outside the scale.
- **Reading order:** top to bottom, the value of the screen first (what the user came for), then the details, then the actions that change data. Primary action top right of the page or at the end of a form.
- **Premium means restraint:** few colors, one accent, aligned edges, generous space, real content. It never means more decoration.

## 1. Familiar beats clever

A business app is a tool the user should trust at first sight.

- Use standard patterns: sidebar plus top bar, breadcrumbs, tabs, tables, cards, standard inputs. Never invent a control for flavor.
- The test: someone who uses apps like this one knows where everything is before noticing the look.
- The welcome is a door, not a menu: greeting, role and one button. The navigation lives inside, on every screen, and always shows how to reach each section the role may open, users included.
- Brand shows in details (accent color, logo, one signature element such as the welcome hero), never in the controls or the navigation model.

## 2. One pattern per job

The same kind of thing looks and behaves the same on every screen. If "save" looks different in two places, one is wrong.

- **Form section:** a card with a header (title and description only), the fields, and a footer bar with the actions on the right. Never a submit button inside the field grid in one form and in a footer in another.
- **Long form:** split it into titled groups (16 px title, optional one-line hint) separated by space and a 1 px rule, never by stacked card headers. Fields sit in at most two columns with 20 px between rows and 24 px between columns, one column on phones. Field labels use `Text.Label`, smaller than group titles, so the hierarchy reads. Keep labels short enough for one line; let the group title carry the context ("Before and after" → "Hours per month" under each side). Pair fields that belong together (description of the old process with its hours). A calculated value is plain text, not a gray input.
- **Choosing a person:** never a free text box. The field shows the chosen person (avatar, name, email) with a "Change" action, and opens a picker dialog over the app's users: a search box (name, email, area), one row per person, the current one checked, a message when nobody matches, Esc and Cancel to close. In Power Apps: a button-like container that shows a dialog layer with a `Gallery` of the users list filtered by the search text. The same field and picker serve every place that asks for a person.
- **Permissions by screen or feature:** a matrix, items as rows (name and a one-line purpose) and roles as narrow centered columns, with a check or a dash in each cell. Choosing a cell sets the minimum role, since each role includes the one before. Lock the rows that would lock the admin out (user management) and say why. Not a dropdown per row with colored role badges repeated beside it.
- **Settings that change a preview** (a switch, a filter) sit on that preview, not in a form header.
- **One look per control role:** a picker with its logo, date, people picker, delete icon, empty state, badge per status. Reuse it everywhere.
- **Same verb through the flow:** the button "Add contact" produces the toast "Contact added". A button names its action ("Save changes", "Create order"), never "Submit" or "OK".

## 2b. Show it when it is needed

Keep the user's mind on the task: what is not needed right now stays out of sight until the user asks for it (progressive disclosure).

- Row actions (edit, delete, open) appear only on the row the user clicks, never repeated on every row. A Power Apps gallery cannot detect hover, so the pattern is click: `Visible = ThisItem.IsSelected` on the action icons, with the selected row tinted. A one-line hint under the table title says how it works ("Click a row to edit or remove it").
- Secondary options sit behind one control (a menu, an "Advanced" section, a tab) instead of filling the screen.
- Never hide the main action of a screen, the only way to do something, or information the user needs to decide.

## 3. Nothing looks clickable without doing something

- Every chevron, icon or row that looks interactive works. If it does nothing, remove it.
- The brand block (logo, app title, subtitle) in a top bar, nav bar or sidebar is visual only: no button, hover, chevron or keyboard stop over it. Make it act (a workspace switcher, a link home) only when the user asks, and mark that button with `pa_build.brand_action(node, reason)`; `validate.py` fails any other action there (Studio 2026-12-21).
- The user row at the bottom of the sidebar opens the `UserMenu`: avatar, name and email, the theme choice (Light, Dark) and "Exit app" at least.
- On phones, and on a computer with the sidebar hidden, a menu button brings it back. It is the first thing of the bar, at the left, where the menu opens: `[menu button, title]`, never after a title that takes the free width (user review, 2026-12-29). `validate.py` fails it at the right.
- Every create or edit action has a working form, even with a single field: the user must be able to try it in the demo. Create adds the record to the list; edit opens the same form filled with the record, titled "Edit …", with Cancel and Save changes, and Cancel leaves the record as it was. One form serves both: the form above a list adds, and the row's pencil loads that row into it. Required fields show their error in place and keep the form open.

## 4. Forgive mistakes; destructive actions are red

- Every destructive action (delete, remove, revoke access, discard changes) opens an `AlertDialog` first. The body names the item and what is lost ("Deletes **Order 1042** with its 3 lines. Files in SharePoint stay"). **Cancel** has the focus. The `Remove` or `Patch` runs only from the red confirm button. The scrim, Esc and Cancel close it without changes.
- Destructive controls are red at rest, with the `danger` token: delete icons in rows (not only on hover), "Delete …" buttons, the confirm button and menu items such as "Exit app".
- A "Delete …" button beside other actions is a red outline, placed apart on the left of the footer, and shown only to the role allowed to use it.
- Exit the app with `Exit()` only. It closes the app and returns to the app list; the Microsoft session stays open. Never `Exit(true)`: it signs the user out of Microsoft on that device (Teams, Outlook and the rest). `validate/validate.py` rejects it. Microsoft sign-in precedes the app. The [welcome screen](design-system.md#new-app-entry-flow) can be revisited to show the current account. Returning there does not sign anyone out.

## 5. Color and contrast

- Every text passes WCAG 2.2 AA against what is actually behind it: 4.5:1 for normal text, 3:1 for large text (24 px, or 18.66 px bold), icons and control borders. Muted text on gray surfaces and copy over gradients or images are where it fails most; put a scrim under text on an image.
- A brand color that fails with white text (a bright green such as `#22C55E` gives 2.3:1) is an accent only: bars, dots, selected tint. Fills with text use a darker shade of the same hue (`#00843A`, 4.8:1). Keep both in the tokens.
- The accent marks primary actions, the current selection and states. It is not decoration.
- State colors keep one meaning across the app and both themes: success, warning, info, danger.
- Every app has Light and Dark sets with the same keys (`references/design-system.md`). Both pass the contrast check.

## 6. Type and numbers

- One sans family carries headings, labels, body and data. Steps of about 1.125 to 1.2 between sizes.
- Numbers use the UI font with tabular figures. Never a monospace font as decoration for "data".
- Sentence case. Capitals only for the 12 px name of a group in a sidebar, a details column or a strip of figures; no small label above every heading, no 01/02/03 numbering unless the content is a real sequence.
- Show amounts in the positive direction of the message: "12 h saved / month", not "−12 h".
- Text never gets cut: short placeholders ("Search orders", with the full hint in the accessible label), columns sized to their content, titles that wrap instead of ending in "…" when there is room.

## 7. Layout and space

- Use the space the screen gives. Diagrams and charts are drawn at the measured size of their box: they fill the width and the remaining height. On phones they stack (steps one under another) or scroll sideways only when the content needs a minimum width.
- No container inside a container. A card never holds other bordered boxes: split its parts with a rule (a 1 px divider) or with space. Diagram steps inside a card are columns separated by divider lines, not boxes holding boxes.
- Label-and-value data (owner, dates, hours) reads as fields: a small muted label over the value, laid out in a grid with space between, not a bordered table. Use a table or list only for repeated rows such as contacts.
- Show each figure once. When a comparison already holds the figures, its result goes beside it, not in a separate KPI row.
- Group related things tightly and separate groups generously. More space above a heading than below it.
- On phones, KPI rows stack and tables hide secondary columns before the main column shrinks.
- A selected row or nav item is shown with a tint (gray in a sidebar) and colored or ink text, or a full border, never a bar on one side of a rounded box.
- A card in a list holds what helps choose it and one quick action (a ghost link with an external icon, neutral hover). Figures and history live in the record's detail, where the same action is the primary button.
- A timeline bar shows what it is: phase name and duration beside the row, the date range next to the bar, and a tooltip with all three. A flow diagram draws each step as a column separated by divider lines, with its name on top and a round chevron chip on the divider. The same diagram is drawn for every box it appears in (detail and edit preview): when a column is narrow the node puts its icon on top and grows in height so its title and description are never cut.
- A detail summary reads in one column, top to bottom: what matters most about the record first, full width, then the description with its fields, then repeated rows. Side-by-side blocks of different heights leave the eye with nowhere to go; use them only for true pairs (before and after).
- Text with a few fields (a description) needs no container: a heading, the text and the fields on the page surface. Reserve a container for repeated rows or a block that groups several columns.
- A "what's new" or version-history button sits in the screen's top-right corner. Its popover opens downward along the right edge and grows only up to the available screen height. Build it from the library component `WhatsNew` (button and list of versions), with `versions=` bound to the app's ordered collection; the list ends at the last version, with no empty space below it.

## 8. Every state is designed

- Each control has default, hover, focus, pressed and disabled states. Keyboard focus is always visible.
- Lists have an empty state that invites the next action ("No contacts yet. Add the owner first"), not "Nothing here". It has the drawing of its case (`app_kit.illustration`) and takes the place of the whole list and its detail; when a search or a filter hides everything, a button clears both.
- A required field marks itself, and a failed save says what is wrong and how to fix it, next to the field ("Write the order name"). Errors do not apologize and are never vague.
- Data a record does not have yet shows a neutral value (0 h, "Not assigned"), never a broken number (NaN, a negative percentage).

## 9. Content

- Use the user's words for records and fields, not the list or column names.
- Do not add fields nobody asked for. If every record shares a value or none has it, drop the field.
- A create form asks only for the essentials (name, status, owner, description) and then opens the record so the rest is completed in place.
- Do not show the same figure twice on one screen.
- Each app keeps its own version history inside itself.

## 10. Motion and modals

- Motion tells something the still screen does not: it loads, it was saved, a chart changed. It runs once, under a second, and the screen is complete without it. No decorative entrance animations. What Power Apps can move, and how sure that is: `motion.md`.
- **Results are told with a toast, never with `Notify`:** saved, deleted, copied or failed. It opens at the bottom right over any dialog, the newest below, three at most. It closes by itself after 5 seconds; an error stays until the person closes it. A field to fill in is told under the field, not in a toast.
- A modal is for a confirmation, a short record or a focused task.
- **Short record, modal by default:** a record of up to 14 fields (two of them long at most) is created and edited in a modal over its list. It is also read in a modal when it has no related rows. On its own screen it leaves most of the space empty and loses the place in the list.
- **A screen of its own** when the user asks for it, or when the content needs it: related tables, tabs, steps, charts, files or more than 14 fields.
- In the modal, short fields go in two columns (one on a phone). It is at most 640 px wide and 640 px tall on a computer: what does not fit scrolls, and only the fields scroll; the title and the buttons stay.
- **Tools of a list go together:** search, sort and filters 8 px apart at the right edge. A wide gap between the search and the filters reads as a mistake.

## 11. Patterns that make an app look generated

Avoid them unless the user asks for them:

- every section as identical rounded cards with the same soft shadow;
- a big number with a small label and a gradient accent as the default for every metric;
- gradient text, glass effects without a purpose, colored glows around boxes;
- a bar down one side of a rounded box;
- emoji or text glyphs instead of real icons; one icon set, one stroke width;
- middle dots joining every meta string, arrows appended to every button.

## 12. Professional finish

An app can work, pass the validator and still look like a toy. Measured against commercial products, this is what separates them:

- **Density.** Table rows of one line are 44 to 48 px, chips 24 to 26 px, toolbar controls 36 px, form fields and nav items 40 px. Rows of 52 px or more are for two lines of text.
- **Weight.** Data is regular. Semibold is for the page title, section titles, figures and the main button; one column per table at most.
- **Neutral color.** Text is near black without a tint, surfaces are white and one cool gray. The selected item of a sidebar is gray with ink text; `app_kit.nav_item`, in the top bar and its menu, keeps its tint. The brand color appears on the main button, the open tab and chosen options, nothing else.
- **Lines, not boxes.** The main table of a screen runs from edge to edge under a header bar and a toolbar, each closed by a 1 px line, with hairlines between columns. A details column sits on the page without a card. Never page padding + card + table.
- **Data with a shape.** Email and phone in an outlined chip, type in a gray chip with its icon, state in a soft pill with a brighter dot, an organization with its mark. Plain text for the rest.
- **Real tools.** Columns sort from their header, rows can be ticked and get an action, filters carry an icon and no box, two views of the same data share a segmented control. Each one works; leave out what would not.
- **Floating panels.** A side panel sits 12 px inside the window with rounded corners. Its head has an icon tile, the title and the close button. The record's fields are cells of one card, its history is colored discs joined by a line.
- **Alignment.** Texts, chips and icons of a row share one center line. Heads of the sidebar and of the page end at the same height.

A dense table costs controls: draw choices, tabs, tiles and figures once in a gallery over `Table(...)`, share one panel between modes of a screen, and put the icon and button of a row action straight in the row, without a container.

## 13. Check before handing over

For YAML iterations, run the strict Canvas validator and the project's YAML tests. Keep the design directory and mock sources unchanged unless explicitly requested.

Only when delivering an A/B comparison, run `python3 ../../scripts/check_mock.py <workspace-root>/screens/<app>/design/variations.html`. For both variants and every width it reports sideways overflow, WCAG contrast failures and console errors. Then look at the screenshots yourself: a clean run does not replace judgment.
