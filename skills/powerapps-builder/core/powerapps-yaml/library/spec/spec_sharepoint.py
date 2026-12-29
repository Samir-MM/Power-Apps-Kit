"""The SharePoint lists of an app spec: what each one holds, a guide, one CSV per list and a script that creates them.

app_spec.py sharepoint writes them with the version of the app that reads and writes the lists. Nothing here connects to
SharePoint: the person runs the script, or creates the lists by hand with the guide.

The columns are simple on purpose. A choice and a mail are text and a relation is the number of the parent's ID, so every
filter of the app is one SharePoint can delegate and every Patch sends the same record as the sample app.
"""

import csv
import html
import io
import re
from dataclasses import dataclass, field

import project_tree
import tpl_source

# Names SharePoint gives to its own columns.
RESERVED = {
    "id",
    "title",
    "created",
    "modified",
    "author",
    "editor",
    "attachments",
    "version",
    "type",
    "contenttype",
    "folder",
    "edit",
    "name",
    "guid",
    "order",
    "createdby",
    "modifiedby",
}
TEXT_LIMIT = 255  # of a single line of text
TYPES = {
    "es": dict(
        text="Una línea de texto",
        long="Varias líneas de texto, sin formato",
        number="Número",
        date="Fecha, sin hora",
        bool="Sí/No",
    ),
    "en": dict(
        text="Single line of text",
        long="Multiple lines of text, plain",
        number="Number",
        date="Date, without time",
        bool="Yes/No",
    ),
}
STORED = {
    "text": "text",
    "long": "long",
    "number": "number",
    "date": "date",
    "choice": "text",
    "person": "text",
    "bool": "bool",
    "record": "number",
}


@dataclass
class Column:
    name: str
    kind: str  # text, long, number, date or bool
    required: bool = False
    unique: bool = False
    indexed: bool = False
    limit: int = None
    note: tuple = ("", "")  # Spanish, English


@dataclass
class SharePointList:
    name: str
    purpose: tuple
    title: str  # the column that is the list's own Title, renamed; None leaves Title unused
    columns: list
    rows: list = field(default_factory=list)  # dicts by column, with ID; a relation holds the parent's ID
    parents: dict = field(default_factory=dict)  # column -> name of the parent list
    sample: bool = True  # False: rows the app needs, not examples
    paged: bool = False
    guarded: bool = False  # it decides who enters or what a role opens: only administrators may edit it


def _options(options):
    return "Una de: " + ", ".join(options), "One of: " + ", ".join(options)


def _entity_list(app, entity):
    columns, parents = [], {}
    for item in entity.fields:
        note = ("", "")
        if item.kind == "choice":
            note = _options(item.options)
        elif item.kind == "person":
            note = ("Correo de la persona", "Mail of the person")
        elif item.kind == "record":
            name = item.parent.source.name
            parents[item.name] = name
            note = (f"El ID de la fila en {name}", f"The ID of the row in {name}")
        columns.append(
            Column(
                item.name,
                STORED[item.kind],
                item.required,
                item.unique,
                item.unique or bool(item.parent),
                item.max_length if item.kind == "text" else None,
                note,
            )
        )
    title = entity.title.name if STORED[entity.title.kind] == "text" else None
    ids = app.ids(entity.key)
    rows = [{"ID": row_id, **row} for (row_id, _), row in zip(ids, app.typed[entity.key])]
    words = entity.texts["count_many"]
    return SharePointList(
        entity.source.name,
        (f"Una fila por {entity.texts['count_one']}.", f"One row for each of: {words}."),
        title,
        columns,
        rows,
        parents,
        paged=entity.source.paged,
    )


