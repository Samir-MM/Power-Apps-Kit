# Componentes de Power Apps

[Abrir el catálogo para copiar YAML y registrar pruebas](Catalogo.html)

Cada enlace abre una lista de controles. Copia el archivo completo y pégalo en el lienzo de una pantalla vacía. Usa Vista previa para interactuar. Prueba un archivo por pantalla, ya que los ejemplos pueden ocupar el mismo espacio. Para repetir una pieza usa una instancia nueva desde la skill.

[Demo de Button, Alert y Drawer](Demo.pa.yaml) se pega en la vista de árbol. Configura el diseño como Adaptable. Los datos son locales y de ejemplo.

Referencias de diseño de [shadcn/ui](https://ui.shadcn.com/docs/components). Las plantillas usan controles de Power Apps, con diferencias visuales y de interacción respecto a la web.


## Básicos

| Nº | Componente | Prueba |
|---|---|---|
| 1 | [Card](Card.pa.yaml) | scrKitTest8 · Tarjeta de meta diaria. |
| 2 | [Button](Button.pa.yaml) | scrKitTest2 · Pulsa Continuar. |
| 3 | [Alert](Alert.pa.yaml) | scrKitTest8 · Aviso con icono y descripción. |
| 4 | [Drawer](Drawer.pa.yaml) | scrKitTest1 · Ábrelo, ajusta la meta y guarda o cancela. |
| 5 | [DrawerBottom](DrawerBottom.pa.yaml) | scrKitTest1 · Abre el panel inferior y prueba Guardar, Cancelar y pulsar fuera. |
| 6 | [DrawerRight](DrawerRight.pa.yaml) | scrKitTest1 · Abre el panel derecho y prueba Guardar, Cancelar y pulsar fuera. |
| 7 | [DrawerLeft](DrawerLeft.pa.yaml) | scrKitTest1 · Abre el panel izquierdo y prueba Guardar, Cancelar y pulsar fuera. |
| 8 | [ButtonOutline](ButtonOutline.pa.yaml) | scrKitTest2 · Prueba el estado al pasar el cursor y pulsar. |
| 9 | [ButtonSecondary](ButtonSecondary.pa.yaml) | scrKitTest2 · Prueba el estado al pasar el cursor y pulsar. |
| 10 | [ButtonDestructive](ButtonDestructive.pa.yaml) | scrKitTest2 · Prueba el estado al pasar el cursor y pulsar. |
| 11 | [ButtonGhost](ButtonGhost.pa.yaml) | scrKitTest2 · Prueba el estado al pasar el cursor y pulsar. |
| 12 | [ButtonIcon](ButtonIcon.pa.yaml) | scrKitTest2 · Pulsa el botón de agregar. |
| 13 | [ButtonGroup](ButtonGroup.pa.yaml) | scrKitTest2 · Prueba las dos acciones. |
| 14 | [Badge](Badge.pa.yaml) | scrKitTest2 · Etiqueta de estado solo con texto. Status añade un punto de color. |
| 15 | [BadgeSecondary](BadgeSecondary.pa.yaml) | scrKitTest2 · Etiqueta de estado. |
| 16 | [BadgeDestructive](BadgeDestructive.pa.yaml) | scrKitTest2 · Etiqueta de estado. |
| 17 | [Status](Status.pa.yaml) | scrKitTest2 · Etiqueta de estado con un punto de color delante del texto. Badge no lleva punto. |
| 18 | [Separator](Separator.pa.yaml) | scrKitTest8 · Divisor horizontal. |
| 19 | [Label](Label.pa.yaml) | scrKitTest8 · Etiqueta de campo. |
| 20 | [Typography](Typography.pa.yaml) | scrKitTest8 · Jerarquía de título, cuerpo y ayuda. |
| 21 | [Kbd](Kbd.pa.yaml) | scrKitTest8 · Indicador visual de atajo. |
| 22 | [Avatar](Avatar.pa.yaml) | scrKitTest2 · Iniciales del usuario actual. |
| 23 | [Spinner](Spinner.pa.yaml) | scrKitTest7 · Indicador de carga. |
| 24 | [Progress](Progress.pa.yaml) | scrKitTest7 · Vincula Value al avance real. |
| 25 | [Skeleton](Skeleton.pa.yaml) | scrKitTest8 · Marcador de carga estático. |
| 26 | [Empty](Empty.pa.yaml) | scrKitTest8 · Prueba la acción del estado vacío. |
| 27 | [AlertDestructive](AlertDestructive.pa.yaml) | scrKitTest8 · Mensaje de error en línea. |
| 28 | [Toast](Toast.pa.yaml) | scrKitTest2 · Crea un evento local. Apila hasta tres avisos durante 5 segundos. Deshacer elimina el evento y × solo cierra el aviso. |

## Formularios

| Nº | Componente | Prueba |
|---|---|---|
| 29 | [Input](Input.pa.yaml) | scrKitTest3 · Escribe texto. |
| 30 | [Password](Password.pa.yaml) | scrKitTest3 · Escribe una contraseña de prueba. |
| 31 | [Textarea](Textarea.pa.yaml) | scrKitTest3 · Escribe varias líneas. |
| 32 | [SearchInput](SearchInput.pa.yaml) | scrKitTest3 · Escribe y limpia la búsqueda. |
| 33 | [InputGroup](InputGroup.pa.yaml) | scrKitTest3 · Introduce un monto en soles. |
| 34 | [Field](Field.pa.yaml) | scrKitTest3 · Escribe un correo incorrecto y corrígelo. |
| 35 | [NumberInput](NumberInput.pa.yaml) | scrKitTest3 · Incrementa o reduce la cantidad. |
| 36 | [Select](Select.pa.yaml) | scrKitTest3 · Elige un estado. Desplegable moderno con aspecto shadcn; NativeSelect conserva el menú que dibuja la plataforma. |
| 37 | [Combobox](Combobox.pa.yaml) | scrKitTest3 · Busca y selecciona opciones. |
| 38 | [ComboboxMultiple](ComboboxMultiple.pa.yaml) | scrKitTest3 · Busca y selecciona opciones. |
| 39 | [Checkbox](Checkbox.pa.yaml) | scrKitTest4 · Marca o desmarca la casilla. |
| 40 | [Switch](Switch.pa.yaml) | scrKitTest4 · Activa o desactiva las notificaciones. |
| 41 | [RadioGroup](RadioGroup.pa.yaml) | scrKitTest4 · Selecciona una prioridad. |
| 42 | [Slider](Slider.pa.yaml) | scrKitTest4 · Arrastra para cambiar el valor. |
| 43 | [Rating](Rating.pa.yaml) | scrKitTest4 · Selecciona de una a cinco estrellas. |
| 44 | [DatePicker](DatePicker.pa.yaml) | scrKitTest3 · Elige una fecha. |
| 45 | [DateRangePicker](DateRangePicker.pa.yaml) | scrKitTest3 · El final queda limitado por la fecha inicial. |
| 46 | [FileUpload](FileUpload.pa.yaml) | scrKitTest4 · Adjunta y retira archivos locales. Sin almacenamiento. Acepta varios archivos; Attachment se limita a uno con su propio título. |
| 47 | [FormSection](FormSection.pa.yaml) | scrKitTest4 · Rellena el nombre y el estado. |

## Navegación e interacción

| Nº | Componente | Prueba |
|---|---|---|
| 48 | [Toggle](Toggle.pa.yaml) | scrKitTest2 · Pulsa dos veces para alternar. |
| 49 | [Tooltip](Tooltip.pa.yaml) | scrKitTest2 · Pasa el cursor o pulsa para leer la ayuda. |
| 50 | [Breadcrumb](Breadcrumb.pa.yaml) | scrKitTest2 · Pulsa una ruta anterior. |
| 51 | [Tabs](Tabs.pa.yaml) | scrKitTest5 · Cambia de pestaña y revisa el contenido. |
| 52 | [TabsSegmented](TabsSegmented.pa.yaml) | scrKitTest5 · Alterna la escala del informe. |
| 53 | [Sidebar](Sidebar.pa.yaml) | scrKitTest5 · Cambia de espacio, despliega proyectos y abre tu perfil. |
| 54 | [ScrollArea](ScrollArea.pa.yaml) | scrKitTest5 · Desplázate por las ocho opciones. |
| 55 | [NavigationMenu](NavigationMenu.pa.yaml) | scrKitTest5 · Barra superior con logo, enlaces, submenús, notificaciones y acción principal. |
| 56 | [Collapsible](Collapsible.pa.yaml) | scrKitTest1 · Abre y cierra pedido, entrega y pago de forma independiente. |
| 57 | [Accordion](Accordion.pa.yaml) | scrKitTest1 · Alterna las tres preguntas y cierra la sección activa. |
| 58 | [Pagination](Pagination.pa.yaml) | scrKitTest5 · Recorre las cinco páginas. |
| 59 | [Carousel](Carousel.pa.yaml) | scrKitTest5 · Avanza y retrocede entre tres fichas. |
| 60 | [Stepper](Stepper.pa.yaml) | scrKitTest5 · Cambia de etapa y verifica el progreso. |

## Ventanas y menús

| Nº | Componente | Prueba |
|---|---|---|
| 61 | [Dialog](Dialog.pa.yaml) | scrKitTest1 · Escribe un nombre y guarda en memoria. |
| 62 | [AlertDialog](AlertDialog.pa.yaml) | scrKitTest1 · Confirma o cancela. No borra datos. |
| 63 | [Sheet](Sheet.pa.yaml) | scrKitTest1 · Abre el panel lateral y elige un estado. |
| 64 | [DropdownMenu](DropdownMenu.pa.yaml) | scrKitTest8 · Elige una acción simulada o pulsa fuera. |
| 65 | [Popover](Popover.pa.yaml) | scrKitTest8 · Activa la casilla o pulsa fuera. |
| 66 | [Command](Command.pa.yaml) | scrKitTest1 · Filtra comandos y selecciona uno. |

## Datos y seguimiento

| Nº | Componente | Prueba |
|---|---|---|
| 67 | [Table](Table.pa.yaml) | scrKitTest6 · Tabla de tres registros. |
| 68 | [DataTable](DataTable.pa.yaml) | scrKitTest6 · Busca, ordena y pulsa una fila. |
| 69 | [FilterBar](FilterBar.pa.yaml) | scrKitTest6 · Filtra la lista por estado. |
| 70 | [Item](Item.pa.yaml) | scrKitTest5 · Fila con una acción de detalle. |
| 71 | [DataCard](DataCard.pa.yaml) | scrKitTest6 · Ficha del proyecto con detalle. |
| 72 | [KpiCard](KpiCard.pa.yaml) | scrKitTest6 · Personaliza el importe y su variación. |
| 73 | [Timeline](Timeline.pa.yaml) | scrKitTest6 · Historial de cambios. |
| 74 | [BarChart](BarChart.pa.yaml) | scrKitTest7 · Serie mensual de ejemplo. |
| 75 | [LineChart](LineChart.pa.yaml) | scrKitTest7 · Serie mensual de ejemplo. |
| 76 | [PieChart](PieChart.pa.yaml) | scrKitTest7 · Distribución de ventas por canal. |

## Patrones adicionales

| Nº | Componente | Prueba |
|---|---|---|
| 77 | [InputOTP](InputOTP.pa.yaml) | scrKitTest3 · Valida seis dígitos de ejemplo, sin autenticación. |
| 78 | [Message](Message.pa.yaml) | scrKitTest8 · Mensaje en un hilo de actividad. |
| 79 | [CodeBlock](CodeBlock.pa.yaml) | scrKitTest8 · Ejemplo estático de Power Fx. |
| 80 | [AvatarGroup](AvatarGroup.pa.yaml) | scrKitTest2 · Iniciales de ejemplo en una galería. |
| 81 | [ImageUpload](ImageUpload.pa.yaml) | scrKitTest4 · Selecciona una imagen local y comprueba la vista previa. |
| 82 | [FormWizard](FormWizard.pa.yaml) | scrKitTest4 · Escribe un nombre, elige el estado y revisa el resumen. |
| 83 | [Calendar](Calendar.pa.yaml) | scrKitTest7 · Navega entre meses. Para elegir fechas usa DatePicker. |
| 84 | [AreaChart](AreaChart.pa.yaml) | scrKitTest7 · Serie de seis meses en SVG. |
| 85 | [FilterPanel](FilterPanel.pa.yaml) | scrKitTest6 · Combina búsqueda y estado. Restablece ambos filtros. |

## Adjuntos, menús y encuestas

| Nº | Componente | Prueba |
|---|---|---|
| 86 | [Attachment](Attachment.pa.yaml) | scrKitTest9 · Adjunta un archivo y quítalo con el control nativo. Solo se conserva localmente. A diferencia de FileUpload, admite un único archivo. |
| 87 | [DropdownMenuRow](DropdownMenuRow.pa.yaml) | scrKitTest9 · Pulsa los tres puntos para abrir las acciones del registro. |
| 88 | [HoverCard](HoverCard.pa.yaml) | scrKitTest9 · Se abre con un clic, no al pasar el cursor: Power Apps no tiene hover. Pulsa fuera para cerrar. |
| 89 | [Menubar](Menubar.pa.yaml) | scrKitTest9 · Abre Archivo, Editar o Ver. Repite la pulsación para cerrar. Las acciones son de ejemplo. |
| 90 | [Questionnaire](Questionnaire.pa.yaml) | scrKitTest9 · Selecciona una respuesta y envíala en memoria. |

## Variantes de acciones y estados

| Nº | Componente | Prueba |
|---|---|---|
| 91 | [ButtonTransparent](ButtonTransparent.pa.yaml) | scrKitTest10 · Comprueba el color al pasar el cursor y pulsar. |
| 92 | [ButtonLink](ButtonLink.pa.yaml) | scrKitTest10 · Comprueba el color al pasar el cursor y pulsar. |
| 93 | [ButtonDisabled](ButtonDisabled.pa.yaml) | scrKitTest10 · Estado estático, sin temporizador. |
| 94 | [ButtonLoading](ButtonLoading.pa.yaml) | scrKitTest10 · Estado estático, sin temporizador. |
| 95 | [ButtonWithIcon](ButtonWithIcon.pa.yaml) | scrKitTest10 · Comprueba el color al pasar el cursor y pulsar. |
| 96 | [ButtonSmall](ButtonSmall.pa.yaml) | scrKitTest10 · Botón de 32 px. |
| 97 | [ButtonLarge](ButtonLarge.pa.yaml) | scrKitTest10 · Botón de 44 px. |
| 98 | [AlertSuccess](AlertSuccess.pa.yaml) | scrKitTest10 · Aviso de estado con título y detalle. |
| 99 | [BadgeSuccess](BadgeSuccess.pa.yaml) | scrKitTest10 · Estado con texto y color. |
| 100 | [ToastSuccess](ToastSuccess.pa.yaml) | scrKitTest10 · Aviso flotante con icono y cierre automático en 5 segundos. |
| 101 | [AlertWarning](AlertWarning.pa.yaml) | scrKitTest10 · Aviso de estado con título y detalle. |
| 102 | [BadgeWarning](BadgeWarning.pa.yaml) | scrKitTest10 · Estado con texto y color. |
| 103 | [ToastWarning](ToastWarning.pa.yaml) | scrKitTest10 · Aviso flotante con icono y cierre automático en 5 segundos. |
| 104 | [AlertInfo](AlertInfo.pa.yaml) | scrKitTest10 · Aviso de estado con título y detalle. |
| 105 | [BadgeInfo](BadgeInfo.pa.yaml) | scrKitTest10 · Estado con texto y color. |
| 106 | [ToastInfo](ToastInfo.pa.yaml) | scrKitTest10 · Aviso flotante con icono y cierre automático en 5 segundos. |
| 107 | [ToastError](ToastError.pa.yaml) | scrKitTest10 · Aviso de error con cierre automático en 5 segundos. |
| 108 | [BadgeOutline](BadgeOutline.pa.yaml) | scrKitTest10 · Etiqueta sin fondo. |
| 109 | [BadgeGhost](BadgeGhost.pa.yaml) | scrKitTest10 · Etiqueta sin fondo. |
| 110 | [CardMuted](CardMuted.pa.yaml) | scrKitTest11 · Superficie secundaria sin borde. |
| 111 | [ItemMuted](ItemMuted.pa.yaml) | scrKitTest11 · Superficie secundaria sin borde. |
| 112 | [EmptyMuted](EmptyMuted.pa.yaml) | scrKitTest11 · Superficie secundaria sin borde. |
| 113 | [MessageMuted](MessageMuted.pa.yaml) | scrKitTest11 · Superficie secundaria sin borde. |
| 114 | [CardAction](CardAction.pa.yaml) | scrKitTest11 · Tarjeta con acción inferior. |
| 115 | [ProgressLabel](ProgressLabel.pa.yaml) | scrKitTest10 · Vincula el porcentaje al valor de la barra. |

## Variantes de entrada y selección

| Nº | Componente | Prueba |
|---|---|---|
| 116 | [InputMuted](InputMuted.pa.yaml) | scrKitTest12 · Campo sobre fondo secundario. |
| 117 | [InputDisabled](InputDisabled.pa.yaml) | scrKitTest12 · Campo deshabilitado. |
| 118 | [TextareaMuted](TextareaMuted.pa.yaml) | scrKitTest12 · Campo sobre fondo secundario. |
| 119 | [TextareaDisabled](TextareaDisabled.pa.yaml) | scrKitTest12 · Campo deshabilitado. |
| 120 | [SelectMuted](SelectMuted.pa.yaml) | scrKitTest12 · Campo sobre fondo secundario. |
| 121 | [SelectDisabled](SelectDisabled.pa.yaml) | scrKitTest12 · Campo deshabilitado. |
| 122 | [FieldInvalid](FieldInvalid.pa.yaml) | scrKitTest12 · Corrige el correo para quitar el error. |
| 123 | [PasswordReveal](PasswordReveal.pa.yaml) | scrKitTest12 · Muestra u oculta la contraseña. |
| 124 | [RadioGroupVertical](RadioGroupVertical.pa.yaml) | scrKitTest12 · Elige una prioridad. |
| 125 | [SwitchCard](SwitchCard.pa.yaml) | scrKitTest12 · Activa y desactiva las notificaciones. |
| 126 | [CheckboxCard](CheckboxCard.pa.yaml) | scrKitTest12 · Activa y desactiva las notificaciones. |
| 127 | [QuestionnaireMultiple](QuestionnaireMultiple.pa.yaml) | scrKitTest9 · Marca varias respuestas y envía la selección. |
| 128 | [AttachmentMultiple](AttachmentMultiple.pa.yaml) | scrKitTest9 · Adjunta hasta cinco archivos y revisa el contador. |

## Variantes de navegación

| Nº | Componente | Prueba |
|---|---|---|
| 129 | [AccordionMultiple](AccordionMultiple.pa.yaml) | scrKitTest11 · Abre varias respuestas a la vez y vuelve a cerrarlas. |
| 130 | [SheetLeft](SheetLeft.pa.yaml) | scrKitTest11 · Abre el panel izquierdo y prueba los filtros. |
| 131 | [SheetTop](SheetTop.pa.yaml) | scrKitTest11 · Abre el panel superior y prueba los filtros. |
| 132 | [SheetBottom](SheetBottom.pa.yaml) | scrKitTest11 · Abre el panel inferior y prueba los filtros. |
| 133 | [ToggleGhost](ToggleGhost.pa.yaml) | scrKitTest11 · Alterna el fondo sin borde. |
| 134 | [DialogInfo](DialogInfo.pa.yaml) | scrKitTest11 · Abre y cierra el detalle. |
| 135 | [DialogForm](DialogForm.pa.yaml) | scrKitTest9 · Formulario centrado. Guarda en memoria y vuelve a abrir. Cancelar y pulsar fuera descartan los cambios. |

## Navegación ampliada

| Nº | Componente | Prueba |
|---|---|---|
| 136 | [UserMenu](UserMenu.pa.yaml) | scrKitTest13 · Perfil con rol, correo, tema claro u oscuro y salida de la aplicación. |
| 137 | [WhatsNew](WhatsNew.pa.yaml) | scrKitTest13 · Botón de novedades con la versión actual; abre la lista de versiones con sus cambios. Va arriba a la derecha. |
| 138 | [NavigationMenuDropdown](NavigationMenuDropdown.pa.yaml) | scrKitTest13 · Mismo menú superior que NavigationMenu (submenús, avisos y acción principal); existe como entrada aparte para el caso con desplegables. |
| 139 | [SidebarCollapsible](SidebarCollapsible.pa.yaml) | scrKitTest13 · Barra lateral compacta con grupos y perfil. |
| 140 | [PaginationNumbered](PaginationNumbered.pa.yaml) | scrKitTest13 · Paginación directa y anterior o siguiente entre cinco páginas. |
| 141 | [SkeletonList](SkeletonList.pa.yaml) | scrKitTest13 · Tres filas de carga estática con avatar y dos líneas. |

## Conversación y actividad

| Nº | Componente | Prueba |
|---|---|---|
| 142 | [Bubble](Bubble.pa.yaml) | scrKitTest14 · Burbujas entrantes y salientes. |
| 143 | [Marker](Marker.pa.yaml) | scrKitTest14 · Separador de conversación con fecha. |
| 144 | [MessageScroller](MessageScroller.pa.yaml) | scrKitTest14 · Ver historial muestra ocho mensajes. Ir al final muestra los cuatro últimos. Sin seguimiento de streaming. |
| 145 | [Trace](Trace.pa.yaml) | scrKitTest14 · Expande las etapas de una operación simulada para inspeccionar el resultado. |

## Adaptaciones de diseño

| Nº | Componente | Prueba |
|---|---|---|
| 146 | [AspectRatio](AspectRatio.pa.yaml) | scrKitTest13 · Imagen adaptable en proporción 16 a 9. Cambia el ancho para comprobarla. |
| 147 | [NativeSelect](NativeSelect.pa.yaml) | scrKitTest13 · Selector de idioma nativo de Power Apps mediante ModernDropdown. El menú lo dibuja la plataforma. A diferencia de Select, no replica el aspecto shadcn del menú. |
| 148 | [Resizable](Resizable.pa.yaml) | scrKitTest14 · Ajusta el ancho del panel izquierdo con botones en lugar de arrastrar. |

## Captura y selección

| Nº | Componente | Prueba |
|---|---|---|
| 149 | [PeoplePicker](PeoplePicker.pa.yaml) | scrKitTest15 · Busca y selecciona un responsable del directorio de ejemplo. |
| 150 | [UserChip](UserChip.pa.yaml) | scrKitTest15 · Quita y vuelve a añadir a la persona. |
| 151 | [TimePicker](TimePicker.pa.yaml) | scrKitTest15 · Hora de 24 horas con precisión de un minuto. Usa las dos propiedades Selected.Value. |
| 152 | [PhoneInput](PhoneInput.pa.yaml) | scrKitTest15 · Selecciona prefijo y valida de 7 a 12 dígitos. |
| 153 | [CurrencyInput](CurrencyInput.pa.yaml) | scrKitTest15 · Importe con formato local y cambio de divisa sin conversión. |
| 154 | [SignaturePad](SignaturePad.pa.yaml) | scrKitTest15 · Dibuja, borra y revisa la firma en memoria con PenInput.Image. |

## Acciones y navegación

| Nº | Componente | Prueba |
|---|---|---|
| 155 | [SplitButton](SplitButton.pa.yaml) | scrKitTest16 · Elige cómo guardar o pulsa la acción principal. |
| 156 | [DropdownMenuNested](DropdownMenuNested.pa.yaml) | scrKitTest16 · Abre el menú y navega por dos niveles. |
| 157 | [MegaMenu](MegaMenu.pa.yaml) | scrKitTest16 · Explora dos grupos de destinos en paralelo. |
| 158 | [SpeedDial](SpeedDial.pa.yaml) | scrKitTest16 · Botón flotante inferior derecho con tres acciones. Lee varSdChoice. |
| 159 | [ActionBar](ActionBar.pa.yaml) | scrKitTest16 · Selecciona registros, limpia o archiva localmente. |

## Vistas de registros

| Nº | Componente | Prueba |
|---|---|---|
| 160 | [TableList](TableList.pa.yaml) | scrKitTest17 · Selecciona por ID. Lista compacta de filas. |
| 161 | [TableGrid](TableGrid.pa.yaml) | scrKitTest17 · Selecciona por ID. Tarjetas en una o dos columnas según el ancho. |
| 162 | [CardList](CardList.pa.yaml) | scrKitTest17 · Selecciona por ID. Tarjetas de ancho completo con detalle. |

## Progreso e indicadores

| Nº | Componente | Prueba |
|---|---|---|
| 163 | [ProgressCircle](ProgressCircle.pa.yaml) | scrKitTest18 · Mueve el deslizador para actualizar el anillo SVG. |
| 164 | [CountUpNumber](CountUpNumber.pa.yaml) | scrKitTest18 · Cuenta desde cero hasta la meta al pulsar Animar. |
| 165 | [ChecklistProgress](ChecklistProgress.pa.yaml) | scrKitTest18 · Marca tareas en cualquier orden y observa el avance. |
| 166 | [StepperVertical](StepperVertical.pa.yaml) | scrKitTest18 · Navega por las etapas en vertical. |
| 167 | [AnnouncementBar](AnnouncementBar.pa.yaml) | scrKitTest18 · Avance manual o rotación de 5 segundos con pausa. |
| 168 | [KpiSpotlight](KpiSpotlight.pa.yaml) | scrKitTest18 · Avance manual o rotación de 5 segundos con pausa. |

## Variantes funcionales

| Nº | Componente | Prueba |
|---|---|---|
| 169 | [TabsCounts](TabsCounts.pa.yaml) | scrKitTest19 · Elige una vista para cambiar el contenido. |
| 170 | [TabsVertical](TabsVertical.pa.yaml) | scrKitTest19 · Elige una vista para cambiar el contenido. |
| 171 | [SliderBubble](SliderBubble.pa.yaml) | scrKitTest19 · El valor sigue al control deslizante. |
| 172 | [InputFloating](InputFloating.pa.yaml) | scrKitTest19 · La etiqueta sube al escribir y deja visible el valor. |
| 173 | [RatingFeedback](RatingFeedback.pa.yaml) | scrKitTest19 · Registra una valoración y un comentario de ejemplo. |
| 174 | [ButtonBadge](ButtonBadge.pa.yaml) | scrKitTest19 · Incrementa el contador y marca como leído. |
| 175 | [ToggleFavorite](ToggleFavorite.pa.yaml) | scrKitTest19 · Marca o desmarca un favorito. |
| 176 | [SwitchList](SwitchList.pa.yaml) | scrKitTest19 · Preferencias independientes por canal. |

## Paneles y confirmaciones

| Nº | Componente | Prueba |
|---|---|---|
| 177 | [DrawerFilter](DrawerFilter.pa.yaml) | scrKitTest20 · Guarda criterios locales en varSdFilters. |
| 178 | [DrawerComments](DrawerComments.pa.yaml) | scrKitTest20 · Añade comentarios locales al panel. |
| 179 | [DrawerActions](DrawerActions.pa.yaml) | scrKitTest20 · Hoja inferior para elegir una acción. |
| 180 | [DialogUnsaved](DialogUnsaved.pa.yaml) | scrKitTest20 · Guarda, conserva o descarta un borrador local. |
| 181 | [DialogConfirmText](DialogConfirmText.pa.yaml) | scrKitTest20 · Confirma mediante texto exacto. |
| 182 | [DialogBulk](DialogBulk.pa.yaml) | scrKitTest20 · Confirma los elementos marcados en memoria. |
| 183 | [DialogProgress](DialogProgress.pa.yaml) | scrKitTest20 · Progreso de demostración de cuatro segundos. |
| 184 | [DialogRating](DialogRating.pa.yaml) | scrKitTest20 · Valoración con comentario opcional. |
| 185 | [TooltipHelp](TooltipHelp.pa.yaml) | scrKitTest20 · Ayuda contextual con ejemplo y cierre exterior. |

## Procesos reutilizables

| Nº | Componente | Prueba |
|---|---|---|
| 186 | [ApprovalCard](ApprovalCard.pa.yaml) | scrKitTest21 · Aprueba, rechaza o revierte una solicitud local. |
| 187 | [TaskCard](TaskCard.pa.yaml) | scrKitTest21 · Cambia responsable y marca la tarea como terminada. |
| 188 | [FormDynamic](FormDynamic.pa.yaml) | scrKitTest21 · Cambia el tipo de solicitud para mostrar los campos pertinentes. |
| 189 | [AccordionSteps](AccordionSteps.pa.yaml) | scrKitTest21 · Expande cada grupo para avanzar a la etapa siguiente. |
| 190 | [AccordionSettings](AccordionSettings.pa.yaml) | scrKitTest21 · Expande cada grupo para cambiar una preferencia independiente. |

## Correo HTML

| Nº | Componente | Prueba |
|---|---|---|
| 191 | [EmailLineItems](EmailLineItems.pa.yaml) | scrKitTest22 · Vista previa HTML local sin envío. Usa la propiedad HtmlText como cuerpo del correo. |
| 192 | [EmailTicket](EmailTicket.pa.yaml) | scrKitTest22 · Vista previa HTML local sin envío. Usa la propiedad HtmlText como cuerpo del correo. |
| 193 | [EmailReminder](EmailReminder.pa.yaml) | scrKitTest22 · Vista previa HTML local sin envío. Usa la propiedad HtmlText como cuerpo del correo. |

## Estructuras de pantalla

| Nº | Componente | Prueba |
|---|---|---|
| 194 | [ShellSidebar](ShellSidebar.pa.yaml) | scrKitTest23 · Estructura adaptable de pantalla. Sustituye el contenido y los destinos de ejemplo. |
| 195 | [ShellCollapsible](ShellCollapsible.pa.yaml) | scrKitTest24 · Estructura adaptable de pantalla. Sustituye el contenido y los destinos de ejemplo. |
| 196 | [ShellTopNav](ShellTopNav.pa.yaml) | scrKitTest25 · Estructura adaptable de pantalla. Sustituye el contenido y los destinos de ejemplo. |
| 197 | [ShellMobile](ShellMobile.pa.yaml) | scrKitTest26 · Estructura adaptable de pantalla. Sustituye el contenido y los destinos de ejemplo. |
| 198 | [ShellPortal](ShellPortal.pa.yaml) | scrKitTest27 · Estructura adaptable de pantalla. Sustituye el contenido y los destinos de ejemplo. |
| 199 | [ShellSplit](ShellSplit.pa.yaml) | scrKitTest28 · Estructura adaptable de pantalla. Sustituye el contenido y los destinos de ejemplo. |
