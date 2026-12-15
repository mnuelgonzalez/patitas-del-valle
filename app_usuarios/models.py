from django.conf import settings
from django.db import models


# Modelo que guarda los datos adicionales del cliente, relacionado uno a uno con el usuario de Django
class Perfil(models.Model):
    # Relaciona el perfil con el usuario. Si se borra el usuario, se borra su perfil
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil"
    )
    telefono = models.CharField(max_length=15, blank=True, verbose_name="Teléfono")
    direccion = models.CharField(max_length=200, blank=True, verbose_name="Dirección")
    barrio = models.CharField(max_length=80, blank=True)

    # Define cómo se muestra el perfil en el panel de administración
    def __str__(self):
        return f"Perfil de {self.usuario.username}"


# Modelo para registrar las mascotas de los clientes
class Mascota(models.Model):
    # Lista de opciones para el tipo de especie
    ESPECIES = [
        ("PERRO", "Perro"),
        ("GATO", "Gato"),
        ("OTRA", "Otra"),
    ]

    # Relaciona la mascota con su dueño. Si se borra el usuario, se borran sus mascotas
    propietario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="mascotas"
    )
    nombre = models.CharField(max_length=60)
    especie = models.CharField(max_length=5, choices=ESPECIES, default="PERRO")
    raza = models.CharField(max_length=60, blank=True)
    edad_anios = models.PositiveSmallIntegerField(default=1, verbose_name="Edad (años)")

    # Define cómo se muestra la mascota en el panel de administración, mostrando el nombre y la especie
    def __str__(self):
        return f"{self.nombre} ({self.get_especie_display()})"