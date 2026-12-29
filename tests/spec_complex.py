"""A large app spec, with everything a complex app uses: side menu, home, amounts, lines and lists read by screen."""
SPEC = """\
app: Compras
tagline: Pedidos, aprobaciones y proveedores en un solo lugar.
support: soporte@example.com
roles: {Lector: Solicitante, Editor: Comprador, Admin: Jefatura}
currency: PEN
brand: {color: "#4338CA"}
welcome: {layout: centered}
nav:
  - {title: Pedidos, icon: shopping-cart, open: Order, group: Compras}
  - {title: Proveedores, icon: truck, open: Vendor, group: Proveedores}
  - {title: Productos, icon: package, open: Product, group: Proveedores}
  - {title: Contratos, icon: file-text, open: Contract, group: Proveedores}
  - {title: Recepciones, icon: clipboard-check, open: Receipt, group: Seguimiento}
  - {title: Facturas, icon: receipt, open: Invoice, group: Seguimiento}
  - {title: Incidencias, icon: bug, open: Issue, group: Seguimiento}
  - {title: Usuarios, icon: users, open: users}
home:
  title: Inicio
  subtitle: Lo que pasa hoy en compras
  figures:
    - {title: Comprado este mes, of: Order, icon: wallet, sum: Total, month: Fecha}
    - {title: Por aprobar, of: Order, icon: clock, where: {Estado: En aprobación}}
    - {title: Facturas por pagar, of: Invoice, icon: receipt, sum: Monto, where: {Estado: [Pendiente, Vencida]}}
    - {title: Incidencias abiertas, of: Issue, icon: bug, where: {Estado: [Abierta, En curso]}}
  waiting:
    - {title: Pedidos por aprobar, of: Order, where: {Estado: En aprobación}, sort: Fecha}
    - {title: Incidencias abiertas, of: Issue, where: {Estado: [Abierta, En curso]}}
  charts:
    - {title: Compras por mes, of: Order, by: Fecha, sum: Total}
    - {title: Pedidos por estado, of: Order, by: Estado}
    - {title: Compras por proveedor, of: Order, by: ProveedorID, sum: Total}
users:
  title: Usuarios
  subtitle: Personas y roles
  field: {Area: [Planta, Oficina, Almacén]}
  sample: |
    Nombre | Correo | Area | Rol
    Ana Soto | ana@example.com | Planta | Admin
    Luis Vera | luis@example.com | Oficina | Editor
    Rosa Díaz | rosa@example.com | Almacén | Lector
entities:
  Vendor:
    names: [proveedor, proveedores, m]
    title: Nombre
    status: Estado
    fields:
      Nombre: {type: text, required: yes, unique: yes, max: 80}
      RUC: {type: text, max: 11}
      Estado: {type: choice, required: yes, initial: Activo, options: {Activo: success, Observado: warning, Bloqueado: danger}}
      Contacto: {type: person}
    sample: |
      Nombre | RUC | Estado | Contacto
      Aceros Lima | 20100000001 | Activo | Luis Vera
      Químicos Sur | 20100000002 | Observado | Ana Soto
      Papelera Andina | 20100000003 | Activo | Rosa Díaz
  Product:
    names: [producto, productos, m]
    title: Nombre
    fields:
      Nombre: {type: text, required: yes, unique: yes}
      Unidad: {type: choice, options: [Unidad, Caja, Kg, Litro]}
      Precio: {type: money, min: 0}
      ProveedorID: {label: Proveedor, type: record, of: Vendor}
    sample: |
      Nombre | Unidad | Precio | ProveedorID
      Plancha de acero | Unidad | 350 | Aceros Lima
      Desengrasante | Litro | 28.5 | Químicos Sur
      Papel A4 | Caja | 92 | Papelera Andina
  Order:
    names: [pedido, pedidos, m]
    title: Codigo
    subtitle: Asunto
    status: Estado
    edit: Editor
    delete: Admin
    fields:
      Codigo: {label: Código, type: text, required: yes, unique: yes, max: 12}
      Asunto: {type: text, required: yes}
      Estado: {type: choice, required: yes, initial: Borrador, options: {Borrador: neutral, En aprobación: warning, Aprobado: success, Rechazado: danger, Recibido: info}}
      ProveedorID: {label: Proveedor, type: record, of: Vendor, required: yes}
      Solicitante: {type: person, required: yes}
      Aprobador: {type: person}
      Fecha: {type: date, required: yes}
      Entrega: {label: Entrega esperada, type: date}
      Total: {type: money, min: 0}
      Urgente: {type: bool}
      Motivo: {type: long, section: Justificación}
    list: {columns: [Estado, ProveedorID, Solicitante, Fecha, Total], filters: [Estado, ProveedorID]}
    detail: {layout: tabs}
    sample: |
      Codigo | Asunto | Estado | ProveedorID | Solicitante | Aprobador | Fecha | Entrega | Total | Urgente | Motivo
      OC-001 | Planchas para taller | En aprobación | Aceros Lima | Rosa Díaz | Ana Soto | 2026-12-01 | 2027-01-10 | 7000 | sí | Reposición de stock
      OC-002 | Insumos de limpieza | Aprobado | Químicos Sur | Luis Vera | Ana Soto | 2026-12-05 | 2026-12-20 | 570.5 | no |
      OC-003 | Papelería anual | Borrador | Papelera Andina | Rosa Díaz | | 2026-12-12 | | 1840 | no |
      OC-004 | Reparación de prensa | Rechazado | Aceros Lima | Luis Vera | Ana Soto | 2026-12-14 | | 12500 | sí |
      OC-005 | Guantes y lentes | Recibido | Químicos Sur | Rosa Díaz | Ana Soto | 2026-11-20 | 2026-12-02 | 930 | no |
  Line:
    names: [línea, líneas, f]
    title: Descripcion
    fields:
      Descripcion: {label: Descripción, type: text, required: yes}
      PedidoID: {label: Pedido, type: record, of: Order, required: yes}
      ProductoID: {label: Producto, type: record, of: Product, required: yes}
      Cantidad: {type: number, required: yes, min: 1}
      Precio: {type: money, min: 0}
      Subtotal: {type: money, calc: Cantidad * Precio}
    sample: |
      Descripcion | PedidoID | ProductoID | Cantidad | Precio
      Plancha 3 mm | OC-001 | Plancha de acero | 20 | 350
      Desengrasante industrial | OC-002 | Desengrasante | 20 | 28.5
      Papel bond | OC-003 | Papel A4 | 20 | 92
  Contract:
    names: [contrato, contratos, m]
    title: Numero
    status: Estado
    fields:
      Numero: {label: Número, type: text, required: yes, unique: yes}
      ProveedorID: {label: Proveedor, type: record, of: Vendor, required: yes}
      Estado: {type: choice, options: {Vigente: success, Por vencer: warning, Vencido: danger}}
      Inicio: {type: date}
      Fin: {type: date}
      Monto: {type: money, min: 0}
    sample: |
      Numero | ProveedorID | Estado | Inicio | Fin | Monto
      C-10 | Aceros Lima | Vigente | 2026-01-01 | 2027-12-31 | 120000
      C-11 | Químicos Sur | Por vencer | 2026-02-01 | 2027-01-31 | 40000
  Receipt:
    names: [recepción, recepciones, f]
    title: Guia
    fields:
      Guia: {label: Guía, type: text, required: yes}
      PedidoID: {label: Pedido, type: record, of: Order, required: yes}
      Fecha: {type: date, required: yes}
      Conforme: {type: bool}
      Observaciones: {type: long}
    sample: |
      Guia | PedidoID | Fecha | Conforme | Observaciones
      G-77 | OC-005 | 2026-12-02 | sí |
  Invoice:
    names: [factura, facturas, f]
    title: Numero
    status: Estado
    fields:
      Numero: {label: Número, type: text, required: yes, unique: yes}
      PedidoID: {label: Pedido, type: record, of: Order, required: yes}
      Estado: {type: choice, options: {Pendiente: warning, Pagada: success, Vencida: danger}}
      Vence: {type: date}
      Monto: {type: money, min: 0}
    sample: |
      Numero | PedidoID | Estado | Vence | Monto
      F-501 | OC-005 | Pendiente | 2027-01-02 | 930
  Issue:
    names: [incidencia, incidencias, f]
    title: Titulo
    status: Estado
    fields:
      Titulo: {label: Título, type: text, required: yes}
      PedidoID: {label: Pedido, type: record, of: Order}
      Estado: {type: choice, options: {Abierta: danger, En curso: warning, Cerrada: success}}
      Responsable: {type: person}
      Detalle: {type: long}
    sample: |
      Titulo | PedidoID | Estado | Responsable | Detalle
      Falta una plancha | OC-001 | Abierta | Luis Vera | Llegaron 19 de 20
"""
