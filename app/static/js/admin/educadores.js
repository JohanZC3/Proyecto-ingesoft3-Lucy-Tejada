// Gestión de educadores (con credenciales y clave temporal, CAR-03).
import * as api from "../api.js";
import { $, confirmar, datosFormulario, html, llenarFormulario, mostrarMensaje, pintarPaginador, textoError } from "../ui.js";
import { mostrarClaveTemporal } from "./comun.js";

const mensaje = $("#mensaje");
const formulario = $("#formulario");
let pagina = 1;
let editandoId = null;
let filas = [];

function abrir(educador = null) {
  editandoId = educador?.id ?? null;
  formulario.reset();
  $("#titulo-formulario").textContent = educador ? "Editar educador" : "Registrar educador";
  $("#f-email").disabled = Boolean(educador);
  if (educador) llenarFormulario(formulario, educador);
  $("#seccion-formulario").hidden = false;
  $("#f-nombres").focus();
}

async function cargar() {
  const datos = await api.listarEducadores({ buscar: $("#buscar").value, activo: true, pagina });
  filas = datos.datos;
  $("#tabla").innerHTML = filas.length
    ? filas
        .map(
          (e) => html`<tr><td>${e.tipo_documento} ${e.numero_documento}</td><td>${e.apellidos}, ${e.nombres}</td>
          <td>${e.email}</td><td>${e.especialidad ?? "—"}</td>
          <td class="acciones">
            <button type="button" class="btn btn-sm btn-outline-primary" data-editar="${e.id}">Editar</button>
            <button type="button" class="btn btn-sm btn-outline-secondary" data-clave="${e.usuario_id}">Nueva clave</button>
            <button type="button" class="btn btn-sm btn-outline-danger" data-desactivar="${e.id}">Desactivar</button>
          </td></tr>`
        )
        .join("")
    : `<tr><td colspan="5">No hay educadores.</td></tr>`;
  pintarPaginador($("#paginador"), datos, (p) => {
    pagina = p;
    cargar();
  });
}

$("#tabla").addEventListener("click", async (evento) => {
  const b = evento.target.closest("button");
  if (!b) return;
  try {
    if (b.dataset.editar) abrir(filas.find((e) => e.id === Number(b.dataset.editar)));
    else if (b.dataset.clave && confirmar("¿Generar una nueva clave temporal?")) {
      const r = await api.restablecerClave(b.dataset.clave);
      mostrarClaveTemporal(mensaje, r.email, r.clave_temporal);
    } else if (b.dataset.desactivar && confirmar("¿Desactivar este educador?")) {
      await api.desactivarEducador(b.dataset.desactivar);
      mostrarMensaje(mensaje, "exito", "Educador desactivado.");
      await cargar();
    }
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  try {
    if (editandoId) {
      await api.actualizarEducador(editandoId, datosFormulario(formulario));
      mostrarMensaje(mensaje, "exito", "Educador actualizado.");
    } else {
      const creado = await api.crearEducador(datosFormulario(formulario));
      mostrarClaveTemporal(mensaje, creado.email, creado.clave_temporal, "Educador registrado.");
    }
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
