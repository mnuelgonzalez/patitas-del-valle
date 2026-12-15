from functools import wraps

from django.contrib import messages
from django.contrib.auth.models import Group, Permission
from django.shortcuts import redirect

# Define constantes con los nombres de los roles para usarlos en todo el archivo
ROL_CLIENTE = "Cliente"
ROL_ADMINISTRADOR = "Administrador"


# Función que crea los grupos de Cliente y Administrador en la base de datos si no existen
def crear_roles():
    cliente, _ = Group.objects.get_or_create(name=ROL_CLIENTE)
    administrador, _ = Group.objects.get_or_create(name=ROL_ADMINISTRADOR)

    # Filtra todos los permisos (crear, cambiar, borrar, ver) de las aplicaciones del negocio
    permisos = Permission.objects.filter(
        content_type__app_label__in=["app_usuarios", "app_catalogo", "app_pedidos", "app_agenda"]
    )
    # Asigna esos permisos al grupo Administrador. El grupo Cliente se queda sin permisos de admin
    administrador.permissions.set(permisos)
    return cliente, administrador


# Función que verifica si un usuario tiene rol de administrador
def es_administrador(usuario):
    if not usuario.is_authenticated:
        return False
    # Devuelve verdadero si es superusuario o si pertenece al grupo Administrador
    return usuario.is_superuser or usuario.groups.filter(name=ROL_ADMINISTRADOR).exists()


# Decorador personalizado para restringir el acceso a ciertas vistas solo a administradores
def solo_administradores(vista):
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        # Si el usuario no es administrador, muestra un mensaje de error
        if not es_administrador(request.user):
            messages.error(request, "Esta sección es solo para administradores.")
            return redirect("inicio")
        # Si es administrador, ejecuta la vista normalmente
        return vista(request, *args, **kwargs)

    return envoltura