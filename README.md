# Power Apps Kit

**Español** · [English](README.en.md)

**Crea aplicaciones de Power Apps conversando con una IA.** Cuentas lo que necesitas, ves la app en tu navegador y la pegas en Power Apps. Es gratis y funciona con Claude Code y Codex.

![Una app de atención al cliente: aprobada en el navegador, pegada en Power Apps y funcionando](.github/assets/demo.gif)

*App de ejemplo hecha con este kit, después de varias rondas de cambios.*

## Cómo funciona

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 460, "rankSpacing": 26, "padding": 10}}}%%
flowchart TD
    A["<b>1. Cuentas tu idea</b><br/>con un texto, una imagen o un video"]:::tu
    B["<b>2. Respondes una entrevista corta</b><br/>quién la usa, qué datos guarda, qué estilo quieres"]:::tu
    C["<b>3. Confirmas el resumen</b><br/>con lo que tendrá tu app"]:::tu
    D["<b>4. La IA crea la app</b><br/>y busca errores"]:::ia
    E["<b>5. La pruebas en tu navegador</b><br/>y la apruebas"]:::tu
    F["<b>6. La IA te da 3 archivos</b><br/>listos para pegar"]:::ia
    G(["<b>7. Los pegas en Power Apps y tu app funciona</b>"]):::fin
    A --> B --> C --> D --> E --> F --> G
    E -.->|"¿Quieres cambios?"| D
    classDef tu fill:#DCFCE7,stroke:#15803D,color:#14532D
    classDef ia fill:#EEF0F3,stroke:#646B78,color:#1F2937
    classDef fin fill:#15803D,stroke:#15803D,color:#FFFFFF
```

En verde, lo que haces tú. En gris, lo que hace la IA.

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

Abre una app en blanco y pega los tres archivos en este orden:

| | Archivo | Dónde se pega |
|---|---|---|
| 1 | El que termina en `.pa.yaml` | En la **Vista de árbol**: selecciona una pantalla y pega |
| 2 | El que termina en `.Formulas.txt` | En **App**, propiedad **Formulas** |
| 3 | El que termina en `.OnStart.txt` | En **App**, propiedad **OnStart**. Después elige **Ejecutar OnStart** |

La app abre con datos de ejemplo, para que la pruebes enseguida.

| Lista de clientes | Ficha de un cliente |
|---|---|
| ![Lista de clientes con filtros y etiquetas](.github/assets/customers.jpg) | ![Ficha de un cliente con cifras, pestañas y tickets](.github/assets/customer.jpg) |

## Antes de empezar, ten en cuenta

- **Puede necesitar varias rondas.** Si algo se ve mal en Power Apps, envía una captura a la IA y pídele que lo corrija.
- **Los datos de ejemplo no se guardan.** Para usar la app de verdad, pide conectarla a SharePoint.
- **Tú tienes el control.** El kit no entra en tu cuenta: tú pegas, guardas y publicas.

¿Tienes un problema? [Cuéntalo aquí](https://github.com/Samir-MM/Power-Apps-Kit/issues) con una captura, sin datos privados.

## Para quien quiera más detalle

[Guía técnica](skills/powerapps-builder/core/powerapps-yaml/GUIDE.md) · [Los 218 componentes](skills/powerapps-builder/core/powerapps-yaml/references/shadcn.md) · [Cambios y actualización](CHANGELOG.md)

---

Ejemplo inspirado en [KirriDesk](https://dribbble.com/shots/23136873-KirriDesk-Explore-Customer-SaaS-Customer-Service-Management), de Fikri Studio. Íconos de [Lucide](https://lucide.dev). Estilo inspirado en [shadcn/ui](https://ui.shadcn.com). [Licencia MIT](LICENSE). Sin relación con Microsoft.
