// CAR-04: progreso académico (asistencia y evaluaciones cualitativas).
import { miProgreso } from "../api.js";
import { $, crudo, fechaTexto, html, mostrarMensaje, NIVELES } from "../ui.js";

const ESTADOS = { activa: "Activa", retirada: "Retirada", finalizada: "Finalizada" };

function tarjeta(p) {
  const a = p.asistencia;
  const evaluaciones = p.evaluaciones.length
    ? html`<ul class="list-group list-group-flush">${crudo(
        p.evaluaciones
          .map(
            (e) => html`<li class="list-group-item">
            <div class="d-flex justify-content-between flex-wrap gap-2">
              <strong>${e.corte}</strong>
              <span class="badge text-bg-primary">${NIVELES[e.nivel_desempeno]}</span>
            </div>
            <p class="mb-0 small">${e.comentario ?? ""}</p>
            <span class="small text-body-secondary">${fechaTexto(e.fecha)}</span></li>`
          )
          .join("")
      )}</ul>`
    : `<p class="card-body mb-0 text-body-secondary">Aún no hay evaluaciones registradas.</p>`;
  return html`<article class="card mb-3">
    <div class="card-header d-flex justify-content-between flex-wrap gap-2">
      <h2 class="h6 mb-0">${p.programa} — ${p.grupo} <span class="text-body-secondary">(${p.periodo})</span></h2>
      <span class="badge text-bg-${p.estado === "activa" ? "success" : "secondary"}">${ESTADOS[p.estado]}</span>
    </div>
    <div class="card-body">
      <p class="mb-1">Docente: ${p.educador ?? "Por asignar"}</p>
      <p class="mb-1"><strong>Asistencia: ${a.porcentaje_asistencia}%</strong>
        (${a.presente} presente, ${a.ausente} ausente, ${a.excusa} con excusa, de ${a.sesiones} sesiones)</p>
      <progress class="w-100" max="100" value="${a.porcentaje_asistencia}"
        aria-label="Porcentaje de asistencia: ${a.porcentaje_asistencia}%">${a.porcentaje_asistencia}%</progress>
    </div>
    <h3 class="h6 px-3">Evaluaciones</h3>
    ${crudo(evaluaciones)}
  </article>`;
}

async function iniciar() {
  const progreso = await miProgreso();
  $("#progreso").innerHTML = progreso.length
    ? progreso.map(tarjeta).join("")
    : `<p>No tiene matrículas registradas.</p>`;
}

iniciar().catch((error) => mostrarMensaje($("#mensaje"), "error", error.message));
