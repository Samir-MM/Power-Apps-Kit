"""The folder of an app: the only definition of what goes where in screens/, for people, builders and the validator.

    python3 build/project_tree.py new "Order Desk" [--root <workspace>] [--source spec|python]
    python3 build/project_tree.py check screens/order-desk     one app; screens/ checks them all
    python3 build/project_tree.py tree                         prints the tree

The builders call check_write before writing and seal after it; validate.py calls check_file. Only paths under a
screens/ folder are controlled, and screens/_archive/ (any name that starts with _) is free.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

SCREENS = "screens"
SPEC, SCRIPT = "src/app.spec.yaml", "src/build_app.py"
INVENTORY = "docs/inventory.yaml"
SOURCES = {"spec": SPEC, "python": SCRIPT}
APP_FILES = (".pa.yaml", ".Formulas.txt", ".OnStart.txt", ".components.json")
SEAL = ".build.json"     # beside the generated files: their hashes, so a manual edit is noticed
IMAGES = (".png", ".jpg", ".jpeg", ".gif", ".webp")
IMAGE_FOLDERS = ("assets/", "validation/screenshots/")

# (path, what it holds). <App>.* is one app with the endings of APP_FILES; /** is anything below.
TREE = (
    ("README.md", "what it is, its state and the next step (required)"),
    (SPEC, "the original: exactly one of these two"),
    (SCRIPT, "the original of an app no spec can describe"),
    ("src/app/**", "its modules and custom screens"),
    ("src/build_mock.py", "only when there is a variations.html"),
    ("src/mock/**", "styles and pieces of variations.html"),
    ("src/design-system.json", "tokens shared by both generators"),
    ("src/sample-data.json", "sample records"),
    ("assets/**", "logos, images, references"),
    ("design/variations.html", "optional: options A and B"),
    ("design/preview.html", "the whole app, to approve (generated)"),
    ("output/<App>.*", "what is pasted in Studio (generated)"),
    ("output/sharepoint/<App>.*", "the same app over SharePoint (generated)"),
    ("docs/**", "requirements, decisions, data, SharePoint"),
    (INVENTORY, "what the reference shows and what each click opens"),
    ("validation/report.md", "checks and Studio feedback"),
    ("validation/tests/**", "scripts and their logs"),
    ("validation/screenshots/**", "the only place for captures"),
)
AREAS = tuple(dict.fromkeys(path.split("/")[0] for path, _ in TREE if "/" in path))
WRITTEN = ("design", "output", "docs/sharepoint", "docs/connect-sharepoint.md")      # what a spec writes
OWN_FOLDERS = {*AREAS, "sharepoint", "screenshots"}       # the folders it creates, also beside a spec outside screens/
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def _pattern(path):
    text = re.escape(path).replace(re.escape("/**"), "/.+")
    return text.replace(re.escape("<App>.*"), "[^/.]+(?:" + "|".join(map(re.escape, APP_FILES)) + ")")


ALLOWED = re.compile("|".join(f"(?:{_pattern(path)})" for path, _ in TREE))


class TreeError(ValueError):
    """A path outside the tree. Nothing was written."""


def _is_screens(folder):
    """Also Screens/ on a disk that ignores case, where it is the same folder."""
    if folder.name == SCREENS:
        return True
    try:
        return folder.name.lower() == SCREENS and folder.samefile(folder.with_name(SCREENS))
    except OSError:
        return False


def locate(path):
    """(screens folder, parts below it), or None for a path that is not controlled. A link is followed."""
    return _locate(os.path.abspath(path)) or _locate(os.path.realpath(path))


def _locate(path):
    parts = Path(path).parts
    found = [i for i in range(1, len(parts) - 1) if _is_screens(Path(*parts[:i + 1]))]
    # A screens folder inside an app (src/app/screens) or inside source code (src/screens) is not the workspace's.
    outer = [i for i in found if parts[i - 1] != "src"
             and not any(j < i and parts[j + 2] in AREAS for j in found if j + 2 < len(parts))]
    if not outer:
        return None
    inside = parts[outer[-1] + 1:]
    return None if inside[0].startswith((".", "_")) else (Path(*parts[:outer[-1] + 1]), inside)


def project_dir(path):
    """The folder of the app a file belongs to, or None."""
    place = locate(path)
    return place[0] / place[1][0] if place and len(place[1]) > 1 else None


def spec_root(spec):
    """The folder a spec writes to and reads its files from: its app in screens/, or the folder it is in."""
    return project_dir(spec) or Path(spec).resolve().parent


def _home(name):
    """Where a file of this kind belongs."""
    low = name.lower()
    if low.endswith(tuple(end.lower() for end in APP_FILES)):
        return "output/ (generated)"
    if low.endswith((".app.yaml", ".spec.yaml")):
        return SPEC
    if low.endswith(IMAGES):
        return "validation/screenshots/, or assets/ if the app uses it"
    if low.endswith((".svg", ".ico", ".pdf")):
        return "assets/"
    if low.endswith((".py", ".js", ".cjs", ".mjs", ".css", ".json")):
        return "src/app/, src/mock/ or validation/tests/"
    if low.endswith((".log", ".txt")):
        return "validation/tests/"
    return "docs/"


def _allowed(inside):
    """inside: the path below the app folder, with /."""
    if not ALLOWED.fullmatch(inside):
        return False
    return not inside.lower().endswith(IMAGES) or inside.startswith(IMAGE_FOLDERS)


def check_write(path):
    """Raises TreeError when a builder is about to write outside the tree. Call it before creating any folder."""
    check_links(path)
    place = locate(path)
    if place is None:
        return
    screens, inside = place
    name = inside[-1]
    if len(inside) == 1:
        raise TreeError(f"{name} would be loose in {screens}. Write it to {SCREENS}/<app>/{_home(name)}; "
                        "project_tree.py new <app> creates the folder")
    if not SLUG.fullmatch(inside[0]):
        raise TreeError(f"'{inside[0]}' is not an app folder name: use lowercase words joined with hyphens, like order-desk")
    below = "/".join(inside[1:])
    if not _allowed(below):
        raise TreeError(f"{SCREENS}/{inside[0]}/{below} is outside the tree of an app: it goes in {_home(name)}")


def _is_link(path):
    return path.is_symlink() or getattr(path, "is_junction", bool)()


def check_links(path):
    """Raises TreeError when the kit is about to write through a link: a project that came from someone else could send
    the file anywhere on the disk. Links above the folder of the app are the user's own and are followed."""
    path = Path(os.path.abspath(path))
    project = project_dir(path)
    below = [path]
    for folder in path.parents:
        if folder == project or project not in folder.parents and folder.name not in OWN_FOLDERS:
            break
        below.append(folder)
    link = next((p for p in below if _is_link(p)), None)
    if link:
        raise TreeError(f"{link} is a link to {os.path.realpath(link)}: the kit does not write through links. "
                        "Replace it with a normal file or folder")


