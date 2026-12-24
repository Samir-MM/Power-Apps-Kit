"""Users template: who can use the app and with which role, in two layouts.

    table   dense rows in one panel; the actions appear on the selected row
    cards   one to three columns; the actions stay on each card

Both open the same dialog to add or edit a person, and confirm before turning an account off. access_matrix adds the
panel that says which role opens each screen (colPantallas); the screens obey it through screen_access.
"""
import app_kit as kit
import pa_build as pb
import tpl_base as base
import tpl_source
from app_kit import (H, P, T, TX, V, alert_dialog, avatar, badge, card_props, child, dialog_card, dialog_head, dropdown,
                     error_text, expanded_gallery, field, fit, height_of, icon_button, icon_only, layer, lucide_icon,
                     overlay, rule, spacer, text_input)
from tpl_base import KEYS, SMALL, below, clip, fx_text, q, role_label, set_props, stretch, total

ICONS = {
    "Shuffle": (lucide_icon("shuffle"), "Ink"),
    "Disable": (lucide_icon("power"), "Danger"),
    "Enable": (lucide_icon("power"), "PrimaryText"),
    "CheckMuted": (lucide_icon("check"), "Muted"),
}

# {holes} are filled by the template; a text may leave them out. A pair is (title, explanation) or (one, many).
TEXTS = {
    **base.TEXTS,
    "denied": ("No tienes permiso para ver esta pantalla",
               "Solo la administración de la aplicación gestiona usuarios. Pide acceso a una de esas personas."),
    "extra": "",                  # name shown for the extra field; empty uses its column name
    "list": "Usuarios",
    "search": "Buscar usuario",
    "search_label": "Buscar por nombre, correo, {extra} o rol",
    "count": ("{count} usuario", "{count} usuarios"),
    "empty": ("Todavía no hay usuarios", "Agrega a la primera persona con Nuevo usuario."),
    "no_match": ("Sin resultados para “{query}”", "Revisa la búsqueda o bórrala para ver a todos."),
    "clear": "Borrar búsqueda",
    "user": "Usuario",
    "role": "Rol",
    "status": "Estado",
    "active": "Activo",
    "inactive": "Inactivo",
    "own": "Tu cuenta",
    "select_tip": "Seleccionar a {name}",
    "edit": "Editar",
    "edit_tip": "Editar a {name}",
    "disable": "Desactivar",
    "disable_tip": "Desactivar a {name}",
    "enable": "Activar",
    "enable_tip": "Activar a {name}",
    "enabled": "Acceso activado.",
    "enable_failed": "No se pudo activar la cuenta.",
    "disabled": "Acceso desactivado.",
    "disable_failed": "No se pudo desactivar la cuenta.",
    "confirm": ("¿Desactivar el acceso?", "{name} no podrá entrar a la aplicación. Puedes activar la cuenta de nuevo."),
    "new": "Nuevo usuario",
    "form_edit": "Editar usuario",
    "form_info": "Usa el correo con el que inicia sesión en Microsoft 365.",
    "preview": "Vista previa",
    "color": "Cambiar color",
    "name": "Nombre completo",
    "name_hint": "Nombre y apellido",
    "name_missing": "Escribe el nombre.",
    "mail": "Correo",
    "mail_hint": "nombre@empresa.com",
    "mail_locked": "El correo identifica a la persona en los registros y no se puede cambiar.",
    "mail_missing": "Escribe el correo.",
    "mail_invalid": "Escribe un correo válido, como nombre@empresa.com.",
    "mail_taken": "Ese correo ya está registrado.",
    "save": "Guardar usuario",
    "added": "Usuario agregado.",
    "saved": "Cambios guardados.",
    "save_failed": "No se pudo guardar. Inténtalo de nuevo.",
    "access": ("Acceso por pantalla",
               "Cada rol incluye los permisos del anterior. Las casillas grises no se pueden cambiar."),
    "screen": "Pantalla",
    "access_on": "Acceso de {role} a {screen}, habilitado",
    "access_off": "Acceso de {role} a {screen}, deshabilitado",
    "access_failed": "No se pudo actualizar el acceso.",
}

PHONE = "App.Width < 800"                 # the table row folds
EDGE = 8                                  # half of the space between two cards
QUERY = base.query()
OWN = "Lower(Trim(ThisItem.Correo)) = myEmail"
CLOSE_FORM = "Set(varUserOpen, false); Set(varUserTried, false)"
CLOSE_CONFIRM = "Set(varDelUser, Blank())"


