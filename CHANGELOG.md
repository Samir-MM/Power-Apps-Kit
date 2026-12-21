# Changelog

## [4.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v4.0) - 2026-12-21

### Folder layout

- `core/powerapps-yaml` groups code by role: `library/components` (shadcn components and app kit), `library/icons`, `build`, `validate`. Build scripts add `core/powerapps-yaml` to `sys.path` and `import kit_paths` first. The old `scripts/` folder is gone.
- The root `components/` export is removed: it duplicated the library. Studio test groups moved to the maintainer tools.

### Icon library

- Every Lucide icon (2199 from lucide-static 1.94.0, ISC license) ships in `library/icons/lucide.json`. `library/icons/icons.py` searches it by name and tag, resolves old names and prints an SVG or a pasteable `Image` control.
- The app kit and the component library take their icons from the library. Hand-drawn approximations are gone.
- Strict validation fails any icon-sized SVG that is not a library icon. Color and stroke width may change, the shapes may not. A Power Apps control's native icon stays allowed.

### Accessibility fixes in the component library

- Filled primary and destructive buttons draw the keyboard focus ring in their foreground color. Gray measured 1.09:1 on a brand blue and 1.36:1 on red.
- The accordion arrow stays visible while pressed: the button over it uses a translucent tint instead of an opaque fill.
- Secondary text on soft surfaces and tinted rows (`Table`, `DataTable`, `FilterBar`, `FilterPanel`, the `Muted` variants) uses a darker gray that keeps 4.5:1 on hover and press.
- Multi-select rows (`ActionBar`, `ChecklistProgress`, `SwitchList`, `DialogBulk`) draw the check under one transparent row button. The icon no longer forwards the click.
- The `DataTable` search grows to 360 px at most.
- Text without a `Color` property is listed for Studio review instead of failing as transparent.
- All 199 components and the demo pass strict validation, and the maintainer suite runs with no failures.

## [3.7](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.7) - 2026-12-21

### Release history that survives the paste

- `WhatsNew` no longer uses a variable-height gallery. Studio compressed its fixed vertical positions on paste, so dates, changes and versions overlapped. Each version is now an auto-layout row sized by its own text, newest first, up to eight, and the panel scrolls.
- Strict validation fails any gallery of versions (texts reading `ThisItem.Cambios`) and points to the `WhatsNew` component or `app_kit.release_history`.

### Contrast and local startup

- Layered contrast ignores a label and an overlay button that are never visible together, such as section and item rows in one navigation gallery.
- `app_kit.local_demo_users(rows, extra=...)` adds literal fields the user table has and adds `Activo: true` only when the fixtures have an `Activo` column. The demo Admin check follows the same rule.

### Upgrading from 3.6

- Replace the full skill folder with the contents of `powerapps-builder.zip`. Apps that customized the old `galNewsVersions` gallery must style the new `conNewsRelease<N>` rows instead; regenerate and paste their screens again.

## [3.6](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.6) - 2026-12-21

### Filter menus

- Each menu with one to five fields opens in an anchored popover. From six fields onward, use a modal or drawer consistent with the app. The builder and validator count nested inputs and ignore static hidden groups.
- Spanish month names round-trip through the selector, applied filters and summary. Clearing a group preserves other criteria.

### Canvas generation and validation

- Keep approved HTML unchanged when iterating on YAML unless an HTML update is explicitly requested.
- Share responsive search toolbars, profile controls, tinted navigation, form actions and content-sized release history. Local sample apps seed the signed-in tester as Admin. Remove demo seeding before connecting live data.
- Strict validation checks layered contrast across themes and interaction states, plus filter placement, navigation, responsive sizing and local startup. Verify dynamic colors and final behavior in Studio.

### Decorative brand block

- The logo, app title and subtitle in top bars, nav bars and sidebars are visual only by default: no button, hover or keyboard stop. `Sidebar`, `NavigationMenu` and every shell drop their brand buttons; `sidebar(switcher=True)` keeps the workspace switcher when requested.
- Strict validation fails an action over the brand block unless it is marked with `pa_build.brand_action(node, reason)` after the user asks for it.

### Upgrading from 3.5

- Replace the full skill folder with the contents of `powerapps-builder.zip`. Existing `filter_popover` calls remain compatible. Use `filter_panel(..., large_panel="drawer")` for apps with drawer-based forms.

## [3.5](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.5) - 2026-12-20

### Focus by component

- Underlined tabs and compact switches with external labels keep their keyboard stops and omit the rectangular focus border. This can make keyboard focus harder to see. Test Tab and Shift+Tab in Studio Play and use an inset ring where needed.
- Fully expanded KPI and card galleries can omit the outer focus frame. Keep card actions keyboard accessible. Scrollable galleries retain their own focus target.
- Use `app_kit.inset_target` to leave room for profile and row borders. The optional gutter reserves space for a scrollbar.

