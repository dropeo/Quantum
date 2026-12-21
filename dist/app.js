const KEY = 'quantum_orders_v2';
// PT/EN: cada visita abre em inglês; a escolha de PT só dura enquanto o separador estiver aberto.
const LANG_KEY = 'quantum.lang';
let lang = sessionStorage.getItem(LANG_KEY) === 'pt' ? 'pt' : 'en';
const tr = (pt, en) => (lang === 'pt' ? pt : en);
const loc = () => (lang === 'pt' ? 'pt-BR' : 'en-GB');
const num0 = (v) => v.toLocaleString(loc());
// Dados guardados em português (categorias, segmentos, origem); traduzidos só na hora de mostrar.
const DATA_EN = { 'Eletrônica': 'Electronics', 'Moda': 'Fashion', 'Casa': 'Home', 'Desporto': 'Sports', 'Livros': 'Books', 'Ocasional': 'Occasional', 'Sem segmento': 'No segment', 'dados de exemplo gerados': 'generated sample data', 'entrada manual': 'manual entry' };
const td = (s) => (lang === 'pt' || s == null ? s : DATA_EN[s] ?? String(s).replace(/^dados de exemplo gerados/, 'generated sample data').replace(/^entrada manual/, 'manual entry').replace(/^importado de /, 'imported from '));
const CATS = { 'Eletrônica': [180, .22], 'Moda': [60, .55], 'Casa': [90, .40], 'Desporto': [75, .35], 'Livros': [25, .30] };
const SEASON = [.8, .85, .95, 1, 1, .95, .9, .85, 1, 1.05, 1.35, 1.5];
const MONTHS = { pt: ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'], en: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'] };
const $ = (id) => document.getElementById(id);
const eur = (v) => v.toLocaleString(loc(), { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 });
const pct = (v) => v == null ? '—' : (v * 100).toFixed(1) + '%';
const iso = (d) => d.toISOString().slice(0, 10);
const addDays = (s, n) => { const d = new Date(s + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return iso(d); };
const sum = (list, k) => list.reduce((a, o) => a + o[k], 0);
const monthLabel = (ym) => MONTHS[lang][+ym.slice(5) - 1] + ' ' + ym.slice(2, 4);
const nextMonth = (ym) => { const [y, m] = ym.split('-').map(Number); return m === 12 ? `${y + 1}-01` : `${y}-${String(m + 1).padStart(2, '0')}`; };
const PLOT = { responsive: true, displayModeBar: false };
// Chart palette mirrors the CSS tokens in index.html
const C = { navy: '#14284b', gold: '#a8844b', sage: '#5f7f6e', slate: '#8a94a6', pos: '#2f7d5b', neg: '#b4453a', grid: '#ebe6dc', ink: '#1b2433' };
const AXIS = { gridcolor: C.grid, zerolinecolor: C.grid, linecolor: C.grid, tickfont: { color: '#6b7280' } };
// fresh axis objects per chart: Plotly writes the detected axis type back into the layout it is given
const layout = () => ({
  margin: { l: 60, r: 20, t: 10, b: 40 }, hovermode: 'x unified', paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)',
  font: { family: 'Inter, -apple-system, "Segoe UI", Roboto, sans-serif', size: 12, color: C.ink },
  hoverlabel: { bgcolor: '#fff', bordercolor: C.grid, font: { color: C.ink } },
  xaxis: { ...AXIS, showgrid: false }, yaxis: { ...AXIS }, legend: { orientation: 'h', y: -0.15 },
});

let state = null;
try { state = JSON.parse(localStorage.getItem(KEY)); } catch { /* corrupted storage: start fresh */ }

function save(orders, quality, source) {
  state = { orders, quality, source, updated: Date.now() };
  localStorage.setItem(KEY, JSON.stringify(state));
  render();
}

function msg(text, error) { $('msg').textContent = text; $('msg').className = error ? 'err' : 'ok'; }

