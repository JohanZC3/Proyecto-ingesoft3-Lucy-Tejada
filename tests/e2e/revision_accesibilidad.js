// Reglas básicas de accesibilidad evaluadas en el DOM (ver test_accesibilidad.py).
(() => {
  const problemas = [];
  const nombre = (el) => (el.getAttribute('aria-label') || el.textContent || el.title || '').trim();
  if (document.documentElement.lang !== 'es') problemas.push('html sin lang="es"');
  if (!document.title.trim()) problemas.push('página sin <title>');
  const h1 = document.querySelectorAll('h1');
  if (h1.length !== 1) problemas.push(`hay ${h1.length} <h1>`);
  let anterior = 1;
  for (const h of document.querySelectorAll('h1,h2,h3,h4,h5,h6')) {
    if (h.closest('[hidden], dialog:not([open])')) continue;
    const nivel = Number(h.tagName[1]);
    if (nivel > anterior + 1) problemas.push(`salto de encabezado h${anterior}->h${nivel}: "${h.textContent.trim().slice(0, 40)}"`);
    anterior = nivel;
  }
  for (const campo of document.querySelectorAll('input, select, textarea')) {
    if (campo.type === 'hidden') continue;
    const conEtiqueta = (campo.id && document.querySelector(`label[for="${campo.id}"]`))
      || campo.closest('label') || campo.getAttribute('aria-label') || campo.getAttribute('aria-labelledby');
    if (!conEtiqueta) problemas.push(`campo sin etiqueta: ${campo.outerHTML.slice(0, 80)}`);
  }
  for (const el of document.querySelectorAll('button, a[href]')) {
    if (!nombre(el)) problemas.push(`${el.tagName.toLowerCase()} sin nombre accesible: ${el.outerHTML.slice(0, 80)}`);
  }
  for (const img of document.querySelectorAll('img')) {
    if (!img.hasAttribute('alt')) problemas.push(`imagen sin alt: ${img.src}`);
  }
  const ids = [...document.querySelectorAll('[id]')].map((e) => e.id);
  const repetidos = ids.filter((id, i) => ids.indexOf(id) !== i);
  if (repetidos.length) problemas.push(`ids repetidos: ${[...new Set(repetidos)].join(', ')}`);
  for (const tabla of document.querySelectorAll('table')) {
    if (tabla.querySelector('tbody tr') && !tabla.querySelector('th')) problemas.push('tabla sin <th>');
  }
  if (!document.querySelector('a.saltar-contenido[href="#contenido"]')) problemas.push('falta "saltar al contenido"');
  return problemas;
})