# ---------------------------------------------------------------- pieces shared by both layouts

def _filtered(extra, roles):
    match = " || ".join(f"{QUERY} in {c}" for c in ("Nombre", "Correo", extra, role_label("Rol", roles)))
    return f"Filter(colUsuarios, IsBlank({QUERY}) || {match})"


def _role_badge(roles):
    tones = {"Text": ("OnInk", "Primary.Text", "Ink"), "Fill": ("Ink", "Primary.Soft", "Soft"),
             "Edge": ("Ink", "Primary.Edge", "Border")}
    colors = ['=Switch(ThisItem.Rol, "Admin", varTheme.Color.{}, "Editor", varTheme.Color.{}, varTheme.Color.{})'
              .format(*tones[part]) for part in ("Text", "Fill", "Edge")]
    return badge("Role", role_label("ThisItem.Rol", roles), *colors)


def _status_width(texts):
    return max(90, 38 + 6 * max(len(texts["active"]), len(texts["inactive"])))


def _status_badge(texts):
    colors = [f"=If(ThisItem.Activo, varTheme.Color.Success.{part}, varTheme.Color.{off})"
              for part, off in (("Text", "Muted"), ("Fill", "Soft"), ("Edge", "Border"))]
    return badge("Status", f"If(ThisItem.Activo, {q(texts['active'])}, {q(texts['inactive'])})", *colors,
                 w=_status_width(texts), dot=True)


def _own_mark(texts, x, y):
    return set_props(TX("lblOwn", texts["own"], "Caption", x, y, 76), Visible=OWN, Align="Align.Right")


def _people_gallery(items, template, kids, height, scrolls, texts):
    gal = pb.gallery("galUsers", "=" + items, template, None, None, None, height, kids, label=texts["list"])
    # It can scroll, so it keeps its own keyboard stop (expanded_gallery is only for lists that never do).
    return stretch(set_props(gal, ShowScrollbar=scrolls, Selectable="false"))


def _open_form(record=None):
    fresh = kit.random_avatar_color()
    color = f"Coalesce({record}.Color, {fresh})" if record else fresh
    return (f"Set(varEdUser, {record or 'Blank()'}); Set(varUsColor, {color}); Reset(txtName); Reset(txtMail); "
            "Reset(drpExtra); Reset(drpRole); Set(varUserTried, false); Set(varUserOpen, true)")


def _set_active(record, value, done, failed, after=""):
    """Activate or deactivate, never on the signed-in account."""
    write = tpl_source.update("colUsuarios", record + ".ID", f"{{Activo: {value}}}", base.source_of("colUsuarios"), "saved")
    return (f"If(isAdmin && Lower(Trim({record}.Correo)) <> myEmail, IfError({write}, "
            f"{kit.toast('error', q(failed))}, {kit.toast('success', q(done))}{after}))")


def _row_actions(shown, y, texts):
    """Edit plus activate or deactivate, right aligned. shown is the condition besides the permission."""
    allowed = f"isAdmin && !({OWN})" + (f" && {shown}" if shown else "")

    def action(name, key, onselect, kind, visible):
        # The visible text is replaced below by the one that names the person.
        node = icon_only(name, name if name != "Edit" else "EditInk", "", onselect, kind, 36, 18, visible)
        target = next(n for n in node["children"] if n["control"].startswith("Classic/Button"))
        set_props(target, Text=q(texts[key]), Tooltip=fx_text(texts[key + "_tip"], name="ThisItem.Nombre"))
        return node

    turn_on = _set_active("ThisItem", "true", texts["enabled"], texts["enable_failed"])
    return [(action("Edit", "edit", _open_form("ThisItem"), "ghost", allowed), 88, y),
            (action("Disable", "disable", "Set(varDelUser, ThisItem)", "dangerGhost",
                    allowed + " && ThisItem.Activo"), 48, y),
            (action("Enable", "enable", turn_on, "ghost", allowed + " && !ThisItem.Activo"), 48, y)]


