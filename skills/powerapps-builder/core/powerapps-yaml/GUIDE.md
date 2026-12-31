# Power Apps YAML guide

For screens built from components or templates, reviews and Studio fixes. An app made from a spec does not need it (`references/app-spec.md`). Run commands from this folder with Python 3 and PyYAML. Project files go where `../../references/project-structure.md` says.

`validate.py --strict` checks most rules and names the control, the line and the fix. This guide keeps what it cannot check, and one line for the rest. Do not memorize its rules: write, run it, fix.

## Read only what you need

| Need | Read |
|---|---|
| A whole app of records | `references/app-spec.md` |
| A welcome, users, list, detail or create/edit screen | `references/templates.md`, then `python3 library/templates/templates.py <name>` |
| Theme, layout primitives, adapters, filters, navigation, focus | `references/app-kit.md` |
| Which component to use, when and when not | `python3 library/components/choose.py <need>`; for several sections or roles, `references/complex-ui.md` |
| Theme, variants, data and behavior of a component | `references/shadcn.md`, `python3 library/components/shadcn.py NAME --describe` |
| Something that moves | `references/motion.md` |
| Which control for an element; its properties, enums and notes | `references/catalog.md`, `catalog/catalog.json` → `controls["<Type>"]` |
| Containers, responsive, sizes, modals, text, borders, performance | `references/layout.md` |
| Formulas, delegation, concurrency, reserved names | `references/powerfx.md` |
| Print a screen or save it as PDF | `references/print-pdf.md` |
| Tokens, icon sets, startup, entry flow, paste time, centering | `references/design-system.md` |
| Behavior and copy of an app | `references/ux-principles.md` |
| Node format, naming, clipboard, Studio messages | `references/yaml-format.md` |
| Helpers for a build script | `build/pa_build.py` |
| An icon | `python3 library/icons/icons.py search <word>`, then `image <name> --name imgX --color '#RRGGBB'` |
| A logo or illustration from an SVG file | `python3 build/svg_to_image.py file.svg --name imgX` |
| A browser preview of any built app | `python3 build/preview.py <App>.pa.yaml` |
| A chart | `references/shadcn.md`, "Charts": ten library components; never `BarChart`, `LineChart` or `PieChart` |
| Gradient cards, SVG icons | `patterns/` |

## Steps

1. Pick the paste format: a control list (into an open screen) or a `Screens:` block (whole screens, one file per app). The App node cannot be pasted.
2. New app: one design system first, with identical Light and Dark keys. Existing app: reuse its definitions.
3. Classify every element (`python3 library/components/choose.py <need>`, then `references/catalog.md`, "Element role → control"): what a person clicks, types or picks is that real control; rows with the same structure are one gallery. A new design brings its elements and components in `docs/inventory.yaml` (`../../references/flow-a-build.md`, step 2).
4. A template if one fits, with the layout the brief asks for; otherwise components from the library inside `pa_build` containers. Past a few dozen controls, write a script.
5. Validate until 0 errors and 0 warnings. A new design also passes the other checks of `../../references/flow-a-build.md`, step 5, and the user approves its preview (step 6). Then hand over.

## Library components only

**Hard rule: every control comes from `library/components/shadcn.py`, customized only in theme, variant, size, text, data and actions.** Build on `library/components/app_kit.py`, which has one adapter per component with the fixes Studio taught: import it, never copy it, and add a missing adapter there with a test. A control is built by hand only when no component can be used, composed or adapted: `pa_build.custom(node, "reason; tried: ...")`. The validator requires the manifest that proves it.

Every icon is a Lucide icon from `library/icons/icons.py`, or the native icon of a control. Color and stroke width may change, the drawing may not.

## The app works the moment it is pasted

