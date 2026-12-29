"""Foundation of the screen templates: the app's look and shared state, and the pieces every template repeats.

A template reads only varTheme tokens, its parameters and the shared state that app_state defines. It builds its
content with app_kit, adds the helpers below and returns shell(...), which wires the bar, the page, the states without
data or permission, the write guard, the texts and the template mark.

Names are written without the screen's subject: pa_build adds it (lblTitle -> lblOrdersTitle).
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import kit_paths  # noqa: E402,F401
import importlib
import importlib.util
import re

import app_kit as kit
import pa_build as pb
import tpl_source
from app_kit import H, P, T, V, card_props, child, fit, height_of, icon, icon_button, overlay, spacer

KEYS = ("Lector", "Editor", "Admin")      # stored in Rol and RolMinimo, lowest rank first; never shown
SMALL = "App.Width < 540"                 # the title row stacks
SEARCH_W = 280                            # px of a search field beside its tools
SAFE_BUTTON = 240                         # px that fit in the title row of any screen from 320 px on
ENTRY = "Navigate(scrWelcome)"             # where the menu's exit goes: the entry screen of the app
GUTTER = "Max(16, Min(32, RoundDown(Parent.Width * 0.025, 0)))"   # side margin of the bar and the page
BACK = re.compile(r'"(?:[^"]|"")*"|\bBack\([^()]*\)')      # quoted texts too, so they are never changed
WRITE = re.compile(r"\b(?:Collect|ClearCollect|Patch|Remove|RemoveIf|Update|UpdateIf)\(\s*col|\b(?:Guardar|Cambiar|Eliminar)[A-Z]\w*\(")

FOLD = "App.Width < 800"                  # a table row folds to two lines
AFTER_NUMBER = 18                         # px added between a number, at the right of its column, and a text after it
WEIGHTS = {"text": 1.4, "long": 2, "number": 0.9, "date": 1.1, "choice": 1.1, "person": 1.5, "bool": 0.8,
           "record": 1.4}          # a record shows the title of its parent

# Icons of the shared pieces: name -> (svg, palette color). A template lists only the ones it adds in its own ICONS.
ICONS = {"Back": (kit.lucide_icon("arrow-left"), "Ink"), "Menu": (kit.lucide_icon("menu"), "Ink")}

# Modules whose ICONS app_state registers. One that does not exist yet is skipped.
MODULES = ("tpl_entity", "tpl_welcome", "tpl_users", "tpl_home", "tpl_list", "tpl_detail", "tpl_form")

# Default texts of the shared pieces. A pair is (title, explanation). A template merges them into its own TEXTS.
TEXTS = {
    "back": "Volver",
    "menu": "Menú",
    "no_role": "Sin acceso",
    "waiting": ("Cargando datos…", "Espera un momento."),
    "reading": "Cargando {many}…",
    "refresh_failed": "No se pudieron actualizar los datos. Se muestran los últimos cargados.",
    "failed": ("No se pudieron cargar los datos", "Cierra la aplicación y vuelve a abrirla."),
    "idle": ("La aplicación no se ha iniciado", "Cierra la aplicación y vuelve a abrirla."),
    "denied": ("No tienes permiso para ver esta pantalla", "Pide acceso a la administración de la aplicación."),
    "return": "Volver al inicio",
    "profile": "Abrir menú de perfil",
    "theme": "Tema",
    "light": "Claro",
    "dark": "Oscuro",
    "exit": "Salir de la app",
    "close": "Cerrar",
    "close_layer": "Cerrar ventana",
    "toasts": "Avisos",
    "close_toast": "Cerrar aviso",
    "cancel": "Cancelar",
    "row_limit": ("Se muestran solo los primeros {count} registros", "Avisa a la administración de la aplicación: puede haber más."),
}
# The same texts as app_kit writes them, for the adapters that take no text parameter (see kit_texts).
KIT_LITERALS = {
    "profile": "Abrir menú de perfil", "theme": "Tema", "light": "Claro", "dark": "Oscuro", "exit": "Salir de la app",
    "close": "Cerrar", "close_layer": "Cerrar ventana", "cancel": "Cancelar",
}
# The controls where the adapters write each of them. Any other control of a layer holds words or data of the app.
KIT_CONTROLS = {
    "profile": "btnProfileOpen", "theme": "lblTheme", "light": r"btn\w*Light", "dark": r"btn\w*Dark", "exit": "btnExit",
    "close": r"btn\w*(Close|Scrim)", "close_layer": r"btn\w*Scrim", "cancel": r"btn\w*Cancel",
}
KIT_SHOWN = ("Text", "Tooltip", "AccessibleLabel")
# Texts of app_state.
STATE_TEXTS = {"load_failed": "No se pudieron cargar los datos. Vuelve a abrir la aplicación."}
HEX = re.compile("#[0-9a-fA-F]{6}")
SCREEN_LOOKUP = re.compile(r'\bLookUp\(\s*colPantallas\s*,\s*Pantalla\s*=\s*"((?:[^"]|"")*)"')
OWN_COLUMNS = ("ID", "Nombre", "Correo", "Rol", "Activo", "Color")     # of colUsuarios, besides the app's own one
_registered = {"versions": None, "tables": {}, "logo": False, "gates": {}, "motion": None}          # what the last app_state defined; None before the first one


# ---------------------------------------------------------------- app look and shared state

def _palette(name, given, default):
    unknown = set(given) - set(default) - {"focus"}
    if unknown:
        raise ValueError(f"unknown colors in the {name} palette: {sorted(unknown)}; use {sorted(default)}")
    for key, value in given.items():
        if str(default.get(key, "#")).startswith("#") and not _is_hex(value):       # the tints are RGBA formulas
            raise ValueError(f"{name} palette: {key} must be a color as #RRGGBB, not {value!r}")
    made = {**default, **given}
    return {**made, **kit.brand_tints(made["primary"], made["surface"], name == "dark"), **given}      # the tints are the ones of its brand


def _is_hex(value):
    return isinstance(value, str) and bool(HEX.fullmatch(value))


def _icon_colors(palette, canvas):
    """Icon colors by name. Canvas, Surface, Ink and Accent also color the installation guide."""
    return {"Canvas": canvas or palette["surface"], "Surface": palette["surface"], "Ink": palette["ink"],
            "Accent": palette["primary"], "Muted": palette["muted"], "Primary": palette["primaryText"],
            "PrimaryText": palette["primaryText"], "Danger": palette["danger"], "White": "#FFFFFF"}


def app_look(light, dark, *, canvas=None, radii=(6, 8, 12), font="Segoe UI"):
    """The app's own style, for app_state.

    light, dark  colors by name; the ones left out come from app_kit.LIGHT_PALETTE and DARK_PALETTE. A brand sets at
                 least primary in both: its hover, soft, text, edge and row tints are worked out from it
                 (app_kit.brand_tints) unless they are given. primary sits under white labels: it needs 4.5:1 against
                 white in both modes. The dark one is also the focus ring of the inputs: it needs 3:1 against the dark
                 surface. app_kit.readable_primary(color) gives a brand color that meets the first one
    canvas       (light, dark) page colors behind the surfaces, as #RRGGBB; None uses the surface color
    radii        corners in px: S (small marks), M (controls), L (cards)
    font         a Power Apps font name
    Returns dict(light, dark, light_hex, dark_hex): two theme records and the icon colors of each mode.
    """
    if canvas is not None and (isinstance(canvas, str) or len(canvas) != 2):
        raise ValueError("canvas must be a pair of colors: (light, dark)")
    if canvas is not None and not all(map(_is_hex, canvas)):
        raise ValueError(f"canvas must be two colors as #RRGGBB, not {canvas!r}")
    light, dark = _palette("light", light, kit.LIGHT_PALETTE), _palette("dark", dark, kit.DARK_PALETTE)
    day, night = canvas or (None, None)
    return dict(light=kit.theme_mode(light, radii=radii, font=font, canvas=day),
                dark=kit.theme_mode(dark, radii=radii, font=font, canvas=night),
                light_hex=_icon_colors(light, day), dark_hex=_icon_colors(dark, night))


def template_icons():
    """The icons of every template that exists, by name."""
    found = dict(ICONS)
    for name in MODULES:
        if importlib.util.find_spec(name) is None:
            continue
        for key, value in getattr(importlib.import_module(name), "ICONS", {}).items():
            if found.setdefault(key, value) != value:
                raise ValueError(f"{name}: the icon {key!r} already exists with another drawing or color; rename it")
    return found


def extra_column(extra_field):
    """The column of (column, options), checked."""
    if not isinstance(extra_field, (tuple, list)) or len(extra_field) != 2 or not isinstance(extra_field[1], (tuple, list)):
        raise ValueError(f'extra_field must be (column, [options]), such as ("Sede", ["Lima", "Cusco"]), not {extra_field!r}')
    column, options = extra_field
    if not isinstance(column, str) or not re.fullmatch(r"[^\W\d]\w*", column):
        raise ValueError(f"extra_field needs a one-word column name, not {column!r}")
    if column.casefold() in {name.casefold() for name in OWN_COLUMNS}:
        raise ValueError(f"extra_field: colUsuarios already has the column {column!r}; use another name")
    if not options or not all(isinstance(option, str) and option.strip() for option in options):
        raise ValueError("extra_field needs at least one option, and every option must be a text")
    return column


def _check_screen_lookups(formulas, screens):
    """A Pantalla without a row in screens closes its screen for everyone, also for the administrators."""
    known = [row["Pantalla"] for row in screens]
    for name, formula in formulas.items():
        for found in SCREEN_LOOKUP.findall(str(formula)):
            wanted = found.replace('""', '"')
            if wanted not in known:
                raise ValueError(f"the formula {name} looks up the Pantalla {wanted!r}, which has no row in screens; "
                                 f"valid: {', '.join(map(repr, known)) or 'none'}")


def _check_parents(loads):
    """Every sample record that points to another one needs it, in any order of the loads: without it the app says that
    the parent no longer exists. Only the loads of tpl_entity.seed_records tell their rows."""
    ids = {load.collection: load.ids for load in loads if hasattr(load, "ids")}
    by_hand = " ".join(str(load) for load in loads if not hasattr(load, "ids"))
    for load in loads:
        for owner, column, parent, wanted in getattr(load, "links", ()):
            if parent not in ids and re.search(rf"\bCollect\(\s*{parent}\b|\bClearCollect\(\s*{parent}\b", by_hand):
                continue
            if wanted not in ids.get(parent, ()):
                raise ValueError(f"{owner}: {column} points to the ID {wanted}, and no sample row of {parent} has it; "
                                 "add that row, or give the parent an explicit ID")


def app_state(look, icons=None, *, people, extra_field, tester, versions=(), screens=(), loads=(), formulas=None,
              texts=None, sources=None, lang="es", menu=None, motion=None):
    """The shared state every template reads, as the app_startup result that pa_build.write_app takes.
    Call it before building any screen: the controls read the theme and the icons it registers.

    look         the result of app_look
    icons        the app's own icons, name -> (svg, palette color). LogoMark is the app's logo: the bar of every
                 screen shows it, so it must read on the light and the dark surface. The icons of app_kit
                 and of every template are always there
    people       sample rows of colUsuarios: dict(Nombre, Correo, <extra field>, Rol, Activo, Color)
    extra_field  (column, options): the app's own column of colUsuarios, the same value users_screen takes
    tester       dict(<extra field>, Color) of the signed-in tester, seeded as active Admin. Demo only: replace that
                 load when real users are connected
    versions     release notes, newest first: dict(Version, Fecha "yyyy-mm-dd", Tipo, Cambios [text])
    screens      rows of colPantallas for the access matrix: dict(Pantalla, Descripcion, RolMinimo, Fijo)
    loads        more startup steps, such as app_kit.seed(...) or tpl_entity.seed_records(...). The parent of
                 every sample record must be there too, in any order
    formulas     more named formulas, name -> formula without '='. A Pantalla they look up needs its row in screens
    texts        replacements for STATE_TEXTS: load_failed, the notice when the data does not load
    sources      {"colUsuarios": Source(...), "colPantallas": Source(...)}: the SharePoint lists behind the shared
                 collections. Then people, tester and the rows of screens are not loaded, and nobody is an Admin
                 without being one in the list. A Source with sample=True only names the list that will replace the rows
    lang         the language of the comments in App.Formulas and OnStart
    menu         navigation([...], "side"): the side menu reads its sections from the formula it adds here
    motion       True or False writes the formula appMovimiento, which the drawings that move ask before moving (motion.py);
                 None leaves the app without them
    """
    if menu is not None:
        formulas, icons = {**(formulas or {}), **menu.formulas}, {**menu.icons, **(icons or {})}
    sources = dict(sources or {})
    connected = any(not source.sample for source in sources.values())
    if sources and set(sources) != {"colUsuarios", *(["colPantallas"] if screens else [])}:
        raise ValueError("sources needs colUsuarios, and colPantallas when there are screens")
    texts = merge_texts(STATE_TEXTS, texts)
    for option, rows, keys in (("screens", screens, ("Pantalla", "Descripcion", "RolMinimo", "Fijo")),
                               ("versions", versions, ("Version", "Fecha", "Tipo", "Cambios"))):
        for row in rows:
            if set(keys) - set(row):
                raise ValueError(f"a row of {option} lacks {sorted(set(keys) - set(row))}: {row}")
    column = extra_column(extra_field)
    if column not in tester:
        raise ValueError(f"tester needs a value for {column!r}")
    needed = {"Nombre", "Correo", column, "Rol", "Activo", "Color"}
    for row in people:
        if needed - set(row):
            raise ValueError(f"a row of people lacks {sorted(needed - set(row))}: {row}")
    mails = [str(row["Correo"]).strip().lower() for row in people]
    twins = sorted({mail for mail in mails if mail and mails.count(mail) > 1})
    if twins:
        raise ValueError(f"two rows of people have the same Correo: {', '.join(twins)}")
    for owner, row in [("tester", tester), *((row["Nombre"], row) for row in people)]:
        if row.get("Color") and not _is_hex(row["Color"]):
            raise ValueError(f"Color of {owner} must be #RRGGBB, not {row['Color']!r}")
    for row, key in [(r, "Rol") for r in people] + [(r, "RolMinimo") for r in screens]:
        if row.get(key) not in KEYS:
            raise ValueError(f"{key} must be one of {KEYS}, not {row.get(key)!r}")
    tables = {"colUsuarios": tpl_source.Table(
        "colUsuarios", sources.get("colUsuarios") or tpl_source.Source("Usuarios", sample=True),
        (("Nombre", "text"), ("Correo", "text"), (column, "text"), ("Rol", "text"), ("Activo", "bool"), ("Color", "text")),
        "Usuario", (("CambiarAccesoUsuario", "Activo"),), removes=False)}
    samples = {"colUsuarios": kit.local_demo_users(
        list(people), tables["colUsuarios"].source.name,
        {column: tester[column], "Color": tester.get("Color", kit.AVATAR_COLORS[0])})}
    if screens:
        source = sources.get("colPantallas") or tpl_source.Source("Pantallas", sample=True)
        tables["colPantallas"] = tpl_source.Table(
            "colPantallas", source, (("Pantalla", "text"), ("Descripcion", "text"), ("RolMinimo", "text"), ("Fijo", "bool")),
            "Pantalla", (("CambiarRolPantalla", "RolMinimo"),), saves=False, removes=False)
        samples["colPantallas"] = kit.seed(source.name, screens)
    steps = [tpl_source.Load(table, "" if connected else samples[name]) for name, table in tables.items()]
    # Without releases the table keeps its columns, so the formulas that sort and read it stay valid.
    history = kit.sample_table(versions or [dict(Version="", Fecha="2000-01-01", Tipo="", Cambios=[""])])
    shared = {
        "appAvatarColors": kit.avatar_palette(),
        "appVersions": history if versions else f"FirstN({history}, 0)",
        "latestVersions": "Sort(appVersions, Fecha, SortOrder.Descending)",
        "varMe": "User()",
        "myEmail": "Lower(Trim(varMe.Email))",
        "myAccount": "If(!IsBlank(myEmail), LookUp(colUsuarios, Activo && Lower(Trim(Correo)) = myEmail))",
        "varRole": "myAccount.Rol",
        "varRank": rank("varRole"),
        "hasAccess": "varLoaded && varRank > 0",
        "isAdmin": "hasAccess && varRank = 3",
        tpl_source.LIMIT: str(tpl_source.PAGE),
    }
    if motion is not None and kit.motion.MOTION in (formulas or {}):
        raise ValueError(f"{kit.motion.MOTION} is written by motion=; leave it out of the formulas")
    taken = {name.lower() for name in shared} & {name.lower() for name in formulas or {}}
    if taken:
        raise ValueError(f"these named formulas belong to the shared state: {sorted(taken)}")
    _check_screen_lookups(formulas or {}, screens)
    loads = list(loads)
    _check_parents(loads)
    for load in loads:
        if hasattr(load, "table") and not load.gate:      # nobody without access receives data
            load.only(("", KEYS[0]))
    _registered.update(versions=len(versions), tables=tables, logo="LogoMark" in (icons or {}), motion=None,
                       gates={load.collection: load.gate for load in loads if hasattr(load, "table")})
    later = any(getattr(load, "later", False) for load in loads)
    if motion is not None:
        formulas = {**(formulas or {}), kit.motion.MOTION: "true" if motion else "false"}
        _registered["motion"] = kit.motion.MOTION
    blank_logo = {"LogoMark": tuple(part.replace(kit.NEUTRAL, look["light_hex"]["Accent"]) for part in kit.ICONS["LogoMark"])}
    return pb.app_startup(look["light"], look["dark"], {**kit.ICONS, **blank_logo, **template_icons(), **(icons or {})},
                          look["light_hex"], look["dark_hex"], loads=[*steps, *loads],
                          formulas={**shared, **(formulas or {})}, load_failed=texts["load_failed"], lang=lang,
                          functions={tpl_source.ALLOWS: tpl_source.allows(rank, bool(screens), lang)} if any(
                              getattr(load, "gate", None) for load in loads) else {},
                          # A screen may show the notices before anything raised one.
                          state=[kit.TOAST_STATE, f'Set({tpl_source.ERROR}, "")', *([f"Set({READING}, false)"] if later else [])])


def table_of(collection):
    """The data functions of a shared collection, as the last app_state defined them."""
    tables = _registered["tables"]
    if collection not in tables:
        raise ValueError(f"app_state goes before the screens, and it needs {'screens' if collection == 'colPantallas' else 'people'} "
                         f"for {collection}")
    return tables[collection]


def entry_notices(table, texts, allowed, failed=None):
    """Action for who enters the screen of a list and may see it: it warns when the list reached the data row limit,
    because the rest is missing without a word. failed: reads the list again first, and this is the notice when it fails."""
    title, info = texts["row_limit"]
    again = f"!{table.refresh}, {kit.toast('warning', q(failed))}, " if failed else ""
    return (f"If({both('varLoaded', allowed)}, If({again}{table.cut}, "
            f"{kit.toast('warning', fx_text(title, count=tpl_source.LIMIT), q(info))}))")


# ---------------------------------------------------------------- lists that the screens read (Source.later)

READING = "varReading"      # true while a screen reads its lists


def parents_of(entity):
    """The entities that the record fields of an entity point to, and the ones that their titles need in turn."""
    found = []
    for item in entity.fields:
        if item.parent and item.parent not in found:
            found.append(item.parent)
            title = item.parent.title
            if title.kind == "record":
                found += [e for e in parents_of(item.parent) if e not in found]
    return found


def entry_reads(own, texts, allowed, children=(), others=(), notice=True):
    """Action for who enters a screen of an app that reads each list when it is needed: the lists the screen shows, then
    the notices. own (or None) and children are read again when they are older than FRESH minutes; the parents, which only
    give titles and options, and others the first time. Empty when none of them waits for the screens."""
    fresh = [e for e in (*([own] if own else ()), *children)]
    once = [*others]
    for e in (*fresh, *others):
        once += [p for p in parents_of(e) if p not in once]
    steps, seen = [], set()
    for e, again in [*((e, True) for e in fresh), *((e, False) for e in once)]:
        if e.collection in seen or not e.source.later:
            continue
        seen.add(e.collection)
        table = e.table
        call = table.refresh if again else f"If({table.unread}, {table.load}, true)"
        gate = _registered["gates"].get(e.collection)
        steps.append(f"If({gate}, {call}, true)" if gate else call)
    if not steps:
        return ""
    cut = ""
    if own and notice:
        title, info = texts["row_limit"]
        cut = f", {own.table.cut}, {kit.toast('warning', fx_text(title, count=tpl_source.LIMIT), q(info))}" if not own.source.paged else ""
    return (f"If({both('varLoaded', allowed)}, Set({READING}, true); "
            f"If(!({' && '.join(steps)}), {kit.toast('warning', q(texts['refresh_failed']))}{cut}); Set({READING}, false))")


def waiting_text(entity, texts, otherwise):
    """What an empty list says while it is being read, when it could not be read, and otherwise (a formula)."""
    if not entity.source.later:
        return otherwise
    return (f"If({READING}, {q(texts['reading'].replace('{many}', entity.texts['count_many']))}, {entity.table.unread}, "
            f"{q(texts['failed'][0])}, {otherwise})")


def check_versions(count):
    """The release notes of a screen can only list the releases app_state has."""
    known = _registered["versions"]
    if known is not None and count > known:
        raise ValueError(f"versions={count}, but app_state has {known} releases; add them to app_state(versions=[...])")


# ---------------------------------------------------------------- texts and formulas

def q(text):
    """A quoted Power Fx text, with its inner quotes doubled."""
    return '"' + str(text).replace('"', '""') + '"'


def fx_text(text, **parts):
    """A text with {holes} as a formula without '='. parts gives the formula of each hole; other braces stay as text.
    fx_text("Editar a {name}", name="ThisItem.Nombre") -> "Editar a " & ThisItem.Nombre"""
    pieces = re.split(r"\{(" + "|".join(map(re.escape, parts)) + r")\}", text) if parts else [text]
    out = [parts[p] if i % 2 else q(p) for i, p in enumerate(pieces) if i % 2 or p]
    return " & ".join(out) or '""'


def merge_texts(defaults, texts):
    """defaults with the app's texts over them. An unknown key or a value of another shape raises ValueError."""
    out = dict(defaults)
    for key, value in (texts or {}).items():
        if key not in defaults:
            raise ValueError(f"unknown text {key!r}; use one of {sorted(defaults)}")
        default = defaults[key]
        if isinstance(default, tuple):
            good = isinstance(value, (tuple, list)) and len(value) == len(default) and all(isinstance(v, str) for v in value)
            value = tuple(value) if good else value
        else:
            good = isinstance(value, str)
        if not good:
            raise ValueError(f"the text {key!r} must have the shape of {default!r}")
        out[key] = value
    return out


