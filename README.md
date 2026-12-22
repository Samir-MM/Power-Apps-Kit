# Power Apps Kit

Install **powerapps-builder** to design a Power Apps canvas app, turn a reference image into pasteable YAML, or diagnose a Studio paste error. The same skill handles HTML previews, Power Fx reviews and strict validation.

## Install or upgrade

Copy [powerapps-builder](skills/powerapps-builder/) with all its contents into your skills directory. The resulting path should be `~/.claude/skills/powerapps-builder/SKILL.md` or `~/.codex/skills/powerapps-builder/SKILL.md`. Use Python 3 with PyYAML. Browser checks for HTML previews also use Playwright and Pillow.

**Upgrading from 3.x** — Replace the whole `powerapps-builder` folder. `core/powerapps-yaml/scripts` is gone: build scripts add `core/powerapps-yaml` to `sys.path` and `import kit_paths` before `pa_build`, `app_kit`, `shadcn` or `icons`. Run the validator from `core/powerapps-yaml/validate/validate.py`.

**Upgrading from 3.0 or earlier** — Move `powerapps-screen-builder` and any standalone `powerapps-yaml` outside the skills directory before installing the new folder. Update build scripts to use `skills/powerapps-builder/scripts` for mockups and `skills/powerapps-builder/core/powerapps-yaml` (then `import kit_paths`) for YAML. The [YAML guide](skills/powerapps-builder/core/powerapps-yaml/GUIDE.md), catalog, patterns and tools are bundled with the builder.

## Use

Invoke `powerapps-builder` with a screen description or reference image. Approve the app in a browser preview before pasting it; if the look is open, compare two layouts first. For an existing screen, provide the file and ask for validation, a specific fix or a Power Fx review. Those requests skip the design interview.

Run the validator from the installed skill directory with the following command.

```sh
python3 core/powerapps-yaml/validate/validate.py --strict /path/to/screen.pa.yaml
```

Confirm the paste in Power Apps Studio. Report missing controls or properties for verification before using them.

## Where an app is saved

Each app has its own folder in `screens/`. Create it from the installed skill directory:

```sh
python3 core/powerapps-yaml/build/project_tree.py new "Ruta Norte" --root /path/to/project
```

Edit `src/`, approve `design/preview.html` and paste `output/`. The builders refuse to write outside that tree and the strict validator checks it. See [the project structure](skills/powerapps-builder/references/project-structure.md).

**Upgrading a project** — `python3 core/powerapps-yaml/build/project_tree.py check /path/to/project/screens` lists what to move and where. Move `<app>.app.yaml` to `src/app.spec.yaml`, keep one app per folder and build again.

## Libraries

Every control comes from the component library and every icon from the icon library. Both ship inside the skill:

```text
core/powerapps-yaml/
├── catalog/              controls and properties verified in Studio (generated)
├── library/
│   ├── components/       shadcn/ui components for Power Apps (shadcn.py) and the app kit (app_kit.py)
│   ├── templates/        whole screens in your app's style (templates.py)
│   ├── spec/             a whole app from one short file (app_spec.py)
│   └── icons/            every Lucide icon (lucide.json, icons.py, ISC license)
├── build/                YAML builders, preview and project folder (pa_build.py, preview.py, project_tree.py)
├── validate/             strict validator and contrast check
├── patterns/             pieces verified in Studio
└── references/           rules by topic
```

Print one component or find an icon from the installed skill directory:

```sh
python3 core/powerapps-yaml/library/components/shadcn.py Drawer --instance Orders
python3 core/powerapps-yaml/library/icons/icons.py search delete
```

A build script adds `core/powerapps-yaml` to `sys.path` and imports `kit_paths` first, then `pa_build`, `app_kit`, `shadcn` or `icons`.

## App spec

For an app of records you do not need a mock and a build script: one short file describes the brand, people, roles, records and fields, and the same file gives the preview, the app and its SharePoint lists.

```bash
python3 core/powerapps-yaml/library/spec/app_spec.py preview src/app.spec.yaml      # the app running in your browser
python3 core/powerapps-yaml/library/spec/app_spec.py build src/app.spec.yaml        # paste-ready YAML on sample data
python3 core/powerapps-yaml/library/spec/app_spec.py sharepoint src/app.spec.yaml   # the app over SharePoint lists, and the lists
```

The format and a complete example are in [the spec reference](skills/powerapps-builder/core/powerapps-yaml/references/app-spec.md).

## Screen templates

Common screens come ready to adapt: welcome, user management, record list, record detail and create/edit form. Each has several layouts and takes your colors, corners, font, texts and fields, so two apps do not look the same. They are optional: the builder uses components for any screen a template does not fit. See [the template reference](skills/powerapps-builder/core/powerapps-yaml/references/templates.md) for a complete app, or list them from the installed skill directory:

```sh
python3 core/powerapps-yaml/library/templates/templates.py
```