def _empty(items, texts):
    (none, first), (missing, advice) = texts["empty"], texts["no_match"]
    clear = kit.button("btnClear", texts["clear"], "Reset(txtSearch)", "outline",
                       base.button_width(texts["clear"], 152, False))
    return base.empty_state(
        f"IsEmpty({items})", f"If(IsBlank({QUERY}), {q(none)}, {fx_text(missing, query=QUERY)})",
        f"If(IsBlank({QUERY}), {q(first)}, {q(advice)})", art=(f"IsBlank({QUERY})", "first", "search"),
        action=set_props(clear, Visible=f"!IsBlank({QUERY})"))


# ---------------------------------------------------------------- layout: table

def _table(extra, roles, texts):
    """Dense rows in one bordered panel. A row shows its actions when it is selected."""
    w = "galUsers.Width"
    items = _filtered(extra, roles)
    row = f"60 + 60 * {below(800)}"
    on = "ThisItem.ID = varUserRow"
    status_w = _status_width(texts)

    def at(phone, wide):
        return f"If({PHONE}, {phone}, {wide})"

    row_w = f"{w} - 2 - {kit.row_gutter('galUsers', row, 2)}"
    selected = pb.manual("conRow", [], x=2, y=2, w=row_w, h=f"{row} - 4", r="varTheme.Radius.M")
    set_props(selected, Fill=f"If({on}, varTheme.Color.Primary.Soft, varTheme.Color.Transparent)")
    face = set_props(avatar("Face", "ThisItem.Nombre", 36, 13, "ThisItem.Color"), X=16, Y=12)
    text_w = at(f"{w} - 80", f"{w} * 0.38 - 72")
    name = clip(TX("lblName", "", "Label", 64, 10, text_w), "ThisItem.Nombre", 8.2)
    mail = clip(TX("lblMail", "", "Caption", 64, 32, text_w), "ThisItem.Correo", 6.8)
    more = clip(TX("lblExtra", "", "Secondary", at(64, f"{w} * 0.4"), at(89, 19), at(f"{w} - 168", f"{w} * 0.17 - 12")),
                "ThisItem." + extra, 7.6)
    role = set_props(_role_badge(roles), X=at(64, f"{w} * 0.57"), Y=at(54, 17))
    status = set_props(_status_badge(texts), X=at(f"{w} - {status_w + 16}", f"{w} * 0.75"), Y=at(54, 17))
    hit = overlay("btnRow", f"Set(varUserRow, If({on}, Blank(), ThisItem.ID))", w=row_w, h=f"{row} - 4", x=2, y=2,
                  r="varTheme.Radius.M")
    set_props(hit, Tooltip=fx_text(texts["select_tip"], name="ThisItem.Nombre"))
    kids = [selected, face, name, mail, more, role, status, _own_mark(texts, f"{w} - 88", at(91, 21)), hit]
    kids += [set_props(n, X=f"{w} - {right}", Y=y) for n, right, y in _row_actions(on, at(80, 12), texts)]
    kids.append(set_props(pb.rect("rctLine", 0, f"{row} - 1", w, 1, "#E5E5E5"), Fill="varTheme.Color.Border"))

    full = f"{total(items)} * ({row})"
    # The rest of the screen: bar, margins, search and header, plus the title, whose height depends on its text.
    cap = f"Max(248, App.Height - conTitleRow.Height - {at(218, 255)})"
    gal = _people_gallery(items, row, kids, f"Min({full}, {cap})", f"{full} > {cap}", texts)

    head = kit.header_row("conHead", [("lblHeadUser", texts["user"], "Parent.Width * 0.4 - 64"),
                                      ("lblHeadExtra", texts["extra"], "Parent.Width * 0.17"),
                                      ("lblHeadRole", texts["role"], "Parent.Width * 0.18"),
                                      ("lblHeadStatus", texts["status"], None)], pad_left=64)
    head = set_props(head, Visible=f"!({PHONE})", Fill="varTheme.Color.Soft")

    count = base.count_label("lblCount", items, texts["count"], align="Right")
    tools = stretch(H("conTools", [base.search_field(texts["search"], texts["search_label"], inset=142),
                                   spacer("conToolsGap"), child(count, 0, "Center", w=96)], 8, h=64, pad=(12, 16, 12, 12)))
    panel = V("conPanel", [tools, rule("rctTools"), head, gal, _empty(items, texts)], 0, pad=(2, 2, 2, 2))
    return [stretch(fit(card_props(panel)))]


# ---------------------------------------------------------------- layout: cards

