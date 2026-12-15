# Flow A: build a screen

## 1. Agree on the screen

Ask only what changes the YAML: the screens and their purpose, the data (columns, sample rows, source: Excel, SharePoint, Dataverse), the target sizes (phone, tablet, desktop), and the UI language. Use inline `Table({...})` data until the real source is connected.

Excel: upload a workbook with named tables to OneDrive and add it with Excel Online (Business). Formulas that point to tables show errors until the tables are connected; that is expected. Excel does not delegate (see `../../powerapps-yaml/references/powerfx.md`).

## 2. HTML mock

- Plain HTML and CSS, one file per app, screens as sections.
- Use only what the YAML can reproduce: flex and grid boxes, solid colors, borders, radii, the catalog's controls. A gradient or decorative shape goes in an `HtmlViewer`, so mark it as such.
- Use Studio's real defaults (catalog `default` values, `ModernButton` primary color `#316ab7`), not invented ones.
- Get the user's approval before converting.

## 3. Convert

- One `.pa.yaml` per screen, as a `Screens:` block.
- Map each CSS box with the table in `../../powerapps-yaml/references/layout.md`.
- Start from `../../powerapps-yaml/patterns/` when one fits (responsive shell, navigation, charts).
- Take every property name and enum member from the control's catalog JSON.

## 4. Validate and copy

```bash
python3 ../../powerapps-yaml/scripts/validate.py screen.pa.yaml
LC_ALL=en_US.UTF-8 pbcopy < screen.pa.yaml
```

## 5. Paste and compare

- A `Screens:` block: in the Tree view, select any screen, then paste. A control list: click the screen canvas, then paste.
- Ask for a screenshot. List every difference from the mock (position, size, color, text, scrollbars), fix the YAML, and paste again into a new screen.
- Responsive: check Studio's size buttons (600, 900, 1200 px) and a phone preset in the preview.
- Done only when the user confirms the screen matches the mock.
