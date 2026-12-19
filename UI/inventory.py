import flet as ft
import requests
from Backend.dlb_manager import get_all_products , delete_product , get_tasa_bcv_db, update_tasa_bcv_db
from products import ProductFormModal
class InventoryView: 

    def __init__(self, ui_parent):
        self.ui = ui_parent
        self.inventory_data = [] 
        self.filtered_data = [] 
        self.list_items = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO)
        self.tasa_bcv = None
    
        


    def get_content(self):
        self.list_items = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO)
        
        self.search_field = ft.TextField(
            color="#1D1A1D",
            border_color="#1D1A1D",
            border_width=3,
            bgcolor="#ffffff",
            text_size=14,
            height=40,
            expand=True,
            on_change=self.filter_inventory,
            on_submit=self.filter_inventory,
        )

        btn_search = ft.IconButton(
            icon=ft.icons.SEARCH_ROUNDED,
            icon_color="#ffffff",
            bgcolor="#1D1A1D",
            tooltip="Buscar",
            on_click=self.filter_inventory,
        )

        btn_add_product = ft.ElevatedButton(
            text="Nuevo Producto",
            icon=ft.icons.ADD_ROUNDED,
            bgcolor="#5A7434",
            color="#ffffff",
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=5)),
            height=45,
            on_click=self.open_new_product_modal,
        )

        btn_tasa = ft.ElevatedButton(
            text="Tasa del Día",
            icon=ft.icons.CURRENCY_EXCHANGE_ROUNDED,
            bgcolor="#E09F00",
            color="#1D1A1D",
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=5)),
            height=45,
            on_click=self.open_tasa_modal,
        )

        list_header = ft.Container(
            padding=ft.padding.symmetric(horizontal=15, vertical=15), 
            bgcolor="#ffffff",
            border=ft.border.all(3, "#1D1A1D"),
            border_radius=10,
            
            content=ft.Row([
                ft.Text("Código", weight=ft.FontWeight.BOLD, color="#1D1A1D", size=15, expand=1, text_align=ft.TextAlign.START),
                ft.Text("Descripción", weight=ft.FontWeight.BOLD, color="#1D1A1D", size=15, expand=1, text_align=ft.TextAlign.START),
                ft.Text("Stock", weight=ft.FontWeight.BOLD, color="#1D1A1D", size=14, expand=1, text_align=ft.TextAlign.CENTER), 
                ft.Text("Unidades", weight=ft.FontWeight.BOLD, color="#1D1A1D", size=15, expand=1, text_align=ft.TextAlign.CENTER),
                ft.Text("Precio Bs.", weight=ft.FontWeight.BOLD, color="#1D1A1D", size=15, expand=1, text_align=ft.TextAlign.CENTER),
                ft.Text("Precio USD", weight=ft.FontWeight.BOLD, color="#1D1A1D", size=15, expand=1, text_align=ft.TextAlign.CENTER),
                ft.Text("Oferta", weight=ft.FontWeight.BOLD, color="#1D1A1D", size=15, expand=1, text_align=ft.TextAlign.CENTER),
                ft.Text("Totales", weight=ft.FontWeight.BOLD, color="#1D1A1D", size=15, expand=1, text_align=ft.TextAlign.CENTER),
                ft.Text("Acciones", weight=ft.FontWeight.BOLD, color="#1D1A1D", size=15, expand=1, text_align=ft.TextAlign.CENTER),
            ])
        )

        
        def load_initial_inventory():
            self.tasa_bcv = get_tasa_bcv_db()
            self.inventory_data = get_all_products()
            self.filtered_data = self.inventory_data.copy()
            self.refresh_inventory()
            self.update_summary_cards()

      
        self.ui.page.run_thread(load_initial_inventory)

       
        return ft.Container(
            alignment=ft.alignment.top_left,
            expand=True,
            padding=20,
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text("INVENTARIO", color="#1D1A1D", size=28, weight=ft.FontWeight.BOLD),
                            ft.Container(width=15), 
                            self.search_field,
                            btn_search, 
                            ft.Container(width=10),
                            btn_tasa,
                            ft.Container(width=10), 
                            btn_add_product
                        ],
                        alignment=ft.MainAxisAlignment.START,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Divider(color="#1D1A1D", height=25),
                    self.get_summary_cards(),
                    ft.Container(height=10),
                    list_header,
                    ft.Container(
                        content=self.list_items,
                        expand=True,
                    )
                ],
                expand=True,
            )
        )

       

        

    def get_summary_cards(self):
        # 1. Guardamos los Textos en 'self' para poder modificarlos luego
        self.lbl_total_items = ft.Text("0", color="#5A7434", size=28, weight=ft.FontWeight.BOLD)
        self.lbl_low_stock = ft.Text("0", color=ft.colors.ORANGE_700, size=28, weight=ft.FontWeight.BOLD)
        self.lbl_out_of_stock = ft.Text("0", color=ft.colors.RED_700, size=28, weight=ft.FontWeight.BOLD)

        def create_kpi_card(title, text_control, icon):
            return ft.Container(
                bgcolor="#ffffff",
                border_radius=10,
                border=ft.border.all(3, "#1D1A1D"),
                padding=20,
                expand=1,
                content=ft.Row([
                    ft.Column([
                        ft.Text(title, color="#1D1A1D", size=14),
                        text_control, 
                    ], spacing=2),
                    ft.Icon(icon, color="#E09F00", size=45),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
            )

        row_cards = ft.Row([
            create_kpi_card("Total Productos", self.lbl_total_items, ft.icons.INVENTORY_2_OUTLINED),
            create_kpi_card("Bajo Stock", self.lbl_low_stock, ft.icons.WARNING_AMBER_ROUNDED),
            create_kpi_card("Agotados", self.lbl_out_of_stock, ft.icons.INVENTORY_ROUNDED),
        ], spacing=15)

       
        self.update_summary_cards()

        return row_cards
    def update_summary_cards(self):
        total_items = len(self.inventory_data)
        
       
        low_stock = sum(1 for x in self.inventory_data if 0 < int(x.get('cantidad') or x.get('stock') or 0) < 10)
        out_of_stock = sum(1 for x in self.inventory_data if int(x.get('cantidad') or x.get('stock') or 0) == 0)

        self.lbl_total_items.value = str(total_items)
        self.lbl_low_stock.value = str(low_stock)
        self.lbl_out_of_stock.value = str(out_of_stock)

        try:
            self.lbl_total_items.update()
            self.lbl_low_stock.update()
            self.lbl_out_of_stock.update()
        except Exception:
            pass

    def refresh_inventory(self):
        self.list_items.controls.clear()
        bg_row = "#DDE3EA" 

        def create_action_button(icon_name, bg_color, on_click_func, label=None, tooltip=None):
            btn = ft.Container(
                content=ft.Icon(icon_name, color=ft.colors.WHITE, size=18),
                bgcolor=bg_color,
                width=35,
                height=35,
                border_radius=5,
                alignment=ft.alignment.center,
                tooltip=tooltip or label,
                on_click=on_click_func,
                ink=True,
            )
            if not label:
                return btn
            return ft.Column(
                [
                    btn,
                    ft.Text(label, size=11, color=ft.colors.BLACK87),
                ],
                spacing=2,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )

        for item in self.filtered_data:
            cant_unidades = int(item.get('cantidad') or item.get('stock') or 0)

            if cant_unidades == 0:
                qty_color = ft.colors.RED_700
            elif cant_unidades < 10:
                qty_color = ft.colors.ORANGE_700
            else:
                qty_color = ft.colors.GREEN_700

            u_paq = int(item.get('unidades_por_paquete') or 1)
            if u_paq <= 0:
                u_paq = 1

            if "stock_paquetes" in item and item["stock_paquetes"] is not None:
                stock_paquetes = int(item["stock_paquetes"])
            else:
                stock_paquetes = cant_unidades // u_paq

            sueltas = item.get('unidades_sueltas', cant_unidades % u_paq)
            precio_bs = item.get('precio_bs', 0.0)
            precio_oferta = item.get('precio_oferta', 0.0)
            oferta_text = f"${precio_oferta:.2f}" if precio_oferta > 0 else "-"
            oferta_color = ft.colors.GREEN_800 if precio_oferta > 0 else ft.colors.BLACK54
            cod_visible = item['codigo'][:10] + "..." if len(item['codigo']) > 10 else item['codigo']
            desc_visible = item['descripcion'][:20] + "..." if len(item['descripcion']) > 20 else item['descripcion']

            texto_stock_display = f"{stock_paquetes}"

            if self.tasa_bcv:

                precio_bs = item['costo'] * self.tasa_bcv
            else:

                precio_bs = item.get('precio_bs', 0.0)
                

            widget_codigo = ft.Container(
                expand=1,
                alignment=ft.alignment.center_left,
                tooltip=item['codigo'], 
                content=ft.Text(
                    cod_visible,  
                    color=ft.colors.BLACK87, 
                    size=13, 
                    max_lines=1, 
                    text_align=ft.TextAlign.START
                )
            )

            widget_descripcion = ft.Container(
                expand=1,
                alignment=ft.alignment.center_left,
                tooltip=item['descripcion'], 
                content=ft.Text(
                    desc_visible, 
                    color=ft.colors.BLACK87, 
                    size=13, 
                    max_lines=1, 
                    overflow=ft.TextOverflow.ELLIPSIS, 
                    text_align=ft.TextAlign.START
                )
            )

            widget_stock = ft.Container(
                expand=1,
                alignment=ft.alignment.center,
                tooltip=f"Paquete de {u_paq} unidades , unidades sueltas: {sueltas}",  
                content=ft.Text(
                    texto_stock_display, 
                    color=ft.colors.BLUE_900, 
                    size=13, 
                    weight=ft.FontWeight.BOLD, 
                    text_align=ft.TextAlign.CENTER
                )
            )

            btn_totales_columna = ft.Container(
            expand=1,
            alignment=ft.alignment.center,
            content=create_action_button(
                ft.icons.REMOVE_RED_EYE,
                "#E09F00",
                lambda e, p=item: self.show_totals_dialog(p),
                tooltip="Ver totales",
            ),
        )


            row_item = ft.Container(
                bgcolor=bg_row,
                border_radius=8,
                padding=ft.padding.symmetric(horizontal=15, vertical=10),
                content=ft.Row([
                    widget_codigo,
                    widget_descripcion,
                    widget_stock,
                    ft.Text(f"{cant_unidades}", color=qty_color, size=13, weight=ft.FontWeight.BOLD, expand=1, text_align=ft.TextAlign.CENTER),
                    ft.Text(f"{precio_bs:.2f}", color=ft.colors.BLACK87, size=13, weight=ft.FontWeight.W_500, expand=1, text_align=ft.TextAlign.CENTER),
                    ft.Text(f"{item['costo']:.2f}", color=ft.colors.BLACK87, size=13, expand=1, text_align=ft.TextAlign.CENTER),
                    ft.Text(oferta_text, color=oferta_color, size=13, weight=ft.FontWeight.BOLD, expand=1, text_align=ft.TextAlign.CENTER),
                    btn_totales_columna,
                    ft.Row(
                    [
                        create_action_button(
                        ft.icons.EDIT,
                        "#5A7434",
                        lambda e, p=item: self.open_edit_modal(p),
                        tooltip="Modificar",
                    ),
                    create_action_button(
                        ft.icons.DELETE,
                        "#E53935",
                        lambda e, p=item: self.open_delete_modal(p),
                        tooltip="Eliminar",
                    ),
                    ], expand=1, alignment=ft.MainAxisAlignment.CENTER, spacing=10)
                    
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER)
            )
            self.list_items.controls.append(row_item)

        try:
            self.list_items.update()
        except Exception:
            pass


    def open_new_product_modal(self, e):
        modal = ProductFormModal(self.ui, self.reload_data)
        modal.show()

    def reload_data(self):
        def background_reload():
            self.inventory_data = get_all_products()
            self.filter_inventory(None)
            self.update_summary_cards()
            self.ui.page.update()
            
        self.ui.page.run_thread(background_reload)  

    def open_delete_modal(self, product):
        """Abre un modal para confirmar si se desea eliminar el producto."""
        def confirm_delete(e):
            success, message = delete_product(product["codigo"])
            self.ui.page.dialog.open = False

            if success:
                self.reload_data()
                self.ui.page.snack_bar = ft.SnackBar(
                    ft.Text(message, color="#ffffff"),
                    bgcolor="#5A7434",
                )
            else:
                self.ui.page.snack_bar = ft.SnackBar(
                    ft.Text(message, color="#ffffff"),
                    bgcolor="#E53935",
                )

            self.ui.page.snack_bar.open = True
            self.ui.page.update()

        def cancel_delete(e):
            self.ui.page.dialog.open = False
            self.ui.page.update()

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#ffffff",
            shape=ft.RoundedRectangleBorder(radius=8),
            title=ft.Row(
                [
                    ft.Icon(ft.icons.WARNING_AMBER_ROUNDED, color="#E09F00", size=24),
                    ft.Text(
                        "Confirmar Eliminación",
                        color="#1D1A1D",
                        size=18,
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
                spacing=8,
            ),
            content=ft.Container(
                width=360,
                content=ft.Text(
                    f"¿Estás seguro de que deseas eliminar el producto: {product['codigo']} - {product['descripcion']}?",
                    color="#1D1A1D",
                    size=13,
                ),
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=cancel_delete,
                    style=ft.ButtonStyle(color="#1D1A1D"),
                ),
                ft.ElevatedButton(
                    "Sí, Eliminar",
                    color="#ffffff",
                    bgcolor="#E53935",
                    on_click=confirm_delete,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.ui.page.dialog = dlg
        dlg.open = True
        self.ui.page.update()

    def open_edit_modal(self, product):
        """Abre el modal reutilizado en modo edición pasándole el producto."""
        modal = ProductFormModal(self.ui, self.reload_data, product=product)
        modal.show()


    def filter_inventory(self, e):
        query = (self.search_field.value or "").strip().lower()

        if not query:

            self.filtered_data = self.inventory_data.copy()
        else:

            self.filtered_data = [
                item for item in self.inventory_data
                if query in str(item.get("codigo") or "").lower()
                or query in str(item.get("descripcion") or "").lower()
                or query in str(item.get("categoria") or "").lower()
            ]

        self.refresh_inventory()
        try:
            self.ui.page.update()
        except Exception:
            pass

    def show_totals_dialog(self, product):
        stock_total_unidades = product.get("cantidad", 0)
        cantidad_por_paquete = product.get("unidades_por_paquete", 1) or 1

        precio_paquete_usd = product.get("costo", 0.0)
        if self.tasa_bcv:
            precio_paquete_bs = precio_paquete_usd * self.tasa_bcv
        else:
            precio_paquete_bs = product.get("precio_bs", 0.0)

        oferta_paquete_usd = product.get("precio_oferta", 0.0)


        
        precio_unitario_usd = precio_paquete_usd / cantidad_por_paquete


        precio_unitario_bs = precio_paquete_bs / cantidad_por_paquete

        total_stock_usd = precio_unitario_usd * stock_total_unidades
        total_stock_bs = precio_unitario_bs * stock_total_unidades

        total_stock_oferta_bs = 0.0
        if oferta_paquete_usd > 0:
            oferta_unitaria_usd = oferta_paquete_usd / cantidad_por_paquete
            total_stock_oferta_usd = oferta_unitaria_usd * stock_total_unidades

            if self.tasa_bcv:
                total_stock_oferta_bs = total_stock_oferta_usd * self.tasa_bcv
            elif precio_paquete_usd > 0:
                tasa_implicita = precio_paquete_bs / precio_paquete_usd
                total_stock_oferta_bs = total_stock_oferta_usd * tasa_implicita

        def create_card(title, usd_val, bs_val, border_color, accent_color):
            row_contents = [
                ft.Text(f"$ {usd_val:,.2f}", size=18, color=accent_color, weight=ft.FontWeight.BOLD)
            ]
            
            if bs_val > 0:
                row_contents.append(
                    ft.Text(f"|  Bs. {bs_val:,.2f}", size=15, color="#1D1A1D", weight=ft.FontWeight.W_500)
                )

            return ft.Container(
                content=ft.Column(
                    [
                        ft.Text(title, size=11, color="#555555", weight=ft.FontWeight.BOLD),
                        ft.Row(row_contents, spacing=10),
                    ],
                    spacing=3,
                ),
                bgcolor="#ffffff",
                padding=12,
                border_radius=8,
                border=ft.border.all(2, border_color),
                width=320,
            )


        cards = [
            create_card(
                "PRECIO UNITARIO",
                precio_unitario_usd,
                precio_unitario_bs,
                "#1D1A1D",
                "#E09F00",
            ),
            create_card(
                f"PRECIO TOTAL POR STOCK ({stock_total_unidades} unds.)",
                total_stock_usd,
                total_stock_bs,
                "#5A7434",
                "#5A7434",
            ),
        ]


        if oferta_paquete_usd > 0:
            oferta_unitaria_usd = oferta_paquete_usd / cantidad_por_paquete
            total_stock_oferta = oferta_unitaria_usd * stock_total_unidades

            cards.append(
                create_card(
                    f"TOTAL POR STOCK EN OFERTA ({stock_total_unidades} unds.)",
                    total_stock_oferta,
                    total_stock_oferta_bs,
                    "#E09F00",
                    "#E09F00",
                )
            )

        dialog = ft.AlertDialog(
            bgcolor="#ffffff",
            shape=ft.RoundedRectangleBorder(radius=8),
            title=ft.Row(
                [
                    ft.Icon(ft.icons.CALCULATE_ROUNDED, color="#E09F00", size=26),
                    ft.Text(
                        f"Totales - {product['codigo']}",
                        size=18,
                        weight=ft.FontWeight.BOLD,
                        color="#1D1A1D",
                    ),
                ],
                spacing=10,
            ),
            content=ft.Container(
                width=320,
                content=ft.Column(cards, tight=True, spacing=12),
            ),
            actions=[
                ft.TextButton(
                    "Cerrar",
                    on_click=lambda _: self.ui.page.close(dialog),
                    style=ft.ButtonStyle(color="#1D1A1D"),
                )
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        self.ui.page.open(dialog)

    def open_tasa_modal(self, e):
        # Campo para entrada manual estilizado y simétrico
        txt_manual = ft.TextField(
            label="Ej: 36.50",
            label_style=ft.TextStyle(color="#555555"),
            color="#1D1A1D",
            bgcolor="#ffffff",
            width=140,
            height=45,
            text_size=14,
            content_padding=ft.padding.symmetric(horizontal=12, vertical=0),
            border_color="#1D1A1D",
            focused_border_color="#5A7434",
            cursor_color="#5A7434",
            input_filter=ft.InputFilter(
                allow=True,
                regex_string=r"^[0-9]*\.?[0-9]*$",
                replacement_string="",
            ),
        )

        # Texto del estado actual
        texto_tasa_actual = f"Bs. {self.tasa_bcv:,.2f}" if self.tasa_bcv else "No definida (Usa BD)"

        # Contenedor visual para el estado (Estilo Badge/Alerta)
        status_container = ft.Container(
            content=ft.Row(
                [
                    ft.Icon(ft.icons.INFO_OUTLINE, color="#5A7434", size=20),
                    ft.Text(
                        f"Tasa actual: {texto_tasa_actual}",
                        color="#1D1A1D",
                        weight=ft.FontWeight.W_500,
                        size=14,
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            bgcolor="#ffffff",
            padding=10,
            border_radius=8,
            border=ft.border.all(2, "#1D1A1D"),
        )

        def close_dlg(e):
            self.ui.page.close(dlg)

        def apply_manual(e):
            if txt_manual.value:
                self.tasa_bcv = float(txt_manual.value)
                update_tasa_bcv_db(self.tasa_bcv)
                self.refresh_inventory()
                self.ui.page.update()
                close_dlg(e)

        def fetch_bcv(e):
            # Cambiar estado visual mientras carga
            status_container.content.controls[1].value = "Consultando BCV..."
            status_container.content.controls[1].color = "#E09F00"
            status_container.content.controls[0].name = ft.icons.HOURGLASS_TOP
            status_container.content.controls[0].color = "#E09F00"
            self.ui.page.update()

            def bg_task():
                try:
                    import requests

                    url = "https://ve.dolarapi.com/v1/dolares/oficial"
                    response = requests.get(url, timeout=10)
                    response.raise_for_status()

                    data = response.json()
                    self.tasa_bcv = float(data["promedio"])

                    update_tasa_bcv_db(self.tasa_bcv)

                    self.refresh_inventory()
                    self.ui.page.update()
                    close_dlg(e)

                except Exception as ex:
                    print(f"[ERROR API BCV] Ocurrió un problema: {ex}")
                    status_container.content.controls[1].value = "Error de conexión."
                    status_container.content.controls[1].color = ft.colors.RED_700
                    status_container.content.controls[0].name = ft.icons.ERROR_OUTLINE
                    status_container.content.controls[0].color = ft.colors.RED_700
                    self.ui.page.update()

            self.ui.page.run_thread(bg_task)

        dlg = ft.AlertDialog(
            bgcolor="#ffffff",
            title=ft.Row(
                [
                    ft.Icon(ft.icons.CURRENCY_EXCHANGE, color="#E09F00", size=28),
                    ft.Text("Configurar Tasa", color="#1D1A1D", size=18, weight=ft.FontWeight.BOLD),
                ],
                spacing=10,
            ),
            content=ft.Container(
                width=300,
                content=ft.Column(
                    [
                        status_container,
                        ft.Divider(color="#1D1A1D", height=20),
                        # --- SECCIÓN AUTOMÁTICA ---
                        ft.Text(
                            "Opción 1: Sincronización Automática",
                            color="#1D1A1D",
                            size=12,
                            weight=ft.FontWeight.BOLD,
                        ),
                        ft.ElevatedButton(
                            text="Obtener tasa del BCV",
                            icon=ft.icons.CLOUD_DOWNLOAD_OUTLINED,
                            on_click=fetch_bcv,
                            bgcolor="#E09F00",
                            color="#1D1A1D",
                            height=45,
                            width=300,
                            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                        ),
                        ft.Container(height=10),
                        # --- SECCIÓN MANUAL ---
                        ft.Text(
                            "Opción 2: Ingreso Manual",
                            color="#1D1A1D",
                            size=12,
                            weight=ft.FontWeight.BOLD,
                        ),
                        ft.Row(
                            [
                                txt_manual,
                                ft.ElevatedButton(
                                    text="Aplicar",
                                    icon=ft.icons.CHECK_CIRCLE_OUTLINE,
                                    on_click=apply_manual,
                                    bgcolor="#5A7434",
                                    color="#ffffff",
                                    height=45,
                                    width=150,
                                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                                ),
                            ],
                            spacing=10,
                            alignment=ft.MainAxisAlignment.START,
                        ),
                    ],
                    tight=True,
                    spacing=5,
                ),
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=close_dlg,
                    style=ft.ButtonStyle(color="#1D1A1D"),
                )
            ],
            actions_padding=ft.padding.only(right=10, bottom=10),
        )
        self.ui.page.open(dlg)

   