// 12 months of synthetic orders with growth, seasonality (Black Friday / Christmas),
// a growing customer base and two injected anomalies (campaign spike, outage).
function generate() {
  const r = Math.random, today = iso(new Date());
  const customers = Array.from({ length: 1200 }, (_, i) => ({ id: 'C' + String(i + 1).padStart(4, '0'), seg: r() < .2 ? 'Premium' : r() < .65 ? 'Standard' : 'Ocasional' }));
  const spike = addDays(today, -10 - Math.floor(r() * 30)), outage = addDays(today, -45 - Math.floor(r() * 40));
  const orders = [];
  for (let d = -364; d <= 0; d++) {
    const day = addDays(today, d), progress = (d + 364) / 364;
    let n = Math.round((6 + r() * 4) * SEASON[+day.slice(5, 7) - 1] * (1 + progress * .18) * (day === spike ? 3.2 : day === outage ? .15 : 1));
    const pool = Math.max(150, Math.floor(customers.length * progress));
    while (n-- > 0) {
      const c = customers[Math.floor(r() * pool)], cat = Object.keys(CATS)[Math.floor(r() * 5)], [avg, margin] = CATS[cat];
      const amount = Math.round(avg * (.5 + r()) * (c.seg === 'Premium' ? 1.6 : c.seg === 'Ocasional' ? .8 : 1) * 100) / 100;
      orders.push({ date: day, customer: c.id, segment: c.seg, category: cat, amount, cost: Math.round(amount * (1 - margin * (.85 + r() * .3)) * 100) / 100 });
    }
  }
  save(orders, { rows: orders.length, valid: orders.length, missing: 0, invalid: 0, duplicates: 0, threats: 0 }, 'dados de exemplo gerados');
  msg(tr(`${num0(orders.length)} pedidos gerados (12 meses).`, `${num0(orders.length)} orders generated (12 months).`));
}

