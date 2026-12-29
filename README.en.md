# Power Apps Kit

[Español](README.md) · **English**

**Create Power Apps applications by talking to an AI.** Say what you need, see the app in your browser and paste it into Power Apps. It is free and works with Claude Code and Codex.

![A customer service app: approved in the browser, pasted into Power Apps and running](.github/assets/demo.gif)

*Sample app made with this kit after several rounds of changes. The demo is in Spanish; your app is in the language you ask for.*

- **Reference design:** [KirriDesk, by Fikri Studio](https://dribbble.com/shots/23136873-KirriDesk-Explore-Customer-SaaS-Customer-Service-Management)
- **YAML code:** [Spanish](https://raw.githubusercontent.com/Samir-MM/Power-Apps-Kit/main/examples/customer-service.pa.yaml) · [English](https://raw.githubusercontent.com/Samir-MM/Power-Apps-Kit/main/examples/customer-service.decimal-point.pa.yaml)

## How it works

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 460, "rankSpacing": 26, "padding": 10}}}%%
flowchart TD
    A["<b>1. You describe your idea</b><br/>with text, an image or a video"]:::you
    B["<b>2. You answer a short interview</b><br/>who uses it, what it stores, which style you want"]:::you
    C["<b>3. You confirm the summary</b><br/>of what your app will have"]:::you
    D["<b>4. The AI creates the app</b><br/>and looks for errors"]:::ai
    E["<b>5. You try it in your browser</b><br/>and approve it"]:::you
    F["<b>6. The AI gives you the app</b><br/>in one file, ready to paste"]:::ai
    G(["<b>7. You paste it into Power Apps and it runs</b>"]):::done
    A --> B --> C --> D --> E --> F --> G
    E -.->|"Want changes?"| D
    classDef you fill:#DCFCE7,stroke:#15803D,color:#14532D
    classDef ai fill:#EEF0F3,stroke:#646B78,color:#1F2937
    classDef done fill:#15803D,stroke:#15803D,color:#FFFFFF
```

Green is what you do. Gray is what the AI does.

## Components

The kit brings 224 styled components. These are pieces built and customized with the kit, running in Power Apps:

![Sheet with buttons, a calendar, charts, menus, notices and other components in Power Apps](.github/assets/components.jpg)

- **Reference design:** [shadcn/ui](https://ui.shadcn.com)
- **YAML code:** [View](https://raw.githubusercontent.com/Samir-MM/Power-Apps-Kit/main/examples/components.pa.yaml)

## Another example: personal finance

![Comparison: the Fintrack reference design on the left, the finance board in Power Apps on the right](.github/assets/finance-comparison.jpg)

- **Reference design:** [Fintrack, by Yasir Noori](https://dribbble.com/shots/27867493-Finance-Dashboard-UI-Design-Fintrack)
- **YAML code:** [Spanish](https://raw.githubusercontent.com/Samir-MM/Power-Apps-Kit/main/examples/finance.pa.yaml) · [English](https://raw.githubusercontent.com/Samir-MM/Power-Apps-Kit/main/examples/finance.decimal-point.pa.yaml)

## Install it

You need [Claude Code](https://claude.com/claude-code) or [Codex](https://openai.com/codex/), [Node.js](https://nodejs.org), [Python](https://www.python.org/downloads/) and access to Power Apps.

Copy these two lines into the terminal:

```sh
npx skills add Samir-MM/Power-Apps-Kit -g -a claude-code codex
python3 -m pip install pyyaml
```

This installs the **`powerapps-builder`** skill. Name it in your request to use it.

Then open a new conversation. You don't use the terminal, or something failed? Paste the two lines into Claude Code or Codex and ask it to install them for you.

## Ask for your first app

Write what you need in your own words. Attach an image if you have a design to follow:

```text
Use powerapps-builder to create an app for purchase orders.
Employees create orders, managers approve them and everyone sees the status.
```

**Is it a large app?** Say that too: what each person looks for when they open it, and which records have lines, such as the products of an order. The kit builds the side menu, a home with figures and charts, and the lines inside each record.

## Paste it into Power Apps

1. **Open a blank app.** In the **Tree view**, select a screen and paste.
2. **Open the screen `scr0WelcomeSetup`** and press **Preview** (▷). It is a guide that comes inside your app.
3. **Follow its three steps.** It has a button to copy each code and tells you where to paste it.
4. **Press Open the app.** You can try it with sample data.

| Customer list | Customer page |
|---|---|
| ![Customer list with filters and labels](.github/assets/customers.jpg) | ![Customer page with figures, tabs and tickets](.github/assets/customer.jpg) |

## What it does on your computer

- **Files:** it creates and changes the ones in your project folder.
- **Programs:** it uses Python and Node.js to build and check the app. The kit does not send your data to any server; what you write in the conversation is processed by the AI you use.
- **Projects from other people:** they can bring their own Python code. Their own screens (`custom`) do not run without your permission (`--allow-custom`). Read that code before you accept.
- **SharePoint:** the kit does not connect. If you want real data, it gives you a script that you run with your account. It only creates lists, their data and the permissions of the two that decide the roles: if one already exists, it stops and changes nothing.

## More detail

[Technical guide](skills/powerapps-builder/core/powerapps-yaml/GUIDE.md) · [The 224 components](skills/powerapps-builder/core/powerapps-yaml/references/shadcn.md) · [Changes and upgrades](CHANGELOG.md) · [Report a problem or an idea](https://github.com/Samir-MM/Power-Apps-Kit/issues)

---

Icons by [Lucide](https://lucide.dev). Style inspired by [shadcn/ui](https://ui.shadcn.com). [MIT License](LICENSE). Not affiliated with Microsoft.
