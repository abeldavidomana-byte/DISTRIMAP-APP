import urllib.parse
import json
import os
import tempfile
import flet as ft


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
        self.saved_zones = []  # Temporal hasta conectar con Neon / dlb_manager
        self.zone_points = []  # Lista de dicts: {"label": ..., "coords": ...}

        self.dd_state = ft.Dropdown(
            label="Estado",
            options=[ft.dropdown.Option(s) for s in ESTADOS_VZLA],
            value="Táchira",
            bgcolor="#2c2c2c",
            color="#F5F3EE",
            border_color="#47A5F3",
        )

        self.txt_zone_name = ft.TextField(
            label="Nombre de la Zona",
            hint_text="Ingrese el nombre de la zona",
            bgcolor="#2c2c2c",
            color="#F5F3EE",
            border_color="#47A5F3",
        )

        self.txt_limit_start = ft.TextField(
            label="Inicio de la Zona",
            hint_text="Ej. Redoma El Educador ",
            bgcolor="#2c2c2c",
            color="#F5F3EE",
            border_color="#47A5F3",
            expand=True,
        )

        self.txt_limit_end = ft.TextField(
            label="Límite de la Zona",
            hint_text="Ej. Entrada a Cordero ",
            bgcolor="#2c2c2c",
            color="#F5F3EE",
            border_color="#47A5F3",
            expand=True,
        )

        self.txt_route = ft.TextField(
            label="Nombre de la Ruta",
            hint_text="Escribe el Nombre de la Ruta",
            bgcolor="#2c2c2c",
            color="#F5F3EE",
            border_color="#47A5F3",
            multiline=True,
            min_lines=1,
            max_lines=2,
        )

        self.txt_point_label = ft.TextField(
            label="Nombre del Punto",
            hint_text="Punto 1",
            bgcolor="#2c2c2c",
            color="#F5F3EE",
            border_color="#47A5F3",
            read_only=True,
            expand=True,
        )

        self.txt_point_coords = ft.TextField(
            label="Coordenadas del Punto",
            hint_text="Ej. 7.7669, -72.2250",
            bgcolor="#2c2c2c",
            color="#F5F3EE",
            border_color="#47A5F3",
            expand=True,
        )

        self.points_list_col = ft.Column(spacing=4)
        self._refresh_points_ui()

        self.sellers_column = ft.Column(
            spacing=4,
            controls=[
                ft.Text(
                    "Vendedores disponibles",
                    size=12,
                    color="#b3b3b3",
                    italic=True,
                )
            ],
        )

        self.lbl_status = ft.Text("", size=13, color="#90CAF9")

    def _refresh_points_ui(self):
        if not self.zone_points:
            self.points_list_col.controls = [
                ft.Text(
                    "No hay puntos agregados aún.",
                    size=12,
                    color="#9e9e9e",
                    italic=True,
                )
            ]
            return

        rows = []
        for idx, pt in enumerate(self.zone_points):
            desc = pt["label"] + (f" ({pt['coords']})" if pt.get("coords") else "")
            rows.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(f"{idx + 1}. {desc}", color="#F5F3EE", size=12, expand=True),
                        ft.IconButton(
                            icon=ft.icons.DELETE_OUTLINE_ROUNDED,
                            icon_color="#FF8A80",
                            tooltip="Quitar punto",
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
            self.lbl_status.value = "Escribe las coordenadas del punto antes de agregar."
            self.lbl_status.color = "#FF8A80"
            self.ui.page.update()
            return

        self.zone_points.append({
            "label": label,
            "coords": coords,
        })
        self.txt_point_coords.value = ""
        self.lbl_status.value = ""
        self._sync_next_point_label()
        self._refresh_points_ui()
        self.ui.page.update()

    def _remove_zone_point(self, index: int):
        if 0 <= index < len(self.zone_points):
            self.zone_points.pop(index)
            self._sync_next_point_label()
            self._refresh_points_ui()
            self.ui.page.update()

    def _format_point_for_search(self, pt: dict, state: str) -> str:
        base = (pt.get("coords") or pt.get("label") or "").strip()
        if not base:
            return ""

        parts = [p.strip() for p in base.split(",")]
        if len(parts) >= 2:
            try:
                float(parts[0])
                float(parts[1])
                return f"{parts[0]},{parts[1]}"
            except ValueError:
                pass

        return f"{base}, {state}, Venezuela" if state else f"{base}, Venezuela"

    def _build_maps_url(self, zone_data: dict) -> str | None:
        state = (zone_data.get("estado") or "").strip()
        points = zone_data.get("puntos") or []
        start = (zone_data.get("limite_inicio") or "").strip()
        end = (zone_data.get("limite_fin") or "").strip()
        route = (zone_data.get("ruta") or "").strip()
        name = (zone_data.get("nombre") or "").strip()

        suffix = f", {state}, Venezuela" if state else ", Venezuela"

        if points:
            target_pt = self._format_point_for_search(points[-1], state)
            if target_pt:
                return f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(target_pt)}"

        fallback = start or end or route or name
        if not fallback:
            return None

        parts = [p.strip() for p in fallback.split(",")]
        if len(parts) >= 2:
            try:
                float(parts[0])
                float(parts[1])
                query = f"{parts[0]},{parts[1]}"
                return f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(query)}"
            except ValueError:
                pass

        query = f"{fallback}{suffix}"
        return f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(query)}"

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
        state = (zone_data.get("estado") or "").strip()
        markers_json = json.dumps(markers, ensure_ascii=False)
        safe_title = json.dumps(f"{title} — {state}".strip(" —"), ensure_ascii=False)

        return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <title>{title}</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <style>
    html, body, #map {{
      height: 100%;
      width: 100%;
      margin: 0;
      padding: 0;
      background: #1e1e1e;
      font-family: Arial, sans-serif;
    }}
    .top-panel {{
      position: fixed;
      top: 12px;
      left: 50%;
      transform: translateX(-50%);
      z-index: 1000;
      background: rgba(30, 30, 30, 0.95);
      color: #ffffff;
      padding: 10px 16px;
      border-radius: 10px;
      border: 1px solid #47A5F3;
      font-size: 13px;
      box-shadow: 0 2px 10px rgba(0,0,0,0.45);
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      max-width: 95vw;
    }}
    .coord-box {{
      background: #121212;
      color: #90CAF9;
      padding: 5px 10px;
      border-radius: 6px;
      border: 1px solid #3a3a3a;
      font-family: monospace;
      font-size: 13px;
    }}
    .btn-copy {{
      background: #47A5F3;
      color: #ffffff;
      border: none;
      border-radius: 6px;
      padding: 6px 12px;
      cursor: pointer;
      font-weight: bold;
    }}
    .btn-copy:hover {{
      background: #358ed6;
    }}
        </style>
        </head>
        <body>
        <div class="top-panel">
            <span id="zone-title" style="font-weight:bold;"></span>
            <span>| Haz clic en el mapa:</span>
            <span class="coord-box" id="picked-coords">7.7669, -72.2250</span>
            <button class="btn-copy" onclick="copyCoords()">Copiar</button>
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
            markersData.forEach((m) => {{
            const latLng = [m.lat, m.lng];
            bounds.push(latLng);
            L.marker(latLng)
                .addTo(map)
                .bindPopup("<b>" + m.label + "</b><br/>" + m.coords);
            }});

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
            pickedMarker.bindPopup("<b>Coordenada tomada</b><br/>" + formatted).openPopup();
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

        file_url = "file:///" + temp_path.replace("\\", "/")
        self.lbl_status.value = "Mapa abierto: haz clic donde quieras tomar coordenadas y pulsa Copiar."
        self.lbl_status.color = "#90CAF9"
        self.ui.page.launch_url(file_url)
        self.ui.page.update()

    def _save_zone(self, e):
        name = (self.txt_zone_name.value or "").strip()
        state = (self.dd_state.value or "").strip()
        if not name:
            self.lbl_status.value = "El nombre de la zona es obligatorio."
            self.lbl_status.color = "#FF8A80"
            self.ui.page.update()
            return

        selected_sellers = [
            ctrl.label
            for ctrl in self.sellers_column.controls
            if isinstance(ctrl, ft.Checkbox) and ctrl.value
        ]
        puntos_copia = [dict(p) for p in self.zone_points]

        self.saved_zones.append({
            "estado": state,
            "nombre": name,
            "limite_inicio": (self.txt_limit_start.value or "").strip(),
            "limite_fin": (self.txt_limit_end.value or "").strip(),
            "puntos": puntos_copia,
            "ruta": (self.txt_route.value or "").strip(),
            "vendedores": selected_sellers,
        })

        self.zone_points.clear()
        self._sync_next_point_label()
        self._refresh_points_ui()

        self.lbl_status.value = (
            f"Zona '{name}' ({state}) guardada. Ábrela en 'Ver Zonas y Vendedores'."
        )
        self.lbl_status.color = "#81C784"
        self.ui.page.update()

    def _open_single_zone_modal(self, zone_data: dict):
        vendedores_txt = (
            ", ".join(zone_data["vendedores"])
            if zone_data.get("vendedores")
            else "Sin vendedores asignados"
        )
        start = zone_data.get("limite_inicio") or "No especificado"
        end = zone_data.get("limite_fin") or "No especificado"
        route = zone_data.get("ruta") or "No especificada"
        puntos = zone_data.get("puntos") or []
        puntos_txt = (
            " | ".join(
                f"{i + 1}. {p.get('label', '')}" + (f" [{p.get('coords')}]" if p.get("coords") else "")
                for i, p in enumerate(puntos)
            )
            if puntos
            else "Sin puntos adicionales"
        )
        maps_url = self._build_maps_url(zone_data)

        actions = [
            ft.TextButton("Volver a la lista", on_click=self._open_zones_list_modal),
        ]
        if self._build_leaflet_html(zone_data):
            actions.append(
                ft.ElevatedButton(
                    "Ver puntos en Leaflet",
                    icon=ft.icons.MAP_ROUNDED,
                    bgcolor="#47A5F3",
                    color="#ffffff",
                    on_click=lambda ev, z=zone_data: self._open_leaflet_map(z),
                )
            )

        dlg = ft.AlertDialog(
            title=ft.Text(zone_data.get("nombre", "Detalle de Zona"), color="#ffffff"),
            bgcolor="#2c2c2c",
            content=ft.Container(
                width=480,
                content=ft.Column(
                    tight=True,
                    spacing=8,
                    controls=[
                        ft.Text(f"Estado: {zone_data.get('estado', '')}", color="#90CAF9", size=13),
                        ft.Text(f"Desde: {start}", color="#F5F3EE", size=13),
                        ft.Text(f"Hasta: {end}", color="#F5F3EE", size=13),
                        ft.Text(f"Marcadores / Puntos: {puntos_txt}", color="#F5F3EE", size=12),
                        ft.Text(f"Ruta / Sectores: {route}", color="#cfcfcf", size=12),
                        ft.Text(f"Vendedores: {vendedores_txt}", color="#81C784", size=13),
                    ],
                ),
            ),
            actions=actions,
        )
        self.ui.page.dialog = dlg
        dlg.open = True
        self.ui.page.update()

    def _open_zones_list_modal(self, e):
        results_lv = ft.ListView(expand=True, spacing=8)

        txt_filter_search = ft.TextField(
            hint_text="Buscar zona, límite, punto o vendedor...",
            bgcolor="#1e1e1e",
            color="#F5F3EE",
            border_color="#47A5F3",
            prefix_icon=ft.icons.SEARCH_ROUNDED,
            expand=True,
            height=42,
            content_padding=ft.padding.symmetric(horizontal=12, vertical=0),
        )

        dd_filter_state = ft.Dropdown(
            value="Todos",
            width=165,
            bgcolor="#1e1e1e",
            color="#F5F3EE",
            border_color="#47A5F3",
            options=[ft.dropdown.Option("Todos")] + [ft.dropdown.Option(s) for s in ESTADOS_VZLA],
        )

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
                    ft.Text(
                        "No hay zonas registradas o que coincidan con el filtro.",
                        color="#b3b3b3",
                        italic=True,
                    )
                ]
            else:
                cards = []
                for z in filtered:
                    vendedores_txt = (
                        ", ".join(z["vendedores"])
                        if z.get("vendedores")
                        else "Sin vendedores asignados"
                    )
                    limit_txt = f"{z.get('limite_inicio') or '?'} -> {z.get('limite_fin') or '?'}"
                    num_pts = len(z.get("puntos") or [])
                    cards.append(
                        ft.Container(
                            bgcolor="#1e1e1e",
                            border_radius=8,
                            padding=10,
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Column(
                                        expand=True,
                                        spacing=3,
                                        controls=[
                                            ft.Text(
                                                f"{z['nombre']} — {z['estado']} ({num_pts} ptos)",
                                                color="#F5F3EE",
                                                weight=ft.FontWeight.BOLD,
                                            ),
                                            ft.Text(f"Límite: {limit_txt}", color="#cfcfcf", size=12),
                                            ft.Text(
                                                f"Vendedores: {vendedores_txt}",
                                                color="#90CAF9",
                                                size=12,
                                            ),
                                        ],
                                    ),
                                    ft.ElevatedButton(
                                        "Ver zona",
                                        icon=ft.icons.VISIBILITY_ROUNDED,
                                        bgcolor="#47A5F3",
                                        color="#F5F3EE",
                                        on_click=lambda ev, zone=z: self._open_single_zone_modal(zone),
                                    ),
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

        def close_dlg(ev):
            self.ui.page.dialog.open = False
            self.ui.page.update()

        dlg = ft.AlertDialog(
            title=ft.Text("Zonas Registradas y Vendedores", color="#F5F3EE"),
            bgcolor="#2c2c2c",
            content=ft.Container(
                width=550,
                height=400,
                content=ft.Column(
                    spacing=10,
                    controls=[
                        ft.Row(
                            spacing=8,
                            controls=[txt_filter_search, dd_filter_state],
                        ),
                        results_lv,
                    ],
                ),
            ),
            actions=[ft.TextButton("Cerrar", on_click=close_dlg)],
        )
        self.ui.page.dialog = dlg
        dlg.open = True
        self.ui.page.update()

    def get_content(self, on_back=None) -> ft.Control:
        self.lbl_status.value = ""

        top_title = ft.Text(
            "GESTIÓN DE ZONAS Y RUTAS",
            color="#F5F3EE",
            size=32,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
        )

        card_panel = ft.Container(
            bgcolor="#2c2c2c",
            border=ft.border.all(1, "#47A5F3"),
            border_radius=10,
            padding=20,
            content=ft.Column(
                spacing=15,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.OutlinedButton(
                                "Ver Zonas y Vendedores",
                                icon=ft.icons.LIST_ALT_ROUNDED,
                                on_click=self._open_zones_list_modal,
                            ),
                            ft.TextButton(
                                "Volver a Clientes",
                                icon=ft.icons.ARROW_BACK_ROUNDED,
                                on_click=on_back,
                            ),
                        ],
                    ),
                    self.dd_state,
                    self.txt_zone_name,
                    ft.Row(
                        spacing=10,
                        controls=[self.txt_limit_start, self.txt_limit_end],
                    ),
                    self.txt_route,
                    ft.Text(
                        "Marcadores / Múltiples puntos de la zona",
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color="#F5F3EE",
                    ),
                    ft.Row(
                        spacing=10,
                        controls=[
                            self.txt_point_label,
                            self.txt_point_coords,
                            ft.ElevatedButton(
                                "Agregar punto",
                                icon=ft.icons.ADD_LOCATION_ALT_ROUNDED,
                                bgcolor="#47A5F3",
                                color="#F5F3EE",
                                on_click=self._add_zone_point,
                            ),
                        ],
                    ),
                    ft.Container(
                        bgcolor="#1e1e1e",
                        border_radius=8,
                        padding=10,
                        content=self.points_list_col,
                    ),
                    ft.Row(
                        spacing=10,
                        controls=[
                            ft.OutlinedButton(
                                "Ver puntos en mapa (Leaflet)",
                                icon=ft.icons.MAP_ROUNDED,
                                on_click=self._open_in_maps,
                            ),
                        ],
                    ),
                    ft.Text(
                        "Asignar vendedores a esta zona",
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color="#F5F3EE",
                    ),
                    ft.Container(
                        bgcolor="#1e1e1e",
                        border_radius=8,
                        padding=10,
                        content=self.sellers_column,
                    ),
                    self.lbl_status,
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        spacing=10,
                        controls=[
                            ft.ElevatedButton(
                                "Guardar Zona",
                                icon=ft.icons.SAVE_ROUNDED,
                                bgcolor="#47A5F3",
                                color="#F5F3EE",
                                on_click=self._save_zone,
                            )
                        ],
                    ),
                ],
            ),
        )

        return ft.Container(
            expand=True,
            alignment=ft.alignment.top_center,
            padding=ft.padding.only(top=20, left=20, right=20, bottom=40),
            content=ft.Container(
                width=900,
                content=ft.Column(
                    controls=[
                        top_title,
                        ft.Container(height=20),  
                        card_panel,
                    ],
                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
            ),
        )