// CAR-04: horario semanal con docente, grupo y salón.
import { miHorario } from "../api.js";
import { $, DIAS, crudo, hora, html, mostrarMensaje } from "../ui.js";

async function iniciar() {
  const franjas = await miHorario();
  const contenedor = $("#horario");
  if (!franjas.length) {
    contenedor.innerHTML = `<p>No tiene clases programadas. <a href="/estudiante/inscripcion">Inscríbase en un programa</a>.</p>`;
    return;
  }
  const porDia = new Map();
  for (const f of franjas) {
    if (!porDia.has(f.dia_semana)) porDia.set(f.dia_semana, []);
    porDia.get(f.dia_semana).push(f);
  }
  contenedor.innerHTML = html`<div class="row g-3">${crudo(
    [...porDia.entries()]
      .map(
        ([dia, lista]) => html`<section class="col-12 col-md-6 col-lg-4" aria-label="${DIAS[dia]}">
        <div class="card h-100"><div class="card-header fw-semibold">${DIAS[dia]}</div>
        <ul class="list-group list-group-flush">${crudo(
          lista
            .map(
              (f) => html`<li class="list-group-item">
              <div class="fw-semibold">${hora(f.hora_inicio)} – ${hora(f.hora_fin)}</div>
              <div>${f.programa} · ${f.grupo}</div>
              <div class="small text-body-secondary">Salón: ${f.salon ?? "—"} · Docente: ${f.educador ?? "Por asignar"}</div>
            </li>`
            )
            .join("")
        )}</ul></div></section>`
      )
      .join("")
  )}</div>`;
}

iniciar().catch((error) => mostrarMensaje($("#mensaje"), "error", error.message));
