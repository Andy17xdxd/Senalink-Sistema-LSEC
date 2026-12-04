"""Dependencias de FastAPI: quién hace la petición y qué rol tiene (RF-01, RNF-05)."""
import uuid
from dataclasses import dataclass
from datetime import timedelta

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .acciones import Accion, Nivel
from .config import get_settings
from .database import get_db
from .models import RolUsuario, Sesion, Usuario
from .security import decodificar_token, utcnow
from .services import auditoria

_bearer = HTTPBearer(auto_error=False)


@dataclass
class Actor:
    usuario: Usuario
    sesion: Sesion
    ip: str | None


def ip_cliente(request: Request) -> str | None:
    return request.client.host if request.client else None


def _no_autenticado(detalle: str = "No autenticado") -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detalle, headers={"WWW-Authenticate": "Bearer"})


def obtener_actor(request: Request, cred: HTTPAuthorizationCredentials | None = Depends(_bearer),
                  db: Session = Depends(get_db)) -> Actor:
    """Valida el token y la sesión guardada en la base (cerrada o inactiva => 401)."""
    if cred is None:
        raise _no_autenticado()
    try:
        carga = decodificar_token(cred.credentials)
        sesion_id = uuid.UUID(carga["jti"])
    except (jwt.PyJWTError, ValueError, KeyError):
        raise _no_autenticado("Token no válido o vencido")

    sesion = db.get(Sesion, sesion_id)
    if sesion is None or sesion.cerrada_en is not None or str(sesion.usuario_id) != carga["sub"]:
        raise _no_autenticado("Sesión cerrada")
    usuario = db.get(Usuario, sesion.usuario_id)
    if usuario is None or not usuario.activo:
        raise _no_autenticado("Cuenta desactivada")

    ip = ip_cliente(request)
    ahora = utcnow()
    limite = timedelta(minutes=get_settings().inactividad_minutos)
    if ahora - sesion.ultima_actividad > limite:                    # RF-01: 15 minutos sin actividad
        sesion.cerrada_en = ahora
        auditoria.registrar(db, Accion.SESION_EXPIRADA, usuario_id=usuario.id, ip=ip, commit=True)
        raise _no_autenticado("Sesión cerrada por inactividad")

    sesion.ultima_actividad = ahora
    db.commit()
    return Actor(usuario=usuario, sesion=sesion, ip=ip)


def requiere_rol(*roles: RolUsuario):
    """Exige uno de los roles. Si no lo tiene: 403 y queda registrado (RF-11)."""
    def dependencia(request: Request, actor: Actor = Depends(obtener_actor),
                    db: Session = Depends(get_db)) -> Actor:
        if actor.usuario.rol not in roles:
            auditoria.registrar(db, Accion.ACCESO_DENEGADO, usuario_id=actor.usuario.id,
                                nivel=Nivel.ADVERTENCIA, ip=actor.ip,
                                detalle={"ruta": request.url.path, "metodo": request.method}, commit=True)
            raise HTTPException(status.HTTP_403_FORBIDDEN, "No tiene permisos para esta operación")
        return actor
    return dependencia


solo_admin = requiere_rol(RolUsuario.ADMINISTRADOR)
personal_o_admin = requiere_rol(RolUsuario.PERSONAL, RolUsuario.ADMINISTRADOR)