def lists(app):
    """Every list of a connected app, parents first."""
    column, options = app.extra
    roles = _options([key for key, _ in app.roles])
    users = app.sources["colUsuarios"]
    made = [
        SharePointList(
            users.name,
            (
                "Quién entra a la app y con qué rol. Quien no está aquí no entra.",
                "Who opens the app and with which role. Nobody else gets in.",
            ),
            "Nombre",
            [
                Column("Nombre", "text", True),
                Column("Correo", "text", True, True, True, note=("Correo de Microsoft 365", "Microsoft 365 mail")),
                Column(column, "text", True, note=_options(options)),
                Column("Rol", "text", True, note=roles),
                Column("Activo", "bool", note=("No: la persona deja de entrar", "No: the person no longer gets in")),
                Column(
                    "Color",
                    "text",
                    note=("Color de sus iniciales, como #0F766E", "Color of the initials, such as #0F766E"),
                ),
            ],
            [{"ID": i, **row} for i, row in enumerate(app.people, 1)],
            paged=users.paged,
            guarded=True,
        )
    ]
    if app.matrix:
        made.append(
            SharePointList(
                app.sources["colPantallas"].name,
                (
                    "El rol mínimo que abre cada pantalla. La app busca estos nombres exactos.",
                    "The lowest role that opens each screen. The app looks for these exact names.",
                ),
                "Pantalla",
                [
                    Column("Pantalla", "text", True, True, True),
                    Column("Descripcion", "text"),
                    Column("RolMinimo", "text", True, note=roles),
                    Column(
                        "Fijo",
                        "bool",
                        note=("Sí: el rol no se cambia desde la app", "Yes: the app cannot change the role"),
                    ),
                ],
                [{"ID": i, **row} for i, row in enumerate(app.matrix, 1)],
                sample=False,
                guarded=True,
            )
        )
    pending = list(app.entities.values())
    while pending:  # a list goes after the ones it points to
        ready = next(
            e for e in pending if not any(f.parent and f.parent.key in {p.key for p in pending} for f in e.fields)
        )
        pending.remove(ready)
        made.append(_entity_list(app, ready))
    for item in made:
        if item.paged:
            item.columns.append(
                Column(
                    tpl_source.ROW,
                    "number",
                    indexed=True,
                    note=(
                        "Copia del ID. La app la escribe; déjala vacía al agregar filas a mano",
                        "Copy of the ID. The app writes it; leave it blank when you add rows by hand",
                    ),
                )
            )
    return made


def problems(app):
    """[(where, message)] of names SharePoint does not take."""
    seen = {}
    for item in lists(app):
        if item.name.lower() in seen:
            yield item.name, f"two lists are called {item.name!r}; give one of them another name with sharepoint:"
        seen[item.name.lower()] = item
        for column in item.columns:
            if column.name.lower() in RESERVED:
                yield item.name, f"SharePoint already has a column {column.name!r}; rename the field"
        for row in item.rows:
            for name, value in row.items():
                if isinstance(value, str) and re.match(r"\s*(?:[=@]|[+\-](?!\d))", value):       # a spreadsheet would run it
                    yield item.name, f"the sample text {value!r} of {name} starts like a formula; write it another way"


# ---------------------------------------------------------------- CSV


def write_csv(item, everything, folder):
    """Rows ready to paste in a new list, where the IDs start at 1: a relation holds the position of its parent."""
    place = {other.name: {row["ID"]: i for i, row in enumerate(other.rows, 1)} for other in everything}

    def cell(column, row, position):
        value = position if column.name == tpl_source.ROW else row.get(column.name)
        if column.name in item.parents and value is not None:
            value = place[item.parents[column.name]][value]
        return "" if value is None else ("Sí" if value else "No") if isinstance(value, bool) else value

    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow([column.name for column in item.columns])
    for position, row in enumerate(item.rows, 1):
        writer.writerow([cell(column, row, position) for column in item.columns])
    folder.mkdir(parents=True, exist_ok=True)
    project_tree.write_text(folder / f"{item.name}.csv", out.getvalue(), encoding="utf-8-sig", newline="")


# ---------------------------------------------------------------- script


