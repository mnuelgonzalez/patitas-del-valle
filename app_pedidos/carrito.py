from decimal import Decimal

from app_catalogo.models import Producto, Servicio

CLAVE_SESION = "carrito"


def leer(request):
    return request.session.get(CLAVE_SESION, {"productos": {}, "servicios": {}})


def guardar(request, carrito):
    request.session[CLAVE_SESION] = carrito
    request.session.modified = True


def cantidad_de_producto(request, producto_id):
    carrito = leer(request)
    return carrito["productos"].get(str(producto_id), 0)


def cantidad_de_servicio(request, servicio_id):
    carrito = leer(request)
    return carrito["servicios"].get(str(servicio_id), 0)


def agregar_producto(request, producto_id, cantidad=1):
    carrito = leer(request)
    clave = str(producto_id)
    carrito["productos"][clave] = carrito["productos"].get(clave, 0) + cantidad
    guardar(request, carrito)


def agregar_servicio(request, servicio_id, cantidad=1):
    carrito = leer(request)
    clave = str(servicio_id)
    carrito["servicios"][clave] = carrito["servicios"].get(clave, 0) + cantidad
    guardar(request, carrito)


def fijar_producto(request, producto_id, cantidad):
    carrito = leer(request)
    clave = str(producto_id)
    if cantidad <= 0:
        carrito["productos"].pop(clave, None)
    else:
        carrito["productos"][clave] = cantidad
    guardar(request, carrito)


def fijar_servicio(request, servicio_id, cantidad):
    carrito = leer(request)
    clave = str(servicio_id)
    if cantidad <= 0:
        carrito["servicios"].pop(clave, None)
    else:
        carrito["servicios"][clave] = cantidad
    guardar(request, carrito)


def quitar_producto(request, producto_id):
    fijar_producto(request, producto_id, 0)


def quitar_servicio(request, servicio_id):
    fijar_servicio(request, servicio_id, 0)


def vaciar(request):
    guardar(request, {"productos": {}, "servicios": {}})


def cantidad_total(request):
    carrito = leer(request)
    return sum(carrito["productos"].values()) + sum(carrito["servicios"].values())


# consulta la base de datos para armar la lista de items con sus precios reales
def detallar(request):
    carrito = leer(request)
    
    ids_productos = [int(clave) for clave in carrito["productos"]]
    productos = Producto.objects.filter(id__in=ids_productos)
    
    ids_servicios = [int(clave) for clave in carrito["servicios"]]
    servicios = Servicio.objects.filter(id__in=ids_servicios)
    
    items = []
    total = Decimal("0")
    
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
    try:
        return int(valor)
    except (TypeError, ValueError):
        return defecto