/* Runs a generated canvas app in the browser: its Power Fx, its layout and its controls. preview.py puts it in a page
   with the app as data. It covers what the kit generates; whatever it cannot reproduce is listed in the page, never
   hidden. It is a preview: Studio decides. */
"use strict";

// ---------------------------------------------------------------- Power Fx: text -> tree
class FxError extends Error {}
const TOKEN = /\s+|\/\/[^\n]*|\/\*[\s\S]*?\*\/|("(?:[^"]|"")*")|('(?:[^']|'')*')|(\d+(?:\.\d+)?)|([\p{L}_][\p{L}\p{N}_]*)|(&&|\|\||<>|<=|>=|;;|[-+*/^&=<>!.,;:(){}[\]])/uy;
const TOKEN_LOCAL = new RegExp(TOKEN.source.replace("\\d+(?:\\.\\d+)?", "\\d+(?:,\\d+)?"), "uy");
const LEVELS = [["||"], ["&&"], ["in", "exactin"], ["=", "<>", "<", ">", "<=", ">="], ["&"], ["+", "-"], ["*", "/"], ["^"]];

// local: code as Studio shows it where the decimal separator is a comma (; separates arguments and ;; actions).
function lex(text, local) {
  const rule = local ? TOKEN_LOCAL : TOKEN, out = [];
  let at = 0;
  while (at < text.length) {
    rule.lastIndex = at;
    const m = rule.exec(text);
    if (!m) throw new FxError("cannot read: " + text.slice(at, at + 40));
    at = rule.lastIndex;
    if (m[1] !== undefined) out.push(["text", m[1].slice(1, -1).replaceAll('""', '"')]);
    else if (m[2] !== undefined) out.push(["name", m[2].slice(1, -1).replaceAll("''", "'")]);
    else if (m[3] !== undefined) out.push(["number", Number(m[3].replace(",", "."))]);
    else if (m[4] !== undefined) out.push(["name", m[4]]);
    else if (m[5] !== undefined) out.push(["sign", local ? { ";": ",", ";;": ";" }[m[5]] || m[5] : m[5]]);
  }
  out.push(["end", null]);
  return out;
}

class Parser {
  constructor(tokens) { this.t = tokens; this.i = 0; }
  is(value) { const [kind, v] = this.t[this.i]; return (kind === "sign" || kind === "name") && v === value; }
  eat(value) {
    if (!this.is(value)) throw new FxError(`expected ${value} near ${this.t.slice(Math.max(0, this.i - 3), this.i + 3).map(x => x[1]).join(" ")}`);
    this.i++;
  }
  chain() {
    const all = [this.binary(0)];
    while (this.is(";")) {
      this.i++;
      if (this.t[this.i][0] === "end" || this.is(")") || this.is(",") || this.is("}")) break;
      all.push(this.binary(0));
    }
    return all.length === 1 ? all[0] : { k: "chain", all };
  }
  params() {                                 // (a: Text, b: Number): Boolean
    const names = [];
    this.eat("(");
    while (!this.is(")")) { names.push(this.t[this.i++][1]); this.eat(":"); this.i++; if (!this.is(")")) this.eat(","); }
    this.eat(")"); this.eat(":"); this.i++;
    return names;
  }
  named(a = this.chain()) {                  // source As name
    if (!this.is("As")) return a;
    this.i++;
    return { k: "as", a, name: this.t[this.i++][1] };
  }
  binary(level) {
    if (level === LEVELS.length) return this.unary();
    let left = this.binary(level + 1);
    while (["sign", "name"].includes(this.t[this.i][0]) && LEVELS[level].includes(this.t[this.i][1])) {
      const op = this.t[this.i++][1];
      left = { k: "op", op, a: left, b: this.binary(level + 1) };
    }
    return left;
  }
  unary() {
    if (this.is("!")) { this.i++; return { k: "not", a: this.unary() }; }
    if (this.is("-")) { this.i++; return { k: "minus", a: this.unary() }; }
    let a = this.primary();
    while (this.is(".")) { this.i++; a = { k: "dot", a, name: this.t[this.i++][1] }; }
    return a;
  }
  list(end) {
    const all = [];
    while (!this.is(end)) { all.push(this.named()); if (!this.is(end)) this.eat(","); }
    this.eat(end);
    return all;
  }
  primary() {
    const [kind, value] = this.t[this.i++];
    if (kind === "text" || kind === "number") return { k: "value", value };
    if (kind === "name") {
      if (this.is("(")) { this.i++; return { k: "call", name: value, args: this.list(")") }; }
      return { k: "name", name: value };
    }
    if (value === "(") { const a = this.chain(); this.eat(")"); return a; }
    if (value === "[") return { k: "list", all: this.list("]") };
    if (value === "{") {
      const all = [];
      while (!this.is("}")) {
        const name = this.t[this.i++][1];
        this.eat(":");
        all.push([name, this.binary(0)]);
        if (!this.is("}")) this.eat(",");
      }
      this.eat("}");
      return { k: "record", all };
    }
    throw new FxError(`unexpected ${value}`);
  }
}

const parsed = new Map();
function parse(text) {
  let tree = parsed.get(text);
  if (!tree) {
    const p = new Parser(lex(text.replace(/^=/, ""), false));
    tree = p.named();
    if (p.t[p.i][0] !== "end") throw new FxError("unexpected text after " + text.slice(0, 40));
    parsed.set(text, tree);
  }
  return tree;
}
function parseStart(text, local) {
  const p = new Parser(lex(text, local));
  return p.t[0][0] === "end" ? { k: "chain", all: [] } : p.chain();
}
function parseFormulas(text, local) {       // Name = formula;  or  Name(a: Text): Boolean = { action; action };
  const p = new Parser(lex(text, local)), out = {};
  while (p.t[p.i][0] !== "end") {
    const name = p.t[p.i++][1], params = p.is("(") ? p.params() : null;
    p.eat("=");
    const from = p.i;
    try {
      const actions = params && p.is("{") && !(p.t[p.i + 1][0] === "name" && p.t[p.i + 2][1] === ":");
      if (actions) p.i++;
      const body = actions ? p.chain() : p.named(p.binary(0));
      if (actions) p.eat("}");
      out[name] = params ? { k: "function", params, body } : body;
    } catch (problem) {        // only this formula is lost
      if (!(problem instanceof FxError)) throw problem;
      out[name] = { k: "broken", message: problem.message };
      let depth = 0;
      for (p.i = from; p.t[p.i][0] !== "end" && (depth || !p.is(";")); p.i++) if (p.t[p.i][0] === "sign") depth += "({[".includes(p.t[p.i][1]) - ")}]".includes(p.t[p.i][1]);
    }
    if (p.is(";")) p.i++;
  }
  return out;
}

// ---------------------------------------------------------------- values
const blank = v => v === undefined || v === null || v === "";
const num = v => v === undefined || v === null || v === "" ? 0 : v === true ? 1 : v instanceof Date ? v.getTime() : Number(v);
const isColor = v => v && typeof v === "object" && "alpha" in v;
const css = c => isColor(c) ? `rgba(${Math.round(c.r)},${Math.round(c.g)},${Math.round(c.b)},${c.alpha})` : "transparent";
const two = n => String(n).padStart(2, "0");
const shortDate = d => `${two(d.getDate())}/${two(d.getMonth() + 1)}/${d.getFullYear()}`;
function str(v) {
  if (v === undefined || v === null) return "";
  if (v instanceof Date) return shortDate(v);
  if (typeof v === "number") return String(Number(v.toPrecision(15)));
  return String(v);
}
function same(a, b) {
  if (a === undefined) a = null;
  if (b === undefined) b = null;
  if (a === null || b === null) return a === b;
  if (a instanceof Date && b instanceof Date) return a.getTime() === b.getTime();
  if (typeof a === "object" && typeof b === "object") {
    if (a === b) return true;
    if ("ID" in a && "ID" in b) return a.ID === b.ID;
    const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
    return [...keys].every(k => typeof a[k] === "object" && a[k] !== null || same(a[k], b[k]));
  }
  return a === b;
}
function hex(text) {
  const m = /^#([0-9a-f]{6})([0-9a-f]{2})?$/i.exec(str(text).trim());
  if (!m) throw new FxError("not a color: " + text);
  const n = parseInt(m[1], 16);
  return { r: n >> 16, g: n >> 8 & 255, b: n & 255, alpha: m[2] ? parseInt(m[2], 16) / 255 : 1 };
}
const NAMED = { White: "#FFFFFF", Black: "#000000", Red: "#FF0000", Gray: "#808080" };
const row = v => v !== null && typeof v === "object" && !(v instanceof Date) && !isColor(v) && !Array.isArray(v) ? v : { Value: v };

