"""Inicio y cierre de sesión (RF-01)."""
import re
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..acciones import Accion, Nivel
from ..config import get_settings
from ..models import Sesion, Usuario
from ..schemas import LoginIn, TokenOut, UsuarioOut
from ..security import crear_token, utcnow, verificar_con_relleno, verify_password
from . import auditoria

MENSAJE_CREDENCIALES = "Usuario o contraseña incorrectos"      # sin decir cuál de los dos falló
_PARECE_USUARIO = re.compile(r"^[\w.@+-]{3,150}$")


def iniciar_sesion(db: Session, datos: LoginIn, ip: str | None) -> TokenOut:
    s = get_settings()
    ahora = utcnow()
    nombre = datos.usuario.strip().lower()
    # FOR UPDATE: si llegan dos intentos a la vez, el contador de fallos no se pierde.
    usuario = db.scalar(select(Usuario).where(Usuario.usuario == nombre).with_for_update())

    if usuario is None:
        verificar_con_relleno(datos.password)
        auditoria.registrar(db, Accion.INICIO_SESION_FALLIDO, nivel=Nivel.ADVERTENCIA, ip=ip,
                            usuario_texto=nombre if _PARECE_USUARIO.match(nombre) else "(formato no válido)",
                            detalle={"motivo": "usuario_inexistente"}, commit=True)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, MENSAJE_CREDENCIALES)

    if usuario.bloqueado_hasta and usuario.bloqueado_hasta > ahora:
        minutos = int((usuario.bloqueado_hasta - ahora).total_seconds() // 60) + 1
        auditoria.registrar(db, Accion.INICIO_SESION_BLOQUEADO, usuario_id=usuario.id,
                            nivel=Nivel.ADVERTENCIA, ip=ip, commit=True)
        raise HTTPException(status.HTTP_423_LOCKED,
                            f"Cuenta bloqueada temporalmente. Intente de nuevo en {minutos} minuto(s).")

    clave_ok = verify_password(datos.password, usuario.password_hash)

    if not clave_ok:
        usuario.intentos_fallidos += 1
        detalle = {"motivo": "contrasena_incorrecta", "intentos": usuario.intentos_fallidos}
        auditoria.registrar(db, Accion.INICIO_SESION_FALLIDO, usuario_id=usuario.id,
                            nivel=Nivel.ADVERTENCIA, ip=ip, detalle=detalle)
        if usuario.intentos_fallidos >= s.max_intentos_fallidos:
            usuario.bloqueado_hasta = ahora + timedelta(minutes=s.bloqueo_minutos)
            usuario.intentos_fallidos = 0
            auditoria.registrar(db, Accion.CUENTA_BLOQUEADA, usuario_id=usuario.id, nivel=Nivel.ADVERTENCIA,
                                ip=ip, detalle={"minutos": s.bloqueo_minutos})
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, MENSAJE_CREDENCIALES)

    if not usuario.activo:
        auditoria.registrar(db, Accion.INICIO_SESION_FALLIDO, usuario_id=usuario.id, nivel=Nivel.ADVERTENCIA,
                            ip=ip, detalle={"motivo": "cuenta_inactiva"}, commit=True)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, MENSAJE_CREDENCIALES)

    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta = None
    usuario.ultimo_acceso = ahora
    sesion = Sesion(usuario_id=usuario.id, ip=ip, creada_en=ahora, ultima_actividad=ahora)
    db.add(sesion)
    db.flush()
    auditoria.registrar(db, Accion.INICIO_SESION_OK, usuario_id=usuario.id, ip=ip,
                        detalle={"sesion": str(sesion.id)})
    db.commit()
    return TokenOut(access_token=crear_token(usuario.id, sesion.id),
                    inactividad_minutos=s.inactividad_minutos,
                    usuario=UsuarioOut.model_validate(usuario))


def cerrar_sesion(db: Session, usuario: Usuario, sesion: Sesion, ip: str | None) -> None:
    sesion.cerrada_en = utcnow()
    auditoria.registrar(db, Accion.CIERRE_SESION, usuario_id=usuario.id, ip=ip,
                        detalle={"sesion": str(sesion.id)})
    db.commit()


def cerrar_sesiones_de(db: Session, usuario_id: int) -> None:
    """Cierra todas las sesiones abiertas de un usuario (al desactivarlo o restablecer su clave)."""
    db.execute(update(Sesion).where(Sesion.usuario_id == usuario_id, Sesion.cerrada_en.is_(None))
               .values(cerrada_en=utcnow()))
