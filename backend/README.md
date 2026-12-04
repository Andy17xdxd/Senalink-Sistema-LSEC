# SeñaLink — Backend (PostgreSQL + SQLAlchemy + Alembic + FastAPI)

Backend del sistema **SeñaLink** (SRS rev. 1.3). Guarda y protege lo que el SRS pide guardar:

| Qué se guarda | Dónde | Requisitos del SRS |
|---|---|---|
| **Cuentas** de personal y administradores (con contraseña cifrada), sesiones | tablas `usuario`, `sesion` | RF-01, RF-11, RNF-05 |
| **Recursos visuales** (video/animación de cada expresión y de cada letra del alfabeto manual) | archivos en disco + tabla `recurso_visual`, `expresion`, `letra_alfabeto` | RF-09, RF-10 |
| **Muestras de entrenamiento** (secuencias de puntos, nunca imágenes) y estado del modelo | tablas `muestra_entrenamiento`, `estado_modelo` | RF-10 |
| **Registro de actividad** (bitácora que nadie puede modificar) | tabla `registro_actividad` | RNF-07 |

Sobre esas tablas hay una **API REST** (FastAPI + Pydantic + JWT) con todas las operaciones de cuentas, catálogo, alfabeto, recursos y bitácora.

> **Cómo se relacionan las piezas**
> - **PostgreSQL** es la base de datos: donde viven los datos.
> - **SQLAlchemy** conecta la aplicación Python con PostgreSQL: cada tabla es una clase (`app/models.py`) y cada fila, un objeto. Así no se escribe SQL a mano y se evitan inyecciones SQL.
> - **Alembic** controla los **cambios en la estructura** de la base (crear tablas, agregar columnas…). Cada cambio es un archivo (migración) en `alembic/versions/`, con su versión, que se aplica o se deshace con un comando. Así todos los integrantes y el servidor del hospital tienen exactamente la misma estructura.

---

## 1. Qué hay en la carpeta

```
senalink-backend/
├── app/
│   ├── main.py            Arranque de la API (FastAPI), CORS, errores
│   ├── config.py          Configuración (variables de entorno / .env)
│   ├── database.py        Conexión a PostgreSQL con SQLAlchemy
│   ├── models.py          TABLAS (modelos SQLAlchemy)
│   ├── schemas.py         Validación de entradas/salidas (Pydantic)
│   ├── security.py        bcrypt (contraseñas) y JWT (tokens)
│   ├── deps.py            Quién es el usuario y qué rol tiene
│   ├── formatos.py        Valida archivos por su contenido real
│   ├── texto.py           Normaliza texto (sin tildes, mayúsculas ni signos)
│   ├── acciones.py        Lista de acciones de la bitácora
│   ├── mensajes.py        Traduce al español los errores automáticos del framework
│   ├── routers/           Endpoints: auth, usuarios, catalogo, comunicacion, registros
│   └── services/          Reglas de negocio (auth, usuarios, catálogo, recursos, auditoría…)
├── alembic/               Migraciones (control de cambios de la base)
│   ├── env.py             Conecta Alembic con los modelos y la base
│   └── versions/0001_estructura_inicial.py
├── scripts/crear_admin.py Crea el primer administrador
├── tests/                 79 pruebas automáticas contra PostgreSQL real
├── frontend-ejemplo/      api.js: cliente listo para copiar al front-end (React) y su prueba
├── storage/               Aquí se guardan los archivos de los recursos visuales
├── alembic.ini  requirements.txt  requirements-dev.txt  docker-compose.yml  .env.example
```

### Las tablas

```mermaid
erDiagram
    usuario ||--o{ sesion : "inicia"
    usuario ||--o{ registro_actividad : "genera"
    usuario ||--o{ recurso_visual : "carga"
    recurso_visual ||--o{ expresion : "ilustra"
    recurso_visual ||--o{ letra_alfabeto : "ilustra"
    expresion ||--o{ muestra_entrenamiento : "tiene"
    estado_modelo { int id "siempre 1" }
```

