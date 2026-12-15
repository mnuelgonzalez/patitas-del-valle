from django.contrib import admin
from django.utils.html import format_html

from .models import Categoria, Producto, Servicio


# Con esta clase personalizo como se ve la lista de categorias en el panel de admin
class CategoriaAdmin(admin.ModelAdmin):
    # Elijo las columnas que quiero mostrar
    list_display = ("nombre", "descripcion")
    # Agrego un buscador por nombre
    search_fields = ("nombre",)


# Aqui personalizo la vista de productos para ver mas informacion de un vistazo
class ProductoAdmin(admin.ModelAdmin):
    # Muestro estas columnas, incluyendo una funcion propia para el stock
    list_display = ("nombre", "categoria", "precio", "stock", "alerta_stock", "disponible")
    # Agrego filtros laterales para buscar por categoria y disponibilidad
    list_filter = ("categoria", "disponible")
    # Configuro el buscador para que funcione por nombre de producto y de categoria
    search_fields = ("nombre", "categoria__nombre")
    # Permito editar el precio, el stock y la disponibilidad directamente desde la lista
    list_editable = ("precio", "stock", "disponible")
    # Ordeno la lista mostrando primero los productos con menos stock
    ordering = ("stock",)

    # Esta funcion me sirve para mostrar un mensaje de color si el inventario esta bajo
    @admin.display(description="Estado del inventario", ordering="stock")
    def alerta_stock(self, obj):
        if obj.stock == 0:
            return format_html(
                '<span style="color: #b02a37; font-weight: bold;">{}</span>', "Agotado"
            )
        if obj.stock < 5:
            return format_html(
                '<span style="color: #b45309; font-weight: bold;">¡Bajo stock! ({})</span>',
                obj.stock,
            )
        return "Suficiente"


# Configuro la lista de servicios de forma similar a los productos
class ServicioAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tipo", "precio", "duracion_minutos", "activo")
    list_filter = ("tipo", "activo")
    search_fields = ("nombre",)
    # Permito cambiar el precio y si esta activo directamente desde la lista
    list_editable = ("precio", "activo")


# Registro los tres modelos en el admin usando las clases que acabo de configurar
admin.site.register(Categoria, CategoriaAdmin)
admin.site.register(Producto, ProductoAdmin)
admin.site.register(Servicio, ServicioAdmin)