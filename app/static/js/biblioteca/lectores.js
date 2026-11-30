// CAR-13: lectores (RN-11) y atenciones en la sala Conectando Sentidos.
import * as bib from "../api_biblioteca.js";
import {
  $, confirmar, crudo, datosFormulario, fechaTexto, html, llenarFormulario, mostrarMensaje, pintarPaginador, textoError,
} from "../ui.js";

const mensaje = $("#mensaje");
const formulario = $("#formulario");
let pagina = 1;
let filas = [];
let editandoId = null;
let lectorSala = null;

$("#a-tipo").innerHTML = Object.entries(bib.TIPOS_ATENCION).map(([v, t]) => html`<option value="${v}">${t}</option>`).join("");

function abrir(lector = null) {
  editandoId = lector?.id ?? null;
  formulario.reset();
  $("#titulo-formulario").textContent = lector ? "Editar lector" : "Registrar lector";
  $("#bloque-consentimiento").hidden = Boolean(lector);
  $("#l-consentimiento").disabled = Boolean(lector);
  if (lector) llenarFormulario(formulario, lector);
  $("#seccion-formulario").hidden = false;
  $("#l-nombres").focus();
}

async function cargar() {
  const datos = await bib.listarLectores({
    buscar: $("#buscar").value,
    categoria: $("#f-categoria").value,
    atencion_especial: $("#f-especial").checked || undefined,
    pagina,
  });
  filas = datos.datos;
  $("#tabla").innerHTML = filas.length
    ? filas
        .map(
          (l) => html`<tr><td>${l.tipo_documento} ${l.numero_documento}</td>
          <td>${l.apellidos}, ${l.nombres}${crudo(l.requiere_atencion_especial ? ' <span class="badge text-bg-info">Atención especial</span>' : "")}</td>
          <td>${l.categoria}</td><td>${l.prestamos_activos}</td>
          <td>${l.activo ? "Activo" : "Inactivo"}</td>
          <td class="acciones">
            <button type="button" class="btn btn-sm btn-outline-primary" data-editar="${l.id}">Editar</button>
            <button type="button" class="btn btn-sm btn-outline-secondary" data-sala="${l.id}">Atenciones e historial</button>
            ${crudo(l.activo ? html`<button type="button" class="btn btn-sm btn-outline-danger" data-desactivar="${l.id}">Desactivar</button>` : "")}
          </td></tr>`
        )
        .join("")
    : `<tr><td colspan="6">No hay lectores con estos filtros.</td></tr>`;
  pintarPaginador($("#paginador"), datos, (p) => {
    pagina = p;
    cargar();
  });
}

async function abrirSala(lector) {
  lectorSala = lector;
  $("#titulo-sala").textContent = `${lector.nombres} ${lector.apellidos}`;
  const [atenciones, prestamos] = await Promise.all([
    bib.atencionesSala(lector.id),
    bib.listarPrestamos({ lector_id: lector.id, limite: 20 }),
  ]);
  $("#lista-atenciones").innerHTML =
    atenciones
      .map((a) => html`<li class="list-group-item">${fechaTexto(a.fecha)} · <strong>${bib.TIPOS_ATENCION[a.tipo_atencion]}</strong>${a.observaciones ? ` — ${a.observaciones}` : ""}</li>`)
      .join("") || `<li class="list-group-item">Sin atenciones registradas.</li>`;
  $("#lista-prestamos").innerHTML =
    prestamos.datos
      .map((p) => html`<li class="list-group-item">${fechaTexto(p.fecha_prestamo)} · ${p.titulo} (${p.codigo_inventario}) · ${p.estado}</li>`)
      .join("") || `<li class="list-group-item">Sin préstamos.</li>`;
  if (!$("#dialogo-sala").open) $("#dialogo-sala").showModal();
}

$("#form-atencion").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  try {
    await bib.registrarAtencion(lectorSala.id, {
      tipo_atencion: $("#a-tipo").value,
      observaciones: $("#a-observaciones").value.trim() || null,
    });
    $("#a-observaciones").value = "";
    await abrirSala(lectorSala);
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#tabla").addEventListener("click", async (evento) => {
  const b = evento.target.closest("button");
  if (!b) return;
  const lector = filas.find((l) => l.id === Number(b.dataset.editar ?? b.dataset.sala ?? b.dataset.desactivar));
  try {
    if (b.dataset.editar) abrir(lector);
    else if (b.dataset.sala) await abrirSala(lector);
    else if (b.dataset.desactivar && confirmar("¿Desactivar este lector?")) {
      await bib.desactivarLector(lector.id);
      mostrarMensaje(mensaje, "exito", "Lector desactivado.");
      await cargar();
    }
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  try {
    if (editandoId) await bib.actualizarLector(editandoId, datosFormulario(formulario));
    else await bib.crearLector(datosFormulario(formulario));
    mostrarMensaje(mensaje, "exito", "Lector guardado.");
    $("#seccion-formulario").hidden = true;
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#nuevo").addEventListener("click", () => abrir());
$("#cancelar").addEventListener("click", () => ($("#seccion-formulario").hidden = true));
$("#buscador").addEventListener("submit", (e) => {
  e.preventDefault();
  pagina = 1;
  cargar();
});

cargar().catch((error) => mostrarMensaje(mensaje, "error", error.message));
