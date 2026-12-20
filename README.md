# Power Apps Kit

Install **powerapps-builder** to design a Power Apps canvas app, turn a reference image into pasteable YAML, or diagnose a Studio paste error. The same skill handles HTML previews, Power Fx reviews and strict validation.

## Install or upgrade

Copy [powerapps-builder](skills/powerapps-builder/) with all its contents into your skills directory. The resulting path should be `~/.claude/skills/powerapps-builder/SKILL.md` or `~/.codex/skills/powerapps-builder/SKILL.md`. Use Python 3 with PyYAML. Browser checks for HTML previews also use Playwright and Pillow.

**Upgrading from 3.0 or earlier** — Move `powerapps-screen-builder` and any standalone `powerapps-yaml` outside the skills directory before installing the new folder. Update build scripts to use `skills/powerapps-builder/scripts` for mockups and `skills/powerapps-builder/core/powerapps-yaml/scripts` for YAML. The [YAML guide](skills/powerapps-builder/core/powerapps-yaml/GUIDE.md), catalog, patterns and tools are bundled with the builder.

## Use

Invoke `powerapps-builder` with a screen description or reference image. Choose an HTML preview or request YAML directly. For an existing screen, provide the file and ask for validation, a specific fix or a Power Fx review. Those requests skip the design interview.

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