def negate(condition):
    """The opposite of a condition, without parentheses around a single name."""
    return f"!{condition}" if re.fullmatch(r"\w+", condition) else f"!({condition})"


def both(first, second):
    """first && second, keeping the meaning of an || inside either one."""
    return " && ".join(f"({c})" if "||" in c else c for c in (first, second))


def below(width):
    """1 under the App.Width given, 0 from it on. No comma: Studio reads TemplateSize with the local list separator."""
    return f"Int({2 * width - 1} / (App.Width + {width}))"


def total(items):
    """How many rows items has, counted without building the table. items is a collection or one Filter(...)."""
    if re.fullmatch(r"\w+", items):
        return f"CountRows({items})"
    if not items.startswith("Filter("):
        raise ValueError("total() needs a collection or a Filter(...): count before sorting")
    return items.replace("Filter(", "CountIf(", 1)


def button_width(label, least, has_icon=True):
    """Width in px for a button label: least, or more when a longer text needs it."""
    return max(least, int(kit.text_width(label)) + (56 if has_icon else 32))


def check_state():
    """The controls read the theme while they are built, so app_state goes first."""
    if not pb.THEME.get("Text"):
        raise ValueError("call app_state(...) before building a screen or a dialog: it registers the theme they read")


# ---------------------------------------------------------------- roles

