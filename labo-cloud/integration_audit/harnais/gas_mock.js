// Bouchons Google Apps Script (en mémoire) : classeur, caches, propriétés, UrlFetchApp (routeur), horloge figée.
'use strict';
const zlib = require('zlib'), crypto = require('crypto');

function makeClock(startMs) {
  let now = startMs;
  const RealDate = Date;
  class FakeDate extends RealDate {
    constructor(...a) { if (a.length === 0) { super(now); } else super(...a); }
    static now() { return now; }
  }
  FakeDate.UTC = RealDate.UTC; FakeDate.parse = RealDate.parse;
  return { Date: FakeDate, tick: ms => { now += ms; }, get now() { return now; } };
}

function colNum(s) { let n = 0; for (const ch of s) n = n * 26 + ch.charCodeAt(0) - 64; return n; }
function parseA1(a1) {
  const m = a1.match(/^([A-Z]+)(\d+)?(?::([A-Z]+)(\d+)?)?$/); if (!m) throw new Error('A1 ' + a1);
  const c1 = colNum(m[1]), r1 = m[2] ? +m[2] : 1, c2 = m[3] ? colNum(m[3]) : c1, r2 = m[4] ? +m[4] : (m[3] ? 1000 : r1);
  return [r1, c1, r2 - r1 + 1, c2 - c1 + 1];
}
const noopProxy = (target, stats) => new Proxy(target, {
  get(t, k) { if (k in t) return t[k]; if (typeof k === 'symbol') return undefined; return (...a) => { stats.noop = (stats.noop || 0) + 1; return noopProxy({}, stats); }; }
});

function makeSpreadsheet(stats, clock) {
  let nextId = 100;
  const sheets = [];
  function sheet(name) {
    const data = [];   // lignes de tableaux
    const notes = {};
    const sh = {
      _data: data, _name: name, _id: nextId++, _hidden: false,
      getName: () => sh._name, setName: n => { sh._name = n; return sh; }, getSheetId: () => sh._id,
      getLastRow: () => { for (let r = data.length; r > 0; r--) if ((data[r - 1] || []).some(v => v !== '' && v != null)) return r; return 0; },
      getLastColumn: () => { let m = 0; data.forEach(r => { for (let c = (r || []).length; c > 0; c--) if (r[c - 1] !== '' && r[c - 1] != null) { m = Math.max(m, c); break; } }); return m; },
      getMaxRows: () => Math.max(1000, data.length), getMaxColumns: () => 26,
      clearContents: () => { stats.write++; data.length = 0; return sh; }, clear: () => { stats.write++; data.length = 0; return sh; },
      hideSheet: () => { sh._hidden = true; return sh; }, isSheetHidden: () => sh._hidden,
      getDataRange: () => sh.getRange(1, 1, Math.max(1, sh.getLastRow()), Math.max(1, sh.getLastColumn())),
      appendRow: row => { stats.write++; data[sh.getLastRow()] = row.slice(); return sh; },
      getFrozenRows: () => 0, getConditionalFormatRules: () => [],
      getRange: (a, b, c, d) => {
        let r1, c1, nr, nc;
        if (typeof a === 'string') [r1, c1, nr, nc] = parseA1(a); else { r1 = a; c1 = b; nr = c || 1; nc = d || 1; }
        const get = (fmt) => { stats.read++; const out = []; for (let i = 0; i < nr; i++) { const row = data[r1 - 1 + i] || []; const o = []; for (let j = 0; j < nc; j++) { const v = row[c1 - 1 + j]; o.push(v === undefined || v === null ? '' : (fmt ? String(v) : v)); } out.push(o); } return out; };
        const set = vals => { stats.write++; if (vals.length !== nr || vals.some(r => r.length !== nc)) throw new Error(`dimensions ${vals.length}x${vals[0] && vals[0].length} ≠ ${nr}x${nc} (${sh._name})`);
          vals.forEach((row, i) => { const R = data[r1 - 1 + i] || (data[r1 - 1 + i] = []); row.forEach((v, j) => { R[c1 - 1 + j] = v instanceof Date ? v : v; }); }); };
        const rg = {
          getValues: () => get(false), getDisplayValues: () => get(true),
          getValue: () => get(false)[0][0], getDisplayValue: () => get(true)[0][0],
          setValues: v => { set(v); return rg; }, setValue: v => { const a = []; for (let i = 0; i < nr; i++) { const r = []; for (let j = 0; j < nc; j++) r.push(v); a.push(r); } set(a); return rg; },
          clearContent: () => { stats.write++; for (let i = 0; i < nr; i++) { const R = data[r1 - 1 + i]; if (R) for (let j = 0; j < nc; j++) R[c1 - 1 + j] = ''; } return rg; },
          setNote: n => { notes[r1 + ',' + c1] = n; return rg; }, getNote: () => notes[r1 + ',' + c1] || '',
          getRow: () => r1, getColumn: () => c1, getNumRows: () => nr, getNumColumns: () => nc, getSheet: () => sh,
          getA1Notation: () => (typeof a === 'string' ? a : `R${r1}C${c1}`)
        };
        const self = new Proxy(rg, { get(t, k) { if (k in t) return t[k]; if (typeof k === 'symbol') return undefined; return () => { stats.noop = (stats.noop || 0) + 1; return self; }; } });   // mise en forme : chaînable
        return self;
      }
    };
    return noopProxy(sh, stats);
  }
  const ss = {
    _sheets: sheets,
    getSheets: () => sheets.slice(),
    getSheetByName: n => sheets.find(s => s.getName() === n) || null,
    insertSheet: (n, idx) => { const s = sheet(n); if (typeof idx === 'number') sheets.splice(idx, 0, s); else sheets.push(s); return s; },
    getId: () => 'SS_TEST', getUrl: () => 'https://docs.google.com/spreadsheets/d/SS_TEST', getName: () => 'Fantasy',
    getSpreadsheetLocale: () => 'fr_CA', getSpreadsheetTimeZone: () => 'America/Toronto',
    toast: () => {}, deleteSheet: s => { const i = sheets.indexOf(s); if (i >= 0) sheets.splice(i, 1); }
  };
  return noopProxy(ss, stats);
}

