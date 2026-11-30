// CAR-01 (RN-01): el estudiante consulta sus datos y edita solo los de contacto.
import { actualizarMisDatos, misDatos } from "../api.js";
import { $, crudo, datosFormulario, fechaTexto, html, llenarFormulario, mostrarMensaje, textoError } from "../ui.js";

const mensaje = $("#mensaje");
const formulario = $("#form-contacto");

function pintar(e) {
  const filas = [
    ["Nombre", `${e.nombres} ${e.apellidos}`],
    ["Documento", `${e.tipo_documento} ${e.numero_documento}`],
    ["Fecha de nacimiento", fechaTexto(e.fecha_nacimiento)],
    ["Correo", e.email],
    ["Teléfono", e.telefono],
    ["Dirección", e.direccion],
    ["Barrio / comuna", [e.barrio, e.comuna].filter(Boolean).join(" / ")],
    ["Municipio", e.municipio],
    ["Acudiente", [e.nombre_acudiente, e.telefono_acudiente].filter(Boolean).join(" · ")],
  ];
  $("#datos").innerHTML = filas
    .map(([t, v]) => html`<dt class="col-sm-5">${t}</dt><dd class="col-sm-7">${crudo(v ? html`${v}` : "—")}</dd>`)
    .join("");
  llenarFormulario(formulario, e);
}

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  try {
    pintar(await actualizarMisDatos(datosFormulario(formulario)));
    mostrarMensaje(mensaje, "exito", "Datos de contacto actualizados.");
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

misDatos().then(pintar).catch((error) => mostrarMensaje(mensaje, "error", error.message));