def check_roles(roles):
    """roles must be [("Lector", label), ("Editor", label), ("Admin", label)] with three different labels. Every screen calls it
    before its first control, so it also says when the state is missing."""
    check_state()
    pairs = [tuple(pair) for pair in roles if isinstance(pair, (tuple, list))] if isinstance(roles, (tuple, list)) else []
    good = len(pairs) == 3 and all(len(pair) == 2 for pair in pairs) and tuple(pair[0] for pair in pairs) == KEYS
    labels = [pair[1] for pair in pairs] if good else []
    if len(set(labels)) != 3 or not all(isinstance(label, str) and label for label in labels):
        raise ValueError(f"roles needs three different labels for the keys {KEYS}, in that order")
    return roles


def rank(key):
    """1 to 3 for the stored role key in the formula given, 0 for anything else."""
    return f'Switch({key}, "Admin", 3, "Editor", 2, "Lector", 1, 0)'


def role_label(key, roles, none=""):
    """The label the app shows for the stored key in the formula given; none is the text for no role."""
    return f"Switch({key}, {', '.join(f'{q(k)}, {q(label)}' for k, label in roles)}, {q(none)})"


def role_key(label, roles):
    """The key to store for the label in the formula given, such as a dropdown's selected value."""
    return f"Switch({label}, {', '.join(f'{q(text)}, {q(k)}' for k, text in roles)})"


