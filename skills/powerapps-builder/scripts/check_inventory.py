#!/usr/bin/env python3
"""Check that nothing of the reference is forgotten or simplified in silence. The list is docs/inventory.yaml.

Usage:
  python3 check_inventory.py --plan <docs/inventory.yaml>                     before building
  python3 check_inventory.py <design/preview.html> <docs/inventory.yaml>      after building [--browser <chromium path>]

    source: video                # video | image | description
    reference: [assets/a.png]    # files (from the project folder) or URLs; optional for a description
    views:
      - name: customer preview
        screen: scrCustomers
        evidence: "0:03"         # second of the video, crop of the image or sentence of the brief; always in quotes
        size: [1440, 900]        # optional, this is the default
        open: [btnStart, "btnPerson:0"]     # clicks that lead here; :N is the row of a gallery, 0 is the first
        elements:
          - what: button with a chevron that opens variants
            control: btnAddMore             # may be empty in the plan, or when difference says it is not built
            component: SplitButton          # library name, "Name variant", app_kit adapter or "custom: <reason>"
            difference: ""                  # what will not be equal, in one sentence
        actions:
          - click: btnFull
            opens: scrCustomer              # a screen, or a control that becomes visible: for a click that closes
                                            # something, a control it covered
            evidence: "0:05"
            difference: ""                  # optional; with it, click and opens may be empty: the app has no such click

--plan checks the list itself and prints it, with every difference apart: tell them to the user before building. The
second form opens each view in the preview and fails when a control is missing, hidden, covered or cut, when it comes from
another library component, or when a click does not open what it says. The build does not record the app_kit adapters: their
elements are named at the end, to compare by eye. Exit code 0 only without problems.
Needs: PyYAML; playwright (pip install playwright) for the second form.
"""
import argparse
import difflib
import inspect
import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("check_inventory.py needs PyYAML: pip install pyyaml")

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "core/powerapps-yaml")]
import kit_paths  # noqa: E402,F401
import app_kit  # noqa: E402
import choose  # noqa: E402
import pa_build  # noqa: E402
import project_tree  # noqa: E402
import shadcn  # noqa: E402
from check_mock import launch  # noqa: E402
from compare_reference import RESIZE  # noqa: E402

SIZE = (1440, 900)
KEYS = {"inventory": ("source", "reference", "views"),
        "view": ("name", "screen", "evidence", "size", "open", "elements", "actions"),
        "element": ("what", "control", "component", "difference"),
        "action": ("click", "opens", "evidence", "difference")}
CONTROL = re.compile(r"[A-Za-z_]\w*(?::\d+)?")
SECOND = re.compile(r"\b\d+:[0-5]\d\b")


class InventoryError(ValueError):
    """The check cannot start: the message says why."""


# ---------------------------------------------------------------- the library and the kit, as they are now
def _names(code):
    found = set(code.co_names)
    for const in code.co_consts:
        if inspect.iscode(const):
            found |= _names(const)
    return found


def _reach(seeds):
    """Functions of app_kit and pa_build that end up calling one of the seeds."""
    calls = {name: _names(f.__code__) for module in (pa_build, app_kit) for name, f in vars(module).items() if inspect.isfunction(f)}
    reached = set(seeds)
    while more := {name for name, called in calls.items() if called & reached} - reached:
        reached |= more
    return reached - set(seeds)


def adapters():
    """Public functions of app_kit that draw a control; the ones that only give a text, a color or a size are not."""
    return {name for name in _reach({"node", "UI", "lib"}) if name[0] != "_" and inspect.isfunction(getattr(app_kit, name, None))
            and getattr(app_kit, name).__globals__ is vars(app_kit)}


def library_name(component):
    """The library entry of "Name", an alias or "Name variant"; None when the library has none."""
    name, _, variant = component.partition(" ")
    try:
        name = shadcn.resolve_variant(name, variant.strip())
    except ValueError:
        return None
    return name if name in shadcn.library else None


def adapter_name(component):
    name = component.removeprefix("app_kit.")
    return name if name in adapters() else None


def clickable(component):
    """Whether a person can press something in it. Of a custom piece nobody knows, so it counts."""
    name = library_name(component)
    if name:
        return any(n["control"].startswith("Classic/Button") for root in shadcn.library[name][2] for n in app_kit._walk(root))
    return component.startswith("custom:") or adapter_name(component) in {"button", "overlay"} | _reach({"button", "overlay"})


