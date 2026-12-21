# Power Apps Kit

Install **powerapps-builder** to design a Power Apps canvas app, turn a reference image into pasteable YAML, or diagnose a Studio paste error. The same skill handles HTML previews, Power Fx reviews and strict validation.

## Install or upgrade

Copy [powerapps-builder](skills/powerapps-builder/) with all its contents into your skills directory. The resulting path should be `~/.claude/skills/powerapps-builder/SKILL.md` or `~/.codex/skills/powerapps-builder/SKILL.md`. Use Python 3 with PyYAML. Browser checks for HTML previews also use Playwright and Pillow.

**Upgrading from 3.x** — Replace the whole `powerapps-builder` folder. `core/powerapps-yaml/scripts` is gone: build scripts add `core/powerapps-yaml` to `sys.path` and `import kit_paths` before `pa_build`, `app_kit`, `shadcn` or `icons`. Run the validator from `core/powerapps-yaml/validate/validate.py`.

**Upgrading from 3.0 or earlier** — Move `powerapps-screen-builder` and any standalone `powerapps-yaml` outside the skills directory before installing the new folder. Update build scripts to use `skills/powerapps-builder/scripts` for mockups and `skills/powerapps-builder/core/powerapps-yaml` (then `import kit_paths`) for YAML. The [YAML guide](skills/powerapps-builder/core/powerapps-yaml/GUIDE.md), catalog, patterns and tools are bundled with the builder.

## Use

Invoke `powerapps-builder` with a screen description or reference image. Choose an HTML preview or request YAML directly. For an existing screen, provide the file and ask for validation, a specific fix or a Power Fx review. Those requests skip the design interview.

Run the validator from the installed skill directory with the following command.

```sh
python3 core/powerapps-yaml/validate/validate.py --strict /path/to/screen.pa.yaml
```

Confirm the paste in Power Apps Studio. Report missing controls or properties for verification before using them.

## Libraries

Every control comes from the component library and every icon from the icon library. Both ship inside the skill:

```text
core/powerapps-yaml/
├── catalog/              controls and properties verified in Studio (generated)
├── library/
│   ├── components/       shadcn/ui components for Power Apps (shadcn.py) and the app kit (app_kit.py)
│   └── icons/            every Lucide icon (lucide.json, icons.py, ISC license)
├── build/                YAML builders (pa_build.py, svg_to_image.py)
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
