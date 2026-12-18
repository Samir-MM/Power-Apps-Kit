# Power Apps skills

Two skills that build Power Apps canvas screens as YAML you paste into Power Apps Studio, plus a component library adapted from shadcn/ui. Copy both folders inside `skills/` side by side into your skills directory: they link to each other. You need Python 3 with PyYAML, and Power Apps Studio to test a paste.

| Folder | Purpose |
|---|---|
| `skills/powerapps-screen-builder/` | Entry skill: the workflow to build a screen, or one identical to a reference image |
| `skills/powerapps-yaml/` | Rules, Studio-verified control catalog, layout, Power Fx, patterns, YAML builder, SVG converter, validator and the component library (`scripts/shadcn.py`) |
| [components/shadcn](components/shadcn/README.md) | Every library component exported as a standalone `.pa.yaml`, and `Catalogo.html` to browse them offline |

To start, invoke `powerapps-screen-builder` with a reference image or a screen description. It builds from the library components first and loads `powerapps-yaml` from the adjacent folder. To validate a screen, run this from the directory that holds the two skills:

```sh
python3 powerapps-yaml/scripts/validate.py --strict /path/to/screen.pa.yaml
```

Regenerate the exported components after changing the library:

```sh
python3 -B components/shadcn/build.py
```

A control or property that is not in the catalog is not used. Report it so the maintainer verifies it in Studio and adds it to the catalog.
