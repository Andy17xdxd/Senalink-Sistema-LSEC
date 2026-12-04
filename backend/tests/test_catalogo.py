"""RF-10: catálogo, recursos visuales (archivos), muestras de entrenamiento, alfabeto y estado del modelo."""
from pathlib import Path

from app.config import get_settings
from tests.conftest import GIF, MP4, PNG, WEBM, crear_expresion, registros, subir_letra


def _archivos_guardados() -> list[Path]:
    return [p for p in get_settings().storage_dir.rglob("*") if p.is_file()]


def test_crear_expresion_guarda_archivo_y_datos(client, admin, db):
    r = crear_expresion(client, admin, "me_duele", "¿Me duele?", "Síntoma")
    assert r.status_code == 201, r.text
    e = r.json()
    assert e["codigo"] == "ME_DUELE" and e["categoria"] == "síntoma" and e["activa"] is True
    assert e["recurso"]["tipo"] == "animacion" and e["recurso"]["mime_type"] == "image/gif"
    assert e["recurso"]["url"] == f"/api/recursos/{e['recurso']['id']}/archivo"
    assert len(_archivos_guardados()) == 1
    acciones = [f.accion for f in registros(db)]
    assert "expresion_creada" in acciones and "recurso_cargado" in acciones


def test_formatos_validos_para_expresion(client, admin):
    assert crear_expresion(client, admin, "UNO", "uno", contenido=MP4, nombre="a.mp4").json()["recurso"]["tipo"] == "video"
    assert crear_expresion(client, admin, "DOS", "dos", contenido=WEBM, nombre="a.webm").status_code == 201


def test_se_valida_el_contenido_no_la_extension(client, admin):
    r = crear_expresion(client, admin, "FALSA", "falsa", contenido=b"esto es texto, no un video", nombre="video.mp4")
    assert r.status_code == 415
    assert _archivos_guardados() == []


def test_una_imagen_fija_no_vale_para_expresion(client, admin):
    assert crear_expresion(client, admin, "PNG", "png", contenido=PNG, nombre="a.png").status_code == 415


def test_limite_de_5_mb_y_archivo_vacio(client, admin):
    grande = GIF + b"\x00" * (5 * 1024 * 1024)
    assert crear_expresion(client, admin, "GRANDE", "grande", contenido=grande).status_code == 413
    assert crear_expresion(client, admin, "VACIA", "vacia", contenido=b"").status_code == 422
    assert _archivos_guardados() == []


def test_justo_5_mb_si_se_acepta(client, admin):
    justo = GIF + b"\x00" * (5 * 1024 * 1024 - len(GIF))
    assert len(justo) == 5 * 1024 * 1024
    assert crear_expresion(client, admin, "JUSTO", "justo", contenido=justo).status_code == 201


def test_codigo_y_texto_no_se_repiten(client, admin):
    assert crear_expresion(client, admin, "A1", "Me duele").status_code == 201
    assert crear_expresion(client, admin, "a1", "otra frase").status_code == 409                # mismo código
    assert crear_expresion(client, admin, "A2", "¡me DUELE!").status_code == 409                # mismo texto normalizado
    assert len(_archivos_guardados()) == 1                                                       # sin archivos huérfanos


def test_datos_obligatorios_y_formato_de_codigo(client, admin):
    assert crear_expresion(client, admin, "x y", "texto").status_code == 422
    assert crear_expresion(client, admin, "OK", "   ").status_code == 422
    assert crear_expresion(client, admin, "OK", "x" * 101).status_code == 422
    r = client.post("/api/catalogo/expresiones", headers=admin, data={"codigo": "SIN_ARCHIVO", "texto": "t", "categoria": "cc"})
    assert r.status_code == 422


def test_solo_el_administrador_gestiona_el_catalogo(client, personal):
    assert crear_expresion(client, personal).status_code == 403
    assert client.get("/api/catalogo/expresiones", headers=personal).status_code == 403
    assert client.get("/api/catalogo/resumen", headers=personal).status_code == 403


