import os
import sys
import json
import hashlib
import hmac
import time
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import execute_values
from Backend.inventory_logic import InventoryLogic
if getattr(sys, 'frozen', False):
    
    base_dir = sys._MEIPASS
    env_path = os.path.join(base_dir, "Backend", ".env")
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    env_path = os.path.join(base_dir, ".env")

load_dotenv(dotenv_path=env_path)

NEON_DATABASE_URL = os.getenv("DATABASE_URL")

if not NEON_DATABASE_URL:
    raise ValueError(f"¡Error! No se encontró la variable DATABASE_URL en: {env_path}")



def get_db_connection():
    try:
        return psycopg2.connect(
            NEON_DATABASE_URL,
            connect_timeout=5,
            keepalives=1,
            keepalives_idle=30,
            keepalives_interval=10,
            keepalives_count=3,
        )
    except Exception as e:
        print(f"[DB ERROR] Error al conectar con Neon: {e}")
        return None

# verifica el login

def _hash_password(password: str) -> str:
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
    ).hex()
    return f"pbkdf2_sha256${salt}${digest}"


def _verify_password(plain_password: str, stored_password: str) -> bool:
    if not stored_password:
        return False
    if stored_password.startswith("pbkdf2_sha256$"):
        try:
            _, salt, expected_hex = stored_password.split("$", 2)
            actual_hex = hashlib.pbkdf2_hmac(
                "sha256", plain_password.encode("utf-8"), salt.encode("utf-8"), 100_000
            ).hex()
            return hmac.compare_digest(actual_hex, expected_hex)
        except Exception:
            return False
    return hmac.compare_digest(plain_password, stored_password)


def verific_log_in(nombre_usuario, password):
    """Verifica credenciales en la BD soportando contraseñas hasheadas y legado en texto plano."""
    conn = get_db_connection()
    if not conn:
        return None
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT rol, password FROM usuarios WHERE nombre_usuario = %s;",
                (nombre_usuario,)
            )
            resultado = cursor.fetchone()
            if not resultado:
                return None

            rol, stored_pass = resultado[0], resultado[1]
            print(f"[DEBUG AUTH] file={__file__} usuario={nombre_usuario!r} rol_db={rol!r}")
            if _verify_password(password, stored_pass):
                if stored_pass and not stored_pass.startswith("pbkdf2_sha256$"):
                    cursor.execute(
                        "UPDATE usuarios SET password = %s WHERE nombre_usuario = %s;",
                        (_hash_password(password), nombre_usuario)
                    )
                    conn.commit()
                return rol
            return None
    except Exception as e:
        print(f"[DB ERROR] Error al intentar iniciar sesión: {e}")
        return None
    finally:
        conn.close()

# Funciones de la clase record

def register_customer(data):

    conn = get_db_connection()
    if not conn:
        return False

    try:
        cursor = conn.cursor()
        query = """
            INSERT INTO clientes 
            (rif, nombre_negocio, propietario, tel_contacto, tel_compras, direccion_fisica, direccion_fiscal, latitud, longitud , codigo_cliente)
            VALUES 
            (%(rif)s, %(nombre_negocio)s, %(propietario)s, %(tel_contacto)s, %(tel_compras)s, %(direccion_fisica)s, %(direccion_fiscal)s, %(latitud)s, %(longitud)s,%(codigo_cliente)s )
        """
        
        cursor.execute(query, data)
        conn.commit()
        print("[DB LOG] Registro guardado exitosamente.")
        return True

    except Exception as e:
        print(f"[DB ERROR] Error al guardar registro. DETALLE: {e}")
        conn.rollback()
        return False

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# funcion para atualizar modificar desde la base de datos:
def update_customer(data):
    conn = get_db_connection()
    if not conn: return False
    try:
        cursor = conn.cursor()

        query = """
            UPDATE clientes SET 
                nombre_negocio = %(nombre_negocio)s, 
                propietario = %(propietario)s, 
                tel_contacto = %(tel_contacto)s, 
                tel_compras = %(tel_compras)s, 
                direccion_fisica = %(direccion_fisica)s, 
                direccion_fiscal = %(direccion_fiscal)s,
                latitud = %(latitud)s,
                longitud = %(longitud)s,
                codigo_cliente = %(codigo_cliente)s
            WHERE rif = %(rif)s
        """
        cursor.execute(query, data)
        conn.commit()
        return True
    except Exception as e:
        print(f"[DB ERROR] Error al actualizar registro. DETALLE: {e}") 
        conn.rollback()
        return False
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

# Funciones de la clase customers
def search_customers(query_text):
    conn = get_db_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor()

        clean_query = str(query_text or "").strip().upper()
        if not clean_query:
            return None

        q = f"%{clean_query}%"

        cursor.execute("""
            SELECT rif, nombre_negocio, propietario, tel_contacto, tel_compras, direccion_fiscal, direccion_fisica, latitud, longitud , codigo_cliente 
            FROM clientes 
            WHERE UPPER(TRIM(rif)) LIKE %s OR UPPER(TRIM(nombre_negocio)) LIKE %s
            ORDER BY nombre_negocio ASC
            LIMIT 1
        """, (q, q))

        row = cursor.fetchone()
        if row:

            return {
                "rif": row[0],
                "nombre_negocio": row[1],
                "propietario": row[2],
                "tel_contacto": row[3],
                "tel_compras": row[4],
                "dir_fiscal": row[5],
                "direccion_fisica": row[6], 
                "latitud": row[7],          
                "longitud": row[8],
                "codigo_cliente": row[9] or ""       
            }
        return None
    except Exception as e:
        print(f"[DB ERROR] Error al buscar cliente: {e}")
        return None
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def delete_customer_db(rif):
    conn = get_db_connection()
    if not conn: return False
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM clientes WHERE rif = %s", (rif,))
        conn.commit()
        return True
    except Exception as e:
        print(f"[DB ERROR] Error al eliminar: {e}")
        conn.rollback()
        return False
    finally:
        if cursor: cursor.close()
        if conn: conn.close()
    

