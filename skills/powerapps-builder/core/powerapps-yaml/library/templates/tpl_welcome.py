"""Welcome template: one entry screen, two real layouts. It greets, says the role and has one button that starts the app.
It never holds the navigation: the destinations live inside, in the bar of every screen (tpl_base.navigation).

    split      a visual panel beside the sign-in block (stacked under 900 px)
    centered   the brand over one centered card
"""

import pa_build as pb
import tpl_base as base
from app_kit import (H, P, T, V, avatar, badge, button, card_props, child, fit, fit_expr, icon,
                     icon_button, hero_copy, lucide_icon, release_history, rule, spacer, theme_choice)
from tpl_base import clip, role_label, set_props, stretch

ICONS = {
    "WelcomeWait": (lucide_icon("loader-circle"), "Muted"),
    "WelcomeError": (lucide_icon("triangle-exclamation-point"), "Danger"),
    "WelcomeLock": (lucide_icon("lock-keyhole"), "Ink"),
}

WIDE = "App.Width >= 900"
PHONE = "App.Width < 640"
NEWS_END = 64          # px from the top to the end of the release notes button, with its gap
NO_ACCESS = "varLoaded && !hasAccess"

# {name} is the first name of the signed-in person. A pair is (title, explanation).
TEXTS = {
    "toasts": base.TEXTS["toasts"],
    "close_toast": base.TEXTS["close_toast"],
    "greeting": "Hola, {name}",
    "role": "Rol",
    "waiting": ("Cargando tus datos", "Un momento, estamos comprobando tu acceso."),
    "failed": ("No se pudieron cargar los datos", "Cierra la aplicación y vuelve a abrirla para intentarlo otra vez."),
    "idle": ("La aplicación no se ha iniciado", "En Studio, ejecuta App.OnStart para cargar los datos."),
    "denied": ("Tu cuenta no tiene acceso", "Pide a un administrador que active tu cuenta y te asigne un rol."),
    "request": "Pedir acceso",
    "exit": "Cerrar la app",
    "start": "Ir a la aplicación",
    "light": "Claro",
    "dark": "Oscuro",
    "close": "Cerrar",
    "news": "Novedades",
    "news_title": "Historial de cambios",
    "news_version": "Versión ",
    "news_language": "es-ES",
}
# The release notes write their own texts (app_kit.release_history).
NEWS_LITERALS = {"news": "Novedades", "news_title": "Historial de cambios", "news_version": "Versión ",
                 "news_language": "es-ES", "close": "Cerrar"}


# ---------------------------------------------------------------- shared pieces

def _mode_choice(texts, align):
    """Light or Dark."""
    choice = theme_choice("Mode", (texts["light"], texts["dark"]))
    choice["props"].update(pb.radius("varTheme.Radius.L"))
    return child(choice, 0, align, w=208)


def _greeting(name, text, size, align="Left"):
    first = "First(Split(Trim(varMe.FullName), \" \")).Value"
    n = T(name, "=" + base.fx_text(text, name=first), "Title", align=align)
    return set_props(n, Size=size, Height=round(size * 1.5))


def _identity_text(name, source, style, align="Left"):
    """One line of the signed-in identity, shortened to its own width."""
    return clip(T(name, "=" + source, style, align=align), source, 7)