# ---------------------------------------------------------------- nodes

def walk(node):
    """The node and everything inside it."""
    yield node
    for kid in node["children"]:
        yield from walk(kid)


def set_props(node, **formulas):
    """Write properties from formulas without '='. Returns the node."""
    node["props"].update({k: f"={v}" for k, v in formulas.items()})
    return node


def stretch(node):
    """A child that fills the width of its column and keeps its own height."""
    return child(node, 0, "Stretch")


def clip(node, value, char):
    """One line that ends in an ellipsis and keeps the full value for screen readers. value is a formula without '=';
    char is the width of a character in px (Label 8.2, Secondary 7.6, Caption 6.8)."""
    node["props"].update(Text=pb.ellipsis(value, f"Self.Width / {char}"), AccessibleLabel="=" + value)
    return node


def mark(nodes, template, skip=()):
    """Name the template on every control, for the components manifest: validate.py then asks them to take their look
    from the theme. skip names the controls whose color is a parameter of the app."""
    for node in (n for root in nodes for n in walk(root)):
        if node["name"] not in skip:
            node["template"] = template
    return nodes


def toasts(texts):
    """The notices of a screen (app_kit.toast_layer) with the app's words."""
    timer, gallery = kit.toast_layer(texts["close_toast"].replace('"', '""'), _registered["motion"])
    return [timer, set_props(gallery, AccessibleLabel=q(texts["toasts"]))]


def guard_writes(nodes):
    """Every button that writes to a collection runs once at a time: it sets varSaving and is disabled while it is on.
    An action that already mentions varSaving is left alone."""
    for props in (n["props"] for root in nodes for n in walk(root)):
        action = props.get("OnSelect", "")
        if WRITE.search(action) and "varSaving" not in action:
            mode = props.get("DisplayMode", "=DisplayMode.Edit")[1:]
            props["DisplayMode"] = f"=If(varSaving, DisplayMode.Disabled, {mode})"
            props["OnSelect"] = "=Set(varSaving, true);\n" + action[1:] + ";\nSet(varSaving, false)"
    return nodes


def leave_once(nodes, left):
    """Every Back() of a screen runs once per visit. A second click, queued while the screen changes, would go back
    twice; opening a screen by its name twice ends in the same place. left is the variable that says it already left.
    Returns True when the screen has a Back(): then its OnVisible sets left to false."""
    found = False
    for props in (n["props"] for root in nodes for n in walk(root)):
        if "OnSelect" in props:
            once = BACK.sub(lambda m: m[0] if m[0][0] == '"' else f"If(!{left}, Set({left}, true); {m[0]})", props["OnSelect"])
            found = found or once != props["OnSelect"]
            props["OnSelect"] = once
    return found


def kit_texts(nodes, texts, literals=None):
    """Put the app's texts where an adapter of app_kit writes its own. Only whole quoted texts change, in what a person
    reads or hears (KIT_SHOWN), and each text only in its own controls (KIT_CONTROLS): a layer also holds options,
    labels and data of the app that may be the same word. literals, a text key -> the exact text the adapter writes,
    is for another adapter; it changes them in every control, so pass only the nodes of that adapter."""
    changes = [(q(old), q(texts[key]), None if literals else re.compile(KIT_CONTROLS[key]))
               for key, old in (literals or KIT_LITERALS).items() if texts.get(key, old) != old]
    for node in (n for root in nodes for n in walk(root)):
        own = {old: new for old, new, where in changes if where is None or where.fullmatch(node["name"])}
        for key in KIT_SHOWN if own else ():
            if key in node["props"]:
                node["props"][key] = re.sub(r'"(?:[^"]|"")*"', lambda m: own.get(m[0], m[0]), node["props"][key])
    return nodes


