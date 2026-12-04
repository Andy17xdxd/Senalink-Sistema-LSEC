// Cliente de la API de SeñaLink para el front-end (React u otro). Copie este archivo a su proyecto
// (por ejemplo src/api.js). Usa solo fetch, así que no necesita librerías.
//
// URL del backend: en Vite cree el archivo .env con   VITE_API_URL=http://localhost:8000

const BASE_URL = (import.meta.env?.VITE_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

// ---------------------------------------------------------------- token
// sessionStorage se borra al cerrar la pestaña: más seguro en computadores compartidos del hospital.
const almacen = typeof sessionStorage !== "undefined" ? sessionStorage : null;
let tokenEnMemoria = null;
const CLAVE = "senalink_token";

export const leerToken = () => tokenEnMemoria ?? almacen?.getItem(CLAVE) ?? null;
const guardarToken = (t) => { tokenEnMemoria = t; almacen?.setItem(CLAVE, t); };
const borrarToken = () => { tokenEnMemoria = null; almacen?.removeItem(CLAVE); };

let alExpirar = () => {};
/** Registre qué hacer cuando la sesión termina (401): normalmente, ir a la pantalla de inicio de sesión. */
export const alExpirarSesion = (funcion) => { alExpirar = funcion; };

// ---------------------------------------------------------------- errores
export class ApiError extends Error {
  constructor(status, mensaje, detalle) {
    super(mensaje);
    this.status = status;       // 401, 403, 409, 422...
    this.detalle = detalle;     // respuesta original del servidor
  }
}

/** Convierte el "detail" del servidor (texto o lista de errores de validación) en un texto en español. */
function mensajeDe(detail) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((e) => {
      const campo = (e.loc ?? []).filter((p) => !["body", "query", "path"].includes(p)).join(".");
      return campo ? `${campo}: ${e.msg}` : e.msg;
    }).join(" · ");
  }
  return "Ocurrió un error inesperado";
}

// ---------------------------------------------------------------- petición base
async function peticion(ruta, { metodo = "GET", json, formulario, consulta, conToken = true } = {}) {
  const url = new URL(BASE_URL + "/api" + ruta);
  Object.entries(consulta ?? {}).forEach(([k, v]) => v !== undefined && v !== null && v !== "" && url.searchParams.set(k, v));

  const cabeceras = {};
  if (conToken && leerToken()) cabeceras.Authorization = `Bearer ${leerToken()}`;
  let cuerpo;
  if (json !== undefined) { cabeceras["Content-Type"] = "application/json"; cuerpo = JSON.stringify(json); }
  if (formulario) cuerpo = formulario;                    // con FormData el navegador pone el Content-Type solo

  let respuesta;
  try {
    respuesta = await fetch(url, { method: metodo, headers: cabeceras, body: cuerpo });
  } catch {
    throw new ApiError(0, "No hay conexión con el servidor", null);
  }

  if (respuesta.status === 204) return null;
  const esJson = (respuesta.headers.get("content-type") ?? "").includes("application/json");
  const datos = esJson ? await respuesta.json() : null;

  if (!respuesta.ok) {
    if (respuesta.status === 401 && conToken) { borrarToken(); alExpirar(); }
    throw new ApiError(respuesta.status, mensajeDe(datos?.detail), datos);
  }
  return datos;
}

function formularioDe(campos) {
  const f = new FormData();
  Object.entries(campos).forEach(([k, v]) => v !== undefined && v !== null && f.append(k, v));
  return f;
}

// ---------------------------------------------------------------- acceso (RF-01)
export async function login(usuario, password) {
  const r = await peticion("/auth/login", { metodo: "POST", json: { usuario, password }, conToken: false });
  guardarToken(r.access_token);
  return r.usuario;                                        // { id, nombre_completo, usuario, rol, ... }
}
export async function logout() {
  try { await peticion("/auth/logout", { metodo: "POST" }); } finally { borrarToken(); }
}
export const yo = () => peticion("/auth/me");

