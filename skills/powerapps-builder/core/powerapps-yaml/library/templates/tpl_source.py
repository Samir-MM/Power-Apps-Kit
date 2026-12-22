"""Reads and writes of a collection, alone or with the SharePoint list behind it.

The templates always show collections. Without a Source they write only to them: the app works as soon as it is pasted.
With one, each write goes to the list first and reaches the collection only when the list accepted it, and start-up
fills the collection from the list.

A query that is not delegated stops at the data row limit (500 by default) without an error. A larger list is read in
pages: every page is a delegated Filter over ROW, an indexed number column that holds a copy of the ID, because
SharePoint delegates ID only with "=". A row typed in SharePoint has no ROW yet and is read apart.

Every function returns one Power Fx expression, without "=". The writes give true or an error, for IfError.
"""
import re
from dataclasses import dataclass

PAGE = 500              # rows of one page: the data row limit of a new app
LARGEST = 5000          # rows a collection can hold in the browser without a long start
ROW = "NumeroFila"      # the column that pages a large list
_GONE = "Error({Kind: ErrorKind.NotFound})"


@dataclass(frozen=True)
class Source:
    """A SharePoint list. size: the rows it is expected to reach."""
    name: str
    size: int = PAGE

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
        return self.size > PAGE


def load(collection, source, columns):
    """The start-up steps that fill the collection from the list."""
    names = ", ".join(["ID", *columns])
    if not source.paged:
        return [f"ClearCollect({collection}, ShowColumns({source.name}, {names}))"]
    last = f"Coalesce(First(Sort({source.name}, {ROW}, SortOrder.Descending)).{ROW}, 0)"
    return [
        f"ClearCollect({collection}, ShowColumns(Filter({source.name}, {ROW} = Blank()), {names}))",
        f"ForAll(Sequence(RoundUp({last} / {PAGE}, 0)),\n"
        f"    With({{pageStart: (Value - 1) * {PAGE}, pageEnd: Value * {PAGE}}},\n"
        f"        Collect({collection}, ShowColumns(Filter({source.name}, {ROW} > pageStart && {ROW} <= pageEnd), {names}))))",
    ]


def create(collection, record, source=None, result="savedRow"):
    """Adds a record. Its ID comes from the list, or is the next one of the collection."""
    if source is None:
        return f"With({{{result}: Collect({collection}, Patch({record}, {{ID: Coalesce(Max({collection}, ID), 0) + 1}}))}}, true)"
    number = ""
    if source.paged:    # the row is already saved: without its number it is still read, among the ones typed by hand
        number = (f"numberedId: IfError(Patch({source.name}, LookUp({source.name}, ID = storedId), "
                  f"{{{ROW}: storedId}}).ID, storedId), ")
    return (f"With({{storedId: Patch({source.name}, Defaults({source.name}), {record}).ID}}, If(storedId > 0, "
            f"With({{{number}{result}: Collect({collection}, Patch({record}, {{ID: storedId}}))}}, true), {_GONE}))")


def update(collection, row_id, changes, source=None, result="savedRow"):
    """Changes the record with this ID. A row that is no longer in the list is an error, never a new row."""
    local = f"With({{{result}: Patch({collection}, LookUp({collection}, ID = {row_id}), {changes})}}, true)"
    if source is None:
        return local
    return (f"With({{storedRow: LookUp({source.name}, ID = {row_id})}}, If(IsBlank(storedRow.ID), {_GONE}, "
            f"Patch({source.name}, storedRow, {changes}).ID > 0 && {local}))")


def remove(collection, row_id, source=None, result="removedRow"):
    """Deletes the record with this ID. The list is asked again, because a refused Remove leaves the row there."""
    local = f"With({{{result}: RemoveIf({collection}, ID = {row_id})}}, true)"
    if source is None:
        return local
    return (f"With({{storedRow: LookUp({source.name}, ID = {row_id})}}, "
            f"If(!IsBlank(storedRow.ID), Remove({source.name}, storedRow)));\n"
            f"    If(IsBlank(LookUp({source.name}, ID = {row_id}, ID)), {local}, {_GONE})")
