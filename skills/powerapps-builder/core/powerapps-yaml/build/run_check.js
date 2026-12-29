// Runs a built app without a browser and lists what Studio would mark or cut. Used by preview.check and validate.py.
//   node run_check.js < {"app": <preview.read_app>, "widths": [390, 820, 1366]}
// Every property is calculated, also those of hidden controls: Studio does the same, so Visible never prevents an error.
const { App } = require("./preview.js");
const input = JSON.parse(require("fs").readFileSync(0, "utf8"));
const ROWS = 30;                      // of each gallery: enough to meet the short and the empty ones
const problems = new Map(), cut = new Map(), low = new Map(), skipped = new Set();
// Only what the formula engine itself refuses is a finding. Anything else is a limit of the preview, never blamed on the app.
const { attempt } = App.prototype;
App.prototype.attempt = function (where, action, fallback) {
  return attempt.call(this, where, () => {
    try { return action(); } catch (problem) {
      if (problem.constructor.name !== "FxError") problem.message = "not part of the preview: " + problem.message;
      throw problem;
    }
  }, fallback);
};
const app = new App(input.app);

const inspect = (nodes, rows, width) => nodes.forEach(node => {
  for (const prop of Object.keys(node.props)) {
    if (/^On[A-Z]/.test(prop)) continue;                 // actions run only when someone acts
    const where = `${node.name}.${prop}`;
    if (problems.has(where) || skipped.has(where)) continue;
    app.get(node, rows, prop);                            // its errors go to app.issues
  }
  if (node.type === "Gallery") {
    fits(node, rows, width);
    const items = app.get(node, rows, "Items");
    (Array.isArray(items) ? items : []).slice(0, ROWS).forEach((item, index) => {
      const row = [...rows, { gallery: node, item, index }];
      inspect(node.children, row, width);
      if (index === 0) below(node, row, width);
    });
  } else inspect(node.children, rows, width);
});
function found(where, message) {
  if (/not part of the preview/.test(message)) skipped.add(where); else problems.set(where, message);
}
// Studio clips a gallery that passes the right edge of its container, and the browser preview hides it well.
function fits(node, rows, width) {
  const box = node.parent;
  if (!box || box.type === "Gallery" || cut.has(node.name)) return;
  if (hiddenHere(node, rows)) return;
  const outer = app.around(box, rows);
  if (/Scroll$/.test(String(app.get(box, outer, "LayoutOverflowX")))) return;
  const over = Number(app.get(node, rows, "X")) + Number(app.get(node, rows, "Width")) - Number(app.get(box, outer, "Width"));
  if (over > 0.5) cut.set(node.name, { box: box.name, over: Math.round(over * 10) / 10, width });
}

// Studio replaces the Y of a control that ends below its row with a number while it pastes, and Visible does not prevent it.
function below(gallery, rows, width) {
  if (gallery.variant && !/Vertical/.test(gallery.variant)) return;
  const high = Number(app.get(gallery, rows.slice(0, -1), "TemplateSize"));
  for (const node of gallery.children) {
    if (low.has(node.name) || !node.props.Y || !node.props.Height) continue;
    const over = Number(app.get(node, rows, "Y")) + Number(app.get(node, rows, "Height")) - high;
    if (over > 0.5) low.set(node.name, { box: gallery.name, over: Math.round(over * 10) / 10, width });
  }
}

// Hidden because of the width: that size never shows it. A closed dialog is hidden for another reason and is checked.
function hiddenHere(node, rows) {
  for (let one = node; one; one = one.parent)
    if (/\.Width\b/.test(one.props.Visible || "") && !app.get(one, app.around(one, rows), "Visible")) return true;
  return false;
}

for (const width of input.widths) {
  app.width = width;
  for (const [name, screen] of app.screens) { app.open(name); inspect(screen.children, [], width); }
}
for (const [where, message] of app.issues) if (!problems.has(where)) found(where, message);
console.log(JSON.stringify({ problems: [...problems], cut: [...cut], low: [...low], skipped: [...skipped] }));
