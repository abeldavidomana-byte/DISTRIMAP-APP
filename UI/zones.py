import flet as ft
import html
import json
import os
import tempfile
from Backend.dlb_manager import (
    ensure_zones_tables,
    get_sellers_usernames,
    get_all_zones_with_sellers,
    get_zones_for_seller,
    create_zone_with_sellers,
    update_zone_points,
    update_zone_with_sellers,
    delete_zone
)


ESTADOS_VZLA = [
    "Táchira",
    "Mérida",
    "Trujillo",
    "Barinas",
    "Zulia",
    "Lara",
    "Carabobo",
    "Aragua",
    "Distrito Capital",
    "Miranda",
    "Anzoátegui",
    "Bolívar",
    "Portuguesa",
    "Apure",
    "Cojedes",
    "Delta Amacuro",
    "Falcón",
    "Guárico",
    "Monagas",
    "Nueva Esparta",
    "Sucre",
    "Vargas",
    "Amazonas",
]


class ZonesView:

    def __init__(self, ui_parent):
        self.ui = ui_parent
        self.saved_zones = []
        self.available_sellers = []
        self.zone_points = []
        self._temp_map_files = []
        self._seller_checkboxes = {}
        self._seller_cards = []
        self.editing_zone_id = None

        self.dd_state = ft.Dropdown(
            label="Estado",
            label_style=ft.TextStyle(color="#1D1A1D"),
            options=[ft.dropdown.Option(s) for s in ESTADOS_VZLA],
            value="Táchira",
            bgcolor="#ffffff",
            color="#1D1A1D",
            text_style=ft.TextStyle(color="#1D1A1D"),
            border_color="#1D1D1D",
            border_width=2,
            border_radius=10,
        )

        self.txt_zone_name = ft.TextField(
            label="Nombre de la Zona",
            label_style=ft.TextStyle(color="#1D1A1D"),
            hint_text="Ingrese el nombre de la zona",
            hint_style=ft.TextStyle(color="#1A1D1A"),
            bgcolor="#ffffff",
            color="#1D1A1D",
            text_style=ft.TextStyle(color="#1D1A1D"),
            border_color="#1D1D1D",
            border_width=2,
            border_radius=10,
        )

        self.txt_limit_start = ft.TextField(
            label="Inicio",
            label_style=ft.TextStyle(color="#1D1A1D"),
            hint_text="Ej. Redoma El Educador",
            hint_style=ft.TextStyle(color="#1A1D1A"),
            bgcolor="#ffffff",
            color="#1D1A1D",
            text_style=ft.TextStyle(color="#1D1A1D"),
            border_color="#1D1D1D",
            border_width=2,
            border_radius=10,
            expand=True,
        )

        self.txt_limit_end = ft.TextField(
            label="Límite",
            label_style=ft.TextStyle(color="#1D1A1D"),
            hint_text="Ej. Entrada",
            hint_style=ft.TextStyle(color="#1A1D1A"),
            bgcolor="#ffffff",
            color="#1D1A1D",
            text_style=ft.TextStyle(color="#1D1A1D"),
            border_color="#1D1D1D",
            border_width=2,
            border_radius=10,
            expand=True,
        )

        self.txt_route = ft.TextField(
            label="Nombre de la Ruta",
            label_style=ft.TextStyle(color="#1D1A1D"),
            hint_text="Escribe el Nombre de la Ruta",
            hint_style=ft.TextStyle(color="#1A1D1A"),
            bgcolor="#ffffff",
            color="#1D1A1D",
            text_style=ft.TextStyle(color="#1D1A1D"),
            border_color="#1D1D1D",
            border_width=2,
            border_radius=10,
            multiline=True,
            min_lines=1,
            max_lines=2,
        )

        self.txt_point_label = ft.TextField(
            label="Punto",
            label_style=ft.TextStyle(color="#1D1A1D"),
            hint_text="Punto 1",
            hint_style=ft.TextStyle(color="#1A1D1A"),
            bgcolor="#ffffff",
            color="#1D1A1D",
            text_style=ft.TextStyle(color="#1D1A1D"),
            border_color="#1D1D1D",
            border_width=2,
            border_radius=10,
            read_only=True,
            width=120,
        )

        self.txt_point_coords = ft.TextField(
            label="Coordenadas",
            label_style=ft.TextStyle(color="#1D1A1D"),
            hint_text="7.7669, -72.2250",
            hint_style=ft.TextStyle(color="#1A1D1A"),
            bgcolor="#ffffff",
            color="#1D1A1D",
            text_style=ft.TextStyle(color="#1D1A1D"),
            border_color="#1D1D1D",
            border_width=2,
            border_radius=10,
            expand=True,
        )

        self.txt_point_coords.on_submit = self._add_zone_point
        self.points_list_col = ft.Column(spacing=4)
        self._refresh_points_ui()

        self.lbl_selected_sellers = ft.Text(
            "0 asignados",
            size=12,
            color="#5A7434",
            weight=ft.FontWeight.BOLD,
        )
        self.selected_chips_row = ft.Row(wrap=True, spacing=6, visible=False)
        self._sellers_grid = ft.ResponsiveRow(spacing=8, run_spacing=8)
        self.txt_seller_search = ft.TextField(
            hint_text="Buscar vendedor...",
            hint_style=ft.TextStyle(color="#1A1D1A"),
            prefix_icon=ft.icons.SEARCH_ROUNDED,
            bgcolor="#ffffff",
            color="#1D1A1D",
            text_style=ft.TextStyle(color="#1D1A1D"),
            border_color="#1D1D1D",
            border_width=2,
            border_radius=10,
            height=38,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=0),
            on_change=self._render_sellers_grid,
        )

        self.sellers_column = ft.Column(spacing=4)
        self.set_sellers(self.available_sellers)

        self.lbl_mode = ft.Text(
            "Nueva zona",
            size=13,
            weight=ft.FontWeight.BOLD,
            color="#E09F00",
            visible=False,
        )
        self.btn_cancel_edit = self._icon_box(
            ft.icons.CLOSE_ROUNDED,
            "Cancelar edición",
            self._cancel_edit_mode,
            accent="#C62828",
            bg="#ffffff",
        )
        self.btn_cancel_edit.visible = False
        self.lbl_status = ft.Text("", size=12, color="#5A7434")
        self.refresh_from_db()

    def _notify(self, message: str, color: str = "#5A7434"):
        self.lbl_status.value = message
        self.lbl_status.color = color
        page = getattr(self.ui, "page", None)
        if page:
            if self.lbl_status.page:
                self.lbl_status.update()
            snack = ft.SnackBar(content=ft.Text(message, color="#F5F3EE"), bgcolor=color)
            if hasattr(page, "open"):
                page.open(snack)
            else:
                page.snack_bar = snack
                snack.open = True
                page.update()

    def _refresh_selected_sellers_ui(self):
        selected = [
            name
            for name, cb in getattr(self, "_seller_checkboxes", {}).items()
            if cb.value
        ]
        if hasattr(self, "lbl_selected_sellers"):
            self.lbl_selected_sellers.value = f"{len(selected)} asignados"
            if self.lbl_selected_sellers.page:
                self.lbl_selected_sellers.update()
        if hasattr(self, "selected_chips_row"):
            self.selected_chips_row.controls = [
                ft.Container(
                    bgcolor="#FFF6D6",
                    border=ft.border.all(1, "#E09F00"),
                    border_radius=12,
                    padding=ft.padding.symmetric(horizontal=8, vertical=2),
                    content=ft.Text(
                        name, size=11, color="#1D1A1D", weight=ft.FontWeight.W_500
                    ),
                )
                for name in selected
            ]
            self.selected_chips_row.visible = bool(selected)
            if self.selected_chips_row.page:
                self.selected_chips_row.update()

    def _render_sellers_grid(self, e=None):
        if not hasattr(self, "_sellers_grid"):
            return
        q = (
            (self.txt_seller_search.value or "").strip().lower()
            if hasattr(self, "txt_seller_search")
            else ""
        )
        cards = [
            card
            for name, card in getattr(self, "_seller_cards", [])
            if not q or q in name.lower()
        ]
        if not cards:
            empty_msg = "No hay coincidencias." if q else "Sin vendedores cargados aún."
            self._sellers_grid.controls = [
                ft.Text(
                    empty_msg,
                    size=12,
                    color="#5A7434",
                    italic=True,
                    col={"xs": 12},
                )
            ]
        else:
            self._sellers_grid.controls = cards
        if self._sellers_grid.page:
            self._sellers_grid.update()
        self._refresh_selected_sellers_ui()

    def _build_seller_card(self, name: str, checkbox: ft.Checkbox):
        card_holder = {}

        def sync_style():
            checked = bool(checkbox.value)
            card = card_holder.get("card")
            if card:
                card.bgcolor = "#FFF6D6" if checked else "#ffffff"
                card.border = ft.border.all(
                    2 if checked else 1.2,
                    "#E09F00" if checked else "#1D1D1D",
                )
                if card.page:
                    card.update()
            self._refresh_selected_sellers_ui()

        def on_toggle(ev=None):
            if ev is not None and ev.control is not checkbox:
                checkbox.value = not bool(checkbox.value)
            sync_style()

        checkbox.on_change = on_toggle
        initials = "".join(p[0].upper() for p in name.split()[:2]) or "?"
        checked = bool(checkbox.value)

        card = ft.Container(
            col={"xs": 12, "sm": 6, "md": 4},
            bgcolor="#FFF6D6" if checked else "#ffffff",
            border=ft.border.all(2 if checked else 1.2, "#E09F00" if checked else "#1D1D1D"),
            border_radius=10,
            padding=ft.padding.symmetric(horizontal=10, vertical=6),
            on_click=on_toggle,
            content=ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        width=28,
                        height=28,
                        border_radius=14,
                        bgcolor="#E09F00",
                        border=ft.border.all(1.2, "#1D1D1D"),
                        alignment=ft.alignment.center,
                        content=ft.Text(
                            initials,
                            color="#1D1A1D",
                            size=11,
                            weight=ft.FontWeight.BOLD,
                        ),
                    ),
                    ft.Text(
                        name,
                        color="#1D1A1D",
                        size=12,
                        weight=ft.FontWeight.W_500,
                        expand=True,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    checkbox,
                ],
            ),
        )
        card_holder["card"] = card
        return card

    def set_sellers(self, sellers: list[str], selected: list[str] | None = None):
        selected_lower = {(s or "").strip().lower() for s in (selected or []) if (s or "").strip()}
        self.available_sellers = list(sellers or [])
        self._seller_checkboxes = {}
        self._seller_cards = []
        for name in self.available_sellers:
            is_checked = name.strip().lower() in selected_lower
            cb = ft.Checkbox(
                value=is_checked,
                fill_color="#E09F00",
                check_color="#1D1A1D",
            )
            cb.data = name
            self._seller_checkboxes[name] = cb
            self._seller_cards.append((name, self._build_seller_card(name, cb)))
        self.sellers_column.controls = [
            ft.Checkbox(
                label=name,
                value=name.strip().lower() in selected_lower,
                fill_color="#E09F00",
                check_color="#1D1A1D",
                label_style=ft.TextStyle(color="#1D1A1D", size=13),
            )
            for name in self.available_sellers
        ]
        self._render_sellers_grid()

    def _reset_form_state(self):
        self.editing_zone_id = None
        self.lbl_mode.value = "Nueva zona"
        self.lbl_mode.visible = False
        self.btn_cancel_edit.visible = False

        self.dd_state.value = "Táchira"
        self.txt_zone_name.value = ""
        self.txt_limit_start.value = ""
        self.txt_limit_end.value = ""
        self.txt_route.value = ""
        self.txt_point_coords.value = ""
        self.zone_points.clear()
        self._sync_next_point_label()
        self._refresh_points_ui()

        for cb in getattr(self, "_seller_checkboxes", {}).values():
            cb.value = False

        if hasattr(self, "txt_seller_search"):
            self.txt_seller_search.value = ""
        self.set_sellers(self.available_sellers, selected=[])

        for ctrl in (
            getattr(self, "_sellers_grid", None),
            getattr(self, "selected_chips_row", None),
            getattr(self, "lbl_selected_sellers", None),
            getattr(self, "points_list_col", None),
        ):
            if ctrl is not None and getattr(ctrl, "page", None) is not None:
                ctrl.update()

    def _cancel_edit_mode(self, e=None):
        self._reset_form_state()
        self._notify("Edición cancelada.", "#5A7434")
        if getattr(self.ui, "page", None):
            self.ui.page.update()

    def load_zone_into_form(self, zone_data: dict, on_open_form=None):
        self.editing_zone_id = zone_data.get("id")
        estado = (zone_data.get("estado") or "Táchira").strip()
        self.dd_state.value = estado if estado in ESTADOS_VZLA else "Táchira"
        self.txt_zone_name.value = (zone_data.get("nombre") or "").strip()
        self.txt_limit_start.value = (zone_data.get("limite_inicio") or "").strip()
        self.txt_limit_end.value = (zone_data.get("limite_fin") or "").strip()
        self.txt_route.value = (zone_data.get("ruta") or "").strip()
        self.txt_point_coords.value = ""

        self.zone_points = [
            {
                "label": (p.get("label") or f"Punto {i + 1}").strip(),
                "coords": (p.get("coords") or "").strip(),
            }
            for i, p in enumerate(zone_data.get("puntos") or [])
            if (p.get("coords") or "").strip()
        ]
        self._sync_next_point_label()
        self._refresh_points_ui()

        if hasattr(self, "txt_seller_search"):
            self.txt_seller_search.value = ""
        self.set_sellers(self.available_sellers, selected=zone_data.get("vendedores") or [])

        self.lbl_mode.value = f"Editando: {self.txt_zone_name.value or 'Zona'}"
        self.lbl_mode.visible = True
        self.btn_cancel_edit.visible = True
        self.lbl_status.value = ""

        if callable(on_open_form):
            on_open_form()
        elif getattr(self.ui, "page", None):
            self.ui.page.update()

    def _show_dialog(self, dlg: ft.AlertDialog):
        page = self.ui.page
        if hasattr(page, "open"):
            page.open(dlg)
        else:
            page.dialog = dlg
            dlg.open = True
            page.update()

    def _close_dialog(self, dlg: ft.AlertDialog):
        page = self.ui.page
        if hasattr(page, "close"):
            page.close(dlg)
        else:
            dlg.open = False
            page.update()

    def _icon_box(
        self,
        icon,
        tooltip,
        on_click,
        *,
        accent="#E09F00",
        bg="#ffffff",
        border_color="#1D1D1D",
        size=42,
    ):
        return ft.Container(
            height=size,
            width=size,
            bgcolor=bg,
            border=ft.border.all(2, border_color),
            border_radius=10,
            alignment=ft.alignment.center,
            content=ft.IconButton(
                icon=icon,
                icon_color=accent,
                icon_size=20,
                tooltip=tooltip,
                style=ft.ButtonStyle(padding=0),
                on_click=on_click,
            ),
        )

    def open_zones_entry_modal(self, on_open_form=None):
        role = (
            getattr(self.ui, "user_role", None)
            or getattr(self.ui, "rol_usuario", "")
            or ""
        ).strip().lower()
        username = (
            getattr(self.ui, "username", None)
            or getattr(self.ui, "usuario", "")
            or ""
        ).strip()

        if role == "vendedor":
            self._open_seller_zones_modal(username)
            return

        dlg_holder = {}

        def go_new(ev):
            self._close_dialog(dlg_holder["dlg"])
            self._reset_form_state()
            if callable(on_open_form):
                on_open_form()

        def go_list(ev):
            self._close_dialog(dlg_holder["dlg"])
            self._open_zones_list_modal(ev, on_open_form=on_open_form)

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#F4F6F5",
            shape=ft.RoundedRectangleBorder(radius=12),
            title=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(width=36),
                    ft.Text(
                        "Zonas",
                        color="#1D1A1D",
                        size=18,
                        weight=ft.FontWeight.BOLD,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.IconButton(
                        icon=ft.icons.CLOSE_ROUNDED,
                        icon_color="#1D1A1D",
                        tooltip="Cerrar",
                        on_click=lambda ev: self._close_dialog(dlg),
                    ),
                ],
            ),
            content=ft.Container(
                width=320,
                padding=ft.padding.symmetric(vertical=6),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=14,
                    controls=[
                        ft.ElevatedButton(
                            "Nueva Zona",
                            icon=ft.icons.ADD_LOCATION_ALT_ROUNDED,
                            bgcolor="#ffffff",
                            color="#E09F00",
                            style=ft.ButtonStyle(
                                side=ft.BorderSide(2, "#1D1D1D"),
                                shape=ft.RoundedRectangleBorder(radius=10),
                            ),
                            on_click=go_new,
                        ),
                        ft.ElevatedButton(
                            "Zonas",
                            icon=ft.icons.MAP_ROUNDED,
                            bgcolor="#ffffff",
                            color="#E09F00",
                            style=ft.ButtonStyle(
                                side=ft.BorderSide(2, "#1D1D1D"),
                                shape=ft.RoundedRectangleBorder(radius=10),
                            ),
                            on_click=go_list,
                        ),
                    ],
                ),
            ),
        )
        dlg_holder["dlg"] = dlg
        self._show_dialog(dlg)

    def _refresh_points_ui(self):
        if not self.zone_points:
            self.points_list_col.controls = [
                ft.Text("Sin puntos (mínimo 2).", size=12, color="#5A7434", italic=True)
            ]
            return

        rows = []
        for idx, pt in enumerate(self.zone_points):
            desc = pt["label"] + (f" ({pt['coords']})" if pt.get("coords") else "")
            rows.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(f"{idx + 1}. {desc}", color="#1D1A1D", size=12, expand=True),
                        ft.IconButton(
                            icon=ft.icons.DELETE_OUTLINE_ROUNDED,
                            icon_color="#C62828",
                            icon_size=18,
                            tooltip="Quitar",
                            style=ft.ButtonStyle(padding=0),
                            on_click=lambda ev, i=idx: self._remove_zone_point(i),
                        ),
                    ],
                )
            )
        self.points_list_col.controls = rows

    def _sync_next_point_label(self):
        self.txt_point_label.value = f"Punto {len(self.zone_points) + 1}"

    def _add_zone_point(self, e):
        coords = (self.txt_point_coords.value or "").strip()
        label = (self.txt_point_label.value or "").strip() or f"Punto {len(self.zone_points) + 1}"

        if not coords:
            self._notify("Escribe las coordenadas del punto.", "#C62828")
            return
        if not self._parse_lat_lng(coords):
            self._notify("Coordenadas inválidas. Usa formato: 7.7669, -72.2250", "#C62828")
            return

        self.zone_points.append({"label": label, "coords": coords})
        self.txt_point_coords.value = ""
        self.lbl_status.value = ""
        self._sync_next_point_label()
        self._refresh_points_ui()
        self.ui.page.update()

    def _remove_zone_point(self, index: int):
        if 0 <= index < len(self.zone_points):
            self.zone_points.pop(index)
            for i, pt in enumerate(self.zone_points):
                pt["label"] = f"Punto {i + 1}"
            self._sync_next_point_label()
            self._refresh_points_ui()
            self.ui.page.update()
            



    def _parse_lat_lng(self, text: str) -> tuple[float, float] | None:
        if not text or "," not in text:
            return None
        parts = [p.strip() for p in text.split(",")]
        if len(parts) < 2:
            return None
        try:
            lat = float(parts[0])
            lng = float(parts[1])
            if -90 <= lat <= 90 and -180 <= lng <= 180:
                return lat, lng
        except ValueError:
            return None
        return None

    def _has_valid_markers(self, zone_data: dict) -> bool:
        for pt in zone_data.get("puntos") or []:
            if self._parse_lat_lng((pt.get("coords") or "").strip()):
                return True
        return False

    def _build_leaflet_html(self, zone_data: dict) -> str:
        raw_points = zone_data.get("puntos") or []
        markers = []

        for idx, pt in enumerate(raw_points):
            label = (pt.get("label") or f"Punto {idx + 1}").strip()
            coords_str = (pt.get("coords") or "").strip()
            lat_lng = self._parse_lat_lng(coords_str)
            if lat_lng:
                markers.append({
                    "index": idx + 1,
                    "label": label,
                    "lat": lat_lng[0],
                    "lng": lat_lng[1],
                    "coords": coords_str,
                })

        title = (zone_data.get("nombre") or "Selector de Coordenadas y Zonas").strip()
        safe_html_title = html.escape(title)
        state = (zone_data.get("estado") or "").strip()
        markers_json = json.dumps(markers, ensure_ascii=False)
        safe_title = json.dumps(f"{title} — {state}".strip(" —"), ensure_ascii=False)

        return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <title>{safe_html_title}</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <style>
    html, body, #map {{
      height: 100%; width: 100%; margin: 0; padding: 0;
      background: #1e1e1e; font-family: Arial, sans-serif;
    }}
    .top-panel {{
      position: fixed; top: 12px; left: 50%; transform: translateX(-50%);
      z-index: 1000; background: rgba(29, 29, 29, 0.95); color: #F5F3EE;
      padding: 10px 16px; border-radius: 10px; border: 2px solid #5A7434;
      font-size: 13px; box-shadow: 0 2px 10px rgba(0,0,0,0.45);
      display: flex; align-items: center; gap: 10px; flex-wrap: wrap; max-width: 95vw;
    }}
    .coord-box {{
      background: #121212; color: #E09F00; padding: 5px 10px;
      border-radius: 8px; border: 1px solid #444; font-family: monospace;
    }}
    .btn-copy {{
      background: #5A7434; color: #F5F3EE; border: none;
      border-radius: 8px; padding: 6px 12px; cursor: pointer; font-weight: bold;
    }}
    .btn-copy:hover {{ background: #485e29; }}
  </style>
</head>
<body>
  <div class="top-panel">
    <span id="zone-title" style="font-weight:bold;"></span>
    <span>| Clic:</span>
    <span class="coord-box" id="picked-coords">7.7669, -72.2250</span>
    <button class="btn-copy" onclick="copyCoords()">Copiar</button>
    <button class="btn-copy" id="btn-area" onclick="toggleArea()">Cerrar zona</button>
    <span id="copy-msg" style="color:#81C784; font-size:12px;"></span>
  </div>
  <div id="map"></div>
  <script>
    const markersData = {markers_json};
    document.getElementById("zone-title").textContent = {safe_title};

    const map = L.map("map");
    L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{{z}}/{{y}}/{{x}}", {{
      maxZoom: 19,
      attribution: "Tiles &copy; Esri"
    }}).addTo(map);

    const bounds = [];
    const routeCoords = [];
    markersData.forEach((m) => {{
      const latLng = [m.lat, m.lng];
      bounds.push(latLng);
      routeCoords.push(latLng);
      L.marker(latLng)
        .addTo(map)
        .bindPopup("<b>" + m.label + "</b><br/>" + m.coords);
    }});

    let routeLayer = null;
    let closedArea = false;

    function drawRoute() {{
      if (routeLayer) {{
        map.removeLayer(routeLayer);
      }}
      if (routeCoords.length >= 2) {{
        if (closedArea && routeCoords.length >= 3) {{
          routeLayer = L.polygon(routeCoords, {{
            color: "#E09F00",
            fillColor: "#5A7434",
            fillOpacity: 0.25,
            weight: 3
          }}).addTo(map);
        }} else {{
          routeLayer = L.polyline(routeCoords, {{
            color: "#5A7434",
            weight: 4,
            opacity: 0.95
          }}).addTo(map);
        }}
      }}
    }}
    drawRoute();

    function toggleArea() {{
      closedArea = !closedArea;
      document.getElementById("btn-area").textContent = closedArea ? "Solo línea" : "Cerrar zona";
      drawRoute();
    }}

    if (bounds.length === 1) {{
      map.setView(bounds[0], 16);
    }} else if (bounds.length > 1) {{
      map.fitBounds(bounds, {{ padding: [40, 40] }});
    }} else {{
      map.setView([7.7669, -72.2250], 14);
    }}

    let pickedMarker = null;
    map.on("click", function(e) {{
      const lat = e.latlng.lat.toFixed(6);
      const lng = e.latlng.lng.toFixed(6);
      const formatted = lat + ", " + lng;
      document.getElementById("picked-coords").textContent = formatted;
      document.getElementById("copy-msg").textContent = "";

      if (pickedMarker) {{
        pickedMarker.setLatLng(e.latlng);
      }} else {{
        pickedMarker = L.marker(e.latlng).addTo(map);
      }}
      pickedMarker.bindPopup("<b>Coordenada</b><br/>" + formatted).openPopup();
    }});

    function copyCoords() {{
      const text = document.getElementById("picked-coords").textContent;
      navigator.clipboard.writeText(text).then(() => {{
        document.getElementById("copy-msg").textContent = "¡Copiado!";
      }}).catch(() => {{
        document.getElementById("copy-msg").textContent = "Selecciona y copia";
      }});
    }}
  </script>
