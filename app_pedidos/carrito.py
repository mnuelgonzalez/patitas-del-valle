"""Funciones para manejar el carrito de compras guardado en la sesión del usuario.

El carrito ahora maneja productos Y servicios.
Estructura: {
    "productos": {id_producto: cantidad},
    "servicios": {id_servicio: cantidad}
}
"""
from decimal import Decimal

from app_catalogo.models import Producto, Servicio

CLAVE_SESION = "carrito"


def leer(request):
    """Lee el carrito de la sesión. Si no existe, devuelve estructura vacía."""
    return request.session.get(CLAVE_SESION, {"productos": {}, "servicios": {}})


def guardar(request, carrito):
    """Guarda el carrito en la sesión."""
    request.session[CLAVE_SESION] = carrito
    request.session.modified = True


def cantidad_de_producto(request, producto_id):
    """Cantidad de un producto específico en el carrito."""
    carrito = leer(request)
    return carrito["productos"].get(str(producto_id), 0)


def cantidad_de_servicio(request, servicio_id):
    """Cantidad de un servicio específico en el carrito."""
    carrito = leer(request)
    return carrito["servicios"].get(str(servicio_id), 0)


def agregar_producto(request, producto_id, cantidad=1):
    """Agrega un producto al carrito."""
    carrito = leer(request)
    clave = str(producto_id)
    carrito["productos"][clave] = carrito["productos"].get(clave, 0) + cantidad
    guardar(request, carrito)


def agregar_servicio(request, servicio_id, cantidad=1):
    """Agrega un servicio al carrito."""
    carrito = leer(request)
    clave = str(servicio_id)
    carrito["servicios"][clave] = carrito["servicios"].get(clave, 0) + cantidad
    guardar(request, carrito)


def fijar_producto(request, producto_id, cantidad):
    """Deja el producto con exactamente 'cantidad' unidades (0 lo elimina)."""
    carrito = leer(request)
    clave = str(producto_id)
    if cantidad <= 0:
        carrito["productos"].pop(clave, None)
    else:
        carrito["productos"][clave] = cantidad
    guardar(request, carrito)


def fijar_servicio(request, servicio_id, cantidad):
    """Deja el servicio con exactamente 'cantidad' unidades (0 lo elimina)."""
    carrito = leer(request)
    clave = str(servicio_id)
    if cantidad <= 0:
        carrito["servicios"].pop(clave, None)
    else:
        carrito["servicios"][clave] = cantidad
    guardar(request, carrito)


def quitar_producto(request, producto_id):
    """Quita un producto del carrito."""
    fijar_producto(request, producto_id, 0)


def quitar_servicio(request, servicio_id):
    """Quita un servicio del carrito."""
    fijar_servicio(request, servicio_id, 0)


def vaciar(request):
    """Vacía el carrito completo."""
    guardar(request, {"productos": {}, "servicios": {}})


def cantidad_total(request):
    """Total de items (productos + servicios) en el carrito."""
    carrito = leer(request)
    return sum(carrito["productos"].values()) + sum(carrito["servicios"].values())


def detallar(request):
    """
    Devuelve (items, total) consultando productos y servicios reales en la base de datos.
    items es una lista de diccionarios:
    [
        {"tipo": "producto", "producto": Producto, "cantidad": 2, "subtotal": Decimal},
        {"tipo": "servicio", "servicio": Servicio, "cantidad": 1, "subtotal": Decimal},
    ]
    """
    carrito = leer(request)
    
    # Obtener productos
    ids_productos = [int(clave) for clave in carrito["productos"]]
    productos = Producto.objects.filter(id__in=ids_productos)
    
    # Obtener servicios
    ids_servicios = [int(clave) for clave in carrito["servicios"]]
    servicios = Servicio.objects.filter(id__in=ids_servicios)
    
    items = []
    total = Decimal("0")
    
    # Procesar productos
    for producto in productos:
        cantidad = carrito["productos"][str(producto.id)]
        subtotal = producto.precio * cantidad
        items.append({
            "tipo": "producto",
            "producto": producto,
            "servicio": None,
            "cantidad": cantidad,
            "subtotal": subtotal,
        })
        total += subtotal
    
    # Procesar servicios
    for servicio in servicios:
        cantidad = carrito["servicios"][str(servicio.id)]
        subtotal = servicio.precio * cantidad
        items.append({
            "tipo": "servicio",
            "producto": None,
            "servicio": servicio,
            "cantidad": cantidad,
            "subtotal": subtotal,
        })
        total += subtotal
    
    return items, total


def entero(valor, defecto=1):
    """Convierte a entero un dato recibido del formulario; si no es válido devuelve 'defecto'."""
    try:
        return int(valor)
    except (TypeError, ValueError):
        return defecto