import flet as ft
from Backend.dlb_manager import lock_system_db

class SecurityView:
    def __init__(self, ui_manager):
        self.ui = ui_manager

    def confirm_lock_system(self, e):
        def execute_lock(e):
            dialog.open = False
            self.ui.page.update()

            
            exito = lock_system_db(True)
            
            if not exito:
                # Si hubo error al conectar o actualizar la BD
                snack = ft.SnackBar(
                    content=ft.Text("Error de conexión con la base de datos al intentar bloquear."),
                    bgcolor="#ef5350"
                )
                self.ui.page.overlay.append(snack)
                snack.open = True
                self.ui.page.update()
                return

            
            self.ui.page.clean()
            self.ui.page.bgcolor = "black"
            self.ui.page.add(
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
            self.ui.page.update()

        dialog = ft.AlertDialog(
            title=ft.Row([ft.Icon(ft.icons.WARNING_AMBER, color="red"), ft.Text("ADVERTENCIA CRÍTICA", color="#ef5350")]),
            content=ft.Text("¿Bloquear el sistema por completo?\nNadie podrá entrar hasta que se desactive directamente desde la base de datos.", color="white"),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.close_dialog(dialog)),
                ft.ElevatedButton("¡BLOQUEAR SISTEMA!", on_click=execute_lock, bgcolor="#ef5350", color="white")
            ],
            bgcolor="#2c2c2c",
            modal=True
        )
        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()

    def close_dialog(self, dialog):
        dialog.open = False
        self.ui.page.update()

    def get_content(self):
        current_user_role = self.ui.rol_usuario.strip().lower()
        if current_user_role != "owner":
            return ft.Container(
                content=ft.Text("Acceso denegado. Solo Owner.", color="#ef5350", size=30, weight="bold"),
                alignment=ft.alignment.center,
                expand=True
            )

        return ft.Container(
            expand=True,
            padding=50,
            alignment=ft.alignment.center,
            content=ft.Container(
                width=600,
                padding=40,
                bgcolor="#2c2c2c",
                border_radius=15,
                border=ft.border.all(2, "#ef5350"),
                content=ft.Column(
                    controls=[
                        ft.Icon(ft.icons.SHIELD, size=80, color="#ef5350"),
                        ft.Text("ZONA DE SEGURIDAD (OWNER)", size=26, weight="bold", color="#ef5350"),
                        ft.Text(
                            "Al presionar este botón, la aplicación se bloqueará inmediatamente para todos los usuarios. "
                            "No se podrá volver a iniciar sesión hasta modificar el estado en la base de datos.",
                            text_align=ft.TextAlign.CENTER,
                            color="#b3b3b3",
                            size=16
                        ),
                        ft.Divider(color="#3d3d3d", height=30),
                        ft.ElevatedButton(
                            "BLOQUEAR SISTEMA",
                            icon=ft.icons.LOCK,
                            bgcolor="#ef5350",
                            color="white",
                            width=300,
                            height=55,
                            on_click=self.confirm_lock_system
                        )
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=15
                )
            )
        )