def _line(value):
    """Text for a script comment: one line, so a line break in a name can never start a command."""
    return " ".join(str(value).split())


def _ps(value):
    """A PowerShell literal."""
    if isinstance(value, bool):
        return "$true" if value else "$false"
    if isinstance(value, (int, float)):
        return str(value)
    # PowerShell takes the curly quotes as the straight one, so every one of them is doubled.
    return "'" + re.sub("(['\u2018\u2019\u201a\u201b])", r"\1\1", str(value)) + "'"


def _xml(column):
    kind = {"text": "Text", "long": "Note", "number": "Number", "date": "DateTime", "bool": "Boolean"}[column.kind]
    more = {
        "text": f' MaxLength="{column.limit or TEXT_LIMIT}"',
        "long": ' NumLines="6" RichText="FALSE"',
        "date": ' Format="DateOnly"',
    }.get(column.kind, "")
    more += ' Required="TRUE"' * column.required + ' Indexed="TRUE"' * column.indexed
    more += ' EnforceUniqueValues="TRUE"' * column.unique
    name = html.escape(column.name)
    default = "<Default>1</Default>" if column.name == "Activo" else ""
    return f'<Field Type="{kind}" Name="{name}" StaticName="{name}" DisplayName="{name}"{more}>{default}</Field>'


def _row(item, row):
    """One Add-Row call. A relation reads the ID SharePoint gave to its parent."""
    cells = []
    for column in item.columns:
        value = row.get(column.name)
        if value is None:
            continue
        if column.name in item.parents:
            text = f"$ids[{_ps(item.parents[column.name] + ':' + str(value))}]"
        elif column.kind == "date":
            text = f"[datetime]'{value}T12:00:00'"
        else:
            text = _ps(value)
        cells.append(f"{_ps('Title' if column.name == item.title else column.name)} = {text}")
    return f"    Add-Row {_ps(item.name)} {_ps(item.name + ':' + str(row['ID']))} @{{ {'; '.join(cells)} }} {_ps(item.paged)}"


def _guarded(everything):
    """The lists that decide who enters and what each role opens."""
    return [item for item in everything if item.guarded]


