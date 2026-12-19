import sys

import flet as ft
from UI import UI
import json
import os
from Backend.dlb_manager import verific_log_in , is_system_locked , check_for_updates
from Backend.updater import download_and_apply_update
VERSION_ACTUAL = "1.3.1"
BASE_DIR = sys._MEIPASS if getattr(sys, "frozen", False) else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESSION_FILE = os.path.join(BASE_DIR, "session.json")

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
            print(f"[DEBUG LOGIN VIEW] usuario={usuario!r} rol_retornado={rol!r} on_login_success={self.on_login_success}")

            if rol:
                if self.chk_recordar.value:
                    session_data = {"usuario": usuario, "rol": rol}
                    try:
                        with open(SESSION_FILE, "w", encoding="utf-8") as f:
                            json.dump(session_data, f)
                    except OSError as ex:
                        print(f"No se pudo guardar la sesión: {ex}")

                print("[DEBUG LOGIN VIEW] llamando a on_login_success...")
                self.on_login_success(rol, usuario)
            else:
                self.lbl_error.value = "Usuario o contraseña incorrectos."
                boton.text = texto_original
                boton.disabled = False
                self.page.update()

        self.page.run_thread(tarea_login)



    def _check_updates_in_bg(self):
        def worker():
            update_info = check_for_updates(VERSION_ACTUAL)
            if not update_info:
                return

            def show_update_dialog():
                nueva_ver = update_info.get("version", "")
                obligatoria = bool(update_info.get("obligatoria"))
                notas_texto = (update_info.get("notas") or "Mejoras de rendimiento y correcciones generales.").strip()

                badge_version = ft.Container(
                    padding=ft.padding.symmetric(horizontal=10, vertical=4),
                    bgcolor="#1b3d5c",
                    border_radius=12,
                    content=ft.Text(
                        f"v{VERSION_ACTUAL}  →  v{nueva_ver}",
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color="#90caf9",
                    ),
                )

                lbl_status = ft.Text(
                    "Hay una nueva versión lista para instalar.",
                    color="#ffffff",
                    size=14,
                    weight=ft.FontWeight.W_500,
                    expand=True,
                )

                lbl_pct = ft.Text(
                    "",
                    color="#47A5F3",
                    size=13,
                    weight=ft.FontWeight.BOLD,
                )

                notes_box = ft.Container(
                    padding=12,
                    bgcolor="#1a2421",
                    border_radius=10,
                    border=ft.border.all(1, "#2a473e"),
                    content=ft.Column(
                        controls=[
                            ft.Text("Novedades de la versión:", size=12, weight=ft.FontWeight.BOLD, color="#80cbc4"),
                            ft.Text(notas_texto, size=12, color="#cfd8dc", selectable=True),
                        ],
                        spacing=4,
                        tight=True,
                    ),
                )

                progress_bar = ft.ProgressBar(
                    value=0,
                    height=10,
                    border_radius=6,
                    visible=False,
                    color="#47A5F3",
                    bgcolor="#263238",
                )

                btn_update = ft.ElevatedButton(
                    "Actualizar ahora",
                    icon=ft.icons.SYSTEM_UPDATE_ALT,
                    bgcolor="#47A5F3",
                    color="#ffffff",
                    height=42,
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                )
                btn_cancel = ft.TextButton(
                    "Después",
                    style=ft.ButtonStyle(color="#b0bec5"),
                )

                def _close_dlg():
                    self.page.close(dialog)

                def on_confirm_update(ev):
                    btn_update.disabled = True
                    btn_cancel.disabled = True
                    progress_bar.visible = True
                    progress_bar.value = 0
                    lbl_status.value = "Descargando actualización..."
                    lbl_pct.value = "0%"
                    self.page.update()

                    def on_pct(pct):
                        pct_clamped = max(0, min(100, int(pct)))
                        progress_bar.value = pct_clamped / 100.0
                        lbl_pct.value = f"{pct_clamped}%"
                        if pct_clamped >= 100:
                            lbl_status.value = "Descarga completada. Aplicando cambios..."
                        else:
                            lbl_status.value = "Descargando actualización..."
                        try:
                            self.page.update()
                        except Exception:
                            pass

                    def run_dl():
                        try:
                            download_and_apply_update(update_info["download_url"], on_progress=on_pct)
                        except Exception as ex:
                            btn_update.disabled = False
                            btn_cancel.disabled = False
                            progress_bar.visible = False
                            lbl_pct.value = ""
                            lbl_status.value = f"Error al actualizar: {ex}"
                            self.page.update()

                    self.page.run_thread(run_dl)

                btn_update.on_click = on_confirm_update
                actions = [btn_update]
                if not obligatoria:
                    btn_cancel.on_click = lambda ev: _close_dlg()
                    actions.append(btn_cancel)

                dialog = ft.AlertDialog(
                    modal=True,
                    bgcolor="#132e25",
                    shape=ft.RoundedRectangleBorder(radius=14),
                    title=ft.Row(
                        controls=[
                            ft.Icon(ft.icons.DOWNLOAD_FOR_OFFLINE_ROUNDED, color="#47A5F3", size=28),
                            ft.Text("Actualización disponible", color="#ffffff", size=18, weight=ft.FontWeight.BOLD),
                        ],
                        spacing=10,
                    ),
                    content=ft.Container(
                        width=420,
                        padding=ft.padding.only(top=6),
                        content=ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[
                                        badge_version,
                                        ft.Text(
                                            "Obligatoria" if obligatoria else "Opcional",
                                            size=11,
                                            color="#ff8a80" if obligatoria else "#a5d6a7",
                                            weight=ft.FontWeight.BOLD,
                                        ),
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                                ft.Row(
                                    controls=[lbl_status, lbl_pct],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                                progress_bar,
                                notes_box,
                            ],
                            tight=True,
                            spacing=12,
                        ),
                    ),
                    actions=actions,
                    actions_alignment=ft.MainAxisAlignment.END,
                )

                self.page.open(dialog)

            try:
                show_update_dialog()
            except Exception as e:
                print(f"[UPDATE UI ERROR] {e}")

        if hasattr(self, "page") and self.page:
            self.page.run_thread(worker)




