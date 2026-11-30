// Grupos, horarios e inscritos (CAR-02, CAR-04). Las reglas de cupo y cruces las aplica el servidor.
import * as api from "../api.js";
import {
  $, confirmar, crudo, datosFormulario, franjaTexto, html, horariosTexto, llenarFormulario, mostrarMensaje,
  pintarPaginador, textoError,
} from "../ui.js";

const mensaje = $("#mensaje");
const formulario = $("#formulario");
let pagina = 1;
let grupos = [];
let grupoActual = null; // grupo en edición
let grupoInscritos = null; // grupo cuyos inscritos se muestran

const ESTADOS = { abierto: "Abierto", cerrado: "Cerrado", finalizado: "Finalizado" };
const opcion = (valor, texto) => html`<option value="${valor}">${texto}</option>`;

async function cargarCatalogos() {
  const [programas, periodos, educadores] = await Promise.all([
    api.listarProgramas({ activo: true, limite: 100 }),
    api.listarPeriodos({ limite: 100 }),
    api.listarEducadores({ activo: true, limite: 100 }),
  ]);
  const opcionesProgramas = programas.datos.map((p) => opcion(p.id, p.nombre)).join("");
  const opcionesPeriodos = periodos.datos.map((p) => opcion(p.id, p.nombre + (p.activo ? "" : " (inactivo)"))).join("");
  $("#g-programa").innerHTML = opcionesProgramas;
  $("#g-periodo").innerHTML = opcionesPeriodos;
  $("#g-educador").insertAdjacentHTML(
    "beforeend",
    educadores.datos.map((e) => opcion(e.id, `${e.nombres} ${e.apellidos}`)).join("")
  );
  $("#filtro-programa").insertAdjacentHTML("beforeend", opcionesProgramas);
  $("#filtro-periodo").insertAdjacentHTML("beforeend", opcionesPeriodos);
  const activo = periodos.datos.find((p) => p.activo);
  if (activo) $("#filtro-periodo").value = activo.id;
}

async function cargar() {
  const datos = await api.listarGrupos({
    periodo_id: $("#filtro-periodo").value,
    programa_id: $("#filtro-programa").value,
    pagina,
  });
  grupos = datos.datos;
  $("#tabla").innerHTML = grupos.length
    ? grupos
        .map(
          (g) => html`<tr><td>${g.programa}<br><span class="small text-body-secondary">${g.nombre}</span></td>
          <td>${g.periodo}</td><td>${g.educador ?? "Sin asignar"}</td><td>${g.salon ?? "—"}</td>
          <td>${horariosTexto(g.horarios)}</td><td>${g.inscritos} / ${g.cupo_maximo}</td><td>${ESTADOS[g.estado]}</td>
          <td class="acciones">
            <button type="button" class="btn btn-sm btn-outline-primary" data-editar="${g.id}">Editar</button>
            <button type="button" class="btn btn-sm btn-outline-secondary" data-inscritos="${g.id}">Inscritos</button>
            <button type="button" class="btn btn-sm btn-outline-danger" data-desactivar="${g.id}">Eliminar</button>
          </td></tr>`
        )
        .join("")
    : `<tr><td colspan="8">No hay grupos con estos filtros.</td></tr>`;
  pintarPaginador($("#paginador"), datos, (p) => {
    pagina = p;
    cargar();
  });
}

// ---------------------------------------------------------------- formulario de grupo

function abrir(grupo = null) {
  grupoActual = grupo;
  formulario.reset();
  $("#titulo-formulario").textContent = grupo ? `Editar ${grupo.nombre}` : "Crear grupo";
  if (grupo) llenarFormulario(formulario, grupo);
  $("#bloque-horarios").hidden = !grupo;
  if (grupo) pintarHorarios();
  $("#seccion-formulario").hidden = false;
  $("#g-nombre").focus();
}

