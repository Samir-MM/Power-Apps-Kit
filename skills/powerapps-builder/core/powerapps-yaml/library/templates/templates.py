"""Screen templates: finished screens in the app's own style, one short call each.

    from templates import app_look, app_state, users_screen, welcome_screen

    init = app_state(app_look(light, dark), people=..., extra_field=..., tester=...)   # first: it registers the theme
    pa_build.write_app([welcome_screen(...), users_screen(...)], path, init, palette=look["light_hex"])

python3 templates.py          one line per template: name, layouts and purpose
python3 templates.py users    signature, parameters and a minimal example (a template or any public function)

Each tpl_<name>.py declares ABOUT = dict(purpose, layouts, example), ICONS and TEXTS. It is imported when one of its
names is first used, so a template that does not exist yet never breaks the rest.
"""
import importlib
import importlib.util
import inspect
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import kit_paths  # noqa: E402,F401

# Template -> (module, its public functions)
TEMPLATES = {
    "welcome": ("tpl_welcome", ("welcome_screen",)),
    "users": ("tpl_users", ("users_screen", "screen_access")),
    "list": ("tpl_list", ("list_screen",)),
    "detail": ("tpl_detail", ("detail_screen", "detail_dialog")),
    "home": ("tpl_home", ("home_screen", "home_data", "Figure", "Chart", "Waiting")),
    "form": ("tpl_form", ("form_screen", "form_dialog")),
}
_WHERE = {"app_look": "tpl_base", "app_state": "tpl_base", "navigation": "tpl_base",
          "start_action": "tpl_base", "entity": "tpl_entity", "field_def": "tpl_entity",
          "seed_records": "tpl_entity", "load_records": "tpl_entity", "Source": "tpl_source",
          **{function: module for module, functions in TEMPLATES.values() for function in functions}}
__all__ = list(_WHERE)


def __getattr__(name):
    if name not in _WHERE:
        raise AttributeError(f"module 'templates' has no attribute {name!r}")
    return getattr(importlib.import_module(_WHERE[name]), name)


def _ready(module):
    return importlib.util.find_spec(module) is not None


def _index():
    """One line per template that exists."""
    for name, (module, _) in TEMPLATES.items():
        if _ready(module):
            about = importlib.import_module(module).ABOUT
            yield f"{name:<8} {', '.join(about['layouts']):<24} {about['purpose']}"


def _describe(name):
    """Signature, parameters and example of a template, or of one public function."""
    module, functions = TEMPLATES.get(name) or (_WHERE[name], (name,))
    source = importlib.import_module(module)
    for function in functions:
        target = getattr(source, function)
        yield f"{function}{inspect.signature(target)}\n\n{inspect.getdoc(target)}\n"
    if name in TEMPLATES:
        yield "Texts: " + ", ".join(getattr(source, "TEXTS", {})) + "\n"
        yield "Example:\n" + textwrap.indent(textwrap.dedent(source.ABOUT["example"]).strip(), "    ")


def main(argv):
    if not argv:
        print("\n".join(_index()))
        return 0
    known = [n for n, (module, _) in TEMPLATES.items() if _ready(module)]
    known += [n for n, module in _WHERE.items() if _ready(module)]
    if len(argv) != 1 or argv[0] not in known:
        print(f"usage: templates.py [name]; name is one of {', '.join(known)}", file=sys.stderr)
        return 2
    print("\n".join(_describe(argv[0])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