### Theme menu and validation

- `app_kit.theme_choice` offers Light and Dark. Both the selection and the action use the same mode flag.
- The component manifest records focus exceptions. The validator checks their conditions, reports keyboard review items and flags simulated System theme choices.

### Upgrading from 3.4

- Replace the installed `powerapps-builder` folder with the one in `powerapps-builder.zip`. Regenerate screens and their component manifest together. Run strict validation and check the result in Studio.
- These component changes require no new App.Formulas or App.OnStart definitions for apps already using the current 3.4 theme.

## [3.4](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.4) - 2026-12-20

### Accessibility and keyboard navigation

- Focus borders now default to 1 px. Neutral filters use a muted color derived from each theme, while primary and destructive buttons use contrasting component colors. To apply this update to an existing v3.4 app, regenerate the screens and refresh App.Formulas. This styling change leaves App.OnStart unchanged.
- Generated screens now include accessible text and gallery labels, visible focus indicators for both themes and keyboard support for interactive controls.
- Compound buttons place decorative icons beneath one keyboard target. The original button keeps its bounds and action. Opaque fills use a separate background when needed.
- Compact toggles can retain an external caption with `external_label=True`.

### Responsive text and startup

- `pa_build.ellipsis` guards against negative lengths in Power Fx `Left` while a responsive layout is loading or resizing.
- `app_kit.sample_table` supports read-only demo tables in App.Formulas. Startup with shared loads omits the unused build marker.

### Validation and design review

- The validator reports accessibility, Power Fx, startup, modal, architecture and performance findings separately. It flags icon click forwarding and potentially negative text lengths.
- Review items highlight unused state, static collection candidates, repeated layouts and gallery complexity. Preserve visual fidelity and verify interactions in Studio before restructuring a screen. Local estimates do not reproduce the Studio score.

### Upgrading from 3.3

- Replace the installed `powerapps-builder` folder with the one in `powerapps-builder.zip`. Regenerate screens and install the matching App.Formulas and App.OnStart blocks together. Run OnStart and check the entry screen.
- Rerun App Checker and test keyboard navigation, focus, clicks on icons and responsive text in Studio Play.

## [3.3](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.3) - 2026-12-20

### New project interviews

- New designs and replicas each have nine starting questions. The builder asks for the app name first when missing, reuses answers already supplied and records decisions you delegate.
- Direct YAML follows the same discovery process. Revisions and defect screenshots keep the existing project context.

### Shared startup data

- Pass an ordered list of startup expressions to `pa_build.app_startup(..., loads=[...])`. The generator initializes shared collections once in App.OnStart and keeps the load out of the entry screen.
- Use `varLoading`, `varLoaded` and `varLoadFailed` to show progress, gate access and handle a failed load. Keep optional data on demand and use delegable queries for large sources.
- Strict validation flags repeated ClearCollect targets, unguarded sample resets and common OnVisible reads that can run before startup completes.

### Upgrading from 3.2

- Replace the installed `powerapps-builder` folder with the folder in `powerapps-builder.zip`. Existing app generators can adopt `loads` incrementally.
- When migrating an app, remove duplicate screen seeds, regenerate the screens and install the matching App.Formulas and App.OnStart blocks. Verify cold start, retry and navigation after edits in Studio Play.

## [3.2](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.2) - 2026-12-20

### Modal visibility and dismissal

- Use `app_kit.modal_mode("varTxMode", "Transferir", "Solicitar")` to generate an explicit visibility formula and one close action for Cancel, X and the backdrop.
- Strict validation now flags standard modal layers that are always visible, accept any nonempty text mode, or have missing or inconsistent dismissal actions. Regression tests cover two screens sharing the same mode.
- Verify each exit in Studio Play. Reopen the dialog, navigate away and back, and confirm the screen underneath accepts clicks. Static checks cannot verify runtime behavior.

### Upgrading from 3.1

- Replace the installed `powerapps-builder` folder with the folder in `powerapps-builder.zip`.
- Existing calls to `app_kit.layer` must supply a close action, including layers with transparent backdrops. For a Boolean flag, use `close="Set(varOpen, false)"`.

## [3.1](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.1) - 2026-12-20

### Renamed the skill to `powerapps-builder`

- Use `powerapps-builder` for complete canvas apps, individual screens, HTML previews, YAML validation and Power Fx reviews. The internal YAML tools remain bundled.
- Extract `powerapps-builder.zip` into your skills directory. Move the previous `powerapps-screen-builder` folder outside that directory to avoid duplicate entries.
- Replace `skills/powerapps-screen-builder/` with `skills/powerapps-builder/` in existing scripts. The paths inside the folder are unchanged.

