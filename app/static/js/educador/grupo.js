// CAR-05 (asistencia) y CAR-06 (evaluación cualitativa) de un grupo del educador.
import * as api from "../api.js";
import { $, $$, crudo, ESTADOS_ASISTENCIA, fechaTexto, html, horariosTexto, mostrarMensaje, NIVELES, textoError } from "../ui.js";

const grupoId = Number($("#pagina-grupo").dataset.grupoId);
const mensaje = $("#mensaje");
let inscritos = [];
let historial = [];
let sesionActual = null;

const hoyISO = () => new Date().toLocaleDateString("en-CA"); // AAAA-MM-DD local

// ---------------------------------------------------------------- asistencia

function pintarLista(sesion) {
  sesionActual = sesion;
  const previos = new Map(sesion.registros.map((r) => [r.matricula_id, r.estado]));
  $("#titulo-lista").textContent = `Clase del ${fechaTexto(sesion.fecha)}${sesion.tema ? " — " + sesion.tema : ""}`;
  $("#lista-asistencia").innerHTML = inscritos
    .map((e) => {
      const actual = previos.get(e.matricula_id) ?? "presente";
      const opciones = Object.entries(ESTADOS_ASISTENCIA)
        .map(
          ([valor, texto]) => html`<div class="form-check form-check-inline">
          <input class="form-check-input" type="radio" name="m${e.matricula_id}" id="m${e.matricula_id}-${valor}"
            value="${valor}" ${crudo(valor === actual ? "checked" : "")}>
          <label class="form-check-label" for="m${e.matricula_id}-${valor}">${texto}</label></div>`
        )
        .join("");
      return html`<tr><th scope="row" class="fw-normal">${e.apellidos}, ${e.nombres}</th>
        <td><fieldset><legend class="visually-hidden">Asistencia de ${e.nombres} ${e.apellidos}</legend>${crudo(opciones)}</fieldset></td></tr>`;
    })
    .join("");
  $("#form-asistencia").hidden = false;
}

$("#form-sesion").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const fecha = $("#fecha-sesion").value;
  const existente = historial.find((s) => s.fecha === fecha);
  if (existente) {
    pintarLista(existente); // ya existe: se corrige (CAR-05 "puede corregir")
    mostrarMensaje(mensaje, "info", "Esa clase ya tenía asistencia registrada; puede corregirla.");
    return;
  }
  try {
    const sesion = await api.crearSesionClase(grupoId, { fecha, tema: $("#tema-sesion").value || null });
    pintarLista({ ...sesion, registros: [] });
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#todos-presentes").addEventListener("click", () =>
  $$("#lista-asistencia input[value=presente]").forEach((r) => (r.checked = true))
);

