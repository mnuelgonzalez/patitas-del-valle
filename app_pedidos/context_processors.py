from .carrito import cantidad_total, detallar


# Esta función se ejecuta en cada petición para enviar la información del carrito a todas las plantillas
def datos_carrito(request):
    # Se llama a detallar para obtener el total, ignorando la lista de items con el guion bajo
    _, total = detallar(request)
    
    # Se devuelve un diccionario con la cantidad de artículos y el valor total para usar en el navbar
    return {
        "carrito_cantidad": cantidad_total(request),
        "carrito_total": total,
    }