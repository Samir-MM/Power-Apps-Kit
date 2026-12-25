"""The data functions of an app: the only code that names a list.

The screens read collections (colEquipos) and write through functions (GuardarEquipo), all in App.Formulas:

    CargarEquipos()                      fills the collection from the list
    GuardarEquipo(idRegistro, ...)       creates the row, or updates the one with that ID
    EliminarEquipo(idRegistro)           deletes it

A sample app has a collection in the place of the list, with its name and its columns, filled by one block of OnStart.
To connect it, the maker deletes that block, adds the SharePoint list with the same name and removes the line that
numbers the sample rows. No screen changes. A column of another name or type is adapted in the two functions that
name it.

Every function returns true or false. When a write fails, varErrorDatos holds the message of the source.

A query that is not delegated stops at the data row limit (500 by default) without an error. A larger list is read in
pages: every page is a delegated Filter over ROW, an indexed number column that holds a copy of the ID, because
SharePoint delegates ID only with "=". A row typed in SharePoint has no ROW yet and is read apart.
"""
import re
import unicodedata
from dataclasses import dataclass

PAGE = 500              # rows of one page: the data row limit of a new app
LARGEST = 5000          # rows a collection can hold in the browser without a long start
ROW = "NumeroFila"      # the column that pages a large list
ROW_ID = "idRegistro"   # the first parameter of every write
ERROR = "varErrorDatos"
TYPES = {"text": "Text", "long": "Text", "choice": "Text", "person": "Text", "number": "Number", "record": "Number",
         "date": "Date", "bool": "Boolean"}
WORDS = {
    "es": dict(gone="El registro ya no existe en la lista.",
               load="Llena {collection}, lo que leen las pantallas, con la lista {name}.",
               adapt="Una línea por columna. Si en tu lista una columna es de opciones, escribe por ejemplo fila.Rol.Value.",
               save="Crea un registro, o actualiza el que tiene ese ID.",
               write="1. Escribe en la lista. Adapta aquí los nombres y los tipos de tus columnas.",
               sample="Solo para los datos de ejemplo. Borra esta línea al conectar tu lista: SharePoint pone el ID.",
               copy="2. Si la lista lo aceptó, actualiza lo que ven las pantallas.",
               number="Las listas grandes se leen por páginas con esta copia del ID.",
               change="Cambia una sola columna: {column}.",
               remove="Borra el registro que tiene ese ID.", delete="1. Borra la fila de la lista.", check="2. Solo si la lista ya no la tiene, la quita de las pantallas."),
    "en": dict(gone="The record is no longer in the list.",
               load="Fills {collection}, which the screens read, from the list {name}.",
               adapt="One line per column. If a column of your list is a choice, write for example fila.Rol.Value.",
               save="Creates a record, or updates the one with that ID.",
               write="1. Write to the list. Adapt the names and types of your columns here.",
               sample="Only for the sample data. Delete this line when you connect your list: SharePoint sets the ID.",
               copy="2. When the list accepted it, update what the screens show.",
               number="Large lists are read in pages with this copy of the ID.",
               change="Changes one column: {column}.",
               remove="Deletes the record with that ID.", delete="1. Delete the row of the list.", check="2. Only when the list no longer has it, take it off the screens."),
}


@dataclass(frozen=True)
class Source:
    """A SharePoint list. size: the rows it is expected to reach. sample: a collection stands in for it."""
    name: str
    size: int = PAGE
    sample: bool = False

    def __post_init__(self):
        if not isinstance(self.name, str) or not re.fullmatch(r"[^\W\d_]\w*", self.name) or self.name.startswith("col"):
            raise ValueError(f"the list name must be one word that starts with a letter, not {self.name!r}")
        if type(self.size) is not int or self.size < 1:
            raise ValueError(f"size of {self.name} must be a positive whole number")
        if self.size > LARGEST:
            raise ValueError(f"{self.name} expects {self.size} rows; up to {LARGEST} fit in a collection. Build its list "
                             "from components with a delegable Items (references/powerfx.md), or archive old rows")

    @property
    def paged(self):
        return self.size > PAGE and not self.sample


def pascal(words):
    """orden de compra -> OrdenDeCompra"""
    plain = unicodedata.normalize("NFKD", words).encode("ascii", "ignore").decode()
    return "".join(word[:1].upper() + word[1:] for word in re.findall(r"[A-Za-z0-9]+", plain))


def _parameter(column):
    name = pascal(column) or "valor"
    name = name.lower() if name.isupper() else name[:1].lower() + name[1:]
    taken = {ROW_ID.lower(), "in", "exactin", "as", "and", "or", "not", "true", "false", "self", "parent"}
    return name + "Nuevo" if name.lower() in taken else name


