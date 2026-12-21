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

An app's own file (`src/app/kit.py`) keeps only what belongs to that app: its palette overrides, extra icons, logos, roles, states, sample data and the guarded load.

## Theme

`theme_mode(palette)` returns one mode of `varTheme`. Light and Dark share the keys the adapters read:

| Key | Use |
|---|---|
| `Text.<Style>` (`Display`, `Title`, `Kpi`, `Heading`, `Subheading`, `Label`, `Body`, `Secondary`, `Muted`, `Field`, `Caption`, `Button`) | Size, weight and color of a text role |
| `Color.Surface`, `Soft`, `Subtle`, `Border`, `Ink`, `Muted`, `Primary.*`, `Danger.*`, `Success.*`, `Warning.*`, `Info.*` | Fills, borders and text |
| `Color.Hover`, `Pressed`, `DangerHover`, `DangerPressed`, `RowHover`, `RowSel` | Translucent tints: a ghost button never hides the icon under it |
| `Field.Fill`, `Text`, `Border` | Dropdowns and date pickers (their open list is always white) |
| `Hex.*` | Quoted colors for SVG drawings |
| `Radius.S/M/L` | 6, 8 and 12 |

Start from `LIGHT_PALETTE` and `DARK_PALETTE` and override only the brand keys. Check every pair for WCAG 2.2 AA (`references/ux-principles.md`).

## Icons

`ICONS` maps a name to `(svg, palette color)`; one icon in two colors is two entries (`Edit`, `EditOn`). Add icons from the library with `lucide_icon("lucide-name")` (`python3 library/icons/icons.py search <word>` finds the name); `LUCIDE["Key"]` keeps the kit's short keys. Never pass a hand-drawn path to `lucide()`: `validate.py` errors on any icon that is not a library icon. Every `varIcons.Key` a control reads must be in the set: `validate.py` errors otherwise.

## Layout primitives

- `T` one-line text, `P` wrapping text (literal size, so `AutoHeight` measures it), `TX` positioned text in galleries.
- `V`, `H` auto-layout stacks; `child(n, fp, align, w, h)` makes a node an auto-layout child.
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
| `tab_bar` | ghost `Button` per tab | 2 px selection underline, TabIndex 0, no rectangular frame. Check focus in Play |
| `badge`, `avatar` | `Badge`/`Status`, `Avatar` | Width from the text |
| `overlay` | `table_target` | Whole row or card clickable, visible keyboard focus |
| `layer`, `dialog_card`, `dialog_head`, `close_button` | modal layer and card | Height from content, capped at the screen; scroll only when needed |
| `modal_mode(variable, *modes)` | explicit text modes | Returns `(visible, close)` without leading equals signs. Supply `layer(name, visible, kids, close=close)`, `dialog_head(..., close)` and the Cancel button with that same action. Both dark and transparent backdrops require an explicit action. |
| `alert_dialog` | `AlertDialog` | Confirmation before every destructive action |

Adapters return a node without auto-layout placement. Inside an `AutoLayout` parent wrap it with `child(node, fp, align)`; a row that holds bordered buttons gets 2 px of padding (`pad=(2, 2, 2, 2)`) and its height includes it. `validate.py` warns on both.

A new adapter goes here, not in an app: build it from the library component, add a test for it, and add its row to this table.

## Data

Use `theme_choice(name="Um", labels=("Claro", "Oscuro"))` for a theme menu. Use `inset_target(button, gutter=14)` on a full-size picker hit target to leave 2 px around its focus border plus room for the scrollbar. Align the selected background to the same width. Use gutter=0 on profile buttons.

Use `expanded_gallery(gallery)` for non-scrolling KPI grids and `expanded_gallery(gallery, child_actions=True)` for fully expanded grids with reachable row buttons. Review any focus_role in the component manifest. Underlined tabs and compact switches keep keyboard stops but omit the rectangular frame, which may trigger Studio accessibility findings.

Use `sample_table(rows)` for immutable sample data in App.Formulas. Color.Focus blends 80% muted text with 20% surface in each mode. Override it with the focus palette key. Keep the 1 px ring visible against the component and surrounding surface. `seed(col, rows)` writes the `ClearCollect` of one sample collection (every row gets an `ID`); `_fx` turns JSON values into Power Fx (dates, lists). Pass one seed per shared collection to `pa_build.app_startup(..., loads=[seed("colOrders", orders), ...])` for a single guarded App.OnStart load, so the pasted app works with no list connected.

## List filters

Use `search_toolbar(search, actions)` in the flexible trailing column. Keep the count first. Use `filter_panel(key, title, controls, apply, clear, visible, close, large_panel="modal", ancestors=...)` for each trigger, passing container names from the screen down to its parent. The default chain is Page → Tools → SearchRow → Actions. A period with year, month and week uses a shared year/month row. Use a common mode variable and separate reset actions for each group. Preserve the other group and the search term when applying or clearing.

Use `MONTHS` for Spanish labels, `month_name("varFilter.Mes")` for the default and summary and `month_code("drpMes.Selected.Value")` for the reverse mapping to text identifiers 1–12. Hide the empty choice in the applied summary. Keep source-specific date comparisons in the app.

Count individual editable inputs per menu, including inputs nested inside rows. Each dropdown counts once regardless of its options. Labels, action buttons and statically hidden fields do not count. Conditional fields count toward the maximum. Five inputs still use a popover. Starting at six, use a scrolling drawer if the app uses drawers for comparable forms, otherwise a scrolling modal. Set the pattern once at app level and pass it to each call. The legacy `filter_popover` entry point also enforces this threshold.

For portable validation use layer names ending in `PeriodPopup`, `FiltersModal` or `FiltersDrawer` and corresponding trigger and card names. The validator checks the field count per panel and compares large panels to a single clear form convention. In a mixed or standalone file it allows either large presentation. Verify the nearest comparable flow in Studio.
