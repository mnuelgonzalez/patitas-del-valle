from functools import wraps

from django.contrib import messages
from django.contrib.auth.models import Group, Permission
from django.shortcuts import redirect

ROL_CLIENTE = "Cliente"
ROL_ADMINISTRADOR = "Administrador"


# crea los grupos Cliente y Administrador si no existen, y asigna permisos al admin
def crear_roles():
    cliente, _ = Group.objects.get_or_create(name=ROL_CLIENTE)
    administrador, _ = Group.objects.get_or_create(name=ROL_ADMINISTRADOR)

    permisos = Permission.objects.filter(
        content_type__app_label__in=["app_usuarios", "app_catalogo", "app_pedidos", "app_agenda"]
    )
    administrador.permissions.set(permisos)
    return cliente, administrador


# devuelve True si el usuario es superusuario o pertenece al grupo Administrador
def es_administrador(usuario):
    if not usuario.is_authenticated:
        return False
    return usuario.is_superuser or usuario.groups.filter(name=ROL_ADMINISTRADOR).exists()


# decorador que restringe el acceso a vistas solo para administradores
def solo_administradores(vista):
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not es_administrador(request.user):
            messages.error(request, "Esta sección es solo para administradores.")
            return redirect("inicio")
        return vista(request, *args, **kwargs)

    return envoltura