import flet as ft
import pandas as pd
import datetime
from Backend.dlb_manager import get_all_customers, get_all_products, get_all_deliveries
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


class ExportView:
    def __init__(self, ui_parent):
        self.ui = ui_parent
        self.current_export_type = None
        self.save_dialog = ft.FilePicker(on_result=self.on_dialog_result)
        self.ui.page.overlay.append(self.save_dialog)

    def get_content(self) -> ft.Control:
        lbl_main_title = ft.Text(
            "EXPORTAR DATOS A EXCEL",
            color="#1D1A1D",
            size=30,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
        )

        lbl_subtitle = ft.Text(
            "Selecciona el módulo que deseas exportar para generar un reporte detallado con métricas clave en formato .xlsx",
            color="#555555",
            size=14,
            text_align=ft.TextAlign.CENTER,
        )

        card_clientes = self._create_export_card(
            title="Clientes",
            description="Directorio completo de clientes con métricas de RIF y sucursales.",
            icon=ft.icons.PEOPLE_ALT_ROUNDED,
            accent_color="#5A7434",
            export_type="Clientes",
        )
        card_inventario = self._create_export_card(
            title="Inventario",
            description="Reporte de stock actual, valoración total y producto estrella.",
            icon=ft.icons.INVENTORY_2_ROUNDED,
            accent_color="#E09F00",
            export_type="Inventario",
        )
        card_pedidos = self._create_export_card(
            title="Pedidos",
            description="Historial detallado con totales de venta y rendimiento de despachos.",
            icon=ft.icons.LOCAL_SHIPPING_ROUNDED,
            accent_color="#5A7434",
            export_type="Pedidos",
        )
        card_vendedores = self._create_export_card(
            title="Reporte Diario Vendedores",
            description="Detalle de ventas y resumen por vendedor de las últimas 24 horas.",
            icon=ft.icons.ASSESSMENT_ROUNDED,
            accent_color="#E09F00",
            export_type="Reporte_Diario_Vendedores",
        )

        top_row = ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=25,
            controls=[card_clientes, card_inventario],
        )

        bottom_row = ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=25,
            controls=[card_pedidos, card_vendedores],
        )

        grid_2x2 = ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=25,
            controls=[top_row, bottom_row],
        )

        return ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            controls=[
                ft.Container(
                    alignment=ft.alignment.top_center,
                    padding=ft.padding.only(top=20, left=20, right=20, bottom=40),
                    content=ft.Column(
                        controls=[
                            lbl_main_title,
                            ft.Container(height=10),
                            lbl_subtitle,
                            ft.Container(height=30),
                            grid_2x2,
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=8,
                    ),
                )
            ],
        )

    def _get_current_user_session(self):
        username = ""
        role = ""

        raw_user = None
        for attr in ["usuario", "username", "nombre_usuario", "usuario_actual", "user", "logged_user", "nombre"]:
            val = getattr(self.ui, attr, None)
            if val:
                raw_user = val
                break

        if isinstance(raw_user, dict):
            username = (
                raw_user.get("nombre_usuario")
                or raw_user.get("nombre")
                or raw_user.get("username")
                or raw_user.get("usuario")
                or ""
            )
            role = raw_user.get("rol") or raw_user.get("role") or raw_user.get("rol_usuario") or ""
        elif hasattr(raw_user, "nombre_usuario"):
            username = getattr(raw_user, "nombre_usuario", "")
            role = getattr(raw_user, "rol", "")
        elif hasattr(raw_user, "nombre"):
            username = getattr(raw_user, "nombre", "")
            role = getattr(raw_user, "rol", "")
        elif isinstance(raw_user, str):
            username = raw_user

        if not role:
            for attr_rol in ["rol_usuario", "rol", "user_role", "role"]:
                r = getattr(self.ui, attr_rol, None)
                if r:
                    role = str(r).strip()
                    break

        return str(role).strip().lower(), str(username).strip()

    def _create_export_card(self, title, description, icon, accent_color, export_type):
        btn_text_color = "#1D1A1D" if accent_color == "#E09F00" else "#ffffff"

        return ft.Container(
            bgcolor="#ffffff",
            border=ft.border.all(3, "#1D1A1D"),
            border_radius=12,
            padding=24,
            width=300,
            height=275,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(icon, size=48, color=accent_color),
                    ft.Text(
                        title,
                        size=18,
                        weight=ft.FontWeight.BOLD,
                        color="#1D1A1D",
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        description,
                        size=13,
                        color="#555555",
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.ElevatedButton(
                        "Exportar .XLSX",
                        icon=ft.icons.DOWNLOAD_ROUNDED,
                        bgcolor=accent_color,
                        color=btn_text_color,
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                        on_click=lambda e, et=export_type: self.trigger_export(et),
                    ),
                ],
            ),
        )

    def trigger_export(self, export_type):
        self.current_export_type = export_type
        fecha_str = datetime.datetime.now().strftime("%Y-%m-%d")
        self.save_dialog.save_file(
            dialog_title=f"Guardar reporte de {export_type.replace('_', ' ')}",
            file_name=f"Reporte_{export_type}_{fecha_str}.xlsx",
            allowed_extensions=["xlsx"],
        )
        self.ui.page.update()

    def on_dialog_result(self, e: ft.FilePickerResultEvent):
        if e.path:
            try:
                ruta_guardado = e.path
                if self.current_export_type == "Clientes":
                    self.export_clients_to_excel(ruta_guardado)
                elif self.current_export_type == "Inventario":
                    self.export_inventory_to_excel(ruta_guardado)
                elif self.current_export_type == "Pedidos":
                    self.export_orders_to_excel(ruta_guardado)
                elif self.current_export_type == "Reporte_Diario_Vendedores":
                    self.export_daily_sellers_to_excel(ruta_guardado)

                nombre_bonito = (self.current_export_type or "Reporte").replace("_", " ")
                self._show_snack_bar(f"¡{nombre_bonito} exportado con éxito y métricas añadidas!", is_error=False)
            except Exception as error:
                self._show_snack_bar(f"Error al exportar: {error}", is_error=True)

    def _aplicar_estilo_excel(self, writer, sheet_name, df_len):
        """Aplica estilos profesionales, cabeceras oscuras y autoajuste de columnas."""
        worksheet = writer.sheets[sheet_name]
        cols = list(worksheet.columns)

        header_fill = PatternFill(start_color="5A7434", end_color="5A7434", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        data_font = Font(name="Calibri", size=11)
        border_thin = Border(
            left=Side(style="thin", color="D9D9D9"),
            right=Side(style="thin", color="D9D9D9"),
            top=Side(style="thin", color="D9D9D9"),
            bottom=Side(style="thin", color="D9D9D9"),
        )

        for col_num in range(1, len(cols) + 1):
            cell = worksheet.cell(row=1, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

        for row in worksheet.iter_rows(min_row=2, max_row=df_len + 1):
            for cell in row:
                cell.font = data_font
                cell.border = border_thin

        for col in cols:
            max_length = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                try:
                    if cell.value is not None:
                        max_length = max(max_length, len(str(cell.value)))
                except Exception:
                    pass
            worksheet.column_dimensions[col_letter].width = max(max_length + 4, 12)

    def export_clients_to_excel(self, path):
        clientes = get_all_customers()
        if not clientes:
            raise ValueError("No hay clientes registrados en la base de datos para exportar.")

        df = pd.DataFrame(clientes)
        df.columns = [str(col).replace("_", " ").title() for col in df.columns]

        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Clientes", index=False)

            total_clientes = len(df)
            resumen_data = {
                "Métrica": ["Total de Clientes Registrados", "Fecha de Generación del Reporte"],
                "Valor": [total_clientes, datetime.datetime.now().strftime("%Y-%m-%d %H:%M")],
            }
            df_resumen = pd.DataFrame(resumen_data)
            df_resumen.to_excel(writer, sheet_name="Resumen", index=False)

            self._aplicar_estilo_excel(writer, "Clientes", len(df))
            self._aplicar_estilo_excel(writer, "Resumen", len(df_resumen))

    def export_inventory_to_excel(self, path):
        inventario = get_all_products()
        if not inventario:
            raise ValueError("No hay productos en el inventario para exportar.")

        df = pd.DataFrame(inventario)
        df.columns = [str(col).replace("_", " ").title() for col in df.columns]

        total_productos = len(df)
        producto_destacado = "N/A"
        valor_inventario = 0

        col_precio = next((c for c in df.columns if "precio" in c.lower() or "costo" in c.lower()), None)
        col_stock = next((c for c in df.columns if "stock" in c.lower() or "cantidad" in c.lower() or "inventario" in c.lower()), None)
        col_nombre = next((c for c in df.columns if "nombre" in c.lower() or "producto" in c.lower()), None)

        if col_stock and col_precio:
            try:
                df["Valor_Total_Item"] = pd.to_numeric(df[col_stock], errors="coerce") * pd.to_numeric(df[col_precio], errors="coerce")
                valor_inventario = df["Valor_Total_Item"].sum()
            except Exception:
                pass

        if col_stock and col_nombre:
            try:
                idx_max = pd.to_numeric(df[col_stock], errors="coerce").idxmax()
                producto_destacado = str(df.loc[idx_max, col_nombre])
            except Exception:
                pass

        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Inventario", index=False)

            resumen_data = {
                "Indicador de Inventario": [
                    "Total de Referencias / Productos",
                    "Producto con Mayor Stock",
                    "Valor Estimado Total del Inventario",
                    "Fecha de Corte",
                ],
                "Valor": [
                    total_productos,
                    producto_destacado,
                    f"$ {valor_inventario:,.2f}" if valor_inventario > 0 else "No calculable",
                    datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                ],
            }
            df_resumen = pd.DataFrame(resumen_data)
            df_resumen.to_excel(writer, sheet_name="Resumen KPIs", index=False)

            self._aplicar_estilo_excel(writer, "Inventario", len(df))
            self._aplicar_estilo_excel(writer, "Resumen KPIs", len(df_resumen))

    def export_orders_to_excel(self, path):
        user_role, username = self._get_current_user_session()

        pedidos = get_all_deliveries(user_role=user_role, username=username)
        if not pedidos:
            raise ValueError("No hay pedidos registrados para exportar.")

        df = pd.DataFrame(pedidos)
        for col in df.select_dtypes(include=["datetime64", "datetimetz"]).columns:
            df[col] = df[col].dt.tz_localize(None)

        df.columns = [str(col).replace("_", " ").title() for col in df.columns]

        total_pedidos = len(df)
        monto_total = 0
        cliente_frecuente = "N/A"

        col_monto = next((c for c in df.columns if "total" in c.lower() or "monto" in c.lower() or "precio" in c.lower()), None)
        col_cliente = next((c for c in df.columns if "negocio" in c.lower() or "cliente" in c.lower()), None)

        if col_monto:
            try:
                monto_total = pd.to_numeric(df[col_monto], errors="coerce").sum()
            except Exception:
                pass

        if col_cliente:
            try:
                cliente_frecuente = df[col_cliente].mode()[0]
            except Exception:
                pass

        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Historial Pedidos", index=False)

            resumen_data = {
                "Métrica Comercial / Logística": [
                    "Total de Órdenes Registradas",
                    "Monto Global Acumulado",
                    "Cliente con Mayor Actividad",
                    "Fecha de Emisión del Reporte",
                ],
                "Valor": [
                    total_pedidos,
                    f"$ {monto_total:,.2f}" if monto_total > 0 else "No disponible",
                    str(cliente_frecuente),
                    datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                ],
            }
            df_resumen = pd.DataFrame(resumen_data)
            df_resumen.to_excel(writer, sheet_name="Resumen Financiero", index=False)

            self._aplicar_estilo_excel(writer, "Historial Pedidos", len(df))
            self._aplicar_estilo_excel(writer, "Resumen Financiero", len(df_resumen))

    def export_daily_sellers_to_excel(self, path):
        user_role, username = self._get_current_user_session()

        pedidos = get_all_deliveries(user_role=user_role, username=username)
        if not pedidos:
            raise ValueError("No hay pedidos registrados para exportar.")

        df = pd.DataFrame(pedidos)
        for col in df.select_dtypes(include=["datetime64", "datetimetz"]).columns:
            df[col] = df[col].dt.tz_localize(None)

        col_fecha = next((c for c in df.columns if any(k in c.lower() for k in ["fecha", "created"])), None)
        if col_fecha:
            fechas_dt = pd.to_datetime(df[col_fecha], errors="coerce")
            ahora = datetime.datetime.now()
            limite_24h = ahora - datetime.timedelta(hours=24)

            tiene_hora = (fechas_dt.dropna().dt.hour != 0).any() or (fechas_dt.dropna().dt.minute != 0).any()
            if tiene_hora:
                df = df[fechas_dt >= limite_24h]
            else:
                df = df[fechas_dt.dt.date >= limite_24h.date()]

        if df.empty:
            raise ValueError("No se encontraron pedidos en las últimas 24 horas.")

        df.columns = [str(col).replace("_", " ").title() for col in df.columns]

        col_vendedor = next((c for c in df.columns if any(k in c.lower() for k in ["vendedor", "usuario"])), "Vendedor")
        col_monto = next((c for c in df.columns if any(k in c.lower() for k in ["total", "monto"])), None)

        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Detalle 24h", index=False)

            if col_vendedor in df.columns and col_monto:
                df[col_monto] = pd.to_numeric(df[col_monto], errors="coerce").fillna(0)
                resumen = df.groupby(col_vendedor).agg(
                    Total_Ventas=(col_monto, "sum"),
                    Cantidad_Pedidos=(col_monto, "count"),
                ).reset_index()

                resumen.to_excel(writer, sheet_name="Resumen Vendedores", index=False)
                self._aplicar_estilo_excel(writer, "Resumen Vendedores", len(resumen))

            self._aplicar_estilo_excel(writer, "Detalle 24h", len(df))

    def _show_snack_bar(self, message, is_error=False):
        snack = ft.SnackBar(
            ft.Text(message, color="#ffffff"),
            bgcolor="#E53935" if is_error else "#5A7434",
        )
        self.ui.page.overlay.append(snack)
        snack.open = True
        self.ui.page.update()