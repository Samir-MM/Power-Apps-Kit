# Power Apps YAML skills

Objective: build two manually invoked skills (`skills/powerapps-yaml`, `skills/powerapps-screen-builder`) whose control catalog is 100% verified by pasting into Power Apps Studio.
Branch: main (local only, no remote). Delivery: local work-unit commits. Test runner: Power Apps Studio paste (manual, via browser).

## Specs

- S1: "no quiero que coloques componentes en la skill que no estén verificados" — every control and property in the catalog was pasted in Studio and its effect observed.
- S2: Skills live in `skills/` (not `.claude`), invoked manually. Names: `powerapps-yaml` (knowledge + catalog), `powerapps-screen-builder` (flow A build a screen, flow B verify/add a control).
- S3: Catalog per control: `<Control>.json` (machine-readable, for a deterministic HTML→YAML builder) + `<Control>.pa.yaml` (verified sample).
- S4: Document controls as Studio inserts them; no design system yet. Modern and classic both; preview controls included and marked `preview`.
- S5: Verify all properties (visual, behavior, data, accessibility) by setting a non-default value in the panel and reading "View code".
- S6: Screen properties and `Navigate` pattern; App node out of scope.
- S7: Responsive patterns for desktop, tablet, phone, verified in Studio.
- S8: Naming: type prefix, camelCase, English, unique app-wide.
- S9: Everything in English. `gotchas.md` separate, ideally empty.
- S10: Final cleanup (knowledge-base, screens, design, Ideas, this file) only after user confirmation; CLAUDE.md shrinks.

## Tasks

- T1 (S2) inline — repo + skeleton — done (5c4c02f)
- T2 (S1,S3,S5) inline — pilot ModernText, JSON schema via tools/build_catalog.py — done (3a8d76e)
- T4 (S1,S4,S5) inline — form controls (batch 1, 12) and display/navigation controls (batch 2, 19) — done
- T3 (S1,S4,S5) inline — containers
- T5 (S1,S4,S5) inline — gallery, table, icon, image, rectangle, HtmlViewer
- T6 (S1,S4,S5) inline — charts, tabs, rest, classics
- T7 (S6,S7) inline — screen props, navigation, responsive
- T8 (S8,S9) inline — write skill docs
- T9 (S10) inline — cleanup (needs user confirmation)

## Log

