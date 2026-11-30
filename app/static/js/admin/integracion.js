// Adaptador CSV con la Alcaldía (ON-1, supuesto S-5).
import { importarInscritos, URL_EXPORTAR_ESTUDIANTES, URL_PLANTILLA_ALCALDIA } from "../api.js";
import { $, crudo, html, mostrarMensaje, textoError } from "../ui.js";

const mensaje = $("#mensaje");
$("#enlace-plantilla").href = URL_PLANTILLA_ALCALDIA;
$("#enlace-exportar").href = URL_EXPORTAR_ESTUDIANTES;

function tabla(titulo, columnas, filas) {
  if (!filas.length) return "";
  return html`<h3 class="h6 mt-3">${titulo} (${filas.length})</h3>
    <div class="table-responsive"><table class="table table-sm">
    <caption class="visually-hidden">${titulo}</caption>
    <thead><tr>${crudo(columnas.map(([, t]) => html`<th scope="col">${t}</th>`).join(""))}</tr></thead>
    <tbody>${crudo(
      filas.map((f) => html`<tr>${crudo(columnas.map(([c]) => html`<td>${f[c] ?? ""}</td>`).join(""))}</tr>`).join("")
    )}</tbody></table></div>`;
}

$("#form-importar").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const archivo = $("#archivo").files[0];
  if (!archivo) return;
  const simular = $("#simular").checked;
  const boton = evento.target.querySelector("button");
  boton.disabled = true;
  boton.textContent = "Procesando…";
  try {
    const r = await importarInscritos(archivo, simular);
    const creados = r.creados.map((c) => ({ ...c }));
    $("#resumen-resultado").textContent =
      `${simular ? "Simulación: se crearían" : "Se crearon"} ${r.creados.length} estudiantes de ${r.total_filas} filas; ` +
      `${r.omitidos.length} omitidos y ${r.errores.length} con errores.`;
    $("#detalle-resultado").innerHTML =
      (simular
        ? ""
        : html`<div class="alert alert-warning" role="alert">Las claves temporales se muestran una sola vez.
            Cópielas o imprima esta página antes de salir.</div>`) +
      tabla(
        simular ? "Se crearían" : "Creados",
        [["fila", "Fila"], ["documento", "Documento"], ["nombre", "Nombre"], ["email", "Usuario"],
          ...(simular ? [] : [["clave_temporal", "Clave temporal"]])],
        creados
      ) +
      tabla("Omitidos", [["fila", "Fila"], ["documento", "Documento"], ["motivo", "Motivo"]], r.omitidos) +
      tabla(
        "Errores",
        [["fila", "Fila"], ["documento", "Documento"], ["errores", "Errores"]],
        r.errores.map((e) => ({ ...e, errores: e.errores.join("; ") }))
      );
    $("#resultado").hidden = false;
    mostrarMensaje(mensaje, r.errores.length ? "aviso" : "exito", "Archivo procesado.");
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  } finally {
    boton.disabled = false;
    boton.textContent = "Procesar archivo";
  }
});
