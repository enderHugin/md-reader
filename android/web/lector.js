// lector.js
// El lector de md-reader en el movil. pintar() es export_html() de md_reader.py pasado a JavaScript, paso por paso, para que
// un documento se vea igual que en el PC: mismas reglas de Markdown (markdown-it, CommonMark con tablas y tachado), saltos de
// linea, listas "como se escriben", transcripciones en columnas, anclas de los titulos, casillas y boton «Volver».
// probar_igual.js compara lo que sale aqui con lo que saca el PC. Lo demas (barra, indice, tamano de letra) es solo del movil.
(function (raiz) {
  'use strict';

  var CFG_RX = /<!--\s*md-reader:transcripcion\s*(\{[\s\S]*?\})\s*-->/;
  var CFG_RX_G = /<!--\s*md-reader:transcripcion\s*(\{[\s\S]*?\})\s*-->/g;
  var LINE_RX = /^<span class="i"><span class="t t(\d+)">(.*?)<\/span>((?:&emsp;|\t)*)<span class="h h\1">(.*?)<\/span>\t?<span class="x x\1">(.*)<\/span><\/span>[ \t]*$/;
  var FENCE_LINE = /^\s{0,3}(`{3,}|~{3,})/;
  var OL_LINE = /^\s{0,3}\d{1,9}[.)]\s/;
  var ITEM_LINE = /^\s*(?:[-*+]|\d{1,9}[.)])\s/;

  function transcriptCfg(src) {
    var m = CFG_RX.exec(src || '');
    if (!m) return null;
    try {
      var c = JSON.parse(m[1]);
      return c && typeof c === 'object' && !Array.isArray(c) && 'style' in c && 'layout' in c ? c : null;
    } catch (e) {
      return null;
    }
  }

  function quita(s, c) {             // str.strip(c) de Python
    var a = 0, b = s.length;
    while (a < b && s[a] === c) a++;
    while (b > a && s[b - 1] === c) b--;
    return s.slice(a, b);
  }

  /** Renderer._lenient: una lista numerada pegada a un parrafo se reconoce igual (se le pone una linea en blanco delante). */
  function lenient(src) {
    var out = [], fence = null, prev = '';
    src.split('\n').forEach(function (line) {
      var m = FENCE_LINE.exec(line);
      if (fence) {
        if (m && m[1][0] === fence[0] && m[1].length >= fence.length && !quita(line.trim(), fence[0])) fence = null;
      } else if (m) {
        fence = m[1];
      } else if (OL_LINE.test(line) && prev.trim() && !ITEM_LINE.test(prev) && !/^[ \t]/.test(prev) && !/^[|>]/.test(prev.replace(/^\s+/, ''))) {
        out.push('');
      }
      out.push(line);
      prev = line;
    });
    return out.join('\n');
  }

  /** slugify: anclas al estilo de GitHub, como en el PC. */
  function slugify(text, used) {
    var s = text.trim().toLowerCase().replace(/[^\p{L}\p{N}_\- ]/gu, '').split(' ').join('-');
    var base = s, n = 1;
    while (used[s]) s = base + '-' + n++;
    used[s] = 1;
    return s;
  }

  function esc(s) {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#x27;');
  }

  /** html.unescape de Python (con las entidades de markdown-it) */
  function unescape(md, s) {
    return md.utils.unescapeAll(s.replace(/\\/g, '\u0000')).replace(/\u0000/g, '\\');
  }

  /** Markdown -> el cuerpo de la pagina (lo mismo que pone export_html(..., back_buttons=True) entre la cabecera y el final). */
  function pintar(markdownit, src, breaks) {
    if (breaks === undefined) breaks = true;
    var md = markdownit('commonmark', { html: true, breaks: breaks }).enable(['table', 'strikethrough']);
    var tcfg = transcriptCfg(src);
    src = src.replace(CFG_RX_G, '');
    var tables = [];
    if (tcfg && (tcfg.layout || {}).columns) {
      var out = [], rows = [];
      var flush = function () {
        if (rows.length) {
          var cls = tcfg.layout.columns === 'right' ? 'transcript right' : 'transcript';
          tables.push('<table class="' + cls + '">' + rows.join('') + '</table>');
          out.push('<!--mdr-tr-' + (tables.length - 1) + '-->');
          rows = [];
        }
      };
      src.split('\n').forEach(function (ln) {
        var m = LINE_RX.exec(ln);
        if (m) {
          var n = m[1];
          rows.push('<tr class="i"><td class="c-t"><span class="t t' + n + '">' + m[2] + '</span></td>' +
                    '<td class="c-h"><span class="h h' + n + '">' + m[4] + '</span></td>' +
                    '<td class="c-x"><span class="x x' + n + '">' + md.renderInline(m[5]) + '</span></td></tr>');
        } else if (ln.trim() || !rows.length) {
          flush();
          out.push(ln);
        }
      });
      flush();
      src = out.join('\n');
    }
    if (breaks) src = lenient(src);
    var body = md.render(src);
    body = body.replace(/<!--mdr-tr-(\d+)-->/g, function (_, i) { return tables[+i]; });
    body = body.replace(/<!--[\s\S]*?-->/g, '');
    var used = {};
    body = body.replace(/<h([1-6])>([\s\S]*?)<\/h\1>/g, function (_, l, inner) {
      return '<h' + l + ' id="' + esc(slugify(unescape(md, inner.replace(/<[^>]+>/g, '')), used)) + '">' + inner + '</h' + l + '>';
    });
    body = body.replace(/<li>\[( |x|X)\] /g, function (_, c) {
      return '<li class="task"><input type="checkbox" disabled' + (c !== ' ' ? ' checked' : '') + '>';
    });
    if (/href="#[^"]/.test(body)) body = '<button id="mdr-volver" type="button" hidden></button>\n' + body;
    return body;
  }

  var api = { pintar: pintar, lenient: lenient, slugify: slugify, transcriptCfg: transcriptCfg };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  raiz.mdrLector = api;
})(typeof window !== 'undefined' ? window : this);
