/**
 * Encuestas Libres · servidor del piloto en Google Apps Script.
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
  return json_({ ok: true, servicio: 'encuestas-libres-piloto' });
}

function doPost(e) {
  var datos;
  try {
    datos = JSON.parse(e.postData.contents);
  } catch (err) {
    return json_({ ok: false, error: 'JSON inválido' });
  }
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