def get_all_customers():
    """Trae todos los clientes registrados en la base de datos."""
    conn = get_db_connection()
    if not conn:
        return []

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    rif, 
                    nombre_negocio, 
                    propietario, 
                    tel_contacto, 
                    tel_compras, 
                    direccion_fisica, 
                    direccion_fiscal, 
                    latitud, 
                    longitud,
                    codigo_cliente 
                FROM clientes 
                ORDER BY nombre_negocio ASC;
            """)
            rows = cursor.fetchall()

            customers = []
            for row in rows:
                customers.append({
                    "rif": str(row[0] or "").strip(),
                    "nombre_negocio": str(row[1] or "").strip(),
                    "propietario": row[2],
                    "tel_contacto": row[3],
                    "tel_compras": row[4],
                    "direccion_fisica": row[5],
                    "dir_fiscal": row[6],
                    "latitud": row[7],
                    "longitud": row[8],
                    "codigo_cliente": row[9] if len(row) > 9 and row[9] else ""
                })
            return customers
    except Exception as e:
        print(f"Error al obtener los clientes: {e}")
        return []
    finally:
        conn.close()


def get_orders_by_client(cliente_rif, user_role=None, username=None):
    """Obtiene los pedidos de un cliente. Si es vendedor, solo retorna los creados por su usuario."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn: return []
        cursor = conn.cursor()

        role = str(user_role).strip().lower() if user_role else ""
        user = str(username).strip() if username else ""

        # Admin y Owner ven todos los pedidos
        if role in ["admin", "owner"]:
            query_pedidos = """
                SELECT codigo_pedido, fecha, estado, eta, total, referencia, vendedor 
                FROM pedidos 
                WHERE cliente_rif = %s 
                ORDER BY fecha DESC, codigo_pedido DESC;
            """
            cursor.execute(query_pedidos, (cliente_rif,))
        else:
            # Vendedor: aislamiento estricto por nombre de usuario
            query_pedidos = """
                SELECT codigo_pedido, fecha, estado, eta, total, referencia, vendedor 
                FROM pedidos 
                WHERE cliente_rif = %s AND LOWER(TRIM(vendedor)) = LOWER(TRIM(%s)) 
                ORDER BY fecha DESC, codigo_pedido DESC;
            """
            cursor.execute(query_pedidos, (cliente_rif, user))

        filas_pedidos = cursor.fetchall()

        codigos_pedidos = [fila[0] for fila in filas_pedidos]
        detalles_por_pedido = {cod: [] for cod in codigos_pedidos}

        if codigos_pedidos:
            query_detalles = """
                SELECT d.codigo_pedido, d.codigo_producto, p.descripcion, d.cantidad,
                       d.precio_unitario, d.subtotal, COALESCE(p.unidades_por_paquete, 1),
                       p.costo, COALESCE(p.precio_bs, 0.0)
                FROM detalles_pedido d
                JOIN productos p ON d.codigo_producto = p.codigo
                WHERE d.codigo_pedido = ANY(%s);
            """
            cursor.execute(query_detalles, (codigos_pedidos,))
            for det in cursor.fetchall():
                detalles_por_pedido.setdefault(det[0], []).append(det[1:])

        pedidos = []
        tasa_bcv = get_tasa_bcv_db() or 0.0

        for fila in filas_pedidos:
            codigo_pedido = fila[0]
            filas_detalles = detalles_por_pedido.get(codigo_pedido, [])

            items = []
            total_pedido_calculado = 0.0

            for det in filas_detalles:
                p_cant = det[2]
                precio_paquete = float(det[3])
                u_por_paq = det[5] if det[5] else 1

                paquetes = p_cant // u_por_paq
                sueltas = p_cant % u_por_paq
                precio_suelta = (precio_paquete / u_por_paq) if u_por_paq > 0 else precio_paquete

                subtotal_item = (paquetes * precio_paquete) + (sueltas * precio_suelta)
                total_pedido_calculado += subtotal_item

                p_bs = float(det[7]) if det[7] is not None else 0.0
                if p_bs == 0.0 and tasa_bcv > 0:
                    p_bs = precio_paquete * tasa_bcv

                items.append({
                    "codigo_producto": det[0],
                    "producto": det[1],
                    "cantidad": p_cant,
                    "precio_unitario": precio_paquete,
                    "subtotal": subtotal_item,
                    "unidades_por_paquete": u_por_paq,
                    "costo": float(det[6]) if det[6] is not None else 0.0,
                    "precio_bs": p_bs,
                })

            pedidos.append({
                "codigo": codigo_pedido,
                "fecha": fila[1].strftime('%Y-%m-%d') if fila[1] else "",
                "estado": fila[2],
                "eta": str(fila[3]) if fila[3] else "",
                "total": f"{total_pedido_calculado:.2f}",
                "referencia": fila[5] if fila[5] else "Sin referencia",
                "vendedor": fila[6],
                "items": items,
            })

        return pedidos

    except Exception as e:
        print(f"[DB ERROR] Error al obtener pedidos por cliente: {e}")
        return []
    finally:
        if cursor: cursor.close()
        if conn: conn.close()


def get_all_orders(user_role=None, username=None):
    """Consulta general de la tabla pedidos con aislamiento por vendedor."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn: return []
        cursor = conn.cursor()

        role = str(user_role).strip().lower() if user_role else ""
        user = str(username).strip() if username else ""

        # Si no se envía rol (llamada global) o el rol es admin/owner, trae todo
        if not role or role in ["admin", "owner"]:
            query = """
                SELECT codigo_pedido, cliente_rif, fecha, estado, eta, total, referencia, vendedor
                FROM pedidos
                ORDER BY fecha DESC, codigo_pedido DESC;
            """
            cursor.execute(query)
        else:
            query = """
                SELECT codigo_pedido, cliente_rif, fecha, estado, eta, total, referencia, vendedor
                FROM pedidos
                WHERE LOWER(TRIM(vendedor)) = LOWER(TRIM(%s))
                ORDER BY fecha DESC, codigo_pedido DESC;
            """
            cursor.execute(query, (user,))

        filas = cursor.fetchall()
        return [{
            "codigo": f[0],
            "codigo_pedido": f[0],  # Soporte para ambas llaves ("codigo" y "codigo_pedido")
            "cliente_rif": f[1],
            "fecha": f[2].strftime('%Y-%m-%d') if hasattr(f[2], 'strftime') else str(f[2] or ""),
            "estado": f[3],
            "eta": str(f[4]) if f[4] else "",
            "total": f"{f[5]:.2f}" if f[5] else "0.00",
            "referencia": f[6] if f[6] else "Sin referencia",
            "vendedor": f[7]
        } for f in filas]

    except Exception as e:
        print(f"[DB ERROR] Error al obtener la lista general de pedidos: {e}")
        return []
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

# Funciones de Orders

def delete_order(order_code):
    """Elimina un pedido y revierte el stock de forma atómica en una sola transacción."""
    conn = get_db_connection()
    if not conn:
        return False, "Error de conexión con la base de datos."

    try:
        with conn.cursor() as cursor:
            # 1. Borra los detalles usando 'codigo_pedido' y retorna los ítems borrados
            cursor.execute("""
                DELETE FROM detalles_pedido 
                WHERE codigo_pedido = %s 
                RETURNING codigo_producto, cantidad;
            """, (order_code,))
            
            items_eliminados = cursor.fetchall()

            # Si la lista viene vacía, el pedido ya fue procesado o eliminado por un clic previo
            if not items_eliminados:
                items_eliminados = InventoryLogic.extraer_items_pedido(cursor, order_code)

            InventoryLogic.restaurar_stock_items(cursor, items_eliminados)
            cursor.execute("DELETE FROM pedidos WHERE codigo_pedido = %s;", (order_code,))

        conn.commit()
        return True, "Pedido eliminado y mercancía devuelta al inventario correctamente."

    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] Error al eliminar pedido: {e}")
        return False, f"Error al eliminar el pedido: {e}"
    finally:
        conn.close()

def get_product_by_code(product_code):
    """Busca un producto en la base de datos por su código incluyendo unidades por paquete y precio en Bs."""
    conn = get_db_connection()
    if not conn: return None
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT codigo, descripcion, costo, COALESCE(unidades_por_paquete, 1), 
                       COALESCE(precio_oferta, 0.0), COALESCE(precio_bs, 0.0), cantidad 
                FROM productos WHERE codigo = %s;
            """, (product_code,))
            row = cursor.fetchone()
            if row:
                return {
                    "codigo": row[0], 
                    "descripcion": row[1], 
                    "costo": row[2] if row[2] is not None else 0.0,
                    "unidades_por_paquete": row[3],
                    "precio_oferta": float(row[4]) if row[4] is not None else 0.0,
                    "precio_bs": float(row[5]) if row[5] is not None else 0.0,
                    "cantidad": row[6]
                }
            return None
    except Exception as e:
        print(f"Error al buscar producto: {e}")
        return None
    finally:
        conn.close()