# ---------------------------------------------------------------- navigation

SIDE = 1200         # px of App.Width from which the side menu stays open beside the page
SIDE_W = 240
MOST_IN_BAR = 6     # sections a bar shows without crowding; app_spec draws the side menu for more


class Menu(list):
    """The items of navigation(). style is "bar" or "side"; title, the name of the app over a side menu."""
    style, title = "bar", ""

    @property
    def icons(self):
        """The icons of the side menu, for app_state: it draws them from the theme, one image per section."""
        return {"Nav" + item["key"]: (item["svg"], "Muted") for item in self} if self.style == "side" else {}

    @property
    def formulas(self):
        """appMenu: one row per section, and one per group name, in order. Every screen reads this table, so the menu is
        written once in the app."""
        if self.style != "side":
            return {}
        rows, group = [], None
        for item in self:
            if item.get("group") and item["group"] != group:
                shown = " || ".join(f"({other['visible']})" for other in self if other.get("group") == item["group"])
                rows.append(f'{{Key: "", Title: {q(item["group"])}, Icon: "", Group: true, Show: {shown}}}')
            elif group and not item.get("group"):       # what belongs to no group is not read as part of the last one
                rows.append(f'{{Key: "", Title: "", Icon: "", Group: true, Show: {item["visible"]}}}')
            group = item.get("group")
            rows.append(f'{{Key: {q(item["key"])}, Title: {q(item["title"])}, Icon: varIcons.Nav{item["key"]}, Group: false, '
                        f'Show: {item["visible"]}}}')
        return {MENU: "Table(" + ", ".join(rows) + ")"}


MENU = "appMenu"


def navigation(items, style="bar", title=""):
    """The menu every business screen shows, for the nav parameter of the templates. The welcome never holds it.

    style   "bar": the sections in the top bar, in a menu while they do not fit. "side": a column at the left from
            SIDE px on, which its button hides, and a menu over the page below that; for more than MOST_IN_BAR sections
            or for sections in groups. It needs app_state(menu=...), which writes the menu once for every screen
    items   [dict(key, title, icon, action, visible)] in order. key is the subject of the screen it opens ("OrderList",
            "Users"), or any ASCII word for another action; icon is a Lucide name; action and visible are formulas
            without '='. A person sees only the items whose visible holds. group, in the side menu, is the name over the
            sections that share it; write them together
    title   the name of the app, for the bar over a side menu
    """
    if style not in ("bar", "side"):
        raise ValueError('the style of the navigation is "bar" or "side"')
    made = Menu()
    made.style, made.title = style, title
    for i, item in enumerate(items, 1):
        missing = [k for k in ("key", "title", "icon", "action", "visible") if not item.get(k)]
        if missing:
            raise ValueError(f"nav item {i} lacks {', '.join(missing)}: {item}")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", item["key"]):
            raise ValueError(f"nav item {i}: key must be one ASCII word, not {item['key']!r}")
        made.append({**item, "svg": kit.lucide_icon(item["icon"])})
    if not made or len({item["key"] for item in made}) != len(made):
        raise ValueError("the navigation needs at least one item, each with its own key")
    groups = [item.get("group") for item in made]
    if any(groups):
        if style == "bar":
            raise ValueError("groups need the side menu")
        for group in {g for g in groups if g}:
            if len(groups) - groups[::-1].index(group) - groups.index(group) != groups.count(group):
                raise ValueError(f"the sections of the group {group!r} are not together")
    return made


def start_action(nav, texts=None):
    """Open the first screen of the navigation that the person may see, for the start of welcome_screen."""
    none = (texts or {}).get("no_screens", "Tu rol todavía no abre ninguna pantalla. Pide acceso a la administración.")
    steps = "".join(f"{item['visible']}, {item['action']}, " for item in nav if "Navigate(" in item["action"])
    warn = kit.toast("warning", q(none))
    return f"If({steps}{warn})" if steps else warn


def _menu_rows(name, nav, active, current, texts, w, before=""):
    """The sections as rows of one gallery: icon, name and the button over both. The open one is gray."""
    gallery, on = "gal" + name, f'ThisItem.Key = {q(active or "")} && !ThisItem.Group'
    label = kit.TX(f"lbl{name}Item", "=ThisItem.Title", "Body", 40, 9, f"{gallery}.Width - 52")
    set_props(label, X="If(ThisItem.Group, 12, 40)", Y="If(ThisItem.Group, 16, 9)", Size=f"If(ThisItem.Group, 12, {float(pb.tok('Text.Body.Size')):g})",
              Color="If(ThisItem.Group, varTheme.Color.Muted, varTheme.Color.Ink)",
              FontWeight=f"If(ThisItem.Group || {on}, FontWeight.Semibold, FontWeight.Normal)")
    glyph = pb.image(f"img{name}Item", "=ThisItem.Icon", 12, 11, 18, 18, "")
    set_props(glyph, Visible="!ThisItem.Group")
    room = f"{gallery}.Width - 2 - {kit.row_gutter(gallery, kit.NAV, 2)}"
    back = pb.manual(f"con{name}Item", [], x=2, y=2, w=room, h=kit.NAV - 4)
    back["props"].update(pb.radius("varTheme.Radius.M"))
    set_props(back, Fill="varTheme.Color.Pressed", Visible=on)
    steps = []
    for item in nav:
        action = ("false" if current else item["action"]) if item["key"] == active else item["action"]
        steps.append(f"{q(item['key'])}, {action}")
    press = overlay(f"btn{name}Item", f"{before}Switch(ThisItem.Key, {', '.join(steps)})", w=room, h=kit.NAV - 4,
                    x=2, y=2, hover="varTheme.Color.Hover", pressed="varTheme.Color.Pressed", r="varTheme.Radius.M")
    set_props(press, Visible="!ThisItem.Group", Tooltip="ThisItem.Title")
    rows = f"Filter({MENU}, Show)"
    node = pb.gallery(gallery, "=" + rows, kit.NAV, None, None, w, None, [back, glyph, label, press], label=texts["menu"])
    return set_props(node, Selectable="false"), f"CountIf({MENU}, Show) * {kit.NAV}"


def _nav_side(nav, active, current, texts):
    """(button of the bar, column beside the page, layer of the menu for a narrow window). The button hides the column
    where it fits and opens the layer where it does not."""
    wide = f"App.Width >= {SIDE}"
    opener = child(kit.icon_only("NavOpen", "Menu", texts["menu"], f"If({wide}, Set(varNavHidden, !varNavHidden), Set(varNavMenu, true))",
                                 "ghost", 40, 18), 0, "Center")
    set_props(opener, Visible="hasAccess")
    rows, _ = _menu_rows("NavSide", nav, active, current, texts, None)
    rows["props"].pop("Width", None)
    set_props(child(rows, 1, "Stretch"), ShowScrollbar=f"Self.AllItemsCount * {kit.NAV} > Self.Height")
    column = V("conNavSide", [rows], 0, pad=(12, 8, 12, 8), w=f"If({wide} && !varNavHidden && hasAccess, {SIDE_W}, 0)")
    set_props(child(column, 0, "Stretch", w=f"If({wide} && !varNavHidden && hasAccess, {SIDE_W}, 0)"),
              Fill="varTheme.Color.Sidebar", Visible=f"{wide} && !varNavHidden && hasAccess")
    close = "Set(varNavMenu, false)"
    entries, tall = _menu_rows("NavMenu", nav, active, current, texts, None, close + "; ")
    set_props(stretch(entries), Height=f"Min({tall}, App.Height - 110)", ShowScrollbar=f"{tall} > App.Height - 110")
    card = card_props(V("conNavCard", [entries], 0, pad=(8, 8, 8, 8), h=f"Min({tall}, App.Height - 110) + 16"))
    set_props(card, X=GUTTER, Y=62, Width="Min(288, Parent.Width - 32)", DropShadow="DropShadow.Regular")
    return opener, column, kit.layer("NavMenu", "varNavMenu", [card], False, close)


