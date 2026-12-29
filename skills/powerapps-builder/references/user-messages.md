# What the user reads

The fixed format of the messages that matter most: the interview, the summary to confirm and the final report. Keep the order and the parts; translate them into the user's language with everyday words, and adapt the examples to their request. Text in `<angle brackets>` is replaced. The user may be new to Power Apps: no "layout", "data source", "module", "token" or file format without saying what it is.

## Interview

Send it as one plain message, before generating anything, and wait. Leave out what the user already answered and number again from 1.

- One thing per question, in bold, with an example or a recommendation under it.
- Recommend a name when the request suggests one, such as the title in a screenshot, and let the user confirm it.
- "ok" accepts what is recommended. A question with no recommendation still needs an answer: ask again only for those.
- Silence is not delegation. "You decide" is, for one question or for all: say what you chose.

### New app

<!-- interview: new -->
```markdown
I need <9> details to start. Answer by number, or say "ok" to accept what I recommend.

**THE APP**
1. **What will it be called?**
2. **What is the main thing it must solve?**
   Example: register equipment and know who has it
3. **Who will use it, and what will each one do?**
   Example: technicians register, managers only look
4. **What can it not go without?**
   Example: a search, a history of changes

**THE DESIGN**
5. **What should it look like?**
   Recommended: like <real product>, because <reason>; <one or two more products> would also fit. If you prefer another look, send me a link or an image. Send your logo and the color of your brand too: one color is enough. Without them I propose a palette
6. **In which language will people see it?**
   Recommended: <the language of the conversation>

**THE DATA**
7. **Do you already have SharePoint lists for this?**
   Recommended: start with sample data and connect the lists later
8. **How does your Power Apps write decimals: 1,5 or 1.5?**
   Recommended: <the usual one in the user's country>. It follows the language of your browser, and the code you paste must match it
9. **In which currency are the amounts?**
   Recommended: <the one of the user's country, with an example: soles, S/ 1,840.00>
```

### From an image or a video

For a video, say "video" where it says "image".

<!-- interview: image -->
```markdown
I need <9> details to start. Answer by number, or say "ok" to accept what I recommend.

**THE APP**
1. **What will it be called?**
2. **Do I build only this screen or the complete app?**
   Recommended: <the one the request suggests, and why>
3. **What must people be able to do in it?**
   Example: filter, open a record, edit it

**THE DESIGN**
4. **Do I copy the image as it is or improve it?**
   Recommended: <one of the two, and why>
5. **Do I keep its colors and logo or use yours?**
   Recommended: <one of the two, and why>
6. **In which language will people see it?**
   Recommended: <the language of the image>

**THE DATA**
7. **Do you already have SharePoint lists for this?**
   Recommended: start with sample data and connect the lists later
8. **How does your Power Apps write decimals: 1,5 or 1.5?**
   Recommended: <the usual one in the user's country>. It follows the language of your browser, and the code you paste must match it
9. **In which currency are the amounts?**
   Recommended: <the one of the user's country, with an example: soles, S/ 1,840.00>
```

- A copy "as it is" settles colors, logo and language: do not ask 5 and 6. For a complete app, ask in the next round who will use it.
- Question 8 is asked always, also in a copy. "I don't know": use the recommended one and say in the final report that, if Power Apps marks the pasted code in red, you rebuild it with the other one.
- Question 9 only when the app has prices, costs or budgets: leave it out of the others and count one less.
- A color given by a name that is not a color (the name of a brand or a product) is not guessed: ask for its code or a link where it shows, and go on with the rest.
- In question 5 of a new app, propose products made for a similar job. They lend their structure, density and patterns, never their name, logo or brand colors.
- With lists that exist, ask for their names, their columns and the type of each one before writing the spec, so the app is born with those names. Choice and Person columns are not read as they are: say it then.
- Only in flow A, when the look is open, add at the end of the design block: **Do you want to compare two designs of the main screen first?** Recommended: yes for a new look, no when there is an image to copy. An app made from a spec always has its preview: do not ask.

### Next rounds

Same format, at most 7 questions each, only what the app needs and nobody answered: the steps of the work and its exceptions; the information of each record and what is mandatory; who may create, edit and delete; how many records there will be ("about how many per month?", because more than 500 changes how the list is read). Point out contradictions, such as someone who only looks but must edit. For an app of four lists or more, ask also **what each person looks for first when they open the app** (it decides the home) and which records are made of lines, such as the products of an order.