| Tabla | Qué guarda |
|---|---|
| `usuario` | nombre, usuario/correo (único, en minúsculas), **hash bcrypt** de la clave, rol (`personal`/`administrador`), estado activo, intentos fallidos, bloqueo hasta, último acceso |
| `sesion` | cada inicio de sesión (id = `jti` del token), última actividad y cierre. Permite "cerrar sesión" y el cierre a los 15 min de inactividad |
| `recurso_visual` | datos del archivo: tipo (video/animación/imagen), nombre original, **ruta en disco**, mime, tamaño, SHA-256, quién lo cargó |
| `expresion` | catálogo: código único, texto, texto normalizado (único), categoría, recurso visual, activa/inactiva |
| `muestra_entrenamiento` | secuencia de hasta 30 fotogramas × 225 números (JSONB) de una expresión. **Solo números, no imágenes** |
| `letra_alfabeto` | un recurso visual por cada letra A–Z y Ñ |
| `estado_modelo` | una sola fila: ¿el modelo está "pendiente de entrenamiento"?, versión, fechas |
| `registro_actividad` | bitácora: fecha, usuario, acción, nivel, detalle (JSONB), IP. **Solo inserción**: la base rechaza `UPDATE` y `DELETE` |

Los **archivos** (videos, animaciones, imágenes) se guardan en la carpeta `storage/` y la base guarda solo su ruta y datos. **Respalde `storage/` junto con la base de datos.**

---

## 2. Puesta en marcha (paso a paso)

**Requisitos:** Python 3.11 o superior y PostgreSQL 16 (o Docker). Probado con Python 3.12 y PostgreSQL 16.

```bash
# 1) Entrar a la carpeta y crear el entorno virtual
cd senalink-backend
python -m venv .venv
source .venv/bin/activate            # Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt  # (en producción basta requirements.txt)

# 2) PostgreSQL. Con Docker:
docker compose up -d db
#    Sin Docker: cree usted un usuario y una base y ajuste DATABASE_URL en el paso 3.

# 3) Configuración
cp .env.example .env                 # Windows: copy .env.example .env
#    Edite .env: ponga una SECRET_KEY propia (mínimo 32 caracteres). Genere una con:
python -c "import secrets; print(secrets.token_urlsafe(48))"

# 4) Crear las tablas (aplica las migraciones de Alembic)
alembic upgrade head

# 5) Crear el primer administrador (pide la contraseña por teclado)
python -m scripts.crear_admin --usuario admin@uce.edu.ec --nombre "Nombre Apellido"

# 6) Arrancar la API
uvicorn app.main:app --reload
```

Abra **http://localhost:8000/docs**: es la documentación interactiva (Swagger). Pulse **Authorize**, pegue el token que devuelve `POST /api/auth/login` y pruebe cualquier endpoint.

> La contraseña debe tener 8 o más caracteres con letras y números (RF-11).

### Probar con `curl`

```bash
# Iniciar sesión (devuelve access_token)
curl -s -X POST localhost:8000/api/auth/login -H 'Content-Type: application/json' \
     -d '{"usuario":"admin@uce.edu.ec","password":"SuClave123"}'

TOKEN=...   # pegue aquí el access_token

# Registrar una expresión con su recurso visual (formulario multipart)
curl -X POST localhost:8000/api/catalogo/expresiones -H "Authorization: Bearer $TOKEN" \
     -F codigo=ME_DUELE -F "texto=Me duele" -F "categoria=síntoma" -F "archivo=@me_duele.mp4"

# Cargar la imagen de una letra del alfabeto manual
curl -X PUT localhost:8000/api/alfabeto/A -H "Authorization: Bearer $TOKEN" -F "archivo=@letra_A.png"

# RF-09: mensaje del personal -> señas
curl -X POST localhost:8000/api/comunicacion/respuesta-visual -H "Authorization: Bearer $TOKEN" \
     -H 'Content-Type: application/json' -d '{"texto":"Me duele la cabeza"}'

# Bitácora (solo administrador)
curl -H "Authorization: Bearer $TOKEN" "localhost:8000/api/registros?accion=inicio_sesion_fallido&limite=20"
```


### 2b. Instalación sin Docker (Windows)

1. Instale **Python 3.12** desde python.org (marque *Add python.exe to PATH*) y **PostgreSQL 16** desde postgresql.org (anote la contraseña que elija para el usuario `postgres`).
2. Abra **SQL Shell (psql)** o *pgAdmin* y cree el usuario y las bases:
   ```sql
   CREATE USER senalink WITH PASSWORD 'una_clave_segura';
   CREATE DATABASE senalink OWNER senalink;
   CREATE DATABASE senalink_test OWNER senalink;   -- solo para las pruebas
   ```
