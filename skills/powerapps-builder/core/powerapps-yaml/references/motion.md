# Motion: what a canvas app can animate, and when to do it

Power Apps has no animation property. What moves is an **SVG inside an Image control**: the browser runs the CSS written in the drawing. Microsoft documents SVG as an image format and says nothing about animating it, so each fact below carries its status. Researched in December 2026; look again before relying on what is not confirmed.

## When

Motion has to say something that the still screen does not. Everything else stays still.

| The moment | Use | Status |
|---|---|---|
| Something loads | `app_kit.spinner`, the native `ModernSpinner`. Never an SVG: the native one moves in every player | Documented control |
| It was saved | The tick of the success toast draws itself once, 0.3 s (`app_kit.toast_layer`) | Shown by the community, pending in Studio |
| A chart arrives, or its data changes | The line runs and the columns grow, once, under 0.7 s: `motion` in `TrendChart`, `ColumnChart`, `ColumnChartSingle` | Shown by the community, pending in Studio |
| Progress moves from one figure to another | `motion.bar(start, end, ...)` | Shown by the community, pending in Studio |
| A panel, a dialog, a change of page | Nothing: moving controls takes a `Timer` that writes a variable many times per second | House rule |
| Welcome, empty states, icons, logos | Nothing: a drawing that moves without a reason distracts and spends battery | House rule |

Not in an app of one or two screens unless the user asks: there only the toast tick exists, and only with `motion: yes`. An app with a home or a side menu has it by default. `motion: no` in the spec removes every animation, and the formula `appMovimiento` of App.Formulas does it in a finished app.

## How: `library/components/motion.py`

Use its functions; do not write the CSS by hand. They hold these rules:

1. **CSS `@keyframes` in a `<style>` of the SVG.** Not SMIL (`<animate>`): both were shown working, but one way is enough to test. No script, no `:hover`, no external file or font: an image runs none of them.
2. **The final drawing is always under the moving one.** Where nothing moves the picture is complete and right. Never animate from an empty image without it.
3. **A token starts it again.** Equal images share one clock, so a second notice would appear already finished. `replay` goes into the names of the animation and changes with each event.
4. **It ends.** One run, under a second. No `infinite`.
5. **One `transform` per shape.** Some versions of Safari broke `scale`, `rotate` and `translate` used as separate properties.
6. **Reduced motion:** `@media (prefers-reduced-motion: reduce)` in the drawing, and `appMovimiento` in the app. The first was seen working inside an image only in Chromium.
7. The image is `"data:image/svg+xml;utf8,"&EncodeUrl(...)`, with single quotes in the SVG, and every number goes through `Text(n, "0.0", "en-US")`.

`validate.py` warns about scripts, `:hover`, outside files, endless animations and a drawing without the reduced motion rule.

## What is known, and how well

**Documented**

- An Image takes SVG and GIF, and a data URI is a valid image text: [data types](https://learn.microsoft.com/en-us/power-platform/power-fx/data-types), [images and media](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/add-images-pictures-audio-video).
- A browser runs the declarative animations of an SVG used as an image, and no script or interaction: [SVG 2, conformance](https://www.w3.org/TR/SVG2/conform.html).
- A `Timer` runs only in Preview and in the published app: [Timer control](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/controls/control-timer).

**Shown by makers, with their formulas, on the web player**

- CSS `@keyframes` in the SVG of an Image: progress bars, moving texts and spinners, since 2020 and again in 2024 and 2025. Restarting by changing the names of the class and the animation comes from there too.
- SMIL (`animateTransform`), 2022 and 2025.

**Reported as a problem**

- **Power Apps app on iPhone:** a question of December 2024 says that animated SVG works on the web and stays still there. It has no answer: [iOS SVG animations](https://community.powerplatform.com/forums/thread/details/?threadid=51e513b6-18b6-ef11-b8e8-7c1e5213d5be). This is why rule 2 exists.
- Safari may not start an animation inside an image.
- With the preview setting "Optimize for devices" on, SVG images did not show on phones until it was turned off: [thread](https://community.powerplatform.com/forums/thread/details/?threadid=216b3bff-3833-4b7f-9bac-568b92c8b6b7).
- One maker saw it move in Studio and not in Play, once and without a cause.

**Nobody confirmed**

- Android and Windows apps, and the cost of many animated images in a gallery. So: never inside a row that repeats.
- Whether `prefers-reduced-motion` reaches the image in Safari.

Do not ask the app which device it runs on to decide: Microsoft advises against logic over `Host`. The still drawing covers every case.

## What to tell the user

Say that the animations need their eye: open the app in Play on a computer, save something and look at the tick, enter the home and look at the chart, and do the same on a phone. If a phone shows them still, the app works the same and nothing has to be fixed. Report what they see: it is what turns "pending" into a fact here.
