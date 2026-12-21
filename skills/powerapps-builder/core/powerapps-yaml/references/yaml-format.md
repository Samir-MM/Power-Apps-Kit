# Paste YAML format

Everything here was seen in Power Apps Studio on 2026-12-14 (es-ES UI, tenant control versions in the `index` section of `catalog/catalog.json`).

## Two paste formats

| Format | Paste where | Result |
|---|---|---|
| A list of controls (`- name:` items) | Select the canvas of an open screen, then cmd/ctrl+V | The controls are added to that screen |
| A `Screens:` block | Select any screen in the Tree view, then cmd/ctrl+V | New screens are created, children included |

Copying a control in Studio (cmd/ctrl+C) gives the first format. Copying a screen in the Tree view gives the second. Default-valued properties are dropped from copies, so an empty `Properties` block on copy-back means "all defaults".

## Control node

```yaml
# Unique name in the whole app, with the screen's subject in it
- conOrdersActions:
    # Type@version, exactly as in the catalog `yaml` field
    Control: GroupContainer@1.5.0
    # Only when the catalog lists variants
    Variant: AutoLayout
    Properties:
      # Every value is a formula starting with =
      LayoutDirection: =LayoutDirection.Horizontal
      Width: =320
      Height: =40
      DropShadow: =DropShadow.None
      RadiusTopLeft: =0
      RadiusTopRight: =0
      RadiusBottomLeft: =0
      RadiusBottomRight: =0
    # Containers, galleries and forms only
    Children:
      - btnOrdersSave:
          Control: Classic/Button@2.2.0
          Properties:
            Text: ="Save"
            OnSelect: =Set(varOrderSaved, true)
```

- Node keys besides `Control`, `Variant`, `Properties` and `Children` come from the catalog `node_keys` field (`Layout` for Form and FormViewer, `IsLocked` for ModernDataGridColumn). A Form or FormViewer writes `Layout: Vertical` next to `Control`.
- Comments go on their own line: after a one-line formula, ` #` cuts the formula (`references/powerfx.md`). This example passes `validate.py --strict`.
- A Studio insert can add `Group: <name>` to group controls (charts, Add picture). Leave it out to keep the controls independent.

## Screen node

```yaml
Screens:
  scrOrders:
    Properties:
      Fill: =RGBA(245, 245, 245, 1)
      OnVisible: =Set(varVisits, varVisits + 1)
    Children:
      - conRoot: ...
```

The screen properties are in `catalog/catalog.json` under `context.screen`. The App node (`OnStart`, `Formulas`, `StartScreen`) cannot be pasted and is out of scope.

## Naming

Use a lowercase type prefix plus a PascalCase name, in English, unique across the app, with the screen's subject after the prefix (`galProjectsGrid`, `txtProjectsSearch`). Pasting a screen whose control name already exists elsewhere makes Studio rename the new one to `name_1`; every formula that says `name` keeps reading the other screen's control (2026-12-15: the projects grid vanished because `galProjects` and `txtSearch` already existed). `validate.py` warns when a name breaks the prefix rule or also appears in another `.pa.yaml` of the same folder; `pa_build.write_screen(..., subject="Projects")` scopes every name.

| Prefix | Controls |
|---|---|
| `scr` | screens |
| `con` | GroupContainer |
| `lbl` | ModernText, Label |
| `btn` | ModernButton, Classic/Button |
| `txt` | ModernTextInput, ModernNumberInput, Classic/TextInput, RichTextEditor |
| `drp` / `cmb` | dropdowns / combo boxes |
| `dte` | date pickers |
| `chk` / `tgl` / `rad` / `sld` / `rat` | check box / toggle / radio / slider / rating |
| `gal` | Gallery, ModernCardGallery |
| `grd` | ModernDataGrid, Table (and `col` for their columns) |
| `frm` | Form, FormViewer |
| `ico` / `img` | icons / images |
| `cht` / `lgd` | charts / legends |
| `htm` | HtmlViewer |
| `shp` | shapes (Rectangle, Circle, ...) |
| `tab` / `bc` / `hdr` | tab list / breadcrumb / header |
| `var` / `col` | global variables / collections |

## Copying to the clipboard (macOS)

`LC_ALL=en_US.UTF-8 pbcopy < file.yaml`. Without the locale, accented text pastes as garbage. Check it with `LC_ALL=en_US.UTF-8 pbpaste | grep -c "<accented word>"`.

## Studio messages

| Message | Cause |
|---|---|
| PA1001 "error occurred while parsing PaYaml" | YAML syntax: a duplicate key, or a one-line formula with `": "` |
| PA2108 unknown property | A property that does not exist for that control |
| PA1011 "The keyword 'Layout' is required" | A Form or FormViewer without `Layout` |
| Red X "El nombre no es válido" | An unknown name or enum member |
| Red X "Se esperaba un valor Record" (or another type) | Wrong type, for example text where a record goes |

`validate/validate.py` catches all of these offline except type mismatches.
