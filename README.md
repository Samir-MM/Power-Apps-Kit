# Power Apps Kit

[Español](#español) · [English](#english)

## Español

Dos skills para crear y validar pantallas de aplicaciones de lienzo de Power Apps en YAML.

- `powerapps-screen-builder` guía la creación y verificación de pantallas.
- `powerapps-yaml` incluye reglas de Power Fx y diseño, catálogo de controles, patrones y herramientas Python.

### Instalación

Copia ambas carpetas de `skills/` al directorio de skills de tu agente. Deben quedar juntas. Instala Python 3 y ejecuta desde la raíz del repositorio

```sh
python3 -m pip install -r requirements.txt
```

Invoca `powerapps-screen-builder` con una descripción o imagen de referencia. Para validar un archivo

```sh
python3 skills/powerapps-yaml/scripts/validate.py --strict /ruta/pantalla.pa.yaml
```

Pega el YAML en Power Apps Studio para comprobar la pantalla. La actualización del catálogo requiere un espacio local con evidencias de Studio.

## English

Two skills for building and validating Power Apps canvas screens in YAML.

- `powerapps-screen-builder` guides screen creation and verification.
- `powerapps-yaml` provides Power Fx and layout rules, a control catalog, patterns, and Python tools.

### Installation

Copy both folders from `skills/` into your agent's skills directory, keeping them side by side. Install Python 3 and run from the repository root

```sh
python3 -m pip install -r requirements.txt
```

Invoke `powerapps-screen-builder` with a description or reference image. To validate a file

```sh
python3 skills/powerapps-yaml/scripts/validate.py --strict /path/to/screen.pa.yaml
```

Paste the YAML into Power Apps Studio to verify the screen. Catalog updates require a local workspace with Studio evidence.

## Licencia / License

[MIT](LICENSE)