3. En PowerShell, dentro de la carpeta del proyecto:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1        # si lo bloquea:  Set-ExecutionPolicy -Scope Process Bypass
   pip install -r requirements-dev.txt
   copy .env.example .env
   ```
4. Edite `.env`: `DATABASE_URL=postgresql+psycopg://senalink:una_clave_segura@localhost:5432/senalink` y su `SECRET_KEY`.
5. Continúe con los pasos 4 a 6 de arriba (`alembic upgrade head`, `crear_admin`, `uvicorn`).

### Errores frecuentes

| Mensaje | Causa y solución |
|---|---|
| `Field required ... secret_key` / `SECRET_KEY` | Falta el archivo `.env` o la `SECRET_KEY` (mínimo 32 caracteres). Ejecute los comandos desde la carpeta del proyecto. |
| `connection refused` / `Connection refused` | PostgreSQL no está encendido (`docker compose up -d db` o inicie el servicio) o el puerto de `DATABASE_URL` es otro. |
| `password authentication failed` | Usuario o clave de `DATABASE_URL` no coinciden con los que creó en PostgreSQL. |
| `database "senalink" does not exist` | Falta crear la base (`CREATE DATABASE senalink OWNER senalink;`). |
| `'alembic' no se reconoce` / `command not found` | El entorno virtual no está activado (`.venv\Scripts\Activate.ps1` o `source .venv/bin/activate`). |
| `relation "usuario" already exists` | Esa base ya tiene tablas con esos nombres: vea la sección 8. |
| 401 en el front-end | Falta el token, venció (8 h) o pasaron 15 min sin actividad. Hay que volver a iniciar sesión. |
| Error de CORS en el navegador | Agregue la URL del front-end a `CORS_ORIGINS` en `.env` y reinicie la API. |


### Idioma

Todo lo que ve el usuario está en español: nombres de tablas y columnas, rutas de la API, mensajes de error, textos de la documentación interactiva y comentarios del código. **Los errores automáticos del framework** (campo faltante, texto muy corto, ruta inexistente…) vienen en inglés de fábrica; `app/mensajes.py` los traduce y no repite el dato recibido. Quedan en inglés solo los nombres técnicos estándar (`access_token`, `Bearer`, JWT, los métodos HTTP) y los botones de la interfaz de Swagger (`/docs`: *Authorize*, *Execute*).

---

## 3. Alembic: cómo controlar los cambios de la estructura

Alembic guarda en la base una tabla `alembic_version` con la versión actual de la estructura.

| Comando | Qué hace |
|---|---|
| `alembic upgrade head` | Aplica todas las migraciones pendientes (úselo al instalar y en cada actualización) |
| `alembic current` | Muestra en qué versión está la base |
| `alembic history` | Lista las migraciones |
| `alembic downgrade -1` | Deshace la última migración (**puede borrar datos**) |
| `alembic upgrade head --sql` | Muestra el SQL que ejecutaría, sin ejecutarlo |
| `alembic check` | Avisa si los modelos tienen cambios sin migración |

**Cómo cambiar una tabla (flujo normal):**

1. Edite el modelo en `app/models.py` (por ejemplo, agregue una columna).
2. `alembic revision --autogenerate -m "agrego columna x"` → crea un archivo nuevo en `alembic/versions/`.
3. **Revise ese archivo** (Alembic sugiere, no es infalible: no detecta triggers ni datos).
4. `alembic upgrade head` → la base queda actualizada.
5. Suba la migración a Git. Quien reciba el cambio solo ejecuta `alembic upgrade head`.

La migración `0001` crea todas las tablas y, además, **a mano**: la fila única de `estado_modelo` y un **trigger** que impide modificar o borrar la bitácora.

---

## 4. API (resumen)

Todas las rutas empiezan con `/api`. Los roles: **A** = administrador, **P** = personal del hospital. El paciente no tiene cuenta (RF-01).

| Método y ruta | Rol | Requisito |
|---|---|---|
| `POST /auth/login` · `POST /auth/logout` · `GET /auth/me` | todos | RF-01 |
| `GET/POST /usuarios` · `GET/PATCH /usuarios/{id}` · `PATCH /usuarios/{id}/estado` · `POST /usuarios/{id}/restablecer-contrasena` | A | RF-11 |
| `GET/POST /catalogo/expresiones` · `GET/PATCH /catalogo/expresiones/{id}` · `PATCH …/{id}/estado` | A | RF-10 |
| `POST/GET /catalogo/expresiones/{id}/muestras` · `DELETE /catalogo/muestras/{id}` | A | RF-10 |
| `GET /catalogo/resumen` · `GET /modelo/estado` · `POST /modelo/marcar-entrenado` | A | RF-10 |
| `GET /alfabeto` · `PUT /alfabeto/{letra}` | A | RF-09, RF-10 |
| `GET /comunicacion/expresiones/{codigo}` | P, A | RF-05 |
| `POST /comunicacion/respuesta-visual` | P, A | RF-09 |
| `GET /recursos/{id}/archivo` | P, A | RF-09 |
| `GET /registros` | A | RNF-07 |
| `POST /registros/error-reconocimiento` | P, A | RF-04 |
| `GET /health` | — | estado |

