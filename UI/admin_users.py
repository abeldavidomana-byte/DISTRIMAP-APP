import flet as ft
import base64
import os
import pandas as pd
import tempfile
from Backend.dlb_manager import (
    get_users, update_user_role, register_user,
    delete_user, update_user_password, get_all_orders, get_orders_by_user_history

)







def create_avatar(foto_url, nombre, radius=18, bgcolor="#5A7434"):
    avatar_color = "#E09F00" if str(bgcolor).upper() == "#E09F00" else "#5A7434"
    text_color = "#1D1A1D" if avatar_color == "#E09F00" else "#ffffff"
    initial = nombre[0].upper() if (nombre and isinstance(nombre, str) and nombre.strip()) else "U"

    fallback_avatar = ft.CircleAvatar(
        content=ft.Text(initial, color=text_color, weight="bold", size=int(radius * 0.7)),
        bgcolor=avatar_color,
        radius=radius,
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
               
                safe_name = "".join([c for c in nombre if c.isalnum()]) or "user"
                temp_path = os.path.join(temp_dir, f"avatar_cache_{safe_name}.png")

                with open(temp_path, "wb") as f:
                    f.write(img_bytes)

                return ft.Container(
                    width=radius * 2,
                    height=radius * 2,
                    border_radius=radius,
                    border=ft.border.all(2, avatar_color),
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    content=ft.Image(
                        src=temp_path,
                        fit=ft.ImageFit.COVER,
                        width=radius * 2,
                        height=radius * 2,
                    ),
                )

        elif os.path.exists(foto_str) or foto_str.startswith(("http://", "https://")):
            return ft.Container(
                width=radius * 2,
                height=radius * 2,
                border_radius=radius,
                border=ft.border.all(2, avatar_color),
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                content=ft.Image(
                    src=foto_str,
                    fit=ft.ImageFit.COVER,
                    width=radius * 2,
                    height=radius * 2,
                ),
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
        self.max_visible_orders = 10
        self.show_all_orders = False
        self.orders_list_col = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=8)
        self.lbl_orders_count = ft.Text("", color="#555555", size=11)
        self.btn_toggle_orders = ft.TextButton(
            "Ver todos",
            on_click=self._toggle_orders_view,
            style=ft.ButtonStyle(color="#1D1A1D"),
            visible=False,
        )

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
                        "Vendedor": self.nombre,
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
                    "Vendedor / Usuario": self.nombre,
                })

            df = pd.DataFrame(data_pedidos)

            with pd.ExcelWriter(full_path, engine="openpyxl") as writer:
                df.to_excel(writer, sheet_name="Historial Pedidos", index=False)
                worksheet = writer.sheets["Historial Pedidos"]

                from openpyxl.styles import Font, PatternFill, Alignment

                header_fill = PatternFill(start_color="5A7434", end_color="5A7434", fill_type="solid")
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
                        val_str = str(cell.value or "")
                        max_len = max(max_len, len(val_str))


                        if cell.row > 1:
                            if col_header == "Total ($)":
                                cell.number_format = "$#,##0.00"
                                cell.alignment = right_align
                            elif col_header in ["Código Pedido", "Fecha", "Estado", "ETA"]:
                                cell.alignment = center_align
                            else:
                                cell.alignment = left_align

                    col_letter = col[0].column_letter
                    worksheet.column_dimensions[col_letter].width = max(max_len + 4, 14)


            snack = ft.SnackBar(
                content=ft.Text(f"Excel exportado con éxito: {file_name}", color="#ffffff"),
                bgcolor="#5A7434",
            )
            if hasattr(self.page, "open"):
                self.page.open(snack)
            else:
                self.page.snack_bar = snack
                self.page.snack_bar.open = True
            self.page.update()

        except Exception as ex:
            snack = ft.SnackBar(
                ft.Text(f"Error al exportar a Excel: {ex}", color="#ffffff"),
                bgcolor="#E53935",
            )
            self.page.overlay.append(snack)
            snack.open = True
            self.page.update()

    def show(self):
        
        try:
            self.pedidos_usuario = get_orders_by_user_history(self.nombre, self.rol) or []
        except Exception as e:
            print(f"Error al obtener historial: {e}")
            self.pedidos_usuario = []

        self.show_all_orders = False
        self._refresh_orders_list(update_controls=False)

        avatar_bg = "#E09F00" if self.rol.strip().lower() in ["owner", "admin"] else "#5A7434"
        header_avatar = create_avatar(self.foto_url, self.nombre, radius=50, bgcolor=avatar_bg)

        btn_export = ft.IconButton(
            icon=ft.icons.FILE_DOWNLOAD,
            icon_color="#5A7434",
            tooltip="Exportar Historial a Excel",
            on_click=self.export_to_excel,
        )

        es_delivery = self.rol.strip().lower() in ["delivery", "repartidor"]
        titulo_historial = "ENTREGA ASIGNADA" if es_delivery else "HISTORIAL DE PEDIDOS Y CLIENTES"

        dialog = ft.AlertDialog(
            bgcolor="#ffffff",
            shape=ft.RoundedRectangleBorder(radius=8),
            title=ft.Column(
                [
                    header_avatar,
                    ft.Text(
                        self.nombre,
                        color="#1D1A1D",
                        size=20,
                        weight="bold",
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Container(
                        content=ft.Text(
                            f"ROL: {self.rol.upper()}",
                            color="#1D1A1D",
                            size=11,
                            weight="bold",
                        ),
                        padding=ft.padding.symmetric(horizontal=10, vertical=3),
                        bgcolor="#E09F00",
                        border_radius=4,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ),
            content=ft.Container(
                width=450,
                height=390,
                content=ft.Column(
                    [
                        ft.Container(
                            padding=14,
                            bgcolor="#ffffff",
                            border_radius=8,
                            border=ft.border.all(2, "#1D1A1D"),
                            content=ft.Column(
                                [
                                    ft.Row([ft.Text("Cédula:", color="#555555", weight="bold"), ft.Text(str(self.cedula), color="#1D1A1D")]),
                                    ft.Row([ft.Text("Teléfono:", color="#555555", weight="bold"), ft.Text(str(self.telefono), color="#1D1A1D")]),
                                    ft.Row([ft.Text("Dirección:", color="#555555", weight="bold"), ft.Text(str(self.direccion), color="#1D1A1D")]),
                                ],
                                spacing=6,
                            ),
                        ),
                        ft.Divider(color="#1D1A1D", height=12),
                        ft.Row(
                            [
                                ft.Text(titulo_historial, color="#1D1A1D", weight="bold", size=12),
                                self.lbl_orders_count,
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.Container(
                            height=155,
                            content=self.orders_list_col,
                        ),
                        ft.Row(
                            [self.btn_toggle_orders],
                            alignment=ft.MainAxisAlignment.END,
                        ),
                    ],
                    tight=True,
                    spacing=8,
                ),
            ),
            actions=[
                ft.Row(
                    [
                        btn_export,
                        ft.TextButton(
                            "Cerrar",
                            on_click=lambda e: self.close(dialog),
                            style=ft.ButtonStyle(color="#1D1A1D"),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                )
            ],
        )
        self.page.dialog = dialog
        dialog.open = True
        self.page.update()

    def close(self, dialog):
        dialog.open = False
        self.page.update()

    def _build_order_cards(self, orders_slice):
        if not orders_slice:
            return [
                ft.Container(
                    padding=25,
                    alignment=ft.alignment.center,
                    content=ft.Text(
                        "Este usuario aún no tiene pedidos registrados.",
                        color="#555555",
                        italic=True,
                        size=12,
                    ),
                )
            ]

        items = []
        for p in orders_slice:
            items.append(
                ft.Container(
                    padding=10,
                    bgcolor="#ffffff",
                    border=ft.border.all(2, "#1D1A1D"),
                    border_radius=6,
                    content=ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(
                                        f"Pedido: #{p.get('codigo', '---')}",
                                        color="#1D1A1D",
                                        weight="bold",
                                        size=13,
                                    ),
                                    ft.Text(
                                        f"Cliente: {p.get('cliente', '---')}",
                                        color="#555555",
                                        size=12,
                                    ),
                                ],
                                spacing=2,
                            ),
                            ft.Column(
                                [
                                    ft.Text(
                                        f"Fecha: {p.get('fecha', '---')}",
                                        color="#555555",
                                        size=11,
                                    ),
                                    ft.Text(
                                        f"Total: ${float(p.get('total', 0)):.2f}",
                                        color="#5A7434",
                                        weight="bold",
                                        size=13,
                                    ),
                                ],
                                horizontal_alignment=ft.CrossAxisAlignment.END,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                )
            )
        return items

    def _refresh_orders_list(self, update_controls=False):
        total = len(self.pedidos_usuario)
        visible = (
            self.pedidos_usuario
            if self.show_all_orders
            else self.pedidos_usuario[: self.max_visible_orders]
        )

        self.orders_list_col.controls = self._build_order_cards(visible)
        self.lbl_orders_count.value = (
            f"Mostrando {len(visible)} de {total} pedidos" if total > 0 else ""
        )
        self.btn_toggle_orders.visible = total > self.max_visible_orders
        self.btn_toggle_orders.text = (
            "Mostrar 10" if self.show_all_orders else "Ver todos"
        )

        if update_controls:
            try:
                self.orders_list_col.update()
                self.lbl_orders_count.update()
                self.btn_toggle_orders.update()
            except Exception:
                pass

    def _toggle_orders_view(self, e):
        self.show_all_orders = not self.show_all_orders
        self._refresh_orders_list(update_controls=True)
        self.page.update()


class AdminUsersView:
    def __init__(self, ui_manager):
        self.ui = ui_manager
        self.max_visible_rows = 10
        self.show_all_users = False
        self.all_users_cache = []

        self.table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Perfil", color="#1D1A1D", weight="bold")),
                ft.DataColumn(ft.Text("Usuario", color="#1D1A1D", weight="bold")),
                ft.DataColumn(ft.Text("Rol", color="#1D1A1D", weight="bold")),
                ft.DataColumn(ft.Text("Acciones", color="#1D1A1D", weight="bold")),
            ],
            rows=[],
            bgcolor="#ffffff",
            border=ft.border.all(3, "#1D1A1D"),
            border_radius=10,
            column_spacing=18,
            heading_row_height=42,
            data_row_min_height=46,
            data_row_max_height=50,
        )

        self.lbl_table_count = ft.Text("", color="#555555", size=12)
        self.btn_toggle_all = ft.TextButton(
            "Ver todos",
            on_click=self._toggle_show_all,
            style=ft.ButtonStyle(color="#1D1A1D"),
            visible=False,
        )

        self.top_sellers_col = ft.Column(spacing=8)
        self.top_deliveries_col = ft.Column(spacing=8)

        self.load_data()

    def _toggle_show_all(self, e):
        self.show_all_users = not self.show_all_users
        self.btn_toggle_all.text = "Mostrar 10" if self.show_all_users else "Ver todos"
        self._render_table_rows()
        try:
            self.ui.page.update()
        except Exception:
            pass

    def _get_logged_user_info(self):
        current_user_id = getattr(
            self.ui,
            "id_usuario",
            getattr(self.ui, "user_id", getattr(self.ui, "id", None)),
        )
        raw_user = getattr(
            self.ui,
            "usuario",
            getattr(
                self.ui,
                "nombre_usuario",
                getattr(self.ui, "usuario_actual", getattr(self.ui, "user", "")),
            ),
        )

        if isinstance(raw_user, dict):
            logged_user_name = str(raw_user.get("nombre", raw_user.get("username", ""))).strip().lower()
            current_user_id = current_user_id or raw_user.get("id")
        elif hasattr(raw_user, "nombre"):
            logged_user_name = str(getattr(raw_user, "nombre", "")).strip().lower()
            current_user_id = current_user_id or getattr(raw_user, "id", None)
        else:
            logged_user_name = str(raw_user).strip().lower()

        return current_user_id, logged_user_name

    def _build_ranking_rows(self, items: list, badge_color: str, empty_text: str):
        if not items:
            return [ft.Text(empty_text, color="#555555", size=12, italic=True)]

        rows = []
        for idx, (name, total_val, count_val) in enumerate(items[:4], start=1):
            rows.append(
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=10, vertical=8),
                    bgcolor="#ffffff",
                    border=ft.border.all(2, "#1D1A1D"),
                    border_radius=8,
                    content=ft.Row(
                        [
                            ft.Row(
                                [
                                    ft.Container(
                                        width=24,
                                        height=24,
                                        border_radius=12,
                                        bgcolor=badge_color,
                                        alignment=ft.alignment.center,
                                        content=ft.Text(
                                            str(idx),
                                            color="#1D1A1D" if badge_color == "#E09F00" else "#ffffff",
                                            size=12,
                                            weight="bold",
                                        ),
                                    ),
                                    ft.Column(
                                        [
                                            ft.Text(
                                                name,
                                                color="#1D1A1D",
                                                size=13,
                                                weight="bold",
                                                max_lines=1,
                                                overflow=ft.TextOverflow.ELLIPSIS,
                                            ),
                                            ft.Text(
                                                f"{count_val} pedidos",
                                                color="#555555",
                                                size=11,
                                            ),
                                        ],
                                        spacing=1,
                                    ),
                                ],
                                spacing=8,
                            ),
                            ft.Text(
                                f"${total_val:,.2f}",
                                color="#5A7434",
                                size=13,
                                weight="bold",
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                )
            )
        return rows

    def _refresh_performance_cards(self, usuarios: list):
        sellers_stats = {}
        deliveries_stats = {}

        user_roles_map = {}
        for u in usuarios:
            u_name = str(u[1]).strip()
            u_rol = str(u[2]).strip().lower()
            if u_name:
                user_roles_map[u_name.lower()] = u_rol

        try:
            orders = get_all_orders() or []
        except Exception as e:
            print(f"Error cargando pedidos para rankings: {e}")
            orders = []

        for order in orders:
            if not isinstance(order, dict):
                continue

            try:
                total_raw = order.get("total", order.get("monto", order.get("total_usd", 0.0)))
                total_num = float(total_raw or 0.0)
            except (ValueError, TypeError):
                total_num = 0.0

            vendedor = str(
                order.get("vendedor")
                or order.get("usuario")
                or order.get("creado_por")
                or ""
            ).strip()

            delivery = str(
                order.get("delivery")
                or order.get("repartidor")
                or order.get("asignado_a")
                or ""
            ).strip()

            if not delivery and vendedor.lower() in user_roles_map and user_roles_map[vendedor.lower()] in ["delivery", "repartidor"]:
                delivery = vendedor
                vendedor = ""

            if vendedor:
                cur_total, cur_cnt = sellers_stats.get(vendedor, (0.0, 0))
                sellers_stats[vendedor] = (cur_total + total_num, cur_cnt + 1)

            if delivery:
                cur_total, cur_cnt = deliveries_stats.get(delivery, (0.0, 0))
                deliveries_stats[delivery] = (cur_total + total_num, cur_cnt + 1)

        top_sellers = sorted(
            [(k, v[0], v[1]) for k, v in sellers_stats.items()],
            key=lambda x: x[1],
            reverse=True,
        )
        top_deliveries = sorted(
            [(k, v[0], v[1]) for k, v in deliveries_stats.items()],
            key=lambda x: x[1],
            reverse=True,
        )

        self.top_sellers_col.controls = self._build_ranking_rows(
            top_sellers,
            badge_color="#5A7434",
            empty_text="Sin ventas registradas aún.",
        )
        self.top_deliveries_col.controls = self._build_ranking_rows(
            top_deliveries,
            badge_color="#E09F00",
            empty_text="Sin entregas registradas aún.",
        )

        try:
            self.top_sellers_col.update()
            self.top_deliveries_col.update()
        except Exception:
            pass

    def _render_table_rows(self):
        self.table.rows.clear()

        current_user_role = self.ui.rol_usuario.strip().lower()
        _, logged_user_name = self._get_logged_user_info()

        total_users = len(self.all_users_cache)
        visible_users = (
            self.all_users_cache
            if self.show_all_users
            else self.all_users_cache[: self.max_visible_rows]
        )

        self.lbl_table_count.value = f"Mostrando {len(visible_users)} de {total_users} usuarios"
        self.btn_toggle_all.visible = total_users > self.max_visible_rows

        for user in visible_users:
            user_id = user[0]
            nombre = str(user[1]).strip()
            rol = str(user[2]).strip()


            foto_url = user[7] if len(user) > 7 and user[7] else None

            avatar_bg = "#E09F00" if rol.lower() in ["owner", "admin"] else "#5A7434"
            avatar_widget = create_avatar(foto_url, nombre, radius=18, bgcolor=avatar_bg)

            is_self = logged_user_name != "" and nombre.lower() == logged_user_name
            is_target_owner = rol.lower() == "owner" or nombre.lower() == "owner"
            is_target_admin = rol.lower() == "admin" or nombre.lower() == "admin"

            btn_view = ft.IconButton(
                icon=ft.icons.REMOVE_RED_EYE_ROUNDED,
                icon_color="#E09F00",
                icon_size=18,
                tooltip="Ver historial y datos",
                on_click=lambda e, u=user: UserHistoryModal(self.ui.page, u).show(),
            )

            if is_self or is_target_owner or (is_target_admin and current_user_role != "owner"):
                btn_edit = ft.Container(width=32)
                btn_delete = ft.Container(width=32)
            else:
                btn_edit = ft.IconButton(
                    icon=ft.icons.EDIT,
                    icon_color="#5A7434",
                    icon_size=18,
                    tooltip="Modificar rol",
                    on_click=lambda e, u=user: self.open_user_modal(user_data=u),
                )
                btn_delete = ft.IconButton(
                    icon=ft.icons.DELETE,
                    icon_color="#E53935",
                    icon_size=18,
                    tooltip="Eliminar usuario",
                    on_click=lambda e, u_id=user_id: self.confirm_deletion(u_id),
                )

            self.table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(avatar_widget),
                        ft.DataCell(ft.Text(nombre, color="#1D1A1D", weight="bold", size=13)),
                        ft.DataCell(ft.Text(rol, color="#555555", size=12)),
                        ft.DataCell(ft.Row([btn_view, btn_edit, btn_delete], spacing=0)),
                    ]
                )
            )

        try:
            self.table.update()
            self.lbl_table_count.update()
            self.btn_toggle_all.update()
        except Exception:
            pass

    def load_data(self):
        self.all_users_cache = list(get_users() or [])
        self._render_table_rows()
        self._refresh_performance_cards(self.all_users_cache)

    def open_user_modal(self, user_data=None):
        is_editing = user_data is not None


        if is_editing:
            user_id = user_data[0]
            nombre_orig = str(user_data[1]).strip() if len(user_data) > 1 and user_data[1] else ""
            rol_orig = str(user_data[2]).strip() if len(user_data) > 2 and user_data[2] else "vendedor"

            cedula_orig = str(user_data[4]) if len(user_data) > 4 and user_data[4] else ""
            telefono_orig = str(user_data[5]) if len(user_data) > 5 and user_data[5] else ""
            direccion_orig = str(user_data[6]) if len(user_data) > 6 and user_data[6] else ""
            foto_orig = user_data[7] if len(user_data) > 7 else None
        else:
            user_id = None
            nombre_orig = ""
            rol_orig = "vendedor"

            cedula_orig = ""
            telefono_orig = ""
            direccion_orig = ""
            foto_orig = None

        selected_photo_path = [foto_orig]
        preview_bg = "#E09F00" if rol_orig.lower() in ["owner", "admin"] else "#5A7434"

        if is_editing and foto_orig:
            avatar_preview_content = create_avatar(foto_orig, nombre_orig, radius=35, bgcolor=preview_bg)
        else:
            avatar_preview_content = ft.Icon(ft.icons.ADD_A_PHOTO, color="#ffffff", size=24)

        avatar_preview = ft.Container(
            width=70,
            height=70,
            border_radius=35,
            bgcolor=preview_bg,
            border=ft.border.all(2, "#1D1A1D"),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            alignment=ft.alignment.center,
            content=avatar_preview_content,
        )

        lbl_msg = ft.Text("", color="#E53935", size=12)

        def on_file_selected(picker_event: ft.FilePickerResultEvent):
            if picker_event.files and len(picker_event.files) > 0:
                file_path = picker_event.files[0].path
                try:
                    with open(file_path, "rb") as img_file:
                        b64_str = base64.b64encode(img_file.read()).decode("utf-8")
                        selected_photo_path[0] = f"data:image/png;base64,{b64_str}"

                    avatar_preview.content = ft.Image(
                        src=file_path,
                        fit=ft.ImageFit.COVER,
                        width=70,
                        height=70,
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
            content=ft.Column(
                [
                    avatar_preview,
                    ft.Text(
                        "Cambiar Foto" if is_editing else "Seleccionar Foto",
                        color="#1D1A1D",
                        size=11,
                        weight="bold",
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=4,
            ),
        )

        field_style = dict(
            color="#1D1A1D",
            bgcolor="#ffffff",
            border_color="#1D1A1D",
            border_width=2,
            focused_border_color="#5A7434",
            cursor_color="#5A7434",
            hint_style=ft.TextStyle(color="#555555"),
            label_style=ft.TextStyle(color="#1D1A1D"),
            text_size=12,
        )

        txt_name = ft.TextField(
            label="Nombre de Usuario",
            value=nombre_orig,
            height=40,
            content_padding=ft.padding.symmetric(vertical=5, horizontal=12),
            input_filter=ft.InputFilter(regex_string=r"[a-zA-Z\s]"),
            **field_style,
        )

        txt_pass = ft.TextField(
            label="Nueva Contraseña (opcional)",
            hint_text="Dejar en blanco para mantener la contraseña actual",
            value="",
            password=True,
            can_reveal_password=True,
            height=40,
            content_padding=ft.padding.symmetric(vertical=5, horizontal=12),
            **field_style,
        )

        txt_cedula = ft.TextField(
            label="Cédula",
            value=cedula_orig,
            height=40,
            width=210,
            content_padding=ft.padding.symmetric(vertical=5, horizontal=12),
            input_filter=ft.NumbersOnlyInputFilter(),
            **field_style,
        )

        txt_telefono = ft.TextField(
            label="Teléfono",
            value=telefono_orig,
            height=40,
            width=210,
            content_padding=ft.padding.symmetric(vertical=5, horizontal=12),
            input_filter=ft.NumbersOnlyInputFilter(),
            **field_style,
        )

        txt_direccion = ft.TextField(
            label="Dirección",
            value=direccion_orig,
            height=60,
            content_padding=ft.padding.symmetric(vertical=8, horizontal=12),
            multiline=True,
            **field_style,
        )

        current_user_role = self.ui.rol_usuario.strip().lower()
        role_options = [
            ft.dropdown.Option("vendedor"),
            ft.dropdown.Option("delivery"),
            ft.dropdown.Option("inventario"),
            ft.dropdown.Option("admin"),
        ]
        if current_user_role == "owner":
            role_options.insert(0, ft.dropdown.Option("owner"))

        dropdown_roles = ft.Dropdown(
            label="Rol de Usuario",
            label_style=ft.TextStyle(color="#1D1A1D"),
            options=role_options,
            value=rol_orig if rol_orig in [opt.key for opt in role_options] else "vendedor",
            height=42,
            content_padding=ft.padding.symmetric(vertical=5, horizontal=12),
            text_size=12,
            bgcolor="#ffffff",
            color="#1D1A1D",
            border_color="#1D1A1D",
            border_width=2,
        )

        def save_user(ev):
            nombre_val = txt_name.value.strip() if txt_name.value else ""
            pass_val = txt_pass.value.strip() if txt_pass.value else ""
            cedula_val = txt_cedula.value.strip() if txt_cedula.value else ""
            telefono_val = txt_telefono.value.strip() if txt_telefono.value else ""



            if not nombre_val or not cedula_val or (not is_editing and not pass_val):
                lbl_msg.value = "Nombre, Cédula y Contraseña (en nuevos usuarios) son obligatorios."
                dialog.update()
                return

            if not all(c.isalpha() or c.isspace() for c in nombre_val):
                lbl_msg.value = "El nombre solo debe contener letras y espacios."
                dialog.update()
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

            if current_user_role != "owner" and new_role == "admin" and (not is_editing or rol_orig != "admin"):
                current_users = get_users()
                if sum(1 for u in current_users if u[2].strip().lower() == "admin") >= 1:
                    lbl_msg.value = "Límite alcanzado: Ya existe un Administrador."
                    dialog.update()
                    return

            if is_editing:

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

                success, message = register_user(
                    nombre_val,
                    pass_val,
                    new_role,
                    cedula_val,
                    telefono_val,
                    txt_direccion.value.strip() if txt_direccion.value else "",
                    selected_photo_path[0],
                )

            if success:
                dialog.open = False
                self.load_data()
                self.ui.page.update()
            else:
                lbl_msg.value = message
                dialog.update()

        dialog = ft.AlertDialog(
            content_padding=ft.padding.only(left=20, right=20, top=15, bottom=10),
            title=ft.Text(
                "Editar Usuario" if is_editing else "Registrar Nuevo Usuario",
                color="#1D1A1D",
                weight="bold",
            ),
            content=ft.Container(
                width=440,
                height=390,
                content=ft.Column(
                    controls=[
                        ft.Container(content=upload_photo_btn, alignment=ft.alignment.center),
                        txt_name,
                        txt_pass,
                        ft.Row([txt_cedula, txt_telefono], spacing=10),
                        txt_direccion,
                        dropdown_roles,
                        lbl_msg,
                    ],
                    spacing=12,
                    scroll=ft.ScrollMode.AUTO,
                ),
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda e: self.close_dialog(dialog),
                    style=ft.ButtonStyle(color="#1D1A1D"),
                ),
                ft.ElevatedButton(
                    "Guardar" if is_editing else "Registrar",
                    on_click=save_user,
                    bgcolor="#5A7434",
                    color="#ffffff",
                ),
            ],
            bgcolor="#ffffff",
            shape=ft.RoundedRectangleBorder(radius=8),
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
            title=ft.Text("¿Eliminar usuario?", color="#1D1A1D", weight="bold"),
            content=ft.Container(
                width=340,
                content=ft.Text("Esta acción no se puede deshacer.", color="#555555"),
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda e: self.close_dialog(dialog),
                    style=ft.ButtonStyle(color="#1D1A1D"),
                ),
                ft.ElevatedButton(
                    "Eliminar",
                    on_click=delete_confirmed,
                    bgcolor="#E53935",
                    color="#ffffff",
                ),
            ],
            bgcolor="#ffffff",
            shape=ft.RoundedRectangleBorder(radius=8),
        )
        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()

    def close_dialog(self, dialog):
        dialog.open = False
        self.ui.page.update()

    def _create_side_card(self, title: str, icon, accent_color: str, content_col: ft.Column):
        return ft.Container(
            bgcolor="#ffffff",
            border=ft.border.all(3, "#1D1A1D"),
            border_radius=12,
            padding=18,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Icon(icon, color=accent_color, size=24),
                            ft.Text(
                                title,
                                color="#1D1A1D",
                                size=16,
                                weight="bold",
                            ),
                        ],
                        spacing=8,
                    ),
                    ft.Divider(color="#1D1A1D", height=14),
                    content_col,
                ],
                spacing=6,
                tight=True,
            ),
        )

    def get_content(self):
        current_user_role = self.ui.rol_usuario.strip().lower()

        if current_user_role not in ["admin", "owner"]:
            return ft.Container(
                content=ft.Text(
                    "Acceso denegado. Solo para administradores.",
                    color="#E53935",
                    size=20,
                    weight="bold",
                ),
                alignment=ft.alignment.center,
                expand=True,
            )

        card_top_sellers = self._create_side_card(
            title="Top Vendedores",
            icon=ft.icons.LEADERBOARD_ROUNDED,
            accent_color="#5A7434",
            content_col=self.top_sellers_col,
        )

        card_top_deliveries = self._create_side_card(
            title="Top Deliveries",
            icon=ft.icons.LOCAL_SHIPPING_ROUNDED,
            accent_color="#E09F00",
            content_col=self.top_deliveries_col,
        )

        table_scroll_box = ft.Container(
            height=470,
            bgcolor="#ffffff",
            border=ft.border.all(3, "#1D1A1D"),
            border_radius=10,
            padding=4,
            content=ft.Column(
                controls=[self.table],
                scroll=ft.ScrollMode.AUTO,
            ),
        )

        left_table_panel = ft.Column(
            controls=[
                table_scroll_box,
                ft.Row(
                    controls=[
                        self.lbl_table_count,
                        self.btn_toggle_all,
                    ],
                    alignment=ft.MainAxisAlignment.START,
                    spacing=16,
                ),
            ],
            spacing=8,
            expand=3,
        )

        right_cards_panel = ft.Column(
            controls=[
                card_top_sellers,
                card_top_deliveries,
            ],
            spacing=18,
            expand=2,
        )

        return ft.Container(
            expand=True,
            padding=25,
            alignment=ft.alignment.top_left,
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Row(
                                [
                                    ft.Icon(ft.icons.ADMIN_PANEL_SETTINGS, color="#E09F00", size=28),
                                    ft.Text("GESTIÓN DE USUARIOS", size=28, weight="bold", color="#1D1A1D"),
                                ],
                                spacing=10,
                            ),
                            ft.ElevatedButton(
                                "Nuevo Usuario",
                                icon=ft.icons.PERSON_ADD,
                                bgcolor="#5A7434",
                                color="#ffffff",
                                on_click=lambda e: self.open_user_modal(),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(color="#1D1A1D", height=20),
                    ft.Row(
                        controls=[left_table_panel, right_cards_panel],
                        spacing=22,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                ],
                spacing=12,
                scroll=ft.ScrollMode.AUTO,
                expand=True,
            ),
        )

    