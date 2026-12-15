from django.shortcuts import render
from django.core.exceptions import PermissionDenied

from app_catalogo.models import Producto, Servicio


# Vista que carga la pagina principal del sitio
def inicio(request):
    # Se preparan los datos para la plantilla: 4 productos con stock y 3 servicios activos
    contexto = {
        "destacados": Producto.objects.filter(disponible=True, stock__gt=0)[:4],
        "servicios": Servicio.objects.filter(activo=True)[:3],
    }
    return render(request, "inicio.html", contexto)

# Vista de prueba que fuerza un error 403 para verificar que la pagina de acceso denegado funcione
def acceso_restringido(request):
    raise PermissionDenied