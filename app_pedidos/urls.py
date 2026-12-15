from django.urls import path
from . import views

urlpatterns = [
    path("carrito/", views.ver_carrito, name="ver_carrito"),
    path("carrito/agregar/<int:id>/", views.agregar_al_carrito, name="agregar_al_carrito"),
    path("carrito/agregar-servicio/<int:id>/", views.agregar_servicio_al_carrito, name="agregar_servicio_al_carrito"),
    path("carrito/actualizar/<int:id>/<str:tipo>/", views.actualizar_carrito, name="actualizar_carrito"),
    path("carrito/quitar/<int:id>/<str:tipo>/", views.quitar_del_carrito, name="quitar_del_carrito"),
    path("carrito/vaciar/", views.vaciar_carrito, name="vaciar_carrito"),
    path("carrito/confirmar/", views.confirmar_pedido, name="confirmar_pedido"),
    path("pedidos/", views.mis_pedidos, name="mis_pedidos"),
    path("pedidos/<int:id>/", views.detalle_pedido, name="detalle_pedido"),
]