"""Catálogo de expresiones, muestras de entrenamiento, alfabeto manual y estado del modelo (RF-10)."""
import re

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..acciones import Accion
from ..config import get_settings
from ..deps import Actor
from ..formatos import PERMITIDOS_EXPRESION, PERMITIDOS_LETRA
from ..models import EstadoModelo, Expresion, LetraAlfabeto, MuestraEntrenamiento
from ..schemas import ExpresionCrear, ExpresionEditar, MuestraCrear
from ..security import utcnow
from ..texto import normalizar_texto
from . import auditoria
from .recursos import borrar_archivo, guardar_recurso

LETRAS = list("ABCDEFGHIJKLMNÑOPQRSTUVWXYZ")
_CLAVE_BLOQUEO_CATALOGO = 7001


def _bloquear_catalogo(db: Session) -> None:
    """Candado hasta el fin de la transacción: evita pasarse de 30 expresiones activas si dos
    administradores guardan a la vez."""
    db.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": _CLAVE_BLOQUEO_CATALOGO})


def _contar_activas(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Expresion).where(Expresion.activa.is_(True))) or 0


def marcar_modelo_pendiente(db: Session) -> None:
    """RF-10: si cambian las expresiones o sus muestras, el modelo queda "pendiente de entrenamiento"."""
    db.execute(update(EstadoModelo).where(EstadoModelo.id == 1)
               .values(pendiente_entrenamiento=True, ultima_modificacion_catalogo=utcnow()))


def obtener_expresion(db: Session, expresion_id: int) -> Expresion:
    expresion = db.get(Expresion, expresion_id)
    if expresion is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Expresión no encontrada")
    return expresion


def _validar_duplicados(db: Session, codigo: str | None, normalizado: str | None, excluir_id: int | None = None) -> None:
    if codigo is not None:
        q = select(Expresion.id).where(Expresion.codigo == codigo)
        if excluir_id:
            q = q.where(Expresion.id != excluir_id)
        if db.scalar(q) is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe una expresión con ese código")
    if normalizado is not None:
        q = select(Expresion.id).where(Expresion.texto_normalizado == normalizado)
        if excluir_id:
            q = q.where(Expresion.id != excluir_id)
        if db.scalar(q) is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe una expresión con ese texto")


def listar_expresiones(db: Session, activa: bool | None, categoria: str | None, q: str | None,
                       limite: int, desplazamiento: int) -> list[Expresion]:
    consulta = select(Expresion).order_by(Expresion.id)
    if activa is not None:
        consulta = consulta.where(Expresion.activa == activa)
    if categoria:
        consulta = consulta.where(Expresion.categoria == categoria.strip().lower())
    if q:
        consulta = consulta.where(Expresion.texto_normalizado.like(f"%{normalizar_texto(q)}%"))
    return list(db.scalars(consulta.limit(limite).offset(desplazamiento)).unique())


def crear_expresion(db: Session, datos: ExpresionCrear, archivo: UploadFile, actor: Actor) -> Expresion:
    s = get_settings()
    _bloquear_catalogo(db)
    if _contar_activas(db) >= s.max_expresiones_activas:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"El catálogo ya tiene {s.max_expresiones_activas} expresiones activas")
    normalizado = normalizar_texto(datos.texto)
    _validar_duplicados(db, datos.codigo, normalizado)

    recurso = guardar_recurso(db, archivo, PERMITIDOS_EXPRESION, actor.usuario.id)
    try:
        expresion = Expresion(codigo=datos.codigo, texto=datos.texto, texto_normalizado=normalizado,
                              categoria=datos.categoria, recurso=recurso, creado_por_id=actor.usuario.id)
        db.add(expresion)
        db.flush()
        marcar_modelo_pendiente(db)
        auditoria.registrar(db, Accion.RECURSO_CARGADO, usuario_id=actor.usuario.id, ip=actor.ip,
                            entidad="recurso_visual", entidad_id=recurso.id,
                            detalle={"mime": recurso.mime_type, "bytes": recurso.tamano_bytes})
        auditoria.registrar(db, Accion.EXPRESION_CREADA, usuario_id=actor.usuario.id, ip=actor.ip,
                            entidad="expresion", entidad_id=expresion.id, detalle={"codigo": expresion.codigo})
        db.commit()
    except IntegrityError:
        db.rollback()
        borrar_archivo(recurso)
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe una expresión con ese código o texto")
    except Exception:
        db.rollback()
        borrar_archivo(recurso)
        raise
    return expresion


