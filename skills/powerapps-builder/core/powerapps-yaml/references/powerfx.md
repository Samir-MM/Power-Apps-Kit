# Power Fx in paste YAML

Each fact is tagged with its source. **[Studio]**: seen in Power Apps Studio on 2026-12-14. **[Docs]**: Microsoft Learn, downloaded 2026-12-08.

## Writing formulas in YAML

- Every property value is a formula that starts with `=`. Text is `="Hello"`, numbers are `=12`, booleans are `=true`. [Studio]
- YAML always uses the invariant separators `,` and `.`, even when Studio's formula bar shows `;` (as in the es-ES UI, where `RGBA(255, 235, 59, 1)` is displayed as `RGBA(255; 235; 59; 1)`). Never write `;` as an argument separator in YAML. [Studio]
- Write a formula as a `|-` block when it contains `": "` (record literals, `Table({...})`) or `" #"` (`"Order #"`). On one line, `": "` breaks parsing (PA1001) and `" #"` starts a YAML comment that silently cuts the formula. Studio writes records this way in its own copies. [Studio]

  ```yaml
  Items: |-
    =Table({Month: "Jan", Sales: 120}, {Month: "Feb", Sales: 150})
  ```

- Enum values are `Enum.Member`, for example `=AlignInContainer.Center`. The modern Table control's enums need quotes around the namespace: `='PowerAppsOneGrid.EnableSorting'.Disable`. [Studio]
- A digit-only text value must stay a formula string: `Variant: 5Points` is a node key and is fine, but a property is always `="5"` or `=5`. [Studio]

## Patterns that work

| Need | Formula | Source |
|---|---|---|
| Go to a screen | `=Navigate(scrOrders, ScreenTransition.Fade)` | [Studio] |
| Pass a record to the next screen | `=Navigate(scrOrderDetail, ScreenTransition.Fade, {locOrder: ThisItem})`, read as `locOrder` there; never read a control on another screen | [Docs] |
| Go back | `=Back(ScreenTransition.Cover)` | [Studio] |
| Run on entering / leaving a screen | screen `OnVisible` / `OnHidden` | [Studio] |
| Global variable | `=Set(varVisits, varVisits + 1)`; an unset variable is Blank, and Blank + 1 = 1 | [Studio] |
| Toggle a flag | `=Set(varMenuOpen, !varMenuOpen)` | [Studio] |
| Message bar | `=Notify("Saved")`; in an app use the toast of the kit (`app-kit.md`, Toasts) | [Studio] |
| Breakpoint | `=Switch(scrHome.Size, ScreenSize.Small, 1, ScreenSize.Medium, 2, 4)` | [Studio] |
| Inline test data | `=Table({Name: "Lamp", Price: 20}, {Name: "Desk", Price: 90})` | [Studio] |
| Preselect a gallery row | `Default: ={Name: "Lamp"}` (a record with the matching columns) | [Studio] |
| Number as money | `=Text(1234, "$#,##0")` shows the app locale's currency (€ in es-ES) | [Studio] |

Never name a record column after a keyword: `Parent`, `Self`, `ThisItem`, `ThisRecord`, `And`, `Or`, `Not`, `In`, `As`. `Filter(Table({Key: "Home", Parent: ""}), Parent = "")` reads `Parent` as the parent control, so the filter fails and every gallery row shows an error (2026-12-15). Use `Section`, `Owner`, `Item`; `validate.py` reports it as an error. [Studio]

