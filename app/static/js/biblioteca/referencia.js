// CAR-14: servicio de referencia.
import { listarReferencia, registrarReferencia } from "../api_biblioteca.js";
import { $, crudo, fechaTexto, html, mostrarMensaje, pintarPaginador, textoError } from "../ui.js";
import { crearSelectorLector } from "./selector_lector.js";

const mensaje = $("#mensaje");
const selector = crearSelectorLector($("#selector-lector"), { etiqueta: "Lector (opcional)", obligatorio: false });
let pagina = 1;

async function cargar() {
  const datos = await listarReferencia({ buscar: $("#buscar").value, pagina });
  $("#lista").innerHTML =
    datos.datos
      .map((c) => html`<li class="list-group-item"><strong>${c.tema}</strong>
        <span class="small text-body-secondary"> · ${fechaTexto(c.fecha)}</span>
        ${crudo(c.respuesta ? html`<div class="small">${c.respuesta}</div>` : "")}</li>`)
      .join("") || `<li class="list-group-item">Sin consultas registradas.</li>`;
  pintarPaginador($("#paginador"), datos, (p) => {
    pagina = p;
    cargar();
  });
}

$("#formulario").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  try {
    await registrarReferencia({
      tema: $("#r-tema").value.trim(),
      respuesta: $("#r-respuesta").value.trim() || null,
      bib_usuario_id: selector.id,
    });
    mostrarMensaje(mensaje, "exito", "Consulta registrada.");
    evento.target.reset();
    selector.limpiar();
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});
$("#buscador").addEventListener("submit", (e) => {
  e.preventDefault();
  pagina = 1;
  cargar();
});

cargar().catch((error) => mostrarMensaje(mensaje, "error", error.message));