### Reglas del SRS que el backend hace cumplir

| Regla | Dónde |
|---|---|
| Mensaje "Usuario o contraseña incorrectos" sin decir cuál falló | `services/auth.py` |
| 5 intentos fallidos bloquean la cuenta 15 min | `services/auth.py` (`MAX_INTENTOS_FALLIDOS`, `BLOQUEO_MINUTOS`) |
| Sesión se cierra tras 15 min sin actividad, o con "Cerrar sesión" | `deps.py`, tabla `sesion` |
| Contraseña ≥ 8 caracteres con letras y números; guardada con bcrypt | `schemas.py`, `security.py` |
| Cuentas y expresiones **no se eliminan**, se desactivan | no existe ningún `DELETE` para ellas |
| Un administrador no puede desactivarse; siempre queda uno activo | `services/usuarios.py` |
| Solo el rol Administrador gestiona usuarios y catálogo; intentos de otros se rechazan y **se registran** | `deps.py` |
| Catálogo: código y texto únicos (sin distinguir mayúsculas/tildes), recurso ≤ 5 MB de formato permitido, máximo **30 activas** | `services/catalogo.py`, `services/recursos.py` |
| Formato del archivo se valida por su **contenido**, no por la extensión | `formatos.py` |
| Al cambiar expresiones o muestras, el modelo queda "pendiente de entrenamiento" | `services/catalogo.py` |
| Muestras: ≤ 30 fotogramas, 225 números por fotograma, rechaza texto/NaN | `schemas.py` (`MuestraCrear`) |
| RF-09: coincidencia sin distinguir mayúsculas/tildes/signos; si no hay, deletrea con el alfabeto manual | `services/comunicacion.py` |
| El mensaje del personal, el audio y las imágenes **no se guardan** | probado en `tests/test_comunicacion.py` |
| La bitácora no admite `UPDATE`/`DELETE` (lo impide la base) y nunca guarda contraseñas ni mensajes | migración `0001`, `services/auditoria.py` |

### Para el front-end (React)

- Enviar el token en cada petición: `Authorization: Bearer <token>`. Si responde **401**, volver a la pantalla de inicio de sesión.
- Las etiquetas `<video>`/`<img>` no pueden enviar ese encabezado: descargue el recurso con `fetch`, convierta la respuesta a `Blob` y use `URL.createObjectURL(blob)`.
- Vector de cada fotograma (225 números), convención propuesta: primero la mano izquierda y luego la derecha (21 puntos × x,y,z = 63 cada una; si falta una mano, 63 ceros) y después los 33 puntos de postura × x,y,z = 99. **Debe usarse siempre el mismo orden** al grabar muestras y al reconocer. Si usan otra cantidad, cambien `DIM_VECTOR` en `.env`.
- Orígenes permitidos (CORS): variable `CORS_ORIGINS`.

---

## 5. Pruebas

Las 79 pruebas corren contra un PostgreSQL real y crean la estructura ejecutando las migraciones (así también comprueban Alembic).

```bash
# una vez: crear la base de pruebas (con Docker)
docker compose exec db createdb -U senalink senalink_test
pytest -q
```

Otra base: `TEST_DATABASE_URL=postgresql+psycopg://usuario:clave@host:5432/otra_base pytest`.
**Las pruebas borran TODO el contenido de la base de pruebas.** Por seguridad, `pytest` se niega a ejecutarse si el nombre de la base no termina en `_test`.

Comprueban, entre otras cosas: bloqueo a los 5 fallos, cierre por inactividad, roles, límite de 30 expresiones activas, archivos falsos o de más de 5 MB, secuencias inválidas, deletreo con la Ñ, que el mensaje del paciente no quede guardado, que la bitácora no se pueda modificar, y que los modelos coinciden con las migraciones.

---

## 6. Qué NO incluye (y decisiones a revisar)