// ---------------------------------------------------------------- usuarios (RF-11, administrador)
export const listarUsuarios = (filtros) => peticion("/usuarios", { consulta: filtros });
export const crearUsuario = (datos) => peticion("/usuarios", { metodo: "POST", json: datos });
export const editarUsuario = (id, datos) => peticion(`/usuarios/${id}`, { metodo: "PATCH", json: datos });
export const cambiarEstadoUsuario = (id, activo) => peticion(`/usuarios/${id}/estado`, { metodo: "PATCH", json: { activo } });
export const restablecerContrasena = (id, nueva_contrasena) =>
  peticion(`/usuarios/${id}/restablecer-contrasena`, { metodo: "POST", json: { nueva_contrasena } });

// ---------------------------------------------------------------- catálogo (RF-10, administrador)
export const listarExpresiones = (filtros) => peticion("/catalogo/expresiones", { consulta: filtros });
/** datos = { codigo, texto, categoria, archivo }  donde archivo es un File (input type="file"). */
export const crearExpresion = (datos) => peticion("/catalogo/expresiones", { metodo: "POST", formulario: formularioDe(datos) });
export const editarExpresion = (id, datos) => peticion(`/catalogo/expresiones/${id}`, { metodo: "PATCH", formulario: formularioDe(datos) });
export const cambiarEstadoExpresion = (id, activa) => peticion(`/catalogo/expresiones/${id}/estado`, { metodo: "PATCH", json: { activa } });
export const resumenCatalogo = () => peticion("/catalogo/resumen");
/** secuencia = lista de hasta 30 fotogramas; cada fotograma = lista de 225 números. */
export const agregarMuestra = (idExpresion, secuencia) =>
  peticion(`/catalogo/expresiones/${idExpresion}/muestras`, { metodo: "POST", json: { secuencia } });
export const estadoModelo = () => peticion("/modelo/estado");
export const obtenerAlfabeto = () => peticion("/alfabeto");
export const guardarLetra = (letra, archivo) => peticion(`/alfabeto/${encodeURIComponent(letra)}`, { metodo: "PUT", formulario: formularioDe({ archivo }) });

// ---------------------------------------------------------------- conversación (RF-05, RF-09, personal)
export const expresionPorCodigo = (codigo) => peticion(`/comunicacion/expresiones/${encodeURIComponent(codigo)}`);
/** Devuelve { en_catalogo, cobertura_completa, expresiones: [...], deletreo: [...] | null, ... } */
export const respuestaVisual = (texto) => peticion("/comunicacion/respuesta-visual", { metodo: "POST", json: { texto } });
export const registrarErrorReconocimiento = (tipo, intentosSeguidos) =>
  peticion("/registros/error-reconocimiento", { metodo: "POST", json: { tipo, intentos_seguidos: intentosSeguidos } });

// ---------------------------------------------------------------- recursos visuales (videos, animaciones, imágenes)
// <video src> y <img src> no pueden enviar el token, así que se descarga el archivo con fetch y se
// crea una URL local (blob:) que sí pueden usar.
const cacheRecursos = new Map();
export async function urlDeRecurso(idRecurso) {
  if (cacheRecursos.has(idRecurso)) return cacheRecursos.get(idRecurso);
  const respuesta = await fetch(`${BASE_URL}/api/recursos/${idRecurso}/archivo`, { headers: { Authorization: `Bearer ${leerToken()}` } });
  if (respuesta.status === 401) { borrarToken(); alExpirar(); }
  if (!respuesta.ok) throw new ApiError(respuesta.status, "No se pudo cargar el recurso visual", null);
  const url = URL.createObjectURL(await respuesta.blob());
  cacheRecursos.set(idRecurso, url);
  return url;
}
export function liberarRecursos() {
  cacheRecursos.forEach((url) => URL.revokeObjectURL(url));
  cacheRecursos.clear();
}

// ---------------------------------------------------------------- bitácora (RNF-07, administrador)
export const consultarRegistros = (filtros) => peticion("/registros", { consulta: filtros });
