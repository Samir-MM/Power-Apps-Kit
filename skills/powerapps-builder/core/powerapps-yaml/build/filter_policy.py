"""Presentation rules shared by the Canvas builder and the YAML validator."""
import re

POPOVER_LIMIT = 5
INPUTS = frozenset("""
Classic/CheckBox Classic/ComboBox Classic/DatePicker Classic/DropDown Classic/Radio
Classic/Slider Classic/TextInput Classic/Toggle ListBox ModernCheckbox ModernCombobox
ModernDatePicker ModernDropdown ModernNumberInput ModernRadio ModernRating ModernSlider
ModernTextInput ModernToggle Rating
""".split())
PANEL = re.compile(r"con(.*?)(Period|Filters?|Periodo|Filtros?)(Popup|Popover|Modal|Dialog|Drawer|Layer)$")


def field_count(roots, describe):
    """Count editable criteria inside one panel. Ignore wrappers and statically hidden subtrees."""
    pending = list(roots)
    count = 0
    while pending:
        kind, props, children = describe(pending.pop())
        if str(props.get("Visible", "")).strip().lower() in ("=false", "false"):
            continue
        if kind.split("@")[0] in INPUTS:
            count += 1
        else:
            pending.extend(children)
    return count


def presentation(count, large_panel="modal"):
    if large_panel not in ("modal", "drawer"):
        raise ValueError("large_panel must be 'modal' or 'drawer'")
    return "popover" if count <= POPOVER_LIMIT else large_panel