def _cards(extra, roles, texts):
    """One card per person: the badge and the name lead, the actions stay in the card's footer."""
    items = _filtered(extra, roles)
    cols = f"(3 - {below(720)} - {below(1180)})"
    tile, high = 232, 232 - 2 * EDGE
    wide = f"(galUsers.Width / {cols} - {EDGE} - {kit.row_gutter('galUsers', tile, EDGE, cols)})"
    pad = EDGE + 20

    card = card_props(pb.manual("conCard", [], x=EDGE, y=EDGE, w=wide, h=high))
    face = set_props(avatar("Face", "ThisItem.Nombre", 56, 19, "ThisItem.Color"), X=pad, Y=pad)
    role = set_props(_role_badge(roles), X=f"{EDGE} + {wide} - 20 - Self.Width", Y=pad)
    text_w = f"{wide} - 40"
    name = clip(TX("lblName", "", "Subheading", pad, 96, text_w), "ThisItem.Nombre", 9.4)
    more = clip(TX("lblExtra", "", "Secondary", pad, 122, text_w), "ThisItem." + extra, 7.6)
    mail = clip(TX("lblMail", "", "Caption", pad, 146, text_w), "ThisItem.Correo", 6.8)
    line = set_props(pb.rect("rctLine", EDGE + 1, 174, f"{wide} - 2", 1, "#E5E5E5"), Fill="varTheme.Color.Border")
    status = set_props(_status_badge(texts), X=pad, Y=186)
    kids = [card, face, role, name, more, mail, line, status, _own_mark(texts, f"{EDGE} + {wide} - 96", 190)]
    kids += [set_props(n, X=f"{EDGE} + {wide} - {right}", Y=y) for n, right, y in _row_actions("", 181, texts)]

    full = f"RoundUp({total(items)} / {cols}, 0) * {tile}"
    cap = "Max(280, App.Height - conTitleRow.Height - 233)"      # as in the table, without header
    gal = set_props(_people_gallery(items, tile, kids, f"Min({full}, {cap})", f"{full} > {cap}", texts), WrapCount=cols)

    count = base.count_label("lblCount", items, texts["count"], "Label")
    tools = stretch(H("conTools", [child(count, 1), base.search_field(texts["search"], texts["search_label"], inset=120)],
                      12, h=44, pad=(2, EDGE, 2, EDGE)))
    return [tools, gal, _empty(items, texts)]


# ---------------------------------------------------------------- access matrix

def screen_access(screen):
    """The condition, without '=', that is true when the signed-in role reaches the minimum the access matrix gives to a
    screen. Name it once, app_state(formulas={"opensOrders": screen_access("Pedidos")}), and write "opensOrders"
    in the allowed of the list, the detail and the form and in the visible of its navigation item.

    screen   its Pantalla in app_state(screens=[...]). A screen that is not there stays closed for everyone

    The users screen does not use it: it is always open to administrators, who can then correct the matrix.
    """
    if not isinstance(screen, str) or not screen.strip():
        raise ValueError(f"screen_access needs the Pantalla of a row of app_state(screens=...), not {screen!r}")
    minimum = base.rank(f"LookUp(colPantallas, Pantalla = {q(screen)}, RolMinimo)")
    return f"hasAccess && With({{screenRank: {minimum}}}, screenRank > 0 && varRank >= screenRank)"