# ---------------------------------------------------------------- the file
class _Loader(yaml.SafeLoader):
    """A repeated key is an error: YAML would keep the last one and lose the rest without a word."""


def _mapping(loader, node, deep=False):
    seen = set()
    for key, _ in node.value:
        if not isinstance(key, yaml.ScalarNode):
            continue
        if key.value in seen:
            raise InventoryError(f"line {key.start_mark.line + 1}: '{key.value}' is written twice")
        seen.add(key.value)
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


_Loader.add_constructor("tag:yaml.org,2002:map", lambda loader, node: _mapping(loader, node, True))


def load(path):
    try:
        return yaml.load(Path(path).read_text(encoding="utf-8"), Loader=_Loader)
    except (OSError, UnicodeDecodeError) as problem:
        raise InventoryError(f"{path} cannot be read: {getattr(problem, 'strerror', None) or problem}") from None
    except InventoryError as problem:
        raise InventoryError(f"{path}, {problem}") from None
    except yaml.YAMLError as problem:
        mark = getattr(problem, "problem_mark", None)
        where = f", line {mark.line + 1}" if mark else ""
        raise InventoryError(f"{path}{where}: {getattr(problem, 'problem', None) or problem}. "
                             'A text with ": " needs quotes, like "custom: <reason>"') from None


def _filled(value):
    return isinstance(value, str) and bool(value.strip())


def _base(path):
    """The folder the references are read from: the project."""
    path = Path(path).resolve()
    return project_tree.project_dir(path) or (path.parent.parent if path.parent.name == "docs" else path.parent)


def _keys(item, kind, where):
    for key in item:
        if key not in KEYS[kind]:
            close = difflib.get_close_matches(str(key), KEYS[kind], 1)
            yield f"{where}: unknown key '{key}'" + (f"; did you mean '{close[0]}'?" if close else f". Use {', '.join(KEYS[kind])}")


def _evidence(value, where, source):
    if value is None or value == "" or isinstance(value, str) and not value.strip():
        yield f"{where}: evidence is missing"
    elif not isinstance(value, str):
        yield f'{where}: evidence needs quotes, like "0:03"; YAML read {value!r}'
    elif source == "video" and not SECOND.search(value):
        yield f"{where}: evidence of a video is the second of the video, like \"0:03\", not '{value}'"


def _control(value, where, key):
    if not isinstance(value, str) or not CONTROL.fullmatch(value):
        yield f"{where}: {key} is a control name, or \"name:N\" in quotes for the row N of a gallery, not {value!r}"


def _component(value, where):
    if not _filled(value):
        yield f"{where}: component is missing: a library name, an app_kit adapter or \"custom: <reason>\" in quotes"
    elif value.startswith("custom"):
        if not value.removeprefix("custom").startswith(":") or not value.partition(":")[2].strip():
            yield f"{where}: custom needs its reason: \"custom: <reason>\""
    elif not library_name(value) and not adapter_name(value):
        names = [*shadcn.library, *shadcn.patterns.aliases, *adapters()]
        close = difflib.get_close_matches(value.split(" ")[0], names, 3)
        options = shadcn.variants.get(value.split(" ")[0]) if " " in value else None
        hint = f" Variants: {', '.join(options)}." if options else f" Closest: {', '.join(close)}." if close else ""
        yield f"{where}: '{value}' is not in the library or the kit.{hint}"


def problems_of(data, base):
    """What is wrong with the list itself, one message each."""
    if not isinstance(data, dict):
        yield "the inventory is empty or is not a list of keys: it needs source, reference and views"
        return
    yield from _keys(data, "inventory", "inventory")
    source, reference, views = data.get("source"), data.get("reference"), data.get("views")
    if source not in ("video", "image", "description"):
        yield f"source is video, image or description, not {source!r}"
    if reference is None:
        reference = []
    if not isinstance(reference, list) or not all(_filled(r) for r in reference):
        yield "reference is a list of paths or URLs, like [assets/reference.png]"
    else:
        if not reference and source != "description":
            yield "reference is missing: the path or URL of the video or image"
        for item in reference:
            if not re.match(r"https?://", item) and not (Path(base) / Path(item).expanduser()).exists():
                yield f"reference '{item}' does not exist (paths start at {base})"
    if not isinstance(views, list) or not views:
        yield "the inventory has no views: there is nothing to check"
        return
    names = set()
    for number, view in enumerate(views, 1):
        if not isinstance(view, dict):
            yield f"view {number}: it is not a list of keys: {', '.join(KEYS['view'])}"
            continue
        where = view["name"].strip() if _filled(view.get("name")) else f"view {number}"
        if not _filled(view.get("name")):
            yield f"{where}: name is missing"
        elif where in names:
            yield f"{where}: two views have this name"
        names.add(where)
        yield from _view(view, where, source)