function formatDate(d, format, lang) {
  const names = o => d.toLocaleDateString(lang, o);
  let hours = false;
  return format.replace(/yyyy|yy|mmmm|mmm|mm|m|dddd|ddd|dd|d|hh|h|ss|AM\/PM/gi, part => {
    const p = part.toLowerCase(), was = hours;
    hours = p === "hh" || p === "h";
    if (was && (p === "mm" || p === "m")) return two(d.getMinutes());
    switch (p) {
      case "yyyy": return d.getFullYear();
      case "yy": return two(d.getFullYear() % 100);
      case "mmmm": return names({ month: "long" });
      case "mmm": return names({ month: "short" });
      case "mm": return two(d.getMonth() + 1);
      case "m": return d.getMonth() + 1;
      case "dddd": return names({ weekday: "long" });
      case "ddd": return names({ weekday: "short" });
      case "dd": return two(d.getDate());
      case "d": return d.getDate();
      case "hh": return two(d.getHours());
      case "h": return d.getHours();
      case "ss": return two(d.getSeconds());
      default: return d.getHours() < 12 ? "AM" : "PM";
    }
  });
}
function formatNumber(v, format) {
  // A percent sign in the format is only text: Power Apps does not multiply by 100 (Studio 2026-12-22).
  const m = /^([^#0]*)([#0,]*)(?:\.([#0]+))?(.*)$/.exec(format);
  const decimals = m[3] || "", least = (decimals.match(/0/g) || []).length;
  const whole = (m[2].match(/0/g) || []).length;
  const shown = v.toLocaleString("en-US", {
    minimumIntegerDigits: Math.max(1, whole), useGrouping: m[2].includes(","),
    minimumFractionDigits: least, maximumFractionDigits: decimals.length });
  // Optional decimals keep their point: "0.##" writes 12 as "12." (Studio 2026-12-22).
  return m[1] + shown + (decimals && !shown.includes(".") ? "." : "") + m[4];
}

// ---------------------------------------------------------------- the app
class App {
  // data: {title, lang, local, formulas, start, screens: [{name, props, children: [{name, type, variant, props, children}]}]}
  constructor(data, host = {}) {
    this.data = data;
    this.host = { notify() {}, launch() {}, copy() {}, measure: null, ...host };
    this.width = 1366; this.height = 768;
    this.issues = new Map();
    this.nodes = new Map(); this.screens = new Map();
    const add = (node, parent, screen) => {
      node.parent = parent; node.screen = screen;
      node.galleries = parent ? [...parent.galleries, ...(parent.type === "Gallery" ? [parent] : [])] : [];
      this.nodes.set(node.name, node);
      node.children.forEach(kid => add(kid, node, screen));
    };
    for (const node of data.screens) node.children.forEach(function look(kid) {
      const named = kid.type === "Gallery" && /\bAs\s+(\w+)\s*$/.exec(kid.props.Items || "");
      if (named) kid.alias = named[1];
      kid.children.forEach(look);
    });
    data.screens.forEach(s => { this.screens.set(s.name, s); s.children.forEach(kid => add(kid, null, s)); });
    this.formulas = parseFormulas(data.formulas, data.local);
    this.first = data.screens.find(s => !/WelcomeSetup$/.test(s.name)) || data.screens[0];
    this.restart();
  }
  restart(role) {
    this.vars = {}; this.state = new Map(); this.history = []; this.pending = null; this.memo = new Map();
    this.user = { FullName: /^en/.test(this.data.lang || "") ? "Alex Morgan" : "Persona de prueba", Email: "tester@example.com", Image: null };
    this.attempt("App.OnStart", () => this.eval(parseStart(this.data.start, this.data.local), this.context()));
    if (role) for (const person of this.vars.colUsuarios || []) if (person.Correo === this.user.Email) person.Rol = role;
    this.memo.clear();
    this.open(this.first.name);
  }
  attempt(where, action, fallback) {
    try { return action(); } catch (problem) {
      const message = problem instanceof RangeError ? "the formula reads itself" : problem.message;
      this.issues.set(where, message);
      return fallback;
    }
  }
  open(name) {
    this.screen = this.screens.get(name);
    this.memo.clear();
    const action = this.screen.props.OnVisible;
    if (action) this.attempt(name + ".OnVisible", () => this.eval(parse(action), this.context()));
    this.memo.clear();
    if (this.pending) { const next = this.pending; this.pending = null; this.open(next); }
  }
  // An action of a control. Navigate waits until the whole formula has run, as in the player.
  run(node, rows, prop) {
    this.memo.clear();
    if (node.props[prop]) this.attempt(`${node.name}.${prop}`, () => this.eval(parse(node.props[prop]), this.context(node, rows)));
    this.memo.clear();
    if (this.pending) { const next = this.pending; this.pending = null; this.open(next); }
  }
  // node: the control whose formula runs; rows: [{gallery, item, index}] of the galleries around it; scope: records of
  // With, Filter, ForAll..., the nearest one last.
  context(node = null, rows = []) { return { node, rows, scope: [] }; }

  // ------------------------------------------------ evaluation
  eval(tree, c) {
    switch (tree.k) {
      case "value": return tree.value;
      case "as": return this.eval(tree.a, c);
      case "broken": throw new FxError(tree.message);
      case "chain": { let v = null; for (const one of tree.all) v = this.eval(one, c); return v; }
      case "name": return this.name(tree.name, c);
      case "not": return !this.eval(tree.a, c);
      case "minus": return -num(this.eval(tree.a, c));
      case "record": { const r = {}; for (const [name, value] of tree.all) r[name] = this.eval(value, c) ?? null; return r; }
      case "list": return tree.all.map(one => row(this.eval(one, c)));
      case "dot": return this.member(this.eval(tree.a, c), tree.name, c);
      case "op": return this.operate(tree, c);
      case "call": {
        const own = Object.hasOwn(this.formulas, tree.name) ? this.formulas[tree.name] : null;
        if (own && own.k === "broken") throw new FxError(own.message);
        if (own && own.k === "function") {          // it sees its parameters and the app, not what surrounds the call
          if (own.params.length !== tree.args.length) throw new FxError(`${tree.name}() takes ${own.params.length} values, not ${tree.args.length}`);
          const given = Object.fromEntries(own.params.map((name, i) => [name, this.eval(tree.args[i], c) ?? null]));
          return this.eval(own.body, { ...this.context(), scope: [given] });
        }
        const f = Object.hasOwn(FUNCTIONS, tree.name) ? FUNCTIONS[tree.name] : undefined;
        if (!f) throw new FxError(`${tree.name}() is not part of the preview`);
        return f(this, tree.args, c);
      }
    }
  }
  name(name, c) {
    if (name === "ThisItem") return c.rows.length ? c.rows.at(-1).item : null;
    if (name === "ThisRecord") return c.scope.at(-1) ?? null;
    if (name === "true" || name === "false") return name === "true";
    for (let i = c.scope.length - 1; i >= 0; i--) if (Object.hasOwn(c.scope[i], name)) return c.scope[i][name];
    for (let i = c.rows.length - 1; i >= 0; i--) if (c.rows[i].gallery.alias === name) return c.rows[i].item;
    if (name === "Self") return { control: c.node, rows: c.rows };
    if (name === "Parent") return c.node.parent ? { control: c.node.parent, rows: this.around(c.node.parent, c.rows) } : { screen: c.node.screen };
    if (Object.hasOwn(this.vars, name)) return this.vars[name];
    if (Object.hasOwn(this.formulas, name)) {
      const key = "formula " + name;
      if (!this.memo.has(key)) this.memo.set(key, this.eval(this.formulas[name], this.context()));
      return this.memo.get(key);
    }
    if (name === "App") return { app: true };
    if (this.nodes.has(name)) { const node = this.nodes.get(name); return { control: node, rows: this.around(node, c.rows) }; }
    if (this.screens.has(name)) return { screen: this.screens.get(name) };
    if (/^(var|loc)/.test(name)) return null;
    if (/^col[A-Z]/.test(name)) return [];
    return { enum: name };
  }
  around(node, rows) { return rows.filter(r => node.galleries.includes(r.gallery)); }
  member(v, name, c) {
    if (v === null || v === undefined) return null;
    if (v.control) return this.get(v.control, v.rows, name);
    if (v.app || v.screen) return { Width: this.width, Height: this.height, Name: v.screen && v.screen.name }[name] ?? null;
    if (v.enum) return v.enum === "Font" ? name : v.enum === "Color" && NAMED[name] ? hex(NAMED[name]) :
      v.enum === "Color" && name === "Transparent" ? { r: 0, g: 0, b: 0, alpha: 0 } : `${v.enum}.${name}`;
    if (Array.isArray(v)) return v.map(r => ({ [name]: r[name] ?? null }));
    if (typeof v === "object") return v[name] ?? null;
    throw new FxError(`${name} of a value that has no columns`);
  }
  operate({ op, a, b }, c) {
    if (op === "&&") return !!this.eval(a, c) && !!this.eval(b, c);
    if (op === "||") return !!this.eval(a, c) || !!this.eval(b, c);
    let x = this.eval(a, c), y = this.eval(b, c);
    switch (op) {
      case "&": return str(x) + str(y);
      case "+": return x instanceof Date ? addDays(x, num(y)) : num(x) + num(y);
      case "-": return x instanceof Date && !(y instanceof Date) ? addDays(x, -num(y)) :
        x instanceof Date ? (x - y) / 864e5 : num(x) - num(y);
      case "*": return num(x) * num(y);
      case "/": if (!num(y)) throw new FxError("division by zero"); return num(x) / num(y);
      case "^": return num(x) ** num(y);
      case "=": return same(x, y);
      case "<>": return !same(x, y);
      case "in": case "exactin": {
        if (Array.isArray(y)) return y.some(r => { const v = Object.values(r)[0]; return op === "in" && typeof v === "string" ? v.toLowerCase() === str(x).toLowerCase() : same(x, v); });
        return op === "in" ? str(y).toLowerCase().includes(str(x).toLowerCase()) : str(y).includes(str(x));
      }
    }
    if (typeof x !== "string" || typeof y !== "string") { x = num(x); y = num(y); }
    return op === "<" ? x < y : op === ">" ? x > y : op === "<=" ? x <= y : x >= y;
  }

  // ------------------------------------------------ properties
  id(node, rows) { return node.name + rows.map(r => "/" + r.index).join(""); }
  raw(node, rows, prop) {
    const formula = node.props[prop];
    return formula === undefined ? undefined : this.eval(parse(formula), this.context(node, rows));
  }
  get(node, rows, prop) {
    const key = this.id(node, rows) + "." + prop;
    if (this.memo.has(key)) return this.memo.get(key);
    this.memo.set(key, null);           // a formula that reads itself gets blank, as in the player
    const value = this.attempt(`${node.name}.${prop}`, () => this.compute(node, rows, prop), null);
    this.memo.set(key, value);
    return value;
  }
  compute(node, rows, prop) {
    if (prop === "Width" || prop === "Height") return this.size(node, rows, prop);
    if ((prop === "X" || prop === "Y") && node.parent && node.parent.variant === "AutoLayout") return this.place(node, rows, prop);
    const typed = this.state.get(this.id(node, rows)), type = node.type;
    if (type === "Classic/TextInput" && prop === "Text") return typed !== undefined ? typed : str(this.raw(node, rows, "Default"));
    if (type === "Classic/Toggle" && prop === "Value") return typed !== undefined ? typed : !!this.raw(node, rows, "Default");
    if (type === "ModernDatePicker" && prop === "SelectedDate") return typed !== undefined ? typed : this.raw(node, rows, "DefaultDate") ?? null;
    if (type === "ModernDropdown" && prop === "Selected") {
      const start = typed !== undefined ? typed : this.raw(node, rows, "Default"), items = this.get(node, rows, "Items") || [];
      if (start === null || start === undefined) return null;
      return items.find(r => typeof start === "object" ? same(r, start) || !blank(start.Value) && same(r.Value, start.Value) : same(Object.values(r)[0], start)) || null;
    }
    if (type === "ModernCombobox" && (prop === "Selected" || prop === "SelectedItems")) {
      const all = typed !== undefined ? typed : this.raw(node, rows, "DefaultSelectedItems") || [];
      return prop === "Selected" ? all.at(-1) ?? null : all;
    }
    if (type === "Gallery" && prop === "AllItemsCount") return (this.get(node, rows, "Items") || []).length;
    if (type === "Gallery" && prop === "Selected") return typed !== undefined ? typed : (this.get(node, rows, "Items") || [])[0] ?? null;
    if (type === "Gallery" && prop === "TemplateWidth" && node.variant === "Horizontal") return num(this.get(node, rows, "TemplateSize"));
    if (type === "Gallery" && prop === "TemplateWidth") return this.size(node, rows, "Width") / Math.max(1, num(this.get(node, rows, "WrapCount")));
    if (type === "Gallery" && prop === "TemplateHeight") return num(this.get(node, rows, "TemplateSize"));
    const value = this.raw(node, rows, prop);
    if (value !== undefined) return value;
    return prop === "Visible" ? true : prop === "DisplayMode" ? "DisplayMode.Edit" : null;
  }
  shown(node, rows) { return !!this.get(node, rows, "Visible"); }

  // ------------------------------------------------ layout
  padding(node, rows, side) { return num(this.get(node, rows, "Padding" + side)); }
  room(box, rows, dim) {
    const [a, b] = dim === "Width" ? ["Left", "Right"] : ["Top", "Bottom"];
    return this.get(box, rows, dim) - this.padding(box, rows, a) - this.padding(box, rows, b);
  }
  vertical(box, rows) { return str(this.get(box, rows, "LayoutDirection")).endsWith("Vertical"); }
  align(node, rows) {
    const own = str(this.get(node, rows, "AlignInContainer")).split(".")[1];
    return own && own !== "SetByContainer" ? own : str(this.get(node.parent, this.around(node.parent, rows), "LayoutAlignItems")).split(".")[1] || "Start";
  }
  size(node, rows, dim) {
    const box = node.parent, least = num(this.get(node, rows, "LayoutMin" + dim));
    const auto = dim === "Height" && node.type === "ModernText" && this.get(node, rows, "AutoHeight") === true;
    if (box && box.variant === "AutoLayout") {
      const outer = this.around(box, rows), along = (dim === "Height") === this.vertical(box, outer);
      if (along) {
        const part = num(this.get(node, rows, "FillPortions"));
        if (part) {
          const kids = box.children.filter(k => k === node || this.shown(k, rows));
          let free = this.room(box, outer, dim) - num(this.get(box, outer, "LayoutGap")) * (kids.length - 1), parts = 0;
          for (const kid of kids) {
            const p = num(this.get(kid, rows, "FillPortions"));
            if (p) parts += p; else free -= this.get(kid, rows, dim);
          }
          return Math.max(0, least, free * part / parts);
        }
      } else if (this.align(node, rows) === "Stretch") return Math.max(0, this.room(box, outer, dim));
    }
    if (auto) return this.textHeight(node, rows);
    const own = this.raw(node, rows, dim);
    if (own === undefined || own === null) {
      if (box && node.type !== "GroupContainer") return dim === "Width" ? Math.max(0, this.room(box, this.around(box, rows), dim)) : 32;
      return dim === "Width" ? (box ? this.get(box, this.around(box, rows), dim) : this.width) : 200;
    }
    return Math.max(0, num(own));
  }
  place(node, rows, axis) {
    const box = node.parent, outer = this.around(box, rows), dim = axis === "X" ? "Width" : "Height";
    const start = this.padding(box, outer, axis === "X" ? "Left" : "Top"), room = this.room(box, outer, dim);
    const share = { Center: .5, End: 1 };
    if (this.vertical(box, outer) !== (axis === "Y")) return start + (share[this.align(node, rows)] || 0) * (room - this.get(node, rows, dim));
    const kids = box.children.filter(k => this.shown(k, rows)), gap = num(this.get(box, outer, "LayoutGap"));
    const used = kids.reduce((sum, k) => sum + this.get(k, rows, dim), 0) + gap * (kids.length - 1), free = Math.max(0, room - used);
    const how = str(this.get(box, outer, "LayoutJustifyContent")).split(".")[1];
    let at = start + (share[how] || 0) * free;
    for (const kid of kids) {
      if (kid === node) break;
      at += this.get(kid, rows, dim) + gap + (how === "SpaceBetween" && kids.length > 1 ? free / (kids.length - 1) : 0);
    }
    return at;
  }
  font(node, rows) {
    const size = num(this.get(node, rows, "Size")) || 14;
    return { size: node.type.startsWith("Classic/") ? size / .75 : size,         // classic controls measure in points
             weight: { Semibold: 600, Bold: 700, Lighter: 300 }[str(this.get(node, rows, "FontWeight")).split(".")[1]] || 400,
             family: str(this.get(node, rows, "Font")) || "Segoe UI" };
  }
  textHeight(node, rows) {
    const width = this.get(node, rows, "Width") - this.padding(node, rows, "Left") - this.padding(node, rows, "Right");
    const text = str(this.get(node, rows, "Text")), font = this.font(node, rows);
    const high = this.host.measure ? this.host.measure(text, font, width)
      : Math.ceil(Math.max(1, text.length * font.size * .55 / Math.max(1, width))) * Math.round(font.size * 1.4);
    return high + this.padding(node, rows, "Top") + this.padding(node, rows, "Bottom");
  }
}
const addDays = (d, n) => { const out = new Date(d); out.setDate(out.getDate() + n); return out; };

// ---------------------------------------------------------------- functions
// c.alias: the name after As; the record is then read only through it.
const inside = (c, record) => ({ ...c, alias: null, scope: [...c.scope, c.alias ? { [c.alias]: row(record) } : row(record)] });
const naming = (tree, c) => tree && tree.k === "as" ? { ...c, alias: tree.name } : c;
const table = (app, tree, c) => { const v = app.eval(tree, c); if (v && v.enum) throw new FxError(`${v.enum} is not connected`); return v === null || v === undefined ? [] : Array.isArray(v) ? v : [row(v)]; };
const target = tree => { if (tree.k !== "name") throw new FxError("expected the name of a collection"); return tree.name; };
const plain = f => (app, args, c) => f(...args.map(a => app.eval(a, c)));
const each = f => (app, [source, ...rest], c) => f(app, table(app, source, c), rest, naming(source, c));
const total = f => (app, args, c) => {
  const first = args.length === 2 ? app.eval(args[0], c) : null;
  const values = Array.isArray(first) ? first.map(r => app.eval(args[1], inside(naming(args[0], c), r))) : args.map(a => app.eval(a, c));
  const real = values.filter(v => v !== null && v !== undefined);
  return real.length ? f(real) : null;
};
const extreme = pick => total(values => values.some(v => v instanceof Date) ? new Date(pick(...values.map(num))) : pick(...values.map(num)));
const rounded = how => plain((v, digits) => { const p = 10 ** num(digits), x = num(v) * p; return how(Number(x.toPrecision(14))) / p; });
const order = (rows, value, descending) => rows.map(r => [value(r), r]).sort(([a], [b]) => {
  if (blank(a) || blank(b)) return blank(a) - blank(b);
  const way = typeof a === "string" || typeof b === "string" ? str(a).localeCompare(str(b), undefined, { sensitivity: "base" }) : num(a) - num(b);
  return descending ? -way : way;
}).map(x => x[1]);
const PATTERNS = { "Match.Email": /^[^\s@]+@[^\s@]+\.[^\s@]+$/, "Match.Digit": /^\d$/ };
const picks = (app, args, c) => {
  const v = app.eval(args[0], c);
  let i = 1;
  for (; i + 1 < args.length; i += 2) if (same(v, app.eval(args[i], c))) return app.eval(args[i + 1], c);
  return i < args.length ? app.eval(args[i], c) : null;
};
const matching = (app, rows, rules, c) => rows.filter(r => rules.every(rule => app.eval(rule, inside(c, r))));
const changed = app => app.memo.clear();
const NEW = Symbol("a record that Patch creates");

const CLOCK_UNITS = { Hours: 36e5, Minutes: 6e4, Seconds: 1e3, Milliseconds: 1 };
const last = unit => String(unit).split(".").pop();
const FUNCTIONS = {
  // choices and errors
  If(app, args, c) {
    let i = 0;
    for (; i + 1 < args.length; i += 2) if (app.eval(args[i], c)) return app.eval(args[i + 1], c);
    return i < args.length ? app.eval(args[i], c) : null;
  },
  Switch: picks,
  IfError(app, args, c) {
    let i = 0, value = null;
    for (; i + 1 < args.length; i += 2) {
      try { value = app.eval(args[i], c); } catch (problem) {
        if (!(problem instanceof FxError)) throw problem;
        return app.eval(args[i + 1], inside(c, { FirstError: { Message: problem.message } }));
      }
    }
    return i < args.length ? app.eval(args[i], c) : value;
  },
  IsError(app, [a], c) { try { app.eval(a, c); return false; } catch (problem) { if (!(problem instanceof FxError)) throw problem; return true; } },
  Error: plain(v => { throw new FxError(str(row(v).Message || row(v).Kind || v)); }),
  Coalesce(app, args, c) { for (const a of args) { const v = app.eval(a, c); if (!blank(v)) return v; } return null; },
  With: (app, [record, body], c) => app.eval(body, inside(naming(record, c), app.eval(record, c))),
  Blank: () => null,
  IsBlank: plain(v => blank(v)),
  // tables
  Table: (app, args, c) => args.flatMap(a => app.eval(a, c) ?? []),
  Filter: each((app, rows, rules, c) => matching(app, rows, rules, c)),
  LookUp: each((app, rows, [rule, result], c) => {
    const found = rows.find(r => app.eval(rule, inside(c, r)));
    return found === undefined ? null : result ? app.eval(result, inside(c, found)) : found;
  }),
  CountIf: each((app, rows, rules, c) => matching(app, rows, rules, c).length),
  CountRows: each((app, rows) => rows.length),
  IsEmpty: each((app, rows) => !rows.length),
  First: each((app, rows) => rows[0] ?? null),
  Last: each((app, rows) => rows.at(-1) ?? null),
  FirstN: each((app, rows, [n], c) => rows.slice(0, n ? num(app.eval(n, c)) : 1)),
  LastN: each((app, rows, [n], c) => rows.slice(-(n ? num(app.eval(n, c)) : 1) || rows.length)),
  Index: each((app, rows, [n], c) => { const r = rows[num(app.eval(n, c)) - 1]; if (!r) throw new FxError("Index out of the table"); return r; }),
  ForAll: each((app, rows, [body], c) => rows.map(r => app.eval(body, inside(c, r))).filter(v => v !== null && v !== undefined).map(row)),
  AddColumns: each((app, rows, rest, c) => rows.map(r => {
    const out = { ...r };
    for (let i = 0; i < rest.length; i += 2) out[rest[i].name ?? rest[i].value] = app.eval(rest[i + 1], inside(c, r)) ?? null;
    return out;
  })),
  ShowColumns: each((app, rows, names) => rows.map(r => Object.fromEntries(names.map(n => [n.name ?? n.value, r[n.name ?? n.value] ?? null])))),
  Distinct: each((app, rows, [value], c) => {
    const out = [];
    for (const r of rows) { const v = app.eval(value, inside(c, r)) ?? null; if (!out.some(o => same(o.Value, v))) out.push({ Value: v }); }
    return out;
  }),
  Ungroup: each((app, rows, [name]) => rows.flatMap(r => r[name.name ?? name.value] || [])),
  Sort: each((app, rows, [value, way], c) => order(rows, r => app.eval(value, inside(c, r)), way && str(app.eval(way, c)).endsWith("Descending"))),
  SortByColumns: each((app, rows, rest, c) => {
    for (let i = rest.length - (rest.length % 2 ? 1 : 2); i >= 0; i -= 2) {
      const name = rest[i].name ?? app.eval(rest[i], c), way = rest[i + 1] && str(app.eval(rest[i + 1], c)).endsWith("Descending");
      rows = order(rows, r => r[name], way);
    }
    return rows;
  }),
  Sequence: plain((n, start = 1, step = 1) => Array.from({ length: Math.max(0, num(n)) }, (_, i) => ({ Value: start + i * step }))),
  Concat: each((app, rows, [value, between], c) => rows.map(r => str(app.eval(value, inside(c, r)))).join(between ? str(app.eval(between, c)) : "")),
  // numbers
  Sum: total(values => values.reduce((sum, v) => sum + num(v), 0)),
  Max: extreme(Math.max), Min: extreme(Math.min),
  Round: rounded(Math.round), RoundUp: rounded(v => v < 0 ? Math.floor(v) : Math.ceil(v)), RoundDown: rounded(Math.trunc),
  Int: plain(v => Math.floor(num(v))),
  Mod: plain((a, b) => ((num(a) % num(b)) + num(b)) % num(b)),
  Abs: plain(v => Math.abs(num(v))),
  RandBetween: plain((a, b) => a + Math.floor(Math.random() * (b - a + 1))),
  Value: plain(v => {
    if (blank(v)) return null;
    const n = Number(str(v).replace(/,(?=\d{3}\b)/g, ""));
    if (Number.isNaN(n)) throw new FxError("Value needs a number");
    return n;
  }),
  // texts
  Text(app, args, c) {
    const v = app.eval(args[0], c);
    if (args.length === 1 || blank(v)) return str(v);
    const given = str(app.eval(args[1], c)), locale = /^\[\$-([^\]]+)\]/.exec(given), format = given.replace(/^\[\$-[^\]]*\]/, "");
    const lang = args[2] ? str(app.eval(args[2], c)) : locale && !locale[1].startsWith("en") ? locale[1] : app.data.lang;
    if (v instanceof Date) return format.startsWith("DateTimeFormat.") ? v.toLocaleDateString(lang, format.includes("Long") ? { dateStyle: "long" } : {}) : formatDate(v, format, lang);
    if (typeof v !== "number") return str(v);
    const written = formatNumber(v, format);        // only a language given as the third value changes the separators
    return args[2] && /^(es|de|it|pt|id|nl|tr)\b/i.test(lang) && !/^es-(PE|MX|GT|HN|NI|PA|PR|DO|SV|US)$/i.test(lang) ? written.replace(/[.,]/g, x => x === "." ? "," : ".") : written;
  },
  Trim: plain(v => str(v).trim().replace(/ {2,}/g, " ")), TrimEnds: plain(v => str(v).trim()),
  Lower: plain(v => str(v).toLowerCase()), Upper: plain(v => str(v).toUpperCase()), Len: plain(v => str(v).length),
  Proper: plain(v => str(v).toLowerCase().replace(/(^|\s)\p{L}/gu, m => m.toUpperCase())),
  Left: plain((v, n) => { if (num(n) < 0) throw new FxError("Left needs a positive length"); return str(v).slice(0, num(n)); }),
  Right: plain((v, n) => num(n) ? str(v).slice(-num(n)) : ""),
  Mid: plain((v, from, n) => str(v).slice(from - 1, n === undefined ? undefined : from - 1 + n)),
  Find: plain((what, where, from = 1) => { const i = str(where).indexOf(str(what), from - 1); return i < 0 ? null : i + 1; }),
  Substitute: plain((v, a, b) => str(a) ? str(v).replaceAll(str(a), str(b)) : str(v)),
  Split: plain((v, by) => str(v).split(str(by)).map(Value => ({ Value }))),
  StartsWith: plain((v, a) => str(v).toLowerCase().startsWith(str(a).toLowerCase())),
  EndsWith: plain((v, a) => str(v).toLowerCase().endsWith(str(a).toLowerCase())),
  Char: plain(v => String.fromCharCode(v)), EncodeUrl: plain(v => encodeURIComponent(str(v))),
  IsMatch: plain((v, rule) => (PATTERNS[rule] || new RegExp(`^(?:${rule})$`)).test(str(v))),
  // dates
  Now: () => new Date(), Today: () => new Date(new Date().setHours(0, 0, 0, 0)),
  Date: plain((y, m, d) => new Date(y, m - 1, d)),
  DateValue: plain(v => { const d = new Date(str(v) + "T00:00:00"); if (isNaN(d)) throw new FxError("DateValue needs a date"); return d; }),
  // A blank date counts as day zero of Power Fx, 30 December 1899, so Index(months, Month(blank)) is not an error.
  Year: plain(d => d ? d.getFullYear() : 1899), Month: plain(d => d ? d.getMonth() + 1 : 12), Day: plain(d => d ? d.getDate() : 30),
  Hour: plain(d => d ? d.getHours() : null),
  Weekday: plain((d, start) => d ? (str(start).endsWith("Monday") || start === 2 ? (d.getDay() + 6) % 7 : d.getDay()) + 1 : null),
  ISOWeekNum: plain(d => { const t = new Date(d.getFullYear(), d.getMonth(), d.getDate() + 3 - (d.getDay() + 6) % 7); return 1 + Math.round((t - new Date(t.getFullYear(), 0, 4)) / 6048e5 - (3 - (new Date(t.getFullYear(), 0, 4).getDay() + 6) % 7) / 7); }),
  DateAdd: plain((d, n, unit = "TimeUnit.Days") => {
    if (!d) return null;
    const out = new Date(d);
    if (/Month/.test(unit)) out.setMonth(out.getMonth() + num(n)); else if (/Year/.test(unit)) out.setFullYear(out.getFullYear() + num(n));
    else if (CLOCK_UNITS[last(unit)]) out.setTime(out.getTime() + num(n) * CLOCK_UNITS[last(unit)]); else out.setDate(out.getDate() + num(n));
    return out;
  }),
  DateDiff: plain((a, b, unit = "TimeUnit.Days") => {
    if (!a || !b) return null;
    if (/Month/.test(unit)) return (b.getFullYear() - a.getFullYear()) * 12 + b.getMonth() - a.getMonth();
    if (/Year/.test(unit)) return b.getFullYear() - a.getFullYear();
    if (CLOCK_UNITS[last(unit)]) return Math.trunc((new Date(b) - new Date(a)) / CLOCK_UNITS[last(unit)]);
    return Math.round((new Date(b).setHours(0, 0, 0, 0) - new Date(a).setHours(0, 0, 0, 0)) / 864e5);
  }),
  // colors
  RGBA: plain((r, g, b, alpha) => ({ r, g, b, alpha })),
  ColorValue: plain(hex),
  ColorFade: plain((v, by) => {
    const fade = x => by < 0 ? x * (1 + by) : x + (255 - x) * by;
    return { r: fade(v.r), g: fade(v.g), b: fade(v.b), alpha: v.alpha };
  }),
  // actions
  User: app => app.user,
  Set(app, [name, value], c) { app.vars[target(name)] = app.eval(value, c) ?? null; changed(app); return true; },
  UpdateContext(app, [record], c) { Object.assign(app.vars, app.eval(record, c)); changed(app); return true; },
  ClearCollect(app, args, c) {
    const rows = args.slice(1).flatMap(a => app.eval(a, c) ?? []).map(r => ({ ...row(r) }));
    changed(app);
    return app.vars[target(args[0])] = rows;
  },
  Clear(app, [name]) { app.vars[target(name)] = []; changed(app); return true; },
  Collect(app, args, c) {
    const rows = args.slice(1).flatMap(a => app.eval(a, c) ?? []).map(r => ({ ...row(r) })), name = target(args[0]);
    app.vars[name] = [...app.vars[name] || [], ...rows];
    changed(app);
    return rows.length === 1 ? rows[0] : rows;
  },
  Patch(app, args, c) {
    const collection = args[0].k === "name" && (/^col[A-Z]/.test(args[0].name) || Array.isArray(app.vars[args[0].name])) ? args[0].name : null;
    if (!collection) return Object.assign({}, ...args.map(a => app.eval(a, c)));
    const base = app.eval(args[1], c), changes = Object.assign({}, ...args.slice(2).map(a => app.eval(a, c)));
    if (base && base[NEW]) return FUNCTIONS.Collect.add(app, collection, { ...changes, ID: changes.ID ?? Math.max(0, ...app.vars[collection].map(r => r.ID)) + 1 });
    const rows = app.vars[collection] || [], at = rows.findIndex(r => r === base || base && base.ID && r.ID === base.ID);
    if (at < 0) throw new FxError("Patch: the record is not in " + collection);
    const made = { ...rows[at], ...changes };
    app.vars[collection] = rows.with(at, made);
    changed(app);
    return made;
  },
  Defaults: () => ({ [NEW]: true }),
  RemoveIf(app, [name, ...rules], c) {
    c = naming(name, c); name = name.a || name;
    const rows = app.vars[target(name)] || [], gone = matching(app, rows, rules, c);
    app.vars[name.name] = rows.filter(r => !gone.includes(r));
    changed(app);
    return gone;
  },
  Remove(app, [name, ...records], c) {
    const gone = records.flatMap(r => app.eval(r, c) ?? []);
    app.vars[target(name)] = (app.vars[name.name] || []).filter(r => !gone.some(g => g === r || same(g, r)));
    changed(app);
    return true;
  },
  UpdateIf(app, [name, rule, changes], c) {
    c = naming(name, c); name = name.a || name;
    app.vars[target(name)] = (app.vars[name.name] || []).map(r => app.eval(rule, inside(c, r)) ? { ...r, ...app.eval(changes, inside(c, r)) } : r);
    changed(app);
    return true;
  },
  Reset(app, [name]) {
    for (const key of [...app.state.keys()]) if (key === target(name) || key.startsWith(name.name + "/")) app.state.delete(key);
    changed(app);
    return true;
  },
  Navigate(app, [to], c) {
    const next = app.eval(to, c);
    if (!next || !next.screen) throw new FxError("Navigate to a screen that is not in the app");
    app.history.push(app.screen.name);
    app.pending = next.screen.name;
    return true;
  },
  Back(app) { if (app.history.length) app.pending = app.history.pop(); return true; },
  Notify(app, [text, kind], c) { app.host.notify(str(app.eval(text, c)), kind ? str(app.eval(kind, c)).split(".")[1] : "Information"); return true; },
  Launch(app, [url], c) { app.host.launch(str(app.eval(url, c))); return true; },
  Copy(app, [text], c) { app.host.copy(str(app.eval(text, c))); return true; },
  Print(app) { app.host.launch("Print()"); return true; },      // the dialog of the browser, over the app in the player
  Exit(app) { app.host.launch("Exit()"); return true; },
  GUID: () => crypto.randomUUID(),
  Refresh: () => true, Select: () => true, SetFocus: () => true,
};
FUNCTIONS.Collect.add = (app, name, made) => { app.vars[name] = [...app.vars[name], made]; changed(app); return made; };