def editar_expresion(db: Session, expresion_id: int, datos: ExpresionEditar, archivo: UploadFile | None,
                     actor: Actor) -> Expresion:
    expresion = obtener_expresion(db, expresion_id)
    campos: list[str] = []
    if datos.texto is not None and datos.texto != expresion.texto:
        normalizado = normalizar_texto(datos.texto)
        _validar_duplicados(db, None, normalizado, excluir_id=expresion.id)
        expresion.texto, expresion.texto_normalizado = datos.texto, normalizado
        campos.append("texto")
    if datos.categoria is not None and datos.categoria != expresion.categoria:
        expresion.categoria = datos.categoria
        campos.append("categoria")
    recurso = None
    if archivo is not None:
        recurso = guardar_recurso(db, archivo, PERMITIDOS_EXPRESION, actor.usuario.id)
        expresion.recurso = recurso
        campos.append("recurso_visual")
    if not campos:
        raise HTTPException(422, "No hay cambios para guardar")
    try:
        if recurso is not None:
            auditoria.registrar(db, Accion.RECURSO_CARGADO, usuario_id=actor.usuario.id, ip=actor.ip,
                                entidad="recurso_visual", entidad_id=recurso.id,
                                detalle={"mime": recurso.mime_type, "bytes": recurso.tamano_bytes})
        auditoria.registrar(db, Accion.EXPRESION_EDITADA, usuario_id=actor.usuario.id, ip=actor.ip,
                            entidad="expresion", entidad_id=expresion.id,
                            detalle={"codigo": expresion.codigo, "campos": campos})
        db.commit()
    except Exception:
        db.rollback()
        borrar_archivo(recurso)
        raise
    return expresion


def cambiar_estado_expresion(db: Session, expresion_id: int, activa: bool, actor: Actor) -> Expresion:
    s = get_settings()
    _bloquear_catalogo(db)
    expresion = obtener_expresion(db, expresion_id)
    if expresion.activa == activa:
        return expresion
    if activa and _contar_activas(db) >= s.max_expresiones_activas:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"El catálogo ya tiene {s.max_expresiones_activas} expresiones activas")
    expresion.activa = activa
    marcar_modelo_pendiente(db)
    auditoria.registrar(db, Accion.EXPRESION_ESTADO, usuario_id=actor.usuario.id, ip=actor.ip,
                        entidad="expresion", entidad_id=expresion.id,
                        detalle={"codigo": expresion.codigo, "activa": activa})
    db.commit()
    return expresion


# ------------------------------------------------------------------ muestras de entrenamiento
def agregar_muestra(db: Session, expresion_id: int, datos: MuestraCrear, actor: Actor) -> MuestraEntrenamiento:
    expresion = obtener_expresion(db, expresion_id)
    muestra = MuestraEntrenamiento(expresion_id=expresion.id, secuencia=datos.secuencia,
                                   num_fotogramas=len(datos.secuencia), creado_por_id=actor.usuario.id)
    db.add(muestra)
    db.flush()
    marcar_modelo_pendiente(db)
    auditoria.registrar(db, Accion.MUESTRA_AGREGADA, usuario_id=actor.usuario.id, ip=actor.ip,
                        entidad="muestra_entrenamiento", entidad_id=muestra.id,
                        detalle={"expresion": expresion.codigo, "num_fotogramas": muestra.num_fotogramas})
    db.commit()
    return muestra


