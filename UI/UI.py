import flet as ft
import sys
import os
import time


ruta_actual = os.path.dirname(os.path.abspath(__file__))
ruta_principal = os.path.dirname(ruta_actual)
sys.path.append(ruta_principal)
from Start import StartView
from record import RecordView
from customers import CostumersView
from deliveries import deliveriesView
from inventory import InventoryView
from export import ExportView
from admin_users import AdminUsersView
from security_view import SecurityView




def get_asset_path(relative_path):
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


class UI:

    def __init__(self, page: ft.Page, rol_usuario: str = None, usuario: str = None):
        self.page = page
        self.rol_usuario = rol_usuario or "Invitado"
        self.usuario = usuario or ""
        self.page.bgcolor = "DFE3E1"
        self.page.window.width = 1280
        self.page.window.height = 720
        self.page.padding = 0
        self.page.vertical_alignment = ft.MainAxisAlignment.START
        self.page.horizontal_alignment = ft.CrossAxisAlignment.START
        self.page.theme = ft.Theme(font_family="Inter")

        self.ui_home = StartView(self)

        self.views_cache = {
            "home": self.ui_home.get_content()
        }
        self.current_view_key = "home"
        self._nav_busy = False
        self._last_nav_ts = 0.0
        self._sidebar_buttons = []

        self._create_components()
        self.page.window.center()
        self.page.update()

        
        self.page.run_thread(self._load_heavy_views)

    def _load_heavy_views(self):
        rol = self.rol_usuario.strip().lower()
        secondary_views = {}

        if rol in ["vendedor", "inventario", "inventory", "admin", "owner"]:
            self.ui_record = RecordView(self)
            self.ui_customers = CostumersView(self)
            secondary_views["record"] = self.ui_record
            secondary_views["customers"] = self.ui_customers

        if rol in ["delivery", "admin", "owner"]:
            self.ui_deliveries = deliveriesView(self)
            secondary_views["deliveries"] = self.ui_deliveries

        if rol in ["inventario", "inventory", "admin", "owner"]:
            self.ui_inventory = InventoryView(self)
            secondary_views["inventory"] = self.ui_inventory

        if rol in ["admin", "owner"]:
            self.ui_export = ExportView(self)
            self.ui_admin = AdminUsersView(self)
            secondary_views["export"] = self.ui_export
            secondary_views["admin"] = self.ui_admin

        if rol == "owner":
            self.ui_security = SecurityView(self)
            secondary_views["security"] = self.ui_security

        for key, view_obj in secondary_views.items():
            content = view_obj.get_content()
            content.visible = False
            self.views_cache[key] = content
            self.app_body.content.controls.append(content)

        self.page.update()


    def _create_components(self):
        # 1. Definición de botones individuales
        btn_home = self.create_button("Inicio", ft.icons.HOME_ROUNDED, self.show_home)
        btn_record = self.create_button("Registrar", ft.icons.APP_REGISTRATION_ROUNDED, lambda e: self.change_view("record"))
        btn_customers = self.create_button("Clientes", ft.icons.PEOPLE_ALT_ROUNDED, lambda e: self.change_view("customers"))
        btn_deliveries = self.create_button("Entregas", ft.icons.LOCAL_SHIPPING_ROUNDED, lambda e: self.change_view("deliveries"))
        btn_inventory = self.create_button("Inventario", ft.icons.INVENTORY_2_ROUNDED, lambda e: self.change_view("inventory"))
        btn_export = self.create_button("Exportar", ft.icons.FILE_DOWNLOAD, lambda e: self.change_view("export"))
        btn_admin = self.create_button("Admin Usuarios", ft.icons.ADMIN_PANEL_SETTINGS, lambda e: self.change_view("admin"))
        btn_security = self.create_button("Seguridad", ft.icons.SHIELD, lambda e: self.change_view("security"))
        btn_logout = self.create_button("Cerrar Sesión", ft.icons.LOGOUT_ROUNDED, self.close_section)

        rol = self.rol_usuario.strip().lower()

        # 2. Filtrado de menú según el rol
        if rol == "vendedor":
            self.buttons_menu = [btn_home, btn_record, btn_customers]
        elif rol == "delivery":
            self.buttons_menu = [btn_home, btn_deliveries]
        elif rol in ["inventario", "inventory"]:
            self.buttons_menu = [btn_home, btn_record, btn_customers, btn_inventory]
        elif rol == "admin":
            self.buttons_menu = [btn_home, btn_record, btn_customers, btn_deliveries, btn_inventory, btn_export, btn_admin]
        elif rol == "owner":
            self.buttons_menu = [btn_home, btn_record, btn_customers, btn_deliveries, btn_inventory, btn_export, btn_admin, btn_security]
        else:
            self.buttons_menu = [btn_home]

        self.buttons_menu.append(btn_logout)

        # 3. Ocultar vistas excepto 'home'
        for key, view in self.views_cache.items():
            if view:
                view.visible = (key == "home")

        # 4. Definición de app_body
        self.app_body = ft.Container(
            expand=True,
            bgcolor="#DFE3E1",
            padding=ft.padding.only(left=20, top=20, bottom=20, right=0), 
            content=ft.Column(
                controls=[view for view in self.views_cache.values() if view is not None],
                alignment=ft.MainAxisAlignment.CENTER,            
                horizontal_alignment=ft.CrossAxisAlignment.CENTER, 
                expand=True,
                scroll=ft.ScrollMode.AUTO 
            )
        )

        # 5. Componentes visuales (Logo y Header)
        self.logo_path = get_asset_path("logo/logo2.png")
        if not os.path.exists(self.logo_path):
            self.logo_control = ft.Icon(name=ft.icons.MAP, color="#E7C129", size=50)
        else:
            self.logo_control = ft.Image(
                src=self.logo_path,
                width=240,
                height=200,
                fit=ft.ImageFit.CONTAIN, 
                border_radius=ft.border_radius.all(10), 
            )

        self.sidebar_header = ft.Container(
            padding=ft.padding.only(top=0, bottom=10),
            alignment=ft.alignment.center,
            visible=True,
            content=ft.Row(
                controls=[
                    self.logo_control
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.CENTER, 
                spacing=12
            )
        )

        # 6. Sidebar
        self.sidebar = ft.Container(
            width=340,
            height=float("inf"),
            bgcolor="#FFFFFF",
            padding=0, 
            content=ft.Column(
                controls=[
                    ft.Container(
                        padding=ft.padding.only(top=10, left=25, right=20, bottom=25), 
                        content=ft.Column(
                            controls=[
                                self.sidebar_header,
                                *self.buttons_menu,
                            ],
                            spacing=16,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH 
                        )
                    )
                ],
                scroll=ft.ScrollMode.AUTO,
                spacing=0,
                expand=True
            )
        )

        # 7. Top Bar
        self.top_bar = ft.Container(
            padding=ft.padding.symmetric(horizontal=20, vertical=12),
            bgcolor="#DFE3E1", 
            content=ft.Row(
                controls=[
                    ft.Container(expand=True), 
                    ft.Row(
                        controls=[
                            ft.Icon(ft.icons.ACCOUNT_CIRCLE, color="#1A1D1A", size=25),
                            ft.Text(self.rol_usuario, color="#1A1D1A", size=20, weight=ft.FontWeight.W_500),
                        ],
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER
                    )
                ],
                alignment=ft.MainAxisAlignment.END,
            )
        )

        # 8. Main Content y estructura general
        self.main_content = ft.Container(
            expand=True,
            bgcolor="#DFE3E1",
            content=ft.Column(
                controls=[
                    self.top_bar,
                    self.app_body      
                ],
                spacing=0,
                expand=True
            )
        )
        self.page.controls.clear()
        self.page.add(
            ft.Row(
                controls=[
                    self.sidebar,
                    self.main_content
                ],
                spacing=0,
                expand=True
            )
        )


    def _get_or_create_view(self, view_key: str):
        if view_key in self.views_cache and self.views_cache[view_key] is not None:
            return self.views_cache[view_key]

        view_obj = None
        if view_key == "record":
            if not hasattr(self, "ui_record"):
                self.ui_record = RecordView(self)
            view_obj = self.ui_record
        elif view_key == "customers":
            if not hasattr(self, "ui_customers"):
                self.ui_customers = CostumersView(self)
            view_obj = self.ui_customers
        elif view_key == "deliveries":
            if not hasattr(self, "ui_deliveries"):
                self.ui_deliveries = deliveriesView(self)
            view_obj = self.ui_deliveries
        elif view_key == "inventory":
            if not hasattr(self, "ui_inventory"):
                self.ui_inventory = InventoryView(self)
            view_obj = self.ui_inventory
        elif view_key == "export":
            if not hasattr(self, "ui_export"):
                self.ui_export = ExportView(self)
            view_obj = self.ui_export
        elif view_key == "admin":
            if not hasattr(self, "ui_admin"):
                self.ui_admin = AdminUsersView(self)
            view_obj = self.ui_admin
        elif view_key == "security":
            if not hasattr(self, "ui_security"):
                self.ui_security = SecurityView(self)
            view_obj = self.ui_security

        if view_obj is None:
            return None

        content = view_obj.get_content()
        content.visible = False
        self.views_cache[view_key] = content
        self.app_body.content.controls.append(content)
        return content
    
    def change_view(self, view_key: str):
        if not self._can_navigate():
            return

        self._set_sidebar_locked(True)
        try:
            target_view = self._get_or_create_view(view_key)
            if target_view is None:
                return

            if (
                self.current_view_key == "record"
                and hasattr(self, "ui_record")
                and hasattr(self.ui_record, "clean_view")
            ):
                self.ui_record.clean_view()

            for key, view_control in self.views_cache.items():
                if view_control:
                    view_control.visible = (key == view_key)

            self.current_view_key = view_key

            if (
                view_key == "record"
                and hasattr(self, "ui_record")
                and hasattr(self.ui_record, "clean_view")
            ):
                self.ui_record.clean_view()
            elif view_key == "customers" and hasattr(self, "ui_customers"):
                if hasattr(self.ui_customers, "clean_view"):
                    self.ui_customers.clean_view()
                if hasattr(self.ui_customers, "reload_data"):
                    self.ui_customers.reload_data()
            elif (
                view_key == "inventory"
                and hasattr(self, "ui_inventory")
                and hasattr(self.ui_inventory, "reload_data")
            ):
                self.ui_inventory.reload_data()
            elif (
                view_key == "security"
                and hasattr(self, "ui_security")
                and hasattr(self.ui_security, "sync_status")
            ):
                self.ui_security.sync_status(update_control=True)

            if self.app_body.page is not None:
                self.app_body.update()
            else:
                self.page.update()
        finally:
            self._set_sidebar_locked(False)
                

    def show_home(self, e=None):
        self.change_view("home")
        if hasattr(self, "ui_home") and self.ui_home:
            self.ui_home.reload_data()

    def open_inventory(self, e):

        self.change_view("inventory")
        if hasattr(self, "ui_inventory") and self.ui_inventory:
            self.ui_inventory.reload_data()


    def create_card(self, title: str, icon: ft.icons, items: list):
        return ft.Container(
            width=800,
            padding=ft.padding.only(top=15, left=35, right=35, bottom=30), 
            bgcolor="#1b4d3e",
            border_radius=12,
            border=ft.border.all(1, "#3d3d3d"),
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(name=icon, color="#FFD700", size=26),
                            ft.Text(title, color="#ffffff", size=20, weight=ft.FontWeight.BOLD),
                        ],
                        spacing=12,
                        alignment=ft.MainAxisAlignment.CENTER, 
                    ),
                    ft.Container(height=15), 
                    ft.Column(controls=items, spacing=30),
                ],
                spacing=6,
                alignment=ft.MainAxisAlignment.START, 
            ),
        )
        
    def create_card_item(self, icono: ft.icons, titulo_seccion: str, descripcion: str):
        return ft.Row(
            controls=[
                ft.Container(
                    content=ft.Icon(name=icono, color="#E7C129", size=24), 
                    margin=ft.margin.only(top=3) 
                ),
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Text(titulo_seccion, color="#ffffff", size=18, weight=ft.FontWeight.BOLD),
                            ft.Text(descripcion, color="#ffffff", size=14),
                        ],
                        spacing=4, 
                    ),
                    expand=True,
                    padding=ft.padding.only(left=5) 
                )
            ],
            spacing=15,
            vertical_alignment=ft.CrossAxisAlignment.START 
        )

    def create_button(self, text: str, icono: ft.icons, funcion_click=None):
        underline = ft.Container(
            height=3,
            bgcolor=None,
            border_radius=2,
            margin=ft.margin.only(top=4),
            animate=ft.animation.Animation(180, ft.AnimationCurve.EASE_OUT),
        )

        btn = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(name=icono, color="#1A1D1A", size=22),  
                            ft.Text(text, color="#1A1D1A", size=18, weight=ft.FontWeight.W_500),  
                        ],
                        spacing=15,
                    ),
                    underline,
                ],
                spacing=0,
                tight=True,
            ),
            data=underline,
            padding=ft.padding.symmetric(vertical=14, horizontal=15),
            border_radius=8,
            on_hover=lambda e: self.efecto_hover_boton(e),
            on_click=funcion_click,
            animate=ft.animation.Animation(180, ft.AnimationCurve.EASE_OUT),
        )
        self._sidebar_buttons.append(btn)
        return btn

    def efecto_hover_boton(self, e):
        if getattr(e.control, "disabled", False):
            return
        is_hovered = e.data == "true"
        underline = e.control.data
        if underline:
            underline.bgcolor = "#F1BD1A" if is_hovered else None
        e.control.bgcolor = "#F4F6F5" if is_hovered else None
        if getattr(e.control, "page", None) is not None:
            e.control.update()

    def close_section(self, e):
        from login import LoginView, SESSION_FILE, show_locked_screen
        from Backend.dlb_manager import is_system_locked

        if os.path.exists(SESSION_FILE):
            try:
                os.remove(SESSION_FILE)
            except OSError as ex:
                print(f"No se pudo eliminar sesión: {ex}")

        self.page.bgcolor = "#659980"
        self.page.vertical_alignment = ft.MainAxisAlignment.CENTER
        self.page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

        def entrar_al_sistema_desde_logout(rol_usuario, usuario=""):
            rol_clean = str(rol_usuario or "").strip().lower()
            if rol_clean != "owner" and is_system_locked():
                try:
                    if os.path.exists(SESSION_FILE):
                        os.remove(SESSION_FILE)
                except OSError:
                    pass
                show_locked_screen(self.page)
                return

            self.page.bgcolor = "#DFE3E1"
            self.page.vertical_alignment = ft.MainAxisAlignment.START
            self.page.horizontal_alignment = ft.CrossAxisAlignment.START
            UI(self.page, rol_usuario, usuario)

        login_view = LoginView(self.page, on_login_success=entrar_al_sistema_desde_logout)
        contenedor_principal_login = ft.Container(
            alignment=ft.alignment.center,
            bgcolor="#DFE3E1",
            content=login_view.build()
        )

        self.page._login_container = contenedor_principal_login
        self.page.controls.clear()
        self.page.add(contenedor_principal_login)
        self.page.window.center()
        self.page.update()
        login_view._check_updates_in_bg()


    def _set_sidebar_locked(self, locked: bool):
        self._nav_busy = locked
        for btn in getattr(self, "_sidebar_buttons", []):
            btn.disabled = locked
            if getattr(btn, "page", None) is not None:
                btn.update()

    def _can_navigate(self, min_gap: float = 0.35) -> bool:
        now = time.monotonic()
        if self._nav_busy or (now - self._last_nav_ts) < min_gap:
            return False
        self._last_nav_ts = now
        return True