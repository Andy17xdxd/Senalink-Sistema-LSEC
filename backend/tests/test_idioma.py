"""Los mensajes de error automáticos también salen en español y no repiten lo que envió el usuario."""
import json

from tests.conftest import crear_expresion


def _msg(r):
    return [e["msg"] for e in r.json()["detail"]]


def test_ruta_inexistente_y_metodo_no_permitido(client):
    assert client.get("/api/nada").json() == {"detail": "No encontrado"}
    assert client.put("/api/auth/login").json() == {"detail": "Método no permitido"}


def test_campo_faltante(client):
    r = client.post("/api/auth/login", json={"usuario": "x"})
    assert r.status_code == 422 and _msg(r) == ["Este campo es obligatorio"]
    assert r.json()["detail"][0]["loc"] == ["body", "password"]


def test_el_error_no_repite_el_dato_enviado(client):
    r = client.post("/api/auth/login", json={"usuario": "x", "password": ""})
    assert "input" not in json.dumps(r.json()) and "ctx" not in json.dumps(r.json())
    r = client.post("/api/auth/login", json={"usuario": "x"})
    assert "input" not in json.dumps(r.json())


def test_json_mal_formado(client):
    r = client.post("/api/auth/login", content="{mal", headers={"Content-Type": "application/json"})
    assert r.status_code == 422 and _msg(r) == ["El cuerpo de la petición no es un JSON válido"]


def test_largo_minimo_y_maximo(client, admin):
    r = client.post("/api/usuarios", headers=admin, json={"nombre_completo": "ab", "usuario": "abc", "rol": "personal", "password": "Segura2026"})
    assert "Debe tener al menos 3 carácter(es)" in _msg(r)
    r = client.post("/api/usuarios", headers=admin, json={"nombre_completo": "x" * 200, "usuario": "abc", "rol": "personal", "password": "Segura2026"})
    assert "No puede superar los 150 caracteres" in _msg(r)


def test_validadores_propios_sin_prefijo_en_ingles(client, admin):
    r = client.post("/api/usuarios", headers=admin, json={"nombre_completo": "Ana Pérez", "usuario": "ana1", "rol": "personal", "password": "sololetras"})
    assert _msg(r) == ["La contraseña debe contener letras y números"]


def test_valor_no_permitido_numeros_y_rangos(client, admin):
    r = client.post("/api/usuarios", headers=admin, json={"nombre_completo": "Ana Pérez", "usuario": "ana1", "rol": "jefe", "password": "Segura2026"})
    assert _msg(r)[0].startswith("Valor no permitido. Valores válidos:")
    assert _msg(client.get("/api/registros?limite=0", headers=admin)) == ["Debe ser mayor o igual a 1"]
    assert _msg(client.get("/api/usuarios/abc", headers=admin)) == ["Debe ser un número entero"]


def test_archivo_faltante_y_secuencia_invalida(client, admin):
    r = client.post("/api/catalogo/expresiones", headers=admin, data={"codigo": "XX", "texto": "t", "categoria": "cc"})
    assert r.status_code == 422 and _msg(r) == ["Este campo es obligatorio"]
    e = crear_expresion(client, admin).json()
    r = client.post(f"/api/catalogo/expresiones/{e['id']}/muestras", headers=admin, json={"secuencia": [["a"] * 225]})
    assert r.status_code == 422 and all(not m.isascii() or "Debe" in m for m in _msg(r))


def test_las_cabeceras_de_autenticacion_se_conservan(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 401 and r.headers["www-authenticate"] == "Bearer"