// ---- secure import: file checks → per-cell threat scan → human review → approve ----
const LIMITS = { bytes: 5 * 1024 * 1024, rows: 50000, field: 120 };
const THREATS = [
  [() => tr('Injeção de fórmula', 'Formula injection'), /^[=+\-@\t\r]/],                                    // CSV injection into Excel/Sheets
  [() => tr('Injeção de SQL', 'SQL injection'), /(\bunion\b[\s\S]*\bselect\b|\b(drop|truncate|alter)\s+table\b|\b(insert\s+into|delete\s+from|update\s+\w+\s+set)\b|'\s*or\s+'?\d|--|\/\*|;\s*\w)/i],
  [() => 'Script / HTML', /<\s*\/?\s*[a-z!]|javascript:|on\w+\s*=/i],
  [() => tr('Caracteres de controle', 'Control characters'), /[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/],
];
let pending = null;

async function importCSV(file) {
  if (!file) return;
  const fail = (t) => { pending = null; $('review').innerHTML = ''; msg(t, true); };
  if (!/\.csv$/i.test(file.name)) return fail(tr('Só são aceitos arquivos .csv.', 'Only .csv files are accepted.'));
  if (file.type && !/^(text\/(csv|plain)|application\/vnd\.ms-excel)$/.test(file.type)) return fail(tr(`Tipo de arquivo recusado (${file.type}).`, `File type refused (${file.type}).`));
  if (file.size > LIMITS.bytes) return fail(tr('Arquivo acima de 5 MB.', 'File is over 5 MB.'));
  const bytes = new Uint8Array(await file.arrayBuffer());
  if (bytes.slice(0, 4096).some((b) => b === 0)) return fail(tr('O arquivo parece binário (não é texto CSV).', 'The file looks binary (not CSV text).'));
  let txt;
  try { txt = new TextDecoder('utf-8', { fatal: true }).decode(bytes); } catch { return fail(tr('O arquivo não está em UTF-8 válido.', 'The file is not valid UTF-8.')); }
  const lines = txt.replace(/^﻿/, '').split(/\r?\n/).filter((l) => l.trim());
  if (lines.length < 2) return fail(tr('O arquivo está vazio.', 'The file is empty.'));
  if (lines.length - 1 > LIMITS.rows) return fail(tr(`Máximo de ${num0(LIMITS.rows)} linhas.`, `Maximum of ${num0(LIMITS.rows)} rows.`));
  const sep = lines[0].includes(';') ? ';' : ',';
  const head = lines[0].split(sep).map((h) => h.trim().toLowerCase());
  const need = ['date', 'customer', 'category', 'amount'];
  const missing = need.filter((h) => !head.includes(h));
  if (missing.length) return fail(tr(`Faltam colunas: ${missing.join(', ')}`, `Missing columns: ${missing.join(', ')}`));
  const num = (v) => v ? parseFloat(v.replace(',', '.')) : NaN;
  const q = { rows: lines.length - 1, valid: 0, missing: 0, invalid: 0, duplicates: 0, threats: 0 }, seen = new Set(), orders = [], blocked = [];
  lines.slice(1).forEach((line, n) => {
    const v = splitCSV(line, sep), o = {};
    head.forEach((h, i) => { o[h] = v[i] ?? ''; });
    const hit = ['customer', 'category', 'segment'].map((k) => [k, o[k] || '']).flatMap(([k, val]) =>
      val.length > LIMITS.field ? [[k, tr('Campo muito longo', 'Field too long'), val]] : THREATS.filter(([, re]) => re.test(val)).map(([name]) => [k, name(), val]));
    if (hit.length) { q.threats++; if (blocked.length < 20) blocked.push({ line: n + 2, ...hit[0] && { col: hit[0][0], kind: hit[0][1], val: hit[0][2] } }); return; }
    if (need.some((h) => !o[h])) { q.missing++; return; }
    const amount = num(o.amount), cost = num(o.cost);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(o.date) || isNaN(Date.parse(o.date)) || !(amount > 0) || amount > 1e6) { q.invalid++; return; }
    const k = [o.date, o.customer, o.category, amount].join('|');
    if (seen.has(k)) { q.duplicates++; return; }
    seen.add(k);
    orders.push({ date: o.date, customer: o.customer, segment: o.segment || 'Sem segmento', category: o.category, amount, cost: isNaN(cost) ? null : cost });
  });
  q.valid = orders.length;
  pending = { orders, q, name: file.name };
  $('msg').textContent = '';
  $('review').innerHTML = `<div class="panel review"><h3>${tr('Revisão antes de importar', 'Review before import')} · ${esc(file.name)}</h3>
    <p class="muted">${(file.size / 1024).toFixed(1)} KB · ${q.rows} ${tr('linhas', 'rows')} · <b class="ok">${q.valid} ${tr('aprovadas', 'approved')}</b> · ${q.missing + q.invalid + q.duplicates} ${tr('com erros', 'with errors')} · <b class="${q.threats ? 'err' : 'ok'}">${q.threats} ${tr('bloqueadas por segurança', 'blocked for security')}</b></p>
    ${blocked.length ? `<table><tr><th>${tr('Linha', 'Row')}</th><th>${tr('Coluna', 'Column')}</th><th>${tr('Motivo', 'Reason')}</th><th>${tr('Conteúdo (neutralizado)', 'Content (neutralised)')}</th></tr>${blocked.map((b) => `<tr><td>${b.line}</td><td>${b.col}</td><td class="err">${b.kind}</td><td><code>${esc(b.val.slice(0, 60))}</code></td></tr>`).join('')}</table>` : `<p class="ok">${tr('Nenhum conteúdo malicioso encontrado.', 'No malicious content found.')}</p>`}
    ${orders.length ? `<p class="muted mt">${tr('Pré-visualização:', 'Preview:')}</p><table><tr><th>date</th><th>customer</th><th>category</th><th>amount</th><th>cost</th></tr>${orders.slice(0, 5).map((o) => `<tr><td>${o.date}</td><td>${esc(o.customer)}</td><td>${esc(o.category)}</td><td>${o.amount}</td><td>${o.cost ?? ''}</td></tr>`).join('')}</table>` : ''}
    <div class="row mt">${orders.length ? `<button class="btn btn-primary" data-action="approve">${tr('Aprovar importação', 'Approve import')}</button>` : ''}<button class="btn" data-action="cancel">${tr('Cancelar', 'Cancel')}</button></div></div>`;
}

function approveImport() {
  if (!pending) return;
  const { orders, q, name } = pending;
  cancelImport();
  save(orders, q, `importado de ${name}`);
  msg(tr(`${q.valid} de ${q.rows} linhas importadas. Detalhes em Qualidade.`, `${q.valid} of ${q.rows} rows imported. Details under Quality.`));
}
function cancelImport() { pending = null; $('review').innerHTML = ''; }

