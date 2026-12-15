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

# Lista de barrios válidos de Cali para usar en el formulario de registro
BARRIOS_VALIDOS = [
    "San Fernando", "Granada", "El Peñón", "San Antonio", 
    "Centro", "Ciudad Jardín", "Menga", "Pance", "Cañaveralejo", "Alfonso López"
]

# Tupla con los nombres de los campos que se van a recibir en el formulario de registro
CAMPOS_REGISTRO = ("username", "first_name", "last_name", "email", "telefono", "direccion", "barrio")


# Función que valida todos los campos del formulario de registro y devuelve una lista de errores
def validar_registro(datos, password, password2, email2):
    errores = []

    # Se revisa que el nombre no esté vacío y tenga al menos 2 letras
    if not datos.get("first_name"):
        errores.append("El nombre es obligatorio.")
    elif len(datos["first_name"]) < 2:
        errores.append("El nombre debe tener al menos 2 letras.")

    # Se revisa que el apellido no esté vacío y tenga al menos 2 letras
    if not datos.get("last_name"):
        errores.append("El apellido es obligatorio.")
    elif len(datos["last_name"]) < 2:
        errores.append("El apellido debe tener al menos 2 letras.")

    # Se revisa que el nombre de usuario no esté vacío, no sea muy largo y no exista ya en la base de datos
    if not datos.get("username"):
        errores.append("El nombre de usuario es obligatorio.")
    elif len(datos["username"]) > 150:
        errores.append("El nombre de usuario no puede superar los 150 caracteres.")
    elif User.objects.filter(username__iexact=datos["username"]).exists():
        errores.append("Ese nombre de usuario ya está en uso.")

    # Se valida el correo electrónico: que no esté vacío, tenga formato válido, no esté registrado y coincida con la confirmación
    if not datos.get("email"):
        errores.append("El correo electrónico es obligatorio.")
    elif "@" not in datos["email"] or "." not in datos["email"].split("@")[-1]:
        errores.append("El correo electrónico no es válido.")
    elif User.objects.filter(email__iexact=datos["email"]).exists():
        errores.append("Ya existe una cuenta con ese correo electrónico.")
    elif email2 != datos["email"]:
        errores.append("Los correos electrónicos no coinciden.")

    # Se valida el teléfono: que no esté vacío, contenga solo números y tenga 10 dígitos
    if not datos.get("telefono"):
        errores.append("El teléfono es obligatorio.")
    elif not datos["telefono"].isdigit():
        errores.append("El teléfono debe contener solo números.")
    elif len(datos["telefono"]) != 10:
        errores.append("El teléfono debe tener 10 dígitos.")

    # Se valida que la dirección no esté vacía y tenga al menos 5 caracteres
    if not datos.get("direccion"):
        errores.append("La dirección es obligatoria.")
    elif len(datos["direccion"]) < 5:
        errores.append("La dirección debe tener al menos 5 caracteres.")

    # Se valida que el barrio esté seleccionado y pertenezca a la lista de barrios válidos
    if not datos.get("barrio"):
        errores.append("El barrio es obligatorio.")
    elif datos["barrio"] not in BARRIOS_VALIDOS:
        errores.append("Seleccione un barrio válido de la lista.")

    # Se valida la contraseña: que no esté vacía, coincida con la confirmación y cumpla las reglas de Django
    if not password:
        errores.append("La contraseña es obligatoria.")
    elif password != password2:
        errores.append("Las contraseñas no coinciden.")
    else:
        try:
            validate_password(password)
        except ValidationError as error:
            errores.extend(error.messages)

    return errores