</body>
</html>"""

    def _open_leaflet_map(self, zone_data: dict):
        html_content = self._build_leaflet_html(zone_data)
        fd, temp_path = tempfile.mkstemp(suffix=".html", prefix="distrimap_zone_")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(html_content)
        self._temp_map_files.append(temp_path)

        file_url = "file:///" + temp_path.replace("\\", "/")
        self.lbl_status.value = "Mapa abierto: línea conectada y clic para copiar coordenadas."
        self.lbl_status.color = "#5A7434"
        self.ui.page.launch_url(file_url)
        self.ui.page.update()

    def _open_in_maps(self, e):
        current_zone = {
            "estado": self.dd_state.value,
            "nombre": self.txt_zone_name.value,
            "limite_inicio": self.txt_limit_start.value,
            "limite_fin": self.txt_limit_end.value,
            "puntos": self.zone_points,
            "ruta": self.txt_route.value,
        }
        self._open_leaflet_map(current_zone)

    def _view_zone_on_map(self, zone_data: dict):
        if not self._has_valid_markers(zone_data):
            self._notify("Esta zona no tiene coordenadas válidas para mostrar.", "#C62828")
            return
        self._open_leaflet_map(zone_data)

    def _validate_zone_form(self) -> tuple[bool, str, list[dict]]:
        state = (self.dd_state.value or "").strip()
        name = (self.txt_zone_name.value or "").strip()
        limit_start = (self.txt_limit_start.value or "").strip()
        limit_end = (self.txt_limit_end.value or "").strip()
        route = (self.txt_route.value or "").strip()

        if not state:
            return False, "Selecciona el estado de la zona.", []
        if not name:
            return False, "El nombre de la zona es obligatorio.", []
        if not limit_start:
            return False, "Completa el campo Inicio.", []
        if not limit_end:
            return False, "Completa el campo Límite.", []
        if not route:
            return False, "Completa el nombre de la ruta.", []

        valid_points = []
        for idx, pt in enumerate(self.zone_points):
            coords = (pt.get("coords") or "").strip()
            if not self._parse_lat_lng(coords):
                return False, f"El punto {idx + 1} no tiene coordenadas válidas (lat, lng).", []
            valid_points.append({
                "label": (pt.get("label") or f"Punto {idx + 1}").strip(),
                "coords": coords,
            })

        if len(valid_points) < 2:
            return False, "Debes registrar al menos 2 puntos válidos para guardar.", []

        return True, "", valid_points

    def _save_zone(self, e):
        is_valid, err_msg, valid_points = self._validate_zone_form()
        if not is_valid:
            self._notify(err_msg, "#C62828")
            return

        state = (self.dd_state.value or "").strip()
        name = (self.txt_zone_name.value or "").strip()
        selected_sellers = [
            seller_name
            for seller_name, cb in getattr(self, "_seller_checkboxes", {}).items()
            if cb.value
        ]

        payload = {
            "estado": state,
            "nombre": name,
            "limite_inicio": (self.txt_limit_start.value or "").strip(),
            "limite_fin": (self.txt_limit_end.value or "").strip(),
            "puntos": valid_points,
            "ruta": (self.txt_route.value or "").strip(),
            "vendedores": selected_sellers,
        }

        if self.editing_zone_id is not None:
            zona_id = self.editing_zone_id
            if callable(update_zone_with_sellers):
                ok = update_zone_with_sellers(zona_id, payload)
            else:
                ok = update_zone_points(zona_id, valid_points)

            if not ok:
                self._notify("Error al actualizar la zona en Neon.", "#C62828")
                return

            payload["id"] = zona_id
            self.saved_zones = [
                payload if z.get("id") == zona_id else z for z in self.saved_zones
            ]
            self._reset_form_state()
            self._notify(f"Zona '{name}' ({state}) actualizada.", "#5A7434")
            self.ui.page.update()
            return

        try:
            zona_id = create_zone_with_sellers(payload)
        except Exception as err:
            print(f"[ZONES DB] Error al guardar zona: {err}")
            zona_id = None

        if not zona_id:
            self._notify(
                "Error al guardar la zona en Neon (verifica si ya existe o la conexión).",
                "#C62828",
            )
            return

        payload["id"] = zona_id
        self.saved_zones.append(payload)
        self._reset_form_state()
        self._notify(f"Zona '{name}' ({state}) guardada.", "#5A7434")
        self.ui.page.update()

    def _open_zones_list_modal(self, e, on_open_form=None):
        try:
            self.saved_zones = get_all_zones_with_sellers()
        except Exception as err:
            print(f"[ZONES DB] No se pudieron refrescar las zonas: {err}")

        results_lv = ft.ListView(expand=True, spacing=6)

        txt_filter_search = ft.TextField(
            hint_text="Buscar...",
            hint_style=ft.TextStyle(color="#1A1D1A"),
            bgcolor="#ffffff",
            color="#1D1A1D",
            text_style=ft.TextStyle(color="#1D1A1D"),
            border_color="#1D1D1D",
            border_width=2,
            border_radius=10,
            prefix_icon=ft.icons.SEARCH_ROUNDED,
            expand=True,
            height=38,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=0),
        )

        dd_filter_state = ft.Dropdown(
            value="Todos",
            width=155,
            height=38,
            filled=True,
            fill_color="#ffffff",
            bgcolor="#ffffff",
            color="#1A1D1A",
            text_style=ft.TextStyle(color="#1A1D1A", size=13),
            border_color="#1A1D1A",
            focused_border_color="#1A1D1A",
            border_width=2,
            border_radius=10,
            content_padding=ft.padding.symmetric(horizontal=10, vertical=8),
            options=[ft.dropdown.Option("Todos")] + [ft.dropdown.Option(s) for s in ESTADOS_VZLA],
        )

        dlg_holder = {}

        def render_filtered_zones(ev=None):
            query = (txt_filter_search.value or "").strip().lower()
            selected_state = dd_filter_state.value or "Todos"

            filtered = []
            for z in self.saved_zones:
                if selected_state != "Todos" and z.get("estado") != selected_state:
                    continue

                vendedores_str = ", ".join(z.get("vendedores") or [])
                puntos_str = " ".join(
                    f"{p.get('label', '')} {p.get('coords', '')}"
                    for p in (z.get("puntos") or [])
                )
                haystack = " ".join([
                    z.get("nombre", ""),
                    z.get("estado", ""),
                    z.get("limite_inicio", ""),
                    z.get("limite_fin", ""),
                    z.get("ruta", ""),
                    vendedores_str,
                    puntos_str,
                ]).lower()

                if query and query not in haystack:
                    continue
                filtered.append(z)

            if not filtered:
                results_lv.controls = [
                    ft.Text("Sin zonas registradas.", color="#5A7434", italic=True, size=12)
                ]
            else:
                cards = []
                for z in filtered:
                    vendedores_txt = ", ".join(z.get("vendedores") or []) or "Sin vendedores"
                    pts_count = len(z.get("puntos") or [])
                    has_map = self._has_valid_markers(z)
                    cards.append(
                        ft.Container(
                            bgcolor="#F4F6F5",
                            border=ft.border.all(1.5, "#1D1D1D"),
                            border_radius=8,
                            padding=8,
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Column(
                                        expand=True,
                                        spacing=2,
                                        controls=[
                                            ft.Text(
                                                f"{z['nombre']} ({z['estado']}) · {pts_count} ptos",
                                                color="#1D1A1D",
                                                size=13,
                                                weight=ft.FontWeight.BOLD,
                                            ),
                                            ft.Text(vendedores_txt, color="#5A7434", size=11),
                                        ],
                                    ),
                                    ft.Row(
                                        spacing=0,
                                        controls=[
                                            ft.IconButton(
                                                icon=ft.icons.EDIT_ROUNDED,
                                                icon_color="#E09F00",
                                                tooltip="Modificar zona",
                                                on_click=lambda ev, zone=z: (
                                                    self._close_dialog(dlg_holder["dlg"]),
                                                    self.load_zone_into_form(zone, on_open_form=on_open_form),
                                                ),
                                            ),
                                            ft.IconButton(
                                                icon=ft.icons.MAP_ROUNDED,
                                                icon_color="#5A7434" if has_map else "#9E9E9E",
                                                tooltip="Ver zona en mapa" if has_map else "Sin coordenadas",
                                                on_click=lambda ev, zone=z: self._view_zone_on_map(zone),
                                            ),
                                            ft.IconButton(
                                                icon=ft.icons.DELETE_OUTLINE_ROUNDED,
                                                icon_color="#C62828",
                                                tooltip="Eliminar zona",
                                                on_click=lambda ev, zone=z: self._delete_zone(
                                                    zone, on_deleted=render_filtered_zones
                                                ),
                                            ),
                                        ],
                                    )
                                ],
                            ),
                        )
                    )
                results_lv.controls = cards

            if results_lv.page:
                results_lv.update()

        txt_filter_search.on_change = render_filtered_zones
        dd_filter_state.on_change = render_filtered_zones
        render_filtered_zones()



        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#ffffff",
            shape=ft.RoundedRectangleBorder(radius=12),
            title_padding=ft.padding.only(top=16, left=20, right=20, bottom=6),
            title=ft.Container(
                alignment=ft.alignment.center,
                content=ft.Text(
                    "Zonas",
                    color="#1D1A1D",
                    size=16,
                    weight=ft.FontWeight.BOLD,
                    text_align=ft.TextAlign.CENTER,
                ),
            ),
            content=ft.Container(
                width=440,
                height=320,
                content=ft.Column(
                    expand=True,
                    spacing=8,
                    controls=[
                        ft.Row(spacing=6, controls=[txt_filter_search, dd_filter_state]),
                        results_lv,
                    ],
                ),
            ),
            actions=[
                ft.Container(
                    border=ft.border.all(1.5, "#1D1D1D"),
                    border_radius=10,
                    bgcolor="#ffffff",
                    content=ft.IconButton(
                        icon=ft.icons.CLOSE_ROUNDED,
                        icon_color="#1D1A1D",
                        tooltip="Cerrar",
                        style=ft.ButtonStyle(padding=0),
                        on_click=lambda ev: self._close_dialog(dlg),
                    ),
                )
            ],
        )
        dlg_holder["dlg"] = dlg
        self._show_dialog(dlg)

    def get_content(self, on_back=None, on_open_form=None) -> ft.Control:
        try:
            current_selected = [
                name for name, cb in getattr(self, "_seller_checkboxes", {}).items() if cb.value
            ]
            self.set_sellers(get_sellers_usernames(), selected=current_selected)
        except Exception as err:
            print(f"[ZONES DB] No se pudieron refrescar vendedores: {err}")

        self.lbl_status.value = ""

        top_title = ft.Text(
            "GESTIÓN DE ZONAS Y RUTAS",
            color="#1D1A1D",
            size=22,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
        )

        card_panel = ft.Container(
            bgcolor="#ffffff",
            border=ft.border.all(3, "#1D1D1D"),
            border_radius=10,
            padding=14,
            content=ft.Column(
                spacing=9,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row(
                                spacing=8,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    self._icon_box(
                                        ft.icons.LIST_ALT_ROUNDED,
                                        "Zonas y vendedores",
                                        lambda ev: self._open_zones_list_modal(ev, on_open_form=on_open_form),
                                    ),
                                    self.lbl_mode,
                                ],
                            ),
                            self._icon_box(
                                ft.icons.ARROW_BACK_ROUNDED,
                                "Volver",
                                on_back,
                                accent="#F5F3EE",
                                bg="#1D1D1D",
                            ),
                        ],
                    ),
                    self.dd_state,
                    self.txt_zone_name,
                    ft.Row(spacing=10, controls=[self.txt_limit_start, self.txt_limit_end]),
                    self.txt_route,

                    ft.Row(
                        spacing=8,
                        controls=[
                            self.txt_point_label,
                            self.txt_point_coords,
                            self._icon_box(
                                ft.icons.ADD_LOCATION_ALT_ROUNDED,
                                "Agregar punto",
                                self._add_zone_point,
                                accent="#E09F00",
                                bg="#ffffff",
                            ),
                            self._icon_box(
                                ft.icons.MAP_ROUNDED,
                                "Ver ruta en Leaflet",
                                self._open_in_maps,
                            ),
                        ],
                    ),
                    ft.Container(
                        bgcolor="#F4F6F5",
                        border=ft.border.all(1.5, "#1D1D1D"),
                        border_radius=10,
                        padding=8,
                        content=self.points_list_col,
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text("Vendedores", size=14, weight=ft.FontWeight.BOLD, color="#1D1A1D"),
                            self.lbl_selected_sellers,
                        ],
                    ),
                    self.txt_seller_search,
                    self.selected_chips_row,
                    ft.Container(
                        bgcolor="#F4F6F5",
                        border=ft.border.all(1.5, "#1D1D1D"),
                        border_radius=10,
                        padding=8,
                        height=135,
                        content=ft.Column(scroll=ft.ScrollMode.AUTO, controls=[self._sellers_grid]),
                    ),
                    self.lbl_status,
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        spacing=8,
                        controls=[
                            self.btn_cancel_edit,
                            self._icon_box(
                                ft.icons.SAVE_ROUNDED,
                                "Guardar zona",
                                self._save_zone,
                                accent="#F5F3EE",
                                bg="#5A7434",
                            ),
                        ],
                    ),
                ],
            ),
        )

        return ft.Container(
            expand=True,
            alignment=ft.alignment.top_center,
            padding=ft.padding.only(top=12, left=20, right=20, bottom=20),
            content=ft.Container(
                width=880,
                content=ft.Column(
                    spacing=12,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[top_title, card_panel],
                ),
            ),
        )
    
    def _open_seller_zones_modal(self, username: str):
        try:
            zones = get_zones_for_seller(username)
        except Exception as err:
            print(f"[ZONES DB] Error consultando zonas del vendedor: {err}")
            zones = [
                z
                for z in self.saved_zones
                if any(
                    (s or "").strip().lower() == username.lower()
                    for s in (z.get("vendedores") or [])
                )
            ]

        dlg_holder = {}

        if not zones:
            content = ft.Container(
                width=400,
                padding=12,
                content=ft.Text(
                    "Aún no tienes una zona asignada.",
                    color="#5A7434",
                    size=13,
                    italic=True,
                    text_align=ft.TextAlign.CENTER,
                ),
            )
        else:
            cards = []
            for z in zones:
                limits = f"{z.get('limite_inicio') or '?'} → {z.get('limite_fin') or '?'}"
                route_txt = (z.get("ruta") or "").strip()
                pts_count = len(z.get("puntos") or [])
                row_controls = [
                    ft.Column(
                        expand=True,
                        spacing=2,
                        controls=[
                            ft.Text(
                                f"{z.get('nombre', 'Zona')} ({z.get('estado', '')})",
                                color="#1D1A1D",
                                size=14,
                                weight=ft.FontWeight.BOLD,
                            ),
                            ft.Text(f"Límites: {limits}", color="#1D1A1D", size=12),
                            ft.Text(
                                f"Ruta: {route_txt or 'Sin ruta'} | {pts_count} ptos",
                                color="#5A7434",
                                size=11,
                            ),
                        ],
                    )
                ]
                if self._has_valid_markers(z):
                    row_controls.append(
                        ft.IconButton(
                            icon=ft.icons.MAP_ROUNDED,
                            icon_color="#E09F00",
                            tooltip="Ver en Leaflet",
                            on_click=lambda ev, zone=z: self._open_leaflet_map(zone),
                        )
                    )
                cards.append(
                    ft.Container(
                        bgcolor="#ffffff",
                        border=ft.border.all(1.5, "#1D1D1D"),
                        border_radius=8,
                        padding=10,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=row_controls,
                        ),
                    )
                )

            content = ft.Container(
                width=430,
                height=290,
                content=ft.ListView(expand=True, spacing=8, controls=cards),
            )

        actions = [
            ft.Container(
                border=ft.border.all(1.5, "#1D1D1D"),
                border_radius=10,
                bgcolor="#ffffff",
                content=ft.IconButton(
                    icon=ft.icons.CLOSE_ROUNDED,
                    icon_color="#1D1A1D",
                    tooltip="Cerrar",
                    style=ft.ButtonStyle(padding=0),
                    on_click=lambda ev: self._close_dialog(dlg_holder["dlg"]),
                ),
            )
        ]

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#F4F6F5",
            shape=ft.RoundedRectangleBorder(radius=12),
            title_padding=ft.padding.only(top=16, left=20, right=20, bottom=6),
            title=ft.Container(
                alignment=ft.alignment.center,
                content=ft.Text(
                    "Mi zona asignada",
                    color="#1D1A1D",
                    size=16,
                    weight=ft.FontWeight.BOLD,
                ),
            ),
            content=content,
            actions=actions,
        )
        dlg_holder["dlg"] = dlg
        self._show_dialog(dlg)

    def refresh_from_db(self):
        try:
            ensure_zones_tables()
            self.set_sellers(get_sellers_usernames())
            self.saved_zones = get_all_zones_with_sellers()
        except Exception as e:
            print(f"[ZONES DB] No se pudo sincronizar con Neon: {e}")

    def _delete_zone(self, zone_data: dict, on_deleted=None):
        zona_id = zone_data.get("id")
        nombre = zone_data.get("nombre") or "Zona"
        if zona_id is None:
            self._notify("No se pudo identificar la zona a eliminar.", "#C62828")
            return

        delete_fn = globals().get("delete_zone")
        ok = False
        if callable(delete_fn):
            try:
                ok = bool(delete_fn(zona_id))
            except Exception as err:
                print(f"[ZONES DB] Error al eliminar zona {zona_id}: {err}")
                ok = False
        else:
            self._notify("Falta implementar delete_zone en Backend.dlb_manager.", "#C62828")
            return

        if not ok:
            self._notify(f"No se pudo eliminar '{nombre}' en Neon.", "#C62828")
            return

        if self.editing_zone_id == zona_id:
            self._reset_form_state()

        self.saved_zones = [z for z in self.saved_zones if z.get("id") != zona_id]
        self._last_db_sync = 0.0
        self._notify(f"Zona '{nombre}' eliminada.", "#5A7434")
        if callable(on_deleted):
            on_deleted()