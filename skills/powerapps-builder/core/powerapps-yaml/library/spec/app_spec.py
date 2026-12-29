"""Builds a paste-ready app from an app spec: one short file with the brand, people, records, roles and screens.

    app_spec.py check   app.yaml             every problem with its file and line; writes nothing
    app_spec.py summary app.yaml --lang es   the app in plain words, to confirm it before building
    app_spec.py preview app.yaml             design/preview.html: the app itself running in the browser, to approve it
    app_spec.py build   app.yaml             output/<App>.pa.yaml with its Formulas and OnStart, and strict validation
    app_spec.py sharepoint app.yaml          the same app over SharePoint lists: output/sharepoint/, the guide
                                             docs/connect-sharepoint.md and the CSV and script that create the lists

Folders are beside the spec, or in --out. The format is in references/app-spec.md. Everything is built through the public API of
the screen templates, so a spec can only ask for what the templates do; other screens are Python functions (custom), and
that Python runs on this computer only with --allow-custom.
"""

import argparse
import difflib
import importlib.util
import re
import subprocess
import sys
import tempfile
import unicodedata
from datetime import date
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import kit_paths  # noqa: E402,F401
import app_kit as kit  # noqa: E402
import icons as lucide  # noqa: E402
import pa_build as pb  # noqa: E402
import project_tree  # noqa: E402
import spec_sharepoint  # noqa: E402
import templates as t  # noqa: E402
import tpl_base  # noqa: E402
import tpl_detail  # noqa: E402
import tpl_entity  # noqa: E402
import tpl_home  # noqa: E402
import tpl_list  # noqa: E402
import tpl_money  # noqa: E402
import tpl_source  # noqa: E402
import tpl_users  # noqa: E402
import tpl_welcome  # noqa: E402
from spec_reader import Node, read  # noqa: E402

BAD = object()
MAIL = re.compile(r"[^\s@\"&<>]+@[^\s@\"&<>]+\.[^\s@\"&<>]+")
ROLES = tpl_base.KEYS  # Lector, Editor, Admin
CAN = dict(zip(ROLES, ("hasAccess", "varRank >= 2", "isAdmin")))
START_LISTS = 3      # an app with more lists reads each one when a screen needs it (reads: start | screen)
FLAGS = {"yes": True, "sí": True, "si": True, "true": True, "no": False, "false": False}


def ascii_name(text):
    """Órdenes de compra -> OrdenesDeCompra"""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return "".join(word[:1].upper() + word[1:] for word in re.findall(r"[A-Za-z0-9]+", plain))


def near(name, valid):
    """The end of a message about an unknown name: the closest valid one, or all of them."""
    valid = list(valid)
    by_fold = {ascii_name(v).casefold(): v for v in valid}
    found = difflib.get_close_matches(ascii_name(name).casefold(), by_fold, 1, 0.6)
    return f"; did you mean {by_fold[found[0]]!r}?" if found else f"; use one of: {', '.join(valid)}"


