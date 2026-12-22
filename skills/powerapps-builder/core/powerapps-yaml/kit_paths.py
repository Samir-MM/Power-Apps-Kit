"""Put every code folder of the kit on sys.path so its modules import each other by name.

Consumers add this folder and import it first:
    sys.path.insert(0, "<skill>/core/powerapps-yaml")
    import kit_paths  # then: import pa_build, app_kit, shadcn, icons, validate, templates, app_spec
"""
import sys
from pathlib import Path

CORE = Path(__file__).resolve().parent
FOLDERS = ("build", "validate", "library/components", "library/icons", "library/templates", "library/spec")
for _folder in FOLDERS:
    _path = str(CORE / _folder)
    if _path not in sys.path:
        sys.path.insert(0, _path)
