"""HTML preview of a built app: one file that runs the same .pa.yaml, Formulas and OnStart that go to Studio.

    python3 build/preview.py output/MyApp.pa.yaml [--out <file>] [--lang es]

There is no second version of the app to write or keep: buttons, forms, filters, roles and themes work because their own
Power Fx runs (preview.js), and every size comes from the same formulas. What the preview cannot reproduce is counted in
its bar. It shows the design and the flow for approval; it does not prove that Studio accepts the app.
"""
import argparse
import base64
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("preview.py needs PyYAML: pip install pyyaml")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import project_tree  # noqa: E402

WORDS = {
    "es": dict(phone="Teléfono", tablet="Tablet", desktop="Escritorio", role="Rol", restart="Reiniciar",
               opens="Abriría", copied="Texto copiado", missing="sin reproducir",
               note="Vista previa generada de la misma app. La apariencia final la define Power Apps Studio."),
    "en": dict(phone="Phone", tablet="Tablet", desktop="Desktop", role="Role", restart="Restart",
               opens="It would open", copied="Text copied", missing="not reproduced",
               note="Preview generated from the app itself. Power Apps Studio has the last word on how it looks."),
}
STYLE = """
*{box-sizing:border-box}html,body{height:100%;margin:0}
body{display:flex;flex-direction:column;font:14px/1.4 "Segoe UI",system-ui,sans-serif;background:#E7E9ED;color:#1F2937}
#bar{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;padding:8px 16px;background:#fff;border-bottom:1px solid #D5D9E0}
#bar h1{font-size:14px;margin:0}#bar p{margin:0;color:#4B5563;font-size:12px;flex:1;min-width:200px}
#bar button,#bar select{font:inherit;height:32px;padding:0 12px;border:1px solid #C3C9D3;border-radius:6px;background:#fff;color:inherit;cursor:pointer}
#bar button[aria-pressed=true]{background:#1F2937;color:#fff;border-color:#1F2937}
#bar :focus-visible{outline:2px solid #2563EB;outline-offset:1px}#bar .group{display:flex;gap:4px}
#bar details{position:relative}#bar summary{cursor:pointer;color:#92400E}
#bar ul{position:absolute;right:0;z-index:9;margin:4px 0;padding:12px 12px 12px 28px;width:min(520px,80vw);max-height:50vh;overflow:auto;background:#fff;border:1px solid #C3C9D3;border-radius:6px;font-size:12px}
#stage{flex:1;min-height:0;overflow:auto;display:grid;place-items:center;padding:16px}
#holder{overflow:hidden;box-shadow:0 1px 3px #0003,0 8px 24px #0001;background:#fff}
#frame{position:relative;overflow:hidden;transform-origin:0 0}
#frame *{position:absolute;margin:0}#frame span{position:static}
#frame input,#frame textarea,#frame select{outline-offset:0;resize:none}
.press{display:flex;align-items:center;cursor:pointer;white-space:nowrap;overflow:hidden;line-height:1.3;background:var(--fill);color:var(--ink);border-style:solid;border-color:var(--edge)}
.press:hover:enabled{background:var(--fill-hover);color:var(--ink-hover);border-color:var(--edge-hover)}
.press:active:enabled{background:var(--fill-press)}.press:disabled{cursor:default}
.press:focus-visible,.toggle:focus-visible{outline:2px solid #2563EB;outline-offset:-2px}
.toggle{border:0;cursor:pointer;min-width:36px}
.toggle::after{content:"";position:absolute;top:50%;left:4px;width:16px;height:16px;margin-top:-8px;border-radius:50%;background:var(--handle)}
.toggle[aria-checked=true]::after{left:auto;right:4px}
#toasts{position:fixed;top:64px;left:50%;transform:translateX(-50%);display:grid;gap:8px;z-index:20}
.toast{padding:10px 16px;border-radius:6px;background:#1F2937;color:#fff;max-width:80vw;overflow-wrap:anywhere}
.toast.Success{background:#166534}.toast.Error{background:#991B1B}.toast.Warning{background:#92400E}
[hidden]{display:none!important}
"""


def _node(item):
    (name, body), = item.items()
    return dict(name=name, type=str(body["Control"]).split("@")[0], variant=body.get("Variant"),
                props={key: str(value) for key, value in (body.get("Properties") or {}).items()},
                children=[_node(kid) for kid in body.get("Children") or []])


