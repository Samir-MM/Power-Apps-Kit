"""Composite controls, screen layouts and offline HTML mail previews."""

# Each group is one Studio screen. A shell always gets its own screen.
groups = [
    ["PeoplePicker UserChip", "TimePicker PhoneInput CurrencyInput", "SignaturePad"],
    ["SplitButton DropdownMenuNested", "MegaMenu SpeedDial", "ActionBar"],
    ["TableList", "TableGrid", "CardList"],
    [
        "ProgressCircle CountUpNumber",
        "ChecklistProgress StepperVertical",
        "AnnouncementBar KpiSpotlight",
    ],
    [
        "TabsCounts TabsVertical",
        "SliderBubble InputFloating RatingFeedback",
        "ButtonBadge ToggleFavorite SwitchList",
    ],
    [
        "DrawerFilter DrawerComments DrawerActions",
        "DialogUnsaved DialogConfirmText DialogBulk",
        "DialogProgress DialogRating TooltipHelp",
    ],
    ["ApprovalCard TaskCard", "FormDynamic", "AccordionSteps AccordionSettings"],
    ["EmailLineItems", "EmailTicket", "EmailReminder"],
]
shells = [
    "ShellSidebar",
    "ShellCollapsible",
    "ShellTopNav",
    "ShellMobile",
    "ShellPortal",
    "ShellSplit",
]
groups.extend([[n] for n in shells])
aliases = {
    "CardGrid": "TableGrid",
    "TableRows": "TableList",
    "TimeInput": "TimePicker",
    "FloatingActionButton": "SpeedDial",
}


