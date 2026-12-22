# Power Apps Kit

**Español** · [English](README.en.md)

**Crea aplicaciones de Power Apps conversando con una IA.** Cuentas lo que necesitas, ves la app en tu navegador y la pegas en Power Apps. Es gratis y funciona con Claude Code y Codex.

![Una app de atención al cliente: aprobada en el navegador, pegada en Power Apps y funcionando](.github/assets/demo.gif)

*App de ejemplo hecha con este kit, después de varias rondas de cambios.* **[Ver el diseño de referencia: KirriDesk, de Fikri Studio](https://dribbble.com/shots/23136873-KirriDesk-Explore-Customer-SaaS-Customer-Service-Management)**

## Cómo funciona

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 460, "rankSpacing": 26, "padding": 10}}}%%
flowchart TD
    A["<b>1. Cuentas tu idea</b><br/>con un texto, una imagen o un video"]:::tu
    B["<b>2. Respondes una entrevista corta</b><br/>quién la usa, qué datos guarda, qué estilo quieres"]:::tu
    C["<b>3. Confirmas el resumen</b><br/>con lo que tendrá tu app"]:::tu
    D["<b>4. La IA crea la app</b><br/>y busca errores"]:::ia
    E["<b>5. La pruebas en tu navegador</b><br/>y la apruebas"]:::tu
    F["<b>6. La IA te entrega la app</b><br/>en un archivo listo para pegar"]:::ia
    G(["<b>7. La pegas en Power Apps y funciona</b>"]):::fin
    A --> B --> C --> D --> E --> F --> G
    E -.->|"¿Quieres cambios?"| D
    classDef tu fill:#DCFCE7,stroke:#15803D,color:#14532D
    classDef ia fill:#EEF0F3,stroke:#646B78,color:#1F2937
    classDef fin fill:#15803D,stroke:#15803D,color:#FFFFFF
```

En verde, lo que haces tú. En gris, lo que hace la IA.

## Componentes

El kit trae 218 componentes con estilo. Estas son piezas armadas y personalizadas con el kit, funcionando en Power Apps:

![Lámina con botones, calendario, gráficos, menús, avisos y otros componentes en Power Apps](.github/assets/components.jpg)

## Instálalo

Necesitas [Claude Code](https://claude.com/claude-code) o [Codex](https://openai.com/codex/), [Node.js](https://nodejs.org), [Python](https://www.python.org/downloads/) y acceso a Power Apps.

Copia estas dos líneas en la terminal:

```sh
npx skills add Samir-MM/Power-Apps-Kit -g -a claude-code codex
python3 -m pip install pyyaml
```

Después abre una conversación nueva. ¿No usas la terminal o algo falló? Pega las dos líneas en Claude Code o Codex y pídele que lo instale por ti.

## Pide tu primera app

Escribe lo que necesitas, con tus palabras. Si tienes una imagen de referencia, adjúntala:

```text
Usa powerapps-builder para crear una app de pedidos de compra.
Los empleados crean pedidos, los jefes los aprueban y todos ven el estado.
```

## Pégala en Power Apps

1. **Abre una app en blanco.** En la **Vista de árbol**, selecciona una pantalla y pega.
2. **Abre la pantalla `scr0WelcomeSetup`** y pulsa **Vista previa** (▷). Es una guía que ya viene en tu app.
3. **Sigue sus tres pasos.** Tiene un botón para copiar cada código y te dice dónde pegarlo.
4. **Pulsa Abrir la app.** Ya puedes probarla con datos de ejemplo.

| Lista de clientes | Ficha de un cliente |
|---|---|
| ![Lista de clientes con filtros y etiquetas](.github/assets/customers.jpg) | ![Ficha de un cliente con cifras, pestañas y tickets](.github/assets/customer.jpg) |

## Antes de empezar, ten en cuenta

- **Cuida cada detalle, y tú decides el final.** La IA revisa y valida tu app antes de entregártela. ¿Quieres ajustar algo? Pídelo con tus palabras o envía una captura, y lo mejora contigo.
- **Los datos de ejemplo no se guardan.** Para usar la app de verdad, pide conectarla a SharePoint.
- **Tú tienes el control.** El kit no entra en tu cuenta: tú pegas, guardas y publicas.

¿Tienes un problema? [Cuéntalo aquí](https://github.com/Samir-MM/Power-Apps-Kit/issues) con una captura, sin datos privados.

## Para quien quiera más detalle

[Guía técnica](skills/powerapps-builder/core/powerapps-yaml/GUIDE.md) · [Los 218 componentes](skills/powerapps-builder/core/powerapps-yaml/references/shadcn.md) · [Cambios y actualización](CHANGELOG.md)

---

Íconos de [Lucide](https://lucide.dev). Estilo inspirado en [shadcn/ui](https://ui.shadcn.com). [Licencia MIT](LICENSE). Sin relación con Microsoft.