def _beside(sections, layers):
    """What a page beside the side menu changes: its breakpoints measure the width it has and not the one of the window,
    and what opens over it adds the place of the page."""
    for node in (n for root in sections for n in walk(root)):
        for key, value in node["props"].items():
            if "App.Width" in value:
                node["props"][key] = re.sub(r"\bApp\.Width\b", "(App.Width - conNavSide.Width)", value)
    for node in (n for root in layers for n in walk(root)):
        for key, value in node["props"].items():
            if "conPage." in value:
                node["props"][key] = re.sub(r"\bconPage\.([XY])\b", r"(conBody.\1 + conContent.\1 + conPage.\1)", value)


def _nav_bar(nav, active, current, texts):
    """(nodes of the bar, layer of the menu). The destinations sit in the bar while they fit; if not, they go in a menu.
    active is the key of the open section; current says that its first screen is the open one."""
    def go(item, last):
        return last if current and item["key"] == active else item["action"]

    widths = [int(kit.text_width(item["title"], 14, 0.6)) + 52 for item in nav]
    # The links, the account with its text, the logo, the gaps and the widest side margins.
    logo = LOGO + 16 if _registered["logo"] else 0
    narrow = f"App.Width < {max(720, sum(widths) + 4 * len(nav) + 206 + 24 + 64 + logo)}"
    links = [set_props(kit.nav_item(item["key"] + "NavLink", "Grid", item["title"], go(item, "false"),
                                    item["key"] == active, width, svg=item["svg"]), Visible=item["visible"])
             for item, width in zip(nav, widths)]
    row = child(H("conNavLinks", links, 4, h=44, pad=(2, 2, 2, 2)), 1, "Center")
    set_props(row, Visible=f"!({narrow})")
    opener = child(icon_button("NavOpen", "Menu", texts["menu"], "Set(varNavMenu, true)", "ghost",
                               button_width(texts["menu"], 104)))
    set_props(opener, Visible=f"{narrow} && hasAccess")
    gap = set_props(spacer("conBarGap"), Visible=narrow)
    close = "Set(varNavMenu, false)"
    entries = []
    for item in nav:
        action = go(item, "")
        entry = kit.nav_item(item["key"] + "NavEntry", "Grid", item["title"], close + (f"; {action}" if action else ""),
                             item["key"] == active, max(200, *widths), svg=item["svg"])
        target = next(n for n in walk(entry) if n["control"].startswith("Classic/Button"))
        set_props(target, Align="Align.Left", PaddingLeft=40)
        entries.append(set_props(stretch(entry), Height=kit.NAV, Visible=item["visible"]))
    card = fit(card_props(V("conNavCard", entries, 4, pad=(8, 8, 8, 8))))
    for key in ("AlignInContainer", "FillPortions", "LayoutMinHeight", "LayoutMinWidth"):
        card["props"].pop(key, None)
    set_props(card, X=GUTTER, Y=62, Width=f"Min({max(240, max(widths) + 16)}, Parent.Width - 32)",
              DropShadow="DropShadow.Regular")
    return [opener, row, gap], kit.layer("NavMenu", "varNavMenu", [card], False, close)


# ---------------------------------------------------------------- pieces of a page

def back_button(back, texts):
    return child(icon_button("Back", "Back", texts["back"], back, "ghost", button_width(texts["back"], 104)))


LOGO = 32       # px of the app's logo in the bar


def bar_logo():
    """The app's logo at the start of the bar, decorative: it is no button. Nothing when app_state got no LogoMark."""
    return [child(icon("imgBarLogo", "LogoMark", LOGO), 0, "Center")] if _registered["logo"] else []


def top_bar(back, roles, texts, exit=ENTRY, nav=None, active=None, current=False):
    """The bar with the app's logo, the navigation, or with the way back when there is none, and the signed-in person. Returns
    (bar, layers, side): the open menus are layers of the screen and side holds the column of a side menu. back is the formula that leaves the screen; exit is the one
    of the profile menu, which leaves the app."""
    account = kit.profile_trigger(role_fx=role_label("varRole", roles, texts["no_role"]), color_fx="myAccount.Color")
    menu = kit.profile_menu(exit, gutter=GUTTER, color_fx="myAccount.Color")
    kit_texts([account, menu], texts)
    first, layers = [back_button(back, texts), spacer("conBarGap")], [menu]
    if getattr(nav, "style", "bar") == "side":
        opener, column, places = _nav_side(nav, active, current, texts)
        kit_texts([places], texts)
        layers.append(places)
        name = [set_props(child(T("lblBarTitle", nav.title, "Subheading"), 1, "Center"), Visible=f"!({SMALL})")] if nav.title else []
        first, side = [*name, set_props(spacer("conBarGap"), **({"Visible": SMALL} if name else {}))], [column]
        bar = H("conTopBar", [opener, *bar_logo(), *first, account], 8, h=60, pad=(4, 16, 4, 16))
        set_props(bar, PaddingLeft=8, PaddingRight=GUTTER, Fill="varTheme.Color.Surface")
        return stretch(bar), layers, side
    if nav:
        first, places = _nav_bar(nav, active, current, texts)
        kit_texts([places], texts)
        layers.append(places)
    bar = H("conTopBar", [*bar_logo(), *first, account], 8, h=60, pad=(4, 16, 4, 16))
    set_props(bar, PaddingLeft=GUTTER, PaddingRight=GUTTER, Fill="varTheme.Color.Surface")
    return stretch(bar), layers, []


def wrap_title(head):
    """Let the title of a kit.dialog_head take the lines it needs. Its row already follows the height of the text."""
    title = head["children"][0]["children"][0]["props"]
    title.pop("Height"), title.pop("Wrap")
    set_props(head["children"][0]["children"][0], AutoHeight="true", Size=f'{float(pb.tok("Text.Heading.Size")):g}')     # a literal: AutoHeight measures it
    return head


def cap_button(node, room, safe=SAFE_BUTTON):
    """Keep a button inside room, a formula of its row. A label that no longer fits ends in an ellipsis and the tooltip
    tells it whole. A width up to safe px fits in any row and stays as it is."""
    width = node["props"]["Width"][1:]
    if re.fullmatch(r"\d+", width) and int(width) <= safe:
        return node
    button = next(n for n in walk(node) if n["control"].startswith("Classic/Button"))
    label, icon_w = button["props"]["Text"][1:], 50 if len(node["children"]) > 1 else 26
    set_props(button, Tooltip=label, Text=pb.ellipsis(label, f"(Self.Width - {icon_w}) / 7.28")[1:])
    return set_props(node, Width=f"Min({width}, {room})")


