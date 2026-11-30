// Piezas comunes de las páginas de administración.
import { html } from "../ui.js";

/** RN-02: la clave temporal se muestra UNA sola vez; el servidor solo guarda su hash. */
export function mostrarClaveTemporal(contenedor, email, clave, titulo = "Credenciales generadas.") {
  contenedor.innerHTML = html`<div class="alert alert-warning" role="alert">
    <p class="mb-1"><strong>${titulo}</strong> Entregue estas credenciales al titular:</p>
    <p class="mb-1">Usuario: <code>${email}</code><br>Clave temporal: <code class="fs-5">${clave}</code></p>
    <p class="mb-0 small">Esta clave se muestra una sola vez. En su primer ingreso el sistema le pedirá cambiarla.</p>
  </div>`;
  contenedor.scrollIntoView({ block: "nearest" });
}
