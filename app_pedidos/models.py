from django.conf import settings
from django.db import models

from app_catalogo.models import Producto


class Pedido(models.Model):
    ESTADOS = [
        ("PENDIENTE", "Pendiente"),
        ("PAGADO", "Pagado"),
        ("ENVIADO", "Enviado"),
        ("ENTREGADO", "Entregado"),
        ("CANCELADO", "Cancelado"),
    ]
    METODOS_PAGO = [
        ("CONTRAENTREGA", "Pago contra entrega"),
        ("TRANSFERENCIA", "Transferencia bancaria"),
    ]

    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pedidos"
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    direccion_entrega = models.CharField(max_length=200)
    metodo_pago = models.CharField(
        max_length=15,
        choices=METODOS_PAGO,
        default="CONTRAENTREGA"
    )
    estado = models.CharField(
        max_length=12,
        choices=ESTADOS,
        default="PENDIENTE"
    )
    notas = models.TextField(blank=True)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ["-creado_en"]
        verbose_name_plural = "pedidos"

    def __str__(self):
        return f"Pedido #{self.id} - {self.cliente.username}"


class DetallePedido(models.Model):
    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name="detalles"
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT
    )
    nombre_copiado = models.CharField(max_length=120)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    cantidad = models.PositiveIntegerField(default=1)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.cantidad} x {self.nombre_copiado}"