def _status(texts, request_access, align="Left"):
    """Why the person cannot continue yet: loading, failed, not started or no access. Hidden once access is granted."""
    mark = icon("imgStatus", "WelcomeWait", 20)
    mark["props"]["Image"] = ("=If(varLoadFailed, varIcons.WelcomeError, varLoaded, varIcons.WelcomeLock, "
                              "varIcons.WelcomeWait)")
    title = P("lblStatusTitle", "=" + base.start_state(texts, 0), "Label", align=align)
    body = P("lblStatusBody", "=" + base.start_state(texts, 1), "Secondary", align=align)
    actions = []
    if request_access:
        ask = button("btnStatusAsk", texts["request"], request_access, "primary",
                     base.button_width(texts["request"], 128, False))
        actions.append(child(set_props(ask, Visible=NO_ACCESS)))
    actions.append(child(button("btnStatusExit", texts["exit"], "Exit()", "outline",
                                base.button_width(texts["exit"], 128, False))))
    row = H("conStatusActions", actions, 8, h=40, pad=(2, 2, 2, 2), justify="Center" if align == "Center" else "Start")
    row["props"]["Visible"] = f"=varLoadFailed || ({NO_ACCESS})"
    mark = child(mark, 0, align if align == "Center" else "Start", w=20, h=20)
    box = V("conStatus", [mark, title, body, child(row, 0, "Stretch")], 8, pad=(16, 16, 16, 16))
    card_props(box, fill="varTheme.Color.Soft", border=None, r="varTheme.Radius.M")
    box["props"]["Visible"] = "=!hasAccess"
    return stretch(fit(box))


def _start(start, texts, align):
    """The one way in. Where to go once inside belongs to the navigation of the app."""
    go = icon_button("Start", "ArrowWhite", texts["start"], start, "primary", 400, 44, 14, 18, right=True)
    set_props(go, Visible="hasAccess")
    return stretch(go) if align == "Left" else child(go, 0, "Center", w="Min(320, Parent.Width)")


def _news(versions, texts):
    """Release notes in the top right corner."""
    nodes = base.kit_texts(list(release_history(versions)), texts, NEWS_LITERALS)
    date = '"[$-{}]d mmm yyyy"'.format
    for node in (n for root in nodes for n in base.walk(root)):
        if node["name"].startswith("lblReleaseDate"):
            node["props"]["Text"] = node["props"]["Text"].replace(date("es-ES"), date(texts["news_language"]))
        elif node["name"].startswith("conReleaseKind"):
            node["props"].update(pb.radius("varTheme.Radius.M"))     # a tag with the app's corners, not a pill
    return nodes


# ---------------------------------------------------------------- split

def _panel(app_name, tagline, logo_icon, visual, height, news, stats):
    """Brand, drawing and promise on one flat color, so the copy never sits on top of the picture."""
    logo = child(icon("imgPanelLogo", logo_icon, 36), 0)
    name = T("lblPanelApp", app_name, "Subheading")
    name["props"]["Color"] = "=varTheme.Color.White"
    brand = child(H("conPanelBrand", [logo, child(name, 1)], 12, h=40), 0, "Stretch")
    drawing = pb.svg_img("imgPanelVisual", visual["svg"], None, None, None, None, visual.get("alt", ""), position="Fit")
    promise = hero_copy(tagline, stats=stats, wide=WIDE, show_stats="hasAccess")
    pad = f"If({WIDE}, 40, 24)"
    panel = V("conPanel", [brand, child(drawing, 1, "Stretch"), promise], 16, pad=(pad,) * 4, fp=0, fill=visual["fill"])
    if news:        # on a phone the brand starts under the release notes button
        set_props(panel, PaddingTop=f"If({WIDE}, 40, {PHONE}, {NEWS_END}, 24)")
    panel["props"].update(Height=f"=If({WIDE}, {height}, If({PHONE}, {400 + (NEWS_END - 24 if news else 0)}, 480))",
                          FillPortions=f"=If({WIDE}, 1.15, 0)",
                          AlignInContainer=f"=If({WIDE}, AlignInContainer.Start, AlignInContainer.Stretch)")
    return panel


