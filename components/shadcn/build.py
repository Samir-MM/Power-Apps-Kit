"""Rebuild the standalone catalog with the portable skill."""

from pathlib import Path
import json
import sys

out = Path(__file__).resolve().parent
sys.path.insert(0, str(out.parents[1] / "skills/powerapps-screen-builder/core/powerapps-yaml/scripts"))
import shadcn as ui

# Components grouped by the test screen that shows them (scrKitTest1, 2, ...).
sets = [
    [
        "Accordion Collapsible",
        "DrawerBottom DrawerLeft DrawerRight Drawer",
        "Dialog AlertDialog Sheet Command",
    ],
    [
        "Button ButtonSecondary ButtonGhost ButtonIcon ButtonOutline ButtonDestructive",
        "ButtonGroup Toggle Tooltip Toast Breadcrumb",
        "Badge BadgeSecondary BadgeDestructive Status Avatar AvatarGroup",
    ],
    [
        "Input Password Textarea SearchInput",
        "InputGroup Field NumberInput InputOTP",
        "Select Combobox ComboboxMultiple DatePicker DateRangePicker",
    ],
    ["Checkbox Switch Slider Rating RadioGroup", "FormSection FormWizard", "FileUpload ImageUpload"],
    ["Sidebar ScrollArea", "Tabs NavigationMenu TabsSegmented Pagination", "Carousel Stepper Item"],
    ["Table DataTable", "FilterBar FilterPanel", "DataCard KpiCard Timeline"],
    ["BarChart LineChart", "PieChart AreaChart", "Calendar Progress Spinner"],
    [
        "Card Alert AlertDestructive Message",
        "Skeleton Empty CodeBlock Typography",
        "Separator Label Kbd DropdownMenu Popover",
    ],
    [
        "DropdownMenuRow HoverCard Menubar",
        "Attachment AttachmentMultiple DialogForm",
        "Questionnaire QuestionnaireMultiple",
    ],
    [
        "ButtonTransparent ButtonLink ButtonDisabled ButtonLoading ButtonWithIcon ButtonSmall ButtonLarge",
        "BadgeOutline BadgeGhost BadgeSuccess BadgeWarning BadgeInfo ToastSuccess ToastInfo ToastWarning ToastError",
        "AlertSuccess AlertWarning AlertInfo ProgressLabel",
    ],
    [
        "CardMuted CardAction ItemMuted",
        "EmptyMuted MessageMuted DialogInfo",
        "AccordionMultiple ToggleGhost SheetLeft SheetBottom SheetTop",
    ],
    [
        "InputMuted InputDisabled TextareaMuted TextareaDisabled",
        "SelectMuted SelectDisabled FieldInvalid PasswordReveal",
        "RadioGroupVertical CheckboxCard SwitchCard",
    ],
    [
        "UserMenu WhatsNew SidebarCollapsible",
        "NavigationMenuDropdown PaginationNumbered",
        "SkeletonList NativeSelect AspectRatio",
    ],
    ["MessageScroller Bubble Marker", "Trace", "Resizable"],
]
sets.extend(ui.patterns.groups)


def build():
    ui.original(out)
    index = [
        "# Componentes de Power Apps",
        "",
        "Cada enlace abre una lista de controles. Copia el archivo completo y pégalo en el lienzo de una pantalla vacía. Usa Vista previa para interactuar. Prueba un archivo por pantalla, ya que los ejemplos pueden ocupar el mismo espacio. Para repetir una pieza usa una instancia nueva desde la skill.",
        "",
        "[Demo de Button, Alert y Drawer](Demo.pa.yaml) se pega en la vista de árbol. Configura el diseño como Adaptable. Los datos son locales y de ejemplo.",
        "",
        "Referencias de diseño de [shadcn/ui](https://ui.shadcn.com/docs/components). Las plantillas usan controles de Power Apps, con diferencias visuales y de interacción respecto a la web.",
        "",
    ]
    screens = {name: i for i, cols in enumerate(sets, 1) for col in cols for name in col.split()}
    data = []
    group = None
    for i, (name, (section, note, _)) in enumerate(ui.library.items(), 1):
        if group != section:
            group = section
            index.extend(["", "## " + group, "", "| Nº | Componente | Prueba |", "|---|---|---|"])
        target = out / (name + ".pa.yaml")
        target.write_text(ui.emit(ui.component(name, "Sd" + name)))
        data.append(dict(name=name, screen=screens[name], group=section, note=note, yaml=target.read_text()))
        index.append(f"| {i} | [{name}]({target.name}) | scrKitTest{screens[name]} · {note} |")
    template = (out / "catalog.template.html").read_text()
    payload = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
    (out / "Catalogo.html").write_text(template.replace("__DATA__", payload))
    index.insert(2, "[Abrir el catálogo para copiar YAML y registrar pruebas](Catalogo.html)\n")
    (out / "README.md").write_text("\n".join(index) + "\n")
    print(len(ui.library), "components")


if __name__ == "__main__":
    build()
