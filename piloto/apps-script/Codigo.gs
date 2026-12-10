/**
 * Lupa Ciudadana · servidor del piloto en Google Apps Script.
 *
 * Guarda las respuestas de la app en la hoja "respuestas" de la planilla a la
 * que está pegado este script, y devuelve los resultados agregados.
 * Instrucciones de instalación: docs/PILOTO.md, paso "Conectar la planilla".
 *
 * Qué se guarda por respuesta: fecha, norma, número al azar del celular,
 * opinión, aciertos, cantidad de preguntas y grupo. Nada más: Apps Script no
 * informa la dirección IP y la app no manda datos personales.
 *
 * Una misma combinación norma + celular cuenta una sola vez: si la persona
 * cambia de opinión, se reemplaza su fila.
 */

var HOJA = 'respuestas';
var COLUMNAS = ['recibido', 'actualizado', 'norma', 'participante', 'opinion', 'aciertos', 'preguntas', 'banda', 'version'];
var OPINIONES = ['a_favor', 'en_contra', 'sin_posicion'];
var BANDAS = ['alta', 'media', 'baja', 'sin_cuestionario'];

function doGet(e) {
  var accion = (e && e.parameter && e.parameter.accion) || '';
  if (accion === 'resultados') return json_(resultados_());
  if (accion === 'agenda') return json_(agenda_());
  return json_({ ok: true, servicio: 'encuestas-libres-piloto' });
}

function doPost(e) {
  var datos;
  try {
    datos = JSON.parse(e.postData.contents);
  } catch (err) {
    return json_({ ok: false, error: 'JSON inválido' });
  }
  if (datos && datos.accion === 'apoyo') return json_(apoyo_(datos));
  var error = validar_(datos);
  if (error) return json_({ ok: false, error: error });

  var lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    var hoja = hoja_();
    var ahora = new Date();
    var aciertos = Number(datos.aciertos) || 0;
    var preguntas = Number(datos.preguntas) || 0;
    var fila = [ahora, ahora, datos.norma, datos.participante, datos.opinion, aciertos, preguntas,
                banda_(aciertos, preguntas), Number(datos.version) || 1];
    var existente = buscar_(hoja, datos.norma, datos.participante);
    if (existente) {
      fila[0] = hoja.getRange(existente, 1).getValue();   // se conserva la fecha original
      hoja.getRange(existente, 1, 1, COLUMNAS.length).setValues([fila]);
    } else {
      hoja.appendRow(fila);
    }
    CacheService.getScriptCache().remove('resultados');
  } finally {
    lock.releaseLock();
  }
  return json_({ ok: true });
}

function validar_(d) {
  if (!d || typeof d !== 'object') return 'Faltan datos';
  if (!/^[a-z0-9-]{1,60}$/.test(String(d.norma || ''))) return 'Norma inválida';
  if (!/^[0-9a-f-]{36}$/.test(String(d.participante || ''))) return 'Participante inválido';
  if (OPINIONES.indexOf(d.opinion) < 0) return 'Opinión inválida';
  var a = Number(d.aciertos), p = Number(d.preguntas);
  if (!(p >= 0 && p <= 10 && a >= 0 && a <= p && a % 1 === 0 && p % 1 === 0)) return 'Puntaje inválido';
  return '';
}

function banda_(aciertos, preguntas) {
  if (!preguntas) return 'sin_cuestionario';
  if (aciertos >= preguntas) return 'alta';
  if (aciertos / preguntas >= 0.5) return 'media';
  return 'baja';
}

function hoja_() {
  var libro = SpreadsheetApp.getActiveSpreadsheet();
  var hoja = libro.getSheetByName(HOJA);
  if (!hoja) {
    hoja = libro.insertSheet(HOJA);
    hoja.appendRow(COLUMNAS);
    hoja.setFrozenRows(1);
  }
  return hoja;
}

function buscar_(hoja, norma, participante) {
  var n = hoja.getLastRow() - 1;
  if (n < 1) return 0;
  var valores = hoja.getRange(2, 3, n, 2).getValues();   // columnas norma y participante
  for (var i = 0; i < valores.length; i++) {
    if (valores[i][0] === norma && valores[i][1] === participante) return i + 2;
  }
  return 0;
}