class Spec:
    """A spec read, checked and turned into the screens and the start-up of its app. problems: [(line, where, message)].
    sharepoint: the app reads and writes lists instead of sample collections.
    allow_custom: run the Python files that the spec names in custom; without it they are a problem and never run."""

    def __init__(self, path, sharepoint=False, allow_custom=False):
        self.allow_custom = allow_custom
        self.sharepoint, self.sources, self.typed = sharepoint, {}, {}
        self.path, self.root = Path(path), project_tree.spec_root(path)     # its files are named from the project folder
        self.tree, problems = read(self.path.read_text(encoding="utf-8"))
        self.problems = [(line, "", message) for line, message in problems]
        try:
            self.build()
        except (AttributeError, IndexError, KeyError, TypeError, ValueError):
            if not self.problems:       # a part that is missing and already told leaves holes further on
                raise

    # ---------------------------------------------------------------- problems
    def fail(self, line, where, message):
        self.problems.append((line, where, message))
        return BAD

    def call(self, line, where, function, /, *args, **options):
        """A function of the public API; its ValueError becomes a problem of this line."""
        try:
            return function(*args, **options)
        except ValueError as problem:
            return self.fail(line, where, re.sub(r"^(entity|field) '\w+': |^\w+ row 1: ", "", str(problem)))

    # ---------------------------------------------------------------- types of the values
    def text(self, node, where):
        if node.kind != "text" or not node.value:
            return self.fail(node.line, where, "must be a text" + (", not empty" if node.kind == "text" else ""))
        return node.value

    def one_of(self, *valid):
        def read_it(node, where):
            value = self.text(node, where)
            return (
                value
                if value is BAD or value in valid
                else self.fail(node.line, where, f"{value!r} is not valid{near(value, valid)}")
            )

        return read_it

    def number(self, node, where):
        value = self.text(node, where)
        if value is BAD or not re.fullmatch(r"-?\d+(\.\d+)?", value):
            return (
                BAD
                if value is BAD
                else self.fail(node.line, where, f"must be a number such as 1840 or 145.5, not {value!r}")
            )
        return float(value) if "." in value else int(value)

    def size(self, node, where):
        """The rows a list is expected to reach."""
        value = self.number(node, where)
        if value is not BAD and (type(value) is not int or not 0 < value <= tpl_source.LARGEST):
            return self.fail(
                node.line,
                where,
                f"must be a whole number from 1 to {tpl_source.LARGEST}; a larger list "
                "needs a list screen of its own (references/app-spec.md)",
            )
        return value

    def source(self, line, where, name, size=None, later=False):
        """The SharePoint list behind a collection; in the sample app, the collection that has its name."""
        return self.call(line, where, tpl_source.Source, name, size or tpl_source.PAGE, not self.sharepoint, later)

    def flag(self, node, where):
        value = self.text(node, where)
        return (
            value
            if value is BAD
            else (
                FLAGS.get(value.lower(), BAD)
                if value.lower() in FLAGS
                else self.fail(node.line, where, f"must be yes or no, not {value!r}")
            )
        )

    def many(self, item):
        def read_it(node, where):
            if node.kind != "list":
                return self.fail(node.line, where, "must be a list: [one, two]")
            return [v for v in (item(n, f"{where}[{i}]") for i, n in enumerate(node.value, 1)) if v is not BAD]

        return read_it

    def table(self, item):
        """A map with free names."""

        def read_it(node, where):
            if node.kind != "map":
                return self.fail(node.line, where, "must be {name: value}")
            return {k: v for k, v in ((k, item(n, f"{where}.{k}")) for k, n in node.value.items()) if v is not BAD}

        return read_it

    def condition(self, node, where):
        """The lowest role that may, or a Power Fx condition after an equals sign."""
        value = self.text(node, where)
        if value is BAD or value.startswith("="):
            return value if value is BAD else value[1:].strip()
        return CAN.get(value) or self.fail(node.line, where, f"{value!r} is not a role{near(value, ROLES)}")

    def color(self, node, where):
        value = self.text(node, where)
        if value is BAD or tpl_base.HEX.fullmatch(value):
            return value
        return self.fail(node.line, where, f'must be a color as "#0F766E", not {value!r}')

    def svg(self, node, where):
        value = self.text(node, where)
        if value is BAD:
            return BAD
        path = (self.root / value).resolve()
        if not path.is_relative_to(self.root.resolve()):
            return self.fail(node.line, where, f"{value} is outside the project folder")
        if not path.is_file():
            return self.fail(node.line, where, f"the file {value} does not exist beside the spec")
        return path.read_text(encoding="utf-8").replace('"', "'").strip()

    def raw(self, node, where):
        return node

    def take(self, node, where, schema, need=()):
        """The given keys of a map, read with their types. Nothing is added for the ones left out."""
        if node is None or node.kind != "map":
            self.fail(node.line if node else 1, where, "must have names and values")
            return {}
        out, meant = {}, set()
        for name, child in node.value.items():
            if name not in schema:
                closest = near(name, schema)
                meant.update(key for key in need if f"did you mean {key!r}" in closest)
                self.fail(node.keys[name], where, f"{name!r} is not a key here{closest}")
            elif (value := schema[name](child, f"{where}.{name}".lstrip("."))) is not BAD:
                out[name] = value
        for name in need:
            if name not in node.value and name not in meant:
                self.fail(node.line, where, f"{name!r} is missing")
        return out

    # ---------------------------------------------------------------- the whole app
    def build(self):
        text, raw, texts = self.text, self.raw, self.table(self.text_or_pair)
        app = self.take(
            self.tree,
            "",
            dict(
                app=text,
                language=self.one_of(*pb.SETUP_WORDS),
                decimals=self.one_of("comma", "point"),
                currency=self.one_of(*tpl_money.CURRENCIES),
                tagline=text,
                support=text,
                roles=raw,
                brand=raw,
                welcome=raw,
                nav=raw,
                menu=self.one_of("bar", "side"),
                reads=self.one_of("start", "screen"),
                motion=self.flag,
                users=raw,
                access=raw,
                news=raw,
                home=raw,
                entities=raw,
                custom=raw,
                formulas=self.table(text),
            ),
            ("app", "tagline", "roles", "brand", "welcome", "users", "entities"),
        )
        self.name, self.support = app.get("app", "App"), app.get("support")
        self.language = app.get("language", "es")
        self.decimal_comma = {"comma": True, "point": False}.get(app.get("decimals"))     # None: the usual of the language
        self.currency = app.get("currency")
        names = self.take(app["roles"], "roles", dict.fromkeys(ROLES, text), ROLES) if "roles" in app else {}
        self.roles = [(key, names.get(key, key)) for key in ROLES]
        self.app = app
        nodes = app["entities"] if "entities" in app and app["entities"].kind == "map" else Node("map", {}, 1)
        self.shape = {key: self.entity_shape(key, node) for key, node in nodes.value.items()}
        self.lines = nodes.keys
        self.later = self.by_screen(app, nodes)
        self.access(app.get("access"))
        self.users(app.get("users"))
        self.entities, self.home, self.linked, self.reached, self.inside = {}, None, set(), set(), set()
        for key in self.shape:
            self.make_entity(key, ())
        look = self.look(app.get("brand"))
        if "home" in app:
            self.home = app["home"]
        self.nav = self.navigation(app.get("nav"), app.get("menu"))
        welcome = self.welcome(app.get("welcome"), texts) if self.nav is not BAD else BAD
        news = (
            [
                self.take(
                    n,
                    f"news[{i}]",
                    dict(version=text, date=text, kind=text, changes=self.many(text)),
                    ("version", "date", "kind", "changes"),
                )
                for i, n in enumerate(app["news"].value, 1)
            ]
            if "news" in app and app["news"].kind == "list"
            else []
        )
        if "news" in app and app["news"].kind != "list":
            self.fail(app["news"].line, "news", "must be a list of {version, date, kind, changes}")
        loads = [self.sample(key) for key in self.shape]
        if self.sharepoint and not self.problems:
            loads = [step for entity in self.entities.values() for step in t.load_records(entity)]
            for name, message in spec_sharepoint.problems(self):
                self.fail(1, f"SharePoint, {name}", message)
        if not self.problems:
            for key, load in zip(self.entities if self.sharepoint else self.shape, loads):
                load.only(*self.uses(key, app))
        if self.problems or look is BAD:
            return  # the screens need all of the above; their own problems come in the next lines
        self.screens = []
        home = self.home_pieces(self.home) if self.home else None
        if home is BAD:
            return
        drawn, home_icons = tpl_home.home_data(home["figures"], home["charts"], home.get("texts")) if home else ({}, {})
        self.init = self.call(
            1,
            "",
            t.app_state,
            look,
            {**self.icons, **home_icons},
            people=self.people,
            extra_field=self.extra,
            tester=self.tester,
            versions=[
                dict(zip(("Version", "Fecha", "Tipo", "Cambios"), (n["version"], n["date"], n["kind"], n["changes"])))
                for n in news
            ],
            screens=self.matrix,
            loads=loads,
            sources=self.sources,
            lang=self.language,
            menu=self.nav,
            motion=app.get("motion", True) if self.home or self.nav.style == "side" or "motion" in app else None,
            formulas={**self.conditions, **drawn, **app.get("formulas", {})},
        )
        if self.init is BAD:
            return
        self.palette = look["light_hex"]
        line = self.tree.keys
        self.screens.append(
            self.call(
                line["welcome"],
                "welcome",
                t.welcome_screen,
                app_name=self.name,
                tagline=app["tagline"],
                roles=self.roles,
                logo_icon="LogoMark",
                versions=len(news),
                **welcome,
            )
        )
        self.screens.append(
            self.call(
                line["users"],
                "users",
                t.users_screen,
                roles=self.roles,
                extra_field=self.extra,
                access_matrix=True,
                nav=self.nav,
                **self.users_options,
            )
        )
        if home:
            self.screens.append(self.call(line["home"], "home", t.home_screen, **home, nav=self.nav, roles=self.roles))
        self.inside = self.only_inside()
        for key in self.shape:
            self.entity_screens(key)
        for i, node in enumerate(app["custom"].value if "custom" in app else [], 1):
            self.custom(node, f"custom[{i}]")
        self.screens = [s for s in self.screens if s is not BAD]

    def by_screen(self, app, nodes):
        """The entities whose list is read by the screens that show it and not when the app opens: all of them when there are
        more than START_LISTS, unless the file says so. A list that Python or a formula of the project names is always read
        at the start, because nobody can tell which screen needs it."""
        how = app.get("reads") or ("screen" if len(self.shape) > START_LISTS else "start")
        if how == "start" or "custom" in app:
            return set()
        words = " ".join([*app.get("formulas", {}).values(), str(app["nav"].plain()) if "nav" in app else "",
                          *(shape.get(rule, "") for shape in self.shape.values() for rule in ("edit", "delete"))])
        return {key for key, shape in self.shape.items() if not re.search(rf"\b{self.collection(key)}\b", words)}

    def collection(self, key):
        shape = self.shape[key]
        return shape.get("collection") or "col" + ascii_name((shape.get("names") or [key, key])[1])

    def text_or_pair(self, node, where):
        return self.many(self.text)(node, where) if node.kind == "list" else self.text(node, where)

    def look(self, node):
        colors = self.table(self.text)
        got = self.take(
            node,
            "brand",
            dict(
                logo=self.svg,
                font=self.text,
                corners=self.many(self.number),
                canvas=self.many(self.text),
                color=self.color,
                light=colors,
                dark=colors,
            ),
            () if node is not None and node.kind == "map" and "color" in node.value else ("light", "dark"),
        )
        self.brand = got.pop("color", None)
        if self.brand:      # one color is enough: the kit works out a readable one for each mode, and its tints
            got.setdefault("light", {}).setdefault("primary", kit.readable_primary(self.brand))
            dark = got.setdefault("dark", {})
            dark.setdefault("primary", kit.readable_primary(self.brand, dark.get("surface", kit.DARK_PALETTE["surface"])))
        self.icons = {"LogoMark": (got.pop("logo"), "White")} if "logo" in got else {}
        for mode, known in (("light", kit.LIGHT_PALETTE), ("dark", kit.DARK_PALETTE)):
            for name in [n for n in got.get(mode, {}) if n not in known and n != "focus"]:
                self.fail(
                    node.value[mode].value[name].line, f"brand.{mode}", f"{name!r} is not a color{near(name, known)}"
                )
                del got[mode][name]
        if "corners" in got:
            got["radii"] = tuple(got.pop("corners"))
        return self.call(
            node.line if node else 1, "brand", t.app_look, got.pop("light", {}), got.pop("dark", {}), **got
        )

    def access(self, node):
        """Rows of the access matrix. A row that opens an entity gives the condition of its screens. Without access,
        every section starts open to everyone and the administrator changes it in the users screen."""
        self.matrix, self.conditions, self.opens, self.opens_row = [], {}, {}, {}      # opens_row: entity -> its Pantalla
        if node is None:
            rows = [("Bienvenida", "Entrada a la aplicación", ROLES[0], True, None)]
            rows += [(self.title_of(key), shape.get("list", {}).get("subtitle") or "Lista, detalle y registro", ROLES[0],
                      False, key) for key, shape in self.shape.items()]
            for name, info, role, fixed, key in [*rows, ("Usuarios", "Personas, roles y accesos", ROLES[-1], True, None)]:
                self.matrix.append(dict(Pantalla=name, Descripcion=info, RolMinimo=role, Fijo=fixed))
                if key:
                    self.opens[key], self.opens_row[key] = f"opens{key}", name
                    self.conditions[f"opens{key}"] = t.screen_access(name)
            return
        for i, row in enumerate(node.value if node else [], 1):
            got = self.take(
                row,
                f"access[{i}]",
                dict(
                    screen=self.text,
                    description=self.text,
                    role=self.one_of(*ROLES),
                    fixed=self.flag,
                    opens=self.one_of(*self.shape),
                ),
                ("screen", "description", "role"),
            )
            self.matrix.append(
                dict(
                    Pantalla=got.get("screen"),
                    Descripcion=got.get("description"),
                    RolMinimo=got.get("role"),
                    Fijo=got.get("fixed", False),
                )
            )
            if "opens" in got and "screen" in got:
                self.opens[got["opens"]], self.opens_row[got["opens"]] = f"opens{got['opens']}", got["screen"]
                self.conditions[f"opens{got['opens']}"] = t.screen_access(got["screen"])

    def rows(self, node, where, valid, need=()):
        """[(line, {column: text})] of a sample table."""
        lines = [(node.block + i, row) for i, row in enumerate(node.value.split("\n")) if row.strip()]
        head = [cell.strip() for cell in lines[0][1].split("|")]
        for name in [n for n in head if n not in valid]:
            self.fail(lines[0][0], where, f"the column {name!r} is not a field{near(name, valid)}")
        for name in [n for n in need if n not in head]:
            self.fail(lines[0][0], where, f"the column {name!r} is missing")
        out = []
        for line, row in lines[1:]:
            cells = [cell.strip() for cell in row.split("|")]
            if len(cells) > len(head) or len(cells) < len(head) - 1 and len(cells) != len(head):
                self.fail(line, where, f"this row has {len(cells)} cells and the header has {len(head)}")
                continue
            out.append((line, {k: v for k, v in zip(head, cells) if v and k in valid}))
        return out

    def users(self, node):
        text = self.text
        got = self.take(
            node,
            "users",
            dict(
                layout=self.one_of(*tpl_users.LAYOUTS),
                title=text,
                subtitle=text,
                field=self.table(self.many(text)),
                tester=self.table(text),
                sample=self.raw,
                sharepoint=text,
                size=self.size,
                texts=self.table(self.text_or_pair),
            ),
            ("title", "subtitle", "field", "sample"),
        )
        self.extra = next(iter(got.pop("field", {"?": []}).items()))
        options = self.extra[1] or [""]
        self.tester = {self.extra[0]: options[0], "Color": kit.AVATAR_COLORS[0], **got.pop("tester", {})}
        sample, self.people = got.pop("sample", None), []
        columns = ("Nombre", "Correo", self.extra[0], "Rol", "Activo", "Color")
        for i, (line, row) in enumerate(self.rows(sample, "users.sample", columns, columns[:4]) if sample else []):
            for name, valid in (("Rol", ROLES), (self.extra[0], self.extra[1])):
                if row.get(name) not in valid:
                    self.fail(
                        line,
                        "users.sample",
                        f"{name} {row.get(name, '')!r} is not valid{near(row.get(name, ''), valid)}",
                    )
            row["Activo"] = FLAGS.get(row.get("Activo", "yes").lower(), True)
            row.setdefault("Color", kit.AVATAR_COLORS[i % len(kit.AVATAR_COLORS)])
            self.people.append({name: row.get(name) for name in columns})
        self.mails = {row["Nombre"]: row["Correo"] for row in self.people}
        name, size = got.pop("sharepoint", "Usuarios"), got.pop("size", None)
        self.sources = {"colUsuarios": self.source(node.line, "users", name, size)}
        if self.matrix:
            self.sources["colPantallas"] = self.source(node.line, "access", "Pantallas")
        self.users_options = got

    # ---------------------------------------------------------------- entities
    def entity_shape(self, key, node):
        """The keys of an entity and of its fields, read and checked by themselves."""
        text, names, where = self.text, self.many(self.text), f"entities.{key}"
        fields = (
            [n for n in node.value["fields"].value]
            if node.kind == "map" and "fields" in node.value and node.value["fields"].kind == "map"
            else []
        )
        name = self.one_of(*fields)
        related = self.table(lambda n, w: self.take(n, w, dict(title=text, columns=names, edit=self.flag, total=text)))
        texts = self.table(self.text_or_pair)

        def sort(n, w):
            field, _, way = (n.value if n.kind == "text" else "").partition(" ")
            if name(Node("text", field, n.line), w) is BAD or way not in ("", "asc", "desc"):
                return (
                    BAD
                    if way in ("", "asc", "desc")
                    else self.fail(n.line, w, f"{way!r} is not an order; use asc or desc")
                )
            return (field, way) if way else field

        def screen(schema):
            return lambda n, w: self.take(n, w, schema)

        def detail(n, w):
            return (
                False
                if n.kind == "text" and FLAGS.get(n.value.lower()) is False
                else screen(dict(layout=self.one_of(*tpl_detail.LAYOUTS, "modal"), related=related, texts=texts))(n, w)
            )

        got = self.take(
            node,
            where,
            dict(
                names=names,
                collection=text,
                title=name,
                subtitle=name,
                status=name,
                edit=self.condition,
                delete=self.condition,
                texts=texts,
                fields=self.table(self.field_shape),
                list=screen(
                    dict(
                        layout=self.one_of(*tpl_list.LAYOUTS),
                        title=text,
                        subtitle=text,
                        columns=self.many(name),
                        filters=self.many(name),
                        sort=sort,
                        texts=texts,
                    )
                ),
                detail=detail,
                form=self.one_of("page", "steps", "modal", "none"),
                sample=self.raw,
                sharepoint=text,
                size=self.size,
            ),
            ("names", "title", "fields"),
        )
        if len(got.get("names", "123")) != 3:
            self.fail(node.value["names"].line, where + ".names", "must be [singular, plural, m or f]")
            got["names"] = ["?", "?", "m"]
        for item, field in got.get("fields", {}).items():
            field["line"] = node.value["fields"].keys[item]
        return got

    def field_shape(self, node, where):
        options = lambda n, w: (
            self.table(self.one_of(*tpl_entity.TONES))(n, w) if n.kind == "map" else self.many(self.text)(n, w)
        )
        keys = dict(
            label=self.text,
            type=self.one_of(*tpl_entity.KINDS, "money", "percent"),
            currency=self.one_of(*tpl_money.CURRENCIES),
            calc=self.text,
            required=self.flag,
            unique=self.flag,
            min=self.number,
            max=self.number,
            options=options,
            section=self.text,
            hint=self.text,
            initial=self.text,
            of=self.text,
            column=self.text,
        )
        got = self.take(node, where, keys, ("type",))
        kind, own = got.get("type"), got.pop("currency", None)
        if kind == "money":
            code = own or self.currency
            if not code:
                self.fail(node.line, where, "an amount needs its currency: write currency: PEN at the start of the file")
            got.update(type="number", style=tpl_money.CURRENCIES.get(code, tpl_money.CURRENCIES["PEN"]))
        elif own:
            self.fail(node.line, where, "currency goes with type: money")
        elif kind == "percent":
            got.update(type="number", style=tpl_money.PERCENT)
        return got

    def make_entity(self, key, path):
        """entity() of a record type, after the ones its fields point to."""
        if key in self.entities:
            return self.entities[key]
        shape, where, fields = self.shape[key], f"entities.{key}", []
        self.entities[key] = BAD  # until it is done; also when it cannot be
        for name, given in shape.get("fields", {}).items():
            given, line, at = dict(given), given["line"], f"{where}.fields.{name}"
            kind, parent = given.pop("type", None), given.pop("of", None)
            del given["line"]
            given.pop("column", None)  # for the SharePoint lists
            options = {
                {"min": "minimum", "max": "maximum" if kind == "number" else "max_length"}.get(k, k): v
                for k, v in given.items()
            }
            if parent and parent not in self.shape:
                self.fail(line, at, f"there is no entity {parent!r}{near(parent, self.shape)}")
                continue
            if parent in (*path, key):
                loop = [*path, key][[*path, key].index(parent) :] + [parent]
                self.fail(line, at, f"circular relation: {' -> '.join(loop)}. Remove one of these record fields")
                continue
            if parent:
                options["entity"] = self.make_entity(parent, (*path, key))
                if options["entity"] is BAD:
                    continue  # its own problem is already told
            if "initial" in options:
                options["initial"] = self.cell(kind, options["initial"], line, at, parent)
            if self.sharepoint and kind == "text":
                options["max_length"] = min(options.get("max_length", 255), spec_sharepoint.TEXT_LIMIT)
            if kind:
                fields.append(self.call(line, at, t.field_def, name, options.pop("label", name), kind, **options))
        if BAD in fields or len(fields) < len(shape.get("fields", {})) or not {"names", "title"} <= set(shape):
            return BAD
        one, many, gender = shape["names"]
        extra = {
            api: shape[k]
            for k, api in (
                ("subtitle",) * 2,
                ("status",) * 2,
                ("texts",) * 2,
                ("edit", "can_edit"),
                ("delete", "can_delete"),
            )
            if k in shape
        }
        self.entities[key] = self.call(
            self.lines[key],
            where,
            t.entity,
            key=key,
            collection=shape.get("collection", "col" + ascii_name(many)),
            singular=one,
            plural=many,
            gender=gender,
            title=shape["title"],
            fields=fields,
            source=self.source(self.lines[key], where, shape.get("sharepoint", ascii_name(many)), shape.get("size"),
                               key in self.later),
            **extra,
        )
        return self.entities[key]

    def cell(self, kind, value, line, where, parent=None):
        """A written value with the type of its field. A person may be written by name and a record by its title."""
        node = Node("text", value, line)
        if kind == "number":
            return self.number(node, where)
        if kind == "bool":
            return self.flag(node, where)
        if kind == "date":
            try:
                return date.fromisoformat(value).isoformat()
            except ValueError:
                return self.fail(line, where, f"{value!r} is not a date; write it as 2026-12-31")
        if kind == "person" and "@" not in value:
            return self.mails.get(value) or self.fail(
                line, where, f"{value!r} is not in users.sample{near(value, self.mails)}"
            )
        if kind == "record":
            ids = self.ids(parent)
            found = [i for i, title in ids if title == value or str(i) == value]
            return (
                found[0]
                if len(found) == 1
                else self.fail(
                    line,
                    where,
                    f"{value!r} is "
                    + (
                        "the title of several rows; write its ID"
                        if found
                        else f"not a row of {parent}{near(value, [title for _, title in ids])}"
                    ),
                )
            )
        return value

    def ids(self, key):
        """[(ID, title)] of the sample rows of an entity."""
        shape, out = self.shape[key], []
        for _, row in self.sample_rows(key):
            out.append(
                (
                    int(row["ID"]) if row.get("ID", "").isdigit() else max((i for i, _ in out), default=0) + 1,
                    row.get(shape.get("title"), ""),
                )
            )
        return out

    def sample_rows(self, key):
        shape = self.shape[key]
        if "table" not in shape:
            shape["table"] = (
                self.rows(shape["sample"], f"entities.{key}.sample", ["ID", *shape.get("fields", {})])
                if "sample" in shape
                else []
            )
        return shape["table"]

    def sample(self, key):
        """The load of the entity's collection, after telling every wrong cell of its sample rows."""
        shape, entity, rows, where = self.shape[key], self.entities[key], [], f"entities.{key}.sample"
        for line, row in self.sample_rows(key):
            made = {}
            for name, value in row.items():
                field = shape["fields"].get(name, {"type": "number"})
                made[name] = self.cell(field.get("type"), value, line, f"{where}, {name}", field.get("of"))
            right = BAD not in made.values()
            for item in entity.fields if entity is not BAD else ():
                if made.get(item.name) is not BAD:
                    try:
                        tpl_entity._seed_value(item, made.get(item.name))
                    except ValueError as problem:
                        right = self.fail(line, f"{where}, {item.name}", str(problem)) is not BAD
            for item in entity.fields if entity is not BAD else ():
                if item.calc:       # the row holds the result, also in the SharePoint copy
                    if item.name in made:
                        right = self.fail(line, f"{where}, {item.name}", "is worked out by the app; leave it out of the sample") is not BAD
                    made[item.name] = tpl_money.calc_value(item.calc, made, item._digits)
            if right:
                rows.append(made)
        self.typed[key] = rows
        return BAD if entity is BAD else self.call(self.lines[key], where, t.seed_records, entity, rows)

    def uses(self, key, app):
        """[(screen of the access table, lowest role)] of the people whose screens read the rows of an entity:
        its own screens, the ones of every record that points to it (they show its title) and, for who may delete a
        record it points to, the ones of that record (they count these rows before deleting)."""
        def opened(one, seen=()):
            found = {self.opens_row.get(one, "")}
            for child, shape in self.shape.items():
                if child not in seen and any(f.get("of") == one for f in shape["fields"].values()):
                    found |= opened(child, (*seen, one))
            return found

        # The Python and the formulas of the project can read any collection: then access is all that is asked.
        words = " ".join(map(str, [*app.get("formulas", {}).values(), *(item[k] for item in self.nav for k in ("visible", "action")),
                                   *(rule for e in self.entities.values() for rule in (e.can_edit, e.can_delete))]))
        if "custom" in app or re.search(rf"\b{self.entities[key].collection}\b", words):
            return [("", ROLES[0])]
        roles = {condition: role for role, condition in CAN.items()}
        parents = {f["of"] for f in self.shape[key]["fields"].values() if f.get("of")}
        return [*((screen, ROLES[0]) for screen in sorted(opened(key))),
                *((self.opens_row.get(parent, ""), roles.get(self.entities[parent].can_delete, ROLES[0])) for parent in sorted(parents))]

    # ---------------------------------------------------------------- screens
    def allowed(self, key):
        return {"allowed": self.opens[key]} if key in self.opens else {}

    def patterns(self, key):
        """(detail, form) of an entity: what the file says or, when it says nothing, the pattern that fits its size. A
        short record opens and is edited in a dialog over its list; a long one, or one with related rows, gets a screen."""
        shape, e = self.shape[key], self.entities[key]
        brief = e is not BAD and e.brief()
        given = shape.get("detail", {})
        linked = any(f.get("of") == key for other in self.shape.values() for f in other["fields"].values())
        detail = given and given.get("layout") or ("modal" if brief and not linked else "single")
        # A screen that already holds the form of its lines leaves the one of the record to a screen of its own.
        holds = any(self.home_of(child) == key for child in self.inside)
        return False if given is False else detail, shape.get("form") or ("modal" if brief and not holds else "page")

    def related(self, key, chosen=(), editable=False):
        """The rows that point to an entity, as detail_screen takes them. The ones without a section in the menu are written
        there, unless the file says no: that screen is their only place."""
        out = []
        for child, other in self.shape.items():
            for name, field in other["fields"].items():
                if field.get("of") == key:
                    given = {"title": capital(other["names"][1]), **(chosen[child] if child in chosen else {})}
                    if editable:
                        first = child not in {r["entity"].key for r in out}
                        given["edit"] = given.get("edit", child in self.inside and self.home_of(child) == key) and first
                        if given["edit"]:
                            given["blocking"] = self.related(child)
                    else:
                        given.pop("edit", None)
                    out.append(dict(entity=self.entities[child], field=name, **given, **self.allowed(child)))
        return out

    def only_inside(self):
        """The entities that people write inside the record they belong to: no section opens them, and one that has a
        screen of its own points to nothing else than what it can show."""
        opened = {item["key"] for item in self.nav}
        found = set()
        for key, shape in self.shape.items():
            if f"{key}List" in opened or key in self.reached:
                continue
            for parent in {f["of"] for f in shape["fields"].values() if f.get("of")}:
                chosen = (self.shape[parent].get("detail") or {}).get("related", {}).get(key, {})
                if self.patterns(parent)[0] not in ("modal", None, False) and chosen.get("edit", parent == self.home_of(key)):
                    found.add(key)
        return found

    def home_of(self, key):
        """The record that the rows of an entity belong to: the one of its first record field, as the order of its lines."""
        return next((f["of"] for f in self.shape[key]["fields"].values() if f.get("of")), None)

    def entity_screens(self, key):
        shape, e, line = self.shape[key], self.entities[key], self.lines[key]
        listed, detail = dict(shape.get("list", {})), shape.get("detail", {})
        layout, form = self.patterns(key)
        where, common = f"entities.{key}", dict(roles=self.roles, **self.allowed(key))
        opened = {"screen": None, "modal": "modal", "none": None}.get(form, "screen")
        own = dict(detail) if detail else {}
        chosen = own.pop("related", {})
        related = self.related(key, chosen, layout and layout != "modal")
        if key in self.inside:          # its rows live in the screen of their record: a list of their own would open from nowhere
            return
        for child in set(chosen) - {r["entity"].key for r in related}:
            self.fail(line, where + ".detail.related", f"{child!r} has no record field that points to {key}")
        rest = {} if detail is not False else dict(related=related) if related else {}
        if layout == "modal":
            if related:
                self.fail(line, where + ".detail", f"{key} has related rows ({', '.join(r['title'] for r in related)}), "
                          "which need the width of a screen; use layout single, tabs or panel")
                return
            if own.get("texts"):
                listed["texts"] = {**own["texts"], **listed.get("texts", {})}
        elif layout:
            own["layout"] = layout
        self.screens.append(
            self.call(
                line,
                where + ".list",
                t.list_screen,
                e,
                form=opened,
                detail="modal" if layout == "modal" else detail is not False,
                linked=key in self.linked,
                **listed,
                nav=self.nav,
                **common,
                **(rest if opened == "modal" else {}),
            )
        )
        if layout and layout != "modal":
            self.screens.append(
                self.call(line, where + ".detail", t.detail_screen, e, form=opened, related=related, nav=self.nav, **own, **common)
            )
        if opened == "screen":
            self.screens.append(
                self.call(
                    line,
                    where + ".form",
                    t.form_screen,
                    e,
                    layout=form,
                    **common,
                    **(dict(delete=True, **rest) if detail is False else {}),
                )
            )

    def home_pieces(self, node):
        """The arguments of home_screen: the figures, what waits for somebody and the charts of the first screen."""
        text, where = self.text, lambda n, w: n
        common = dict(title=text, of=self.one_of(*self.shape), where=where)
        def pieces(schema, need, kind):
            def read_it(n, w):
                if n.kind != "list":
                    return self.fail(n.line, w, "must be a list, one row for each piece")
                out = []
                for i, row in enumerate(n.value, 1):
                    at = f"{w}[{i}]"
                    got = self.take(row, at, {**common, **schema}, ("title", "of", *need))
                    key = got.pop("of", None)
                    if key is None or any(name not in got for name in need) or "title" not in got:
                        continue
                    if "where" in got:
                        got["where"] = self.where(key, got["where"], f"{at}.where")
                        if got["where"] is BAD:
                            continue
                    if "as" in got:
                        got["kind"] = got.pop("as")
                    if kind is tpl_home.Waiting:
                        got.update(self.opens_from_home(key))
                    made = self.call(row.line, at, kind, entity=self.entities[key], **got, **self.allowed(key))
                    if made is not BAD:
                        out.append(made)
                return out
            return read_it
        def icon(n, w):
            value = self.text(n, w)
            return value if value is BAD or lucide.known(value) else self.fail(n.line, w, f"{value!r} is not a Lucide icon{near(value, lucide.names())}")
        def sort(n, w):
            field, _, way = (n.value if n.kind == "text" else "").partition(" ")
            return (field, way or "asc") if way in ("", "asc", "desc") else self.fail(n.line, w, f"{way!r} is not an order; use asc or desc")
        before = len(self.problems)
        got = self.take(node, "home", dict(
            title=text, subtitle=text, texts=self.table(self.text_or_pair),
            figures=pieces(dict(icon=icon, sum=text, month=text, better=self.one_of("up", "down")), ("icon",), tpl_home.Figure),
            waiting=pieces(dict(sort=sort), (), tpl_home.Waiting),
            charts=pieces({"by": text, "sum": text, "as": self.one_of(*tpl_home.CHARTS), "better": self.one_of("up", "down")}, ("by",), tpl_home.Chart)))
        if len(self.problems) > before:
            return BAD
        return {"figures": [], "charts": [], "waiting": [], **got}

    def where(self, key, node, where):
        """{field: value} of a home piece, with yes and no as values."""
        if node.kind != "map":
            return self.fail(node.line, where, "must be {field: value}")
        fields, out = self.shape[key]["fields"], {}
        for name, value in node.value.items():
            if name not in fields:
                return self.fail(value.line, where, f"{name!r} is not a field of {key}{near(name, fields)}")
            if value.kind == "list":
                out[name] = [n.value for n in value.value]
            elif fields[name].get("type") == "bool":
                out[name] = self.flag(value, where)
            else:
                out[name] = value.value
        return BAD if BAD in [v for v in out.values() if not isinstance(v, list)] else out

    def opens_from_home(self, key):
        """How the home opens a record and its whole list."""
        self.reached.add(key)
        e, everything = self.entities[key], f"Navigate({self.entities[key].screen('List')})"
        detail, form = self.patterns(key)
        if detail == "modal":
            self.linked.add(key)
            opened = f"Set(var{e.key}Open, ThisItem.ID); {everything}"
        elif detail:
            opened = f"Set({e.var('Id')}, ThisItem.ID); Navigate({e.screen('Detail')})"
        else:
            opened = everything
        return dict(open=opened, all=everything)

    def welcome(self, node, texts):
        text = self.text
        if node is not None and node.kind == "map" and "entries" in node.value:
            self.fail(
                node.keys["entries"],
                "welcome",
                "'entries' does not go here: the welcome only greets and starts the app. Write the destinations in nav",
            )
            node.value.pop("entries")
        got = self.take(
            node,
            "welcome",
            dict(
                layout=self.one_of(*tpl_welcome.LAYOUTS),
                drawing=lambda n, w: self.take(n, w, dict(svg=self.svg, fill=text, alt=text), ("svg", "fill")),
                facts=self.many(self.one_of(self.extra[0])),
                request_access=text,
                start=text,
                texts=texts,
            ),
        )
        if got.get("layout", "split") == "split" and "drawing" not in got and "drawing" not in node.value:
            return self.fail(node.line, "welcome", "the split layout needs drawing: {svg, fill, alt}; without a drawing use layout: centered")
        if "drawing" in got:
            got["visual"] = got.pop("drawing")
        if "facts" in got:
            got["facts"] = [(name, f"myAccount.{name}") for name in got["facts"]]
        if "request_access" in got:
            got["request_access"] = self.action(got["request_access"])
        if "start" in got:
            got["texts"] = {**got.get("texts", {}), "start": got["start"]}
        return {**got, "start": tpl_base.start_action(self.nav)}

    def navigation(self, node, style=None):
        """The menu of every screen. Without nav it lists each entity and the users; every section must be in it. style:
        in the bar or at the side; when the file says nothing, at the side with groups or more sections than a bar holds."""
        rows, made, line = [], [], node.line if node else 1
        if node is None:
            for key, shape in self.shape.items():
                rows.append((1, dict(title=self.title_of(key), icon="table-2", open=key)))
            rows.append((1, dict(title=self.users_options.get("title", "Usuarios"), icon="users", open="users")))
        keys = dict(
            title=self.text,
            icon=self.text,
            open=self.one_of(*self.shape, "users", *(["home"] if self.home else [])),
            mail=self.text,
            action=self.formula,
            visible=self.condition,
            group=self.text,
        )
        for i, row in enumerate(node.value if node and node.kind == "list" else [], 1):
            got = self.take(row, f"nav[{i}]", keys, ("title", "icon"))
            kinds = [k for k in ("open", "mail", "action") if k in row.value] if row.kind == "map" else []
            if len(kinds) != 1:
                self.fail(row.line, f"nav[{i}]", "needs one of open, mail or action")
            elif kinds[0] in got:
                rows.append((row.line, got))
        if self.home and not any(got.get("open") == "home" for _, got in rows):      # the first section, so the app starts there
            home = self.home.value.get("title") if self.home.kind == "map" else None
            rows.insert(0, (line, dict(title=home.value if home and home.kind == "text" else "Inicio", icon="house", open="home")))
        for at, got in rows:
            target = got.get("open")
            if "icon" in got and not lucide.known(got["icon"]):
                self.fail(at, "nav", f"{got['icon']!r} is not a Lucide icon{near(got['icon'], lucide.names())}")
                got["icon"] = "table-2"
            if "title" not in got or "icon" not in got:
                continue
            screen = {"users": "Users", "home": "Home"}[target] if target in ("users", "home") else f"{target}List" if target else ascii_name(got["title"])
            visible = "isAdmin" if target == "users" else self.opens.get(target, "hasAccess")
            action = got.get("action") or (self.action(got["mail"]) if "mail" in got else f"Navigate(scr{screen})")
            if action is BAD:
                continue
            made.append(
                dict(key=screen, title=got["title"], icon=got["icon"], action=action, visible=got.get("visible", visible),
                     group=got.get("group"))
            )
        opened = {got.get("open") for _, got in rows}
        parents = {f.get("of") for shape in self.shape.values() for f in shape["fields"].values()} - {None}
        for key, shape in self.shape.items():
            owned = any(f.get("of") for f in shape["fields"].values()) and shape.get("detail") is not False
            if key not in opened and not (owned and parents):
                self.fail(line, "nav", f"nothing opens {key}: add {{title, icon, open: {key}}}")
        if "users" not in opened:
            self.fail(line, "nav", "nothing opens the users screen: add {title, icon, open: users}")
        style = style or ("side" if len(made) > tpl_base.MOST_IN_BAR or any(item["group"] for item in made) else "bar")
        return self.call(line, "nav", t.navigation, made, style, self.name) if made else BAD

    def title_of(self, key):
        shape = self.shape[key]
        names = shape.get("names") or [key, key]
        return shape.get("list", {}).get("title") or capital(names[1] if len(names) > 1 else names[0])

    def formula(self, node, where):
        value = self.text(node, where)
        return (
            value
            if value is BAD
            else value[1:].strip() if value.startswith("=") else self.fail(node.line, where, "a formula starts with =")
        )

    def action(self, value):
        """A formula, or a mail to support with this subject."""
        if value.startswith("="):
            return value[1:].strip()
        if not self.support:
            return self.fail(1, "support", "is missing: the mail address that receives the messages")
        if not MAIL.fullmatch(self.support):
            return self.fail(1, "support", f"{self.support!r} is not a mail address")
        return f'Launch({tpl_base.q("mailto:" + self.support + "?subject=")} & EncodeUrl({tpl_base.q(value)}))'

    def custom(self, node, where):
        """A screen of the app's own: file.py:function, which receives this app and returns the screen."""
        got = self.take(node, where, dict(screen=self.text, python=self.text), ("screen", "python"))
        file, _, function = got.get("python", "").partition(":")
        path = (self.root / file).resolve()
        if not path.is_relative_to(self.root.resolve()):
            return self.fail(node.line, where, f"{file} is outside the folder of the spec")
        if not path.is_file():
            return self.fail(node.line, where, f"the file {file} does not exist beside the spec")
        if not self.allow_custom:
            return self.fail(
                node.line,
                where,
                f"{file} is Python code of this project and was not run; read it and, if you trust it, add --allow-custom",
            )
        module = importlib.util.module_from_spec(
            spec := importlib.util.spec_from_file_location(Path(file).stem, self.root / file)
        )
        spec.loader.exec_module(module)
        if not hasattr(module, function):
            return self.fail(
                node.line,
                where,
                f"{file} has no function {function!r}{near(function, [n for n in vars(module) if n[0] != '_'])}",
            )
        made = getattr(module, function)(
            SimpleNamespace(roles=self.roles, entities=self.entities, conditions=self.conditions, nav=self.nav)
        )
        if made["name"] != got["screen"]:
            self.fail(node.line, where, f"{function} returns {made['name']}, not {got['screen']}")
        self.screens.append(made)


