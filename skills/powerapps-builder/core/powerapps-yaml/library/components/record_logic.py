"""Power Fx shared by the app kit adapters (app_kit.py) and the library components (shadcn_panels.py): the month of a date
filter, the neighbors of an open record and the place of a floating card. Plain formulas, with no control, text or color."""


def month_cells(first, month, days, rows, column, count):
    """Opens a month: its 42 days with the records of each one, counted once here and not in every cell. first is the
    formula of its first day, month the variable that keeps it and days the collection of the cells."""
    return (f"Set({month}, {first}); With({{gridStart: DateAdd({month}, -Mod(Weekday({month}) + 5, 7), TimeUnit.Days)}}, "
            f"ClearCollect({days}, ForAll(Sequence(42, 0), With({{cellDay: DateAdd(gridStart, Value, TimeUnit.Days)}}, "
            "{Pos: Value, Week: RoundDown(Value / 7, 0), Day: cellDay, "
            f"{count}: CountIf({rows}, {column} >= cellDay && {column} < DateAdd(cellDay, 1, TimeUnit.Days))}}))))")


def neighbors(rows, current, id_column="ID", *, descending=True, as_shown=False):
    """(previous record, next record, position) of the open record. By default the order is the one of id_column. With
    as_shown it is the order rows already has, whatever column it was sorted by. A missing neighbor is blank."""
    if not as_shown:
        after, before = ("<", ">") if descending else (">", "<")
        return (f"Last(Filter({rows}, {id_column} {before} {current}))", f"First(Filter({rows}, {id_column} {after} {current}))",
                f"CountRows(Filter({rows}, {id_column} {before}= {current}))")
    # Index() past an end is an error, so both ends are checked first. A record that is not in rows has no neighbors.
    spot = (f"LookUp(ForAll(Sequence(CountRows(shownRows)) As spot, {{Spot: spot.Value, Key: Index(shownRows, spot.Value).{id_column}}}), "
            f"Key = {current}, Spot)")

    def near(test, offset):
        return f"With({{shownRows: {rows}}}, With({{openSpot: {spot}}}, If({test}, Index(shownRows, openSpot {offset} 1))))"
    return (near("openSpot > 1", "-"), near("openSpot > 0 && openSpot < CountRows(shownRows)", "+"),
            f"With({{shownRows: {rows}}}, Coalesce({spot}, 0))")


def open_record(record, current, id_column="ID"):
    """Action of a stepper arrow: opens a neighbor, or does nothing at an end."""
    return f"With({{target: {record}}}, If(!IsBlank(target.{id_column}), Set({current}, target.{id_column})))"


def under(path, w):
    """X, Y and Width of a floating card under the last container of path, aligned to its right edge and kept inside the
    screen. path names every container from the screen down to the trigger, because the card lives in a screen-level layer."""
    x, y = ("+".join(f"{n}.{axis}" for n in path) for axis in "XY")
    end = path[-1]
    return dict(Width=f"Min({w}, Parent.Width - 24)", X=f"Max(12, Min(Parent.Width - Self.Width - 12, {x} + {end}.Width - Self.Width))",
                Y=f"Max(12, Min(Parent.Height - Self.Height - 12, {y} + {end}.Height + 8))")
