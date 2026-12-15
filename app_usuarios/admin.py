from django.contrib import admin

from .models import Mascota, Perfil


# Se personaliza cómo se ve la lista de perfiles en el panel de administración
class PerfilAdmin(admin.ModelAdmin):
    # Se muestran las columnas de usuario, teléfono y barrio
    list_display = ("usuario", "telefono", "barrio")
    # Se configura el buscador para que funcione por nombre de usuario, teléfono o barrio
    search_fields = ("usuario__username", "telefono", "barrio")


# Se personaliza cómo se ve la lista de mascotas en el panel de administración
class MascotaAdmin(admin.ModelAdmin):
    # Se muestran las columnas con los datos principales de la mascota
    list_display = ("nombre", "especie", "raza", "edad_anios", "propietario")
    # Se agrega un filtro lateral para buscar por especie (perro, gato, etc.)
    list_filter = ("especie",)
    # Se configura el buscador para que funcione por nombre de la mascota o nombre de usuario del dueño
    search_fields = ("nombre", "propietario__username")


# Se registran los modelos Perfil y Mascota con sus configuraciones personalizadas
admin.site.register(Perfil, PerfilAdmin)
admin.site.register(Mascota, MascotaAdmin)