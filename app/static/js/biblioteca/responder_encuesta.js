// CAR-19: formulario de encuesta. Público y anónimo; también lo usa el bibliotecario
// (modo asistido) importando `pintarFormulario` desde la página de encuestas.
import { formularioEncuesta, responderEncuesta } from "../api_biblioteca.js";
import { $, crudo, html, mostrarMensaje, textoError } from "../ui.js";

export function pintarFormulario(formulario, encuesta) {
  formulario.innerHTML =
    encuesta.preguntas
      .map((p, i) => {
        const obligatoria = p.tipo !== "texto_libre";
        const nombre = `p${p.id}`;
        let control;
        if (p.tipo === "escala_1_5") {
          control = [1, 2, 3, 4, 5]
            .map(
              (v) => html`<div class="form-check form-check-inline">
              <input class="form-check-input" type="radio" name="${nombre}" id="${nombre}-${v}" value="${v}" required>
              <label class="form-check-label" for="${nombre}-${v}">${v}</label></div>`
            )
            .join("");
          control += `<div class="small text-body-secondary">1 = muy insatisfecho · 5 = muy satisfecho</div>`;
        } else if (p.tipo === "opcion_unica") {
          control = p.opciones
            .map(
              (o, j) => html`<div class="form-check">
              <input class="form-check-input" type="radio" name="${nombre}" id="${nombre}-${j}" value="${o}" required>
              <label class="form-check-label" for="${nombre}-${j}">${o}</label></div>`
            )
            .join("");
        } else {
          control = html`<label class="visually-hidden" for="${nombre}">${p.texto}</label>
            <textarea class="form-control" id="${nombre}" name="${nombre}" rows="3" maxlength="1000"></textarea>`;
        }
        return html`<fieldset class="card card-body mb-3">
          <legend class="h6 fw-semibold">${i + 1}. ${p.texto}${obligatoria ? " *" : ""}</legend>${crudo(control)}</fieldset>`;
      })
      .join("") + `<button type="submit" class="btn btn-primary">Enviar respuestas</button>`;
}

export function leerRespuestas(formulario, encuesta) {
  return encuesta.preguntas.map((p) => {
    const nombre = `p${p.id}`;
    const valor =
      p.tipo === "texto_libre"
        ? formulario.elements[nombre].value
        : (formulario.querySelector(`input[name="${nombre}"]:checked`)?.value ?? "");
    return { pregunta_id: p.id, valor };
  });
}

async function iniciar() {
  const contenedor = $("#pagina-encuesta");
  if (!contenedor) return; // importado desde otra página
  const id = contenedor.dataset.encuestaId;
  const mensaje = $("#mensaje");
  const formulario = $("#form-encuesta");
  let encuesta;
  try {
    encuesta = await formularioEncuesta(id);
  } catch {
    mostrarMensaje(mensaje, "aviso", "Esta encuesta no está disponible en este momento.");
    return;
  }
  $("#titulo-encuesta").textContent = encuesta.titulo;
  $("#descripcion-encuesta").textContent = encuesta.descripcion ?? "";
  pintarFormulario(formulario, encuesta);
  formulario.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    try {
      const r = await responderEncuesta(id, { respuestas: leerRespuestas(formulario, encuesta) });
      formulario.hidden = true;
      mostrarMensaje(mensaje, "exito", r.mensaje);
    } catch (error) {
      mostrarMensaje(mensaje, "error", textoError(error));
    }
  });
}

iniciar();
