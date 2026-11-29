import json


class InventoryLogic:

    @staticmethod
    def extraer_items_pedido(cursor, codigo_pedido, items_fallback=None):
        """
        Obtiene los ítems de un pedido desde detalles_pedido; si no hay registros,
        intenta leerlos desde pedidos.items (JSON o lista).
        Retorna una lista de tuplas (codigo_producto, cantidad).
        """
        cursor.execute(
            "SELECT codigo_producto, cantidad FROM detalles_pedido WHERE codigo_pedido = %s;",
            (codigo_pedido,)
        )
        rows = cursor.fetchall()
        if rows:
            return [(r[0], int(r[1] or 0)) for r in rows if r[0]]

        raw_items = items_fallback
        if raw_items is None:
            cursor.execute("SELECT items FROM pedidos WHERE codigo_pedido = %s;", (codigo_pedido,))
            pedido_row = cursor.fetchone()
            raw_items = pedido_row[0] if pedido_row else None

        if isinstance(raw_items, str) and raw_items.strip():
            try:
                raw_items = json.loads(raw_items)
            except Exception:
                raw_items = []

        parsed = []
        if isinstance(raw_items, list):
            for item in raw_items:
                if isinstance(item, dict):
                    cod = item.get("codigo") or item.get("codigo_producto")
                    u_paq = int(item.get("unidades_por_paquete") or item.get("u_por_paq") or 1)
                    cant_raw = int(item.get("cantidad") or 0)
                    # Si viene en paquetes explícitos en algunos flujos, respeta unidades
                    cant_unidades = cant_raw
                    if cod and cant_unidades > 0:
                        parsed.append((cod, cant_unidades))
        return parsed

    @staticmethod
    def verificar_stock_disponible(items_pedido, conn=None):
        """Verifica stock de todos los ítems en una sola consulta."""
        own_conn = False
        if conn is None:
            from Backend.dlb_manager import get_db_connection
            conn = get_db_connection()
            own_conn = True

        if not conn:
            return False, "Error de conexión a la base de datos."

        try:
            cantidades_por_codigo = {}
            for item in items_pedido:
                codigo = item.get("codigo") or item.get("codigo_producto")
                cant = int(item.get("cantidad", 0))
                if codigo and cant > 0:
                    cantidades_por_codigo[codigo] = cantidades_por_codigo.get(codigo, 0) + cant

            if not cantidades_por_codigo:
                return True, "Stock disponible."

            codigos = list(cantidades_por_codigo.keys())
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT codigo, cantidad, descripcion FROM productos WHERE codigo = ANY(%s);",
                    (codigos,)
                )
                rows = {r[0]: (int(r[1] or 0), r[2]) for r in cursor.fetchall()}

            for codigo, cantidad_pedida in cantidades_por_codigo.items():
                if codigo not in rows:
                    return False, f"El producto con código {codigo} no existe en el inventario."
                stock_actual, descripcion = rows[codigo]
                if stock_actual < cantidad_pedida:
                    return (
                        False,
                        f"Stock insuficiente: Pediste {cantidad_pedida} de '{descripcion}', "
                        f"pero solo hay {stock_actual} disponibles."
                    )

            return True, "Stock disponible."

        except Exception as e:
            return False, f"Error al verificar stock: {e}"
        finally:
            if own_conn and conn:
                conn.close()

    @staticmethod
    def descontar_stock_items(cursor, items_pedido):
        """Descuenta de `productos.cantidad` las unidades de cada ítem usando el cursor activo."""
        for item in items_pedido:
            cod_prod = item.get("codigo") or item.get("codigo_producto")
            cant = int(item.get("cantidad", 0))
            if cod_prod and cant > 0:
                cursor.execute(
                    "UPDATE productos SET cantidad = cantidad - %s WHERE codigo = %s;",
                    (cant, cod_prod)
                )


    @staticmethod
    def _acumular_cantidades(items_pedido):
        acumulado = {}
        for item in items_pedido:
            if isinstance(item, (tuple, list)) and len(item) >= 2:
                cod , cant = item[0], int(item[1] or 0)
            else:
                cod = item.get("codigo") or item.get("codigo_producto")
                cant = int(item.get("cantidad", 0))
            if cod and cant > 0:
                acumulado[cod] = acumulado.get(cod, 0) + cant
        return acumulado

    @staticmethod
    def restaurar_stock_items(cursor, items_tuplas):
        """Devuelve a `productos.cantidad` las unidades recibidas como (codigo_producto, cantidad)."""
        for codigo_prod, cantidad_a_devolver in items_tuplas:
            cant = int(cantidad_a_devolver or 0)
            if codigo_prod and cant > 0:
                cursor.execute(
                    "UPDATE productos SET cantidad = cantidad + %s WHERE codigo = %s;",
                    (cant, codigo_prod)
                )

    @staticmethod
    def descontar_stock_items(cursor, items_pedido):
        """Descuenta de productos.cantidad acumulando cantidades repetidas por código."""
        for cod_prod, cant in InventoryLogic._acumular_cantidades(items_pedido).items():
            cursor.execute(
                "UPDATE productos SET cantidad = cantidad - %s WHERE codigo = %s;",
                (cant, cod_prod)
            )

    @staticmethod
    def restaurar_stock_items(cursor, items_tuplas):
        """Devuelve a productos.cantidad acumulando cantidades repetidas por código."""
        for codigo_prod, cant in InventoryLogic._acumular_cantidades(items_tuplas).items():
            cursor.execute(
                "UPDATE productos SET cantidad = cantidad + %s WHERE codigo = %s;",
                (cant, codigo_prod)
            )

    @staticmethod
    def restaurar_stock_por_eliminacion(codigo_pedido, conn=None):
        """
        Restaura el stock de un pedido eliminado o revertido.
        Puede usarse dentro de una transacción existente pasando `conn` o de forma independiente.
        """
        own_conn = False
        if conn is None:
            from Backend.dlb_manager import get_db_connection
            conn = get_db_connection()
            own_conn = True

        if not conn:
            return False

        try:
            with conn.cursor() as cursor:
                items = InventoryLogic.extraer_items_pedido(cursor, codigo_pedido)
                InventoryLogic.restaurar_stock_items(cursor, items)

            if own_conn:
                conn.commit()
            return True

        except Exception as e:
            if own_conn and conn:
                conn.rollback()
            print(f"[LOGIC ERROR] Error al restaurar stock de {codigo_pedido}: {e}")
            return False
        finally:
            if own_conn and conn:
                conn.close()