$("#form-asistencia").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const registros = inscritos.map((e) => ({
    matricula_id: e.matricula_id,
    estado: $(`input[name=m${e.matricula_id}]:checked`).value,
  }));
  try {
    await api.registrarAsistencias(sesionActual.id, registros);
    mostrarMensaje(mensaje, "exito", "Asistencia guardada.");
    $("#form-asistencia").hidden = true;
    await cargarHistorial();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

async function cargarHistorial() {
  [historial, inscritos] = await Promise.all([
    api.historialAsistencia(grupoId),
    api.estudiantesDelGrupo(grupoId),
  ]);
  $("#resumen-estudiantes").innerHTML = html`<h2 class="h6">Asistencia acumulada por estudiante</h2>
    <div class="table-responsive"><table class="table table-sm">
    <caption class="visually-hidden">Porcentaje de asistencia por estudiante</caption>
    <thead><tr><th scope="col">Estudiante</th><th scope="col">Sesiones</th><th scope="col">Presente</th>
      <th scope="col">Ausente</th><th scope="col">Excusa</th><th scope="col">% asistencia</th></tr></thead>
    <tbody>${crudo(
      inscritos
        .map(
          (e) => html`<tr><td>${e.apellidos}, ${e.nombres}</td><td>${e.asistencia.sesiones}</td>
          <td>${e.asistencia.presente}</td><td>${e.asistencia.ausente}</td><td>${e.asistencia.excusa}</td>
          <td>${e.asistencia.porcentaje_asistencia}%</td></tr>`
        )
        .join("")
    )}</tbody></table></div>`;
  $("#historial").innerHTML = historial.length
    ? html`<h2 class="h6">Clases registradas</h2><ul class="list-group">${crudo(
        historial
          .map((s) => {
            const n = (estado) => s.registros.filter((r) => r.estado === estado).length;
            return html`<li class="list-group-item d-flex justify-content-between align-items-center flex-wrap gap-2">
            <span><strong>${fechaTexto(s.fecha)}</strong> ${s.tema ? "— " + s.tema : ""}<br>
              <span class="small">${n("presente")} presentes · ${n("ausente")} ausentes · ${n("excusa")} con excusa</span></span>
            <button type="button" class="btn btn-sm btn-outline-primary" data-corregir="${s.id}">Corregir</button></li>`;
          })
          .join("")
      )}</ul>`
    : `<p class="text-body-secondary">Todavía no hay clases registradas.</p>`;
  $$("button[data-corregir]").forEach((b) =>
    b.addEventListener("click", () => {
      pintarLista(historial.find((s) => s.id === Number(b.dataset.corregir)));
      bootstrap.Tab.getOrCreateInstance($("#tab-asistencia")).show();
    })
  );
}

// ---------------------------------------------------------------- evaluaciones

async function cargarEvaluaciones() {
  const corte = $("#corte").value.trim();
  const existentes = await Promise.all(inscritos.map((e) => api.listarEvaluaciones(e.matricula_id)));
  $("#evaluaciones").innerHTML = inscritos
    .map((e, i) => {
      const previa = existentes[i].find((ev) => ev.corte === corte);
      const opciones = Object.entries(NIVELES)
        .map(([v, t]) => html`<option value="${v}" ${crudo(previa?.nivel_desempeno === v ? "selected" : "")}>${t}</option>`)
        .join("");
      return html`<form class="card card-body mb-2 form-evaluacion" data-matricula="${e.matricula_id}" data-existe="${previa ? "1" : ""}">
        <div class="row g-2 align-items-end">
          <div class="col-12 col-md-3"><strong>${e.apellidos}, ${e.nombres}</strong>
            ${crudo(previa ? `<span class="badge text-bg-success ms-1">Registrada</span>` : "")}</div>
          <div class="col-12 col-md-3">
            <label class="form-label small" for="nivel-${e.matricula_id}">Nivel de desempeño</label>
            <select class="form-select form-select-sm" id="nivel-${e.matricula_id}" name="nivel_desempeno" required>
              <option value="">Seleccione…</option>${crudo(opciones)}</select>
          </div>
          <div class="col-12 col-md-4">
            <label class="form-label small" for="comentario-${e.matricula_id}">Comentario</label>
            <textarea class="form-control form-control-sm" id="comentario-${e.matricula_id}" name="comentario"
              rows="1" maxlength="2000">${previa?.comentario ?? ""}</textarea>
          </div>
          <div class="col-12 col-md-2"><button type="submit" class="btn btn-sm btn-primary w-100">Guardar</button></div>
        </div></form>`;
    })
    .join("");
  $$(".form-evaluacion").forEach((f) => f.addEventListener("submit", guardarEvaluacion));
}

async function guardarEvaluacion(evento) {
  evento.preventDefault();
  const formulario = evento.currentTarget;
  const datos = {
    corte: $("#corte").value.trim(),
    nivel_desempeno: formulario.elements.nivel_desempeno.value,
    comentario: formulario.elements.comentario.value.trim() || null,
  };
  if (!datos.nivel_desempeno) {
    mostrarMensaje(mensaje, "error", "Seleccione el nivel de desempeño.");
    return;
  }
  const matriculaId = Number(formulario.dataset.matricula);
  try {
    if (formulario.dataset.existe) await api.corregirEvaluacion(matriculaId, datos);
    else await api.crearEvaluacion(matriculaId, datos);
    mostrarMensaje(mensaje, "exito", "Evaluación guardada.");
    await cargarEvaluaciones();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
}

$("#form-corte").addEventListener("submit", (evento) => {
  evento.preventDefault();
  cargarEvaluaciones().catch((error) => mostrarMensaje(mensaje, "error", error.message));
});

// ---------------------------------------------------------------- inicio

async function iniciar() {
  const grupos = await api.misGrupos();
  const grupo = grupos.find((g) => g.id === grupoId);
  if (grupo) {
    $("#titulo-grupo").textContent = `${grupo.programa} — ${grupo.nombre}`;
    $("#detalle-grupo").textContent = `${grupo.periodo} · ${grupo.salon ?? "Sin salón"} · ${horariosTexto(grupo.horarios)}`;
  }
  $("#fecha-sesion").value = hoyISO();
  await cargarHistorial();
  await cargarEvaluaciones();
}

iniciar().catch((error) => mostrarMensaje(mensaje, "error", error.message));
