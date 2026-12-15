# Se importan las herramientas necesarias de Django: mensajes, login, transacciones, etc.
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_datetime
from django.utils import timezone
from django.views.decorators.http import require_POST

# Se importan los modelos de las otras apps que se van a usar
from app_agenda.models import Cita
from app_catalogo.models import Producto, Servicio
from app_usuarios.models import Mascota, Perfil
from app_usuarios.permisos import es_administrador

# Se importa el módulo del carrito y los modelos de pedidos
from . import carrito
from .models import DetallePedido, Pedido


# Vista que muestra el contenido del carrito con los items y el total
def ver_carrito(request):
    items, total = carrito.detallar(request)
    return render(request, "app_pedidos/carrito.html", {"items": items, "total": total})


# Vista que recibe el formulario para agregar un producto al carrito
# Solo acepta peticiones POST por seguridad
@require_POST
def agregar_al_carrito(request, id):
    # Se busca el producto y se verifica que esté disponible
    producto = get_object_or_404(Producto, id=id, disponible=True)
    
    # Se convierte la cantidad a entero, si no es válido se toma 1 por defecto
    cantidad = max(1, carrito.entero(request.POST.get("cantidad"), 1))
    ya_en_carrito = carrito.cantidad_de_producto(request, producto.id)

    # Se valida que no se supere el stock disponible
    if ya_en_carrito + cantidad > producto.stock:
        disponibles = max(0, producto.stock - ya_en_carrito)
        messages.error(
            request,
            f"No hay suficiente inventario de «{producto.nombre}». Puede agregar hasta {disponibles} unidad(es) más.",
        )
        return redirect("detalle_producto", id=producto.id)

    # Se agrega el producto al carrito y se muestra el mensaje de éxito
    carrito.agregar_producto(request, producto.id, cantidad)
    messages.success(request, f"«{producto.nombre}» se agregó al carrito.")
    return redirect("ver_carrito")


# Vista que recibe el formulario para agregar un servicio al carrito
@require_POST
def agregar_servicio_al_carrito(request, id):
    servicio = get_object_or_404(Servicio, id=id, activo=True)
    cantidad = max(1, carrito.entero(request.POST.get("cantidad"), 1))
    
    carrito.agregar_servicio(request, servicio.id, cantidad)
    messages.success(request, f"«{servicio.nombre}» se agregó al carrito.")
    return redirect("ver_carrito")


# Vista que actualiza la cantidad de un producto o servicio en el carrito
@require_POST
def actualizar_carrito(request, id, tipo):
    if tipo == "producto":
        producto = get_object_or_404(Producto, id=id)
        cantidad = carrito.entero(request.POST.get("cantidad"), 1)
        
        # Se valida que la nueva cantidad no supere el stock
        if cantidad > producto.stock:
            messages.error(request, f"Solo hay {producto.stock} unidad(es) de «{producto.nombre}».")
        else:
            carrito.fijar_producto(request, producto.id, cantidad)
            messages.info(request, "Carrito actualizado.")
    elif tipo == "servicio":
        servicio = get_object_or_404(Servicio, id=id)
        cantidad = carrito.entero(request.POST.get("cantidad"), 1)
        carrito.fijar_servicio(request, servicio.id, cantidad)
        messages.info(request, "Carrito actualizado.")
    
    return redirect("ver_carrito")


# Vista que quita un producto o servicio del carrito
@require_POST
def quitar_del_carrito(request, id, tipo):
    if tipo == "producto":
        carrito.quitar_producto(request, id)
        messages.info(request, "Producto retirado del carrito.")
    elif tipo == "servicio":
        carrito.quitar_servicio(request, id)
        messages.info(request, "Servicio retirado del carrito.")
    return redirect("ver_carrito")


# Vista que vacía el carrito completo
@require_POST
def vaciar_carrito(request):
    carrito.vaciar(request)
    messages.info(request, "Su carrito quedó vacío.")
    return redirect("ver_carrito")


