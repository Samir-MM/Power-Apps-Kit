# Power Apps Kit

Two complementary skills for building and validating Power Apps canvas screen YAML.

## Skills

- `skills/powerapps-screen-builder/` guides screen creation and verification.
- `skills/powerapps-yaml/` provides Power Fx and layout rules, a control catalog, patterns, and Python tools.

## Installation

Copy both folders from `skills/` into your agent's skills directory, keeping them side by side. Install Python 3 and the dependency below.

```sh
python3 -m pip install -r requirements.txt
```

Invoke `powerapps-screen-builder` with a screen description or reference image. The builder loads `powerapps-yaml` from the adjacent folder.

## Validation

From the repository root, run the validator on a screen file.

```sh
python3 skills/powerapps-yaml/scripts/validate.py --strict /path/to/screen.pa.yaml
```

Paste the validated YAML into Power Apps Studio to verify the screen. Catalog maintenance workflows in the builder references require a local Studio evidence workspace.
