// CAR-16 (actividades e inscripciones, RN-15) y CAR-17 (asistencia, incluidas extramuros).
import * as bib from "../api_biblioteca.js";
import { $, confirmar, crudo, datosFormulario, html, llenarFormulario, mostrarMensaje, pintarPaginador, textoError } from "../ui.js";
import { crearSelectorLector } from "./selector_lector.js";

const mensaje = $("#mensaje");
const formulario = $("#formulario");
let pagina = 1;
let filas = [];
let editandoId = null;
let actual = null;
const ESTADOS = { programada: "Programada", realizada: "Realizada", cancelada: "Cancelada" };

const opcionesTipo = Object.entries(bib.TIPOS_ACTIVIDAD).map(([v, t]) => html`<option value="${v}">${t}</option>`).join("");
$("#a-tipo").innerHTML = opcionesTipo;
$("#f-tipo").insertAdjacentHTML("beforeend", opcionesTipo);

const selInscripcion = crearSelectorLector($("#selector-inscripcion"), { etiqueta: "Lector a inscribir" });
const selAsistencia = crearSelectorLector($("#selector-asistencia"), { etiqueta: "Asistente identificado", obligatorio: false });

// Fecha de la API (con zona) -> valor de <input type="datetime-local"> en hora de Colombia.
const aLocal = (iso) =>
  new Date(iso).toLocaleString("sv-SE", { timeZone: "America/Bogota" }).slice(0, 16).replace(" ", "T");
const fechaHora = (iso) =>
  new Date(iso).toLocaleString("es-CO", { dateStyle: "medium", timeStyle: "short", timeZone: "America/Bogota" });

function abrir(actividad = null) {
  editandoId = actividad?.id ?? null;
  formulario.reset();
  $("#titulo-formulario").textContent = actividad ? "Editar actividad" : "Crear actividad";
  if (actividad) {
    llenarFormulario(formulario, actividad);
    $("#a-inicio").value = aLocal(actividad.fecha_inicio);
    $("#a-fin").value = aLocal(actividad.fecha_fin);
  }
  $("#seccion-formulario").hidden = false;
  $("#a-nombre").focus();
}

async function cargar() {
  const datos = await bib.listarActividades({
    tipo: $("#f-tipo").value,
    estado: $("#f-estado").value,
    es_extramuros: $("#f-extramuros").checked || undefined,
    pagina,
  });
  filas = datos.datos;
  $("#tabla").innerHTML = filas.length
    ? filas
        .map(
          (a) => html`<tr><td>${a.nombre}${crudo(a.es_extramuros ? ' <span class="badge text-bg-info">Extramuros</span>' : "")}</td>
          <td>${bib.TIPOS_ACTIVIDAD[a.tipo]}</td><td>${fechaHora(a.fecha_inicio)}</td><td>${a.lugar}</td>
          <td>${a.inscritos}${a.cupo ? ` / ${a.cupo}` : ""}</td><td>${a.asistentes}</td><td>${ESTADOS[a.estado]}</td>
          <td class="acciones">
            <button type="button" class="btn btn-sm btn-outline-primary" data-detalle="${a.id}">Inscritos y asistencia</button>
            <button type="button" class="btn btn-sm btn-outline-secondary" data-editar="${a.id}">Editar</button>
            ${crudo(a.estado !== "cancelada" ? html`<button type="button" class="btn btn-sm btn-outline-danger" data-cancelar="${a.id}">Cancelar</button>` : "")}
          </td></tr>`
        )
        .join("")
    : `<tr><td colspan="8">No hay actividades con estos filtros.</td></tr>`;
  pintarPaginador($("#paginador"), datos, (p) => {
    pagina = p;
    cargar();
  });
}

