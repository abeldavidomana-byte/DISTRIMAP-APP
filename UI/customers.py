import flet as ft
import webbrowser
import re
from record import RecordView
from orders import OrdersView
from zones import ZonesView
from Backend.dlb_manager import search_customers, delete_customer_db , get_all_customers , get_orders_by_client, delete_order


class CostumersView:

    
    def __init__(self, ui_parent):
        self.ui = ui_parent
        self.is_edit_mode = False
        self.is_view_mode = False
        self.record_view = RecordView(ui_parent, show_title=False)
        self.orders_view = OrdersView(ui_parent, customer_view_parent=self)

        self.lbl_result_title = ft.Text("", color="#F5F3EE", weight=ft.FontWeight.BOLD, size=18)
        self.lbl_result_rif = ft.Text("", color="#F5F3EE", size=13)

        self.txt_search = ft.TextField(
            hint_text="Buscar Cliente por Rif o Nombre del Negocio",
            hint_style=ft.TextStyle(color="#F5F3EE"),
            prefix_icon=ft.icons.SEARCH_ROUNDED,
            border_color="#47A5F3",
            bgcolor="#2c2c2c",
            expand=True,
            height=45,
            content_padding=ft.padding.symmetric(horizontal=15, vertical=0),
            on_change=self.capitalize_search_input,
            on_submit=self.on_search_submit
        )

        self.result_card = None
        self.form_container = None
        self.raw_form_control = None
        self.raw_from = None
        self.selected_client = None



    def clean_view(self):
   
        if hasattr(self, 'txt_search'):
            self.txt_search.value = ""
        
        
        self.selected_client = None
        if hasattr(self, 'result_card') and self.result_card:
            self.result_card.visible = False
        if hasattr(self, 'form_container') and self.form_container:
            self.form_container.visible = False

      
        if hasattr(self, 'lbl_main_title') and self.lbl_main_title:
            self.lbl_main_title.visible = True
        if hasattr(self, 'search_bar') and self.search_bar:
            self.search_bar.visible = True
   

    def get_content(self) -> ft.Control:


        self.txt_search.value = ""
        self.selected_client = None
        
        if hasattr(self, "result_card") and self.result_card:
            self.result_card.visible = False
        if hasattr(self, "form_container") and self.form_container:
            self.form_container.visible = False

        self.lbl_main_title = ft.Text(
            "GESTIÓN DE CLIENTES",
            color="#ffffff",
            size=32,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER
        )
        self.search_bar = ft.Row(
            controls=[
                self.txt_search,
                ft.Container(
                    height=45,
                    content=ft.ElevatedButton(
                        "Buscar",
                        icon=ft.icons.SEARCH,
                        bgcolor="#47A5F3",
                        color="#ffffff",
                        expand=True,
                        on_click=self.on_search_submit
                    )
                ),
                ft.Container(
                    height=45,
                    width=45,
                    content=ft.IconButton(
                        icon=ft.icons.LIST_ALT_ROUNDED,
                        icon_color="#ffffff",
                        bgcolor="#47A5F3",
                        tooltip="Ver Lista",
                        on_click=self.open_all_customers_modal
                    )
                ),
                ft.Container(
                    height=45,
                    width=45,
                    content=ft.IconButton(
                        icon=ft.icons.MAP_ROUNDED,
                        icon_color="#ffffff",
                        bgcolor="#47A5F3",
                        tooltip="Zonas",
                        on_click=self.on_click_zones
                    )
                )
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10
        )

        self.btn_card_delete = ft.IconButton(
            icon=ft.icons.DELETE_ROUNDED,
            icon_color="#FF5252",
            tooltip="Eliminar cliente",
            on_click=self.delete_client
        )

        self.result_card = ft.Container(
            visible=False,  
            bgcolor="#2c2c2c",
            border=ft.border.all(1, "#2196F3"),
            border_radius=8,
            padding=12,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        controls=[
                            self.lbl_result_title,
                            self.lbl_result_rif,
                        ],
                        spacing=2
                    ),
                    ft.Row(
                        vertical_alignment=ft.CrossAxisAlignment.CENTER, 
                        spacing=8,
                        controls=[

                            ft.ElevatedButton(
                                "VER",
                                icon=ft.icons.VISIBILITY,
                                bgcolor="#47A5F3",
                                color="#ffffff",
                                on_click=self.on_click_ver
                            ),
                            ft.ElevatedButton(
                            "PEDIDOS",
                            icon=ft.icons.SHOPPING_CART,  
                            bgcolor="#47A5F3",
                            color="#ffffff",
                            on_click=self.on_click_orders
                            ),
                            ft.ElevatedButton(
                                "MODIFICAR",
                                icon=ft.icons.EDIT_ROUNDED,
                                bgcolor="#47A5F3",
                                color="#ffffff",
                                on_click=self.on_click_modific
                            ),
                            
                            self.btn_card_delete
                            
                        ]
                        
                    )
                ]
            )
        )

        self.raw_form = self.record_view.get_content()

        self.form_container = ft.Column(
            controls=[self.raw_form],
            visible=False 
        )


        return ft.Column(
            scroll=ft.ScrollMode.AUTO,
            alignment=ft.alignment.center,
            expand=True,
            controls=[
                ft.Container(
                    alignment=ft.alignment.top_center, 
                    padding=ft.padding.only(top=20, left=20, right=20, bottom=40), 
                    content=ft.Container(
                        width=900, 
                        content=ft.Column(
                            controls=[
                                self.lbl_main_title, 
                                ft.Container(height=20), 
                                self.search_bar,     
                                self.result_card,
                                ft.Container(height=15),
                                self.form_container
                            ],
                            spacing=10,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            
                        )
                    )
                )
            ]
        )


    def populate_form(self, client_data: dict):
        def _fill(control):
            if hasattr(control, "controls") and control.controls:
                for child in control.controls:
                    _fill(child)
            if hasattr(control, "content") and control.content:
                _fill(control.content)
            if hasattr(control, "items") and control.items:
                for child in control.items:
                    _fill(child)
            
            if isinstance(control, ft.TextField):
                hint = (control.hint_text or "").lower()
                
                if "nombre del negocio" in hint:
                    control.value = client_data.get("nombre_negocio", "")
                elif "propietario" in hint:
                    control.value = client_data.get("propietario", "")
                elif "contacto" in hint:
                    control.value = client_data.get("tel_contacto", "")
                elif "compras" in hint:
                    control.value = client_data.get("tel_compras", "")
                elif "rif" in hint or "identificación" in hint:
                    control.value = client_data.get("rif", "")
                elif "código" in hint or "codigo" in hint:
                    control.value = client_data.get("codigo_cliente", "") or ""
                elif "fiscal" in hint or "detallada" in hint:
                    control.value = client_data.get("dir_fiscal", "")
                
        _fill(self.raw_form)

        self.record_view.maps_url = client_data.get("direccion_fisica") or ""
        self.record_view.latitude = client_data.get("latitud")
        self.record_view.longitude = client_data.get("longitud")

        if hasattr(self.record_view, 'map_status_lbl'):
            self.record_view.map_status_lbl.value = ""

    

    def capitalize_search_input(self, e):
        if self.txt_search.value:
            self.txt_search.value = self.txt_search.value.upper()
            self.txt_search.update()  
        

    def on_search_submit(self, e):
        query = self.txt_search.value.strip().upper()
        self.form_container.visible = False

        if not query:
            self.selected_client = None
            self.result_card.visible = False
            self.ui.page.update()
            return

        def process_search():
            found = search_customers(query)
            
            if found:
                self.selected_client = found 
                self.lbl_result_title.value = found["nombre_negocio"]
                code_str = f" | Código: {found.get('codigo_cliente')}" if found.get("codigo_cliente") else ""
                self.lbl_result_rif.value = f"RIF: {found['rif']}{code_str}"
                self.result_card.visible = True
            else:
                self.selected_client = None
                self.result_card.visible = False
                snack = ft.SnackBar(ft.Text("No se encontró ningún cliente"), bgcolor=ft.colors.RED)
                self.ui.page.overlay.append(snack)
                snack.open = True

            self.ui.page.update()

        self.ui.page.run_thread(process_search)


    def on_click_ver(self, e):
        if not self.selected_client:
            return
        self.form_container.controls = [self.raw_form]
        self.form_container.visible = True
        self.btn_card_delete.visible = False  

        self.record_view.is_view_mode = True 
        self.record_view.is_edit_mode = False
        
        self.populate_form(self.selected_client)
        self._set_form_read_only(self.raw_form, read_only=True)
        self._bind_cancel_button(self.raw_form)  # Aseguramos que el botón Cancelar esté vinculado
        self.ui.page.update()

    def on_click_modific(self, e):
        if not self.selected_client:
            return
        self.form_container.controls = [self.raw_form]
        self.form_container.visible = True
        self.btn_card_delete.visible = True  

        self.record_view.is_view_mode = False
        self.record_view.is_edit_mode = True
        
        # Primero llenamos los datos y luego habilitamos la escritura
        self.populate_form(self.selected_client)
        self._set_form_read_only(self.raw_form, read_only=False)
        self._bind_cancel_button(self.raw_form)  # Aseguramos que el botón Cancelar esté vinculado
        self.ui.page.update()

    def on_click_orders(self, e):
        if not self.selected_client:
            return
        
        # Ocultamos título y barra de búsqueda completa de forma limpia
        self.lbl_main_title.visible = False
        self.search_bar.visible = False
        self.result_card.visible = False
        
        orders_content = self.orders_view.get_content(self.selected_client)
        self.form_container.controls = [orders_content]
        self.form_container.visible = True
        self.ui.page.update()
    



    def _set_form_read_only(self, control, read_only: bool):
        
        if hasattr(control, "controls") and control.controls:
            for child in control.controls:
                self._set_form_read_only(child, read_only)
                
        
        if hasattr(control, "content") and control.content:
            self._set_form_read_only(control.content, read_only)

      
        if isinstance(control, ft.TextField):
            hint = (control.hint_text or "").lower()
            if not read_only and ("rif" in hint or "identificación" in hint):
                control.disabled = True
            else:
                control.disabled = read_only
            
        elif isinstance(control, ft.Checkbox):
            control.disabled = read_only

        elif isinstance(control, (ft.ElevatedButton, ft.TextButton, ft.OutlinedButton)):
            btn_text = str(control.text or "").upper()
            if "CANCELAR" in btn_text:
                control.disabled = False
                control.visible = True
            elif "GUARDAR" in btn_text or "SALVAR" in btn_text:
                control.visible = not read_only
            elif "MAPA" in btn_text:
                control.disabled = False
            
                
        elif isinstance(control, ft.Container) and control.on_click is not None:
            # FORZAMOS que la tarjeta siempre esté activa
            control.disabled = False

    def delete_client(self, e):
       
        if not self.selected_client:
            return
            
        rif = self.selected_client.get("rif", "")
        client_name = self.selected_client.get("nombre_negocio", "este cliente")

        def confirm_delete(e):
            e.control.disabled = True
            self.ui.page.dialog.open = False
            self.ui.page.update()

           
            try:
                from Backend.dlb_manager import delete_orders_by_client
                delete_orders_by_client(rif)
            except (ImportError, AttributeError):
               
                try:
                    orders = get_orders_by_client(rif)
                    for o in orders:
                        order_code = o.get("codigo") or o.get("codigo_pedido")
                        if order_code:
                            delete_order(order_code)
                except Exception as err:
                    print(f"[ERROR] Ocurrió un fallo al borrar pedidos asociados: {err}")

           
            exito = delete_customer_db(rif)

            if exito:
                self.selected_client = None
                self.result_card.visible = False
                self.form_container.visible = False
                self.txt_search.value = ""
                snack = ft.SnackBar(
                    ft.Text("¡Cliente eliminado!"), 
                    bgcolor=ft.colors.GREEN
                )
            else:
                snack = ft.SnackBar(
                    ft.Text("Error al eliminar el cliente de la base de datos."), 
                    bgcolor=ft.colors.RED
                )

            self.ui.page.overlay.append(snack)
            snack.open = True
            self.ui.page.update()

        def close_dialog(e):
            e.control.disabled = True
            self.ui.page.dialog.open = False
            self.ui.page.update()

      
        dialog = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.icons.WARNING_AMBER_ROUNDED, color="#FF5252", size=28),
                ft.Text("Confirmar Eliminación", color="#ffffff", weight=ft.FontWeight.BOLD, size=18)
            ], spacing=10),
            content=ft.Container(
                width=420,
                content=ft.Column(
                    tight=True,
                    spacing=12,
                    controls=[
                        ft.Text(
                            f"¿Estás seguro de que deseas eliminar a '{client_name}' (RIF: {rif})?",
                            color="#ffffff",
                            size=14,
                            weight=ft.FontWeight.W_500
                        ),
                        ft.Container(
                            padding=12,
                            bgcolor="#3a1c1c",
                            border=ft.border.all(1, "#FF5252"),
                            border_radius=6,
                            content=ft.Row([
                                ft.Icon(ft.icons.REPORT_PROBLEM_ROUNDED, color="#FF5252", size=20),
                                ft.Text(
                                    "⚠️ Advertencia: Perderás los pedidos guardados.",
                                    color="#FF8A80",
                                    size=13,
                                    weight=ft.FontWeight.BOLD
                                )
                            ], spacing=8)
                        ),
                        ft.Text(
                            "Esta acción borrará permanentemente al cliente y todos sus pedidos.",
                            color="#b3b3b3",
                            size=12,
                            italic=True
                        )
                    ]
                )
            ),
            bgcolor="#2c2c2c",
            actions=[
                ft.TextButton("Cancelar", on_click=close_dialog),
                ft.ElevatedButton(
                    "Eliminar Cliente",
                    bgcolor="#FF5252",
                    color="#ffffff",
                    on_click=confirm_delete
                )
            ]
        )

        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()



    def open_all_customers_modal(self, e):
     
        list_view = ft.ListView(expand=True, spacing=5)
        list_view.controls = [ft.Text("Cargando clientes...", color="#2196F3", italic=True)]

        def close_dialog(e):
            self.ui.page.dialog.open = False
            self.ui.page.update()

        dlg = ft.AlertDialog(
            title=ft.Text("Lista General de Clientes", color="#ffffff"),
            bgcolor="#2c2c2c",
            content=ft.Container(
                content=list_view,
                width=450,
                height=350,
            ),
            actions=[
                ft.TextButton("Cerrar", on_click=close_dialog)
            ]
        )

        # 2. Mostrar el diálogo inmediatamente
        self.ui.page.dialog = dlg
        dlg.open = True
        self.ui.page.update()


        def load_customers_thread():
            customers = get_all_customers() 
            
            if not customers:
                list_view.controls = [ft.Text("No hay clientes registrados aún.", color="#666666", italic=True)]
                self.ui.page.update()
                return

            list_views = []
            for c in customers:
                code_str = f" | Cód: {c.get('codigo_cliente')}" if c.get("codigo_cliente") else ""
                subtitle_text = f"RIF: {c.get('rif', '')}{code_str}"
                list_views.append(
                    ft.ListTile(
                        leading=ft.Icon(ft.icons.STORE_ROUNDED, color="#2196F3"),
                        title=ft.Text(c.get("nombre_negocio", "Sin Nombre"), color="#ffffff", weight=ft.FontWeight.BOLD),
                        subtitle=ft.Text(subtitle_text, color="#b3b3b3"),
                        on_click=lambda e, client=c: self.select_customer_from_list(client)
                    )
                )
            
            list_view.controls = list_views
            self.ui.page.update()

        self.ui.page.run_thread(load_customers_thread)


    def on_click_zones(self, e):
        if not hasattr(self, "zones_view"):
            self.zones_view = ZonesView(self.ui)

        self.lbl_main_title.visible = False
        self.search_bar.visible = False
        self.result_card.visible = False
        self.form_container.expand = True
        self.form_container.vertical_alignment = ft.MainAxisAlignment.START
        self.form_container.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
        self.form_container.controls = [
            self.zones_view.get_content(on_back=self.on_click_cancel_form)
        ]
        self.form_container.visible = True
        self.ui.page.update()
           

    def select_customer_from_list(self, client_data: dict):
        self.ui.page.dialog.open = False 
        
        self.selected_client = client_data
        self.txt_search.value = client_data.get("nombre_negocio", "")
        self.lbl_result_title.value = client_data.get("nombre_negocio", "")
        self.lbl_result_rif.value = f"RIF: {client_data.get('rif', '')}"
        
        self.form_container.visible = False
        self.result_card.visible = True
        self.ui.page.update()


    def on_click_cancel_form(self, e):
        self.is_edit_mode = False
        self.is_view_mode = False
        self.record_view.is_view_mode = False
        self.record_view.is_edit_mode = False
        self.record_view.clean_view()
        
        self.form_container.expand = False
        self.form_container.visible = False
        self.btn_card_delete.visible = True
        self.lbl_main_title.visible = True
        self.search_bar.visible = True

        if self.selected_client:
            self.result_card.visible = True
        else:
            self.result_card.visible = False

        self.ui.page.update()

    def _bind_cancel_button(self, control):
        if hasattr(control, "controls") and control.controls:
            for child in control.controls:
                self._bind_cancel_button(child)
        if hasattr(control, "content") and control.content:
            self._bind_cancel_button(control.content)

        if isinstance(control, (ft.ElevatedButton, ft.TextButton, ft.OutlinedButton)):
            if "CANCELAR" in str(control.text or "").upper():
                control.disabled = False
                control.visible = True
                control.on_click = self.on_click_cancel_form