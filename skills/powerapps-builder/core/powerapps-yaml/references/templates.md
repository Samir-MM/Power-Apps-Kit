# Screen templates

A template builds a whole screen (welcome, users, record list, record detail, create/edit) with one short call, in the app's own style. It is made of component library controls, so it already meets "Library components only"; it brings its icons, its states without data or permission, and both themes. This file is enough to build an app with them. For a whole app of records do not call them by hand: write an app spec (`app-spec.md`). For their parameters, run from the YAML guide's directory:

```sh
python3 library/templates/templates.py          # the templates that exist, with their layouts
python3 library/templates/templates.py list     # signature, parameters, text keys and example; also for any function below
```

## Use one or not

| Situation for one agreed screen | Do |
|---|---|
| It is an entry screen, user management, or the list, detail or form of a record type | Use the template |
| A reference image or an approved mock defines a different structure | Build it from components (`references/app-kit.md`) |
| The first screen of an app with several lists: figures, what waits, charts | Use the `home` template |
| Calendar, board, plan, another kind of dashboard, wizard over several record types | Build it from components, inside `shell(...)` (see "Custom screens"). `python3 library/components/choose.py <need>` names the component: `EventCalendar`, `KanbanBoard`, `Gantt`... |
| Two or more sections | Pass the same `nav` to the lists, the details and the users: their bar shows it. `navigation(items, "side")` puts it at the left, for seven or more sections or for groups |
| Existing app | A template needs the shared state of `app_state`. Without it, build the screen from components |

Decide screen by screen: an app may use every template, one, or none. Do not ask the user about templates; they are how a screen is built, not a requirement. Never edit a template or copy its code to change one app: use its parameters, or build that screen from components.

## Layouts

Take the layout from the brief (device, volume, how people compare records). Do not repeat the same set in every app.

| Template | Function, screen | Layouts |
|---|---|---|
| `welcome` | `welcome_screen`, `scrWelcome` | `split`: brand panel with a drawing (`visual`) beside the account, with up to three figures as pills over the tagline (`stats`). `centered`: one card. Both have one button that starts the app, never a menu |
| `users` | `users_screen`, `scrUsers` | `table`: the default for every app. `cards`: only when the user asks for cards |
| `home` | `home_screen`, `scrHome` | `home`: figures, the records that wait for the person, and charts chosen by the type of the field |
| `list` | `list_screen`, `scr<Key>List` | `table`: compare columns. `cards`: few facts per record, phones. `compact`: long lists that are scanned |
| `detail` | `detail_screen`, `scr<Key>Detail`; `detail_dialog`, a layer | `single`: a document in one column. `tabs`: much to read, or several related lists. `panel`: status, people and dates in a side card. `detail_dialog`: a short record without related rows, over the list |
| `form` | `form_screen`, `scr<Key>Form`; `form_dialog`, a layer | `page`: every section at once. `steps`: long forms with two or more sections. `form_dialog`: the default up to 14 fields, without leaving the list |

**Dialog or screen:** up to 14 fields (two long at most), pass `form="modal"` to the list and the detail, and `detail="modal"` to the list when no other entity points to the record; then there is no `detail_screen` nor `form_screen`. Use the screens when the user asks for them, for a longer record or for related rows. `entity.brief()` answers it. An app spec decides it alone.

## Build order

1. `app_look(light, dark, canvas=, radii=, font=)`: colors, corners and font of the brand. Missing colors take the kit's defaults. Buttons write white on `primary`: under 4.5:1 every primary button gives a contrast warning, so choose a darker `primary` for a pale brand color. The dark mode's `primary` is also the focus ring of the inputs: it needs 3:1 against the dark surface (`#2563EB` passes, `#1D4ED8` does not).
2. `entity(...)` with `field_def(...)`: one definition per record type, shared by its list, detail and form.
3. `app_state(look, people=, extra_field=, tester=, loads=[seed_records(entity, rows)])`: **before building any screen**, because controls read the theme and icons it registers.
4. The screens, then `pb.write_app(screens, path, init, palette=look["light_hex"])` in the order welcome, users, business screens. It adds the installation guide and numbers the screens; write names in formulas without the number (`Navigate(scrOrderList)`).
5. `python3 validate/validate.py --strict <file>`.

