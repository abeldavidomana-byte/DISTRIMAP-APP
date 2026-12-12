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
        self._customers_cache = []
        self.is_edit_mode = False
        self.is_view_mode = False
        self.record_view = RecordView(ui_parent, show_title=False)
        self.orders_view = OrdersView(ui_parent, customer_view_parent=self)

        self.lbl_result_title = ft.Text("", color="#F5F3EE", weight=ft.FontWeight.BOLD, size=18)
        self.lbl_result_rif = ft.Text("", color="#F5F3EE", size=13)

        self.txt_search = ft.TextField(
            hint_text="Buscar Cliente por Rif o Nombre del Negocio",
            hint_style=ft.TextStyle(color="#F5F3EE"),
            border_radius=10,
            border_color="#5A7434",
            border_width=3,
            bgcolor="#2c2c2c",
            expand=True,
            height=45,
            content_padding=ft.padding.symmetric(horizontal=15, vertical=0),
            on_change=self.on_search_change,
            on_submit=self.on_search_submit
        )

        self.result_card = None
        self.results_list_container = ft.Column(controls=[], spacing=10, visible=False)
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
        if hasattr(self, 'results_list_container') and self.results_list_container:
            self.results_list_container.visible = False
        if hasattr(self, 'btn_selection_back') and self.btn_selection_back:
            self.btn_selection_back.visible = False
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

        if hasattr(self, 'results_list_container') and self.results_list_container:
                    self.results_list_container.visible = False

        self.lbl_main_title = ft.Text(
            "GESTIÓN DE CLIENTES",
            color="#1A1D1A",
            size=28,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER
        )
        self.search_bar = ft.Row(
            controls=[
                self.txt_search,
                ft.Container(
                    height=45,
                    width=45,
                    content=ft.IconButton(
                        icon=ft.icons.SEARCH,
                        icon_color="#ffffff",
                        bgcolor="#5A7434",
                        tooltip="Buscar",
                        on_click=self.on_search_submit,
                    ),
                ),
                ft.Container(
                    height=45,
                    width=45,
                    content=ft.IconButton(
                        icon=ft.icons.LIST_ALT_ROUNDED,
                        icon_color="#ffffff",
                        bgcolor="#5A7434",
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
                        bgcolor="#5A7434",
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

        self.btn_card_view_box = ft.Container(
            width=40,
            height=40,
            content=ft.IconButton(
                icon=ft.icons.VISIBILITY,
                icon_color="#ffffff",
                bgcolor="#5A7434",
                tooltip="Ver detalles del cliente",
                on_click=self.on_click_ver,
            ),
        )
        self.btn_card_orders_box = ft.Container(
            width=40,
            height=40,
            content=ft.IconButton(
                icon=ft.icons.SHOPPING_CART,
                icon_color="#ffffff",
                bgcolor="#5A7434",
                tooltip="Ver pedidos del cliente",
                on_click=self.on_click_orders,
            ),
        )
        self.btn_card_edit_box = ft.Container(
            width=40,
            height=40,
            content=ft.IconButton(
                icon=ft.icons.EDIT_ROUNDED,
                icon_color="#ffffff",
                bgcolor="#5A7434",
                tooltip="Modificar cliente",
                on_click=self.on_click_modific,
            ),
        )

        self.btn_selection_back = ft.Container(
            visible=False,
            alignment=ft.alignment.center_right,
            content=ft.TextButton(
                content=ft.Text(
                    "Volver",
                    color="#1A1D1A",
                    size=13,
                    weight=ft.FontWeight.W_500,
                ),
                style=ft.ButtonStyle(
                    padding=ft.padding.symmetric(horizontal=8, vertical=4),
                    overlay_color=ft.colors.with_opacity(0.06, "#1A1D1A"),
                ),
                on_click=self.on_click_cancel_form,
            ),
        )

        self.result_card = ft.Container(
            visible=False,
            bgcolor="#2c2c2c",
            border=ft.border.all(3, "#5A7434"),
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
                        spacing=2,
                    ),
                    ft.Row(
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=8,
                        controls=[
                            self.btn_card_view_box,
                            self.btn_card_orders_box,
                            self.btn_card_edit_box,
                            self.btn_card_delete,
                          
                        ],
                    ),
                ],
            ),
        )
        self._load_customers_cache()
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
                                self.results_list_container,
                                self.result_card,
                                self.btn_selection_back,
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

    def _set_card_actions_for_search_selection(self, only_view: bool):
        """Muestra solo el botón Ver cuando se selecciona desde la barra; restaura todos en otros casos."""
        if hasattr(self, "btn_card_view_box") and self.btn_card_view_box:
            self.btn_card_view_box.visible = True
        if hasattr(self, "btn_card_orders_box") and self.btn_card_orders_box:
            self.btn_card_orders_box.visible = not only_view
        if hasattr(self, "btn_card_edit_box") and self.btn_card_edit_box:
            self.btn_card_edit_box.visible = not only_view
        if hasattr(self, "btn_card_delete") and self.btn_card_delete:
            self.btn_card_delete.visible = not only_view
        

    def _build_client_card(self, client_data: dict, on_card_click=None) -> ft.Container:
        code_str = f" | Código: {client_data.get('codigo_cliente')}" if client_data.get("codigo_cliente") else ""
        title_txt = ft.Text(
            client_data.get("nombre_negocio", ""),
            color="#F5F3EE",
            weight=ft.FontWeight.BOLD,
            size=18,
        )
        rif_txt = ft.Text(
            f"RIF: {client_data.get('rif', '')}{code_str}",
            color="#F5F3EE",
            size=13,
        )

        return ft.Container(
            bgcolor="#2c2c2c",
            border=ft.border.all(3, "#5A7434"),
            border_radius=8,
            padding=12,
            on_click=on_card_click,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(controls=[title_txt, rif_txt], spacing=2),
                    ft.Icon(ft.icons.CHEVRON_RIGHT_ROUNDED, color="#F5F3EE"),
                ],
            ),
        )

    def select_customer_from_search(self, client_data: dict):
        """Al pulsar una coincidencia de la búsqueda: oculta barra, deja título y solo botón Ver."""
        self.selected_client = client_data
        self.txt_search.value = client_data.get("nombre_negocio", "")
        self.lbl_result_title.value = client_data.get("nombre_negocio", "")
        code_str = f" | Código: {client_data.get('codigo_cliente')}" if client_data.get("codigo_cliente") else ""
        self.lbl_result_rif.value = f"RIF: {client_data.get('rif', '')}{code_str}"

        if hasattr(self, "lbl_main_title") and self.lbl_main_title:
            self.lbl_main_title.visible = True
        if hasattr(self, "search_bar") and self.search_bar:
            self.search_bar.visible = False
        if hasattr(self, "btn_selection_back") and self.btn_selection_back:
            self.btn_selection_back.visible = True

        self.results_list_container.controls = []
        self.results_list_container.visible = False
        self.form_container.visible = False

        self._set_card_actions_for_search_selection(only_view=True)
        self.result_card.visible = True
        self.ui.page.update()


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
        """Reutiliza el filtrado en vivo para evitar mostrar una tarjeta redundante."""
        if hasattr(self, "form_container") and self.form_container:
            self.form_container.visible = False
        self.on_search_change(e)


    def on_click_ver(self, e):
        if not self.selected_client:
            return
        self._set_card_actions_for_search_selection(only_view=False)
        self.form_container.controls = [self.raw_form]
        self.form_container.visible = True
        

        self.record_view.is_view_mode = True 
        self.record_view.is_edit_mode = False

        if hasattr(self, "btn_selection_back") and self.btn_selection_back:
            self.btn_selection_back.visible = False
        
        self.populate_form(self.selected_client)
        self._set_form_read_only(self.raw_form, read_only=True)
        self._bind_cancel_button(self.raw_form)  # Aseguramos que el botón Cancelar esté vinculado
        self._hide_selection_back()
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
        self._hide_selection_back()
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
        self._hide_selection_back()
        self.ui.page.update()
    



    def _set_form_read_only(self, control, read_only: bool):

        if hasattr(control, "controls") and control.controls:
            for child in control.controls:
                self._set_form_read_only(child, read_only)

        if hasattr(control, "content") and control.content:
            self._set_form_read_only(control.content, read_only)

        if isinstance(control, ft.TextField):
            hint = (control.hint_text or "").lower()
            if "rif" in hint or "identificación" in hint:
                control.disabled = False
                control.read_only = True
            else:
                control.disabled = False
                control.read_only = read_only

            control.border_color = "#5A7434"
            control.border_width = 3

        elif isinstance(control, ft.Checkbox):
            control.disabled = read_only

        elif isinstance(control, (ft.ElevatedButton, ft.TextButton, ft.OutlinedButton, ft.IconButton)):
            btn_text = str(getattr(control, "text", "") or "").upper()
            btn_tooltip = str(getattr(control, "tooltip", "") or "").upper()
            btn_icon = getattr(control, "icon", None)
            content_icon = getattr(control.content, "name", None) if isinstance(control.content, ft.Icon) else None

            if "CANCELAR" in btn_text or "CANCELAR" in btn_tooltip or btn_icon == ft.icons.CANCEL_ROUNDED or content_icon == ft.icons.CANCEL_ROUNDED:
                control.disabled = False
                control.visible = True
            elif (
                "GUARDAR" in btn_text
                or "SALVAR" in btn_text
                or "GUARDAR" in btn_tooltip
                or "SALVAR" in btn_tooltip
                or btn_icon in (ft.icons.SAVE_ROUNDED, ft.icons.SAVE)
                or content_icon in (ft.icons.SAVE_ROUNDED, ft.icons.SAVE)
            ):
                control.visible = not read_only
            elif "MAPA" in btn_text or "MAPA" in btn_tooltip:
                control.disabled = False

        elif isinstance(control, ft.Container) and control.on_click is not None:
            btn_tooltip = str(getattr(control, "tooltip", "") or "").upper()
            has_save_icon = (
                isinstance(control.content, ft.Icon)
                and getattr(control.content, "name", None) in (ft.icons.SAVE_ROUNDED, ft.icons.SAVE)
            )
            if "GUARDAR" in btn_tooltip or "SALVAR" in btn_tooltip or has_save_icon:
                control.visible = not read_only
            else:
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
                if hasattr(self, "lbl_main_title") and self.lbl_main_title:
                    self.lbl_main_title.visible = True
                if hasattr(self, "search_bar") and self.search_bar:
                    self.search_bar.visible = True
                snack = ft.SnackBar(
                    ft.Text("¡Cliente eliminado!"), 
                    bgcolor=ft.colors.GREEN
                )
                self._load_customers_cache()  # Actualizamos la caché de clientes después de la eliminación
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
            bgcolor="#F4F6F5",
            title=ft.Row([
                ft.Icon(ft.icons.WARNING_AMBER_ROUNDED, color="#FF5252", size=28),
                ft.Text("Confirmar Eliminación", color="#1A1D1A", weight=ft.FontWeight.BOLD, size=18)
            ], spacing=10),
            content=ft.Container(
                width=420,
                content=ft.Column(
                    tight=True,
                    spacing=12,
                    controls=[
                        ft.Text(
                            f"¿Estás seguro de que deseas eliminar a '{client_name}' (RIF: {rif})?",
                            color="#1A1D1A",
                            size=14,
                            weight=ft.FontWeight.W_500
                        ),
                        ft.Container(
                            padding=12,
                            bgcolor="#FDECEA",
                            border=ft.border.all(1, "#FF5252"),
                            border_radius=6,
                            content=ft.Row([
                                ft.Icon(ft.icons.REPORT_PROBLEM_ROUNDED, color="#D32F2F", size=20),
                                ft.Text(
                                    "Advertencia: Perderás los pedidos guardados.",
                                    color="#B71C1C",
                                    size=13,
                                    weight=ft.FontWeight.BOLD
                                )
                            ], spacing=8)
                        ),
                        ft.Text(
                            "Esta acción borrará permanentemente al cliente y todos sus pedidos.",
                            color="#4A4A4A",
                            size=12,
                            italic=True
                        )
                    ]
                )
            ),

            actions=[
                ft.TextButton(
                    "Cancelar",
                    style=ft.ButtonStyle(color="#1A1D1A"),
                    on_click=close_dialog
                ),
                ft.ElevatedButton(
                    "Eliminar Cliente",
                    bgcolor="#FF5252",
                    color="#F4F6F5",
                    on_click=confirm_delete
                )
            ]
        )

        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()



    def open_all_customers_modal(self, e):
     
        list_view = ft.ListView(expand=True, spacing=5)
        list_view.controls = [ft.Text("Cargando clientes...", color="#5A7434", italic=True)]

        def close_dialog(e):
            self.ui.page.dialog.open = False
            self.ui.page.update()

        dlg = ft.AlertDialog(
            title=ft.Container(
                alignment=ft.alignment.center,
                content=ft.Text(
                    "Lista General de Clientes",
                    color="#1A1D1A",
                    weight=ft.FontWeight.BOLD,
                    size=18,
                    text_align=ft.TextAlign.CENTER,
                ),
            ),
            bgcolor="#ffffff",
            content=ft.Container(
                content=list_view,
                width=450,
                height=350,
            ),
            actions=[
                ft.TextButton(
                text="Cerrar",
                style=ft.ButtonStyle(color="#1A1D1A"),
                on_click=close_dialog,
            )
            ],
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
                        leading=ft.Icon(ft.icons.STORE_ROUNDED, color="#5A7434"),
                        title=ft.Text(c.get("nombre_negocio", "Sin Nombre"), color="#1A1D1A", weight=ft.FontWeight.BOLD),
                        subtitle=ft.Text(subtitle_text, color="#1A1D1A"),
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
        code_str = f" | Código: {client_data.get('codigo_cliente')}" if client_data.get("codigo_cliente") else ""
        self.lbl_result_rif.value = f"RIF: {client_data.get('rif', '')}{code_str}"

        if hasattr(self, "lbl_main_title") and self.lbl_main_title:
            self.lbl_main_title.visible = True
        if hasattr(self, "search_bar") and self.search_bar:
            self.search_bar.visible = False

        if hasattr(self, "results_list_container") and self.results_list_container:
            self.results_list_container.controls = []
            self.results_list_container.visible = False

        self.form_container.visible = False
        self._set_card_actions_for_search_selection(only_view=False)
        self.result_card.visible = True

        if hasattr(self, "btn_selection_back") and self.btn_selection_back:
            self.btn_selection_back.visible = True

        self.ui.page.update()


    def on_click_cancel_form(self, e):
        self.is_edit_mode = False
        self.is_view_mode = False
        self.record_view.is_view_mode = False
        self.record_view.is_edit_mode = False
        self.record_view.clean_view()

        self.selected_client = None

        if hasattr(self, "txt_search") and self.txt_search:
            self.txt_search.value = ""

        if hasattr(self, "results_list_container") and self.results_list_container:
            self.results_list_container.controls = []
            self.results_list_container.visible = False

        if hasattr(self, "result_card") and self.result_card:
            self.result_card.visible = False

        if hasattr(self, "btn_selection_back") and self.btn_selection_back:
            self.btn_selection_back.visible = False

        self._set_card_actions_for_search_selection(only_view=False)

        if hasattr(self, "form_container") and self.form_container:
            self.form_container.expand = False
            self.form_container.visible = False

        if hasattr(self, "btn_card_delete") and self.btn_card_delete:
            self.btn_card_delete.visible = True

        if hasattr(self, "lbl_main_title") and self.lbl_main_title:
            self.lbl_main_title.visible = True

        if hasattr(self, "search_bar") and self.search_bar:
            self.search_bar.visible = True

        if hasattr(self, "txt_search") and self.txt_search:
            try:
                self.txt_search.focus()
            except Exception:
                pass

        self.ui.page.update()

    def _hide_selection_back(self):
        if hasattr(self, "btn_selection_back") and self.btn_selection_back:
            self.btn_selection_back.visible = False

    def _bind_cancel_button(self, control):
        if hasattr(control, "controls") and control.controls:
            for child in control.controls:
                self._bind_cancel_button(child)
        if hasattr(control, "content") and control.content:
            self._bind_cancel_button(control.content)

        if isinstance(control, (ft.ElevatedButton, ft.TextButton, ft.OutlinedButton, ft.IconButton)):
            btn_text = str(getattr(control, "text", "") or "").upper()
            btn_tooltip = str(getattr(control, "tooltip", "") or "").upper()
            btn_icon = getattr(control, "icon", None)
            content_icon = getattr(control.content, "name", None) if isinstance(control.content, ft.Icon) else None

            if (
                "CANCELAR" in btn_text
                or "CANCELAR" in btn_tooltip
                or btn_icon == ft.icons.CANCEL_ROUNDED
                or content_icon == ft.icons.CANCEL_ROUNDED
            ):
                control.disabled = False
                control.visible = True
                control.on_click = self.on_click_cancel_form

        elif isinstance(control, ft.Container) and control.on_click is not None:
            btn_tooltip = str(getattr(control, "tooltip", "") or "").upper()
            content_icon = getattr(control.content, "name", None) if isinstance(control.content, ft.Icon) else None
            if "CANCELAR" in btn_tooltip or content_icon == ft.icons.CANCEL_ROUNDED:
                control.disabled = False
                control.visible = True
                control.on_click = self.on_click_cancel_form

    def _load_customers_cache(self):
        try:
            data = get_all_customers()
            if isinstance(data, list):
                self._customers_cache = data
        except Exception:
            pass

    def _match_client(self, client: dict, query: str) -> bool:
        q = query.strip().upper()
        if not q:
            return False
        rif = str(client.get("rif") or "").upper()
        name = str(client.get("nombre_negocio") or "").upper()
        return q in rif or q in name

    def on_search_change(self, e):

        if hasattr(self, "btn_selection_cancel") and self.btn_selection_cancel:
            self.btn_selection_cancel.visible = False

        raw_val = self.txt_search.value or ""
        upper_val = raw_val.upper()
        if raw_val != upper_val:
            self.txt_search.value = upper_val

        query = upper_val.strip()
        self.selected_client = None
        self.form_container.visible = False
        self.result_card.visible = False
        self._set_card_actions_for_search_selection(only_view=False)

        if not query:
            self.results_list_container.controls = []
            self.results_list_container.visible = False
            self.ui.page.update()
            return

        if not self._customers_cache:
            self._load_customers_cache()

        starts = [
            c for c in self._customers_cache
            if str(c.get("nombre_negocio") or "").upper().startswith(query)
            or str(c.get("rif") or "").upper().startswith(query)
        ]
        contains = [
            c for c in self._customers_cache
            if c not in starts and self._match_client(c, query)
        ]
        matches = (starts + contains)[:3]

        if matches:
            self.results_list_container.controls = [
                self._build_client_card(
                    c,
                    on_card_click=lambda ev, client=c: self.select_customer_from_search(client),
                )
                for c in matches
            ]
            self.results_list_container.visible = True
        else:
            self.results_list_container.controls = []
            self.results_list_container.visible = False

        self.ui.page.update()