def _id_card(roles, facts, texts):
    """The signed-in person as a compact record: who, then role and facts as label over value."""
    who = V("conIdText", [_identity_text("lblIdName", "varMe.FullName", "Label"),
                          _identity_text("lblIdMail", "varMe.Email", "Caption")], 2, h=41)
    head = H("conIdHead", [child(avatar("Id", "varMe.FullName", 40, 14, "myAccount.Color"), 0), child(who, 1, "Center")], 12,
             h=72, pad=(0, 16, 0, 16))
    cells = []
    for i, (label, value) in enumerate([(texts["role"], role_label("varRole", roles)), *facts], 1):
        pair = V(f"conIdFact{i}", [T(f"lblIdFact{i}Label", label, "Caption"),
                                   T(f"lblIdFact{i}Value", "=" + value, "Label")], 2, h=41)
        cells.append(child(pair, 1, "Center"))
    line = rule("rctIdRule")
    line["props"]["Visible"] = "=hasAccess"
    row = H("conIdFacts", cells, 16, h=66, pad=(0, 16, 0, 16))
    row["props"]["Visible"] = "=hasAccess"
    card = V("conId", [child(head, 0, "Stretch"), line, child(row, 0, "Stretch")], 0, pad=(1, 1, 1, 1))
    return stretch(fit(card_props(card)))


def _split(app_name, tagline, roles, start, visual, logo_icon, facts, request_access, texts, news, stats=()):
    parts = [_greeting("lblGreeting", texts["greeting"], 24), _id_card(roles, facts, texts),
             _status(texts, request_access), _start(start, texts, "Left"), _mode_choice(texts, "Start")]
    box = child(fit(V("conSign", parts, 16, pad=(2, 2, 2, 2))), 0, "Center", w="Min(404, Parent.Width - 44)")
    content = fit_expr(box)
    height = f"Max(Parent.Height, {content} + 144)"
    side = V("conSide", [spacer("conSideTop"), box, spacer("conSideBottom")], 0, fp=0, align="Center")
    side["props"].update(Height=f"=If({WIDE}, {height}, {content} + 64)", FillPortions=f"=If({WIDE}, 1, 0)",
                         AlignInContainer=f"=If({WIDE}, AlignInContainer.Start, AlignInContainer.Stretch)")
    end = pb.scroll_end("rctEnd", 0)
    end["props"]["Visible"] = f"=!({WIDE})"
    return pb.auto("conRoot", [_panel(app_name, tagline, logo_icon, visual, height, news, stats), side, end],
                   f"=If({WIDE}, LayoutDirection.Horizontal, LayoutDirection.Vertical)", 0, align="Start")


# ---------------------------------------------------------------- centered

def _person(roles, facts, texts):
    """The signed-in person as the center of the card: avatar, greeting, mail and pills."""
    face = child(avatar("Person", "varMe.FullName", 64, 22, "myAccount.Color"), 0, "Center")
    tones = ("Primary.Text", "Primary.Soft", "Primary.Edge"), ("Ink", "Soft", "Border")
    values = [role_label("varRole", roles), *(value for _, value in facts)]
    pills = []
    for i, value in enumerate(values):
        text, fill, edge = tones[min(i, 1)]
        pills.append(child(badge(f"Pill{i + 1}", value, *(f"=varTheme.Color.{c}" for c in (text, fill, edge))),
                           0, "Center"))
    row = H("conPills", pills, 8, h=30, pad=(2, 2, 2, 2), justify="Center")
    row["props"]["Visible"] = "=hasAccess"
    return [face, _greeting("lblGreeting", texts["greeting"], 22, "Center"),
            _identity_text("lblPersonMail", "varMe.Email", "Muted", "Center"), child(row, 0, "Stretch")]


def _centered(app_name, tagline, roles, start, visual, logo_icon, facts, request_access, texts, news):
    title = T("lblBrandApp", app_name, "Title", align="Center")
    brand = child(fit(V("conBrand", [child(icon("imgBrandLogo", logo_icon, 48), 0, "Center"), title,
                                     P("lblBrandTagline", tagline, "Muted", align="Center")], 8)), 0, "Center",
                  w="Min(520, Parent.Width - 32)")
    pad = f"If({PHONE}, 20, 32)"
    card = V("conCard", [*_person(roles, facts, texts), _status(texts, request_access, "Center"),
                         _start(start, texts, "Center")], 16)
    height = f"{fit_expr(card)} + 2 * {pad}"
    card["props"].update({f"Padding{side}": f"={pad}" for side in ("Top", "Right", "Bottom", "Left")})
    card["props"].update(Height="=" + height, DropShadow="=DropShadow.Light")
    card_props(card)
    child(card, 0, "Center", w="Min(560, Parent.Width - 32)")
    mode = _mode_choice(texts, "Center")
    # Brand, card, theme choice and the two gaps between them.
    content = f"({fit_expr(brand)} + {height} + 40 + 48)"
    least = f"24, If({PHONE}, {NEWS_END}, 24)" if news else "24"      # on a phone the logo starts under the release notes button
    root = V("conRoot", [brand, card, mode, pb.scroll_end("rctEnd", 0)], 24, pad=(0, 2, 2, 2), align="Center")
    root["props"]["PaddingTop"] = f"=Max({least}, (Parent.Height - {content}) / 2)"
    return root


