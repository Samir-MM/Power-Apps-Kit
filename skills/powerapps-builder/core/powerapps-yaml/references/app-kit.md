# App kit

`library/components/app_kit.py` holds the building blocks every app shares: the theme structure, the Lucide icons, the layout primitives and one adapter per library component. Each piece carries a fix Studio taught. Import it; never copy it into an app or rewrite it.

```python
import sys
sys.path.insert(0, "<skill-root>/core/powerapps-yaml")
import kit_paths  # puts build/, validate/ and library/ on sys.path
import pa_build as pb
from app_kit import *                       # T, P, V, H, child, fit, button, field, dialog_card, ...
from app_kit import LIGHT_PALETTE, DARK_PALETTE, LIGHT_HEX, DARK_HEX, ICONS, theme_mode, seed

LIGHT = theme_mode(dict(LIGHT_PALETTE, primary="#0055A4", primaryHover="#00448A", primaryText="#00448A"))
DARK = theme_mode(dict(DARK_PALETTE, primary="#0055A4", primaryText="#7FB2E5"))
init = pb.app_startup(LIGHT, DARK, ICONS, LIGHT_HEX, DARK_HEX)
```

Text parameters of the adapters (`label`, `hint`, `tip`, `confirm_label`) are the inside of a quoted text: double every `"` first (`text.replace('"', '""')`), or the formula breaks.

An app's own file (`src/app/kit.py`) keeps only what belongs to that app: its palette overrides, extra icons, logos, roles, states, sample data and the guarded load.

## Theme

`theme_mode(palette, *, radii=(6, 8, 12), font="Segoe UI", canvas=None)` returns one mode of `varTheme`. `radii` are the S, M and L corners, `font` is a Power Apps font name and `canvas` is the `#RRGGBB` page color behind the surfaces (`Color.Background`; the surface color when omitted). Pass the same radii and font to both modes. Light and Dark share the keys the adapters read:

| Key | Use |
|---|---|
| `Text.<Style>` (`Display`, `Title`, `Kpi`, `Heading`, `Subheading`, `Label`, `Body`, `Secondary`, `Muted`, `Field`, `Caption`, `Button`) | Size, weight and color of a text role |
| `Color.Surface`, `Soft`, `Subtle`, `Border`, `Ink`, `Muted`, `Primary.*`, `Danger.*`, `Success.*`, `Warning.*`, `Info.*` | Fills, borders and text |
| `Color.Hover`, `Pressed`, `DangerHover`, `DangerPressed`, `RowHover`, `RowSel` | Translucent tints: a ghost button never hides the icon under it |
| `Field.Fill`, `Text`, `Border` | Dropdowns and date pickers (their open list is always white) |
| `Hex.*` | Quoted colors for SVG drawings |
| `Radius.S/M/L` | 6, 8 and 12 by default. Every adapter reads them; only pills and circles (radius = half the size) are numeric |

Register the theme (`pb.app_startup`) before building any control: `nav_item`, `themed_glyph`, `return_button` and `alert_dialog` read the registered Light and Dark colors at build time, because an SVG and a translucent tint need them as literals.

Start from `LIGHT_PALETTE` and `DARK_PALETTE` and override only the brand keys. Check every pair for WCAG 2.2 AA (`references/ux-principles.md`).

## Icons

`ICONS` maps a name to `(svg, palette color)`; one icon in two colors is two entries (`Edit`, `EditOn`). Add icons from the library with `lucide_icon("lucide-name")` (`python3 library/icons/icons.py search <word>` finds the name); `LUCIDE["Key"]` keeps the kit's short keys. Never pass a hand-drawn path to `lucide()`: `validate.py` errors on any icon that is not a library icon. Every `varIcons.Key` a control reads must be in the set: `validate.py` errors otherwise.

## Layout primitives

`header_row(name, cells, h=38, pad_left=16)` is the header of a table: `cells` are `(label name, text, width formula)`, and `None` as the width takes an equal share of the rest. Never place the headers with `X: =Parent.Width * 0.82`: Studio turned that formula into the number `1125.86` while pasting, which is an error where decimals use a comma (2026-12-22). `validate.py` warns about it.