def capital(plural):
    return plural[:1].upper() + plural[1:]


WORDS = {
    "es": dict(
        app="Aplicación",
        roles="Roles",
        people="personas de muestra",
        nav="Menú",
        rows="filas de muestra",
        opens="Quién entra",
        edits="Quién crea y edita",
        deletes="Quién elimina",
        all="todos los que tienen acceso",
        minimum="{} o superior",
        part="Pertenece a",
        fields="Datos",
        must="obligatorio",
        only="único",
        list="Lista",
        detail="Detalle",
        form="Formulario",
        none="no",
        own="Pantallas propias",
        table="tabla",
        cards="tarjetas",
        compact="filas compactas",
        single="una columna",
        tabs="pestañas",
        panel="con panel lateral",
        page="página",
        steps="por pasos",
        modal="ventana sobre la lista",
    ),
    "en": dict(
        app="App",
        roles="Roles",
        people="sample people",
        nav="Menu",
        rows="sample rows",
        opens="Who opens it",
        edits="Who creates and edits",
        deletes="Who deletes",
        all="everyone with access",
        minimum="{} or above",
        part="Belongs to",
        fields="Data",
        must="required",
        only="unique",
        list="List",
        detail="Detail",
        form="Form",
        none="no",
        own="Own screens",
        table="table",
        cards="cards",
        compact="compact rows",
        single="one column",
        tabs="tabs",
        panel="with a side panel",
        page="page",
        steps="in steps",
        modal="dialog over the list",
    ),
}