- **Reconocimiento de señas en tiempo real (RF-03) y entrenamiento del modelo.** Este backend deja listo lo que necesitan: las muestras (`muestra_entrenamiento`), el catálogo, el estado "pendiente de entrenamiento" y `POST /modelo/marcar-entrenado`. Falta el servicio WebSocket que clasifica con scikit-learn y el script de entrenamiento.
- **HTTPS/WSS:** la API habla HTTP; en el hospital debe ir detrás de un proxy con certificado (Nginx, Caddy…). Con proxy, arrancar con `uvicorn … --proxy-headers` para registrar la IP real en la bitácora.
- **Contradicción en el SRS que conviene corregir:** la tabla 3.1.3 dice que el video se procesa en el navegador y solo viajan vectores numéricos (esto es lo que implementa el backend, y lo que asegura RNF-06). Pero RF-02 (3.2.2) y 3.1.4 todavía dicen que se envían *fotogramas* y que el servidor detecta los puntos con MediaPipe. Además, el objetivo específico 2 dice "React en el back-end", y el backend es Python/FastAPI.
- **Conservación de la bitácora:** el SRS no fija cuántos meses. Como es de solo inserción, solo crece; defina una política con el hospital.
- **Endurecimiento opcional:** en producción, usar para la API un usuario de PostgreSQL con permisos solo de `INSERT`/`SELECT` sobre `registro_actividad`, y reservar el dueño de las tablas para Alembic.
- El nombre de usuario escrito en un intento de acceso fallido sin cuenta se guarda en la bitácora (si no parece un usuario, se guarda "(formato no válido)", por si alguien escribió su contraseña en ese campo).
- Si la cuenta está bloqueada, la respuesta es 423 con los minutos restantes (revela que la cuenta existe); es una decisión de usabilidad.

---

## 7. Integración con el front-end, paso a paso

El front-end (React en Chrome, según el SRS) solo necesita hablar con la API por HTTP. En `frontend-ejemplo/api.js` hay un cliente listo (una función por endpoint) que ya hace lo delicado: guarda el token, lo envía en cada petición, convierte los errores del servidor en texto en español y descarga los recursos visuales con el token. Se probó contra la API real con `frontend-ejemplo/probar_api.mjs`.

1. **Ponga en marcha la API** (sección 2) y cree un administrador.
2. **Copie** `frontend-ejemplo/api.js` a su proyecto (`src/api.js`) y cree `.env` en el front con `VITE_API_URL=http://localhost:8000` (si usan Vite).
3. **Autorice el origen del front** en el backend: en `.env` del backend, `CORS_ORIGINS=["http://localhost:5173"]` (la URL donde corre React) y reinicie la API.
4. **Pantalla de inicio de sesión** → `login(usuario, password)`. Devuelve el usuario con su `rol`: con eso decide qué menú mostrar (`administrador` ve catálogo, usuarios y bitácora; `personal` solo la conversación).
5. **Sesión vencida:** registre una vez `alExpirarSesion(() => navigate("/login"))`. Cualquier 401 (token vencido, 15 min sin actividad, cuenta desactivada) lleva al inicio de sesión.
6. **Errores:** todas las funciones lanzan `ApiError` con `status` y un `message` ya en español, listo para mostrarlo: `try { … } catch (e) { setError(e.message) }`.
7. **Pantalla de conversación (RF-12):**
   - Seña → texto: el reconocimiento (siguiente etapa) devuelve un `codigo`; `expresionPorCodigo(codigo)` da el texto y el recurso (RF-05). Si falla, `registrarErrorReconocimiento("baja_confianza", n)`.
   - Personal → paciente: `respuestaVisual(texto)` devuelve las expresiones a mostrar (con su recurso) o el deletreo letra por letra. Para cada recurso: `const url = await urlDeRecurso(recurso.id)` y úselo en `<video src={url} />` o `<img src={url} />`.
8. **Pantallas del administrador:** catálogo (`listarExpresiones`, `crearExpresion` con un `<input type="file">`, `cambiarEstadoExpresion`), alfabeto (`obtenerAlfabeto`, `guardarLetra`), usuarios y bitácora. La documentación interactiva `/docs` muestra los campos exactos de cada uno.
9. **Inactividad:** el servidor cierra la sesión a los 15 min sin peticiones. Si quiere avisar antes, un temporizador en el front que muestre "Su sesión está por cerrarse" a los 13 minutos.

Ejemplo mínimo (React):

