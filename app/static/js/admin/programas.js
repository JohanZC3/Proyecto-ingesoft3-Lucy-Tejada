// Programas y períodos (insumo de CAR-02).
import * as api from "../api.js";
import { $, AREAS, confirmar, crudo, datosFormulario, fechaTexto, html, llenarFormulario, mostrarMensaje, textoError } from "../ui.js";

const mensaje = $("#mensaje");
const formPrograma = $("#form-programa");
const formPeriodo = $("#form-periodo");
let programas = [];
let periodos = [];

const insignia = (activo) =>
  html`<span class="badge text-bg-${activo ? "success" : "secondary"}">${activo ? "Activo" : "Inactivo"}</span>`;

async function cargarProgramas() {
  programas = (await api.listarProgramas({ limite: 100 })).datos;
  $("#tabla-programas").innerHTML = programas
    .map(
      (p) => html`<tr><td>${p.nombre}</td><td>${AREAS[p.area]}</td><td>${crudo(insignia(p.activo))}</td>
        <td class="acciones"><button type="button" class="btn btn-sm btn-outline-primary" data-editar="${p.id}">Editar</button>
        <button type="button" class="btn btn-sm btn-outline-${p.activo ? "danger" : "success"}" data-activo="${p.id}">
          ${p.activo ? "Desactivar" : "Activar"}</button></td></tr>`
    )
    .join("");
}

async function cargarPeriodos() {
  periodos = (await api.listarPeriodos({ limite: 100 })).datos;
  $("#tabla-periodos").innerHTML = periodos
    .map(
      (p) => html`<tr><td>${p.nombre}</td><td>${fechaTexto(p.fecha_inicio)} – ${fechaTexto(p.fecha_fin)}</td>
        <td>${crudo(insignia(p.activo))}</td>
        <td class="acciones"><button type="button" class="btn btn-sm btn-outline-primary" data-editar="${p.id}">Editar</button></td></tr>`
    )
    .join("");
}

$("#tabla-programas").addEventListener("click", async (evento) => {
  const b = evento.target.closest("button");
  if (!b) return;
  if (b.dataset.editar) {
    const p = programas.find((x) => x.id === Number(b.dataset.editar));
    llenarFormulario(formPrograma, p);
    $("#p-guardar").textContent = "Guardar cambios";
    $("#p-nombre").focus();
    return;
  }
  const p = programas.find((x) => x.id === Number(b.dataset.activo));
  try {
    if (p.activo) {
      if (!confirmar("¿Desactivar el programa? Dejará de ofrecerse.")) return;
      await api.desactivarPrograma(p.id);
    } else {
      await api.actualizarPrograma(p.id, { activo: true });
    }
    await cargarProgramas();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#tabla-periodos").addEventListener("click", (evento) => {
  const b = evento.target.closest("button[data-editar]");
  if (!b) return;
  llenarFormulario(formPeriodo, periodos.find((x) => x.id === Number(b.dataset.editar)));
  $("#pe-guardar").textContent = "Guardar cambios";
  $("#pe-nombre").focus();
});

function alLimpiar(formulario, boton, texto) {
  formulario.addEventListener("reset", () => {
    formulario.elements.id.value = "";
    $(boton).textContent = texto;
  });
}
alLimpiar(formPrograma, "#p-guardar", "Crear programa");
alLimpiar(formPeriodo, "#pe-guardar", "Crear período");

formPrograma.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const { id, ...datos } = datosFormulario(formPrograma);
  try {
    if (id) await api.actualizarPrograma(id, datos);
    else await api.crearPrograma(datos);
    mostrarMensaje(mensaje, "exito", "Programa guardado.");
    formPrograma.reset();
    await cargarProgramas();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

formPeriodo.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const { id, ...datos } = datosFormulario(formPeriodo);
  try {
    if (id) await api.actualizarPeriodo(id, datos);
    else await api.crearPeriodo(datos);
    mostrarMensaje(mensaje, "exito", "Período guardado.");
    formPeriodo.reset();
    await cargarPeriodos();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

Promise.all([cargarProgramas(), cargarPeriodos()]).catch((e) => mostrarMensaje(mensaje, "error", e.message));