def summary(app, lang):
    """The app in plain words, line by line."""
    w, labels = WORDS[lang], dict(app.roles)

    def who(condition):
        role = next((r for r, c in CAN.items() if c == condition), None)
        if role == ROLES[-1]:
            return labels[role]
        return w["all"] if role == ROLES[0] else w["minimum"].format(labels[role]) if role else condition

    yield f"{w['app']}: {app.name} · {w['roles']}: {', '.join(labels.values())} · {len(app.people)} {w['people']}"
    yield f"{w['nav']}: " + ", ".join(item["title"] for item in app.nav)
    for key, e in app.entities.items():
        shape, access = app.shape[key], app.conditions.get(app.opens.get(key))
        lowest = next((r["RolMinimo"] for r in app.matrix if access == t.screen_access(r["Pantalla"])), ROLES[0])
        yield f"\n{capital(e.texts['count_many'])} ({len(app.sample_rows(key))} {w['rows']})"
        yield f"  {w['opens']}: {who(CAN[lowest])}. {w['edits']}: {who(e.can_edit)}. {w['deletes']}: {who(e.can_delete)}."
        parents = [f.parent.texts["count_one"] for f in e.fields if f.parent]
        if parents:
            yield f"  {w['part']}: {', '.join(parents)}"
        fields = [f.label + (f" ({w['only']})" if f.unique else "") + ("*" if f.required else "") for f in e.fields]
        yield f"  {w['fields']}: {', '.join(fields)}. * {w['must']}"
        detail, form = app.patterns(key)
        shown = w[detail] if detail else w["none"]
        listed = w[shape.get("list", {}).get("layout", "table")]
        yield f"  {w['list']}: {listed} · {w['detail']}: {shown} · {w['form']}: {w[form]}"
    own = [node["screen"] for node in app.tree.plain().get("custom", [])]
    if own:
        yield f"\n{w['own']}: {', '.join(own)}"


