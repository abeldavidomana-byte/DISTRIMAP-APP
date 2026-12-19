import flet as ft
import webbrowser
import os
import re
import json
import sys
import tempfile
import subprocess
import urllib.request
from fpdf import FPDF
from urllib.parse import quote
from Backend.dlb_manager import get_all_deliveries ,  update_order_status , revert_delivered_order , get_order_items_details , assign_delivery_to_order , get_users , get_tasa_bcv_db
from record import RecordView

from datetime import datetime, timedelta

class deliveriesView: 

    def __init__(self, ui_parent):
        self.ui = ui_parent
        self.page = ui_parent
        self.record_view = RecordView(ui_parent, show_title=False)
        self.orders_data = []
        self.filter_current = "Pending"
        self.search_query = ""
        self._busy_actions = set()

    def load_deliveries(self):
        """Carga las entregas usando la sesión extraída correctamente."""
        user_role, username = self._get_current_user_session()
        self.orders_data = get_all_deliveries(user_role=user_role, username=username)

    

    def get_content(self):
        self.list_deliveries = ft.Column(spacing=15, scroll=ft.ScrollMode.AUTO)

        self.btn_pending = ft.ElevatedButton(
            text="Pendientes",
            style=ft.ButtonStyle(color="#1A1D1A", bgcolor="#E09F00"),
            on_click=lambda e: self.change_filter("Pending")
        )

        self.btn_received = ft.ElevatedButton(
            text="Recibidos",
            style=ft.ButtonStyle(color="#1A1D1A", bgcolor="#ffffff"),
            on_click=lambda e: self.change_filter("Received")
        )

        self.search_field = ft.TextField(
            color="#1A1D1A",
            prefix_icon=ft.icons.SEARCH_ROUNDED,
            border_color="#1A1D1A",
            border_width=3,
            bgcolor="#ffffff",
            text_size=13,
            height=40,
            width=220,
            on_change=self.on_search_change,
        )
    

        self.load_deliveries()
        self.refresh_cards()

        return ft.Container(
            alignment=ft.alignment.top_left,
            expand=True,
            padding=20,
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text("GESTIÓN DE ENTREGAS", color="#1D1A1D", size=28, weight=ft.FontWeight.BOLD),
                            ft.Row(
                                controls=[
                                self.search_field,
                                ft.Text("Filtros:", color="#1D1A1D", size=13),
                                self.btn_pending,
                                self.btn_received,
                            ],
                                alignment=ft.MainAxisAlignment.END,
                                spacing=10,
                            )
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(color="#1D1A1D", height=25),
                    ft.Container(
                        content=self.list_deliveries,
                        expand=True,
                    )
                ],
                expand=True,
            )
        )


    def on_search_change(self , e):

        self.search_query = e.control.value.lower().strip()
        self.refresh_cards()

    def change_filter(self, new_filter: str):
        self.filter_current = new_filter
        
        if new_filter == "Pending":
            self.btn_pending.style = ft.ButtonStyle(color="#1A1D1a", bgcolor="#E09F00")
            self.btn_received.style = ft.ButtonStyle(color="#555555", bgcolor="#ffffff")
        else:
            
            self.btn_received.style = ft.ButtonStyle(color="#1A1D1a", bgcolor="#E09F00")  
            self.btn_pending.style = ft.ButtonStyle(color="#555555", bgcolor="#ffffff")
            
        self.btn_pending.update()
        self.btn_received.update()
        self.refresh_cards()

   
    def toggle_status(self, e, current_order):
        order_code = current_order.get("codigo_pedido")
        key = f"{order_code}:status"
        if not self._try_acquire_action(key):
            e.control.value = False
            e.control.update()
            return

        e.control.disabled = True
        e.control.update()
        try:
            nuevo_estado = "Entregado" if e.control.value else "Pendiente"
            if update_order_status(order_code, nuevo_estado):
                self.load_deliveries()
                self.refresh_cards()
                try:
                    self.ui.page.update()
                except Exception:
                    pass
            else:
                e.control.value = False
                e.control.disabled = False
                e.control.update()
        finally:
            self._release_action(key)

    def open_google_maps(self, e, lat, lng, direccion):
        if lat and lng and str(lat).strip() not in ["", "None"]:
            url = f"https://www.google.com/maps?q={lat},{lng}"
        elif direccion and str(direccion).strip().startswith("http"):
            url = str(direccion).strip()

        elif direccion:
            url = f"https://www.google.com/maps/search/?api=1&query={quote(str(direccion))}"
        else:
            return
            
        webbrowser.open(url)

    def is_matching_status(self, db_status):
        """Evalúa si el estado guardado en BD empareja con la pestaña activa."""
        db_status_clean = str(db_status).strip().lower() if db_status else ""
        is_received = db_status_clean in ["entregado", "recibido", "received"]
        
        if self.filter_current in ["Pending", "Pendiente"]:
          
            return not is_received and db_status_clean != "cancelado"
        else:
            return is_received

    

    def refresh_cards(self):
        user_role, _ = self._get_current_user_session()
        current_user_role = user_role.strip().lower()
        self.list_deliveries.controls.clear()
        
        limite_7_dias = datetime.now().date() - timedelta(days=7)
        
        for item in self.orders_data:
            estado_bd = item.get("estado", "Pendiente")
            
            if not self.is_matching_status(estado_bd):
                continue

            is_received = (estado_bd.strip().lower() in ["entregado", "recibido", "received"])

            if is_received:
                fecha_val = item.get("fecha")
                if fecha_val:
                    try:
                        if hasattr(fecha_val, 'date'):
                            fecha_item = fecha_val.date() if hasattr(fecha_val, 'time') else fecha_val
                        else:
                            fecha_item = datetime.strptime(str(fecha_val).split(" ")[0], "%Y-%m-%d").date()
                            
                        if fecha_item < limite_7_dias:
                            continue  
                    except Exception:
                        pass

            if self.search_query:
                busqueda = self.search_query
                cod = str(item.get("codigo_pedido", "")).lower()
                cli = str(item.get("nombre_negocio", "")).lower()
                dir_fis = str(item.get("direccion_fisica", "")).lower()
                dir_fisc = str(item.get("direccion_fiscal", "")).lower()
                
                if busqueda not in cod and busqueda not in cli and busqueda not in dir_fis and busqueda not in dir_fisc:
                    continue

            bg_color = "#ffffff"
            badge_bg = "#ffffff" if is_received else "#ffffff"


            fecha_val = item.get("fecha")
            fecha_str = fecha_val.strftime("%d/%m/%Y") if hasattr(fecha_val, 'strftime') else str(fecha_val or "")
            
            repartidor_actual = item.get("repartidor") or "Por asignar"
            
            if is_received:
                badge_text = f"Entregado - {fecha_str}"
            elif repartidor_actual != "Por asignar" and repartidor_actual != "Sin Asignar":
                badge_text = f"En Ruta - {fecha_str}"
            else:
                badge_text = f"Pendiente - {fecha_str}"

            codigo_pedido = item.get("codigo_pedido", "N/A")
            cliente = item.get("nombre_negocio", "Sin Nombre")
            telefono = item.get("tel_contacto", "N/A")
            raw_direccion = str(item.get("direccion_fisica") or "").strip()

            dir_fisica = str(item.get("direccion_fisica") or "").strip()
            dir_fiscal = str(item.get("direccion_fiscal") or "").strip()

            if dir_fisica.startswith("http"):
                direccion_texto = dir_fiscal if dir_fiscal else "Ubicación por GPS"
            else:
                direccion_texto = dir_fisica if dir_fisica else (dir_fiscal if dir_fiscal else "Sin dirección especificada")

            
            total_pedido = item.get("total", 0.0)



            is_admin_or_owner = current_user_role in ["admin", "owner"]

            if is_admin_or_owner:

                btn_delivery = ft.OutlinedButton(
                    content=ft.Row([
                        ft.Icon(ft.icons.TWO_WHEELER, size=16, color="#5A7434"),
                        ft.Text(f"Delivery: {repartidor_actual}", size=12, color="#1D1A1D", weight=ft.FontWeight.W_500)
                    ], spacing=6),
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=6),
                        side=ft.BorderSide(3, "#1D1A1D"),
                        padding=ft.padding.symmetric(horizontal=10, vertical=6)
                    ),
                    tooltip="Clic para asignar cuenta de delivery y zona",
                    on_click=lambda e, o=item: self.open_assign_delivery_modal(o)
                )

            else:

                btn_delivery = ft.Container(
                    content=ft.Row([
                        ft.Icon(ft.icons.CHECK_CIRCLE, size=16, color="#5A7434"),
                        ft.Text(f"Asignado: {repartidor_actual}", size=12, color="#5A7434", weight=ft.FontWeight.BOLD)
                    ], spacing=6),
                    padding=ft.padding.symmetric(horizontal=10, vertical=6),
                    border_radius=6,
                    bgcolor="#1D1A1D",
                    border=ft.border.all(3, "#1D1A1D")
                )

            card = ft.Container(
                bgcolor=bg_color,
                border_radius=10,
                border=ft.border.all(3, "#1D1A1D"),
                padding=15,
                content=ft.Column([

                    ft.Row([
                        ft.Row([
                            ft.Text(f"Pedido #{codigo_pedido}", weight=ft.FontWeight.BOLD, color="#1D1A1D"),
                            ft.Text(f"| Total: ${total_pedido:.2f}" if isinstance(total_pedido, (int, float)) else f"| Total: ${total_pedido}", weight=ft.FontWeight.BOLD, color="#E09F00", size=13)
                        ]),
                        ft.Container(
                            content=ft.Text(badge_text, color="#5A7434", size=12, weight=ft.FontWeight.BOLD),
                            bgcolor=badge_bg,
                            padding=ft.padding.symmetric(horizontal=10, vertical=5),
                            border_radius=15
                        )
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    
                    ft.Divider(color="#1D1A1D"),
                    
                    ft.Row([
                        ft.Column([
                            ft.Row([
                                ft.Icon(ft.icons.PERSON, size=16, color="#E09F00"), 
                                ft.Text(f"Cliente: {cliente}", color=ft.colors.BLACK87, size=13, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, tooltip=cliente)
                            ]),
                            ft.Row([
                                ft.Icon(ft.icons.PHONE, size=16, color="#E09F00"), 
                                ft.Text(f"Tel: {telefono}", color=ft.colors.BLACK87, size=13)
                            ]),
                        ], expand=1),

                        ft.Row([
                            ft.Icon(ft.icons.LOCATION_ON, size=16, color="#E09F00"),
                            ft.Column([
                                ft.Text("Dirección:", color="#1D1A1D", size=13, weight=ft.FontWeight.BOLD),
                                ft.Text(direccion_texto, color="#1D1A1D", size=12, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, tooltip=direccion_texto)
                            ], spacing=2, expand=True)
                        ], vertical_alignment=ft.CrossAxisAlignment.START, expand=1),

                        ft.Container(
                            expand=1,
                            content=ft.Column([
                                ft.Row([
                                    ft.Icon(ft.icons.INVENTORY_2, size=16, color="#E09F00"),
                                    ft.Text("Productos:", color="#1D1A1D", size=13, weight=ft.FontWeight.BOLD)
                                ]),
                                ft.Text("(Clic para ver lista)", color="#1D1A1D", size=10, italic=True)
                            ], spacing=2),
                            padding=5,
                            border_radius=5,
                            ink=True,
                            on_click=lambda e, code=codigo_pedido, items=item.get("items"): self.show_products_modal(e, code, items)
                        ),
                    ], spacing=30, vertical_alignment=ft.CrossAxisAlignment.START),
                    
                    ft.Divider(color="#1D1A1D"),

                    ft.Row([
                        btn_delivery,
                        ft.Row([
                            ft.ElevatedButton(
                                text="Abrir en Google Maps" if not is_received else "Ver Ruta",
                                icon=ft.icons.MAP,
                                bgcolor="#E09F00",
                                color=ft.colors.WHITE,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=5)),
                                on_click=lambda e, lat=item.get("latitud"), lng=item.get("longitud"), dir_f=raw_direccion: self.open_google_maps(e, lat, lng, dir_f)
                            ),
                            ft.ElevatedButton(
                                text="Exportar",
                                icon=ft.icons.PICTURE_AS_PDF_ROUNDED,
                                bgcolor="#5A7434",
                                color=ft.colors.WHITE,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=5)),
                                tooltip="Exportar / Imprimir comprobante de entrega",
                                on_click=lambda e, order=item: self.handle_export_click(e, order),
                            ),
                            ft.Checkbox(
                                label="Marcar como Recibido",
                                value=False,
                                visible=not is_received,
                                on_change=lambda e, order=item: self.toggle_status(e, order),
                                fill_color="#5A7434",
                                label_style=ft.TextStyle(color="#1D1A1D")
                            ) if not is_received else (
                                ft.ElevatedButton(
                                    text="Revertir Entrega",
                                    icon=ft.icons.SETTINGS_BACKUP_RESTORE_ROUNDED,
                                    bgcolor="#1D1A1D",
                                    color=ft.colors.WHITE,
                                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=5)),
                                    tooltip="Devuelve la mercancía al inventario y pasa a pendiente",
                                    on_click=lambda e, code=codigo_pedido: self.confirm_revert_order(code)
                                ) if current_user_role in ["admin", "owner"] else ft.Text("Entregado (Sellado)", color="#1D1A1D", size=12, italic=True)
                            )
                        ])
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                ])
            )
            self.list_deliveries.controls.append(card)

        try:
            self.list_deliveries.update()
        except Exception:
            pass
    

    def show_products_modal(self, e, order_code, productos_str):
        """Muestra un modal estructurado tipo tabla consultando la BD si productos_str es nulo o 'Sin productos'."""
        items_data = []

        # 1. Si productos_str es 'Sin productos', vacío o nulo, ir directamente a la Base de Datos
        es_texto_defecto = isinstance(productos_str, str) and productos_str.strip().lower() in ["sin productos", "", "none"]

        if not es_texto_defecto:
            # Intentar procesar si vienen datos reales (Lista o JSON)
            if isinstance(productos_str, (list, tuple)):
                items_data = productos_str
            elif isinstance(productos_str, str):
                p_str = productos_str.strip()
                if p_str.startswith("[") or p_str.startswith("{"):
                    try:
                        parsed = json.loads(p_str)
                        items_data = parsed if isinstance(parsed, list) else [parsed]
                    except Exception:
                        items_data = []

        # 2. Si venía "Sin productos" o el parseo devolvió vacío, consultar a la BD por código de pedido
        if not items_data:
            if hasattr(self, "get_order_items_details"):
                items_data = self.get_order_items_details(order_code)
            else:
                # Llama a tu función global de BD (ajusta según tu archivo)
                try:
                    items_data = get_order_items_details(order_code)
                except Exception as err:
                    print(f"[ERROR] No se pudieron obtener ítems para {order_code}: {err}")
                    items_data = []

        # 3. Construir filas de la tabla
        table_rows = []
        for item in items_data:
            if isinstance(item, dict):
                nombre_prod = (
                    item.get("descripcion") 
                    or item.get("producto") 
                    or item.get("nombre") 
                    or "Producto sin nombre"
                )
                total_unidades = int(item.get("cantidad", 1))
                u_por_paq = int(item.get("unidades_por_paquete", 1))
            else:
                nombre_prod = str(item)
                total_unidades = 1
                u_por_paq = 1

            if u_por_paq <= 1:
                match_empaque = re.search(r"[xX](\d+)", nombre_prod)
                u_por_paq = int(match_empaque.group(1)) if match_empaque else 1


            if u_por_paq > 1 and total_unidades >= u_por_paq:
                paquetes = total_unidades // u_por_paq
                sueltas = total_unidades % u_por_paq
                texto_display = f"{paquetes} paq. ({sueltas} unid.)" if sueltas > 0 else f"{paquetes} paq."
            else:
                texto_display = f"{total_unidades} unid."

            table_rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(nombre_prod, color="#1A1D1A", size=13, weight=ft.FontWeight.W_500)),
                        ft.DataCell(
                            ft.Container(
                                content=ft.Text(texto_display, color="#1A1D1A", size=12, weight=ft.FontWeight.BOLD),
                                bgcolor="#5A7434",
                                padding=ft.padding.symmetric(horizontal=10, vertical=4),
                                border_radius=5
                            )
                        ),
                    ]
                )
            )

        tabla_productos = ft.DataTable(
            column_spacing=40,
            columns=[
                ft.DataColumn(ft.Text("Producto", color="#5A7434", weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Cantidad", color="#5A7434", weight=ft.FontWeight.BOLD)),
            ],
            rows=table_rows if table_rows else [
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text("Sin productos registrados", color="#1D1A1D")), 
                    ft.DataCell(ft.Text("-", color="#1D1A1D"))
                ])
            ],
            heading_row_height=38,
            data_row_min_height=36
        )

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Row([
                ft.Icon(ft.icons.INVENTORY_2_ROUNDED, color="#E09F00"),
                ft.Text(f"Inventario y Pedido #{order_code}", color="#1D1A1D", size=16, weight=ft.FontWeight.BOLD)
            ]),
            content=ft.Container(
                width=400,
                content=ft.Column(
                    controls=[
                        
                        ft.Row(
                            controls=[tabla_productos],
                            alignment=ft.MainAxisAlignment.CENTER
                        )
                    ],
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    scroll=ft.ScrollMode.AUTO
                )
            ),
            actions=[
                ft.ElevatedButton("Cerrar", bgcolor="#5A7434", color="#ffffff", on_click=lambda e: self.ui.page.close(dialog))
            ],
            bgcolor="#ffffff"
        )
        
        self.ui.page.open(dialog)


    def confirm_revert_order(self, order_code):
        key = f"{order_code}:revert"
        if not self._try_acquire_action(key):
            return

        def close_revert_dialog(ev=None):
            self._release_action(key)
            if hasattr(self.ui, "page") and self.ui.page.dialog:
                self.ui.page.dialog.open = False
                self.ui.page.update()

        def execute_reversion(ev):
            ev.control.disabled = True
            ev.control.update()
            try:
                success, message = revert_delivered_order(order_code)
                if hasattr(self.ui, "page") and self.ui.page.dialog:
                    self.ui.page.dialog.open = False
                    self.ui.page.update()

                snack = ft.SnackBar(
                    ft.Text(message, color="white"),
                    bgcolor="#4CAF50" if success else "#F44336",
                )
                self.ui.page.overlay.append(snack)
                snack.open = True
                self.ui.page.update()

                if success:
                    self.load_deliveries()
                    self.refresh_cards()
            finally:
                self._release_action(key)

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("¿Revertir Entrega?", color="#1D1A1D"),
            content=ft.Text(
                f"Estás a punto de cambiar el pedido #{order_code} a Pendiente.\nEsta acción no modificará el inventario.",
                color="#1D1A1D",
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=close_revert_dialog,
                    style=ft.ButtonStyle(color="#5A7434"),
                ),
                ft.ElevatedButton(
                    "Sí, Revertir",
                    on_click=execute_reversion,
                    bgcolor="#E09F00",
                    color="white",
                ),
            ],
            bgcolor="#ffffff",
        )
        self.ui.page.dialog = dialog
        dialog.open = True
        self.ui.page.update()

    def close_dialog(self, dialog):
        dialog.open = False
        self.ui.page.update()
    def parse_product_detail(self, prod_str):

        """Procesa el string del producto e identifica: (nombre_prod, texto_display, cant_calc, costo_unitario)"""
        costo_unitario = 0.0
        
        costo_match = re.search(r"[\$@]\s*([\d\.]+)", prod_str)
        if costo_match:
            try:
                costo_unitario = float(costo_match.group(1))
            except ValueError:
                costo_unitario = 0.0
            prod_str = re.sub(r"[\$@]\s*[\d\.]+", "", prod_str).strip()

        parts = prod_str.rsplit(" ", 1)
        if len(parts) == 2:
            last_part = parts[1].strip()
            clean_last = re.sub(r"[()]", "", last_part)
            if clean_last.startswith("x") or clean_last.isdigit():
                nombre_prod = parts[0].strip()
                stock_cant_raw = clean_last.replace("x", "").strip()
            else:
                nombre_prod = prod_str
                stock_cant_raw = "1"
        else:
            nombre_prod = prod_str
            stock_cant_raw = "1"

        try:
            total_unidades = int(stock_cant_raw)
        except ValueError:
            total_unidades = 1

        match_empaque = re.search(r"[xX](\d+)", nombre_prod)
        u_por_paq = int(match_empaque.group(1)) if match_empaque else 1

        if u_por_paq > 1 and total_unidades >= u_por_paq:
            paquetes = total_unidades // u_por_paq
            sueltas = total_unidades % u_por_paq
            cant_calc = paquetes
            texto_display = f"{paquetes} paq. ({sueltas} unid.)" if sueltas > 0 else f"{paquetes} paq."
        else:
            cant_calc = total_unidades
            texto_display = f"{total_unidades} unid."

        return nombre_prod, texto_display, cant_calc, costo_unitario

    def _extract_item_data(self, item, tasa_bcv=None):
        """Extrae datos del ítem aplicando la tasa BCV al costo en USD si precio_bs es 0."""
        if tasa_bcv is None:
            tasa_bcv = get_tasa_bcv_db() or 0.0

        if not isinstance(item, dict):
            nombre, cant_fmt, cant_calc, costo_u = self.parse_product_detail(str(item))
            row_total = costo_u * cant_calc
            precio_bs = costo_u * tasa_bcv if tasa_bcv > 0 else 0.0
            row_total_bs = row_total * tasa_bcv if tasa_bcv > 0 else 0.0
            return nombre, cant_fmt, costo_u, row_total, precio_bs, row_total_bs

        nombre = (
            item.get("descripcion") or 
            item.get("producto") or 
            item.get("nombre") or 
            "Producto"
        )
        unidades_paq = int(item.get("unidades_por_paquete") or item.get("unidades_paquete") or 1)
        cant_total = int(item.get("cantidad") or 1)


        costo_base = float(
            item.get("costo") or 
            item.get("precio_unitario") or 
            item.get("precio") or 

            0.0
        )

        subtotal_item = float(item.get("subtotal") or item.get("total") or 0.0)


        if costo_base == 0.0 and subtotal_item > 0 and cant_total > 0:
            costo_base = subtotal_item / cant_total


        if unidades_paq > 1 and cant_total >= unidades_paq:
            paquetes = cant_total // unidades_paq
            sueltas = cant_total % unidades_paq
            cant_fmt = f"{paquetes} paq. ({sueltas} unid.)" if sueltas > 0 else f"{paquetes} paq."
            costo_unidad_suelta = costo_base / unidades_paq if unidades_paq > 0 else costo_base
            row_total = (costo_base * paquetes) + (costo_unidad_suelta * sueltas)
        else:
            cant_fmt = f"{cant_total} unid."
            row_total = subtotal_item if subtotal_item > 0 else (costo_base * cant_total)

        # Cálculo dinámico en Bs multiplicando costo ($) por la tasa BCV
        precio_bs = float(item.get("precio_bs") or 0.0)
        if precio_bs == 0.0 and tasa_bcv > 0:
            precio_bs = costo_base * tasa_bcv

        row_total_bs = row_total * tasa_bcv if tasa_bcv > 0 else (cant_total * precio_bs)

        return nombre, cant_fmt, costo_base, row_total, precio_bs, row_total_bs

    def _get_clean_order_items(self, order, order_code):
        """Obtiene y parsea la lista de ítems sin importar si viene como lista, string JSON o BD."""
        raw_items = order.get("items")
        items_data = []

        if isinstance(raw_items, (list, tuple)):
            items_data = raw_items
        elif isinstance(raw_items, str) and raw_items.strip():
            try:
                parsed = json.loads(raw_items)
                items_data = parsed if isinstance(parsed, list) else [parsed]
            except Exception:
                items_data = []

        if not items_data:
            try:
                items_data = get_order_items_details(order_code)
            except Exception as err:
                print(f"[ERROR] No se pudieron obtener ítems para {order_code}: {err}")
                items_data = []

        return items_data

    def export_delivery_invoice(self, order):
        """Muestra la vista previa del comprobante procesando correctamente todos los formatos de ítems."""
        order_code = order.get("codigo_pedido", "N/A")
        negocio = order.get("nombre_negocio", "Sin Nombre")
        cliente = order.get("propietario", "Sin Nombre")
        telefono = order.get("tel_contacto", "N/A")
        direccion = order.get("direccion_fiscal") or order.get("direccion_fisica") or "N/A"
        vendedor = order.get("vendedor") or "N/A"
        total_pedido = float(order.get("total", 0.0))

        items = self._get_clean_order_items(order, order_code)
        rows = []
        total_bs_acumulado = 0.0
        tasa_bcv = get_tasa_bcv_db() or 0.0

        if items:

            for item in items:

                nombre, cant_fmt, costo_base, row_total, precio_bs, row_total_bs = self._extract_item_data(item)
                total_bs_acumulado += row_total_bs
                rows.append(
                    ft.DataRow(cells=[
                        ft.DataCell(ft.Text(nombre, color="#1D1A1D", size=12)),
                        ft.DataCell(ft.Text(cant_fmt, color="#5A7434", weight=ft.FontWeight.BOLD, size=12)),
                        # Usa costo_base aquí
                        ft.DataCell(ft.Text(f"${costo_base:.2f}", color="#1D1A1D", size=12)),
                        ft.DataCell(ft.Text(f"${row_total:.2f}", color="#5A7434", weight=ft.FontWeight.BOLD, size=12))
                    ])
                )
        else:
            
            productos_str = order.get("resumen_productos") or ""
            prod_items = [p.strip() for p in str(productos_str).split(",") if p.strip()]
            num_items = len(prod_items)
            
            for p in prod_items:
                nombre, cant_fmt, cant_calc, _ = self.parse_product_detail(p)
                row_total = total_pedido / num_items if num_items > 0 else 0.0
                costo_unitario = row_total / cant_calc if cant_calc > 0 else row_total
                
                if tasa_bcv > 0:
                    total_bs_acumulado += (row_total * tasa_bcv)

                rows.append(
                    ft.DataRow(cells=[
                        ft.DataCell(ft.Text(nombre, color="#1D1A1D", size=12)),
                        ft.DataCell(ft.Text(cant_fmt, color="#5A7434", weight=ft.FontWeight.BOLD, size=12)),
                        # Usa costo_unitario aquí
                        ft.DataCell(ft.Text(f"${costo_unitario:.2f}", color="#1D1A1D", size=12)),
                        ft.DataCell(ft.Text(f"${row_total:.2f}", color="#5A7434", weight=ft.FontWeight.BOLD, size=12))
                    ])
                )

        invoice_content = ft.Column([
            ft.Container(
                content=ft.Column([
                    ft.Text("COMPROBANTE DE DESPACHO", color="#1D1A1D", weight=ft.FontWeight.BOLD, size=15),
                    ft.Text(f"Pedido #{order_code}", color="#1D1A1D", weight=ft.FontWeight.BOLD, size=13),
                    ft.Divider(color="#1D1A1D"),
                    ft.Text(f"Negocio: {negocio}", color="#1D1A1D", size=12),
                    ft.Text(f"Cliente: {cliente}", color="#1D1A1D", size=12),
                    ft.Text(f"Vendedor: {vendedor}", color="#1D1A1D", size=12),
                    ft.Text(f"Teléfono: {telefono}", color="#1D1A1D", size=12),
                    ft.Text(f"Dirección: {direccion}", color="#1D1A1D", size=12),
                    ft.Row([
                        ft.Text(f"Monto Total: ${total_pedido:.2f}", color="#5A7434", weight=ft.FontWeight.BOLD, size=13),
                        ft.Text(f" / {total_bs_acumulado:,.2f} Bs.", color="#E09F00", weight=ft.FontWeight.BOLD, size=13) if total_bs_acumulado > 0 else ft.Container()
                    ]),
                ], spacing=3),
                bgcolor="#ffffff",
                padding=12,
                border_radius=6
            ),
            ft.Text("Detalle de Stock Despachado:", color="#ffffff", weight=ft.FontWeight.BOLD, size=13),

            ft.Row(
                controls=[
                    ft.DataTable(
                        column_spacing=40,
                        columns=[
                            ft.DataColumn(ft.Text("Producto", color="#1D1A1D", weight=ft.FontWeight.BOLD)),
                            ft.DataColumn(ft.Text("Cantidad", color="#1D1A1D", weight=ft.FontWeight.BOLD)),
                            ft.DataColumn(ft.Text("Costo", color="#1D1A1D", weight=ft.FontWeight.BOLD)),
                            ft.DataColumn(ft.Text("Total", color="#1D1A1D", weight=ft.FontWeight.BOLD)),
                        ],
                        rows=rows if rows else [
                            ft.DataRow(cells=[
                                ft.DataCell(ft.Text("Sin detalles", color="#1D1A1D")),
                                ft.DataCell(ft.Text("-")),
                                ft.DataCell(ft.Text("-")),
                                ft.DataCell(ft.Text("-"))
                            ])
                        ],
                        heading_row_height=32,
                        data_row_min_height=28
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER
            )
        ], spacing=10, tight=True)

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Row([
                ft.Icon(ft.icons.RECEIPT_LONG, color="#E09F00"),
                ft.Text(f"Exportar Factura #{order_code}", color="#1D1A1D", size=16, weight=ft.FontWeight.BOLD)
            ]),
            content=ft.Container(width=520, content=invoice_content),
            actions=[
                ft.TextButton("Cerrar", on_click=lambda e: self.ui.page.close(dialog)),
                ft.ElevatedButton(
                    "Abrir / Imprimir PDF", 
                    icon=ft.icons.PICTURE_AS_PDF, 
                    bgcolor="#5A7434", 
                    color="#ffffff",
                    on_click=lambda e: self.trigger_print_invoice(dialog, order)
                )
            ],
            bgcolor="#ffffff"
        )
        self.ui.page.open(dialog)

    def generate_invoice_pdf(self, order) -> str:
        """Crea el archivo PDF optimizado para Hoja Carta (Letter) con 2 copias exactas."""
        code = order.get("codigo_pedido", "N/A")
        negocio = order.get("nombre_negocio", "Sin Nombre")
        cliente = order.get("propietario", "Sin Nombre")
        rif = order.get("cliente_rif", order.get("rif", "N/A"))
        tel = order.get("tel_contacto", "N/A")
        vendedor = order.get("vendedor") or "N/A"
        dir_fis = order.get("direccion_fiscal") or order.get("direccion_fisica") or "N/A"

        total = order.get("total", 0.0)


        try:
            monto_total_num = float(total)
        except (ValueError, TypeError):
            monto_total_num = 0.0

        dias_semana = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        fecha_raw = order.get("fecha")
        
        if isinstance(fecha_raw, (datetime, str)):
            try:
                dt = fecha_raw if isinstance(fecha_raw, datetime) else datetime.strptime(str(fecha_raw).split(" ")[0], "%Y-%m-%d")
                dia_nombre = dias_semana[dt.weekday()]
                fecha_str = f"{dia_nombre}, {dt.strftime('%d/%m/%Y')}"
            except Exception:
                fecha_str = str(fecha_raw)
        else:
            now = datetime.now()
            fecha_str = f"{dias_semana[now.weekday()]}, {now.strftime('%d/%m/%Y')}"

        tasa_bcv = get_tasa_bcv_db() or 0.0
        items = self._get_clean_order_items(order, code)

        pdf = FPDF(orientation='P', unit='mm', format='letter')
        pdf.set_auto_page_break(auto=False) 
        pdf.add_page()

        self.load_unicode_fonts(pdf)

        def draw_receipt_copy(y_start, etiqueta_copia=""):
            pdf.set_y(y_start)
            
            # ENCABEZADO
            pdf.set_font("DejaVu", style="B", size=10)
            pdf.cell(0, 4, text="SANTELMO INDUSTRIA ALIMENTARIA DON VICTORINO", new_x="LMARGIN", new_y="NEXT", align="C")
            
            pdf.set_font("DejaVu", size=8)
            lbl_etiqueta = f"- {etiqueta_copia}" if etiqueta_copia else ""
            pdf.cell(0, 4, text=f"Fecha: {fecha_str} {lbl_etiqueta}", new_x="LMARGIN", new_y="NEXT", align="C")
            
            pdf.ln(4)
            pdf.line(10, pdf.get_y(), 205, pdf.get_y())
            pdf.ln(6)

            # TÍTULO
            pdf.set_font("DejaVu", style="B", size=11)
            pdf.cell(0, 5, text=f"NOTA DE ENTREGA - PEDIDO #{code}", new_x="LMARGIN", new_y="NEXT", align="C")
            pdf.ln(6)

            # DATOS DE CABECERA
            pdf.set_font("DejaVu", size=8)
            pdf.cell(0, 4, text=f"Negocio: {negocio}", new_x="LMARGIN", new_y="NEXT")
            pdf.cell(0, 4, text=f"Cliente: {cliente}", new_x="LMARGIN", new_y="NEXT")
            pdf.cell(0, 4, text=f"RIF: {rif}", new_x="LMARGIN", new_y="NEXT")
            pdf.cell(0, 4, text=f"Teléfono: {tel}", new_x="LMARGIN", new_y="NEXT")
            pdf.cell(0, 4, text=f"Vendedor: {vendedor}", new_x="LMARGIN", new_y="NEXT")
            pdf.cell(0, 4, text=f"Dirección: {str(dir_fis)[:75]}", new_x="LMARGIN", new_y="NEXT")
            
            pdf.set_font("DejaVu", style="B", size=8.5)
            pdf.cell(0, 4, text=f"Monto Total: ${monto_total_num:.2f}", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(6)

            # TABLA DE PRODUCTOS
            pdf.set_font("DejaVu", style="B", size=7.5)
            pdf.cell(45, 4.5, text="Descripción", border=1, align="C")
            pdf.cell(22, 4.5, text="Cantidad", border=1, align="C")
            pdf.cell(23, 4.5, text="$", border=1, align="C")
            pdf.cell(32, 4.5, text="Bs.", border=1, align="C")
            pdf.cell(38, 4.5, text="Total (Bs.)", border=1, align="C")
            pdf.cell(35, 4.5, text="Total ($)", border=1, new_x="LMARGIN", new_y="NEXT", align="C")

            pdf.set_font("DejaVu", size=7)

            if items:
                for item in items:
                    nombre, cant_fmt, costo_ind, row_total, precio_bs, row_total_bs = self._extract_item_data(item, tasa_bcv)
                    pdf.cell(45, 5, text=str(nombre)[:25], border=1)
                    pdf.cell(22, 5, text=cant_fmt, border=1, align="C")
                    pdf.cell(23, 5, text=f"${costo_ind:.2f}", border=1, align="C")
                    pdf.cell(32, 5, text=f"{precio_bs:,.2f} Bs.", border=1, align="C")
                    pdf.cell(38, 5, text=f"{row_total_bs:,.2f} Bs.", border=1, align="C")
                    pdf.cell(35, 5, text=f"${row_total:.2f}", border=1, new_x="LMARGIN", new_y="NEXT", align="C")
            else:
                productos_str = order.get("resumen_productos") or ""
                prod_items = [p.strip() for p in str(productos_str).split(",") if p.strip()]
                for p in prod_items:
                    nombre, cant_fmt, cant_calc, costo_unitario = self.parse_product_detail(p)
                    row_total = costo_unitario * cant_calc
                    precio_bs = costo_unitario * tasa_bcv if tasa_bcv > 0 else 0.0
                    row_total_bs = row_total * tasa_bcv if tasa_bcv > 0 else 0.0
                    pdf.cell(45, 5, text=str(nombre)[:25], border=1)
                    pdf.cell(22, 5, text=cant_fmt, border=1, align="C")
                    pdf.cell(23, 5, text=f"${costo_unitario:.2f}", border=1, align="R")
                    pdf.cell(32, 5, text=f"{precio_bs:,.2f} Bs.", border=1, align="R")
                    pdf.cell(38, 5, text=f"{row_total_bs:,.2f} Bs.", border=1, align="R")
                    pdf.cell(35, 5, text=f"${row_total:.2f}", border=1, new_x="LMARGIN", new_y="NEXT", align="R")

            # FIRMAS
            pdf.ln(20)
            y_pos = pdf.get_y()

            pdf.line(15, y_pos, 90, y_pos)
            pdf.line(120, y_pos, 195, y_pos)

            pdf.set_font("DejaVu", style="B", size=8)
            pdf.set_xy(15, y_pos + 1)
            pdf.cell(75, 4, text="Firma Vendedor / Despachador", align="C")

            pdf.set_xy(120, y_pos + 1)
            pdf.cell(75, 4, text="Firma / Sello del Cliente", align="C")

        # 1. Copia Superior (ORIGINAL)
        draw_receipt_copy(y_start=6, etiqueta_copia="ORIGINAL")

        # Línea de corte
        pdf.set_y(136)
        pdf.set_font("DejaVu", size=7)
        pdf.cell(0, 3, text="- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - CORTAR AQUÍ - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -", new_x="LMARGIN", new_y="NEXT", align="C")

        # 2. Copia Inferior (COPIA)
        draw_receipt_copy(y_start=142, etiqueta_copia="COPIA")

        temp_dir = tempfile.gettempdir()
        pdf_path = os.path.join(temp_dir, f"Factura_{code}.pdf")
        pdf.output(pdf_path)
        return pdf_path
    
    def trigger_print_invoice(self, dialog, order):
        """Cierra el diálogo, genera el PDF y abre el visor del sistema operativo."""
        self.ui.page.close(dialog)
        order_code = order.get("codigo_pedido", "N/A")
        
        try:
            pdf_path = self.generate_invoice_pdf(order)
            
            if os.name == "nt":  # Windows
                os.startfile(pdf_path)
            elif os.name == "posix":  
                subprocess.run(["xdg-open", pdf_path], check=False)
            else:
                webbrowser.open(pdf_path)

            snack = ft.SnackBar(ft.Text(f"PDF de Factura #{order_code} abierto correctamente."), bgcolor="#2E7D32")
        except Exception as err:
            snack = ft.SnackBar(ft.Text(f"Error al exportar PDF: {str(err)}"), bgcolor="#F44336")

        self.ui.page.overlay.append(snack)
        snack.open = True
        self.ui.page.update()

    def open_assign_delivery_modal(self, order):
        """Abre el modal para asignar repartidor y zona al pedido."""

        order_code = order.get("codigo_pedido", "---")
        key = f"{order_code}:assign"
        if not self._try_acquire_action(key):
            return

        all_users = get_users()
        

        delivery_users = []
        for u in all_users:
            if isinstance(u, dict):
                rol_val = str(u.get("rol", "")).strip().lower()
                if rol_val in ["delivery", "repartidor"]:
                    u_id = str(u.get("id", ""))
                    u_name = str(u.get("nombre_usuario") or u.get("nombre") or "")
                    delivery_users.append((u_id, u_name))
            elif isinstance(u, (tuple, list)):

                if len(u) > 2 and str(u[2]).strip().lower() in ["delivery", "repartidor"]:
                    delivery_users.append((str(u[0]), str(u[1])))

        delivery_options = [
            ft.dropdown.Option(key=u_id, text=u_name) for u_id, u_name in delivery_users
        ]

        delivery_dropdown = ft.Dropdown(
            label="Seleccionar Cuenta Delivery",
            hint_text="Elija el usuario repartidor",
            hint_style=ft.TextStyle(color="#1D1A1D"),
            options=delivery_options,
            value=str(order.get("id_repartidor")) if order.get("id_repartidor") else None,
            bgcolor="#ffffff",
            color="#1D1A1D",
            border_color="#1D1A1D",
            border_radius=10,
            border_width=3,
        )

        zone_field = ft.TextField(
            label="Zona de Entrega",
            hint_text="Ej: Barrio Santa Rosa / Zona Norte",
            hint_style=ft.TextStyle(color="#1D1A1D"),
            value=order.get("zona_entrega", ""),
            bgcolor="#ffffff",
            color="#1D1A1D",
            border_color="#1D1A1D",
            border_radius=10,
            border_width=3,
        )

        error_label = ft.Text("", color="#ef5350", size=12)

        def close_assign_dialog(e=None):
            self._release_action(key)
            self.ui.page.close(dialog)

        def save_assignment(e):
            if not delivery_dropdown.value:
                error_label.value = "Debe seleccionar una cuenta de delivery."
                dialog.update()
                return

            btn_assign = e.control
            btn_assign.disabled = True
            btn_assign.update()

            try:
                delivery_id = delivery_dropdown.value
                delivery_name = next((u_name for u_id, u_name in delivery_users if u_id == delivery_id), "")
                zone_value = zone_field.value.strip() if zone_field.value else ""

                success, message = assign_delivery_to_order(order_code, delivery_id, delivery_name, zone_value)

                if success:
                    self._release_action(key)
                    self.ui.page.close(dialog)
                    self.load_deliveries()
                    self.refresh_cards()
                else:
                    error_label.value = message
                    btn_assign.disabled = False
                    btn_assign.update()
                    dialog.update()
            except Exception:
                btn_assign.disabled = False
                btn_assign.update()
                raise

        dialog = ft.AlertDialog(
            bgcolor="#ffffff",
            title=ft.Row([
                ft.Icon(ft.icons.ASSIGNMENT_IND, color="#E09F00"),
                ft.Text(
                    f"Asignar Entrega - Pedido #{order_code}",
                    color="#1D1A1D",
                    size=16,
                    weight="bold",
                ),
            ]),
            content=ft.Container(
                width=400,
                content=ft.Column([
                    ft.Text("Seleccione la cuenta del repartidor y la zona asignada:", color="#1D1A1D", size=12),
                    delivery_dropdown,
                    zone_field,
                    error_label,
                ], spacing=12, tight=True),
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=close_assign_dialog,
                    style=ft.ButtonStyle(color="#5A7434"),
                ),
                ft.ElevatedButton("Asignar", on_click=save_assignment, bgcolor="#5A7434", color="white"),
            ],
        )

        self.ui.page.open(dialog)

    def _get_current_user_session(self):
        """Obtiene el rol y el nombre exacto del usuario activo en la sesión."""
        username = ""
        role = ""

        raw_user = None
        for attr in ["usuario", "username", "nombre_usuario", "usuario_actual", "user", "logged_user", "nombre"]:
            val = getattr(self.ui, attr, None)
            if val:
                raw_user = val
                break

        if isinstance(raw_user, dict):
            username = raw_user.get("nombre_usuario") or raw_user.get("nombre") or raw_user.get("username") or raw_user.get("usuario") or ""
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

    
    def load_unicode_fonts(self, pdf: FPDF) -> None:
        if getattr(sys, "frozen", False):
            base_dir = sys._MEIPASS
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        fonts = {
            "": ("DejaVuSans.ttf", "https://github.com/pyfpdf/fpdf2/raw/master/test/fonts/DejaVuSans.ttf"),
            "B": ("DejaVuSans-Bold.ttf", "https://github.com/pyfpdf/fpdf2/raw/master/test/fonts/DejaVuSans-Bold.ttf"),
        }

        for style, (filename, url) in fonts.items():
            font_path = os.path.join(base_dir, filename)
            if not os.path.exists(font_path):
                try:
                    urllib.request.urlretrieve(url, font_path)
                except Exception as err:
                    print(f"[WARN] No se pudo descargar {filename}: {err}")
                    continue

            if os.path.exists(font_path):
                pdf.add_font("DejaVu", style=style, fname=font_path)

    def _try_acquire_action(self, action_key: str) -> bool:
        if action_key in self._busy_actions:
            return False
        self._busy_actions.add(action_key)
        return True

    def _release_action(self, action_key: str):
        self._busy_actions.discard(action_key)

    def handle_export_click(self, e, order):
        order_code = order.get("codigo_pedido", "N/A")
        key = f"{order_code}:export"
        if not self._try_acquire_action(key):
            return

        btn = e.control
        btn.disabled = True
        btn.update()
        try:
            self.export_delivery_invoice(order)
        finally:
            self._release_action(key)
            try:
                btn.disabled = False
                btn.update()
            except Exception:
                pass