def _access(roles, texts):
    """Screens by role. A role opens a screen from its minimum rank on; locked cells are gray and take no click."""
    w = "galAccess.Width"
    row = f"60 + 40 * {below(800)}"

    def column(i, width):
        """Left edge and width of a role column: beside the name, or thirds of the row on a phone."""
        return (f"If({PHONE}, {width} * {i} / 3, {width} * (0.46 + 0.18 * {i}))",
                f"If({PHONE}, {width} / 3, {width} * 0.18)")

    name_w = f"If({PHONE}, {w} - 32, {w} * 0.46 - 24)"
    kids = [clip(TX("lblScreen", "", "Label", 16, 10, name_w), "ThisItem.Pantalla", 8.2),
            clip(TX("lblScreenInfo", "", "Caption", 16, 32, name_w), "ThisItem.Descripcion", 6.8)]
    for i, (key, label) in enumerate(roles):
        left, width = column(i, w)
        top = f"If({PHONE}, 56, 10)"
        on = f"{i + 1} >= {base.rank('ThisItem.RolMinimo')}"
        locked = "true" if key == "Admin" else "ThisItem.Fijo"
        box = pb.manual("conCell" + key, [], x=f"{left} + ({width} - 22) / 2", y=f"{top} + 9", w=22, h=22,
                        r="varTheme.Radius.S")
        set_props(box, Fill=f"If({locked}, varTheme.Color.Soft, {on}, varTheme.Color.Primary.Base, varTheme.Color.Surface)",
                  BorderColor=f"If(!({locked}) && {on}, varTheme.Color.Primary.Base, varTheme.Color.BorderStrong)",
                  BorderThickness=1, BorderStyle="BorderStyle.Solid")
        check = pb.image("imgCell" + key, f"=If({locked}, varIcons.CheckMuted, varIcons.CheckWhite)",
                         f"{left} + ({width} - 14) / 2", f"{top} + 13", 14, 14, "")
        kids += [box, set_props(check, Visible=on, TabIndex=-1)]
        if key != "Admin":
            # Turning a role off hands the screen to the next role; turning it on makes it the minimum.
            minimum = f'If({on}, "{KEYS[i + 1]}", "{key}")'
            write = tpl_source.update("colPantallas", "ThisItem.ID", f"{{RolMinimo: {minimum}}}",
                                      base.source_of("colPantallas"), "saved")
            action = (f"If(isAdmin && !ThisItem.Fijo, IfError({write}, "
                      f"{kit.toast('error', q(texts['access_failed']))}))")
            tips = [fx_text(texts[key_].replace("{role}", label), screen="ThisItem.Pantalla")
                    for key_ in ("access_on", "access_off")]
            hit = overlay("btnCell" + key, action, w=40, h=40, x=f"{left} + ({width} - 40) / 2", y=top,
                          r="varTheme.Radius.M")
            kids.append(set_props(hit, Tooltip=f"If({on}, {tips[0]}, {tips[1]})",
                                  DisplayMode="If(isAdmin && !ThisItem.Fijo, DisplayMode.Edit, DisplayMode.Disabled)"))
    kids.append(set_props(pb.rect("rctScreen", 0, f"{row} - 1", w, 1, "#E5E5E5"), Fill="varTheme.Color.Border"))
    title, info = texts["access"]
    gal = pb.gallery("galAccess", "=colPantallas", row, None, None, None, f"CountRows(colPantallas) * ({row})", kids,
                     label=title)
    expanded_gallery(gal, child_actions=True)
    intro = fit(V("conAccessText", [T("lblAccess", title, "Subheading"), P("lblAccessInfo", info, "Muted")], 4,
                  pad=(16, 16, 16, 16)))
    head = kit.header_row("conAccessHead", [("lblHeadScreen", texts["screen"], "Parent.Width * 0.46"),
                                            *(("lblHead" + key, label, None) for key, label in roles)], pad_left=0)
    set_props(head, Fill="varTheme.Color.Soft")
    set_props(head["children"][0], Visible=f"!({PHONE})", PaddingLeft=16)
    for cell in head["children"][1:]:
        set_props(cell, Align="Align.Center")
    panel = V("conAccess", [stretch(intro), head, stretch(gal)], 0, pad=(2, 2, 2, 2))
    return stretch(fit(card_props(panel)))


# ---------------------------------------------------------------- add and edit dialog

def _preview(texts):
    typed = "Trim(txtName.Text)"
    face = avatar("Preview", f'If(IsBlank({typed}), "?", {typed})', 48, 16, "varUsColor")
    name = clip(T("lblPreview", "", "Label"), f"If(IsBlank({typed}), {q(texts['name_hint'])}, {typed})", 8.2)
    words = child(V("conPreviewText", [name, T("lblPreviewInfo", texts["preview"], "Caption")], 2, h=44), 1, "Center")
    draw, tip = f"Set(varUsColor, {kit.random_avatar_color('varUsColor')})", texts["color"]
    long = child(icon_button("Color", "Shuffle", tip, draw, "outline", base.button_width(tip, 152)))
    short = child(icon_only("ColorMini", "Shuffle", tip.replace('"', '""'), draw, "outline", kit.CONTROL, 16))
    set_props(long, Visible=f"!({SMALL})"), set_props(short, Visible=SMALL)
    row = H("conPreview", [child(face), words, long, short], 12, h=72, pad=(12, 12, 12, 12))
    return stretch(card_props(row, fill="varTheme.Color.Subtle", r="varTheme.Radius.M"))


