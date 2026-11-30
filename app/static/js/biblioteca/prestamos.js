// CAR-15: préstamo y devolución. Las reglas (RN-12) las aplica el servidor en transacción.
import { devolver, listarPrestamos, prestar } from "../api_biblioteca.js";
import { $, crudo, fechaTexto, html, mostrarMensaje, pintarPaginador, textoError } from "../ui.js";
import { crearSelectorLector } from "./selector_lector.js";

const mensaje = $("#mensaje");
const selector = crearSelectorLector($("#selector-lector"));
let pagina = 1;

const ESTILO = { activo: "primary", vencido: "danger", devuelto: "secondary" };
const TEXTO = { activo: "Activo", vencido: "Vencido", devuelto: "Devuelto" };

$("#reglas-prestamo").textContent =
  "El ejemplar debe estar disponible; el lector, activo y sin préstamos vencidos. " +
  "El plazo y el máximo de préstamos simultáneos los define la configuración de la biblioteca.";

async function cargar() {
  const datos = await listarPrestamos({ estado: $("#f-estado").value, buscar: $("#f-buscar").value, pagina });
  $("#tabla").innerHTML = datos.datos.length
    ? datos.datos
        .map(
          (p) => html`<tr>
          <td>${p.codigo_inventario}</td><td>${p.titulo}</td>
          <td>${p.lector}<br><span class="small text-body-secondary">${p.documento_lector}</span></td>
          <td>${fechaTexto(p.fecha_prestamo)}</td><td>${fechaTexto(p.fecha_vencimiento)}</td>
          <td><span class="badge text-bg-${ESTILO[p.estado]}">${TEXTO[p.estado]}${p.dias_vencido ? ` · ${p.dias_vencido} día(s)` : ""}</span></td>
          <td>${crudo(
            p.estado !== "devuelto"
              ? html`<button type="button" class="btn btn-sm btn-success" data-devolver="${p.id}">Devolver</button>`
              : html`<span class="small">${fechaTexto(p.fecha_devolucion)}</span>`
          )}</td></tr>`
        )
        .join("")
    : `<tr><td colspan="7">No hay préstamos con estos filtros.</td></tr>`;
  pintarPaginador($("#paginador"), datos, (n) => {
    pagina = n;
    cargar();
  });
}

async function registrarDevolucion(id) {
  const p = await devolver(id);
  mostrarMensaje(mensaje, "exito", `Devolución registrada: «${p.titulo}» (${p.codigo_inventario}) ya está disponible.`);
  await cargar();
}

$("#form-prestar").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  if (!selector.id) return mostrarMensaje(mensaje, "error", "Seleccione el lector.");
  const codigo = $("#codigo").value.trim();
  if (!codigo) return mostrarMensaje(mensaje, "error", "Escriba el código del ejemplar.");
  try {
    const p = await prestar({ bib_usuario_id: selector.id, codigo_inventario: codigo });
    mostrarMensaje(mensaje, "exito", `Préstamo registrado: «${p.titulo}» a ${p.lector}. Devolver a más tardar el ${fechaTexto(p.fecha_vencimiento)}.`);
    $("#codigo").value = "";
    selector.limpiar();
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#form-devolver").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const codigo = $("#codigo-devolucion").value.trim().toUpperCase();
  if (!codigo) return;
  try {
    const activos = await listarPrestamos({ estado: "activo", buscar: codigo, limite: 5 });
    const prestamo = activos.datos.find((p) => p.codigo_inventario === codigo);
    if (!prestamo) return mostrarMensaje(mensaje, "aviso", `El ejemplar ${codigo} no tiene un préstamo activo.`);
    await registrarDevolucion(prestamo.id);
    $("#codigo-devolucion").value = "";
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#tabla").addEventListener("click", async (evento) => {
  const b = evento.target.closest("button[data-devolver]");
  if (!b) return;
  try {
    await registrarDevolucion(b.dataset.devolver);
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#filtros").addEventListener("submit", (e) => {
  e.preventDefault();
  pagina = 1;
  cargar();
});

cargar().catch((error) => mostrarMensaje(mensaje, "error", error.message));