- L1 (2026-12-14): "Procede hasta terminar todos los pasos" after the grilling session (Q1–Q33) settled the design.
- L2 (2026-12-14): Verification method proven. Write YAML → `pbcopy` → click canvas → cmd+V in Studio → select → cmd+C → `pbpaste` → diff. Studio drops properties equal to the default on copy-back, so the diff reveals defaults. Unknown property name → whole paste rejected with `PA2108 Unknown property 'X' for control type 'ModernText@1.0.2'`. Invalid enum value → pasted but red X error; App checker "Fórmulas (N)" counts them.
- L3 (2026-12-14): Insert menu inventory (es-ES UI). Layout: Contenedor, Contenedor horizontal, Contenedor vertical, Contenedor de cuadrícula, Galería vertical, Galería horizontal, Galería de altura flexible, Encabezado, Galería de tarjetas (preview), Cuadrícula de datos, Tabla (preview), Formulario. Input: Botón, Entrada de texto, Entrada numérica, Menú desplegable, Cuadro combinado, Selector de fecha, Casilla de verificación, Botón de selección, Alternar, Archivos adjuntos, Entrada de dirección (premium), Entrada manuscrita, Lista de pestañas, Barra de herramientas (preview), Control deslizante, Calificación, Cuadro de lista, Editor de texto enriquecido. Display: Tarjeta de métricas (preview), Texto, Botón de información, Icono, Avatar, Grupo de avatares (preview), Persona (preview), Distintivo, Tarjeta, Ruta de navegación (preview), Barra de progreso, Indicador giratorio, Vínculo, Temporizador, Texto HTML. Media: Imagen, Cámara, Lector de código de barras, Agregar imagen, Stream (preview), Vídeo, Audio, Micrófono, Objeto 3D, Importar, Exportar, Visor de PDF (experimental), Mapa (premium). Charts: columnas, circular, líneas, Icono de Power BI. Shapes: Rectángulo, Círculo, Flecha atrás, Flecha siguiente, Triángulo, Círculo de un cuarto, Semicírculo, Círculo de tres cuartos, Estrella 5/6/8/12, Triángulo rectángulo, Octágono, Pentágono. AI (premium): business card, receipt, form processor, text recognizer. Mobile (preview): Visor de PDF, Entrada de lápiz, Geolocalización, Escáner DataWedge. Mixed Reality: Ver en MR, Ver forma en MR, Medir en MR, Marcado en MR. Classic: Etiqueta, Botón, Galería vertical/horizontal/altura flexible en blanco, Formulario de edición, Formulario de presentación, Entrada de texto, Lista desplegable, Cuadro combinado, Selector de fecha, Casilla, Botón de selección, Alternar, Control deslizante, Clasificación. Classic icons.
- L4 (2026-12-14): User paused: "esto no se ha hecho anteriormente? ... tal vez ahorranos la chamba de documentar los componentes y solo validar". Found prior art: quantumdread/appforge (MIT, `knowledge/catalogs/control-properties.yml`, 112 controls with property names, types and enums, extracted from Microsoft's Canvas Authoring MCP `describe_control`); YKUNAKORN/power-app-yaml (Claude skill HTML→pa.yaml, smaller `controls.yaml`); microsoft/power-platform-skills (official canvas plugin, needs CanvasAuthoringMcpServer + .NET 10). Copy-back of 36 inserted modern controls saved: types/versions confirmed in this tenant (e.g. ModernDropdown@1.0.4, ModernCombobox@1.1.3, Header@0.0.44, GroupContainer@1.5.0 Variant GridLayout). Awaiting user decision on reusing appforge as the property source.
- L5 (2026-12-14): User: "Sí, súmalas y arranca a validar" (adds offline validator, layout patterns, Power Fx reference).
- L6 (2026-12-14): Batch 2 verified (19 controls). A/B/E/V probes 0 errors after type-overrides.yaml fixed appforge types (Toolbar Alignment/Layout/Padding and Header Style are Text; Header Logo/UserImage are records {Value: image}). Inline SVG images need EncodeUrl. A record with a wrong field name pastes silently and renders nothing: visual checks are mandatory. Remaining unverified: ModernAttachments.Items (needs a data source). ModernMetricCard and ModernBreadcrumb are absent from appforge; their properties must come from Studio.
- L7 (2026-12-14): Block 3 verified (commit 4d42da0): GroupContainer x3 variants, Gallery x3, ModernCardGallery, ModernDataGrid + ModernDataGridColumn, Table + TableDataField, Form x2, FormViewer. New rules: Form/FormViewer need node key `Layout: Vertical` (PA1011); column children carry `IsLocked: true`; DataGrid columns display in reverse child order; PowerAppsOneGrid enums are quoted ('PowerAppsOneGrid.X'.Value); ` #` in a plain YAML formula starts a comment; CardGallery needs Subtitle/Description/Image/HeaderImage set with inline data; GridLayout child End lines are exclusive. Builder now rejects duplicate YAML keys (found a duplicate PenInput entry that swallowed ModernAttachments notes). Unverified: Form/FormViewer DataSource+Item, ModernAttachments.Items (need a connected source).
- L8 (2026-12-14): Block 4 verified: 11 shapes + Image/Label/Classic/Icon (b7), media + charts (b8, d7), 10 classic inputs (b9); A/B/E/V all 0 errors. Fixes: vendored appforge YAML read `Off` as boolean (YAML 1.1) so Live.Off became Live.False; tools now load with YAML 1.2 booleans. Classic/DatePicker Language needs a language tag. Catalog: 73 controls. Next: screens, navigation, responsive.
