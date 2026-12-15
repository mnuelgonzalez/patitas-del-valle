from django.conf import settings
from django.db import models

from app_catalogo.models import Servicio
from app_usuarios.models import Mascota


class Cita(models.Model):
    ESTADOS = [
        ("SOLICITADA", "Solicitada"),
        ("CONFIRMADA", "Confirmada"),
        ("COMPLETADA", "Completada"),
        ("CANCELADA", "Cancelada"),
    ]

    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="citas"
    )
    mascota = models.ForeignKey(
        Mascota,
        on_delete=models.PROTECT,
        related_name="citas"
    )
    servicio = models.ForeignKey(
        Servicio,
        on_delete=models.PROTECT,
        related_name="citas"
    )
    fecha_hora = models.DateTimeField(verbose_name="Fecha y hora")
    observaciones = models.TextField(blank=True)
    estado = models.CharField(
        max_length=12,
        choices=ESTADOS,
        default="SOLICITADA"
    )
    # se llena automatico cuando se crea la cita
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["fecha_hora"]

    def __str__(self):
        return (
            f"{self.mascota.nombre} - {self.servicio.nombre} "
            f"({self.get_estado_display()})"
        )