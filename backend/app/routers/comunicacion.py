from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..acciones import Accion, Nivel
from ..config import get_settings
from ..database import get_db
from ..deps import Actor, personal_o_admin
from ..models import RecursoVisual
from ..schemas import ExpresionResueltaOut, RecursoOut, RespuestaVisualIn, RespuestaVisualOut
from ..services import auditoria
from ..services import comunicacion as servicio

router = APIRouter(tags=["Conversación (RF-05, RF-09) — personal y administrador"])


@router.get("/comunicacion/expresiones/{codigo}", response_model=ExpresionResueltaOut,
            summary="RF-05: texto asociado a la expresión reconocida")
def expresion(codigo: str, actor: Actor = Depends(personal_o_admin), db: Session = Depends(get_db)):
    e = servicio.expresion_por_codigo(db, codigo)
    return ExpresionResueltaOut(id=e.id, codigo=e.codigo, texto=e.texto, categoria=e.categoria,
                                recurso=RecursoOut.model_validate(e.recurso))


@router.post("/comunicacion/respuesta-visual", response_model=RespuestaVisualOut,
             summary="RF-09: respuesta del personal -> expresiones del catálogo o deletreo con alfabeto manual")
def respuesta_visual(datos: RespuestaVisualIn, actor: Actor = Depends(personal_o_admin),
                     db: Session = Depends(get_db)):
    """Es POST para que el mensaje no viaje en la URL. El mensaje no se guarda ni se registra."""
    return servicio.respuesta_visual(db, datos.texto)


@router.get("/recursos/{recurso_id}/archivo", summary="Descargar el archivo de un recurso visual")
def archivo_recurso(recurso_id: int, actor: Actor = Depends(personal_o_admin), db: Session = Depends(get_db)):
    recurso = db.get(RecursoVisual, recurso_id)
    if recurso is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Recurso no encontrado")
    base = get_settings().storage_dir.resolve()
    ruta = (base / recurso.ruta).resolve()
    if base not in ruta.parents or not ruta.is_file():
        auditoria.registrar(db, Accion.ERROR_RECURSO, usuario_id=actor.usuario.id, nivel=Nivel.ERROR,
                            ip=actor.ip, entidad="recurso_visual", entidad_id=recurso.id, commit=True)
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El archivo del recurso no está disponible")
    return FileResponse(ruta, media_type=recurso.mime_type,
                        headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"})
