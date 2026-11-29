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
            hint_text="Buscar producto, SKU, categoría...",
            prefix_icon=ft.icons.SEARCH_ROUNDED,
            border_color="#2196F3",
            bgcolor="#2c2c2c",
            text_size=14,
            height=40,
            expand=True,
            on_submit= self.filter_inventory
        )

        btn_search = ft.IconButton(
            icon=ft.icons.SEARCH_ROUNDED,
            icon_color="#ffffff",
            bgcolor="#47A5F3",
            tooltip= "Buscar",
            on_click=self.filter_inventory
        )

        btn_add_product = ft.ElevatedButton(
            text="Nuevo Producto",
            icon=ft.icons.ADD_ROUNDED,
            bgcolor="#47A5F3",
            color="#ffffff",
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=5)),
            height=45,
            on_click=self.open_new_product_modal
        )

        btn_tasa = ft.ElevatedButton(
            text="Tasa del Día",
            icon=ft.icons.CURRENCY_EXCHANGE_ROUNDED,
            bgcolor="#4CAF50",
            color="#ffffff",
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=5)),
            height=45,
            on_click=self.open_tasa_modal
        )

        list_header = ft.Container(
            padding=ft.padding.symmetric(horizontal=15, vertical=15), 
            bgcolor="#DDE3EA",
            border_radius=8,
            content=ft.Row([
                ft.Text("Código", weight=ft.FontWeight.BOLD, color=ft.colors.BLACK87, size=15, expand=1, text_align=ft.TextAlign.START),
                ft.Text("Descripción", weight=ft.FontWeight.BOLD, color=ft.colors.BLACK87, size=15, expand=1, text_align=ft.TextAlign.START),
                ft.Text("Stock", weight=ft.FontWeight.BOLD, color=ft.colors.BLACK87, size=14, expand=1, text_align=ft.TextAlign.CENTER), 
                ft.Text("Unidades", weight=ft.FontWeight.BOLD, color=ft.colors.BLACK87, size=15, expand=1, text_align=ft.TextAlign.CENTER),
                ft.Text("Precio Bs.", weight=ft.FontWeight.BOLD, color=ft.colors.BLACK87, size=15, expand=1, text_align=ft.TextAlign.CENTER),
                ft.Text("Precio USD", weight=ft.FontWeight.BOLD, color=ft.colors.BLACK87, size=15, expand=1, text_align=ft.TextAlign.CENTER),
                ft.Text("Oferta", weight=ft.FontWeight.BOLD, color=ft.colors.BLACK87, size=15, expand=1, text_align=ft.TextAlign.CENTER),
                ft.Text("Totales", weight=ft.FontWeight.BOLD, color=ft.colors.BLACK87, size=15, expand=1, text_align=ft.TextAlign.CENTER),
                ft.Text("Acciones", weight=ft.FontWeight.BOLD, color=ft.colors.BLACK87, size=15, expand=1, text_align=ft.TextAlign.CENTER),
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
                            ft.Text("INVENTARIO", color="#ffffff", size=32, weight=ft.FontWeight.BOLD),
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
                    ft.Divider(color="#3d3d3d", height=25),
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
        self.lbl_total_items = ft.Text("0", color="#2196F3", size=28, weight=ft.FontWeight.BOLD)
        self.lbl_low_stock = ft.Text("0", color=ft.colors.ORANGE_700, size=28, weight=ft.FontWeight.BOLD)
        self.lbl_out_of_stock = ft.Text("0", color=ft.colors.RED_700, size=28, weight=ft.FontWeight.BOLD)

        def create_kpi_card(title, text_control, icon):
            return ft.Container(
                bgcolor="#2c2c2c",
                border_radius=8,
                padding=20,
                expand=1,
                content=ft.Row([
                    ft.Column([
                        ft.Text(title, color="#b3b3b3", size=14),
                        text_control, 
                    ], spacing=2),
                    ft.Icon(icon, color="#555555", size=45),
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

        def create_action_button(icon_name, bg_color, label, on_click_func):
            return ft.Column([
                ft.Container(
                    content=ft.Icon(icon_name, color=ft.colors.WHITE, size=18),
                    bgcolor=bg_color,
                    width=35,
                    height=35,
                    border_radius=5,
                    alignment=ft.alignment.center,
                    on_click=on_click_func, 
                    ink=True 
                ),
                ft.Text(label, size=11, color=ft.colors.BLACK87)
            ], spacing=2, horizontal_alignment=ft.CrossAxisAlignment.CENTER)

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
                    "#1E88E5",                
                    "Ver",            
                    lambda e, p=item: self.show_totals_dialog(p)
                )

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
                    ft.Row([
                        create_action_button(ft.icons.EDIT, "#4A78A0", "Modificar", lambda e, p=item: self.open_edit_modal(p)),
                        create_action_button(ft.icons.DELETE, "#E53935", "Eliminar", lambda e, p=item: self.open_delete_modal(p)),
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
           
            success, message = delete_product(product['codigo'])
            self.ui.page.dialog.open = False  
            
            if success:
                self.reload_data() 
                self.ui.page.snack_bar = ft.SnackBar(ft.Text(message, color=ft.colors.WHITE), bgcolor=ft.colors.GREEN_700)
            else:
                self.ui.page.snack_bar = ft.SnackBar(ft.Text(message, color=ft.colors.WHITE), bgcolor=ft.colors.RED_700)
            
            self.ui.page.snack_bar.open = True
            self.ui.page.update()
            
        def cancel_delete(e):
            self.ui.page.dialog.open = False      
            self.ui.page.update()                

        dlg = ft.AlertDialog(
            title=ft.Text("Confirmar Eliminación", color="#ffffff"),
            bgcolor="#2c2c2c",
            content=ft.Text(f"¿Estás seguro de que deseas eliminar el producto: {product['codigo']} - {product['descripcion']}?", color="#ffffff"),
            actions=[
                ft.TextButton("Cancelar", on_click=cancel_delete),
                ft.ElevatedButton("Sí, Eliminar", color="white", bgcolor=ft.colors.RED_600, on_click=confirm_delete)
            ]
        )
        self.ui.page.dialog = dlg                 
        dlg.open = True
        self.ui.page.update()

    def open_edit_modal(self, product):
        """Abre el modal reutilizado en modo edición pasándole el producto."""
        modal = ProductFormModal(self.ui, self.reload_data, product=product)
        modal.show()


    def filter_inventory(self,e) :

        query = self.search_field.value.strip().lower()

        if not query:
          
            self.filtered_data = self.inventory_data.copy()
        else:
           
            self.filtered_data = [
                item for item in self.inventory_data
                if query in item['codigo'].lower() or query in item['descripcion'].lower()
            ]
            
        self.refresh_inventory()
        self.ui.page.update()

    def show_totals_dialog(self, product):

        # 1. Extraer los datos del producto
        stock_total_unidades = product.get('cantidad', 0)
        cantidad_por_paquete = product.get('unidades_por_paquete', 1) or 1

        precio_paquete_usd = product.get('costo', 0.0)
        if self.tasa_bcv:
            precio_paquete_bs = precio_paquete_usd * self.tasa_bcv
        else:
            precio_paquete_bs = product.get('precio_bs', 0.0)
            
        oferta_paquete_usd = product.get('precio_oferta', 0.0)

        # 2. PRECIO UNITARIO (Dividiendo el precio entre la cantidad que trae el paquete)
        precio_unitario_usd = precio_paquete_usd / cantidad_por_paquete
        precio_unitario_bs = precio_paquete_bs / cantidad_por_paquete
        

        # 3. PRECIO TOTAL POR STOCK (Multiplicando Precio Unitario por todo el stock)
        total_stock_usd = precio_unitario_usd * stock_total_unidades
        total_stock_bs = precio_unitario_bs * stock_total_unidades

        if oferta_paquete_usd > 0:
            oferta_unitaria_usd = oferta_paquete_usd / cantidad_por_paquete
            total_stock_oferta_usd = oferta_unitaria_usd * stock_total_unidades
            
            
            total_stock_oferta_bs = 0.0
            if self.tasa_bcv:
                total_stock_oferta_bs = total_stock_oferta_usd * self.tasa_bcv
            elif precio_paquete_usd > 0:
                tasa_implicita = precio_paquete_bs / precio_paquete_usd
                total_stock_oferta_bs = total_stock_oferta_usd * tasa_implicita

        def create_card(title, usd_val, bs_val, border_color):
            row_contents = [
                ft.Text(f"$ {usd_val:,.2f}", size=18, color=ft.colors.GREEN_400, weight=ft.FontWeight.BOLD)
            ]
            # Solo muestra el lado de los Bolívares si es mayor a 0
            if bs_val > 0:
                row_contents.append(
                    ft.Text(f"|  Bs. {bs_val:,.2f}", size=15, color=ft.colors.BLUE_300, weight=ft.FontWeight.W_500)
                )

            return ft.Container(
                content=ft.Column([
                    ft.Text(title, size=11, color=ft.colors.GREY_400, weight=ft.FontWeight.BOLD),
                    ft.Row(row_contents, spacing=10)
                ], spacing=3),
                bgcolor="#1E1E1E",
                padding=12,
                border_radius=8,
                border=ft.border.all(1, border_color),
                width=320
            )

        # Construir las tarjetas visuales
        cards = [
            create_card(
                "PRECIO UNITARIO", 
                precio_unitario_usd, 
                precio_unitario_bs, 
                "#9C27B0"  # Morado para resaltarlo de los totales
            ),
            create_card(
                f"PRECIO TOTAL POR STOCK ({stock_total_unidades} unds.)", 
                total_stock_usd, 
                total_stock_bs, 
                "#4CAF50"  # Verde clásico
            ),
        ]

        # 4. Lógica exclusiva para la OFERTA (si aplica)
        if oferta_paquete_usd > 0:
            oferta_unitaria_usd = oferta_paquete_usd / cantidad_por_paquete
            total_stock_oferta = oferta_unitaria_usd * stock_total_unidades
            
            cards.append(
                create_card(
                    f"TOTAL POR STOCK EN OFERTA ({stock_total_unidades} unds.)", 
                    total_stock_oferta,
                    total_stock_oferta_bs, 
                    "#FF1744"  # Rojo
                )
            )

        dialog = ft.AlertDialog(
            bgcolor="#2C2C2C",
            title=ft.Row([
                ft.Icon(ft.icons.CALCULATE_ROUNDED, color="#2196F3", size=28),
                ft.Text(f"Totales - {product['codigo']}", size=18, weight=ft.FontWeight.BOLD, color=ft.colors.WHITE)
            ], spacing=10),
            content=ft.Column(cards, tight=True, spacing=12),
            actions=[
                ft.TextButton("Cerrar", on_click=lambda _: self.ui.page.close(dialog))
            ],
            actions_alignment=ft.MainAxisAlignment.END
        )

        self.ui.page.open(dialog)

    def open_tasa_modal(self, e):
        # Campo para entrada manual estilizado y simétrico
        txt_manual = ft.TextField(
            label="Ej: 36.50", 
            width=140, 
            height=45,
            text_size=14,
            content_padding=ft.padding.symmetric(horizontal=12, vertical=0),
            border_color="#555555",
            focused_border_color="#4CAF50",
            cursor_color="#4CAF50",
            input_filter=ft.InputFilter(allow=True, regex_string=r"^[0-9]*\.?[0-9]*$", replacement_string="")
        )
        
        # Texto del estado actual
        texto_tasa_actual = f"Bs. {self.tasa_bcv:,.2f}" if self.tasa_bcv else "No definida (Usa BD)"
        
        # Contenedor visual para el estado (Estilo Badge/Alerta)
        status_container = ft.Container(
            content=ft.Row([
                ft.Icon(ft.icons.INFO_OUTLINE, color="#4CAF50", size=20),
                ft.Text(f"Tasa actual: {texto_tasa_actual}", color="#E0E0E0", weight=ft.FontWeight.W_500, size=14)
            ], alignment=ft.MainAxisAlignment.CENTER),
            bgcolor="#1E1E1E",
            padding=10,
            border_radius=8,
            border=ft.border.all(1, "#333333")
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
            status_container.content.controls[1].color = ft.colors.YELLOW_400
            status_container.content.controls[0].name = ft.icons.HOURGLASS_TOP
            status_container.content.controls[0].color = ft.colors.YELLOW_400
            self.ui.page.update()
            
            def bg_task():
                try:
                    import requests
                  
                    url = "https://ve.dolarapi.com/v1/dolares/oficial"
                    response = requests.get(url, timeout=10)
                    
                    
                    response.raise_for_status() 
                    
                    data = response.json()
                    
                   
                    self.tasa_bcv = float(data['promedio'])
                    
                    update_tasa_bcv_db(self.tasa_bcv) # Guardamos en la BD
                    
                    self.refresh_inventory() 
                    self.ui.page.update()
                    close_dlg(e)
                    
                except Exception as ex:
                
                    print(f"[ERROR API BCV] Ocurrió un problema: {ex}") 
                   
                    status_container.content.controls[1].value = "Error de conexión."
                    status_container.content.controls[1].color = ft.colors.RED_400
                    status_container.content.controls[0].name = ft.icons.ERROR_OUTLINE
                    status_container.content.controls[0].color = ft.colors.RED_400
                    self.ui.page.update()

            self.ui.page.run_thread(bg_task)

        dlg = ft.AlertDialog(
            bgcolor="#2C2C2C",
            title=ft.Row([
                ft.Icon(ft.icons.CURRENCY_EXCHANGE, color="#4CAF50", size=28), 
                ft.Text("Configurar Tasa", color="white", size=18, weight=ft.FontWeight.BOLD)
            ], spacing=10),
            
            # Ajustamos el ancho del modal y organizamos el contenido
            content=ft.Container(
                width=320, 
                content=ft.Column([
                    status_container,
                    ft.Divider(color="#444444", height=20),
                    
                    # --- SECCIÓN AUTOMÁTICA ---
                    ft.Text("Opción 1: Sincronización Automática", color="#B3B3B3", size=12, weight=ft.FontWeight.BOLD),
                    ft.ElevatedButton(
                        text="Obtener tasa del BCV", 
                        icon=ft.icons.CLOUD_DOWNLOAD_OUTLINED, 
                        on_click=fetch_bcv, 
                        bgcolor="#1E88E5", 
                        color="white",
                        height=45,
                        width=float('inf'), # Obliga al botón a ocupar todo el ancho
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))
                    ),
                    
                    ft.Container(height=10), # Espaciador
                    
                    # --- SECCIÓN MANUAL ---
                    ft.Text("Opción 2: Ingreso Manual", color="#B3B3B3", size=12, weight=ft.FontWeight.BOLD),
                    ft.Row([
                        txt_manual, 
                        ft.ElevatedButton(
                            text="Aplicar", 
                            icon=ft.icons.CHECK_CIRCLE_OUTLINE,
                            on_click=apply_manual, 
                            bgcolor="#4CAF50", 
                            color="white",
                            height=45,
                            expand=True, # Ocupa el espacio restante al lado del TextField
                            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))
                        )
                    ], spacing=10)
                    
                ], tight=True, spacing=5)
            ),
            actions=[
                ft.TextButton(
                    "Cancelar", 
                    on_click=close_dlg, 
                    style=ft.ButtonStyle(color=ft.colors.GREY_400)
                )
            ],
            actions_padding=ft.padding.only(right=10, bottom=10)
        )
        self.ui.page.open(dlg)