- `T` one-line text, `P` wrapping text (literal size, so `AutoHeight` measures it), `TX` positioned text in galleries.
- `V`, `H` auto-layout stacks. `H` (and `pb.auto` in a horizontal row with `align="Center"`) also centers each child container that has a Height and no alignment of its own: Studio stretches it to the row height otherwise. A direction given as a formula is not covered: set `AlignInContainer` on those children; `child(n, fp, align, w, h)` makes a node an auto-layout child.
- `fit(c, cap)` sets a vertical stack's height from its visible children; never guess a fixed height.
- `rule`, `spacer`, `img`, `icon`, `card_props`.

## Adapters

Each one builds the library component, renames it to the app's names (`lib`) and binds only text, data, action, size and theme.

| Adapter | Library component | Fix it carries |
|---|---|---|
| `button(name, label, action, kind)` | `Button` (kind: primary, outline, ghost, link, danger, dangerOutline, dangerGhost) | Red variants for destructive actions |
| `icon_button` | `ButtonWithIcon` | Icon beside the text, `right=True` puts it after |
| `icon_only` | `ButtonIcon` | A ghost button goes over its icon with a translucent hover, so the icon stays visible and the whole button takes the click |
| `text_input`, `dropdown`, `date_input`, `toggle`, `search_box` | `Input`/`Textarea`, `Select`, `DatePicker`, `Switch`, `SearchInput` | Stretch to the column; search icon inside; `Switch` keeps 54 × 32 with external_label=True, otherwise reserves state text |
| `field(name, label, control)` | label over a control | No own alignment: it stretches with its siblings and keeps 2 px for the border |
| `tab_bar` | ghost `Button` per tab | 2 px selection underline, TabIndex 0, no rectangular frame. The open tab says so in its Tooltip and for screen readers; change the words with `open_text`. Check focus in Play |
| `badge` | `Badge`/`Status` | Width from the text |
| `avatar(name, name_fx, size, text, color_fx)`, `avatar_palette()`, `random_avatar_color(current)` | initials chip (custom: `ModernAvatar` shows photos) | Initials in the person's stored `Color`, readable in both themes; a stable color from the name when the record has none. The palette has 24 colors whose pastel tints differ by eye; a stored color of an earlier palette keeps working. Never a profile photo |
| `overlay` | `table_target` | Whole row or card clickable, visible keyboard focus |
| `layer`, `dialog_card`, `dialog_head`, `close_button` | modal layer and card | Height from content, capped at the screen; scroll only when needed |
| `modal_mode(variable, *modes)` | explicit text modes | Returns `(visible, close)` without leading equals signs. Supply `layer(name, visible, kids, close=close)`, `dialog_head(..., close)` and the Cancel button with that same action. Both dark and transparent backdrops require an explicit action. |
| `alert_dialog` | `AlertDialog` | Confirmation before every destructive action. The red button uses the light `Danger.Hover` in both modes, dark enough for its white label |
| `theme_choice(name, labels)` | `ButtonWithIcon` per mode | One mode variable drives the active pill and its action |
| `profile_trigger(compact, *, role_fx="varRole", color_fx=None)`, `profile_menu(exit_action, *, sidebar, gutter, color_fx=None)` | avatar row, `overlay`, `layer` | `role_fx` is the formula of the role text: map the stored key to its label here. `color_fx` is the person's stored color (`"myAccount.Color"`); without it both read `PROFILE_COLOR` |
| `form_actions(cancel_text, cancel, save_text, save)` | `Button`, `ButtonWithIcon` | `save_text` is literal text or a formula that starts with `=`; the button fits the longest quoted text in it (208 px when it quotes none) |
| `nav_item(name, symbol, label, action, active, width, compact)` | `ButtonWithIcon`, `ButtonIcon` | Translucent tints of `Primary.Base`; the selected label and glyph use `Primary.Text`, 18% darker in light mode to stay above 4.5:1 |
| `return_button`, `themed_glyph(node, svg, tone)` | `ButtonWithIcon` | Glyph in the theme's own colors for both modes |
| `release_history(count)` | `WhatsNew` | Auto-layout rows bound to `latestVersions` |

