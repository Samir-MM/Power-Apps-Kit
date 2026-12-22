# Power Apps Kit

[Español](README.md) · **English**

**Create Power Apps applications by talking to an AI.** Say what you need, see the app in your browser and paste it into Power Apps. It is free and works with Claude Code and Codex.

![A customer service app: approved in the browser, pasted into Power Apps and running](.github/assets/demo.gif)

*Sample app made with this kit after several rounds of changes. The demo is in Spanish; your app is in the language you ask for.*

## How it works

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 460, "rankSpacing": 26, "padding": 10}}}%%
flowchart TD
    A["<b>1. You describe your idea</b><br/>with text, an image or a video"]:::you
    B["<b>2. You answer a short interview</b><br/>who uses it, what it stores, which style you want"]:::you
    C["<b>3. You confirm the summary</b><br/>of what your app will have"]:::you
    D["<b>4. The AI creates the app</b><br/>and looks for errors"]:::ai
    E["<b>5. You try it in your browser</b><br/>and approve it"]:::you
    F["<b>6. The AI gives you 3 files</b><br/>ready to paste"]:::ai
    G(["<b>7. You paste them into Power Apps and your app runs</b>"]):::done
    A --> B --> C --> D --> E --> F --> G
    E -.->|"Want changes?"| D
    classDef you fill:#DCFCE7,stroke:#15803D,color:#14532D
    classDef ai fill:#EEF0F3,stroke:#646B78,color:#1F2937
    classDef done fill:#15803D,stroke:#15803D,color:#FFFFFF
```

Green is what you do. Gray is what the AI does.

## Install it

You need [Claude Code](https://claude.com/claude-code) or [Codex](https://openai.com/codex/), [Node.js](https://nodejs.org), [Python](https://www.python.org/downloads/) and access to Power Apps.

Copy these two lines into the terminal:

```sh
npx skills add Samir-MM/Power-Apps-Kit -g -a claude-code codex
python3 -m pip install pyyaml
```

Then open a new conversation. You don't use the terminal, or something failed? Paste the two lines into Claude Code or Codex and ask it to install them for you.

## Ask for your first app

Write what you need in your own words. Attach an image if you have a design to follow:

```text
Use powerapps-builder to create an app for purchase orders.
Employees create orders, managers approve them and everyone sees the status.
```

## Paste it into Power Apps

Open a blank app and paste the three files in this order:

| | File | Where to paste it |
|---|---|---|
| 1 | The one ending in `.pa.yaml` | In the **Tree view**: select a screen and paste |
| 2 | The one ending in `.Formulas.txt` | In **App**, property **Formulas** |
| 3 | The one ending in `.OnStart.txt` | In **App**, property **OnStart**. Then choose **Run OnStart** |

The app opens with sample data, so you can try it right away.

| Customer list | Customer page |
|---|---|
| ![Customer list with filters and labels](.github/assets/customers.jpg) | ![Customer page with figures, tabs and tickets](.github/assets/customer.jpg) |

## Before you start

- **It can take a few rounds.** If something looks wrong in Power Apps, send the AI a screenshot and ask for a fix.
- **Sample data is not saved.** To use the app for real, ask to connect it to SharePoint.
- **You stay in control.** The kit does not enter your account: you paste, save and publish.

Do you have a problem? [Tell us here](https://github.com/Samir-MM/Power-Apps-Kit/issues) with a screenshot, without private data.

## More detail

[Technical guide](skills/powerapps-builder/core/powerapps-yaml/GUIDE.md) · [The 218 components](skills/powerapps-builder/core/powerapps-yaml/references/shadcn.md) · [Changes and upgrades](CHANGELOG.md)

---

Sample inspired by [KirriDesk](https://dribbble.com/shots/23136873-KirriDesk-Explore-Customer-SaaS-Customer-Service-Management), by Fikri Studio. Icons by [Lucide](https://lucide.dev). Style inspired by [shadcn/ui](https://ui.shadcn.com). [MIT License](LICENSE). Not affiliated with Microsoft.
