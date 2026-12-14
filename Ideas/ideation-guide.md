# Ideation guide

Use this to turn an app idea into a written spec before any design or YAML. Output: one Markdown file named after the app (for example `Helpdesk Ticket Management System.md`) saved in the project root.

## Ask first (one question at a time)

1. What problem does the app solve, and for whom?
2. Who are the roles (for example Admin, Staff, Viewer) and what may each do?
3. Where does the data live today (Excel, SharePoint, nothing)?
4. Is there existing material (screenshots, paper forms, a spreadsheet)? Put it in `source/`.

Skip a question if the user already answered it.

## Spec structure

```
# <App name>

## Idea summary
Two or three sentences.

## Roles
Role: what it can see and do.

## Section 1: Log in
## Section 2: <page name>
...
## Section N: Settings
```

Every section covers a page, in this order: Log in first, then the main pages, then Admin and Settings last. For each section write:

- **Purpose**: what the page is for.
- **Features**: what is on the page.
- **User actions**: every button, filter, form and what it does.
- **Behavior**: states (empty, loading, error), validation, who can see it.
- **Data used**: which tables and columns.

## Data model

List every table with its columns, types and relations. This becomes the Excel workbook.

## Rules

- Plain words. No Power Fx in the spec.
- Do not add features the user did not ask for. Mark assumptions as assumptions.
- End by listing open questions, then wait for the user.

## Next step

After the user approves the spec: design the screens as an HTML page, then convert to Live YAML (see `CLAUDE.md`).
