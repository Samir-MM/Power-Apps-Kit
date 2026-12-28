# Design system: theme tokens, icon set, centering

All business screens in an app read one shared set of tokens and icons. A screen's OnVisible runs again when navigated to. Initializing different global records under the same names can replace earlier values or create incompatible types.

## Startup loading

- Keep reactive user, role, theme and lookup expressions in App.Formulas. Pass every list as `loads=[tpl_source.Load(users_table, seed("Usuarios", users)), ...]` to `pa_build.app_startup`, never as `seed("colUsuarios", users)`: the maker connects SharePoint in the functions it writes (`app-kit.md`, Data functions). Use one invariant expression per step, safe to retry after partial failure. Put dependent steps after their inputs. Never chain independent writes inside one step. Use only synthetic data in copied examples.
- App.Formulas goes from what a maker changes to what they rarely open: data functions, notices, rules of the app, theme and icons. App.OnStart has the initial state, the sample data and the load.
- The load stops at the first failure. It sets `varLoading` during work, `varLoadFailed` on failure and `varLoaded` on success. It skips already loaded data on rerun. Keep the entry screen independent of initial values. Show loading and failure feedback (`load_failed=` is the text of the notice), hide partial results, disable entry and guard its OnSelect with `If(varLoaded, ...)`. Reopen the app after a failure or rerun OnStart in Studio. Never rely on an OnVisible firing again when loading finishes.
- Keep OnVisible for screen state and guarded, feature-specific loads. Use one owner per shared collection. For real sources prefer delegable Items for large tables. Defer optional reads, use Concurrent only for independent requests, and handle source errors. Never include demo Admin assignment in a connected app.
- In Studio test a fresh launch, delayed and failed loads, reopening after a failure, editing a row, navigating away and back, and rerunning OnStart without losing edits. Strict validation detects common duplicate targets and direct reads. It cannot establish all dependencies through named formulas.

## Where it lives

- **One standalone screen:** initialize in OnVisible. If intended for an existing app, reuse its shared records or namespace independent designs with the app or feature prefix.
- **Multiple screens** share one set of named formulas. Register the union of all tokens and icons before building controls. Keep local state in screen events.
- **Existing app:** inspect the current definitions first. Supply only the missing entries or a reconciled replacement of the shared block. Preserve unrelated startup logic, the selected mode and the app's entry screen. For independent apps use the custom variable names in `use_themes` and `icon_sets` and use their accessors everywhere.
- **Migration:** remove old Set calls for theme, icon and reference records from the managed OnStart and screen events before declaring the same names. Preserve unrelated app logic. Keep App.StartScreen independent of OnStart.

## New app entry flow

Apply this order even with one business screen. Reuse equivalent screens already requested. Respect an exact screen list or explicit omissions. For a standalone screen, guide alone or existing app, keep the requested scope. When extending an app, reconcile any existing guide and initializer without changing the entry point.

1. **Onboarding for the maker** — let `write_app` prepend the installation guide. Its first card copies App.Formulas and App.OnStart and draws where each one goes in Studio. An app with sample data gets a second card, “Conecta tu lista de SharePoint”, written from its own lists with the one of users as the example. “Abrir la app” opens welcome. For an app in English pass `lang="en"`. Keep setup out of end-user menus.
2. **Bienvenida / login** (`scrWelcome`) — show the app name and current Microsoft identity using `User().FullName` and `User().Email`. Never collect credentials. Resolve access from the agreed source on entry. Clear stale permissions before checking. While pending, block protected actions. When the startup load fails, ask the person to close and reopen the app, as the templates do: OnStart runs only when the app opens, so do not add a retry button. For denied or inactive accounts explain how to request access and offer exit. It holds the greeting, the role, one button that starts the app and at most small extras (theme, release notes): never the navigation, support or a list of screens.
3. **Usuarios y permisos** (`scrUsers`) — administrators reach it from the navigation. It always holds two tables: the people, with the button that adds one, and below “Acceso por pantalla”, one row per screen and one column per role, whose checks change what the role opens. This also applies to a users screen built by hand: menus, buttons that lead there and the screens themselves read that table. Lock the rows that would leave the administrators out or stop the work. A role worked out from other data is a column too. The validator warns when the second table is missing. Provide search, account status, role and effective permissions, permitted edits, confirmation for access removal, save feedback and a way to continue to the main task. Refresh effective access after changes. Keep management reachable for administrators: in the navigation of every screen.
4. **Business screens** — every one shows the same navigation (top bar or sidebar) with the sections the role may open. Send other authorized users directly from welcome to their allowed landing screen. Apply the same permission rules to menus, deep links, reads and writes. Check access before loading restricted data, including on direct entry.

