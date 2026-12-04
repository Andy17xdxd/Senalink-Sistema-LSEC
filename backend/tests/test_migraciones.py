"""Alembic: las migraciones coinciden con los modelos y se pueden aplicar y deshacer."""
import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.database import Base, engine
from tests.conftest import alembic_config


def test_los_modelos_coinciden_con_la_base_migrada():
    """Si cambia un modelo y falta la migración, esta prueba falla (equivale a `alembic check`)."""
    with engine.connect() as conexion:
        contexto = MigrationContext.configure(conexion, opts={"compare_type": True})
        diferencias = compare_metadata(contexto, Base.metadata)
    assert diferencias == [], diferencias


def test_estado_modelo_tiene_una_unica_fila():
    with engine.begin() as conexion:
        assert conexion.execute(text("SELECT count(*) FROM estado_modelo")).scalar() == 1
    with pytest.raises(IntegrityError):
        with engine.begin() as conexion:
            conexion.execute(text("INSERT INTO estado_modelo (id) VALUES (2)"))


def test_restricciones_de_la_base_de_datos():
    """Reglas que la base hace cumplir aunque alguien se salte la API."""
    with pytest.raises(IntegrityError):                 # usuario en mayúsculas
        with engine.begin() as c:
            c.execute(text("INSERT INTO usuario (nombre_completo, usuario, password_hash, rol) "
                           "VALUES ('x', 'MAYUS', 'h', 'personal')"))
    with pytest.raises(IntegrityError):                 # rol inválido
        with engine.begin() as c:
            c.execute(text("INSERT INTO usuario (nombre_completo, usuario, password_hash, rol) "
                           "VALUES ('x', 'abc', 'h', 'superusuario')"))
    with pytest.raises(IntegrityError):                 # letra inválida
        with engine.begin() as c:
            c.execute(text("INSERT INTO recurso_visual (tipo, nombre_original, ruta, mime_type, tamano_bytes, sha256) "
                           "VALUES ('imagen', 'a', 'r1', 'image/png', 1, 'x')"))
            c.execute(text("INSERT INTO letra_alfabeto (letra, recurso_id) "
                           "VALUES ('a', (SELECT id FROM recurso_visual LIMIT 1))"))


def test_se_puede_deshacer_y_volver_a_aplicar():
    config = alembic_config()
    command.downgrade(config, "base")
    with engine.connect() as c:
        tablas = {t for (t,) in c.execute(text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'"))}
    assert tablas <= {"alembic_version"}
    command.upgrade(config, "head")
    with engine.connect() as c:
        assert c.execute(text("SELECT count(*) FROM estado_modelo")).scalar() == 1
