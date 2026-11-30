// CAR-05: grupos asignados al educador.
import { misGrupos } from "../api.js";
import { $, html, horariosTexto, mostrarMensaje } from "../ui.js";

async function iniciar() {
  const grupos = await misGrupos();
  $("#grupos").innerHTML = grupos.length
    ? grupos
        .map(
          (g) => html`<div class="col-12 col-md-6 col-lg-4"><article class="card h-100">
          <div class="card-body">
            <p class="small text-body-secondary mb-1">${g.periodo}${g.periodo_activo ? "" : " (cerrado)"}</p>
            <h2 class="h6">${g.programa} — ${g.nombre}</h2>
            <ul class="list-unstyled small mb-0">
              <li>Salón: ${g.salon ?? "—"}</li>
              <li>Horario: ${horariosTexto(g.horarios)}</li>
              <li>Estudiantes inscritos: ${g.inscritos} / ${g.cupo_maximo}</li>
            </ul>
          </div>
          <div class="card-footer bg-transparent">
            <a class="btn btn-primary btn-sm" href="/educador/grupos/${g.id}">Asistencia y evaluaciones</a>
          </div></article></div>`
        )
        .join("")
    : `<p>No tiene grupos asignados.</p>`;
}

iniciar().catch((error) => mostrarMensaje($("#mensaje"), "error", error.message));
