# Power Apps Kit

**Español** · [English](README.en.md)

**Crea aplicaciones de Power Apps conversando con una IA.** Cuentas lo que necesitas, ves la app en tu navegador y la pegas en Power Apps. Es gratis y funciona con Claude Code y Codex.

![Una app de atención al cliente: aprobada en el navegador, pegada en Power Apps y funcionando](.github/assets/demo.gif)

*App de ejemplo hecha con este kit, después de varias rondas de cambios.*

- **Diseño de referencia:** [KirriDesk, de Fikri Studio](https://dribbble.com/shots/23136873-KirriDesk-Explore-Customer-SaaS-Customer-Service-Management)
- **Código YAML:** [Español](https://raw.githubusercontent.com/Samir-MM/Power-Apps-Kit/main/examples/customer-service.pa.yaml) · [Inglés](https://raw.githubusercontent.com/Samir-MM/Power-Apps-Kit/main/examples/customer-service.decimal-point.pa.yaml)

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

El kit trae 227 componentes con estilo. Estas son piezas armadas y personalizadas con el kit, funcionando en Power Apps:

![Lámina con botones, calendario, gráficos, menús, avisos y otros componentes en Power Apps](.github/assets/components.jpg)

- **Diseño de referencia:** [shadcn/ui](https://ui.shadcn.com)
- **Código YAML:** [Ver](https://raw.githubusercontent.com/Samir-MM/Power-Apps-Kit/main/examples/components.pa.yaml)

## Otro ejemplo: finanzas personales

![Comparación: a la izquierda, el diseño de referencia Fintrack; a la derecha, el tablero de finanzas en Power Apps](.github/assets/finance-comparison.jpg)

- **Diseño de referencia:** [Fintrack, de Yasir Noori](https://dribbble.com/shots/27867493-Finance-Dashboard-UI-Design-Fintrack)
- **Código YAML:** [Español](https://raw.githubusercontent.com/Samir-MM/Power-Apps-Kit/main/examples/finance.pa.yaml) · [Inglés](https://raw.githubusercontent.com/Samir-MM/Power-Apps-Kit/main/examples/finance.decimal-point.pa.yaml)

## Instálalo

Necesitas [Claude Code](https://claude.com/claude-code) o [Codex](https://openai.com/codex/), [Node.js](https://nodejs.org), [Python](https://www.python.org/downloads/) y acceso a Power Apps.

Copia estas dos líneas en la terminal:

```sh
npx skills add Samir-MM/Power-Apps-Kit -g -a claude-code codex
python3 -m pip install pyyaml
```

Esto instala la skill **`powerapps-builder`**. Nómbrala en tu pedido para usarla.

Después abre una conversación nueva. ¿No usas la terminal o algo falló? Pega las dos líneas en Claude Code o Codex y pídele que lo instale por ti.

## Pide tu primera app

Escribe lo que necesitas, con tus palabras. Si tienes una imagen de referencia, adjúntala:

```text
Usa powerapps-builder para crear una app de pedidos de compra.
Los empleados crean pedidos, los jefes los aprueban y todos ven el estado.
```

**¿Es una app grande?** Dilo también: qué busca cada persona al entrar y qué registros llevan detalle, como los productos de un pedido. El kit arma el menú lateral, un inicio con cifras y gráficos, y las líneas dentro de cada registro.

## Pégala en Power Apps

1. **Abre una app en blanco.** En la **Vista de árbol**, selecciona una pantalla y pega.
2. **Abre la pantalla `scr0WelcomeSetup`** y pulsa **Vista previa** (▷). Es una guía que ya viene en tu app.
3. **Sigue sus tres pasos.** Tiene un botón para copiar cada código y te dice dónde pegarlo.
4. **Pulsa Abrir la app.** Ya puedes probarla con datos de ejemplo.

| Lista de clientes | Ficha de un cliente |
|---|---|
| ![Lista de clientes con filtros y etiquetas](.github/assets/customers.jpg) | ![Ficha de un cliente con cifras, pestañas y tickets](.github/assets/customer.jpg) |

## Qué hace en tu computadora

- **Archivos:** crea y cambia los de la carpeta de tu proyecto.
- **Programas:** usa Python y Node.js para generar y revisar la app. El kit no envía tus datos a ningún servidor; lo que escribes en la conversación lo procesa la IA que uses.
- **Proyectos de otras personas:** pueden traer su propio código Python. Las pantallas propias (`custom`) no se ejecutan sin tu permiso (`--allow-custom`). Revisa ese código antes de aceptar.
- **SharePoint:** el kit no se conecta. Si quieres datos reales, te da un script que ejecutas tú con tu cuenta. Solo crea listas, sus datos y los permisos de las dos que deciden los roles: si alguna ya existe, se detiene sin cambiar nada.

## Para quien quiera más detalle

[Guía técnica](skills/powerapps-builder/core/powerapps-yaml/GUIDE.md) · [Los 227 componentes](skills/powerapps-builder/core/powerapps-yaml/references/shadcn.md) · [Cambios y actualización](CHANGELOG.md) · [Contar un problema o una idea](https://github.com/Samir-MM/Power-Apps-Kit/issues)

---

Íconos de [Lucide](https://lucide.dev). Estilo inspirado en [shadcn/ui](https://ui.shadcn.com). [Licencia MIT](LICENSE). Sin relación con Microsoft.