The app runs on sample collections until the user connects data, and `tester` makes the signed-in person an Admin for the demo only. Strict validation is not Studio: report the screens as pending until the user confirms them there.

## Complete app

`src/build_app.py` of a project. Replace `<skill-root>` with the installed skill folder.

<!-- run: app -->
```python
import sys
from pathlib import Path

sys.path.insert(0, "<skill-root>/core/powerapps-yaml")
import kit_paths  # noqa: F401  makes the next imports work
import pa_build as pb
from templates import (app_look, app_state, detail_screen, entity, field_def, form_screen, list_screen, navigation, screen_access,
                       seed_records, start_action, users_screen, welcome_screen)

ROLES = [("Lector", "Consulta"), ("Editor", "Operaciones"), ("Admin", "Administración")]   # fixed keys, own labels
SITES = ("Sede", ["Lima", "Cusco"])     # the app's own column of colUsuarios

look = app_look(
    dict(primary="#1D4ED8", primaryHover="#1E40AF", primarySoft="#EFF6FF", primaryText="#1E40AF", primaryEdge="#BFDBFE"),
    dict(primary="#2563EB", primaryHover="#1D4ED8", primarySoft="#172554", primaryText="#93C5FD", primaryEdge="#1E3A8A"),
    canvas=("#F8FAFC", "#0B1120"), radii=(4, 8, 12))

orders = entity(
    key="Order", collection="colPedidos", singular="pedido", plural="pedidos", gender="m",
    title="Codigo", subtitle="Cliente", status="Estado", fields=[
        field_def("Codigo", "Código", "text", required=True, unique=True, max_length=20),
        field_def("Cliente", "Cliente", "text", required=True),
        field_def("Estado", "Estado", "choice", initial="Pendiente",
                  options={"Pendiente": "warning", "En ruta": "info", "Entregado": "success"}),
        field_def("Entrega", "Fecha de entrega", "date"),
        field_def("Responsable", "Responsable", "person"),
        field_def("Notas", "Notas", "long", section="Observaciones")],
    can_edit="varRank >= 2", can_delete="isAdmin")

init = app_state(
    look, extra_field=SITES,
    screens=[dict(Pantalla="Pedidos", Descripcion="Registro", RolMinimo="Lector", Fijo=False),      # the access matrix
             dict(Pantalla="Usuarios", Descripcion="Personas y roles", RolMinimo="Admin", Fijo=True)],
    formulas={"opensOrders": screen_access("Pedidos")}, tester=dict(Sede="Lima", Color="#4F46E5"),
    people=[dict(Nombre="Ana Ríos", Correo="ana@example.com", Sede="Cusco", Rol="Editor", Activo=True, Color="#0F766E")],
    loads=[seed_records(orders, [
        dict(Codigo="P-001", Cliente="Comercial Andina", Estado="En ruta", Entrega="2027-01-15", Responsable="ana@example.com"),
        dict(Codigo="P-002", Cliente="Textiles Sur", Estado="Pendiente", Notas="Llamar antes de entregar")])])

nav = navigation([       # the menu inside the app; the welcome only starts it
    dict(key="OrderList", title="Pedidos", icon="package", action="Navigate(scrOrderList)", visible="opensOrders"),
    dict(key="Users", title="Usuarios", icon="users", action="Navigate(scrUsers)", visible="isAdmin")])

screens = [
    welcome_screen(app_name="Pedidos", tagline="Los pedidos del equipo en un solo lugar.", layout="centered", roles=ROLES,
                   logo_icon="LogoMark", start=start_action(nav)),
    users_screen(title="Usuarios", subtitle="Personas y roles", layout="table", nav=nav, roles=ROLES, extra_field=SITES),
    list_screen(orders, allowed="opensOrders", layout="table", filters=["Estado", "Entrega"], sort=("Entrega", "desc"), form="screen",
                nav=nav, roles=ROLES),
    detail_screen(orders, allowed="opensOrders", layout="panel", form="screen", nav=nav, roles=ROLES),
    form_screen(orders, allowed="opensOrders", layout="page", roles=ROLES),
]

output = Path(__file__).resolve().parents[1] / "output/Pedidos.pa.yaml"
output.parent.mkdir(exist_ok=True)
pb.write_app(screens, output, init, palette=look["light_hex"])
```