async function abrirDetalle(id) {
  const [actividad, inscritos, asistencias] = await Promise.all([
    bib.obtenerActividad(id),
    bib.inscritosActividad(id),
    bib.asistenciasActividad(id),
  ]);
  actual = actividad;
  $("#titulo-actividad").textContent = actividad.nombre;
  $("#info-actividad").textContent =
    `${fechaHora(actividad.fecha_inicio)} · ${actividad.lugar} · ${actividad.inscritos} inscritos` +
    (actividad.cupo ? ` de ${actividad.cupo}` : " (sin límite de cupo)") + ` · ${actividad.asistentes} asistentes`;
  $("#lista-inscritos").innerHTML =
    inscritos
      .map((i) => html`<li class="list-group-item d-flex justify-content-between">${i.nombre} (${i.documento})
        <button type="button" class="btn btn-sm btn-outline-danger" data-quitar="${i.bib_usuario_id}">Quitar</button></li>`)
      .join("") || `<li class="list-group-item">Sin inscritos.</li>`;
  $("#lista-asistencias").innerHTML =
    asistencias
      .map((a) => html`<li class="list-group-item">${a.nombre ?? `Conteo de público: ${a.cantidad}`}${a.observacion ? ` — ${a.observacion}` : ""}</li>`)
      .join("") || `<li class="list-group-item">Sin asistencia registrada.</li>`;
  if (!$("#dialogo-actividad").open) $("#dialogo-actividad").showModal();
}

const conManejo = (fn) => async (evento) => {
  evento?.preventDefault?.();
  try {
    await fn(evento);
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
    $("#dialogo-actividad").open && $("#dialogo-actividad").close();
  }
};

$("#form-inscribir").addEventListener("submit", conManejo(async () => {
  if (!selInscripcion.id) return;
  await bib.inscribirEnActividad(actual.id, selInscripcion.id);
  selInscripcion.limpiar();
  await Promise.all([abrirDetalle(actual.id), cargar()]);
}));

$("#lista-inscritos").addEventListener("click", conManejo(async (evento) => {
  const b = evento.target.closest("button[data-quitar]");
  if (!b) return;
  await bib.cancelarInscripcion(actual.id, b.dataset.quitar);
  await Promise.all([abrirDetalle(actual.id), cargar()]);
}));

$("#form-asistencia").addEventListener("submit", conManejo(async () => {
  const observacion = $("#as-observacion").value.trim() || null;
  const cantidad = Number($("#as-cantidad").value);
  if (selAsistencia.id) await bib.registrarAsistenciaActividad(actual.id, { bib_usuario_id: selAsistencia.id, observacion });
  else if (cantidad > 0) await bib.registrarAsistenciaActividad(actual.id, { cantidad, observacion });
  else return;
  selAsistencia.limpiar();
  $("#as-cantidad").value = "";
  $("#as-observacion").value = "";
  await Promise.all([abrirDetalle(actual.id), cargar()]);
}));

$("#tabla").addEventListener("click", conManejo(async (evento) => {
  const b = evento.target.closest("button");
  if (!b) return;
  const id = Number(b.dataset.detalle ?? b.dataset.editar ?? b.dataset.cancelar);
  if (b.dataset.detalle) await abrirDetalle(id);
  if (b.dataset.editar) abrir(filas.find((a) => a.id === id));
  if (b.dataset.cancelar && confirmar("¿Cancelar la actividad?")) {
    await bib.cancelarActividad(id);
    await cargar();
  }
}));

formulario.addEventListener("submit", conManejo(async () => {
  const datos = datosFormulario(formulario);
  if (editandoId) await bib.actualizarActividad(editandoId, datos);
  else await bib.crearActividad(datos);
  mostrarMensaje(mensaje, "exito", "Actividad guardada.");
  $("#seccion-formulario").hidden = true;
  await cargar();
}));

$("#nueva").addEventListener("click", () => abrir());
$("#cancelar").addEventListener("click", () => ($("#seccion-formulario").hidden = true));
$("#filtros").addEventListener("change", () => {
  pagina = 1;
  cargar();
});

cargar().catch((error) => mostrarMensaje(mensaje, "error", error.message));