def script(app, everything):
    users = everything[0]
    column, options = app.extra
    guarded = ", ".join(_ps(item.name) for item in _guarded(everything))
    out = [
        f"""# Creates the SharePoint lists of {_line(app.name)}. Generated from the app spec: change the spec, not this file.
# Needs PowerShell 7 and PnP.PowerShell (Install-Module PnP.PowerShell), with an app registered in your tenant
# (Register-PnPEntraIDApp). It only creates: when one of the lists already exists it stops and changes nothing.
# Only the owners of the site and -AdminMail can edit {guarded}: whoever edits them decides the roles.
#
#   ./create-lists.ps1 -SiteUrl https://<tenant>.sharepoint.com/sites/<site> -ClientId <app id> `
#                      -AdminName "Your name" -AdminMail you@company.com [-WithSamples]
param(
    [Parameter(Mandatory)] [string] $SiteUrl,
    [Parameter(Mandatory)] [string] $ClientId,
    [Parameter(Mandatory)] [string] $AdminName,
    [Parameter(Mandatory)] [string] $AdminMail,
    [switch] $WithSamples       # also the example records and people
)
$ErrorActionPreference = 'Stop'
Connect-PnPOnline -Url $SiteUrl -Interactive -ClientId $ClientId

$names = @({', '.join(_ps(item.name) for item in everything)})
$existing = @(Get-PnPList | Where-Object {{ $names -contains $_.Title }} | ForEach-Object {{ $_.Title }})
if ($existing.Count) {{ throw "These lists already exist, nothing was created: $($existing -join ', ')" }}

# Who may edit the lists of the roles, found before creating anything. The names of the levels change with the language.
$AdminMail = $AdminMail.Trim().ToLower()
$levels = @(Get-PnPRoleDefinition)
$full, $edit, $read = 'Administrator', 'Contributor', 'Reader' | ForEach-Object {{
    $kind = $_
    $level = $levels | Where-Object {{ "$($_.RoleTypeKind)" -eq $kind }} | Select-Object -First 1
    if (-not $level) {{ throw "The site has no permission level of the kind $kind, nothing was created" }}
    $level.Name
}}
$owners = Get-PnPGroup -AssociatedOwnerGroup
$readers = @()
try {{ $readers += Get-PnPGroup -AssociatedMemberGroup }} catch {{ Write-Warning 'The site has no members group' }}
try {{ $readers += Get-PnPGroup -AssociatedVisitorGroup }} catch {{ Write-Warning 'The site has no visitors group' }}
if (-not $owners) {{ throw 'The site has no owners group, nothing was created' }}
$admin = New-PnPUser -LoginName $AdminMail
function Protect-List($List) {{
    Set-PnPList -Identity $List -BreakRoleInheritance | Out-Null      # a list created by this script: it starts closed
    Set-PnPListPermission -Identity $List -Group $owners -AddRole $full
    foreach ($group in $readers | Where-Object {{ $_ }}) {{ Set-PnPListPermission -Identity $List -Group $group -AddRole $read }}
    Set-PnPListPermission -Identity $List -User $admin.LoginName -AddRole $edit
}}

$ids = @{{}}                  # 'List:sample ID' -> the ID SharePoint gave
function Add-Row($List, $Key, $Values, $Numbered) {{
    $item = Add-PnPListItem -List $List -Values $Values
    $ids[$Key] = $item.Id
    if ($Numbered) {{ Set-PnPListItem -List $List -Identity $item.Id -Values @{{ {tpl_source.ROW} = $item.Id }} | Out-Null }}
}}
"""
    ]
    for item in everything:
        out.append(
            f"# {_line(item.purpose[1])}\nNew-PnPList -Title {_ps(item.name)} -Url {_ps('Lists/' + item.name)} -Template GenericList | Out-Null"
        )
        title = next((c for c in item.columns if c.name == item.title), None)
        values = f"Title = {_ps(title.name)}; Required = {_ps(title.required)}" if title else "Required = $false"
        if title and title.unique:
            values += "; Indexed = $true; EnforceUniqueValues = $true"
        out.append(f"Set-PnPField -List {_ps(item.name)} -Identity Title -Values @{{ {values} }} | Out-Null")
        out += [
            f"Add-PnPFieldFromXml -List {_ps(item.name)} -FieldXml {_ps(_xml(c))} | Out-Null"
            for c in item.columns
            if c is not title
        ]
        if item.guarded:
            out.append(f"Protect-List {_ps(item.name)}")
        out.append("")
    first = {
        "Title": "$AdminName",
        "Correo": "$AdminMail",
        column: _ps(options[0]),
        "Rol": "'Admin'",
        "Activo": "$true",
        "Color": "'#4F46E5'",
    }
    out.append(
        "# The first administrator: without this row nobody could open the app.\n"
        f"Add-Row {_ps(users.name)} 'admin' @{{ {'; '.join(f'{_ps(k)} = {v}' for k, v in first.items())} }} {_ps(users.paged)}\n"
    )
    for item in everything:
        if not item.sample:
            out += [f"# The app needs the rows of {item.name}.", *(_row(item, row).strip() for row in item.rows), ""]
    out += [
        "if ($WithSamples) {",
        *(_row(item, row) for item in everything if item.sample for row in item.rows),
        "}",
        "",
        "Write-Host \"Done: $($names -join ', ')\"",
        "",
    ]
    return "\n".join(out)


# ---------------------------------------------------------------- guide