## What each part expects

- **Roles**: `Rol` stores `Lector`, `Editor` or `Admin`; `roles` gives their labels. Formulas may use `varRank` (0 to 3), `hasAccess`, `isAdmin`, `varMe` (`User()`: `FullName`, `Email`) and `myAccount` (the person's row of `colUsuarios`, with your extra column: `facts=[("Sede", "myAccount.Sede")]`).
- **People**: `extra_field` is `(column, [options])`, the same in `app_state` and `users_screen`, with a column `colUsuarios` does not have. Records store the mail, so the users screen never changes it: for a new mail, add a person and deactivate the old one.
- **Entity**: `key` is one ASCII word and prefixes screens, controls and variables, so several entities live in one app. Kinds: `text`, `long`, `number`, `date`, `choice`, `person` (stores the mail), `bool`, `record` (its parent: `field_def("PedidoID", "Pedido", "record", entity=orders)` stores the ID, and everyone chooses and reads the title; mark the title or the subtitle `unique`, and load every parent: one that is not in the collection counts as deleted; in the sample rows give each parent an explicit `ID`, because `app_state` refuses a record without its parent). `section` groups fields in the form and the detail. `texts={"date_format": "mm/dd/yyyy"}` changes how dates are shown, not how they are typed.
- **Opening a record**: the list creates and edits through its `form`: `"screen"` needs `form_screen(entity)` among the screens, `"modal"` brings `form_dialog` by itself, `None` is read only. `detail=True` (default) opens `scr<Key>Detail` and needs `detail_screen(entity)` with the same `form`; `detail="modal"` brings `detail_dialog` by itself; `detail=False` opens the form, which is then where the record is deleted: `"modal"` adds it by itself, `form_screen` needs `delete=True`; both take `related`. A button of your own that creates a record uses `action=orders.open_new()` and `visible=orders.can_edit`: `Navigate(scrOrderForm)` would open the last record. With the access matrix connected ask for both, `visible="opensOrders && varRank >= 2"`, or it leads to a form without permission.
- **Related rows**: `detail_screen(orders, related=[dict(entity=lines, field="PedidoID", title="Entregas")])` lists, read only, the rows whose `record` field `PedidoID` points to the record (a number field with its ID also works). A record with rows there cannot be deleted, so name every collection that points to it. Optional: `columns=["Guia", "Fecha"]` chooses the fields, and `allowed="opensLines"` hides the rows, not the block on deleting. From four related lists on, or with a long form, use `form="screen"`: `"modal"` adds the whole form to the detail, and above 300 controls strict validation warns. `edit=True` writes the lines of a record there, one after another, with their `total`: one list per detail, and a form on its own screen for the record.
- **Home**: `figures = [Figure(...)]`, `charts = [Chart(...)]` and `waiting = [Waiting(...)]` read an entity each. `home_data(figures, charts)` gives (formulas, icons) for `app_state`, before the screens; then `home_screen(...)`, and an item with the key `Home` first in the menu.
- **Side menu**: `navigation(items, "side", "<App>")`, the same object in `app_state(menu=...)` and in the `nav` of every screen.
- **Navigation**: `navigation([dict(key, title, icon, action, visible)])`; `key` is the subject of the screen (`"OrderList"`, `"Users"`), `icon` a Lucide name. The bar turns into a "Menú" button when the items do not fit. A detail keeps its way back above the content; a form has only the way back, which asks before losing changes. `start_action(nav)` opens the first screen the person may see.
- **Leaving**: `back` is each screen's own way out. `exit` is where "Salir de la app" and the button of the no-permission notice go. Without `scrWelcome`, pass your own `exit` to every template, and `back` to the list and the users.
- **Access matrix**: every users screen has it below the people, and the validator warns without it. It needs `screens=[dict(Pantalla="Pedidos", Descripcion="Registro", RolMinimo="Lector", Fijo=False)]` in `app_state`, every row with the four keys; `Fijo=True` locks the row. It decides only where you connect it: name the condition, `app_state(formulas={"opensOrders": screen_access("Pedidos")})`, and put `"opensOrders"` in `visible` of its `nav` item and `allowed` of the list, detail and form, and of the `related` lists that show those records. A screen without a row is closed to everyone. The users item keeps `visible="isAdmin"`. Say also who reads the rows, so that nobody else downloads them: `seed_records(orders, rows).only(("Pedidos", "Lector"))`, one `(row of the matrix, lowest role)` per screen that shows them. Include the screens of the records that point to them, which show their title, and the ones of the records they point to with the role that deletes there, which counts them first. Without `.only`, everyone with access reads them.
- **SharePoint**: `entity(..., source=Source("Pedidos", 2000))` makes a record write to that list first; `loads=load_records(entity)` reads it, in pages over 500 rows, and `app_state(sources={"colUsuarios": Source("Usuarios")})` does the same for people and access. An app spec sets all of it and creates the lists (`app-spec.md`).
- **Release notes**: `versions=[dict(Version="1.0", Fecha="2027-01-15", Tipo="Nuevo", Cambios=["..."])]` in `app_state` and `versions=<how many>` in `welcome_screen`. `Tipo` is any word; `Nuevo` and `Corregido` have their own color, the rest share one.
- **Icons**: tinted, `GridOn`, `EditOn`, `UsersOn`, `EyeOn`, `ShieldOn`; white, for a primary button, `Plus`, `ArrowWhite`, `ExtWhite`, `CheckWhite`. The rest are in `app_kit.ICONS`. Add yours with `app_state(look, icons={"Truck": (kit.lucide_icon("truck"), "PrimaryText")})`, or `"White"`, and `import app_kit as kit`. `LogoMark` there replaces the placeholder logo.
- **Texts**: neutral Spanish by default. `texts={key: value}` replaces any of them in each template; words about the record (`new`, `save`, `empty`...) go in `entity(texts=...)`. Keep each value's shape: a pair stays a pair and `{holes}` stay. For another language, replace them all, also `load_failed` in `app_state`.

## Custom screens

`tpl_base.shell` gives a custom screen the same bar, access states and margins. Build its sections with `app_kit`. A dialog of an entity goes in `layers`, with `close_dialog` in `on_visible`; `list_screen` and `detail_screen` with `form="modal"` already do both. Add this screen to `screens` and an item to `nav`; with `nav=nav, active=<its key>, current=True` it shows the menu.

<!-- run: custom -->
```python
import app_kit as kit
import tpl_base as base
from templates import form_dialog
from tpl_form import close_dialog

new = kit.icon_button("New", "Plus", "Nuevo pedido", orders.open_new("modal"), "primary", 164, 40)
total = kit.T("lblTotal", '="Pedidos registrados: " & CountRows(colPedidos)', "Heading")
summary = base.shell(
    "scrSummary", "Summary", template="summary", back="Navigate(scrWelcome)", roles=ROLES, texts=base.TEXTS,
    sections=[base.title_row("Resumen", "Estado del registro", new, shown=orders.can_edit),
              base.stretch(kit.fit(kit.card_props(kit.V("conTotal", [total], pad=(16, 16, 16, 16)))))],
    layers=[form_dialog(orders)], on_visible=close_dialog(orders))
```
