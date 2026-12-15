from django.shortcuts import render
from django.core.exceptions import PermissionDenied

from app_catalogo.models import Producto, Servicio


def inicio(request):
    # trae 4 productos con stock y 3 servicios activos para la portada
    contexto = {
        "destacados": Producto.objects.filter(disponible=True, stock__gt=0)[:4],
        "servicios": Servicio.objects.filter(activo=True)[:3],
    }
    return render(request, "inicio.html", contexto)

# vista de prueba para forzar un 403 y verificar que la pagina de error funcione
def acceso_restringido(request):
    raise PermissionDenied