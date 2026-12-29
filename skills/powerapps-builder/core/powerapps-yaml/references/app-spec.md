# App spec: one short file, the whole app

For an app of records (welcome, users, lists, details, forms), create the project folder (`build/project_tree.py new`, `../../../references/project-structure.md`), write `src/app.spec.yaml` and let the kit build the rest beside `src/`. Files the spec names, like `assets/logo.svg`, start at the project folder. Run the commands from this skill's `core/powerapps-yaml` with the full path of the spec. Do not write a Python build, an HTML mock or a sample-data script for it. The commands say what is wrong with the file and its line, so this page and the example are all you need to read. Build from templates (`templates.md`) or components when a reference image or approved mock defines another structure.

```bash
python3 library/spec/app_spec.py check      src/app.spec.yaml   # every problem at once
python3 library/spec/app_spec.py summary    src/app.spec.yaml   # the app in plain words: confirm it with the user (--lang es|en)
python3 library/spec/app_spec.py preview    src/app.spec.yaml   # design/preview.html: the real app running in a browser, to approve
python3 library/spec/app_spec.py build      src/app.spec.yaml   # output/: YAML, Formulas and OnStart on sample data, strictly validated
python3 library/spec/app_spec.py sharepoint src/app.spec.yaml   # output/sharepoint/, docs/connect-sharepoint.md, CSV and list script
```

Order: interview → spec and `docs/inventory.yaml` → `check` and `check_inventory.py --plan` → summary with its differences → user confirms → preview and build → `check_inventory.py` on the preview and the other checks of step 5 of `flow-a-build.md` → user approves the preview → the same app is handed over → paste in Studio → sharepoint when the user wants real data. A change is one edit in the spec and the same commands again. Never edit what they write.

The inventory is step 2 of `../../../references/flow-a-build.md`. Here it lists what the brief asks for and the look the user chose; the welcome and the users screen need no view. A piece that a template draws is `component: "custom: table of the list template"`, and its control is in the built YAML. Every screen comes out at once, `custom` screens included, and the user approves the preview of the complete app.

## Example

```yaml
app: Taller
tagline: Equipos y revisiones en un solo lugar.
support: soporte@example.com
roles: {Lector: Consulta, Editor: Técnico, Admin: Jefatura}
brand:
  light: {primary: "#0F766E", primaryHover: "#0B5C56", primaryText: "#0B5C56"}
  dark: {primary: "#0F766E", primaryHover: "#0B5C56", primaryText: "#7FE3D3"}
welcome:
  layout: centered
nav:
  - {title: Equipos, icon: wrench, open: Machine}
  - {title: Revisiones, icon: clipboard-check, open: Check}
  - {title: Usuarios, icon: users, open: users}
  - {title: Ayuda, icon: mail, mail: Ayuda con Taller}
users:
  title: Usuarios
  subtitle: Personas y roles
  field: {Area: [Planta, Oficina]}
  sample: |
    Nombre | Correo | Area | Rol
    Ana Soto | ana@example.com | Planta | Admin
    Luis Vera | luis@example.com | Oficina | Editor
entities:
  Machine:
    names: [equipo, equipos, m]
    title: Codigo
    status: Estado
    fields:
      Codigo: {label: Código, type: text, required: yes, unique: yes, max: 10}
      Estado: {type: choice, required: yes, initial: Activo, options: {Activo: success, Baja: neutral}}
      Encargado: {type: person}
      Compra: {label: Fecha de compra, type: date}
    list: {columns: [Estado, Encargado, Compra], filters: [Estado]}
    sample: |
      Codigo | Estado | Encargado | Compra
      EQ-1 | Activo | Ana Soto | 2026-01-15
      EQ-2 | Baja | |
  Check:
    names: [revisión, revisiones, f]
    title: Folio
    fields:
      Folio: {type: text, required: yes, max: 10}
      EquipoID: {label: Equipo, type: record, of: Machine, required: yes}
      Conforme: {type: bool}
    form: modal
    sample: |
      Folio | EquipoID | Conforme
      R-1 | EQ-2 | sí
```

## Keys

Anything not listed as required can be left out: the template decides.