function pintarHorarios() {
  $("#lista-horarios").innerHTML = grupoActual.horarios.length
    ? grupoActual.horarios
        .map(
          (h) => html`<li class="list-group-item d-flex justify-content-between align-items-center">
          ${franjaTexto(h)}
          <button type="button" class="btn btn-sm btn-outline-danger" data-quitar="${h.id}"
            aria-label="Quitar ${franjaTexto(h)}">Quitar</button></li>`
        )
        .join("")
    : `<li class="list-group-item text-body-secondary">Sin horario. Agregue al menos una franja.</li>`;
}

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const datos = datosFormulario(formulario);
  for (const campo of ["programa_id", "periodo_id", "educador_id"]) {
    datos[campo] = datos[campo] ? Number(datos[campo]) : null;
  }
  try {
    if (grupoActual) {
      grupoActual = await api.actualizarGrupo(grupoActual.id, datos);
      mostrarMensaje(mensaje, "exito", "Grupo actualizado.");
    } else {
      grupoActual = await api.crearGrupo({ ...datos, horarios: [] });
      mostrarMensaje(mensaje, "exito", "Grupo creado. Ahora agregue su horario.");
      $("#titulo-formulario").textContent = `Editar ${grupoActual.nombre}`;
      $("#bloque-horarios").hidden = false;
      pintarHorarios();
    }
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#form-horario").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const datos = datosFormulario(evento.target);
  datos.dia_semana = Number(datos.dia_semana);
  try {
    grupoActual = await api.agregarHorario(grupoActual.id, datos);
    pintarHorarios();
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#lista-horarios").addEventListener("click", async (evento) => {
  const b = evento.target.closest("button[data-quitar]");
  if (!b) return;
  try {
    grupoActual = await api.quitarHorario(grupoActual.id, b.dataset.quitar);
    pintarHorarios();
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

// ---------------------------------------------------------------- inscritos

async function mostrarInscritos(grupo) {
  grupoInscritos = grupo;
  const inscritos = await api.estudiantesDelGrupo(grupo.id, true);
  $("#titulo-inscritos").textContent = `Inscritos en ${grupo.programa} — ${grupo.nombre}`;
  $("#tabla-inscritos").innerHTML = inscritos.length
    ? inscritos
        .map(
          (e) => html`<tr><td>${e.apellidos}, ${e.nombres}</td><td>${e.numero_documento}</td><td>${e.estado}</td>
          <td>${e.asistencia.porcentaje_asistencia}%</td>
          <td>${crudo(
            e.estado === "activa"
              ? html`<button type="button" class="btn btn-sm btn-outline-danger" data-retirar="${e.matricula_id}">Retirar</button>`
              : ""
          )}</td></tr>`
        )
        .join("")
    : `<tr><td colspan="5">Sin inscritos.</td></tr>`;
  $("#resultados-estudiantes").innerHTML = "";
  $("#seccion-inscritos").hidden = false;
}

$("#tabla-inscritos").addEventListener("click", async (evento) => {
  const b = evento.target.closest("button[data-retirar]");
  if (!b) return;
  const motivo = window.prompt("Motivo del retiro:");
  if (!motivo?.trim()) return;
  try {
    await api.retirarMatricula(b.dataset.retirar, motivo.trim());
    await mostrarInscritos(grupoInscritos);
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#form-buscar-estudiante").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const datos = await api.listarEstudiantes({ buscar: $("#buscar-estudiante").value, activo: true, limite: 10 });
  $("#resultados-estudiantes").innerHTML = datos.datos
    .map(
      (e) => html`<li class="list-group-item d-flex justify-content-between align-items-center flex-wrap gap-2">
      ${e.apellidos}, ${e.nombres} (${e.numero_documento})
      <button type="button" class="btn btn-sm btn-primary" data-inscribir="${e.id}">Inscribir</button></li>`
    )
    .join("") || `<li class="list-group-item">Sin resultados.</li>`;
});

$("#resultados-estudiantes").addEventListener("click", async (evento) => {
  const b = evento.target.closest("button[data-inscribir]");
  if (!b) return;
  try {
    await api.inscribir(grupoInscritos.id, Number(b.dataset.inscribir));
    mostrarMensaje(mensaje, "exito", "Estudiante inscrito.");
    await mostrarInscritos(grupoInscritos);
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error)); // sin cupo, cruce de horario, etc.
  }
});

// ---------------------------------------------------------------- tabla

$("#tabla").addEventListener("click", async (evento) => {
  const b = evento.target.closest("button");
  if (!b) return;
  const grupo = grupos.find((g) => g.id === Number(b.dataset.editar ?? b.dataset.inscritos ?? b.dataset.desactivar));
  try {
    if (b.dataset.editar) abrir(grupo);
    else if (b.dataset.inscritos) await mostrarInscritos(grupo);
    else if (b.dataset.desactivar && confirmar("¿Eliminar el grupo? Se conserva su historial.")) {
      await api.desactivarGrupo(grupo.id);
      await cargar();
    }
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#nuevo").addEventListener("click", () => abrir());
$("#cancelar").addEventListener("click", () => ($("#seccion-formulario").hidden = true));
$("#cerrar-inscritos").addEventListener("click", () => ($("#seccion-inscritos").hidden = true));
for (const filtro of ["#filtro-periodo", "#filtro-programa"]) {
  $(filtro).addEventListener("change", () => {
    pagina = 1;
    cargar();
  });
}

cargarCatalogos()
  .then(cargar)
  .catch((error) => mostrarMensaje(mensaje, "error", error.message));
