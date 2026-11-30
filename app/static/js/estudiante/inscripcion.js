// CAR-02: inscripción en línea con validación de cupos (la valida el servidor, RN-04/RN-05).
import { inscribir, listarGrupos, listarProgramas, misMatriculas, retirarMatricula } from "../api.js";
import { $, $$, AREAS, crudo, html, horariosTexto, mostrarMensaje, pintarPaginador } from "../ui.js";

const mensaje = $("#mensaje");
let pagina = 1;
let inscritos = new Set();

const ESTADOS = { activa: "Activa", retirada: "Retirada", finalizada: "Finalizada" };

async function cargarMias() {
  const matriculas = await misMatriculas();
  inscritos = new Set(matriculas.filter((m) => m.estado === "activa").map((m) => m.grupo_id));
  const contenedor = $("#mis-matriculas");
  if (!matriculas.length) {
    contenedor.innerHTML = `<p class="text-body-secondary">Aún no tiene matrículas.</p>`;
    return;
  }
  contenedor.innerHTML = html`<div class="table-responsive"><table class="table table-sm align-middle">
    <caption class="visually-hidden">Mis matrículas</caption>
    <thead><tr><th scope="col">Programa / grupo</th><th scope="col">Período</th><th scope="col">Docente</th>
      <th scope="col">Salón</th><th scope="col">Horario</th><th scope="col">Estado</th><th scope="col"><span class="visually-hidden">Acciones</span></th></tr></thead>
    <tbody>${crudo(
      matriculas
        .map(
          (m) => html`<tr>
          <td>${m.grupo.programa}<br><span class="small text-body-secondary">${m.grupo.nombre}</span></td>
          <td>${m.grupo.periodo}</td><td>${m.grupo.educador ?? "Por asignar"}</td>
          <td>${m.grupo.salon ?? "—"}</td><td>${horariosTexto(m.grupo.horarios)}</td>
          <td><span class="badge text-bg-${m.estado === "activa" ? "success" : "secondary"}">${ESTADOS[m.estado]}</span></td>
          <td>${crudo(
            m.estado === "activa"
              ? html`<button type="button" class="btn btn-outline-danger btn-sm" data-retirar="${m.id}"
                  aria-label="Retirarme de ${m.grupo.nombre}">Retirarme</button>`
              : ""
          )}</td></tr>`
        )
        .join("")
    )}</tbody></table></div>`;
  $$("button[data-retirar]", contenedor).forEach((b) => b.addEventListener("click", () => retirar(b.dataset.retirar)));
}

async function retirar(matriculaId) {
  const motivo = window.prompt("Indique el motivo del retiro:");
  if (!motivo || !motivo.trim()) return;
  try {
    await retirarMatricula(matriculaId, motivo.trim());
    mostrarMensaje(mensaje, "exito", "Se registró su retiro del grupo.");
    await Promise.all([cargarMias(), cargarOferta()]);
  } catch (error) {
    mostrarMensaje(mensaje, "error", error.message);
  }
}

async function cargarOferta() {
  const datos = await listarGrupos({
    estado: "abierto",
    solo_periodos_activos: true,
    programa_id: $("#filtro-programa").value,
    pagina,
    limite: 12,
  });
  const contenedor = $("#oferta");
  if (!datos.datos.length) {
    contenedor.innerHTML = `<p class="text-body-secondary">No hay grupos abiertos con estos filtros.</p>`;
  } else {
    contenedor.innerHTML = datos.datos
      .map((g) => {
        const yaInscrito = inscritos.has(g.id);
        const lleno = g.cupos_disponibles === 0;
        return html`<div class="col-12 col-md-6 col-lg-4"><article class="card h-100">
          <div class="card-body">
            <p class="small text-body-secondary mb-1">${AREAS[g.area]} · ${g.periodo}</p>
            <h3 class="h6 card-title">${g.programa} — ${g.nombre}</h3>
            <ul class="list-unstyled small mb-2">
              <li><strong>Docente:</strong> ${g.educador ?? "Por asignar"}</li>
              <li><strong>Salón:</strong> ${g.salon ?? "—"}</li>
              <li><strong>Horario:</strong> ${horariosTexto(g.horarios)}</li>
              <li><strong>Cupos disponibles:</strong> ${g.cupos_disponibles} de ${g.cupo_maximo}</li>
            </ul>
          </div>
          <div class="card-footer bg-transparent">
            <button type="button" class="btn btn-primary btn-sm" data-inscribir="${g.id}"
              ${crudo(yaInscrito || lleno ? "disabled" : "")}>
              ${yaInscrito ? "Ya inscrito" : lleno ? "Sin cupos" : "Inscribirme"}</button>
          </div></article></div>`;
      })
      .join("");
  }
  $$("button[data-inscribir]", contenedor).forEach((b) =>
    b.addEventListener("click", () => inscribirse(Number(b.dataset.inscribir), b))
  );
  pintarPaginador($("#paginador"), datos, (p) => {
    pagina = p;
    cargarOferta();
  });
}

async function inscribirse(grupoId, boton) {
  boton.disabled = true;
  try {
    await inscribir(grupoId);
    mostrarMensaje(mensaje, "exito", "¡Inscripción realizada! Ya puede ver el grupo en su horario.");
    await cargarMias();
    await cargarOferta();
  } catch (error) {
    // Mensajes del servidor: sin cupo, cruce de horario, grupo cerrado, duplicado...
    mostrarMensaje(mensaje, "error", error.message);
    boton.disabled = false;
  }
}

async function iniciar() {
  const programas = await listarProgramas({ activo: true, limite: 100 });
  $("#filtro-programa").insertAdjacentHTML(
    "beforeend",
    programas.datos.map((p) => html`<option value="${p.id}">${p.nombre}</option>`).join("")
  );
  $("#filtro-programa").addEventListener("change", () => {
    pagina = 1;
    cargarOferta();
  });
  await cargarMias();
  await cargarOferta();
}

iniciar().catch((error) => mostrarMensaje(mensaje, "error", error.message));
