from django.conf import settings
from django.db import models

from app_catalogo.models import Servicio
from app_usuarios.models import Mascota


# Este es el modelo para guardar las citas que agendan los clientes
class Cita(models.Model):
    # Aquí defino los posibles estados que puede tener una cita
    ESTADOS = [
        ("SOLICITADA", "Solicitada"),
        ("CONFIRMADA", "Confirmada"),
        ("COMPLETADA", "Completada"),
        ("CANCELADA", "Cancelada"),
    ]

    # Relaciono la cita con el cliente que la agendó
    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="citas"
    )
    
    # Relaciono la cita con la mascota que va a recibir el servicio
    mascota = models.ForeignKey(
        Mascota,
        on_delete=models.PROTECT,
        related_name="citas"
    )
    
    # Relaciono la cita con el servicio que se va a prestar
    servicio = models.ForeignKey(
        Servicio,
        on_delete=models.PROTECT,
        related_name="citas"
    )
    
    # Guardo la fecha y hora en la que se va a hacer la cita
    fecha_hora = models.DateTimeField(verbose_name="Fecha y hora")
    
    # Campo opcional para dejar notas sobre la cita
    observaciones = models.TextField(blank=True)
    
    # Guardo el estado actual de la cita, por defecto queda como "Solicitada"
    estado = models.CharField(
        max_length=12,
        choices=ESTADOS,
        default="SOLICITADA"
    )
    
    # Este campo se llena solo con la fecha y hora en que se creó la cita
    creada_en = models.DateTimeField(auto_now_add=True)

    # Con esto ordeno las citas por fecha y hora en el admin
    class Meta:
        ordering = ["fecha_hora"]

    # Así es como se va a mostrar la cita cuando la llame en alguna parte
    def __str__(self):
        return (
            f"{self.mascota.nombre} - {self.servicio.nombre} "
            f"({self.get_estado_display()})"
        )