def read_app(path):
    """The app as preview.js takes it: the YAML and the two start-up files beside it."""
    path = Path(path)
    if not path.name.endswith(".pa.yaml") or path.name == ".pa.yaml":
        raise ValueError(f"{path.name} is not a <App>.pa.yaml file")
    screens = (yaml.load(path.read_text(encoding="utf-8"), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)) or {}).get("Screens")
    if not screens:
        raise ValueError(f"{path.name} has no Screens: block; a preview needs a whole app")
    base = path.name[:-len(".pa.yaml")]

    def beside(kind):
        file = path.with_name(f"{base}.{kind}.txt")
        return file.read_text(encoding="utf-8") if file.is_file() else ""
    formulas, start = beside("Formulas"), beside("OnStart")
    code = re.sub(r'"(?:[^"]|"")*"|//[^\n]*', "", formulas + "\n" + start)
    return dict(title=base, file=base, local=";;" in code, formulas=formulas, start=start, screens=[
        dict(name=name, props={key: str(value) for key, value in (body.get("Properties") or {}).items()},
             children=[_node(kid) for kid in body.get("Children") or []]) for name, body in screens.items()])


def page(app, *, title=None, roles=None, lang="es"):
    """The HTML text. roles: {stored key: label} for the role selector; without it, the ones of the sample people."""
    w = WORDS[lang]
    data = json.dumps({**app, "title": title or app["title"], "lang": lang, "roles": roles, "words": w}, ensure_ascii=False)
    devices = "".join(f'<button type="button" data-device="{key}">{w[key]}</button>' for key in ("phone", "tablet", "desktop"))
    name = html.escape(title or app["title"])
    script = (HERE / "preview.js").read_text(encoding="utf-8")
    # The page runs its own script and nothing else: a text of the app cannot bring code or call another site.
    known = base64.b64encode(hashlib.sha256(script.encode("utf-8")).digest()).decode()
    policy = f"default-src 'none'; img-src data: https:; style-src 'unsafe-inline'; script-src 'sha256-{known}'; base-uri 'none'; form-action 'none'"
    return f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{policy}">
<title>{name}</title><style>{STYLE}</style></head>
<body><header id="bar"><h1>{name}</h1><p>{w['note']}</p><div class="group">{devices}</div>
<label hidden>{w['role']} <select id="role"></select></label><button type="button" id="restart">{w['restart']}</button>
<details id="issues" hidden><summary><span id="issues-count"></span> {w['missing']}</summary><ul id="issues-list"></ul></details></header>
<main id="stage"><div id="holder"><div id="frame"></div></div></main><div id="toasts" role="status"></div>
<script type="application/json" id="app">{data.replace('<', chr(92) + 'u003c')}</script>
<script>{script}</script></body></html>
"""


def write(path, out, **options):
    out = Path(out)
    project_tree.check_write(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    project_tree.write_text(out, page(read_app(path), **options))
    return out


def check(path, widths=(390, 820, 1366)):
    """Run the app without a browser: {"problems": [[control.property, message]], "cut": [[gallery, {box, over, width}]]}.
    None without Node, or when the app cannot run at all."""
    node = shutil.which("node")
    if not node:
        return None
    try:
        done = subprocess.run([node, str(HERE / "run_check.js")], input=json.dumps(dict(app=read_app(path), widths=widths), default=str),
                              capture_output=True, text=True, encoding="utf-8", timeout=120)
        return json.loads(done.stdout) if done.returncode == 0 else None
    except (OSError, ValueError, yaml.YAMLError, subprocess.TimeoutExpired):
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("app", type=Path, help="the .pa.yaml of a whole app, with its .Formulas.txt and .OnStart.txt")
    parser.add_argument("--out", type=Path, help="default: design/preview.html of its app in screens/, or <App>.preview.html beside it")
    parser.add_argument("--lang", choices=WORDS, default="es")
    args = parser.parse_args(argv)
    out, project = args.out, project_tree.project_dir(args.app)
    if out is None and project is None:
        out = args.app.with_name(args.app.name[:-len(".pa.yaml")] + ".preview.html")
    elif out is None and args.app.resolve().parent.name == "output":
        out = project / "design/preview.html"
    elif out is None:
        print("design/preview.html is the preview of the app in output/. For another file give --out, outside the project",
              file=sys.stderr)
        return 1
    try:
        print(write(args.app, out, lang=args.lang))
    except (OSError, ValueError) as problem:
        print(problem, file=sys.stderr)
        return 1
    if project and not (project / project_tree.INVENTORY).is_file():
        print(f"note: {project.name} has no {project_tree.INVENTORY}: nothing checks that the preview has everything its "
              "reference shows (scripts/check_inventory.py)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
