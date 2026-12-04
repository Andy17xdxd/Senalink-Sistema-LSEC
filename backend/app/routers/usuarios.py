from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import Actor, solo_admin
from ..models import RolUsuario
from ..schemas import (EstadoUsuarioIn, RestablecerPasswordIn, UsuarioCrear, UsuarioEditar, UsuarioOut)
from ..services import usuarios as servicio

router = APIRouter(prefix="/usuarios", tags=["Usuarios (RF-11) — solo administrador"])


@router.get("", response_model=list[UsuarioOut], summary="Listar usuarios")
def listar(activo: bool | None = None, rol: RolUsuario | None = None, q: str | None = Query(None, max_length=100),
           limite: int = Query(50, ge=1, le=200), desplazamiento: int = Query(0, ge=0),
           actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return servicio.listar(db, activo, rol, q, limite, desplazamiento)


@router.post("", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED, summary="Crear usuario")
def crear(datos: UsuarioCrear, actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return servicio.crear(db, datos, actor)


@router.get("/{usuario_id}", response_model=UsuarioOut, summary="Consultar un usuario")
def consultar(usuario_id: int, actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return servicio.obtener(db, usuario_id)


@router.patch("/{usuario_id}", response_model=UsuarioOut, summary="Editar nombre, usuario o rol")
def editar(usuario_id: int, datos: UsuarioEditar, actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return servicio.editar(db, usuario_id, datos, actor)


@router.patch("/{usuario_id}/estado", response_model=UsuarioOut,
              summary="Activar o desactivar (las cuentas no se eliminan)")
def estado(usuario_id: int, datos: EstadoUsuarioIn, actor: Actor = Depends(solo_admin), db: Session = Depends(get_db)):
    return servicio.cambiar_estado(db, usuario_id, datos.activo, actor)


@router.post("/{usuario_id}/restablecer-contrasena", status_code=status.HTTP_204_NO_CONTENT,
             summary="Restablecer contraseña")
def restablecer(usuario_id: int, datos: RestablecerPasswordIn, actor: Actor = Depends(solo_admin),
                db: Session = Depends(get_db)):
    servicio.restablecer_contrasena(db, usuario_id, datos.nueva_contrasena, actor)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