def _insert_detalls_pedido(cursor, order_code, items_list):
    if not items_list:
        return

    values = [
        (
            order_code,
            item.get("codigo") or item.get("codigo_producto"),
            int(item.get("cantidad", 1)),
            float(item.get("precio") or item.get("precio_unitario") or 0.0),
            float(item.get("total") or item.get("subtotal") or 0.0),
        )
        for item in items_list
    ]

    execute_values(
        cursor,
        """
        INSERT INTO detalles_pedido (codigo_pedido, codigo_producto, cantidad, precio_unitario, subtotal)
        VALUES %s;
        """,
        values,
    )


def create_order(order_code, client_rif, seller, total_amount, reference, items_list):
    """Guarda el pedido en 'pedidos' y en 'detalles_pedido', descontando el inventario."""
    conn = get_db_connection()
    if not conn:
        return False, "Error de conexión con la base de datos"

    try:
        ok_stock, msg_stock = InventoryLogic.verificar_stock_disponible(items_list, conn=conn)
        if not ok_stock:
            return False, msg_stock

        with conn.cursor() as cursor:
            items_json = json.dumps(items_list)
            cursor.execute(
                """
                INSERT INTO pedidos (codigo_pedido, cliente_rif, fecha, estado, total, referencia, vendedor, items)
                VALUES (%s, %s, CURRENT_DATE, 'PENDIENTE', %s, %s, %s, %s);
                """,
                (order_code, client_rif, total_amount, reference, seller, items_json)
            )
            _insert_detalls_pedido(cursor, order_code, items_list)
            InventoryLogic.descontar_stock_items(cursor, items_list)

        conn.commit()

        return True, f"¡Pedido #{order_code} guardado con éxito!"

    except Exception as error:
        conn.rollback()
        return False, f"Error en BD: {str(error)}"
    finally:
        conn.close()
        



