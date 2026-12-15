from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from app_catalogo.models import Categoria, Producto

from .models import Pedido


# Clase base que contiene los datos y funciones que se reutilizan en las pruebas de carrito y pedidos
class BasePedidosTests(TestCase):
    # Se configuran los datos base: una categoría, dos productos con diferente stock y dos usuarios
    def setUp(self):
        categoria = Categoria.objects.create(nombre="Alimento")
        self.concentrado = Producto.objects.create(
            nombre="Concentrado", categoria=categoria, precio=100000, stock=5
        )
        self.snack = Producto.objects.create(
            nombre="Snack", categoria=categoria, precio=20000, stock=2
        )
        self.usuario = User.objects.create_user("ana", "ana@correo.example", "ClaveSegura#2026")
        self.otro = User.objects.create_user("pedro", "pedro@correo.example", "ClaveSegura#2026")

    # Función auxiliar para simular que el cliente agrega un producto al carrito desde el formulario
    def agregar(self, producto, cantidad=1):
        return self.client.post(reverse("agregar_al_carrito", args=[producto.id]), {"cantidad": cantidad})


# Pruebas específicas para el funcionamiento del carrito de compras
class CarritoTests(BasePedidosTests):
    
    # Se verifica que al agregar un producto, este quede guardado en la sesión del navegador
    def test_agregar_guarda_el_producto_en_la_sesion(self):
        self.agregar(self.concentrado, 2)
        self.assertEqual(self.client.session["carrito"], {str(self.concentrado.id): 2})

    # Se comprueba que no se pueda agregar más cantidad de la que hay disponible en el inventario
    def test_no_se_puede_superar_el_stock(self):
        respuesta = self.agregar(self.snack, 3)
        self.assertRedirects(respuesta, reverse("detalle_producto", args=[self.snack.id]))
        self.assertNotIn("carrito", self.client.session)

    # Se valida que si se agrega el mismo producto en varias ocasiones, no se supere el stock total
    def test_sumar_en_varias_ocasiones_respeta_el_stock(self):
        self.agregar(self.snack, 2)
        self.agregar(self.snack, 1)
        self.assertEqual(self.client.session["carrito"], {str(self.snack.id): 2})

    # Se prueba que la vista de agregar al carrito solo acepte peticiones de tipo POST
    def test_agregar_requiere_post(self):
        respuesta = self.client.get(reverse("agregar_al_carrito", args=[self.snack.id]))
        self.assertEqual(respuesta.status_code, 405)

    # Si se envía un texto en vez de un número en la cantidad, el sistema lo toma como 1
    def test_cantidad_invalida_se_trata_como_uno(self):
        self.client.post(reverse("agregar_al_carrito", args=[self.snack.id]), {"cantidad": "abc"})
        self.assertEqual(self.client.session["carrito"], {str(self.snack.id): 1})

    # Se prueba que se pueda actualizar la cantidad de un producto y también eliminarlo del carrito
    def test_actualizar_y_quitar(self):
        self.agregar(self.concentrado, 1)
        self.client.post(reverse("actualizar_carrito", args=[self.concentrado.id]), {"cantidad": 4})
        self.assertEqual(self.client.session["carrito"][str(self.concentrado.id)], 4)
        self.client.post(reverse("quitar_del_carrito", args=[self.concentrado.id]))
        self.assertEqual(self.client.session["carrito"], {})

    # Se verifica que el total se calcule correctamente y se muestre en la página del carrito
    def test_pagina_del_carrito_muestra_total(self):
        self.agregar(self.concentrado, 2)
        self.agregar(self.snack, 1)
        respuesta = self.client.get(reverse("ver_carrito"))
        self.assertContains(respuesta, "$220.000")

    # Se comprueba que el contador del navbar refleje la cantidad total de unidades en el carrito
    def test_contador_del_menu_cuenta_unidades(self):
        self.agregar(self.concentrado, 2)
        respuesta = self.client.get(reverse("ver_carrito"))
        self.assertEqual(respuesta.context["carrito_cantidad"], 2)

    # Se prueba que el botón de vaciar carrito deje la sesión completamente en cero
    def test_vaciar(self):
        self.agregar(self.concentrado, 2)
        self.client.post(reverse("vaciar_carrito"))
        self.assertEqual(self.client.session["carrito"], {})