Document the role/action matrix and authoritative data source. Enforce rights at the data source or service. Hidden controls alone cannot secure data. Without an agreed backend, use clearly labeled sample roles for previews only. Keep live operations disabled and report the missing integration. Never default an unknown account to administrator; the only exception is `app_kit.local_demo_users` in the sample app.

Check a cold start, admin navigation and save failure, regular access and attempted direct management entry, revoked access, missing account and lookup failure. Verify no protected content flashes during loading and that returning to welcome rechecks permissions.

## Default installation guide for new apps

For a standalone setup template call `write_guide(shared_init, path, palette=app_palette, lang="es")`. It emits both files and both copy buttons without a navigation target. The screen is always the one of `pa_build.installation_guide`: never design another.

When omitting just the guide, pass `write_app(..., setup=False)`. The first supplied screen remains the entry point.

### Shared startup scope

Inventory dependencies across all requested screens before building controls. Merge the required token and icon keys, resolve conflicting names, and use identical keys in both modes. Pass the resulting records and SVG dictionary to the generator. It does not infer missing keys from YAML.

| Include in the copied block | Keep elsewhere |
|---|---|
| App.Formulas holds both palettes, both SVG sets, active theme and icons, and derived values | Screen filters, tabs, selections, modal flags, form state and gallery positions |
| Optional `Set(varUser, User())` when multiple features actually consume that snapshot | Profile requests, authorization logic, secrets and unused identity data |
| App.OnStart holds mutable defaults and small shared sample collections required at startup | Bulk reads, refreshes, connector calls, data writes, navigation and preview-only flags |

Use screen events or control formulas for local behavior. Keep reactive values in named formulas where appropriate. Do not copy whole OnVisible handlers or paste user data into the clipboard payload.

### Generator recipe

Use the same source palette as the business screens. Map the intended initial mode to the required hex roles Canvas (background), Surface (card), Ink (text) and Accent (primary action). Resolve these at build time so the guide renders before OnStart. Derive the panel, artwork, numbered badges and hover states from these roles. Check legibility for light and dark surfaces. Never inherit a sample app’s colors or logo.

```python
# light and dark are Power Fx records. The hex dictionaries feed both SVGs and the guide.
shared_init = app_startup(light, dark, all_icons, light_hex, dark_hex, user=needs_shared_user)
# Build controls after registering the theme and icons so tv(), tok() and icon() use the right names.
# Project-defined screen builders, each returning a pa_build.screen record.
pages = [build_welcome(), build_user_permissions(), build_home(), build_details()]
app_palette = {role: light_hex[role] for role in ("Canvas", "Surface", "Ink", "Accent")}
write_app(pages, path, shared_init, palette=app_palette, lang="es")
```

Use a unique prefix for independent designs in the same environment. Pass all runtime screens to write_app exactly once. The helper only generates the guide. Check one guide, correct navigation, and matching localized .Formulas.txt and .OnStart.txt files. Test an icon used only by the last screen, local state isolation and changing the accent color. The template is bundled in pa_build.py and requires no example files.