def search_products(query):
    """Busca productos por código o descripción que coincidan parcialmente y estén activos."""
    conn = get_db_connection()
    if not conn: return []
    try:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT codigo, descripcion, costo, precio_oferta, COALESCE(precio_bs, 0.0), COALESCE(unidades_por_paquete, 1), cantidad
                FROM productos 
                WHERE (codigo ILIKE %s OR descripcion ILIKE %s)
                  AND COALESCE(activo, TRUE) = TRUE 
                LIMIT 15;
            """, (f"%{query}%", f"%{query}%"))
            rows = cursor.fetchall()
            return [{
                "codigo": r[0], 
                "descripcion": r[1], 
                "costo": float(r[2]) if r[2] is not None else 0.0,
                "precio_oferta": float(r[3]) if r[3] is not None else 0.0,
                "precio_bs": float(r[4]) if r[4] is not None else 0.0,
                "unidades_por_paquete": r[5],
                "cantidad": r[6]
            } for r in rows]
    except Exception as e:
        print(f"Error al buscar productos: {e}")
        return []
    finally:
        conn.close()

    

def update_order(order_code, total, reference, orders_items):
    """Actualiza referencia, total, JSON de items y detalles, reajustando el inventario de forma segura."""
    conn = get_db_connection()
    if not conn:
        return False, "Error de conexión con la base de datos."

    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT codigo_pedido FROM pedidos WHERE codigo_pedido = %s FOR UPDATE;", (order_code,))
            if not cursor.fetchone():
                return False, "El pedido no existe o fue eliminado previamente."

            cursor.execute("""
                DELETE FROM detalles_pedido
                WHERE codigo_pedido = %s
                RETURNING codigo_producto, cantidad;
            """, (order_code,))
            old_items = cursor.fetchall()
            InventoryLogic.restaurar_stock_items(cursor, old_items)

            ok_stock, msg_stock = InventoryLogic.verificar_stock_disponible(orders_items, conn=conn)
            if not ok_stock:
                conn.rollback()
                return False, msg_stock

            _insert_detalls_pedido(cursor, order_code, orders_items)
            InventoryLogic.descontar_stock_items(cursor, orders_items)

            items_json = json.dumps(orders_items)
            cursor.execute(
                """
                UPDATE pedidos
                SET total = %s, referencia = %s, items = %s
                WHERE codigo_pedido = %s;
                """,
                (total, reference, items_json, order_code)
            )

        conn.commit()
        return True, "Pedido actualizado y stock reajustado con éxito."

    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] Error al actualizar el pedido: {e}")
        return False, f"Error al modificar el pedido: {e}"
    
    finally:
        conn.close()

# funcion para revertir pedido solo admin de orders: 

def revert_delivered_order(order_code):
    """Cambia el estado de un pedido a PENDIENTE sin modificar el inventario."""
    conn = get_db_connection()
    if not conn:
        return False, "Error de conexión con la base de datos."

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE pedidos SET estado = 'PENDIENTE' WHERE codigo_pedido = %s;",
                (order_code,)
            )
        conn.commit()

        return True, f"Pedido #{order_code} devuelto a PENDIENTE."

    except Exception as error:
        if conn:
            conn.rollback()

        return False, f"Error al revertir pedido: {str(error)}"
    
    finally:
        if conn:
            conn.close()

# Funciones de la clase deliveries

def get_all_deliveries(user_role=None, username=None):
    """Obtiene entregas aplicando filtro estricto por rol y repartidor/vendedor asignado."""
    conn = get_db_connection()
    if not conn:
        return []

    try:
        with conn.cursor() as cursor:
            role = str(user_role).strip().lower() if user_role else ""
            
            if isinstance(username, dict):
                user = str(username.get("nombre_usuario") or username.get("nombre") or "").strip()
            else:
                user = str(username or "").strip()

            sql_filtro_7_dias = "AND NOT (UPPER(TRIM(p.estado)) = 'ENTREGADO' AND p.fecha < CURRENT_DATE - INTERVAL '7 days')"

            if not role or role in ["admin", "owner"]:
                # Admin y Owner ven TODOS los pedidos no cancelados
                query = f"""
                    SELECT
                       p.codigo_pedido, c.nombre_negocio, c.tel_contacto, 
                       c.direccion_fisica, c.direccion_fiscal, p.fecha, 
                       COALESCE(p.eta::text, 'Por asignar') AS hora_estimada, 
                       p.estado, p.total, c.latitud, c.longitud, 
                       p.items, p.vendedor, p.cliente_rif, p.repartidor,
                       c.propietario
                    FROM pedidos p
                    LEFT JOIN clientes c ON p.cliente_rif = c.rif
                    WHERE p.estado != 'CANCELADO'
                      {sql_filtro_7_dias}
                    ORDER BY p.fecha DESC, p.codigo_pedido DESC;
                """
                cursor.execute(query)
            elif role in ["delivery", "repartidor"]:
                # Repartidor ve solo los pedidos asignados a su usuario
                query = f"""
                    SELECT
                       p.codigo_pedido, c.nombre_negocio, c.tel_contacto, 
                       c.direccion_fisica, c.direccion_fiscal, p.fecha, 
                       COALESCE(p.eta::text, 'Por asignar') AS hora_estimada, 
                       p.estado, p.total, c.latitud, c.longitud, 
                       p.items, p.vendedor, p.cliente_rif, p.repartidor,
                       c.propietario
                    FROM pedidos p
                    LEFT JOIN clientes c ON p.cliente_rif = c.rif
                    WHERE p.estado != 'CANCELADO' 
                      AND LOWER(TRIM(p.repartidor)) = LOWER(TRIM(%s))
                      {sql_filtro_7_dias}
                    ORDER BY p.fecha DESC, p.codigo_pedido DESC;
                """
                cursor.execute(query, (user,))
            else:
                # Vendedor y otros roles ven los pedidos creados por ellos o asignados
                query = f"""
                    SELECT
                       p.codigo_pedido, c.nombre_negocio, c.tel_contacto, 
                       c.direccion_fisica, c.direccion_fiscal, p.fecha, 
                       COALESCE(p.eta::text, 'Por asignar') AS hora_estimada, 
                       p.estado, p.total, c.latitud, c.longitud, 
                       p.items, p.vendedor, p.cliente_rif, p.repartidor,
                       c.propietario
                    FROM pedidos p
                    LEFT JOIN clientes c ON p.cliente_rif = c.rif
                    WHERE p.estado != 'CANCELADO' 
                      AND (LOWER(TRIM(p.vendedor)) = LOWER(TRIM(%s)) OR LOWER(TRIM(p.repartidor)) = LOWER(TRIM(%s)))
                      {sql_filtro_7_dias}
                    ORDER BY p.fecha DESC, p.codigo_pedido DESC;
                """
                cursor.execute(query, (user, user))

            rows = cursor.fetchall()

            entregas = []
            for row in rows:
                raw_items = row[11]
                items_list = json.loads(raw_items) if isinstance(raw_items, str) else (raw_items or [])

                resumen_list = [f"{it.get('cantidad', 1)}x {it.get('producto') or it.get('descripcion') or 'Producto'}" for it in items_list]
                resumen_texto = ", ".join(resumen_list) if resumen_list else "Sin productos"

                entregas.append({
                    "codigo_pedido": row[0],
                    "nombre_negocio": row[1] or "Cliente no registrado",
                    "tel_contacto": row[2] or "N/A",
                    "direccion_fisica": row[3] or "Sin dirección",
                    "direccion_fiscal": row[4] or "Sin dirección fiscal",
                    "fecha": row[5].strftime('%Y-%m-%d') if hasattr(row[5], 'strftime') else str(row[5] or ""),
                    "hora_estimada": row[6],
                    "estado": str(row[7]).upper(),
                    "total": float(row[8]) if row[8] is not None else 0.0,
                    "latitud": row[9],
                    "longitud": row[10],
                    "resumen_productos": resumen_texto,
                    "vendedor": row[12] or "N/A",
                    "cliente_rif": row[13] or "N/A",
                    "repartidor": row[14] or "Sin Asignar",
                    "propietario": row[15] or "N/A",
                    "items": items_list
                })
            return entregas
        
    except Exception as e:
        print(f"[DB ERROR] Error al obtener entregas: {e}")
        return []
    finally:
        if conn:
            conn.close()



def update_order_status(order_code, new_status):
    """Actualiza el estado de un pedido (ej: 'Entregado', 'Pendiente')."""
    conn = get_db_connection()
    if not conn:
        return False
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE pedidos SET estado = %s WHERE codigo_pedido = %s;", (new_status, order_code))
            conn.commit()
            return True
    except Exception as e:

        print(f"[DB ERROR] Error al actualizar estado del pedido: {e}")
        if conn: conn.rollback()
        return False
    finally:
        if conn: conn.close()


def assign_delivery_to_order(order_code, delivery_id, delivery_name, zone=""):
    """Asigna repartidor, zona y actualiza el estado a 'EN RUTA' si estaba en PENDIENTE."""
    conn = get_db_connection()
    if not conn:
        return False, "Error de conexión a la base de datos."
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE pedidos 
                SET id_repartidor = %s, 
                    repartidor = %s, 
                    zona_entrega = %s,
                    estado = CASE WHEN UPPER(TRIM(estado)) = 'PENDIENTE' THEN 'EN RUTA' ELSE estado END
                WHERE codigo_pedido = %s;
            """, (delivery_id, delivery_name, zone, order_code))
            conn.commit()
            return True, "Repartidor asignado correctamente."
    except Exception as e:
        print(f"[DB ERROR] Error al asignar delivery: {e}")
        if conn: conn.rollback()
        return False, f"Error al asignar repartidor: {e}"
    finally:
        if conn: conn.close()

