import flet as ft

from datetime import datetime, timedelta
from Backend.dlb_manager import get_orders_by_client
from detaills_orders import OrderDetailsView


class OrdersView:

    def __init__(self, ui_parent, customer_view_parent=None):
        self.ui = ui_parent
        self.customer_view = customer_view_parent
        self.details_view = OrderDetailsView(ui_parent, orders_view_parent=self)

        self.lbl_client_name = ft.Text("", color="#1D1D1D", weight=ft.FontWeight.BOLD, size=16)
        self.lbl_client_rif = ft.Text("", color="#1D1D1D", size=13)

        self.selected_client = None
        self.orders_card = None
        self.table_container = None
        self.history_list_view = None
        self.history_screen_box = None
        self.view_host = None
        self.items_pedido = []


        self.selected_filter_value = "30"
        self.filter_labels = {
            "30": "Últimos 30 días",
            "90": "Últimos 3 meses",
            "all": "Todos los pedidos",
        }

        self.lbl_filter_selected = ft.Text(
            self.filter_labels[self.selected_filter_value],
            color="#1A1D1A",
            size=13,
            text_align=ft.TextAlign.CENTER,
            expand=True,
        )

        def _on_select_filter(key: str):
            self.selected_filter_value = key
            self.lbl_filter_selected.value = self.filter_labels[key]
            self.on_filter_change(None)

        self.dropdown_filter = ft.PopupMenuButton(
            bgcolor="#ffffff",
            content=ft.Container(
                width=180,
                bgcolor="#ffffff",
                border=ft.border.all(3, "#1D1D1D"),
                border_radius=10,
                padding=ft.padding.symmetric(horizontal=10, vertical=10),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                    controls=[
                        self.lbl_filter_selected,
                        ft.Icon(ft.icons.ARROW_DROP_DOWN_ROUNDED, color="#1A1D1A", size=18),
                    ],
                ),
            ),
            items=[
                ft.PopupMenuItem(
                    content=ft.Container(
                        alignment=ft.alignment.center,
                        content=ft.Text("Últimos 30 días", color="#1A1D1A", size=13, text_align=ft.TextAlign.CENTER),
                    ),
                    on_click=lambda e, k="30": _on_select_filter(k),
                ),
                ft.PopupMenuItem(
                    content=ft.Container(
                        alignment=ft.alignment.center,
                        content=ft.Text("Últimos 3 meses", color="#1A1D1A", size=13, text_align=ft.TextAlign.CENTER),
                    ),
                    on_click=lambda e, k="90": _on_select_filter(k),
                ),
                ft.PopupMenuItem(
                    content=ft.Container(
                        alignment=ft.alignment.center,
                        content=ft.Text("Todos los pedidos", color="#1A1D1A", size=13, text_align=ft.TextAlign.CENTER),
                    ),
                    on_click=lambda e, k="all": _on_select_filter(k),
                ),
            ],
        )

    def _reload_orders(self):
        if self.selected_client:
            rif_cliente = self.selected_client.get("rif", "")
            user_role, username = self._get_current_user_session()
            self.items_pedido = get_orders_by_client(rif_cliente, user_role, username)
        else:
            self.items_pedido = []

    def get_content(self, client_data: dict = None) -> ft.Control:


        self.selected_client = client_data

        if client_data:
            self.lbl_client_name.value = client_data.get("nombre_negocio", "CLIENTE DESCONOCIDO")
            rif_cliente = client_data.get("rif", "")
            self.lbl_client_rif.value = f"RIF: {rif_cliente}"
            self._reload_orders()
        else:
            self.items_pedido = []

        

        self.orders_card = ft.Container(
            bgcolor="#ffffff",
            border=ft.border.all(3, "#1D1D1D"),
            border_radius=10,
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
                        spacing=2,
                    ),
                    ft.Row(
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.ElevatedButton(
                                content=ft.Icon(ft.icons.ADD_SHOPPING_CART_ROUNDED, color="#E09F00"),
                                bgcolor="#ffffff",
                                tooltip="Nuevo Pedido",
                                color="#1A1D1A",
                                style=ft.ButtonStyle(
                                side=ft.BorderSide(3, "#1D1D1D"),
                                ),
                                on_click=self.on_click_new_order,
                            ),
                            ft.ElevatedButton(
                                content=ft.Icon(ft.icons.VISIBILITY, color="#E09F00"),
                                bgcolor="#ffffff",
                                tooltip="Inventario",
                                color="#1A1D1A",
                                style=ft.ButtonStyle(
                                    side=ft.BorderSide(3, "#1D1D1D"),
                                ),
                                on_click=self.details_view.open_inventory_modal,
                            ),
                            ft.Row(
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                spacing=6,
                                controls=[
                                    self.dropdown_filter,
                                ],
                            ),
                        ],
                        spacing=8,
                    ),
                ],
            ),
        )

        self.table_container = ft.Container(
            bgcolor="#ffffff",
            border=ft.border.all(2, "#1A1D1A"),
            height=300,
            border_radius=10,
            padding=15,
            content=self._build_history_list_view(self._get_filtered_history_items()),
        )

        self.lbl_state_view = ft.Text(
            "Historial de Pedidos.",
            color="#1A1D1A",
            size=12,
            italic=True,
            text_align=ft.TextAlign.CENTER,
        )

        fil_back = ft.Row(
            alignment=ft.MainAxisAlignment.END,
            controls=[
                ft.TextButton(
                    content=ft.Icon(
                        ft.icons.ARROW_BACK_ROUNDED,
                        color="#1A1D1A",
                        size=30,
                    ),
                    tooltip="Volver",
                    style=ft.ButtonStyle(
                        color="#1A1D1A",
                        padding=ft.padding.symmetric(horizontal=8, vertical=4),
                        overlay_color=ft.colors.with_opacity(0.06, "#1A1D1A"),
                        ),
                    on_click=self.on_click_back,
                )
            ],
        )

        self.history_screen_box = ft.Column(
            controls=[
                ft.Container(
                    padding=ft.padding.only(top=10),
                    content=ft.Text(
                        "ZONA DE PEDIDOS",
                        color="#1A1D1A",
                        size=28,
                        weight=ft.FontWeight.BOLD,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ),
                ft.Container(height=20),
                self.orders_card,
                ft.Container(height=20),
                self.table_container,
                self.lbl_state_view,
                fil_back,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            spacing=10,
        )

        self.view_host = ft.Container(content=self.history_screen_box, expand=True)
        return self.view_host


    def return_from_details(self):
        self._reload_orders()
        self._refresh_history_view()
        if self.view_host is not None:
            self.view_host.content = self.history_screen_box
        self.ui.page.update()

    def on_click_new_order(self, e):
        if self.view_host is not None:
            self.view_host.content = self.details_view.start_new_order(
                client_data=self.selected_client,
                on_back=self.return_from_details,
            )
            self.ui.page.update()
            if self.details_view.input_coder.page is not None:
                self.details_view.input_coder.focus()

    def open_order_editor(self, order: dict):
        if self.view_host is not None:
            self.view_host.content = self.details_view.start_manage_order(
                client_data=self.selected_client,
                order=order,
                on_back=self.return_from_details,
            )
            self.ui.page.update()
            if self.details_view.input_coder.page is not None:
                self.details_view.input_coder.focus()

    def on_click_see_orders(self, order):
        self.details_view.on_click_see_orders(order, client_data=self.selected_client)

    def on_filter_change(self, e=None):
        if not self.items_pedido:
            return
        self._refresh_history_view()
        self.ui.page.update()

    def _get_filtered_history_items(self):
        if not self.items_pedido:
            return []

        filtro = getattr(self, "selected_filter_value", "all")
        if filtro == "all":
            return list(self.items_pedido)

        try:
            dias = int(filtro)
        except (ValueError, TypeError):
            return list(self.items_pedido)

        limite = datetime.now().date() - timedelta(days=dias)
        datos_filtrados = []

        for item in self.items_pedido:
            fecha_val = item.get("fecha")
            if fecha_val:
                try:
                    if hasattr(fecha_val, "date"):
                        f_item = fecha_val.date() if hasattr(fecha_val, "time") else fecha_val
                    else:
                        f_item = datetime.strptime(str(fecha_val).split(" ")[0], "%Y-%m-%d").date()

                    if f_item >= limite:
                        datos_filtrados.append(item)
                except (ValueError, TypeError, AttributeError):
                    datos_filtrados.append(item)
            else:
                datos_filtrados.append(item)

        return datos_filtrados

    def _build_history_header(self) -> ft.Container:
        return ft.Container(
            bgcolor="#ffffff",
            padding=ft.padding.symmetric(horizontal=14, vertical=10),
            border_radius=10,
            border=ft.border.all(2, "#E09F00"),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text("CÓDIGO", color="#1A1D1A", weight=ft.FontWeight.BOLD, size=12, text_align=ft.TextAlign.CENTER, expand=1),
                    ft.Text("FECHA", color="#1A1D1A", weight=ft.FontWeight.BOLD, size=12, text_align=ft.TextAlign.CENTER, expand=1),
                    ft.Text("REFERENCIA", color="#1A1D1A", weight=ft.FontWeight.BOLD, size=12, text_align=ft.TextAlign.CENTER, expand=1),
                    ft.Text("ESTADO", color="#1A1D1A", weight=ft.FontWeight.BOLD, size=12, text_align=ft.TextAlign.CENTER, expand=1),
                    ft.Text("TOTAL ($)", color="#1A1D1A", weight=ft.FontWeight.BOLD, size=12, text_align=ft.TextAlign.CENTER, expand=1),
                    ft.Container(width=24),
                ],
            ),
        )

    def _build_history_row(self, order: dict) -> ft.Container:
        cod = order.get("codigo") or order.get("codigo_pedido") or "---"
        fecha_raw = order.get("fecha", "---")
        fecha_str = fecha_raw.strftime("%Y-%m-%d") if hasattr(fecha_raw, "strftime") else str(fecha_raw or "---")
        ref = order.get("referencia") or "Sin referencia"
        estado = str(order.get("estado") or "PENDIENTE").strip().upper()
        total = float(order.get("total", 0.0) or 0.0)

        estado_lower = estado.lower()
        if estado_lower in ("entregado", "recibido", "received"):
            badge_bg = "#C8E6C9"
            badge_fg = "#1B5E20"
        elif estado_lower in ("en ruta", "ruta"):
            badge_bg = "#BCE0FD"
            badge_fg = "#1A5276"
        else:
            badge_bg = "#FFF3CD"
            badge_fg = "#7A5200"

        return ft.Container(
            bgcolor="#ffffff",
            border=ft.border.all(2, "#DFE3E1"),
            border_radius=6,
            padding=ft.padding.symmetric(horizontal=14, vertical=10),
            ink=True,
            on_click=lambda e, o=order: self.on_click_see_orders(o),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        content=ft.Text(f"#{cod}", color="#1D1D1D", weight=ft.FontWeight.BOLD, size=13, text_align=ft.TextAlign.CENTER),
                        expand=1,
                        alignment=ft.alignment.center,
                    ),
                    ft.Container(
                        content=ft.Text(fecha_str, color="#1D1D1D", size=13, text_align=ft.TextAlign.CENTER),
                        expand=1,
                        alignment=ft.alignment.center,
                    ),
                    ft.Container(
                        content=ft.Text(
                            ref,
                            color="#1D1D1D",
                            size=13,
                            text_align=ft.TextAlign.CENTER,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                            tooltip=ref,
                        ),
                        expand=1,
                        alignment=ft.alignment.center,
                    ),
                    ft.Container(
                        expand=1,
                        alignment=ft.alignment.center,
                        content=ft.Container(
                            content=ft.Text(estado.title(), color=badge_fg, size=12, weight=ft.FontWeight.BOLD),
                            bgcolor=badge_bg,
                            padding=ft.padding.symmetric(horizontal=10, vertical=4),
                            border_radius=12,
                        ),
                    ),
                    ft.Container(
                        content=ft.Text(f"${total:,.2f}", color="#1D1D1D", weight=ft.FontWeight.BOLD, size=13, text_align=ft.TextAlign.CENTER),
                        expand=1,
                        alignment=ft.alignment.center,
                    ),
                    ft.Container(
                        width=24,
                        alignment=ft.alignment.center,
                        content=ft.Icon(ft.icons.CHEVRON_RIGHT_ROUNDED, color="#1D1D1D", size=22),
                    ),
                ],
            ),
        )

    def _build_history_list_view(self, orders_list) -> ft.Column:
        rows_controls = [self._build_history_row(o) for o in orders_list]
        if not rows_controls:
            rows_controls = [
                ft.Container(
                    padding=20,
                    alignment=ft.alignment.center,
                    content=ft.Text("No hay pedidos en este rango.", color="#1D1D1D", italic=True, size=13),
                )
            ]

        self.history_list_view = ft.ListView(
            controls=rows_controls,
            spacing=8,
            expand=True,
        )

        return ft.Column(
            controls=[
                self._build_history_header(),
                self.history_list_view,
            ],
            spacing=8,
            expand=True,
        )

    def _refresh_history_view(self, orders_list=None):
        datos = orders_list if orders_list is not None else self._get_filtered_history_items()
        if self.table_container is not None:
            self.table_container.content = self._build_history_list_view(datos)

    def on_click_back(self, e):
        if self.customer_view:
            search_ctrl = getattr(self.customer_view, "search_bar", None)
            if search_ctrl is not None:
                if hasattr(search_ctrl, "value"):
                    search_ctrl.value = ""
                elif hasattr(search_ctrl, "controls"):
                    for ctrl in search_ctrl.controls:
                        if hasattr(ctrl, "value"):
                            ctrl.value = ""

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


    def _get_current_user_session(self):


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

