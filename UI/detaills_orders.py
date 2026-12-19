import json
import random
import string
import flet as ft
from Backend.dlb_manager import (
    create_order,
    update_order,
    delete_order,
    search_products,
    get_all_products,
    get_tasa_bcv_db,
)


class OrderDetailsView:
    def __init__(self, ui_parent, orders_view_parent=None):
        self.ui = ui_parent
        self.orders_view = orders_view_parent

        self.selected_client = None
        self.editing_order_code = None
        self.new_order_items = []
        self.selected_product = None
        self.is_new_order_mode = False
        self.on_back_callback = None
        self._is_saving = False
        self._is_adding_line = False

        self.lbl_client_name = ft.Text("", color="#1A1D1A", weight=ft.FontWeight.BOLD, size=16)
        self.lbl_client_rif = ft.Text("", color="#1A1D1A", size=13)
        self.lbl_state_view = ft.Text(
            "Historial de Pedidos.",
            color="#1A1D1A",
            size=12,
            italic=True,
            text_align=ft.TextAlign.CENTER,
        )

        self.suggestions_container = ft.Container(
            visible=False,
            bgcolor="#ffffff",
            border=ft.border.all(2, "#1A1D1A"),
            border_radius=10,
            padding=8,
            content=ft.Row(
                controls=[],
                wrap=True,
                spacing=8,
                run_spacing=6,
            ),
        )

        self.txt_referencia_pedido = ft.TextField(
            label="Referencia o Nota del Pedido",
            label_style=ft.TextStyle(color="#1A1D1A"),
            hint_text="Ej: Reposición urgente, Cliente mayorista...",
            hint_style=ft.TextStyle(color="#666666"),
            text_style=ft.TextStyle(color="#1A1D1A"),
            border_color="#1A1D1A",
            focused_border_color="#1A1D1A",
            border_width=3,
            focused_border_width=3,
            border_radius=10,
            bgcolor="#ffffff",
            color="#1A1D1A",
            visible=False,
        )

        self.lbl_preview_desc = ft.Text("---", color="#1A1D1A", size=13)
        self.lbl_preview_price = ft.Text("---", color="#1A1D1A", size=13)

        self.input_coder = ft.TextField(
            hint_text="Código...",
            hint_style=ft.TextStyle(color="#666666"),
            text_style=ft.TextStyle(color="#1A1D1A"),
            border=ft.InputBorder.NONE,
            border_radius=10,
            bgcolor=ft.colors.TRANSPARENT,
            color="#1A1D1A",
            dense=True,
            content_padding=ft.padding.symmetric(vertical=8, horizontal=0),
            text_size=13,
            width=120,
            on_change=self.on_coder_change,
            on_submit=self.on_add_line,
        )

        self.input_amount = ft.TextField(
            hint_text="1",
            hint_style=ft.TextStyle(color="#666666"),
            text_style=ft.TextStyle(color="#1A1D1A"),
            border=ft.InputBorder.NONE,
            border_radius=10,
            bgcolor=ft.colors.TRANSPARENT,
            color="#1A1D1A",
            dense=True,
            content_padding=ft.padding.symmetric(vertical=8, horizontal=0),
            text_size=13,
            text_align=ft.TextAlign.CENTER,
            width=55,
            on_submit=self.on_add_line,
        )

        self.input_product = ft.TextField(
            hint_text="Buscar producto...",
            hint_style=ft.TextStyle(color="#666666"),
            text_style=ft.TextStyle(color="#1A1D1A"),
            border=ft.InputBorder.NONE,
            border_radius=10,
            bgcolor=ft.colors.TRANSPARENT,
            color="#1A1D1A",
            dense=True,
            content_padding=ft.padding.symmetric(vertical=8, horizontal=0),
            text_size=13,
            expand=True,
            on_change=self.on_product_search_change,
            on_submit=self.on_add_line,
        )

        self.chk_oferta = ft.Checkbox(
            label="¿Aplicar Precio Oferta?",
            value=False,
            fill_color="#5A7434",
            check_color="#ffffff",
            label_style=ft.TextStyle(color="#1A1D1A", size=13, weight=ft.FontWeight.BOLD),
            on_change=self.on_oferta_change,
        )

        self.actions_buttons = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            visible=True,
            controls=[
                self.chk_oferta,
                ft.Row(
                    controls=[
                        ft.ElevatedButton(
                            content=ft.Icon(ft.icons.CANCEL_ROUNDED, color="#ffffff"),
                            tooltip="Cancelar",
                            bgcolor="#5A7434",
                            color="#ffffff",
                            on_click=self.on_click_cancel_order,
                        ),
                        ft.ElevatedButton(
                            content=ft.Icon(ft.icons.SAVE_ROUNDED, color="#ffffff"),
                            tooltip="Guardar pedido",
                            bgcolor="#5A7434",
                            color="#ffffff",
                            on_click=self.on_click_save_order,
                        ),
                    ],
                    spacing=10,
                ),
            ],
        )

        border_side_style = ft.BorderSide(2, "#1A1D1A")
        self.placeholder_table = ft.DataTable(
            bgcolor="#ffffff",
            border=ft.border.all(3, "#1A1D1A"),
            border_radius=10,
            vertical_lines=border_side_style,
            horizontal_lines=border_side_style,
            divider_thickness=1,
            heading_row_color="#ffffff",
            columns=self._get_new_order_columns(),
            rows=[],
            expand=True,
        )

        self.edit_section = ft.Column(
            controls=[
                self.txt_referencia_pedido,
                self.suggestions_container,
                ft.Row(
                    controls=[self.placeholder_table],
                    expand=True,
                ),
                self.actions_buttons,
                self.lbl_state_view,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            spacing=12,
        )

        self.btn_inventory_only = ft.ElevatedButton(
            content=ft.Icon(ft.icons.VISIBILITY, color="#E09F00"),
            bgcolor="#ffffff",
            tooltip="Inventario",
            color="#1A1D1A",
            style=ft.ButtonStyle(
                side=ft.BorderSide(3, "#1D1D1D"),
            ),
            on_click=self.open_inventory_modal,
        )

        self.root_column = ft.Column(
            controls=[
                ft.Row(
                    controls=[self.btn_inventory_only],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                self.edit_section,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            spacing=12,
        )

    def _wrap_centered_view(self) -> ft.Control:
        return ft.Container(
            alignment=ft.alignment.top_center,
            padding=ft.padding.symmetric(horizontal=24, vertical=12),
            content=ft.Container(
                width=900,
                content=self.root_column,
            ),
        )

    def _get_new_order_columns(self):
        headers = ["CÓDIGO", "PRODUCTO", "CANTIDAD", "PRECIO U.", "SUBTOTAL"]
        cols = [
            ft.DataColumn(
                ft.Container(
                    content=ft.Text(
                        title,
                        color="#1A1D1A",
                        weight=ft.FontWeight.BOLD,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    alignment=ft.alignment.center,
                    expand=True,
                )
            )
            for title in headers
        ]
        cols.append(
            ft.DataColumn(
                ft.Container(
                    content=ft.Icon(ft.icons.DELETE_OUTLINED, color="#1A1D1A", size=18),
                    alignment=ft.alignment.center,
                    expand=True,
                )
            )
        )
        return cols

    def _set_client_context(self, client_data: dict, on_back=None):
        self.selected_client = client_data or {}
        self.on_back_callback = on_back
        self.lbl_client_name.value = self.selected_client.get("nombre_negocio", "CLIENTE DESCONOCIDO")
        self.lbl_client_rif.value = f"RIF: {self.selected_client.get('rif', '')}"

    def _hide_suggestions(self):
        self.suggestions_container.visible = False
        if isinstance(self.suggestions_container.content, ft.Row):
            self.suggestions_container.content.controls = []

    def _reset_input_row(self):
        self.selected_product = None
        self.input_coder.value = ""
        self.input_product.value = ""
        self.input_amount.value = ""
        self.lbl_preview_desc.value = "---"
        self.lbl_preview_desc.color = "#1A1D1A"
        self.lbl_preview_price.value = "---"
        self.lbl_preview_price.color = "#1A1D1A"
        self._hide_suggestions()

    def start_new_order(self, client_data: dict, on_back=None) -> ft.Control:
        self._set_client_context(client_data, on_back=on_back)
        self.editing_order_code = None
        self.is_new_order_mode = True
        self.new_order_items.clear()

        self.txt_referencia_pedido.visible = True
        self.txt_referencia_pedido.value = ""
        self.chk_oferta.value = False
        self._reset_input_row()

        self.lbl_state_view.value = "Creando un nuevo pedido...."
        self.lbl_state_view.color = "#1A1D1A"

        self.placeholder_table.columns = self._get_new_order_columns()
        self.placeholder_table.rows = self._build_table_rows(self.new_order_items)
        return self._wrap_centered_view()

    def start_manage_order(self, client_data: dict, order: dict, on_back=None) -> ft.Control:
        self._set_client_context(client_data, on_back=on_back)
        self.editing_order_code = order.get("codigo") or order.get("codigo_pedido")
        self.is_new_order_mode = True

        self.txt_referencia_pedido.visible = True
        self.txt_referencia_pedido.value = order.get("referencia", "")
        self.chk_oferta.value = False
        self._reset_input_row()

        raw_items = order.get("items", order.get("detalles", []))
        if not raw_items:
            print(f"[ERROR] La lista de detalles para el pedido {self.editing_order_code} vino vacía desde el backend.")

        self.new_order_items = []
        for it in raw_items:
            p_cant_db = int(it.get("cantidad", 1))
            u_por_paq = int(it.get("unidades_por_paquete", 1) or 1)
            precio_paq = float(it.get("precio_unitario", 0.0))

            paquetes = p_cant_db // u_por_paq if u_por_paq > 0 else p_cant_db
            subtotal_real = paquetes * precio_paq

            self.new_order_items.append({
                "codigo": it.get("codigo_producto", ""),
                "producto": it.get("producto", it.get("descripcion", "Sin nombre")),
                "cantidad": paquetes,
                "precio": precio_paq,
                "unidades_por_paquete": u_por_paq,
                "total": subtotal_real,
            })

        self.lbl_state_view.value = f"Modificando Pedido #{self.editing_order_code}..."
        self.lbl_state_view.color = "#E09F00"

        self.placeholder_table.columns = self._get_new_order_columns()
        self.placeholder_table.rows = self._build_table_rows(self.new_order_items)
        return self._wrap_centered_view()

    def _update_item_qty(self, e, item, lbl_subtotal):
        val_str = (e.control.value or "").strip()
        try:
            new_qty = int(val_str)
            if new_qty < 1:
                new_qty = 1
        except ValueError:
            new_qty = 1

        item["cantidad"] = new_qty
        precio_paquete = float(item.get("precio", 0.0))
        item["total"] = round(new_qty * precio_paquete, 2)
        lbl_subtotal.value = f"{item['total']:.2f}"
        self.ui.page.update()

    def _build_table_rows(self, data_list):
        rows = []
        for item in data_list:
            cod = item.get("codigo", item.get("codigo_producto", "---"))
            prod = item.get("producto", item.get("descripcion", "Producto"))
            prec = float(item.get("precio", item.get("precio_unitario", 0.0)))
            lbl_subtotal = ft.Text(f"{float(item.get('total', 0)):.2f}", color="#1A1D1A")

            input_qty = ft.TextField(
                value=str(item.get("cantidad", 1)),
                width=60,
                dense=True,
                content_padding=ft.padding.symmetric(vertical=8, horizontal=0),
                text_align=ft.TextAlign.CENTER,
                border=ft.InputBorder.NONE,
                bgcolor=ft.colors.TRANSPARENT,
                color="#1A1D1A",
                text_style=ft.TextStyle(color="#1A1D1A"),
                text_size=13,
                on_change=lambda e, it=item, lbl=lbl_subtotal: self._update_item_qty(e, it, lbl),
            )

            btn_remove = ft.IconButton(
                icon=ft.icons.DELETE_OUTLINED,
                icon_color="#1A1D1A",
                tooltip="Quitar producto",
                on_click=lambda e, order=item: self.on_click_remove_item(order),
            )

            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Container(content=ft.Text(cod, color="#1A1D1A"), alignment=ft.alignment.center)),
                        ft.DataCell(ft.Container(content=ft.Text(prod, color="#1A1D1A"), alignment=ft.alignment.center)),
                        ft.DataCell(ft.Container(content=input_qty, alignment=ft.alignment.center)),
                        ft.DataCell(ft.Container(content=ft.Text(f"${prec:.2f}", color="#1A1D1A"), alignment=ft.alignment.center)),
                        ft.DataCell(ft.Container(content=lbl_subtotal, alignment=ft.alignment.center)),
                        ft.DataCell(ft.Container(content=btn_remove, alignment=ft.alignment.center)),
                    ]
                )
            )

        rows.append(
            ft.DataRow(
                cells=[
                    ft.DataCell(ft.Container(content=self.input_coder, alignment=ft.alignment.center)),
                    ft.DataCell(ft.Container(content=self.input_product, alignment=ft.alignment.center)),
                    ft.DataCell(ft.Container(content=self.input_amount, alignment=ft.alignment.center)),
                    ft.DataCell(ft.Container(content=self.lbl_preview_price, alignment=ft.alignment.center)),
                    ft.DataCell(ft.Container(content=ft.Text("---", color="#1A1D1A"), alignment=ft.alignment.center)),
                    ft.DataCell(ft.Container(content=ft.Container(), alignment=ft.alignment.center)),
                ]
            )
        )
        return rows

    def on_add_line(self, e):
        if self._is_adding_line:
            return

        if not self.selected_product:
            self._show_snackbar("⚠️ Selecciona un producto primero.", ft.colors.AMBER)
            return

        try:
            raw_val = (self.input_amount.value or "1").strip()
            amount = int(raw_val)
            if amount <= 0:
                self._show_snackbar("⚠️ Ingresa una cantidad mayor a 0.", ft.colors.AMBER)
                return
        except ValueError:
            self._show_snackbar("⚠️ La cantidad de paquetes debe ser un número entero.", ft.colors.RED)
            return

        self._is_adding_line = True
        try:
            p = self.selected_product
            cant_total = int(p.get("cantidad") if p.get("cantidad") is not None else p.get("stock", 0))
            u_por_paq = int(p.get("unidades_por_paquete") if p.get("unidades_por_paquete") is not None else p.get("u_por_paq", 1))
            if u_por_paq <= 0:
                u_por_paq = 1

            paquetes_disponibles = cant_total // u_por_paq
            unidades_sueltas = cant_total % u_por_paq

            if amount > paquetes_disponibles:
                detalle_sueltas = f" ({unidades_sueltas} und. sueltas)" if unidades_sueltas > 0 else ""
                self._show_snackbar(
                    f"⚠️ Stock insuficiente. Solo hay {paquetes_disponibles} paquete(s) disponible(s){detalle_sueltas}.",
                    ft.colors.RED,
                )
                return

            costo_regular = float(p.get("costo", 0.0))
            precio_oferta = float(p.get("precio_oferta", 0.0))
            precio_paquete = precio_oferta if (self.chk_oferta.value and precio_oferta > 0) else costo_regular

            linea = {
                "codigo": p.get("codigo"),
                "producto": p.get("descripcion", "Producto"),
                "cantidad": amount,
                "precio": precio_paquete,
                "unidades_por_paquete": u_por_paq,
                "total": round(amount * precio_paquete, 2),
            }

            self.new_order_items.append(linea)
            self.placeholder_table.rows = self._build_table_rows(self.new_order_items)

            self._reset_input_row()

            self._show_snackbar(f"✅ Agregado: {amount} paq. de {linea['producto']}", ft.colors.GREEN)
            self.ui.page.update()
            if self.input_coder.page is not None:
                self.input_coder.focus()
        finally:
            self._is_adding_line = False

    def on_click_remove_item(self, item):
        if item in self.new_order_items:
            self.new_order_items.remove(item)
            self.placeholder_table.rows = self._build_table_rows(self.new_order_items)
            self.ui.page.update()

    def on_click_cancel_order(self, e):
        self.editing_order_code = None
        self.is_new_order_mode = False
        self.txt_referencia_pedido.visible = False
        self._hide_suggestions()
        self.lbl_state_view.value = "Historial de Pedidos."
        self.lbl_state_view.color = "#1A1D1A"
        self._notify_back()

    def on_click_back(self, e):
        self.editing_order_code = None
        self.is_new_order_mode = False
        self._notify_back()

    def _notify_back(self):
        if callable(self.on_back_callback):
            self.on_back_callback()
        elif self.orders_view and hasattr(self.orders_view, "return_from_details"):
            self.orders_view.return_from_details()

    def on_click_save_order(self, e):
        if self._is_saving:
            return
        if not self.new_order_items:
            snack = ft.SnackBar(ft.Text("El pedido no tiene productos."), bgcolor=ft.colors.RED)
            self.ui.page.overlay.append(snack)
            snack.open = True
            self.ui.page.update()
            return

        self._is_saving = True
        self._set_action_buttons_disabled(True)
        self.ui.page.update()

        items_para_bd = []
        for item in self.new_order_items:
            u_por_paq = int(item.get("unidades_por_paquete", 1) or 1)
            paquetes = int(item.get("cantidad", 1))

            items_para_bd.append({
                "codigo": item.get("codigo") or item.get("codigo_producto"),
                "codigo_producto": item.get("codigo") or item.get("codigo_producto"),
                "producto": item.get("producto") or item.get("descripcion"),
                "cantidad": paquetes * u_por_paq,
                "precio": float(item.get("precio", 0.0)),
                "precio_unitario": float(item.get("precio", 0.0)),
                "unidades_por_paquete": u_por_paq,
                "subtotal": float(item.get("total", 0.0)),
                "total": float(item.get("total", 0.0)),
            })

        total_pedido = sum(float(item["total"]) for item in items_para_bd)
        rif_cliente = (self.selected_client or {}).get("rif", "")
        ref_text = (self.txt_referencia_pedido.value or "").strip() or "Sin referencia"

        def process_save():
            try:
                user_role, username = self._get_current_user_session()
                vendedor = username if username else "Vendedor"

                exito = False
                msg_backend = "Error desconocido"

                if self.editing_order_code:
                    order_code = self.editing_order_code
                    resultado = update_order(order_code, total_pedido, ref_text, items_para_bd)
                else:
                    rand_code = "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
                    order_code = f"P-{rand_code}"
                    resultado = create_order(order_code, rif_cliente, vendedor, total_pedido, ref_text, items_para_bd)

                if isinstance(resultado, tuple) and len(resultado) == 2:
                    exito, msg_backend = resultado
                elif isinstance(resultado, bool):
                    exito = resultado
                    accion = "modificado" if self.editing_order_code else "guardado"
                    msg_backend = f"¡Pedido #{order_code} {accion} con éxito!" if exito else f"Error al {accion} el pedido."
                else:
                    exito = False
                    msg_backend = str(resultado) if resultado else "Error en la base de datos."

                snack_color = ft.colors.GREEN if exito else ft.colors.RED
                snack = ft.SnackBar(ft.Text(msg_backend), bgcolor=snack_color)
                self.ui.page.overlay.append(snack)
                snack.open = True

                if exito:
                    self.editing_order_code = None
                    self.is_new_order_mode = False
                    self.txt_referencia_pedido.visible = False
                    self._hide_suggestions()
                    self.lbl_state_view.value = "Historial de Pedidos."
                    self.lbl_state_view.color = "#1A1D1A"
                    self._refresh_deliveries_if_mounted()
                    self._notify_back()
            finally:
                self._is_saving = False
                self._set_action_buttons_disabled(False)
                self.ui.page.update()

        self.ui.page.run_thread(process_save)

    def on_click_see_orders(self, order, client_data: dict = None):
        if client_data:
            self._set_client_context(client_data)

        order_code = order.get("codigo") or order.get("codigo_pedido", "---")
        referencia = order.get("referencia", "Sin referencia")
        estado = str(order.get("estado", "PENDIENTE")).upper()
        is_editable = estado not in ["ENTREGADO", "CANCELADO"]

        items = order.get("items") or order.get("detalles") or order.get("productos") or []
        item_controls = []
        total_pedido_recalculado = 0.0

        for it in items:
            p_code = it.get("codigo_producto") or it.get("codigo", "---")
            p_desc = it.get("producto") or it.get("descripcion") or f"Producto {p_code}"

            p_cant_total = int(it.get("cantidad", 0))
            precio_paquete = float(
                it.get("precio_unitario") if it.get("precio_unitario") is not None else it.get("precio", 0.0)
            )
            u_por_paq = int(it.get("unidades_por_paquete", 1) or 1)

            paquetes = p_cant_total // u_por_paq
            unidades_sueltas = p_cant_total % u_por_paq
            precio_unidad_suelta = (precio_paquete / u_por_paq) if u_por_paq > 0 else precio_paquete
            p_subtotal = (paquetes * precio_paquete) + (unidades_sueltas * precio_unidad_suelta)
            total_pedido_recalculado += p_subtotal

            badges = []
            if paquetes > 0:
                badges.append(
                    ft.Container(
                        content=ft.Text(f"📦 {paquetes} Paq.", color="#1A1D1A", size=11, weight=ft.FontWeight.BOLD),
                        bgcolor="#ffffff",
                        border=ft.border.all(1, "#1D1D1D"),
                        padding=ft.padding.symmetric(horizontal=8, vertical=3),
                        border_radius=6,
                    )
                )
            if unidades_sueltas > 0:
                badges.append(
                    ft.Container(
                        content=ft.Text(f"🧩 {unidades_sueltas} Unid. sueltas", color="#1A1D1A", size=11, weight=ft.FontWeight.BOLD),
                        bgcolor="#E09F00",
                        padding=ft.padding.symmetric(horizontal=8, vertical=3),
                        border_radius=6,
                    )
                )
            if not badges:
                badges.append(
                    ft.Container(
                        content=ft.Text("📦 0 Paq.", color="#1A1D1A", size=11),
                        bgcolor="#ffffff",
                        border=ft.border.all(1, "#1D1D1D"),
                        padding=ft.padding.symmetric(horizontal=8, vertical=3),
                        border_radius=6,
                    )
                )

            item_controls.append(
                ft.Container(
                    padding=12,
                    bgcolor="#ffffff",
                    border=ft.border.all(2, "#1D1D1D"),
                    border_radius=10,
                    content=ft.Column([
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(p_desc, color="#1A1D1A", weight=ft.FontWeight.BOLD, size=14, expand=True),
                                ft.Text(f"${p_subtotal:.2f}", color="#1A1D1A", weight=ft.FontWeight.BOLD, size=16),
                            ],
                        ),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Row([
                                    ft.Container(
                                        content=ft.Text(f"COD: {p_code}", color="#1A1D1A", size=10, weight=ft.FontWeight.BOLD),
                                        bgcolor="#ffffff",
                                        border=ft.border.all(1, "#1D1D1D"),
                                        padding=ft.padding.symmetric(horizontal=6, vertical=2),
                                        border_radius=4,
                                    ),
                                    *badges,
                                ], spacing=6),
                                ft.Text(
                                    f"${precio_paquete:.2f} / Paq. ({u_por_paq} u/paq)",
                                    color="#1A1D1A",
                                    size=11,
                                    italic=True,
                                ),
                            ],
                        ),
                    ], spacing=8),
                )
            )

        total_final = total_pedido_recalculado if items else float(order.get("total", 0.0))
        color_estado = "#E09F00" if estado == "PENDIENTE" else "#1A1D1A"

        def _open_edit_from_dialog(e):
            dialog.open = False
            self.ui.page.update()
            if self.orders_view and hasattr(self.orders_view, "open_order_editor"):
                self.orders_view.open_order_editor(order)

        def _open_delete_from_dialog(e):
            dialog.open = False
            self.ui.page.update()
            self.on_click_delete_order(order)

        extra_actions = []
        if is_editable:
            extra_actions.extend([
                ft.TextButton(
                    "MODIFICAR",
                    style=ft.ButtonStyle(color="#1A1D1A"),
                    on_click=_open_edit_from_dialog,
                ),
                ft.TextButton(
                    "ELIMINAR",
                    style=ft.ButtonStyle(color="#1A1D1A"),
                    on_click=_open_delete_from_dialog,
                ),
            ])

        dialog = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.icons.RECEIPT_LONG_ROUNDED, color="#E09F00", size=24),
                ft.Text(f"Pedido #{order_code}", color="#1A1D1A", weight=ft.FontWeight.BOLD, size=18),
            ], spacing=10),
            content=ft.Container(
                width=500,
                height=420,
                content=ft.Column([
                    ft.Container(
                        padding=10,
                        bgcolor="#ffffff",
                        border_radius=8,
                        border=ft.border.all(2, "#1D1D1D"),
                        content=ft.Row([
                            ft.Column([
                                ft.Text("REFERENCIA / NOTA", color="#1A1D1A", size=10, weight=ft.FontWeight.BOLD),
                                ft.Text(referencia, color="#1A1D1A", size=12, italic=True),
                            ], expand=True),
                            ft.Column([
                                ft.Text("ESTADO", color="#1A1D1A", size=10, weight=ft.FontWeight.BOLD),
                                ft.Container(
                                    content=ft.Text(estado, color=color_estado, weight=ft.FontWeight.BOLD, size=11),
                                    bgcolor="#ffffff",
                                    border=ft.border.all(1, "#1D1D1D"),
                                    padding=ft.padding.symmetric(horizontal=8, vertical=2),
                                    border_radius=4,
                                ),
                            ], horizontal_alignment=ft.CrossAxisAlignment.END),
                        ]),
                    ),
                    ft.Text("DESGLOSE DE PRODUCTOS", color="#1A1D1A", size=11, weight=ft.FontWeight.BOLD),
                    ft.Container(
                        content=ft.ListView(
                            controls=item_controls if item_controls else [
                                ft.Text("No hay productos en este pedido.", color="#1A1D1A", italic=True)
                            ],
                            expand=True,
                            spacing=8,
                        ),
                        expand=True,
                    ),
                    ft.Divider(color="#1D1D1D"),
                    ft.Container(
                        padding=12,
                        bgcolor="#ffffff",
                        border=ft.border.all(2, "#E09F00"),
                        border_radius=10,
                        content=ft.Row([
                            ft.Text("TOTAL A PAGAR", color="#1A1D1A", weight=ft.FontWeight.BOLD, size=13),
                            ft.Text(f"${total_final:.2f}", color="#1A1D1A", weight=ft.FontWeight.BOLD, size=20),
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ),
                ], spacing=10),
            ),
            bgcolor="#ffffff",
            actions=[
                *extra_actions,
                ft.TextButton(
                    "CERRAR",
                    style=ft.ButtonStyle(color="#1A1D1A"),
                    on_click=lambda e: setattr(dialog, "open", False) or self.ui.page.update(),
                ),
            ],
        )
        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()

    def on_click_delete_order(self, order):
        estado = str(order.get("estado", "PENDIENTE")).upper()
        if estado in ["ENTREGADO", "CANCELADO"]:
            snack = ft.SnackBar(
                ft.Text("Este pedido ya fue entregado o cancelado y no se puede eliminar."),
                bgcolor=ft.colors.RED,
            )
            self.ui.page.overlay.append(snack)
            snack.open = True
            self.ui.page.update()
            return

        order_code = order.get("codigo") or order.get("codigo_pedido")

        def confirm_delete(e):
            e.control.disabled = True
            dialog.open = False
            self.ui.page.update()

            def process_delete():
                exito = False
                msg_backend = "Error desconocido"
                try:
                    resultado = delete_order(order_code)
                    if isinstance(resultado, tuple):
                        exito, msg_backend = resultado
                    else:
                        exito = bool(resultado)
                        msg_backend = f"Pedido #{order_code} eliminado." if exito else "Error al eliminar."
                except Exception as err:
                    exito = False
                    msg_backend = f"Error: {str(err)}"

                if exito:
                    snack = ft.SnackBar(ft.Text(msg_backend), bgcolor=ft.colors.GREEN)
                    self._refresh_deliveries_if_mounted()
                    self._notify_back()
                else:
                    snack = ft.SnackBar(ft.Text(msg_backend), bgcolor=ft.colors.RED)

                self.ui.page.overlay.append(snack)
                snack.open = True
                self.ui.page.update()

            self.ui.page.run_thread(process_delete)

        dialog = ft.AlertDialog(
            title=ft.Text("Confirmar eliminación", color="#1A1D1A"),
            content=ft.Text(
                f"¿Estás seguro de que deseas eliminar el pedido #{order_code}? Esta acción no se puede deshacer.",
                color="#1A1D1A",
            ),
            bgcolor="#ffffff",
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: setattr(dialog, "open", False) or self.ui.page.update()),
                ft.ElevatedButton("Eliminar", bgcolor="#E09F00", color="#1A1D1A", on_click=confirm_delete),
            ],
        )

        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()

    def _clear_product_selection(self, clear_coder: bool = True, clear_product: bool = True):
        self.selected_product = None
        if clear_coder:
            self.input_coder.value = ""
        if clear_product:
            self.input_product.value = ""
        self.lbl_preview_price.value = "---"
        self.lbl_preview_price.color = "#1A1D1A"
        self._hide_suggestions()

    def _apply_product_match(self, query: str, sync_coder: bool = False, sync_product: bool = False):
        matches = search_products(query)
        if not matches:
            self.selected_product = None
            self.lbl_preview_desc.value = "No encontrado"
            self.lbl_preview_desc.color = "#1A1D1A"
            self.lbl_preview_price.value = "---"
            self.lbl_preview_price.color = "#1A1D1A"
            self._update_suggestions([])
            return

        q_lower = query.lower()

        def _match_priority(prod):
            cod = str(prod.get("codigo") or "").strip().lower()
            desc = str(prod.get("descripcion") or "").strip().lower()
            if cod == q_lower:
                return (0, desc)
            if cod.startswith(q_lower):
                return (1, desc)
            if desc.startswith(q_lower):
                return (2, desc)
            return (3, desc)

        first = min(matches, key=_match_priority)
        self.selected_product = first
        desc = str(first.get("descripcion") or "")
        cod = str(first.get("codigo") or "")
        costo_regular = float(first.get("costo") or 0.0)
        precio_oferta = float(first.get("precio_oferta") or 0.0)

        if self.chk_oferta.value and precio_oferta > 0:
            precio_final = precio_oferta
            color_precio = "#E09F00"
        else:
            precio_final = costo_regular
            color_precio = "#1A1D1A"

        if sync_coder:
            self.input_coder.value = cod
        if sync_product:
            self.input_product.value = desc

        self.lbl_preview_price.value = f"${precio_final:.2f}"
        self.lbl_preview_price.color = color_precio
        self._update_suggestions(matches)

    def on_coder_change(self, e):
        query = (self.input_coder.value or "").strip()
        if not query:
            self._clear_product_selection(clear_coder=False, clear_product=True)
            self.ui.page.update()
            return

        self._apply_product_match(query, sync_coder=False, sync_product=True)
        self.ui.page.update()

    def on_product_search_change(self, e):
        query = (self.input_product.value or "").strip()
        if not query:
            self._clear_product_selection(clear_coder=True, clear_product=False)
            self.ui.page.update()
            return

        self._apply_product_match(query, sync_coder=True, sync_product=False)
        self.ui.page.update()

    def on_oferta_change(self, e):
        if not self.selected_product:
            return

        costo_regular = float(self.selected_product.get("costo") or 0.0)
        precio_oferta = float(self.selected_product.get("precio_oferta") or 0.0)

        if self.chk_oferta.value and precio_oferta > 0:
            precio_final = precio_oferta
            color_precio = "#E09F00"
        else:
            precio_final = costo_regular
            color_precio = "#1A1D1A"

        self.lbl_preview_price.value = f"${precio_final:.2f}"
        self.lbl_preview_price.color = color_precio
        self.ui.page.update()

    def _select_product_from_suggestion(self, prod: dict):
        self.selected_product = prod
        desc = str(prod.get("descripcion") or "")
        cod = str(prod.get("codigo") or "")
        costo_regular = float(prod.get("costo") or 0.0)
        precio_oferta = float(prod.get("precio_oferta") or 0.0)

        if self.chk_oferta.value and precio_oferta > 0:
            precio_final = precio_oferta
            color_precio = "#E09F00"
        else:
            precio_final = costo_regular
            color_precio = "#1A1D1A"

        self.input_coder.value = cod
        self.input_product.value = desc
        self.lbl_preview_price.value = f"${precio_final:.2f}"
        self.lbl_preview_price.color = color_precio

        self._hide_suggestions()
        self.ui.page.update()

        if self.input_amount.page is not None:
            self.input_amount.focus()

    def _update_suggestions(self, matches: list):
        row_ctrl = self.suggestions_container.content
        if not matches:
            self._hide_suggestions()
            return

        chips = []
        for prod in matches[:6]:
            cod = str(prod.get("codigo") or "")
            desc = str(prod.get("descripcion") or "Producto")
            chips.append(
                ft.Container(
                    bgcolor="#ffffff",
                    border=ft.border.all(2, "#1A1D1A"),
                    border_radius=8,
                    padding=ft.padding.symmetric(horizontal=10, vertical=6),
                    on_click=lambda e, p=prod: self._select_product_from_suggestion(p),
                    content=ft.Row(
                        tight=True,
                        spacing=6,
                        controls=[
                            ft.Text(cod, color="#5A7434", weight=ft.FontWeight.BOLD, size=12),
                            ft.Text(desc, color="#1A1D1A", size=12),
                        ],
                    ),
                )
            )

        row_ctrl.controls = chips
        self.suggestions_container.visible = True

    def open_inventory_modal(self, e):
        def copy_code(c_text):
            self.ui.page.set_clipboard(c_text)
            snack = ft.SnackBar(
                ft.Text(f"Código '{c_text}' copiado al portapapeles"),
                bgcolor=ft.colors.GREEN,
                duration=2000,
            )
            self.ui.page.overlay.append(snack)
            snack.open = True
            self.ui.page.update()

        def build_product_items(products_list):
            controls = []
            tasa = getattr(self, "tasa_bcv", None) or get_tasa_bcv_db()

            for p in products_list:
                code = p.get("codigo") or p.get("code", "---")
                desc = p.get("descripcion") or p.get("desc", "Sin descripción")
                cost = float(p.get("costo") if "costo" in p else p.get("cost", 0.0))
                precio_bs = cost * tasa if tasa else float(p.get("precio_bs", 0.0) or 0.0)

                u_por_paq = int(p.get("unidades_por_paquete") or p.get("u_por_paq") or 1)
                if u_por_paq <= 0:
                    u_por_paq = 1

                if "stock_paquetes" in p and p["stock_paquetes"] is not None:
                    paquetes = int(p["stock_paquetes"])
                else:
                    cant_total = int(p.get("cantidad") or p.get("stock") or 0)
                    paquetes = cant_total // u_por_paq

                qty_color = "#F44336" if paquetes == 0 else ("#FF9800" if paquetes < 10 else "#4CAF50")

                controls.append(
                    ft.Container(
                        padding=10,
                        bgcolor="#fffafa",
                        border=ft.border.all(3, "#1A1D1A"),
                        border_radius=10,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Column([
                                    ft.Text(desc, color="#1A1D1A", weight=ft.FontWeight.BOLD, size=14),
                                    ft.Row([
                                        ft.Container(
                                            content=ft.Text(f"COD: {code}", color="#ffffff", size=11, weight=ft.FontWeight.BOLD),
                                            bgcolor="#5A7434",
                                            padding=ft.padding.symmetric(horizontal=6, vertical=2),
                                            border_radius=4,
                                        ),
                                        ft.IconButton(
                                            icon=ft.icons.COPY_ROUNDED,
                                            icon_color="#E09F00",
                                            icon_size=16,
                                            tooltip="Copiar código",
                                            width=24,
                                            height=24,
                                            style=ft.ButtonStyle(padding=0),
                                            on_click=lambda e, c=code: copy_code(c),
                                        ),
                                    ], spacing=4),
                                ], spacing=4, expand=True),
                                ft.Row([
                                    ft.Column([
                                        ft.Text("Paquetes", color="#1A1D1A", size=10, text_align=ft.TextAlign.CENTER),
                                        ft.Text(f"{paquetes}", color=qty_color, weight=ft.FontWeight.BOLD, size=12),
                                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                                    ft.Container(width=10),
                                    ft.Column([
                                        ft.Text("Precio.", color="#1A1D1A", size=10, text_align=ft.TextAlign.CENTER),
                                        ft.Text(f"${cost:.2f} | Bs. {precio_bs:,.2f}", color="#4CAF50", weight=ft.FontWeight.BOLD, size=12),
                                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                                ], alignment=ft.MainAxisAlignment.END),
                            ],
                        ),
                    )
                )
            return controls if controls else [ft.Text("No se encontraron productos.", color="#666666", italic=True)]

        all_products = []
        list_view = ft.ListView(expand=True, spacing=8)
        list_view.controls = [ft.ProgressRing(), ft.Text("Cargando inventario...", color="#5A7434", italic=True)]
        lbl_total = ft.Text("Buscando en la base de datos...", color="#1A1D1A", size=12)

        def filter_products(e=None):
            query = (search_field.value or "").strip().lower()
            if not query:
                filtered = all_products
            else:
                filtered = [
                    p for p in all_products
                    if query in str(p.get("codigo") or p.get("code", "")).lower()
                    or query in str(p.get("descripcion") or p.get("desc", "")).lower()
                ]
            list_view.controls = build_product_items(filtered)
            lbl_total.value = f"Total registrado: {len(filtered)} producto(s)"
            self.ui.page.update()

        search_field = ft.TextField(
            hint_text="Buscar producto o código...",
            border_color="#1A1D1A",
            border_width=3,
            bgcolor="#ffffff",
            color="#1A1D1A",
            hint_style=ft.TextStyle(color="#1A1D1A"),
            text_size=13,
            height=40,
            expand=True,
            on_change=filter_products,
            on_submit=filter_products,
        )

        btn_search = ft.IconButton(
            icon=ft.icons.SEARCH_ROUNDED,
            icon_color="#ffffff",
            bgcolor="#5A7434",
            tooltip="Buscar",
            on_click=filter_products,
        )

        dialog = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.icons.INVENTORY_2_ROUNDED, color="#E09F00", size=24),
                ft.Text("Inventario de Productos", color="#1A1D1A", weight=ft.FontWeight.BOLD, size=18),
            ], spacing=10),
            content=ft.Container(
                width=480,
                height=450,
                content=ft.Column([
                    ft.Row([search_field, btn_search], alignment=ft.MainAxisAlignment.START),
                    lbl_total,
                    ft.Container(content=list_view, expand=True),
                ], spacing=10),
            ),
            bgcolor="#ffffff",
            actions=[
                ft.ElevatedButton(
                    "CERRAR",
                    bgcolor="#5A7434",
                    color="#ffffff",
                    on_click=lambda e: setattr(dialog, "open", False) or self.ui.page.update(),
                )
            ],
        )

        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()

        def load_data():
            nonlocal all_products
            all_products = get_all_products()
            list_view.controls = build_product_items(all_products)
            lbl_total.value = f"Total registrado: {len(all_products)} producto(s)"
            self.ui.page.update()

        self.ui.page.run_thread(load_data)

    def _show_snackbar(self, message: str, color=ft.colors.AMBER):
        page = getattr(self, "page", None) or (self.ui.page if hasattr(self, "ui") and self.ui else None)
        if page:
            page.snack_bar = ft.SnackBar(
                content=ft.Text(message, color=ft.colors.WHITE),
                bgcolor=color,
                duration=3000,
            )
            page.snack_bar.open = True
            page.update()

    def _get_current_user_session(self):
        if self.orders_view and hasattr(self.orders_view, "_get_current_user_session"):
            return self.orders_view._get_current_user_session()
        return "", ""

    def _refresh_deliveries_if_mounted(self):
        if self.orders_view and hasattr(self.orders_view, "_refresh_deliveries_if_mounted"):
            self.orders_view._refresh_deliveries_if_mounted()

    def _set_action_buttons_disabled(self, disabled: bool):
        for ctrl in self.actions_buttons.controls:
            if isinstance(ctrl, ft.ElevatedButton):
                ctrl.disabled = disabled
            elif isinstance(ctrl, ft.Row):
                for child in ctrl.controls:
                    if hasattr(child, "disabled"):
                        child.disabled = disabled