def _pair(name, left, right):
    """Two fields side by side, stacked on a phone."""
    for node in (left, right):
        child(node, f"If({SMALL}, 0, 1)")
        set_props(node, AlignInContainer=f"If({SMALL}, AlignInContainer.Stretch, AlignInContainer.Start)")
    a, b = height_of(left), height_of(right)
    return stretch(pb.auto(name, [left, right], f"=If({SMALL}, LayoutDirection.Vertical, LayoutDirection.Horizontal)",
                           16, h=f"If({SMALL}, {a} + {b} + 16, Max({a}, {b}))", align="Start"))


def _user_form(extra, options, roles, texts):
    name, mail = "Trim(txtName.Text)", "Trim(txtMail.Text)"
    # The records store the mail of the person, so it is written once: editing shows it and keeps the stored one.
    creating = "IsBlank(varEdUser.ID)"
    taken = f"!IsBlank(LookUp(colUsuarios, Lower(Trim(Correo)) = Lower({mail}), ID))"
    bad_mail = f"({creating} && (IsBlank({mail}) || !IsMatch({mail}, Match.Email) || {taken}))"
    name_error, mail_error = f"varUserTried && IsBlank({name})", f"varUserTried && {bad_mail}"
    # Texts that app_kit writes between quotes as they come.
    raw = {key: texts[key].replace('"', '""') for key in ("extra", "role", "name", "name_hint", "mail", "mail_hint")}

    mail_text = set_props(error_text("lblMailError", "", mail_error), Text=(
        f"If(IsBlank({mail}), {q(texts['mail_missing'])}, !IsMatch({mail}, Match.Email), {q(texts['mail_invalid'])}, "
        f"{q(texts['mail_taken'])})"))
    name_field = field("NameField", texts["name"], text_input(
        "txtName", 'Coalesce(varEdUser.Nombre, "")', raw["name_hint"], raw["name"], invalid=name_error),
        flex=0, extra=error_text("lblNameError", texts["name_missing"], name_error))
    mail_field = field("MailField", texts["mail"], text_input(
        "txtMail", 'Coalesce(varEdUser.Correo, "")', raw["mail_hint"], raw["mail"], invalid=mail_error),
        flex=0, extra=mail_text)
    box = next(n for n in base.walk(mail_field) if n["name"] == "txtMail")
    set_props(box, DisplayMode=f"If({creating}, DisplayMode.Edit, DisplayMode.View)",
              Fill=f"If({creating}, {box['props']['Fill'][1:]}, varTheme.Color.Soft)")
    mail_field["children"].append(set_props(P("lblMailLocked", texts["mail_locked"], "Caption"), Visible=f"!{creating}"))
    fit(mail_field)

    def choices(values):
        return "[" + ", ".join(map(q, values)) + "]"

    extra_field = field("ExtraField", texts["extra"], dropdown(
        "drpExtra", choices(options), f"Coalesce(varEdUser.{extra}, {q(options[0])})", raw["extra"]))
    role_field = field("RoleField", texts["role"], dropdown(
        "drpRole", choices(label for _, label in roles),
        f"If(IsBlank(varEdUser.Rol), {q(roles[0][1])}, {role_label('varEdUser.Rol', roles)})", raw["role"]))

    source = base.source_of("colUsuarios")
    record = (f"{{Nombre: {name}, Correo: If({creating}, Lower({mail}), varEdUser.Correo), "
              f"{extra}: Coalesce(drpExtra.Selected.Value, varEdUser.{extra}), "
              f"Rol: Coalesce({base.role_key('drpRole.Selected.Value', roles)}, varEdUser.Rol, \"Lector\"), "
              "Activo: Coalesce(varEdUser.Activo, true), Color: varUsColor}")
    saved = f"If(IsBlank(varEdUser.ID), {q(texts['added'])}, {q(texts['saved'])})"
    save = (f"If(!isAdmin || IsBlank({name}) || {bad_mail}, Set(varUserTried, true),\n"
            f"    IfError(With({{locRecord: {record}}},\n"
            "        If(IsBlank(varEdUser.ID),\n"
            f"            {tpl_source.create('colUsuarios', 'locRecord', source, 'saved')},\n"
            f"            {tpl_source.update('colUsuarios', 'varEdUser.ID', 'locRecord', source, 'saved')})),\n"
            f"    {kit.toast('error', q(texts['save_failed']))},\n"
            f"    {kit.toast('success', saved)};\n"
            f"    {CLOSE_FORM}))")
    actions = kit.form_actions(texts["cancel"], CLOSE_FORM, texts["save"], save)
    actions["props"].update(pb.radius("varTheme.Radius.M"))
    card = dialog_card("FormCard", [
        dialog_head("Form", f"=If(IsBlank(varEdUser.ID), {q(texts['new'])}, {q(texts['form_edit'])})", texts["form_info"],
                    CLOSE_FORM),
        _preview(texts), stretch(name_field), stretch(mail_field), _pair("conPair", extra_field, role_field), actions,
    ], 560, None, 16)
    return layer("Form", "varUserOpen", [card], True, CLOSE_FORM)