def register(u):
    p = u.p
    child, btn, label, box, row, field, ctl = (
        u.child,
        u.btn,
        u.label,
        u.box,
        u.row,
        u.field,
        u.ctl,
    )
    INK, MUTED, WHITE, SOFT, EDGE = u.INK, u.MUTED, u.WHITE, u.SOFT, u.EDGE

    def edit(n, **props):
        n["props"].update(props)
        return n

    def add(name, note, root, *layers):
        u.add(name, note, root, *layers)

    def card(k, kids, h, w=360):
        return box(k, kids, h, w, gap=9, pad=16, frame=True)

    def title(text, key="Title"):
        return label(key, text, 16, INK, True)

    def sub(text, key="Detail"):
        return label(key, text, 13, MUTED)

    def button(k, text, action, style="outline", w=120):
        return child(btn(k, text, action, w, style))

    def actions(key, *items):
        return child(row(key, [child(b, "Center", 1) for b in items], 44, gap=6))

    def shown(n, formula):
        return edit(n, Visible="=" + formula)

    def state(k, text, act, selected):
        return edit(
            btn(k, text, act, 100, "ghost"),
            Fill=f"=If({selected},{INK[1:]},{SOFT[1:]})",
            Color=f"=If({selected},{WHITE[1:]},{INK[1:]})",
        )

    def timer(duration, action, start, repeat=False):
        return ctl(
            "Timer",
            "tmrSdPulse",
            1,
            1,
            X="=0",
            Y="=0",
            Visible="=false",
            AutoStart="=false",
            Start="=" + start,
            Repeat="=" + str(repeat).lower(),
            Duration="=" + str(duration),
            OnTimerEnd="=" + action,
        )

    def gallery(key, items, ts, h, kids, **kw):
        return child(
            edit(
                p.gallery("galSd" + key, "=" + items, ts, None, None, 320, h, kids),
                AccessibleLabel='="' + key + '"',
                **kw,
            )
        )

    def avatar(expr):
        if expr != "User().FullName":
            initials = (
                "=With({personName: "
                + expr
                + '},If(personName="Sin asignar","–",Upper(Left(personName,1) & Left(Last(Split(personName," ")).Value,1))))'
            )
            return child(
                p.auto(
                    "conSdInitials",
                    [label("Initials", initials, 13, INK, True, "Center")],
                    "V",
                    w=36,
                    h=36,
                    align="Stretch",
                    justify="Center",
                    fill=SOFT,
                    r=18,
                ),
                "Center",
            )
        return child(
            edit(
                u.sample("Avatar"),
                Name="=" + expr,
                AccessibleLabel="=" + expr,
                Height="=36",
                Width="=36",
            ),
            "Center",
        )

    u.section = "Captura y selección"
    people = 'Table({FullLabel: "Elena Ruiz", MailText: "elena@example.com"},{FullLabel: "Diego Paz", MailText: "diego@example.com"},{FullLabel: "Ana Flores", MailText: "ana@example.com"})'
    picker = child(
        u.modern(
            "Combobox",
            "cmbSdPerson",
            Items="=" + people,
            ItemDisplayText='=ThisItem.FullLabel & " · " & ThisItem.MailText',
            InputTextPlaceholder='="Buscar por nombre o correo"',
            SelectMultiple="=false",
            AccessibleLabel='="Responsable"',
        )
    )
    person = 'Coalesce(cmbSdPerson.Selected.FullLabel,"Sin asignar")'
    add(
        "PeoplePicker",
        "Busca y selecciona un responsable del directorio de ejemplo.",
        card(
            "Picker",
            [
                title("Responsable"),
                picker,
                child(
                    row(
                        "Person",
                        [
                            avatar(person),
                            child(
                                box(
                                    "Identity",
                                    [
                                        label("Name", "=" + person, 14, INK, True),
                                        sub(
                                            '=Coalesce(cmbSdPerson.Selected.MailText,"Selecciona una persona")'
                                        ),
                                    ],
                                    52,
                                    gap=1,
                                ),
                                "Center",
                                1,
                            ),
                        ],
                        58,
                    )
                ),
            ],
            182,
        ),
    )
    add(
        "UserChip",
        "Quita y vuelve a añadir a la persona.",
        row(
            "Chip",
            [
                avatar('If(varSdRemoved,"Sin asignar","Elena Ruiz")'),
                child(
                    box(
                        "Name",
                        [
                            label(
                                "User",
                                '=If(varSdRemoved,"Sin asignar","Elena Ruiz")',
                                14,
                                INK,
                                True,
                            )
                        ],
                        40,
                    ),
                    "Center",
                    1,
                ),
                child(
                    btn(
                        "Remove",
                        '=If(varSdRemoved,"Añadir","Quitar")',
                        "Set(varSdRemoved,!varSdRemoved)",
                        74,
                        "ghost",
                    ),
                    "Center",
                ),
            ],
            60,
            260,
            pad=8,
            frame=True,
        ),
    )

    def dropdown(k, values, default, tip):
        items = "[" + ", ".join('"' + x + '"' for x in values) + "]"
        return u.modern(
            "Dropdown",
            "drpSd" + k,
            Items="=" + items,
            ItemDisplayText="=ThisItem.Value",
            Default='={Value: "' + default + '"}',
            AccessibleLabel='="' + tip + '"',
        )

    add(
        "TimePicker",
        "Hora de 24 horas con precisión de un minuto. Usa las dos propiedades Selected.Value.",
        card(
            "Time",
            [
                title("Hora de inicio"),
                actions(
                    "Clock",
                    dropdown("Hour", [f"{i:02}" for i in range(24)], "09", "Hora"),
                    dropdown("Minute", [f"{i:02}" for i in range(60)], "30", "Minutos"),
                ),
                sub('="Inicio · " & drpSdHour.Selected.Value & ":" & drpSdMinute.Selected.Value'),
            ],
            146,
        ),
    )
    add(
        "PhoneInput",
        "Selecciona prefijo y valida de 7 a 12 dígitos.",
        card(
            "Phone",
            [
                title("Teléfono"),
                child(
                    row(
                        "Number",
                        [
                            child(
                                edit(
                                    dropdown(
                                        "Prefix",
                                        ["+51", "+52", "+34", "+57", "+56", "+1"],
                                        "+51",
                                        "Prefijo",
                                    ),
                                    Width="=88",
                                ),
                                "Center",
                            ),
                            child(field("Phone", "Número local"), "Center", 1),
                        ],
                        46,
                    )
                ),
                sub(
                    '=If(IsBlank(txtSdPhone.Text),"Solo dígitos",IsMatch(txtSdPhone.Text,"[0-9]{7,12}"),drpSdPrefix.Selected.Value & " " & txtSdPhone.Text,"Revisa el número")'
                ),
            ],
            148,
        ),
    )
    add(
        "CurrencyInput",
        "Importe con formato local y cambio de divisa sin conversión.",
        card(
            "Money",
            [
                title("Importe"),
                child(
                    row(
                        "Amount",
                        [
                            child(
                                edit(
                                    dropdown(
                                        "Currency",
                                        ["PEN", "USD", "EUR"],
                                        "PEN",
                                        "Moneda",
                                    ),
                                    Width="=94",
                                ),
                                "Center",
                            ),
                            child(field("Money", "0,00"), "Center", 1),
                        ],
                        46,
                    )
                ),
                sub(
                    '=If(IsNumeric(txtSdMoney.Text),drpSdCurrency.Selected.Value & " " & Text(Value(txtSdMoney.Text),"#,##0.00"),"Ingresa un importe")'
                ),
            ],
            148,
        ),
    )
    pen = ctl(
        "PenInput",
        "penSdSignature",
        168,
        ShowControls="=false",
        AccessibleLabel='="Firma manuscrita"',
        Color=INK,
        Fill=SOFT,
        BorderThickness="=0",
    )
    add(
        "SignaturePad",
        "Dibuja, borra y revisa la firma en memoria con PenInput.Image.",
        card(
            "SignatureBox",
            [
                title("Firma"),
                sub("Dibuja sobre el recuadro."),
                shown(child(pen), "!varSdReview"),
                shown(
                    child(
                        p.image(
                            "imgSdPreview",
                            "=penSdSignature.Image",
                            0,
                            0,
                            300,
                            168,
                            "Vista previa de la firma",
                        )
                    ),
                    "varSdReview",
                ),
                actions(
                    "Tools",
                    btn(
                        "Erase",
                        "Borrar",
                        "Set(varSdReview,false); Reset(penSdSignature)",
                        110,
                        "outline",
                    ),
                    btn(
                        "Preview",
                        '=If(varSdReview,"Editar","Vista previa")',
                        "Set(varSdReview,!varSdReview)",
                    ),
                ),
            ],
            328,
        ),
    )

    u.section = "Acciones y navegación"
    close = "Set(varSdOpen,false)"

    def pick(text):
        return 'Set(varSdChoice,"' + text + '"); ' + close

    def result():
        return sub('=Coalesce(varSdChoice,"Selecciona una acción")', "Result")

    def options(names):
        return [button("Option" + str(i), s, pick(s), "ghost") for i, s in enumerate(names)]

    add(
        "SplitButton",
        "Elige cómo guardar o pulsa la acción principal.",
        card(
            "Split",
            [
                actions(
                    "Pair",
                    btn("Save", "Guardar", pick("Guardado")),
                    u.vector_button(
                        btn("More", "Más", "Set(varSdOpen,!varSdOpen)", 90, "outline"),
                        "down",
                        alternate="up",
                        when="varSdOpen",
                        x="Parent.Width - 30",
                        size=15,
                        PaddingRight="=18",
                    ),
                ),
                shown(
                    child(
                        box(
                            "Options",
                            options(["Guardar copia", "Guardar y cerrar"]),
                            86,
                            gap=4,
                        )
                    ),
                    "varSdOpen",
                ),
                result(),
            ],
            "If(varSdOpen,216,116)",
        ),
    )
    add(
        "DropdownMenuNested",
        "Abre el menú y navega por dos niveles.",
        card(
            "Nested",
            [
                child(
                    u.vector_button(
                        btn(
                            "Parent",
                            '=If(varSdOpen,"Volver","Exportar")',
                            "Set(varSdOpen,!varSdOpen)",
                            120,
                            "outline",
                        ),
                        "right",
                        alternate="left",
                        when="varSdOpen",
                        x="If(varSdOpen,12,Parent.Width - 28)",
                        size=16,
                    )
                ),
                shown(
                    child(box("Formats", options(["PDF", "Excel", "CSV"]), 128, gap=4)),
                    "varSdOpen",
                ),
                result(),
            ],
            "If(varSdOpen,248,112)",
        ),
    )
    add(
        "MegaMenu",
        "Explora dos grupos de destinos en paralelo.",
        card(
            "Mega",
            [
                child(
                    u.vector_button(
                        btn("Launch", "Recursos", "Set(varSdOpen,!varSdOpen)", 120, "outline"),
                        "down",
                        alternate="up",
                        when="varSdOpen",
                        x="Parent.Width - 30",
                        size=16,
                    )
                ),
                shown(
                    child(
                        row(
                            "Groups",
                            [
                                child(
                                    box(
                                        "Group" + str(i),
                                        [title(group, "Title" + str(i))]
                                        + [
                                            button(
                                                "Link" + str(i) + str(j),
                                                v,
                                                pick(v),
                                                "ghost",
                                            )
                                            for j, v in enumerate(values)
                                        ],
                                        140,
                                    ),
                                    "Stretch",
                                    1,
                                )
                                for i, (group, values) in enumerate(
                                    [
                                        ("Trabajo", ["Proyectos", "Tareas"]),
                                        ("Equipo", ["Personas", "Permisos"]),
                                    ]
                                )
                            ],
                            148,
                        )
                    ),
                    "varSdOpen",
                ),
                result(),
            ],
            "If(varSdOpen,270,112)",
            430,
        ),
    )
    dial = btn("Fab", "", "Set(varSdOpen,!varSdOpen)", 48, "primary", 48)
    edit(
        dial,
        X="=Parent.Width - Self.Width - 20",
        Y="=Parent.Height - Self.Height - 20",
        Tooltip='="Acciones rápidas"',
        Size="=19",
        **p.radius(24),
    )
    dial = u.vector_button(dial, "plus", alternate="close", when="varSdOpen", color="white", size=22)
    flyout = card("Quick", options(["Nueva tarea", "Nueva nota", "Nuevo contacto"]), 164, 214)
    edit(
        flyout,
        X="=Parent.Width - Self.Width - 20",
        Y="=Parent.Height - Self.Height - 80",
        Visible="=varSdOpen",
        DropShadow="=DropShadow.Regular",
    )
    add(
        "SpeedDial",
        "Botón flotante inferior derecho con tres acciones. Lee varSdChoice.",
        dial,
        flyout,
    )

    def multi(k, data, h=132):
        select = state(
            "Mark",
            "=ThisItem.Title",
            "If(ThisItem.Idx in colSdChecked.RowId,RemoveIf(colSdChecked,RowId=ThisItem.Idx),Collect(colSdChecked,{RowId: ThisItem.Idx}))",
            "ThisItem.Idx in colSdChecked.RowId",
        )
        edit(
            select,
            X="=2",
            Y="=3",
            Width="=galSd" + k + ".Width - 4",
            Align="=Align.Left",
            PaddingLeft="=If(ThisItem.Idx in colSdChecked.RowId,36,12)",
            HoverFill="=If(ThisItem.Idx in colSdChecked.RowId,RGBA(45,45,45,1),RGBA(232,232,232,1))",
            PressedFill="=Self.HoverFill",
            HoverColor="=Self.Color",
            PressedColor="=Self.Color",
        )
        check = edit(
            u.glyph("Selected", "Check", 12, 18, "white"),
            Y="=btnSdMark.Y + (btnSdMark.Height - Self.Height) / 2",
            Visible="=ThisItem.Idx in colSdChecked.RowId",
            OnSelect="=Select(btnSdMark)",
        )
        # One keyboard target: the check goes under the transparent row button and the selected fill behind both
        # (pa_build icon layers), so the icon no longer forwards a click.
        check["button_icon"] = True
        frame = p.manual("conSd" + k + "Mark", [select, check], 0, 0, "galSd" + k + ".Width", 44)
        return gallery(k, u.entries(data)[1:], 44, h, [frame])

    add(
        "ActionBar",
        "Selecciona registros, limpia o archiva localmente.",
        card(
            "Bulk",
            [
                title("Solicitudes"),
                multi(
                    "Records",
                    ["Compra de equipo", "Acceso al portal", "Viaje de campo"],
                ),
                sub(
                    '=If(IsEmpty(colSdChecked),Coalesce(varSdResult,"Marca una o más filas"),"Selección · " & CountRows(colSdChecked))'
                ),
                actions(
                    "Actions",
                    btn(
                        "Clear",
                        "Limpiar",
                        "Clear(colSdChecked); Set(varSdResult,Blank())",
                        110,
                        "ghost",
                    ),
                    edit(
                        btn(
                            "Archive",
                            "Archivar",
                            'Set(varSdResult,"Archivadas · " & CountRows(colSdChecked)); Clear(colSdChecked)',
                        ),
                        DisplayMode="=If(IsEmpty(colSdChecked),DisplayMode.Disabled,DisplayMode.Edit)",
                    ),
                ),
            ],
            304,
        ),
    )
    u.section = "Vistas de registros"
    rows = 'Table({Idx: 1,Title: "Inventario",Stage: "Activo",Total: "24"},{Idx: 2,Title: "Compras",Stage: "Revisión",Total: "12"},{Idx: 3,Title: "Logística",Stage: "Activo",Total: "18"},{Idx: 4,Title: "Proyectos",Stage: "Pausa",Total: "06"})'
    for name, ts in [("TableList", 54), ("TableGrid", 130), ("CardList", 102)]:
        grid = name == "TableGrid"
        width = "galSdView.Width"
        cols = "If(Self.Width >= 290,2,1)" if grid else "1"
        if grid:
            width = "RoundDown(galSdView.Width / If(galSdView.Width >= 290,2,1),0)"
        body = [
            label("Name", "=ThisItem.Title", 14, INK, True),
            sub("=ThisItem.Stage", "Stage"),
        ]
        if name == "TableList":
            item = row(
                "Data",
                [
                    child(box("Info", body, 40, gap=0), "Center", 1),
                    child(
                        label("Total", "=ThisItem.Total", 15, INK, True, "Right"),
                        "Center",
                    ),
                ],
                ts - 6,
                pad=4,
            )
            edit(item["children"][1], Width="=48")
        else:
            item = box(
                "Data",
                body + [sub('=ThisItem.Total & " elementos"', "Amount")],
                ts - 8,
                pad=10,
                gap=3,
                frame=True,
            )
        edit(item, X="=4", Y="=3", Width="=" + width + " - 8")
        hit = u.table_target(
            "btnSdRecord",
            width,
            ts - 1,
            "Set(varSdRow,If(varSdRow=ThisItem.Idx,Blank(),ThisItem.Idx))",
            "=ThisItem.Title",
            "varSdRow=ThisItem.Idx",
        )
        if name != "TableList":
            # Follow the visible card, including per-instance size and corner overrides.
            for prop in ("X", "Y", "Width", "Height", *p.radius(0)):
                hit["props"][prop] = f"={item['name']}.{prop}"
        height = f"If(Self.Width >= 290,260,520)" if grid else str(4 * ts)
        view = gallery("View", rows, ts, height, [item, hit], WrapCount="=" + cols)
        add(
            name,
            "Selecciona por ID. "
            + {
                "TableGrid": "Tarjetas en una o dos columnas según el ancho.",
                "TableList": "Lista compacta de filas.",
                "CardList": "Tarjetas de ancho completo con detalle.",
            }[name],
            card(
                "Frame",
                [
                    title("Áreas"),
                    view,
                    sub(
                        '=If(IsBlank(varSdRow),"Selecciona un área","Área · " & LookUp('
                        + rows
                        + ",Idx=varSdRow,Title))"
                    ),
                ],
                "If(Self.Width >= 322,374,634)" if grid else 4 * ts + 114,
                410,
            ),
        )
    u.section = "Progreso e indicadores"
    ring = """=With({pct: sldSdValue.Value}, "data:image/svg+xml;utf8," & EncodeUrl("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 112 112'><circle cx='56' cy='56' r='46' fill='none' stroke='#eeeeee' stroke-width='9'/><circle cx='56' cy='56' r='46' fill='none' stroke='#171717' stroke-width='9' transform='rotate(-90 56 56)' stroke-linecap='round' stroke-dasharray='" & Text(pct * 2.890265,"0.00","en-US") & " 290'/><text x='56' y='63' text-anchor='middle' font-family='Arial' font-size='21' fill='#171717'>" & pct & "%</text></svg>"))"""
    add(
        "ProgressCircle",
        "Mueve el deslizador para actualizar el anillo SVG.",
        card(
            "Circle",
            [
                title("Capacidad"),
                child(
                    p.image("imgSdRing", ring, 0, 0, 112, 112, '=sldSdValue.Value & "%"'),
                    "Center",
                ),
                child(u.sample("Slider")),
            ],
            236,
        ),
    )
    count = timer(1400, "Set(varSdRun,false)", "varSdRun")
    add(
        "CountUpNumber",
        "Cuenta desde cero hasta la meta al pulsar Animar.",
        card(
            "Count",
            [
                sub("Operaciones"),
                label(
                    "Amount",
                    '=Text(Round(12500 * tmrSdPulse.Value / 1400,0),"#,##0")',
                    32,
                    INK,
                    True,
                ),
                button(
                    "Animate",
                    "Animar",
                    "Set(varSdRun,false); Reset(tmrSdPulse); Set(varSdRun,true)",
                ),
            ],
            168,
        ),
        count,
    )
    add(
        "ChecklistProgress",
        "Marca tareas en cualquier orden y observa el avance.",
        card(
            "Tasks",
            [
                title("Preparar entrega"),
                multi(
                    "Checklist",
                    ["Validar datos", "Adjuntar informe", "Solicitar revisión"],
                ),
                child(edit(u.sample("Progress"), Value="=CountRows(colSdChecked)*100/3")),
                sub('=CountRows(colSdChecked) & " de 3 tareas listas"'),
            ],
            278,
        ),
    )
    steps = ["Solicitud", "Revisión", "Aprobación"]
    add(
        "StepperVertical",
        "Navega por las etapas en vertical.",
        card(
            "Steps",
            [title("Etapa actual")]
            + [
                child(
                    state(
                        "Step" + str(i),
                        f"{i}   {s}",
                        f"Set(varSdStep,{i})",
                        f"Coalesce(varSdStep,1)={i}",
                    )
                )
                for i, s in enumerate(steps, 1)
            ]
            + [
                sub(
                    '=Switch(Coalesce(varSdStep,1),1,"Completa los datos",2,"Verifica los adjuntos","Confirma la decisión")'
                )
            ],
            242,
        ),
    )
    for name, names, values in [
        (
            "AnnouncementBar",
            ["Mantenimiento", "Nuevo horario", "Aviso de cierre"],
            [
                "Sábado de 9 a 11",
                "Atención hasta las 18 h",
                "Envía tus gastos el viernes",
            ],
        ),
        (
            "KpiSpotlight",
            ["Ventas", "Pedidos", "Clientes"],
            ["S/ 32 450", "284", "168"],
        ),
    ]:

        def slide(data):
            return '=Switch(Coalesce(varSdSlide,1),1,"' + data[0] + '",2,"' + data[1] + '","' + data[2] + '")'

        forward = "Set(varSdSlide,Mod(Coalesce(varSdSlide,1),3)+1)"
        add(
            name,
            "Avance manual o rotación de 5 segundos con pausa.",
            card(
                "Rotator",
                [
                    title(slide(names)),
                    label("Value", slide(values), 25 if name == "KpiSpotlight" else 14),
                    actions(
                        "Nav",
                        btn(
                            "Back",
                            "Anterior",
                            "Set(varSdSlide,Mod(Coalesce(varSdSlide,1)+1,3)+1)",
                            90,
                            "outline",
                        ),
                        btn(
                            "Auto",
                            '=If(varSdPlay,"Pausar","Iniciar")',
                            "Set(varSdPlay,!varSdPlay)",
                        ),
                        btn("Next", "Siguiente", forward, 90, "outline"),
                    ),
                ],
                176,
            ),
            timer(5000, forward, "varSdPlay", True),
        )

    u.section = "Variantes funcionales"
    for name in ["TabsCounts", "TabsVertical"]:
        vertical = name == "TabsVertical"
        opts = [
            state(
                "Tab" + str(i),
                s if vertical else s + ["  3", "  5", "  2"][i],
                f"Set(varSdTab,{i})",
                f"Coalesce(varSdTab,0)={i}",
            )
            for i, s in enumerate(["Hoy", "Semana", "Mes"])
        ]
        copy = label(
            "Summary",
            '=Switch(Coalesce(varSdTab,0),0,"Reunión de equipo",1,"Revisión de entregas","Cierre de mes")',
        )
        tabs = (
            child(
                row(
                    "Sides",
                    [
                        child(box("TabList", [child(x) for x in opts], 134, 110), "Center"),
                        child(box("Page", [copy], 134), "Center", 1),
                    ],
                    144,
                )
            )
            if vertical
            else actions("Tabs", *opts)
        )
        add(
            name,
            "Elige una vista para cambiar el contenido.",
            card(
                "Views",
                [title("Agenda"), tabs] + ([] if vertical else [copy]),
                226 if vertical else 152,
            ),
        )
    bubble = edit(
        p.text(
            "lblSdBubble",
            '=sldSdValue.Value & "%"',
            "Round((Parent.Width - 56) * sldSdValue.Value/100,0)",
            2,
            56,
            12,
            WHITE,
            "Semibold",
            "Center",
            INK,
            8,
            4,
        ),
        AutoHeight="=true",
    )
    slider = edit(u.sample("Slider"), X="=2", Y="=32", Width="=Parent.Width - 4", ShowValue="=false")
    add(
        "SliderBubble",
        "El valor sigue al control deslizante.",
        p.manual("conSdBubble", [bubble, slider], w=340, h=76),
    )
    add(
        "InputFloating",
        "La etiqueta sube al escribir y deja visible el valor.",
        p.manual(
            "conSdFloat",
            [
                edit(
                    field("Entry", "Nombre del proyecto"),
                    X="=2",
                    Y="=12",
                    Width="=Parent.Width - 4",
                    Height="=50",
                ),
                shown(
                    p.text(
                        "lblSdFloat",
                        "Nombre del proyecto",
                        12,
                        2,
                        144,
                        12,
                        MUTED,
                        fill=WHITE,
                        pad=1,
                    ),
                    "!IsBlank(txtSdEntry.Text)",
                ),
            ],
            w=330,
            h=66,
        ),
    )

    def feedback():
        return [
            title("¿Cómo fue la atención?"),
            child(u.sample("Rating")),
            sub('=If(rtgSdValue.Value<4,"¿Qué podemos mejorar?","Gracias por tu valoración")'),
            child(field("Comment", "Comentario opcional")),
        ]

    add(
        "RatingFeedback",
        "Registra una valoración y un comentario de ejemplo.",
        card(
            "Review",
            feedback()
            + [
                button(
                    "Send",
                    '=If(varSdSent,"Registrado","Registrar")',
                    "Set(varSdFeedback,{Stars: rtgSdValue.Value,NoteText: txtSdComment.Text}); Set(varSdSent,true)",
                    "primary",
                )
            ],
            266,
        ),
    )
    add(
        "ButtonBadge",
        "Incrementa el contador y marca como leído.",
        actions(
            "Counter",
            btn(
                "Inbox",
                '="Avisos  ·  " & Coalesce(varSdUnread,3)',
                "Set(varSdUnread,0)",
            ),
            btn(
                "Add",
                "Nuevo",
                "Set(varSdUnread,Coalesce(varSdUnread,3)+1)",
                100,
                "outline",
            ),
        ),
    )
    add(
        "ToggleFavorite",
        "Marca o desmarca un favorito.",
        dict(
            btn("Star", '=If(varSdStar,"Favorito","Guardar")', "Set(varSdStar,!varSdStar)", 144, "outline"),
            vector=dict(symbol="star", alternate="star", when="varSdStar", leading_gap=4),
        ),
    )
    add(
        "SwitchList",
        "Preferencias independientes por canal.",
        card(
            "Settings",
            [title("Canales"), multi("Channels", ["Correo", "Aplicación", "Mensajes"])],
            216,
        ),
    )
    u.section = "Paneles y confirmaciones"

    def panel(name, caption, kids, note, side=False):
        u.popup(name, caption, kids, 340, note, "side" if side else "center")

    def done(text="Cancelar"):
        return button("Cancel", text, close, "ghost")

    panel(
        "DrawerFilter",
        "Filtrar",
        [
            title("Filtros"),
            sub("Estado"),
            child(dropdown("Status", ["Todos", "Activo", "Pausa"], "Todos", "Estado")),
            child(field("Query", "Buscar por nombre")),
            button(
                "Apply",
                "Aplicar",
                "Set(varSdFilters,{Stage: drpSdStatus.Selected.Value,QueryText: txtSdQuery.Text}); " + close,
                "primary",
            ),
            button(
                "Clear",
                "Limpiar",
                "Reset(drpSdStatus); Reset(txtSdQuery); Set(varSdFilters,Blank())",
            ),
            done(),
        ],
        "Guarda criterios locales en varSdFilters.",
        True,
    )
    panel(
        "DrawerComments",
        "Comentarios",
        [
            title("Conversación"),
            sub('=Coalesce(varSdComments,"Aún no hay comentarios")'),
            child(field("Comment", "Escribe un comentario")),
            button(
                "Send",
                "Añadir",
                'If(!IsBlank(Trim(txtSdComment.Text)),Set(varSdComments,varSdComments & "• " & Trim(txtSdComment.Text) & Char(10)); Reset(txtSdComment))',
                "primary",
            ),
            done("Cerrar"),
        ],
        "Añade comentarios locales al panel.",
        True,
    )
    panel(
        "DrawerActions",
        "Acciones",
        [
            title("Acciones rápidas"),
            *options(["Duplicar", "Mover", "Archivar"]),
            done(),
        ],
        "Hoja inferior para elegir una acción.",
    )
    edit(
        u.library["DrawerActions"][2][1]["children"][1],
        Y="=Parent.Height - Self.Height - 8",
    )
    panel(
        "DialogUnsaved",
        "Salir del editor",
        [
            title("Cambios sin guardar"),
            sub("Puedes guardar el borrador o descartar la edición."),
            child(field("Draft", "Borrador")),
            button(
                "Keep",
                "Guardar",
                "Set(varSdSaved,txtSdDraft.Text); " + close,
                "primary",
            ),
            button("Drop", "Descartar", "Reset(txtSdDraft); " + close),
            done("Seguir editando"),
        ],
        "Guarda, conserva o descarta un borrador local.",
    )
    panel(
        "DialogConfirmText",
        "Eliminar",
        [
            title("Confirmar eliminación"),
            sub("Escribe ELIMINAR para confirmar la simulación."),
            child(field("Check", "ELIMINAR")),
            edit(
                button(
                    "Confirm",
                    "Eliminar",
                    "Set(varSdConfirmed,true); Reset(txtSdCheck); " + close,
                    "danger",
                ),
                DisplayMode='=If(IsMatch(txtSdCheck.Text,"ELIMINAR"),DisplayMode.Edit,DisplayMode.Disabled)',
            ),
            done(),
        ],
        "Confirma mediante texto exacto.",
    )
    panel(
        "DialogBulk",
        "Acción en lote",
        [
            title("Archivar en lote"),
            multi("Rows", ["Orden 101", "Orden 102", "Orden 103"]),
            edit(
                button(
                    "Apply",
                    '="Archivar (" & CountRows(colSdChecked) & ")"',
                    "ClearCollect(colSdArchived,colSdChecked); Clear(colSdChecked); " + close,
                    "primary",
                ),
                DisplayMode="=If(IsEmpty(colSdChecked),DisplayMode.Disabled,DisplayMode.Edit)",
            ),
            done(),
        ],
        "Confirma los elementos marcados en memoria.",
    )
    panel(
        "DialogProgress",
        "Procesar",
        [
            title("Preparar informe"),
            child(edit(u.sample("Progress"), Value="=tmrSdPulse.Value/40")),
            sub('=If(tmrSdPulse.Value>=4000,"Informe listo","Procesando…")'),
            done("Cerrar"),
        ],
        "Progreso de demostración de cuatro segundos.",
    )
    u.library["DialogProgress"][2].append(
        edit(timer(4000, "Set(varSdReady,true)", "varSdOpen"), Reset="=!varSdOpen")
    )
    panel(
        "DialogRating",
        "Valorar",
        feedback()
        + [
            button(
                "Send",
                "Registrar",
                "Set(varSdFeedback,{Stars: rtgSdValue.Value,NoteText: txtSdComment.Text}); " + close,
                "primary",
            ),
            done(),
        ],
        "Valoración con comentario opcional.",
    )
    u.anchored_names.add("TooltipHelp")
    u.popup(
        "TooltipHelp",
        "Ayuda",
        [
            title("Código de solicitud"),
            sub("Está en la esquina superior del comprobante. Ejemplo: OC-2048."),
            done("Entendido"),
        ],
        190,
        "Ayuda contextual con ejemplo y cierre exterior.",
        "below",
        304,
    )

    u.section = "Procesos reutilizables"
    add(
        "ApprovalCard",
        "Aprueba, rechaza o revierte una solicitud local.",
        card(
            "Request",
            [
                sub("SOLICITUD  ·  1042"),
                title("Compra de material"),
                label("Amount", "S/ 1 280,00", 24, INK, True),
                sub('=Coalesce(varSdDecision,"Pendiente de revisión")', "Status"),
                actions(
                    "Decide",
                    btn(
                        "Reject",
                        "Rechazar",
                        'Set(varSdDecision,"Rechazada")',
                        110,
                        "outline",
                    ),
                    btn("Accept", "Aprobar", 'Set(varSdDecision,"Aprobada")'),
                ),
                button("Undo", "Restablecer", "Set(varSdDecision,Blank())", "ghost"),
            ],
            278,
        ),
    )
    add(
        "TaskCard",
        "Cambia responsable y marca la tarea como terminada.",
        card(
            "Task",
            [
                sub("OPERACIONES  ·  018"),
                title("Revisar inventario"),
                child(
                    dropdown(
                        "Owner",
                        ["Sin asignar", "Elena Ruiz", "Diego Paz"],
                        "Sin asignar",
                        "Responsable",
                    )
                ),
                button(
                    "Complete",
                    '=If(varSdDone,"Reabrir","Completar tarea")',
                    "Set(varSdDone,!varSdDone)",
                    "primary",
                ),
                sub('=If(varSdDone,"Completada","En curso")', "Status"),
            ],
            230,
        ),
    )
    add(
        "FormDynamic",
        "Cambia el tipo de solicitud para mostrar los campos pertinentes.",
        card(
            "Form",
            [
                title("Nueva solicitud"),
                child(dropdown("Type", ["Acceso", "Compra"], "Acceso", "Tipo de solicitud")),
                child(field("Subject", "Asunto")),
                shown(
                    child(field("System", "Sistema de destino")),
                    'drpSdType.Selected.Value="Acceso"',
                ),
                shown(
                    child(field("Cost", "Importe estimado")),
                    'drpSdType.Selected.Value="Compra"',
                ),
                button(
                    "Save",
                    "Guardar borrador",
                    'Set(varSdDraft,{SubjectText: txtSdSubject.Text,CategoryText: drpSdType.Selected.Value,DetailText: If(drpSdType.Selected.Value="Acceso",txtSdSystem.Text,txtSdCost.Text)})',
                    "primary",
                ),
                sub(
                    '=If(IsBlank(varSdDraft.SubjectText),"Sin guardar","Guardado · " & varSdDraft.SubjectText)'
                ),
            ],
            312,
        ),
    )
    for name, mode in [("AccordionSteps", True), ("AccordionSettings", False)]:
        topics = steps if mode else ["Correo", "Avisos", "Recordatorios"]
        group = u.accordion([(t, "") for t in topics])
        body = group["children"][0]
        detail = button(
            "Option",
            (
                '=If(ThisItem.Idx=3,"Terminar","Continuar")'
                if mode
                else '=If(ThisItem.Idx in colSdPrefs.RowId,"Desactivar","Activar")'
            ),
            (
                "Set(varSdSection,Mod(ThisItem.Idx,3)+If(ThisItem.Idx=3,0,1))"
                if mode
                else "If(ThisItem.Idx in colSdPrefs.RowId,RemoveIf(colSdPrefs,RowId=ThisItem.Idx),Collect(colSdPrefs,{RowId: ThisItem.Idx}))"
            ),
            "secondary",
        )
        body["children"][1] = shown(detail, "varSdSection=ThisItem.Idx")
        # 2 px of padding keeps the option button's focus ring whole at the body edges.
        edit(body, Height="=If(varSdSection=ThisItem.Idx,90,49)", PaddingTop="=2", PaddingBottom="=2",
             PaddingLeft="=2", PaddingRight="=2")
        edit(group, Height="=194")
        add(
            name,
            "Expande cada grupo para "
            + ("avanzar a la etapa siguiente." if mode else "cambiar una preferencia independiente."),
            group,
        )
    u.section = "Correo HTML"
    for key, html in emails.items():
        viewer = ctl(
            "HtmlViewer",
            "htmSdPreview",
            430,
            HtmlText='="' + html.replace('"', '""') + '"',
            AutoHeight="=false",
            PaddingLeft="=0",
            PaddingRight="=0",
            PaddingTop="=0",
            PaddingBottom="=0",
        )
        add(
            key,
            "Vista previa HTML local sin envío. Usa la propiedad HtmlText como cuerpo del correo.",
            card("Email", [child(viewer)], 466, 440),
        )
    u.section = "Estructuras de pantalla"
    for shell in shells:
        split = shell == "ShellSplit"
        mobile = shell == "ShellMobile"
        portal = shell == "ShellPortal"
        side = shell in ("ShellSidebar", "ShellCollapsible")
        links = ["Inventario", "Compras", "Logística"] if split else ["Inicio", "Proyectos", "Equipo"]
        if mobile or split:
            choices = []
            for i, txt in enumerate(links):
                item = state(
                    "Choice" + str(i),
                    txt,
                    f"Set(varSdPage,{i})",
                    f"Coalesce(varSdPage,0)={i}",
                )
                choices.append(child(item, "Center", 1))
            bar = child(row("Tabs", choices, 50, pad=5))
        if mobile:
            profile = u.account_target("Set(varSdOpen,true)")
            edit(profile, Width="=If(Parent.Width<500,76,208)")
            head = child(
                row(
                    "Header",
                    [
                        child(box("Brand", [title("Espacio de trabajo")], 40), "Center", 1),
                        profile,
                    ],
                    64,
                    pad=4,
                )
            )
        if split or mobile:
            page = (
                '=Switch(Coalesce(varSdPage,0),0,"' + links[0] + '",1,"' + links[1] + '","' + links[2] + '")'
            )
        else:
            page = '=Coalesce(varSdDestination,"' + ("Servicios" if portal else "Inicio") + '")'
        if split:
            detail = '=Switch(Coalesce(varSdPage,0),0,"24 elementos · Activo",1,"12 elementos · En revisión","18 elementos · Activo")'
        else:
            detail = (
                "=Switch("
                + page[1:]
                + ',"Inicio","Consulta el estado de tus solicitudes.","Servicios","Busca un servicio o elige una opción.","Nuevo proyecto","Define el alcance del proyecto.","Miembros","Gestiona a los responsables.","Recientes","Revisa las entregas pendientes.","Espacio de trabajo · " & '
                + page[1:]
                + ")"
            )
        content = [label("Page", page, 24, INK, True), sub(detail)]
        if split:
            content.insert(0, shown(bar, "!conSdRecords.Visible"))
            content.insert(0, sub('=Coalesce(varSdDestination,"Inicio") & "  /  Registros"', "Path"))
        if portal:
            content += [
                child(field("Search", "Buscar servicio")),
                gallery(
                    "Services",
                    'Filter(["Accesos","Equipos","Vacaciones","Soporte"],IsBlank(txtSdSearch.Text) || txtSdSearch.Text in Value)',
                    46,
                    184,
                    [
                        edit(
                            btn(
                                "Service",
                                "=ThisItem.Value",
                                "Set(varSdService,ThisItem.Value)",
                                "galSdServices.Width - 6",
                                "outline",
                            ),
                            X="=2",
                            Y="=3",
                        )
                    ],
                ),
                sub('=Coalesce(varSdService,"Elige un servicio")', "Selection"),
            ]
        else:
            content += [
                child(
                    card(
                        "Summary",
                        [
                            title("Actividad reciente", "Recent"),
                            sub(
                                "=Switch("
                                + page[1:]
                                + ',"Inventario","Revisión de existencias","Compras","Solicitud de presupuesto","Logística","Asignación de rutas","Inicio","Solicitud de presupuesto","Última actualización · " & '
                                + page[1:]
                                + ")",
                                "Activity",
                            ),
                            button(
                                "Inspect",
                                '=If(varSdShow,"Ocultar detalle","Ver detalle")',
                                "Set(varSdShow,!varSdShow)",
                                "outline",
                            ),
                            shown(
                                sub('="Responsable · " & User().FullName', "Owner"),
                                "varSdShow",
                            ),
                        ],
                        "If(varSdShow,190,146)",
                    )
                )
            ]
        main = child(
            p.auto(
                "conSdContent",
                [*content, p.scroll_end("rctSdContentEnd", 4)],
                "V",
                14,
                pad=(20, 20, 2, 20),
                align="Stretch",
                fill=SOFT,
                extra={"LayoutOverflowY": "=LayoutOverflow.Scroll"},
            ),
            "Stretch",
            1,
        )
        if mobile:
            root = p.auto(
                "conSdShell",
                [head, main, bar],
                "V",
                x=0,
                y=0,
                w="Parent.Width",
                h="Parent.Height",
                align="Stretch",
                fill=WHITE,
            )
        else:
            # Keep overlays above the workspace and leave its hit targets unobstructed when closed.
            if side:
                rail = u.sidebar(shell == "ShellCollapsible")
                edit(rail, X="=1", Y="=1", Height="=Parent.Height - 2")
                layers = [rail]
                left, top = "conSdSidebar.Width + 2", "0"
            else:
                layers = list(u.navigation())
                edit(layers[0], X="=1", Y="=1", Width="=Parent.Width - 2")
                left, top = "0", "conSdHeader.Height + 1"
                if split:
                    records = [sub("REGISTROS", "Section")]
                    for i, txt in enumerate(links):
                        item = state(
                            "Record" + str(i), txt, f"Set(varSdPage,{i})", f"Coalesce(varSdPage,0)={i}"
                        )
                        records.append(
                            child(
                                edit(
                                    item,
                                    Align="=Align.Left",
                                    PaddingLeft="=14",
                                    HoverColor="=Self.Color",
                                    HoverFill="=ColorFade(Self.Fill,-0.08)",
                                )
                            )
                        )
                    master = p.auto(
                        "conSdRecords",
                        records,
                        "V",
                        6,
                        x=0,
                        y=top,
                        w=224,
                        h="Parent.Height - Self.Y",
                        pad=(20, 12, 20, 12),
                        align="Stretch",
                        fill=WHITE,
                        extra={"Visible": "=Parent.Width >= 944"},
                    )
                    layers.insert(0, master)
                    left = "If(conSdRecords.Visible,conSdRecords.Width,0)"
            for prop in (
                "AlignInContainer",
                "FillPortions",
                "LayoutMinWidth",
                "LayoutMinHeight",
            ):
                main["props"].pop(prop, None)
            edit(
                main,
                X="=" + left,
                Y="=" + top,
                Width="=Max(1,Parent.Width - Self.X)",
                Height="=Max(1,Parent.Height - Self.Y)",
            )
            root = p.manual(
                "conSdShell",
                [main, *layers],
                0,
                0,
                "Parent.Width",
                "Parent.Height",
                fill=WHITE,
            )
        add(
            shell,
            "Estructura adaptable de pantalla. Sustituye el contenido y los destinos de ejemplo.",
            root,
            *([u.user_menu()[1]] if mobile else []),
        )


