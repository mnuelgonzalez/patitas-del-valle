from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

# Se importan el modelo de Perfil y las funciones de permisos y roles
from .models import Perfil
from .permisos import ROL_ADMINISTRADOR, ROL_CLIENTE, crear_roles, es_administrador

# Diccionario con datos válidos que se reutilizan en varias pruebas de registro
DATOS_VALIDOS = {
    "first_name": "Laura",
    "last_name": "Gómez",
    "username": "laura",
    "email": "laura@correo.example",
    "telefono": "3001234567",
    "barrio": "San Fernando",
    "direccion": "Calle 5 # 38-20",
    "password": "ClaveSegura#2026",
    "password2": "ClaveSegura#2026",
}


# Pruebas para el proceso de registro de nuevos usuarios
class RegistroTests(TestCase):
    
    # Se verifica que un registro válido cree el usuario, su perfil, lo asigne al rol Cliente y deje la sesión iniciada
    def test_registro_valido_crea_usuario_perfil_rol_y_sesion(self):
        respuesta = self.client.post(reverse("registro"), DATOS_VALIDOS)

        self.assertRedirects(respuesta, reverse("inicio"))
        usuario = User.objects.get(username="laura")
        self.assertTrue(Perfil.objects.filter(usuario=usuario, barrio="San Fernando").exists())
        self.assertTrue(usuario.groups.filter(name=ROL_CLIENTE).exists())
        # Al quedar con la sesión iniciada, puede acceder a páginas protegidas como el perfil
        self.assertEqual(self.client.get(reverse("perfil")).status_code, 200)

    # Se comprueba que si las contraseñas no coinciden, no se cree el usuario y se muestre el error
    def test_contrasenas_distintas_no_crean_usuario(self):
        datos = {**DATOS_VALIDOS, "password2": "otra-clave"}
        respuesta = self.client.post(reverse("registro"), datos)

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Las contraseñas no coinciden.")
        self.assertFalse(User.objects.filter(username="laura").exists())

    # Se valida que no se pueda registrar un nombre de usuario que ya existe
    def test_usuario_duplicado_es_rechazado(self):
        User.objects.create_user("laura", "otro@correo.example", "ClaveSegura#2026")
        respuesta = self.client.post(reverse("registro"), DATOS_VALIDOS)

        self.assertContains(respuesta, "Ese nombre de usuario ya está en uso.")
        self.assertEqual(User.objects.filter(username="laura").count(), 1)

    # Se verifica que un correo sin formato válido sea rechazado
    def test_correo_invalido_es_rechazado(self):
        respuesta = self.client.post(reverse("registro"), {**DATOS_VALIDOS, "email": "sin-arroba"})
        self.assertContains(respuesta, "El correo electrónico no es válido.")

    # Se prueba que una contraseña muy común o débil sea rechazada por el validador de Django
    def test_contrasena_muy_comun_es_rechazada(self):
        datos = {**DATOS_VALIDOS, "password": "12345678", "password2": "12345678"}
        respuesta = self.client.post(reverse("registro"), datos)
        self.assertFalse(User.objects.filter(username="laura").exists())
        self.assertEqual(respuesta.status_code, 200)


