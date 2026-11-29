import flet as ft
import base64
import os
import pandas as pd
import tempfile
from Backend.dlb_manager import (
    get_users, update_user_role, register_user, 
    delete_user, update_user_password, get_all_orders , get_orders_by_user_history
)

#funcion Auxiliar

def create_avatar(foto_url, nombre, radius=18, bgcolor="#47A5F3"):
   
    initial = nombre[0].upper() if (nombre and isinstance(nombre, str) and nombre.strip()) else "U"
    fallback_avatar = ft.CircleAvatar(
        content=ft.Text(initial, color="white", weight="bold", size=int(radius * 0.7)),
        bgcolor=bgcolor,
        radius=radius
    )

    if not foto_url or not isinstance(foto_url, str):
        return fallback_avatar

    foto_str = foto_url.strip()
    if not foto_str or foto_str.lower() in ["none", "null", ""]:
        return fallback_avatar

    try:
        
        if "base64," in foto_str or len(foto_str) > 100:
            clean_b64 = foto_str.split("base64,")[1] if "base64," in foto_str else foto_str
            clean_b64 = clean_b64.replace("\n", "").replace("\r", "").replace(" ", "").strip("'\"")
            clean_b64 += "=" * ((4 - len(clean_b64) % 4) % 4)
            
            if clean_b64:
               
                img_bytes = base64.b64decode(clean_b64)
                
             
                temp_dir = tempfile.gettempdir()
                # Limpiamos el nombre para que sea seguro en la ruta
                safe_name = "".join([c for c in nombre if c.isalnum()]) or "user"
                temp_path = os.path.join(temp_dir, f"avatar_cache_{safe_name}.png")
                
          
                with open(temp_path, "wb") as f:
                    f.write(img_bytes)

           
                return ft.Container(
                    width=radius * 2,
                    height=radius * 2,
                    border_radius=radius,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    content=ft.Image(
                        src=temp_path,
                        fit=ft.ImageFit.COVER,
                        width=radius * 2,
                        height=radius * 2
                    )
                )

      
        elif os.path.exists(foto_str) or foto_str.startswith(("http://", "https://")):
            return ft.Container(
                width=radius * 2,
                height=radius * 2,
                border_radius=radius,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                content=ft.Image(
                    src=foto_str,
                    fit=ft.ImageFit.COVER,
                    width=radius * 2,
                    height=radius * 2
                )
            )
    except Exception as e:
        print(f"Error procesando avatar para {nombre}: {e}")

    
    return fallback_avatar