def get_orders_by_user_history(username, role):
    """Obtiene el historial de pedidos de un usuario filtrando según su rol (vendedor o delivery)."""
    conn = get_db_connection()
    if not conn:
        return []
    try:
        with conn.cursor() as cursor:
            role_str = str(role).strip().lower() if role else ""
            user_str = str(username).strip() if username else ""

            if role_str in ["delivery", "repartidor"]:
                # Filtra por la columna 'repartidor' cuando es Delivery
                query = """
                    SELECT p.codigo_pedido, COALESCE(c.nombre_negocio, 'Cliente N/A') AS cliente, 
                           p.fecha, p.estado, p.total, p.vendedor
                    FROM pedidos p
                    LEFT JOIN clientes c ON p.cliente_rif = c.rif
                    WHERE LOWER(TRIM(p.repartidor)) = LOWER(TRIM(%s))
                    ORDER BY p.fecha DESC, p.codigo_pedido DESC;
                """
            else:
                # Filtra por la columna 'vendedor' para el resto de roles
                query = """
                    SELECT p.codigo_pedido, COALESCE(c.nombre_negocio, 'Cliente N/A') AS cliente, 
                           p.fecha, p.estado, p.total, p.vendedor
                    FROM pedidos p
                    LEFT JOIN clientes c ON p.cliente_rif = c.rif
                    WHERE LOWER(TRIM(p.vendedor)) = LOWER(TRIM(%s))
                    ORDER BY p.fecha DESC, p.codigo_pedido DESC;
                """

            cursor.execute(query, (user_str,))
            rows = cursor.fetchall()

            return [{
                "codigo": r[0],
                "cliente": r[1],
                "fecha": r[2].strftime('%Y-%m-%d') if hasattr(r[2], 'strftime') else str(r[2] or ""),
                "estado": str(r[3]).upper(),
                "total": float(r[4]) if r[4] is not None else 0.0,
                "vendedor": r[5] or "N/A"
            } for r in rows]

    except Exception as e:
        print(f"[DB ERROR] Error al obtener historial del usuario {username}: {e}")
        return []
    finally:
        if conn:
            conn.close()

# funciones de inventory
 
def get_all_products():
    conn = None
    cursor = None

    try:

        conn = get_db_connection()
        if not conn:
            return []
            
        cursor = conn.cursor()

        query = """
            SELECT codigo, descripcion, cantidad, costo, precio_bs, precio_oferta, unidades_por_paquete 
            FROM productos 
            WHERE COALESCE(activo, TRUE) = TRUE 
            ORDER BY codigo ASC;
        """

        cursor.execute(query)
        filas = cursor.fetchall()

        productos = []
        for fila in filas:
            cant_total = fila[2]
            u_paq = fila[6] if (len(fila) > 6 and fila[6] and fila[6] > 0) else 1
            
            paquetes = cant_total // u_paq
            sueltas = cant_total % u_paq

            productos.append({
                "codigo": fila[0],
                "descripcion": fila[1],
                "cantidad": cant_total,
                "costo": float(fila[3]),
                "precio_bs": float(fila[4]) if fila[4] is not None else 0.0,
                "precio_oferta": float(fila[5]) if fila[5] is not None else 0.0,
                "unidades_por_paquete": u_paq,
                "stock_paquetes": paquetes,
                "unidades_sueltas": sueltas
            })
            
        return productos

    except Exception as e:
        print(f"[DB ERROR] Error al obtener productos: {e}")
        return []
    finally:
        if cursor: cursor.close()
        if conn: conn.close()



def delete_product(codigo):
    """Elimina físicamente el producto si no tiene pedidos asociados; de lo contrario, aplica borrado lógico."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Error de conexión con la base de datos."
        
        cursor = conn.cursor()
        

        cursor.execute("SELECT COUNT(*) FROM detalles_pedido WHERE codigo_producto = %s;", (codigo,))
        pedidos_asociados = cursor.fetchone()[0]

        if pedidos_asociados == 0:
            
            cursor.execute("DELETE FROM productos WHERE codigo = %s;", (codigo,))
            conn.commit()
            return True, "Producto eliminado por completo de la base de datos."
        else:
            
            cursor.execute("UPDATE productos SET activo = FALSE WHERE codigo = %s;", (codigo,))
            conn.commit()
            return True, "El producto tiene historial de ventas. Se desactivó del catálogo para proteger los registros."

    except Exception as e:
        print(f"[DB ERROR] Error al eliminar producto: {e}")
        if conn:
            conn.rollback()
        return False, f"Error al eliminar: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def get_effective_price(product_dict):
    """
    Retorna el precio de venta final a aplicar.
    Si existe un precio_oferta mayor a 0, este sustituye al precio regular.
    """
    precio_oferta = product_dict.get('precio_oferta', 0.0)
    costo_regular = product_dict.get('costo', 0.0)
    
    if precio_oferta > 0 and precio_oferta < costo_regular:
        return precio_oferta
    return costo_regular

# Funciones Adicionales 
    
def insert_product(codigo, descripcion, cantidad, costo, precio_bs="0.0", precio_oferta="0.0", unidades_por_paquete=1):
    """Inserta un nuevo producto o suma la cantidad si el código ya existe."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn: return False
        cursor = conn.cursor()
        
        query = """
            INSERT INTO productos (codigo, descripcion, cantidad, costo, precio_bs, precio_oferta, unidades_por_paquete) 
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (codigo) DO UPDATE SET
                cantidad = productos.cantidad + EXCLUDED.cantidad,
                descripcion = EXCLUDED.descripcion,
                costo = EXCLUDED.costo,
                precio_bs = EXCLUDED.precio_bs,
                precio_oferta = EXCLUDED.precio_oferta,
                unidades_por_paquete = EXCLUDED.unidades_por_paquete;
        """
        cursor.execute(query, (codigo, descripcion, cantidad, costo, precio_bs, precio_oferta, unidades_por_paquete))
        conn.commit()
        return True
        
    except Exception as e:
        print(f"[DB ERROR] Error al insertar/sumar producto: {e}")
        if conn: conn.rollback()
        return False
    finally:
        if cursor: cursor.close()
        if conn: conn.close()


def update_product(codigo, desc, cant, costo , precio_bs = "0.0" , precio_oferta = "0.0", unidades_por_paquete = 1):
    """Actualiza los datos de un producto existente."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn: return False
        cursor = conn.cursor()
        query = """
            UPDATE productos 
            SET descripcion = %s, cantidad = %s, costo = %s, precio_bs = %s, precio_oferta = %s, unidades_por_paquete = %s
            WHERE codigo = %s;
        """
        cursor.execute(query, (desc, cant, costo, precio_bs, precio_oferta , unidades_por_paquete, codigo))
        conn.commit()
        return True
    except Exception as e:
        print(f"[DB ERROR] Error al actualizar producto: {e}")
        return False
    finally:
        if cursor: cursor.close()
        if conn: conn.close()


def deduct_stock_on_order(codigo, unidades_vendidas):
    """
    Descuento automático al concretar un pedido.
    Si se vende 1 paquete de 12 unid, se pasa unidades_vendidas = 12.
    """
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn: return False
        cursor = conn.cursor()
        query = "UPDATE productos SET cantidad = GREATEST(0, cantidad - %s) WHERE codigo = %s;"
        cursor.execute(query, (unidades_vendidas, codigo))
        conn.commit()
        return True
    except Exception as e:
        print(f"[DB ERROR] Error al descontar stock: {e}")
        return False
    finally:
        if cursor: cursor.close()
        if conn: conn.close()


def get_users():
    """Obtiene todos los usuarios de la base de datos excluyendo la contraseña."""
    conn = get_db_connection()
    if not conn:
        return []
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
            SELECT id, nombre_usuario, rol, password, cedula, telefono, direccion, foto_url 
            FROM usuarios 
            ORDER BY id ASC
            """)
            return cursor.fetchall()
    except Exception as e:
        print(f"[DB ERROR] Error al obtener usuarios: {e}")
        return []
    finally:
        conn.close()

