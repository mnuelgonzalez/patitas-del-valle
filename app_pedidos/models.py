from django.conf import settings
from django.db import models

from app_catalogo.models import Producto, Servicio 


# Modelo que representa un pedido realizado por un cliente
class Pedido(models.Model):
    # Lista de opciones para los posibles estados de un pedido
    ESTADOS = [
        ("PENDIENTE", "Pendiente"),
        ("PAGADO", "Pagado"),
        ("ENVIADO", "Enviado"),
        ("ENTREGADO", "Entregado"),
        ("CANCELADO", "Cancelado"),
    ]
    # Lista de opciones para los métodos de pago disponibles
    METODOS_PAGO = [
        ("CONTRAENTREGA", "Pago contra entrega"),
        ("TRANSFERENCIA", "Transferencia bancaria"),
    ]

    # Relación con el usuario que hizo el pedido. Se usa PROTECT para evitar borrar el usuario si tiene pedidos
    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pedidos"
    )
    # Guarda automáticamente la fecha y hora en que se creó el pedido
    creado_en = models.DateTimeField(auto_now_add=True)
    
    # Campo de texto para la dirección de entrega
    direccion_entrega = models.CharField(max_length=200)
    
    # Selección del método de pago de la lista definida arriba
    metodo_pago = models.CharField(
        max_length=15,
        choices=METODOS_PAGO,
        default="CONTRAENTREGA"
    )
    # Estado actual del pedido, por defecto queda como Pendiente
    estado = models.CharField(
        max_length=12,
        choices=ESTADOS,
        default="PENDIENTE"
    )
    # Campo opcional para que el cliente deje comentarios o notas
    notas = models.TextField(blank=True)
    
    # Valor total del pedido
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Ordena los pedidos mostrando primero los más recientes y define el nombre en plural para el admin
    class Meta:
        ordering = ["-creado_en"]
        verbose_name_plural = "pedidos"

    # Define cómo se muestra el pedido en el panel de administración
    def __str__(self):
        return f"Pedido #{self.id} - {self.cliente.username}"


# Modelo que guarda los productos o servicios individuales que componen un pedido
class DetallePedido(models.Model):
    # Relación con el pedido principal. Si se borra el pedido, se borran sus detalles automáticamente
    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name="detalles"
    )
   
    # Relación opcional con el producto. Un detalle puede ser un producto o un servicio
    producto = models.ForeignKey(
        Producto, 
        on_delete=models.PROTECT, 
        null=True, 
        blank=True,
        verbose_name="Producto (si aplica)"
    )
    # Relación opcional con el servicio
    servicio = models.ForeignKey(
        Servicio, 
        on_delete=models.PROTECT, 
        null=True, 
        blank=True,
        verbose_name="Servicio (si aplica)"
    )
    
    # Guarda el nombre en el momento de la compra, por si el producto cambia de nombre después en el catálogo
    nombre_producto = models.CharField(max_length=120, verbose_name="Nombre del producto o servicio")
    
    # Guarda el precio en el momento de la compra para que no cambie si se actualiza en el catálogo
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Número de unidades del producto o servicio
    cantidad = models.PositiveIntegerField()

    # Propiedad que calcula el valor de esta línea multiplicando el precio por la cantidad
    @property
    def subtotal(self):
        return self.precio_unitario * self.cantidad

    # Define cómo se muestra el detalle en el panel de administración
    def __str__(self):
        return f"{self.cantidad} x {self.nombre_producto}"