# Reading the catalog

`catalog/index.json` lists every verified control: its `control` type, its `yaml` Type@version, its `status` (`verified` or `preview`), how to `insert` it in Studio, and how many `properties` were `verified`.

`catalog/<Type>.json` (`/` in the type becomes `-`, as in `Classic-Button.json`) holds:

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
| `parent_context` | Which extra child properties apply under AutoLayout or GridLayout parents (listed in `context.json`) |
| `output_properties` | Readable from formulas (`ctl.Selected`, `ctl.Value`), never set in YAML |
| `properties.<Name>.type` | `Text`, `Number`, `Color`, `Boolean`, `enum:<Enum>`, `Table`, `Record`, ... |
| `properties.<Name>.values` | Enum members; write them as `=<enum>.<Member>` |
| `properties.<Name>.default` | Studio's default (dropped from copies); omit the property to keep it |
| `properties.<Name>.verified` | `true`: the property was pasted and accepted by Studio |
| `properties.<Name>.variants` | The property only exists in these variants |

A property without `verified: true` was never pasted. Most are `Media`, `Document` or `Data` inputs that need a real file or data source. Use one only after verifying it (screen-builder flow B).

`catalog/context.json` holds the screen properties and the parent-context properties (`AlignInContainer`, `FillPortions`, `LayoutMin*`/`Max*`, `LayoutGrid*Start`/`End`).

Property names and types come from the MIT-licensed appforge catalog (`vendor/appforge/`). Versions, defaults, enum members, visuals and notes come from pasting into Studio. The catalog is generated; regenerate it with `../powerapps-screen-builder/scripts/build_catalog.py` and never edit the JSON by hand.

## Choosing between modern and classic

Use the modern control (`Modern*`) by default. Use the classic one only when the design needs something the modern control lacks, and say why in your answer:

| Need | Use |
|---|---|
| A button with an exact fill color | `Classic/Button` (ModernButton only has `BasePaletteColor`, which renders a shade) |
| Charts | `BarChart`, `LineChart`, `PieChart` + `Legend` (no modern chart exists) |
| Shapes | `Rectangle`, `Circle`, `Triangle`, ... (classic only) |
| Media | `Image`, `Video`, `Audio`, `AddMedia`, `PDFViewer` (classic only) |
| Rich HTML | `HtmlViewer` (see its notes for sizing) |
