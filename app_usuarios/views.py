from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .models import Mascota, Perfil
from .permisos import crear_roles

# lista de barrios de cali que aceptamos en el registro
BARRIOS_VALIDOS = [
    "San Fernando", "Granada", "El Peñón", "San Antonio", 
    "Centro", "Ciudad Jardín", "Menga", "Pance", "Cañaveralejo", "Alfonso López"
]

CAMPOS_REGISTRO = ("username", "first_name", "last_name", "email", "telefono", "direccion", "barrio")


# se valida que todos los datos del formulario esten bien antes de guardar
def validar_registro(datos, password, password2, email2):
    errores = []

    if not datos.get("first_name"):
        errores.append("El nombre es obligatorio.")
    elif len(datos["first_name"]) < 2:
        errores.append("El nombre debe tener al menos 2 letras.")

    if not datos.get("last_name"):
        errores.append("El apellido es obligatorio.")
    elif len(datos["last_name"]) < 2:
        errores.append("El apellido debe tener al menos 2 letras.")

    if not datos.get("username"):
        errores.append("El nombre de usuario es obligatorio.")
    elif len(datos["username"]) > 150:
        errores.append("El nombre de usuario no puede superar los 150 caracteres.")
    elif User.objects.filter(username__iexact=datos["username"]).exists():
        errores.append("Ese nombre de usuario ya está en uso.")

    if not datos.get("email"):
        errores.append("El correo electrónico es obligatorio.")
    elif "@" not in datos["email"] or "." not in datos["email"].split("@")[-1]:
        errores.append("El correo electrónico no es válido.")
    elif User.objects.filter(email__iexact=datos["email"]).exists():
        errores.append("Ya existe una cuenta con ese correo electrónico.")
    elif email2 != datos["email"]:
        errores.append("Los correos electrónicos no coinciden.")

    if not datos.get("telefono"):
        errores.append("El teléfono es obligatorio.")
    elif not datos["telefono"].isdigit():
        errores.append("El teléfono debe contener solo números.")
    elif len(datos["telefono"]) != 10:
        errores.append("El teléfono debe tener 10 dígitos.")

    if not datos.get("direccion"):
        errores.append("La dirección es obligatoria.")
    elif len(datos["direccion"]) < 5:
        errores.append("La dirección debe tener al menos 5 caracteres.")

    if not datos.get("barrio"):
        errores.append("El barrio es obligatorio.")
    elif datos["barrio"] not in BARRIOS_VALIDOS:
        errores.append("Seleccione un barrio válido de la lista.")

    if not password:
        errores.append("La contraseña es obligatoria.")
    elif password != password2:
        errores.append("Las contraseñas no coinciden.")
    else:
        # validador que trae django por defecto para que no pongan contraseñas faciles
        try:
            validate_password(password)
        except ValidationError as error:
            errores.extend(error.messages)

    return errores


def registro(request):
    if request.user.is_authenticated:
        return redirect("inicio")

    errores = []
    datos = {}

    if request.method == "POST":
        datos = {campo: request.POST.get(campo, "").strip() for campo in CAMPOS_REGISTRO}
        password = request.POST.get("password", "")
        password2 = request.POST.get("password2", "")
        email2 = request.POST.get("email2", "").strip()
        errores = validar_registro(datos, password, password2, email2)

        if not errores:
            usuario = User.objects.create_user(
                username=datos["username"],
                email=datos["email"],
                password=password,
                first_name=datos["first_name"],
                last_name=datos["last_name"],
            )
            # creacion del perfil con los datos extra que django no maneja por defecto
            Perfil.objects.create(
                usuario=usuario,
                telefono=datos["telefono"],
                direccion=datos["direccion"],
                barrio=datos["barrio"],
            )

            # Asignacion del rol de cliente apenas se crea
            cliente, _ = crear_roles()
            usuario.groups.add(cliente)

            login(request, usuario)
            messages.success(
                request,
                f"¡Bienvenido(a), {usuario.first_name} {usuario.last_name}! Su cuenta fue creada correctamente.",
            )
            return redirect("inicio")

    return render(request, "app_usuarios/registro.html", {
        "errores": errores, 
        "datos": datos,
        "barrios_validos": BARRIOS_VALIDOS,
    })


def iniciar_sesion(request):
    if request.user.is_authenticated:
        return redirect("inicio")

    siguiente = request.POST.get("next") or request.GET.get("next", "")
    error = None

    if request.method == "POST":
        usuario = authenticate(
            request,
            username=request.POST.get("username", "").strip(),
            password=request.POST.get("password", ""),
        )
        if usuario is not None:
            login(request, usuario)
            messages.success(request, f"Hola de nuevo, {usuario.first_name or usuario.username}.")
            
            # valida que la url a la que lo voy a mandar sea segura para evitar hacks
            destino_seguro = url_has_allowed_host_and_scheme(
                siguiente, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            )
            if siguiente and destino_seguro:
                return redirect(siguiente)
            return redirect("inicio")
        error = "Usuario o contraseña incorrectos."

    return render(request, "app_usuarios/login.html", {"error": error, "siguiente": siguiente})


@require_POST
def cerrar_sesion(request):
    logout(request)
    messages.info(request, "Su sesión se cerró correctamente.")
    return redirect("inicio")


@login_required
def perfil(request):
    perfil_cliente, _ = Perfil.objects.get_or_create(usuario=request.user)
    mascotas = Mascota.objects.filter(propietario=request.user)
    return render(request, "app_usuarios/perfil.html", {"perfil": perfil_cliente, "mascotas": mascotas})


@login_required
def nueva_mascota(request):
    errores = []
    datos = {}

    if request.method == "POST":
        datos = {campo: request.POST.get(campo, "").strip() for campo in ("nombre", "especie", "raza", "edad_anios")}
        especies_validas = [codigo for codigo, _ in Mascota.ESPECIES]

        if not datos["nombre"]:
            errores.append("El nombre de la mascota es obligatorio.")
        if datos["especie"] not in especies_validas:
            errores.append("Seleccione una especie válida.")
        if not datos["edad_anios"].isdigit() or int(datos["edad_anios"]) > 40:
            errores.append("La edad debe ser un número entero entre 0 y 40.")

        if not errores:
            Mascota.objects.create(
                propietario=request.user,
                nombre=datos["nombre"],
                especie=datos["especie"],
                raza=datos["raza"],
                edad_anios=int(datos["edad_anios"]),
            )
            messages.success(request, f"{datos['nombre']} fue registrado(a) correctamente.")
            return redirect("perfil")

    return render(
        request,
        "app_usuarios/mascota_form.html",
        {"errores": errores, "datos": datos, "especies": Mascota.ESPECIES},
    )