def update_user_role(user_id, nuevo_rol):
    """Actualiza el rol de un usuario específico en la base de datos."""
    conn = get_db_connection()
    if not conn:
        return False
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE usuarios SET rol = %s WHERE id = %s;", (nuevo_rol, user_id))
            conn.commit()
            return True
    except Exception as e:
        print(f"[DB ERROR] Error al actualizar rol de usuario: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def update_user_password(user_id, nueva_password):
    """Actualiza la contraseña de un usuario en la BD usando hash seguro."""
    conn = get_db_connection()
    if not conn:
        return False
    try:
        hashed_pass = _hash_password(nueva_password)
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE usuarios SET password = %s WHERE id = %s;",
                (hashed_pass, user_id),
            )
            conn.commit()
            return True
    except Exception as e:
        print(f"[DB ERROR] Error al actualizar contraseña de usuario: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def register_user(nombre_usuario, password, rol, cedula, telefono, direccion, foto_url):
    """Registra un nuevo usuario en la base de datos con contraseña hasheada."""
    conn = get_db_connection()
    if not conn:
        return False, "Error de conexión"
    try:
        hashed_pass = _hash_password(password)
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO usuarios (nombre_usuario, password, rol ,cedula, telefono, direccion, foto_url) VALUES (%s, %s, %s, %s, %s, %s, %s);",
                (nombre_usuario, hashed_pass, rol, cedula, telefono, direccion, foto_url)
            )
            conn.commit()
            _cache_invalidate("sellers_")
            return True, "Usuario registrado con éxito."
    except Exception as e:
        print(f"[DB ERROR] Error al registrar usuario: {e}")
        conn.rollback()
        return False, "El usuario ya existe o hubo un error."
    finally:
        conn.close()


