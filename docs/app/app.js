/* Lupa Ciudadana · app del piloto de San Miguel de Tucumán.
 *
 * Sin dependencias ni compilación: HTML + JS que GitHub Pages sirve tal cual.
 * Pantallas (por la dirección después del #):
 *   #/ (o #/donde)         inicio: ¿Sobre qué querés opinar? (municipio, provincia, país)
 *   #/menu                 ¿Qué querés ver? (3 botones) para el lugar elegido
 *   #/vivos                Se está por decidir: proyectos sin votar y DNU
 *   #/decidido             Ya decidido: fichas de normas publicadas
 *   #/n/<id>               ficha de la norma, con citas del Boletín Oficial
 *   #/n/<id>/preguntas     cuestionario de conocimiento (3 preguntas)
 *   #/n/<id>/opinar        encuesta de opinión (no validada)
 *   #/n/<id>/resultados    resultados agregados (solo después de opinar)
 *   #/como-funciona        transparencia: fuentes, qué se guarda, código
 *   #/estado               última actualización de los datos y problemas que detectó el guardián
 *   #/agenda               agenda ciudadana: proyectos presentados y prioridades (provisorio)
 *   #/agenda/p/<id>        un proyecto: datos del expediente, costo y "lo quiero / propongo pagarlo así"
 *   #/agenda/ranking       lista de prioridades por tema
 *   #/agenda/iniciativa    iniciativa popular y enlace a la Cámara Nacional Electoral
 *
 * Datos personales: ninguno. Cada celular genera un número al azar
 * ("participante") que solo sirve para que una misma persona no cuente dos
 * veces y pueda cambiar su respuesta. No se pide nombre, DNI, mail ni ubicación.
 */
