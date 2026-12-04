"""RF-05 y RF-09: del código reconocido al texto, y del mensaje del personal a señas."""
from sqlalchemy import text

from tests.conftest import GIF, PNG, crear_expresion, subir_letra


def _catalogo(client, admin):
    crear_expresion(client, admin, "ME_DUELE_CABEZA", "Me duele la cabeza", "síntoma")
    crear_expresion(client, admin, "FIEBRE", "Tengo fiebre", "síntoma")
    crear_expresion(client, admin, "AYUDA", "Necesito ayuda", "emergencia")


def _respuesta(client, headers, texto):
    r = client.post("/api/comunicacion/respuesta-visual", json={"texto": texto}, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def test_rf05_texto_de_la_expresion_reconocida(client, admin, personal):
    _catalogo(client, admin)
    r = client.get("/api/comunicacion/expresiones/fiebre", headers=personal)        # no distingue mayúsculas
    assert r.status_code == 200 and r.json()["texto"] == "Tengo fiebre"
    assert r.json()["recurso"]["url"].startswith("/api/recursos/")
    assert client.get("/api/comunicacion/expresiones/NO_EXISTE", headers=personal).status_code == 404


def test_rf05_expresion_inactiva_no_se_traduce(client, admin, personal):
    _catalogo(client, admin)
    e = client.get("/api/catalogo/expresiones?q=fiebre", headers=admin).json()[0]
    client.patch(f"/api/catalogo/expresiones/{e['id']}/estado", json={"activa": False}, headers=admin)
    assert client.get("/api/comunicacion/expresiones/FIEBRE", headers=personal).status_code == 404


def test_coincidencia_exacta_sin_importar_mayusculas_tildes_ni_signos(client, admin, personal):
    _catalogo(client, admin)
    r = _respuesta(client, personal, "¿ME DUELE la cabeza?!")
    assert r["en_catalogo"] and r["cobertura_completa"]
    assert [e["codigo"] for e in r["expresiones"]] == ["ME_DUELE_CABEZA"]
    assert r["deletreo"] is None and r["texto_no_cubierto"] is None


def test_varias_expresiones_en_el_orden_del_mensaje_y_resto_deletreado(client, admin, personal):
    _catalogo(client, admin)
    for letra in "Y":
        subir_letra(client, admin, letra)
    r = _respuesta(client, personal, "Tengo fiebre y me duele la cabeza")
    assert [e["codigo"] for e in r["expresiones"]] == ["FIEBRE", "ME_DUELE_CABEZA"]
    assert r["cobertura_completa"] is False and r["texto_no_cubierto"] == "y"
    assert [d["letra"] for d in r["deletreo"]] == ["Y"] and r["deletreo"][0]["recurso_url"]


def test_gana_la_frase_mas_larga(client, admin, personal):
    _catalogo(client, admin)
    crear_expresion(client, admin, "ME_DUELE", "Me duele")
    r = _respuesta(client, personal, "me duele la cabeza")
    assert [e["codigo"] for e in r["expresiones"]] == ["ME_DUELE_CABEZA"] and r["cobertura_completa"]


def test_no_coincide_se_deletrea_con_el_alfabeto_manual(client, admin, personal):
    _catalogo(client, admin)
    for letra in "HOLA":
        subir_letra(client, admin, letra)
    r = _respuesta(client, personal, "Hola")
    assert r["en_catalogo"] is False and r["expresiones"] == [] and r["texto_no_cubierto"] == "hola"
    assert [d["letra"] for d in r["deletreo"]] == ["H", "O", "L", "A"] and r["letras_sin_recurso"] == []


def test_deletreo_con_espacios_enie_y_letras_sin_recurso(client, admin, personal):
    subir_letra(client, admin, "Ñ")
    r = _respuesta(client, personal, "año  b")
    tipos = [(d["tipo"], d["letra"]) for d in r["deletreo"]]
    assert tipos == [("letra", "A"), ("letra", "Ñ"), ("letra", "O"), ("espacio", None), ("letra", "B")]
    assert r["letras_sin_recurso"] == ["A", "B", "O"]                  # esas letras aún no tienen archivo


def test_los_numeros_no_se_deletrean(client, personal):
    r = _respuesta(client, personal, "a1")
    assert [d["letra"] for d in r["deletreo"]] == ["A"]


def test_expresiones_inactivas_se_ignoran(client, admin, personal):
    _catalogo(client, admin)
    e = client.get("/api/catalogo/expresiones?q=ayuda", headers=admin).json()[0]
    client.patch(f"/api/catalogo/expresiones/{e['id']}/estado", json={"activa": False}, headers=admin)
    assert _respuesta(client, personal, "necesito ayuda")["en_catalogo"] is False


def test_validacion_del_mensaje(client, personal):
    url = "/api/comunicacion/respuesta-visual"
    assert client.post(url, json={"texto": ""}, headers=personal).status_code == 422
    assert client.post(url, json={"texto": "x" * 201}, headers=personal).status_code == 422
    assert client.post(url, json={"texto": "x" * 200}, headers=personal).status_code == 200
    assert client.post(url, json={"texto": "?!¿¡"}, headers=personal).status_code == 422
    assert client.post(url, json={"texto": "hola"}).status_code == 401


def test_el_mensaje_no_se_guarda_en_ningun_sitio(client, admin, personal, db):
    _catalogo(client, admin)
    secreto = "mensajeprivadodelpaciente"
    _respuesta(client, personal, f"{secreto} tengo fiebre")
    for tabla in ("registro_actividad", "expresion", "muestra_entrenamiento", "letra_alfabeto", "sesion", "usuario"):
        volcado = db.execute(text(f"SELECT t::text FROM {tabla} t")).scalars().all()
        assert not any(secreto in fila for fila in volcado), tabla
