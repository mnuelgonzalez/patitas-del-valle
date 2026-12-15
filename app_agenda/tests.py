from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from app_catalogo.models import Servicio
from app_usuarios.models import Mascota

from .models import Cita


# Esta funcion me sirve para calcular una fecha futura automatica
# asi no tengo que escribir fechas fijas y me aseguro de que siempre sea un dia valido
def proxima_fecha(dia_semana, hora=10, minuto=0):
    ahora = timezone.localtime()
    dias = (dia_semana - ahora.weekday()) % 7 or 7
    fecha = ahora + timedelta(days=dias)
    return fecha.replace(hour=hora, minute=minuto, second=0, microsecond=0)


# Convierto la fecha al formato de texto que espera el input del formulario HTML
def como_texto(fecha):
    return fecha.strftime("%Y-%m-%dT%H:%M")


class AgendaTests(TestCase):
    
    # Aqui creo los datos falsos que voy a usar en todas las pruebas
    # como un servicio, dos usuarios, una mascota y la url de la vista
    def setUp(self):
        self.servicio = Servicio.objects.create(
            nombre="Baño y corte", tipo="PELUQUERIA", precio=65000
        )
        self.usuario = User.objects.create_user(
            "marta", "marta@correo.example", "ClaveSegura#2026"
        )
        self.otro = User.objects.create_user(
            "jorge", "jorge@correo.example", "ClaveSegura#2026"
        )
        self.mascota = Mascota.objects.create(
            propietario=self.usuario, nombre="Rocky", especie="PERRO"
        )
        self.url = reverse("agendar", args=[self.servicio.id])

    # Esta funcion me ayuda a simular que el cliente esta enviando el formulario
    # para no tener que repetir todo el codigo en cada prueba
    def solicitar(self, fecha_texto, mascota=None):
        mascota = mascota or self.mascota
        return self.client.post(
            self.url,
            {"mascota": mascota.id, "fecha_hora": fecha_texto, "observaciones": ""},
        )

    # Verifico que si no estoy logueado, me mande a la pagina de login
    def test_agendar_exige_iniciar_sesion(self):
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta.url)

    # Si el usuario no tiene mascotas registradas, lo redirige a crear una
    def test_sin_mascotas_se_envia_a_registrar_una(self):
        self.client.force_login(self.otro)
        respuesta = self.client.get(self.url)
        self.assertRedirects(respuesta, reverse("nueva_mascota"))

    # Pruebo que una cita normal se guarde correctamente con estado SOLICITADA
    def test_cita_valida_queda_solicitada(self):
        self.client.force_login(self.usuario)
        respuesta = self.solicitar(como_texto(proxima_fecha(dia_semana=1)))
        self.assertRedirects(respuesta, reverse("mis_citas"))
        cita = Cita.objects.get()
        self.assertEqual(cita.estado, "SOLICITADA")
        self.assertEqual(cita.cliente, self.usuario)

    # Compruebo que el sistema rechace las citas los domingos
    def test_domingo_es_rechazado(self):
        self.client.force_login(self.usuario)
        respuesta = self.solicitar(como_texto(proxima_fecha(dia_semana=6)))
        self.assertContains(respuesta, "No atendemos los domingos.")
        self.assertEqual(Cita.objects.count(), 0)

    # Verifico que rechace las citas fuera del horario de atencion
    def test_fuera_de_horario_es_rechazado(self):
        self.client.force_login(self.usuario)
        respuesta = self.solicitar(como_texto(proxima_fecha(dia_semana=2, hora=19)))
        self.assertContains(respuesta, "El horario de atención es de 8:00 a.m. a 5:00 p.m.")

    # Solo permito agendar en punto o y media, no a otros minutos
    def test_minutos_distintos_de_cero_o_treinta_son_rechazados(self):
        self.client.force_login(self.usuario)
        respuesta = self.solicitar(como_texto(proxima_fecha(dia_semana=2, hora=10, minuto=15)))
        self.assertContains(respuesta, "en punto o y media")

    # No debe dejar agendar para fechas que ya pasaron
    def test_fecha_pasada_es_rechazada(self):
        self.client.force_login(self.usuario)
        ayer = timezone.localtime() - timedelta(days=1)
        respuesta = self.solicitar(como_texto(ayer))
        self.assertContains(respuesta, "al menos una hora de anticipación")

    # Si escribo la fecha con un formato invalido, debe mostrar un error
    def test_fecha_con_formato_invalido(self):
        self.client.force_login(self.usuario)
        respuesta = self.solicitar("mañana a las tres")
        self.assertContains(respuesta, "Indique una fecha y hora válidas.")

    # Evito que dos personas puedan agendar exactamente a la misma hora
    def test_el_mismo_horario_no_se_puede_reservar_dos_veces(self):
        fecha = como_texto(proxima_fecha(dia_semana=3))
        self.client.force_login(self.usuario)
        self.solicitar(fecha)

        otra_mascota = Mascota.objects.create(
            propietario=self.otro, nombre="Luna", especie="GATO"
        )
        self.client.force_login(self.otro)
        respuesta = self.solicitar(fecha, mascota=otra_mascota)

        self.assertContains(respuesta, "Ese horario ya está reservado")
        self.assertEqual(Cita.objects.count(), 1)

    # Si cancelo una cita, ese horario vuelve a estar disponible para otro
    def test_un_horario_cancelado_vuelve_a_quedar_libre(self):
        fecha = como_texto(proxima_fecha(dia_semana=4))
        self.client.force_login(self.usuario)
        self.solicitar(fecha)
        cita = Cita.objects.get()
        self.client.post(reverse("cancelar_cita", args=[cita.id]))

        otra_mascota = Mascota.objects.create(
            propietario=self.otro, nombre="Luna", especie="GATO"
        )
        self.client.force_login(self.otro)
        self.solicitar(fecha, mascota=otra_mascota)
        self.assertEqual(Cita.objects.exclude(estado="CANCELADA").count(), 1)

    # Nadie puede agendar usando la mascota de otro usuario por seguridad
    def test_no_se_puede_agendar_con_la_mascota_de_otro_cliente(self):
        self.client.force_login(self.otro)
        Mascota.objects.create(propietario=self.otro, nombre="Luna", especie="GATO")
        respuesta = self.solicitar(
            como_texto(proxima_fecha(dia_semana=1)), mascota=self.mascota
        )
        self.assertContains(respuesta, "Seleccione una de sus mascotas.")
        self.assertEqual(Cita.objects.count(), 0)

    # Si intento cancelar la cita de otro usuario, me debe dar error 404
    def test_cancelar_cita_ajena_da_404(self):
        self.client.force_login(self.usuario)
        self.solicitar(como_texto(proxima_fecha(dia_semana=1)))
        cita = Cita.objects.get()

        self.client.force_login(self.otro)
        self.assertEqual(
            self.client.post(reverse("cancelar_cita", args=[cita.id])).status_code, 404
        )

    # En mi lista de citas no deben aparecer las de otros clientes
    def test_mis_citas_no_muestra_citas_ajenas(self):
        self.client.force_login(self.usuario)
        self.solicitar(como_texto(proxima_fecha(dia_semana=1)))
        self.client.force_login(self.otro)
        respuesta = self.client.get(reverse("mis_citas"))
        self.assertNotContains(respuesta, "Rocky")