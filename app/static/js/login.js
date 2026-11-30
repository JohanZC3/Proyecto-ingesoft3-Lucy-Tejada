import { iniciarSesion, intentarRenovarSesion } from "./api.js";
import { $, mostrarMensaje } from "./ui.js";

const formulario = $("#form-login");
const mensaje = $("#mensaje");

// Solo se permiten destinos internos (evita redirecciones abiertas).
function destino() {
  const siguiente = new URLSearchParams(window.location.search).get("siguiente") ?? "";
  return siguiente.startsWith("/") && !siguiente.startsWith("//") ? siguiente : "/panel";
}

// Si la sesión de acceso venció pero el refresh token sigue vigente, se entra sin pedir clave.
if (new URLSearchParams(window.location.search).has("siguiente")) {
  intentarRenovarSesion().then((ok) => {
    if (ok) window.location.replace(destino());
  });
}

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const boton = formulario.querySelector("button[type=submit]");
  boton.disabled = true;
  try {
    const { usuario } = await iniciarSesion($("#email").value.trim(), $("#clave").value);
    window.location.href = usuario.debe_cambiar_clave ? "/cambiar-clave" : destino();
  } catch (error) {
    mostrarMensaje(mensaje, "error", error.message);
    $("#clave").value = "";
    $("#clave").focus();
  } finally {
    boton.disabled = false;
  }
});