def _confirm_disable(texts, after):
    title, advice = texts["confirm"]
    action = _set_active("varDelUser", "false", texts["disabled"], texts["disable_failed"], f"; {after}{CLOSE_CONFIRM}")
    return alert_dialog("Off", "!IsBlank(varDelUser.ID)", q(title), fx_text(advice, name="varDelUser.Nombre"),
                        texts["disable"].replace('"', '""'), action, CLOSE_CONFIRM)


# ---------------------------------------------------------------- screen

LAYOUTS = {"table": _table, "cards": _cards}

ABOUT = dict(
    purpose="who can use the app and with which role, with an optional panel of access by screen",
    layouts=tuple(LAYOUTS),
    example="""
        users_screen(
            title="Usuarios", subtitle="Personas y roles", layout="table",
            roles=[("Lector", "Consulta"), ("Editor", "Operaciones"), ("Admin", "Administración")],
            extra_field=("Sede", ["Lima", "Cusco"]))
    """)


def users_screen(*, title, subtitle, layout="table", roles, extra_field, access_matrix=False,
                 back="Navigate(scrWelcome)", exit="Navigate(scrWelcome)", nav=None, texts=None):
    """The users screen (scrUsers), for administrators.

    title, subtitle  the heading of the page
    layout           "table" (dense rows, actions on the selected row), the default for every app, or "cards" (one to three
                     columns), only when the user asks for cards
    roles            [("Lector", label), ("Editor", label), ("Admin", label)]; only the labels are shown
    extra_field      (column of colUsuarios, its options), the same value app_state takes
    access_matrix    adds the screens by role panel; app_state needs screens=[...] for it. It decides only on the screens
                     and navigation items that use screen_access
    nav              the menu of the app, navigation([...]); without it the bar holds only the way back
    back             the formula that leaves the screen, when there is no nav
    exit             the formula of "Salir de la app" in the profile menu; an app without scrWelcome passes its own
    texts            replacements for TEXTS, by key
    """
    if layout not in LAYOUTS:
        raise ValueError(f"layout must be one of {sorted(LAYOUTS)}")
    extra, options = base.extra_column(extra_field), extra_field[1]
    base.check_roles(roles)
    texts = base.merge_texts(TEXTS, texts)
    texts["extra"] = texts["extra"] or extra
    texts["search_label"] = texts["search_label"].replace("{extra}", texts["extra"].lower())

    cards = layout == "cards"
    inset = EDGE if cards else 0      # cards carry their own half gap, so the page margin shrinks by it
    new = icon_button("New", "Plus", texts["new"], _open_form(), "primary", base.button_width(texts["new"], 164))
    sections = [base.title_row(title, subtitle, new, inset=inset or 2), *LAYOUTS[layout](extra, roles, texts)]
    if access_matrix:
        sections.append(_access(roles, texts))
    clear_row = "" if cards else "Set(varUserRow, Blank()); "
    return base.shell(
        "scrUsers", "Users", template="users", back=back, roles=roles, texts=texts, sections=sections, allowed="isAdmin",
        layers=[_user_form(extra, options, roles, texts), _confirm_disable(texts, clear_row)], gap=24 if cards else 16,
        inset=inset, exit=exit, nav=nav, active="Users", current=True, on_visible=f"{clear_row}{CLOSE_CONFIRM}; {CLOSE_FORM}")
