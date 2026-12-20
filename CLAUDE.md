# Power Apps Kit

Use `skills/powerapps-screen-builder/SKILL.md` for new designs, direct YAML, validation and fixes. Its internal guide is `skills/powerapps-screen-builder/core/powerapps-yaml/GUIDE.md`.

- Studio is the only proof. Never use a control or property that is not in the catalog. Report it for verification in Studio.
- Run `skills/powerapps-screen-builder/core/powerapps-yaml/scripts/validate.py --strict <file>` before handing YAML over. Every control comes from the component library (`skills/powerapps-screen-builder/core/powerapps-yaml/scripts/shadcn.py`); one is built by hand only when no component can be used or adapted, with its reason.
- Share only `skills/`. Keep generated work in `screens/` and maintenance files in `development/`. Regenerate the catalog with `python3 development/scripts/build_catalog.py`. Regenerate the Studio test app with `python3 development/studio-app/build_app.py`. New facts become catalog notes, reference rules or validator checks.
- Files, YAML and comments are in English. Replies are in the user's language.