def delete_user(user_id):
    """Elimina un usuario por su ID."""
    conn = get_db_connection()
    if not conn:
        return False
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM usuarios WHERE id = %s;", (user_id,))
            conn.commit()
            _cache_invalidate("sellers_")
            return True
    except Exception as e:
        print(f"[DB ERROR] Error al eliminar usuario: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def update_user_role(user_id, nuevo_rol):
    """Actualiza el rol de un usuario específico en la base de datos."""
    conn = get_db_connection()
    if not conn:
        return False
    try:

        with conn.cursor() as cursor:
            cursor.execute("UPDATE usuarios SET rol = %s WHERE id = %s;", (nuevo_rol, user_id))
            conn.commit()
            _cache_invalidate("sellers_")
            return True
    except Exception as e:
        print(f"[DB ERROR] Error al actualizar rol de usuario: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

# Funciones de Seguridad:


   

def is_system_locked():
    cached = _cache_get("sys_lock")
    if cached is not None:
        return cached
    conn = get_db_connection()
    if not conn:

        return False
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT sistema_bloqueado FROM configuracion_sistema WHERE id = 1;")
            resultado = cursor.fetchone()
            locked = bool(resultado[0]) if resultado else False
            _cache_set("sys_lock", locked, ttl=3.0)
            return locked
    except Exception as e:
        print(f"[DB ERROR] Error al consultar el bloqueo del sistema: {e}")
        return False
    finally:
        conn.close()


def lock_system_db(status=True):
    """Actualiza la bandera de bloqueo en Neon (True para bloquear, False para desbloquear)."""
    conn = get_db_connection()
    if not conn:
        print(f"[DEBUG LOCK] lock_system_db({status}) -> sin conexión")
        return False
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE configuracion_sistema SET sistema_bloqueado = %s WHERE id = 1;",
                (status,)
            )
            conn.commit()
            _cache_invalidate("sys_lock")
            print(f"[DEBUG LOCK] lock_system_db({status}) -> commit OK en id=1")
            return True
    except Exception as e:
        print(f"[DB ERROR] Error al actualizar estado de bloqueo: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_tasa_bcv_db():
    """Obtiene la tasa de cambio guardada en la base de datos."""
    cached = _cache_get("tasa_bcv")
    if cached is not None:
        return cached
    conn = get_db_connection()
    if not conn:
        return None
    try:
        with conn.cursor() as cursor:

            cursor.execute("SELECT tasa_cambio FROM configuracion_sistema WHERE id = 1;")
            resultado = cursor.fetchone()
            tasa = float(resultado[0]) if (resultado and resultado[0]) else None
            if tasa is not None:
                _cache_set("tasa_bcv", tasa, ttl=30.0)
            return tasa
    except Exception as e:
        print(f"[DB ERROR] Error al consultar la tasa de cambio: {e}")
        return None
    finally:
        conn.close()

def update_tasa_bcv_db(tasa):
    """Actualiza la tasa de cambio en la base de datos."""
    conn = get_db_connection()
    if not conn:
        return False
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE configuracion_sistema SET tasa_cambio = %s WHERE id = 1;",
                (tasa,)
            )
            conn.commit()
            _cache_invalidate("tasa_bcv")
            return True
    except Exception as e:
        print(f"[DB ERROR] Error al actualizar la tasa de cambio: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_order_items_details(order_code):
    """Obtiene el desglose de productos respetando el precio histórico del pedido."""
    conn = get_db_connection()
    if not conn: return []
    try:
        tasa_bcv = get_tasa_bcv_db() or 0.0
        with conn.cursor() as cursor:
           
            cursor.execute("""
                SELECT p.descripcion, d.cantidad, d.precio_unitario, d.subtotal, COALESCE(p.unidades_por_paquete, 1), COALESCE(p.precio_bs, 0.0)
                FROM detalles_pedido d
                JOIN productos p ON d.codigo_producto = p.codigo
                WHERE d.codigo_pedido = %s;
            """, (order_code,))
            rows = cursor.fetchall()
            
            resultado = []
            for r in rows:
                precio_u = float(r[2]) if r[2] is not None else 0.0
                p_bs = float(r[5]) if r[5] is not None else 0.0
                if p_bs == 0.0 and tasa_bcv > 0:
                    p_bs = precio_u * tasa_bcv

                resultado.append({
                    "descripcion": r[0],
                    "cantidad": r[1],
                    "costo": precio_u,
                    "precio_unitario": float(r[3]) if r[3] is not None else 0.0,
                    "subtotal": float(r[3]) if r[3] is not None else 0.0,
                    "unidades_por_paquete": r[4],
                    "precio_bs": p_bs  
                })
            return resultado
    except Exception as e:
        print(f"[DB ERROR] Error al obtener detalles del pedido con costo: {e}")
        return []
    finally:
        if conn: conn.close()


def save_order(cursor, codigo_pedido, cliente_rif, total, items_list, referencia, vendedor):
    items_json = json.dumps(items_list)
    query = """
        INSERT INTO pedidos (codigo_pedido, cliente_rif, total, items, referencia, vendedor)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    cursor.execute(query, (codigo_pedido, cliente_rif, total, items_json, referencia, vendedor))


def get_order_with_items(order_code):
    """Obtiene el pedido decodificando el JSON de items por índice de tupla."""
    conn = get_db_connection()
    if not conn:
        return None

    try:
        cursor = conn.cursor()
        query = "SELECT codigo_pedido, cliente_rif, fecha, estado, total, items, referencia, vendedor FROM pedidos WHERE codigo_pedido = %s"
        cursor.execute(query, (order_code,))
        pedido = cursor.fetchone()

        if pedido:
            items_raw = pedido[5]  # Posición 5 correspondiente a 'items'
            items_list = json.loads(items_raw) if isinstance(items_raw, str) else (items_raw or [])
            
            return {
                "codigo_pedido": pedido[0],
                "cliente_rif": pedido[1],
                "fecha": pedido[2],
                "estado": pedido[3],
                "total": pedido[4],
                "items": items_list,
                "referencia": pedido[6],
                "vendedor": pedido[7]
            }
        return None
    except Exception as e:
        print(f"[DB ERROR] Error al obtener el pedido: {e}")
        return None
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def _parse_version_tuple(version_str: str) -> tuple:
    """Convierte cadenas como '1.1.2' o 'v1.2.0' en tuplas numéricas para comparar versiones."""
    if not version_str:
        return (0, 0, 0)
    parts = []
    for piece in str(version_str).strip().lstrip("vV").split("."):
        digits = "".join(ch for ch in piece if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def check_for_updates(current_version: str):
    """
    Consulta la última fila de `app_updates` en Neon y compara con `current_version`.
    Retorna un diccionario con `version`, `download_url`, `obligatoria` y `notas` si hay
    una versión más nueva con enlace válido, o `None` si no hay actualización.
    """
    conn = get_db_connection()
    if not conn:
        return None

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT version, download_url, obligatoria, notas
                FROM app_updates
                ORDER BY "if" DESC
                LIMIT 1
                """
            )
            row = cursor.fetchone()
            if not row:
                return None

            latest_ver, download_url, obligatoria, notas = row[0], row[1], bool(row[2]), row[3] or ""
            clean_url = str(download_url).strip() if download_url else ""
            if not clean_url:
                return None

            if _parse_version_tuple(latest_ver) > _parse_version_tuple(current_version):
                return {
                    "version": str(latest_ver).strip(),
                    "download_url": clean_url,
                    "obligatoria": obligatoria,
                    "notas": str(notas).strip(),
                }
            return None
    except Exception as e:
        print(f"[DB ERROR] Error al buscar actualizaciones: {e}")
        return None
    finally:
        conn.close()


    # Funciones de Zonas



def ensure_zones_tables():
    conn = get_db_connection()
    if not conn:
        return False
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS zonas (
                    id SERIAL PRIMARY KEY,
                    estado VARCHAR(80) NOT NULL,
                    nombre VARCHAR(140) NOT NULL,
                    limite_inicio TEXT NOT NULL DEFAULT '',
                    limite_fin TEXT NOT NULL DEFAULT '',
                    ruta TEXT NOT NULL DEFAULT '',
                    puntos JSONB NOT NULL DEFAULT '[]'::jsonb,
                    creado_en TIMESTAMP NOT NULL DEFAULT NOW(),
                    UNIQUE (estado, nombre)
                );
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS zona_vendedores (
                    zona_id INTEGER NOT NULL REFERENCES zonas(id) ON DELETE CASCADE,
                    vendedor_usuario VARCHAR(100) NOT NULL,
                    asignado_en TIMESTAMP NOT NULL DEFAULT NOW(),
                    PRIMARY KEY (zona_id, vendedor_usuario)
                );
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_zonas_estado ON zonas(estado);")
            cur.execute(
                "CREATE INDEX IF NOT EXISTS idx_zona_vendedores_vendedor "
                "ON zona_vendedores(LOWER(TRIM(vendedor_usuario)));"
            )
        conn.commit()
        return True
    except Exception as e:
        print(f"[DB ERROR] ensure_zones_tables: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_sellers_usernames() -> list[str]:
    cached = _cache_get("sellers_usernames")
    if cached is not None:
        return list(cached)
    conn = get_db_connection()
    if not conn:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT nombre_usuario
                FROM usuarios
                WHERE LOWER(TRIM(rol)) = 'vendedor'
                ORDER BY nombre_usuario ASC;
            """)
            sellers = [row[0] for row in cur.fetchall() if row and row[0]]
            _cache_set("sellers_usernames", sellers, ttl=15.0)
            return list(sellers)
    except Exception as e:
        print(f"[DB ERROR] get_sellers_usernames: {e}")
        return []
    finally:
        conn.close()


def _map_zone_rows(rows) -> list[dict]:
    zones = []
    for r in rows:
        puntos = r[6] if isinstance(r[6], list) else json.loads(r[6] or "[]")
        zones.append({
            "id": r[0],
            "estado": r[1],
            "nombre": r[2],
            "limite_inicio": r[3],
            "limite_fin": r[4],
            "ruta": r[5],
            "puntos": puntos,
            "vendedores": list(r[7] or []),
        })
    return zones


def get_all_zones_with_sellers() -> list[dict]:
    cached = _cache_get("zones_all")
    if cached is not None:
        return list(cached)
    conn = get_db_connection()
    if not conn:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    z.id,
                    z.estado,
                    z.nombre,
                    COALESCE(z.limite_inicio, ''),
                    COALESCE(z.limite_fin, ''),
                    COALESCE(z.ruta, ''),
                    COALESCE(z.puntos, '[]'::jsonb),
                    COALESCE(
                        ARRAY_AGG(zv.vendedor_usuario ORDER BY zv.vendedor_usuario)
                        FILTER (WHERE zv.vendedor_usuario IS NOT NULL),
                        '{}'
                    ) AS vendedores
                FROM zonas z
                LEFT JOIN zona_vendedores zv ON zv.zona_id = z.id
                GROUP BY z.id
                ORDER BY z.estado ASC, z.nombre ASC;
            """)
            zones = _map_zone_rows(cur.fetchall())
            _cache_set("zones_all", zones, ttl=10.0)
            return list(zones)
    except Exception as e:
        print(f"[DB ERROR] get_all_zones_with_sellers: {e}")
        return []
    finally:
        conn.close()


def get_zones_for_seller(username: str) -> list[dict]:
    clean_user = (username or "").strip()
    if not clean_user:
        return []
    cache_key = f"zones_seller:{clean_user.lower()}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return list(cached)
    conn = get_db_connection()
    if not conn:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    z.id,
                    z.estado,
                    z.nombre,
                    COALESCE(z.limite_inicio, ''),
                    COALESCE(z.limite_fin, ''),
                    COALESCE(z.ruta, ''),
                    COALESCE(z.puntos, '[]'::jsonb),
                    COALESCE(
                        ARRAY_AGG(zv2.vendedor_usuario ORDER BY zv2.vendedor_usuario)
                        FILTER (WHERE zv2.vendedor_usuario IS NOT NULL),
                        '{}'
                    ) AS vendedores
                FROM zonas z
                JOIN zona_vendedores zv_filter
                    ON zv_filter.zona_id = z.id
                   AND LOWER(TRIM(zv_filter.vendedor_usuario)) = LOWER(TRIM(%s))
                LEFT JOIN zona_vendedores zv2 ON zv2.zona_id = z.id
                GROUP BY z.id
                ORDER BY z.estado ASC, z.nombre ASC;
            """, (clean_user,))
            zones = _map_zone_rows(cur.fetchall())
            _cache_set(cache_key, zones, ttl=10.0)
            return list(zones)
    except Exception as e:
        print(f"[DB ERROR] get_zones_for_seller: {e}")
        return []
    finally:
        conn.close()


def create_zone_with_sellers(zone_data: dict) -> int | None:
    conn = get_db_connection()
    if not conn:
        return None
    try:
        estado = (zone_data.get("estado") or "").strip()
        nombre = (zone_data.get("nombre") or "").strip()
        limite_inicio = (zone_data.get("limite_inicio") or "").strip()
        limite_fin = (zone_data.get("limite_fin") or "").strip()
        ruta = (zone_data.get("ruta") or "").strip()
        puntos = zone_data.get("puntos") or []
        vendedores = sorted(
            {(s or "").strip() for s in (zone_data.get("vendedores") or []) if (s or "").strip()},
            key=str.lower,
        )

        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO zonas (estado, nombre, limite_inicio, limite_fin, ruta, puntos)
                VALUES (%s, %s, %s, %s, %s, %s::jsonb)
                RETURNING id;
            """, (estado, nombre, limite_inicio, limite_fin, ruta, json.dumps(puntos, ensure_ascii=False)))
            zona_id = cur.fetchone()[0]

            for seller in vendedores:
                cur.execute("""
                    INSERT INTO zona_vendedores (zona_id, vendedor_usuario)
                    VALUES (%s, %s)
                    ON CONFLICT DO NOTHING;
                """, (zona_id, seller))

        conn.commit()
        _cache_invalidate("zones_")
        return zona_id
    except Exception as e:
        print(f"[DB ERROR] create_zone_with_sellers: {e}")
        conn.rollback()
        return None
    finally:
        conn.close()