// ---------------------------------------------------------------- drawing
class Page {
  constructor(app, frame) { this.app = app; this.frame = frame; this.turn = 0; this.elements = new Map(); this.wait = 0; }
  draw() {
    const app = this.app;
    app.memo.clear();
    this.turn++;
    this.frame.style.background = css(app.attempt(app.screen.name + ".Fill", () => app.screen.props.Fill ? app.eval(parse(app.screen.props.Fill), app.context()) : null));
    this.paint(this.frame, app.screen.children, []);
    for (const [key, el] of this.elements) if (el.turn !== this.turn) { el.remove(); this.elements.delete(key); }
    this.clocks();
    this.after && this.after();
  }
  // A Timer of the open screen runs while its Start holds; AutoPause stops it when the person leaves the screen.
  clocks() {
    const app = this.app;
    this.timers ||= new Map();
    for (const node of app.nodes.values()) {
      if (node.type !== "Timer" || node.screen !== app.screen || node.galleries.length) continue;
      const value = prop => node.props[prop] ? app.get(node, [], prop) : null, clock = this.timers.get(node);
      if (!value("Start") && !value("AutoStart")) { if (clock) { clearTimeout(clock.id); this.timers.delete(node); } continue; }
      if (clock && (clock.running || !value("Repeat"))) continue;
      const mine = { running: true };
      mine.id = setTimeout(() => { mine.running = false; if (app.screen === node.screen) this.act(node, [], "OnTimerEnd"); }, Math.max(200, num(value("Duration"))));
      this.timers.set(node, mine);
    }
  }
  act(node, rows, prop) { this.app.run(node, rows, prop); this.draw(); }
  paint(host, nodes, rows, left = 0, top = 0) {
    let last = null;
    for (const node of nodes) {
      const el = this.control(node, rows, left, top);
      if (!el) continue;
      if (el.parentNode !== host || (last ? last.nextSibling !== el : host.firstChild !== el)) host.insertBefore(el, last ? last.nextSibling : host.firstChild);
      last = el;
    }
    return last;
  }
  element(key, tag, setup) {
    let el = this.elements.get(key);
    if (!el || el.localName !== tag) {
      if (el) el.remove();
      el = document.createElement(tag);
      this.elements.set(key, el);
      setup && setup(el);
    }
    el.turn = this.turn;
    return el;
  }
  control(node, rows, left, top) {
    const app = this.app, get = prop => app.get(node, rows, prop);
    if (!app.shown(node, rows) || node.type === "Timer") return null;      // clocks() runs the timers
    const key = app.screen.name + ":" + app.id(node, rows), type = node.type, style = {}, off = str(get("DisplayMode")).split(".")[1] || "Edit";
    const n = prop => num(get(prop));
    Object.assign(style, { left: left + n("X") + "px", top: top + n("Y") + "px", width: n("Width") + "px", height: n("Height") + "px",
      background: css(get("Fill")), borderRadius: ["TopLeft", "TopRight", "BottomRight", "BottomLeft"].map(c => n("Radius" + c) + "px").join(" ") });
    if (n("BorderThickness")) style.border = `${n("BorderThickness")}px solid ${css(get("BorderColor"))}`;
    else if (/^Modern(Dropdown|TextInput|DatePicker|Combobox)/.test(type)) style.border = "none";   // the browser draws its own
    const written = () => {
      const f = app.font(node, rows), color = get("Color");
      Object.assign(style, { fontSize: f.size + "px", fontWeight: f.weight, fontFamily: `"${f.family}", "Segoe UI", system-ui, sans-serif`, letterSpacing: spacing(f.family, f.size), color: color ? css(color) : "inherit" });
    };
    const label = () => str(get("AccessibleLabel")) || str(get("Tooltip"));
    let el;
    if (type === "GroupContainer" || type === "Rectangle") {
      el = this.element(key, "div");
      const scroll = dim => node.variant === "AutoLayout" && str(get("LayoutOverflow" + dim)).endsWith("Scroll") ? "auto" : "hidden";
      style.overflow = `${scroll("X")} ${scroll("Y")}`;
      const shadow = str(get("DropShadow")).split(".")[1];
      if (shadow && shadow !== "None") style.boxShadow = "0 4px 16px rgba(0,0,0,.14)";
      this.paint(el, node.children, rows);
    } else if (type === "Gallery") {
      el = this.element(key, "div");
      style.overflow = "hidden auto";
      const items = get("Items") || [], across = Math.max(1, n("WrapCount")), size = n("TemplateSize");
      const sideways = node.variant === "Horizontal", flexible = node.variant === "VariableHeight";
      if (sideways) style.overflow = "auto hidden";
      const wide = sideways ? size : n("Width") / across;
      // A flexible gallery takes the height of each row from the lowest visible control of its template.
      const tall = row => !flexible ? size : Math.max(0, ...node.children.filter(kid => app.shown(kid, row))
        .map(kid => num(app.get(kid, row, "Y")) + num(app.get(kid, row, "Height"))));
      const room = this.element(key + "#rows", "div");
      let down = 0;
      items.forEach((item, index) => {
        const row = [...rows, { gallery: node, item, index }], high = sideways ? n("Height") : tall(row);
        const x = sideways ? index * wide : index % across * wide, y = sideways ? 0 : flexible ? down : Math.floor(index / across) * high;
        const cell = this.element(key + "#" + index, "div");
        cell.style.cssText = `position:absolute;overflow:hidden;left:${x}px;top:${y}px;width:${wide}px;height:${high}px`;
        if (cell.parentNode !== room) room.append(cell);
        this.paint(cell, node.children, row);
        down += high;
      });
      const long = sideways ? n("Height") : flexible ? down : Math.ceil(items.length / across) * size;
      room.style.cssText = `position:absolute;left:0;top:0;width:${sideways ? items.length * wide + "px" : "100%"};height:${long}px`;
      if (room.parentNode !== el) el.append(room);
    } else if (type === "ModernText") {
      el = this.element(key, "div");
      written();
      const wrap = get("AutoHeight") === true || get("Wrap") !== false;
      const across = { Center: "center", Right: "flex-end" }[str(get("Align")).split(".")[1]] || "flex-start";
      const down = { Middle: "center", Bottom: "flex-end" }[str(get("VerticalAlign")).split(".")[1]] || "flex-start";
      Object.assign(style, { display: "flex", justifyContent: across, alignItems: down, overflow: "hidden", lineHeight: 1.4,
        textAlign: { center: "center", "flex-end": "right" }[across] || "left", whiteSpace: wrap ? "pre-wrap" : "pre", overflowWrap: "anywhere",
        padding: ["Top", "Right", "Bottom", "Left"].map(s => n("Padding" + s) + "px").join(" ") });
      const span = el.firstChild || el.appendChild(document.createElement("span")), text = str(get("Text"));
      if (span.textContent !== text) span.textContent = text;
    } else if (type === "Classic/Button") {
      el = this.element(key, "button", made => { made.type = "button"; made.className = "press"; made.onclick = () => this.act(node, made.around, "OnSelect"); });
      written();
      const say = (name, prop, fallback) => { const v = get(prop); el.style.setProperty(name, css(isColor(v) ? v : fallback)); };
      const text = str(get("Text")), off_ = off !== "Edit";
      delete style.background; delete style.color; delete style.border;
      const across = { Left: "flex-start", Right: "flex-end" }[str(get("Align")).split(".")[1]] || "center";
      Object.assign(style, { justifyContent: across, borderWidth: n("BorderThickness") + "px",
        padding: ["Top", "Right", "Bottom", "Left"].map(s => n("Padding" + s) + "px").join(" ") });
      el.look = () => {
        say("--fill", off_ ? "DisabledFill" : "Fill", get("Fill")); say("--ink", off_ ? "DisabledColor" : "Color", get("Color"));
        say("--edge", off_ ? "DisabledBorderColor" : "BorderColor", get("BorderColor"));
        say("--fill-hover", "HoverFill", get("Fill")); say("--ink-hover", "HoverColor", get("Color")); say("--edge-hover", "HoverBorderColor", get("BorderColor"));
        say("--fill-press", "PressedFill", get("Fill")); say("--ring", "FocusedBorderColor", get("BorderColor"));
      };
      el.disabled = off === "Disabled";
      if (el.textContent !== text) el.textContent = text;
      el.title = str(get("Tooltip"));
    } else if (type === "Image") {
      el = this.element(key, "img");
      style.objectFit = { Fill: "cover", Stretch: "fill", Center: "none" }[str(get("ImagePosition")).split(".")[1]] || "contain";
      style.pointerEvents = "none";
      const source = str(get("Image"));
      if (source) { if (el.getAttribute("src") !== source) el.src = source; } else style.display = "none";
      el.alt = str(get("AccessibleLabel"));
    } else if (type === "ModernAvatar") {
      el = this.element(key, "div");
      const words = str(get("Name")).split(/\s+/).filter(Boolean), high = n("Height");
      Object.assign(style, { display: "grid", placeItems: "center", borderRadius: "50%", background: "#E0E7FF", color: "#3730A3", fontSize: high * .38 + "px", fontWeight: 600 });
      el.textContent = ((words[0] || "")[0] || "") + ((words.length > 1 ? words.at(-1) : "")[0] || "");
    } else if (type === "Classic/TextInput") {
      const many = str(get("Mode")).endsWith("MultiLine");
      el = this.element(key, many ? "textarea" : "input", made => {
        made.oninput = () => {
          app.state.set(app.id(node, made.around), made.value);
          clearTimeout(this.wait);
          this.wait = setTimeout(() => this.act(node, made.around, "OnChange"), get("DelayOutput") ? 250 : 0);
        };
      });
      written();
      style.padding = `${many ? 8 : 0}px ${n("PaddingRight") || 10}px ${many ? 8 : 0}px ${n("PaddingLeft") || 10}px`;
      const text = str(get("Text"));
      if (el.value !== text && document.activeElement !== el || !app.state.has(app.id(node, rows)) && el.value !== text) el.value = text;
      el.placeholder = str(get("HintText")); el.readOnly = off === "View"; el.disabled = off === "Disabled";
    } else if (type === "ModernDropdown") {
      el = this.element(key, "select", made => {
        made.onchange = () => { app.state.set(app.id(node, made.around), made.items[made.selectedIndex]); this.act(node, made.around, "OnChange"); };
      });
      written();
      style.padding = "0 8px";
      const items = get("Items") || [], names = items.map(item => this.told(node, rows, item)), all = names.join("\n");
      el.items = items;
      if (el.all !== all) { el.all = all; el.replaceChildren(...names.map(name => new Option(name))); }
      const now = get("Selected"), at = items.findIndex(item => same(item, now));
      if (el.selectedIndex !== at) el.selectedIndex = at;
      el.disabled = off !== "Edit";
    } else if (type === "ModernDatePicker") {
      el = this.element(key, "input", made => {
        made.type = "date";
        made.onchange = () => {
          const [y, m, d] = made.value.split("-").map(Number);
          app.state.set(app.id(node, made.around), made.value ? new Date(y, m - 1, d) : null);
          this.act(node, made.around, "OnChange");
        };
      });
      written();
      style.padding = "0 10px";
      const day = get("SelectedDate"), value = day ? `${day.getFullYear()}-${two(day.getMonth() + 1)}-${two(day.getDate())}` : "";
      if (el.value !== value) el.value = value;
      el.disabled = off !== "Edit";
    } else if (type === "ModernCombobox") {
      el = this.element(key, "input", made => {
        made.after(made.choices = document.createElement("datalist"));
        made.setAttribute("list", made.choices.id = "list-" + key.replace(/\W/g, "-"));
        this.frame.append(made.choices);
        const pick = item => { app.state.set(app.id(node, made.around), item); this.act(node, made.around, "OnChange"); };
        // Several picks: a list with a box beside each item stays open until the focus leaves it, as in Studio.
        const list = made.boxes = document.createElement("div");
        list.setAttribute("role", "listbox"); list.setAttribute("aria-multiselectable", "true"); list.hidden = true;
        Object.assign(list.style, { position: "fixed", zIndex: 99999, maxHeight: "240px", overflow: "auto", background: "#fff", color: "#171717", border: "1px solid #d4d4d4", borderRadius: "8px", boxShadow: "0 8px 24px #0003", padding: "4px", font: "14px 'Segoe UI', system-ui" });
        document.body.append(list);
        const open = () => {
          if (!made.many || made.disabled) return;
          const at = made.getBoundingClientRect(), had = () => app.get(node, made.around, "SelectedItems") || [], name = item => this.told(node, made.around, item);
          list.replaceChildren(...made.items.map(item => {
            const row = document.createElement("label"), box = document.createElement("input");
            box.type = "checkbox"; box.checked = had().some(one => name(one) === name(item));
            Object.assign(row.style, { display: "flex", gap: "8px", alignItems: "center", padding: "7px 8px", cursor: "pointer" });
            box.onchange = () => { pick(box.checked ? [...had(), item] : had().filter(one => name(one) !== name(item))); made.value = had().map(name).join(", "); };
            row.append(box, name(item)); return row;
          }));
          list.hidden = false;
          const up = at.bottom + list.offsetHeight > innerHeight;
          Object.assign(list.style, { left: at.left + "px", width: at.width - 10 + "px", top: (up ? at.top - list.offsetHeight - 4 : at.bottom + 4) + "px" });
        };
        const away = e => { if (!list.contains(e.relatedTarget) && e.relatedTarget !== made) list.hidden = true; };
        made.onfocus = made.onclick = open; made.onblur = away; list.addEventListener("focusout", away);
        list.onmousedown = e => { if (e.target.tagName !== "INPUT") e.preventDefault(); };      // touching a name keeps the list open
        list.onkeydown = e => { if (e.key === "Escape") { list.hidden = true; made.focus(); list.hidden = true; } };
        made.onchange = () => {
          if (made.many) return;
          const found = made.items.find(item => this.told(node, made.around, item) === made.value);
          pick(found ? [found] : []);
        };
      });
      written();
      style.padding = "0 10px";
      el.items = get("Items") || [];
      const names = el.items.map(item => this.told(node, rows, item)), all = names.join("\n");
      if (el.all !== all) { el.all = all; el.choices.replaceChildren(...names.map(name => { const o = document.createElement("option"); o.value = name; return o; })); }
      el.many = el.readOnly = !!get("SelectMultiple");
      if (el.many) el.removeAttribute("list");
      const now = get("Selected"), text = el.many ? (get("SelectedItems") || []).map(item => this.told(node, rows, item)).join(", ") : now ? this.told(node, rows, now) : "";
      if (document.activeElement !== el || !app.state.has(app.id(node, rows))) el.value = text;
      el.placeholder = str(get("InputTextPlaceholder"));
    } else if (type === "Classic/Toggle") {
      el = this.element(key, "button", made => {
        made.type = "button"; made.className = "toggle"; made.setAttribute("role", "switch");
        made.onclick = () => { app.state.set(app.id(node, made.around), !app.get(node, made.around, "Value")); this.act(node, made.around, "OnChange"); };
      });
      const on = get("Value");
      Object.assign(style, { background: css(get(on ? "TrueFill" : "FalseFill")), borderRadius: "999px" });
      el.look = () => el.style.setProperty("--handle", css(get("HandleFill")));
      el.setAttribute("aria-checked", on);
      el.disabled = off !== "Edit";
    } else if (type === "ModernSpinner") {
      el = this.element(key, "div", made => {
        made.setAttribute("role", "status"); made.append(document.createElement("i"), document.createElement("span"));
        Object.assign(made.firstChild.style, { width: "26px", height: "26px", borderRadius: "50%", border: "3px solid #8884", borderTopColor: "currentColor" });
        if (made.firstChild.animate) made.firstChild.animate([{ transform: "rotate(0deg)" }, { transform: "rotate(360deg)" }], { duration: 900, iterations: Infinity });
      });
      Object.assign(style, { display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: "8px", fontSize: "13px" });
      el.lastChild.textContent = str(get("Label"));
    } else {
      el = this.element(key, "div");
      app.issues.set(node.name, `${type} is not part of the preview`);
      Object.assign(style, { border: "1px dashed #B45309", color: "#B45309", fontSize: "12px", padding: "4px", overflow: "hidden" });
      el.textContent = type;
    }
    el.around = rows;
    el.dataset.name = node.name;
    if (label() && type !== "Image" && type !== "Classic/Button") el.setAttribute("aria-label", label());
    const wanted = JSON.stringify(style);
    if (el.wanted !== wanted) { el.wanted = wanted; el.style.cssText = ""; Object.assign(el.style, style); }
    if (el.look) el.look();
    return el;
  }
  told(node, rows, item) {
    const formula = node.props.ItemDisplayText;
    return formula ? str(this.app.attempt(node.name + ".ItemDisplayText", () => this.app.eval(parse(formula), this.app.context(node, [...rows, { gallery: node, item, index: 0 }])))) : str(Object.values(item)[0]);
  }
}

