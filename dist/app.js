const KEY = 'quantum_orders_v2';
const CATS = { 'Eletrônica': [180, .22], 'Moda': [60, .55], 'Casa': [90, .40], 'Desporto': [75, .35], 'Livros': [25, .30] };
const SEASON = [.8, .85, .95, 1, 1, .95, .9, .85, 1, 1.05, 1.35, 1.5];
const MONTHS = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'];
const $ = (id) => document.getElementById(id);
const eur = (v) => v.toLocaleString('pt-BR', { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 });
const pct = (v) => v == null ? '—' : (v * 100).toFixed(1) + '%';
const iso = (d) => d.toISOString().slice(0, 10);
const addDays = (s, n) => { const d = new Date(s + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return iso(d); };
const sum = (list, k) => list.reduce((a, o) => a + o[k], 0);
const monthLabel = (ym) => MONTHS[+ym.slice(5) - 1] + ' ' + ym.slice(2, 4);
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
  msg(`${orders.length.toLocaleString('pt-BR')} pedidos gerados (12 meses).`);
}

// ---- secure import: file checks → per-cell threat scan → human review → approve ----
const LIMITS = { bytes: 5 * 1024 * 1024, rows: 50000, field: 120 };
const THREATS = [
  ['Injeção de fórmula', /^[=+\-@\t\r]/],                                    // CSV injection into Excel/Sheets
  ['Injeção de SQL', /(\bunion\b[\s\S]*\bselect\b|\b(drop|truncate|alter)\s+table\b|\b(insert\s+into|delete\s+from|update\s+\w+\s+set)\b|'\s*or\s+'?\d|--|\/\*|;\s*\w)/i],
  ['Script / HTML', /<\s*\/?\s*[a-z!]|javascript:|on\w+\s*=/i],
  ['Caracteres de controle', /[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/],
];
let pending = null;

async function importCSV(file) {
  if (!file) return;
  const fail = (t) => { pending = null; $('review').innerHTML = ''; msg(t, true); };
  if (!/\.csv$/i.test(file.name)) return fail('Só são aceitos arquivos .csv.');
  if (file.type && !/^(text\/(csv|plain)|application\/vnd\.ms-excel)$/.test(file.type)) return fail(`Tipo de arquivo recusado (${file.type}).`);
  if (file.size > LIMITS.bytes) return fail('Arquivo acima de 5 MB.');
  const bytes = new Uint8Array(await file.arrayBuffer());
  if (bytes.slice(0, 4096).some((b) => b === 0)) return fail('O arquivo parece binário (não é texto CSV).');
  let txt;
  try { txt = new TextDecoder('utf-8', { fatal: true }).decode(bytes); } catch { return fail('O arquivo não está em UTF-8 válido.'); }
  const lines = txt.replace(/^﻿/, '').split(/\r?\n/).filter((l) => l.trim());
  if (lines.length < 2) return fail('O arquivo está vazio.');
  if (lines.length - 1 > LIMITS.rows) return fail(`Máximo de ${LIMITS.rows.toLocaleString('pt-BR')} linhas.`);
  const sep = lines[0].includes(';') ? ';' : ',';
  const head = lines[0].split(sep).map((h) => h.trim().toLowerCase());
  const need = ['date', 'customer', 'category', 'amount'];
  const missing = need.filter((h) => !head.includes(h));
  if (missing.length) return fail(`Faltam colunas: ${missing.join(', ')}`);
  const num = (v) => v ? parseFloat(v.replace(',', '.')) : NaN;
  const q = { rows: lines.length - 1, valid: 0, missing: 0, invalid: 0, duplicates: 0, threats: 0 }, seen = new Set(), orders = [], blocked = [];
  lines.slice(1).forEach((line, n) => {
    const v = line.split(sep).map((x) => x.trim()), o = {};
    head.forEach((h, i) => { o[h] = v[i] ?? ''; });
    const hit = ['customer', 'category', 'segment'].map((k) => [k, o[k] || '']).flatMap(([k, val]) =>
      val.length > LIMITS.field ? [[k, 'Campo muito longo', val]] : THREATS.filter(([, re]) => re.test(val)).map(([name]) => [k, name, val]));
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
  $('review').innerHTML = `<div class="panel review"><h3>Revisão antes de importar · ${esc(file.name)}</h3>
    <p class="muted">${(file.size / 1024).toFixed(1)} KB · ${q.rows} linhas · <b class="ok">${q.valid} aprovadas</b> · ${q.missing + q.invalid + q.duplicates} com erros · <b class="${q.threats ? 'err' : 'ok'}">${q.threats} bloqueadas por segurança</b></p>
    ${blocked.length ? `<table><tr><th>Linha</th><th>Coluna</th><th>Motivo</th><th>Conteúdo (neutralizado)</th></tr>${blocked.map((b) => `<tr><td>${b.line}</td><td>${b.col}</td><td class="err">${b.kind}</td><td><code>${esc(b.val.slice(0, 60))}</code></td></tr>`).join('')}</table>` : '<p class="ok">Nenhum conteúdo malicioso encontrado.</p>'}
    ${orders.length ? `<p class="muted mt">Pré-visualização:</p><table><tr><th>date</th><th>customer</th><th>category</th><th>amount</th><th>cost</th></tr>${orders.slice(0, 5).map((o) => `<tr><td>${o.date}</td><td>${esc(o.customer)}</td><td>${esc(o.category)}</td><td>${o.amount}</td><td>${o.cost ?? ''}</td></tr>`).join('')}</table>` : ''}
    <div class="row mt">${orders.length ? '<button class="btn btn-primary" data-action="approve">Aprovar importação</button>' : ''}<button class="btn" data-action="cancel">Cancelar</button></div></div>`;
}

function approveImport() {
  if (!pending) return;
  const { orders, q, name } = pending;
  cancelImport();
  save(orders, q, `importado de ${name}`);
  msg(`${q.valid} de ${q.rows} linhas importadas. Detalhes em Qualidade.`);
}
function cancelImport() { pending = null; $('review').innerHTML = ''; }

function addOrder(e) {
  e.preventDefault();
  const f = new FormData(e.target), cost = f.get('cost');
  const o = { date: f.get('date'), customer: f.get('customer').trim(), segment: 'Sem segmento', category: f.get('category').trim(), amount: +f.get('amount'), cost: cost === '' ? null : +cost };
  const bad = [o.customer, o.category].flatMap((v) => v.length > LIMITS.field ? ['Campo muito longo'] : THREATS.filter(([, re]) => re.test(v)).map(([n]) => n));
  if (bad.length) return msg(`Bloqueado por segurança: ${bad[0]}.`, true);
  const orders = state ? state.orders : [], q = state ? state.quality : { rows: 0, valid: 0, missing: 0, invalid: 0, duplicates: 0, threats: 0 };
  orders.push(o); q.rows++; q.valid++;
  save(orders, q, state ? state.source + ' + manual' : 'entrada manual');
  e.target.reset();
  msg(`Pedido de ${eur(o.amount)} adicionado. As métricas foram recalculadas.`);
}

function exportCSV() {
  if (!state) return msg('Não há dados para exportar.', true);
  const csv = 'date,customer,segment,category,amount,cost\n' + state.orders.map((o) => [o.date, o.customer, o.segment, o.category, o.amount, o.cost ?? ''].join(',')).join('\n');
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
  a.download = 'quantum-pedidos.csv';
  a.click();
  URL.revokeObjectURL(a.href);
}

function clearData() {
  if (!confirm('Remover todos os dados?')) return;
  localStorage.removeItem(KEY);
  state = null;
  render();
  msg('Dados removidos.');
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
  const d = delta == null || !isFinite(delta) ? '' : `${delta >= 0 ? '↑' : '↓'} ${Math.abs(delta * 100).toFixed(1)}% vs 30 dias anteriores`;
  return `<div class="metric"><div class="metric-label">${label}</div><div class="metric-value">${value}</div><div class="metric-delta ${cls}">${d}</div></div>`;
}
const box = (label, value, note, cls = '') => `<div class="metric"><div class="metric-label">${label}</div><div class="metric-value">${value}</div><div class="metric-delta ${cls}">${note}</div></div>`;
const change = (a, b) => b ? (a - b) / b : null;
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function render() {
  const orders = state ? state.orders : [];
  $('cats').innerHTML = [...new Set([...Object.keys(CATS), ...orders.map((o) => o.category)])].map((c) => `<option value="${esc(c)}">`).join('');
  if (!orders.length) {
    $('status').textContent = 'Sem dados';
    $('banner').innerHTML = 'Ainda não há dados. <a data-go="data">Importe um CSV, adicione pedidos ou gere dados de exemplo →</a>';
    document.querySelectorAll('.kpis, #anomalies-list').forEach((el) => { el.innerHTML = ''; });
    document.querySelectorAll('.chart-container').forEach((el) => Plotly.purge(el));
    return;
  }
  const ref = orders.reduce((m, o) => o.date > m ? o.date : m, '');
  const win = (a, b) => orders.filter((o) => o.date > addDays(ref, -b) && o.date <= addDays(ref, -a));
  $('status').textContent = `${orders.length.toLocaleString('pt-BR')} pedidos · até ${ref}`;
  $('banner').innerHTML = `Fonte: <b>${esc(state.source)}</b> · atualizado ${new Date(state.updated).toLocaleString('pt-BR')}. <a data-go="data">Usar os meus dados →</a>`;

  // Overview: last 30 days vs previous 30
  const cur = stats(win(0, 30)), prev = stats(win(30, 60));
  $('kpis').innerHTML = kpi('Receita (30 dias)', eur(cur.rev), change(cur.rev, prev.rev))
    + kpi('Margem bruta', pct(cur.margin), cur.margin != null && prev.margin ? change(cur.margin, prev.margin) : null)
    + kpi('Pedidos', cur.orders.toLocaleString('pt-BR'), change(cur.orders, prev.orders))
    + kpi('Ticket médio', eur(cur.ticket), change(cur.ticket, prev.ticket))
    + kpi('Clientes compradores', cur.customers, change(cur.customers, prev.customers));

  const byMonth = {};
  orders.forEach((o) => { const m = o.date.slice(0, 7); byMonth[m] = (byMonth[m] || 0) + o.amount; });
  const months = Object.keys(byMonth).sort();
  Plotly.react('chart-revenue', [{ x: months.map(monthLabel), y: months.map((m) => byMonth[m]), type: 'bar', marker: { color: C.navy }, hovertemplate: '%{y:,.0f} €<extra></extra>' }], { ...layout(), yaxis: { ...AXIS, ticksuffix: ' €' } }, PLOT);

  const byCat = {};
  orders.forEach((o) => { byCat[o.category] = (byCat[o.category] || 0) + o.amount; });
  const cats = Object.keys(byCat).sort((a, b) => byCat[a] - byCat[b]);
  Plotly.react('chart-category', [{ y: cats, x: cats.map((c) => byCat[c]), type: 'bar', orientation: 'h', marker: { color: C.gold }, hovertemplate: '%{x:,.0f} €<extra></extra>' }], { ...layout(), margin: { l: 100, r: 20, t: 10, b: 40 }, hovermode: 'closest' }, PLOT);

  // Customers: active = bought in last 90 days; retention = share of previous 90-day buyers who bought again
  const first = {}, lastSeg = {};
  [...orders].sort((a, b) => a.date.localeCompare(b.date)).forEach((o) => { first[o.customer] ??= o.date; lastSeg[o.customer] = o.segment; });
  const active = new Set(win(0, 90).map((o) => o.customer)), before = new Set(win(90, 180).map((o) => o.customer));
  const fresh = Object.values(first).filter((d) => d > addDays(ref, -30)).length;
  const retained = [...before].filter((c) => active.has(c)).length;
  $('kpis-customers').innerHTML = box('Clientes ativos (90 dias)', active.size, `de ${Object.keys(first).length} clientes no total`)
    + box('Novos clientes (30 dias)', fresh, 'primeira compra no período')
    + box('Retenção', before.size ? pct(retained / before.size) : '—', before.size ? `${retained} de ${before.size} clientes do trimestre anterior voltaram` : 'precisa de 6 meses de histórico');
  const seg = {};
  active.forEach((c) => { seg[lastSeg[c]] = (seg[lastSeg[c]] || 0) + 1; });
  Plotly.react('chart-segments', [{ labels: Object.keys(seg), values: Object.values(seg), type: 'pie', hole: .45, marker: { colors: [C.navy, C.gold, C.slate, C.sage] } }], { ...layout(), margin: { l: 0, r: 0, t: 10, b: 10 } }, PLOT);

  // Forecast: linear trend over complete months (the reference month is partial)
  const full = months.slice(0, -1);
  if (full.length >= 3) {
    const ys = full.map((m) => byMonth[m]), reg = regression(ys), next = [];
    let m = full[full.length - 1];
    for (let i = 0; i < 3; i++) { m = nextMonth(m); next.push(m); }
    const fx = next.map((_, i) => reg.a + reg.b * (full.length + i)), ci = 1.96 * reg.sigma;
    $('kpis-forecast').innerHTML = box('Receita prevista (3 meses)', eur(fx.reduce((a, b) => a + b, 0)), `${next.map(monthLabel).join(', ')}`)
      + box('Tendência mensal', `${reg.b >= 0 ? '+' : ''}${eur(reg.b)}`, `${pct(reg.b / reg.ym)} da média mensal`, reg.b >= 0 ? 'up' : 'down')
      + box('Ajuste do modelo (R²)', reg.r2.toFixed(2), reg.r2 > .6 ? 'tendência consistente' : 'muita variação sazonal: usar com cautela');
    Plotly.react('chart-forecast', [
      { x: full.map(monthLabel), y: ys, name: 'Real', type: 'bar', marker: { color: C.navy } },
      { x: next.map(monthLabel), y: fx.map((v) => v + ci), mode: 'lines', line: { width: 0 }, showlegend: false, hoverinfo: 'skip' },
      { x: next.map(monthLabel), y: fx.map((v) => Math.max(0, v - ci)), mode: 'lines', line: { width: 0 }, fill: 'tonexty', fillcolor: 'rgba(168,132,75,.18)', name: 'Intervalo 95%', hoverinfo: 'skip' },
      { x: next.map(monthLabel), y: fx, name: 'Previsão', mode: 'lines+markers', line: { color: C.gold, dash: 'dot' } },
    ], { ...layout(), yaxis: { ...AXIS, ticksuffix: ' €' } }, PLOT);
  } else {
    $('kpis-forecast').innerHTML = box('Previsão', '—', 'precisa de pelo menos 3 meses completos');
    Plotly.purge('chart-forecast');
  }

  // Anomalies: z-score of daily revenue over the last 90 days (days without sales count as 0)
  const days = Array.from({ length: 90 }, (_, i) => addDays(ref, i - 89)), byDay = {};
  win(0, 90).forEach((o) => { byDay[o.date] = (byDay[o.date] || 0) + o.amount; });
  const vals = days.map((d) => byDay[d] || 0), mean = vals.reduce((a, b) => a + b, 0) / 90;
  const sd = Math.sqrt(vals.reduce((s, v) => s + (v - mean) ** 2, 0) / 90) || 1;
  const flagged = days.map((d, i) => ({ d, v: vals[i], z: (vals[i] - mean) / sd })).filter((a) => Math.abs(a.z) > 2.5);
  Plotly.react('chart-anomalies', [
    { x: days, y: days.map(() => mean + 2.5 * sd), mode: 'lines', line: { color: C.slate, dash: 'dot' }, name: 'Limite' },
    { x: days, y: days.map(() => Math.max(0, mean - 2.5 * sd)), mode: 'lines', line: { color: C.slate, dash: 'dot' }, showlegend: false },
    { x: days, y: vals, name: 'Receita diária', mode: 'lines', line: { color: C.navy } },
    { x: flagged.map((a) => a.d), y: flagged.map((a) => a.v), name: 'Anomalia', mode: 'markers', marker: { color: C.neg, size: 11 } },
  ], { ...layout(), yaxis: { ...AXIS, ticksuffix: ' €' } }, PLOT);
  $('anomalies-list').innerHTML = flagged.length
    ? '<table><tr><th>Dia</th><th>Receita</th><th>Média</th><th>z-score</th><th>Tipo</th></tr>' + flagged.map((a) => `<tr><td>${a.d}</td><td>${eur(a.v)}</td><td>${eur(mean)}</td><td>${a.z.toFixed(1)}</td><td class="${a.z > 0 ? 'up' : 'down'}">${a.z > 0 ? 'Pico (campanha? fraude?)' : 'Quebra (falha? stock?)'}</td></tr>`).join('') + '</table>'
    : '<p class="muted mt">Nenhuma anomalia nos últimos 90 dias.</p>';

  // Data quality from the last import
  const q = state.quality, rejected = q.rows - q.valid;
  $('kpis-quality').innerHTML = box('Linhas lidas', q.rows.toLocaleString('pt-BR'), `${q.valid.toLocaleString('pt-BR')} válidas`)
    + box('Completude', pct(q.rows ? q.valid / q.rows : 1), rejected ? `${rejected} linhas rejeitadas` : 'sem rejeições', rejected ? 'down' : 'up')
    + box('Campos em falta', q.missing, 'linhas sem date/customer/category/amount', q.missing ? 'down' : '')
    + box('Valores inválidos', q.invalid, 'data mal formatada ou valor ≤ 0', q.invalid ? 'down' : '')
    + box('Duplicados', q.duplicates, 'removidos automaticamente', q.duplicates ? 'down' : '')
    + box('Bloqueadas por segurança', q.threats ?? 0, 'fórmulas, SQL, scripts ou controle', q.threats ? 'down' : 'up');
}

function show(section) {
  document.querySelectorAll('.section').forEach((s) => s.classList.toggle('active', s.id === section));
  document.querySelectorAll('nav a').forEach((l) => l.classList.toggle('active', l.dataset.section === section));
  $(section).querySelectorAll('.chart-container').forEach((el) => { if (el.data) Plotly.Plots.resize(el); });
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
