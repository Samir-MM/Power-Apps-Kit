# Power Apps YAML skills

This folder holds two skills for building Power Apps canvas screens as YAML that a person pastes into Power Apps Studio. No MCP server. They are invoked manually.

| Skill | Use |
|---|---|
| `skills/powerapps-yaml/` | Rules, the Studio-verified control catalog, layout, Power Fx, patterns and `scripts/validate.py` |
| `skills/powerapps-screen-builder/` | Flow A: build a screen. Flow B: verify or add a control to the catalog |

- Studio is the only proof. Never use a control or property that is not in the catalog. Verify it first with flow B.
- Run `skills/powerapps-yaml/scripts/validate.py --strict <file>` before handing YAML over. Every control comes from the component library (`skills/powerapps-yaml/scripts/shadcn.py`); one is built by hand only when no component can be used or adapted, with its reason.
- Share only `skills/`. Keep generated work in `screens/` and maintenance files in `development/`. Regenerate the catalog with `python3 development/scripts/build_catalog.py`. Regenerate the Studio test app with `python3 development/studio-app/build_app.py`. New facts become catalog notes, reference rules or validator checks.
- Files, YAML and comments are in English. Replies are in the user's language.
