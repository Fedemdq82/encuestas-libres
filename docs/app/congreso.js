/* Lupa Ciudadana · Qué hace cada legislador (Congreso de la Nación).
 *
 * Pantallas (todas con su fuente oficial a un toque):
 *   #/congreso[/s|/d][/proyectos|/presencia]  mapa de provincias con el índice elegido
 *   #/congreso/p/<provincia>                   senadores y diputados de una provincia
 *   #/congreso/l/<id>                          un legislador: proyectos que firmó y cómo votó
 *   #/congreso/ranking/<s|d>/<ley|todos|presencia>[/<tema>]  legisladores ordenados de más a menos
 *                                                   (con tema: proyectos propios de ese tema de la vida diaria)
 *   #/congreso/votaciones[/s|/d][/todas]       votaciones de cada cámara
 *   #/congreso/v/<id>                          una votación: mapa y cómo votó cada uno
 *
 * Datos: datos/congreso/ (los arma `python -m congreso`, ver congreso/).
 * Usa las utilidades de app.js a través de window.Lupa.
 */
(function () {
  'use strict';

  var CORTO = {
    JUJ: 'Jujuy', SAL: 'Salta', FOR: 'Formosa', MIS: 'Misiones', CAT: 'Catamarca', TUC: 'Tucumán',
    CHA: 'Chaco', COR: 'Corrientes', LRJ: 'La Rioja', SDE: 'Sgo. del Estero', SFE: 'Santa Fe',
    ERI: 'Entre Ríos', SJU: 'San Juan', CBA: 'Córdoba', BAS: 'Bs. As.', CABA: 'CABA', MZA: 'Mendoza',
    SLU: 'San Luis', NQN: 'Neuquén', LPA: 'La Pampa', RNE: 'Río Negro', CHU: 'Chubut', SCR: 'Santa Cruz',
    TDF: 'T. del Fuego'
  };
  var VOTO = {
    A: { t: 'A favor', cls: 'v-a' }, N: { t: 'En contra', cls: 'v-n' }, B: { t: 'Se abstuvo', cls: 'v-b' },
    X: { t: 'Ausente', cls: 'v-x' }, P: { t: 'Presidió la sesión', cls: 'v-p' }, S: { t: 'Presente sin votar', cls: 'v-x' },
    '?': { t: 'Sin dato', cls: 'v-x' }
  };
  var CAMARA = { S: 'Senado', D: 'Diputados' };
  var ESCALA = ['#E3EDF8', '#B9D0EA', '#86AAD6', '#4F7DB8', '#1F4E8C'];

  var indice = null, porId = {}, cache = {};

  function L() { return window.Lupa; }
  function cargar() {
    if (indice) return Promise.resolve(indice);
    return fetch('datos/congreso/indice.json', { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (j) {
        indice = j;
        j.legisladores.forEach(function (l) { porId[l.id] = l; });
        j.votaciones.forEach(function (v) { porId[v.id] = v; });
        return j;
      });
  }
  function detalle(tipo, id) {
    var k = tipo + '/' + id;
    if (cache[k]) return Promise.resolve(cache[k]);
    return fetch('datos/congreso/' + k + '.json', { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (j) { cache[k] = j; return j; });
  }
  function error(volver) {
    var u = L();
    u.pintar(u.barra({ volver: volver || '#/menu', volverTexto: 'Volver' }) +
      '<main><h1>Qué hace cada legislador</h1><div class="tarjeta alerta"><p>Todavía no pudimos cargar estos datos. ' +
      'Revisá la conexión y volvé a probar en un rato.</p></div></main>', 'Congreso');
  }
  function cargando(volver) {
    var u = L();
    u.pintar(u.barra({ volver: volver, volverTexto: 'Volver' }) + '<main><p class="cargando">Cargando…</p></main>', 'Congreso');
  }

  // ---------- utilidades ----------
  function nombre(l) { return l.no + ' ' + l.ap; }
  function provincia(c) { return (indice.provincias[c] || [c])[0]; }
  function deProvincia(cod, cam) {
    return indice.legisladores.filter(function (l) { return l.prov === cod && (!cam || l.c === cam); });
  }
  function presencia(l) { return l.vt ? Math.round(100 * l.vp / l.vt) : null; }
  function valor(l, metrica) { return metrica === 'presencia' ? presencia(l) : l.pa; }
  function ventana() { return indice.ventana || indice.desde; }
  function enVentana() { return 'en los últimos 12 meses (desde el ' + L().fecha(ventana()) + ')'; }
  function promedio(lista, metrica) {
    var vals = lista.map(function (l) { return valor(l, metrica); }).filter(function (x) { return x != null; });
    if (!vals.length) return null;
    return vals.reduce(function (a, b) { return a + b; }, 0) / vals.length;
  }
  function redondo(x) { return x == null ? '–' : x >= 10 ? String(Math.round(x)) : String(Math.round(x * 10) / 10).replace('.', ','); }
  function plural(n, uno, varios) { return n + ' ' + (n === 1 ? uno : varios); }
  function foto(l, tam) {
    var ini = (l.no[0] || '') + (l.ap[0] || '');
    return '<span class="foto-leg" style="width:' + tam + 'px;height:' + tam + 'px" aria-hidden="true"><span>' + L().esc(ini) + '</span>' +
      (l.foto ? '<img src="' + L().esc(l.foto) + '" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">' : '') + '</span>';
  }
  function chipVoto(v) { var x = VOTO[v] || VOTO['?']; return '<span class="chip ' + x.cls + '">' + x.t + '</span>'; }
  function tituloVotacion(v) { return L().legible(v.titulo); }
  function fuenteCamara(cam, que) {
    var f = (indice.fuentes || {})[CAMARA[cam]] || {};
    var u = f[que];
    return u ? '<a href="' + L().esc(u) + '" target="_blank" rel="noopener">' + (cam === 'S' ? 'Senado de la Nación' : 'Cámara de Diputados') + '</a>' : '';
  }
  function pieFuente() {
    return '<p class="chico muted">Datos oficiales del ' + fuenteCamara('S', 'votaciones') + ' y de la ' + fuenteCamara('D', 'votaciones') +
      '. Los números de cada legislador cuentan ' + enVentana() + ', igual para todos, así se comparan en las mismas condiciones. Actualizado el ' +
      L().fecha(indice.actualizado) + '.</p>';
  }
  function notaDiputados() {
    var h = indice.diputados_abiertos_hasta;
    if (!h) return '';
    return '<p class="chico muted">En Diputados, quién es el autor principal sale de los datos abiertos y del buscador de proyectos de la Cámara, que hoy llegan hasta el ' + L().fecha(h) +
      '. Los proyectos más nuevos aparecen como «firmados, sin dato del autor todavía» hasta que la Cámara lo publique. Diputados tampoco publica completa la lista de los que acompañó antes de esa fecha.</p>';
  }
  function selector(opciones, actual) {
    return '<div class="segmento" role="group">' + opciones.map(function (o) {
      return '<a class="chip-boton" href="' + o.href + '" aria-pressed="' + (o.v === actual) + '">' + o.t + '</a>';
    }).join('') + '</div>';
  }
  function barraVotos(n) {
    var tot = ['A', 'N', 'B', 'X'].reduce(function (s, k) { return s + (n[k] || 0); }, 0) || 1;
    return '<div class="apilada" aria-hidden="true">' + ['A', 'N', 'B', 'X'].map(function (k) {
      return n[k] ? '<i class="' + VOTO[k].cls + '" style="width:' + (100 * n[k] / tot) + '%"></i>' : '';
    }).join('') + '</div>';
  }
  function cuentaVotos(n) {
    return '<span class="v-a-t">' + (n.A || 0) + ' a favor</span> · <span class="v-n-t">' + (n.N || 0) + ' en contra</span>' +
      (n.B ? ' · ' + n.B + (n.B === 1 ? ' abstención' : ' abstenciones') : '') + (n.X ? ' · ' + plural(n.X, 'ausente', 'ausentes') : '');
  }

  // ---------- mapa de cuadraditos ----------
  // tiles: {COD: {fondo, texto, valor, sub, etiqueta}}
  function mapa(tiles, hrefDe, marcada) {
    var celdas = Object.keys(indice.provincias).map(function (c) {
      var p = indice.provincias[c], t = tiles[c] || {};
      var oscuro = t.oscuro ? ' oscuro' : '';
      return '<a class="prov' + oscuro + (c === marcada ? ' marcada' : '') + '" href="' + hrefDe(c) + '" style="grid-column:' + (p[1] + 1) + ';grid-row:' + (p[2] + 1) +
        ';background:' + (t.fondo || 'var(--gris)') + '" aria-label="' + L().esc(p[0] + ': ' + (t.etiqueta || '')) + '">' +
        '<span class="n">' + L().esc(CORTO[c] || c) + '</span>' +
        (t.valor != null ? '<b>' + t.valor + '</b>' : '') + (t.sub || '') + '</a>';
    }).join('');
    return '<div class="mapa-ar">' + celdas + '</div>';
  }
  function escala(vals) {
    // Cinco tonos por posición (quintiles): así se ve quién está arriba y quién abajo.
    var orden = vals.filter(function (x) { return x != null; }).sort(function (a, b) { return a - b; });
    return function (x) {
      if (x == null || !orden.length) return null;
      var pos = 0; while (pos < orden.length && orden[pos] < x) pos++;
      var i = Math.min(4, Math.floor(5 * pos / orden.length));
      return { fondo: ESCALA[i], oscuro: i >= 3 };
    };
  }

  // ---------- pantalla: mapa ----------
  function inicio(cam, metrica) {
    var u = L();
    var e = u.eleccion();
    var volver = '#/menu';
    var cods = Object.keys(indice.provincias);
    var proms = {};
    cods.forEach(function (c) { proms[c] = promedio(deProvincia(c, cam), metrica); });
    var color = escala(cods.map(function (c) { return proms[c]; }));
    var tiles = {};
    cods.forEach(function (c) {
      var col = color(proms[c]) || {};
      tiles[c] = { fondo: col.fondo, oscuro: col.oscuro, valor: proms[c] == null ? null : redondo(proms[c]) + (metrica === 'presencia' ? '%' : ''),
        etiqueta: proms[c] == null ? 'sin datos' : redondo(proms[c]) + (metrica === 'presencia' ? ' por ciento de presencia' : ' proyectos por legislador') };
    });
    var hayDatos = indice.legisladores.some(function (l) { return l.c === cam; });
    var explica = metrica === 'presencia'
      ? 'El número es el promedio de <strong>presencia en las votaciones</strong>: de cada 100 votaciones, en cuántas estuvo y votó cada ' + (cam === 'S' ? 'senador' : 'diputado') + ' de esa provincia.'
      : 'El número es el promedio de <strong>proyectos propios</strong> (los que presentó como autor principal, sin contar los que solo acompañó con su firma) de cada ' + (cam === 'S' ? 'senador' : 'diputado') + ' de esa provincia, ' + enVentana() + '.';
    var lista = cods.filter(function (c) { return proms[c] != null; }).sort(function (a, b) { return proms[b] - proms[a]; });
    var base = '#/congreso/' + cam.toLowerCase() + '/';
    u.pintar(u.barra({ volver: volver, volverTexto: 'Volver' }) +
      '<main>' +
      '<h1>¿Qué hace cada legislador?</h1>' +
      '<p>Tocá una provincia para ver a sus senadores y diputados: qué proyectos firmaron y cómo votaron cada ley.</p>' +
      selector([{ v: 'S', t: 'Senado', href: '#/congreso/s/' + metrica }, { v: 'D', t: 'Diputados', href: '#/congreso/d/' + metrica }], cam) +
      selector([{ v: 'proyectos', t: 'Proyectos propios', href: base + 'proyectos' }, { v: 'presencia', t: 'Presencia al votar', href: base + 'presencia' }], metrica) +
      (hayDatos ? mapa(tiles, function (c) { return '#/congreso/p/' + c; }, e.nivel === 'provincial' ? 'TUC' : '') +
        '<div class="leyenda-escala"><span>Menos</span>' + ESCALA.map(function (c) { return '<i style="background:' + c + '"></i>'; }).join('') + '<span>Más</span></div>' +
        '<p class="chico">' + explica + '</p>' + (cam === 'D' && metrica !== 'presencia' ? notaDiputados() : '')
        : '<div class="tarjeta alerta"><p>Todavía no tenemos los datos de' + (cam === 'S' ? 'l Senado' : ' Diputados') + '. El robot los está bajando: volvé a mirar en un rato.</p></div>') +
      u.botonGrande('#/congreso/ranking/' + cam.toLowerCase() + '/' + (metrica === 'presencia' ? 'presencia' : 'ley'), '🏆', 'Ranking: quién trabajó más', 'Todos los ' + (cam === 'S' ? 'senadores' : 'diputados') + ' ordenados por leyes propias o por presencia al votar, en los últimos 12 meses') +
      u.botonGrande('#/congreso/votaciones/' + cam.toLowerCase(), '🗳️', 'Cómo votó cada uno en cada ley', 'Las votaciones de' + (cam === 'S' ? 'l Senado' : ' Diputados') + ', con el voto de cada legislador') +
      (lista.length ? '<details class="tarjeta"><summary class="resumen-lista">Ver las provincias en orden</summary><ol class="lista-simple">' +
        lista.map(function (c) { return '<li><a href="#/congreso/p/' + c + '">' + u.esc(provincia(c)) + '</a>: ' + tiles[c].valor + '</li>'; }).join('') +
        '</ol></details>' : '') +
      pieFuente() +
      '</main>', 'Qué hace cada legislador');
  }

  // ---------- pantalla: provincia ----------
  function filaLegislador(l) {
    var u = L(), pr = presencia(l);
    return '<li data-buscable><a class="norma-link fila-leg" href="#/congreso/l/' + u.esc(l.id) + '">' + foto(l, 56) +
      '<span class="textos"><span class="t">' + u.esc(nombre(l)) + '</span><span class="meta">' + u.esc(l.bloque) + '</span>' +
      '<span class="cifras-leg"><span>📝 ' + plural(l.pa, 'proyecto propio', 'proyectos propios') + '</span>' +
      (pr != null ? '<span>🗳️ votó en ' + l.vp + ' de ' + l.vt + '</span>' : '') +
      (partePlata(l) != null ? '<span>💰 ' + partePlata(l) + '% de sus leyes cuestan plata</span>' : '') +
      (foco(l, 3).length ? '<span>Se enfoca en ' + foco(l, 3).map(function (k) { return temas()[k].icono; }).join(' ') + '</span>' : '') +
      '</span></span></a></li>';
  }
  function pantallaProvincia(cod) {
    var u = L();
    if (!indice.provincias[cod]) return u.noEncontrada();
    function seccion(cam, titulo) {
      var ls = deProvincia(cod, cam).sort(function (a, b) { return b.pa - a.pa || b.p - a.p; });
      if (!ls.length) return '';
      return '<h2 class="titulo-seccion">' + titulo + ' (' + ls.length + ')</h2><ul class="lista-normas">' + ls.map(filaLegislador).join('') + '</ul>';
    }
    var muchos = deProvincia(cod).length > 8;
    u.pintar(u.barra({ volver: '#/congreso', volverTexto: 'Mapa' }) +
      '<main><h1>' + u.esc(provincia(cod)) + '</h1>' +
      '<p class="chico">Ordenados por cantidad de proyectos propios (los que presentó como autor), ' + enVentana() + '. Tocá a cada uno para ver sus proyectos y cómo votó.</p>' +
      (muchos ? u.buscadorHTML() : '') +
      seccion('S', 'Senadores') + seccion('D', 'Diputados') +
      pieFuente() + '</main>', provincia(cod));
    if (muchos) u.activarBuscador();
  }

  // Cuánto cuida el presupuesto: qué parte de sus proyectos propios implica gasto o recursos del Estado.
  function indicadorPlata(l) {
    var pc = partePlata(l);
    if (l.c === 'S') return '<div class="indicador ancho"><span class="chico">💰 Cuidado del presupuesto</span><b>Sin dato</b><span class="chico">El Senado no publica a qué comisión va cada proyecto.</span></div>';
    if (pc == null) return '<div class="indicador ancho"><span class="chico">💰 Cuidado del presupuesto</span><b>–</b><span class="chico">Necesitamos al menos ' + MIN_PRESUPUESTO + ' proyectos de ley propios para calcularlo.</span></div>';
    var cmp = mediaPlata('D');
    return '<div class="indicador ancho plata-ind"><span class="chico">💰 Cuidado del presupuesto</span><b>' + pc + '% de sus leyes cuestan plata</b>' +
      '<span class="chico">' + l.ppl + ' de sus ' + l.plk + ' proyectos de ley propios van a la Comisión de Presupuesto: implican gasto o resignan recursos.' +
      (cmp != null ? ' El promedio de Diputados es ' + cmp + '%.' : '') + ' <a href="#/congreso/ranking/d/presupuesto">Ver ranking</a></span></div>';
  }
  var _media = {};
  function mediaPlata(cam) {
    if (cam in _media) return _media[cam];
    var pp = 0, pa = 0;
    indice.legisladores.forEach(function (l) { if (l.c === cam && partePlata(l) != null) { pp += l.ppl; pa += l.plk; } });
    return (_media[cam] = pa ? Math.round(100 * pp / pa) : null);
  }
  // "Se enfoca en": los temas donde presentó más proyectos propios, y cuánto es saludos y homenajes.
  function perfilTemas(l) {
    var u = L(), pt = l.pt || {}, ks = foco(l, 3);
    if (!l.pa || !ks.length) return '';
    var sustantivos = l.pa - (pt.otros || 0) - (pt.homenajes || 0);
    var h = pt.homenajes || 0;
    return '<section class="tarjeta perfil"><h2>¿En qué se enfoca?</h2>' +
      '<p class="chico">Los temas donde presentó más proyectos propios, ' + enVentana() + '.</p>' +
      '<div class="chips cot">' + ks.map(function (k) {
        var t = temas()[k];
        return '<button class="chip-boton" data-tema="' + u.esc(k) + '"><span aria-hidden="true">' + t.icono + '</span> ' + u.esc(t.nombre) +
          ' <span class="cuenta">' + pt[k] + (sustantivos ? ' · ' + Math.round(100 * pt[k] / sustantivos) + '%' : '') + '</span></button>';
      }).join('') + '</div>' +
      (h ? '<p class="chico">🎉 Además, ' + h + ' de sus ' + l.pa + ' proyectos propios (' + Math.round(100 * h / l.pa) + '%) son saludos, homenajes o repudios.</p>' : '') +
      '<p class="chico muted">' + avisoTema() + '</p></section>';
  }

  // ---------- pantalla: legislador ----------
  function pantallaLegislador(id) {
    var u = L(), l = porId[id];
    if (!l || !l.c) return u.noEncontrada();
    cargando('#/congreso/p/' + l.prov);
    detalle('l', id).then(function (d) {
      var pr = presencia(l);
      var votos = Object.keys(d.votos).map(function (vid) { return { v: porId[vid], voto: d.votos[vid] }; })
        .filter(function (x) { return x.v && x.v.fecha >= ventana(); })
        .sort(function (a, b) { return a.v.fecha < b.v.fecha ? 1 : a.v.fecha > b.v.fecha ? -1 : 0; });
      var generales = votos.filter(function (x) { return x.v.gen; });
      var otros = votos.filter(function (x) { return !x.v.gen; });
      function filaVoto(x, i) {
        return '<li' + (i >= 8 ? ' data-mas hidden' : '') + '><a class="fila-voto" href="#/congreso/v/' + u.esc(x.v.id) + '">' + chipVoto(x.voto) +
          '<span class="t">' + u.esc(u.corto(tituloVotacion(x.v), 140)) + '</span><span class="meta">' + u.fecha(x.v.fecha) + (x.v.tipo ? ' · ' + u.esc(x.v.tipo) : '') + '</span></a></li>';
      }
      function filaProyecto(p, i) {
        return '<li' + (i >= 8 ? ' data-mas hidden' : '') + '><a class="fila-voto" href="' + u.esc(p.url) + '" target="_blank" rel="noopener">' +
          '<span class="chips">' + chipTema(p.cotidiano) + '<span class="chip">' + u.esc(tipoProyecto(p.tipo)) + '</span>' + (p.presupuesto ? '<span class="chip aviso">💰 Cuesta plata</span>' : '') + '</span>' +
          '<span class="t">' + u.esc(u.corto(u.legible(p.titulo), 160)) + '</span><span class="meta">' + u.esc(p.exp) + ' · ' + u.fecha(p.fecha) + ' · ver en el sitio oficial ↗</span></a></li>';
      }
      function lista(items, fila, cuantos) {
        return '<ul class="lista-votos">' + items.map(fila).join('') + '</ul>' +
          (items.length > 8 ? '<button class="boton texto" data-ver-mas>Ver ' + (items.length - 8) + ' más</button>' : '') + (cuantos || '');
      }
      var cam = l.c === 'S' ? 'Senado' : 'Diputados';
      var props = d.proyectos.filter(function (p) { return !p.fecha || p.fecha >= ventana(); });
      var propios = props.filter(function (p) { return p.autor === true; });
      // Primero los proyectos de ley, que son los que cambian normas; después el resto.
      var esLey = function (p) { return /^(PL|LEY)$|DE LEY$/i.test(String(p.tipo || '').trim()); };
      propios.sort(function (a, b) { return (esLey(b) - esLey(a)) || (a.fecha < b.fecha ? 1 : a.fecha > b.fecha ? -1 : 0); });
      // Filtro "¿De qué tratan?": botones con los temas de sus proyectos propios.
      var temaSel = '';
      function propiosHTML() {
        var vis = temaSel ? propios.filter(function (p) { return p.cotidiano === temaSel; }) : propios;
        var t = temas()[temaSel];
        return (propios.length > 3 ? filtroTemas(propios, temaSel, '¿De qué tratan sus proyectos?') : '') +
          (t ? '<p class="chico">' + plural(vis.length, 'proyecto propio', 'proyectos propios') + ' sobre ' + t.icono + ' ' + u.esc(t.nombre.toLowerCase()) + '. ' + avisoTema() + '</p>'
            : propios.length > 3 ? '<p class="chico muted">' + avisoTema() + '</p>' : '') +
          lista(vis, filaProyecto);
      }
      var acompano = props.filter(function (p) { return p.autor === false; });
      var sinDato = props.filter(function (p) { return p.autor == null; });
      u.pintar(u.barra({ volver: '#/congreso/p/' + l.prov, volverTexto: provincia(l.prov) }) +
        '<main>' +
        '<div class="cabeza-leg">' + foto(l, 88) + '<div><h1>' + u.esc(nombre(l)) + '</h1>' +
          '<p>' + cam + ' · ' + u.esc(provincia(l.prov)) + '</p><p class="chico">' + u.esc(l.bloque) + (l.hasta ? ' · mandato hasta el ' + u.fecha(l.hasta) : '') + '</p></div></div>' +
        '<div class="indicadores dos">' +
          '<div class="indicador"><span class="chico">Proyectos propios</span><b>' + l.pa + '</b><span class="chico">' + l.pla + ' de ley' + (l.p - l.pa - (l.ps || 0) > 0 ? ' · además acompañó ' + (l.p - l.pa - (l.ps || 0)) : '') + '</span></div>' +
          '<div class="indicador"><span class="chico">Presencia al votar</span><b>' + (pr != null ? pr + '%' : '–') + '</b><span class="chico">' +
            (l.vt ? 'votó en ' + l.vp + ' de ' + l.vt : 'sin votaciones todavía') + '</span></div>' +
          indicadorPlata(l) +
        '</div>' +
        perfilTemas(l) +
        '<section class="tarjeta" data-lista><h2>Proyectos que presentó (autor principal)</h2>' +
          '<p class="chico">Los que escribió y presentó, ' + enVentana() + '. Muestran su línea de trabajo. Primero los proyectos de ley.</p>' +
          (l.pp != null ? '<p class="plata"><strong>💰 ' + l.pp + ' de sus ' + l.pa + ' proyectos propios cuestan plata.</strong> La Cámara los mandó a la Comisión de Presupuesto: implican gasto o recursos del Estado. Proponer derechos es fácil; lo importante es quién los paga.</p>'
            : (l.c === 'S' ? '<p class="chico muted">En el Senado todavía no sabemos cuáles cuestan plata: no publica de forma abierta a qué comisión va cada proyecto.</p>' : '')) +
          (propios.length ? '<div id="propios">' + propiosHTML() + '</div>' : '<p class="chico">No encontramos proyectos presentados como autor en ese período.</p>') +
          (acompano.length ? '<details><summary class="resumen-lista">Ver ' + plural(acompano.length, 'proyecto', 'proyectos') + ' de otros que acompañó con su firma</summary>' +
            '<ul class="lista-votos">' + acompano.map(function (p) { return filaProyecto(p, 0); }).join('') + '</ul></details>' : '') +
          (sinDato.length ? '<details><summary class="resumen-lista">Ver ' + plural(sinDato.length, 'proyecto firmado', 'proyectos firmados') + ' sin dato del autor todavía</summary>' +
            '<ul class="lista-votos">' + sinDato.map(function (p) { return filaProyecto(p, 0); }).join('') + '</ul></details>' : '') +
          (l.c === 'D' ? notaDiputados() : '') +
        '</section>' +
        '<section class="tarjeta" data-lista><h2>Cómo votó cada ley</h2>' +
          (generales.length ? lista(generales, filaVoto) : '<p class="chico">Todavía no hay votaciones en general desde que asumió.</p>') +
          (otros.length ? '<details><summary class="resumen-lista">Ver también ' + plural(otros.length, 'votación', 'votaciones') + ' de artículos, mociones y otros temas</summary>' +
            '<ul class="lista-votos">' + otros.map(function (x) { return filaVoto(x, 0); }).join('') + '</ul></details>' : '') +
        '</section>' +
        '<a class="boton secundario" href="' + u.esc(l.url) + '" target="_blank" rel="noopener">Ver su ficha oficial en el sitio ' + (l.c === 'S' ? 'del Senado' : 'de Diputados') + ' ↗</a>' +
        pieFuente() + '</main>', nombre(l));
      // "Ver más" de cada lista; la de proyectos propios se vuelve a dibujar al elegir un tema.
      var perfil = app().querySelector('.perfil');
      if (perfil) perfil.addEventListener('click', function (ev) {
        var t = ev.target.closest('[data-tema]'), caja = document.getElementById('propios');
        if (!t || !caja) return;
        temaSel = t.getAttribute('data-tema'); caja.innerHTML = propiosHTML();
        caja.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
      app().querySelectorAll('[data-lista]').forEach(function (sec) {
        sec.addEventListener('click', function (ev) {
          var b = ev.target.closest('[data-ver-mas]');
          if (b) {
            (b.closest('#propios') || sec).querySelectorAll('[data-mas]').forEach(function (x) { x.hidden = false; });
            b.remove();
            return;
          }
          var t = ev.target.closest('[data-tema]'), caja = document.getElementById('propios');
          if (t && caja && caja.contains(t)) { temaSel = t.getAttribute('data-tema'); caja.innerHTML = propiosHTML(); }
        });
      });
    }).catch(function () { error('#/congreso/p/' + l.prov); });
  }
  function tipoProyecto(t) {
    var m = { PL: 'Proyecto de ley', PD: 'Declaración', PR: 'Resolución', PC: 'Comunicación', CO: 'Comunicación oficial', LEY: 'Proyecto de ley', RESOLUCION: 'Resolución', DECLARACION: 'Declaración' };
    var k = String(t || '').toUpperCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
    return m[k] || (t ? t.charAt(0).toUpperCase() + t.slice(1).toLowerCase() : 'Proyecto');
  }
  function app() { return document.getElementById('app'); }

  // ---------- temas "de la vida diaria" (config/temas_cotidianos.yaml) ----------
  // Los pone un programa leyendo el título del proyecto, sin IA: puede equivocarse.
  function temas() { return (indice && indice.temas) || {}; }
  function chipTema(k) {
    var t = temas()[k];
    return t ? '<span class="chip tema">' + t.icono + ' ' + L().esc(t.nombre) + '</span>' : '';
  }
  // Temas en los que más trabajó (proyectos propios), sin contar "otros" ni saludos y homenajes.
  var NO_FOCO = { otros: 1, homenajes: 1 };
  function foco(l, n) {
    var pt = l.pt || {};
    return Object.keys(pt).filter(function (k) { return !NO_FOCO[k] && temas()[k]; })
      .sort(function (a, b) { return pt[b] - pt[a]; }).slice(0, n || 3);
  }
  // De cada 100 proyectos de LEY propios, cuántos cuestan plata (van a la Comisión de Presupuesto).
  // Solo leyes: las declaraciones y homenajes no crean gasto y harían parecer "cuidadoso" a cualquiera.
  var MIN_PRESUPUESTO = 5;
  function partePlata(l) { return l.plk != null && l.plk >= MIN_PRESUPUESTO ? Math.round(100 * l.ppl / l.plk) : null; }

  // Las reglas son públicas: cualquiera puede revisarlas y proponer cambios.
  var REGLAS_TEMAS = 'https://github.com/Fedemdq82/lupa-ciudadana/blob/main/config/temas_cotidianos.yaml';
  function avisoTema() {
    return 'El tema lo pone un programa leyendo el título, sin IA: puede equivocarse. <a href="' + REGLAS_TEMAS + '" target="_blank" rel="noopener">Ver las reglas, abiertas para revisar ↗</a>';
  }
  // Botones con los temas que aparecen en `lista` y cuántos hay de cada uno.
  function filtroTemas(lista, actual, rotulo) {
    var u = L(), cuenta = {};
    lista.forEach(function (p) { cuenta[p.cotidiano] = (cuenta[p.cotidiano] || 0) + 1; });
    // De más a menos: primero los temas en los que más trabajó; "Otros temas" al final.
    var claves = Object.keys(temas()).filter(function (k) { return cuenta[k]; })
      .sort(function (a, b) { return (a === 'otros') - (b === 'otros') || cuenta[b] - cuenta[a]; });
    if (claves.length < 2) return '';
    return '<div class="filtro-cot"><p class="rotulo-filtro">' + rotulo + '</p><div class="chips cot">' +
      '<button class="chip-boton" data-tema="" aria-pressed="' + (!actual) + '">Todos <span class="cuenta">' + lista.length + '</span></button>' +
      claves.map(function (k) {
        var t = temas()[k];
        return '<button class="chip-boton" data-tema="' + u.esc(k) + '" aria-pressed="' + (k === actual) + '"><span aria-hidden="true">' + t.icono + '</span> ' + u.esc(t.nombre) + ' <span class="cuenta">' + cuenta[k] + '</span></button>';
      }).join('') + '</div></div>';
  }


  // ---------- pantalla: ranking ----------
  var CRITERIOS = {
    ley: { t: 'Leyes propias', f: function (l) { return l.pla; }, u: function (n) { return plural(n, 'proyecto de ley propio', 'proyectos de ley propios'); } },
    propios: { t: 'Todos los propios', f: function (l) { return l.pa; }, u: function (n) { return plural(n, 'proyecto propio', 'proyectos propios'); } },
    todos: { t: 'Todo lo que firmó', f: function (l) { return l.p; }, u: function (n) { return plural(n, 'proyecto firmado', 'proyectos firmados') + ' (propios y de otros)'; } },
    presencia: { t: 'Presencia al votar', f: function (l) { return presencia(l); }, u: function (n, l) { return n + '% (votó en ' + l.vp + ' de ' + l.vt + ')'; } },
    presupuesto: { t: '💰 Cuida el presupuesto', f: function (l) { var pc = partePlata(l); return pc == null ? null : 100 - pc; },
      u: function (n, l) { return n + '% de sus leyes no cuestan plata (' + l.ppl + ' de ' + l.plk + ' sí)'; } }
  };
  function pantallaRanking(cam, crit, tema) {
    var u = L(), c = CRITERIOS[crit] || CRITERIOS.ley, tt = temas()[tema];
    if (!tt) tema = '';
    // Con un tema elegido: quién presentó más proyectos propios sobre ese tema.
    if (tt) c = { f: function (l) { return (l.pt || {})[tema] || null; }, u: function (n) { return plural(n, 'proyecto propio', 'proyectos propios') + ' sobre ' + tt.nombre.toLowerCase(); } };
    var ls = indice.legisladores.filter(function (l) { return l.c === cam && c.f(l) != null; })
      .sort(function (a, b) { return c.f(b) - c.f(a) || (crit === 'presupuesto' && !tt ? b.plk - a.plk : 0) || b.p - a.p || (a.ap < b.ap ? -1 : 1); });
    var base = '#/congreso/ranking/';
    var puesto = 0, ant = null;
    var filas = ls.map(function (l, i) {
      var val = c.f(l);
      if (val !== ant) { puesto = i + 1; ant = val; }
      return '<li data-buscable' + (i >= 30 ? ' data-extra hidden' : '') + '><a class="norma-link fila-leg" href="#/congreso/l/' + u.esc(l.id) + '">' +
        '<span class="puesto">' + puesto + '</span>' + foto(l, 48) +
        '<span class="textos"><span class="t">' + u.esc(nombre(l)) + '</span><span class="meta">' + u.esc(provincia(l.prov)) + ' · ' + u.esc(l.bloque) + '</span>' +
        '<span class="cifras-leg"><b>' + c.u(val, l) + '</b>' + (!tema && crit !== 'presencia' && crit !== 'presupuesto' && l.pp != null ? '<span>💰 ' + plural(l.pp, 'cuesta plata', 'cuestan plata') + '</span>' : '') + '</span></span></a></li>';
    }).join('');
    u.pintar(u.barra({ volver: '#/congreso/' + cam.toLowerCase(), volverTexto: 'Mapa' }) +
      '<main><h1>Ranking: ¿quién produce más?</h1>' +
      '<p>Los legisladores trabajan para nosotros. Acá podés evaluarlos por lo que producen: las leyes que proponen y si están cuando hay que votar.</p>' +
      selector([{ v: 'S', t: 'Senado', href: base + 's/' + crit }, { v: 'D', t: 'Diputados', href: base + 'd/' + crit }], cam) +
      '<div class="segmento cuatro" role="group">' + Object.keys(CRITERIOS).map(function (k) {
        return '<a class="chip-boton" href="' + base + cam.toLowerCase() + '/' + k + '" aria-pressed="' + (!tema && k === crit) + '">' + CRITERIOS[k].t + '</a>';
      }).join('') + '</div>' +
      rankingTemas(cam, tema, base + cam.toLowerCase() + '/' + (crit === 'presencia' ? 'propios' : crit)) +
      '<p class="chico">Ordenados de más a menos, ' + enVentana() + ': el mismo período para todos, tenga uno o muchos años en el cargo. ' +
      (!tt && crit === 'presupuesto' ? 'Primero los que menos gasto proponen: de cada 100 proyectos de <strong>ley</strong> propios, cuántos <strong>no</strong> van a la Comisión de Presupuesto. ' +
        'Un proyecto va a Presupuesto cuando implica gasto o resigna recursos del Estado (por ejemplo, bajar un impuesto). Contamos solo leyes porque las declaraciones y homenajes no crean gasto. Entran quienes tienen al menos ' + MIN_PRESUPUESTO + ' proyectos de ley propios. ' +
        (cam === 'S' ? '<strong>El Senado no publica a qué comisión va cada proyecto, así que todavía no podemos armar este ranking para senadores.</strong>' : '')
      : tt ? 'Contamos los proyectos <strong>propios</strong> sobre ' + tt.icono + ' ' + u.esc(tt.nombre.toLowerCase()) + ', de cualquier tipo. ' + avisoTema()
        : crit === 'presencia' ? 'Presencia: de cada 100 votaciones, en cuántas estuvo y votó.'
        : crit === 'todos' ? 'Acá suman también los proyectos de otros que solo acompañó con su firma.'
        : 'Contamos solo los proyectos <strong>propios</strong>, los que presentó como autor principal, no los que acompañó.' + (crit === 'ley' ? ' Y solo proyectos de ley, no declaraciones ni pedidos de informe.' : '')) + '</p>' +
      (cam === 'D' && (tema || crit !== 'presencia') ? notaDiputados() : '') +
      u.buscadorHTML() +
      '<ol class="lista-normas">' + filas + '</ol>' +
      (ls.length > 30 ? '<button class="boton secundario" data-sin-busqueda id="mas-ranking">Ver los ' + (ls.length - 30) + ' que siguen</button>' : '') +
      pieFuente() + '</main>', 'Ranking');
    u.activarBuscador();
    var mas = document.getElementById('mas-ranking');
    if (mas) mas.addEventListener('click', function () {
      app().querySelectorAll('[data-extra]').forEach(function (x) { x.removeAttribute('data-extra'); x.hidden = false; });
      mas.remove();
    });
  }

  // Botones "¿Quién trabaja en lo que te importa?": un ranking por cada tema de la vida diaria.
  function rankingTemas(cam, actual, base) {
    var u = L(), suma = {};
    indice.legisladores.forEach(function (l) {
      if (l.c !== cam) return;
      Object.keys(l.pt || {}).forEach(function (k) { suma[k] = (suma[k] || 0) + l.pt[k]; });
    });
    var claves = Object.keys(temas()).filter(function (k) { return suma[k] && k !== 'otros'; });
    if (!claves.length) return '';
    return '<details class="filtro-cot"' + (actual ? ' open' : '') + '><summary class="resumen-lista">¿Quién trabaja en lo que te importa? Elegí un tema</summary><div class="chips cot">' +
      claves.map(function (k) {
        var t = temas()[k];
        return '<a class="chip-boton" href="' + base + '/' + u.esc(k) + '" aria-pressed="' + (k === actual) + '"><span aria-hidden="true">' + t.icono + '</span> ' + u.esc(t.nombre) + '</a>';
      }).join('') + '</div></details>';
  }

  // ---------- pantalla: votaciones ----------
  function pantallaVotaciones(cam, todas) {
    var u = L();
    var vs = indice.votaciones.filter(function (v) { return v.c === cam && (todas || v.gen); });
    var base = '#/congreso/votaciones/' + cam.toLowerCase();
    var filas = vs.map(function (v, i) {
      return '<li data-buscable' + (i >= 20 ? ' data-extra hidden' : '') + '><a class="norma-link" href="#/congreso/v/' + u.esc(v.id) + '">' +
        '<div class="chips">' + chipResultado(v.res) + '<span class="chip">' + u.fecha(v.fecha) + '</span></div>' +
        '<span class="t">' + u.esc(u.corto(tituloVotacion(v), 150)) + '</span>' + barraVotos(v.n) +
        '<span class="meta">' + cuentaVotos(v.n) + '</span></a></li>';
    }).join('');
    u.pintar(u.barra({ volver: '#/congreso/' + cam.toLowerCase(), volverTexto: 'Mapa' }) +
      '<main><h1>Cómo votó cada uno</h1>' +
      selector([{ v: 'S', t: 'Senado', href: '#/congreso/votaciones/s' + (todas ? '/todas' : '') }, { v: 'D', t: 'Diputados', href: '#/congreso/votaciones/d' + (todas ? '/todas' : '') }], cam) +
      '<p class="chico">' + (todas ? 'Todas las votaciones nominales, también las de cada artículo y las mociones.' : 'La votación <strong>en general</strong> de cada ley o proyecto: la que decide si se aprueba.') +
      ' Tocá una para ver cómo votó cada legislador, provincia por provincia.</p>' +
      u.buscadorHTML() +
      (vs.length ? '<ul class="lista-normas">' + filas + '</ul>' +
        (vs.length > 20 ? '<button class="boton secundario" data-sin-busqueda id="mas-votaciones">Ver ' + (vs.length - 20) + ' más</button>' : '')
        : '<div class="tarjeta alerta"><p>Todavía no tenemos votaciones de ' + CAMARA[cam] + '.</p></div>') +
      '<a class="boton texto" href="' + base + (todas ? '' : '/todas') + '">' + (todas ? 'Ver solo las votaciones en general' : 'Ver todas, también artículos y mociones') + '</a>' +
      '<p class="chico muted">Fuente: ' + fuenteCamara(cam, 'votaciones') + '.</p>' +
      '</main>', 'Votaciones');
    u.activarBuscador();
    var mas = document.getElementById('mas-votaciones');
    if (mas) mas.addEventListener('click', function () {
      app().querySelectorAll('[data-extra]').forEach(function (x) { x.removeAttribute('data-extra'); x.hidden = false; });
      mas.remove();
    });
  }
  function chipResultado(r) {
    var t = String(r || '').toUpperCase();
    if (t.indexOf('AFIRM') === 0) return '<span class="chip ok">Se aprobó</span>';
    if (t.indexOf('NEGAT') === 0) return '<span class="chip v-n">Se rechazó</span>';
    return '<span class="chip">' + L().esc(t.charAt(0) + t.slice(1).toLowerCase()) + '</span>';
  }

  // ---------- pantalla: una votación ----------
  function pantallaVotacion(id, provSel) {
    var u = L(), v = porId[id];
    if (!v || !v.n) return u.noEncontrada();
    var volver = '#/congreso/votaciones/' + v.c.toLowerCase() + (v.gen ? '' : '/todas');
    cargando(volver);
    detalle('v', id).then(function (d) {
      var porProv = {};
      d.votos.forEach(function (x) { (porProv[x[2]] = porProv[x[2]] || []).push(x); });
      var tiles = {};
      Object.keys(porProv).forEach(function (c) {
        var vs = porProv[c], a = 0, n = 0, otros = 0;
        vs.forEach(function (x) { if (x[4] === 'A') a++; else if (x[4] === 'N') n++; else otros++; });
        var fondo = a > n ? 'var(--verde-t)' : n > a ? 'var(--rojo-t)' : a ? 'var(--ocre-t)' : 'var(--gris)';
        var puntos = v.c === 'S'
          ? '<span class="puntos-voto">' + vs.map(function (x) { return '<i class="' + (VOTO[x[4]] || VOTO['?']).cls + '"></i>'; }).join('') + '</span>'
          : '<span class="sub">' + (a ? '<span class="v-a-t">' + a + '✓</span>' : '') + (a && n ? ' ' : '') + (n ? '<span class="v-n-t">' + n + '✗</span>' : '') + (!a && !n ? '–' : '') + '</span>';
        tiles[c] = { fondo: fondo, sub: puntos, etiqueta: a + ' a favor, ' + n + ' en contra, ' + otros + ' otros' };
      });
      function grupo(x) {
        var l = x[0] && porId[x[0]];
        var nom = l ? nombre(l) : u.legible(x[1]);
        var cont = '<span class="t">' + u.esc(nom) + '</span><span class="meta">' + u.esc(provincia(x[2])) + ' · ' + u.esc(x[3]) + '</span>';
        return '<li data-buscable>' + (l ? '<a class="fila-nombre" href="#/congreso/l/' + u.esc(l.id) + '">' + foto(l, 36) + '<span class="textos">' + cont + '</span></a>'
          : '<span class="fila-nombre"><span class="textos">' + cont + '</span></span>') + '</li>';
      }
      var orden = ['A', 'N', 'B', 'X', 'S', 'P', '?'];
      var lista = d.votos.filter(function (x) { return !provSel || x[2] === provSel; });
      var grupos = orden.map(function (k) {
        var xs = lista.filter(function (x) { return x[4] === k; });
        if (!xs.length) return '';
        return '<details class="grupo-voto"' + (provSel || v.c === 'S' || xs.length <= 12 ? ' open' : '') + ' data-grupo><summary>' + chipVoto(k) + ' <b>' + xs.length + '</b></summary>' +
          '<ul class="lista-votos">' + xs.sort(function (a, b) { return a[1] < b[1] ? -1 : 1; }).map(grupo).join('') + '</ul></details>';
      }).join('');
      var exps = (v.exp || []).map(function (e) { return '<a href="' + u.esc(e.url) + '" target="_blank" rel="noopener">' + u.esc(e.texto) + ' ↗</a>'; }).join(' · ');
      u.pintar(u.barra({ volver: volver, volverTexto: 'Votaciones' }) +
        '<main>' +
        '<div class="chips">' + chipResultado(v.res) + '<span class="chip">' + CAMARA[v.c] + '</span><span class="chip">' + u.fecha(v.fecha) + '</span></div>' +
        '<h1 class="h1-votacion">' + u.esc(tituloVotacion(v)) + '</h1>' +
        (v.tipo ? '<p class="chico">Votación ' + u.esc(v.tipo.toLowerCase()) + '</p>' : '') +
        '<div class="tarjeta">' + barraVotos(v.n) + '<p>' + cuentaVotos(v.n) + '</p></div>' +
        '<h2 class="titulo-seccion">Cómo votó cada provincia</h2>' +
        mapa(tiles, function (c) { return '#/congreso/v/' + id + '/' + c; }, provSel) +
        '<div class="leyenda"><span style="--c:var(--verde-t)">Mayoría a favor</span><span style="--c:var(--rojo-t)">Mayoría en contra</span><span style="--c:var(--ocre-t)">Empatados</span><span style="--c:var(--gris)">Sin votos</span></div>' +
        '<h2 class="titulo-seccion" id="quienes">' + (provSel ? 'Cómo votaron los de ' + u.esc(provincia(provSel)) : 'Cómo votó cada legislador') + '</h2>' +
        (provSel ? '<a class="boton texto" href="#/congreso/v/' + u.esc(id) + '">Ver todas las provincias</a>' : u.buscadorHTML()) +
        grupos +
        '<div class="tarjeta nota"><p class="chico">Fuente oficial: <a href="' + u.esc(v.url) + '" target="_blank" rel="noopener">acta de la votación en el sitio ' + (v.c === 'S' ? 'del Senado' : 'de Diputados') + ' ↗</a>' +
          (exps ? '<br>Expedientes: ' + exps : '') + '</p></div>' +
        '</main>', 'Votación');
      if (provSel) { var q = document.getElementById('quienes'); if (q) q.scrollIntoView({ block: 'start' }); }
      else u.activarBuscador();
    }).catch(function () { error(volver); });
  }

  // ---------- rutas ----------
  window.LupaCongreso = function (p) {
    var u = L();
    var volver = p[0] === 'p' ? '#/congreso' : '#/menu';
    if (!indice) cargando(volver);
    cargar().then(function () {
      if (!p[0] || p[0] === 's' || p[0] === 'd') {
        var cam = (p[0] || 's').toUpperCase();
        return inicio(cam, p[1] === 'presencia' ? 'presencia' : 'proyectos');
      }
      if (p[0] === 'p' && p[1]) return pantallaProvincia(p[1]);
      if (p[0] === 'l' && p[1]) return pantallaLegislador(decodeURIComponent(p[1]));
      if (p[0] === 'ranking') return pantallaRanking((p[1] || 's').toUpperCase() === 'D' ? 'D' : 'S', CRITERIOS[p[2]] ? p[2] : 'ley', p[3] || '');
      if (p[0] === 'votaciones') return pantallaVotaciones((p[1] || 's').toUpperCase() === 'D' ? 'D' : 'S', p[2] === 'todas');
      if (p[0] === 'v' && p[1]) return pantallaVotacion(p[1], p[2] || '');
      u.noEncontrada();
    }).catch(function () { error(volver); });
  };
})();
