// Cuentas de usuario [CAR-03, CAR-09].
import * as api from "../api.js";
import { $, confirmar, datosFormulario, fechaTexto, html, mostrarMensaje, pintarPaginador, textoError } from "../ui.js";
import { mostrarClaveTemporal } from "./comun.js";

const mensaje = $("#mensaje");
let pagina = 1;

function estado(u) {
  if (!u.activo) return "Inactiva";
  return u.debe_cambiar_clave ? "Clave temporal pendiente" : "Activa";
}

async function cargar() {
  const datos = await api.listarUsuarios({ rol: $("#filtro-rol").value, pagina });
  $("#tabla").innerHTML = datos.datos
    .map(
      (u) => html`<tr><td>${u.email}</td><td>${u.rol}</td><td>${estado(u)}</td>
      <td>${u.ultimo_login ? fechaTexto(u.ultimo_login) : "Nunca"}</td>
      <td><button type="button" class="btn btn-sm btn-outline-secondary" data-clave="${u.id}">Nueva clave temporal</button></td></tr>`
    )
    .join("");
  pintarPaginador($("#paginador"), datos, (p) => {
    pagina = p;
    cargar();
  });
}

$("#tabla").addEventListener("click", async (evento) => {
  const b = evento.target.closest("button[data-clave]");
  if (!b || !confirmar("¿Generar una nueva clave temporal? La actual dejará de funcionar.")) return;
  try {
    const r = await api.restablecerClave(b.dataset.clave);
    mostrarClaveTemporal(mensaje, r.email, r.clave_temporal);
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#form-usuario").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  try {
    const r = await api.crearUsuario(datosFormulario(evento.target));
    mostrarClaveTemporal(mensaje, r.email, r.clave_temporal, "Cuenta creada.");
    evento.target.reset();
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#filtro-rol").addEventListener("change", () => {
  pagina = 1;
  cargar();
});

cargar().catch((error) => mostrarMensaje(mensaje, "error", error.message));
