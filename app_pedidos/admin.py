# Se importan las herramientas de administración de Django y los modelos de pedidos
from django.contrib import admin

from .models import DetallePedido, Pedido


# Con esta clase se muestran los detalles del pedido dentro de la misma página del pedido
class DetallePedidoInline(admin.TabularInline):
    model = DetallePedido
    # No se muestran filas vacías para agregar nuevos detalles desde aquí
    extra = 0
    # Los campos de los detalles no se pueden editar desde la vista del pedido
    readonly_fields = ("producto", "nombre_producto", "precio_unitario", "cantidad")
    # No se permite borrar los detalles directamente desde esta vista
    can_delete = False


# Se personaliza cómo se ve la lista de pedidos en el panel de administración
class PedidoAdmin(admin.ModelAdmin):
    # Se definen las columnas que se van a mostrar en la lista
    list_display = ("id", "cliente", "creado_en", "metodo_pago", "total", "estado")
    # Se agregan filtros laterales para buscar por estado y método de pago
    list_filter = ("estado", "metodo_pago")
    # Se configura el buscador para que funcione por id, usuario o dirección
    search_fields = ("id", "cliente__username", "direccion_entrega")
    # Se permite cambiar el estado del pedido directamente desde la lista
    list_editable = ("estado",)
    # El total del pedido no se puede modificar manualmente
    readonly_fields = ("total",)
    # Se agrega la clase en línea para ver los detalles dentro del pedido
    inlines = [DetallePedidoInline]


# Se registra el modelo Pedido con la configuración personalizada
admin.site.register(Pedido, PedidoAdmin)