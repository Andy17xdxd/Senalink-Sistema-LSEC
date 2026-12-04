from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..acciones import Accion, Nivel
from ..database import get_db
from ..deps import Actor, personal_o_admin, solo_admin
from ..models import RegistroActividad
from ..schemas import ErrorReconocimientoIn, RegistrosPagina
from ..services import auditoria

router = APIRouter(prefix="/registros", tags=["Registro de actividad (RNF-07)"])


@router.get("", response_model=RegistrosPagina, summary="Consultar la bitácora (solo administrador)")
def consultar(accion: str | None = Query(None, max_length=50), nivel: Nivel | None = None,
              usuario_id: int | None = None, desde: datetime | None = None, hasta: datetime | None = None,
              limite: int = Query(50, ge=1, le=200), desplazamiento: int = Query(0, ge=0),
              actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    filtros = []
    if accion:
        filtros.append(RegistroActividad.accion == accion)
    if nivel:
        filtros.append(RegistroActividad.nivel == nivel.value)
    if usuario_id:
        filtros.append(RegistroActividad.usuario_id == usuario_id)
    if desde:
        filtros.append(RegistroActividad.fecha >= desde)
    if hasta:
        filtros.append(RegistroActividad.fecha <= hasta)
    total = db.scalar(select(func.count()).select_from(RegistroActividad).where(*filtros)) or 0
    items = db.scalars(select(RegistroActividad).where(*filtros)
                       .order_by(RegistroActividad.fecha.desc(), RegistroActividad.id.desc())
                       .limit(limite).offset(desplazamiento)).all()
    return RegistrosPagina(total=total, limite=limite, desplazamiento=desplazamiento, items=items)


@router.post("/error-reconocimiento", status_code=status.HTTP_201_CREATED,
             summary="RF-04: el front-end avisa que no se pudo reconocer una seña (sin imágenes)")
def error_reconocimiento(datos: ErrorReconocimientoIn, actor: Actor = Depends(personal_o_admin),
                         db: Session = Depends(get_db)):
    """Guarda fecha, sesión y tipo de error. Nunca recibe ni guarda video, imágenes ni puntos."""
    auditoria.registrar(db, Accion.ERROR_RECONOCIMIENTO, usuario_id=actor.usuario.id, nivel=Nivel.ADVERTENCIA,
                        ip=actor.ip, detalle={"tipo": datos.tipo, "sesion": str(actor.sesion.id),
                                              "intentos_seguidos": datos.intentos_seguidos}, commit=True)
    return {"registrado": True}