def main(page: ft.Page):
    page.title = f"SANTELMO INDUSTRIA ALIMENTARIA DON VICTORINO - v{VERSION_ACTUAL}"
    page.window.width = 1280
    page.window.height = 720
    page.window.resizable = True
    page.padding = 0
    page.bgcolor = "#659980"
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.window.center()



    def log_in(rol_usuario, usuario=""):
        print(f"[DEBUG LOGIN FILE] {__file__}")
        rol_clean = str(rol_usuario or "").strip().lower()
        locked_state = is_system_locked()
        print(f"[DEBUG LOCK] usuario={usuario!r} rol_raw={rol_usuario!r} rol_clean={rol_clean!r} locked={locked_state}")

        if rol_clean != "owner" and locked_state:
            print("[DEBUG LOCK] -> entrando a show_locked_screen(page)")
            show_locked_screen(page)
            return

        print("[DEBUG LOCK] -> pasando a UI(page, ...)")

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
            try:
                page._login_container.visible = False
                if getattr(page._login_container, "page", None) is not None:
                    page._login_container.clean()
                page._login_container.update()
            except (AssertionError, Exception):
                pass

    if os.path.exists(SESSION_FILE):
        try:
            with open(SESSION_FILE, "r") as f:
                data = json.load(f)
                rol_guardado = data.get("rol")
                usuario_guardado = data.get("usuario", "")
                if rol_guardado:
                    rol_clean = str(rol_guardado).strip().lower()
                    locked_sess = is_system_locked()
                    if rol_clean != "owner" and locked_sess:
                        try:
                            if os.path.exists(SESSION_FILE):
                                os.remove(SESSION_FILE)
                        except OSError:
                            pass
                        show_locked_screen(page)
                        return
                    log_in(rol_guardado, usuario_guardado)
                    return
        except Exception as e:
            print(f"Error leyendo sesión: {e}")

    login = LoginView(page, on_login_success=log_in)
    content_major_login = ft.Container(
        alignment=ft.alignment.center,
        bgcolor="#659980",
        content=login.build(),
    )

    page._login_container = content_major_login
    page.add(content_major_login)
    page.update()
    login._check_updates_in_bg() # Llamada a la función de actualización en segundo plano
    

if __name__ == "__main__":
    ft.app(target=main, assets_dir="logo")