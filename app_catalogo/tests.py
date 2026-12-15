# Se importan las herramientas de prueba de Django y los modelos necesarios
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Categoria, Producto, Servicio


class CatalogoTests(TestCase):
    # Se configuran los datos base que se van a usar en todas las pruebas de esta clase
    def setUp(self):
        alimento = Categoria.objects.create(nombre="Alimento")
        juguetes = Categoria.objects.create(nombre="Juguetes")
        Producto.objects.create(nombre="Concentrado adulto", categoria=alimento, precio=100000, stock=10)
        Producto.objects.create(nombre="Pelota de caucho", categoria=juguetes, precio=15000, stock=5)
        # Se crea un producto no disponible para probar que no aparezca en la lista
        Producto.objects.create(nombre="Producto oculto", categoria=juguetes, precio=9000, stock=5, disponible=False)

    # Se prueba que en la lista principal solo aparezcan los productos que estan disponibles
    def test_lista_muestra_solo_productos_disponibles(self):
        respuesta = self.client.get(reverse("lista_productos"))
        self.assertContains(respuesta, "Concentrado adulto")
        self.assertContains(respuesta, "Pelota de caucho")
        self.assertNotContains(respuesta, "Producto oculto")

    # Se verifica que el filtro por categoria funcione correctamente
    def test_filtro_por_categoria(self):
        categoria = Categoria.objects.get(nombre="Juguetes")
        respuesta = self.client.get(reverse("lista_productos"), {"categoria": categoria.id})
        self.assertContains(respuesta, "Pelota de caucho")
        self.assertNotContains(respuesta, "Concentrado adulto")

    # Se comprueba que el buscador encuentre los productos por nombre
    def test_busqueda_por_nombre(self):
        respuesta = self.client.get(reverse("lista_productos"), {"q": "concentr"})
        self.assertContains(respuesta, "Concentrado adulto")
        self.assertNotContains(respuesta, "Pelota de caucho")

    # Se valida que el precio se muestre en pantalla con el formato de miles correcto
    def test_precio_se_muestra_con_separador_de_miles(self):
        respuesta = self.client.get(reverse("lista_productos"))
        self.assertContains(respuesta, "$100.000")

    # Se prueba que la vista de detalle funcione para un producto que si existe
    def test_detalle_de_producto_existente(self):
        producto = Producto.objects.get(nombre="Concentrado adulto")
        respuesta = self.client.get(reverse("detalle_producto", args=[producto.id]))
        self.assertEqual(respuesta.status_code, 200)

    # Se verifica que dar un id que no existe devuelva un error 404
    def test_detalle_de_producto_inexistente_da_404(self):
        self.assertEqual(self.client.get(reverse("detalle_producto", args=[9999])).status_code, 404)

    # Se comprueba que un producto que no esta disponible tambien devuelva 404 al intentar ver su detalle
    def test_detalle_de_producto_no_disponible_da_404(self):
        oculto = Producto.objects.get(nombre="Producto oculto")
        self.assertEqual(self.client.get(reverse("detalle_producto", args=[oculto.id])).status_code, 404)


class InicializarTests(TestCase):
    # Se prueba que si se ejecuta la carga de datos varias veces, no se dupliquen los registros
    def test_cargar_datos_dos_veces_no_duplica(self):
        administrador = User.objects.create_superuser("root", "root@correo.example", "ClaveSegura#2026")
        self.client.force_login(administrador)

        self.client.get(reverse("inicializar"))
        self.client.get(reverse("inicializar"))

        self.assertEqual(Categoria.objects.count(), 4)
        self.assertEqual(Producto.objects.count(), 12)
        self.assertEqual(Servicio.objects.count(), 5)

    # Se verifica que un usuario no logueado sea redirigido al login si intenta acceder a inicializar
    def test_visitante_anonimo_es_enviado_al_login(self):
        respuesta = self.client.get(reverse("inicializar"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta.url)