Names that do not exist and fail: `App.ActiveScreenSize` (use the screen's `Size`), `Self.Selected` inside a breadcrumb's `OnSelect`. [Studio]

## Delegation

Delegation means the data source runs the query. A query that cannot be delegated runs on the device over only the first rows. [Docs]

- The default local limit is **500 rows**. Settings > General > Data row limit takes 1 to 10,000 ([delegation overview](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/delegation-overview), 2026-10-07; the cap was 2,000 before, so check it in the tenant). Set it to 1 while testing: every query that is not delegated then returns one row, which makes the problem obvious. [Docs]
- **Excel Online (Business) is not a delegable source.** Every `Filter`, `Search`, `Sort` and `LookUp` over an Excel table only sees the first 500 rows (or the configured limit), and Studio shows no error for it. Keep Excel tables under that limit, or move the data to SharePoint or Dataverse. [Docs]
- Delegable sources (Dataverse, SharePoint, SQL Server, Salesforce) can delegate `Filter`, `First`, `LookUp`, `Sort` and `SortByColumns`, but each delegates its own set of operators: check the connector's list. Some can also delegate `Sum`, `Average`, `Min`, `Max` and `CountRows`. [Docs]
- SharePoint ([connect to SharePoint](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/connections/connection-sharepoint-online), 2026-10-16): `=` delegates on every type; `<`, `<=`, `>`, `>=` and `<>` only on Number and DateTime; `StartsWith` only on Text, not on the subfields of a Choice or Lookup column; `ID` only with `=`; a Person column only through `Email` and `DisplayName`. `Search`, `EndsWith`, `in`, `Not` and `IsBlank(col)` do not delegate: write `col = Blank()` instead of `IsBlank(col)`. System fields do not delegate. [Docs]
- Dataverse ([connect to Dataverse](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/connections/connection-common-data-service), 2026-10-16): `=` and `<>` on every type; `<`, `<=`, `>`, `>=` on Number, Text and DateTime but not Choice; `StartsWith`, `Search`, `Not` and `IsBlank` delegate (`IsBlank` not on Choice); `in` checks membership on every type, at most 15 tables per query; `Sum`, `Min`, `Max` and `Average` on Number up to 50,000 rows, not on views; `CountRows` returns a cached value, so count exactly with `CountIf(T, true)` under 50,000 rows. [Docs]
- SQL Server ([SQL Server](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/connections/sql-connection-overview), 2026-10-16): `=` and `<>` on every type; `<`, `<=`, `>`, `>=` on Number and DateTime, not Text; `StartsWith(col, "x")` and `EndsWith(col, "x")` on Text; `Search`; `in` only as `"x" in col`; `IsBlank` does not delegate, use `col = Blank()` for NULL only. For text that can also be empty, check `col = Blank() || col = ""`; aggregates on Number, `Min` and `Max` not on dates. Through an on-premises gateway a date filter does not work directly: filter a numeric computed column. [Docs]
- In every source ([delegation list](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/delegation-list), 2026-10-07): the column goes on the left (`Filter(T, Col = value)`); compute constants outside the predicate (a variable, a control's value and `Today()` keep it delegable); `If`, `*`, `/`, `Mod`, `Text`, `Value`, `&`, `Lower`, `Upper`, `Left`, `Mid`, `Len` and `Rand` inside a predicate stop it delegating; `in` delegates only on columns of the base table. [Docs]
- `Index(ThisItem.People, 2)` is an error in a row with one person, and `Visible` does not prevent it: hidden controls are evaluated too. Use `Last(FirstN(ThisItem.People, 2))`, which is never an error, and keep the condition in `Visible`. [Studio]
- Prefer `StartsWith` and `Filter` with `=` (they use an index) over `in`, which reads the whole table, unless the table is a collection or very small. Index the list columns you filter or sort on, and join in a server view instead of in the app (Microsoft Learn, "Optimize query data patterns"). [Docs]
- These never delegate: `FirstN`, `Last`, `LastN`, `Choices`, `Concat`, `Collect`, `ClearCollect`, `GroupBy`, `Ungroup`, and text functions such as `Mid` and `Len` inside a `Filter`. [Docs]
- In a delegable source, a delegation warning shows as a yellow triangle and a blue wavy underline. The formula still runs, but it can return incomplete results. [Docs]
- Collections and variables (`Collect`, `Set`, `With`) are in memory and never delegate. For small reference tables, load them once in `OnVisible` with `ClearCollect`, then filter the collection. [Docs]
- For a column on the base table, `in` delegates where the source supports it (Dataverse). It does not delegate on Excel. [Docs]

## Writing Power Fx

From Microsoft's [variables](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/working-with-variables) (2025-08-27), [code optimization](https://learn.microsoft.com/en-us/power-apps/guidance/coding-guidelines/code-optimization), [code readability](https://learn.microsoft.com/en-us/power-apps/guidance/coding-guidelines/code-readability) and [error handling](https://learn.microsoft.com/en-us/power-apps/guidance/coding-guidelines/error-handling) guidance (2026-02-28). [Docs]

- A formula before a variable: a control reads the value it shows; a variable is for a value that depends on a sequence of actions. Scopes: `Set` is global (`var`), `UpdateContext` or the context record of `Navigate` belongs to one screen (`loc`), a collection holds a table (`col`).
- A variable keeps one type: `Set(varX, 1)` and later `Set(varX, "a")` is an error. A variable that only ever receives `Blank()` has no type, and Studio marks an error wherever it is set: give it a value somewhere or remove it [Studio]. A context variable with the name of a global variable or collection hides it on that screen.
- These names cannot be variables: `ActiveScreen`, `DesignHeight`, `DesignWidth`, `Height`, `MinScreenHeight`, `MinScreenWidth`, `SizeBreakpoints`, `StudioVersion`, `TestCaseId`, `Testing`, `TestSuiteId`, `Theme`, `Width`.
- `With({order: LookUp(colOrders, ID = varOrderId)}, ...)` names a sub-result once instead of repeating the same `LookUp`.
- One record, not one `Set` per field: `Set(varProfile, Office365Users.MyProfile())` and read `varProfile.City`.
- `ClearCollect(colX, ...)`, not `Clear(colX); Collect(colX, ...)`; `CountIf(colX, cond)`, not `CountRows(Filter(colX, cond))`; no `ForAll` inside a `ForAll`.
- `Coalesce(a, b)`, not `If(IsBlank(a), b, a)`: `Coalesce` also treats `""` as blank. So `Coalesce(x, "")` is blank, not `""`, when `x` is empty: to know whether a text changed, compare `a & "" <> b & ""`, or an untouched form asks to discard its changes. [Docs for `Coalesce`; the comparison was seen in the preview]
- Errors: keep formula-level error management on, keep the result of each `Patch` and check it with `IfError` or `IsError`; `App.OnError` only reports or logs.
- Both sides of `IfError` have one type in a function of App.Formulas: `IfError(Remove(...), Set(...))` is an error there, a table and a boolean. End the second side with `Blank()`: `IfError(Remove(...), Set(varError, FirstError.Message); Blank())`. `RemoveIf` and `UpdateIf` fail the same way; what counts is the last action of each side [Studio].
- `Blank()` alone has no type. As the only value of a record that must match a table it is an error: a `ModernDropdown` with text choices starts empty with `Default: {Value: ""}`, never `{Value: Blank()}` [Studio].
- Comments (`//`, `/* */`) cost nothing in the package.

### Readable formulas

The person who receives the app has to read and change it. `pa_build` lays out every formula (`build/format_fx.py`): one step per line, one argument per line when it does not fit in 100 characters, the cases of a `Switch` in pairs, one row of data per line. What it cannot do for you:

- Names that say what they hold (`varEditingUser`, `GuardarUsuario`), never abbreviations (`varEdUser`, `locU2`). The structure and the names explain the formula; a comment only adds a reason or a step for the maker.
- A step used in two places is a function or a named formula of App.Formulas, never a copy: notices are `MostrarAviso`, writes are the data functions (`app-kit.md`, Data functions).
- An action reads as a sentence: check, write, tell. `If(<not valid>, Set(varTried, true), GuardarX(...), MostrarAviso(...), MostrarAviso("error", ..., varErrorDatos))`.
- Readable never costs delegation: do not move a delegable `Filter` into a collection or a function only to shorten it.

`validate.py` checks these: errors for a reserved variable name, a variable set to two types, `Concurrent` outside a behavior formula and an argument that reads what another sets; warnings for a missing `var`, `loc` or `col` prefix, a context variable that hides a global one, `Concurrent` with one argument, `Clear` then `Collect`, nested `ForAll`, `If(IsBlank(x), ...)` that is a `Coalesce`, a repeated `LookUp` or `Filter`, several `Set` reading the same call, a write to a source with no `IfError`, a save button that stays clickable while it writes and `LoadData` without `Clear`.

## Concurrency

From Microsoft's [Concurrent](https://learn.microsoft.com/en-us/power-platform/power-fx/reference/function-concurrent) (2024-03-22), [Errors](https://learn.microsoft.com/en-us/power-platform/power-fx/reference/function-errors) (2025-10-10), [Patch](https://learn.microsoft.com/en-us/power-platform/power-fx/reference/function-patch) (2026-05-04), [service protection limits](https://learn.microsoft.com/en-us/power-apps/developer/data-platform/api-limits) (2026-10-26) and [request limits](https://learn.microsoft.com/en-us/power-platform/admin/api-request-limits-allocations) (2026-11-10). [Docs]

- `Concurrent` runs only in behavior formulas (`On...`), with two or more arguments. An argument cannot read what another argument of the same `Concurrent` sets (Studio errors); chain dependent steps with `;` inside one argument. The order in which they finish is unpredictable, the first error in argument order is returned while the others keep running, and the device runs only a handful at a time.
- Two people writing the same record: SharePoint reports it ("Conflicts exist with changes on the server"); `Errors(source, record)` shows `ErrorKind.Conflict`, so `Refresh(source)` and try again, or `Revert` to discard. In Dataverse tables Power Apps does not detect conflicts: the last write wins. Other kinds to handle: `NotFound` (someone deleted it), `EditPermission`, `MissingRequired`, `Validation`.
- A new row is `Patch(List, Defaults(List), {...})`; the returned record holds the `ID` and the other fields the source generates. Never compute an ID with `Max(List, ID) + 1` on a shared list.
- A save button is disabled while its write runs: `OnSelect: Set(varOrdersSaving, true); IfError(Patch(...), <toast>); Set(varOrdersSaving, false)` and `DisplayMode: If(varOrdersSaving, DisplayMode.Disabled, DisplayMode.Edit)`.
- Throttling: SharePoint allows 600 calls per connection every 60 seconds. Dataverse allows each user 6,000 requests and 20 minutes of execution in 5 minutes, and 52 at once, then answers 429 with Retry-After. The daily quota is 40,000 requests per user in 24 hours with a Power Apps per-user license and 6,000 with per-app or Microsoft 365 licenses.

## Offline

From Microsoft's [SaveData and LoadData](https://learn.microsoft.com/en-us/power-platform/power-fx/reference/function-savedata-loaddata) (2025-06-18). [Docs]

- `SaveData` is for small data only: 1 MB in the browser and Teams, the app's memory (30 to 70 MB) on mobile. In the browser it is not encrypted, so never save anything sensitive. It cannot be tested in Studio.
- `LoadData` adds to the collection: run `Clear(colX)` first, and the collection must exist through a `Collect` or `ClearCollect` somewhere in the app.
- For more than small data, use Dataverse's offline mode.
