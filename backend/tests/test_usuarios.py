"""RF-11: gestión de usuarios y reglas de roles (RNF-05)."""
from app.models import RolUsuario
from tests.conftest import PASSWORD, crear_usuario, iniciar_sesion, registros

NUEVO = {"nombre_completo": "María Pérez", "usuario": "maria@hospital.ec", "rol": "personal", "password": "Segura2026"}


def test_admin_crea_usuario_y_este_puede_entrar(client, admin):
    r = client.post("/api/usuarios", json=NUEVO, headers=admin)
    assert r.status_code == 201
    assert r.json()["usuario"] == "maria@hospital.ec" and "password" not in r.text
    assert iniciar_sesion(client, "maria@hospital.ec", "Segura2026")


def test_la_contrasena_se_guarda_cifrada(client, admin, db):
    from sqlalchemy import select
    from app.models import Usuario
    client.post("/api/usuarios", json=NUEVO, headers=admin)
    guardado = db.scalar(select(Usuario.password_hash).where(Usuario.usuario == "maria@hospital.ec"))
    assert guardado != "Segura2026" and guardado.startswith("$2")        # bcrypt


def test_politica_de_contrasena(client, admin):
    for mala in ("corta1", "sololetrasaqui", "123456789"):
        r = client.post("/api/usuarios", json={**NUEVO, "password": mala}, headers=admin)
        assert r.status_code == 422, mala


def test_usuario_con_formato_invalido(client, admin):
    for malo in ("a", "con espacios", "sin@dominio", "ñandú!"):
        assert client.post("/api/usuarios", json={**NUEVO, "usuario": malo}, headers=admin).status_code == 422


def test_usuario_duplicado_no_distingue_mayusculas(client, admin):
    assert client.post("/api/usuarios", json=NUEVO, headers=admin).status_code == 201
    r = client.post("/api/usuarios", json={**NUEVO, "usuario": "MARIA@Hospital.EC"}, headers=admin)
    assert r.status_code == 409


def test_personal_no_puede_gestionar_usuarios_y_queda_registrado(client, personal, db):
    assert client.get("/api/usuarios", headers=personal).status_code == 403
    assert client.post("/api/usuarios", json=NUEVO, headers=personal).status_code == 403
    filas = registros(db, accion="acceso_denegado")
    assert len(filas) == 2 and filas[0].detalle["ruta"] == "/api/usuarios"


def test_sin_sesion_no_hay_acceso(client):
    assert client.get("/api/usuarios").status_code == 401


def test_admin_no_puede_desactivarse_a_si_mismo(client, db):
    crear_usuario(db, "admin", RolUsuario.ADMINISTRADOR)
    crear_usuario(db, "otro", RolUsuario.ADMINISTRADOR)
    h = iniciar_sesion(client, "admin")
    yo = client.get("/api/auth/me", headers=h).json()["id"]
    r = client.patch(f"/api/usuarios/{yo}/estado", json={"activo": False}, headers=h)
    assert r.status_code == 409 and "a sí mismo" in r.json()["detail"]


def test_siempre_queda_un_administrador_activo(client, db):
    crear_usuario(db, "admin", RolUsuario.ADMINISTRADOR)
    otro = crear_usuario(db, "otro", RolUsuario.ADMINISTRADOR)
    h = iniciar_sesion(client, "admin")
    # se puede desactivar a "otro" porque "admin" sigue activo...
    assert client.patch(f"/api/usuarios/{otro.id}/estado", json={"activo": False}, headers=h).status_code == 200
    # ...pero no se puede quitar el rol al único administrador activo
    yo = client.get("/api/auth/me", headers=h).json()["id"]
    r = client.patch(f"/api/usuarios/{yo}", json={"rol": "personal"}, headers=h)
    assert r.status_code == 409 and "al menos un administrador" in r.json()["detail"]


def test_editar_usuario_y_sin_cambios(client, admin):
    creado = client.post("/api/usuarios", json=NUEVO, headers=admin).json()
    r = client.patch(f"/api/usuarios/{creado['id']}", json={"nombre_completo": "María J. Pérez"}, headers=admin)
    assert r.status_code == 200 and r.json()["nombre_completo"] == "María J. Pérez"
    assert client.patch(f"/api/usuarios/{creado['id']}", json={}, headers=admin).status_code == 422


def test_restablecer_contrasena_desbloquea_y_cierra_sesiones(client, admin, db):
    creado = client.post("/api/usuarios", json=NUEVO, headers=admin).json()
    h = iniciar_sesion(client, "maria@hospital.ec", "Segura2026")
    r = client.post(f"/api/usuarios/{creado['id']}/restablecer-contrasena",
                    json={"nueva_contrasena": "Nueva2026ok"}, headers=admin)
    assert r.status_code == 204
    assert client.get("/api/auth/me", headers=h).status_code == 401                  # sesión anterior cerrada
    assert client.post("/api/auth/login", json={"usuario": "maria@hospital.ec", "password": "Segura2026"}).status_code == 401
    assert iniciar_sesion(client, "maria@hospital.ec", "Nueva2026ok")
    assert not any("Nueva2026ok" in str(f.detalle) for f in registros(db))


def test_las_cuentas_no_se_eliminan(client, admin):
    creado = client.post("/api/usuarios", json=NUEVO, headers=admin).json()
    assert client.delete(f"/api/usuarios/{creado['id']}", headers=admin).status_code == 405


def test_listar_con_filtros(client, admin):
    client.post("/api/usuarios", json=NUEVO, headers=admin)
    todos = client.get("/api/usuarios", headers=admin).json()
    assert len(todos) == 2
    solo_personal = client.get("/api/usuarios?rol=personal", headers=admin).json()
    assert [u["usuario"] for u in solo_personal] == ["maria@hospital.ec"]
    assert len(client.get("/api/usuarios?q=mar%C3%ADa", headers=admin).json()) == 1


def test_cambios_quedan_en_la_bitacora(client, admin, db):
    creado = client.post("/api/usuarios", json=NUEVO, headers=admin).json()
    client.patch(f"/api/usuarios/{creado['id']}/estado", json={"activo": False}, headers=admin)
    acciones = [f.accion for f in registros(db)]
    assert "usuario_creado" in acciones and "usuario_estado_cambiado" in acciones
