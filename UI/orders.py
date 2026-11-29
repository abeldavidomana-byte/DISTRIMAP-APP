import flet as ft
import random
import string
import json
import time
from Backend.dlb_manager import get_orders_by_client , get_product_by_code , create_order, get_tasa_bcv_db , search_products , update_order , get_all_products 
from datetime import datetime, timedelta

class OrdersView:

    def __init__(self, ui_parent,customer_view_parent=None):
        self.ui = ui_parent
        self.customer_view = customer_view_parent
        self.lbl_client_name = ft.Text("", color="#ffffff", weight=ft.FontWeight.BOLD, size=16)
        self.lbl_client_rif = ft.Text("", color="#b3b3b3", size=13)

        
        self.orders_card = None
        self.table_container = None
        self.placeholder_table = None
        self.editing_order_code = None

        self.items_pedido = []
        self.new_order_items = []  
        self.is_new_order_mode = False


        self.txt_referencia_pedido = ft.TextField(
            label="Referencia o Nota del Pedido",
            hint_text="Ej: Reposición urgente, Cliente mayorista...",
            border_color="#2196F3",
            bgcolor="#121212",
            color="#ffffff",
            visible=False  
        )

        self.lbl_preview_desc = ft.Text("---", color="#666666", size=13)
        self.lbl_preview_price = ft.Text("---", color="#666666", size=13)

        self.input_coder = ft.TextField(
            hint_text="Código...",
            hint_style=ft.TextStyle(color="#666666"),
            border=ft.InputBorder.NONE,           
            bgcolor=ft.colors.TRANSPARENT,        
            color="#ffffff",
            dense=True,
            content_padding=ft.padding.symmetric(vertical=8, horizontal=0),
            text_size=13,
            width=120,
            on_change=self.on_coder_change,  
            on_submit=self.on_add_line  
        )

        self.input_amount = ft.TextField(
            hint_text="1",
            hint_style=ft.TextStyle(color="#666666"),
            border=ft.InputBorder.NONE,           
            bgcolor=ft.colors.TRANSPARENT,       
            color="#ffffff",
            dense=True,
            content_padding=ft.padding.symmetric(vertical=8, horizontal=0),
            text_size=13,
            text_align=ft.TextAlign.CENTER,      
            width=50,
            on_submit=self.on_add_line
        )

        self.btn_add_line = ft.ElevatedButton(
            "AGREGAR", 
            bgcolor="#47A5F3", color="#ffffff", height=35,
            on_click=self.on_add_line
        )

        self.dropdown_filter = ft.Dropdown(
            options=[
                ft.dropdown.Option("30", "Últimos 30 días"),
                ft.dropdown.Option("90", "Últimos 3 meses"),
                ft.dropdown.Option("all", "Todos los pedidos"),
            ],
            value="30", 
            width=180, 
            text_size=13,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=10), 
            bgcolor="#1e1e1e", 
            border_color="#2196F3", 
            color="#ffffff",
            on_change=self.on_filter_change
        )

    
    def _get_history_columns(self):
        return [
            ft.DataColumn(ft.Container(content=ft.Text("CÓDIGO", color="#b3b3b3", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center, expand=True)),
            ft.DataColumn(ft.Container(content=ft.Text("FECHA", color="#b3b3b3", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center, expand=True)),
            ft.DataColumn(ft.Container(content=ft.Text("REFERENCIA", color="#b3b3b3", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center, expand=True)),     
            ft.DataColumn(ft.Container(content=ft.Text("ESTADO", color="#b3b3b3", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center, expand=True)),
            ft.DataColumn(ft.Container(content=ft.Text("TOTAL ($)", color="#b3b3b3", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center, expand=True)),
            ft.DataColumn(ft.Container(content=ft.Text("ACCIONES", color="#b3b3b3", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center, expand=True)) 
        ]     
    
    def _get_new_order_columns(self):
        return [
            ft.DataColumn(ft.Container(content=ft.Text("CÓDIGO", color="#b3b3b3", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center)),
            ft.DataColumn(ft.Container(content=ft.Text("PRODUCTO", color="#b3b3b3", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center)),
            ft.DataColumn(ft.Container(content=ft.Text("STOCK", color="#b3b3b3", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center)),
            ft.DataColumn(ft.Container(content=ft.Text("PRECIO U.", color="#b3b3b3", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center)),
            ft.DataColumn(ft.Container(content=ft.Text("SUBTOTAL", color="#b3b3b3", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center)),
            ft.DataColumn(ft.Container(content=ft.Text("ACCIÓN", color="#b3b3b3", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center))
        ]

    def get_content(self, client_data: dict = None) -> ft.Control:
        
        self.is_new_order_mode = False
        self.txt_referencia_pedido.visible = False 
        self.txt_referencia_pedido.value = ""
        self.selected_client = client_data

        if client_data:
            self.lbl_client_name.value = client_data.get("nombre_negocio", "CLIENTE DESCONOCIDO")
            rif_cliente = client_data.get("rif", "")
            self.lbl_client_rif.value = f"RIF: {rif_cliente}"
            
            user_role, username = self._get_current_user_session()
            self.items_pedido = get_orders_by_client(rif_cliente, user_role, username)
        else:
            self.items_pedido = []

        self.btn_back = ft.Row(
            alignment=ft.MainAxisAlignment.START,
            controls=[
                ft.TextButton(
                    "Volver a Clientes",
                    icon=ft.icons.ARROW_BACK_ROUNDED,
                    icon_color="#47A5F3",
                    style=ft.ButtonStyle(color="#47A5F3"),
                    on_click=self.on_click_back
                )
            ]
        )


        self.chk_oferta = ft.Checkbox(
            label="¿Aplicar Precio Oferta?",
            value=False,
            fill_color="#2196F3",
            label_style=ft.TextStyle(color="#ffffff", size=13, weight=ft.FontWeight.BOLD),
            on_change=self.on_coder_change
        )

        self.orders_card = ft.Container(
            bgcolor="#2c2c2c",
            border=ft.border.all(1, "#47A5F3"),
            border_radius=8,
            padding=12,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        controls=[
                            self.lbl_client_name,
                            self.lbl_client_rif,
                        ],
                        spacing=2
                    ),
                    ft.Row(
                        controls=[
                            ft.ElevatedButton(
                                "NUEVO PEDIDO",
                                icon=ft.icons.ADD_SHOPPING_CART_ROUNDED,
                                bgcolor="#47A5F3",
                                color="#ffffff",
                                on_click=self.on_click_new_order
                            ),
                            ft.ElevatedButton(
                                "INVENTARIO",
                                icon=ft.icons.VISIBILITY,
                                bgcolor="#47A5F3",
                                color="#ffffff",
                                on_click=self.open_inventory_modal
                            ),
                            
                        ],
                        spacing=8
                    )
                ]
            )
        )
        self.btn_inventory_only = ft.Row(
            alignment=ft.MainAxisAlignment.END,
            visible= False,
            controls=[
                ft.ElevatedButton(
                    "INVENTARIO",
                    icon=ft.icons.VISIBILITY,
                    bgcolor="#47A5F3",
                    color="#ffffff",
                    on_click=self.open_inventory_modal
                )
            ]
        )

        border_side_style = ft.BorderSide(1, "#333333")

        self.placeholder_table = ft.DataTable(
            border=ft.border.all(1, "#333333"),
            border_radius=8,
            vertical_lines=border_side_style,
            horizontal_lines=border_side_style,
            divider_thickness=1,
            heading_row_color="#262626",
            columns=self._get_history_columns(),
            rows=self._build_table_rows(self.items_pedido) 
        )


                
        self.actions_buttons = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN, 
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            visible=False,
            controls=[
                self.chk_oferta,
                
                ft.Row(
                    controls=[
                        ft.ElevatedButton("CANCELAR", icon=ft.icons.CANCEL_ROUNDED, bgcolor="#F44336", color="#ffffff", on_click=self.on_click_cancel_order),
                        ft.ElevatedButton("GUARDAR PEDIDO", icon=ft.icons.SAVE_ROUNDED, bgcolor="#4CAF50", color="#ffffff", on_click=self.on_click_save_order),
                    ],
                    spacing=10
                )
            ]
        )
        


        self.table_container = ft.Container(
            bgcolor="#1e1e1e",
            border=ft.border.all(1, "#3d3d3d"),
            height=300,
            border_radius=8,
            padding=15,
            content=ft.ListView(
                controls=[self.placeholder_table],
                expand=True
            )
        )

        self.lbl_state_view = ft.Text(
            "Historial de Pedidos.",
            color="#666666",
            size=12,
            italic=True,
            text_align=ft.TextAlign.CENTER
        )

        return ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        self.btn_back,
                    ],
                    alignment=ft.MainAxisAlignment.START,
                ),
                ft.Container(
                    padding=ft.padding.only(top=10), 
                    content=ft.Text("ZONA DE PEDIDOS", color="#ffffff", size=32, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER)
                ),
                ft.Container(height=20), 
                self.orders_card,  
                self.btn_inventory_only,
                self.txt_referencia_pedido,
                ft.Container(height=20),
                ft.Row([
                    ft.Text("Filtrar historial:", color="#b3b3b3", size=13),
                    self.dropdown_filter
                ], 
                alignment=ft.MainAxisAlignment.END),

                self.table_container,  
                self.actions_buttons,       
                self.lbl_state_view
            ],
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            spacing=10
        )
    

    def _update_item_qty(self, e, item, lbl_subtotal):
        """Actualiza la cantidad en paquetes y recalcula el subtotal en tiempo real."""
        val_str = e.control.value.strip()
        try:
            new_qty = int(val_str)
            if new_qty < 1:
                new_qty = 1
        except ValueError:
            new_qty = 1

        item["cantidad"] = new_qty
        precio_paquete = float(item.get("precio", 0.0))
        
        # Paquetes * Precio por Paquete
        item["total"] = round(new_qty * precio_paquete, 2)
        lbl_subtotal.value = f"{item['total']:.2f}"
        self.ui.page.update()

    def _build_table_rows(self, data_list):
        rows = []
        for item in data_list:
            if self.is_new_order_mode:
             
                cod = item.get("codigo", item.get("codigo_producto", "---"))
                prod = item.get("producto", item.get("descripcion", "Producto"))
                prec = float(item.get("precio", item.get("precio_unitario", 0.0)))
                
                lbl_subtotal = ft.Text(f"{float(item.get('total', 0)):.2f}", color="#ffffff")

                input_qty = ft.TextField(
                    value=str(item.get("cantidad", 1)),
                    width=60,
                    dense=True,
                    content_padding=ft.padding.symmetric(vertical=8, horizontal=0),
                    text_align=ft.TextAlign.CENTER,
                    border=ft.InputBorder.NONE,
                    bgcolor=ft.colors.TRANSPARENT,
                    color="#ffffff",
                    text_size=13,
                    on_change=lambda e, it=item, lbl=lbl_subtotal: self._update_item_qty(e, it, lbl)
                )

                btn_remove = ft.IconButton(
                    icon=ft.icons.DELETE_OUTLINED,
                    icon_color="#F44336",
                    tooltip="Quitar producto",
                    on_click=lambda e, order=item: self.on_click_remove_item(order)
                )

                rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Container(content=ft.Text(cod, color="#ffffff"), alignment=ft.alignment.center)),
                            ft.DataCell(ft.Container(content=ft.Text(prod, color="#ffffff"), alignment=ft.alignment.center)),
                            ft.DataCell(ft.Container(content=input_qty, alignment=ft.alignment.center)),
                            ft.DataCell(ft.Container(content=ft.Text(f"${prec:.2f}", color="#ffffff"), alignment=ft.alignment.center)),
                            ft.DataCell(ft.Container(content=lbl_subtotal, alignment=ft.alignment.center)),
                            ft.DataCell(ft.Container(content=btn_remove, alignment=ft.alignment.center)),
                        ]
                    )
                )
            else:
                # --- MODO HISTORIAL DE PEDIDOS ---
                cod = item.get("codigo", item.get("codigo_pedido", "---"))
                fecha = item.get("fecha", "---")
                ref = item.get("referencia", "Sin ref.")
                estado = str(item.get("estado", "PENDIENTE")).upper().strip()
                total = float(item.get("total", 0.0))

                is_editable = (estado not in ["ENTREGADO", "CANCELADO"])
                actions_row = ft.Container(
    alignment=ft.alignment.center,
    expand=True,
    content=ft.Row(
        alignment=ft.MainAxisAlignment.CENTER,
        tight=True,
        spacing=4,
        controls=[
            ft.IconButton(
                icon=ft.icons.VISIBILITY_ROUNDED, 
                icon_color="#2196F3", 
                tooltip="Ver detalle",
                icon_size=18,
                width=30,
                height=30,
                style=ft.ButtonStyle(padding=0),
                on_click=lambda e, order=item: self.on_click_see_orders(order)
            ),
            ft.IconButton(
                icon=ft.icons.EDIT_ROUNDED if is_editable else ft.icons.LOCK_ROUNDED, 
                icon_color="#4CAF50" if is_editable else "#666666",    
                tooltip="Gestionar pedido" if is_editable else "Bloqueado solo lectura",
                icon_size=18,
                width=30,
                height=30,
                disabled=not is_editable,
                style=ft.ButtonStyle(padding=0),
                on_click=lambda e, order=item: self.on_click_manage_orders(order)
            ),
            ft.IconButton(
                icon=ft.icons.DELETE_ROUNDED if is_editable else ft.icons.BLOCK_ROUNDED, 
                icon_color="#F44336" if is_editable else "#666666", 
                tooltip="Eliminar pedido" if is_editable else "Bloqueado solo lectura",
                icon_size=18,
                width=30,
                height=30,
                disabled=not is_editable,
                style=ft.ButtonStyle(padding=0),
                on_click=lambda e, order=item: self.on_click_delete_order(order)
            ),
        ]
    )
)

                rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Container(content=ft.Text(cod, color="#2196F3", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center)),
                            ft.DataCell(ft.Container(content=ft.Text(fecha, color="#ffffff"), alignment=ft.alignment.center)),
                            ft.DataCell(ft.Container(content=ft.Text(ref, color="#b3b3b3"), alignment=ft.alignment.center)),
                            ft.DataCell(ft.Container(content=ft.Text(estado, color="#FFC107" if estado == "PENDIENTE" else "#4CAF50", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center)),
                            ft.DataCell(ft.Container(content=ft.Text(f"${total:.2f}", color="#4CAF50", weight=ft.FontWeight.BOLD), alignment=ft.alignment.center)),
                            ft.DataCell(actions_row),
                        ]
                    )
                )

        if self.is_new_order_mode:
            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Container(content=self.input_coder, alignment=ft.alignment.center)),
                        ft.DataCell(ft.Container(content=self.lbl_preview_desc, alignment=ft.alignment.center)),
                        ft.DataCell(ft.Container(content=self.input_amount, alignment=ft.alignment.center)),
                        ft.DataCell(ft.Container(content=self.lbl_preview_price, alignment=ft.alignment.center)),
                        ft.DataCell(ft.Container(content=ft.Text("---", color="#666666"), alignment=ft.alignment.center)),
                        ft.DataCell(ft.Container(content=self.btn_add_line, alignment=ft.alignment.center)),
                    ]
                )
            )

        return rows
    

    def on_filter_change(self, e=None):
        if self.is_new_order_mode or not self.items_pedido:
            return
            
        filtro = self.dropdown_filter.value
        if filtro == "all":
            datos_filtrados = self.items_pedido
        else:
            dias = int(filtro)
            limite = datetime.now().date() - timedelta(days=dias)
            datos_filtrados = []
            
            for item in self.items_pedido:
                fecha_val = item.get("fecha")
                if fecha_val:
                    try:
                        if hasattr(fecha_val, 'date'):
                            f_item = fecha_val.date() if hasattr(fecha_val, 'time') else fecha_val
                        else:
                            f_item = datetime.strptime(str(fecha_val).split(" ")[0], "%Y-%m-%d").date()
                        
                        if f_item >= limite:
                            datos_filtrados.append(item)
                    except (ValueError, TypeError, AttributeError):
                        datos_filtrados.append(item)
                else:
                    datos_filtrados.append(item)
                    
        self.placeholder_table.rows = self._build_table_rows(datos_filtrados)
        self.ui.page.update()

    def on_add_line(self, e):
        # 1. Validar producto seleccionado
        if not hasattr(self, "selected_product") or not self.selected_product:
            self._show_snackbar("⚠️ Selecciona un producto primero.", ft.colors.AMBER)
            return

        # 2. Validar cantidad ingresada usando self.input_amount
        try:
            raw_val = self.input_amount.value.strip() if self.input_amount.value else "1"
            amount = int(raw_val)
            if amount <= 0:
                self._show_snackbar("⚠️ Ingresa una cantidad mayor a 0.", ft.colors.AMBER)
                return
        except ValueError:
            self._show_snackbar("⚠️ La cantidad de paquetes debe ser un número entero.", ft.colors.RED)
            return

        p = self.selected_product

        # 3. Extraer unidades totales y por paquete
        cant_total = int(p.get("cantidad") if p.get("cantidad") is not None else p.get("stock", 0))
        u_por_paq = int(p.get("unidades_por_paquete") if p.get("unidades_por_paquete") is not None else p.get("u_por_paq", 1))

        if u_por_paq <= 0:
            u_por_paq = 1

        # 4. Calcular paquetes disponibles
        paquetes_disponibles = cant_total // u_por_paq
        unidades_sueltas = cant_total % u_por_paq

        # 5. Validación de stock
        if amount > paquetes_disponibles:
            detalle_sueltas = f" ({unidades_sueltas} und. sueltas)" if unidades_sueltas > 0 else ""
            self._show_snackbar(
                f"⚠️ Stock insuficiente. Solo hay {paquetes_disponibles} paquete(s) disponible(s){detalle_sueltas}.",
                ft.colors.RED
            )
            return

        # 6. Determinar precio del paquete (regular o de oferta)
        costo_regular = float(p.get("costo", 0.0))
        precio_oferta = float(p.get("precio_oferta", 0.0))
        precio_paquete = precio_oferta if (self.chk_oferta.value and precio_oferta > 0) else costo_regular

        # 7. Insertar en self.new_order_items (estructura compatible con la tabla e historial)
        linea = {
            "codigo": p.get("codigo"),
            "producto": p.get("descripcion", "Producto"),
            "cantidad": amount,
            "precio": precio_paquete,
            "unidades_por_paquete": u_por_paq,
            "total": round(amount * precio_paquete, 2)
        }

        self.new_order_items.append(linea)

        # 8. Actualizar UI y resetear inputs de entrada
        self.placeholder_table.rows = self._build_table_rows(self.new_order_items)
        
        self.input_coder.value = ""
        self.input_amount.value = ""
        self.selected_product = None
        self.lbl_preview_desc.value = "---"
        self.lbl_preview_desc.color = "#666666"
        self.lbl_preview_price.value = "---"
        self.lbl_preview_price.color = "#666666"

        self._show_snackbar(f"✅ Agregado: {amount} paq. de {linea['producto']}", ft.colors.GREEN)
        self.ui.page.update()
        if self.input_coder.page is not None:
            self.input_coder.focus()

    def _show_snackbar(self, message: str, color=ft.colors.AMBER):
            """Muestra una notificación emergente (SnackBar) en la interfaz."""
            page = getattr(self, "page", None) or (self.ui.page if hasattr(self, "ui") and self.ui else None)
            if page:
                page.snack_bar = ft.SnackBar(
                    content=ft.Text(message, color=ft.colors.WHITE),
                    bgcolor=color,
                    duration=3000
                )
                page.snack_bar.open = True
                page.update()

    def on_click_remove_item(self, order):
        print(f"[ORDERS LOG] Acción: Remover item {order['codigo']}")
        
        if self.is_new_order_mode:
            if order in self.new_order_items:
                self.new_order_items.remove(order)
                self.placeholder_table.rows = self._build_table_rows(self.new_order_items)
        else:
            if order in self.items_pedido:
                self.items_pedido.remove(order)
                self.placeholder_table.rows = self._build_table_rows(self.items_pedido)
                
        self.ui.page.update()

    
    def on_click_new_order(self, e):
        self.editing_order_code = None
        self.is_new_order_mode = True
        self.actions_buttons.visible = True
        self.orders_card.visible = False
        self.btn_inventory_only.visible = True
        self.btn_back.visible = False
        self.txt_referencia_pedido.visible = True
        self.txt_referencia_pedido.value = ""
        self.lbl_state_view.value = "Creando un nuevo pedido...."
        self.lbl_state_view.color = "#FFFFFF"
        self.new_order_items.clear()
        
        
        self.placeholder_table.columns = self._get_new_order_columns()
        self.placeholder_table.rows = self._build_table_rows(self.new_order_items)
        self.ui.page.update()
        self.input_coder.focus() 


    def on_click_cancel_order(self, e):
        self.editing_order_code = None
        self.is_new_order_mode = False
        self.actions_buttons.visible = False
        self.orders_card.visible = True
        self.btn_inventory_only.visible = False
        self.btn_back.visible = True
        self.txt_referencia_pedido.visible = False
        self.lbl_state_view.value = "Historial de Pedidos."
        self.lbl_state_view.color = "#666666"
        self.placeholder_table.columns = self._get_history_columns()
        self.placeholder_table.rows = self._build_table_rows(self.items_pedido)
        self.ui.page.update()


    def on_click_save_order(self, e):


        if not self.new_order_items:
            snack = ft.SnackBar(ft.Text("El pedido no tiene productos."), bgcolor=ft.colors.RED)
            self.ui.page.overlay.append(snack)
            snack.open = True
            self.ui.page.update()
            return

        for btn in self.actions_buttons.controls:
            btn.disabled = True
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
                "total": float(item.get("total", 0.0))
            })

        total_pedido = sum(float(item["total"]) for item in items_para_bd)
        rif_cliente = self.selected_client.get("rif", "")
        ref_text = self.txt_referencia_pedido.value.strip() or "Sin referencia"

        def process_save():
            nonlocal rif_cliente, total_pedido, ref_text, items_para_bd

            user_role, username = self._get_current_user_session()
            vendedor = username if username else "Vendedor"

            exito = False
            msg_backend = "Error desconocido"

            # 2. Pasamos items_para_bd al backend
            if self.editing_order_code:
                order_code = self.editing_order_code
                resultado = update_order(order_code, total_pedido, ref_text, items_para_bd)
            else:
                rand_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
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

            for btn in self.actions_buttons.controls:
                btn.disabled = False

            if exito:
                self.items_pedido = get_orders_by_client(rif_cliente, user_role, username)
                self.editing_order_code = None
                self.is_new_order_mode = False
                self.actions_buttons.visible = False
                self.orders_card.visible = True
                self.btn_inventory_only.visible = False
                self.btn_back.visible = True
                self.txt_referencia_pedido.visible = False
                self.lbl_state_view.value = "Historial de Pedidos."
                self.lbl_state_view.color = "#666666"
                self.placeholder_table.columns = self._get_history_columns()
                self.placeholder_table.rows = self._build_table_rows(self.items_pedido)
                self._refresh_deliveries_if_mounted()

            self.ui.page.update()

        self.ui.page.run_thread(process_save)


    def on_click_manage_orders(self, order):
        """Carga el pedido existente en la tabla editable para añadir o quitar ítems."""
        self.editing_order_code = order.get("codigo") or order.get("codigo_pedido")
        self.is_new_order_mode = True
        self.actions_buttons.visible = True
        self.orders_card.visible = False
        self.btn_inventory_only.visible = True
        self.btn_back.visible = False
        self.txt_referencia_pedido.visible = True
        
        
        self.txt_referencia_pedido.value = order.get("referencia", "")

        raw_items = order.get("items", order.get("detalles", []))

        estado = str(order.get("estado", "PENDIENTE")).upper()
        if estado in ["ENTREGADO", "CANCELADO"]:
            snack = ft.SnackBar(
                ft.Text("Este pedido ya fue entregado o cancelado y no se puede modificar."), 
                bgcolor=ft.colors.RED
            )
            self.ui.page.overlay.append(snack)
            snack.open = True
            self.ui.page.update()
            return
        
  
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
                "total": subtotal_real
            })
        
        self.lbl_state_view.value = f"Modificando Pedido #{self.editing_order_code}..."
        self.lbl_state_view.color = "#FFC107"
        
        self.placeholder_table.columns = self._get_new_order_columns()
        self.placeholder_table.rows = self._build_table_rows(self.new_order_items)
        self.ui.page.update()
        self.input_coder.focus()


    def on_click_see_orders(self, order):

        order_code = order.get("codigo") or order.get("codigo_pedido", "---")
        referencia = order.get("referencia", "Sin referencia")
        estado = str(order.get("estado", "PENDIENTE")).upper()

        items = order.get("items") or order.get("detalles") or order.get("productos") or []
        
        item_controls = []
        total_pedido_recalculado = 0.0

        for it in items:
            p_code = it.get("codigo_producto") or it.get("codigo", "---")
            p_desc = it.get("producto") or it.get("descripcion") or f"Producto {p_code}"
            
            p_cant_total = int(it.get("cantidad", 0))
            precio_paquete = float(it.get("precio_unitario") if it.get("precio_unitario") is not None else it.get("precio", 0.0))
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
                        content=ft.Text(f"📦 {paquetes} Paq.", color="#60A5FA", size=11, weight=ft.FontWeight.BOLD),
                        bgcolor="#1E3A8A",
                        padding=ft.padding.symmetric(horizontal=8, vertical=3),
                        border_radius=6
                    )
                )
            if unidades_sueltas > 0:
                badges.append(
                    ft.Container(
                        content=ft.Text(f"🧩 {unidades_sueltas} Unid. sueltas", color="#FBBF24", size=11, weight=ft.FontWeight.BOLD),
                        bgcolor="#78350F",
                        padding=ft.padding.symmetric(horizontal=8, vertical=3),
                        border_radius=6
                    )
                )
            if not badges:
                badges.append(
                    ft.Container(
                        content=ft.Text("📦 0 Paq.", color="#9CA3AF", size=11),
                        bgcolor="#374151",
                        padding=ft.padding.symmetric(horizontal=8, vertical=3),
                        border_radius=6
                    )
                )

            
            item_controls.append(
                ft.Container(
                    padding=12,
                    bgcolor="#1F2937",
                    border=ft.border.all(1, "#374151"),
                    border_radius=10,
                    content=ft.Column([
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(p_desc, color="#F9FAFB", weight=ft.FontWeight.BOLD, size=14, expand=True),
                                ft.Text(f"${p_subtotal:.2f}", color="#34D399", weight=ft.FontWeight.BOLD, size=16)
                            ]
                        ),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Row([
                                    ft.Container(
                                        content=ft.Text(f"COD: {p_code}", color="#9CA3AF", size=10, weight=ft.FontWeight.BOLD),
                                        bgcolor="#111827",
                                        padding=ft.padding.symmetric(horizontal=6, vertical=2),
                                        border_radius=4
                                    ),
                                    *badges
                                ], spacing=6),
                                ft.Text(
                                    f"${precio_paquete:.2f} / Paq. ({u_por_paq} u/paq)",
                                    color="#9CA3AF",
                                    size=11,
                                    italic=True
                                )
                            ]
                        )
                    ], spacing=8)
                )
            )

        total_final = total_pedido_recalculado if items else float(order.get("total", 0.0))
        color_estado = "#FBBF24" if estado == "PENDIENTE" else "#34D399"
        
        dialog = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.icons.RECEIPT_LONG_ROUNDED, color="#60A5FA", size=24),
                ft.Text(f"Pedido #{order_code}", color="#F9FAFB", weight=ft.FontWeight.BOLD, size=18)
            ], spacing=10),
            content=ft.Container(
                width=500,
                height=420,
                content=ft.Column([

                    ft.Container(
                        padding=10,
                        bgcolor="#111827",
                        border_radius=8,
                        border=ft.border.all(1, "#1F2937"),
                        content=ft.Row([
                            ft.Column([
                                ft.Text("REFERENCIA / NOTA", color="#6B7280", size=10, weight=ft.FontWeight.BOLD),
                                ft.Text(referencia, color="#E5E7EB", size=12, italic=True)
                            ], expand=True),
                            ft.Column([
                                ft.Text("ESTADO", color="#6B7280", size=10, weight=ft.FontWeight.BOLD),
                                ft.Container(
                                    content=ft.Text(estado, color=color_estado, weight=ft.FontWeight.BOLD, size=11),
                                    bgcolor="#1F2937",
                                    padding=ft.padding.symmetric(horizontal=8, vertical=2),
                                    border_radius=4
                                )
                            ], horizontal_alignment=ft.CrossAxisAlignment.END)
                        ])
                    ),
                    
                    ft.Text("DESGLOSE DE PRODUCTOS", color="#9CA3AF", size=11, weight=ft.FontWeight.BOLD),
                    
                    ft.Container(
                        content=ft.ListView(
                            controls=item_controls if item_controls else [
                                ft.Text("No hay productos en este pedido.", color="#6B7280", italic=True)
                            ],
                            expand=True,
                            spacing=8
                        ),
                        expand=True
                    ),
                    
                    ft.Divider(color="#374151"),
                    
                    ft.Container(
                        padding=12,
                        bgcolor="#0F172A",
                        border=ft.border.all(1, "#3B82F6"),
                        border_radius=10,
                        content=ft.Row([
                            ft.Text("TOTAL A PAGAR", color="#F9FAFB", weight=ft.FontWeight.BOLD, size=13),
                            ft.Text(f"${total_final:.2f}", color="#34D399", weight=ft.FontWeight.BOLD, size=20)
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                    )
                ], spacing=10)
            ),
            bgcolor="#18181B",
            actions=[
                ft.TextButton(
                    "CERRAR",
                    style=ft.ButtonStyle(color="#9CA3AF"),
                    on_click=lambda e: setattr(dialog, "open", False) or self.ui.page.update()
                )
            ]
        )
        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()

    def on_click_delete_order(self, order):

        estado = str(order.get("estado", "PENDIENTE")).upper()
        if estado in ["ENTREGADO", "CANCELADO"]:
            snack = ft.SnackBar(
                ft.Text("Este pedido ya fue entregado o cancelado y no se puede eliminar."), 
                bgcolor=ft.colors.RED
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
                    from Backend.dlb_manager import delete_order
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
                    if order in self.items_pedido:
                        self.items_pedido.remove(order)
                    self.placeholder_table.rows = self._build_table_rows(self.items_pedido)
                    snack = ft.SnackBar(ft.Text(msg_backend), bgcolor=ft.colors.GREEN)
                    self._refresh_deliveries_if_mounted()
                else:
                    snack = ft.SnackBar(ft.Text(msg_backend), bgcolor=ft.colors.RED)

                self.ui.page.overlay.append(snack)
                snack.open = True
                self.ui.page.update()

            self.ui.page.run_thread(process_delete)

        dialog = ft.AlertDialog(
            title=ft.Text("Confirmar eliminación", color="#ffffff"),
            content=ft.Text(f"¿Estás seguro de que deseas eliminar el pedido #{order_code}? Esta acción no se puede deshacer.", color="#b3b3b3"),
            bgcolor="#1e1e1e",
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: setattr(dialog, "open", False) or self.ui.page.update()),
                ft.ElevatedButton("Eliminar", bgcolor="#F44336", color="#ffffff", on_click=confirm_delete)
            ]
        )
        
        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()

    def on_click_back(self, e):
        if self.customer_view:
            self.customer_view.lbl_main_title.visible = True
            self.customer_view.search_bar.visible = True
            
            if self.customer_view.selected_client:
                self.customer_view.result_card.visible = True
            else:
                self.customer_view.result_card.visible = False
            
            self.customer_view.form_container.controls = [self.customer_view.raw_form]
            self.customer_view.form_container.visible = False
            
            self.customer_view.form_container.update()
            self.ui.page.update()
    

    def on_coder_change(self, e):
        """Busca y sugiere el producto en tiempo real mientras se escribe el código."""
        query = (self.input_coder.value or "").strip()

        if not query:
            self.selected_product = None 
            self.lbl_preview_desc.value = "---"
            self.lbl_preview_desc.color = "#666666"
            self.lbl_preview_price.value = "---"
            self.lbl_preview_price.color = "#666666"
            self.ui.page.update()
            return

        matches = search_products(query)

        if matches:
            first = matches[0]
            self.selected_product = first 
            desc = first["descripcion"]
            costo_regular = float(first["costo"])
            precio_oferta = float(first.get("precio_oferta", 0.0))

            if self.chk_oferta.value and precio_oferta > 0:
                precio_final = precio_oferta
                etiqueta = f"{desc}"
                color_precio = "#4CAF50"
            else:
                precio_final = costo_regular
                etiqueta = desc
                color_precio = "#ffffff"

            self.lbl_preview_desc.value = etiqueta
            self.lbl_preview_desc.color = "#2196F3"
            self.lbl_preview_price.value = f"${precio_final:.2f}"
            self.lbl_preview_price.color = color_precio
        else:
            self.selected_product = None  
            self.lbl_preview_desc.value = "No encontrado"
            self.lbl_preview_desc.color = "#F44336"
            self.lbl_preview_price.value = "---"
            self.lbl_preview_price.color = "#666666"

        self.ui.page.update()


    def open_inventory_modal(self, e):

        def copy_code(c_text):
            """Copia el código al portapapeles y muestra una notificación visual."""
            self.ui.page.set_clipboard(c_text)
            snack = ft.SnackBar(
                ft.Text(f"Código '{c_text}' copiado al portapapeles"),
                bgcolor=ft.colors.GREEN,
                duration=2000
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


                if tasa:
                    precio_bs = cost * tasa
                else:
                    precio_bs = float(p.get("precio_bs", 0.0) or 0.0)

                # --- CÁLCULO DE PAQUETES ROBUSTO ---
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
                        bgcolor="#262626",
                        border=ft.border.all(1, "#333333"),
                        border_radius=8,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Column([
                                    ft.Text(desc, color="#ffffff", weight=ft.FontWeight.BOLD, size=14),
                                    ft.Row([
                                        ft.Container(
                                            content=ft.Text(f"COD: {code}", color="#2196F3", size=11, weight=ft.FontWeight.BOLD),
                                            bgcolor="#1e293b",
                                            padding=ft.padding.symmetric(horizontal=6, vertical=2),
                                            border_radius=4
                                        ),
                                        ft.IconButton(
                                            icon=ft.icons.COPY_ROUNDED,
                                            icon_color="#2196F3",
                                            icon_size=16,
                                            tooltip="Copiar código",
                                            width=24,
                                            height=24,
                                            style=ft.ButtonStyle(padding=0),
                                            on_click=lambda e, c=code: copy_code(c)
                                        )
                                    ], spacing=4)
                                ], spacing=4, expand=True),

                                ft.Row([
                                    ft.Column([
                                        ft.Text("Paquetes", color="#666666", size=10, text_align=ft.TextAlign.CENTER),
                                        ft.Text(f"{paquetes}", color=qty_color, weight=ft.FontWeight.BOLD, size=12)
                                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                                    ft.Container(width=10),
                                    ft.Column([
                                        ft.Text("Precio.", color="#666666", size=10, text_align=ft.TextAlign.CENTER),
                                        ft.Text(f"${cost:.2f} | Bs. {precio_bs:,.2f}", color="#4CAF50", weight=ft.FontWeight.BOLD, size=12)
                                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
                                ], alignment=ft.MainAxisAlignment.END)
                            ]
                        )
                    )
                )
            return controls if controls else [ft.Text("No se encontraron productos.", color="#666666", italic=True)]


        all_products = []
        list_view = ft.ListView(expand=True, spacing=8)
        list_view.controls = [ft.ProgressRing(), ft.Text("Cargando inventario...", color="#2196F3", italic=True)]
        lbl_total = ft.Text("Buscando en la base de datos...", color="#b3b3b3", size=12)

        def filter_products(e=None):
            query = search_field.value.strip().lower()
            if not query:
                filtered = all_products
            else:
                filtered = [
                    p for p in all_products
                    if query in str(p.get("codigo") or p.get("code", "")).lower() or
                    query in str(p.get("descripcion") or p.get("desc", "")).lower()
                ]
            
            list_view.controls = build_product_items(filtered)
            lbl_total.value = f"Total registrado: {len(filtered)} producto(s)"
            self.ui.page.update()

        search_field = ft.TextField(
            hint_text="Buscar producto o código...",
            prefix_icon=ft.icons.SEARCH_ROUNDED,
            border_color="#2196F3",
            bgcolor="#2c2c2c",
            color="#ffffff",
            hint_style=ft.TextStyle(color="#666666"),
            text_size=13,
            height=40,
            expand=True,
            on_change=filter_products,
            on_submit=filter_products
        )

        btn_search = ft.IconButton(
            icon=ft.icons.SEARCH_ROUNDED,
            icon_color="#ffffff",
            bgcolor="#2196F3",
            tooltip="Buscar",
            on_click=filter_products
        )


        dialog = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.icons.INVENTORY_2_ROUNDED, color="#2196F3", size=24),
                ft.Text("Inventario de Productos", color="#ffffff", weight=ft.FontWeight.BOLD, size=18)
            ], spacing=10),
            content=ft.Container(
                width=480, height=450,
                content=ft.Column([
                    ft.Row([search_field, btn_search], alignment=ft.MainAxisAlignment.START),
                    lbl_total,
                    ft.Container(content=list_view, expand=True)
                ], spacing=10)
            ),
            bgcolor="#1e1e1e",
            actions=[
                ft.ElevatedButton("CERRAR", bgcolor="#333333", color="#ffffff", on_click=lambda e: setattr(dialog, "open", False) or self.ui.page.update())
            ]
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


    def _get_current_user_session(self):
        """Obtiene el rol y el nombre exacto del usuario activo en la sesión."""
        username = ""
        role = ""

        raw_user = None
        for attr in ["usuario", "username", "nombre_usuario", "usuario_actual", "user", "logged_user", "nombre"]:
            val = getattr(self.ui, attr, None)
            if val:
                raw_user = val
                break

        if isinstance(raw_user, dict):
            username = raw_user.get("nombre_usuario") or raw_user.get("username") or raw_user.get("nombre") or raw_user.get("usuario") or ""
            role = raw_user.get("rol") or raw_user.get("role") or ""
        elif hasattr(raw_user, "nombre_usuario"):
            username = getattr(raw_user, "nombre_usuario", "")
            role = getattr(raw_user, "rol", "")
        elif hasattr(raw_user, "nombre"):
            username = getattr(raw_user, "nombre", "")
            role = getattr(raw_user, "rol", "")
        elif isinstance(raw_user, str):
            username = raw_user

      
        if not role:
            for attr_rol in ["rol_usuario", "rol", "user_role", "role"]:
                r = getattr(self.ui, attr_rol, None)
                if r:
                    role = str(r).strip()
                    break

        return str(role).strip().lower(), str(username).strip()


    def _refresh_deliveries_if_mounted(self):
        deliveries_view = getattr(self.ui, "ui_deliveries", None)
        list_ctrl = getattr(deliveries_view, "list_deliveries", None) 
        if deliveries_view and list_ctrl and getattr(list_ctrl, "page", None) is not None:
            deliveries_view.load_deliveries()
            deliveries_view.refresh_cards()
    