def title_row(title, subtitle, action=None, *, inset=2, shown=None):
    """Title and subtitle with one action at the right, stacked on a phone. title and subtitle are texts or formulas
    that start with '='; subtitle may be empty. action is a button node kit.CONTROL px high. inset is the side padding.
    shown is the condition to see the action; while it is false the row keeps no space for it."""
    heading = set_props(P("lblTitle", title, "Title"), Size=f"If({SMALL}, 21, 26)")
    texts = fit(V("conTitles", [heading, P("lblSubtitle", subtitle, "Muted")] if subtitle else [heading], 4))
    child(texts, f"If({SMALL}, 0, 1)")
    # The direction is a formula, so each child says how it sits in the column and in the row.
    set_props(texts, AlignInContainer=f"If({SMALL}, AlignInContainer.Stretch, AlignInContainer.Center)")
    h = height_of(texts)
    kids, height = [texts], f"{h} + 4"
    if action:
        cap_button(action, f"If({SMALL}, Parent.Width - {2 * inset}, Parent.Width / 2)")
        set_props(child(action), AlignInContainer=f"If({SMALL}, AlignInContainer.Start, AlignInContainer.Center)")
        kids, height = [texts, action], f"If({SMALL}, {h} + {kit.CONTROL + 16}, Max({h}, {kit.CONTROL}) + 4)"
        if shown:
            set_props(action, Visible=shown)
            height = f"If({SMALL}, {h} + If({shown}, {kit.CONTROL + 16}, 4), Max({h}, {kit.CONTROL}) + 4)"
    return stretch(pb.auto("conTitleRow", kids, f"=If({SMALL}, LayoutDirection.Vertical, LayoutDirection.Horizontal)", 12,
                           h=height, align="Center", pad=(2, inset, 2, inset)))


def query(name="Search"):
    """The trimmed text of the search field with that name, as a formula."""
    return f"Trim(txt{name}.Text)"


def search_field(hint, label, *, name="Search", inset=4, stacked=SMALL):
    """A search field of SEARCH_W px, or as wide as its row while stacked holds. hint is the short text inside the empty field, label the full one for screen
    readers. inset is the width its row keeps for the rest: paddings, gaps and siblings."""
    node = child(kit.search_box(name, hint, label), 0, "Center", w=f"If({stacked}, Parent.Width - {inset}, {SEARCH_W})")
    # The input repeats the fixed width: reading a Parent.Width that comes from a formula, with a LayoutMinWidth, Studio
    # drew it at that minimum, cut its left border and left a gap before the next tool (2026-12-21).
    set_props(node["children"][0], Width=f"If({stacked}, Parent.Width - 6, {SEARCH_W - 6})")
    return node


def count_label(name, items, texts, style="Caption", align="Left"):
    """How many rows items has (see total). texts is (one, many), each with a {count} hole."""
    one, many = (fx_text(t, count="rowCount") for t in texts)
    return T(name, f"=With({{rowCount: {total(items)}}}, If(rowCount = 1, {one}, {many}))", style, align=align)


def empty_state(visible, title, hint, *, art="search", glyph=None, action=None):
    """The card for a list without rows: drawing, title, hint and an optional button. visible, title and hint are formulas
    without '='. art is the case of app_kit.illustration; glyph, a varIcons key, puts a plain icon in its place where the
    drawing does not fit. Names: conEmpty, imgEmpty, lblEmpty, lblEmptyHint."""
    drawing = child(icon("imgEmpty", glyph, 28), 0, "Center") if glyph else kit.illustration("imgEmpty", art)
    kids = [drawing, P("lblEmpty", "=" + title, "Subheading", align="Center"),
            P("lblEmptyHint", "=" + hint, "Muted", align="Center")]
    if action:
        kids.append(child(action, 0, "Center"))
    return set_props(stretch(fit(V("conEmpty", kids, 10, pad=(36, 24, 36, 24)))), Visible=visible)


# ---------------------------------------------------------------- values of a record in a gallery row

def slug(item):
    """The ASCII name of a field, as its input uses it."""
    return item.input.split("Field", 1)[1]


def cell(name, item, style, x, y, w, char, align="Left"):
    """One value of a field in one line, cut with an ellipsis; screen readers get all of it."""
    value = item.display("ThisItem")
    if item.kind == "long":
        value = f'Substitute({value}, Char(10), " ")'
    node = kit.TX(name, "", style, x, y, w, align=align)
    # The value is worked out once: it can hold a lookup.
    return set_props(node, AccessibleLabel=value, Text="With({cellText: " + value + "}, "
                     + pb.ellipsis("cellText", f"Self.Width / {char}")[1:] + ")")


def choice_badge(item, x, y, limit, record="ThisItem"):
    """The badge of a choice field of tpl_entity, never wider than limit."""
    node = item.badge(record)
    label = node["children"][-1]
    value = item.display(record)
    longest = max([*item.options, item.owner.texts["blank"]], key=len)
    set_props(node, X=x, Y=y, Width=f"Min({limit}, {node['props']['Width'][1:]})")
    if len(longest) > 10:       # a short value always fits
        set_props(label, AccessibleLabel=value, Text=pb.ellipsis(value, "(Parent.Width - 20) / 7")[1:])
        node["props"]["Width"] = f"=Min({limit}, Len({value}) * 7 + 24)"
    return node


def summary(items):
    """The filled values of some fields in one text. A bool gives its label, and only when it is true."""
    parts = [f"If(ThisItem.{f.name}, {q(f.label)}, \"\")" if f.kind == "bool" else
             f"If(IsBlank(ThisItem.{f.name}), \"\", {f.display('ThisItem')})" for f in items]
    return f'Concat(Filter([{", ".join(parts)}], !IsBlank(Value)), Value, " · ")'


def _second_line(fields):
    """The values under the title of a folded row, joined in one line. When they do not fit, the texts are cut and what
    comes after them (dates, numbers and short options, such as an hour) stays whole. Returns (what screen readers get, the text shown)."""
    ends = [f for f in fields if f.kind in ("date", "number", "bool")
            or f.kind == "choice" and max(map(len, f.options)) <= 12]
    words = [f for f in fields if f not in ends]
    everything = summary([*words, *ends])
    if not (words and ends):
        return everything, "With({cellText: " + everything + "}, " + pb.ellipsis("cellText", "Self.Width / 6.8")[1:] + ")"
    room = "Self.Width / 6.8 - If(IsBlank(cellEnd), 0, Len(cellEnd) + 3)"
    return everything, (f"With({{cellText: {summary(words)}, cellEnd: {summary(ends)}}}, With({{cellWords: "
                        f"{pb.ellipsis('cellText', room)[1:]}}}, cellWords & "
                        'If(IsBlank(cellWords) || IsBlank(cellEnd), "", " · ") & cellEnd))')


def _fold(phone, wide):
    return f"If({FOLD}, {phone}, {wide})"