def mail(body):
    return (
        "<div style='font:14px Arial,sans-serif;color:#171717;max-width:560px;margin:auto'>" + body + "</div>"
    )


def action(path, caption):
    return f"<a href='https://example.com/{path}' style='display:inline-block;padding:11px 18px;background:#171717;color:#fff;border-radius:7px;text-decoration:none;font-weight:bold'>{caption}</a>"


def order():
    lines = [("Teclado", 2, 90), ("Monitor", 1, 620)]
    # Spacing rhythm: a compact header, airier item rows, more room before the total and the closing line.
    head_style = "padding:10px 12px;border-bottom:1px solid #e5e5e5;font-size:12px;color:#525252;font-weight:600"
    row_style = "padding:14px 12px;border-bottom:1px solid #e5e5e5"

    def cells(values, tag, style):
        return "".join(
            f"<{tag} align='{'right' if i else 'left'}' style='{style}'>{v}</{tag}>" for i, v in enumerate(values)
        )

    rows = "".join(
        "<tr>" + cells([name, qty, f"S/ {price}", f"S/ {qty*price}"], "td", row_style) + "</tr>"
        for name, qty, price in lines
    )
    total = sum(qty * price for _, qty, price in lines)
    return mail(
        "<div style='font-size:12px;color:#666'>COMPRAS &nbsp; / &nbsp; OC-208</div>"
        "<h2 style='margin:8px 0 24px;font-size:23px'>Detalle del pedido</h2>"
        "<table width='100%' cellspacing='0' style='font:13px Arial,sans-serif;color:#171717'>"
        "<tr style='background:#f5f5f5'>"
        + cells(["Artículo", "Cant.", "P. unit.", "Subtotal"], "th", head_style)
        + "</tr>"
        + rows
        + "<tr><td colspan='3' style='padding:20px 12px 0'><b>Total del pedido</b></td>"
        f"<td align='right' style='padding:20px 12px 0;font-size:18px'><b>S/ {total}</b></td></tr></table>"
        "<p style='margin:32px 0 0;color:#525252'>Te avisaremos cuando puedas recoger tu pedido.</p>"
    )