(function () {
  'use strict';

  var SERVIDOR = ((window.EL_CONFIG || {}).servidor || '').trim();
  var MODO_PRUEBA = !SERVIDOR;
  // Clave con el nombre anterior a propósito: así nadie pierde sus respuestas guardadas.
  var CLAVE = 'encuestas-libres:piloto:v1';
  var REPO = 'https://github.com/fedemdq82/lupa-ciudadana';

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
    var m = /N[°º]\s*([\d.\/]+(?:\/\d+)?)/.exec(t) || /^(?:Ley|Decreto|Resoluci[oó]n|Disposici[oó]n)\s+([\d.\/]+)/i.exec(t);
    var num = m ? m[1] : '';
    if (n.fuente.tipo === 'Ley' && /^\d{4,}$/.test(num)) num = num.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
    return n.fuente.tipo + (num ? ' ' + num : '');
  }
  function citaHTML(cita, n) {
    if (!cita) return '';
    return '<details class="cita"><summary>Ver qué dice el texto oficial</summary><blockquote>«' + esc(cita) +
      '»<footer>' + esc(numeroNorma(n)) + ' · Boletín Oficial ' + (nivelDe(n) === 'nacional' ? 'de la Nación' : 'de Tucumán') + ', ' + esc(fecha(n.fuente.publicado)) + '</footer></blockquote></details>';
  }
  function barra(opts) {
    opts = opts || {};
    var izq = opts.volver ? '<a class="volver" href="' + opts.volver + '">← ' + esc(opts.volverTexto || 'Volver') + '</a>'
      : '<a class="marca" href="#/">Lupa Ciudadana</a>';
    return '<header class="barra">' + izq + '<span class="espacio"></span><a class="ayuda" href="#/como-funciona">Cómo funciona</a></header>';
  }
  function avisoModo() {
    if (!MODO_PRUEBA) return '';
    return '<div class="tarjeta alerta"><p><strong>Modo prueba.</strong> Todavía no hay planilla conectada: tus respuestas quedan solo en este celular y no se suman a las de otras personas.</p></div>';
  }
  function pie(html) { return '<div class="pie-fijo"><div class="adentro">' + html + '</div></div>'; }
  function pintar(html, titulo) {
    app.innerHTML = html;
    document.title = (titulo ? titulo + ' · ' : '') + 'Lupa Ciudadana';
    window.scrollTo(0, 0);
    var h = app.querySelector('h1'); if (h) { h.setAttribute('tabindex', '-1'); h.focus({ preventScroll: true }); }
  }

  // ---------- buscador simple: un cuadro, filtra mientras escribís ----------
  // Busca en lo que ya está en pantalla (que es solo lo del lugar elegido), sin
  // distinguir acentos ni mayúsculas. Los renglones con data-buscable se filtran;
  // los que tienen data-extra están ocultos hasta que una búsqueda los encuentra.
  function buscadorHTML() {
    return '<div class="buscador"><input id="busca" class="campo grande" type="search" inputmode="search" autocomplete="off" placeholder="Buscá una palabra" aria-label="Buscá una palabra">' +
      '<p id="busca-res" class="chico" aria-live="polite"></p></div>';
  }
  function activarBuscador() {
    var campo = document.getElementById('busca'), res = document.getElementById('busca-res'), espera;
    if (!campo) return;
    function filtrar() {
      var q = sinAcentos(campo.value.trim()), n = 0;
      app.querySelectorAll('[data-buscable]').forEach(function (el) {
        // El tema (chip) no cuenta: si no, buscar "club" traería todo el tema "Deporte, clubes y cultura".
        var texto = el.textContent;
        el.querySelectorAll('.chip.tema').forEach(function (c) { texto = texto.replace(c.textContent, ''); });
        var ok = q ? sinAcentos(texto).indexOf(q) >= 0 : !el.hasAttribute('data-extra');
        el.hidden = !ok; if (ok && q) n++;
      });
      // Títulos y desplegables sin resultados se ocultan; con resultados se abren.
      app.querySelectorAll('[data-grupo]').forEach(function (g) {
        var hay = g.querySelector('[data-buscable]:not([hidden])');
        g.hidden = !!q && !hay;
        if (g.tagName === 'DETAILS') g.open = !!q && !!hay;
        var t = g.previousElementSibling;
        if (t && t.hasAttribute('data-titulo')) t.hidden = g.hidden;
      });
      app.querySelectorAll('[data-sin-busqueda]').forEach(function (el) { el.hidden = !!q; });
      res.textContent = !q ? '' : n ? (n === 1 ? 'Encontramos 1.' : 'Encontramos ' + n + '.') : 'No encontramos nada con esa palabra. Probá con otra.';
    }
    campo.addEventListener('input', function () { clearTimeout(espera); espera = setTimeout(filtrar, 150); });
    campo.addEventListener('search', filtrar);
  }

  // ---------- pantallas ----------
  // ---------- selector de jurisdicción (Nación · Provincia · Mi municipio) ----------
  var MUNICIPIOS = ['San Miguel de Tucumán', 'Yerba Buena', 'Tafí Viejo', 'Las Talitas', 'Banda del Río Salí',
    'Alderetes', 'Concepción', 'Aguilares', 'Monteros', 'Famaillá', 'Lules', 'Bella Vista',
    'Juan Bautista Alberdi', 'La Cocha', 'Simoca', 'Tafí del Valle', 'Trancas', 'Graneros', 'Burruyacú'];
  var NIVELES_UI = [
    { v: '', label: 'Todas' },
    { v: 'nacional', label: 'Nación' },
    { v: 'provincial', label: 'Provincia' },
    { v: 'municipal', label: 'Mi municipio' }
  ];
  function eleccion() {
    var e = local().jurisdiccion || {};
    return { nivel: e.nivel || '', municipio: e.municipio || '' };
  }
  function guardarEleccion(e) { var d = local(); d.jurisdiccion = e; guardarLocal(d); }
  function nivelDe(n) {
    var nv = n.fuente.nivel || 'provincial';
    return nv === 'comunal' ? 'municipal' : nv;
  }
  function pasaFiltro(n, e) {
    if (!e.nivel) return true;
    if (nivelDe(n) !== e.nivel) return false;
    return e.nivel !== 'municipal' || (e.municipio && n.fuente.municipio === e.municipio);
  }
  function vacioHTML(e) {
    if (e.nivel === 'municipal' && !e.municipio) return '<div class="tarjeta"><p>Elegí tu municipio para ver sus normas.</p></div>';
    var donde = e.nivel === 'nacional' ? 'nacionales' : e.nivel === 'provincial' ? 'de la Provincia' : 'de ' + esc(e.municipio);
    return '<div class="tarjeta"><p>Todavía no hay fichas de normas ' + donde + '. ' +
      (e.nivel === 'municipal' ? 'Las sumamos cuando el municipio publique decretos u ordenanzas en el Boletín Oficial.' : 'Las sumamos en las próximas semanas.') +
      '</p><a class="boton secundario" href="#/donde">Elegir otro lugar</a></div>';
  }

  // ---------- "Ya decidido" vs "Todavía se puede cambiar" ----------
  // Las normas del Boletín ya están aprobadas y publicadas: opinar no las cambia (sirve de termómetro).
  // Lo que todavía se puede influir son los proyectos sin votar y los DNU, que el Congreso puede rechazar.
  function esDNU(n) {
    // Solo por el título oficial: los considerandos de otras normas suelen citar DNU viejos.
    return /necesidad y urgencia|\bDNU\b/i.test(n.fuente.titulo_oficial || '');
  }
  function estadoNorma(n) {
    if (esDNU(n)) return { chip: '<span class="chip vivo">Ya rige, pero el Congreso puede rechazarlo</span>',
      titulo: 'Ya rige, pero todavía se puede cambiar',
      texto: 'Es un decreto de necesidad y urgencia: el Presidente lo firmó y ya se aplica, pero el Congreso puede rechazarlo. Si las dos cámaras lo rechazan, deja de valer. Tu opinión llega a tiempo.' };
    var quien = nivelDe(n) === 'nacional' ? 'el Gobierno nacional o el Congreso' : nivelDe(n) === 'provincial' ? 'el Gobierno de la Provincia o la Legislatura' : 'el municipio o el Concejo Deliberante';
    return { chip: '<span class="chip">Ya decidida</span>',
      titulo: 'Esto ya está decidido',
      texto: 'Ya se aprobó y se publicó en el Boletín Oficial. Tu opinión no la cambia: sirve para que se sepa qué piensa la gente. Para cambiarla, ' + quien + ' tendría que sacar una norma nueva.' };
  }
  function jurAgenda(nivel) { return nivel === 'nacional' ? 'Nación' : nivel === 'provincial' ? 'Tucumán' : ''; }
  var DNU_TXT = /necesidad y urgencia|\bDNU\b/i;
  var ORDEN_ESTADO = { 'Con dictamen': 0, 'En comisión': 1, 'Presentado': 2 };
  function proyectosVivos(e) {
    // Los que están más cerca de votarse primero (con dictamen), después los más nuevos.
    if (e.nivel === 'municipal') return [];
    var j = jurAgenda(e.nivel);
    return agenda.proyectos.filter(function (p) { return !j || p.jurisdiccion === j; })
      .slice().sort(function (a, b) {
        var oa = ORDEN_ESTADO[a.estado] == null ? 3 : ORDEN_ESTADO[a.estado], ob = ORDEN_ESTADO[b.estado] == null ? 3 : ORDEN_ESTADO[b.estado];
        // Los que buscan anular o revisar un DNU van primero: el DNU ya rige y el Congreso puede tirarlo abajo.
        var da = DNU_TXT.test(a.titulo) ? 0 : 1, db = DNU_TXT.test(b.titulo) ? 0 : 1;
        return da - db || oa - ob || (b.ingreso || '').localeCompare(a.ingreso || '');
      });
  }
  // Tema "de la vida diaria" (config/temas_cotidianos.yaml): lo asigna un
  // programa por palabras del título, sin IA.
  function infoCot(k) { return (agenda && agenda.cotidianos && agenda.cotidianos[k]) || null; }
  function chipCot(p) {
    var c = infoCot(p.cotidiano);
    return c ? '<span class="chip tema">' + c.icono + ' ' + esc(c.nombre) + '</span>' : '';
  }
  // Botones "¿Qué te interesa?" con los temas que tienen proyectos en `lista`.
  function filtroCotHTML(lista, actual) {
    if (!agenda || !agenda.cotidianos) return '';
    var cuenta = {};
    lista.forEach(function (p) { cuenta[p.cotidiano] = (cuenta[p.cotidiano] || 0) + 1; });
    var botones = Object.keys(agenda.cotidianos).filter(function (k) { return cuenta[k]; }).map(function (k) {
      var c = agenda.cotidianos[k];
      return '<button class="chip-boton" data-cot="' + esc(k) + '" aria-pressed="' + (k === actual) + '"><span aria-hidden="true">' + c.icono + '</span> ' + esc(c.nombre) + ' <span class="cuenta">' + cuenta[k] + '</span></button>';
    }).join('');
    return '<div class="filtro-cot" data-sin-busqueda><p class="rotulo-filtro">¿Qué te interesa?</p><div class="chips cot">' +
      '<button class="chip-boton" data-cot="" aria-pressed="' + (!actual) + '">Todos <span class="cuenta">' + lista.length + '</span></button>' + botones + '</div></div>';
  }
  var temaVivo = '';
  var MAX_VIVOS_TEMA = 20;
  function vivosHTML(e) {
    if (e.nivel === 'municipal') {
      return '<div class="tarjeta"><p>Todavía no traemos los proyectos del Concejo Deliberante' + (e.municipio ? ' de ' + esc(e.municipio) : '') +
        '. Los vamos a sumar: es donde más cerca estás de la decisión.</p></div>';
    }
    if (!agenda) return '<p class="cargando chico">Cargando proyectos…</p>';
    var todos = proyectosVivos(e);
    if (temaVivo && !todos.some(function (p) { return p.cotidiano === temaVivo; })) temaVivo = '';
    var lista = temaVivo ? todos.filter(function (p) { return p.cotidiano === temaVivo; }) : todos;
    var tope = temaVivo ? MAX_VIVOS_TEMA : 3;
    var filas = lista.map(function (p, i) {
      return '<li data-buscable' + (i >= tope ? ' data-extra hidden' : '') + '><a class="norma-link" href="#/agenda/p/' + esc(p.id) + '"><div class="chips">' + chipCot(p) + '<span class="chip vivo">Sin votar</span><span class="chip">' +
        esc(p.jurisdiccion === 'Nación' ? 'Nación · ' + (p.camara === 'Senado' ? 'Senado' : 'Diputados') : 'Legislatura de Tucumán') + '</span><span class="chip">' + esc(p.estado) + '</span></div>' +
        '<span class="t" style="font-size:16px">' + esc(corto(legible(p.titulo), 120)) + '</span>' +
        '<span class="meta">Expte. ' + esc(p.expediente) + ' · ingresó el ' + esc(fecha(p.ingreso)) + '</span></a></li>';
    }).join('');
    var c = infoCot(temaVivo);
    return filtroCotHTML(todos, temaVivo) +
      (c ? '<p class="chico" data-sin-busqueda>' + lista.length + ' proyectos sin votar sobre ' + c.icono + ' ' + esc(c.nombre.toLowerCase()) + '. El tema lo pone un programa leyendo el título: puede equivocarse.</p>' : '') +
      '<ul class="lista-normas" data-grupo>' + filas + '</ul>' +
      (temaVivo && lista.length > tope ? '<button class="boton secundario" id="ver-mas-vivos" data-sin-busqueda>Ver los ' + lista.length + '</button>' : '') +
      '<a class="boton principal" data-sin-busqueda href="#/agenda">Ver los ' + todos.length + ' proyectos sin votar y elegir prioridades</a>' +
      '<a class="boton secundario" data-sin-busqueda href="#/agenda/ranking">Ver qué temas quiere la gente y cuántas firmas faltan</a>';
  }
  function activarVivos(el) {
    el.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-cot]');
      if (b) {
        temaVivo = b.getAttribute('data-cot');
        el.innerHTML = vivosHTML(eleccion());
        var c = document.getElementById('busca'); if (c && c.value) c.dispatchEvent(new Event('search'));
        return;
      }
      if (ev.target.closest('#ver-mas-vivos')) {
        el.querySelectorAll('[data-extra]').forEach(function (x) { x.removeAttribute('data-extra'); x.hidden = false; });
        ev.target.closest('#ver-mas-vivos').remove();
      }
    });
  }

  // ---------- navegación para "Doña Rosa": 1) ¿de dónde? 2) ¿qué querés ver? ----------
  function elegida(e) { return e.nivel === 'nacional' || e.nivel === 'provincial' || (e.nivel === 'municipal' && !!e.municipio); }
  function nombreLugar(e) {
    return e.nivel === 'nacional' ? 'El país' : e.nivel === 'provincial' ? 'Provincia de Tucumán' : 'Municipio de ' + e.municipio;
  }
  function botonGrande(href, icono, titulo, frase, extra) {
    return '<a class="boton-grande" href="' + href + '"' + (extra || '') + '><span class="icono" aria-hidden="true">' + icono + '</span>' +
      '<span class="textos"><span class="titulo">' + titulo + '</span><span class="frase">' + frase + '</span></span>' +
      '<span class="flecha" aria-hidden="true">›</span></a>';
  }
  function filaNorma(n) {
    var r = local().respuestas[n.id];
    return '<li data-buscable><a class="norma-link" href="#/n/' + esc(n.id) + '">' +
      '<div class="chips">' + estadoNorma(n).chip + '<span class="chip">' + esc(n.fuente.jurisdiccion) + '</span><span class="chip">' + esc(n.tema) + '</span>' +
      (r ? '<span class="chip ok">Ya opinaste ✓</span>' : '') + '</div>' +
      '<span class="t">' + esc(n.titulo) + '</span>' +
      '<span class="meta">' + esc(numeroNorma(n)) + ' · publicada el ' + esc(fecha(n.fuente.publicado)) + '</span></a></li>';
  }
  function ponerEstado() {
    cargarEstado().then(function (est) {
      var el = document.getElementById('estado-datos');
      if (el) el.innerHTML = lineaEstado(est);
    });
  }
  function pieNota() {
    return '<div id="estado-datos"></div>' +
      '<div class="tarjeta nota"><p class="chico">No pedimos tu nombre ni tu DNI. Por eso esta encuesta <strong>no es representativa</strong>: muestra lo que opinan quienes la respondieron.</p>' +
      '<a href="#/como-funciona">Cómo funciona y qué guardamos →</a></div>';
  }

  // La pantalla inicial es siempre la elección del lugar; el menú vive en #/menu.
  function inicio() { pantallaDonde(); }

  // Pantalla 1: ¿Sobre qué querés opinar?
  function pantallaDonde() {
    var e = eleccion();
    var muni = e.nivel === 'municipal'
      // Botones en vez de un <select>: en algunos Android el selector nativo no avisaba el cambio.
      ? '<div class="tarjeta" id="municipios"><p class="etiqueta-grande">¿En qué municipio vivís?</p><div class="grilla-municipios">' +
        MUNICIPIOS.map(function (m) { return '<button class="chip-boton muni" data-muni="' + esc(m) + '" aria-pressed="' + (m === e.municipio) + '">' + esc(m) + '</button>'; }).join('') +
        '</div></div>'
      : '';
    function opcion(nv, icono, titulo, frase) {
      return '<button class="boton-grande" data-nivel="' + nv + '" aria-pressed="' + (e.nivel === nv) + '"><span class="icono" aria-hidden="true">' + icono + '</span>' +
        '<span class="textos"><span class="titulo">' + titulo + '</span><span class="frase">' + frase + '</span></span><span class="flecha" aria-hidden="true">›</span></button>';
    }
    pintar(barra() +
      '<main>' +
      '<div class="chips"><span class="chip">Piloto · Tucumán</span><span class="chip aviso">Encuesta no validada</span></div>' +
      '<h1>¿Sobre qué querés opinar?</h1>' +
      '<div class="botones-grandes">' +
        opcion('municipal', '🏘️', 'Mi municipio', 'Lo que decide tu intendencia o comuna y el Concejo Deliberante') +
        muni +
        opcion('provincial', '🏛️', 'Mi provincia', 'Lo que deciden el Gobierno de Tucumán y la Legislatura') +
        opcion('nacional', '🇦🇷', 'El país', 'Lo que deciden el Gobierno nacional y el Congreso') +
      '</div>' +
      '<p class="chico">Queda guardado en este celular y lo podés cambiar cuando quieras.</p>' +
      pieNota() +
      '</main>', 'Lupa Ciudadana');
    app.querySelectorAll('[data-nivel]').forEach(function (b) {
      b.addEventListener('click', function () {
        var nv = b.getAttribute('data-nivel');
        guardarEleccion({ nivel: nv, municipio: e.municipio });
        agendaFiltro.jur = jurAgenda(nv);
        if (nv === 'municipal') { pantallaDonde(); var lista = document.getElementById('municipios'); if (lista) lista.scrollIntoView({ block: 'start', behavior: 'smooth' }); return; }
        location.hash = '#/menu';
      });
    });
    app.querySelectorAll('[data-muni]').forEach(function (b) {
      b.addEventListener('click', function () {
        guardarEleccion({ nivel: 'municipal', municipio: b.getAttribute('data-muni') });
        location.hash = '#/menu';
      });
    });
    ponerEstado();
  }

  // Pantalla 2: ¿Qué querés ver?
  function pantallaMenu(e) {
    var decididas = normas.filter(function (n) { return pasaFiltro(n, e) && !esDNU(n); }).length;
    var compras = e.nivel === 'provincial' ? 'Qué compra el Gobierno de Tucumán y a cuánto'
      : e.nivel === 'nacional' ? 'Qué compra el Gobierno nacional y a cuánto' : 'Qué compra tu municipio (todavía sin datos)';
    pintar(barra({ volver: '#/', volverTexto: 'Cambiar lugar' }) +
      '<main>' +
      '<div class="lugar"><span class="chip">' + esc(nombreLugar(e)) + '</span> <a href="#/">Cambiar</a></div>' +
      '<h1>¿Qué querés ver?</h1>' +
      '<div class="botones-grandes">' +
        botonGrande('#/vivos', '🗳️', 'Se está por decidir', 'Todavía no se votó. <strong>Tu opinión puede influir.</strong>', ' style="border-color:var(--verde)"') +
        botonGrande('#/decidido', '📜', 'Ya decidido', (decididas ? decididas + (decididas === 1 ? ' norma que ya rige' : ' normas que ya rigen') : 'Normas que ya rigen') + '. Opiná igual.') +
        botonGrande('#/compras', '🧾', '¿En qué gasta el Estado?', compras) +
        (e.nivel !== 'municipal' ? botonGrande(e.nivel === 'provincial' ? '#/congreso/p/TUC' : '#/congreso', '🏛️', 'Qué hace cada legislador',
          e.nivel === 'provincial' ? 'Los senadores y diputados nacionales de Tucumán: qué proyectos firmaron y cómo votaron' : 'Mapa del país: qué proyectos firmó y cómo votó cada senador y diputado') : '') +
      '</div>' +
      pieNota() +
      '</main>', nombreLugar(e));
    ponerEstado();
  }

  // Se está por decidir
  function pantallaVivos() {
    var e = eleccion();
    if (!elegida(e)) return pantallaDonde();
    var dnus = normas.filter(function (n) { return pasaFiltro(n, e) && esDNU(n); });
    pintar(barra({ volver: '#/menu', volverTexto: 'Volver' }) +
      '<main>' +
      '<div class="lugar"><span class="chip">' + esc(nombreLugar(e)) + '</span> <span class="chip vivo">Todavía se puede cambiar</span></div>' +
      '<h1>Se está por decidir</h1>' +
      '<p>Son proyectos que todavía no se votaron. Si opinás ahora, tu opinión llega <strong>antes</strong> de que decidan.</p>' +
      (e.nivel !== 'municipal' ? buscadorHTML() : '') +
      (dnus.length ? '<h2 data-titulo>Decretos que ya rigen pero el Congreso puede rechazar</h2><ul class="lista-normas" data-grupo>' + dnus.map(filaNorma).join('') + '</ul><h2 data-sin-busqueda>Proyectos sin votar</h2>' : '') +
      '<div id="vivos">' + vivosHTML(e) + '</div>' +
      '</main>', 'Se está por decidir');
    activarBuscador();
    if (document.getElementById('vivos')) activarVivos(document.getElementById('vivos'));
    if (!agenda && e.nivel !== 'municipal') cargarAgenda().then(function () {
      var el = document.getElementById('vivos');
      if (el && /^#\/vivos/.test(location.hash)) {
        el.innerHTML = vivosHTML(eleccion());
        var c = document.getElementById('busca'); if (c && c.value) c.dispatchEvent(new Event('search'));
      }
    }).catch(function () {
      var el = document.getElementById('vivos');
      if (el) el.innerHTML = '<a class="boton principal" href="#/agenda">Ver los proyectos sin votar</a>';
    });
  }

  // Ya decidido
  // Normas del Boletín que todavía no tienen ficha: título oficial y enlace.
  // datos/boletin/indice.json dice qué meses hay; cada mes está en su archivo
  // (AAAA-MM.json) y se baja solo el que se mira.
  var indiceBoletin, mesesBoletin = {}, elegidoBoletin = { anio: null, mes: null };
  var NOMBRE_MES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
  function traer(url) {
    return fetch(url, { cache: 'no-cache' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .catch(function () { return null; });
  }
  function cargarIndiceBoletin() {
    if (indiceBoletin !== undefined) return Promise.resolve(indiceBoletin);
    return traer('datos/boletin/indice.json').then(function (j) { indiceBoletin = j; return j; });
  }
  function cargarMesBoletin(mes) {
    if (!mesesBoletin[mes]) mesesBoletin[mes] = traer('datos/boletin/' + mes + '.json').then(function (j) {
      if (!j) delete mesesBoletin[mes];
      return j ? j.normas : [];
    });
    return mesesBoletin[mes];
  }
  var MAX_OTRAS = 20;
  function delLugar(e) {
    return function (n) { return n.nivel === e.nivel && (e.nivel !== 'municipal' || n.municipio === e.municipio); };
  }
  function selectorBoletinHTML(meses) {
    var anios = [];
    meses.forEach(function (m) { var a = m.mes.slice(0, 4); if (anios.indexOf(a) < 0) anios.push(a); });
    var sel = elegidoBoletin;
    var html = anios.length > 1 ? '<p class="chico">Año</p><div class="chips" role="group" aria-label="Año">' + anios.map(function (a) {
      return '<button class="chip-boton" data-anio="' + a + '" aria-pressed="' + (a === sel.anio) + '">' + a + '</button>';
    }).join('') + '</div>' : '';
    var delAnio = meses.filter(function (m) { return m.mes.slice(0, 4) === sel.anio; });
    html += '<p class="chico">Mes de ' + esc(sel.anio) + '</p><div class="chips" role="group" aria-label="Mes">' + delAnio.map(function (m) {
      return '<button class="chip-boton" data-mes="' + m.mes + '" aria-pressed="' + (m.mes === sel.mes) + '">' + NOMBRE_MES[Number(m.mes.slice(5)) - 1] + '</button>';
    }).join('') + (delAnio.length > 1 ? '<button class="chip-boton" data-mes="" aria-pressed="' + (sel.mes === '') + '">Todo ' + esc(sel.anio) + '</button>' : '') + '</div>';
    return '<div class="selector-fecha">' + html + '</div>';
  }
  function otrasListaHTML(lista, etiqueta) {
    if (!lista.length) return '<p class="chico">No hay otras normas en ' + esc(etiqueta) + '.</p>';
    var filas = lista.map(function (n, i) {
      return '<li data-buscable' + (i >= MAX_OTRAS ? ' data-extra hidden' : '') + '><a class="norma-link" href="' + esc(n.url) + '" target="_blank" rel="noopener">' +
        '<span class="t" style="font-size:16px">' + esc(n.titulo) + '</span>' +
        (n.resumen ? '<span class="meta">' + esc(n.resumen) + '</span>' : '') +
        '<span class="meta">' + (n.organismo ? esc(n.organismo) + ' · ' : '') + 'Boletín Oficial del ' + esc(fecha(n.fecha)) + ' ↗</span></a></li>';
    }).join('');
    return '<ul class="lista-normas" data-grupo>' + filas + '</ul>' +
      '<p class="chico" data-sin-busqueda>' + esc(etiqueta) + ': ' + lista.length + (lista.length === 1 ? ' norma' : ' normas') + ' con su título oficial. Todavía no tienen resumen ni preguntas; tocá una para leerla en el Boletín Oficial.</p>' +
      (lista.length > MAX_OTRAS ? '<button class="boton secundario" id="ver-todas" data-sin-busqueda>Ver las ' + lista.length + '</button>' : '');
  }
  // Pinta "Todo lo demás que se publicó" en `el`. Devuelve false si no hay nada para este lugar.
  function pintarOtras(el, e, idx) {
    var meses = ((idx && idx.meses) || []).filter(function (m) { return (m.cantidad[e.nivel] || 0) > 0; });
    if (!meses.length) return false;
    var sel = elegidoBoletin;
    if (!meses.some(function (m) { return m.mes.slice(0, 4) === sel.anio; })) { sel.anio = meses[0].mes.slice(0, 4); sel.mes = null; }
    var delAnio = meses.filter(function (m) { return m.mes.slice(0, 4) === sel.anio; });
    if (sel.mes === null || (sel.mes && !delAnio.some(function (m) { return m.mes === sel.mes; }))) sel.mes = delAnio[0].mes;
    var aTraer = sel.mes ? [sel.mes] : delAnio.map(function (m) { return m.mes; });
    var etiqueta = sel.mes ? NOMBRE_MES[Number(sel.mes.slice(5)) - 1] + ' de ' + sel.anio : 'Todo ' + sel.anio;
    el.innerHTML = '<h2>Todo lo demás que se publicó</h2>' + selectorBoletinHTML(meses) + '<div id="otras-lista"><p class="chico">Cargando…</p></div>';
    el.querySelectorAll('[data-anio]').forEach(function (b) {
      b.addEventListener('click', function () { sel.anio = b.getAttribute('data-anio'); sel.mes = null; pintarOtras(el, e, idx); });
    });
    el.querySelectorAll('[data-mes]').forEach(function (b) {
      b.addEventListener('click', function () { sel.mes = b.getAttribute('data-mes'); pintarOtras(el, e, idx); });
    });
    Promise.all(aTraer.map(cargarMesBoletin)).then(function (partes) {
      var cont = document.getElementById('otras-lista');
      if (!cont || !/^#\/decidido/.test(location.hash)) return;
      var lista = [].concat.apply([], partes).filter(delLugar(e));
      cont.innerHTML = otrasListaHTML(lista, etiqueta);
      var todas = document.getElementById('ver-todas');
      if (todas) todas.addEventListener('click', function () {
        cont.querySelectorAll('[data-extra]').forEach(function (x) { x.removeAttribute('data-extra'); x.hidden = false; });
        todas.remove();
      });
      var c = document.getElementById('busca'); if (c && c.value) c.dispatchEvent(new Event('search'));
    });
    return true;
  }

  function pantallaDecidido() {
    var e = eleccion();
    if (!elegida(e)) return pantallaDonde();
    var d = local();
    var lista = normas.filter(function (n) { return pasaFiltro(n, e) && !esDNU(n); });
    var hechas = lista.filter(function (n) { return d.respuestas[n.id]; }).length;
    pintar(barra({ volver: '#/menu', volverTexto: 'Volver' }) +
      '<main>' +
      '<div class="lugar"><span class="chip">' + esc(nombreLugar(e)) + '</span> <span class="chip">Ya decidida</span></div>' +
      '<h1>Ya decidido</h1>' +
      '<p>Estas normas ya se aprobaron y se publicaron en el Boletín Oficial. Ya rigen. Tu opinión no las cambia, pero muestra qué piensa la gente.</p>' +
      '<p class="chico">En las que tienen ficha te contamos qué dicen en palabras simples, respondés 3 preguntas cortas y das tu opinión.</p>' +
      avisoModo() + buscadorHTML() +
      (lista.length ? '<h2 data-titulo>Con resumen y preguntas</h2><p class="chico" data-sin-busqueda>' + hechas + ' de ' + lista.length + ' respondidas en este celular.</p><ul class="lista-normas" data-grupo>' + lista.map(filaNorma).join('') + '</ul>' : '') +
      '<div id="otras"></div>' +
      '</main>', 'Ya decidido');
    activarBuscador();
    cargarIndiceBoletin().then(function (idx) {
      var el = document.getElementById('otras');
      if (!el || !/^#\/decidido/.test(location.hash)) return;
      if (!pintarOtras(el, e, idx) && !lista.length) el.innerHTML = vacioHTML(e);
    });
    app.querySelectorAll('[data-nivel]').forEach(function (b) {
      b.addEventListener('click', function () { location.hash = '#/donde'; });
    });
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
      : n.origen === 'automatica' ? '<span class="chip aviso">Ficha automática (IA): falta revisión humana</span>'
      : '<span class="chip aviso">Borrador: falta revisión humana</span>';
    if (n.alertas) revision += '<span class="chip aviso">El auditor automático marcó ' + n.alertas + (n.alertas === 1 ? ' punto' : ' puntos') + ' a revisar</span>';
    var expertos = (n.revision_experta || []).map(function (q) { return '<li>' + esc(q) + '</li>'; }).join('');
    var acciones = r
      ? '<a class="boton principal" href="#/n/' + esc(n.id) + '/resultados">Ver resultados</a>' +
        '<a class="boton texto" href="#/n/' + esc(n.id) + '/opinar">Cambiar mi opinión</a>'
      : '<a class="boton principal" href="#/n/' + esc(n.id) + '/preguntas">Responder 3 preguntas y opinar</a>' +
        '<a class="boton texto" href="#/n/' + esc(n.id) + '/opinar">Opinar sin las preguntas</a>';
    pintar(barra({ volver: '#/decidido', volverTexto: 'Volver' }) +
      '<main>' +
      '<div class="chips">' + estadoNorma(n).chip + '<span class="chip">' + esc(n.fuente.jurisdiccion) + '</span><span class="chip">' + esc(numeroNorma(n)) + '</span>' + revision + '</div>' +
      '<h1>' + esc(n.titulo) + '</h1>' +
      (function () { var st = estadoNorma(n); return '<div class="tarjeta estado-norma' + (esDNU(n) ? ' vivo' : '') + '"><strong>' + st.titulo + '</strong><p>' + st.texto + '</p></div>'; })() +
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
    var cabeza = barra({ volver: '#/decidido', volverTexto: 'Volver' }) + '<main>' +
      '<div class="chips"><span class="chip">' + esc(numeroNorma(n)) + '</span><span class="chip aviso">Encuesta no validada</span></div>' +
      '<h1>Resultados</h1><p class="muted">' + esc(n.titulo) + '</p>' +
      '<div class="tarjeta nota"><p>Tu opinión: <strong>' + esc(mia ? mia.label : r.opinion) + '</strong>' + (r.enviada ? '' : ' <span class="chico">(pendiente de envío)</span>') + '</p></div>';
    var cola = '<div class="tarjeta"><p class="chico">Estos números muestran lo que opinan quienes respondieron, no lo que opina todo Tucumán. ' +
      'Como no validamos identidad, alguien podría responder desde varios celulares. Cada respuesta vale uno; los grupos solo separan los resultados.</p></div>' +
      '</main>' + pie('<a class="boton secundario" href="#/decidido">Ver otras normas</a><a class="boton texto" href="#/n/' + esc(n.id) + '/opinar">Cambiar mi opinión</a>');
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
    pintar(barra({ volver: '#/', volverTexto: 'Volver' }) +
      '<main><h1>Cómo funciona</h1>' +
      '<section class="tarjeta"><h2>De dónde salen las fichas</h2>' +
        '<p><strong>Ya decidida o todavía se puede cambiar.</strong> Las normas publicadas en el Boletín Oficial ya se aprobaron y rigen: opinar sobre ellas sirve para saber qué piensa la gente, pero no las cambia. Lo que todavía se puede influir son los proyectos que no se votaron (en el Congreso, la Legislatura o el Concejo Deliberante) y los decretos de necesidad y urgencia, que ya rigen pero el Congreso puede rechazar. Por eso esos van primero.</p>' +
        '<p>Un programa descarga todos los días el Boletín Oficial de Tucumán y el de la Nación y guarda cada documento con su huella digital. Las fichas las redacta una inteligencia artificial (Claude) con reglas públicas: cada afirmación lleva una cita del texto oficial, sin adjetivos que opinen, y si el documento no dice algo, la ficha lo aclara.</p>' +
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
        '<p>Todo el código es público y cualquiera puede revisarlo: <a href="' + REPO + '" target="_blank" rel="noopener">github.com/fedemdq82/lupa-ciudadana</a>. Licencia AGPL-3.0; textos y datos, CC BY-SA 4.0.</p>' +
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


  // ---------- auditoría ciudadana de compras ----------
  var compras = null;   // datos/compras.json, se carga la primera vez que se entra
  function cargarCompras() {
    if (compras) return Promise.resolve(compras);
    return fetch('datos/compras.json', { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (j) { compras = j; return j; });
  }
  function pesos(x) {
    if (x == null) return '—';
    var d = x < 10 ? 2 : 0;
    return '$ ' + x.toLocaleString('es-AR', { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function dolares(x) { return x == null ? '—' : 'US$ ' + x.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: x < 1 ? 4 : 2 }); }
  function desvioTxt(d) {
    if (d == null) return 'sin referencia';
    if (Math.abs(d) < 0.5) return 'igual a la referencia';
    return Math.abs(d).toLocaleString('es-AR', { maximumFractionDigits: 1 }) + ' % ' + (d > 0 ? 'por encima' : 'por debajo');
  }
  function desvioChip(etiqueta, d) {
    var cls = d == null ? '' : (d > 0 ? ' arriba' : ' abajo');
    return '<span class="chip desvio' + cls + '">' + esc(etiqueta) + ': ' + esc(desvioTxt(d)) + '</span>';
  }
  var MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
  function periodo(p) { return MESES[Number(p.slice(4, 6)) - 1] + '-' + p.slice(0, 4); }
  var COMPARABILIDAD = { alta: 'Mismo ítem', media: 'Mismo ítem, falta un dato', baja: 'Puede no ser el mismo ítem' };
  function compraPorId(id) { return compras.compras.filter(function (c) { return c.id_compra === id; })[0]; }
  function procCorto(p) { return p.procedimiento.replace(/LICITACION PUBLICA/i, 'Licitación Pública'); }

  function pct(d) { return d == null ? '—' : (d > 0 ? '+' : '') + d.toLocaleString('es-AR', { maximumFractionDigits: 1 }) + ' %'; }
  function indicador(titulo, valor, detalle) {
    return '<div class="indicador"><span class="chico">' + esc(titulo) + '</span><b>' + valor + '</b>' + (detalle ? '<span class="chico">' + detalle + '</span>' : '') + '</div>';
  }
  function indicadoresOrg(o) {
    var x = o.indicadores;
    return '<div class="indicadores">' +
      indicador('Adjudicado frente a presupuesto oficial', esc(pct(x.adjudicado_vs_presupuesto.desvio)), x.adjudicado_vs_presupuesto.compras + ' compras') +
      indicador('Desvío típico del precio por unidad', esc(pct(x.desvio_mediano_precio.ipc)) + ' <span class="chico">por inflación</span><br>' + esc(pct(x.desvio_mediano_precio.dolar)) + ' <span class="chico">en dólares</span>',
        'mediana de ' + x.desvio_mediano_precio.items + ' ítems equivalentes') +
      indicador('Cobertura de datos', x.cobertura.compras_con_montos + ' compras', x.cobertura.items_comparados + ' ítems comparados, ' + x.cobertura.items_sin_comparar + ' sin comparar') +
      '</div>';
  }

  // Nivel 0: la jurisdicción. Filtro de Pareto y un renglón por organismo.
  function comprasAnteriores() {
    pintar(barra({ volver: '#/compras', volverTexto: 'Volver' }) + '<main><p class="cargando">Cargando compras…</p></main>', 'Compras');
    cargarCompras().then(function (d) {
      var orgs = d.organismos.map(function (o) {
        return '<li><a class="norma-link" href="#/compras/o/' + esc(o.id) + '">' +
          '<span class="t">' + esc(o.nombre) + '</span><span class="meta">' + o.compras.length + ' compras · ' + esc(pesos(o.total_adjudicado)) + ' adjudicados</span>' +
          indicadoresOrg(o) + '</a></li>';
      }).join('');
      var enPareto = d.compras.filter(function (c) { return c.en_pareto; }).length;
      var anios = Object.keys(d.cobertura.por_anio);
      var max = Math.max.apply(null, anios.map(function (a) { return d.cobertura.por_anio[a]; }));
      var cob = anios.map(function (a) {
        var n = d.cobertura.por_anio[a];
        return '<div class="cob"><span>' + a + '</span><span class="pista"><i style="width:' + (100 * n / max) + '%"></i></span><b>' + n + '</b></div>';
      }).join('');
      pintar(barra({ volver: '#/compras', volverTexto: 'Volver' }) +
        '<main>' +
        '<div class="chips"><span class="chip">Auditoría ciudadana</span><span class="chip">' + esc(d.jurisdiccion) + '</span><span class="chip aviso">Prototipo</span></div>' +
        '<h1>Precios por unidad: compras anteriores</h1>' +
        '<p>Para cada organismo, tres números: cuánto se adjudicó frente a lo presupuestado, cuánto se apartan sus precios por unidad de la referencia y cuántos datos hay. Tocá un organismo para ver por rubro y, después, cada renglón con su cita.</p>' +
        '<div class="tarjeta nota"><p class="chico"><strong>Primero lo grande.</strong> Se mira en detalle el grupo de compras más grandes que suma el ' + Math.round(100 * d.pareto) + ' % de la plata; el resto queda listado con su fuente. Hoy: ' + enPareto + ' de ' + d.compras.length + ' compras.</p>' +
        '<p class="chico">Un precio más alto que la referencia <strong>no prueba nada por sí solo</strong>: puede ser otro modelo u otra calidad. Es una pregunta para mirar el expediente, no una acusación.</p></div>' +
        '<ul class="lista-normas">' + orgs + '</ul>' +
        '<section class="tarjeta"><h2>Qué hay publicado en el portal</h2><p class="chico">Compras adjudicadas con montos por renglón, por año. ' + esc(d.cobertura.nota) + '</p>' + cob +
        '<p class="chico">Contado el ' + esc(fecha(d.cobertura.contado)) + ' en <a href="' + esc(d.cobertura.fuente) + '" target="_blank" rel="noopener">compras.tucuman.gov.ar</a>.</p></section>' +
        '<a class="boton secundario" href="#/compras/metodo">Cómo comparamos</a>' +
        '</main>', 'Compras');
    }).catch(function () { pintar(barra({ volver: '#/menu', volverTexto: 'Volver' }) + '<main><p class="cargando">No se pudieron cargar las compras.</p></main>'); });
  }

  // Compras actuales: qué se adjudicó, a quién y por cuánto (Boletín Oficial).
  var actuales = null;
  var actualesPorArchivo = {};
  function cargarActuales(archivo) {
    archivo = archivo || 'compras_actuales.json';
    if (actualesPorArchivo[archivo]) return Promise.resolve(actualesPorArchivo[archivo]);
    return fetch('datos/' + archivo, { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (j) { actualesPorArchivo[archivo] = j; if (archivo === 'compras_actuales.json') actuales = j; return j; });
  }
  function filaAdjudicacion(a, moneda) {
    var monto = moneda === 'USD' ? dolares(a.monto) : pesos(a.monto);
    var unit = (a.unitarios || []).map(function (u) {
      var p = u.moneda === 'USD' ? dolares(u.precio) : pesos(u.precio);
      return '<p class="precio chico">' + esc(u.descripcion) + ': <strong>' + esc(p) + '</strong> por ' + esc(u.unidad) + '</p>';
    }).join('');
    return '<li class="tarjeta" data-buscable data-rubro="' + esc(a.rubro || 'otros') + '">' +
      '<p class="chico muted">' + (a.rubro && RUBRO_ICONO[a.rubro] ? RUBRO_ICONO[a.rubro] + ' ' : '') + esc(a.organismo) + ' · ' + esc(a.procedimiento) + '</p>' +
      '<h3>' + esc(a.objeto) + '</h3>' +
      '<p><strong>' + esc(monto) + '</strong>' + (a.participacion != null ? ' <span class="muted chico">(' + String(a.participacion).replace('.', ',') + ' % de lo publicado)</span>' : '') + '</p>' +
      '<p class="chico">Adjudicado a: ' + esc(a.adjudicatarios.join(', ')) + '</p>' + unit +
      (a.nota ? '<p class="chico muted">' + esc(a.nota) + '</p>' : '') +
      '<details class="cita"><summary>Ver de dónde sale</summary><blockquote>«' + esc(a.cita) + '»<footer><a href="' + esc(a.url) + '" target="_blank" rel="noopener">' + esc(a.decreto) + '</a>, ' + (a.boletin ? 'Boletín Oficial N° ' + esc(a.boletin) : 'Boletín Oficial de la Nación') + ' del ' + esc(a.fecha_boletin) + ', aviso N° ' + esc(a.aviso) + '</footer></blockquote></details>' +
      '</li>';
  }
  // En qué se va la plata: total adjudicado por rubro de la vida diaria.
  var RUBRO_ICONO = {};
  function rubrosHTML(d) {
    var rs = d.por_rubro || [];
    if (!rs.length) return '';
    rs.forEach(function (r) { RUBRO_ICONO[r.clave] = r.icono; });
    var max = rs[0].total;
    return '<section class="tarjeta" data-sin-busqueda><h2>¿En qué se va la plata?</h2>' +
      '<p class="chico">Lo adjudicado en pesos, sumado por rubro. Tocá un rubro para ver solo esas compras.</p>' +
      '<div class="rubros-plata">' + rs.map(function (r) {
        return '<button type="button" class="rubro-barra" data-filtro-rubro="' + esc(r.clave) + '">' +
          '<span class="r-nombre">' + r.icono + ' ' + esc(r.nombre) + '</span>' +
          '<span class="pista"><i style="width:' + Math.max(2, 100 * r.total / max) + '%"></i></span>' +
          '<span class="r-monto">' + esc(pesosCortos(r.total)) + ' <span class="muted">· ' + String(r.participacion).replace('.', ',') + ' % · ' + r.compras + (r.compras === 1 ? ' compra' : ' compras') + '</span></span></button>';
      }).join('') + '</div>' +
      '<p class="chico muted">El rubro sale del objeto de cada compra con <a href="' + REPO + '/blob/main/config/rubros_compras.yaml" target="_blank" rel="noopener">reglas públicas</a>, sin IA. Cuando el portal trae el rubro oficial, se usa ese.</p></section>';
  }
  function pesosCortos(x) {
    if (x >= 1e9) return '$ ' + (x / 1e9).toLocaleString('es-AR', { maximumFractionDigits: 1 }) + ' mil millones';
    if (x >= 1e6) return '$ ' + (x / 1e6).toLocaleString('es-AR', { maximumFractionDigits: 1 }) + ' millones';
    return pesos(x);
  }
  function activarRubros() {
    var botones = document.querySelectorAll('[data-filtro-rubro]');
    Array.prototype.forEach.call(botones, function (b) {
      b.addEventListener('click', function () {
        var k = b.getAttribute('data-filtro-rubro');
        var activo = b.classList.contains('activo') ? null : k;
        Array.prototype.forEach.call(botones, function (x) { x.classList.toggle('activo', x === b && !!activo); });
        Array.prototype.forEach.call(document.querySelectorAll('li[data-rubro]'), function (li) {
          li.style.display = !activo || li.getAttribute('data-rubro') === activo ? '' : 'none';
        });
        if (activo) Array.prototype.forEach.call(document.querySelectorAll('details[data-grupo]'), function (dd) { dd.open = true; });
      });
    });
  }
  function comprasInicio() {
    var nacion = eleccion().nivel === 'nacional';
    pintar(barra({ volver: '#/menu', volverTexto: 'Volver' }) + '<main><p class="cargando">Cargando compras…</p></main>', 'Compras');
    cargarActuales(nacion ? 'compras_nacion.json' : 'compras_actuales.json').then(function (d) {
      var grandes = d.adjudicaciones.filter(function (a) { return a.en_pareto; });
      var resto = d.adjudicaciones.filter(function (a) { return !a.en_pareto; });
      var pend = (d.sin_adjudicacion_publicada || []).map(function (p) {
        return '<li data-buscable>' + esc(p.organismo) + ', ' + esc(p.procedimiento) + ': ' + esc(p.objeto) + ', presupuesto oficial ' + esc(pesos(p.presupuesto_oficial)) +
          ' (apertura ' + esc(p.apertura) + '). <a href="' + esc(p.url) + '" target="_blank" rel="noopener">Llamado en el portal</a> · <a href="' + esc(p.boletin_llamado) + '" target="_blank" rel="noopener">aviso en el Boletín</a></li>';
      }).join('');
      var sinMonto = (d.sin_monto_legible || []).map(function (p) {
        return '<li data-buscable>' + esc(p.organismo) + ', ' + esc(p.procedimiento) + ': ' + esc(p.objeto) + ' (' + esc(p.fecha_boletin) + '). <a href="' + esc(p.url) + '" target="_blank" rel="noopener">Ver el aviso</a></li>';
      }).join('');
      var intro = nacion
        ? '<p>Adjudicaciones del Gobierno nacional publicadas en el Boletín Oficial de la Nación (sección contrataciones): qué se contrató, a quién y por cuánto. Cada monto tiene la cita textual del aviso.</p>'
        : '<p>Adjudicaciones ' + d.anio + ' publicadas en el Boletín Oficial: qué se contrató, a quién y por cuánto. Cada monto tiene la cita textual del decreto.</p>';
      var nota = nacion
        ? '<p class="chico">Desde el ' + esc(fecha(d.desde)) + ' hasta el ' + esc(fecha(d.buscado)) + '. El Boletín publica solo una parte: el detalle completo de las compras nacionales está en COMPR.AR. Esta lista es lo que <strong>sí</strong> está publicado en el Boletín.</p>'
        : '<p class="chico">El Boletín no publica todas las adjudicaciones: muchas se resuelven por resolución del ministerio y no aparecen ahí. Esta lista es lo que <strong>sí</strong> está publicado.</p>';
      pintar(barra({ volver: '#/menu', volverTexto: 'Volver' }) +
        '<main>' +
        '<div class="chips"><span class="chip">Auditoría ciudadana</span><span class="chip">' + esc(nacion ? 'El país' : d.jurisdiccion) + '</span><span class="chip aviso">Prototipo</span></div>' +
        '<h1>¿Qué está comprando el Estado y a cuánto?</h1>' + intro + buscadorHTML() +
        '<div class="tarjeta nota"><p class="chico"><strong>' + d.adjudicaciones.length + ' adjudicaciones en pesos, ' + esc(pesos(d.total_ars)) + ' en total.</strong>' +
          (grandes.length ? ' Las ' + grandes.length + ' más grandes suman el ' + Math.round(100 * d.pareto) + ' %.' : '') + (nacion ? '' : ' Buscado el ' + esc(fecha(d.buscado)) + '.') + '</p>' + nota + '</div>' + rubrosHTML(d) +
        (grandes.length ? '<h2 data-titulo>Las más grandes</h2><ul class="lista-adj" data-grupo>' + grandes.map(function (a) { return filaAdjudicacion(a, 'ARS'); }).join('') + '</ul>' : '') +
        (resto.length ? '<details class="tarjeta" data-grupo><summary>Ver las otras ' + resto.length + '</summary><ul class="lista-adj">' + resto.map(function (a) { return filaAdjudicacion(a, 'ARS'); }).join('') + '</ul></details>' : '') +
        (d.en_dolares.length ? '<h2 data-sin-busqueda>Adjudicadas en dólares</h2><p class="chico" data-sin-busqueda>No se suman a los pesos.</p><ul class="lista-adj" data-grupo>' + d.en_dolares.map(function (a) { return filaAdjudicacion(a, 'USD'); }).join('') + '</ul>' : '') +
        (sinMonto ? '<details class="tarjeta" data-grupo><summary>Otras ' + (d.sin_monto_legible || []).length + ' adjudicaciones con el monto en otro formato</summary><p class="chico">No pudimos leer un único monto con su cita. Están acá con el enlace al aviso oficial y no se suman.</p><ul>' + sinMonto + '</ul></details>' : '') +
        (pend ? '<section class="tarjeta" data-grupo><h2>Llamados grandes sin adjudicación publicada</h2><p class="chico">Están en el portal con su presupuesto oficial, pero no encontramos su decreto de adjudicación en el Boletín. No quiere decir que no se hayan adjudicado.</p><ul>' + pend + '</ul></section>' : '') +
        (nacion ? '' : '<a class="boton secundario" href="#/compras/anteriores">Prototipo: precios por unidad en compras anteriores</a>') +
        '</main>', 'Compras');
      activarBuscador();
      activarRubros();
    }).catch(function () {
      if (nacion) return sinDatosNivel('¿En qué gasta el Estado?', 'Todavía no tenemos las compras del Estado nacional. El robot diario las empieza a bajar del Boletín Oficial de la Nación; en cuanto haya datos aparecen acá, cada monto con su cita.');
      pintar(barra({ volver: '#/menu', volverTexto: 'Volver' }) + '<main><p class="cargando">No se pudieron cargar las compras.</p></main>');
    });
  }

  // Nivel 1 y 2: el organismo, sus compras y sus rubros.
  function comprasOrganismo(id) {
    cargarCompras().then(function (d) {
      var o = d.organismos.filter(function (x) { return x.id === id; })[0];
      if (!o) return noEncontrada();
      var cs = o.compras.map(compraPorId).map(function (c) {
        var pres = c.presupuesto_oficial != null
          ? 'Presupuesto oficial ' + esc(pesos(c.presupuesto_oficial)) + ' · adjudicado ' + esc(pesos(c.total_adjudicado)) + ' (' + esc(pct(Math.round(1000 * (c.total_adjudicado / c.presupuesto_oficial - 1)) / 10)) + ')' +
            '<details class="cita"><summary>Ver de dónde sale</summary><blockquote>«' + esc(c.cita_presupuesto) + '»<footer><a href="' + esc(c.fuente_listado) + '" target="_blank" rel="noopener">Listado de compras adjudicadas</a>, consultado el ' + esc(fecha(c.consultado)) +
            '. Verificado a mano. El adjudicado es la suma de los montos de los renglones de la <a href="' + esc(c.url) + '" target="_blank" rel="noopener">página oficial</a>.</footer></blockquote></details>'
          : 'Adjudicado ' + esc(pesos(c.total_adjudicado)) + '. Presupuesto oficial: no encontrado.';
        return '<li><b>' + esc(procCorto(c)) + '</b> · ' + esc(fecha(c.fecha_adjudicacion)) + ' · ' + c.participacion + ' % del monto' + (c.en_pareto ? '' : ' · <span class="muted">fuera del 80 %</span>') + '<br><span class="chico">' + pres + '</span></li>';
      }).join('');
      var ids = o.compras;
      var rubros = Object.keys(d.rubros).map(function (r) {
        var R = d.rubros[r];
        if (!o.rubros[r]) {
          return '<section class="tarjeta"><h2>' + esc(R.nombre) + '</h2><p class="chico">Sin compras de este rubro en los datos cargados de este organismo.</p><p class="chico muted">Método: ' + esc(R.metodo) + '</p></section>';
        }
        var its = d.items.filter(function (i) { return i.puntos.some(function (p) { return ids.indexOf(p.compra) >= 0; }); });
        var comp = its.filter(function (i) { return i.comparable; }).map(function (i) {
          return '<li><a class="fila-item" href="#/compras/' + esc(i.id) + '"><span>' + esc(i.nombre) + (i.comparabilidad === 'alta' ? '' : ' <span class="muted chico">(' + esc(COMPARABILIDAD[i.comparabilidad].toLowerCase()) + ')</span>') +
            '</span><span class="cifras">' + esc(pct(i.vistas.ipc.desvio)) + '<br><span class="muted">' + esc(pct(i.vistas.dolar.desvio)) + ' US$</span></span></a></li>';
        }).join('');
        var sin = its.filter(function (i) { return !i.comparable; }).map(function (i) {
          return '<li><a href="#/compras/' + esc(i.id) + '">' + esc(i.nombre) + '</a>: <span class="chico">' + esc(i.motivo) + '</span></li>';
        }).join('');
        return '<section class="tarjeta"><h2>' + esc(R.nombre) + ' · ' + its.length + ' ítems</h2><p class="chico muted">Método: ' + esc(R.metodo) + '</p>' +
          '<p class="chico">Desvío frente a la compra anterior del mismo ítem: por inflación y, abajo, en dólares. Tocá uno para ver los renglones citados.</p>' +
          '<ul class="lista-items">' + comp + '</ul>' + (sin ? '<p class="chico"><strong>No se pueden comparar todavía</strong></p><ul class="chico lista-simple">' + sin + '</ul>' : '') + '</section>';
      }).join('');
      pintar(barra({ volver: '#/compras/anteriores', volverTexto: 'Volver' }) +
        '<main><div class="chips"><span class="chip">Organismo</span></div><h1>' + esc(o.nombre) + '</h1>' +
        indicadoresOrg(o) +
        '<section class="tarjeta"><h2>Compras</h2><ul class="lista-simple">' + cs + '</ul>' +
        '<p class="chico muted">El presupuesto oficial se arma antes de la licitación; con inflación alta, lo adjudicado puede superarlo sin que eso diga nada de la compra.</p></section>' +
        rubros + '</main>', o.nombre);
    }).catch(function () { noEncontrada(); });
  }

  function citaCompra(p) {
    var c = p.cita;
    var filas = '«' + esc(c.descripcion) + '»';
    if (c.proveedor) filas += '<br>Adjudicado a: «' + esc(c.proveedor) + '» · Cantidades: «' + esc(c.cantidad) + '» · Montos: «' + esc(c.monto) + '»';
    return '<details class="cita"><summary>Ver el renglón en la página oficial</summary><blockquote>' + filas +
      '<footer>' + esc(procCorto(p)) + ', renglón Nº ' + p.renglon + ' · <a href="' + esc(p.url) + '" target="_blank" rel="noopener">página oficial</a> · ' +
      '<a href="' + esc(p.url_pliego) + '" target="_blank" rel="noopener">pliego</a><br><span class="huella">SHA-256 ' + esc(p.sha256) + '</span></footer></blockquote></details>';
  }

  function compraItem(id) {
    cargarCompras().then(function (d) {
      var i = d.items.filter(function (x) { return x.id === id; })[0];
      if (!i) return noEncontrada();
      var puntos = i.puntos.map(function (p) {
        var precio = p.precio_unitario != null
          ? '<p class="precio">' + esc(pesos(p.precio_unitario)) + ' <span class="chico">por ' + esc(i.unidad) + '</span></p>' +
            '<p class="chico">' + esc(pesos(p.monto)) + ' ÷ ' + p.cantidad + (p.contenido > 1 ? ' ÷ ' + p.contenido + ' (unidades por caja)' : '') + '</p>'
          : '<p class="chico"><strong>Sin precio por ' + esc(i.unidad) + ':</strong> ' + esc(p.motivo || '') + '</p>';
        return '<section class="tarjeta"><h2>' + esc(fecha(p.fecha)) + ' · ' + esc(procCorto(p)) + '</h2>' + precio +
          '<p class="chico">Proveedor: ' + esc(p.proveedor || '—') + '. Expediente ' + esc(p.expediente) + '.</p>' + citaCompra(p) + '</section>';
      }).join('');
      var vistas = '';
      if (i.comparable) {
        var v = i.vistas, ant = compraPorId(i.anterior), act = compraPorId(i.actual);
        vistas = '<section class="tarjeta"><h2>Tres formas de comparar</h2>' +
          '<div class="vista"><b>1. Con otra compra de la misma época</b><p class="chico">' +
            (v.misma_epoca.desvio == null ? esc(v.misma_epoca.texto) : desvioTxt(v.misma_epoca.desvio) + ' (' + v.misma_epoca.casos + ' compras)') + '</p></div>' +
          '<div class="vista"><b>2. Ajustando por inflación: ' + esc(desvioTxt(v.ipc.desvio)) + '</b><p class="chico">El precio de ' + esc(fecha(ant.fecha_adjudicacion)) +
            ' multiplicado por la suba de precios (IPC del INDEC, región ' + esc(v.ipc.region) + ', ' + periodo(v.ipc.indice_anterior.periodo) + ' → ' + periodo(v.ipc.indice_actual.periodo) +
            ': ×' + v.ipc.factor.toLocaleString('es-AR') + ') da ' + esc(pesos(v.ipc.referencia)) + '. En ' + esc(fecha(act.fecha_adjudicacion)) + ' se pagó ' +
            esc(pesos(i.puntos.filter(function (p) { return p.compra === i.actual; })[0].precio_unitario)) + ' por ' + esc(i.unidad) + '. <a href="' + esc(v.ipc.fuente) + '" target="_blank" rel="noopener">Serie del INDEC</a></p></div>' +
          '<div class="vista"><b>3. En dólares oficiales: ' + esc(desvioTxt(v.dolar.desvio)) + '</b><p class="chico">' + esc(dolares(v.dolar.anterior_usd)) + ' (dólar ' +
            esc(pesos(v.dolar.cotizacion_anterior.valor)) + ' del ' + esc(fecha(v.dolar.cotizacion_anterior.fecha)) + ') frente a ' + esc(dolares(v.dolar.actual_usd)) +
            ' (dólar ' + esc(pesos(v.dolar.cotizacion_actual.valor)) + ' del ' + esc(fecha(v.dolar.cotizacion_actual.fecha)) + '). Tipo de cambio de referencia del BCRA (Com. A 3500).</p></div>' +
          (i.vistas_coinciden ? '' : '<p class="chico"><strong>Las vistas no coinciden.</strong> Una da por encima y otra por debajo: la diferencia está dentro de lo que puede mover el método, no en la compra.</p>') +
          '</section>';
      }
      var org = d.organismos.filter(function (o) { return o.compras.indexOf(i.puntos[0].compra) >= 0; })[0];
      pintar(barra({ volver: org ? '#/compras/o/' + org.id : '#/compras/anteriores', volverTexto: 'Volver' }) +
        '<main><div class="chips"><span class="chip">' + esc(COMPARABILIDAD[i.comparabilidad]) + '</span>' +
        (i.revisada ? '<span class="chip ok">Revisado por una persona</span>' : '<span class="chip aviso">Falta revisión humana</span>') + '</div>' +
        '<h1>' + esc(i.nombre) + '</h1>' +
        (i.nota ? '<div class="tarjeta alerta"><p class="chico">' + esc(i.nota) + '</p></div>' : '') +
        (i.comparable ? '' : '<div class="tarjeta alerta"><p class="chico"><strong>No se compara:</strong> ' + esc(i.motivo) + '</p></div>') +
        vistas + puntos +
        '<p class="chico">Que dos renglones sean "el mismo ítem" lo propuso ' + (i.propuesta_por === 'claude' ? 'una IA (Claude)' : esc(i.propuesta_por)) +
        ' y queda escrito en <a href="' + REPO + '/blob/main/config/compras_equivalencias.yaml" target="_blank" rel="noopener">un archivo público</a>. Si ves un error, avisá.</p>' +
        '</main>', i.nombre);
    }).catch(function () { noEncontrada(); });
  }

  function comprasMetodo() {
    pintar(barra({ volver: '#/compras/anteriores', volverTexto: 'Volver' }) +
      '<main><h1>Cómo comparamos los precios</h1>' +
      '<section class="tarjeta"><h2>Cómo está ordenado</h2><p><strong>Primero lo grande:</strong> se mira en detalle el grupo de compras más grandes que suma el 80 % de la plata. El resto queda listado con su fuente.</p><p><strong>Tres niveles:</strong> organismo (tres números), rubro (bienes, obras y servicios, cada uno con su método) y renglón (con la cita del documento oficial, solo si lo abrís).</p></section>' +
      '<section class="tarjeta"><h2>1. De dónde salen los datos</h2><p>Del <a href="https://compras.tucuman.gov.ar" target="_blank" rel="noopener">portal de Compras Públicas de Tucumán</a>. Para cada compra adjudicada publica cada renglón: qué se compró, cuántas unidades, a quién y por cuánto. Guardamos cada página tal cual, con su huella digital, y antes de mostrar un número comprobamos que el texto citado esté en esa página.</p></section>' +
      '<section class="tarjeta"><h2>2. Precio por unidad</h2><p>Monto del renglón dividido la cantidad. Si se compró por cajas y la fuente dice cuántas trae la caja, dividimos también por eso. Si no lo dice, no comparamos y lo mostramos con el motivo.</p></section>' +
      '<section class="tarjeta"><h2>3. Qué es "el mismo ítem"</h2><p>Dos renglones se comparan solo si describen lo mismo. Lo propone una IA, se escribe en un archivo público y lo confirma una persona. Cada ítem dice si es el mismo, si falta un dato (tamaño, material) o si puede no ser el mismo.</p></section>' +
      '<section class="tarjeta"><h2>4. Tres formas de comparar, siempre juntas</h2>' +
        '<p><strong>Misma época:</strong> otra compra pública del mismo ítem con menos de 90 días de diferencia. Es la comparación más justa porque no necesita ajuste. Si no hay, lo decimos.</p>' +
        '<p><strong>Por inflación:</strong> el precio anterior llevado a la fecha nueva con el IPC del INDEC de la región del organismo.</p>' +
        '<p><strong>En dólares oficiales:</strong> cada precio pasado a dólares con el tipo de cambio oficial del BCRA del día. Con restricciones cambiarias el dólar oficial puede quedar atrasado frente a la inflación, por eso no reemplaza a la vista anterior.</p>' +
        '<p>Si las tres no coinciden, mostramos todas y lo avisamos. No elegimos la que más conviene.</p></section>' +
      '<section class="tarjeta"><h2>5. Qué no hacemos</h2><p>No decimos "sobreprecio", no armamos rankings ni ponemos notas a una gestión. Mostramos cuánto se apartó cada precio de la referencia y de dónde sale cada número. Las conclusiones las saca cada persona.</p></section>' +
      '<a class="boton secundario" href="' + REPO + '/blob/main/docs/COMPRAS.md" target="_blank" rel="noopener">Metodología completa en el repositorio</a>' +
      '</main>', 'Cómo comparamos');
  }

  // ---------- agenda ciudadana (PROVISORIO: docs/DECISIONES-ABIERTAS.md, temas 1, 2, 3 y 6) ----------
  var agenda = null;       // datos/agenda.json
  var agendaPorId = {};
  var agendaConteos = null; // {proyectos: {id: {quiero, pago}}} desde la planilla
  var agendaFiltro = { jur: '', buscar: '', cuantos: 30, cot: '' };
  (function () {   // la Agenda arranca con la jurisdicción elegida en el inicio
    var nv = eleccion().nivel;
    agendaFiltro.jur = nv === 'nacional' ? 'Nación' : nv === 'provincial' ? 'Tucumán' : '';
  })();
  var CNE = 'https://www.electoral.gob.ar/';
  // Iniciativa popular nacional (art. 39 CN y Ley 24.747, art. 4): 1,5 % del padrón usado en la última elección de diputados nacionales.
  // Padrón del 26/10/2025 según la Cámara Nacional Electoral: 35.987.634 en el país + residentes en el exterior = 36.478.360.
  // Actualizar después de cada elección nacional.
  var PADRON = { total: 36478360, eleccion: 'elecciones nacionales del 26/10/2025',
    fuente: 'https://www.todojujuy.com/elecciones-2025-casi-36-millones-argentinos-habilitados-votar-el-26-octubre-n280440' };
  // Temas que la Ley 24.747 (art. 3) excluye en todo o en parte de la iniciativa popular.
  var TEMAS_CON_LIMITES = { economia_finanzas: 'impuestos ni presupuesto', relaciones_exteriores_defensa: 'tratados internacionales',
    justicia_seguridad: 'temas penales', instituciones_estado: 'reformas de la Constitución' };
  var META_FIRMAS = Math.ceil(PADRON.total * 0.015);
  function miles(x) { return String(x).replace(/\B(?=(\d{3})+(?!\d))/g, '.'); }
  function barraMeta(apoyos, etiqueta) {
    var falta = Math.max(0, META_FIRMAS - apoyos);
    var pct = Math.min(100, apoyos / META_FIRMAS * 100);
    return '<div class="meta-firmas">' +
      '<div class="eti"><span>' + esc(etiqueta) + '</span><b>' + miles(apoyos) + ' de ' + miles(META_FIRMAS) + '</b></div>' +
      '<div class="pista" role="img" aria-label="' + miles(apoyos) + ' de ' + miles(META_FIRMAS) + '"><i style="width:' + Math.max(pct, 1).toFixed(2) + '%"></i></div>' +
      '<p class="falta">' + (falta ? 'Faltan <strong>' + miles(falta) + '</strong> para el 1,5 % del padrón' : '<strong>Se llegó al número</strong> del 1,5 % del padrón') + '</p>' +
      '<p class="chico aviso-intencion">Son apoyos en esta app: <strong>muestran intención, no son firmas legales.</strong></p></div>';
  }
  function botonFirmar() {
    return '<a class="boton-grande firmar" href="' + CNE + '" target="_blank" rel="noopener"><span class="icono" aria-hidden="true">✍️</span>' +
      '<span class="textos"><span class="titulo">Firmar de verdad</span><span class="frase">En el sitio oficial de la Cámara Nacional Electoral. Ahí vale la firma.</span></span>' +
      '<span class="flecha" aria-hidden="true">↗</span></a>';
  }
  function cajaMeta() {
    return '<section class="tarjeta"><h2>¿Cuántas firmas hacen falta?</h2>' +
      '<p>Para que el Congreso tenga que tratar un proyecto que propone la gente, hacen falta <strong>' + miles(META_FIRMAS) + ' firmas</strong>: el 1,5 % de las ' + miles(PADRON.total) + ' personas del padrón, repartidas en al menos 6 distritos (provincias o la Ciudad de Buenos Aires).</p>' +
      '<p class="chico">Padrón de las ' + PADRON.eleccion + ', según la Cámara Nacional Electoral (<a href="' + PADRON.fuente + '" target="_blank" rel="noopener">nota con los datos</a>). Regla: Ley 24.747, artículo 4.</p>' +
      botonFirmar() + '</section>';
  }
  function cargarAgenda() {
    if (agenda) return Promise.resolve(agenda);
    return fetch('datos/agenda.json', { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (j) { agenda = j; j.proyectos.forEach(function (p) { agendaPorId[p.id] = p; }); return j; });
  }
  function apoyos() { var d = local(); d.apoyos = d.apoyos || {}; return d; }
  function misTemas() { return (local().temas_agenda || []).filter(function (t) { return agenda.temas[t]; }); }
  function legible(t) {
    // Los títulos de Diputados y Tucumán vienen en mayúsculas: se pasan a oración para leerlos mejor.
    var letras = t.replace(/[^A-Za-zÁÉÍÓÚÑáéíóúñ]/g, '');
    var mayus = letras.replace(/[^A-ZÁÉÍÓÚÑ]/g, '').length;
    if (!letras || mayus / letras.length < 0.6) return t;
    return t.toLowerCase().replace(/(^|[.!?]\s+)([a-záéíóúñ])/g, function (_, a, b) { return a + b.toUpperCase(); });
  }
  function corto(t, n) { return t.length > n ? t.slice(0, n).replace(/\s+\S*$/, '') + '…' : t; }
  function camara(p) { return p.camara === 'Senado' ? 'Senado de la Nación' : p.jurisdiccion === 'Nación' ? 'Cámara de Diputados' : 'Legislatura de Tucumán'; }
  function urlProyecto(p) { return p.url || (agenda.sitios || {})[p.camara === 'Senado' ? 'Nación (Senado)' : p.jurisdiccion] || ''; }
  function enMiTema(tema) {
    var d = apoyos();
    return Object.keys(d.apoyos).filter(function (id) { return d.apoyos[id].tema === tema; });
  }
  function chipsProyecto(p) {
    var d = apoyos(), a = d.apoyos[p.id];
    return '<div class="chips">' + chipCot(p) + '<span class="chip vivo">Sin votar</span><span class="chip">' + esc(p.jurisdiccion) + (p.camara === 'Senado' ? ' · Senado' : '') + '</span><span class="chip">' + esc(p.estado) + '</span>' +
      (p.impacto_fiscal ? '<span class="chip aviso">Pasa por Presupuesto</span>' : '') +
      (a ? '<span class="chip ok">' + (a.tipo === 'pago' ? 'Tu prioridad, con propuesta de pago ✓' : 'Tu prioridad ✓') + '</span>' : '') + '</div>';
  }
  function filaProyecto(p, extra) {
    return '<li><a class="norma-link" href="#/agenda/p/' + esc(p.id) + '">' + chipsProyecto(p) +
      '<span class="t" style="font-size:16px">' + esc(legible(p.titulo)) + '</span>' +
      '<span class="meta">' + esc(agenda.temas[p.tema] || '') + ' · Expte. ' + esc(p.expediente) + ' · ingresó el ' + esc(fecha(p.ingreso)) + '</span>' +
      (p.a_quien.length ? '<span class="meta">A quién afecta: ' + esc(p.a_quien.join(', ')) + '</span>' : '') + (extra || '') + '</a></li>';
  }
  function avisoProvisorio() {
    return '<div class="tarjeta alerta"><p class="chico"><strong>Versión de prueba.</strong> Estas reglas son provisorias hasta que el equipo las confirme. ' +
      'El tema y "a quién afecta" los asigna un programa por la comisión y las palabras del título, sin revisión humana. ' +
      '<a href="' + REPO + '/blob/main/docs/DECISIONES-ABIERTAS.md" target="_blank" rel="noopener">Ver las decisiones abiertas</a></p></div>';
  }

  function sinAcentos(t) { return t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
  function sinDatosNivel(titulo, que, volver) {
    var e = eleccion();
    pintar(barra({ volver: volver || '#/menu', volverTexto: 'Volver' }) +
      '<main><div class="lugar"><span class="chip">' + esc(nombreLugar(e)) + '</span> <a href="#/">Cambiar</a></div>' +
      '<h1>' + titulo + '</h1>' +
      '<div class="tarjeta alerta"><p>' + que + '</p></div>' +
      '<p class="chico">Acá mostramos solo lo de ' + esc(nombreLugar(e).replace(/^El país$/, 'todo el país')) + '. No te mostramos datos de otro lugar para no confundir.</p>' +
      '<a class="boton secundario" href="#/donde">Elegir otro lugar</a>' +
      '</main>', titulo);
  }
  function agendaInicio(despues) {
    var eAg = eleccion();
    if (!elegida(eAg)) return pantallaDonde();
    if (eAg.nivel === 'municipal') return sinDatosNivel('Se está por decidir', 'Todavía no traemos los proyectos del Concejo Deliberante de ' + esc(eAg.municipio) + '. Los vamos a sumar.', '#/vivos');
    agendaFiltro.jur = jurAgenda(eAg.nivel);
    if (!agenda) pintar(barra({ volver: '#/vivos', volverTexto: 'Volver' }) + '<main><p class="cargando">Cargando proyectos…</p></main>', 'Agenda');
    cargarAgenda().then(function () {
      var temas = misTemas();
      if (!temas.length) return agendaTemas();
      var enMisTemas = agenda.proyectos.filter(function (p) {
        return temas.indexOf(p.tema) >= 0 && (!agendaFiltro.jur || p.jurisdiccion === agendaFiltro.jur);
      });
      if (agendaFiltro.cot && !enMisTemas.some(function (p) { return p.cotidiano === agendaFiltro.cot; })) agendaFiltro.cot = '';
      var lista = enMisTemas.filter(function (p) {
        if (agendaFiltro.cot && p.cotidiano !== agendaFiltro.cot) return false;
        if (agendaFiltro.buscar) {
          var q = sinAcentos(agendaFiltro.buscar);
          if (sinAcentos(p.titulo + ' ' + p.expediente + ' ' + p.autor).indexOf(q) < 0) return false;
        }
        return true;
      });
      var cupo = agenda.prioridades_por_tema;
      var resumen = temas.map(function (t) {
        return '<li>' + esc(agenda.temas[t]) + ': <strong>' + enMiTema(t).length + ' de ' + cupo + '</strong></li>';
      }).join('');
      var visibles = lista.slice(0, agendaFiltro.cuantos);
      pintar(barra({ volver: '#/vivos', volverTexto: 'Volver' }) +
        '<main>' +
        '<div class="chips"><span class="chip vivo">Todavía se puede cambiar</span><span class="chip">Agenda ciudadana</span><span class="chip aviso">Prueba</span></div>' +
        '<h1>¿Qué proyectos querés que se traten primero?</h1>' +
        '<p>Son proyectos de ley que ya presentaron ' + (agendaFiltro.jur === 'Nación' ? 'diputados y senadores nacionales' : 'legisladores de Tucumán') + ' y que todavía no se votaron. Elegí hasta ' + cupo + ' prioridades por tema. Tener pocas obliga a elegir, y eso hace que la lista diga algo.</p>' +
        '<div class="tarjeta"><h2>Tus prioridades</h2><ul class="lista-simple">' + resumen + '</ul>' +
          '<a href="#/agenda/temas">Cambiar mis temas</a> · <a href="#/agenda/ranking">Ver la lista de prioridades</a></div>' +
        filtroCotHTML(enMisTemas, agendaFiltro.cot) +
        '<label class="chico" for="buscar">Buscar por palabra, expediente o autor</label>' +
        '<input id="buscar" class="campo" type="search" value="' + esc(agendaFiltro.buscar) + '" placeholder="Por ejemplo: jubilación">' +
        '<p class="chico">' + lista.length + ' proyectos en tus temas, del más nuevo al más viejo.</p>' +
        '<ul class="lista-normas">' + visibles.map(function (p) { return filaProyecto(p); }).join('') + '</ul>' +
        (lista.length > visibles.length ? '<button class="boton secundario" id="mas">Ver más</button>' : '') +
        '<a class="norma-link" href="#/agenda/iniciativa"><span class="t" style="font-size:16px">¿Y si el proyecto que querés no existe?</span><span class="meta">Cómo funciona la iniciativa popular y dónde se firma</span></a>' +
        avisoProvisorio() + avisoModo() +
        '</main>', 'Agenda');
      app.querySelectorAll('[data-cot]').forEach(function (b) {
        b.addEventListener('click', function () {
          agendaFiltro.cot = b.getAttribute('data-cot'); agendaFiltro.cuantos = 30;
          var y = window.scrollY; agendaInicio(function () { window.scrollTo(0, y); });
        });
      });
      var buscar = document.getElementById('buscar'), espera;
      buscar.addEventListener('input', function () {
        clearTimeout(espera);
        espera = setTimeout(function () {
          agendaFiltro.buscar = buscar.value.trim(); agendaFiltro.cuantos = 30;
          agendaInicio(function () { var b2 = document.getElementById('buscar'); b2.focus(); b2.setSelectionRange(b2.value.length, b2.value.length); });
        }, 400);
      });
      var mas = document.getElementById('mas');
      if (mas) mas.addEventListener('click', function () { var y = window.scrollY; agendaFiltro.cuantos += 30; agendaInicio(function () { window.scrollTo(0, y); }); });
      if (despues) despues();
    }).catch(function () { pintar(barra({ volver: '#/vivos', volverTexto: 'Volver' }) + '<main><p class="cargando">No se pudieron cargar los proyectos.</p></main>'); });
  }

  function agendaTemas() {
    cargarAgenda().then(function () {
      var elegidos = misTemas();
      var cuenta = {};
      agenda.proyectos.forEach(function (p) { cuenta[p.tema] = (cuenta[p.tema] || 0) + 1; });
      function dibujar() {
        var ops = Object.keys(agenda.temas).map(function (t) {
          return '<button class="opcion" data-t="' + esc(t) + '" aria-pressed="' + (elegidos.indexOf(t) >= 0) + '">' + esc(agenda.temas[t]) +
            ' <span class="chico">(' + (cuenta[t] || 0) + ')</span></button>';
        }).join('');
        pintar(barra({ volver: '#/menu', volverTexto: 'Volver' }) +
          '<main><div class="chips"><span class="chip">Agenda ciudadana</span><span class="chip aviso">Prueba</span></div>' +
          '<h1>¿Qué temas te interesan?</h1>' +
          '<p>Elegí de 1 a 5. Te mostramos primero los proyectos de esos temas, para que no tengas que leer cientos. Lo podés cambiar cuando quieras.</p>' +
          '<div class="opciones" role="group" aria-label="Temas">' + ops + '</div>' +
          '<p class="chico">El tema sale de la comisión que estudia cada proyecto, con la misma lista que usa la Cámara de Diputados. Se guarda solo en este celular.</p>' +
          '</main>' + pie('<button class="boton principal" id="listo"' + (elegidos.length ? '' : ' disabled') + '>Ver los proyectos (' + elegidos.length + ' temas)</button>'), 'Temas');
        app.querySelectorAll('[data-t]').forEach(function (b) {
          b.addEventListener('click', function () {
            var t = b.getAttribute('data-t'), i = elegidos.indexOf(t);
            if (i >= 0) elegidos.splice(i, 1); else if (elegidos.length < 5) elegidos.push(t);
            var y = window.scrollY; dibujar(); window.scrollTo(0, y);
          });
        });
        document.getElementById('listo').addEventListener('click', function () {
          var d = local(); d.temas_agenda = elegidos.slice(); guardarLocal(d);
          if (location.hash === '#/agenda') agendaInicio(); else location.hash = '#/agenda';
        });
      }
      dibujar();
    });
  }

  function enviarApoyo(p, a) {
    if (MODO_PRUEBA) return Promise.resolve(null);
    var cuerpo = { accion: 'apoyo', participante: local().participante, proyecto: p.id, tema: p.tema,
      tipo: a ? a.tipo : 'quitar', fuente: a ? (a.fuente || '') : '', version: 1 };
    return fetch(SERVIDOR, { method: 'POST', body: JSON.stringify(cuerpo), headers: { 'Content-Type': 'text/plain;charset=utf-8' } })
      .then(function (res) { return res.json(); })
      .then(function (j) {
        if (!j || !j.ok) throw new Error((j && j.error) || 'El servidor no aceptó el apoyo');
        var d = apoyos(); if (d.apoyos[p.id]) { d.apoyos[p.id].enviada = true; guardarLocal(d); }
        agendaConteos = null; return j;
      });
  }

  function agendaProyecto(id) {
    cargarAgenda().then(function () {
      var p = agendaPorId[id]; if (!p) return noEncontrada();
      var d = apoyos(), previo = d.apoyos[p.id];
      var tipo = previo ? previo.tipo : null, fuente = previo ? previo.fuente : '';
      var cupo = agenda.prioridades_por_tema;
      var otros = enMiTema(p.tema).filter(function (x) { return x !== p.id; });
      var lleno = otros.length >= cupo;
      var url = urlProyecto(p);
      function dibujar(estado) {
        var fuentes = Object.keys(agenda.fuentes_pago).map(function (k) {
          return '<button class="opcion" data-f="' + k + '" aria-pressed="' + (fuente === k) + '">' + esc(agenda.fuentes_pago[k]) + '</button>';
        }).join('');
        var reemplazo = lleno && !previo ? '<div class="tarjeta alerta"><p>Ya tenés ' + cupo + ' prioridades en ' + esc(agenda.temas[p.tema]) + '. Para sumar esta, sacá una:</p><ul class="lista-simple">' +
          otros.map(function (x) { var o = agendaPorId[x]; return '<li>' + esc(o ? corto(legible(o.titulo), 90) : x) + ' <button class="boton texto" style="display:inline;min-height:0" data-quitar="' + esc(x) + '">Sacar</button></li>'; }).join('') +
          '</ul></div>' : '';
        var puede = !lleno || previo;
        var botonOk = tipo && (tipo === 'quiero' || fuente);
        pintar(barra({ volver: '#/agenda', volverTexto: 'Volver' }) +
          '<main>' + chipsProyecto(p) +
          '<h1 style="font-size:21px">' + esc(legible(p.titulo)) + '</h1>' +
          '<section class="tarjeta">' +
            '<div class="bloque"><div class="rotulo">Título oficial</div><p class="chico">«' + esc(p.titulo) + '»</p></div>' +
            '<div class="bloque"><div class="rotulo">Quién lo presentó</div><p>' + esc(p.autor || 'No figura') + '</p></div>' +
            '<div class="bloque"><div class="rotulo">Dónde está</div><p>' + esc(p.estado) + (p.comision ? ', comisión de ' + esc(p.comision) : '') + '. ' + esc(camara(p) + (p.jurisdiccion === 'Nación' && p.camara !== 'Senado' ? ' de la Nación' : '')) + ', expediente ' + esc(p.expediente) + ', ingresó el ' + esc(fecha(p.ingreso)) + '.</p></div>' +
            '<div class="bloque"><div class="rotulo">Tema</div><p>' + esc(agenda.temas[p.tema] || '') + '</p>' + (p.tema_por_titulo ? '<p class="chico">El Senado no informa a qué comisión fue: el tema sale de palabras del título.</p>' : '') + '</div>' +
            '<div class="bloque"><div class="rotulo">A quién afecta</div><p>' + (p.a_quien.length ? esc(p.a_quien.join(', ')) : 'No lo pudimos saber por el título.') + '</p><p class="chico">Lectura automática de las palabras del título, sin revisar.</p></div>' +
            '<div class="bloque"><div class="rotulo">Costo</div><p>' + (p.impacto_fiscal
              ? 'Pasa por la comisión de Presupuesto, señal de que puede costar plata. Todavía no tenemos una estimación oficial de cuánto ni sabemos si el proyecto dice de dónde sale.'
              : 'Todavía no leímos el texto completo: no sabemos si cuesta plata ni si dice de dónde sale.') + '</p></div>' +
            '<div class="bloque"><div class="rotulo">Texto completo</div>' +
              (p.url ? '<a href="' + esc(url) + '" target="_blank" rel="noopener">Ver el proyecto en el sitio oficial ↗</a>'
                : '<p>Buscalo en el sitio oficial con el expediente <strong>' + esc(p.expediente) + '</strong>. <button class="boton texto" style="display:inline;min-height:0" id="copiar">Copiar número</button></p>' +
                  (url ? '<a href="' + esc(url) + '" target="_blank" rel="noopener">Ir al sitio oficial: ' + esc(camara(p)) + ' ↗</a>' : '')) + '</div>' +
          '</section>' +
          '<section class="tarjeta"><h2>¿Querés que se trate primero?</h2>' +
            '<p class="chico">Tenés ' + cupo + ' prioridades por tema. En ' + esc(agenda.temas[p.tema] || 'este tema') + ' usaste ' + (otros.length + (previo ? 1 : 0)) + '.</p>' +
            reemplazo +
            (puede ? '<div class="opciones" role="group" aria-label="Tu apoyo">' +
              '<button class="opcion" data-tipo="quiero" aria-pressed="' + (tipo === 'quiero') + '">Lo quiero</button>' +
              '<button class="opcion" data-tipo="pago" aria-pressed="' + (tipo === 'pago') + '">Lo quiero y propongo cómo pagarlo</button></div>' +
              (tipo === 'pago' ? '<p><strong>¿De dónde saldría la plata?</strong></p><div class="opciones" role="group" aria-label="Cómo pagarlo">' + fuentes + '</div>' : '') +
              '<p class="chico">Las dos cuentan y se muestran. La lista de prioridades se ordena por la segunda, porque todo lo que se pide tiene un costo. Si no sabés de presupuesto, "Lo quiero" está bien.</p>' : '') +
            (estado ? '<div class="tarjeta alerta" role="alert"><p>' + esc(estado) + '</p></div>' : '') +
          '</section>' + avisoProvisorio() + avisoModo() +
          '</main>' + pie(
            (puede ? '<button class="boton principal" id="guardar"' + (botonOk ? '' : ' disabled') + '>' + (previo ? 'Guardar cambios' : 'Marcar como prioridad') + '</button>' : '') +
            (previo ? '<button class="boton texto" id="sacar">Sacar de mis prioridades</button>' : '')), 'Proyecto');
        app.querySelectorAll('[data-tipo]').forEach(function (b) {
          b.addEventListener('click', function () { tipo = b.getAttribute('data-tipo'); if (tipo === 'quiero') fuente = ''; var y = window.scrollY; dibujar(); window.scrollTo(0, y); });
        });
        app.querySelectorAll('[data-f]').forEach(function (b) {
          b.addEventListener('click', function () { fuente = b.getAttribute('data-f'); var y = window.scrollY; dibujar(); window.scrollTo(0, y); });
        });
        app.querySelectorAll('[data-quitar]').forEach(function (b) {
          b.addEventListener('click', function () {
            var x = b.getAttribute('data-quitar'), dd = apoyos(); delete dd.apoyos[x]; guardarLocal(dd);
            if (agendaPorId[x]) enviarApoyo(agendaPorId[x], null).catch(function () {});
            agendaProyecto(id);
          });
        });
        var g = document.getElementById('guardar');
        if (g) g.addEventListener('click', function () {
          var a = { tema: p.tema, tipo: tipo, fuente: tipo === 'pago' ? fuente : '', fecha: new Date().toISOString(), enviada: MODO_PRUEBA };
          var dd = apoyos(); dd.apoyos[p.id] = a; guardarLocal(dd);
          g.disabled = true; g.textContent = 'Guardando…';
          enviarApoyo(p, a).then(function () { location.hash = '#/agenda'; })
            .catch(function () { previo = a; dibujar('No pudimos mandarlo (¿sin señal?). Quedó guardado en este celular; probá de nuevo en un rato.'); });
        });
        var cp = document.getElementById('copiar');
        if (cp) cp.addEventListener('click', function () {
          if (navigator.clipboard) navigator.clipboard.writeText(p.expediente).then(function () { cp.textContent = 'Copiado ✓'; }, function () {});
        });
        var s = document.getElementById('sacar');
        if (s) s.addEventListener('click', function () {
          var dd = apoyos(); delete dd.apoyos[p.id]; guardarLocal(dd);
          enviarApoyo(p, null).catch(function () {});
          location.hash = '#/agenda';
        });
      }
      dibujar();
    });
  }

  function agendaRanking() {
    if (eleccion().nivel === 'municipal') return sinDatosNivel('Lo que la gente quiere que se trate', 'Todavía no traemos los proyectos del Concejo Deliberante de ' + esc(eleccion().municipio) + '. Los vamos a sumar.', '#/vivos');
    pintar(barra({ volver: '#/agenda', volverTexto: 'Volver' }) + '<main><p class="cargando">Cargando…</p></main>', 'Prioridades');
    Promise.all([cargarAgenda(), MODO_PRUEBA ? Promise.resolve(null) : fetch(SERVIDOR + (SERVIDOR.indexOf('?') < 0 ? '?' : '&') + 'accion=agenda')
      .then(function (r) { return r.json(); }).catch(function () { return null; })]).then(function (res) {
      var j = res[1];
      var conteos = (j && j.ok && j.proyectos) || {};
      if (MODO_PRUEBA) {
        var d = apoyos();
        Object.keys(d.apoyos).forEach(function (id) { conteos[id] = { quiero: d.apoyos[id].tipo === 'quiero' ? 1 : 0, pago: d.apoyos[id].tipo === 'pago' ? 1 : 0 }; });
      }
      var porTema = {};
      Object.keys(conteos).forEach(function (id) {
        var p = agendaPorId[id]; if (!p) return;
        if (jurAgenda(eleccion().nivel) && p.jurisdiccion !== jurAgenda(eleccion().nivel)) return;
        (porTema[p.tema] = porTema[p.tema] || []).push(p);
      });
      var bloques = Object.keys(porTema).map(function (t) {
        var lista = porTema[t].sort(function (a, b) {
          var ca = conteos[a.id], cb = conteos[b.id];
          return (cb.pago - ca.pago) || (cb.quiero - ca.quiero);
        }).slice(0, 10);
        var totalTema = porTema[t].reduce(function (acc, p) { return acc + conteos[p.id].quiero + conteos[p.id].pago; }, 0);
        return '<section class="tarjeta"><h2>' + esc(agenda.temas[t]) + '</h2>' + barraMeta(totalTema, 'Apoyos en este tema') +
          (TEMAS_CON_LIMITES[t] ? '<p class="chico aviso-intencion">Ojo: una iniciativa popular no puede tratar ' + TEMAS_CON_LIMITES[t] + ' (Ley 24.747, art. 3).</p>' : '') + '<ol class="lista-simple">' + lista.map(function (p) {
          var c = conteos[p.id];
          return '<li><a href="#/agenda/p/' + esc(p.id) + '">' + esc(corto(legible(p.titulo), 110)) + '</a><br><span class="chico">' +
            c.pago + ' con propuesta de pago · ' + c.quiero + ' "lo quiero"</span></li>';
        }).join('') + '</ol></section>';
      }).join('');
      pintar(barra({ volver: '#/agenda', volverTexto: 'Volver' }) +
        '<main><div class="chips"><span class="chip">Agenda ciudadana</span><span class="chip aviso">Encuesta no validada</span></div>' +
        '<h1>Lo que la gente quiere que se trate</h1>' +
        '<p>Por tema, ordenado por cuántas personas lo marcaron como prioridad <strong>y propusieron cómo pagarlo</strong>. Al lado se ve cuántas lo quieren sin decir cómo pagarlo.</p>' +
        (MODO_PRUEBA ? avisoModo() + '<p class="chico">Por ahora ves solo tus prioridades. Cuando se conecte la planilla, acá van a aparecer las de todos.</p>' : '') +
        cajaMeta() +
        (bloques || '<div class="tarjeta"><p>Todavía no hay prioridades marcadas.</p></div>') +
        '<div class="tarjeta"><p class="chico">Esto muestra lo que eligieron quienes usan la app, no lo que opina todo Tucumán ni todo el país. Cada persona tiene las mismas ' + agenda.prioridades_por_tema + ' prioridades por tema.</p></div>' +
        avisoProvisorio() + '</main>', 'Prioridades');
    });
  }

  function agendaIniciativa() {
    pintar(barra({ volver: '#/agenda', volverTexto: 'Volver' }) +
      '<main><div class="chips"><span class="chip">Agenda ciudadana</span></div>' +
      '<h1>Iniciativa popular: cuando el proyecto lo propone la gente</h1>' +
      '<section class="tarjeta"><h2>Qué es</h2><p>La Constitución Nacional (artículo 39) y la Ley 24.747 permiten que la ciudadanía presente un proyecto de ley al Congreso. Si junta las firmas necesarias, el Congreso está obligado a tratarlo dentro de los 12 meses.</p></section>' +
      '<section class="tarjeta"><h2>Qué hace falta</h2><ul class="lista-simple">' +
        '<li>Firmas del 1,5 % del padrón electoral nacional: hoy son <strong>' + miles(META_FIRMAS) + '</strong>.</li>' +
        '<li>Repartidas en al menos 6 provincias o distritos.</li>' +
        '<li>No puede tratar sobre reforma de la Constitución, tratados internacionales, impuestos, presupuesto ni temas penales.</li></ul></section>' +
      '<section class="tarjeta"><h2>¿Y los proyectos de la lista?</h2><p>Los proyectos que ves en la Agenda ya los presentaron legisladores: <strong>no necesitan firmas</strong>. Ahí tu apoyo sirve para mostrar qué querés que se trate primero. La firma es para cuando la gente propone un proyecto propio.</p></section>' +
      '<section class="tarjeta"><h2>Dónde se firma</h2><p>La Cámara Nacional Electoral aprobó en octubre de 2026 una plataforma oficial para firmar de forma electrónica, además del papel. La administra la propia Cámara.</p>' +
        '<p><strong>Lupa Ciudadana no junta firmas.</strong> Los apoyos de la app muestran intención; la firma que vale es la oficial.</p>' +
        botonFirmar() + '</section>' +
      '<section class="tarjeta"><h2>¿Y en Tucumán?</h2><p>La Constitución de Tucumán no prevé que la gente presente proyectos de ley con firmas: según su artículo 69, los proyectos los presentan los legisladores, el vicegobernador o el Poder Ejecutivo. Lo que sí podés hacer es apoyar en la Agenda los proyectos de la Legislatura que ya existen.</p></section>' +
      '<section class="tarjeta"><h2>Qué hace esta app</h2><p>Muestra qué temas quiere la gente que se traten. Eso sirve como antesala: si un tema junta prioridades en muchas provincias, se puede redactar el proyecto con especialistas y llevarlo a la firma oficial.</p></section>' +
      avisoProvisorio() + '</main>', 'Iniciativa popular');
  }

  // ---------- estado de la actualización automática (lo escribe el guardián) ----------
  var estadoDatos;  // datos/estado.json; undefined: sin pedir, null: no hay
  function cargarEstado() {
    if (estadoDatos !== undefined) return Promise.resolve(estadoDatos);
    return fetch('datos/estado.json', { cache: 'no-cache' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .catch(function () { return null; })
      .then(function (j) { estadoDatos = j; return j; });
  }
  function horaAr(iso) {
    if (!iso) return '';
    try {
      return new Date(iso).toLocaleString('es-AR', { timeZone: 'America/Argentina/Tucuman', day: 'numeric', month: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false }).replace(',', ' a las');
    } catch (e) { return fecha(iso); }
  }
  function lineaEstado(e) {
    if (!e) return '';
    var mal = e.estado === 'problema';
    return '<a class="estado-datos ' + (mal ? 'mal' : 'bien') + '" href="#/estado"><span class="punto" aria-hidden="true"></span><span>' +
      (e.ultima_ingesta ? 'Datos oficiales revisados el ' + esc(horaAr(e.ultima_ingesta)) : 'Todavía no hay una revisión de datos') + '. ' +
      (mal ? '<strong>Hay demoras o fallas en la actualización.</strong>' : 'La actualización automática funciona.') + '</span></a>';
  }
  var RESULTADO = { success: 'salió bien', failure: 'falló', cancelled: 'se canceló', timed_out: 'tardó demasiado y se cortó' };
  function robotsHTML(robots) {
    if (!robots || !robots.length) return '';
    return '<section class="tarjeta"><h2>Los robots</h2><p class="chico">Verde: anda bien. Rojo: hay que mirarlo.</p><ul class="robots">' +
      robots.map(function (r) {
        var mal = r.estado === 'problema';
        return '<li class="robot ' + (mal ? 'mal' : 'bien') + '"><span class="punto" aria-hidden="true"></span><div>' +
          '<strong>' + esc(r.nombre) + '</strong> <span class="chico">' + (mal ? 'Con problemas' : 'Anda bien') + '</span>' +
          '<p class="chico">' + esc(r.donde) + (r.cuando ? ' · ' + esc(r.cuando) : '') + '</p>' +
          (r.ultima ? '<p class="chico">Última vez: ' + esc(horaAr(r.ultima)) + ', ' + esc(RESULTADO[r.resultado] || r.resultado || 'sin resultado') +
            (r.enlace ? ' · <a href="' + esc(r.enlace) + '" target="_blank" rel="noopener">ver ↗</a>' : '') + '.</p>' : '<p class="chico">Todavía no corrió.</p>') +
          (mal && r.detalle ? '<p class="chico">' + esc(r.detalle) + '</p>' : '') +
          '</div></li>';
      }).join('') + '</ul></section>';
  }
  function pantallaEstado() {
    cargarEstado().then(function (e) {
      var cuerpo;
      if (!e) {
        cuerpo = '<div class="tarjeta"><p>Todavía no hay información del control automático.</p></div>';
      } else {
        var lista = function (nivel) {
          return (e.problemas || []).filter(function (p) { return p.nivel === nivel; })
            .map(function (p) { return '<li>' + esc(p.texto) + '</li>'; }).join('');
        };
        var prob = lista('problema'), avisos = lista('aviso');
        cuerpo = lineaEstado(e).replace('<a ', '<div ').replace('</a>', '</div>').replace(/ href="[^"]*"/, '') +
          '<section class="tarjeta"><h2>Problemas</h2>' + (prob ? '<ul class="lista-simple">' + prob + '</ul>' : '<p>Ninguno.</p>') +
          (e.issue ? '<p class="chico"><a href="' + esc(e.issue) + '" target="_blank" rel="noopener">Seguimiento público del problema ↗</a></p>' : '') + '</section>' +
          robotsHTML(e.robots) +
          (avisos ? '<section class="tarjeta"><h2>Avisos</h2><p class="chico">Cosas a mirar que no frenan la actualización.</p><ul class="lista-simple chico">' + avisos + '</ul></section>' : '') +
          '<section class="tarjeta"><h2>Cómo funciona</h2><p>Todos los días hábiles a la mañana dos programas traen los datos: uno descarga los boletines y los sitios oficiales, y otro las compras del país. Un tercero, el guardián, revisa cada dos horas que los dos hayan corrido, que no hayan fallado y que cada fuente siga trayendo publicaciones. Si algo anda mal, lo avisa acá y abre un aviso público en el repositorio.</p>' +
          (e.proxima_programada ? '<p class="chico">Próxima descarga programada: ' + esc(horaAr(e.proxima_programada)) + '.</p>' : '') +
          (e.generado ? '<p class="chico">Este estado cambió por última vez el ' + esc(horaAr(e.generado)) + '.</p>' : '') + '</section>';
      }
      pintar(barra({ volver: '#/', volverTexto: 'Volver' }) + '<main><h1>Estado de los datos</h1>' + cuerpo + '</main>', 'Estado de los datos');
    });
  }

  function noEncontrada() {
    pintar(barra() + '<main><h1>No encontramos esa página</h1><a class="boton secundario" href="#/">Ir al inicio</a></main>');
  }

  // Utilidades que usan otras pantallas (congreso.js).
  window.Lupa = {
    barra: barra, pintar: pintar, esc: esc, fecha: fecha, botonGrande: botonGrande, legible: legible, corto: corto,
    eleccion: eleccion, buscadorHTML: buscadorHTML, activarBuscador: activarBuscador, noEncontrada: function () { noEncontrada(); }
  };

  // ---------- navegación ----------
  function ruta() {
    var h = location.hash.replace(/^#\/?/, '');
    var p = h.split('/');
    if (!h) return inicio();
    if (p[0] === 'donde') return pantallaDonde();
    if (p[0] === 'menu') { var eM = eleccion(); return elegida(eM) ? pantallaMenu(eM) : pantallaDonde(); }
    if (p[0] === 'vivos') return pantallaVivos();
    if (p[0] === 'decidido') return pantallaDecidido();
    if (p[0] === 'como-funciona') return comoFunciona();
    if (p[0] === 'estado') return pantallaEstado();
    if (p[0] === 'congreso' && window.LupaCongreso) return window.LupaCongreso(p.slice(1));
    if (p[0] === 'agenda') { if (!p[1]) return agendaInicio(); if (p[1] === 'temas') return agendaTemas(); if (p[1] === 'ranking') return agendaRanking(); if (p[1] === 'iniciativa') return agendaIniciativa(); if (p[1] === 'p' && p[2]) return agendaProyecto(decodeURIComponent(p[2])); }
    if (p[0] === 'compras' && eleccion().nivel === 'nacional' && !p[1]) return comprasInicio();
    if (p[0] === 'compras' && eleccion().nivel !== 'provincial') {
      var eC = eleccion();
      if (!elegida(eC)) return pantallaDonde();
      return sinDatosNivel('¿En qué gasta el Estado?', eC.nivel === 'nacional'
        ? 'Todavía no tenemos las compras del Estado nacional. Estamos sumando la fuente oficial (las contrataciones publicadas por el Gobierno nacional), con la misma regla de siempre: cada monto con su cita del documento oficial.'
        : 'Todavía no tenemos las compras de ' + esc(eC.municipio) + '. Todavía no encontramos una fuente oficial de compras de ese municipio que podamos leer de forma automática. La vamos a sumar cuando la haya.');
    }
    if (p[0] === 'compras') { if (!p[1]) return comprasInicio(); if (p[1] === 'metodo') return comprasMetodo(); if (p[1] === 'anteriores') return comprasAnteriores(); if (p[1] === 'o' && p[2]) return comprasOrganismo(p[2]); return compraItem(p[1]); }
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