def _view(view, where, source):
    yield from _keys(view, "view", where)
    if not _filled(view.get("screen")):
        yield f"{where}: screen is missing"
    yield from _evidence(view.get("evidence"), where, source)
    size = view.get("size", list(SIZE))
    if not isinstance(size, list) or len(size) != 2 or not all(type(n) is int and 200 <= n <= 4000 for n in size):
        yield f"{where}: size is [width, height] in whole pixels from 200 to 4000, not {size!r}"
    opened, elements, actions = view.get("open"), view.get("elements"), view.get("actions")
    if opened is not None and not isinstance(opened, list):
        yield f"{where}: open is a list of clicks, like [btnStart]"
    for click in opened if isinstance(opened, list) else ():
        yield from _control(click, where, "open")
    if not isinstance(elements, list) or not elements:
        yield f"{where}: it has no elements: there is nothing to check"
        elements = []
    for number, element in enumerate(elements, 1):
        if not isinstance(element, dict):
            yield f"{where}: element {number} is not a list of keys: {', '.join(KEYS['element'])}"
            continue
        spot = f"{where}: {element['what'] if _filled(element.get('what')) else f'element {number}'}"
        if not _filled(element.get("what")):
            yield f"{spot}: what is missing"
        yield from _keys(element, "element", spot)
        yield from _component(element.get("component"), spot)
        yield from _difference(element, spot)
        if element.get("control") not in (None, ""):
            yield from _control(element["control"], spot, "control")
    if actions is not None and not isinstance(actions, list):
        yield f"{where}: actions is a list"
    for number, action in enumerate(actions if isinstance(actions, list) else (), 1):
        if not isinstance(action, dict):
            yield f"{where}: action {number} is not a list of keys: {', '.join(KEYS['action'])}"
            continue
        spot = f"{where}: {_action(action, number)}"
        yield from _keys(action, "action", spot)
        yield from _evidence(action.get("evidence"), spot, source)
        yield from _difference(action, spot)
        if _unbuilt(action):
            continue
        for key in ("click", "opens"):
            yield from _control(action.get(key), spot, key)
        if action.get("opens") and action["opens"] == view.get("screen"):
            yield f"{spot}: the view is already on {action['opens']}; name the control that becomes visible"


def _difference(item, where):
    if item.get("difference") is not None and not isinstance(item["difference"], str):
        yield f"{where}: difference is one sentence, in quotes"


def _action(action, number):
    return f"click on {action['click']}" if action.get("click") else f"action {number}"


def _unbuilt(action):
    """A click of the reference that the app does not have, and says so."""
    return not action.get("click") and not action.get("opens") and _filled(action.get("difference"))


def _views(data):
    for view in data["views"]:
        yield view["name"].strip(), view, view.get("actions") or []


def report(data):
    """The list for people: the table of elements, the differences apart and the notes."""
    rows = [("View", "Element", "Component", "Control")]
    differences, notes = [], []
    for name, view, actions in _views(data):
        for e in view["elements"]:
            rows.append((name, e["what"], e["component"], e.get("control") or "-"))
        differences += [f"{name}: {e['what']}: {e['difference'].strip()}" for e in view["elements"] if _filled(e.get("difference"))]
        differences += [f"{name}: {_action(a, i)}: {a['difference'].strip()}" for i, a in enumerate(actions, 1) if _filled(a.get("difference"))]
        if not actions and any(clickable(e["component"]) for e in view["elements"]):
            notes.append(f"note: {name}: it has things to click and no actions. List what each click opens in the reference")
    widths = [max(len(row[i]) for row in rows) for i in range(3)]
    lines = ["  ".join([*(cell.ljust(width) for cell, width in zip(row, widths)), row[3]]) for row in rows]
    lines += ["", f"Differences ({len(differences)}), to tell the user before building:", *("- " + d for d in differences)] if differences \
        else ["", "Differences: none"]
    return "\n".join([*lines, *notes, *_choices(data)])


