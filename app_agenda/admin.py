from django.contrib import admin

from .models import Cita


class CitaAdmin(admin.ModelAdmin):
    # columnas que aparecen en la lista del admin
    list_display = ("servicio", "mascota", "cliente", "fecha_hora", "estado")
    
    # filtros laterales para buscar por estado, tipo y fecha
    list_filter = ("estado", "servicio__tipo", "fecha_hora")
    
    # campos por los que se puede buscar con la lupa
    search_fields = ("mascota__nombre", "cliente__username")
    
    # permite cambiar el estado directamente desde la lista
    list_editable = ("estado",)


admin.site.register(Cita, CitaAdmin)