emails = {
    "EmailLineItems": order(),
    "EmailTicket": mail(
        "<div style='padding:6px 0;color:#666;font-size:12px'>INC-432 &nbsp; <span style='background:#fef3c7;color:#854d0e;border-radius:15px;padding:4px 10px'><b>En revisión</b></span></div>"
        "<h2 style='margin:12px 0;font-size:22px'>Acceso al portal</h2>"
        "<div style='font-size:13px;color:#525252'>Mesa de ayuda &nbsp; · &nbsp; Prioridad media</div>"
        "<h3 style='font-size:14px;margin:24px 0 12px'>Historial del ticket</h3>"
        "<div style='border-left:2px solid #d4d4d4;padding-left:12px;line-height:1.6'><b>10:20</b> &nbsp; Soporte revisa tus permisos.<br><b>09:45</b> &nbsp; Recibimos tu solicitud.</div>"
        "<p style='margin:22px 0 12px'>" + action("tickets/INC-432", "Ver ticket") + "</p>"
        "<small style='color:#525252'>Responde a este correo para añadir información.</small>"
    ),
    "EmailReminder": mail(
        "<div style='text-align:center;padding:8px 0'>"
        "<table role='presentation' align='center' cellspacing='0' style='margin:0 auto;border:1px solid #ddd;border-radius:10px;font:14px Arial,sans-serif'>"
        "<tr><td align='center' style='background:#171717;color:white;padding:5px 18px;border-radius:9px 9px 0 0;font-size:11px'>ABRIL</td></tr>"
        "<tr><td align='center' style='padding:6px;font-size:30px'><b>30</b></td></tr></table>"
        "<h2 style='font-size:22px;margin:18px 0 8px'>Revisión pendiente</h2>"
        "<b>Vence hoy a las 17:00</b>"
        "<p style='color:#525252;line-height:1.5;margin:16px auto;max-width:290px'>Operaciones necesita tu aprobación para cerrar el informe mensual.</p>"
        + action("solicitudes/018", "Revisar informe")
        + "</div>"
    ),
}