def _choices(data):
    """When to use, and when not, each library component of the plan, to read once more before building."""
    usage, chosen = choose.read(), {}
    for name, view, _ in _views(data):
        for e in view["elements"]:
            found = library_name(e["component"])
            if found:
                chosen.setdefault(found, []).append(name)
    if not chosen:
        return []
    return ["", "Check each choice (core/powerapps-yaml/references/complex-ui.md):",
            *(f"- {name}: {usage[name].use}. Not when {usage[name].avoid}: {' or '.join(usage[name].instead)}" for name in chosen if name in usage)]


# ---------------------------------------------------------------- the built app
# __look(name, row) puts the control in view as a person would, scrolling only what scrolls, and says what is wrong with it.
# It leaves in __point where it can be pressed. A box that hides what is outside never scrolls, not even by code.
LOOK = r"""() => {
const {app} = window.preview, frame = document.getElementById('frame');
const AXES = [['left', 'right', 'width', 'clientWidth', 'scrollLeft', 'overflowX', 'clientLeft', 'wide'],
              ['top', 'bottom', 'height', 'clientHeight', 'scrollTop', 'overflowY', 'clientTop', 'high']];
const called = el => el.dataset.name || (el.closest('[data-name]') ? el.closest('[data-name]').dataset.name : 'the window');
const around = el => { const all = []; for (let a = el.parentElement; a; a = a === frame ? null : a.parentElement) all.push(a); return all; };
function place(el, where) {
  for (const a of around(el)) for (const [from, to, size, client, scroll, flow, edge] of AXES) {
    if (!/auto|scroll/.test(getComputedStyle(a)[flow])) { a[scroll] = 0; continue; }
    const box = a.getBoundingClientRect(), own = el.getBoundingClientRect(), start = own[from] - box[from] - a[edge], spare = a[client] - own[size];
    a[scroll] += where === 'start' || spare < 0 ? start : where === 'end' ? start - spare : start - spare / 2;
  }
  const own = el.getBoundingClientRect(), seen = {}, lost = [];
  for (const [from, to, size, client, scroll, flow, edge, word] of AXES) {
    let low = own[from], high = own[to], room = own[size], by = null;
    for (const a of around(el)) {
      const style = getComputedStyle(a)[flow];
      if (style === 'visible') continue;
      const box = a.getBoundingClientRect(), first = box[from] + a[edge], last = first + a[client];
      if (/auto|scroll/.test(style)) room = Math.min(room, a[client]);
      if (first > low + 2 || last < high - 2) by = /auto|scroll/.test(style) ? by : a;
      low = Math.max(low, first); high = Math.min(high, last);
    }
    seen[from] = low; seen[to] = high;
    if (high - low < room - 2) lost.push({seen: Math.max(0, Math.round(high - low)), size: Math.round(own[size]), word, by: by ? called(by) : 'the window'});
  }
  return {seen, lost};
}
const solid = el => { const m = getComputedStyle(el).backgroundColor.match(/[\d.]+/g); return m && (m.length < 4 || +m[3] > .98); };
function judge(el) {
  const own = el.getBoundingClientRect();
  if (own.width < 1 || own.height < 1) return 'it is hidden: it has no size or no picture';
  let best;
  for (const where of ['center', 'start', 'end']) { best = place(el, where); if (!best.lost.length) break; }
  const gone = best.lost.find(l => !l.seen);
  if (gone) return `it is outside ${gone.by}: nobody can see it`;
  if (best.lost.length) return 'it is cut: ' + best.lost.map(l => `${l.seen} of ${l.size} px ${l.word}, by ${l.by}`).join('; ');
  const {left, right, top, bottom} = best.seen, points = [];
  for (const x of [.5, .1, .9, .3, .7]) for (const y of [.5, .15, .85]) points.push([left + (right - left) * x, top + (bottom - top) * y]);
  let covers = null, free = 0;
  window.__point = null; window.__over = null;
  for (const [x, y] of points) {
    const pile = document.elementsFromPoint(x, y), first = pile[0];
    if (first && (first === el || el.contains(first))) window.__point = window.__point || [x, y]; else window.__over = window.__over || first;
    let over = null;
    for (const c of pile) {
      if (c === el || el.contains(c) || c.contains(el)) break;
      if (frame.contains(c) && solid(c) && el.compareDocumentPosition(c) & Node.DOCUMENT_POSITION_FOLLOWING) { over = c; break; }
    }
    if (over) covers = covers || over; else free++;
  }
  return free ? '' : `it is hidden behind ${called(covers)}`;
}
function find(name, row) {
  const drawn = [...frame.querySelectorAll('[data-name]')].filter(el => el.dataset.name === name);
  if (row === null) return drawn;
  // In a gallery the row is its own; in a gallery inside another, or outside one, it is the order on the screen.
  return drawn.every(el => el.around.length === 1) ? drawn.filter(el => el.around[0].index === row) : drawn.slice(row, row + 1);
}
window.__look = (name, row) => {
  window.__point = window.__over = window.__element = null;
  const node = app.nodes.get(name);
  if (!node) return `${name} is not in the app`;
  if (node.screen !== app.screen) return `${name} is on ${node.screen.name} and the app is on ${app.screen.name}`;
  const drawn = find(name, null).length, chosen = find(name, row);
  if (!drawn) return `${name} is hidden`;
  if (!chosen.length) return `${name} has no row ${row}: it is drawn ${drawn} time(s)`;
  let first = null;
  for (const el of chosen) {
    const problem = judge(el);
    if (!problem) { window.__element = el; return ''; }
    first = first || problem;
  }
  return `${name}: ${first}`;
};
window.__press = () => window.__element.disabled ? {problem: 'it is disabled'} : window.__point ? {point: window.__point} :
  {problem: `${window.__over ? called(window.__over) : 'something'} is over it and takes the click`};
}"""