LAYOUTS = {"split": _split, "centered": _centered}


ABOUT = dict(
    purpose="entry screen: who signed in, one button to start and why they cannot continue",
    layouts=tuple(LAYOUTS),
    example="""
        welcome_screen(
            app_name="Pedidos", tagline="Los pedidos del equipo en un solo lugar.", layout="centered",
            roles=[("Lector", "Consulta"), ("Editor", "Operaciones"), ("Admin", "Administración")],
            start=start_action(nav), logo_icon="LogoMark")      # nav = navigation([...]), the menu of the other screens
    """)


def welcome_screen(*, app_name, tagline, layout="split", roles, start, visual=None, logo_icon, versions=0,
                   facts=(), request_access=None, texts=None, stats=()):
    """The entry screen (scrWelcome).

    layout          "split" (visual panel beside the sign-in block) or "centered" (one card)
    roles           [("Lector", label), ("Editor", label), ("Admin", label)]; only the labels are shown
    start           the formula, without '=', of the only button: start_action(nav) opens the first screen the person may
                    see. Destinations, help or metrics do not go here; they go in the navigation or in their screens
    visual          split only: dict(svg, fill, alt). fill is the flat color behind the drawing and the white copy
    logo_icon       varIcons key of the logo
    versions        how many releases of latestVersions the release notes list; 0 leaves the button out.
                    app_state needs that many
    facts           [(label, formula)] of the signed-in account, shown next to the role
    request_access  action of the "ask for access" button in the no-access state; None leaves it out
    texts           replacements for TEXTS, by key
    stats           split only: formulas of short texts ("7 pedidos"), up to three pills over the tagline
    """
    if layout not in LAYOUTS:
        raise ValueError(f"layout must be one of {sorted(LAYOUTS)}")
    if layout == "split" and not visual:
        raise ValueError("the split layout needs visual=dict(svg, fill, alt)")
    if not isinstance(start, str) or not start.strip():
        raise ValueError("start must be the formula of the button that opens the app, such as start_action(nav)")
    missing = [key for key in ("svg", "fill") if key not in visual] if layout == "split" else []
    if missing:
        raise ValueError(f"visual lacks {', '.join(missing)}: {visual}")
    if stats and (layout != "split" or len(stats) > 3):
        raise ValueError("stats are up to three formulas, for the split layout only")
    base.check_versions(versions)
    texts = base.merge_texts(TEXTS, texts)
    root = LAYOUTS[layout](app_name, tagline, base.check_roles(roles), start, visual, logo_icon, list(facts),
                           request_access, texts, bool(versions), **({"stats": list(stats)} if stats else {}))
    set_props(root, X=0, Y=0, Width="Parent.Width", Height="Parent.Height", Fill="varTheme.Color.Background",
              LayoutOverflowY="LayoutOverflow.Scroll")
    nodes = [root, *(_news(versions, texts) if versions else [])]
    base.guard_writes(nodes)
    if "MostrarAviso(" in start or "colToasts" in start:
        nodes += base.toasts(texts)
    # The fill of the visual panel is a color of the app, not of the theme.
    base.mark(nodes, "welcome", skip=("conPanel",))
    return pb.screen("scrWelcome", nodes, fill="=varTheme.Color.Background", subject="Welcome",
                     on_visible="Set(varNewsOpen, false)" if versions else None)