// Without Segoe UI (macOS, Linux) the browser draws a wider font and every label looks tighter than in Studio. This
// spacing gives the replacement the width of the real one; 29.81 em is the sample in Segoe UI Semibold (label_width.py).
const spaced = {};
function spacing(family, size) {
  if (family !== "Segoe UI") return "normal";
  if (spaced[size] === undefined) {
    const sample = "Nuevo proveedor Agregar contacto Guardar cambios 0123456789", pen = document.createElement("canvas").getContext("2d");
    pen.font = `600 ${size}px "Segoe UI", system-ui, sans-serif`;
    const each = (29.81 - pen.measureText(sample).width / size) / sample.length;
    spaced[size] = Math.abs(each) < .002 ? "normal" : Math.max(-.05, Math.min(.05, each)).toFixed(4) + "em";
  }
  return spaced[size];
}

// Height of a wrapped text, measured by the browser with the same font it draws.
function measurer() {
  const box = document.createElement("div"), known = new Map();
  box.style.cssText = "position:absolute;visibility:hidden;left:-9999px;top:0;white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.4";
  document.body.append(box);
  return (text, font, width) => {
    const key = [width, font.size, font.weight, font.family, text].join("|");
    if (!known.has(key)) {
      Object.assign(box.style, { width: Math.max(1, width) + "px", fontSize: font.size + "px", fontWeight: font.weight, fontFamily: `"${font.family}", "Segoe UI", system-ui, sans-serif`, letterSpacing: spacing(font.family, font.size) });
      box.textContent = text || " ";
      known.set(key, Math.ceil(box.getBoundingClientRect().height));
    }
    return known.get(key);
  };
}

