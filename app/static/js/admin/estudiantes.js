// CAR-01 / CAR-03: registro y actualización de estudiantes; credenciales con clave temporal.
import * as api from "../api.js";
import {
  $, $$, confirmar, crudo, datosFormulario, html, llenarFormulario, mostrarMensaje, pintarPaginador, textoError,
} from "../ui.js";
import { mostrarClaveTemporal } from "./comun.js";

const mensaje = $("#mensaje");
const formulario = $("#formulario");
const seccion = $("#seccion-formulario");
let pagina = 1;
let editandoId = null;
let filas = [];

function abrirFormulario(estudiante = null) {
  editandoId = estudiante?.id ?? null;
  formulario.reset();
  $("#titulo-formulario").textContent = estudiante ? "Editar estudiante" : "Registrar estudiante";
  // En edición no se cambia el correo ni se repite el consentimiento.
  $("#f-email").disabled = Boolean(estudiante);
  $("#bloque-consentimiento").hidden = Boolean(estudiante);
  $("#f-consentimiento").disabled = Boolean(estudiante);
  if (estudiante) llenarFormulario(formulario, estudiante);
  seccion.hidden = false;
  $("#f-nombres").focus();
}

function cerrarFormulario() {
  seccion.hidden = true;
  editandoId = null;
}

async function cargar() {
  const activo = $("#filtro-activo").value;
  const datos = await api.listarEstudiantes({ buscar: $("#buscar").value, activo: activo || undefined, pagina });
  filas = datos.datos;
  $("#tabla").innerHTML = filas.length
    ? filas
        .map(
          (e) => html`<tr>
          <td>${e.tipo_documento} ${e.numero_documento}</td>
          <td>${e.apellidos}, ${e.nombres}</td>
          <td>${e.email}</td>
          <td>${[e.barrio, e.comuna, e.municipio].filter(Boolean).join(" · ")}</td>
          <td><span class="badge text-bg-${e.activo ? "success" : "secondary"}">${e.activo ? "Activo" : "Inactivo"}</span></td>
          <td class="acciones">
            <button type="button" class="btn btn-sm btn-outline-primary" data-editar="${e.id}">Editar</button>
            <button type="button" class="btn btn-sm btn-outline-secondary" data-clave="${e.usuario_id}">Nueva clave</button>
            ${crudo(e.activo ? html`<button type="button" class="btn btn-sm btn-outline-danger" data-desactivar="${e.id}">Desactivar</button>` : "")}
          </td></tr>`
        )
        .join("")
    : `<tr><td colspan="6">No hay estudiantes con estos filtros.</td></tr>`;
  pintarPaginador($("#paginador"), datos, (p) => {
    pagina = p;
    cargar();
  });
}

$("#tabla").addEventListener("click", async (evento) => {
  const boton = evento.target.closest("button");
  if (!boton) return;
  try {
    if (boton.dataset.editar) {
      abrirFormulario(filas.find((e) => e.id === Number(boton.dataset.editar)));
    } else if (boton.dataset.clave) {
      if (!confirmar("¿Generar una nueva clave temporal? La actual dejará de funcionar.")) return;
      const r = await api.restablecerClave(boton.dataset.clave);
      mostrarClaveTemporal(mensaje, r.email, r.clave_temporal);
    } else if (boton.dataset.desactivar) {
      if (!confirmar("¿Desactivar este estudiante? Ya no podrá ingresar; su historial se conserva.")) return;
      await api.desactivarEstudiante(boton.dataset.desactivar);
      mostrarMensaje(mensaje, "exito", "Estudiante desactivado.");
      await cargar();
    }
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const datos = datosFormulario(formulario);
  try {
    if (editandoId) {
      await api.actualizarEstudiante(editandoId, datos);
      mostrarMensaje(mensaje, "exito", "Datos del estudiante actualizados.");
    } else {
      const creado = await api.crearEstudiante(datos);
      mostrarClaveTemporal(mensaje, creado.email, creado.clave_temporal, "Estudiante registrado.");
    }
    cerrarFormulario();
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#nuevo").addEventListener("click", () => abrirFormulario());
$("#cancelar").addEventListener("click", cerrarFormulario);
$("#buscador").addEventListener("submit", (evento) => {
  evento.preventDefault();
  pagina = 1;
  cargar();
});

cargar().catch((error) => mostrarMensaje(mensaje, "error", error.message));