def update_zone_points(zona_id: int, puntos: list[dict]) -> bool:
    conn = get_db_connection()
    if not conn:
        return False
    try:
        clean_points = [
            {
                "label": (p.get("label") or f"Punto {i + 1}").strip(),
                "coords": (p.get("coords") or "").strip(),
            }
            for i, p in enumerate(puntos or [])
            if (p.get("coords") or "").strip()
        ]
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE zonas
                SET puntos = %s::jsonb
                WHERE id = %s;
                """,
                (json.dumps(clean_points, ensure_ascii=False), zona_id),
            )
        conn.commit()
        _cache_invalidate("zones_")
        return True
    except Exception as e:
        print(f"[DB ERROR] update_zone_points: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def update_zone_with_sellers(zona_id: int, zone_data: dict) -> bool:
    conn = get_db_connection()
    if not conn:
        return False
    try:
        estado = (zone_data.get("estado") or "").strip()
        nombre = (zone_data.get("nombre") or "").strip()
        limite_inicio = (zone_data.get("limite_inicio") or "").strip()
        limite_fin = (zone_data.get("limite_fin") or "").strip()
        ruta = (zone_data.get("ruta") or "").strip()
        puntos = [
            {
                "label": (p.get("label") or f"Punto {i + 1}").strip(),
                "coords": (p.get("coords") or "").strip(),
            }
            for i, p in enumerate(zone_data.get("puntos") or [])
            if (p.get("coords") or "").strip()
        ]
        vendedores = sorted(
            {
                (s or "").strip()
                for s in (zone_data.get("vendedores") or [])
                if (s or "").strip()
            },
            key=str.lower,
        )

        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE zonas
                SET estado = %s,
                    nombre = %s,
                    limite_inicio = %s,
                    limite_fin = %s,
                    ruta = %s,
                    puntos = %s::jsonb
                WHERE id = %s;
                """,
                (
                    estado,
                    nombre,
                    limite_inicio,
                    limite_fin,
                    ruta,
                    json.dumps(puntos, ensure_ascii=False),
                    zona_id,
                ),
            )
            cur.execute("DELETE FROM zona_vendedores WHERE zona_id = %s;", (zona_id,))
            for seller in vendedores:
                cur.execute(
                    """
                    INSERT INTO zona_vendedores (zona_id, vendedor_usuario)
                    VALUES (%s, %s)
                    ON CONFLICT DO NOTHING;
                    """,
                    (zona_id, seller),
                )
        conn.commit()
        _cache_invalidate("zones_")
        return True
    except Exception as e:
        print(f"[DB ERROR] update_zone_with_sellers: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def delete_zone(zona_id: int) -> bool:
    conn = get_db_connection()
    if not conn:
        return False
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM zonas WHERE id = %s;", (zona_id,))
            deleted = cur.rowcount > 0
        conn.commit()
        if deleted:
            _cache_invalidate("zones_")
        return deleted
    except Exception as e:
        print(f"[DB ERROR] delete_zone: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


# funcion de Velocidad Cache


_CACHE = {}

def _cache_get(key):
    entry = _CACHE.get(key)
    if entry and entry[0] > time.monotonic():
        return entry[1]
    return None

def _cache_set(key, value, ttl=10.0):
    _CACHE[key] = (time.monotonic() + ttl, value)

def _cache_invalidate(*prefixes):
    if not prefixes:
        _CACHE.clear()
        return
    for k in [k for k in _CACHE if any(k.startswith(p) for p in prefixes)]:
        _CACHE.pop(k, None)