class UserHistoryModal:
    def __init__(self, page, user_info):
        self.page = page
        self.user_id = user_info[0]
        self.nombre = str(user_info[1]).strip()
        self.rol = str(user_info[2]).strip()
        self.cedula = user_info[4] if len(user_info) > 4 and user_info[4] else "N/A"
        self.telefono = user_info[5] if len(user_info) > 5 and user_info[5] else "N/A"
        self.direccion = user_info[6] if len(user_info) > 6 and user_info[6] else "N/A"
        self.foto_url = user_info[7] if len(user_info) > 7 else None
        self.pedidos_usuario = []

    def export_to_excel(self, e):
        """Exporta el historial del usuario/vendedor a un archivo Excel con formato profesional."""
        try:
           
            base_user_path = os.path.expanduser("~")
            onedrive_desktop = os.path.join(base_user_path, "OneDrive", "Desktop")
            standard_desktop = os.path.join(base_user_path, "Desktop")
            downloads_path = os.path.join(base_user_path, "Downloads")

            if os.path.exists(onedrive_desktop):
                target_dir = onedrive_desktop
            elif os.path.exists(standard_desktop):
                target_dir = standard_desktop
            elif os.path.exists(downloads_path):
                target_dir = downloads_path
            else:
                target_dir = os.path.join(base_user_path, "DistriMap_Exportaciones")
                os.makedirs(target_dir, exist_ok=True)

            file_name = f"Historial_{self.nombre.replace(' ', '_')}.xlsx"
            full_path = os.path.join(target_dir, file_name)

            data_pedidos = []
            if self.pedidos_usuario:

                for p in self.pedidos_usuario:

                    raw_total = p.get("total", 0.0)
                    try:
                        total_num = float(raw_total) if raw_total is not None else 0.0
                    except (ValueError, TypeError):
                        total_num = 0.0

                    data_pedidos.append({
                        "Código Pedido": str(p.get("codigo") or p.get("codigo_pedido") or "---"),
                        "Cliente / Negocio": str(p.get("cliente") or p.get("nombre_negocio") or p.get("cliente_rif") or "---"),
                        "Fecha": str(p.get("fecha") or "---"),
                        "Estado": str(p.get("estado") or p.get("estatus") or "---"),
                        "ETA": str(p.get("eta") or "---"),
                        "Total ($)": total_num,
                        "Referencia": str(p.get("referencia") or p.get("ref") or "---"),
                        "Vendedor": self.nombre
                    })
            else:
                    data_pedidos.append({
                        "Código Pedido": "Sin pedidos",
                        "Cliente / Negocio": "-",
                        "Fecha": "-",
                        "Estado": "-",
                        "ETA": "-",
                        "Total ($)": 0.0,
                        "Referencia": "-",
                        "Vendedor / Usuario": self.nombre
                })

            df = pd.DataFrame(data_pedidos)



            with pd.ExcelWriter(full_path, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name="Historial Pedidos", index=False)
                worksheet = writer.sheets["Historial Pedidos"]

                from openpyxl.styles import Font, PatternFill, Alignment

                header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
                header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
                center_align = Alignment(horizontal="center", vertical="center")
                left_align = Alignment(horizontal="left", vertical="center")
                right_align = Alignment(horizontal="right", vertical="center")

                
                for col_idx in range(1, len(df.columns) + 1):
                    cell = worksheet.cell(row=1, column=col_idx)
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = center_align

                
                for col in worksheet.columns:
                    max_len = 0
                    col_header = str(worksheet.cell(row=1, column=col[0].column).value)

                    for cell in col:
                        val_str = str(cell.value or '')
                        max_len = max(max_len, len(val_str))

                        # Formato por celda (omitir la fila 1 de cabecera)
                        if cell.row > 1:
                            if col_header == "Total ($)":
                                cell.number_format = '$#,##0.00'
                                cell.alignment = right_align
                            elif col_header in ["Código Pedido", "Fecha", "Estado", "ETA"]:
                                cell.alignment = center_align
                            else:
                                cell.alignment = left_align

                    col_letter = col[0].column_letter
                    worksheet.column_dimensions[col_letter].width = max(max_len + 4, 14)

            # Notificación en la interfaz
            snack = ft.SnackBar(
                content=ft.Text(f"Excel exportado con éxito al Escritorio: {file_name}", color="white"),
                bgcolor="#4CAF50"
            )
            if hasattr(self.page, "open"):
                self.page.open(snack)
            else:
                self.page.snack_bar = snack
                self.page.snack_bar.open = True
            self.page.update()

        except Exception as ex:
            snack = ft.SnackBar(
                ft.Text(f"Error al exportar a Excel: {ex}"),
                bgcolor="#F44336"
            )
            self.ui.page.overlay.append(snack)
            snack.open = True
            self.ui.page.update()

    def show(self):
        # 1. Obtener historial directamente filtrado según su rol (vendedor o delivery)
        try:
            self.pedidos_usuario = get_orders_by_user_history(self.nombre, self.rol)
        except Exception as e:
            print(f"Error al obtener historial: {e}")
            self.pedidos_usuario = []

        # 2. Generar ítems del historial
        items_pedidos = []
        if self.pedidos_usuario:
            for p in self.pedidos_usuario:
                items_pedidos.append(
                    ft.Container(
                        padding=10,
                        bgcolor="#1e1e1e",
                        border_radius=6,
                        content=ft.Row([
                            ft.Column([
                                ft.Text(f"Pedido: #{p.get('codigo', '---')}", color="#2196F3", weight="bold", size=13),
                                ft.Text(f"Cliente: {p.get('cliente', '---')}", color="white", size=12),
                            ], spacing=2),
                            ft.Column([
                                ft.Text(f"Fecha: {p.get('fecha', '---')}", color="#b3b3b3", size=11),
                                ft.Text(f"Total: ${float(p.get('total', 0)):.2f}", color="#4CAF50", weight="bold", size=13),
                            ], horizontal_alignment=ft.CrossAxisAlignment.END)
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                    )
                )
        else:
            items_pedidos.append(
                ft.Container(
                    padding=25,
                    alignment=ft.alignment.center,
                    content=ft.Text("Este usuario aún no tiene pedidos registrados.", color="#888888", italic=True, size=12)
                )
            )
        
        header_avatar = create_avatar(self.foto_url, self.nombre, radius=60)

        # Botón de exportación a Excel
        btn_export = ft.IconButton(
            icon=ft.icons.FILE_DOWNLOAD, 
            icon_color="#4CAF50",
            tooltip="Exportar Historial a Excel",
            on_click=self.export_to_excel
        )

        es_delivery = self.rol.strip().lower() in ["delivery", "repartidor"]
        titulo_historial = "ENTREGA ASIGNADA" if es_delivery else "HISTORIAL DE PEDIDOS Y CLIENTES"

        dialog = ft.AlertDialog(
            bgcolor="#2c2c2c",
            title=ft.Column([
                header_avatar,
                ft.Text(self.nombre, color="white", size=20, weight="bold", text_align=ft.TextAlign.CENTER),
                ft.Container(
                    content=ft.Text(f"ROL: {self.rol.upper()}", color="#E7C129", size=11, weight="bold"),
                    padding=ft.padding.symmetric(horizontal=10, vertical=3),
                    bgcolor="#3d3d3d",
                    border_radius=4
                )
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
            content=ft.Container(
                width=460,
                height=390,
                content=ft.Column([
                    ft.Container(
                        padding=14,
                        bgcolor="#1e1e1e",
                        border_radius=8,
                        border=ft.border.all(1, "#3d3d3d"),
                        content=ft.Column([
                            ft.Row([ft.Text("Cédula:", color="#b3b3b3", weight="bold"), ft.Text(str(self.cedula), color="white")]),
                            ft.Row([ft.Text("Teléfono:", color="#b3b3b3", weight="bold"), ft.Text(str(self.telefono), color="white")]),
                            ft.Row([ft.Text("Dirección:", color="#b3b3b3", weight="bold"), ft.Text(str(self.direccion), color="white")]),
                        ], spacing=6)
                    ),
                    ft.Divider(color="#3d3d3d", height=15),
                    ft.Text(titulo_historial, color="#E7C129", weight="bold", size=12),
                    ft.Container(
                        expand=True,
                        content=ft.Column(items_pedidos, scroll=ft.ScrollMode.AUTO, spacing=8)
                    )
                ], expand=True, spacing=10)
            ),
            actions=[
                ft.Row([
                    btn_export,
                    ft.TextButton("Cerrar", on_click=lambda e: self.close(dialog))
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
            ]
        )
        self.page.dialog = dialog
        dialog.open = True
        self.page.update()

    def close(self, dialog):
        dialog.open = False
        self.page.update()

    

class AdminUsersView:
    def __init__(self, ui_manager):
        self.ui = ui_manager
        self.table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Perfil", color="#E7C129", weight="bold")),
                ft.DataColumn(ft.Text("ID", color="#E7C129", weight="bold")),
                ft.DataColumn(ft.Text("Usuario", color="#E7C129", weight="bold")),
                ft.DataColumn(ft.Text("Rol", color="#E7C129", weight="bold")),
                ft.DataColumn(ft.Text("Acciones", color="#E7C129", weight="bold")),
            ],
            rows=[],
            bgcolor="#2c2c2c",
            border_radius=10,
            column_spacing=30,
        )
        self.load_data()

    def _get_logged_user_info(self):

        current_user_id = getattr(self.ui, "id_usuario", getattr(self.ui, "user_id", getattr(self.ui, "id", None)))
        raw_user = getattr(self.ui, "usuario", getattr(self.ui, "nombre_usuario", getattr(self.ui, "usuario_actual", getattr(self.ui, "user", ""))))
        
        if isinstance(raw_user, dict):
            logged_user_name = str(raw_user.get("nombre", raw_user.get("username", ""))).strip().lower()
            current_user_id = current_user_id or raw_user.get("id")
        elif hasattr(raw_user, "nombre"):
            logged_user_name = str(getattr(raw_user, "nombre", "")).strip().lower()
            current_user_id = current_user_id or getattr(raw_user, "id", None)
        else:
            logged_user_name = str(raw_user).strip().lower()

        return current_user_id, logged_user_name
    
    def load_data(self):
        self.table.rows.clear()
        usuarios = get_users()
        current_user_role = self.ui.rol_usuario.strip().lower()
        _, logged_user_name = self._get_logged_user_info()

        for user in usuarios:
            user_id = user[0]
            nombre = str(user[1]).strip()
            rol = str(user[2]).strip()

            
            user_password = str(user[3]) if len(user) > 3 else ""
            foto_url = user[7] if len(user) > 7 and user[7] else None

          
            avatar_bg = "#E7C129" if rol.lower() == "owner" else ("#47A5F3" if rol.lower() == "admin" else "#4CAF50")

            avatar_widget = create_avatar(foto_url, nombre, radius=20, bgcolor=avatar_bg)

            is_self = (logged_user_name != "" and nombre.lower() == logged_user_name)
            is_target_owner = (rol.lower() == "owner" or nombre.lower() == "owner")
            is_target_admin = (rol.lower() == "admin" or nombre.lower() == "admin")

            btn_view = ft.IconButton(
                icon=ft.icons.REMOVE_RED_EYE_ROUNDED,
                icon_color="#4CAF50",
                tooltip="Ver historial y datos",
                on_click=lambda e, u=user: UserHistoryModal(self.ui.page, u).show()
            )

            if is_self or is_target_owner or (is_target_admin and current_user_role != "owner"):
                btn_edit = ft.Container()
                btn_delete = ft.Container()
            else:
                btn_edit = ft.IconButton(
                    icon=ft.icons.EDIT,
                    icon_color="#2196F3",
                    tooltip="Modificar rol",
                    on_click=lambda e, u=user: self.open_user_modal(user_data=u)
                )
                btn_delete = ft.IconButton(
                    icon=ft.icons.DELETE,
                    icon_color="#ef5350",
                    tooltip="Eliminar usuario",
                    on_click=lambda e, u_id=user_id: self.confirm_deletion(u_id)
                )

            self.table.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(avatar_widget),
                    ft.DataCell(ft.Text(str(user_id), color="white")),
                    ft.DataCell(ft.Text(nombre, color="white", weight="bold")),
                    ft.DataCell(ft.Text(rol, color="white")),
                    ft.DataCell(ft.Row([btn_view, btn_edit, btn_delete], spacing=0)),
                ])
            )
        try:
            self.table.update()
        except Exception:
            pass

    def open_user_modal(self, user_data=None):
        is_editing = user_data is not None

        # Si estamos editando, extraemos los datos; si no, dejamos valores por defecto
        if is_editing:
            user_id = user_data[0]
            nombre_orig = str(user_data[1]).strip() if len(user_data) > 1 and user_data[1] else ""
            rol_orig = str(user_data[2]).strip() if len(user_data) > 2 and user_data[2] else "vendedor"
            pass_orig = str(user_data[3]) if len(user_data) > 3 and user_data[3] else ""
            cedula_orig = str(user_data[4]) if len(user_data) > 4 and user_data[4] else ""
            telefono_orig = str(user_data[5]) if len(user_data) > 5 and user_data[5] else ""
            direccion_orig = str(user_data[6]) if len(user_data) > 6 and user_data[6] else ""
            foto_orig = user_data[7] if len(user_data) > 7 else None
        else:
            user_id = None
            nombre_orig = ""
            rol_orig = "vendedor"
            pass_orig = ""
            cedula_orig = ""
            telefono_orig = ""
            direccion_orig = ""
            foto_orig = None

        selected_photo_path = [foto_orig]

        
        if is_editing and foto_orig:
            avatar_preview_content = create_avatar(foto_orig, nombre_orig, radius=35)
        else:
            avatar_preview_content = ft.Icon(ft.icons.ADD_A_PHOTO, color="white", size=24)

        avatar_preview = ft.Container(
            width=70,
            height=70,
            border_radius=35,
            bgcolor="#3d3d3d",
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            alignment=ft.alignment.center,
            content=avatar_preview_content
        )

        def on_file_selected(picker_event: ft.FilePickerResultEvent):
            if picker_event.files and len(picker_event.files) > 0:
                file_path = picker_event.files[0].path
                try:
                    with open(file_path, "rb") as img_file:
                        b64_str = base64.b64encode(img_file.read()).decode('utf-8')
                        selected_photo_path[0] = f"data:image/png;base64,{b64_str}"
                    
                    avatar_preview.content = ft.Image(
                        src=file_path,
                        fit=ft.ImageFit.COVER,
                        width=70,
                        height=70
                    )
                    dialog.update()
                except Exception as ex:
                    lbl_msg.value = f"Error al cargar imagen: {ex}"

                    dialog.update()


        file_picker = ft.FilePicker(on_result=on_file_selected)
        if file_picker not in self.ui.page.overlay:
            self.ui.page.overlay.append(file_picker)
            self.ui.page.update()

        upload_photo_btn = ft.GestureDetector(
            on_tap=lambda _: file_picker.pick_files(allow_multiple=False, file_type=ft.FilePickerFileType.IMAGE),
            content=ft.Column([
                avatar_preview,
                ft.Text("Cambiar Foto" if is_editing else "Seleccionar Foto", color="#47A5F3", size=11, weight="bold")
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4)
        )

        txt_name = ft.TextField(
            label="Nombre de Usuario", 
            value=nombre_orig,
            height=40,                                                  
            content_padding=ft.padding.symmetric(vertical=5, horizontal=12), 
            text_size=12,                                              
            bgcolor="#1e1e1e", 
            color="white", 
            border_color="#2196F3",
            input_filter=ft.InputFilter(regex_string=r"[a-zA-Z\s]")
        )

        txt_pass = ft.TextField(
            label="Nueva Contraseña (opcional)",
            hint_text="Dejar en blanco para mantener la contraseña actual",
            value="",
            password=True, 
            can_reveal_password=True, 
            height=40,
            content_padding=ft.padding.symmetric(vertical=5, horizontal=12),
            text_size=12,
            bgcolor="#1e1e1e", 
            color="white", 
            border_color="#2196F3"
        )

        txt_cedula = ft.TextField(
            label="Cédula", 
            value=cedula_orig,
            height=40,
            content_padding=ft.padding.symmetric(vertical=5, horizontal=12),
            text_size=12,
            expand=True,
            bgcolor="#1e1e1e", 
            color="white", 
            border_color="#2196F3",
            input_filter=ft.NumbersOnlyInputFilter()
        )

        txt_telefono = ft.TextField(
            label="Teléfono", 
            value=telefono_orig,
            height=40,
            content_padding=ft.padding.symmetric(vertical=5, horizontal=12),
            text_size=12,
            expand=True,
            bgcolor="#1e1e1e", 
            color="white", 
            border_color="#2196F3",
            input_filter=ft.NumbersOnlyInputFilter()
        )

        txt_direccion = ft.TextField(
            label="Dirección", 
            value=direccion_orig,
            height=60,
            content_padding=ft.padding.symmetric(vertical=8, horizontal=12),
            text_size=12,
            bgcolor="#1e1e1e", 
            color="white", 
            border_color="#2196F3", 
            multiline=True
            
        )

        current_user_role = self.ui.rol_usuario.strip().lower()
        role_options = [
            ft.dropdown.Option("vendedor"),
            ft.dropdown.Option("delivery"),
            ft.dropdown.Option("inventario"),
            ft.dropdown.Option("admin")
        ]
        if current_user_role == "owner":
            role_options.insert(0, ft.dropdown.Option("owner"))

        dropdown_roles = ft.Dropdown(
            label="Rol de Usuario",
            options=role_options,
            value=rol_orig if rol_orig in [opt.key for opt in role_options] else "vendedor",
            height=40,
            content_padding=ft.padding.symmetric(vertical=5, horizontal=12),
            text_size=12,
            bgcolor="#1e1e1e",
            color="white"
        )
        lbl_msg = ft.Text("", color="#ef5350", size=12)

        def save_user(ev):
            nombre_val = txt_name.value.strip() if txt_name.value else ""
            pass_val = txt_pass.value.strip() if txt_pass.value else ""
            cedula_val = txt_cedula.value.strip() if txt_cedula.value else ""
            telefono_val = txt_telefono.value.strip() if txt_telefono.value else ""
            
            # Validaciones básicas

            if not nombre_val or not cedula_val or (not is_editing and not pass_val):
                lbl_msg.value = "Nombre, Cédula y Contraseña (en nuevos usuarios) son obligatorios."
                dialog.update()
                return

            if not nombre_val or not all(c.isalpha() or c.isspace() for c in nombre_val):
                self._show_error("El nombre solo debe contener letras y espacios.")
                return

            if not cedula_val.isdigit():
                lbl_msg.value = "La cédula debe contener únicamente números."
                dialog.update()
                return

            if telefono_val:
                tel_clean = telefono_val.replace("+", "").replace(" ", "")
                if not tel_clean.isdigit():
                    lbl_msg.value = "El teléfono solo puede contener números."
                    dialog.update()
                    return
            
            new_role = dropdown_roles.value
            
            # Control de límite de Administradores
            if current_user_role != "owner" and new_role == "admin" and (not is_editing or rol_orig != "admin"):
                current_users = get_users()
                if sum(1 for u in current_users if u[2].strip().lower() == "admin") >= 1:
                    lbl_msg.value = "Límite alcanzado: Ya existe un Administrador."
                    dialog.update()
                    return

            if is_editing:
                # MODO EDICIÓN
                update_user_role(user_id, new_role)
                if pass_val and not pass_val.startswith("pbkdf2_sha256$"):
                    try:
                        update_user_password(user_id, pass_val)
                    except Exception as ex:
                        lbl_msg.value = f"Error al actualizar contraseña: {ex}"
                        dialog.update()
                        return
                success, message = True, "Actualizado correctamente"
            else:
                # MODO CREACIÓN
                success, message = register_user(
                    nombre_val,
                    pass_val,
                    new_role,
                    cedula_val,
                    telefono_val,
                    txt_direccion.value.strip() if txt_direccion.value else "",
                    selected_photo_path[0]
                )

            if success:
                dialog.open = False
                self.load_data()
                self.ui.page.update()
            else:
                lbl_msg.value = message
                dialog.update()

        dialog = ft.AlertDialog(
            content_padding=ft.padding.only(left=25, right=0, top=15, bottom=10),
            title=ft.Text("Editar Usuario" if is_editing else "Registrar Nuevo Usuario", color="white", weight="bold"),
            content=ft.Container(
                width=500,
                height=420,
                content=ft.Column(
                    controls=[
                        ft.Container(
                            padding=ft.padding.only(right=20),  
                            content=ft.Column(
                                controls=[
                                    ft.Container(content=upload_photo_btn, alignment=ft.alignment.center),
                                    txt_name,
                                    txt_pass,
                                    txt_cedula,
                                    txt_telefono,
                                    txt_direccion,
                                    dropdown_roles,
                                    lbl_msg
                                ],
                                spacing=12,
                                horizontal_alignment=ft.CrossAxisAlignment.STRETCH 
                            )
                        )
                    ],
                    tight=True,
                    scroll=ft.ScrollMode.AUTO
                )
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.close_dialog(dialog)),
                ft.ElevatedButton("Guardar" if is_editing else "Registrar", on_click=save_user, bgcolor="#47A5F3", color="white")
            ],
            bgcolor="#2c2c2c"
        )

        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()



    def confirm_deletion(self, user_id):

        logged_user_id, _ = self._get_logged_user_info()
        if logged_user_id is not None and str(user_id) == str(logged_user_id):
            return

        def delete_confirmed(e):
            delete_user(user_id)
            self.load_data()
            dialog.open = False
            self.ui.page.update()

        dialog = ft.AlertDialog(
            title=ft.Text("¿Eliminar usuario?", color="white"),
            content=ft.Text("Esta acción no se puede deshacer.", color="#b3b3b3"),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.close_dialog(dialog)),
                ft.ElevatedButton("Eliminar", on_click=delete_confirmed, bgcolor="#ef5350", color="white")
            ],
            bgcolor="#2c2c2c"
        )
        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()

    def close_dialog(self, dialog):
        dialog.open = False
        self.ui.page.update()

    def get_content(self):
        current_user_role = self.ui.rol_usuario.strip().lower()

        if current_user_role not in ["admin", "owner"]:
            return ft.Container(
                content=ft.Text("Acceso denegado. Solo para administradores.", color="#ef5350", size=20, weight="bold"),
                alignment=ft.alignment.center,
                expand=True
            )

        return ft.Container(
            expand=True,
            padding=30,
            alignment=ft.alignment.top_center,
            content=ft.Container(
                width=900,
                padding=25,
                bgcolor="#2c2c2c",
                border_radius=12,
                border=ft.border.all(1, "#3d3d3d"),
                content=ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Row([
                                    ft.Icon(ft.icons.ADMIN_PANEL_SETTINGS, color="#FCFCFC", size=26),
                                    ft.Text("GESTIÓN DE USUARIOS", size=32, weight="bold", color="white"),
                                ], spacing=10),
                                ft.ElevatedButton(
                                    "Nuevo Usuario",
                                    icon=ft.icons.PERSON_ADD,
                                    bgcolor="#47A5F3",
                                    color="white",
                                    on_click=lambda e: self.open_user_modal()
                                )
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                        ),
                        ft.Divider(color="#3d3d3d", height=20),
                        ft.Container(
                            content=self.table,
                            alignment=ft.alignment.center,
                            expand=True
                        )
                    ],
                    spacing=15,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER
                )
            )
        )

    