Adapters return a node without auto-layout placement. Inside an `AutoLayout` parent wrap it with `child(node, fp, align)`; a row that holds bordered buttons gets 2 px of padding (`pad=(2, 2, 2, 2)`) and its height includes it. `validate.py` warns on both.

`UI(component, instance)` and `lib(component, name)` build any other library component in the app's theme. Outside the kit, `shadcn.component(theme=...)` accepts `radius` and `panelRadius` as a nonnegative integer or a formula such as `"varTheme.Radius.M"`.

A new adapter goes here, not in an app: build it from the library component, add a test for it, and add its row to this table.

## Panels

Pieces that open over a page. Texts, variables, collections and actions are arguments; add the icons they read with `ICONS.update(PANEL_ICONS)` before `pb.app_startup`. In the examples `visible, close = modal_mode("varPanel", "<mode>")`, and `path` names every container from the screen down to the trigger.

- `split_button(name, label, action, tip, more, w)`: main action joined to a chevron that opens its variants; only the outer corners are rounded, and a phone keeps the main action alone.
  `split_button("New", "New order", 'Set(varPanel, "new")', "Choose the kind", 'Set(varPanel, "kinds")', 128)`
- `anchored(card, path, w)`: places a floating card under the last container of `path`, aligned to its right edge and kept inside the screen.
  `layer("Help", visible, [anchored(card, ["conMain", "conTop", "conHelp"], 320)], False, close)`
- `action_menu(name, visible, close, title, rows, action, path)`: popover with the variants of a split button; `action` reads `ThisItem.Value` and closes or replaces the menu.
  `action_menu("Kind", visible, close, "New order of kind", [("Retail", "Users"), ("Web", "Mail")], 'Set(varKind, ThisItem.Value); Set(varPanel, "new")', ["conMain", "conTop", "conNewSplit"])`
- `record_stepper(name, rows, current, previous_tip, next_tip, of)`: chevron up, chevron down and "1 of 16", disabled at the ends; `rows` is sorted by `id_column`, the highest first unless `descending=False`. With `as_shown=True` it keeps the order of `rows`: give it the table already sorted, as the list shows it.
  `H("conSteps", record_stepper("Order", "ordersView", "varOrderId", "Previous order", "Next order", "of"), 8, h=44, pad=(2, 2, 2, 2))`
- `drawer(name, visible, close, key, title, bodies, footer, footer_visible, w, head, close_tip=...)`: floating side panel with a scrolling body per mode and an optional fixed footer; `head` replaces the default one.
  `drawer("Order", visible, close, "File", "Order", {None: fields}, form_actions("Cancel", close, "Save", save), close_tip="Close")`
- `date_filter(name, value, month, days, visible, open_, close, path, ...)`: button that shows the chosen day plus its month popover, with a dot on the days with records, counted once per month into `days`. `texts` takes the keys of `DATE_TEXTS`; the weeks start on Monday and the months end in the current one; for due dates, `years_ahead=1` or more also offers the years to come.
  `button, popover = date_filter("When", "varDay", "varMonth", "colDays", visible, 'Set(varPanel, "date")', close, ["conMain", "conTop", "conWhen"], rows="colOrders", column="Created", months=MONTHS, weekdays="LMXJVSD", language="es-ES", texts=texts)`

## Words over a picture

`hero_copy(title, body, stats, wide=, show_stats=)` writes the words of an entry screen over its picture: one pill per figure, the title (34 px, 26 on a phone) and the explanation, all on the same left edge and as tall as their content. Put it last in a vertical stack that covers the picture, after a `spacer`, so it stays at the bottom without a fixed height: `V("conHeroLayer", [brand, spacer("conHeroGap"), hero_copy(...)], 16, ...)`. `stats` are formulas; one that gives an empty text hides its pill. `validate.py` warns about a pill much wider than its centered text.

