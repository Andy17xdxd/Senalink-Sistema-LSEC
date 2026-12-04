"""Pruebas contra un PostgreSQL REAL (base ``senalink_test``).

La estructura de la base se crea ejecutando las migraciones de Alembic, así las pruebas
también comprueban que las migraciones funcionan.
"""
import os
import shutil
import tempfile
from pathlib import Path

# Estas variables deben fijarse ANTES de importar la aplicación.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://senalink:senalink_dev@localhost:5432/senalink_test")
os.environ["SECRET_KEY"] = "clave-solo-para-pruebas-con-mas-de-32-caracteres"
os.environ["STORAGE_DIR"] = tempfile.mkdtemp(prefix="senalink_storage_")
os.environ["BCRYPT_ROUNDS"] = "4"          # más rápido en pruebas
os.environ["CORS_ORIGINS"] = '["http://localhost:5173"]'

from sqlalchemy.engine import make_url             # noqa: E402

# Seguro anti-accidentes: estas pruebas BORRAN todo el contenido de la base.
if not (make_url(os.environ["DATABASE_URL"]).database or "").endswith("_test"):
    raise SystemExit("Las pruebas solo pueden usar una base cuyo nombre termine en _test")

import pytest                                      # noqa: E402
from alembic import command                        # noqa: E402
from alembic.config import Config                  # noqa: E402
from fastapi.testclient import TestClient          # noqa: E402
from sqlalchemy import text                        # noqa: E402

from app.config import get_settings                # noqa: E402
from app.database import SessionLocal, engine      # noqa: E402
from app.main import app                           # noqa: E402
from app.models import RolUsuario, Usuario         # noqa: E402
from app.security import hash_password             # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent

# Archivos mínimos con la firma ("magic bytes") de cada formato
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
GIF = b"GIF89a" + b"\x01\x00\x01\x00" + b"\x00" * 64
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64
WEBM = b"\x1a\x45\xdf\xa3" + b"\x00" * 64
PASSWORD = "Clave12345"


def alembic_config() -> Config:
    config = Config(str(RAIZ / "alembic.ini"))
    config.set_main_option("script_location", str(RAIZ / "alembic"))
    return config


@pytest.fixture(scope="session", autouse=True)
def base_de_datos():
    with engine.begin() as conexion:
        conexion.execute(text("DROP SCHEMA public CASCADE"))
        conexion.execute(text("CREATE SCHEMA public"))
    command.upgrade(alembic_config(), "head")
    yield
    shutil.rmtree(get_settings().storage_dir, ignore_errors=True)


@pytest.fixture(autouse=True)
def limpiar():
    """Antes de cada prueba: tablas vacías y carpeta de archivos limpia."""
    with engine.begin() as conexion:
        conexion.execute(text(
            "TRUNCATE usuario, sesion, recurso_visual, expresion, muestra_entrenamiento, letra_alfabeto, "
            "registro_actividad RESTART IDENTITY CASCADE"))
        conexion.execute(text("UPDATE estado_modelo SET pendiente_entrenamiento = false, version = 0, "
                              "ultima_modificacion_catalogo = NULL, ultimo_entrenamiento = NULL"))
    shutil.rmtree(get_settings().storage_dir, ignore_errors=True)
    get_settings().storage_dir.mkdir(parents=True, exist_ok=True)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db():
    with SessionLocal() as sesion:
        yield sesion


def crear_usuario(db, usuario="admin", rol=RolUsuario.ADMINISTRADOR, password=PASSWORD, activo=True, nombre=None):
    u = Usuario(nombre_completo=nombre or f"Usuario {usuario}", usuario=usuario, rol=rol,
                password_hash=hash_password(password), activo=activo)
    db.add(u)
    db.commit()
    return u


def iniciar_sesion(client, usuario="admin", password=PASSWORD) -> dict:
    r = client.post("/api/auth/login", json={"usuario": usuario, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def admin(client, db):
    crear_usuario(db, "admin", RolUsuario.ADMINISTRADOR)
    return iniciar_sesion(client, "admin")


@pytest.fixture
def personal(client, db):
    crear_usuario(db, "enfermera", RolUsuario.PERSONAL)
    return iniciar_sesion(client, "enfermera")


def crear_expresion(client, headers, codigo="ME_DUELE", texto="Me duele", categoria="síntoma",
                    contenido=GIF, nombre="seña.gif"):
    return client.post("/api/catalogo/expresiones", headers=headers,
                       data={"codigo": codigo, "texto": texto, "categoria": categoria},
                       files={"archivo": (nombre, contenido, "application/octet-stream")})


def subir_letra(client, headers, letra, contenido=PNG, nombre="letra.png"):
    return client.put(f"/api/alfabeto/{letra}", headers=headers,
                      files={"archivo": (nombre, contenido, "application/octet-stream")})


def registros(db, **filtros):
    from sqlalchemy import select
    from app.models import RegistroActividad
    consulta = select(RegistroActividad).order_by(RegistroActividad.id)
    for campo, valor in filtros.items():
        consulta = consulta.where(getattr(RegistroActividad, campo) == valor)
    return list(db.scalars(consulta))