# Vista que muestra el formulario de confirmación y procesa el pedido
# Requiere que el usuario esté logueado
@login_required
def confirmar_pedido(request):
    # Se obtienen los items del carrito y el total
    items, total = carrito.detallar(request)
    if not items:
        messages.warning(request, "Su carrito está vacío. Agregue productos o servicios antes de confirmar.")
        return redirect("lista_productos")

    # Se verifica si hay servicios en el carrito para mostrar el selector de cita
    hay_servicios = any(item["tipo"] == "servicio" for item in items)

    # Se obtienen las mascotas del cliente solo si hay servicios en el carrito
    mascotas_del_cliente = Mascota.objects.filter(propietario=request.user) if hay_servicios else []

    # Se carga el perfil del usuario para prellenar la dirección
    perfil = Perfil.objects.filter(usuario=request.user).first()
    datos = {
        "direccion_entrega": perfil.direccion if perfil else "",
        "metodo_pago": "CONTRAENTREGA",
        "notas": "",
        "fecha_cita": "",
        "mascota_id": "",
    }
    errores = []

    # Se procesa el formulario cuando el cliente envía la petición POST
    if request.method == "POST":
        datos = {
            "direccion_entrega": request.POST.get("direccion_entrega", "").strip(),
            "metodo_pago": request.POST.get("metodo_pago", ""),
            "notas": request.POST.get("notas", "").strip(),
            "fecha_cita": request.POST.get("fecha_cita", "").strip(),
            "mascota_id": request.POST.get("mascota_id", "").strip(),
        }
        metodos_validos = [codigo for codigo, _ in Pedido.METODOS_PAGO]

        # Validaciones básicas del formulario
        if not datos["direccion_entrega"]:
            errores.append("La dirección de entrega es obligatoria.")
        if datos["metodo_pago"] not in metodos_validos:
            errores.append("Seleccione un método de pago válido.")
        
        # Validación de la mascota si hay servicios en el carrito
        if hay_servicios:
            if not datos["mascota_id"]:
                errores.append("Debe seleccionar una mascota para la cita.")
            elif not Mascota.objects.filter(id=datos["mascota_id"], propietario=request.user).exists():
                errores.append("La mascota seleccionada no es válida.")

        # Validación de la fecha de la cita
        if hay_servicios and not datos["fecha_cita"]:
            errores.append("Debe seleccionar una fecha y hora para la cita.")
        elif hay_servicios and datos["fecha_cita"]:
            fecha_cita = parse_datetime(datos["fecha_cita"])
            if fecha_cita is None:
                errores.append("La fecha y hora de la cita no es válida.")
            else:
                # Se convierte el datetime a aware para poder compararlo con la hora actual
                if timezone.is_naive(fecha_cita):
                    fecha_cita = timezone.make_aware(fecha_cita)
                
                # No se permiten citas en el pasado
                if fecha_cita < timezone.now():
                    errores.append("No puedes agendar una cita en el pasado.")
                # No se atiende los domingos
                elif fecha_cita.weekday() == 6:
                    errores.append("No atendemos los domingos.")
                # Se valida el horario de atención
                elif fecha_cita.hour < 8 or fecha_cita.hour >= 17:
                    errores.append("El horario de atención es de 8:00 a.m. a 5:00 p.m.")

        # Se valida que los productos sigan disponibles y con stock suficiente
        for item in items:
            if item["tipo"] == "producto":
                producto = item["producto"]
                if not producto.disponible:
                    errores.append(f"«{producto.nombre}» ya no está disponible.")
                elif item["cantidad"] > producto.stock:
                    errores.append(f"Solo quedan {producto.stock} unidad(es) de «{producto.nombre}».")

        # Se valida el valor mínimo del pedido
        if total < 20000:
            errores.append("El valor mínimo del pedido es $20.000.")
            
        # Si no hay errores, se procede a crear el pedido
        if not errores:
            # Se usa transaction.atomic para que si algo falla, no se guarde nada a medias
            with transaction.atomic():
                pedido = Pedido.objects.create(
                    cliente=request.user,
                    direccion_entrega=datos["direccion_entrega"],
                    metodo_pago=datos["metodo_pago"],
                    notas=datos["notas"],
                    total=total,
                )
                
                # Se recorren los items para crear los detalles y descontar el stock
                for item in items:
                    if item["tipo"] == "producto":
                        producto = item["producto"]
                        DetallePedido.objects.create(
                            pedido=pedido,
                            producto=producto,
                            servicio=None,
                            nombre_producto=producto.nombre,
                            precio_unitario=producto.precio,
                            cantidad=item["cantidad"],
                        )
                        # Se descuenta el stock del producto
                        producto.stock -= item["cantidad"]
                        producto.save(update_fields=["stock"])
                    elif item["tipo"] == "servicio":
                        servicio = item["servicio"]
                        DetallePedido.objects.create(
                            pedido=pedido,
                            producto=None,
                            servicio=servicio,
                            nombre_producto=servicio.nombre,
                            precio_unitario=servicio.precio,
                            cantidad=item["cantidad"],
                        )
                        
                        # Se crea automáticamente la cita para cada servicio
                        if datos["fecha_cita"] and datos["mascota_id"]:
                            fecha_cita = parse_datetime(datos["fecha_cita"])
                            if timezone.is_naive(fecha_cita):
                                fecha_cita = timezone.make_aware(fecha_cita)
                            
                            mascota = Mascota.objects.get(id=datos["mascota_id"], propietario=request.user)
                            
                            Cita.objects.create(
                                cliente=request.user,
                                mascota=mascota,
                                servicio=servicio,
                                fecha_hora=fecha_cita,
                                estado="PROGRAMADA",
                            )

            # Se vacía el carrito después de crear el pedido exitosamente
            carrito.vaciar(request)
            messages.success(request, f"¡Gracias por su compra! Su pedido #{pedido.id} fue registrado.")
            
            # Se muestra un mensaje adicional sobre las citas agendadas
            if hay_servicios:
                cantidad_servicios = sum(1 for item in items if item["tipo"] == "servicio")
                fecha_legible = datos["fecha_cita"].replace("T", " ")
                if cantidad_servicios == 1:
                    messages.success(request, f"Tu cita fue agendada para el {fecha_legible}")
                else:
                    messages.success(request, f"Se agendaron {cantidad_servicios} servicios para el {fecha_legible}")
            
            return redirect("detalle_pedido", id=pedido.id)

    # Se envía toda la información necesaria a la plantilla del formulario
    contexto = {
        "items": items,
        "total": total,
        "datos": datos,
        "errores": errores,
        "metodos_pago": Pedido.METODOS_PAGO,
        "hay_servicios": hay_servicios,
        "mascotas_del_cliente": mascotas_del_cliente,
    }
    return render(request, "app_pedidos/confirmar.html", contexto)


# Vista que muestra la lista de pedidos del cliente logueado
@login_required
def mis_pedidos(request):
    pedidos = Pedido.objects.filter(cliente=request.user)
    return render(request, "app_pedidos/mis_pedidos.html", {"pedidos": pedidos})


# Vista que muestra el detalle de un pedido específico
# Los administradores pueden ver cualquier pedido, los clientes solo los suyos
@login_required
def detalle_pedido(request, id):
    if es_administrador(request.user):
        pedido = get_object_or_404(Pedido, id=id)
    else:
        pedido = get_object_or_404(Pedido, id=id, cliente=request.user)
    return render(request, "app_pedidos/pedido_detalle.html", {"pedido": pedido})