AMOUNT = re.compile(r"\b(monto|precio|importe|costo|total|subtotal|presupuesto|amount|price|cost|budget)\b", re.I)


def ideas(app):
    """What the kit can do for this app and the file does not use, one line each. Nothing for an app that needs none."""
    if len(app.shape) > START_LISTS and not app.home:
        yield (f"{len(app.shape)} lists and no home: ask what each role looks for first and write it in home "
               "(references/complex-ui.md)")
    if app.nav.style == "side" and not any(item.get("group") for item in app.nav):
        yield "a side menu without groups: give each section its group"
    for key, e in app.entities.items():
        plain = [f.name for f in e.fields if f.kind == "number" and not f.style and AMOUNT.search(re.sub(r"(?<=[a-z])(?=[A-Z])", " ", f.name))]
        if plain:
            yield f"entities.{key}: {', '.join(plain)} looks like an amount: type: money writes it with its currency"


def connect(path, out, lang, allow_custom=False):
    """The app over SharePoint lists, with what is needed to create them. Returns the exit code."""
    app = Spec(path, sharepoint=True, allow_custom=allow_custom)
    if app.problems:
        return report(app)
    yaml_path, controls = write(app, out / "output/sharepoint")
    made = spec_sharepoint.write(app, out / "docs", f"output/sharepoint/{yaml_path.name}", lang)
    print(f"{controls} controls -> {yaml_path}")
    print(f"{len(made)} lists -> {out / 'docs/connect-sharepoint.md'}", flush=True)
    return 1 if validate(yaml_path) else 0