GUIDE = {
    "es": """# Conectar {app} a SharePoint

{app} tiene dos versiones: la de muestra, que guarda en memoria, y esta, que lee y escribe {count} listas de un sitio. Las dos salen de la misma ficha.

## Pasos

1. **Crea las listas.** Con el script `sharepoint/create-lists.ps1` (sus requisitos están en las primeras líneas) o a mano, con las tablas de abajo.
2. **Agrégate como administrador** en la lista **{users}**: tu correo, Rol `Admin` y Activo `Sí`. El script lo hace con `-AdminMail`. La app no deja entrar a quien no está en esa lista.
3. **Conecta las listas.** En una app vacía de Power Apps Studio: Datos → Agregar datos → SharePoint, elige el sitio y marca {names}. Hazlo antes de pegar.
4. **Pega la app** desde `{file}` y sigue su pantalla `scr0WelcomeSetup`: copia Formulas y OnStart con sus botones y dice dónde va cada uno.
5. **Prueba con dos personas** de rol distinto: crear, editar y eliminar un registro, y revisar la fila en SharePoint.

## Crear una lista a mano

- Nuevo → Lista → Lista en blanco, con el nombre exacto de abajo.
- Renombra la columna **Título** con el nombre marcado como «(Título)». En una lista sin esa marca, haz que Título no sea obligatoria.
- Agrega las demás columnas con el nombre y el tipo de la tabla. La app las busca por ese nombre.
- Crea primero las listas a las que otras apuntan; están en ese orden. Para cargar ejemplos, copia las filas del CSV en la vista de cuadrícula: sus relaciones suponen una lista nueva, donde los ID empiezan en 1.

## Permisos y límites

- **{guarded}: solo las editan los administradores.** Quien puede editarlas puede darse el rol Admin. El script las deja así: los propietarios del sitio y `-AdminMail` editan, los miembros y visitantes del sitio solo leen. Si las creas a mano, hazlo tú: Configuración de la lista → Permisos para esta lista → Dejar de heredar permisos. Otra persona que gestione usuarios desde la app necesita permiso de edición en ellas, y quien entra a la app sin ser miembro del sitio necesita leerlas.
- El rol de la app decide qué muestra cada pantalla. **No protege los datos**: quien puede leer o editar una lista en SharePoint lo hace también fuera de la app. Da permiso de edición solo a quien guarda registros.
- Una persona recibe solo las listas que su rol usa. Eso no reemplaza los permisos de SharePoint.
- Los datos se cargan al abrir la app{refresh}. Si dos personas editan el mismo registro, queda lo último que se guardó.
{limits}
""",
    "en": """# Connect {app} to SharePoint

{app} has two versions: the sample one, which keeps its data in memory, and this one, which reads and writes {count} lists of a site. Both come from the same spec.

## Steps

1. **Create the lists.** With the script `sharepoint/create-lists.ps1` (its first lines say what it needs) or by hand, with the tables below.
2. **Add yourself as administrator** in the **{users}** list: your mail, Rol `Admin` and Activo `Yes`. The script does it with `-AdminMail`. The app keeps out anyone who is not in that list.
3. **Connect the lists.** In a blank app of Power Apps Studio: Data → Add data → SharePoint, choose the site and tick {names}. Do it before pasting.
4. **Paste the app** from `{file}` and follow its screen `scr0WelcomeSetup`: its buttons copy Formulas and OnStart, and it says where each one goes.
5. **Test with two people** of different roles: create, edit and delete a record, and check the row in SharePoint.

## Create a list by hand

- New → List → Blank list, with the exact name below.
- Rename the **Title** column to the name marked "(Title)". In a list without that mark, make Title not required.
- Add the other columns with the name and type of the table. The app looks for them by that name.
- Create first the lists others point to; they are in that order. To load examples, copy the rows of the CSV into the grid view: their relations assume a new list, where IDs start at 1.

## Permissions and limits

- **{guarded}: only administrators edit them.** Whoever can edit them can take the Admin role. The script leaves them so: the owners of the site and `-AdminMail` edit, members and visitors of the site only read. If you create them by hand, do it yourself: List settings → Permissions for this list → Stop inheriting permissions. Another person who manages users from the app needs edit permission on them, and someone who opens the app without being a member of the site needs to read them.
- The role in the app decides what each screen shows. **It does not protect the data**: whoever can read or edit a list in SharePoint can also do it outside the app. Give edit permission only to those who save records.
- A person receives only the lists their role uses. That does not replace the permissions of SharePoint.
- Data is loaded when the app opens{refresh}. When two people edit the same record, the last save stays.
{limits}
""",
}
WORDS = {
    "es": dict(
        head="| Columna | Tipo | Obligatoria | Nota |",
        yes="Sí",
        no="No",
        title=" (Título)",
        unique="Valores únicos",
        indexed="Indexada",
        limit="máximo {} caracteres",
        rows="Filas: [`{0}.csv`](sharepoint/{0}.csv) ({1}).",
        refresh=" y cada vez que se entra a una lista de hasta 500 filas",
        small="- {} se leen completas hasta {} filas. Antes de llegar a ese número, pon `size` en la ficha y genera de nuevo: la app las leerá por páginas.",
        paged="- {} se leen por páginas de {} filas, todas filtradas por SharePoint, hasta {}. Más allá hace falta otra pantalla de lista.",
    ),
    "en": dict(
        head="| Column | Type | Required | Note |",
        yes="Yes",
        no="No",
        title=" (Title)",
        unique="Unique values",
        indexed="Indexed",
        limit="up to {} characters",
        rows="Rows: [`{0}.csv`](sharepoint/{0}.csv) ({1}).",
        refresh=" and every time someone enters a list of up to 500 rows",
        small="- {} are read whole up to {} rows. Before they reach that number, set `size` in the spec and build again: the app will read them in pages.",
        paged="- {} are read in pages of {} rows, all filtered by SharePoint, up to {}. Beyond that they need another list screen.",
    ),
}