function addOrder(e) {
  e.preventDefault();
  const f = new FormData(e.target), cost = f.get('cost');
  const o = { date: f.get('date'), customer: f.get('customer').trim(), segment: 'Sem segmento', category: f.get('category').trim(), amount: +f.get('amount'), cost: cost === '' ? null : +cost };
  const bad = [o.customer, o.category].flatMap((v) => v.length > LIMITS.field ? [tr('Campo muito longo', 'Field too long')] : THREATS.filter(([, re]) => re.test(v)).map(([n]) => n()));
  if (bad.length) return msg(tr(`Bloqueado por segurança: ${bad[0]}.`, `Blocked for security: ${bad[0]}.`), true);
  const orders = state ? state.orders : [], q = state ? state.quality : { rows: 0, valid: 0, missing: 0, invalid: 0, duplicates: 0, threats: 0 };
  orders.push(o); q.rows++; q.valid++;
  save(orders, q, state ? state.source + ' + manual' : 'entrada manual');
  e.target.reset();
  msg(tr(`Pedido de ${eur(o.amount)} adicionado. As métricas foram recalculadas.`, `Order of ${eur(o.amount)} added. Metrics recalculated.`));
}

// Célula CSV segura: aspas quando há separador, aspas ou quebra de linha (ex.: "Silva, Lda"),
// e um apóstrofo antes de = + - @ para o Excel/Sheets não executar o valor como fórmula.
function csvCell(value) {
  let s = String(value);
  if (typeof value === 'string' && /^[=+\-@\t\r]/.test(s)) s = "'" + s;
  return /[",;\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

// Divide uma linha CSV respeitando campos entre aspas, para reimportar o que o exportCSV gera.
function splitCSV(line, sep) {
  const out = []; let cur = '', quoted = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (quoted) {
      if (ch === '"' && line[i + 1] === '"') { cur += '"'; i++; }
      else if (ch === '"') quoted = false;
      else cur += ch;
    } else if (ch === '"' && !cur.trim()) { quoted = true; cur = ''; }
    else if (ch === sep) { out.push(cur.trim()); cur = ''; }
    else cur += ch;
  }
  out.push(cur.trim());
  return out;
}

function exportCSV() {
  if (!state) return msg(tr('Não há dados para exportar.', 'There is no data to export.'), true);
  const csv = 'date,customer,segment,category,amount,cost\n' + state.orders.map((o) => [o.date, o.customer, o.segment, o.category, o.amount, o.cost ?? ''].map(csvCell).join(',')).join('\n');
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
  a.download = 'quantum-pedidos.csv';
  a.click();
  URL.revokeObjectURL(a.href);
}

function clearData() {
  if (!confirm(tr('Remover todos os dados?', 'Remove all data?'))) return;
  localStorage.removeItem(KEY);
  state = null;
  render();
  msg(tr('Dados removidos.', 'Data removed.'));
}

// ---- analytics -------------------------------------------------------
function stats(list) {
  const rev = sum(list, 'amount'), withCost = list.filter((o) => o.cost != null), costRev = sum(withCost, 'amount');
  return { rev, orders: list.length, ticket: list.length ? rev / list.length : 0, customers: new Set(list.map((o) => o.customer)).size, margin: costRev ? (costRev - sum(withCost, 'cost')) / costRev : null };
}

function regression(ys) {
  const n = ys.length, xm = (n - 1) / 2, ym = ys.reduce((a, b) => a + b, 0) / n;
  let sxy = 0, sxx = 0;
  ys.forEach((y, x) => { sxy += (x - xm) * (y - ym); sxx += (x - xm) ** 2; });
  const b = sxx ? sxy / sxx : 0, a = ym - b * xm;
  const res = ys.map((y, x) => y - (a + b * x)), sse = res.reduce((s, e) => s + e * e, 0), sst = ys.reduce((s, y) => s + (y - ym) ** 2, 0);
  return { a, b, ym, sigma: Math.sqrt(sse / Math.max(1, n - 2)), r2: sst ? 1 - sse / sst : 0 };
}

function kpi(label, value, delta, invert) {
  const cls = delta == null || !isFinite(delta) ? '' : (delta >= 0) !== !!invert ? 'up' : 'down';
  const d = delta == null || !isFinite(delta) ? '' : `${delta >= 0 ? '↑' : '↓'} ${Math.abs(delta * 100).toFixed(1)}% ${tr('vs 30 dias anteriores', 'vs previous 30 days')}`;
  return `<div class="metric"><div class="metric-label">${label}</div><div class="metric-value">${value}</div><div class="metric-delta ${cls}">${d}</div></div>`;
}
const box = (label, value, note, cls = '') => `<div class="metric"><div class="metric-label">${label}</div><div class="metric-value">${value}</div><div class="metric-delta ${cls}">${note}</div></div>`;
const change = (a, b) => b ? (a - b) / b : null;
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// Charts in hidden tabs wait here until their tab opens: faster first load, and Plotly measures the real size
const queued = new Map();
function plot(id, data, lay) {
  if ($(id).closest('.section').classList.contains('active')) { queued.delete(id); Plotly.react(id, data, lay, PLOT); }
  else queued.set(id, [data, lay]);
}

function render() {
  const orders = state ? state.orders : [];
  $('cats').innerHTML = [...new Set([...Object.keys(CATS), ...orders.map((o) => o.category)])].map((c) => `<option value="${esc(c)}">`).join('');
  if (!orders.length) {
    $('status').textContent = tr('Sem dados', 'No data');
    $('banner').innerHTML = tr('Ainda não há dados. <a data-go="data">Importe um CSV, adicione pedidos ou gere dados de exemplo →</a>', 'No data yet. <a data-go="data">Import a CSV, add orders or generate sample data →</a>');
    document.querySelectorAll('.kpis, #anomalies-list').forEach((el) => { el.innerHTML = ''; });
    document.querySelectorAll('.chart-container').forEach((el) => Plotly.purge(el));
    queued.clear();
    return;
  }
  const ref = orders.reduce((m, o) => o.date > m ? o.date : m, '');
  const win = (a, b) => orders.filter((o) => o.date > addDays(ref, -b) && o.date <= addDays(ref, -a));
  $('status').textContent = tr(`${num0(orders.length)} pedidos · até ${ref}`, `${num0(orders.length)} orders · up to ${ref}`);
  $('banner').innerHTML = tr(`Fonte: <b>${esc(td(state.source))}</b> · atualizado ${new Date(state.updated).toLocaleString(loc())}. <a data-go="data">Usar os meus dados →</a>`, `Source: <b>${esc(td(state.source))}</b> · updated ${new Date(state.updated).toLocaleString(loc())}. <a data-go="data">Use my own data →</a>`);

  // Overview: last 30 days vs previous 30
  const cur = stats(win(0, 30)), prev = stats(win(30, 60));
  $('kpis').innerHTML = kpi(tr('Receita (30 dias)', 'Revenue (30 days)'), eur(cur.rev), change(cur.rev, prev.rev))
    + kpi(tr('Margem bruta', 'Gross margin'), pct(cur.margin), cur.margin != null && prev.margin ? change(cur.margin, prev.margin) : null)
    + kpi(tr('Pedidos', 'Orders'), num0(cur.orders), change(cur.orders, prev.orders))
    + kpi(tr('Ticket médio', 'Average order'), eur(cur.ticket), change(cur.ticket, prev.ticket))
    + kpi(tr('Clientes compradores', 'Buying customers'), cur.customers, change(cur.customers, prev.customers));

  const byMonth = {};
  orders.forEach((o) => { const m = o.date.slice(0, 7); byMonth[m] = (byMonth[m] || 0) + o.amount; });
  const months = Object.keys(byMonth).sort();
  plot('chart-revenue', [{ x: months.map(monthLabel), y: months.map((m) => byMonth[m]), type: 'bar', marker: { color: C.navy }, hovertemplate: '%{y:,.0f} €<extra></extra>' }], { ...layout(), yaxis: { ...AXIS, ticksuffix: ' €' } });

  const byCat = {};
  orders.forEach((o) => { byCat[o.category] = (byCat[o.category] || 0) + o.amount; });
  const cats = Object.keys(byCat).sort((a, b) => byCat[a] - byCat[b]);
  plot('chart-category', [{ y: cats.map(td), x: cats.map((c) => byCat[c]), type: 'bar', orientation: 'h', marker: { color: C.gold }, hovertemplate: '%{x:,.0f} €<extra></extra>' }], { ...layout(), margin: { l: 100, r: 20, t: 10, b: 40 }, hovermode: 'closest' });

  // Customers: active = bought in last 90 days; retention = share of previous 90-day buyers who bought again
  const first = {}, lastSeg = {};
  [...orders].sort((a, b) => a.date.localeCompare(b.date)).forEach((o) => { first[o.customer] ??= o.date; lastSeg[o.customer] = o.segment; });
  const active = new Set(win(0, 90).map((o) => o.customer)), before = new Set(win(90, 180).map((o) => o.customer));
  const fresh = Object.values(first).filter((d) => d > addDays(ref, -30)).length;
  const retained = [...before].filter((c) => active.has(c)).length;
  $('kpis-customers').innerHTML = box(tr('Clientes ativos (90 dias)', 'Active customers (90 days)'), active.size, tr(`de ${Object.keys(first).length} clientes no total`, `of ${Object.keys(first).length} customers in total`))
    + box(tr('Novos clientes (30 dias)', 'New customers (30 days)'), fresh, tr('primeira compra no período', 'first purchase in the period'))
    + box(tr('Retenção', 'Retention'), before.size ? pct(retained / before.size) : '—', before.size ? tr(`${retained} de ${before.size} clientes do trimestre anterior voltaram`, `${retained} of ${before.size} customers from the previous quarter came back`) : tr('precisa de 6 meses de histórico', 'needs 6 months of history'));
  const seg = {};
  active.forEach((c) => { seg[lastSeg[c]] = (seg[lastSeg[c]] || 0) + 1; });
  plot('chart-segments', [{ labels: Object.keys(seg).map(td), values: Object.values(seg), type: 'pie', hole: .45, marker: { colors: [C.navy, C.gold, C.slate, C.sage] } }], { ...layout(), margin: { l: 0, r: 0, t: 10, b: 10 } });

  // Forecast: linear trend over complete months (the reference month is partial)
  const full = months.slice(0, -1);
  if (full.length >= 3) {
    const ys = full.map((m) => byMonth[m]), reg = regression(ys), next = [];
    let m = full[full.length - 1];
    for (let i = 0; i < 3; i++) { m = nextMonth(m); next.push(m); }
    const fx = next.map((_, i) => reg.a + reg.b * (full.length + i)), ci = 1.96 * reg.sigma;
    $('kpis-forecast').innerHTML = box(tr('Receita prevista (3 meses)', 'Forecast revenue (3 months)'), eur(fx.reduce((a, b) => a + b, 0)), `${next.map(monthLabel).join(', ')}`)
      + box(tr('Tendência mensal', 'Monthly trend'), `${reg.b >= 0 ? '+' : ''}${eur(reg.b)}`, `${pct(reg.b / reg.ym)} ${tr('da média mensal', 'of the monthly average')}`, reg.b >= 0 ? 'up' : 'down')
      + box(tr('Ajuste do modelo (R²)', 'Model fit (R²)'), reg.r2.toFixed(2), reg.r2 > .6 ? tr('tendência consistente', 'consistent trend') : tr('muita variação sazonal: usar com cautela', 'strong seasonal swings: use with care'));
    plot('chart-forecast', [
      { x: full.map(monthLabel), y: ys, name: tr('Real', 'Actual'), type: 'bar', marker: { color: C.navy } },
      { x: next.map(monthLabel), y: fx.map((v) => v + ci), mode: 'lines', line: { width: 0 }, showlegend: false, hoverinfo: 'skip' },
      { x: next.map(monthLabel), y: fx.map((v) => Math.max(0, v - ci)), mode: 'lines', line: { width: 0 }, fill: 'tonexty', fillcolor: 'rgba(168,132,75,.18)', name: tr('Intervalo 95%', '95% interval'), hoverinfo: 'skip' },
      { x: next.map(monthLabel), y: fx, name: tr('Previsão', 'Forecast'), mode: 'lines+markers', line: { color: C.gold, dash: 'dot' } },
    ], { ...layout(), yaxis: { ...AXIS, ticksuffix: ' €' } });
  } else {
    $('kpis-forecast').innerHTML = box(tr('Previsão', 'Forecast'), '—', tr('precisa de pelo menos 3 meses completos', 'needs at least 3 full months'));
    queued.delete('chart-forecast');
    Plotly.purge('chart-forecast');
  }

  // Anomalies: z-score of daily revenue over the last 90 days (days without sales count as 0)
  const days = Array.from({ length: 90 }, (_, i) => addDays(ref, i - 89)), byDay = {};
  win(0, 90).forEach((o) => { byDay[o.date] = (byDay[o.date] || 0) + o.amount; });
  const vals = days.map((d) => byDay[d] || 0), mean = vals.reduce((a, b) => a + b, 0) / 90;
  const sd = Math.sqrt(vals.reduce((s, v) => s + (v - mean) ** 2, 0) / 90) || 1;
  const flagged = days.map((d, i) => ({ d, v: vals[i], z: (vals[i] - mean) / sd })).filter((a) => Math.abs(a.z) > 2.5);
  plot('chart-anomalies', [
    { x: days, y: days.map(() => mean + 2.5 * sd), mode: 'lines', line: { color: C.slate, dash: 'dot' }, name: tr('Limite', 'Threshold') },
    { x: days, y: days.map(() => Math.max(0, mean - 2.5 * sd)), mode: 'lines', line: { color: C.slate, dash: 'dot' }, showlegend: false },
    { x: days, y: vals, name: tr('Receita diária', 'Daily revenue'), mode: 'lines', line: { color: C.navy } },
    { x: flagged.map((a) => a.d), y: flagged.map((a) => a.v), name: tr('Anomalia', 'Anomaly'), mode: 'markers', marker: { color: C.neg, size: 11 } },
  ], { ...layout(), yaxis: { ...AXIS, ticksuffix: ' €' } });
  $('anomalies-list').innerHTML = flagged.length
    ? `<table><tr><th>${tr('Dia', 'Day')}</th><th>${tr('Receita', 'Revenue')}</th><th>${tr('Média', 'Average')}</th><th>z-score</th><th>${tr('Tipo', 'Type')}</th></tr>` + flagged.map((a) => `<tr><td>${a.d}</td><td>${eur(a.v)}</td><td>${eur(mean)}</td><td>${a.z.toFixed(1)}</td><td class="${a.z > 0 ? 'up' : 'down'}">${a.z > 0 ? tr('Pico (campanha? fraude?)', 'Spike (campaign? fraud?)') : tr('Quebra (falha? stock?)', 'Drop (outage? stock?)')}</td></tr>`).join('') + '</table>'
    : `<p class="muted mt">${tr('Nenhuma anomalia nos últimos 90 dias.', 'No anomalies in the last 90 days.')}</p>`;

  // Data quality from the last import
  const q = state.quality, rejected = q.rows - q.valid;
  $('kpis-quality').innerHTML = box(tr('Linhas lidas', 'Rows read'), num0(q.rows), `${num0(q.valid)} ${tr('válidas', 'valid')}`)
    + box(tr('Completude', 'Completeness'), pct(q.rows ? q.valid / q.rows : 1), rejected ? tr(`${rejected} linhas rejeitadas`, `${rejected} rows rejected`) : tr('sem rejeições', 'no rejections'), rejected ? 'down' : 'up')
    + box(tr('Campos em falta', 'Missing fields'), q.missing, tr('linhas sem date/customer/category/amount', 'rows without date/customer/category/amount'), q.missing ? 'down' : '')
    + box(tr('Valores inválidos', 'Invalid values'), q.invalid, tr('data mal formatada ou valor ≤ 0', 'bad date format or amount ≤ 0'), q.invalid ? 'down' : '')
    + box(tr('Duplicados', 'Duplicates'), q.duplicates, tr('removidos automaticamente', 'removed automatically'), q.duplicates ? 'down' : '')
    + box(tr('Bloqueadas por segurança', 'Blocked for security'), q.threats ?? 0, tr('fórmulas, SQL, scripts ou controle', 'formulas, SQL, scripts or control chars'), q.threats ? 'down' : 'up');
}

function show(section) {
  document.querySelectorAll('.section').forEach((s) => s.classList.toggle('active', s.id === section));
  document.querySelectorAll('nav a').forEach((l) => l.classList.toggle('active', l.dataset.section === section));
  $(section).querySelectorAll('.chart-container').forEach((el) => {
    if (queued.has(el.id)) plot(el.id, ...queued.get(el.id));
    else if (el.data) Plotly.Plots.resize(el);
  });
}
document.querySelectorAll('nav a').forEach((l) => l.addEventListener('click', (e) => { e.preventDefault(); show(l.dataset.section); }));
$('banner').addEventListener('click', (e) => { if (e.target.dataset.go) show(e.target.dataset.go); });

// Wiring (no inline handlers, so the CSP can forbid inline scripts)
const ACTIONS = { generate, export: exportCSV, clear: clearData, approve: approveImport, cancel: cancelImport };
document.addEventListener('click', (e) => {
  const action = e.target.closest('[data-action]')?.dataset.action;
  if (ACTIONS[action]) ACTIONS[action]();
});
$('file').addEventListener('change', (e) => { importCSV(e.target.files[0]); e.target.value = ''; });
$('order-form').addEventListener('submit', addOrder);

// Textos fixos do index.html: o PT fica no HTML, o EN em data-en / data-en-html / data-en-ph.
function applyLang() {
  document.documentElement.lang = lang === 'pt' ? 'pt-BR' : 'en';
  document.title = tr('Quantum · Análise de Vendas', 'Quantum · Sales Analytics');
  document.querySelectorAll('[data-en]').forEach((el) => { el.dataset.pt ??= el.textContent; el.textContent = tr(el.dataset.pt, el.dataset.en); });
  document.querySelectorAll('[data-en-html]').forEach((el) => { el.dataset.ptHtml ??= el.innerHTML; el.innerHTML = tr(el.dataset.ptHtml, el.dataset.enHtml); });
  document.querySelectorAll('[data-en-ph]').forEach((el) => { el.dataset.ptPh ??= el.placeholder; el.placeholder = tr(el.dataset.ptPh, el.dataset.enPh); });
  document.querySelectorAll('[data-lang]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.lang === lang)));
  const sw = document.querySelector('.lang-switch');
  sw.setAttribute('aria-label', tr(sw.dataset.ptLabel, sw.dataset.enLabel));
}
document.querySelectorAll('[data-lang]').forEach((b) => b.addEventListener('click', () => {
  lang = b.dataset.lang;
  sessionStorage.setItem(LANG_KEY, lang);
  applyLang();
  render();
  cancelImport();
  $('msg').textContent = '';
}));
applyLang();

if (!state) generate(); else render();
$('msg').textContent = '';

// Inclinação 3D dos indicadores: mola por eixo (resposta 0,55 s, amortecimento 0,8) no cartão sob o mouse.
// Delegado no documento porque os cartões são redesenhados; só com mouse e sem "reduzir movimento".
(() => {
  if (!matchMedia('(hover: hover) and (pointer: fine)').matches || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const w = (2 * Math.PI) / 0.55, k = w * w, c = 2 * 0.8 * w;
  const live = new Map();   // cartão → { rx, ry, glow }, só enquanto se move
  let raf = 0, last = 0, hovered = null;
  const frame = (t) => {
    const dt = Math.min((t - last) / 1000, 1 / 30);
    last = t;
    for (const [el, s] of live) {
      let moving = false;
      for (const a of [s.rx, s.ry, s.glow]) {
        a.vel += (k * (a.target - a.pos) - c * a.vel) * dt;
        a.pos += a.vel * dt;
        if (Math.abs(a.vel) > 0.005 || Math.abs(a.target - a.pos) > 0.005) moving = true;
      }
      el.style.transform = `rotateX(${s.rx.pos}deg) rotateY(${s.ry.pos}deg)`;
      el.style.setProperty('--glow', Math.max(0, s.glow.pos).toFixed(3));
      if (!moving && el !== hovered) live.delete(el);
    }
    raf = live.size ? requestAnimationFrame(frame) : 0;
  };
  const spring = () => ({ pos: 0, vel: 0, target: 0 });
  const state = (el) => live.get(el) || live.set(el, { rx: spring(), ry: spring(), glow: spring() }).get(el);
  const kick = () => { if (!raf) { last = performance.now(); raf = requestAnimationFrame(frame); } };
  const release = (el) => { const s = live.get(el); if (s) s.rx.target = s.ry.target = s.glow.target = 0; };
  document.addEventListener('pointermove', (e) => {
    const el = e.target.closest?.('.metric');
    if (hovered && hovered !== el) release(hovered);
    hovered = el;
    if (!el) return kick();
    const r = el.getBoundingClientRect(), nx = (e.clientX - r.left) / r.width, ny = (e.clientY - r.top) / r.height;
    const s = state(el);
    s.rx.target = (0.5 - ny) * 14;
    s.ry.target = (nx - 0.5) * 18;
    s.glow.target = 1;
    el.style.setProperty('--gx', `${nx * 100}%`);
    el.style.setProperty('--gy', `${ny * 100}%`);
    kick();
  });
  document.documentElement.addEventListener('pointerleave', () => { if (hovered) release(hovered); hovered = null; kick(); });
})();