def test_maximo_30_expresiones_activas(client, admin):
    for n in range(30):
        assert crear_expresion(client, admin, f"E{n:02d}", f"expresion numero {n}").status_code == 201
    r = crear_expresion(client, admin, "E30", "expresion numero 30")
    assert r.status_code == 409 and "30" in r.json()["detail"]
    # al desactivar una, hay lugar; y reactivarla cuando está lleno falla
    primera = client.get("/api/catalogo/expresiones?limite=1", headers=admin).json()[0]
    assert client.patch(f"/api/catalogo/expresiones/{primera['id']}/estado", json={"activa": False}, headers=admin).status_code == 200
    assert crear_expresion(client, admin, "E30", "expresion numero 30").status_code == 201
    r = client.patch(f"/api/catalogo/expresiones/{primera['id']}/estado", json={"activa": True}, headers=admin)
    assert r.status_code == 409
    resumen = client.get("/api/catalogo/resumen", headers=admin).json()
    assert resumen["activas"] == 30 and resumen["inactivas"] == 1 and resumen["cumple_minimo"] is True


def test_las_expresiones_no_se_eliminan_se_desactivan(client, admin):
    e = crear_expresion(client, admin).json()
    assert client.delete(f"/api/catalogo/expresiones/{e['id']}", headers=admin).status_code == 405
    r = client.patch(f"/api/catalogo/expresiones/{e['id']}/estado", json={"activa": False}, headers=admin)
    assert r.json()["activa"] is False
    assert client.get("/api/catalogo/expresiones?activa=true", headers=admin).json() == []
    assert len(client.get("/api/catalogo/expresiones?activa=false", headers=admin).json()) == 1


def test_editar_texto_categoria_y_reemplazar_recurso(client, admin):
    e = crear_expresion(client, admin).json()
    r = client.patch(f"/api/catalogo/expresiones/{e['id']}", headers=admin, data={"texto": "Me duele mucho", "categoria": "dolor"})
    assert r.status_code == 200 and r.json()["texto"] == "Me duele mucho" and r.json()["categoria"] == "dolor"
    r = client.patch(f"/api/catalogo/expresiones/{e['id']}", headers=admin, files={"archivo": ("n.mp4", MP4, "video/mp4")})
    assert r.status_code == 200 and r.json()["recurso"]["id"] != e["recurso"]["id"] and r.json()["recurso"]["tipo"] == "video"
    assert client.patch(f"/api/catalogo/expresiones/{e['id']}", headers=admin, data={}).status_code == 422


def test_editar_no_puede_duplicar_el_texto_de_otra(client, admin):
    crear_expresion(client, admin, "AA", "Tengo fiebre")
    b = crear_expresion(client, admin, "BB", "Necesito ayuda").json()
    r = client.patch(f"/api/catalogo/expresiones/{b['id']}", headers=admin, data={"texto": "tengo FIEBRE"})
    assert r.status_code == 409


def test_el_modelo_queda_pendiente_al_cambiar_el_catalogo(client, admin):
    assert client.get("/api/modelo/estado", headers=admin).json()["pendiente_entrenamiento"] is False
    e = crear_expresion(client, admin).json()
    estado = client.get("/api/modelo/estado", headers=admin).json()
    assert estado["pendiente_entrenamiento"] is True and estado["ultima_modificacion_catalogo"]
    r = client.post("/api/modelo/marcar-entrenado", headers=admin).json()
    assert r["pendiente_entrenamiento"] is False and r["version"] == 1 and r["ultimo_entrenamiento"]
    # cambiar solo el texto NO afecta al modelo (el modelo predice el código)
    client.patch(f"/api/catalogo/expresiones/{e['id']}", headers=admin, data={"texto": "Me duele aquí"})
    assert client.get("/api/modelo/estado", headers=admin).json()["pendiente_entrenamiento"] is False
    # activar/desactivar sí
    client.patch(f"/api/catalogo/expresiones/{e['id']}/estado", json={"activa": False}, headers=admin)
    assert client.get("/api/modelo/estado", headers=admin).json()["pendiente_entrenamiento"] is True


def _secuencia(fotogramas=2, valores=225):
    return {"secuencia": [[0.5] * valores for _ in range(fotogramas)]}


