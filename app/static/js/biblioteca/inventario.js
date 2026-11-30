// CAR-18: inventario (ingreso, clasificación, descarte con motivo RN-13, donaciones RN-14).
import * as bib from "../api_biblioteca.js";
import { $, $$, confirmar, crudo, datosFormulario, fechaTexto, html, mostrarMensaje, pintarPaginador, textoError } from "../ui.js";

const mensaje = $("#mensaje");
let pagina = 1;
let materiales = [];
let materialActual = null;

// ---------------------------------------------------------------- materiales

async function cargar() {
  const datos = await bib.listarMateriales({ buscar: $("#buscar").value, pagina });
  materiales = datos.datos;
  $("#tabla").innerHTML = materiales.length
    ? materiales
        .map(
          (m) => html`<tr><td>${m.titulo}</td><td>${m.autor ?? "—"}</td><td>${m.categoria}</td>
          <td>${m.clasificacion ?? "—"}</td><td>${m.total_ejemplares}</td><td>${m.disponibles}</td>
          <td class="acciones"><button type="button" class="btn btn-sm btn-outline-primary" data-ver="${m.id}">Ejemplares</button>
          <button type="button" class="btn btn-sm btn-outline-secondary" data-donar="${m.id}">Donar ejemplares</button></td></tr>`
        )
        .join("")
    : `<tr><td colspan="7">Sin resultados.</td></tr>`;
  pintarPaginador($("#paginador"), datos, (p) => {
    pagina = p;
    cargar();
  });
}

async function verMaterial(id) {
  materialActual = await bib.detalleMaterial(id);
  const m = materialActual;
  $("#titulo-material").textContent = m.titulo;
  $("#info-material").textContent = `${m.autor ?? ""} · ${m.categoria} · ${m.total_ejemplares} ejemplar(es), ${m.disponibles} disponible(s)`;
  $("#tabla-ejemplares").innerHTML = m.ejemplares_detalle
    .map((e) => {
      const acciones = [];
      if (e.estado === "disponible") acciones.push(html`<button type="button" class="btn btn-sm btn-outline-warning" data-estado="en_reparacion" data-id="${e.id}">A reparación</button>`);
      if (e.estado === "en_reparacion") acciones.push(html`<button type="button" class="btn btn-sm btn-outline-success" data-estado="disponible" data-id="${e.id}">Disponible</button>`);
      if (e.estado === "disponible" || e.estado === "en_reparacion") acciones.push(html`<button type="button" class="btn btn-sm btn-outline-danger" data-descartar="${e.id}">Descartar</button>`);
      return html`<tr><td>${e.codigo_inventario}</td><td>${bib.ESTADOS_EJEMPLAR[e.estado]}</td>
        <td>${e.origen === "donacion" ? "Donación" : "Compra"}</td><td>${e.ubicacion ?? "—"}</td>
        <td class="acciones">${crudo(acciones.join(" "))}</td></tr>`;
    })
    .join("");
  if (!$("#dialogo-material").open) $("#dialogo-material").showModal();
}

