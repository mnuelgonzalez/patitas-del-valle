# Importo el validador para que no me dejen poner precios negativos en la base de datos
from django.core.validators import MinValueValidator
from django.db import models


# Este modelo es para guardar las categorias de los productos
class Categoria(models.Model):
    nombre = models.CharField(
        max_length=60,
        unique=True,
        verbose_name="Nombre de la categoría"
    )
    descripcion = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Descripción"
    )

    # Con esto cambio como se ve el nombre en el panel de admin y los ordeno alfabeticamente
    class Meta:
        verbose_name = "categoría"
        verbose_name_plural = "categorías"
        ordering = ["nombre"]

    # Asi es como se va a mostrar el nombre de la categoria cuando la llame
    def __str__(self):
        return self.nombre


# Este modelo es para los productos que voy a vender en la tienda
class Producto(models.Model):
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True, verbose_name="Descripción")
    
    # Agrego el validador para que el precio nunca sea negativo
    precio = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="El precio debe ser mayor o igual a 0.",
    )
    stock = models.PositiveIntegerField(default=0, verbose_name="Unidades en inventario")
    
    # Uso PROTECT para que no se pueda borrar una categoria si todavia tiene productos asociados
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        verbose_name="Categoría"
    )
    imagen = models.ImageField(upload_to="productos/", blank=True)
    disponible = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


# Este modelo es para los servicios que ofrezco, como peluqueria o veterinaria
class Servicio(models.Model):
    # Aqui defino los tipos de servicio que tengo disponibles
    TIPOS = [
        ("PELUQUERIA", "Peluquería"),
        ("VETERINARIA", "Veterinaria"),
        ("PASEO", "Paseo"),
    ]

    nombre = models.CharField(max_length=120)
    tipo = models.CharField(max_length=12, choices=TIPOS)
    descripcion = models.TextField(blank=True, verbose_name="Descripción")
    
    # Al igual que en productos, valido que el precio no sea negativo
    precio = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="El precio debe ser mayor o igual a 0.",
    )
    duracion_minutos = models.PositiveIntegerField(
        default=60,
        verbose_name="Duración (minutos)"
    )
    imagen = models.ImageField(upload_to="servicios/", blank=True)
    activo = models.BooleanField(default=True)

    # Los ordeno primero por tipo y luego por nombre
    class Meta:
        ordering = ["tipo", "nombre"]

    # Muestro el nombre y el tipo de servicio ya traducido
    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_display()})"