"""Assemble trusted, project-owned HTML fragments into the offline Power Apps viewer."""
from dataclasses import dataclass
from html import escape
from pathlib import Path
import re
from string import Template
from typing import Tuple

VIEWER = Path(__file__).resolve().parents[1] / "assets" / "viewer.html"


@dataclass(frozen=True)
class Screen:
    name: str
    html: str
    roles: Tuple[str, ...] = ()


def project_dir(root, slug):
    """Resolve a project without creating empty folders or following external links."""
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError("Use a lowercase project slug, e.g. room-booking")
    project = Path(root).resolve() / "screens" / slug
    if project.resolve() != project:
        raise ValueError("Project must be inside the workspace screens directory")
    return project


def build_mock(project, stage, screens, *, title, css="", roles=(), selected=None, script=""):
    """Write one stage. Use plain text for labels and trusted source for HTML/CSS/JS."""
    project = Path(project).absolute()
    if project != project_dir(project.parent.parent, project.name):
        raise ValueError("Expected <workspace>/screens/<slug>")
    screens = list(screens)
    roles = tuple(roles)
    names = [s.name for s in screens]
    if not screens or len(set(names)) != len(names) or any(
        not s.name.strip() or not s.html.strip() for s in screens
    ):
        raise ValueError("Provide distinct screen names and nonempty HTML")
    if len(set(roles)) != len(roles) or any(
        not r or r != r.strip() or "," in r for r in roles
    ):
        raise ValueError("Use distinct, nonempty roles without commas")
    if stage == "compare":
        if len(screens) != 2 or roles or script or selected is not None:
            raise ValueError("Comparison requires two static variants only")
        filename = "variations.html"
    elif stage == "proposal":
        if selected not in ("A", "B"):
            raise ValueError("Record the selected variant (A or B) before building")
        filename = "proposal.html"
    else:
        raise ValueError("Expected compare or proposal")
    if any(set(s.roles) - set(roles) for s in screens):
        raise ValueError("Unknown screen role")
    if any(not any(not s.roles or r in s.roles for s in screens) for r in roles):
        raise ValueError("Each role needs a visible screen")

    def role_attr(values):
        return f' data-roles="{escape(",".join(values))}"' if values else ""

    articles = []
    for i, screen in enumerate(screens):
        label = "AB"[i] + " · " + screen.name if stage == "compare" else screen.name
        articles.append(f'<article data-name="{escape(label)}"{role_attr(screen.roles)}>'
                        f'<div class="mock-root">{screen.html}</div></article>')
    page = Template(VIEWER.read_text(encoding="utf-8")).substitute(
        title=escape(title), css=css, stage=stage, roles=role_attr(roles),
        selection=f' data-selected="{selected}"' if selected else "",
        screens="\n".join(articles), script=script,
    )
    path = project / "design" / filename
    if path.resolve() != path:
        raise ValueError("Write only to the project's design directory")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
    return path