def test_muestras_de_entrenamiento(client, admin):
    e = crear_expresion(client, admin).json()
    client.post("/api/modelo/marcar-entrenado", headers=admin)
    r = client.post(f"/api/catalogo/expresiones/{e['id']}/muestras", json=_secuencia(30), headers=admin)
    assert r.status_code == 201 and r.json()["num_fotogramas"] == 30
    assert client.get("/api/modelo/estado", headers=admin).json()["pendiente_entrenamiento"] is True
    assert len(client.get(f"/api/catalogo/expresiones/{e['id']}/muestras", headers=admin).json()) == 1
    assert client.get("/api/catalogo/resumen", headers=admin).json()["muestras_por_expresion"] == {"ME_DUELE": 1}
    assert client.delete(f"/api/catalogo/muestras/{r.json()['id']}", headers=admin).status_code == 204
    assert client.get(f"/api/catalogo/expresiones/{e['id']}/muestras", headers=admin).json() == []


def test_muestras_invalidas_se_rechazan(client, admin):
    e = crear_expresion(client, admin).json()
    url = f"/api/catalogo/expresiones/{e['id']}/muestras"
    assert client.post(url, json=_secuencia(31), headers=admin).status_code == 422          # más de 30 fotogramas
    assert client.post(url, json={"secuencia": []}, headers=admin).status_code == 422       # vacía
    assert client.post(url, json=_secuencia(2, 224), headers=admin).status_code == 422      # faltan valores
    assert client.post(url, json=_secuencia(2, 226), headers=admin).status_code == 422      # sobran valores
    assert client.post(url, json={"secuencia": [["a"] * 225]}, headers=admin).status_code == 422   # no numérico
    assert client.post(url, json={"secuencia": [["0.5"] * 225]}, headers=admin).status_code == 422  # texto con forma de número
    assert client.post("/api/catalogo/expresiones/9999/muestras", json=_secuencia(), headers=admin).status_code == 404


def test_las_muestras_son_numeros_no_imagenes(client, admin, db):
    from sqlalchemy import select
    from app.models import MuestraEntrenamiento
    e = crear_expresion(client, admin).json()
    client.post(f"/api/catalogo/expresiones/{e['id']}/muestras", json=_secuencia(3), headers=admin)
    guardada = db.scalar(select(MuestraEntrenamiento))
    assert len(guardada.secuencia) == 3 and len(guardada.secuencia[0]) == 225
    assert all(isinstance(v, float) for v in guardada.secuencia[0])


def test_alfabeto_manual(client, admin):
    estado = client.get("/api/alfabeto", headers=admin).json()
    assert estado["completo"] is False and len(estado["letras"]) == 27 and "Ñ" in estado["letras_faltantes"]
    r = subir_letra(client, admin, "ñ")                       # se guarda como Ñ
    assert r.status_code == 200 and r.json()["letra"] == "Ñ"
    assert subir_letra(client, admin, "a", contenido=GIF, nombre="a.gif").status_code == 200
    assert subir_letra(client, admin, "1").status_code == 422
    assert subir_letra(client, admin, "AB").status_code == 422
    assert subir_letra(client, admin, "b", contenido=b"nada").status_code == 415
    faltan = client.get("/api/alfabeto", headers=admin).json()["letras_faltantes"]
    assert "Ñ" not in faltan and "A" not in faltan and len(faltan) == 25


def test_reemplazar_una_letra_no_duplica_la_fila(client, admin):
    subir_letra(client, admin, "A")
    r = subir_letra(client, admin, "A", contenido=MP4, nombre="a.mp4")
    assert r.status_code == 200 and r.json()["recurso"]["tipo"] == "video"
    assert len([l for l in client.get("/api/alfabeto", headers=admin).json()["letras"] if l["recurso"]]) == 1


def test_descargar_recurso(client, admin, personal):
    e = crear_expresion(client, admin).json()
    url = e["recurso"]["url"]
    r = client.get(url, headers=personal)                     # el personal sí puede ver los recursos
    assert r.status_code == 200 and r.content == GIF and r.headers["content-type"] == "image/gif"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert client.get(url).status_code == 401
    assert client.get("/api/recursos/9999/archivo", headers=admin).status_code == 404


def test_recurso_cuyo_archivo_desaparecio(client, admin, db):
    e = crear_expresion(client, admin).json()
    for p in _archivos_guardados():
        p.unlink()
    assert client.get(e["recurso"]["url"], headers=admin).status_code == 404
    assert len(registros(db, accion="error_recurso_visual")) == 1
