# Power Apps Kit

**Describe a Power Apps canvas app, approve it in your browser and paste it into Studio.** A free skill for Claude Code and Codex.

![A sample helpdesk app: approved in the browser, pasted into Power Apps Studio and used](.github/assets/demo.gif)

*A sample helpdesk made with this kit over several rounds of feedback. The demo is in Spanish; your app is in the language you ask for.*

## Install

You need [Claude Code](https://claude.com/claude-code) or [Codex](https://openai.com/codex/), [Node.js](https://nodejs.org), Python 3.9 or later and access to Power Apps Studio.

```sh
npx skills add Samir-MM/Power-Apps-Kit -g -a claude-code codex
python3 -m pip install pyyaml
```

Open a new session so that the skill loads. Later, get the latest version with `npx skills update powerapps-builder -g`.

<details>
<summary>Install without Node.js</summary>

Download this repository and copy the whole [`skills/powerapps-builder`](skills/powerapps-builder/) folder into `~/.claude/skills/` (Claude Code) or `~/.codex/skills/` (Codex).

</details>

<details>
<summary>Compare the app with your reference image (optional)</summary>

The automatic checks in the browser also need Playwright and Pillow:

```sh
python3 -m pip install playwright pillow
python3 -m playwright install chromium
```

</details>

## Build your first app

Ask for it in your own words. Attach a screenshot if you have a design to follow:

```text
Use powerapps-builder to create Order Desk, an app to track purchase orders.
People create orders, managers approve them, and everyone sees the status.
```

1. **Answer a few questions**, then confirm the summary. It says what will differ from your reference.
2. **Approve the app in your browser.** It is a working preview of every screen.
3. **Paste it into a blank app in Studio**, in this order:

| | File | Where it goes |
|---|---|---|
| 1 | `<App>.pa.yaml` | Tree view: select a screen and paste |
| 2 | `<App>.Formulas.txt` | App → Formulas |
| 3 | `<App>.OnStart.txt` | App → OnStart, then **Run OnStart** |

It runs on sample data as soon as you paste it.

| List | Record |
|---|---|
| ![Customer list with filters and status labels](.github/assets/customers.jpg) | ![Customer page with figures, tabs and tickets](.github/assets/customer.jpg) |

## What else it does

| Ask for | You get |
|---|---|
| A screen from an image or video | The design rebuilt with Power Apps controls |
| Help with a paste error | The control or formula that fails, corrected |
| A review of your YAML or Power Fx | Findings about layout, contrast, accessibility, delegation and performance |
| Your app over SharePoint | The app connected to lists, and a script that creates them |

Inside there are 218 components in the style of shadcn/ui, every Lucide icon, five screen templates and a validator.

## Limits

- **Studio has the last word.** The preview is close, not identical. Check the app after pasting and send the agent a screenshot of anything that looks wrong.
- **Expect a few rounds.** A detailed design rarely comes out right the first time.
- **You paste, save and publish.** The kit does not sign in to Power Apps.
- **Sample data is temporary.** Changes are lost when the app closes, until you connect a data source.
- **Hiding a button does not protect data.** Set the permissions in the data source.

Found a problem? [Open an issue](https://github.com/Samir-MM/Power-Apps-Kit/issues) with the error and a screenshot, without private data.

## Reference

- [YAML guide](skills/powerapps-builder/core/powerapps-yaml/GUIDE.md): rules, controls and tools
- [App spec](skills/powerapps-builder/core/powerapps-yaml/references/app-spec.md): a whole app of records from one short file
- [Components](skills/powerapps-builder/core/powerapps-yaml/references/shadcn.md) and [screen templates](skills/powerapps-builder/core/powerapps-yaml/references/templates.md)
- [Project structure](skills/powerapps-builder/references/project-structure.md): where each app is saved
- [Changelog](CHANGELOG.md)

<details>
<summary>Validate a file yourself</summary>

From the folder of the installed skill:

```sh
python3 core/powerapps-yaml/validate/validate.py --strict /path/to/screen.pa.yaml
```

</details>

<details>
<summary>Upgrade from an earlier version</summary>

- **Upgrading from 3.x** — Replace the whole `powerapps-builder` folder. `core/powerapps-yaml/scripts` is gone: build scripts add `core/powerapps-yaml` to `sys.path` and `import kit_paths` before `pa_build`, `app_kit`, `shadcn` or `icons`. Run the validator from `core/powerapps-yaml/validate/validate.py`.
- **Upgrading from 3.0 or earlier** — Move `powerapps-screen-builder` and any standalone `powerapps-yaml` outside the skills directory before installing the new folder. Update build scripts to use `skills/powerapps-builder/scripts` for mockups and `skills/powerapps-builder/core/powerapps-yaml` (then `import kit_paths`) for YAML. The [YAML guide](skills/powerapps-builder/core/powerapps-yaml/GUIDE.md), catalog, patterns and tools are bundled with the builder.
- **Upgrading a project** — `python3 core/powerapps-yaml/build/project_tree.py check /path/to/project/screens` lists what to move and where. Move `<app>.app.yaml` to `src/app.spec.yaml`, keep one app per folder and build again.

</details>

## Credits

The demo is inspired by [KirriDesk](https://dribbble.com/shots/23136873-KirriDesk-Explore-Customer-SaaS-Customer-Service-Management), by Fikri Studio. Icons by [Lucide](https://lucide.dev) (ISC). Component style inspired by [shadcn/ui](https://ui.shadcn.com).

[MIT License](LICENSE). Not affiliated with Microsoft.