def write_text(path, text, encoding="utf-8", newline=None):
    """The only way the kit writes a text file of a project: never through a link."""
    check_links(path)
    with open(path, "w", encoding=encoding, newline=newline) as file:
        file.write(text)


def check_project_links(root):
    """check_links for everything the kit may write in the folder of an app, before writing anything."""
    for area in WRITTEN:
        check_links(Path(root) / area)
        for folder, folders, names in os.walk(Path(root) / area):
            for name in [*folders, *names]:
                check_links(Path(folder) / name)


def _hash(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _stem(name):
    return next((name[:-len(end)] for end in APP_FILES if name.endswith(end)), None)


def _seals(folder):
    try:
        found = json.loads((folder / SEAL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def seal(path):
    """Records the generated files of an app as they are now. A generator that changes them afterwards calls it again."""
    path = Path(path)
    place, stem = locate(path), _stem(path.name)
    if place is None or place[1][1:2] != ("output",) or stem is None:
        return
    files = [path.with_name(stem + end) for end in APP_FILES]
    write_text(path.parent / SEAL, json.dumps({f.name: _hash(f) for f in files if f.is_file()}, indent=1) + "\n")


def _files(project):
    """Every file of the project as a path with /, without what tools leave behind."""
    for folder, folders, names in os.walk(project):
        folders[:] = sorted(f for f in folders if not f.startswith(".") and f != "__pycache__")
        for name in sorted(names):
            if not name.startswith(".") and not name.endswith(".pyc") and name != "Thumbs.db":
                yield (Path(folder) / name).relative_to(project).as_posix()


def check_project(project):
    """What is wrong with the folder of an app, one message each."""
    project = Path(project)
    if not SLUG.fullmatch(project.name):
        yield f"'{project.name}' is not an app folder name: use lowercase words joined with hyphens, like order-desk"
    files = list(_files(project))
    if "README.md" not in files:
        yield "README.md is missing: say what the app is, its state and the next step"
    sources = [s for s in SOURCES.values() if s in files]
    if not sources:
        yield f"the original is missing: {SPEC} or {SCRIPT}"
    if len(sources) > 1:
        yield f"two originals, {SPEC} and {SCRIPT}: keep one and move the other to {SCREENS}/_archive/"

    stray = {}
    for file in files:
        if not _allowed(file):
            folder, _, name = file.rpartition("/")
            stray.setdefault((folder, _home(name)), []).append(name)
    for (folder, home), names in stray.items():
        what = f"{folder}/" if folder else ""
        shown = ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "")
        yield f"outside the tree: {what}{shown}. Goes in {home}"
    for folder in sorted(p.name for p in project.iterdir() if p.is_dir()):
        if folder not in AREAS and not folder.startswith(".") and folder != "__pycache__" and not any(
                f.startswith(folder + "/") for f in files):
            yield f"outside the tree: {folder}/ is empty and not part of it"

    made = [f for f in files if f.startswith("output/") and _allowed(f)]
    apps = sorted({_stem(f.rpartition("/")[2]) for f in made})
    if len(apps) > 1:
        yield f"output/ holds {len(apps)} apps ({', '.join(apps)}): one app per folder, and delete the files of an old name"
    for folder in ("output", "output/sharepoint"):
        names = {f.rpartition("/")[2] for f in made if f.rpartition("/")[0] == folder}
        seals = _seals(project / folder)
        for name in sorted(names | set(seals)):
            if name not in names:
                yield f"{folder}/{name} was generated and is missing: build again"
            elif name not in seals:
                yield f"{folder}/{name} has no build record: build again from src/"
            elif seals[name] != _hash(project / folder / name):
                yield f"{folder}/{name} was edited by hand: make the change in src/ and build again"


def check_loose(screens):
    """What lies in screens/ outside every app."""
    screens = Path(screens)
    if not screens.is_dir():
        return
    loose = sorted(p.name for p in screens.iterdir() if p.is_file() and not p.name.startswith((".", "_")))
    if loose:
        yield (f"loose in {screens.name}/: {', '.join(loose[:5])}" + (f" and {len(loose) - 5} more" if len(loose) > 5 else "")
               + f". Move them to the folder of their app or to {SCREENS}/_archive/")


def check_file(path):
    """Findings for the project a YAML belongs to, or None when it is not in screens/ or does not exist."""
    place = locate(path)
    if place is None or not Path(path).is_file():
        return None
    findings = list(check_loose(place[0]))
    project = project_dir(path)
    return findings + (list(check_project(project)) if project else [])


README = """# {name}

- **Objetivo:** pendiente.
- **Original:** `{source}`. Lo único que se edita; `output/` y `design/preview.html` se generan.
- **Estado:** en definición.
- **Próximo paso:** confirmar el resumen de la app.
- **Studio:** sin probar.
"""


def new(name, root=".", source="spec"):
    """Creates the folder of an app with its README. Returns the folder."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    slug = "-".join(re.findall(r"[a-z0-9]+", plain))
    if not slug:
        raise TreeError(f"'{name}' gives no folder name: use letters or numbers")
    place = locate(Path(root) / "README.md")     # called from screens/ or from inside an app
    project = (place[0] if place else Path(root).resolve() / SCREENS) / slug
    if project_dir(project / "README.md") is None:
        raise TreeError(f"{project} would not be checked: a {SCREENS} folder inside src/ is taken for source code. "
                        "Use another --root")
    if project.exists():
        raise TreeError(f"{project} already exists: read its README.md and continue there")
    (project / "src").mkdir(parents=True)
    write_text(project / "README.md", README.format(name=name.strip(), source=SOURCES[source]))
    return project


def tree():
    """The tree as text. references/project-structure.md shows this same text; a test compares them."""
    lines, open_folders = [(f"{SCREENS}/<app>/", "")], []
    for path, what in TREE:
        *folders, name = path.removesuffix("/**").split("/")
        for depth, folder in enumerate(folders):
            if open_folders[:depth + 1] != folders[:depth + 1]:
                open_folders = folders[:depth + 1]
                lines.append(("  " * (depth + 1) + folder + "/", ""))
        open_folders = folders
        if path.endswith("/**"):
            open_folders = [*folders, name]
        lines.append(("  " * (len(folders) + 1) + name + ("/" if path.endswith("/**") else ""), what))
    width = max(len(left) for left, _ in lines) + 2
    return "\n".join((left.ljust(width) + right).rstrip() for left, right in lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("new", help="create the folder of an app")
    make.add_argument("name", help="the name of the app, as people read it")
    make.add_argument("--root", type=Path, default=Path("."), help="workspace that holds screens/ (default: this folder)")
    make.add_argument("--source", choices=SOURCES, default="spec", help="what the app is built from")
    look = commands.add_parser("check", help="check the folder of an app, or all of them")
    look.add_argument("path", type=Path, help=f"{SCREENS}/<app>, or {SCREENS}")
    commands.add_parser("tree", help="print the tree")
    args = parser.parse_args(argv)
    if args.command == "tree":
        print(tree())
        return 0
    if args.command == "new":
        try:
            project = new(args.name, args.root, args.source)
        except TreeError as problem:
            print(problem, file=sys.stderr)
            return 1
        print(f"{project}\nWrite the original in {SOURCES[args.source]}")
        return 0
    path = args.path.resolve()
    if not path.is_dir():
        print(f"{args.path} is not a folder", file=sys.stderr)
        return 2
    place = locate(path / "README.md")
    if place and len(place[1]) > 1:
        path = place[0] / place[1][0]      # any folder of an app stands for the app
    everything = _is_screens(path)
    projects = [p for p in sorted(path.iterdir()) if p.is_dir() and not p.name.startswith((".", "_"))] if everything else [path]
    count = 0
    for message in check_loose(path) if everything else ():
        count += 1
        print(message)
    for project in projects:
        for message in check_project(project):
            count += 1
            print(f"{project.name}: {message}")
    print(f"{len(projects)} app(s), {count} problem(s)")
    return 1 if count else 0


if __name__ == "__main__":
    sys.exit(main())
