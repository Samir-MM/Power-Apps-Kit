# Save a screen as PDF

`Print()` opens the print dialog of the browser over the open screen, and that dialog saves it as PDF. Checked in the preview of Studio on 2026-12-31. [Print function](https://learn.microsoft.com/en-us/power-platform/power-fx/reference/function-print).

## When

| The person needs | Do |
|---|---|
| A diagram, a report, a receipt or a record of one page | `Print()` from a screen made for it, as below |
| Several pages, or a file made without anybody there | A Power Automate flow. `Print()` prints one page |
| The file saved in SharePoint | A flow too. `Print()` gives the file to the person, not to the app |
| To do it on a phone | It does not work there, nor in a SharePoint form: hide the button |

`PDF()` makes the file inside the app, but it is experimental, off by default and needs a connector or a flow to keep it: [PDF function](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/how-to/pdf-function). Do not use it unless the user asks for it.

## Why it needs a screen of its own

`Print()` prints the whole open screen, with its menu, its bars and its buttons. No formula says "only this part", skips the dialog or chooses the orientation. So the PDF button opens a screen that holds only what goes on paper, and a second button there prints it. Say this to the user before building it: they expect a direct download.

## Build it

`app_kit.print_sheet` writes that screen: the bar that hides, the size of the sheet, the header and the light colors.

```python
import app_kit as kit
import shadcn_diagrams as diagrams

NODES = "Filter(colNodes, SystemId = varSystemId)"
sheet = kit.print_sheet("scrDiagramSheet", '="Arquitectura · " & varSystem.Title', '="Al " & Text(Today(), "dd/mm/yyyy")',
                        kit.UI("ArchitectureDiagramPaper", "SheetDiagram", layout=True, data={"nodes": NODES}),
                        back="Navigate(scrSystem, ScreenTransition.None)", width=diagrams.sheet_width(NODES))
to_pdf = kit.button("btnToPdf", "PDF", "Navigate(scrDiagramSheet, ScreenTransition.None)", "outline", 88)
to_pdf["props"]["Visible"] = "=App.Width >= 640"      # Print() does nothing on a phone
```

Add `sheet` to the screens of `write_app`. `portrait=True` makes it an upright A4. `width` is for a content that needs more than one A4: the height keeps the proportion, and the browser shrinks it to the page.

What it writes, for an app made by hand:

```yaml
scrDiagramSheet:
  Properties:
    Width: =If(scrDiagramSheet.Printing, 1123, Max(App.Width, App.MinScreenWidth))
    Height: =If(scrDiagramSheet.Printing, 794, Max(App.Height, App.MinScreenHeight))
  Children:
    - conBar:                  # Volver and Guardar como PDF
        Properties:
          Visible: =!scrDiagramSheet.Printing
        # the button of the bar: OnSelect: =Print()
```

## Rules

- **Size.** Horizontal A4 is 1123 x 794 px and upright A4 is 794 x 1123, only while `Printing` is true. The dialog proposes upright: for a horizontal sheet the bar tells the person to choose it. A horizontal sheet printed upright fills half of the page.
- **Fixed widths inside.** A gallery does not measure its columns again while it prints, and they came out cut. Take them from the width of the sheet, never from `App.Width` or `Parent.Width`.
- **Color.** Paper is white: literal light colors, whatever the theme of the app.
- **Backgrounds.** The browser leaves out the `Fill` of a container unless the person turns on background graphics. A `Rectangle` prints its fill: use one behind what needs color.
- **Nothing to touch**, and nothing that scrolls: what is outside the screen is not printed.
- **The Publicar button at the top right** of a PDF made from the preview belongs to Studio, not to the app. The player has no such bar; confirm it in the published app.
- Printing by itself when the screen opens: only if the user asks for it. A `Timer` with `AutoStart: =true` runs `Print()` after 600 ms, and another goes back when `Printing` is false. A `Start` that was already true when the screen opened did not run.

`validate.py` warns about a screen that calls `Print()` without a size or a hidden bar for it.