- **App**: `app`, `tagline`, `roles` (labels for Lector, Editor, Admin) required. `support` (mail), `formulas` ({name: formula}), `language` (what the user answered: `es` by default, or `en`; it sets the setup screen; the other texts are the ones of the spec and `texts`), `currency` (a code such as `PEN`, `USD`, `EUR`, `MXN`, `COP`, `CLP`: how every `money` field is written, `S/ 1,840.00`), `decimals` (`comma` or `point`, how the user's Power Apps writes 1,5: it decides the separators of the code to paste; left out, `comma` with `es` and `point` with `en`).
- **brand**: `color: "#RRGGBB"` is enough: the kit works out one that reads in each mode, and its tints. For a brand book, `light` and `dark` instead, each {color name: "#RRGGBB"}; missing colors come from the kit palette. `logo` (SVG file; it shows in the welcome and in the bar of every screen, so it must read on the light and the dark surface), `canvas` [light, dark], `corners` [S, M, L], `font`.
- **welcome**: required; it greets, says the role and has one button that starts the app, never a menu. `layout: split | centered`; `split` also takes `drawing: {svg, fill, alt}`. `start` (text of the button), `facts` [users column], `request_access` (mail subject).
- **nav**: the menu in the bar of every list, detail and the users screen; each person sees what their role opens, and the button of the welcome opens the first one. Rows `{title, icon, visible}` with one of `open` (entity or `users`), `mail` (subject), `action` (`=formula`); icon is a Lucide name. Left out, it lists every entity and the users. A section nobody can reach is an error, except the lines of a record. `group` puts a section under a name in the side menu; write the ones of a group together.
- **menu**: `bar` or `side`. Left out, at the side with groups or with more than six sections.
- **home**: the first screen of an app with several lists. Left out, there is none. `title`, `subtitle` and at least one of these, each row `{title, of}` with an entity in `of`; a person sees only the rows of the lists that they open.
  - `figures` (up to 4): `icon` required; `where`; `sum` (a number field; without it, the rows are counted); `month` (a date field: this month until today, against the same days of the one before); `better: up | down`.
  - `waiting` (up to 3): `where`, `sort`. The first five records; tapping one opens it.
  - `charts` (up to 4): `by` required; `sum`, `where`, `better`. The kind comes from the field: a date gives a line by month, a choice of up to five a donut, the rest a ranking. `as: columns | ranking` changes it where it fits.
  - `where` is {field: value}: a choice takes one or several options, a person `me` or `empty`, a bool yes or no, a date `overdue`, `today`, `week`, `month` or `empty`.
- **reads**: `start` or `screen`. Left out, an app with more than three lists reads each one when somebody opens a screen that shows it, and not all of them at the start.
- **motion**: yes or no. Left out, yes only with a home or a side menu (`motion.md`).
- **users**: `title`, `subtitle`, `field` ({column: [options]}), `sample` required. `layout: table` (default; `cards` only when the user asks), `tester`, `size`, `sharepoint`.
- **access**: rows `{screen, description, role, fixed, opens}`; the lowest role that opens each screen, a table editable in the users screen. Left out, every section starts open to all roles. **news**: rows `{version, date, kind, changes}`.
- **entities.<Key>** (English, singular): `names` [singular, plural, m or f], `title` (field) and `fields` required.
  - `subtitle`, `status` (fields); `edit`, `delete` (lowest role).
  - `list: {layout, title, subtitle, columns, filters, sort, texts}`, `detail: {layout: single | tabs | panel | modal, related, texts}` or `no`, `form: page | steps | modal | none`. **Leave out `layout` and `form` unless the user asks for a pattern:** up to 14 fields the record opens and is edited in a modal over its list; a longer one, or the detail of one with related rows, gets a screen. The rows of other entities that point here appear in the detail by themselves.
  - **Lines of a record** (the products of an order): an entity with a `record` field and no section in `nav` is written inside the record of its first `record` field, one after another, with its total. `detail.related: {<Entity>: {title, columns, edit, total}}` changes it: `edit: yes | no`, and `total`, the number field added up at the bottom.
  - `size` (rows expected; over 500 the app reads the list in pages, up to 5000) and `sharepoint` (list name, one word).
- **Field**: `type` required: text, long, number, money, percent, date, choice, person, record, bool. A `money` field may name its own `currency`. `calc` (a sum or product of other number fields, `Cantidad * Precio`) works the value out while the person types; nobody writes it. `label`, `required`, `unique`, `min`, `max`, `options` (list, or {option: tone}), `initial`, `hint`, `section`, `of` (entity of a `record`).
- **sample**: `|` between cells, first row the columns. A person is written by name, a parent by its title, a date as 2026-01-31.
- **texts**: replaces any text of a template; the keys are in the `TEXTS` of its file. **custom**: list of `{screen, python}`, extra screens built with the kit. `python` is `file.py:function` inside the project, and its code runs on this computer: every command needs `--allow-custom`. Add it for files you wrote in this project; for a project that came from someone else, read the files, tell the user what they do and wait for their yes.

Give each app its own layouts, colors, icons and words. An image or a brand decides them before any default.

## Limits

- The preview runs the same formulas and sizes as the app; fonts, native pickers and rendering belong to Studio. Its bar counts what it could not reproduce: report it.
- More than 5000 rows, approvals across several people, or a screen that is not a home, list, detail or form: build that screen with the kit (`custom`) or from components.
- A role in the app hides actions and decides which lists are read; it does not protect a list. The script leaves the lists of users and access editable only by administrators, and `docs/connect-sharepoint.md` tells the user what is left to them.
- With `custom` screens, or `formulas` that name a collection, everyone with access reads those lists: the kit cannot know who needs them.
