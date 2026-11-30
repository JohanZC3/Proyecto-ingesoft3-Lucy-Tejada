// CAR-10: consulta de auditoría con filtros y paginación.
import * as api from "../api.js";
import { $, crudo, html, mostrarMensaje, pintarPaginador, textoError } from "../ui.js";

const mensaje = $("#mensaje");
let pagina = 1;

const ACCIONES = {
  login: "Inicio de sesión",
  login_fallido: "Inicio fallido",
  crear: "Crear",
  actualizar: "Actualizar",
  eliminar: "Eliminar",
};
const ESTILO_ACCION = { login_fallido: "warning", eliminar: "danger", crear: "success" };

const fechaHora = (iso) =>
  new Date(iso).toLocaleString("es-CO", { dateStyle: "medium", timeStyle: "medium", timeZone: "America/Bogota" });
const valor = (v) => (v === null || v === undefined || v === "" ? "∅" : typeof v === "object" ? JSON.stringify(v) : String(v));

function detalle(r) {
  const antes = r.datos_antes ?? {};
  const despues = r.datos_despues ?? {};
  const campos = [...new Set([...Object.keys(antes), ...Object.keys(despues)])];
  if (!campos.length) return "—";
  const filas = campos
    .map((c) => {
      if (r.accion === "actualizar" || (r.accion === "eliminar" && c in antes && c in despues)) {
        return html`<li><strong>${c}:</strong> <span class="diff-antes">${valor(antes[c])}</span>
          → <span class="diff-despues">${valor(despues[c])}</span></li>`;
      }
      return html`<li><strong>${c}:</strong> ${valor(c in despues ? despues[c] : antes[c])}</li>`;
    })
    .join("");
  return html`<details><summary class="small">${campos.length} campo(s)</summary>
    <ul class="small mb-0 ps-3">${crudo(filas)}</ul></details>`;
}

async function cargar() {
  const datos = await api.consultarAuditoria({
    usuario: $("#f-usuario").value,
    accion: $("#f-accion").value,
    entidad: $("#f-entidad").value,
    desde: $("#f-desde").value,
    hasta: $("#f-hasta").value,
    pagina,
    limite: 30,
  });
  $("#tabla").innerHTML = datos.datos.length
    ? datos.datos
        .map(
          (r) => html`<tr><td class="text-nowrap">${fechaHora(r.fecha)}</td>
          <td>${r.usuario ?? "—"}</td>
          <td><span class="badge text-bg-${ESTILO_ACCION[r.accion] ?? "secondary"}">${ACCIONES[r.accion] ?? r.accion}</span></td>
          <td>${r.entidad}${r.entidad_id ? ` #${r.entidad_id}` : ""}</td><td>${r.ip ?? "—"}</td>
          <td>${crudo(detalle(r))}</td></tr>`
        )
        .join("")
    : `<tr><td colspan="6">Sin registros con estos filtros.</td></tr>`;
  pintarPaginador($("#paginador"), datos, (p) => {
    pagina = p;
    cargar().catch((e) => mostrarMensaje(mensaje, "error", textoError(e)));
  });
}

async function iniciar() {
  const entidades = await api.entidadesAuditadas();
  $("#f-entidad").insertAdjacentHTML("beforeend", entidades.map((e) => html`<option value="${e}">${e}</option>`).join(""));
  $("#filtros").addEventListener("submit", (evento) => {
    evento.preventDefault();
    pagina = 1;
    cargar().catch((e) => mostrarMensaje(mensaje, "error", textoError(e)));
  });
  await cargar();
}

iniciar().catch((error) => mostrarMensaje(mensaje, "error", textoError(error)));