def preview(app, out, lang):
    """The page to approve, made from the same YAML that build writes. Returns the exit code."""
    if importlib.util.find_spec("yaml") is None:
        print("NOT written: the preview needs PyYAML (pip install pyyaml)")
        return 1
    import preview as page

    with tempfile.TemporaryDirectory() as folder:
        path, controls = write(app, Path(folder))
        made = page.write(path, out / "preview.html", title=app.name, roles=dict(app.roles), lang=lang)
    print(f"{controls} controls -> {made}")
    return 0


def report(app):
    for line, where, message in sorted(app.problems, key=lambda p: p[0]):
        print(f"{app.path.name}:{line}: {where + ': ' if where else ''}{message}")
    print(f"{len(app.problems)} problem{'s' * (len(app.problems) != 1)}; nothing was written")
    return 1


def write(app, out):
    """Writes the app into a folder. Returns the path of its YAML and the number of controls."""
    path = Path(out) / f"{ascii_name(app.name) or 'App'}.pa.yaml"
    project_tree.check_write(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    controls = pb.write_app(app.screens, path, app.init, palette=app.palette, lang=app.language, decimal_comma=app.decimal_comma)
    return path, controls


def validate(path, *options):
    """Strict validation of a written app. Returns its exit code; None when PyYAML is missing."""
    if importlib.util.find_spec("yaml") is None:
        print("NOT validated: validate.py needs PyYAML (pip install pyyaml)")
        return None
    checker = kit_paths.CORE / "validate/validate.py"
    return subprocess.run([sys.executable, str(checker), "--strict", *options, str(path)]).returncode


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check", "summary", "preview", "build", "sharepoint"))
    parser.add_argument("spec", type=Path)
    parser.add_argument("--out", type=Path, help="folder that receives the result")
    parser.add_argument("--lang", choices=WORDS, default="es", help="language of the summary, the preview and the guide")
    parser.add_argument("--allow-custom", action="store_true",
                        help="run the Python files named in custom; only for a project you trust, after reading them")
    args = parser.parse_args(argv)
    try:
        project_tree.check_write(args.spec)
        return run(args)
    except project_tree.TreeError as problem:
        print(f"{problem}\nnothing was written")
        return 1


def run(args):
    root = project_tree.spec_root(args.spec)
    app = Spec(args.spec, allow_custom=args.allow_custom)
    if app.problems:
        return report(app)
    if args.command in ("preview", "build", "sharepoint"):
        project_tree.check_project_links(args.out or root)
    if args.command == "sharepoint":
        return connect(args.spec, args.out or root, args.lang, args.allow_custom)
    if args.command == "summary":
        print("\n".join(summary(app, args.lang)))
        return 0
    if args.command == "check":
        print(f"{args.spec.name}: no problems, {len(app.screens)} screens")
        for idea in ideas(app):
            print("idea: " + idea)
        return 0
    if args.command == "preview":
        return preview(app, args.out or root / "design", args.lang)
    path, controls = write(app, args.out or root / "output")
    print(f"{controls} controls -> {path}", flush=True)
    return 1 if validate(path) else 0


if __name__ == "__main__":
    sys.exit(main())
