import { consultarSalud } from "./api.js";

const mensaje = document.getElementById("estado-mensaje");
const campos = {
  estado: document.getElementById("estado-estado"),
  base_datos: document.getElementById("estado-bd"),
  version: document.getElementById("estado-version"),
  entorno: document.getElementById("estado-entorno"),
};

async function actualizar() {
  mensaje.className = "alert alert-secondary";
  mensaje.textContent = "Consultando…";
  try {
    const salud = await consultarSalud();
    for (const [clave, celda] of Object.entries(campos)) {
      celda.textContent = salud[clave];
    }
    const ok = salud.estado === "ok";
    mensaje.className = ok ? "alert alert-success" : "alert alert-warning";
    mensaje.textContent = ok ? "La plataforma funciona correctamente." : "La plataforma responde con fallas.";
  } catch (error) {
    mensaje.className = "alert alert-danger";
    mensaje.textContent = `No fue posible consultar el estado: ${error.message}`;
  }
}

document.getElementById("estado-recargar").addEventListener("click", actualizar);
actualizar();
