from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import Actor, ip_cliente, obtener_actor
from ..schemas import LoginIn, TokenOut, UsuarioOut
from ..services import auth as servicio

router = APIRouter(prefix="/auth", tags=["Acceso (RF-01)"])


@router.post("/login", response_model=TokenOut, summary="Iniciar sesión")
def login(datos: LoginIn, request: Request, db: Session = Depends(get_db)):
    """Devuelve un token. 5 intentos fallidos seguidos bloquean la cuenta 15 minutos."""
    return servicio.iniciar_sesion(db, datos, ip_cliente(request))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Cerrar sesión")
def logout(actor: Actor = Depends(obtener_actor), db: Session = Depends(get_db)):
    servicio.cerrar_sesion(db, actor.usuario, actor.sesion, actor.ip)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UsuarioOut, summary="Datos del usuario con sesión iniciada")
def me(actor: Actor = Depends(obtener_actor)):
    return actor.usuario