class Session:
    """The preview in a browser, at the start of the app each time a view is opened."""

    def __init__(self, page, preview):
        self.page, self.errors = page, []
        page.on("pageerror", lambda e: self.errors.append(str(e).splitlines()[0]))
        page.set_default_timeout(10000)
        page.goto(Path(preview).resolve().as_uri())
        if not page.evaluate("!!(window.preview && preview.app && preview.page)"):
            raise InventoryError(f"{preview} is not a preview made by build/preview.py")
        page.evaluate(LOOK)

    def start(self, size):
        self.errors.clear()
        self.page.evaluate("document.getElementById('toasts').replaceChildren(); document.getElementById('restart').click()")
        self.page.evaluate(RESIZE, list(size))

    def look(self, control):
        name, _, row = control.partition(":")
        return self.page.evaluate("([name, row]) => __look(name, row)", [name, int(row) if row else None])

    def click(self, control):
        """What prevents the click, or nothing."""
        problem = self.look(control)
        if problem:
            return problem
        spot = self.page.evaluate("__press()")
        if "problem" in spot:
            return f"{control}: {spot['problem']}"
        self.page.mouse.click(*spot["point"])
        self.page.mouse.move(0, 0)
        return f"{control}: the preview failed: {self.errors[0]}" if self.errors else ""

    def screen(self):
        return self.page.evaluate("preview.app.screen.name")

    def open(self, view):
        self.start(tuple(view.get("size") or SIZE))
        for click in view.get("open") or []:
            problem = self.click(click)
            if problem:
                return f"it cannot be opened: {problem}"
        return "" if self.screen() == view["screen"] else f"its clicks end on {self.screen()}, not on {view['screen']}"

    def opens(self, action):
        """What is wrong with one click of a view that is already open, or nothing."""
        target = action["opens"]
        is_screen = self.page.evaluate("name => preview.app.screens.has(name)", target)
        if not is_screen and not self.page.evaluate("name => preview.app.nodes.has(name)", target.partition(":")[0]):
            return f"{target} is not in the app"
        if not is_screen and not self.look(target):
            return f"{target} was already visible before the click"
        problem = self.click(action["click"])
        if problem:
            return problem

        def wrong():
            if is_screen:
                return "" if self.screen() == target else f"the app is on {self.screen()}"
            return self.look(target)
        problem = wrong()
        for _ in range(8):       # an input answers a moment later
            if not problem:
                return ""
            self.page.wait_for_timeout(100)
            problem = wrong()
        return problem and f"it does not open {target}: {problem}"


def _built_with(preview, page):
    """A function that gives the library components (or "custom") a control and what it holds were built with; None when the
    app has no build record."""
    title = page.evaluate("preview.app.data.file || preview.app.data.title")
    preview = Path(preview).resolve()
    record = next((f for f in (preview.parent.parent / "output" / f"{title}.components.json", preview.with_name(f"{title}.components.json"))
                   if f.is_file()), None)
    if record is None:
        return None
    entries = json.loads(record.read_text(encoding="utf-8"))
    kids = page.evaluate("Object.fromEntries([...preview.app.nodes].map(([name, node]) => [name, node.children.map(kid => kid.name)]))")

    def inside(name):
        yield name
        for kid in kids.get(name, ()):
            yield from inside(kid)

    def built_with(name):
        found = (entries.get(n, {}) for n in inside(name))
        return list(dict.fromkeys(e.get("lib") or "custom" for e in found if e.get("lib") or e.get("custom")))
    return built_with