### Summary to confirm

Close with this and wait. For a spec, take the content from `app_spec.py summary`. The differences come from `check_inventory.py --plan`.

<!-- summary -->
```markdown
**This is what I will build. Do you confirm it?**

- **App:** <name>, to <main task>
- **People:** <role: what it does; role: what it does>
- **Screens:** <list>
- **Information:** <each record and its main fields>
- **Design:** <what it looks like, colors, logo, language>
- **What will not be the same:** <the differences with the reference, grouped>
- **I decided for you:** <what was delegated, or leave the line out>

When you confirm, I build the complete app in HTML, a page that opens in your browser, for you to approve. Then I give you the same complete app to paste in Studio.
```

- Tell only the differences the person would notice, at most about eight, in plain words and without control names. Group the small ones: "Calls and chat are left out, because the app has none". The full list stays in `docs/inventory.yaml`: say so when there are more.
- Without differences, leave the line out. One that appears while building goes in the inventory and in the next message.
- What a click opens, when nobody showed or said it, is your proposal: it goes in "I decided for you".

## Final report

For an app ready to paste. The result first, then what to do, and nothing about how it was made: controls per screen, code, tests and warnings already solved go to `validation/report.md`.

<!-- report: new -->
```markdown
### ✅ <App> is ready to paste
Validation: 0 errors and 0 warnings. Not tested in Studio yet.

**You paste one file:** [<App>.pa.yaml](</absolute/path/output/<App>.pa.yaml>)

1. In a blank app (Settings → Display → App layout: Adaptable), select a screen in the Tree view and paste.
2. Open `scr0WelcomeSetup` in Preview and follow its three steps: its buttons copy the code and it says where each one goes.
3. Press **Open the app**.
4. Open the App checker (stethoscope icon) → **Formulas**. It must show no errors; if it lists any, send me a screenshot.

Prefer not to open the file? Say "copy" and I leave it in the clipboard.
Before you share it: delete the screen `scr0WelcomeSetup` and, in App → **StartScreen**, write `scr1Welcome`.
If a copy button fails, the same code is in [Formulas](</absolute/path/output/<App>.Formulas.txt>) and [OnStart](</absolute/path/output/<App>.OnStart.txt>).

**What to check in Studio**
- <at most 3, the most likely to fail in this app>

**Keep in mind:** <sample data: changes are lost when the app closes; a decision the user must take; what the preview could not reproduce>

**Preview:** [open in the browser](</absolute/path/design/preview.html>)
```

- Links are absolute, inside `<>` because of the spaces, and only to files that exist. Leave out a row or a part with nothing in it.
- With errors, warnings or `Project: FAIL` it is not ready: say so in the title instead of ✅, with what is missing.
- The button names are the ones of the setup screen: in Spanish, **Abrir la app**. Without that screen, the text files are steps: Formulas in App → Formulas, OnStart in App → OnStart, then **Run OnStart**.
- "copy": on macOS `LC_ALL=en_US.UTF-8 pbcopy < <file>`. Leave that line out where you cannot reach the user's clipboard.
- Standalone screen: the file, plus the text files as steps when it has them. A control list goes on the canvas: click it and paste.
- App over SharePoint: before the steps, link `docs/connect-sharepoint.md` and say that the lists are created and connected first. The files are those in `output/sharepoint/`.
- A control or property missing from the catalog goes in "Keep in mind".

### After a fix

Only what the user has to do again:

<!-- report: fix -->
```markdown
### ✅ Fixed: <what the user saw>
Validation: 0 errors and 0 warnings. Check it in Studio.

**Why it happened:** <one sentence>

**Paste again only this**

| | File | Where it goes |
|---|---|---|
| 1 | [Screens](</absolute/path/output/<App>.pa.yaml>) | Delete the previous screens first, then paste in the tree view |
```

Compare the three files with the previous ones. When Formulas or OnStart changed, add: "Then repeat the steps of `scr0WelcomeSetup`, replacing the previous code". When only one of them changed, name it. Never ask for a step that changed nothing.

### Reviews and questions

No file to paste: the answer first, then the findings by importance and what you recommend.