## [3.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v3.0) - 2026-12-20

### One skill for design and technical work

- Install and invoke only `powerapps-screen-builder`. It now includes the YAML guide, Studio control catalog, component library, patterns and validation tools.
- Start a new build from a brief or reference image, choose HTML previews or request YAML directly. Existing YAML fixes, validation and Power Fx reviews skip design discovery and mockups.

### Upgrading from 2.x

- Move the standalone `powerapps-yaml` folder outside your skills directory and replace `powerapps-screen-builder` with the complete 3.0 folder.
- Update build script imports from `skills/powerapps-yaml/scripts` to `skills/powerapps-screen-builder/core/powerapps-yaml/scripts`. From the installed builder directory, run `python3 core/powerapps-yaml/scripts/validate.py --strict <file>`.

## [2.4](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v2.4) - 2026-12-20

This release covers all changes since [v2.0](https://github.com/Samir-MM/Power-Apps-Kit/compare/v2.0...v2.4).

### Added

- Build apps with the shared `app_kit.py` module. It provides light and dark themes, Lucide icons, layout helpers and adapters for the component library.
- Preview screen proposals in the offline HTML viewer. Use `build_mock.py` and `check_mock.py` to generate and check the mockups before building YAML.
- Show users the current app version and its release history with the new `WhatsNew` component.
- Run delegation checks with `validate.py --source sharepoint`, `--source dataverse` or `--source sql`. Use `--lists` to identify collections that will become remote lists. The `--sharepoint` alias still works.
- Detect unchecked writes, conflicting operations in `Concurrent`, gallery update loops and repeated data calls per row. The Power Fx guide now covers conflict handling, offline storage and delegation by data source.
- Catch malformed formulas and SVGs, unknown icon keys, clipped rows and missing space for focus rings or conditional borders. The validator also warns about lost bottom padding on scrolling screens.

### Changed

- **New app setup** now produces two files. Paste `.Formulas.txt` into `App.Formulas` for shared themes, icons and derived values, and `.OnStart.txt` into `App.OnStart` for mutable defaults. The setup guide provides separate copy actions, including in guide-only builds. Existing single-block installs can keep using `app_onstart`.
- Build screens from library components and start app layouts with a `Shell*` component. Whole-app validation now requires a component manifest and an explanation for custom controls.
- Number screens in flow order, with the setup guide first. Build numbers let the entry screen detect outdated theme and icon data.
- Delay text input updates to reduce repeated filtering. The build workflow now asks for list sizes to help choose between local collections and delegable queries.

### Fixed

- Correct row heights and spacing in time pickers, tables, mobile layouts and scrolling screens. Invisible click targets no longer draw focus rings over visible controls.
- Avoid false warnings for nested local data sources and record-only `Patch` calls. Correct variable scope checks and handling of quoted Power Fx literals.
- Check that both startup files match the guide’s copy actions and keep behavior formulas out of named definitions. Detect missing files even without a guide and ignore stale formula files in legacy builds.

## [2.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v2.0) - 2026-12-18

### Added

- Ship 198 Studio-tested components adapted from shadcn/ui, with theme tokens, standalone `.pa.yaml` exports and an offline browser in `components/shadcn/Catalogo.html`.
- Build screens from a reference image using design tokens, `shadcn.component()` and `pa_build`. Install the two skills side by side so the builder can load the YAML catalog and tools.
- Add strict offline validation for formula syntax, gallery template sizes, text heights and padded auto-layout containers.

### Breaking changes

Seven library components changed names. Update direct calls using the table below. The `Drawer` variant `center` and the `Toggle` variant `list` still resolve to the renamed components.

| Previous name | New name |
| --- | --- |
| `IconButton` | `ButtonIcon` |
| `ToggleGroup` | `TabsSegmented` |
| `ToggleList` | `SwitchList` |
| `DrawerCenter` | `DialogForm` |
| `ContextMenu` | `DropdownMenuRow` |
| `NestedDropdown` | `DropdownMenuNested` |
| `MultiSelect` | `ComboboxMultiple` |

## [1.0.1](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v1.0.1) - 2026-12-17

- Fix relative links in the screen builder’s `flow-a-build.md`, including the control catalog reference.

## [1.0](https://github.com/Samir-MM/Power-Apps-Kit/releases/tag/v1.0) - 2026-12-17

- Introduce `powerapps-screen-builder` for creating and verifying canvas screens and `powerapps-yaml` for the control catalog, patterns and validation tools.
