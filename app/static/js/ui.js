// Utilidades de presentación compartidas. Todo el texto se inserta escapado
// (escaparHtml / textContent) para evitar inyección de HTML (XSS).

export const $ = (selector, raiz = document) => raiz.querySelector(selector);
export const $$ = (selector, raiz = document) => [...raiz.querySelectorAll(selector)];

export function escaparHtml(valor) {
  return String(valor ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

/** Plantilla etiquetada: html`<td>${valor}</td>` escapa cada valor interpolado. */
export function html(partes, ...valores) {
  return partes.reduce((acc, parte, i) => {
    const valor = valores[i - 1];
    const seguro = valor instanceof HtmlSeguro ? valor.texto : escaparHtml(valor);
    return acc + seguro + parte;
  });
}

class HtmlSeguro {
  constructor(texto) {
    this.texto = texto;
  }
}
/** Marca HTML ya construido con html`` para no escaparlo de nuevo. */
export const crudo = (texto) => new HtmlSeguro(texto);

/** Muestra un mensaje accesible (role=alert/status) en el contenedor. */
export function mostrarMensaje(contenedor, tipo, texto) {
  const clases = { exito: "success", error: "danger", aviso: "warning", info: "info" };
  contenedor.innerHTML = html`<div class="alert alert-${clases[tipo] ?? "info"} alert-dismissible"
    role="${tipo === "error" ? "alert" : "status"}">${texto}
    <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Cerrar"></button></div>`;
  contenedor.scrollIntoView({ block: "nearest" });
}

/** Mensaje de error de la API, con el detalle por campo si viene (422). */
export function textoError(error) {
  if (error?.detalles && Array.isArray(error.detalles)) {
    const campos = error.detalles.map((d) => `${d.campo.split(".").pop()}: ${d.mensaje}`);
    return `${error.message} (${campos.join("; ")})`;
  }
  return error?.message ?? "Ocurrió un error inesperado.";
}

/** Convierte un formulario en objeto; los campos vacíos quedan como null. */
export function datosFormulario(formulario) {
  const datos = {};
  for (const campo of formulario.elements) {
    if (!campo.name || campo.disabled) continue;
    if (campo.type === "checkbox") datos[campo.name] = campo.checked;
    else if (campo.type === "number") datos[campo.name] = campo.value === "" ? null : Number(campo.value);
    else datos[campo.name] = campo.value.trim() === "" ? null : campo.value.trim();
  }
  return datos;
}

export function llenarFormulario(formulario, datos) {
  for (const campo of formulario.elements) {
    if (!campo.name || !(campo.name in datos)) continue;
    if (campo.type === "checkbox") campo.checked = Boolean(datos[campo.name]);
    else campo.value = datos[campo.name] ?? "";
  }
}

export const DIAS = ["", "Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"];
export const hora = (t) => (t ?? "").slice(0, 5);
export const franjaTexto = (h) => `${DIAS[h.dia_semana]} ${hora(h.hora_inicio)}–${hora(h.hora_fin)}`;
export const horariosTexto = (horarios) => horarios.map(franjaTexto).join(", ") || "Sin horario";

export function fechaTexto(valor) {
  if (!valor) return "";
  const fecha = valor.length === 10 ? new Date(valor + "T00:00:00") : new Date(valor);
  return fecha.toLocaleDateString("es-CO", { year: "numeric", month: "short", day: "numeric" });
}

export const NIVELES = {
  inicial: "Inicial",
  en_proceso: "En proceso",
  logrado: "Logrado",
  destacado: "Destacado",
};
export const ESTADOS_ASISTENCIA = { presente: "Presente", ausente: "Ausente", excusa: "Excusa" };
export const AREAS = {
  danza: "Danza",
  musica: "Música",
  teatro: "Teatro",
  artes_plasticas: "Artes plásticas",
  otra: "Otra",
};

/** Paginador accesible. alCambiar(pagina) se llama al elegir otra página. */
export function pintarPaginador(contenedor, { total, pagina, limite }, alCambiar) {
  const paginas = Math.max(1, Math.ceil(total / limite));
  contenedor.innerHTML = html`<nav aria-label="Paginación" class="d-flex align-items-center gap-2 flex-wrap">
    <button type="button" class="btn btn-outline-secondary btn-sm" data-pag="${pagina - 1}"
      ${crudo(pagina <= 1 ? "disabled" : "")}>Anterior</button>
    <span class="small">Página ${pagina} de ${paginas} · ${total} registros</span>
    <button type="button" class="btn btn-outline-secondary btn-sm" data-pag="${pagina + 1}"
      ${crudo(pagina >= paginas ? "disabled" : "")}>Siguiente</button></nav>`;
  $$("button[data-pag]", contenedor).forEach((b) =>
    b.addEventListener("click", () => alCambiar(Number(b.dataset.pag)))
  );
}

/** Confirmación simple antes de acciones destructivas. */
export const confirmar = (texto) => window.confirm(texto);
