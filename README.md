# Power Apps Kit

Install **powerapps-screen-builder** to design a Power Apps canvas app, turn a reference image into pasteable YAML, or diagnose a Studio paste error. The same skill handles HTML previews, Power Fx reviews and strict validation.

## Install or upgrade

Copy [powerapps-screen-builder](skills/powerapps-screen-builder/) with all its contents into your skills directory. The resulting path should be `~/.claude/skills/powerapps-screen-builder/SKILL.md` or `~/.codex/skills/powerapps-screen-builder/SKILL.md`. Use Python 3 with PyYAML. Browser checks for HTML previews also use Playwright and Pillow.

**Upgrading from 2.x** — Move the old standalone `powerapps-yaml` folder outside your skills directory and replace the old builder. Update imports in existing build scripts from `skills/powerapps-yaml/scripts` to `skills/powerapps-screen-builder/core/powerapps-yaml/scripts`. The [YAML guide](skills/powerapps-screen-builder/core/powerapps-yaml/GUIDE.md), catalog, patterns and tools are bundled with the builder.

## Use

Invoke `powerapps-screen-builder` with a screen description or reference image. Choose an HTML preview or request YAML directly. For an existing screen, provide the file and ask for validation, a specific fix or a Power Fx review. Those requests skip the design interview.

Run the validator from the installed skill directory with the following command.

```sh
python3 core/powerapps-yaml/scripts/validate.py --strict /path/to/screen.pa.yaml
```

Confirm the paste in Power Apps Studio. Report missing controls or properties for verification before using them.

## Component library

Browse [standalone components](components/shadcn/README.md) adapted from shadcn/ui in `components/shadcn/Catalogo.html`. Regenerate the exports from the repository root after changing the library.

```sh
python3 -B components/shadcn/build.py
```