function resultados_() {
  var cache = CacheService.getScriptCache();
  var guardado = cache.get('resultados');
  if (guardado) return JSON.parse(guardado);

  var hoja = hoja_();
  var n = hoja.getLastRow() - 1;
  var filas = n > 0 ? hoja.getRange(2, 3, n, 6).getValues() : [];   // norma … banda
  var normas = {};
  filas.forEach(function (f) {
    var norma = f[0], opinion = f[2], banda = f[5];
    if (!norma || OPINIONES.indexOf(opinion) < 0) return;
    var a = normas[norma] || (normas[norma] = { total: 0, opiniones: vacio_(), por_banda: {} });
    a.total++;
    a.opiniones[opinion]++;
    if (BANDAS.indexOf(banda) >= 0) {
      var g = a.por_banda[banda] || (a.por_banda[banda] = { total: 0, a_favor: 0, en_contra: 0, sin_posicion: 0 });
      g.total++;
      g[opinion]++;
    }
  });
  var salida = { ok: true, actualizado: new Date().toISOString(), normas: normas };
  cache.put('resultados', JSON.stringify(salida), 60);
  return salida;
}

function vacio_() {
  return { a_favor: 0, en_contra: 0, sin_posicion: 0 };
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

// ---------- agenda ciudadana (provisorio: docs/DECISIONES-ABIERTAS.md, temas 2 y 3) ----------
// Una fila por celular y proyecto. Cada celular tiene como máximo PRIORIDADES
// proyectos por tema. Tipo "quiero" o "pago" (lo quiero y propongo pagarlo así).
var HOJA_APOYOS = 'apoyos';
var COLUMNAS_APOYOS = ['recibido', 'actualizado', 'participante', 'proyecto', 'tema', 'tipo', 'fuente', 'version'];
var PRIORIDADES = 3;
var FUENTES = ['impuesto', 'deuda', 'recorte', 'compensar'];

function hojaApoyos_() {
  var libro = SpreadsheetApp.getActiveSpreadsheet();
  var hoja = libro.getSheetByName(HOJA_APOYOS);
  if (!hoja) {
    hoja = libro.insertSheet(HOJA_APOYOS);
    hoja.appendRow(COLUMNAS_APOYOS);
    hoja.setFrozenRows(1);
  }
  return hoja;
}

function apoyo_(d) {
  if (!/^[0-9a-f-]{36}$/.test(String(d.participante || ''))) return { ok: false, error: 'Participante inválido' };
  if (!/^[a-z0-9.-]{3,40}$/.test(String(d.proyecto || ''))) return { ok: false, error: 'Proyecto inválido' };
  if (!/^[a-z_]{3,40}$/.test(String(d.tema || ''))) return { ok: false, error: 'Tema inválido' };
  if (['quiero', 'pago', 'quitar'].indexOf(d.tipo) < 0) return { ok: false, error: 'Tipo inválido' };
  if (d.tipo === 'pago' && FUENTES.indexOf(d.fuente) < 0) return { ok: false, error: 'Falta de dónde sale la plata' };
  var lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    var hoja = hojaApoyos_();
    var n = hoja.getLastRow() - 1;
    var filas = n > 0 ? hoja.getRange(2, 3, n, 3).getValues() : [];   // participante, proyecto, tema
    var existente = 0, enTema = 0;
    for (var i = 0; i < filas.length; i++) {
      if (filas[i][0] !== d.participante) continue;
      if (filas[i][1] === d.proyecto) existente = i + 2;
      else if (filas[i][2] === d.tema) enTema++;
    }
    if (d.tipo === 'quitar') {
      if (existente) hoja.deleteRow(existente);
    } else {
      if (!existente && enTema >= PRIORIDADES) return { ok: false, error: 'Ya tenés ' + PRIORIDADES + ' prioridades en este tema' };
      var ahora = new Date();
      var fila = [ahora, ahora, d.participante, d.proyecto, d.tema, d.tipo, d.tipo === 'pago' ? d.fuente : '', Number(d.version) || 1];
      if (existente) {
        fila[0] = hoja.getRange(existente, 1).getValue();
        hoja.getRange(existente, 1, 1, COLUMNAS_APOYOS.length).setValues([fila]);
      } else {
        hoja.appendRow(fila);
      }
    }
    CacheService.getScriptCache().remove('agenda');
  } finally {
    lock.releaseLock();
  }
  return { ok: true };
}

function agenda_() {
  var cache = CacheService.getScriptCache();
  var guardado = cache.get('agenda');
  if (guardado) return JSON.parse(guardado);
  var hoja = hojaApoyos_();
  var n = hoja.getLastRow() - 1;
  var filas = n > 0 ? hoja.getRange(2, 4, n, 4).getValues() : [];   // proyecto, tema, tipo, fuente
  var proyectos = {};
  filas.forEach(function (f) {
    var c = proyectos[f[0]] || (proyectos[f[0]] = { quiero: 0, pago: 0, fuentes: {} });
    if (f[2] === 'pago') { c.pago++; c.fuentes[f[3]] = (c.fuentes[f[3]] || 0) + 1; }
    else if (f[2] === 'quiero') c.quiero++;
  });
  var salida = { ok: true, actualizado: new Date().toISOString(), proyectos: proyectos };
  cache.put('agenda', JSON.stringify(salida), 60);
  return salida;
}