```jsx
import { login, respuestaVisual, urlDeRecurso } from "./api";

async function enviar(textoDelPersonal) {
  try {
    const r = await respuestaVisual(textoDelPersonal);
    const videos = await Promise.all(r.expresiones.map((e) => urlDeRecurso(e.recurso.id)));
    // r.deletreo (si no es null) trae las letras con su recurso_id para mostrar el alfabeto manual
    setVideos(videos);
  } catch (e) {
    setError(e.message);              // ya viene en español
  }
}
```

---

## 8. Usar una base de datos que ya existe

Sí se puede. Depende de qué tenga; estos tres casos se probaron con PostgreSQL 16:

| Su situación | Qué hacer |
|---|---|
| **Una base PostgreSQL con otras tablas** que no chocan con las de SeñaLink | Ponga su dirección en `DATABASE_URL` y ejecute `alembic upgrade head`: las tablas de SeñaLink se crean al lado de las suyas, que no se tocan. (`alembic downgrade base` borra solo las de SeñaLink y sus datos). |
| **Una base con tablas del mismo nombre** (por ejemplo ya existe `usuario`) | Dé a SeñaLink su propio esquema: en PostgreSQL `CREATE SCHEMA senalink;` y use `DATABASE_URL=postgresql+psycopg://usuario:clave@host:5432/base?options=-csearch_path%3Dsenalink`. Luego `alembic upgrade head`. |
| **Una base que ya tiene exactamente esta estructura** (por ejemplo, restaurada de un respaldo de SeñaLink) | `alembic upgrade head` fallaría porque las tablas ya existen. Ejecute en su lugar `alembic stamp 0001` (le dice a Alembic "esta estructura ya está aplicada") y compruebe con `alembic check` que no haya diferencias. |

**Si sus tablas ya existen pero con otra estructura** (otros nombres de columnas, otra forma de guardar usuarios, etc.): lo recomendable es dejar que SeñaLink cree las suyas (casos 1 o 2) y **pasar los datos** con un script o con `INSERT … SELECT`. Reglas para esa importación:

- **Contraseñas:** solo se reutilizan si ya son hashes bcrypt (empiezan con `$2a$`, `$2b$` o `$2y$`). Cualquier otro formato (MD5, texto plano, etc.) no sirve: hay que asignar una contraseña nueva a cada cuenta (`POST /usuarios/{id}/restablecer-contrasena`).
- **Usuarios:** el campo `usuario` debe estar en minúsculas y ser único; el rol es `personal` o `administrador`.
- **Recursos visuales:** copie los archivos a `storage/recursos/…` y registre cada uno en `recurso_visual` con su SHA-256, o más simple: cárguelos por la API (`POST /catalogo/expresiones`), que valida formato y tamaño.
- **Catálogo:** el texto de cada expresión debe ser único aunque cambien mayúsculas, tildes o signos; el código solo admite A–Z, 0–9, guion y guion bajo.

**Base de datos del hospital:** el SRS (2.4) dice que SeñaLink es independiente y no se asocia a la base del Hospital del Día, así que no debe apuntarse `DATABASE_URL` a esa base.

**Otros motores (MySQL, SQLite, Excel/CSV):** este backend usa funciones propias de PostgreSQL (JSONB, restricciones por expresión regular, bloqueos y un trigger), por lo que no se cambia de motor; esos datos se importan a PostgreSQL con un script.

---

## 9. Qué sigue (en orden recomendado)

1. **Poner en marcha este backend** y crear el administrador (sección 2).
2. **Cargar el catálogo:** 20 a 30 expresiones con su video o animación, validadas por intérpretes de LSEC (RNF-14), y las 27 letras del alfabeto manual (`GET /alfabeto` muestra cuáles faltan).
3. **Front-end:** inicio de sesión y pantallas de administrador con `api.js` (sección 7).
4. **Captura en el navegador:** MediaPipe (JavaScript) extrae los 225 valores por fotograma; con una pantalla de administrador se graban muestras (`agregarMuestra`), varias personas y varias veces por seña.
5. **Servicio de reconocimiento** (WebSocket seguro + scikit-learn) y **script de entrenamiento** que lea `muestra_entrenamiento`, entrene, guarde el modelo y llame a `POST /modelo/marcar-entrenado`. Falta construirlo.
6. **Pantalla de conversación completa** (RF-12) y evaluación con personal (precisión, tiempos y usabilidad, RNF-01 a RNF-03 y RNF-13).
7. **Despliegue** en el servidor del hospital con HTTPS y respaldos de la base y de `storage/`.