# Vista que maneja el registro de nuevos usuarios
def registro(request):
    # Si el usuario ya está logueado, no tiene sentido que se registre de nuevo
    if request.user.is_authenticated:
        return redirect("inicio")

    errores = []
    datos = {}

    if request.method == "POST":
        # Se extraen los datos del formulario y se les quitan los espacios en blanco al inicio y al final
        datos = {campo: request.POST.get(campo, "").strip() for campo in CAMPOS_REGISTRO}
        password = request.POST.get("password", "")
        password2 = request.POST.get("password2", "")
        email2 = request.POST.get("email2", "").strip()
        
        # Se llaman las validaciones y se guardan los errores encontrados
        errores = validar_registro(datos, password, password2, email2)

        # Si no hay errores, se crea el usuario, su perfil, se le asigna el rol Cliente y se inicia sesión
        if not errores:
            usuario = User.objects.create_user(
                username=datos["username"],
                email=datos["email"],
                password=password,
                first_name=datos["first_name"],
                last_name=datos["last_name"],
            )
            Perfil.objects.create(
                usuario=usuario,
                telefono=datos["telefono"],
                direccion=datos["direccion"],
                barrio=datos["barrio"],
            )

            cliente, _ = crear_roles()
            usuario.groups.add(cliente)

            login(request, usuario)
            messages.success(
                request,
                f"¡Bienvenido(a), {usuario.first_name} {usuario.last_name}! Su cuenta fue creada correctamente.",
            )
            return redirect("inicio")

    # Se envían los errores, los datos ingresados y la lista de barrios a la plantilla
    return render(request, "app_usuarios/registro.html", {
        "errores": errores, 
        "datos": datos,
        "barrios_validos": BARRIOS_VALIDOS,
    })


# Vista que maneja el inicio de sesión de los usuarios
def iniciar_sesion(request):
    # Si el usuario ya está logueado, se le redirige al inicio
    if request.user.is_authenticated:
        return redirect("inicio")

    # Se revisa si viene un parámetro "next" para redirigir al usuario a la página que pidió antes de loguearse
    siguiente = request.POST.get("next") or request.GET.get("next", "")
    error = None

    if request.method == "POST":
        # Se intenta autenticar al usuario con las credenciales que envió
        usuario = authenticate(
            request,
            username=request.POST.get("username", "").strip(),
            password=request.POST.get("password", ""),
        )
        if usuario is not None:
            login(request, usuario)
            messages.success(request, f"Hola de nuevo, {usuario.first_name or usuario.username}.")
            
            # Se valida que la URL de destino sea segura y pertenezca al mismo sitio
            destino_seguro = url_has_allowed_host_and_scheme(
                siguiente, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            )
            if siguiente and destino_seguro:
                return redirect(siguiente)
            return redirect("inicio")
        error = "Usuario o contraseña incorrectos."

    return render(request, "app_usuarios/login.html", {"error": error, "siguiente": siguiente})


# Vista que cierra la sesión del usuario. Solo acepta peticiones POST por seguridad
@require_POST
def cerrar_sesion(request):
    logout(request)
    messages.info(request, "Su sesión se cerró correctamente.")
    return redirect("inicio")


# Vista que muestra el perfil del usuario logueado y sus mascotas registradas
@login_required
def perfil(request):
    perfil_cliente, _ = Perfil.objects.get_or_create(usuario=request.user)
    mascotas = Mascota.objects.filter(propietario=request.user)
    return render(request, "app_usuarios/perfil.html", {"perfil": perfil_cliente, "mascotas": mascotas})


# Vista que permite al usuario agregar una nueva mascota a su perfil
@login_required
def nueva_mascota(request):
    errores = []
    datos = {}

    if request.method == "POST":
        # Se extraen los datos del formulario de la mascota
        datos = {campo: request.POST.get(campo, "").strip() for campo in ("nombre", "especie", "raza", "edad_anios")}
        especies_validas = [codigo for codigo, _ in Mascota.ESPECIES]

        # Se validan los campos de la mascota
        if not datos["nombre"]:
            errores.append("El nombre de la mascota es obligatorio.")
        if datos["especie"] not in especies_validas:
            errores.append("Seleccione una especie válida.")
        if not datos["edad_anios"].isdigit() or int(datos["edad_anios"]) > 40:
            errores.append("La edad debe ser un número entero entre 0 y 40.")

        # Si no hay errores, se guarda la mascota y se redirige al perfil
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

    # Se envían los errores, los datos ingresados y la lista de especies a la plantilla
    return render(
        request,
        "app_usuarios/mascota_form.html",
        {"errores": errores, "datos": datos, "especies": Mascota.ESPECIES},
    )