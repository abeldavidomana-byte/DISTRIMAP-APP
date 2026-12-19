import flet as ft
from datetime import datetime
from Backend.dlb_manager import get_all_customers, get_all_products, get_all_deliveries

class StartView:
    def __init__(self, ui_parent):
        self.ui = ui_parent
        # Declarar main_container directamente en el __init__
        self.main_container = ft.Container(
            padding=ft.padding.only(top=20, left=30, right=30, bottom=30),
            expand=True,
            alignment=ft.alignment.top_center,
        )

    def get_content(self) -> ft.Control:
        self.reload_data()
        return self.main_container

    def reload_data(self):
        """Vuelve a consultar la base de datos y actualiza los KPI y movimientos."""
        try:
            customers = get_all_customers()
            total_customers = len(customers) if customers else 0
        except Exception:
            total_customers = 0

        try:
            products = get_all_products()
            inventory_alerts = sum(1 for p in products if p.get('cantidad', 0) < 10) if products else 0
        except Exception:
            inventory_alerts = 0

        deliveries_today = 0
        completed_today = 0
        latest_orders = []
        
        try:
            role = getattr(self.ui, "rol_usuario", None)
            user = getattr(self.ui, "usuario", None)
            deliveries = get_all_deliveries(user_role=role, username=user)
            today_str = datetime.now().strftime("%Y-%m-%d")
            
            if deliveries:
                for e in deliveries:
                    date_val = e.get("fecha")
                    if hasattr(date_val, 'strftime'):
                        date_str = date_val.strftime("%Y-%m-%d")
                    else:
                        date_str = str(date_val).split(" ")[0] if date_val else ""
                    
                    if date_str == today_str:
                        deliveries_today += 1
                        status = str(e.get("estado", "")).strip().lower()
                        if status in ["entregado", "recibido", "received"]:
                            completed_today += 1
                
                latest_orders = deliveries[:5]
        except Exception:
            pass

        def create_kpi_card(title, value, subtitle, icon, icon_color):
            return ft.Container(
                bgcolor="#ffffff",
                border_radius=10,
                border=ft.border.all(3, "#1D1A1D"),
                padding=20,
                expand=True,
                content=ft.Column(
                    controls=[
                        ft.Container(
                            content=ft.Text(title, size=13, color="#1A1D1A", weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                            alignment=ft.alignment.center
                        ),
                        ft.Row(
                            controls=[
                                ft.Text(value, size=32, color="#1A1D1A", weight=ft.FontWeight.BOLD),
                                ft.Icon(icon, size=40, color=icon_color)
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN, 
                            vertical_alignment=ft.CrossAxisAlignment.CENTER
                        ),
                        ft.Container(
                            content=ft.Text(subtitle, size=12, color="#1A1D1A", text_align=ft.TextAlign.CENTER),
                            alignment=ft.alignment.center
                        ),
                    ],
                    spacing=5,
                )
            )

        kpi_row = ft.Row(
            controls=[
                create_kpi_card(
                    "ENTREGAS DE HOY", 
                    f"{completed_today} / {deliveries_today}", 
                    "Completadas / Totales", 
                    ft.icons.LOCAL_SHIPPING, 
                    ft.colors.AMBER
                ),
                create_kpi_card(
                    "CLIENTES ACTIVOS", 
                    f"{total_customers}", 
                    "En base de datos", 
                    ft.icons.GROUPS, 
                    ft.colors.AMBER
                ),
                create_kpi_card(
                    "ALERTAS INVENTARIO", 
                    f"{inventory_alerts}", 
                    "Productos con bajo stock", 
                    ft.icons.WARNING, 
                    ft.colors.AMBER
                ),
            ],
            spacing=20
        )

        movements_list = ft.Column(spacing=5)
        
        if latest_orders:
            for order in latest_orders:
                db_status = str(order.get("estado", "")).strip().lower()
                is_received = db_status in ["entregado", "recibido", "received"]
                
                movement_icon = ft.icons.CHECK_CIRCLE if is_received else ft.icons.WATCH_LATER
                movement_color = ft.colors.AMBER if is_received else ft.colors.BLUE_400
                status_text = "Entregado" if is_received else "En Ruta / Pendiente"
                
                movements_list.controls.append(
                    ft.ListTile(
                        leading=ft.Icon(movement_icon, color=movement_color, size=30),
                        title=ft.Text(
                            f"Pedido #{order.get('codigo_pedido', 'N/A')} - Cliente: {order.get('nombre_negocio', 'N/A')}", 
                            color="#1A1D1A",
                            weight=ft.FontWeight.W_500
                        ),
                        subtitle=ft.Text(
                            f"Estado: {status_text}  |  Total: ${order.get('total', 0)}", 
                            color="#1A1D1A",
                        )
                    )
                )
        else:
            movements_list.controls.append(
                ft.Text("No hay entregas recientes registradas.", color="#1A1D1A", italic=True)
            )

        movements_container = ft.Container(
            bgcolor="#ffffff",
            border=ft.border.all(3, "#1A1D1A"),
            border_radius=10,
            padding=20,
            alignment=ft.alignment.center,
            content=ft.Column([
                ft.Text("ÚLTIMOS MOVIMIENTOS", size=16, color="#1A1D1A", weight=ft.FontWeight.BOLD),
                ft.Divider(color=ft.colors.WHITE24, height=20),
                movements_list
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER
            )
        )

        self.main_container.content = ft.Column(
            controls=[
                ft.Text("PANEL DE CONTROL GENERAL", size=28, color="#1A1D1A", weight=ft.FontWeight.BOLD),
                ft.Container(height=15),
                kpi_row,
                ft.Container(height=25),
                movements_container
            ],
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            scroll=ft.ScrollMode.AUTO
        )

        try:
            self.main_container.update()
        except Exception:
            pass