# Pruebas para el inicio y cierre de sesión
class SesionTests(TestCase):
    # Se crea un usuario base para usar en las pruebas de sesión
    def setUp(self):
        self.usuario = User.objects.create_user("carlos", "carlos@correo.example", "ClaveSegura#2026")

    # Se verifica que con credenciales correctas el usuario entre al sitio
    def test_login_correcto(self):
        respuesta = self.client.post(reverse("login"), {"username": "carlos", "password": "ClaveSegura#2026"})
        self.assertRedirects(respuesta, reverse("inicio"))

    # Se comprueba que con una contraseña incorrecta se muestre el mensaje de error
    def test_login_incorrecto_muestra_error(self):
        respuesta = self.client.post(reverse("login"), {"username": "carlos", "password": "mala"})
        self.assertContains(respuesta, "Usuario o contraseña incorrectos.")

    # Se valida que al intentar entrar a una página protegida sin sesión, redirija al login con el parámetro next
    def test_pagina_protegida_redirige_al_login_con_next(self):
        respuesta = self.client.get(reverse("perfil"))
        self.assertRedirects(respuesta, f"{reverse('login')}?next={reverse('perfil')}")

    # Se prueba que después de iniciar sesión, el usuario vuelva a la página que había pedido originalmente
    def test_login_vuelve_a_la_pagina_solicitada(self):
        destino = reverse("perfil")
        respuesta = self.client.post(
            reverse("login"), {"username": "carlos", "password": "ClaveSegura#2026", "next": destino}
        )
        self.assertRedirects(respuesta, destino)

    # Se verifica que no se pueda redirigir a un sitio externo después del login por seguridad
    def test_login_no_redirige_a_sitios_externos(self):
        respuesta = self.client.post(
            reverse("login"),
            {"username": "carlos", "password": "ClaveSegura#2026", "next": "https://sitio-malicioso.example/"},
        )
        self.assertRedirects(respuesta, reverse("inicio"))

    # Se comprueba que el logout solo funcione con POST y que cierre la sesión correctamente
    def test_logout_solo_acepta_post(self):
        self.client.force_login(self.usuario)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        respuesta = self.client.post(reverse("logout"))
        self.assertRedirects(respuesta, reverse("inicio"))
        self.assertEqual(self.client.get(reverse("perfil")).status_code, 302)

    # Se valida que para agregar una mascota sea necesario tener la sesión iniciada
    def test_nueva_mascota_exige_sesion(self):
        respuesta = self.client.get(reverse("nueva_mascota"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta.url)


# Pruebas para los roles de Cliente y Administrador
class RolesTests(TestCase):
    # Se crean los roles y dos usuarios de prueba: uno cliente y otro administrador
    def setUp(self):
        self.cliente_rol, self.admin_rol = crear_roles()
        self.cliente = User.objects.create_user("cliente", "c@correo.example", "ClaveSegura#2026")
        self.cliente.groups.add(self.cliente_rol)
        self.admin = User.objects.create_user("admin1", "a@correo.example", "ClaveSegura#2026", is_staff=True)
        self.admin.groups.add(self.admin_rol)

    # Se verifica que llamar a crear_roles varias veces no duplique los grupos en la base de datos
    def test_crear_roles_es_idempotente(self):
        crear_roles()
        crear_roles()
        self.assertEqual(Group.objects.filter(name__in=[ROL_CLIENTE, ROL_ADMINISTRADOR]).count(), 2)

    # Se comprueba que la función es_administrador identifique correctamente a cada tipo de usuario
    def test_es_administrador(self):
        self.assertTrue(es_administrador(self.admin))
        self.assertFalse(es_administrador(self.cliente))

    # Se valida que un cliente no pueda acceder a la vista de inicializar datos
    def test_cliente_no_puede_inicializar_datos(self):
        self.client.force_login(self.cliente)
        respuesta = self.client.get(reverse("inicializar"))
        self.assertRedirects(respuesta, reverse("inicio"))

    # Se verifica que un administrador sí pueda acceder a la vista de inicializar datos
    def test_administrador_si_puede_inicializar_datos(self):
        self.client.force_login(self.admin)
        respuesta = self.client.get(reverse("inicializar"))
        self.assertRedirects(respuesta, reverse("lista_productos"))

    # Se comprueba que un cliente no pueda entrar al panel de administración
    def test_cliente_no_entra_al_panel_de_administracion(self):
        self.client.force_login(self.cliente)
        respuesta = self.client.get("/admin/app_catalogo/producto/")
        self.assertEqual(respuesta.status_code, 302)

    # Se valida que un administrador sí pueda gestionar el inventario desde el panel
    def test_administrador_gestiona_inventario_en_el_panel(self):
        self.client.force_login(self.admin)
        respuesta = self.client.get("/admin/app_catalogo/producto/")
        self.assertEqual(respuesta.status_code, 200)