function makeCache(clock, stats) {
  const m = new Map();
  const live = k => { const e = m.get(k); if (!e) return null; if (e.exp <= clock.now) { m.delete(k); return null; } return e.v; };
  return {
    _map: m,
    get: k => { stats.cacheGet++; return live(k); },
    getAll: ks => { const o = {}; ks.forEach(k => { const v = live(k); if (v != null) o[k] = v; }); return o; },
    put: (k, v, ttl) => { v = String(v); if (v.length > 100000) throw new Error('Argument too large: value'); m.set(k, { v, exp: clock.now + (ttl || 600) * 1000 }); },
    putAll: (o, ttl) => { Object.keys(o).forEach(k => m.set(k, { v: String(o[k]), exp: clock.now + (ttl || 600) * 1000 })); },
    remove: k => m.delete(k), removeAll: ks => ks.forEach(k => m.delete(k))
  };
}
function makeProps(store) {
  return {
    getProperty: k => (k in store ? store[k] : null), setProperty: (k, v) => { store[k] = String(v); return this; },
    setProperties: o => { Object.keys(o).forEach(k => { store[k] = String(o[k]); }); }, getProperties: () => Object.assign({}, store),
    deleteProperty: k => { delete store[k]; }, getKeys: () => Object.keys(store)
  };
}

