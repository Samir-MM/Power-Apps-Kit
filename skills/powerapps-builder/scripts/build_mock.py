"""Assemble two layouts of one screen into design/variations.html, to choose between A and B before building the app."""
from dataclasses import dataclass
from html import escape
from pathlib import Path
import sys
from string import Template

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "core/powerapps-yaml/build"))
import project_tree  # noqa: E402

VIEWER = SKILL / "assets" / "viewer.html"


@dataclass(frozen=True)
class Screen:
    name: str
    html: str


def project_dir(root, slug):
    """Resolve a project without creating empty folders or following external links."""
    if not project_tree.SLUG.fullmatch(slug):
        raise ValueError("Use a lowercase project slug, e.g. room-booking")
    project = Path(root).resolve() / "screens" / slug
    if project.resolve() != project:
        raise ValueError("Project must be inside the workspace screens directory")
    return project


def build_mock(project, stage, screens, *, title, css="", **removed):
    """Write the comparison (stage "compare"). Use plain text for labels and trusted source for HTML and CSS."""
    if stage == "proposal":
        raise ValueError("There is no proposal stage: build the app and approve design/preview.html, made from its YAML")
    if stage != "compare" or removed:
        raise ValueError("Expected the stage 'compare' with a title and css")
    project = Path(project).absolute()
    if project != project_dir(project.parent.parent, project.name):
        raise ValueError("Expected <workspace>/screens/<slug>")
    screens = list(screens)
    if len({s.name for s in screens}) != 2 or len(screens) != 2 or any(not s.name.strip() or not s.html.strip() for s in screens):
        raise ValueError("Comparison requires two variants with distinct names and nonempty HTML")
    articles = [f'<article data-name="{label} · {escape(screen.name)}"><div class="mock-root">{screen.html}</div></article>'
                for label, screen in zip("AB", screens)]
    page = Template(VIEWER.read_text(encoding="utf-8")).substitute(title=escape(title), css=css, screens="\n".join(articles))
    path = project / "design/variations.html"
    if path.resolve() != path:
        raise ValueError("Write only to the project's design directory")
    project_tree.check_write(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
    return path
