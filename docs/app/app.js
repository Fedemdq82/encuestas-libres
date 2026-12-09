/* Encuestas Libres · app del piloto de San Miguel de Tucumán.
 *
 * Sin dependencias ni compilación: HTML + JS que GitHub Pages sirve tal cual.
 * Pantallas (por la dirección después del #):
 *   #/                     inicio con la lista de normas
 *   #/n/<id>               ficha de la norma, con citas del Boletín Oficial
 *   #/n/<id>/preguntas     cuestionario de conocimiento (3 preguntas)
 *   #/n/<id>/opinar        encuesta de opinión (no validada)
 *   #/n/<id>/resultados    resultados agregados (solo después de opinar)
 *   #/como-funciona        transparencia: fuentes, qué se guarda, código
 *
 * Datos personales: ninguno. Cada celular genera un número al azar
 * ("participante") que solo sirve para que una misma persona no cuente dos
 * veces y pueda cambiar su respuesta. No se pide nombre, DNI, mail ni ubicación.
 */
(function () {
  'use strict';

  var SERVIDOR = ((window.EL_CONFIG || {}).servidor || '').trim();
  var MODO_PRUEBA = !SERVIDOR;
  var CLAVE = 'encuestas-libres:piloto:v1';
  var REPO = 'https://github.com/fedemdq82/encuestas-libres';

  var OPINIONES = [
    { v: 'a_favor', label: 'Estoy de acuerdo', corto: 'De acuerdo', color: '#1F4E8C', cls: 'c1' },
    { v: 'en_contra', label: 'No estoy de acuerdo', corto: 'En desacuerdo', color: '#B5591F', cls: 'c2' },
    { v: 'sin_posicion', label: 'No tengo una posición', corto: 'Sin posición', color: '#7A7F87', cls: 'c3' }
  ];
  var BANDAS = [
    { v: 'alta', label: 'Acertaron las 3 preguntas' },
    { v: 'media', label: 'Acertaron 2' },
    { v: 'baja', label: 'Acertaron 0 o 1' },
    { v: 'sin_cuestionario', label: 'No hicieron el cuestionario' }
  ];

  var app = document.getElementById('app');
  var normas = [];
  var porId = {};
  var resultadosCache = null;   // {normas: {id: agregado}, actualizado}
  var cuestionario = null;      // estado del cuestionario en curso

  // ---------- almacenamiento local (solo en este celular) ----------
  function leerLocal() {
    try { return JSON.parse(localStorage.getItem(CLAVE)) || {}; } catch (e) { return {}; }
  }
  function guardarLocal(d) { try { localStorage.setItem(CLAVE, JSON.stringify(d)); } catch (e) { /* modo privado */ } }
  function local() {
    var d = leerLocal();
    if (!d.participante) { d.participante = nuevoId(); guardarLocal(d); }
    d.respuestas = d.respuestas || {};
    d.cuestionarios = d.cuestionarios || {};
    return d;
  }
  function nuevoId() {
    if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
    var b = new Uint8Array(16); (window.crypto || window.msCrypto).getRandomValues(b);
    b[6] = (b[6] & 15) | 64; b[8] = (b[8] & 63) | 128;
    var h = Array.prototype.map.call(b, function (x) { return (x + 256).toString(16).slice(1); }).join('');
    return h.slice(0, 8) + '-' + h.slice(8, 12) + '-' + h.slice(12, 16) + '-' + h.slice(16, 20) + '-' + h.slice(20);
  }

  // ---------- servidor (Google Apps Script) ----------
  function banda(aciertos, preguntas) {
    if (!preguntas) return 'sin_cuestionario';
    if (aciertos >= preguntas) return 'alta';
    if (aciertos / preguntas >= 0.5) return 'media';
    return 'baja';
  }
  function enviar(normaId, r) {
    var d = local();
    var cuerpo = {
      norma: normaId, participante: d.participante, opinion: r.opinion,
      aciertos: r.aciertos, preguntas: r.preguntas, version: 1
    };
    if (MODO_PRUEBA) return Promise.resolve(null);
    // text/plain evita el "preflight" de CORS, que Apps Script no responde.
    return fetch(SERVIDOR, { method: 'POST', body: JSON.stringify(cuerpo), headers: { 'Content-Type': 'text/plain;charset=utf-8' } })
      .then(function (res) { return res.json(); })
      .then(function (j) {
        if (!j || !j.ok) throw new Error((j && j.error) || 'El servidor no aceptó la respuesta');
        var dd = local(); if (dd.respuestas[normaId]) { dd.respuestas[normaId].enviada = true; guardarLocal(dd); }
        resultadosCache = null;
        return j;
      });
  }
  function traerResultados(forzar) {
    if (MODO_PRUEBA) return Promise.resolve(null);
    if (resultadosCache && !forzar) return Promise.resolve(resultadosCache);
    return fetch(SERVIDOR + (SERVIDOR.indexOf('?') < 0 ? '?' : '&') + 'accion=resultados')
      .then(function (res) { return res.json(); })
      .then(function (j) { if (!j || !j.ok) throw new Error('Sin resultados'); resultadosCache = j; return j; });
  }
  function reenviarPendientes() {
    if (MODO_PRUEBA) return;
    var d = local();
    Object.keys(d.respuestas).forEach(function (id) {
      if (!d.respuestas[id].enviada && porId[id]) enviar(id, d.respuestas[id]).catch(function () {});
    });
  }

  // ---------- utilidades ----------
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function fecha(iso) {
    if (!iso) return '';
    var p = iso.slice(0, 10).split('-');
    return Number(p[2]) + '/' + Number(p[1]) + '/' + p[0];
  }
  function mezclar(lista) {
    var a = lista.slice();
    for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t; }
    return a;
  }
  function numeroNorma(n) {
    var t = n.fuente.titulo_oficial || '';
    var m = /N[°º]\s*([\d.\/]+(?:\/\d+)?)/.exec(t);
    var num = m ? m[1] : '';
    if (n.fuente.tipo === 'Ley' && /^\d{4,}$/.test(num)) num = num.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
    return n.fuente.tipo + (num ? ' ' + num : '');
  }
  function citaHTML(cita, n) {
    if (!cita) return '';
    return '<details class="cita"><summary>Ver qué dice el texto oficial</summary><blockquote>«' + esc(cita) +
      '»<footer>' + esc(numeroNorma(n)) + ' · Boletín Oficial de Tucumán, ' + esc(fecha(n.fuente.publicado)) + '</footer></blockquote></details>';
  }
  function barra(opts) {
    opts = opts || {};
    var izq = opts.volver ? '<a class="volver" href="' + opts.volver + '">← ' + esc(opts.volverTexto || 'Volver') + '</a>'
      : '<a class="marca" href="#/">Encuestas Libres</a>';
    return '<header class="barra">' + izq + '<span class="espacio"></span><a class="ayuda" href="#/como-funciona">Cómo funciona</a></header>';
  }
  function avisoModo() {
    if (!MODO_PRUEBA) return '';
    return '<div class="tarjeta alerta"><p><strong>Modo prueba.</strong> Todavía no hay planilla conectada: tus respuestas quedan solo en este celular y no se suman a las de otras personas.</p></div>';
  }
  function pie(html) { return '<div class="pie-fijo"><div class="adentro">' + html + '</div></div>'; }
  function pintar(html, titulo) {
    app.innerHTML = html;
    document.title = (titulo ? titulo + ' · ' : '') + 'Encuestas Libres';
    window.scrollTo(0, 0);
    var h = app.querySelector('h1'); if (h) { h.setAttribute('tabindex', '-1'); h.focus({ preventScroll: true }); }
  }

  // ---------- pantallas ----------
  function inicio() {
    var d = local();
    var hechas = normas.filter(function (n) { return d.respuestas[n.id]; }).length;
    var items = normas.map(function (n) {
      var r = d.respuestas[n.id];
      var estado = r ? '<span class="chip ok">Ya opinaste ✓</span>' : '';
      return '<li><a class="norma-link" href="#/n/' + esc(n.id) + '">' +
        '<div class="chips"><span class="chip">' + esc(n.tema) + '</span>' + estado + '</div>' +
        '<span class="t">' + esc(n.titulo) + '</span>' +
        '<span class="meta">' + esc(numeroNorma(n)) + ' · publicada el ' + esc(fecha(n.fuente.publicado)) + '</span></a></li>';
    }).join('');
    pintar(barra() +
      '<main>' +
      '<div class="chips"><span class="chip">Piloto · San Miguel de Tucumán</span><span class="chip aviso">Encuesta no validada</span></div>' +
      '<h1>¿Qué dicen las normas nuevas de Tucumán? ¿Qué opinás?</h1>' +
      '<p>Elegí una. Te contamos qué dice en palabras simples, con el texto oficial a mano. Después respondés 3 preguntas cortas para ver si se entendió y das tu opinión.</p>' +
      avisoModo() +
      '<p class="chico">' + hechas + ' de ' + normas.length + ' respondidas en este celular.</p>' +
      '<ul class="lista-normas">' + items + '</ul>' +
      '<div class="tarjeta nota"><p class="chico">No pedimos tu nombre ni tu DNI. Por eso esta encuesta <strong>no es representativa</strong>: muestra lo que opinan quienes la respondieron. La validación de identidad llega en una etapa siguiente.</p>' +
      '<a href="#/como-funciona">Cómo armamos las fichas y qué guardamos →</a></div>' +
      '</main>', 'Piloto Tucumán');
  }

  function ficha(n) {
    var d = local();
    var r = d.respuestas[n.id];
    var puntos = n.puntos.map(function (p) { return '<li><span>' + esc(p.texto) + '</span>' + citaHTML(p.cita, n) + '</li>'; }).join('');
    function bloque(rot, b) {
      if (!b) return '';
      return '<div class="bloque"><div class="rotulo">' + esc(rot) + '</div><p>' + esc(b.texto) + '</p>' + citaHTML(b.cita, n) + '</div>';
    }
    var revision = n.revisada ? '<span class="chip ok">Revisada por una persona</span>'
      : '<span class="chip aviso">Borrador: falta revisión humana</span>';
    var expertos = (n.revision_experta || []).map(function (q) { return '<li>' + esc(q) + '</li>'; }).join('');
    var acciones = r
      ? '<a class="boton principal" href="#/n/' + esc(n.id) + '/resultados">Ver resultados</a>' +
        '<a class="boton texto" href="#/n/' + esc(n.id) + '/opinar">Cambiar mi opinión</a>'
      : '<a class="boton principal" href="#/n/' + esc(n.id) + '/preguntas">Responder 3 preguntas y opinar</a>' +
        '<a class="boton texto" href="#/n/' + esc(n.id) + '/opinar">Opinar sin las preguntas</a>';
    pintar(barra({ volver: '#/', volverTexto: 'Todas las normas' }) +
      '<main>' +
      '<div class="chips"><span class="chip">' + esc(n.fuente.jurisdiccion) + '</span><span class="chip">' + esc(numeroNorma(n)) + '</span>' + revision + '</div>' +
      '<h1>' + esc(n.titulo) + '</h1>' +
      '<section class="tarjeta"><h2>Lo esencial</h2><p style="font-size:18px">' + esc(n.resumen.texto) + '</p>' + citaHTML(n.resumen.cita, n) + '</section>' +
      '<section class="tarjeta"><h2>Qué dice</h2><ul class="puntos">' + puntos + '</ul></section>' +
      '<section class="tarjeta">' +
        bloque('A quién afecta', n.a_quien) +
        bloque('Costo', n.costo) +
        bloque('Fundamentos que da el propio documento', n.fundamentos) +
        bloque('Fechas', n.fechas) +
      '</section>' +
      (expertos ? '<section class="tarjeta"><h2>Lo que el documento no responde</h2><p class="chico">Preguntas abiertas para que analicen especialistas de distintas posturas.</p><ul style="margin:0;padding-left:20px;display:flex;flex-direction:column;gap:6px">' + expertos + '</ul></section>' : '') +
      '<section class="tarjeta"><h2>Fuente oficial</h2>' +
        '<p>' + esc(n.fuente.titulo_oficial) + '<br><span class="chico">' + esc(n.fuente.edicion || '') + '</span></p>' +
        '<a href="' + esc(n.fuente.url) + '" target="_blank" rel="noopener">Abrir en el Boletín Oficial de Tucumán ↗</a>' +
        '<details class="texto-completo"><summary>Leer el texto completo acá</summary><pre class="oficial">' + esc(n.fuente.texto) + '</pre></details>' +
        '<p class="chico">Huella del documento descargado (SHA-256), para comprobar que no se modificó:</p><p class="huella">' + esc(n.fuente.sha256 || '') + '</p>' +
      '</section>' +
      '</main>' + pie(acciones), n.titulo);
  }

  function preguntas(n) {
    if (!cuestionario || cuestionario.id !== n.id) cuestionario = { id: n.id, i: 0, elegida: null, aciertos: 0 };
    var c = cuestionario;
    var total = n.preguntas.length;
    if (c.i >= total) return finCuestionario(n);
    var q = n.preguntas[c.i];
    var respondida = c.elegida !== null;
    var progreso = n.preguntas.map(function (_, k) { return '<span class="' + (k < c.i || (k === c.i && respondida) ? 'hecho' : '') + '"></span>'; }).join('');
    var ops = q.opciones.map(function (o, k) {
      var cls = '';
      if (respondida && k === q.correcta) cls = ' bien';
      else if (respondida && k === c.elegida) cls = ' mal';
      return '<button class="opcion' + cls + '" data-k="' + k + '"' + (respondida ? ' disabled' : '') + '>' + esc(o) + '</button>';
    }).join('');
    var devolucion = '';
    if (respondida) {
      var ok = c.elegida === q.correcta;
      devolucion = '<div class="devolucion ' + (ok ? 'bien' : 'mal') + '" role="status"><strong>' + (ok ? '¡Bien!' : 'No es esa. La respuesta es: ' + esc(q.opciones[q.correcta])) + '</strong>' +
        '<blockquote>«' + esc(q.cita) + '»<footer>' + esc(numeroNorma(n)) + ', texto oficial</footer></blockquote></div>';
    }
    var boton = respondida
      ? '<button class="boton principal" id="sig">' + (c.i + 1 < total ? 'Siguiente pregunta' : 'Terminar') + '</button>'
      : '<a class="boton texto" href="#/n/' + esc(n.id) + '/opinar">Saltear e ir a opinar</a>';
    pintar(barra({ volver: '#/n/' + n.id, volverTexto: 'Volver a la ficha' }) +
      '<main>' +
      '<div class="progreso" aria-hidden="true">' + progreso + '</div>' +
      '<div class="nivel">Pregunta ' + (c.i + 1) + ' de ' + total + ' · ' + esc(q.nivel) + '</div>' +
      '<h1>' + esc(q.texto) + '</h1>' +
      '<div class="opciones">' + ops + '</div>' + devolucion +
      '<p class="chico">Estas preguntas no son un examen: sirven para mostrar los resultados según cuánto se conoce la norma. Tu opinión vale uno igual.</p>' +
      '</main>' + pie(boton), 'Preguntas');
    app.querySelectorAll('.opcion').forEach(function (b) {
      b.addEventListener('click', function () {
        c.elegida = Number(b.getAttribute('data-k'));
        if (c.elegida === q.correcta) c.aciertos++;
        preguntas(n);
      });
    });
    var sig = document.getElementById('sig');
    if (sig) sig.addEventListener('click', function () { c.i++; c.elegida = null; preguntas(n); });
  }

  function finCuestionario(n) {
    var c = cuestionario, total = n.preguntas.length;
    var d = local();
    d.cuestionarios[n.id] = { aciertos: c.aciertos, preguntas: total };
    guardarLocal(d);
    var msj = c.aciertos === total ? 'Conocés bien lo que dice esta norma.'
      : c.aciertos >= total / 2 ? 'Conocés lo principal. Si querés, repasá la ficha.'
      : 'Puede servir repasar la ficha antes de opinar, pero no es obligatorio.';
    pintar(barra({ volver: '#/n/' + n.id, volverTexto: 'Volver a la ficha' }) +
      '<main><h1>Acertaste ' + c.aciertos + ' de ' + total + '</h1><p>' + msj + '</p>' +
      '<p class="chico">Tu opinión vale uno, igual que la de cualquier persona. Este resultado solo sirve para mostrar los resultados por grupos.</p></main>' +
      pie('<a class="boton principal" href="#/n/' + esc(n.id) + '/opinar">Dar mi opinión</a>' +
        '<button class="boton texto" id="otra">Volver a hacer las preguntas</button>'), 'Preguntas');
    document.getElementById('otra').addEventListener('click', function () { cuestionario = null; preguntas(n); });
  }

  function opinar(n) {
    var d = local();
    var previa = d.respuestas[n.id];
    var elegida = previa ? previa.opinion : null;
    var orden = mezclar(OPINIONES);   // orden al azar, como en el boceto
    function dibujar(estado) {
      var ops = orden.map(function (o) {
        return '<button class="opcion" data-v="' + o.v + '" aria-pressed="' + (elegida === o.v) + '">' + esc(o.label) + '</button>';
      }).join('');
      var cu = d.cuestionarios[n.id];
      var nota = cu ? 'Va junto con tu resultado de las preguntas (' + cu.aciertos + ' de ' + cu.preguntas + ').'
        : 'No hiciste las preguntas: tu opinión cuenta igual, en el grupo "no hicieron el cuestionario".';
      pintar(barra({ volver: '#/n/' + n.id, volverTexto: 'Volver a la ficha' }) +
        '<main>' +
        '<div class="chips"><span class="chip">' + esc(numeroNorma(n)) + '</span><span class="chip aviso">No validada</span></div>' +
        '<h1>' + esc(n.pregunta) + '</h1>' +
        '<p class="muted">' + esc(n.titulo) + '</p>' +
        '<div class="opciones" role="group" aria-label="Tu opinión">' + ops + '</div>' +
        '<p class="chico">' + esc(nota) + ' Las opciones aparecen en orden al azar. ' + (previa ? 'Ya habías opinado: si elegís otra cosa, se reemplaza.' : 'Después podés cambiarla desde este mismo celular.') + '</p>' +
        (estado ? '<div class="tarjeta alerta" role="alert"><p>' + esc(estado) + '</p></div>' : '') +
        avisoModo() +
        '</main>' + pie('<button class="boton principal" id="enviar"' + (elegida ? '' : ' disabled') + '>Enviar mi opinión</button>'), 'Opinar');
      app.querySelectorAll('.opcion').forEach(function (b) {
        b.addEventListener('click', function () { elegida = b.getAttribute('data-v'); dibujar(); });
      });
      document.getElementById('enviar').addEventListener('click', function (ev) {
        if (!elegida) return;
        ev.target.disabled = true; ev.target.textContent = 'Enviando…';
        var cu2 = d.cuestionarios[n.id] || { aciertos: 0, preguntas: 0 };
        var r = { opinion: elegida, aciertos: cu2.aciertos, preguntas: cu2.preguntas, fecha: new Date().toISOString(), enviada: MODO_PRUEBA };
        var dd = local(); dd.respuestas[n.id] = r; guardarLocal(dd);
        enviar(n.id, r).then(function () { location.hash = '#/n/' + n.id + '/resultados'; })
          .catch(function () {
            dibujar('No pudimos enviar tu opinión (¿sin señal?). Quedó guardada en este celular y se va a mandar sola la próxima vez que abras la app. También podés tocar "Enviar" de nuevo.');
          });
      });
    }
    dibujar();
  }

  function resultados(n) {
    var d = local();
    var r = d.respuestas[n.id];
    if (!r) { location.replace('#/n/' + n.id + '/opinar'); return; }
    var mia = OPINIONES.filter(function (o) { return o.v === r.opinion; })[0];
    var cabeza = barra({ volver: '#/', volverTexto: 'Todas las normas' }) + '<main>' +
      '<div class="chips"><span class="chip">' + esc(numeroNorma(n)) + '</span><span class="chip aviso">Encuesta no validada</span></div>' +
      '<h1>Resultados</h1><p class="muted">' + esc(n.titulo) + '</p>' +
      '<div class="tarjeta nota"><p>Tu opinión: <strong>' + esc(mia ? mia.label : r.opinion) + '</strong>' + (r.enviada ? '' : ' <span class="chico">(pendiente de envío)</span>') + '</p></div>';
    var cola = '<div class="tarjeta"><p class="chico">Estos números muestran lo que opinan quienes respondieron, no lo que opina todo Tucumán. ' +
      'Como no validamos identidad, alguien podría responder desde varios celulares. Cada respuesta vale uno; los grupos solo separan los resultados.</p></div>' +
      '</main>' + pie('<a class="boton secundario" href="#/">Ver otras normas</a><a class="boton texto" href="#/n/' + esc(n.id) + '/opinar">Cambiar mi opinión</a>');
    if (MODO_PRUEBA) {
      pintar(cabeza + avisoModo() + '<div class="tarjeta"><p>Cuando se conecte la planilla, acá vas a ver cuántas personas opinaron y qué eligieron, en total y según cómo les fue en las preguntas.</p></div>' + cola, 'Resultados');
      return;
    }
    pintar(cabeza + '<p class="cargando">Buscando resultados…</p>' + cola, 'Resultados');
    traerResultados(true).then(function (j) {
      var a = (j.normas || {})[n.id] || { total: 0, opiniones: {}, por_banda: {} };
      var html = '<section class="tarjeta"><h2>Todas las respuestas · ' + a.total + '</h2><div class="barras">' +
        OPINIONES.map(function (o) {
          var k = (a.opiniones || {})[o.v] || 0, pc = a.total ? Math.round(100 * k / a.total) : 0;
          return '<div class="barra-fila"><div class="eti"><span>' + esc(o.label) + '</span><b>' + pc + ' %</b></div>' +
            '<div class="pista"><i class="' + o.cls + '" style="width:' + pc + '%"></i></div><span class="chico">' + k + (k === 1 ? ' persona' : ' personas') + '</span></div>';
        }).join('') + '</div></section>';
      var grupos = BANDAS.map(function (b) {
        var g = (a.por_banda || {})[b.v]; if (!g || !g.total) return '';
        var seg = OPINIONES.map(function (o) { var k = g[o.v] || 0; return '<i style="width:' + (100 * k / g.total) + '%;background:' + o.color + '"></i>'; }).join('');
        var txt = OPINIONES.map(function (o) { return o.corto + ' ' + Math.round(100 * (g[o.v] || 0) / g.total) + ' %'; }).join(' · ');
        return '<div class="grupo"><div class="eti"><strong>' + esc(b.label) + '</strong> <span class="chico">(' + g.total + ')</span></div>' +
          '<div class="apilada" role="img" aria-label="' + esc(txt) + '">' + seg + '</div><span class="chico">' + esc(txt) + '</span></div>';
      }).join('');
      if (grupos) {
        html += '<section class="tarjeta"><h2>Según cómo les fue en las preguntas</h2>' +
          '<div class="leyenda">' + OPINIONES.map(function (o) { return '<span style="--c:' + o.color + '">' + esc(o.corto) + '</span>'; }).join('') + '</div>' + grupos + '</section>';
      }
      var carg = app.querySelector('.cargando'); if (carg) carg.outerHTML = html;
    }).catch(function () {
      var carg = app.querySelector('.cargando');
      if (carg) carg.outerHTML = '<div class="tarjeta alerta"><p>No pudimos traer los resultados ahora. Probá de nuevo en un rato.</p></div>';
    });
  }

  function comoFunciona() {
    var d = local();
    var lista = normas.map(function (n) {
      return '<li><a href="' + esc(n.fuente.url) + '" target="_blank" rel="noopener">' + esc(n.fuente.titulo_oficial) + '</a></li>';
    }).join('');
    pintar(barra({ volver: '#/', volverTexto: 'Inicio' }) +
      '<main><h1>Cómo funciona</h1>' +
      '<section class="tarjeta"><h2>De dónde salen las fichas</h2>' +
        '<p>Un programa descarga todos los días el Boletín Oficial de Tucumán y guarda cada documento con su huella digital. Las fichas las redacta una inteligencia artificial (Claude) con reglas públicas: cada afirmación lleva una cita del texto oficial, sin adjetivos que opinen, y si el documento no dice algo, la ficha lo aclara.</p>' +
        '<p>Antes de publicar, un control automático comprueba que <strong>cada cita aparezca tal cual</strong> en el documento oficial. Si una no aparece, la ficha no se publica. Después una persona revisa cada ficha; mientras no la revisó, la ficha lo dice.</p>' +
        '<p class="chico">Normas de este piloto:</p><ul class="chico" style="margin:0;padding-left:20px">' + lista + '</ul>' +
      '</section>' +
      '<section class="tarjeta"><h2>Qué guardamos</h2>' +
        '<p>Por cada respuesta: la norma, tu opinión, cuántas preguntas acertaste, la fecha y un número al azar que generó este celular (para que no cuentes dos veces y puedas cambiar tu respuesta).</p>' +
        '<p><strong>No guardamos</strong> nombre, DNI, teléfono, mail, ubicación ni dirección IP.</p>' +
        '<p class="chico">Número al azar de este celular: <span class="huella">' + esc(d.participante) + '</span></p>' +
        '<button class="boton secundario" id="borrar">Borrar mis respuestas de este celular</button>' +
      '</section>' +
      '<section class="tarjeta"><h2>Por qué dice "no validada"</h2>' +
        '<p>Para que una encuesta represente a la gente hay que comprobar que cada persona vota una sola vez. Eso se hace validando la identidad con el DNI, que llega en una etapa siguiente. Mientras tanto, los resultados muestran solo lo que opinan quienes respondieron.</p>' +
      '</section>' +
      '<section class="tarjeta"><h2>Código abierto y costos</h2>' +
        '<p>Todo el código es público y cualquiera puede revisarlo: <a href="' + REPO + '" target="_blank" rel="noopener">github.com/fedemdq82/encuestas-libres</a>. Licencia AGPL-3.0; textos y datos, CC BY-SA 4.0.</p>' +
        '<p>La app se publica gratis en GitHub Pages y las respuestas se guardan en una planilla de Google, también gratis.</p>' +
      '</section>' +
      '</main>', 'Cómo funciona');
    var borrar = document.getElementById('borrar'), seguro = false;
    borrar.addEventListener('click', function () {
      // Confirmación en dos toques (los cuadros de confirm() no andan en todos lados).
      if (!seguro) { seguro = true; borrar.textContent = 'Tocá de nuevo para borrar. Las ya enviadas siguen contando.'; return; }
      try { localStorage.removeItem(CLAVE); } catch (e) { /* sin almacenamiento */ }
      resultadosCache = null; location.hash = '#/';
    });
  }

  function noEncontrada() {
    pintar(barra() + '<main><h1>No encontramos esa página</h1><a class="boton secundario" href="#/">Ir al inicio</a></main>');
  }

  // ---------- navegación ----------
  function ruta() {
    var h = location.hash.replace(/^#\/?/, '');
    var p = h.split('/');
    if (!h) return inicio();
    if (p[0] === 'como-funciona') return comoFunciona();
    if (p[0] === 'n' && porId[p[1]]) {
      var n = porId[p[1]];
      if (!p[2]) return ficha(n);
      if (p[2] === 'preguntas') { if (!cuestionario || cuestionario.id !== n.id || cuestionario.i >= n.preguntas.length) cuestionario = null; return preguntas(n); }
      if (p[2] === 'opinar') return opinar(n);
      if (p[2] === 'resultados') return resultados(n);
    }
    noEncontrada();
  }

  fetch('datos/normas.json', { cache: 'no-cache' })
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (j) {
      normas = j.normas || [];
      normas.forEach(function (n) { porId[n.id] = n; });
      window.addEventListener('hashchange', ruta);
      ruta();
      reenviarPendientes();
    })
    .catch(function () {
      app.innerHTML = '<p class="cargando">No se pudieron cargar las normas. Revisá la conexión y volvé a abrir la página.</p>';
    });
})();
