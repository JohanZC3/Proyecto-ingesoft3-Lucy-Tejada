// CAR-19: constructor de encuestas, aplicación (enlace público o asistida) y tabulación (RN-17).
import * as bib from "../api_biblioteca.js";
import { $, $$, crudo, html, mostrarMensaje, textoError } from "../ui.js";
import { leerRespuestas, pintarFormulario } from "./responder_encuesta.js";
import { crearSelectorLector } from "./selector_lector.js";

const mensaje = $("#mensaje");
const TIPOS = { escala_1_5: "Escala de 1 a 5", opcion_unica: "Opción única", texto_libre: "Texto libre" };
let encuestas = [];
let aplicando = null;
const selectorEncuestado = crearSelectorLector($("#selector-encuestado"), {
  etiqueta: "Lector que responde (opcional)",
  obligatorio: false,
});

// ---------------------------------------------------------------- constructor

let contadorPreguntas = 0;
function agregarPregunta() {
  const n = ++contadorPreguntas;
  const item = document.createElement("li");
  item.className = "card card-body mb-2 pregunta";
  item.innerHTML = html`<div class="row g-2">
    <div class="col-12 col-md-6"><label class="form-label small" for="pq-texto-${n}">Pregunta *</label>
      <input class="form-control form-control-sm" id="pq-texto-${n}" name="texto" required></div>
    <div class="col-8 col-md-4"><label class="form-label small" for="pq-tipo-${n}">Tipo</label>
      <select class="form-select form-select-sm" id="pq-tipo-${n}" name="tipo">${crudo(
        Object.entries(TIPOS).map(([v, t]) => html`<option value="${v}">${t}</option>`).join("")
      )}</select></div>
    <div class="col-4 col-md-2 d-flex align-items-end"><button type="button" class="btn btn-sm btn-outline-danger w-100" data-quitar>Quitar</button></div>
    <div class="col-12" data-opciones hidden><label class="form-label small" for="pq-opciones-${n}">Opciones (una por línea) *</label>
      <textarea class="form-control form-control-sm" id="pq-opciones-${n}" name="opciones" rows="3"></textarea></div>
  </div>`;
  item.querySelector("[name=tipo]").addEventListener("change", (e) => {
    item.querySelector("[data-opciones]").hidden = e.target.value !== "opcion_unica";
  });
  item.querySelector("[data-quitar]").addEventListener("click", () => item.remove());
  $("#preguntas").append(item);
}

$("#agregar-pregunta").addEventListener("click", agregarPregunta);
$("#nueva").addEventListener("click", () => {
  $("#constructor").reset();
  $("#preguntas").innerHTML = "";
  agregarPregunta();
  $("#seccion-constructor").hidden = false;
  $("#e-titulo").focus();
});
$("#cancelar").addEventListener("click", () => ($("#seccion-constructor").hidden = true));

