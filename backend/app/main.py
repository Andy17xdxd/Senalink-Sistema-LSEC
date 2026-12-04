"""Punto de entrada de la API.   Ejecutar:  uvicorn app.main:app --reload"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException

from .acciones import Accion, Nivel
from .config import get_settings
from .database import SessionLocal, engine
from .mensajes import traducir_http, traducir_validacion
from .routers import auth, catalogo, comunicacion, registros, usuarios
from .services import auditoria


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    get_settings().storage_dir.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title="SeñaLink — API",
    version="1.0.0",
    description="Backend de SeñaLink: cuentas, catálogo de expresiones con recursos visuales y registro de actividad. "
                "Estructura de la base controlada con Alembic.",
    lifespan=ciclo_de_vida,
)

app.add_middleware(
    CORSMiddleware, allow_origins=get_settings().cors_origins, allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"])

for modulo in (auth, usuarios, catalogo, comunicacion, registros):
    app.include_router(modulo.router, prefix="/api")


@app.exception_handler(StarletteHTTPException)
async def http_en_espanol(request: Request, exc: StarletteHTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": traducir_http(exc.detail)},
                        headers=getattr(exc, "headers", None))


@app.exception_handler(RequestValidationError)
async def validacion_en_espanol(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": traducir_validacion(exc.errors())})


@app.exception_handler(Exception)
async def error_inesperado(request: Request, exc: Exception):
    """Error 500: se guarda en la bitácora SOLO el tipo de error y la ruta (nunca el contenido de la petición)."""
    try:
        with SessionLocal() as db:
            auditoria.registrar(db, Accion.ERROR_SERVIDOR, nivel=Nivel.ERROR,
                                detalle={"ruta": request.url.path, "metodo": request.method,
                                         "error": type(exc).__name__}, commit=True)
    except Exception:
        pass
    return JSONResponse(status_code=500, content={"detail": "Error interno del servidor"})


@app.get("/health", tags=["Estado"], summary="¿La API y la base de datos responden?")
def health():
    with engine.connect() as conexion:
        conexion.execute(text("SELECT 1"))
    return {"estado": "ok"}