def _wrong_component(element, built_with):
    wanted = library_name(element["component"])
    if not wanted or built_with is None:
        return ""
    found = built_with(element["control"].partition(":")[0])
    family = {wanted, *(shadcn.variants.get(wanted, {}).values() if " " not in element["component"] else ())}
    if family & set(found):
        return ""
    return f"it is declared as {element['component']} and built with {', '.join(found) if found else 'nothing of the library'}"


def check(preview, data, browser_path=None):
    """(problems, notes) of the built app against the inventory."""
    if not Path(preview).is_file():
        raise InventoryError(f"{preview} does not exist: build the preview first with build/preview.py")
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        raise InventoryError("the check after building needs playwright: pip install playwright") from None
    problems, notes, missing, by_eye = [], [], 0, {}
    with sync_playwright() as p:
        browser = launch(p, browser_path)
        try:
            # One window for every view, with room for the bar of the preview: a window that changes makes the preview
            # draw itself again a moment later, at its own size.
            sizes = [view.get("size") or SIZE for view in data["views"]]
            room = {"width": max(800, *(w for w, _ in sizes)) + 120, "height": max(h for _, h in sizes) + 240}
            session = Session(browser.new_page(viewport=room, device_scale_factor=1), preview)
            built_with = _built_with(preview, session.page)
            if built_with is None:
                notes.append("note: the components were not compared: there is no .components.json of this app")
            for name, view, actions in _views(data):
                if not session.page.evaluate("name => preview.app.screens.has(name)", view["screen"]):
                    screens = session.page.evaluate("[...preview.app.screens.keys()].join(', ')")
                    problems.append(f"{name}: {view['screen']} is not in the app. Its screens: {screens}")
                    continue
                problem = session.open(view)
                if problem:
                    problems.append(f"{name}: {problem}. Its {len(view['elements'])} element(s) and {len(actions)} action(s) were not checked")
                    continue
                for element in view["elements"]:
                    where, control = f"{name}: {element['what']}", element.get("control")
                    if not control:
                        missing += 1
                        if not _filled(element.get("difference")):
                            problems.append(f"{where}: it has no control, and no difference says that it is not built")
                        continue
                    problem = session.look(control) or _wrong_component(element, built_with)
                    if problem:
                        problems.append(f"{where}: {problem}")
                    elif not library_name(element["component"]) and adapter_name(element["component"]):
                        by_eye.setdefault(name, []).append(f"{control} ({element['component']})")
                for number, action in enumerate(actions, 1):
                    if _unbuilt(action):
                        missing += 1
                        continue
                    problem = session.open(view) or session.opens(action)
                    if problem:
                        problems.append(f"{name}: {_action(action, number)}: {problem}")
        except Error as problem:
            raise InventoryError(f"the browser stopped: {str(problem).splitlines()[0]}") from None
        finally:
            browser.close()
    if missing:
        notes.append(f"note: {missing} thing(s) of the reference have no control to check, most of them not built; --plan lists their differences")
    if by_eye and built_with:
        notes.append(f"note: {sum(map(len, by_eye.values()))} element(s) are declared as an app_kit adapter, which the build does not record. "
                     "Nothing checked their component; compare them with the reference by eye:")
        notes += [f"- {name}: {', '.join(elements)}" for name, elements in by_eye.items()]
    return problems, notes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", action="store_true", help="check only the inventory, before building")
    parser.add_argument("files", nargs="+", type=Path, metavar="file", help="[design/preview.html] docs/inventory.yaml")
    parser.add_argument("--browser", help="Chromium executable when none is found")
    args = parser.parse_args(argv)
    if len(args.files) != (1 if args.plan else 2):
        parser.error("give --plan <inventory.yaml>, or <preview.html> <inventory.yaml>")
    path, notes = args.files[-1], []
    try:
        data = load(path)
        problems = list(problems_of(data, _base(path)))
        if not problems and args.plan:
            print(report(data))
        elif not problems:
            problems, notes = check(args.files[0], data, args.browser)
    except InventoryError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 1
    for line in [*problems, *notes]:
        print(line)
    if not problems:
        print(f"{len(data['views'])} view(s), {sum(len(v['elements']) for v in data['views'])} element(s), "
              f"{sum(len(v.get('actions') or []) for v in data['views'])} action(s)")
    print(f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
