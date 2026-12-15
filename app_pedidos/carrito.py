"""Funciones para manejar el carrito de compras guardado en la sesión del usuario.

El carrito maneja productos y servicios.
Estructura: {
    "productos": {id_producto: cantidad},
    "servicios": {id_servicio: cantidad}
}
"""

from decimal import Decimal

from app_catalogo.models import Producto, Servicio

# Esta es la clave con la que se guarda el carrito en la sesión del navegador
CLAVE_SESION = "carrito"


# Lee el carrito desde la sesión. Si no existe, devuelve la estructura vacía
def leer(request):
    return request.session.get(CLAVE_SESION, {"productos": {}, "servicios": {}})


# Guarda el diccionario del carrito en la sesión y marca que fue modificado
def guardar(request, carrito):
    request.session[CLAVE_SESION] = carrito
    request.session.modified = True


# Devuelve la cantidad de un producto específico que hay en el carrito
def cantidad_de_producto(request, producto_id):
    carrito = leer(request)
    return carrito["productos"].get(str(producto_id), 0)


# Devuelve la cantidad de un servicio específico que hay en el carrito
def cantidad_de_servicio(request, servicio_id):
    carrito = leer(request)
    return carrito["servicios"].get(str(servicio_id), 0)


# Suma la cantidad indicada al producto en el carrito
def agregar_producto(request, producto_id, cantidad=1):
    carrito = leer(request)
    clave = str(producto_id)
    carrito["productos"][clave] = carrito["productos"].get(clave, 0) + cantidad
    guardar(request, carrito)


# Suma la cantidad indicada al servicio en el carrito
def agregar_servicio(request, servicio_id, cantidad=1):
    carrito = leer(request)
    clave = str(servicio_id)
    carrito["servicios"][clave] = carrito["servicios"].get(clave, 0) + cantidad
    guardar(request, carrito)


# Establece una cantidad exacta para el producto. Si es 0 o menor, lo elimina
def fijar_producto(request, producto_id, cantidad):
    carrito = leer(request)
    clave = str(producto_id)
    if cantidad <= 0:
        carrito["productos"].pop(clave, None)
    else:
        carrito["productos"][clave] = cantidad
    guardar(request, carrito)


# Establece una cantidad exacta para el servicio. Si es 0 o menor, lo elimina
def fijar_servicio(request, servicio_id, cantidad):
    carrito = leer(request)
    clave = str(servicio_id)
    if cantidad <= 0:
        carrito["servicios"].pop(clave, None)
    else:
        carrito["servicios"][clave] = cantidad
    guardar(request, carrito)


# Elimina el producto del carrito llamando a fijar con cantidad 0
def quitar_producto(request, producto_id):
    fijar_producto(request, producto_id, 0)


# Elimina el servicio del carrito llamando a fijar con cantidad 0
def quitar_servicio(request, servicio_id):
    fijar_servicio(request, servicio_id, 0)


# Reinicia el carrito dejándolo completamente vacío
def vaciar(request):
    guardar(request, {"productos": {}, "servicios": {}})


# Suma todas las unidades de productos y servicios para mostrar el contador en el navbar
def cantidad_total(request):
    carrito = leer(request)
    return sum(carrito["productos"].values()) + sum(carrito["servicios"].values())


# Consulta la base de datos para obtener los productos y servicios reales del carrito
# y calcula el total general
def detallar(request):
    carrito = leer(request)
    
    # Se extraen los ids de la sesión para buscarlos en la base de datos
    ids_productos = [int(clave) for clave in carrito["productos"]]
    productos = Producto.objects.filter(id__in=ids_productos)
    
    ids_servicios = [int(clave) for clave in carrito["servicios"]]
    servicios = Servicio.objects.filter(id__in=ids_servicios)
    
    items = []
    total = Decimal("0")
    
    # Se recorren los productos encontrados para armar la lista y sumar el subtotal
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
    
    # Se hace lo mismo con los servicios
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

# Intenta convertir un valor a entero. Si falla, devuelve el valor por defecto
def entero(valor, defecto=1):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return defecto