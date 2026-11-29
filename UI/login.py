import sys

import flet as ft
from UI import UI
import json
import os
from Backend.dlb_manager import verific_log_in , is_system_locked
VERSION_ACTUAL = "1.1.1"
SESSION_FILE = "session.json"

def get_asset_path(relative_path):
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def show_locked_screen(page: ft.Page):
    
    page.clean()
    page.bgcolor = "black"
    page.add(
        ft.Container(
            content=ft.Column(
                controls=[
                    ft.Icon(ft.icons.LOCK_OUTLINE, size=120, color="#ef5350"),
                    ft.Text("SISTEMA BLOQUEADO", size=40, color="#ef5350", weight="bold"),
                    ft.Text("Por favor, póngase en contacto con el desarrollador.", color="white", size=18)
                ], 
                horizontal_alignment=ft.CrossAxisAlignment.CENTER, 
                alignment=ft.MainAxisAlignment.CENTER
            ),
            alignment=ft.alignment.center,
            expand=True
        )
    )
    page.update()

class LoginView:
    def __init__(self, page: ft.Page, on_login_success):
        self.page = page
        self.page.window_center()
        self.on_login_success = on_login_success
        
        self.txt_usuario = ft.TextField(
            label="Usuario", width=300, bgcolor="#1e1e1e", color="#ffffff", border_color="#2196F3"
        )
        self.txt_password = ft.TextField(
            label="Contraseña", password=True, can_reveal_password=True, width=300, bgcolor="#1e1e1e", color="#ffffff", border_color="#2196F3", on_submit=self.process_log_in
        )

     
        self.chk_recordar = ft.Checkbox(
            label="Recordar sesión", 
            label_style=ft.TextStyle(color="#ffffff", size=13),
            check_color="#132e25",
            fill_color="#47A5F3"
        )

        self.lbl_error = ft.Text("", color=ft.colors.RED_400, size=13)

        self.btn_login = ft.ElevatedButton(
            "INGRESAR",
            icon=ft.icons.LOGIN_ROUNDED,
            bgcolor="#47A5F3",
            color="#ffffff",
            width=300,
            height=45,
            on_click=self.process_log_in
        )

    def build(self):

        logo_img_path = get_asset_path("logo/logo1.ico") 
        return ft.Container(
            alignment=ft.alignment.center,
            content=ft.Container(
                width=350,
                padding=25,
                bgcolor="#132e25", 
                border_radius=12, 
                border=ft.border.all(1, "#47A5F3"),
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=15,
                    controls=[
                        ft.Image(src=logo_img_path, width=110, height=110, fit=ft.ImageFit.CONTAIN),
                        ft.Text("SANTELMO VENTAS", size=22, weight=ft.FontWeight.BOLD, color="#ffffff"),
                        ft.Text("Ingrese sus credenciales", size=12, color="#b3b3b3"),
                        self.txt_usuario,
                        self.txt_password,
                        ft.Row([self.chk_recordar], alignment=ft.MainAxisAlignment.START),
                        self.lbl_error,
                        self.btn_login
                    ]
                )
            )
        )

    def process_log_in(self, e):
        


        usuario = self.txt_usuario.value.strip() if self.txt_usuario.value else ""
        password = self.txt_password.value.strip() if self.txt_password.value else ""

        if not usuario or not password:
            self.lbl_error.value = "Complete todos los campos."
            self.page.update()
            return

        boton = self.btn_login
        if not isinstance(boton, ft.Control) or not hasattr(boton, "text"):
            return

        texto_original = boton.text
        boton.text = "VERIFICANDO..."
        boton.disabled = True
        self.page.update()

        def tarea_login():
            rol = verific_log_in(usuario, password)

            if rol:
                if self.chk_recordar.value:
                    session_data = {"usuario": usuario, "rol": rol}
                    try:
                        with open(SESSION_FILE, "w", encoding="utf-8") as f:
                            json.dump(session_data, f)
                    except OSError as ex:
                        print(f"No se pudo guardar la sesión: {ex}")

                self.on_login_success(rol, usuario)
            else:
                self.lbl_error.value = "Usuario o contraseña incorrectos."
                boton.text = texto_original
                boton.disabled = False
                self.page.update()

        self.page.run_thread(tarea_login)


def main(page: ft.Page):
    page.title = "SANTELMO INDUSTRIA ALIMENTARIA DON VICTORINO"
    page.window.width = 1280
    page.window.height = 720
    page.window.resizable = True
    page.padding = 0  
    page.bgcolor = "#659980"
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.window.center()

    if is_system_locked():
            show_locked_screen(page)
            return

    def log_in(rol_usuario, usuario=""):
        if is_system_locked():
            show_locked_screen(page)
            return

        login_cont = getattr(page, "_login_container", None)
        if login_cont is not None and getattr(login_cont, "page", None) is page:
            login_cont.visible = False
            try:
                login_cont.clean()
            except AssertionError:
                pass

        page.bgcolor = "#659980"
        page.vertical_alignment = ft.MainAxisAlignment.START
        page.horizontal_alignment = ft.CrossAxisAlignment.START
        UI(page, rol_usuario, usuario)

        if hasattr(page, "_login_container") and page._login_container:
            page._login_container.visible = False
            page._login_container.clean()
            page._login_container.update()
        
   
    if os.path.exists(SESSION_FILE):
        try:
            with open(SESSION_FILE, "r") as f:
                data = json.load(f)
                rol_guardado = data.get("rol")
                usuario_guardado = data.get("usuario", "")
                if rol_guardado:
                    log_in(rol_guardado, usuario_guardado)
                    return
        except Exception as e:
            print(f"Error leyendo sesión: {e}")

   
    login = LoginView(page, on_login_success=log_in)
    content_major_login = ft.Container(
            alignment=ft.alignment.center,
            bgcolor="#659980",
            content=login.build()
        )
    
    page._login_container = content_major_login
    page.add(content_major_login)
    page.update()
    

if __name__ == "__main__":
    ft.app(target=main, assets_dir="logo")