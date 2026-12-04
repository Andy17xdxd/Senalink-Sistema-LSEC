"""RNF-07: registro de actividad."""
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.database import engine
from tests.conftest import crear_expresion, registros


def test_solo_el_administrador_consulta_la_bitacora(client, admin, personal):
    assert client.get("/api/registros", headers=personal).status_code == 403
    r = client.get("/api/registros", headers=admin)
    assert r.status_code == 200 and r.json()["total"] >= 2


def test_filtros_y_paginacion(client, admin):
    crear_expresion(client, admin, "UNO", "uno")
    crear_expresion(client, admin, "DOS", "dos")
    r = client.get("/api/registros?accion=expresion_creada", headers=admin).json()
    assert r["total"] == 2 and all(i["accion"] == "expresion_creada" for i in r["items"])
    pagina = client.get("/api/registros?limite=1&desplazamiento=1", headers=admin).json()
    assert len(pagina["items"]) == 1 and pagina["total"] > 1
    assert client.get("/api/registros?limite=0", headers=admin).status_code == 422
    assert client.get("/api/registros?nivel=advertencia", headers=admin).status_code == 200
    r = client.get("/api/registros?desde=2999-01-01T00:00:00Z", headers=admin).json()
    assert r["total"] == 0


def test_se_ordena_del_mas_reciente_al_mas_antiguo(client, admin):
    items = client.get("/api/registros", headers=admin).json()["items"]
    assert [i["id"] for i in items] == sorted((i["id"] for i in items), reverse=True)


def test_intento_fallido_guarda_usuario_pero_nunca_la_contrasena(client, db):
    client.post("/api/auth/login", json={"usuario": "intruso", "password": "Secreto98765"})
    fila = registros(db, accion="inicio_sesion_fallido")[0]
    assert fila.usuario_texto == "intruso" and fila.detalle == {"motivo": "usuario_inexistente"}
    volcado = db.execute(text("SELECT t::text FROM registro_actividad t")).scalars().all()
    assert not any("Secreto98765" in f for f in volcado)


def test_si_escriben_la_clave_en_el_campo_usuario_no_se_guarda(client, db):
    client.post("/api/auth/login", json={"usuario": "Mi clave con espacios 123", "password": "x"})
    assert registros(db, accion="inicio_sesion_fallido")[0].usuario_texto == "(formato no válido)"


def test_error_de_reconocimiento_guarda_fecha_sesion_y_tipo(client, personal, admin, db):
    r = client.post("/api/registros/error-reconocimiento", json={"tipo": "baja_confianza", "intentos_seguidos": 3},
                    headers=personal)
    assert r.status_code == 201
    fila = registros(db, accion="error_reconocimiento")[0]
    assert fila.detalle["tipo"] == "baja_confianza" and fila.detalle["sesion"] and fila.fecha
    assert fila.nivel == "advertencia"
    assert client.post("/api/registros/error-reconocimiento", json={"tipo": "otra_cosa"}, headers=personal).status_code == 422
    assert client.post("/api/registros/error-reconocimiento", json={"tipo": "sin_manos"}).status_code == 401


def test_el_endpoint_de_errores_no_acepta_imagenes_ni_puntos(client, personal, db):
    cuerpo = {"tipo": "sin_manos", "imagen": "AAAA", "secuencia": [[0.1]]}
    assert client.post("/api/registros/error-reconocimiento", json=cuerpo, headers=personal).status_code == 201
    fila = registros(db, accion="error_reconocimiento")[0]
    assert "imagen" not in str(fila.detalle) and "secuencia" not in str(fila.detalle)


def test_la_bitacora_es_de_solo_insercion(client, admin, db):
    """La propia base de datos rechaza modificar o borrar registros (trigger creado en la migración 0001)."""
    assert registros(db)
    with engine.begin() as conexion:
        with pytest.raises(DBAPIError, match="solo inserción"):
            conexion.execute(text("UPDATE registro_actividad SET accion = 'otra'"))
    with pytest.raises(DBAPIError, match="solo inserción"):
        with engine.begin() as conexion:
            conexion.execute(text("DELETE FROM registro_actividad"))


def test_detalle_descarta_claves_prohibidas(db):
    from app.acciones import Accion
    from app.services import auditoria
    auditoria.registrar(db, Accion.ERROR_SERVIDOR, detalle={"ok": 1, "password": "x", "mensaje": "hola", "imagen": "x"}, commit=True)
    assert registros(db)[0].detalle == {"ok": 1}


def test_error_500_se_registra_sin_el_contenido_de_la_peticion(db):
    from fastapi.testclient import TestClient
    from app.main import app

    @app.get("/boom-prueba")
    def boom():
        raise RuntimeError("detalle interno secreto")

    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/boom-prueba")
    assert r.status_code == 500 and r.json() == {"detail": "Error interno del servidor"}
    fila = registros(db, accion="error_servidor")[0]
    assert fila.detalle == {"ruta": "/boom-prueba", "metodo": "GET", "error": "RuntimeError"}
