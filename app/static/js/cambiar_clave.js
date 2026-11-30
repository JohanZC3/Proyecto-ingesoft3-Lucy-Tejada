import { cambiarClave } from "./api.js";
import { $, mostrarMensaje } from "./ui.js";

const formulario = $("#form-clave");
const mensaje = $("#mensaje");

// Validación básica en el navegador; la regla real (RN-03) la aplica el servidor.
const cumplePolitica = (c) => c.length >= 8 && /[A-Z]/.test(c) && /[a-z]/.test(c) && /\d/.test(c);

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const actual = $("#clave_actual").value;
  const nueva = $("#clave_nueva").value;
  if (nueva !== $("#clave_confirmacion").value) {
    mostrarMensaje(mensaje, "error", "La confirmación no coincide con la clave nueva.");
    return;
  }
  if (!cumplePolitica(nueva)) {
    mostrarMensaje(mensaje, "error", "La clave nueva no cumple la política indicada.");
    return;
  }
  try {
    await cambiarClave(actual, nueva);
    mostrarMensaje(mensaje, "exito", "Clave actualizada. Redirigiendo…");
    setTimeout(() => (window.location.href = "/panel"), 800);
  } catch (error) {
    mostrarMensaje(mensaje, "error", error.message);
  }
});
