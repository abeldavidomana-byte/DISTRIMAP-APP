import flet as ft
import webbrowser
import re
from Backend.dlb_manager import register_customer , update_customer


class RecordView:

    def __init__(self, ui_parent, show_title: bool = True):
        self.ui = ui_parent
        self.is_edit_mode = False
        self.is_view_mode = False
        self.show_title = show_title
        self.latitude = 7.7669
        self.longitude = -72.2250
        self.maps_url = f"https://www.google.com/maps?q={self.latitude},{self.longitude}"

       
        self.map_status_lbl = ft.Text(
            "Click para abrir mapa",
            color="#F5F3EE",
            size=12
        )

        self.txt_name_business = ft.TextField(
            hint_text="Ej. Bodega La Esperanza",
            hint_style=ft.TextStyle(color="#1D1D1D"),
            counter_style=ft.TextStyle(color="#1D1D1D"),
            color="#1D1D1D",
            prefix_icon=ft.icons.STORE_ROUNDED,
            border_radius=10,
            border_width=3,
            border_color="#1D1D1D",
            focused_border_color="#1D1D1D",
            focused_border_width=3,
            bgcolor="#ffffff",
            max_length=40,
            on_change=self.sync_tooltip
        )

        self.txt_owner = ft.TextField(
            hint_text="Ej. Carlos Mendoza",
            hint_style=ft.TextStyle(color="#1D1D1D"),
            counter_style=ft.TextStyle(color="#1D1D1D"),
            color="#1D1D1D",
            prefix_icon=ft.icons.PERSON_ROUNDED,
            border_radius=10,
            border_width=3,
            border_color="#1D1D1D",
            focused_border_color="#1D1D1D",
            focused_border_width=3,
            bgcolor="#ffffff",
            max_length=40,
            on_change=self.on_owner_change
        )

        self.txt_tel_contact = ft.TextField(
            hint_text="Ej. 0412-1234567",
            hint_style=ft.TextStyle(color="#1D1D1D"),
            counter_style=ft.TextStyle(color="#1D1D1D"),
            color="#1D1D1D",
            prefix_icon=ft.icons.PHONE_ROUNDED,
            border_radius=10,
            border_width=3,
            border_color="#1D1D1D",
            focused_border_color="#1D1D1D",
            focused_border_width=3,
            bgcolor="#ffffff",
            input_filter=ft.NumbersOnlyInputFilter(),
            max_length=15,
            on_change=self.sync_tooltip
        )

        self.txt_tel_shopping = ft.TextField(
            hint_text="Ej. 0412-1234567",
            hint_style=ft.TextStyle(color="#1D1D1D"),
            counter_style=ft.TextStyle(color="#1D1D1D"),
            color="#1D1D1D",
            prefix_icon=ft.icons.PHONE_ROUNDED,
            border_radius=10,
            border_width=3,
            border_color="#1D1D1D",
            focused_border_color="#1D1D1D",
            focused_border_width=3,
            bgcolor="#ffffff",
            input_filter=ft.NumbersOnlyInputFilter(),
            max_length=15,
            on_change=self.sync_tooltip
        )

        self.txt_rif = ft.TextField(
            hint_text="Ej. V-12345678-9",
            hint_style=ft.TextStyle(color="#1D1D1D"),
            counter_style=ft.TextStyle(color="#1D1D1D"),
            color="#1D1D1D",
            prefix_icon=ft.icons.ASSIGNMENT_IND_ROUNDED,
            border_radius=10,
            border_width=3,
            border_color="#1D1D1D",
            focused_border_color="#1D1D1D",
            focused_border_width=3,
            bgcolor="#ffffff",
            max_length=11,
            capitalization=ft.TextCapitalization.CHARACTERS,
            on_change=self.on_rif_change
        )

        self.txt_tax_address = ft.TextField(
            hint_text="Ej. Calle Principal, Edificio A, Apartamento 101",
            hint_style=ft.TextStyle(color="#1D1D1D"),
            counter_style=ft.TextStyle(color="#1D1D1D"),
            color="#1D1D1D",
            multiline=True,
            min_lines=3,
            max_lines=3,
            border_radius=10,
            border_width=3,
            border_color="#1D1D1D",
            focused_border_color="#1D1D1D",
            focused_border_width=3,
            bgcolor="#ffffff",
            max_length=250,
            on_change=self.sync_tooltip
        )

        self.txt_client_code = ft.TextField(
            hint_text="Ej. CLIENTE001",
            hint_style=ft.TextStyle(color="#1D1D1D"),
            counter_style=ft.TextStyle(color="#1D1D1D"),
            color="#1D1D1D",
            prefix_icon=ft.icons.CONFIRMATION_NUMBER_OUTLINED,
            border_radius=10,
            border_width=3,
            border_color="#1D1D1D",
            focused_border_color="#1D1D1D",
            focused_border_width=3,
            bgcolor="#ffffff",
            max_length=20,
            on_change=self.sync_tooltip
        )
        self.chk_same_address = ft.Checkbox(
            label="Usar la misma que la física",
            value=False,
            fill_color="#5A7434",   
            check_color="#F4F6F5",  
            border_side=ft.BorderSide(2, "#1D1D1D"),  # borde negro
            on_change=self.on_checkbox_same_address_change,
        )


    def on_rif_change(self, e):
        """Fuerza que el RIF empiece por V o J seguido de '-' como segundo carácter."""
        raw_value = (e.control.value or "").upper()
        cleaned = re.sub(r"[^VJ0-9-]", "", raw_value)

        if not cleaned:
            formatted = ""
        else:
            # 1er carácter: solo V o J
            first = cleaned[0] if cleaned[0] in ("V", "J") else ""
            if not first:
                formatted = ""
            else:
                rest = cleaned[1:].replace("-", "")
                digits = re.sub(r"[^0-9]", "", rest)
                # Si el usuario borró todo lo que iba después de V/J, dejamos solo V o J
                if not digits and not raw_value.endswith("-"):
                    formatted = first
                else:
                    formatted = f"{first}-{digits}"[:11]

        if e.control.value != formatted:
            e.control.value = formatted
            e.control.update()

        self.sync_tooltip(e)

    def on_owner_change(self, e):
        """Permite solo letras y espacios sin trabar el borrado"""
        raw_value = e.control.value or ""
        
      
        clean_val = re.sub(r"[^a-zA-ZáéíóúÁÉÍÓÚñÑ\s]", "", raw_value)
        
        if e.control.value != clean_val:
            e.control.value = clean_val
            e.control.update()
            
        self.sync_tooltip(e)

    def on_checkbox_same_address_change(self, e):
        if self.chk_same_address.value:
            self.txt_tax_address.value = self.maps_url
            self.txt_tax_address.disabled = True
        else:
            self.txt_tax_address.disabled = False
            self.txt_tax_address.value = ""
        self.txt_tax_address.update()


    def save_record(self, e):

       
        tax_address_value = self.maps_url if self.chk_same_address.value else (self.txt_tax_address.value or "").strip()

       
        if not all([
            (self.txt_name_business.value or "").strip(),

            (self.txt_owner.value or "").strip(),
            (self.txt_tel_contact.value or "").strip(),
            (self.txt_tel_shopping.value or "").strip(),
            (self.txt_rif.value or "").strip(),
            tax_address_value
        ]):
            snack_bar = ft.SnackBar(
                ft.Text("⚠️ Debes completar todos los campos obligatorios antes de guardar."), 
                bgcolor=ft.colors.ORANGE_800
            )
            self.ui.page.overlay.append(snack_bar)
            snack_bar.open = True
            self.ui.page.update()
            return

        
        data = {
            "rif": self.txt_rif.value.strip(),
            "nombre_negocio": self.txt_name_business.value.strip(),
            "propietario": self.txt_owner.value.strip(),
            "tel_contacto": self.txt_tel_contact.value.strip(),
            "tel_compras": self.txt_tel_shopping.value.strip(),
            "direccion_fisica": self.maps_url,
            "direccion_fiscal": tax_address_value,
            "latitud": self.latitude,
            "longitud": self.longitude,
            "codigo_cliente": (self.txt_client_code.value or "").strip()
        }

        if self.is_edit_mode:
            success = update_customer(data)
            mensaje = "¡Cliente modificado con éxito!"
        else:
            success = register_customer(data)
            mensaje = "¡Registro guardado con éxito!"

        if success:
            snack_bar = ft.SnackBar(ft.Text(mensaje), bgcolor=ft.colors.GREEN)
            
       
            self.txt_rif.value = ""
            self.txt_client_code.value = ""
            self.txt_name_business.value = ""
            self.txt_owner.value = ""
            self.txt_tel_contact.value = ""
            self.txt_tel_shopping.value = ""
            self.txt_tax_address.value = ""
            self.txt_tax_address.disabled = False
            self.chk_same_address.value = False
            
            self.map_status_lbl.value = "Click para abrir mapa"
            self.map_status_lbl.color = "#F5F3EE"
            self.map_status_lbl.update()
            self.chk_same_address.update()
            self.txt_tax_address.update()
        else:
            snack_bar = ft.SnackBar(ft.Text("Error al guardar. Revisa la consola."), bgcolor=ft.colors.RED)
            
        self.ui.page.overlay.append(snack_bar)
        snack_bar.open = True
        self.ui.page.update()


    def get_content(self) -> ft.Control:

        left_column = ft.Column(
            controls=[
                self.create_field_label("NOMBRE DEL NEGOCIO"),
                self.txt_name_business,
                self.create_field_label("NOMBRE PROPIETARIO"),
                self.txt_owner,
                self.create_field_label("TELÉFONO DE CONTACTO"),
                self.txt_tel_contact,
                self.create_field_label("TELÉFONO DE COMPRAS"),
                self.txt_tel_shopping,
            ],
            expand=True,
            spacing=4,
        )

        right_column = ft.Column(
            controls=[
                self.create_field_label("RIF / IDENTIFICACIÓN"),
                self.txt_rif,
                self.create_field_label("CODIGO DE CLIENTE"),
                self.txt_client_code,
                self.create_field_label("DIRECCIÓN DE GOOGLE MAPS (DIRECCIÓN FÍSICA)"),
                self.create_map_preview_card(),
            ],
            expand=True,
            spacing=4,
        )
            
        
        return ft.Container(
            alignment=ft.alignment.center,
            expand=True,
            padding=20,
            content=ft.Container(
                width=900,  
                alignment=ft.alignment.center,
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "REGISTRO DE NUEVO CLIENTE",
                            color="#1A1D1A",
                            size=28,
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER,
                            visible=self.show_title
                        ),
                        ft.Container(height=15), 

                        ft.Row(
                            controls=[left_column, right_column],
                            spacing=25,
                            vertical_alignment=ft.CrossAxisAlignment.START
                        ),
                        
                        ft.Container(height=10),

                        ft.Row(
                            controls=[
                                self.create_field_label("DIRECCIÓN FISCAL"),
                                self.chk_same_address
                            ],
                            alignment=ft.MainAxisAlignment.START,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=10
                        ),
        
                        self.txt_tax_address,

                        ft.Container(height=15),

                        ft.Row(
                            controls=[
                                ft.Container(
                                    content=ft.Icon(ft.icons.SAVE_ROUNDED, color="#Ffffff", size=22),
                                    bgcolor="#5A7434",
                                    padding=ft.padding.symmetric(horizontal=20, vertical=14),
                                    border_radius=20,
                                    tooltip="Guardar registro",
                                    on_click=self.save_record,
                                ),
                                ft.Container(
                                    content=ft.Icon(ft.icons.CANCEL_ROUNDED, color="#ffffff", size=22),
                                    bgcolor="#5A7434",
                                    padding=ft.padding.symmetric(horizontal=20, vertical=14),
                                    border_radius=20,
                                    tooltip="Cancelar",
                                    on_click=self.on_click_cancel,

                                ),
                            ],
                            alignment=ft.MainAxisAlignment.END,
                            spacing=15,
                        )
                    ],
                    tight=True, 
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                  
                )
            )
        )

    def on_click_cancel(self, e):
        self.clean_view()
        if hasattr(self.ui, "change_view"):
            try:
                self.ui.change_view("home")
            except Exception:
                pass

    def create_field_label(self, text: str) -> ft.Control:
        return ft.Text(
            text,
            color="#1A1D1A",
            size=14,
            weight=ft.FontWeight.BOLD
            
        )

    def sync_tooltip(self, e):
        """Actualiza el tooltip con el texto completo ingresado"""
        e.control.tooltip = e.control.value if e.control.value else None
   
    
    def create_map_preview_card(self):
        return ft.Container(
            height=160,
            padding=ft.padding.symmetric(vertical=6, horizontal=10),
            bgcolor="#ffffff",
            border=ft.border.all(3, "#1A1D1A"),
            border_radius=8,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            ink=True,
            on_click=self.open_map_modal,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
                controls=[
                    ft.Icon(ft.icons.LOCATION_ON_ROUNDED, color="#E09F00", size=35),
                    ft.Text("San Cristóbal, Táchira", color="#1A1D1A", size=15, weight=ft.FontWeight.BOLD),
                    self.map_status_lbl,
                    ft.Container(height=5),
                    ft.ElevatedButton(
                    content=ft.Icon(ft.icons.MAP_ROUNDED, color="#E09F00", size=20),
                    bgcolor="#ffffff",
                    color="#1A1D1A",
                    tooltip="Abrir Mapa",
                    style=ft.ButtonStyle(
                        bgcolor="#ffffff",
                        color="#1A1D1A",
                        side=ft.BorderSide(3, "#1D1D1D"),
                        padding=ft.padding.symmetric(horizontal=18, vertical=10),
                    ),
                    on_click=self.open_map_modal,
                )
                ]
            )
        )

    def open_map_modal(self, e):

        if getattr(self, 'is_view_mode', False):
            url_to_open = self.maps_url
            if not url_to_open.startswith("http"):
                url_to_open = f"https://www.google.com/maps?q={url_to_open}"
            webbrowser.open(url_to_open)
            return

        input_url = ft.TextField(
            label="Google Maps",
            label_style=ft.TextStyle(color="#1D1D1A"),
            hint_text="Pasa el link (https://...) o coordenadas (7.7669, -72.2250)",
            hint_style=ft.TextStyle(color="#1D1D1A"),
            text_style=ft.TextStyle(color="#1D1D1A"),
            color="#1A1D1A",
            border_color="#1A1D1A",
            focused_border_color="#1A1D1A",
            border_width=2,
            bgcolor="#ffffff",
            expand=True,
        )

        def open_in_browser(e):
            url_to_open = input_url.value.strip() if input_url.value else self.maps_url
            if not url_to_open.startswith("http"):
                url_to_open = f"https://www.google.com/maps?q={url_to_open}"
            webbrowser.open(url_to_open)

        def save_location(e):
            raw_text = input_url.value.strip() if input_url.value else ""

            if raw_text:
                self.maps_url = raw_text
            
                match = re.search(r"@?(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)", raw_text)
            
                if match:
                    self.latitude = float(match.group(1))
                    self.longitude = float(match.group(2))
                    self.maps_url = f"https://www.google.com/maps?q={self.latitude},{self.longitude}"
                    
                    self.map_status_lbl.value = f"📍 Coords saved: {self.latitude:.4f}, {self.longitude:.4f}"
                    self.map_status_lbl.color = "#4CAF50"  
                    print(f"[MAP LOG] Coordenadas guardadas con éxito: Lat={self.latitude}, Lng={self.longitude}")
                else:
                    self.map_status_lbl.value = f"📍 Location set: {raw_text[:28]}..."
                    self.map_status_lbl.color = "#FFC107"  
                    print(f"[MAP LOG] No se pudieron extraer lat/lng del texto: {raw_text}")

                self.ui.page.close(map_modal)
                self.map_status_lbl.update() 

        def close_modal(e):
            self.ui.page.close(map_modal)

        map_modal = ft.AlertDialog(
            modal=True,
            bgcolor="#F4F6F5",
            title=ft.Text(
                "Selecciona La Ubicacion Real",
                color="#1A1D1A",
                size=18,
                weight=ft.FontWeight.BOLD,
            ),
            content=ft.Container(
                width=520,
                height=230,
                content=ft.Column(
                    spacing=20,
                    controls=[
                        ft.Text(
                            "1. clic en el botón para abrir Google Maps.\n"
                            "2. Haz clic con el botón derecho en el punto exacto del mapa para copiar las coordenadas\n"
                            "3. Pégalo en el campo de abajo.:",
                            color="#1A1D1A",
                            size=12,
                        ),
                        ft.ElevatedButton(
                            "Google Maps",
                            icon=ft.icons.OPEN_IN_NEW,
                            bgcolor="#5A7434",
                            color="#F5F3EE",
                            style=ft.ButtonStyle(
                                bgcolor="#5A7434",
                                color="#F5F3EE",
                            ),
                            on_click=open_in_browser,
                        ),
                        input_url,
                    ],
                ),
            ),
            actions=[
                ft.TextButton(
                    "Cancel",
                    style=ft.ButtonStyle(color="#1A1D1A"),
                    on_click=close_modal,
                ),
                ft.ElevatedButton(
                    "Confirmar localización",
                    bgcolor="#5A7434",
                    color="#F5F3EE",
                    style=ft.ButtonStyle(
                        bgcolor="#5A7434",
                        color="#F5F3EE",
                    ),
                    on_click=save_location,
                ),
            ],
        )

        self.ui.page.open(map_modal)

    def clean_view(self):
        """Limpia todos los campos del formulario y restablece el estado."""
        self.is_edit_mode = False
        self.latitude = 7.7669
        self.longitude = -72.2250
        self.maps_url = f"https://www.google.com/maps?q={self.latitude},{self.longitude}"

        self.txt_rif.value = ""
        self.txt_client_code.value = ""
        self.txt_name_business.value = ""
        self.txt_owner.value = ""
        self.txt_tel_contact.value = ""
        self.txt_tel_shopping.value = ""
        self.txt_tax_address.value = ""
        self.txt_tax_address.disabled = False

        self.chk_same_address.value = False
        self.map_status_lbl.value = "Click para abrir mapa"
        self.map_status_lbl.color = "#b3b3b3"

    
        
           