$("#tabla-ejemplares").addEventListener("click", async (evento) => {
  const b = evento.target.closest("button");
  if (!b) return;
  try {
    if (b.dataset.estado) await bib.cambiarEstadoEjemplar(b.dataset.id, b.dataset.estado);
    if (b.dataset.descartar) {
      const motivo = window.prompt("Motivo del descarte (obligatorio):");
      if (!motivo?.trim()) return;
      if (!confirmar("El descarte es definitivo. ¿Continuar?")) return;
      await bib.descartarEjemplar(b.dataset.descartar, motivo.trim());
    }
    await verMaterial(materialActual.id);
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#form-ejemplares").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  try {
    await bib.agregarEjemplares(materialActual.id, {
      cantidad: Number($("#e-cantidad").value),
      ubicacion: $("#e-ubicacion").value.trim() || null,
    });
    await verMaterial(materialActual.id);
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

$("#form-material").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  try {
    const creado = await bib.crearMaterial(datosFormulario(evento.target));
    const codigos = creado.ejemplares_detalle.map((e) => e.codigo_inventario).join(", ");
    mostrarMensaje(mensaje, "exito", `Material ingresado. Códigos de inventario: ${codigos || "ninguno"}.`);
    evento.target.reset();
    await cargar();
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

// ---------------------------------------------------------------- donaciones (RN-14)

function filaItem(item = {}) {
  const fila = document.createElement("tr");
  const existente = item.material_id !== undefined;
  fila.dataset.materialId = existente ? item.material_id : "";
  fila.innerHTML = existente
    ? html`<td colspan="3">${item.titulo} <span class="small text-body-secondary">(material existente)</span></td>
       <td><input class="form-control form-control-sm" type="number" min="1" max="50" value="1" name="cantidad" aria-label="Cantidad"></td>`
    : html`<td><input class="form-control form-control-sm" name="titulo" aria-label="Título" required></td>
       <td><input class="form-control form-control-sm" name="autor" aria-label="Autor"></td>
       <td><input class="form-control form-control-sm" name="categoria" aria-label="Categoría" list="lista-categorias" required></td>
       <td><input class="form-control form-control-sm" type="number" min="1" max="50" value="1" name="cantidad" aria-label="Cantidad"></td>`;
  fila.insertAdjacentHTML("beforeend", `<td><button type="button" class="btn btn-sm btn-outline-danger" data-quitar aria-label="Quitar ítem">×</button></td>`);
  $("#items-donacion").append(fila);
}

$("#agregar-item").addEventListener("click", () => filaItem());
$("#items-donacion").addEventListener("click", (e) => e.target.closest("[data-quitar]")?.closest("tr").remove());

$("#tabla").addEventListener("click", (evento) => {
  const b = evento.target.closest("button");
  if (!b) return;
  if (b.dataset.ver) verMaterial(b.dataset.ver).catch((e) => mostrarMensaje(mensaje, "error", e.message));
  if (b.dataset.donar) {
    const m = materiales.find((x) => x.id === Number(b.dataset.donar));
    filaItem({ material_id: m.id, titulo: m.titulo });
    bootstrap.Tab.getOrCreateInstance($("#tab-donaciones")).show();
  }
});

$("#form-donacion").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const items = $$("#items-donacion tr").map((fila) => {
    const valor = (n) => fila.querySelector(`[name=${n}]`)?.value.trim() || null;
    const cantidad = Number(valor("cantidad"));
    return fila.dataset.materialId
      ? { material_id: Number(fila.dataset.materialId), cantidad }
      : { material: { titulo: valor("titulo"), autor: valor("autor"), categoria: valor("categoria") }, cantidad };
  });
  if (!items.length) return mostrarMensaje(mensaje, "error", "Agregue al menos un título a la donación.");
  try {
    const d = await bib.registrarDonacion({
      donante: $("#d-donante").value.trim(),
      fecha: $("#d-fecha").value || undefined,
      observaciones: $("#d-observaciones").value.trim() || null,
      items,
    });
    mostrarMensaje(mensaje, "exito", `Donación registrada: ${d.ejemplares} ejemplar(es) ingresados al inventario.`);
    evento.target.reset();
    $("#items-donacion").innerHTML = "";
    await Promise.all([cargarDonaciones(), cargar()]);
  } catch (error) {
    mostrarMensaje(mensaje, "error", textoError(error));
  }
});

async function cargarDonaciones() {
  const datos = await bib.listarDonaciones({ limite: 10 });
  $("#lista-donaciones").innerHTML =
    datos.datos
      .map((d) => html`<li class="list-group-item">${fechaTexto(d.fecha)} · <strong>${d.donante}</strong> · ${d.ejemplares} ejemplar(es)${d.observaciones ? ` · ${d.observaciones}` : ""}</li>`)
      .join("") || `<li class="list-group-item">Sin donaciones.</li>`;
}

async function iniciar() {
  const categorias = await bib.categoriasCatalogo();
  $("#lista-categorias").innerHTML = categorias.map((c) => html`<option value="${c}"></option>`).join("");
  $("#buscador").addEventListener("submit", (e) => {
    e.preventDefault();
    pagina = 1;
    cargar();
  });
  await Promise.all([cargar(), cargarDonaciones()]);
}

iniciar().catch((error) => mostrarMensaje(mensaje, "error", error.message));