## Room inside a button

A dense screen keeps its buttons comfortable: 36 px high, at least 20 px of air on each side of the label and 6 px between the icon and the text. `button` and `icon_button` measure a literal label with the real letter widths of Segoe UI Semibold (`build/label_width.py`), center it and widen a button that is too narrow; `w` is a minimum. A label that is a formula keeps the `w` you give, so give it the width of its longest text. The validator warns under 16 px, and about a button that is not 36 to 44 px high. All these sizes live in `build/sizes.py`.

## Empty states

`illustration(name, case)` is the drawing of a list, a page or a panel without content, in the colors of the open mode. The title and the hint beside it say the same, so it has no accessible label.

| Case | When |
|---|---|
| `search` | The search or the filters leave nothing. Add a button that clears both. |
| `first` | There are no records yet. Add the button that creates the first one. |
| `done` | Nothing is pending. |
| `error` | The data did not load. |
| `locked` | The person has no permission. |

`(condition, case, other case)` chooses between two, for example `("IsEmpty(colOrders)", "first", "search")`. Its colors come from `varTheme.Hex`, which `theme_mode` writes. In a template, `tpl_base.empty_state(visible, title, hint, art=..., action=...)` builds the whole card.

## Toasts

`Notify` draws the gray bar of Power Apps at the top, outside the theme. An app tells its results with its own toasts; only App.OnStart, which runs before any screen, keeps `Notify`.

- `toast(kind, title, detail='""')` is the action. `kind` is `success`, `info`, `warning` or `error`; `title` and `detail` are formulas without `=`. It calls `MostrarAviso("success", title, detail)`, a function that `write_app` adds to App.Formulas when a screen uses it, so the app needs `app_startup`. It returns `true`. After a data function: `f"If({write}, {toast('success', '\"Cambios guardados\"')}, {toast('error', '\"No se pudo guardar\"', 'varErrorDatos')})"`.
- `*toast_layer()` goes last in the controls of **every** screen: a toast raised before `Navigate` is read on the next one. It takes 10 controls. The card is 356 px wide (`TOAST_WIDTH`): keep the title under 34 characters and the detail under 40. The newest is at the bottom, three at most, 5 seconds each; an error stays until it is closed.
- The icons are in `ICONS` (`TOAST_ICONS`). `TOAST_STATE` is a startup step that creates the empty collection: add it to `loads` when a screen shows the layer and no action of the app raises a toast. The templates already do all this.
- The copy buttons of library components taken with `lib()` already answer with a toast. Any other `Notify` of the library stands for an action you must write.
- `validate.py` warns about `Notify` in the screens of an app, a toast raised where the screen or the one it navigates to does not show it, a layer wider than 400 px, a layer without its timer and a layer with something drawn over it.

### Move an existing app to toasts

1. In the function that builds every screen, add `*toast_layer()` as the **last** child of the screen, after the dialogs and panels.
2. Replace each `Notify(text, NotificationType.X)` with `toast("x", title, detail)`. The title says what happened ("Pedido creado"); the detail says to whom, or what to do next ("Revisa los datos e inténtalo de nuevo."). An error under a field stays under the field.
3. Copy both files again in Studio: `App.Formulas` has the new icons.
4. If a screen passes 300 controls, look here first, without touching the design: one dialog for every question that never coincides (delete and discard: `If` chooses the title, the text and the action), one sidebar per screen instead of a second copy for the phone, and `SpaceBetween` instead of empty spacers. After removing a control, build and validate again: heights that added it up still name it, and the validator says which.

## Data functions

The screens never name a list. They read a collection (`colEquipos`) and write through functions of App.Formulas, so connecting real data changes one section of one file and no screen. `tpl_source.Table` writes them, and the templates and specs already use them:

