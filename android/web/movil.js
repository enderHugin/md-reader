// movil.js
// Lo que hace la pagina del movil con el documento que le da la app (en #mdr-datos): pintarlo con lector.js, y la barra:
// abrir otro, indice, tamano de letra y claro / oscuro (el boton y el «Volver» son los de la exportacion a HTML del PC).
(function () {
  'use strict';
  var datos = JSON.parse(document.getElementById('mdr-datos').textContent);
  var doc = document.getElementById('mdr-doc');
  document.getElementById('mdr-nombre').textContent = datos.nombre || 'md-reader';
  document.title = datos.nombre || 'md-reader';
  doc.innerHTML = mdrLector.pintar(markdownit, datos.texto || '');
  if (datos.aviso) {
    var av = document.createElement('p');
    av.id = 'mdr-aviso';
    av.textContent = datos.aviso;
    doc.insertBefore(av, doc.firstChild);
  }

  // imagenes: las que van dentro del documento se ven; las de otros archivos o de internet no llegan hasta aqui
  // (la app no entra en internet por un documento), y quedan como en el PC cuando no encuentra una: [imagen: ...]
  Array.prototype.slice.call(doc.querySelectorAll('img')).forEach(function (img) {
    if (/^data:image\//i.test(img.getAttribute('src') || '')) return;
    var s = document.createElement('span');
    s.className = 'mdr-img';
    s.textContent = '[imagen: ' + (img.getAttribute('alt') || '') + ']';
    img.parentNode.replaceChild(s, img);
  });

  if (document.getElementById('mdr-volver')) MDR_VOLVER();
  MDR_TEMA();
  // claro u oscuro: el elegido (lo guarda tambien la app, porque el WebView guarda lo suyo con retraso) o, si no se ha
  // elegido, el del movil (lo dice la app: en los Android antiguos la pagina no lo sabe)
  var raiz = document.documentElement, boton = document.getElementById('theme'), elegido = null, auto = false, aMano = false;
  try { elegido = localStorage.getItem('md-reader-theme'); } catch (e) {}
  if (!elegido && (datos.elegido === 'dark' || datos.elegido === 'light')) {
    elegido = datos.elegido;
    try { localStorage.setItem('md-reader-theme', elegido); } catch (e) {}
  }
  var quiere = elegido ? elegido === 'dark' : (typeof datos.oscuro === 'boolean' ? datos.oscuro : null);
  if (quiere !== null && quiere !== (raiz.getAttribute('data-theme') === 'dark')) {
    auto = true;
    boton.click();
    auto = false;
    if (!elegido) { try { localStorage.removeItem('md-reader-theme'); } catch (e) {} }
  }
  // (en captura, en el documento: antes que el boton, que cambia el tema y dispara el aviso)
  document.addEventListener('click', function (e) { if (!auto && boton.contains(e.target)) aMano = true; }, true);

  // la app pinta las barras del sistema a juego
  function avisaTema() {
    location.href = 'mdr:tema:' + (raiz.getAttribute('data-theme') === 'dark' ? 'oscuro' : 'claro') + (aMano ? ':elegido' : '');
    aMano = false;
  }
  new MutationObserver(avisaTema).observe(raiz, { attributes: true, attributeFilter: ['data-theme'] });

  // tamano de letra (se recuerda)
  var PASOS = [0.8, 0.9, 1, 1.1, 1.25, 1.4, 1.6, 1.8, 2.1], z = 2;
  var g = -1;
  try { g = PASOS.indexOf(+localStorage.getItem('md-reader-letra')); } catch (e) {}
  if (g < 0) g = PASOS.indexOf(+datos.letra);
  if (g >= 0) z = g;
  function letra(d) {
    z = Math.max(0, Math.min(PASOS.length - 1, z + d));
    doc.style.fontSize = (16 * PASOS[z]) + 'px';
    document.getElementById('mdr-menos').disabled = z === 0;
    document.getElementById('mdr-mas').disabled = z === PASOS.length - 1;
    try { localStorage.setItem('md-reader-letra', String(PASOS[z])); } catch (e) {}
  }
  function letraAMano(d) { letra(d); location.href = 'mdr:letra:' + PASOS[z]; }
  document.getElementById('mdr-menos').addEventListener('click', function () { letraAMano(-1); });
  document.getElementById('mdr-mas').addEventListener('click', function () { letraAMano(1); });
  letra(0);

  // indice: los titulos, con enlaces a sus anclas (asi el «Volver» tambien sirve desde el indice)
  var panel = document.getElementById('mdr-panel'), lista = document.getElementById('mdr-lista');
  var hs = doc.querySelectorAll('h1[id],h2[id],h3[id],h4[id],h5[id],h6[id]');
  lista.innerHTML = '<h2>Índice</h2>';
  if (!hs.length) lista.insertAdjacentHTML('beforeend', '<p>Este documento no tiene títulos.</p>');
  Array.prototype.forEach.call(hs, function (h) {
    var a = document.createElement('a');
    a.href = '#' + h.id;
    a.className = 'n' + h.tagName.charAt(1);
    a.textContent = h.textContent;
    lista.appendChild(a);
  });
  document.getElementById('mdr-indice').addEventListener('click', function () { panel.hidden = false; });
  panel.addEventListener('click', function () { panel.hidden = true; });

  // listo: la app pinta las barras a juego (y, solo si la prueba lo pide, apunta en el registro lo que se ha pintado)
  var txt = doc.textContent.replace(/\s+/g, ' ').trim();
  location.href = 'mdr:listo:' + encodeURIComponent(JSON.stringify({
    tema: raiz.getAttribute('data-theme') === 'dark' ? 'oscuro' : 'claro', nombre: datos.nombre,
    titulos: Array.prototype.map.call(hs, function (h) { return h.textContent; }).slice(0, 40),
    tablas: doc.querySelectorAll('table').length, transcripcion: doc.querySelectorAll('.transcript tr, span.i').length,
    aviso: datos.aviso || '', caracteres: txt.length, fin: txt.slice(-40) }));
})();
