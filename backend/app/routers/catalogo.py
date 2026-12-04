from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import Actor, solo_admin
from ..schemas import (AlfabetoOut, EstadoExpresionIn, EstadoModeloOut, ExpresionCrear, ExpresionEditar,
                       ExpresionOut, LetraOut, MuestraCrear, MuestraOut, RecursoOut, ResumenCatalogoOut)
from ..services import catalogo as servicio

router = APIRouter(tags=["Catálogo (RF-10) — solo administrador"])


@router.get("/catalogo/resumen", response_model=ResumenCatalogoOut,
            summary="Cuántas expresiones hay, muestras por expresión y estado del modelo")
def resumen(actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return servicio.resumen(db)


@router.get("/catalogo/expresiones", response_model=list[ExpresionOut], summary="Listar expresiones")
def listar(activa: bool | None = None, categoria: str | None = Query(None, max_length=50),
           q: str | None = Query(None, max_length=100), limite: int = Query(50, ge=1, le=200),
           desplazamiento: int = Query(0, ge=0), actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return servicio.listar_expresiones(db, activa, categoria, q, limite, desplazamiento)


@router.get("/catalogo/expresiones/{expresion_id}", response_model=ExpresionOut, summary="Consultar una expresión")
def consultar(expresion_id: int, actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return servicio.obtener_expresion(db, expresion_id)


@router.post("/catalogo/expresiones", response_model=ExpresionOut, status_code=status.HTTP_201_CREATED,
             summary="Registrar expresión (formulario multipart con el archivo del recurso visual)")
def crear(datos: Annotated[ExpresionCrear, Form()], archivo: Annotated[UploadFile, File(description="Video o animación de hasta 5 MB")],
          actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return servicio.crear_expresion(db, datos, archivo, actor)


@router.patch("/catalogo/expresiones/{expresion_id}", response_model=ExpresionOut,
              summary="Editar texto, categoría o reemplazar el recurso visual")
def editar(expresion_id: int, datos: Annotated[ExpresionEditar, Form()],
           archivo: Annotated[UploadFile | None, File()] = None,
           actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return servicio.editar_expresion(db, expresion_id, datos, archivo, actor)


@router.patch("/catalogo/expresiones/{expresion_id}/estado", response_model=ExpresionOut,
              summary="Activar o desactivar (las expresiones no se eliminan)")
def estado(expresion_id: int, datos: EstadoExpresionIn, actor: Actor = Depends(solo_admin),
           db: Session = Depends(get_db)):
    return servicio.cambiar_estado_expresion(db, expresion_id, datos.activa, actor)


# ---- muestras de entrenamiento
@router.post("/catalogo/expresiones/{expresion_id}/muestras", response_model=MuestraOut,
             status_code=status.HTTP_201_CREATED, summary="Agregar una muestra de entrenamiento (secuencia de puntos)")
def agregar_muestra(expresion_id: int, datos: MuestraCrear, actor: Actor = Depends(solo_admin),
                    db: Session = Depends(get_db)):
    return servicio.agregar_muestra(db, expresion_id, datos, actor)


@router.get("/catalogo/expresiones/{expresion_id}/muestras", response_model=list[MuestraOut],
            summary="Listar muestras (sin los números, solo sus datos)")
def listar_muestras(expresion_id: int, actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return servicio.listar_muestras(db, expresion_id)


@router.delete("/catalogo/muestras/{muestra_id}", status_code=status.HTTP_204_NO_CONTENT,
               summary="Eliminar una muestra")
def eliminar_muestra(muestra_id: int, actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    servicio.eliminar_muestra(db, muestra_id, actor)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---- modelo
@router.get("/modelo/estado", response_model=EstadoModeloOut, summary="¿El modelo está pendiente de entrenamiento?")
def estado_modelo(actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return servicio.estado_modelo(db)


@router.post("/modelo/marcar-entrenado", response_model=EstadoModeloOut,
             summary="Registrar que el modelo se reentrenó (lo llama el proceso de entrenamiento)")
def marcar_entrenado(actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return servicio.marcar_modelo_entrenado(db, actor)


# ---- alfabeto manual
def _armar_alfabeto(db: Session) -> AlfabetoOut:
    guardadas = servicio.listar_alfabeto(db)
    letras = [LetraOut(letra=l, recurso=RecursoOut.model_validate(guardadas[l].recurso) if l in guardadas else None)
              for l in servicio.LETRAS]
    faltantes = [l.letra for l in letras if l.recurso is None]
    return AlfabetoOut(completo=not faltantes, letras_faltantes=faltantes, letras=letras)


@router.get("/alfabeto", response_model=AlfabetoOut, tags=["Alfabeto manual"],
            summary="Letras del alfabeto manual y cuáles faltan por cargar")
def alfabeto(actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return _armar_alfabeto(db)


@router.put("/alfabeto/{letra}", response_model=LetraOut, tags=["Alfabeto manual"],
            summary="Cargar o reemplazar el recurso visual de una letra")
def guardar_letra(letra: str, archivo: Annotated[UploadFile, File(description="Imagen, animación o video de hasta 5 MB")],
                  actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    fila = servicio.guardar_letra(db, letra, archivo, actor)
    return LetraOut(letra=fila.letra, recurso=RecursoOut.model_validate(fila.recurso))
