import os
import glob
import tempfile
import flet as ft
from Backend.dlb_manager import lock_system_db, get_db_connection, is_system_locked


class SecurityView:
    def __init__(self, ui_manager):
        self.ui = ui_manager
        self.system_locked = False
        self.lbl_db_status = ft.Text(
            "Estado BD: Sin verificar",
            color="#555555",
            size=12,
            weight="bold",
        )
        self.lbl_lock_status = ft.Text(
            "Sistema: Operativo",
            color="#5A7434",
            size=12,
            weight="bold",
        )
        self.sync_status(update_control=False)

    def sync_status(self, update_control: bool = True):
        """Sincroniza el indicador visual con el estado actual en Neon."""
        locked = bool(is_system_locked())
        self.system_locked = locked
        if locked:
            self.lbl_lock_status.value = "Sistema: Bloqueado (solo Owner)"
            self.lbl_lock_status.color = "#E53935"
        else:
            self.lbl_lock_status.value = "Sistema: Operativo"
            self.lbl_lock_status.color = "#5A7434"

        if update_control:
            try:
                if self.lbl_lock_status.page is not None:
                    self.lbl_lock_status.update()
            except Exception:
                pass

    def _show_snack(self, message: str, is_error: bool = False):
        snack = ft.SnackBar(
            content=ft.Text(message, color="#ffffff"),
            bgcolor="#E53935" if is_error else "#5A7434",
        )
        self.ui.page.overlay.append(snack)
        snack.open = True
        self.ui.page.update()

    def test_db_connection(self, e=None):
        """Verifica si hay conexión activa con la base de datos."""
        conn = None
        try:
            conn = get_db_connection()
            if conn:
                self.lbl_db_status.value = "Estado BD: Conectada"
                self.lbl_db_status.color = "#5A7434"
                self._show_snack("Conexión con la base de datos verificada.", is_error=False)
            else:
                self.lbl_db_status.value = "Estado BD: Sin conexión"
                self.lbl_db_status.color = "#E53935"
                self._show_snack("No se pudo establecer conexión con la base de datos.", is_error=True)
        except Exception as ex:
            self.lbl_db_status.value = "Estado BD: Error"
            self.lbl_db_status.color = "#E53935"
            self._show_snack(f"Error al probar conexión: {ex}", is_error=True)
        finally:
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass
        try:
            if self.lbl_db_status.page is not None:
                self.lbl_db_status.update()
        except Exception:
            pass

    def clear_avatar_cache(self, e=None):
        """Limpia archivos temporales de avatares generados en la carpeta temp."""
        removed = 0
        try:
            temp_dir = tempfile.gettempdir()
            pattern = os.path.join(temp_dir, "avatar_cache_*.png")
            for file_path in glob.glob(pattern):
                try:
                    os.remove(file_path)
                    removed += 1
                except Exception:
                    pass
            self._show_snack(
                f"Caché de avatares limpiada ({removed} archivo(s) eliminado(s)).",
                is_error=False,
            )
        except Exception as ex:
            self._show_snack(f"Error al limpiar caché: {ex}", is_error=True)

    def confirm_lock_system(self, e):
        def execute_lock(ev):
            self.close_dialog(dialog)

            exito = lock_system_db(True)
            
            if not exito:
                self._show_snack(
                    "Error de conexión con la base de datos al intentar bloquear.",
                    is_error=True,
                )
                return

            self.sync_status(update_control=True)
            self._show_snack(
                "Sistema bloqueado en la BD para los demás usuarios. Tu sesión Owner sigue activa.",
                is_error=False,
            )

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor="#ffffff",
            shape=ft.RoundedRectangleBorder(radius=8),
            title=ft.Row(
                [
                    ft.Icon(ft.icons.WARNING_AMBER_ROUNDED, color="#E09F00", size=24),
                    ft.Text("ADVERTENCIA CRÍTICA", color="#1D1A1D", weight="bold", size=18),
                ],
                spacing=8,
            ),
            content=ft.Container(
                width=380,
                content=ft.Text(
                    "¿Bloquear el sistema para los demás usuarios?\nTu sesión Owner seguirá activa para administrar o desbloquear.",
                    color="#1D1A1D",
                    size=13,
                ),
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda ev: self.close_dialog(dialog),
                    style=ft.ButtonStyle(color="#1D1A1D"),
                ),
                ft.ElevatedButton(
                    "¡BLOQUEAR SISTEMA!",
                    on_click=execute_lock,
                    bgcolor="#E53935",
                    color="#ffffff",
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()

    def confirm_unlock_system(self, e):
        def execute_unlock(ev):
            self.close_dialog(dialog)

            exito = lock_system_db(False)
            if not exito:
                self._show_snack(
                    "No se pudo desbloquear desde la base de datos.",
                    is_error=True,
                )
                return

            self.sync_status(update_control=True)
            self._show_snack(
                "Estado del sistema establecido como operativo.",
                is_error=False,
            )

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor="#ffffff",
            shape=ft.RoundedRectangleBorder(radius=8),
            title=ft.Row(
                [
                    ft.Icon(ft.icons.LOCK_OPEN_ROUNDED, color="#5A7434", size=24),
                    ft.Text("Habilitar Sistema", color="#1D1A1D", weight="bold", size=18),
                ],
                spacing=8,
            ),
            content=ft.Container(
                width=360,
                content=ft.Text(
                    "¿Deseas marcar el sistema como operativo en la base de datos?",
                    color="#1D1A1D",
                    size=13,
                ),
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda ev: self.close_dialog(dialog),
                    style=ft.ButtonStyle(color="#1D1A1D"),
                ),
                ft.ElevatedButton(
                    "Habilitar",
                    on_click=execute_unlock,
                    bgcolor="#5A7434",
                    color="#ffffff",
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()

    def close_dialog(self, dialog):
        dialog.open = False
        if getattr(self.ui.page, "dialog", None) is dialog:
            self.ui.page.dialog = None
        self.ui.page.update()

    def get_content(self):
        current_user_role = self.ui.rol_usuario.strip().lower()
        if current_user_role != "owner":
            return ft.Container(
                content=ft.Text(
                    "Acceso denegado. Solo Owner.",
                    color="#E53935",
                    size=26,
                    weight="bold",
                ),
                alignment=ft.alignment.center,
                expand=True,
            )

        self.sync_status(update_control=False)

        status_bar = ft.Container(
            bgcolor="#ffffff",
            border=ft.border.all(2, "#1D1A1D"),
            border_radius=10,
            padding=ft.padding.symmetric(horizontal=16, vertical=10),
            content=ft.Row(
                [
                    self.lbl_lock_status,
                    self.lbl_db_status,
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )

        tools_row = ft.Row(
            [
                ft.ElevatedButton(
                    "Probar BD",
                    icon=ft.icons.STORAGE_ROUNDED,
                    bgcolor="#E09F00",
                    color="#1D1A1D",
                    on_click=self.test_db_connection,
                ),
                ft.ElevatedButton(
                    "Limpiar Caché Fotos",
                    icon=ft.icons.CLEANING_SERVICES_ROUNDED,
                    bgcolor="#5A7434",
                    color="#ffffff",
                    on_click=self.clear_avatar_cache,
                ),
                ft.OutlinedButton(
                    "Desbloquear BD",
                    icon=ft.icons.LOCK_OPEN_ROUNDED,
                    style=ft.ButtonStyle(
                        color="#1D1A1D",
                        side=ft.border.all(2, "#1D1A1D"),
                    ),
                    on_click=self.confirm_unlock_system,
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            wrap=True,
            spacing=12,
            run_spacing=10,
        )

        return ft.Container(
            expand=True,
            padding=30,
            alignment=ft.alignment.center,
            content=ft.Container(
                width=620,
                padding=32,
                bgcolor="#ffffff",
                border_radius=12,
                border=ft.border.all(3, "#1D1A1D"),
                content=ft.Column(
                    controls=[
                        ft.Icon(ft.icons.SHIELD_ROUNDED, size=68, color="#E09F00"),
                        ft.Text(
                            "ZONA DE SEGURIDAD (OWNER)",
                            size=26,
                            weight="bold",
                            color="#1D1A1D",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Text(
                            "Control de bloqueo global, verificación de conexión a base de datos y limpieza de caché local.",
                            text_align=ft.TextAlign.CENTER,
                            color="#555555",
                            size=14,
                        ),
                        status_bar,
                        ft.Divider(color="#1D1A1D", height=20),
                        tools_row,
                        ft.Container(height=6),
                        ft.ElevatedButton(
                            "BLOQUEAR SISTEMA",
                            icon=ft.icons.LOCK_ROUNDED,
                            bgcolor="#E53935",
                            color="#ffffff",
                            width=300,
                            height=50,
                            on_click=self.confirm_lock_system,
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=14,
                    tight=True,
                ),
            ),
        )