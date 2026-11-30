// Selector de lector reutilizable: busca por nombre o documento y deja el id elegido.
// Uso: const selector = crearSelectorLector(contenedor, { etiqueta, alElegir });  selector.id
import { listarLectores } from "../api_biblioteca.js";
import { $, html } from "../ui.js";

let contador = 0;

export function crearSelectorLector(contenedor, { etiqueta = "Lector", obligatorio = true, alElegir } = {}) {
  const n = ++contador;
  contenedor.innerHTML = html`<label class="form-label" for="sel-lector-${n}">${etiqueta}${obligatorio ? " *" : ""}</label>
    <div class="input-group">
      <input type="search" class="form-control" id="sel-lector-${n}" placeholder="Documento o nombre"
        autocomplete="off" aria-describedby="sel-lector-elegido-${n}">
      <button class="btn btn-outline-secondary" type="button" id="sel-lector-buscar-${n}">Buscar</button>
    </div>
    <div id="sel-lector-elegido-${n}" class="form-text" aria-live="polite">Ningún lector seleccionado.</div>
    <ul class="list-group mt-1" id="sel-lector-resultados-${n}"></ul>`;

  const estado = { id: null, lector: null };
  const entrada = $(`#sel-lector-${n}`);
  const resultados = $(`#sel-lector-resultados-${n}`);
  const elegido = $(`#sel-lector-elegido-${n}`);

  function elegir(lector) {
    estado.id = lector?.id ?? null;
    estado.lector = lector;
    resultados.innerHTML = "";
    elegido.textContent = lector
      ? `Seleccionado: ${lector.nombres} ${lector.apellidos} (${lector.numero_documento}) · ${lector.prestamos_activos} préstamo(s) activo(s)`
      : "Ningún lector seleccionado.";
    alElegir?.(lector);
  }

  async function buscar() {
    const texto = entrada.value.trim();
    if (!texto) return;
    const datos = await listarLectores({ buscar: texto, activo: true, limite: 8 });
    if (datos.total === 1) return elegir(datos.datos[0]);
    resultados.innerHTML =
      datos.datos
        .map(
          (l) => html`<li class="list-group-item d-flex justify-content-between align-items-center">
          <span>${l.nombres} ${l.apellidos} <span class="text-body-secondary small">${l.numero_documento}</span></span>
          <button type="button" class="btn btn-sm btn-outline-primary" data-id="${l.id}">Elegir</button></li>`
        )
        .join("") || `<li class="list-group-item">Sin resultados. Registre al lector en «Lectores».</li>`;
    resultados.querySelectorAll("button[data-id]").forEach((b) =>
      b.addEventListener("click", () => elegir(datos.datos.find((l) => l.id === Number(b.dataset.id))))
    );
  }

  $(`#sel-lector-buscar-${n}`).addEventListener("click", buscar);
  entrada.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      buscar();
    }
  });
  return {
    get id() {
      return estado.id;
    },
    limpiar: () => {
      entrada.value = "";
      elegir(null);
    },
    elegir,
  };
}