def guide(app, everything, file, lang):
    w, one = WORDS[lang], ("es", "en").index(lang)
    small = [f"**{item.name}**" for item in everything if item.sample and not item.paged]
    paged = [f"**{item.name}**" for item in everything if item.paged]
    limits = [w["small"].format(", ".join(small), tpl_source.PAGE)] if small else []
    if paged:
        limits.append(w["paged"].format(", ".join(paged), tpl_source.PAGE, tpl_source.LARGEST))
    out = [
        GUIDE[lang].format(
            app=app.name,
            count=len(everything),
            users=everything[0].name,
            guarded=(" y " if lang == "es" else " and ").join(item.name for item in _guarded(everything)),
            file=file,
            refresh=w["refresh"],
            names=", ".join(f"**{item.name}**" for item in everything),
            limits="\n".join(limits),
        )
    ]
    for item in everything:
        out += [f"## {item.name}", "", item.purpose[one], "", w["head"], "|---|---|---|---|"]
        for c in item.columns:
            notes = [
                c.note[one],
                w["limit"].format(c.limit) if c.limit else "",
                w["unique"] if c.unique else w["indexed"] if c.indexed else "",
            ]
            out.append(
                f"| `{c.name}`{w['title'] if c.name == item.title else ''} | {TYPES[lang][c.kind]} | "
                f"{w['yes'] if c.required else w['no']} | {'. '.join(n for n in notes if n)} |"
            )
        out += ["", w["rows"].format(item.name, len(item.rows)), ""]
    return "\n".join(out)


def write(app, docs, file, lang):
    """docs/connect-sharepoint.md and docs/sharepoint/ (CSV and script). file: the YAML, as the guide names it."""
    everything = lists(app)
    folder = docs / "sharepoint"
    for item in everything:
        write_csv(item, everything, folder)
    project_tree.write_text(folder / "create-lists.ps1", script(app, everything), encoding="utf-8-sig")
    project_tree.write_text(docs / "connect-sharepoint.md", guide(app, everything, file, lang))
    return everything
