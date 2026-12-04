"""Gestión de cuentas (RF-11)."""
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..acciones import Accion
from ..deps import Actor
from ..models import RolUsuario, Usuario
from ..schemas import UsuarioCrear, UsuarioEditar
from ..security import hash_password
from . import auditoria
from .auth import cerrar_sesiones_de


def _obtener(db: Session, usuario_id: int) -> Usuario:
    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario no encontrado")
    return usuario


def _hay_otro_admin_activo(db: Session, excluyendo_id: int) -> bool:
    # Se bloquean las filas de administradores para que dos cambios simultáneos no dejen el sistema sin ninguno.
    ids = db.scalars(select(Usuario.id).where(Usuario.rol == RolUsuario.ADMINISTRADOR, Usuario.activo.is_(True))
                     .with_for_update()).all()
    return any(i != excluyendo_id for i in ids)


def listar(db: Session, activo: bool | None, rol: RolUsuario | None, q: str | None,
           limite: int, desplazamiento: int) -> list[Usuario]:
    consulta = select(Usuario).order_by(Usuario.id)
    if activo is not None:
        consulta = consulta.where(Usuario.activo == activo)
    if rol is not None:
        consulta = consulta.where(Usuario.rol == rol)
    if q:
        patron = f"%{q.strip().lower()}%"
        consulta = consulta.where(func.lower(Usuario.nombre_completo).like(patron) | Usuario.usuario.like(patron))
    return list(db.scalars(consulta.limit(limite).offset(desplazamiento)))


def obtener(db: Session, usuario_id: int) -> Usuario:
    return _obtener(db, usuario_id)


def crear(db: Session, datos: UsuarioCrear, actor: Actor) -> Usuario:
    usuario = Usuario(nombre_completo=datos.nombre_completo, usuario=datos.usuario, rol=datos.rol,
                      password_hash=hash_password(datos.password))
    db.add(usuario)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un usuario con ese nombre de usuario o correo")
    auditoria.registrar(db, Accion.USUARIO_CREADO, usuario_id=actor.usuario.id, ip=actor.ip,
                        entidad="usuario", entidad_id=usuario.id, detalle={"rol": datos.rol.value})
    db.commit()
    return usuario


def editar(db: Session, usuario_id: int, datos: UsuarioEditar, actor: Actor) -> Usuario:
    usuario = _obtener(db, usuario_id)
    cambios = datos.model_dump(exclude_unset=True, exclude_none=True)
    if not cambios:
        raise HTTPException(422, "No hay cambios para guardar")
    nuevo_rol = cambios.get("rol")
    if (nuevo_rol is not None and nuevo_rol != usuario.rol and usuario.rol == RolUsuario.ADMINISTRADOR
            and usuario.activo and not _hay_otro_admin_activo(db, usuario.id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "El sistema debe tener al menos un administrador activo")
    for campo, valor in cambios.items():
        setattr(usuario, campo, valor)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un usuario con ese nombre de usuario o correo")
    auditoria.registrar(db, Accion.USUARIO_EDITADO, usuario_id=actor.usuario.id, ip=actor.ip,
                        entidad="usuario", entidad_id=usuario.id, detalle={"campos": sorted(cambios)})
    db.commit()
    return usuario


def cambiar_estado(db: Session, usuario_id: int, activo: bool, actor: Actor) -> Usuario:
    usuario = _obtener(db, usuario_id)
    if not activo:
        if usuario.id == actor.usuario.id:
            raise HTTPException(status.HTTP_409_CONFLICT, "Un administrador no puede desactivarse a sí mismo")
        if usuario.rol == RolUsuario.ADMINISTRADOR and usuario.activo and not _hay_otro_admin_activo(db, usuario.id):
            raise HTTPException(status.HTTP_409_CONFLICT, "El sistema debe tener al menos un administrador activo")
    if usuario.activo != activo:
        usuario.activo = activo
        if not activo:
            cerrar_sesiones_de(db, usuario.id)        # la cuenta desactivada pierde sus sesiones abiertas
        auditoria.registrar(db, Accion.USUARIO_ESTADO, usuario_id=actor.usuario.id, ip=actor.ip,
                            entidad="usuario", entidad_id=usuario.id, detalle={"activo": activo})
        db.commit()
    return usuario


def restablecer_contrasena(db: Session, usuario_id: int, nueva: str, actor: Actor) -> None:
    usuario = _obtener(db, usuario_id)
    usuario.password_hash = hash_password(nueva)
    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta = None
    cerrar_sesiones_de(db, usuario.id)
    auditoria.registrar(db, Accion.CONTRASENA_RESTABLECIDA, usuario_id=actor.usuario.id, ip=actor.ip,
                        entidad="usuario", entidad_id=usuario.id)
    db.commit()