| Function | What it does |
|---|---|
| `CargarEquipos()` | Fills `colEquipos` from the list, one line per column. |
| `ActualizarEquipos()` | Reads the list again when 2 minutes went by since the last time. The list screen runs it on entry. |
| `GuardarEquipo(idRegistro, codigo, ...)` | Creates the row when `idRegistro` is blank, or updates it. Writes to the list first and to the collection only when the list accepted it. |
| `CambiarAccesoUsuario(idRegistro, activo)`, `CambiarRolPantalla(idRegistro, rolMinimo)` | Change one column. |
| `EliminarEquipo(idRegistro)` | Deletes the row, and takes it off the screens only when the list no longer has it. |

- Each one returns `true` or `false`. After `false`, `varErrorDatos` has the message of the list: show it as the detail of the error toast.
- OnStart reads a list only for the people who use it: `If(RolPermite("Pedidos", "Lector"), CargarPedidos(), true)`. In a spec it comes out of `access`; in Python, `seed_records(orders, rows).only(("Pedidos", "Lector"))` (`templates.md`, Access matrix). It saves loads and keeps rows out of the browser of who cannot open them; the permissions of the list are still what protects the data.
- `filasMaximas` in App.Formulas is the data row limit of the app (500). A list that reaches it shows a warning on entry, because the rest is missing without an error. Who raises the limit in Studio writes the same number there.
- In the sample app a collection with the name of the list (`Equipos`) stands in for it. One block of App.OnStart, `DATOS DE EJEMPLO`, fills it.
- **To connect the sample app**, the maker follows the second card of the setup screen, also at the top of App.Formulas: delete that block, add the lists, write their names in the functions of each `LISTA:` block when they are others, delete the lines marked as only for the sample data, add themselves to `Usuarios` as Admin, reopen the app, and leave `Usuarios` and `Pantallas` read-only in SharePoint for everyone but the administrators. A column of another name or type is changed in `Cargar...` (`Rol: fila.Rol.Value`) and in the `Patch` of `Guardar...` (`Rol: {Value: rol}`).
- For a table without a template: `table = tpl_source.Table("colPiezas", tpl_source.Source("Piezas", sample=True), (("Nombre", "text"), ("Activo", "bool")), "Pieza")`, `loads=[tpl_source.Load(table, app_kit.seed("Piezas", rows))]`, and in the screens `table.save("varPiezaId", {"Nombre": "txtName.Text", "Activo": "tglActive.Value"})` and `table.remove("varPiezaId")`.
- An app that is older than this pattern is converted, not connected button by button: one `Table` per list, `Load(table, seed("Piezas", rows))` in place of `seed("colPiezas", rows)`, and `table.save`, `table.change` or `table.remove` in place of each `Patch`, `Collect` or `Remove`. A list that is only read takes `saves=False, removes=False`; a delete that takes related rows with it is one more function of a subclass. The screens with changed buttons are pasted again together with App.Formulas and App.OnStart.
- `validate.py` reports a call to a function that does not exist or with another number of values, a screen that writes a collection that has its own functions, and an App.OnStart that fills a `col...` with rows, with the buttons that write it.
- [Docs] Functions with actions such as `Set` and `Collect` are generally available. Microsoft does not say whether they accept `Patch` and `Remove` on a list: pending in Studio.

## Data

Use `theme_choice(name="Um", labels=("Claro", "Oscuro"))` for a theme menu. Use `inset_target(button, gutter=14)` on a full-size picker hit target to leave 2 px around its focus border plus room for the scrollbar. Align the selected background to the same width. Use gutter=0 on profile buttons. For row cards with their own margin, `row_gutter(gallery, row)` returns the space to leave at the right, wider only while the list scrolls.

Use `expanded_gallery(gallery)` for non-scrolling KPI grids and `expanded_gallery(gallery, child_actions=True)` for fully expanded grids with reachable row buttons. Review any focus_role in the component manifest. Underlined tabs and compact switches keep keyboard stops but omit the rectangular frame, which may trigger Studio accessibility findings.

