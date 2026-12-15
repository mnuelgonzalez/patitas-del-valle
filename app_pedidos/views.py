from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_datetime
from django.utils import timezone
from django.views.decorators.http import require_POST

from app_agenda.models import Cita
from app_catalogo.models import Producto, Servicio
from app_usuarios.models import Mascota, Perfil
from app_usuarios.permisos import es_administrador

from . import carrito
from .models import DetallePedido, Pedido


def ver_carrito(request):
    items, total = carrito.detallar(request)
    return render(request, "app_pedidos/carrito.html", {"items": items, "total": total})


@require_POST
def agregar_al_carrito(request, id):
    producto = get_object_or_404(Producto, id=id, disponible=True)
    cantidad = max(1, carrito.entero(request.POST.get("cantidad"), 1))
    ya_en_carrito = carrito.cantidad_de_producto(request, producto.id)

    # valida que no se pasen del stock, si no les tiro error
    if ya_en_carrito + cantidad > producto.stock:
        disponibles = max(0, producto.stock - ya_en_carrito)
        messages.error(
            request,
            f"No hay suficiente inventario de «{producto.nombre}». Puede agregar hasta {disponibles} unidad(es) más.",
        )
        return redirect("detalle_producto", id=producto.id)

    carrito.agregar_producto(request, producto.id, cantidad)
    messages.success(request, f"«{producto.nombre}» se agregó al carrito.")
    return redirect("ver_carrito")


@require_POST
def agregar_servicio_al_carrito(request, id):
    servicio = get_object_or_404(Servicio, id=id, activo=True)
    cantidad = max(1, carrito.entero(request.POST.get("cantidad"), 1))
    
    carrito.agregar_servicio(request, servicio.id, cantidad)
    messages.success(request, f"«{servicio.nombre}» se agregó al carrito.")
    return redirect("ver_carrito")


@require_POST
def actualizar_carrito(request, id, tipo):
    if tipo == "producto":
        producto = get_object_or_404(Producto, id=id)
        cantidad = carrito.entero(request.POST.get("cantidad"), 1)
        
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


@require_POST
def quitar_del_carrito(request, id, tipo):
    if tipo == "producto":
        carrito.quitar_producto(request, id)
        messages.info(request, "Producto retirado del carrito.")
    elif tipo == "servicio":
        carrito.quitar_servicio(request, id)
        messages.info(request, "Servicio retirado del carrito.")
    return redirect("ver_carrito")


@require_POST
def vaciar_carrito(request):
    carrito.vaciar(request)
    messages.info(request, "Su carrito quedó vacío.")
    return redirect("ver_carrito")


@login_required
def confirmar_pedido(request):
    items, total = carrito.detallar(request)
    if not items:
        messages.warning(request, "Su carrito está vacío. Agregue productos o servicios antes de confirmar.")
        return redirect("lista_productos")

    # si hay servicios en el carrito, muestra el formulario para agendar
    hay_servicios = any(item["tipo"] == "servicio" for item in items)
    mascotas_del_cliente = Mascota.objects.filter(propietario=request.user) if hay_servicios else []

    perfil = Perfil.objects.filter(usuario=request.user).first()
    datos = {
        "direccion_entrega": perfil.direccion if perfil else "",
        "metodo_pago": "CONTRAENTREGA",
        "notas": "",
        "fecha_cita": "",
        "mascota_id": "",
    }
    errores = []

    if request.method == "POST":
        datos = {
            "direccion_entrega": request.POST.get("direccion_entrega", "").strip(),
            "metodo_pago": request.POST.get("metodo_pago", ""),
            "notas": request.POST.get("notas", "").strip(),
            "fecha_cita": request.POST.get("fecha_cita", "").strip(),
            "mascota_id": request.POST.get("mascota_id", "").strip(),
        }
        metodos_validos = [codigo for codigo, _ in Pedido.METODOS_PAGO]

        if not datos["direccion_entrega"]:
            errores.append("La dirección de entrega es obligatoria.")
        if datos["metodo_pago"] not in metodos_validos:
            errores.append("Seleccione un método de pago válido.")
        
        # valida la mascota solo si compraron servicios
        if hay_servicios:
            if not datos["mascota_id"]:
                errores.append("Debe seleccionar una mascota para la cita.")
            elif not Mascota.objects.filter(id=datos["mascota_id"], propietario=request.user).exists():
                errores.append("La mascota seleccionada no es válida.")

        # valida la fecha de la cita
        if hay_servicios and not datos["fecha_cita"]:
            errores.append("Debe seleccionar una fecha y hora para la cita.")
        elif hay_servicios and datos["fecha_cita"]:
            fecha_cita = parse_datetime(datos["fecha_cita"])
            if fecha_cita is None:
                errores.append("La fecha y hora de la cita no es válida.")
            else:
                # esto me dio problemas con la zona horaria, toca volverlo aware para poder compararlo
                if timezone.is_naive(fecha_cita):
                    fecha_cita = timezone.make_aware(fecha_cita)
                
                if fecha_cita < timezone.now():
                    errores.append("No puedes agendar una cita en el pasado.")
                elif fecha_cita.weekday() == 6:
                    errores.append("No atendemos los domingos.")
                elif fecha_cita.hour < 8 or fecha_cita.hour >= 17:
                    errores.append("El horario de atención es de 8:00 a.m. a 5:00 p.m.")

        # valida que los productos sigan disponibles por si alguien los compró antes
        for item in items:
            if item["tipo"] == "producto":
                producto = item["producto"]
                if not producto.disponible:
                    errores.append(f"«{producto.nombre}» ya no está disponible.")
                elif item["cantidad"] > producto.stock:
                    errores.append(f"Solo quedan {producto.stock} unidad(es) de «{producto.nombre}».")

        if total < 20000:
            errores.append("El valor mínimo del pedido es $20.000.")
            
        if not errores:
            # uso atomic para que si falla algo a la mitad, no se guarde el pedido a medias
            with transaction.atomic():
                pedido = Pedido.objects.create(
                    cliente=request.user,
                    direccion_entrega=datos["direccion_entrega"],
                    metodo_pago=datos["metodo_pago"],
                    notas=datos["notas"],
                    total=total,
                )
                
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
                        
                        # creo la cita automatica para cada servicio que compró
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

            carrito.vaciar(request)
            messages.success(request, f"¡Gracias por su compra! Su pedido #{pedido.id} fue registrado.")
            
            if hay_servicios:
                cantidad_servicios = sum(1 for item in items if item["tipo"] == "servicio")
                fecha_legible = datos["fecha_cita"].replace("T", " ")
                if cantidad_servicios == 1:
                    messages.success(request, f"Tu cita fue agendada para el {fecha_legible}")
                else:
                    messages.success(request, f"Se agendaron {cantidad_servicios} servicios para el {fecha_legible}")
            
            return redirect("detalle_pedido", id=pedido.id)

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


@login_required
def mis_pedidos(request):
    pedidos = Pedido.objects.filter(cliente=request.user)
    return render(request, "app_pedidos/mis_pedidos.html", {"pedidos": pedidos})


@login_required
def detalle_pedido(request, id):
    # los admins pueden ver cualquier pedido, los clientes solo los suyos
    if es_administrador(request.user):
        pedido = get_object_or_404(Pedido, id=id)
    else:
        pedido = get_object_or_404(Pedido, id=id, cliente=request.user)
    return render(request, "app_pedidos/pedido_detalle.html", {"pedido": pedido})