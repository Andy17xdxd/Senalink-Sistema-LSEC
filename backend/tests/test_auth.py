"""RF-01: inicio de sesión, bloqueo, cierre e inactividad."""
from datetime import timedelta

from sqlalchemy import select

from app.models import RolUsuario, Sesion, Usuario
from app.security import utcnow
from tests.conftest import PASSWORD, crear_usuario, iniciar_sesion, registros


def test_login_correcto_devuelve_token_y_datos(client, db):
    crear_usuario(db, "ana", RolUsuario.PERSONAL)
    r = client.post("/api/auth/login", json={"usuario": "ANA ", "password": PASSWORD})   # no distingue mayúsculas
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["token_type"] == "bearer" and cuerpo["inactividad_minutos"] == 15
    assert cuerpo["usuario"]["usuario"] == "ana" and "password" not in str(cuerpo)
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {cuerpo['access_token']}"})
    assert me.status_code == 200 and me.json()["rol"] == "personal"
    assert len(registros(db, accion="inicio_sesion_ok")) == 1


def test_mensaje_igual_para_usuario_inexistente_y_clave_incorrecta(client, db):
    crear_usuario(db, "ana", RolUsuario.PERSONAL)
    a = client.post("/api/auth/login", json={"usuario": "ana", "password": "mala"})
    b = client.post("/api/auth/login", json={"usuario": "nadie", "password": "mala"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json() == {"detail": "Usuario o contraseña incorrectos"}


def test_cinco_fallos_bloquean_la_cuenta_quince_minutos(client, db):
    u = crear_usuario(db, "ana", RolUsuario.PERSONAL)
    for _ in range(5):
        assert client.post("/api/auth/login", json={"usuario": "ana", "password": "mala"}).status_code == 401
    # ya bloqueada: ni con la contraseña correcta
    r = client.post("/api/auth/login", json={"usuario": "ana", "password": PASSWORD})
    assert r.status_code == 423 and "bloqueada" in r.json()["detail"]
    assert len(registros(db, accion="cuenta_bloqueada")) == 1
    # pasado el tiempo de bloqueo, vuelve a funcionar
    db.expire_all()
    fila = db.get(Usuario, u.id)
    fila.bloqueado_hasta = utcnow() - timedelta(seconds=1)
    db.commit()
    assert client.post("/api/auth/login", json={"usuario": "ana", "password": PASSWORD}).status_code == 200


def test_un_acceso_correcto_reinicia_el_contador(client, db):
    u = crear_usuario(db, "ana", RolUsuario.PERSONAL)
    for _ in range(4):
        client.post("/api/auth/login", json={"usuario": "ana", "password": "mala"})
    assert client.post("/api/auth/login", json={"usuario": "ana", "password": PASSWORD}).status_code == 200
    for _ in range(4):
        client.post("/api/auth/login", json={"usuario": "ana", "password": "mala"})
    assert client.post("/api/auth/login", json={"usuario": "ana", "password": PASSWORD}).status_code == 200
    db.expire_all()
    assert db.get(Usuario, u.id).bloqueado_hasta is None


def test_cuenta_inactiva_no_puede_entrar(client, db):
    crear_usuario(db, "ana", RolUsuario.PERSONAL, activo=False)
    r = client.post("/api/auth/login", json={"usuario": "ana", "password": PASSWORD})
    assert r.status_code == 401 and r.json()["detail"] == "Usuario o contraseña incorrectos"


def test_cerrar_sesion_invalida_el_token(client, db):
    crear_usuario(db, "ana", RolUsuario.PERSONAL)
    h = iniciar_sesion(client, "ana")
    assert client.post("/api/auth/logout", headers=h).status_code == 204
    assert client.get("/api/auth/me", headers=h).status_code == 401
    assert len(registros(db, accion="cierre_sesion")) == 1


def test_sesion_se_cierra_tras_15_minutos_sin_actividad(client, db):
    crear_usuario(db, "ana", RolUsuario.PERSONAL)
    h = iniciar_sesion(client, "ana")
    assert client.get("/api/auth/me", headers=h).status_code == 200
    sesion = db.scalar(select(Sesion))
    sesion.ultima_actividad = utcnow() - timedelta(minutes=16)
    db.commit()
    r = client.get("/api/auth/me", headers=h)
    assert r.status_code == 401 and "inactividad" in r.json()["detail"]
    assert len(registros(db, accion="sesion_expirada")) == 1


def test_la_actividad_renueva_la_sesion(client, db):
    crear_usuario(db, "ana", RolUsuario.PERSONAL)
    h = iniciar_sesion(client, "ana")
    sesion = db.scalar(select(Sesion))
    sesion.ultima_actividad = utcnow() - timedelta(minutes=14)
    db.commit()
    assert client.get("/api/auth/me", headers=h).status_code == 200     # renueva
    db.expire_all()
    sesion = db.scalar(select(Sesion))
    assert utcnow() - sesion.ultima_actividad < timedelta(minutes=1)


def test_sin_token_o_token_falso_da_401(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer abc.def.ghi"}).status_code == 401


def test_desactivar_cuenta_corta_sesion_abierta(client, db):
    crear_usuario(db, "admin", RolUsuario.ADMINISTRADOR)
    u = crear_usuario(db, "ana", RolUsuario.PERSONAL)
    ha, hn = iniciar_sesion(client, "admin"), iniciar_sesion(client, "ana")
    assert client.patch(f"/api/usuarios/{u.id}/estado", json={"activo": False}, headers=ha).status_code == 200
    assert client.get("/api/auth/me", headers=hn).status_code == 401
