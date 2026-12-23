# Power Apps Kit

Use `skills/powerapps-builder/SKILL.md` for new designs, direct YAML, validation and fixes. Its internal guide is `skills/powerapps-builder/core/powerapps-yaml/GUIDE.md`.

- Studio is the only proof. Never use a control or property that is not in the catalog. Report it for verification in Studio.
- Run `skills/powerapps-builder/core/powerapps-yaml/validate/validate.py --strict <file>` before handing YAML over. Every control comes from the component library (`skills/powerapps-builder/core/powerapps-yaml/library/components/shadcn.py`); one is built by hand only when no component can be used or adapted, with its reason. Every icon comes from the Lucide icon library (`library/icons/icons.py`) or is a native Power Apps control icon.
- Share only `skills/` and the demos the maintainer chose for `examples/`. Keep generated work in `screens/` and maintenance files in `development/`. Regenerate the catalog with `python3 development/scripts/build_catalog.py`. Regenerate the icon library with `python3 development/scripts/build_icons.py`. Run the tests with `python3 development/scripts/run_tests.py` (in parallel). Regenerate the Studio test app with `python3 development/studio-app/build_app.py`. New facts become catalog notes, reference rules or validator checks.
- Files, YAML and comments are in English. Replies are in the user's language.