def listar_muestras(db: Session, expresion_id: int) -> list[MuestraEntrenamiento]:
    obtener_expresion(db, expresion_id)
    return list(db.scalars(select(MuestraEntrenamiento).where(MuestraEntrenamiento.expresion_id == expresion_id)
                           .order_by(MuestraEntrenamiento.id)))


def eliminar_muestra(db: Session, muestra_id: int, actor: Actor) -> None:
    muestra = db.get(MuestraEntrenamiento, muestra_id)
    if muestra is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Muestra no encontrada")
    db.delete(muestra)
    marcar_modelo_pendiente(db)
    auditoria.registrar(db, Accion.MUESTRA_ELIMINADA, usuario_id=actor.usuario.id, ip=actor.ip,
                        entidad="muestra_entrenamiento", entidad_id=muestra_id,
                        detalle={"expresion_id": muestra.expresion_id})
    db.commit()


# ------------------------------------------------------------------ alfabeto manual
def normalizar_letra(letra: str) -> str:
    letra = letra.strip().upper()
    if not re.fullmatch(r"[A-ZÑ]", letra):
        raise HTTPException(422, "La letra debe ser de la A a la Z (incluye la Ñ)")
    return letra


def guardar_letra(db: Session, letra: str, archivo: UploadFile, actor: Actor) -> LetraAlfabeto:
    letra = normalizar_letra(letra)
    recurso = guardar_recurso(db, archivo, PERMITIDOS_LETRA, actor.usuario.id)
    try:
        fila = db.get(LetraAlfabeto, letra)
        if fila is None:
            fila = LetraAlfabeto(letra=letra, recurso=recurso)
            db.add(fila)
        else:
            fila.recurso = recurso
        auditoria.registrar(db, Accion.LETRA_ACTUALIZADA, usuario_id=actor.usuario.id, ip=actor.ip,
                            entidad="letra_alfabeto", entidad_id=letra,
                            detalle={"recurso_id": recurso.id, "mime": recurso.mime_type})
        db.commit()
    except Exception:
        db.rollback()
        borrar_archivo(recurso)
        raise
    return fila


def listar_alfabeto(db: Session) -> dict[str, LetraAlfabeto]:
    return {f.letra: f for f in db.scalars(select(LetraAlfabeto))}


# ------------------------------------------------------------------ modelo y resumen
def estado_modelo(db: Session) -> EstadoModelo:
    return db.get(EstadoModelo, 1)


def marcar_modelo_entrenado(db: Session, actor: Actor) -> EstadoModelo:
    modelo = estado_modelo(db)
    modelo.pendiente_entrenamiento = False
    modelo.version += 1
    modelo.ultimo_entrenamiento = utcnow()
    auditoria.registrar(db, Accion.MODELO_ENTRENADO, usuario_id=actor.usuario.id, ip=actor.ip,
                        entidad="estado_modelo", entidad_id=1, detalle={"version": modelo.version})
    db.commit()
    return modelo


def resumen(db: Session) -> dict:
    s = get_settings()
    activas = _contar_activas(db)
    total = db.scalar(select(func.count()).select_from(Expresion)) or 0
    por_expresion = dict(db.execute(
        select(Expresion.codigo, func.count(MuestraEntrenamiento.id))
        .outerjoin(MuestraEntrenamiento, MuestraEntrenamiento.expresion_id == Expresion.id)
        .group_by(Expresion.codigo).order_by(Expresion.codigo)).all())
    return {"activas": activas, "inactivas": total - activas, "maximo_activas": s.max_expresiones_activas,
            "minimo_activas": s.min_expresiones_activas, "cumple_minimo": activas >= s.min_expresiones_activas,
            "muestras_por_expresion": por_expresion, "modelo": estado_modelo(db)}
