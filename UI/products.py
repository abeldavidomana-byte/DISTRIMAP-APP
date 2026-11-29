import flet as ft
from Backend.dlb_manager import insert_product, update_product 

class ProductFormModal:
    def __init__(self, ui_parent, on_success_callback, product=None):
        self.ui = ui_parent
        self.on_success = on_success_callback 
        self.product = product 

        es_edicion = self.product is not None
        filter_int = ft.InputFilter(allow=True, regex_string=r"^[0-9]*$", replacement_string="")
        filter_double = ft.InputFilter(allow=True, regex_string=r"^[0-9]*\.?[0-9]*$", replacement_string="")
        self.txt_codigo = ft.TextField(
            label="Código", 
            hint_text="Ej: PA-01", 
            value=self.product['codigo'] if es_edicion else "",
            disabled=es_edicion, 
            border_color="#2196F3", color="#ffffff", bgcolor="#121212",
            max_length=15
        )
        self.txt_desc = ft.TextField(
            label="Descripción", 
            hint_text="Ej: Pantalla OLED 6.5",
            value=self.product['descripcion'] if es_edicion else "",
            border_color="#2196F3", color="#ffffff", bgcolor="#121212",
            max_length=80
        )
        self.txt_cant = ft.TextField(
            input_filter=filter_int,
            label="Total Unidades", 
            hint_text="Ej: 14405", 
            value=str(self.product['cantidad']) if es_edicion else "", 
            border_color="#2196F3", color="#ffffff", bgcolor="#121212",
            max_length=10,
            expand=True
        )
        self.txt_u_paquete = ft.TextField(
            input_filter=filter_int,
            label="Unidades x Paquete", 
            hint_text="Ej: 12", 
            value=str(self.product.get('unidades_por_paquete', 1)) if es_edicion else "1", 
            border_color="#2196F3", color="#ffffff", bgcolor="#121212",
            max_length=10,
            expand=True
        )

        self.txt_costo = ft.TextField(
            input_filter=filter_double,
            label="Costo ($)", 
            hint_text="Ej: 15.50", 
            value=str(self.product['costo']) if es_edicion else "", 
            border_color="#2196F3", color="#ffffff", bgcolor="#121212",
            max_length=10,
            expand=True
        )

        self.txt_precio_bs = ft.TextField(
            input_filter=filter_double,
            label="Precio (Bs.)", 
            hint_text="Ej: 560.00", 
            value=str(self.product.get('precio_bs', 0.0)) if es_edicion else "", 
            border_color="#2196F3", color="#ffffff", bgcolor="#121212",
            max_length=10,
            expand=True
        )
        self.txt_precio_oferta = ft.TextField(
            input_filter=filter_double,
            label="Precio Oferta ($)", 
            hint_text="Ej: 12.00 (0 si no aplica)", 
            value=str(self.product.get('precio_oferta', 0.0)) if es_edicion else "", 
            border_color="#2196F3", color="#ffffff", bgcolor="#121212",
            max_length=10,
            expand=True
        )

        
        titulo_modal = "Modificar Producto" if es_edicion else "Registrar Nuevo Producto"
        texto_boton = "Actualizar" if es_edicion else "Guardar Producto"

        # 3. Armamos la ventana emergente (Modal)
        self.dialog = ft.AlertDialog(
            title=ft.Text(titulo_modal, weight=ft.FontWeight.BOLD, color="#ffffff"),
            bgcolor="#2c2c2c",
            shape=ft.RoundedRectangleBorder(radius=8),
            content=ft.Container(
                width=420,
                content=ft.Column([
                    self.txt_codigo,
                    self.txt_desc,
                    ft.Row([self.txt_cant, self.txt_u_paquete], spacing=10),
                    ft.Row([self.txt_costo, self.txt_precio_bs], spacing=10),
                    self.txt_precio_oferta,
                ], tight=True, spacing=15)
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=self.close_modal, style=ft.ButtonStyle(color=ft.colors.RED_400)),
                ft.ElevatedButton(texto_boton, bgcolor="#4CAF50", color="#ffffff", on_click=self.save_product),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

    def show(self):
        """Muestra el modal en la pantalla."""
        self.ui.page.dialog = self.dialog
        self.dialog.open = True
        self.ui.page.update()

    def close_modal(self, e=None):
        """Cierra el modal."""
        self.dialog.open = False
        self.ui.page.update()

    def save_product(self, e):
        """Captura los datos, decide si insertar o actualizar, y recarga la tabla."""
        
        campos_requeridos = [
            self.txt_codigo,
            self.txt_desc,        
            self.txt_cant,         
            self.txt_u_paquete,    #
            self.txt_costo,
            self.txt_precio_bs
        ]
        
        formulario_valido = True

        # 2. Validación de campos vacíos
        for campo in campos_requeridos:
            if not campo.value or campo.value.strip() == "":
                campo.error_text = "Obligatorio"
                formulario_valido = False
            else:
                campo.error_text = None 
        
        self.ui.page.update()
        
        # Si falta algún campo obligatorio, detenemos el guardado
        if not formulario_valido:
            return

        try:
            codigo = self.txt_codigo.value.strip().upper()
            descripcion = self.txt_desc.value.strip()
            cant = int(self.txt_cant.value.strip())
            u_pa = int(self.txt_u_paquete.value.strip())
            costo = float(self.txt_costo.value.strip())
            precio_bs = float(self.txt_precio_bs.value.strip())
            
            precio_oferta = float(self.txt_precio_oferta.value.strip() or 0.0)
            
        except ValueError:
            print("[ERROR] Formato numérico incorrecto (revisa que no haya letras donde van números).")
            return

       
        if self.product:
            exito = update_product(codigo, descripcion, cant, costo, precio_bs, precio_oferta, u_pa)
        else:
            exito = insert_product(codigo, descripcion, cant, costo, precio_bs, precio_oferta, u_pa)
        
        if exito:
            self.close_modal()
            self.on_success()