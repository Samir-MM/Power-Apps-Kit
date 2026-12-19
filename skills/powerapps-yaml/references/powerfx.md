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
| Go back | `=Back(ScreenTransition.Cover)` | [Studio] |
| Run on entering / leaving a screen | screen `OnVisible` / `OnHidden` | [Studio] |
| Global variable | `=Set(varVisits, varVisits + 1)`; an unset variable is Blank, and Blank + 1 = 1 | [Studio] |
| Toggle a flag | `=Set(varMenuOpen, !varMenuOpen)` | [Studio] |
| Message bar | `=Notify("Saved")` | [Studio] |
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
- Prefer `StartsWith` and `Filter` with `=` (they use an index) over `in`, which reads the whole table, unless the table is a collection or very small. Index the list columns you filter or sort on, and join in a server view instead of in the app (Microsoft Learn, "Optimize query data patterns"). [Docs]
- These never delegate: `FirstN`, `Last`, `LastN`, `Choices`, `Concat`, `Collect`, `ClearCollect`, `GroupBy`, `Ungroup`, and text functions such as `Mid` and `Len` inside a `Filter`. [Docs]
- In a delegable source, a delegation warning shows as a yellow triangle and a blue wavy underline. The formula still runs, but it can return incomplete results. [Docs]
- Collections and variables (`Collect`, `Set`, `With`) are in memory and never delegate. For small reference tables, load them once in `OnVisible` with `ClearCollect`, then filter the collection. [Docs]
- For a column on the base table, `in` delegates where the source supports it (Dataverse). It does not delegate on Excel. [Docs]
