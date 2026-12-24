"""The sizes of the kit in px, approved in a real app (2026-12-24): dense, with comfortable buttons.

The components (app_kit.py) and the validator read them here, so a change of size is made once. The tables of
references/layout.md explain them."""

CONTROL = 36            # buttons, searches, filters and toolbar menus
FIELD = 40              # form fields
NAV = 40                # rows of a menu
CONTROL_TALLEST = 44    # the one large button of a welcome screen
SIDE = 20               # air on each side of a button label
SIDE_LEAST = 16         # the validator warns under this
ICON_GAP = 6            # between the icon and the label

TEXT = {"Title": 26, "Kpi": 28, "Heading": 17, "Subheading": 16, "Label": 14, "Body": 14, "Secondary": 14,
        "Muted": 14, "Button": 14, "Field": 13, "Caption": 12}