const TZ = { 'America/Toronto': 'America/Toronto', 'UTC': 'UTC', 'GMT': 'UTC', 'Etc/GMT': 'UTC' };
function formatDate(d, tz, fmt) {
  d = new Date(+d); tz = TZ[tz] || tz;
  const parts = {}; new Intl.DateTimeFormat('en-CA', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23', weekday: 'short' })
    .formatToParts(d).forEach(p => { parts[p.type] = p.value; });
  const local = Date.UTC(+parts.year, +parts.month - 1, +parts.day, +parts.hour, +parts.minute, +parts.second);
  const off = Math.round((local - Math.floor(+d / 1000) * 1000) / 60000), sg = off >= 0 ? '+' : '-', ao = Math.abs(off);
  const wd = { Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6, Sun: 7 }[parts.weekday];
  let out = '', i = 0;
  while (i < fmt.length) {
    if (fmt[i] === "'") { const j = fmt.indexOf("'", i + 1); out += fmt.slice(i + 1, j); i = j + 1; continue; }
    const tok = fmt.slice(i).match(/^(yyyy|MM|dd|HH|H|mm|ss|XXX|EEE|u)/);
    if (!tok) { out += fmt[i++]; continue; }
    const t = tok[1]; i += t.length;
    out += t === 'yyyy' ? parts.year : t === 'MM' ? parts.month : t === 'dd' ? parts.day : t === 'HH' ? parts.hour : t === 'H' ? String(+parts.hour)
      : t === 'mm' ? parts.minute : t === 'ss' ? parts.second : t === 'XXX' ? (off === 0 ? 'Z' : `${sg}${String(Math.floor(ao / 60)).padStart(2, '0')}:${String(ao % 60).padStart(2, '0')}`)
      : t === 'EEE' ? parts.weekday : String(wd);
  }
  return out;
}
function parseCsv(t) {
  const rows = []; let row = [], cur = '', q = false;
  for (let i = 0; i < t.length; i++) { const ch = t[i];
    if (q) { if (ch === '"') { if (t[i + 1] === '"') { cur += '"'; i++; } else q = false; } else cur += ch; }
    else if (ch === '"') q = true; else if (ch === ',') { row.push(cur); cur = ''; } else if (ch === '\n') { row.push(cur); rows.push(row); row = []; cur = ''; } else if (ch !== '\r') cur += ch; }
  if (cur !== '' || row.length) { row.push(cur); rows.push(row); }
  return rows;
}
function blob(bytes, type) {
  const b = Buffer.isBuffer(bytes) ? bytes : Buffer.from(String(bytes), 'utf8');
  return { getBytes: () => b, getDataAsString: () => b.toString('utf8'), getContentType: () => type, setName: () => blob(b, type) };
}

function makeGas({ clock, router, state }) {
  const stats = state.stats || (state.stats = {});
  Object.assign(stats, { read: 0, write: 0, fetch: 0, fetchBatches: 0, cacheGet: 0, noop: 0, urls: [] });
  const ss = state.ss || (state.ss = makeSpreadsheet(stats, clock));
  const cache = state.cache || (state.cache = makeCache(clock, stats));
  const P = state.props || (state.props = { doc: {}, script: {}, user: {} });
  const resp = (code, body, headers) => ({ getResponseCode: () => code, getContentText: () => (typeof body === 'string' ? body : JSON.stringify(body)),
    getBlob: () => blob(typeof body === 'string' ? body : JSON.stringify(body)), getHeaders: () => headers || {}, getAllHeaders: () => headers || {} });
  const one = (req, opts) => {
    const url = typeof req === 'string' ? req : req.url, o = typeof req === 'string' ? (opts || {}) : req;
    stats.fetch++; stats.urls.push(url);
    const r = router(url, o);
    const out = r ? resp(r[0], r[1], r[2]) : resp(404, 'not found');
    if (out.getResponseCode() >= 400 && !o.muteHttpExceptions) throw new Error(`Request failed for ${url} returned code ${out.getResponseCode()}`);
    return out;
  };
  const gas = {
    SpreadsheetApp: { getActiveSpreadsheet: () => ss, getActive: () => ss, openById: () => ss, flush: () => {}, getUi: () => noopProxy({}, stats),
      newConditionalFormatRule: () => noopProxy({}, stats), newDataValidation: () => noopProxy({}, stats), BooleanCriteria: {}, WrapStrategy: {} },
    CacheService: { getScriptCache: () => cache, getDocumentCache: () => cache, getUserCache: () => cache },
    PropertiesService: { getDocumentProperties: () => makeProps(P.doc), getScriptProperties: () => makeProps(P.script), getUserProperties: () => makeProps(P.user) },
    UrlFetchApp: { fetch: (u, o) => one(u, o), fetchAll: list => { stats.fetchBatches++; return list.map(x => one(x)); } },
    LockService: { getScriptLock: () => ({ tryLock: () => true, waitLock: () => {}, releaseLock: () => {}, hasLock: () => true }),
                   getDocumentLock: () => ({ tryLock: () => true, waitLock: () => {}, releaseLock: () => {}, hasLock: () => true }),
                   getUserLock: () => ({ tryLock: () => true, waitLock: () => {}, releaseLock: () => {}, hasLock: () => true }) },
    ScriptApp: { WeekDay: { MONDAY: 'MONDAY', TUESDAY: 'TUESDAY', SUNDAY: 'SUNDAY' }, getProjectTriggers: () => (state.triggers || []).slice(),
      newTrigger: h => { const spec = {}; const b = new Proxy({}, { get: (o, k) => k === 'create' ? () => { const tr = { getHandlerFunction: () => h, spec }; (state.triggers = state.triggers || []).push(tr); return tr; } : (...a) => { spec[k] = a.length <= 1 ? a[0] : a; return b; } }); return b; },
      deleteTrigger: t => { state.triggers = (state.triggers || []).filter(x => x !== t); }, getService: () => ({ getUrl: () => '' }), getScriptId: () => 'SCRIPT' },
    Utilities: { formatDate, parseCsv, sleep: ms => clock.tick(ms), getUuid: (() => { let n = 0; return () => 'uuid-' + (++n); })(),
      newBlob: (d, t) => blob(d, t), gzip: b => blob(zlib.gzipSync(b.getBytes()), 'application/x-gzip'), ungzip: b => blob(zlib.gunzipSync(b.getBytes())),
      base64Encode: b => Buffer.from(Array.isArray(b) ? Buffer.from(b) : b).toString('base64'), base64Decode: s => Buffer.from(s, 'base64'),
      computeDigest: (alg, s) => Array.from(crypto.createHash('md5').update(String(s)).digest()).map(x => (x > 127 ? x - 256 : x)),
      DigestAlgorithm: { MD5: 'md5', SHA_256: 'sha256' }, Charset: { UTF_8: 'utf8' } },
    Session: { getScriptTimeZone: () => 'America/Toronto', getActiveUser: () => ({ getEmail: () => '' }), getEffectiveUser: () => ({ getEmail: () => '' }) },
    HtmlService: noopProxy({}, stats), ContentService: noopProxy({ MimeType: { JSON: 'json' } }, stats),
    Logger: { log: () => {} }, console: { log: () => {}, warn: () => {}, error: () => {} },
    Date: clock.Date, Math, JSON
  };
  return { gas, stats };
}
module.exports = { makeGas, makeClock, makeSpreadsheet, makeCache, formatDate };
