"""A small app spec shared by the tests of the spec, the SharePoint build and the preview."""
import contextlib
import io
import sys
from pathlib import Path

CORE = Path(__file__).parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import app_spec  # noqa: E402

SPEC = """\
app: Taller
tagline: Equipos y revisiones
support: soporte@example.com
roles: {Lector: Consulta, Editor: Técnico, Admin: Jefatura}
brand:
  light: {primary: "#0F766E"}
  dark: {primary: "#0F766E"}
welcome:
  layout: centered
nav:
  - {title: Equipos, icon: wrench, open: Machine}
  - {title: Revisiones, icon: clipboard-check, open: Check}
  - {title: Usuarios, icon: users, open: users}
users:
  title: Usuarios
  subtitle: Personas y roles
  field: {Area: [Planta, Oficina]}
  sample: |
    Nombre | Correo | Area | Rol
    Ana Soto | ana@example.com | Planta | Admin
    Luis Vera | luis@example.com | Oficina | Lector
access:
  - {screen: Equipos, description: Inventario, role: Lector, opens: Machine}
entities:
  Machine:
    names: [equipo, equipos, m]
    title: Codigo
    status: Estado
    delete: Editor
    form: page
    fields:
      Codigo: {label: Código, type: text, required: yes, unique: yes, max: 10}
      Estado: {type: choice, required: yes, initial: Activo, options: {Activo: success, Baja: neutral}}
      Encargado: {type: person}
      Compra: {type: date}
      Horas: {type: number, min: 0}
      Notas: {type: long}
    sample: |
      ID | Codigo | Estado | Encargado | Compra | Horas
      10 | EQ-1 | Activo | Ana Soto | 2026-01-15 | 120
      20 | EQ-2 | Baja | | |
  Check:
    names: [revisión, revisiones, f]
    title: Folio
    form: page
    detail: {layout: single}
    fields:
      Folio: {type: text, required: yes, max: 10}
      EquipoID: {label: Equipo, type: record, of: Machine, required: yes}
      Conforme: {type: bool}
    sample: |
      Folio | EquipoID | Conforme
      R-1 | EQ-2 | sí
"""


def spec_file(folder, *changes, text=SPEC):
    """The spec written in folder, after replacing each (old, new)."""
    for old, new in changes:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    path = Path(folder) / "taller.app.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def run(*args):
    """(exit code, printed text) of app_spec.py. The validator runs in its own process and is not captured."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = app_spec.main([str(a) for a in args])
    return code, out.getvalue()
