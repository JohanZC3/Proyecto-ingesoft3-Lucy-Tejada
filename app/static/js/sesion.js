import { cerrarSesion } from "./api.js";

document.getElementById("cerrar-sesion")?.addEventListener("click", async () => {
  try {
    await cerrarSesion();
  } finally {
    window.location.href = "/login";
  }
});