$("#constructor").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const preguntas = $$("#preguntas .pregunta").map((item) => {
    const tipo = item.querySelector("[name=tipo]").value;
    const opciones = item.querySelector("[name=opciones]").value.split("\n").map((o) => o.trim()).filter(Boolean);
    return { texto: item.querySelector("[name=texto]").value.trim(), tipo, opciones: tipo === "opcion_unica" ? opciones : null };
  });
  try {
    await bib.crearEncuesta({
      titulo: $("#e-titulo").value.trim(),
      descripcion: $("#e-descripcion").value.trim() || null,
      preguntas,
    });
    mostrarMensaje(mensaje, "exito", "Encuesta creada.");
    $("#seccion-constructor").hidden = true;
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

// ---------------------------------------------------------------- listado

async function cargar() {
  encuestas = (await bib.listarEncuestas({ limite: 50 })).datos;
  $("#tabla").innerHTML =
    encuestas
      .map((e) => {
        const enlace = `${window.location.origin}/biblioteca/encuestas/${e.id}/responder`;
        return html`<tr><td>${e.titulo}</td><td>${e.total_respuestas}</td>
          <td>${e.activa ? "Abierta" : "Cerrada"}</td>
          <td>${crudo(e.activa ? html`<a href="${enlace}" target="_blank" rel="noopener">Abrir enlace</a>` : "—")}</td>
          <td class="acciones">
            <button type="button" class="btn btn-sm btn-outline-primary" data-resultados="${e.id}">Resultados</button>
            ${crudo(e.activa ? html`<button type="button" class="btn btn-sm btn-outline-secondary" data-aplicar="${e.id}">Aplicar</button>` : "")}
            <button type="button" class="btn btn-sm btn-outline-${e.activa ? "danger" : "success"}" data-estado="${e.id}">${e.activa ? "Cerrar" : "Abrir"}</button>
          </td></tr>`;
      })
      .join("") || `<tr><td colspan="5">Aún no hay encuestas.</td></tr>`;
}

async function verResultados(id) {
  const r = await bib.resultadosEncuesta(id);
  $("#titulo-resultados").textContent = `Resultados: ${r.titulo} (${r.total_respuestas} respuestas)`;
  $("#resultados").innerHTML = r.preguntas
    .map((p) => {
      let cuerpo;
      if (p.frecuencias) {
        const total = p.respuestas || 1;
        cuerpo = html`<table class="table table-sm mb-0"><caption class="visually-hidden">Frecuencias</caption>
          <thead><tr><th scope="col">Respuesta</th><th scope="col" class="text-end">Cantidad</th><th scope="col" class="text-end">%</th></tr></thead>
          <tbody>${crudo(
            Object.entries(p.frecuencias)
              .map(([valor, n]) => html`<tr><td>${valor}</td><td class="text-end">${n}</td><td class="text-end">${Math.round((n * 100) / total)} %</td></tr>`)
              .join("")
          )}</tbody></table>`;
      } else {
        cuerpo = html`<ul class="small mb-0">${crudo(p.textos.map((t) => html`<li>${t}</li>`).join("") || "<li>Sin comentarios.</li>")}</ul>`;
      }
      return html`<div class="col-12 col-md-6"><div class="card h-100"><div class="card-body">
        <h3 class="h6">${p.texto}</h3>
        <p class="small text-body-secondary mb-2">${TIPOS[p.tipo]} · ${p.respuestas} respuestas${p.promedio !== null && p.promedio !== undefined ? ` · promedio ${p.promedio}` : ""}</p>
        ${crudo(cuerpo)}</div></div></div>`;
    })
    .join("");
  $("#seccion-resultados").hidden = false;
  $("#seccion-resultados").scrollIntoView({ block: "start" });
}

async function aplicar(id) {
  aplicando = await bib.formularioEncuesta(id);
  $("#titulo-aplicar").textContent = `Aplicar: ${aplicando.titulo}`;
  selectorEncuestado.limpiar();
  pintarFormulario($("#form-aplicar"), aplicando);
  $("#dialogo-aplicar").showModal();
}

$("#form-aplicar").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  try {
    await bib.responderEncuesta(aplicando.id, {
      respuestas: leerRespuestas(evento.target, aplicando),
      bib_usuario_id: selectorEncuestado.id,
    });
    $("#dialogo-aplicar").close();
    mostrarMensaje(mensaje, "exito", "Respuesta registrada.");
    await cargar();
  } catch (error) {
    $("#dialogo-aplicar").close();
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#tabla").addEventListener("click", async (evento) => {
  const b = evento.target.closest("button");
  if (!b) return;
  try {
    if (b.dataset.resultados) await verResultados(b.dataset.resultados);
    if (b.dataset.aplicar) await aplicar(b.dataset.aplicar);
    if (b.dataset.estado) {
      const e = encuestas.find((x) => x.id === Number(b.dataset.estado));
      await bib.estadoEncuesta(e.id, !e.activa);
      await cargar();
    }
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

cargar().catch((error) => mostrarMensaje(mensaje, "error", error.message));
