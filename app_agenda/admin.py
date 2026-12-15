from django.contrib import admin

from .models import Cita


# Con esta clase personalizo cómo se ve el modelo Cita en el panel de administración
class CitaAdmin(admin.ModelAdmin):
    # Estas son las columnas que quiero que aparezcan en la lista de citas
    list_display = ("servicio", "mascota", "cliente", "fecha_hora", "estado")
    
    # Con esto agrego filtros laterales para poder buscar por estado, tipo de servicio y fecha
    list_filter = ("estado", "servicio__tipo", "fecha_hora")
    
    # Estos son los campos por los que puedo buscar desde la lupa del admin
    search_fields = ("mascota__nombre", "cliente__username")
    
    # Permito cambiar el estado directamente desde la lista, sin tener que entrar a cada cita
    list_editable = ("estado",)


# Registro el modelo Cita con la configuración que acabo de crear
admin.site.register(Cita, CitaAdmin)