- Screens read collections and write through the data functions of App.Formulas (`GuardarPedido(...)`); only those functions name a list, so the maker connects SharePoint without touching a screen (`references/app-kit.md`, Data functions). Every record has an `ID`. App.OnStart never fills a `col...` with rows: the sample goes to the list it stands for (`Pedidos`), in the block `DATOS DE EJEMPLO`.
- Formulas are written to be read: clear names, one step per line, nothing copied twice (`references/powerfx.md`, Readable formulas).
- With roles, `app_kit.local_demo_users(rows)` makes the person who pastes it the Admin. Only in the sample app: never give a role automatically over real data.
- Shared collections have one owner, App.OnStart, and dependent actions wait for `varLoaded`. Read-only tables go in App.Formulas (`app_kit.sample_table`). Screen state stays in `OnVisible`.
- Deliver `.Formulas.txt` and `.OnStart.txt` beside the YAML, and `docs/connect-sharepoint.md` for the later switch: lists, expected rows and the writes by control name. A spec writes it and the connected app; for a hand-built app follow `references/powerfx.md`, "Delegation" and "Concurrency", and check with `--source sharepoint`. `ClearCollect` never delegates: over 500 rows, page the list or read it in the gallery.

## Layout

- The root is an `AutoLayout` container of the size of the screen, split with `FillPortions`. Constrain reading width inside it. Never a fixed frame in the middle.
- Prefer `AutoLayout`, then `GridLayout`. `ManualLayout` only for overlapping layers, exact positions or an end marker, in the smallest group possible.
- Heights come from content (`fit_expr`, `app_kit.fit`, `pa_build.measured_stack`), never from a hand-written sum or from a nested container with a dynamic height. Capped lists: same filtered count for the card and the gallery (`references/layout.md`, "Capped lists").
- Gallery geometry uses numbers, not tokens: at paste time the theme is still empty (`references/design-system.md`, "Paste time").
- Modals, drawers and popovers are layers after the root, with explicit open states and one close action shared by backdrop, X and Cancel (`references/layout.md`, "Modals and forms").
- Data entry is inputs plus `Patch`, not a Form control, unless the user asks for one.
- The page scrolls outside, long lists inside their gallery. Check 390, 820, 1280 and 1710 px, and a short window.
- Width-dependent text uses `pa_build.ellipsis` with the full text as `AccessibleLabel`.
- Tell loading, failed start, no permission and nothing selected apart. Never show an unrelated record instead.

## Accessibility and Studio checks

- Every action, input and gallery has a meaningful name in the app's language; row actions name their record. Decorative images have an empty description.
- One keyboard stop per action, with a visible 1 px focus ring that is not cut by its container. Exceptions and compound buttons: `references/app-kit.md`, "Navigation and focus".
- The brand block is decorative unless the user asks for an action (`pa_build.brand_action`).
- Contrast is measured in both themes and every state: 4.5:1 text, 3:1 large text, icons and focus. The report lists what it could not resolve; look at those in Studio.
- Right after pasting, Studio's checker reports "Missing accessible label" for texts whose label reads `varMe` or `ThisItem`: it keeps the result of the moment when those names did not exist. Writing the same formula again clears it, so do not change the label (Studio 2026-12-28).
- `REVIEW` lines never fail the check. They are the list for Studio: App Checker (Accessibility, Performance), Tab and Shift+Tab, every modal opened and closed by each exit, both themes. Record what was seen; keep the rest pending.

## Conversation

- Never ask for devices or breakpoints. What the chosen reference leaves open takes the library's look (neutral palette, one accent, radius 8, 1 px borders) with the user's colors.
- Send the [interview](../../references/user-messages.md#interview) for a new design. A defect screenshot continues the project without it.
- The latest request and what Studio shows win over an approved mock. Fix the generator, not the output.
- An error in the App checker that `validate.py` did not report is a gap of the kit: look for the same formula in the whole app, fix every case and tell the user it is new, so that it becomes a check.

## Hand-over

Do not open a browser or Studio on your own initiative; if the user asks for it, paste into a blank app and read the App checker. Hand over with the [final report](../../references/user-messages.md#final-report).