@dataclass(frozen=True)
class Table:
    """A collection, the list behind it and the functions that join them. columns: ((name, kind of the field), ...)"""
    collection: str
    source: Source
    columns: tuple
    noun: str               # of the function names, in singular: Equipo
    changes: tuple = ()     # columns that a screen writes alone: ((function, column), ...)
    saves: bool = True
    removes: bool = True

    # ------------------------------------------------ calls, for the screens

    @property
    def load(self):
        return f"Cargar{self.source.name}()"

    def save(self, row_id, values):
        """values: column -> Power Fx value, all the columns."""
        return f"Guardar{self.noun}({', '.join([row_id, *(values[name] for name, _ in self.columns)])})"

    def change(self, name, row_id, value):
        if name not in dict(self.changes):
            raise ValueError(f"{self.collection} has no function {name}")
        return f"{name}({row_id}, {value})"

    def remove(self, row_id):
        return f"Eliminar{self.noun}({row_id})"

    # ------------------------------------------------ functions, for App.Formulas

    def functions(self, lang="es"):
        """{name: (comment, definition)}"""
        words, name = WORDS[lang], self.source.name
        made = {f"Cargar{name}": (words["load"].format(collection=self.collection, name=name), self._load(words))}
        if self.saves:
            made[f"Guardar{self.noun}"] = (words["save"], self._save(words))
        for function, column in self.changes:
            made[function] = (words["change"].format(column=column), self._change(function, column, words))
        if self.removes:
            made[f"Eliminar{self.noun}"] = (words["remove"], self._remove(words))
        return made

    def _load(self, words):
        name, columns = self.source.name, ["ID", *(column for column, _ in self.columns)]
        head = f"Cargar{name}(): Boolean = "
        if not self.source.paged:
            row = ", ".join(f"{column}: fila.{column}" for column in columns)
            return (f"{head}{{\n// {words['adapt']}\n"
                    f"!IsError(ClearCollect({self.collection}, ForAll({name} As fila, {{{row}}})))}}")
        names = ", ".join(columns)
        return (f"{head}{{ With({{ultimaFila: Coalesce(First(Sort({name}, {ROW}, SortOrder.Descending)).{ROW}, 0)}}, "
                f"!IsError(ClearCollect({self.collection}, ShowColumns(Filter({name}, {ROW} = Blank()), {names}))) && "
                f"!IsError(ForAll(Sequence(RoundUp(ultimaFila / {PAGE}, 0)), "
                f"With({{desde: (Value - 1) * {PAGE}, hasta: Value * {PAGE}}}, "
                f"Collect({self.collection}, ShowColumns(Filter({name}, {ROW} > desde && {ROW} <= hasta), {names}))))))}}")

    def _row(self, words):
        """The row to update. One that is no longer in the list is an error, never a new row."""
        name = self.source.name
        return (f'IsBlank(LookUp({name}, ID = {ROW_ID}, ID)), Error({{Kind: ErrorKind.Custom, Message: "{words["gone"]}"}}), '
                f"LookUp({name}, ID = {ROW_ID})")

    def _guarded(self, note, write, copy, before=""):
        """Writes to the list and, when it accepted the row, to the collection. varErrorDatos keeps the error of the list."""
        return (f'Set({ERROR}, ""); {note}With({{filaGuardada: IfError({write}, Set({ERROR}, FirstError.Message); Blank())}}, '
                f"If(IsBlank(filaGuardada.ID), false, {before}{copy}; true))")

    def _save(self, words):
        name, col = self.source.name, self.collection
        given = [(column, _parameter(column), TYPES[kind]) for column, kind in self.columns]
        if len({parameter.lower() for _, parameter, _ in given}) < len(given):
            raise ValueError(f"{col}: two columns give the same parameter name; rename one of them")
        head = ", ".join([f"{ROW_ID}: Number", *(f"{parameter}: {kind}" for _, parameter, kind in given)])
        record = ", ".join(f"{column}: {parameter}" for column, parameter, _ in given)
        number = f"// {words['sample']}\nID: Coalesce({ROW_ID}, Max({name}, ID) + 1), " if self.source.sample else ""
        write = (f"Patch({name}, If(IsBlank({ROW_ID}), Defaults({name}), {self._row(words)}), "
                 f"{{{number}{record}}})")
        page = (f"\n// {words['number']}\nIf(IsBlank({ROW_ID}), IfError(Patch({name}, LookUp({name}, ID = filaGuardada.ID), "
                f"{{{ROW}: filaGuardada.ID}}).ID, 0)); ") if self.source.paged else ""
        copy = (f"\n// {words['copy']}\nPatch({col}, If(IsBlank({ROW_ID}), Defaults({col}), LookUp({col}, ID = {ROW_ID})), "
                f"{{ID: filaGuardada.ID, {record}}})")
        body = self._guarded(f"\n// {words['write']}\n", write, copy, page)
        return f"Guardar{self.noun}({head}): Boolean = {{ {body} }}"

    def _change(self, function, column, words):
        name, parameter, kind = self.source.name, _parameter(column), TYPES[dict(self.columns)[column]]
        write = f"Patch({name}, If({self._row(words)}), {{{column}: {parameter}}})"
        copy = f"Patch({self.collection}, LookUp({self.collection}, ID = {ROW_ID}), {{{column}: {parameter}}})"
        return f"{function}({ROW_ID}: Number, {parameter}: {kind}): Boolean = {{ {self._guarded('', write, copy)} }}"

    def _remove(self, words):
        name, col = self.source.name, self.collection
        there = f"LookUp({name}, ID = {ROW_ID}, ID)"
        return (f"Eliminar{self.noun}({ROW_ID}: Number): Boolean = {{ Set({ERROR}, \"\"); // {words['delete']}\n"
                f"If(!IsBlank({there}), IfError(Remove({name}, LookUp({name}, ID = {ROW_ID})), "
                f"Set({ERROR}, FirstError.Message))); // {words['check']}\n"
                f"If(IsBlank({there}), RemoveIf({col}, ID = {ROW_ID}); true, false) }}")


class Load(str):
    """A startup load for pa_build.app_startup. The text is the sample block, or empty in a connected app; .table has
    the functions and .call fills the collection."""

    def __new__(cls, table, sample=""):
        made = super().__new__(cls, sample)
        made.table, made.call, made.collection = table, table.load, table.collection
        return made