def table_row(columns, lead_field, status, w, end):
    """The cells of one table row; under 800 px it folds to two lines: lead and status, then the other values joined.
    columns are fields of tpl_entity, lead_field and status two of them (status may be None), w the formula of the row
    width and end the px kept free at its right. Returns (row height, nodes, places): places(w) gives (left, width) of
    each column, for the header."""
    scale = sum(WEIGHTS[f.kind] for f in columns)
    at_right = [f.kind == "number" and f is not lead_field for f in columns]
    after = [AFTER_NUMBER if here and not then else 0 for here, then in zip(at_right, [*at_right[1:], True])]

    def places(w):
        room, used, moved = f"({w} - {16 + end + sum(after)})", 0, 0
        for item, space in zip(columns, after):
            left = f"16 + {room} * {used / scale:.4g}" + (f" + {moved}" if moved else "")
            yield left, f"({room} * {WEIGHTS[item.kind] / scale:.4g} - 14)"
            used, moved = used + WEIGHTS[item.kind], moved + space

    others = [f for f in columns if f not in (lead_field, status)]
    extra, later = others[:3], [f for f in others[3:] if f.kind == "date"]
    if later and not any(f.kind == "date" for f in extra):       # a phone always gets the date
        extra = [*extra[:2], later[0]]
    row = f"48 + 20 * {below(800)}" if extra else "48"
    chip = "conChip" if status is None else status.badge("ThisItem")["name"]
    kids = []
    for item, (left, width) in zip(columns, places(w)):
        lead = item is lead_field
        if item.kind == "choice" and not lead:
            if item is status:
                kids.append(choice_badge(item, _fold(f"{w} - {end} - Self.Width", left), _fold(11, 11), _fold(150, width)))
            else:
                kids.append(set_props(choice_badge(item, left, 11, width), Visible=f"!({FOLD})"))
            continue
        room = f"{w} - {16 + end}" + (f" - {chip}.Width - 12" if status else "")
        node = cell("lblCell" + slug(item), item, "Label" if lead else "Secondary",
                    f"If({FOLD}, 16, {left})" if lead else left, 13,
                    _fold(room, width) if lead else width, 8.2 if lead else 7.6,
                    "Right" if item.kind == "number" and not lead else "Left")
        kids.append(node if lead else set_props(node, Visible=f"!({FOLD})"))
    if extra:
        value, shown = _second_line(extra)
        more = kit.TX("lblMore", "", "Caption", 16, f"{row} - 29", f"{w} - {16 + end}")
        kids.append(set_props(more, Visible=FOLD, AccessibleLabel=value, Text=shown))
    return row, kids, places


# ---------------------------------------------------------------- states and shell

def start_state(texts, part):
    """Why there is nothing to show yet, as a formula: failed, loading, not started or, once loaded, denied.
    part is 0 for the title and 1 for the explanation."""
    failed, waiting, idle, no = (q(texts[key][part]) for key in ("failed", "waiting", "idle", "denied"))
    return f"If(varLoadFailed, {failed}, varLoading, {waiting}, !varLoaded, {idle}, {no})"


def blocked_state(leave_to, allowed, texts):
    """What the page shows while allowed is false: loading, failed start, not started or no permission, each with its
    own words, and a button that runs leave_to: the entry screen, because its text says so."""
    leave = kit.button("btnReturn", texts["return"], leave_to, "primary", button_width(texts["return"], 156, False))
    card = fit(card_props(V("conDenied", [
        set_props(kit.illustration("imgDenied", ("varLoaded", "locked", "error")), Visible="!varLoading"),
        P("lblDenied", "=" + start_state(texts, 0), "Heading", align="Center"),
        P("lblDeniedInfo", "=" + start_state(texts, 1), "Muted", align="Center"),
        set_props(child(leave, 0, "Center"), Visible="!varLoading")], 12, pad=(32, 28, 32, 28))))
    child(card, 0, "Center", w="Min(440, Parent.Width - 32)")
    box = V("conNoAccess", [spacer("conDeniedTop"), card, spacer("conDeniedEnd")], 0, pad=(4, 4, 2, 4))
    return set_props(child(box, 1, "Stretch"), Visible=negate(allowed), LayoutOverflowY="LayoutOverflow.Scroll")


def page(sections, allowed, *, gap=16, inset=0):
    """The scrolling column of a screen, visible while allowed holds. inset takes px off the side margins, for sections
    that carry their own side space (a gallery of cards)."""
    margin = f"{GUTTER} - {inset}" if inset else GUTTER
    column = V("conPage", [*sections, pb.scroll_end("rctPageEnd", 24)], gap, pad=(24, 16, 2, 16))
    return set_props(child(column, 1, "Stretch"), PaddingLeft=margin, PaddingRight=margin, Visible=allowed,
                     LayoutOverflowY="LayoutOverflow.Scroll")


def shell(name, subject, *, template, back, roles, texts, sections, allowed="hasAccess", layers=(), gap=16, inset=0,
          on_visible="", exit=ENTRY, nav=None, active=None, current=False, column=None):
    """A whole business screen, as pa_build.write_app takes it.

    name, subject   the screen ("scrOrders") and the word that makes its control names unique ("Orders")
    template        the name written on every control for validate.py
    back            the formula that leaves the screen
    roles, texts    the app's role labels and the merged texts (TEXTS plus the template's own)
    sections        the children of the page, from top to bottom
    allowed         the condition to see the page; any other moment shows blocked_state
    layers          dialogs and popovers (app_kit.layer, alert_dialog); allowed is added to their Visible
    gap, inset      see page
    on_visible      actions when the screen opens, besides closing the profile menu
    exit            the formula of "Salir de la app" in the profile menu and of the button of blocked_state; an app without
                    that entry screen passes its own
    nav, active     the menu of the app (navigation) and the key of the section this screen belongs to
    current         True when this is the first screen of that section: then the menu is the way out and back is not
                    shown. On its other screens the way back goes above the content, column px wide as the content
    """
    bar, menus, side = top_bar(back, roles, texts, exit, nav, active, current)
    if nav and not current:
        row = H("conBackRow", [back_button(back, texts)], 0, h=40, pad=(2, 2, 2, 2))
        sections = [child(row, 0, "Center", w=column) if column else stretch(row), *sections]
    for item in layers:
        set_props(item, Visible=both(allowed, item["props"]["Visible"][1:]))
    kit_texts(layers, texts)
    body = [page(sections, allowed, gap=gap, inset=inset), blocked_state(exit, allowed, texts)]
    if side:
        _beside(body, layers)
        content = child(V("conContent", body, 0), 1, "Stretch")
        body = [child(H("conBody", [*side, set_props(kit.rule("rctNavSide", True), Visible="conNavSide.Visible"), content], 0,
                        align="Stretch"), 1, "Stretch")]
    root = V("conRoot", [bar, kit.rule("rctBar"), *body], x=0, y=0, w="Parent.Width", h="Parent.Height")
    # The tint of the open section is worked out from the registered theme by nav_item, so it is a literal on purpose.
    tinted = [f"{kind}{active}{place}" for kind in ("con", "btn") for place in ("NavLink", "NavEntry")]
    nodes, left = mark(guard_writes([root, *layers, *menus]), template, skip=tinted), f"var{subject}Left"
    nodes += mark(toasts(texts), template)      # last, so a notice is read over a dialog
    opened = ["Set(varUserMenu, false)", *(["Set(varNavMenu, false)"] if nav else []),
              *([f"Set({left}, false)"] if leave_once(nodes, left) else []),
              *([on_visible] if on_visible else [])]
    return pb.screen(name, nodes, fill="=varTheme.Color.Background", subject=subject,
                     on_visible="; ".join(opened))
