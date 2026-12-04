// Prueba rápida del cliente contra el backend en marcha. Requiere Node 18 o superior.
//   SENALINK_USUARIO=admin@uce.edu.ec SENALINK_PASSWORD=SuClave123 node frontend-ejemplo/probar_api.mjs
import * as api from "./api.js";

const usuario = process.env.SENALINK_USUARIO, password = process.env.SENALINK_PASSWORD;
if (!usuario || !password) { console.error("Defina SENALINK_USUARIO y SENALINK_PASSWORD"); process.exit(1); }

let sesionExpirada = false;
api.alExpirarSesion(() => { sesionExpirada = true; });

const ok = (texto) => console.log("  ✔", texto);
const esperar = (condicion, texto) => { if (!condicion) { console.error("  ✘", texto); process.exit(1); } ok(texto); };

console.log("1) Acceso");
const u = await api.login(usuario, password);
esperar(u.rol === "administrador", `login correcto: ${u.nombre_completo} (${u.rol})`);
esperar((await api.yo()).usuario === u.usuario, "GET /auth/me con el token guardado");

console.log("2) Errores en español");
try { await api.login(usuario, "clave-incorrecta1"); } catch (e) { esperar(e.status === 401 && e.message === "Usuario o contraseña incorrectos", `error 401: "${e.message}"`); }
await api.login(usuario, password);
try { await api.crearUsuario({ nombre_completo: "ab", usuario: "x", rol: "personal", password: "corta" }); }
catch (e) { esperar(e.status === 422 && !/[Ff]ield|should/.test(e.message), `error 422: "${e.message}"`); }

console.log("3) Catálogo con recurso visual (multipart)");
const gif = new Blob([Uint8Array.from([0x47, 0x49, 0x46, 0x38, 0x39, 0x61, 1, 0, 1, 0, 0, 0, 0, 0x3b])], { type: "image/gif" });
const n = Date.now();
const exp = await api.crearExpresion({ codigo: `PRUEBA_${n}`, texto: `Frase de prueba ${n}`, categoria: "prueba", archivo: gif });
esperar(exp.recurso.tipo === "animacion", `expresión creada (id ${exp.id}) con recurso ${exp.recurso.url}`);
const blobUrl = await api.urlDeRecurso(exp.recurso.id);
esperar(blobUrl.startsWith("blob:"), "recurso descargado con token y convertido a URL local (blob:)");

console.log("4) Respuesta visual (RF-09)");
const r = await api.respuestaVisual(`¡${exp.texto.toUpperCase()}!`);
esperar(r.en_catalogo && r.cobertura_completa && r.expresiones[0].codigo === exp.codigo, "el mensaje se encuentra en el catálogo sin importar mayúsculas ni signos");
const r2 = await api.respuestaVisual("zzz");
esperar(!r2.en_catalogo && r2.deletreo.length === 3, "mensaje fuera del catálogo: se deletrea letra por letra");

console.log("5) Cierre de sesión");
await api.cambiarEstadoExpresion(exp.id, false);        // deja el catálogo como estaba
await api.logout();
try { await api.yo(); } catch (e) { esperar(e.status === 401, "después de cerrar sesión, el token ya no sirve"); }
api.liberarRecursos();
console.log("\nTodo correcto.");