1. The setup screen uses literal colors and works before installation. In preview copy Formulas, exit with Esc and paste into App.Formulas. Each named expression ends with `;` for decimal points or `;;` for decimal commas. `lang` proposes them (`es` commas, `en` points), but they follow the browser language of the maker, not the app ([Microsoft](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/global-apps)): pass `decimal_comma=True` or `False` with the answer of the interview. When Studio rejects the pasted code, rebuild with the other one. Keep the YAML invariant.
2. Return to preview, copy OnStart and paste into App.OnStart. Include the generated shared data steps when present. Use the two text files if clipboard access fails.
3. Run OnStart and check that the guide opens welcome. The open button only navigates. For production set App.StartScreen to the first numbered screen (`scr1Welcome`: `write_app` numbers the screens in flow order), test cold start and navigation in both modes, and remove the guide after checking that no control depends on it. Existing StartScreen settings take precedence over paste order. OnStart can run concurrently with the first screen, so guard dependent actions and keep layout geometry independent of startup.
4. Replace both managed blocks when regenerating. The entry guard initializes state only. It cannot install or update formulas. Run the validator alongside both files to check clipboard parity, duplicate declarations, prohibited actions and Set collisions.

References: [Copy](https://learn.microsoft.com/en-us/power-platform/power-fx/reference/function-copy), [App properties](https://learn.microsoft.com/en-us/power-platform/power-fx/reference/object-app).

## Light and dark, always

Every design system has a `Light` and a `Dark` set with the same keys. Light/dark is never a design question: pick colors that read well on each mode's surfaces (dark: near-black blue backgrounds, lighter brand tint, softer muted text) even when the reference shows only one mode.

```
varThemes = {Light: {...}, Dark: {...}};
varTheme = If(varDarkMode, varThemes.Dark, varThemes.Light);
varIconSets = {Light: {Search: "data:...", ...}, Dark: {Search: "data:...", ...}};
varIcons = If(varDarkMode, varIconSets.Dark, varIconSets.Light);
```

- Controls keep reading `varTheme.<path>` and `varIcons.<name>`; nothing in a control mentions the mode.
- Each mode stores its icons with that mode's colors in the SVG.
- Dropdowns and comboboxes read `varTheme.Field.*` for `Fill` and `Color`: their open list is always white, so the field text is dark in both modes and the dark-mode box is light (`Field.Fill` #E9E9F2, `Field.Text` #0A0A0A).
- A theme menu uses two equal segments with sun and moon icons. Use app_kit.theme_choice(), with the active surface and both actions driven by the same mode flag. Omit System. Do not offer an automatic preference backed by a fixed light or dark mode.
- Translucent tints (`Hover`, `Pressed`, `RowHover`, `RowSel`, `Scrim`) live in `Color` per mode: dark ink at 5-10 % on light, white at 7-12 % on dark.
- `validate.py` errors when a key exists in only one mode and warns on a single fixed `Set(varTheme, {...})`.

## Theme structure (one mode)

Every app builds its two modes with `app_kit.theme_mode(palette)` (`references/app-kit.md`), so screens, adapters and library components read the same keys. This is one mode, shortened:

```
Set(
    varTheme,
    {
        Font: Font.'Segoe UI',
        Text: {
            Title:   {Size: 26, Weight: FontWeight.Semibold, Color: RGBA(10, 10, 10, 1)},
            Heading: {Size: 17, Weight: FontWeight.Semibold, Color: ...},
            Label:   {Size: 14, Weight: FontWeight.Semibold, Color: ...},
            Body:    {Size: 14, Weight: FontWeight.Normal,   Color: ...},
            Muted:   {Size: 14, Weight: FontWeight.Normal,   Color: ...},
            Caption: {Size: 12, Weight: FontWeight.Normal,   Color: ...},
            Button:  {Size: 14, Weight: FontWeight.Semibold, Color: RGBA(255, 255, 255, 1)}
            // also Display, Kpi, Subheading, Secondary, Field
        },
        Color: {
            Background: ..., Surface: ..., Soft: ..., Subtle: ..., Border: ..., Ink: ..., Muted: ...,
            Transparent: RGBA(0, 0, 0, 0), Hover: RGBA(100, 100, 100, 0.09), Pressed: RGBA(100, 100, 100, 0.16),
            Primary: {Base: ..., Hover: ..., Soft: ..., Text: ..., Edge: ...},
            Danger: {Base: RGBA(220, 38, 38, 1), Hover: ..., Soft: ...},
            DangerHover: RGBA(220, 38, 38, 0.12), DangerPressed: RGBA(220, 38, 38, 0.22),
            Success: {Text: ..., Fill: ..., Edge: ...}   // also Warning, Info
        },
        Field: {Fill: ..., Text: RGBA(10, 10, 10, 1), Border: ...},
        Hex: {Ink: "#0A0A0A", Muted: "#666666", Primary: "#00843A", ...},
        Radius: {S: 6, M: 8, L: 12}
    }
)
```

- One record per text style with `Size`, `Weight`, `Color`. Sizes respect the minimums in `layout.md` (UI sizes): nothing under 12.
- Brand colors have `Base`, `Hover`, `Soft`, `Text` (the brand color for text on light surfaces) and `Edge`. The translucent `Color.Hover` and `Color.Pressed` tint ghost and overlay buttons; `Color.DangerHover` (the danger color at alpha 0.12) and `Color.DangerPressed` (alpha 0.22) do the same for destructive ones, so a transparent overlay button over an icon `Image` tints the background without hiding the icon (an opaque `ColorFade` hover would cover it; an opaque row background has no icon beneath and may use `ColorFade`). Colors that SVG drawings need (icons, heatmap levels, gauge) go in the `Hex` record as quoted text (`Hex: {Ink: "#0B0B23", Heat1: "#DCDAFB"}`), one per mode.
- An app that needs more keys (control sizes, heatmap levels) adds them to both modes in its own `src/app/kit.py`; `use_themes` refuses modes whose keys differ.
- Comments (`// ...`) are allowed inside the formula.

Mistakes the catalog rejects:

- The weight property of `ModernText` and the classic controls is `FontWeight` with `FontWeight.Bold/Semibold/Normal/Lighter`. `'TextCanvas.Weight'` and a `Medium` weight do not exist in this catalog: use `Semibold`.
- YAML formulas use `,` between arguments, `.` for decimals and `;` between statements. Studio may display `;` and `,` instead (comma-decimal locales); the user's own Studio copies paste as `RGBA(0, 0, 0, 1)`.
- Classic controls take `Size` in points: `Size: =varTheme.Text.Button.Size * 0.75`.

## Using tokens

| Property | Value |
|---|---|
| `Font` | `=varTheme.Font` |
| `Size` (modern) / (classic) | `=varTheme.Text.Body.Size` / `=varTheme.Text.Body.Size * 0.75` |
| `FontWeight`, `Color` | `=varTheme.Text.Body.Weight`, `=varTheme.Text.Body.Color` |
| `Fill`, `HoverFill`, `PressedFill` | `=varTheme.Color.Primary.Base`, `=varTheme.Color.Primary.Hover`, `=varTheme.Color.Primary.Hover` (ghost: `=varTheme.Color.Hover`, `=varTheme.Color.Pressed`) |
| radii | `=varTheme.Radius.M` |

`validate.py` reads the records set in `OnVisible`: a token path that does not exist is an error, and the size, width and spacing checks compute with the token values (`=varTheme.Text.Caption.Size * 0.75` is checked as a number).

## Icon set (`varIcons`)

Each icon is written once with its color already in the SVG (no placeholder to substitute). A control only reads it:

```
Set(varIcons, {
    Search: "data:image/svg+xml;utf8, "&EncodeUrl("<svg ... stroke='" & varTheme.Hex.Muted & "'>...</svg>"),
    Delete: "data:image/svg+xml;utf8, "&EncodeUrl("<svg ... fill='#EF4444'>...</svg>")
})

Image: =varIcons.Search
```

- The color is a literal hex or a theme token concatenated inside `EncodeUrl`, so the icon follows the theme. Set `varTheme` before `varIcons` in the shared initializer.
- One icon in two colors is two entries (`Grid`, `GridActive`; `Image: =If(varListView, varIcons.Grid, varIcons.GridActive)`).
- A color that comes from each row (one folder icon, one color per project) is built in the gallery with the row's color concatenated: `"data:image/svg+xml;utf8, "&EncodeUrl("<svg ... fill='" & ThisItem.Hex & "'>...</svg>")` (`pa_build.svg_colored`).
- Multi-color icons keep their fixed colors (`fill='#FFFFFF'` on the glyph) and take the variable color only on the tinted part.
- Put an icon in the set when it repeats; a one-off illustration can stay inline (`svg_to_image.py`).

## Paste time

Studio lays a pasted screen out before `OnVisible` runs, so every `varTheme` token is blank at that moment. Anything that only styles a control (font, color, text size, radius) recovers when `OnVisible` runs. Geometry that Studio fits children into does not: a gallery `TemplateSize` of `varTheme.Size.Card + varTheme.Size.Gap` is 0 at paste time, Studio fits each template child inside it and stores its `Y` as a constant (2026-12-15: `Y: =1 + If(varListView, 14, 22)` came back as `Y: =1`, and every card label sat at the top).

- A text whose `Size` is a token is blank at paste time too: with `AutoHeight` it lays out 32 px tall and Studio moves it up onto the text above (2026-12-15: a subtitle at `Y 30` in a 52 px header came back at `Y 20`). Give token-sized one-line texts `AutoHeight: =false` and `Height` of 1.5 × the size (less shows a scrollbar: Size 32 at Height 44 did, at 48 it did not). `pa_build.text` does this when the size is a `tok()`, and `next_y` keeps the next text below that box. `validate.py` warns when a token-sized `AutoHeight` text has less than 32 px below its `Y`.
- Write gallery `TemplateSize` and the template children's `X`, `Y`, `Width` and `Height` with numbers (or formulas of numbers and the screen size), not tokens. `validate.py` errors on a `TemplateSize` that reads `varTheme`.
- A gallery's `WrapCount` and `TemplateSize` cannot be read back (`galX.WrapCount` is an invalid name): repeat the formula that sets them.
- The person who asked for the screen pastes it. If something breaks, ask them for what the App checker (stethoscope icon) lists: every formula error by control and property. Test it yourself in Studio through a browser only when the user explicitly asks for it.

## Centering

- In the parent: `X: =(Parent.Width - Self.Width) / 2`, `Y: =(Parent.Height - Self.Height) / 2`.
- Over a sibling (an icon over its button): `X: =btnName.X + (btnName.Width - Self.Width) / 2`, `Y: =btnName.Y + (btnName.Height - Self.Height) / 2`.
- Never hand-compute X or Y for centering: the formula keeps it centered when sizes change.

## Building it with `pa_build`

```python
themes = use_themes(light_record, dark_record)          # Set(varThemes, {Light, Dark}); Set(varTheme, If(varDarkMode, ...))
icons = icon_sets({"Search": (svg, "Muted"), "Logo": (svg, "#FFFFFF")}, light_hex, dark_hex)  # palette name or literal hex
text("lblBody", "Hello", 0, 0, 200, tok("Text.Body.Size"), tv("Text.Body.Color"), tv("Text.Body.Weight"))
image("imgSearch", icon("Search"), ...)                    # =varIcons.Search
button(..., onselect=apply_mode())                         # sun/moon: toggles the mode and re-points varTheme and varIcons
overlay_button("btnRow", 0, 0, "Parent.Width", 40, "...", hover=tv("Color.Hover"))  # last child of a clickable row
write_screens([screen("scrTalent", [...], on_visible=themes + ";\n" + icons, subject="Talent"),
               screen("scrPeople", [...], on_visible=themes + ";\n" + icons, subject="People")], path)
```

`use_themes` refuses Light and Dark records whose keys differ. `tok()` is a number for layout math that writes itself as the token; `tv()` is a token formula for colors, fonts and weights. `use_theme` / `icon_set` / `write_screen` remain for a single fixed theme, which `validate.py` warns about.