# Pruebas específicas para el proceso de confirmación y creación de pedidos
class PedidoTests(BasePedidosTests):
    # Diccionario con los datos base para simular el envío del formulario de confirmación
    DATOS_ENTREGA = {
        "direccion_entrega": "Carrera 100 # 14-20",
        "metodo_pago": "CONTRAENTREGA",
        "notas": "",
    }

    # Se verifica que si no hay sesión iniciada, redirija a la página de login
    def test_confirmar_exige_iniciar_sesion(self):
        respuesta = self.client.get(reverse("confirmar_pedido"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta.url)

    # Si el carrito está vacío, no se puede acceder a la página de confirmar pedido
    def test_carrito_vacio_no_permite_confirmar(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.get(reverse("confirmar_pedido"))
        self.assertRedirects(respuesta, reverse("lista_productos"))

    # Se prueba el flujo completo: se crea el pedido, se descuenta el inventario y se limpia el carrito
    def test_pedido_exitoso_guarda_detalles_descuenta_stock_y_vacia_carrito(self):
        self.client.force_login(self.usuario)
        self.agregar(self.concentrado, 2)
        self.agregar(self.snack, 1)

        respuesta = self.client.post(reverse("confirmar_pedido"), self.DATOS_ENTREGA)

        pedido = Pedido.objects.get()
        self.assertRedirects(respuesta, reverse("detalle_pedido", args=[pedido.id]))
        self.assertEqual(pedido.cliente, self.usuario)
        self.assertEqual(pedido.total, 220000)
        self.assertEqual(pedido.detalles.count(), 2)
        self.concentrado.refresh_from_db()
        self.snack.refresh_from_db()
        self.assertEqual(self.concentrado.stock, 3)
        self.assertEqual(self.snack.stock, 1)
        self.assertEqual(self.client.session["carrito"], {})

    # Se comprueba que si el precio cambia en el catálogo después de la compra, el detalle mantiene el precio original
    def test_precio_queda_congelado_en_el_detalle(self):
        self.client.force_login(self.usuario)
        self.agregar(self.concentrado, 1)
        self.client.post(reverse("confirmar_pedido"), self.DATOS_ENTREGA)

        self.concentrado.precio = 999999
        self.concentrado.save()

        detalle = Pedido.objects.get().detalles.get()
        self.assertEqual(detalle.precio_unitario, 100000)

    # Se valida que no se pueda crear el pedido si el campo de dirección está vacío
    def test_direccion_obligatoria(self):
        self.client.force_login(self.usuario)
        self.agregar(self.concentrado, 1)
        respuesta = self.client.post(
            reverse("confirmar_pedido"), {**self.DATOS_ENTREGA, "direccion_entrega": ""}
        )
        self.assertContains(respuesta, "La dirección de entrega es obligatoria.")
        self.assertEqual(Pedido.objects.count(), 0)

    # Se simula que el stock bajó mientras el cliente decidía, y el pedido no debe crearse
    def test_si_el_stock_cambio_no_se_crea_el_pedido(self):
        self.client.force_login(self.usuario)
        self.agregar(self.snack, 2)
        self.snack.stock = 1
        self.snack.save()

        respuesta = self.client.post(reverse("confirmar_pedido"), self.DATOS_ENTREGA)

        self.assertContains(respuesta, "Solo quedan 1 unidad(es)")
        self.assertEqual(Pedido.objects.count(), 0)
        self.snack.refresh_from_db()
        self.assertEqual(self.snack.stock, 1)

    # Se verifica la privacidad: un usuario no puede ver el detalle del pedido de otro cliente
    def test_un_cliente_no_puede_ver_el_pedido_de_otro(self):
        self.client.force_login(self.usuario)
        self.agregar(self.concentrado, 1)
        self.client.post(reverse("confirmar_pedido"), self.DATOS_ENTREGA)
        pedido = Pedido.objects.get()

        self.client.force_login(self.otro)
        self.assertEqual(
            self.client.get(reverse("detalle_pedido", args=[pedido.id])).status_code, 404
        )

    # En la lista de pedidos, cada cliente solo debe ver los que él mismo ha realizado
    def test_mis_pedidos_lista_solo_los_propios(self):
        self.client.force_login(self.usuario)
        self.agregar(self.concentrado, 1)
        self.client.post(reverse("confirmar_pedido"), self.DATOS_ENTREGA)

        self.client.force_login(self.otro)
        respuesta = self.client.get(reverse("mis_pedidos"))
        self.assertContains(respuesta, "Aún no tiene pedidos")