Use `sample_table(rows)` for immutable sample data in App.Formulas. Color.Focus blends 80% muted text with 20% surface in each mode. Override it with the focus palette key. Keep the 1 px ring visible against the component and surrounding surface. `seed(col, rows)` writes the `ClearCollect` of one sample collection (every row gets an `ID`); `_fx` turns JSON values into Power Fx (dates, lists). Seed the list and not the collection: `pa_build.app_startup(..., loads=[tpl_source.Load(orders_table, seed("Pedidos", orders)), ...])` writes the sample block and the load of App.OnStart and the functions of App.Formulas (Data functions, above), so the pasted app works with no list connected.

## List filters

Use `search_toolbar(search, actions)` in the flexible trailing column. Keep the count first. Use `filter_panel(key, title, controls, apply, clear, visible, close, large_panel="modal", ancestors=...)` for each trigger, passing container names from the screen down to its parent. The default chain is Page → Tools → SearchRow → Actions. A period with year, month and week uses a shared year/month row. Use a common mode variable and separate reset actions for each group. Preserve the other group and the search term when applying or clearing.

Use `MONTHS` for Spanish labels, `month_name("varFilter.Mes")` for the default and summary and `month_code("drpMes.Selected.Value")` for the reverse mapping to text identifiers 1–12. Hide the empty choice in the applied summary. Keep source-specific date comparisons in the app.

Count individual editable inputs per menu, including inputs nested inside rows. Each dropdown counts once regardless of its options. Labels, action buttons and statically hidden fields do not count. Conditional fields count toward the maximum. Five inputs still use a popover. Starting at six, use a scrolling drawer if the app uses drawers for comparable forms, otherwise a scrolling modal. Set the pattern once at app level and pass it to each call. The legacy `filter_popover` entry point also enforces this threshold.

For portable validation use layer names ending in `PeriodPopup`, `FiltersModal` or `FiltersDrawer` and corresponding trigger and card names. The validator checks the field count per panel and compares large panels to a single clear form convention. In a mixed or standalone file it allows either large presentation. Verify the nearest comparable flow in Studio.

## Navigation and focus

- **Top bar and sidebar.** `nav_item` destinations are flat: a rounded primary tint, a little stronger than hover, marks the open one, with its icon and label in the same color and no underline. A bar shows the destinations the person may open; they are never entries of the welcome. The screen templates take them as `nav`.
- **Profile.** Every shell shares `profile_trigger` and `profile_menu`, with the double chevron also on phones. Exit goes to the welcome, through the unsaved-changes guard on a form.
- **Tools of a list.** Count on the left; search, period and filters at the right edge with 6 to 12 px between them, aligned with the title action. The templates use `tpl_base.search_field`. Keep its `AlignInContainer` constant: with a formula, Studio cut the field. Stack on phones. In an auto-layout row give the search and its input a fixed width (280 px) while the row is horizontal, with `LayoutMinWidth: =0`: with a minimum and a `Parent.Width` formula Studio drew the input at the minimum, cut its left border and left a gap before the filters.
- **Forms.** `form_actions` for a short Cancel and Save at the end; full width only when intended. `return_button` goes back to a list and is secondary next to a primary action; Cancel belongs to the form.
- **Queues.** Cap the height to the space left in the window and scroll inside. Try 20 rows, one and none.
- **Compound buttons.** One transparent `Classic/Button` on top of decorative images. Never `Select(button)` from an icon, nor a second keyboard stop. `vector_button` keeps an opaque fill under the image.
- **Focus ring.** `Color.Focus` for neutral controls, the danger palette for destructive ones, a contrasting color on filled ones. Only three controls drop the rectangular ring: `tab_bar`, `toggle(external_label=True)` and `expanded_gallery` (read-only rows that all fit, or rows with buttons, where Tab moves through the buttons). Any other gallery gets the ring, because Studio frames the whole gallery after a click between its rows. Test those with Tab, and use an inset ring when focus is hard to follow.
- **Tables.** Tinted selected row, the row target behind its actions, named tooltips, a confirmation before deactivating, and the person's own account protected.