function start() {
  const data = JSON.parse(document.getElementById("app").textContent), words = data.words, $ = id => document.getElementById(id);
  const toast = (text, kind) => {
    const el = document.createElement("div");
    el.className = "toast " + (kind || ""); el.textContent = text;
    $("toasts").append(el);
    setTimeout(() => el.remove(), 4000);
  };
  const app = new App(data, { notify: toast, launch: url => toast(`${words.opens}: ${decodeURIComponent(url)}`),
    copy: text => { navigator.clipboard && navigator.clipboard.writeText(text).catch(() => {}); toast(words.copied); }, measure: measurer() });
  const page = new Page(app, $("frame"));
  let device = innerWidth < 700 ? "phone" : "desktop";
  const fit = () => {
    const room = { w: $("stage").clientWidth - 32, h: $("stage").clientHeight - 32 };
    const [w, h] = { phone: [390, 844], tablet: [820, 1180], desktop: [1366, 768] }[device];
    const scale = Math.min(1, room.w / w, device === "desktop" ? 1 : room.h / h);
    app.width = w; app.height = device === "desktop" ? Math.max(560, Math.round(room.h / scale)) : h;
    $("frame").style.width = w + "px"; $("frame").style.height = app.height + "px";
    $("frame").style.transform = `scale(${scale})`;
    $("holder").style.width = w * scale + "px"; $("holder").style.height = app.height * scale + "px";
    document.querySelectorAll("[data-device]").forEach(b => b.setAttribute("aria-pressed", b.dataset.device === device));
    page.draw();
  };
  page.after = () => {
    $("issues").hidden = !app.issues.size;
    $("issues-count").textContent = app.issues.size;
    $("issues-list").replaceChildren(...[...app.issues].map(([where, what]) => { const li = document.createElement("li"); li.textContent = `${where}: ${what}`; return li; }));
  };
  document.querySelectorAll("[data-device]").forEach(b => b.onclick = () => { device = b.dataset.device; fit(); });
  const role = $("role");
  if (Array.isArray(app.vars.colUsuarios) && app.vars.colUsuarios.some(p => p.Correo === app.user.Email && "Rol" in p)) {
    const now = app.vars.colUsuarios.find(p => p.Correo === app.user.Email).Rol;
    const names = data.roles || Object.fromEntries([...new Set(app.vars.colUsuarios.map(p => p.Rol))].map(r => [r, r]));
    role.replaceChildren(...Object.entries(names).map(([value, text]) => new Option(text, value, false, value === now)));
    role.value = now;
    role.parentNode.hidden = false;
  }
  const again = () => { app.issues.clear(); app.restart(role.value || undefined); page.draw(); };
  role.onchange = again;
  $("restart").onclick = again;
  addEventListener("resize", fit);
  fit();
  window.preview = { app, page };
}
if (typeof module !== "undefined") module.exports = { App, parse, str };       // for tests
else addEventListener("DOMContentLoaded", start);
