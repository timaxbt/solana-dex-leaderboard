'use strict';
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const CAP = 100e6;                       // reserves above this are not believable (see README)
const state = {data: null, floor: 10000, sort: 'v24', open: null};
const usd = v => { if (v == null) return '–'; const a = Math.abs(v);
  return a >= 1e9 ? '$'+(a/1e9).toFixed(2)+'B' : a >= 1e6 ? '$'+(a/1e6).toFixed(a>=1e8?0:1)+'M' : a >= 1e3 ? '$'+(a/1e3).toFixed(1)+'K' : a >= 1 ? '$'+a.toFixed(0) : a > 0 ? '<$1' : '$0'; };
const num = v => Math.round(v).toLocaleString('en-US');
const pct = (v, d = 0) => v == null ? '–' : v.toFixed(d) + '%';
const sgn = v => v == null ? '–' : (v > 0 ? '+' : '') + (Math.abs(v) >= 100 ? v.toFixed(0) : v.toFixed(1)) + '%';
const FLOOR_LABEL = {0: 'Any', 1000: '$1k', 10000: '$10k', 50000: '$50k'};

function counted(p) { return p.r >= state.floor && p.r <= CAP && p.r > 0 || (state.floor === 0 && p.r <= CAP); }
function agg(d) {
  const all = d.pools, ok = all.filter(counted);
  const sum = (a, k) => a.reduce((s, p) => s + p[k], 0);
  const b24 = sum(ok, 'b24'), s24 = sum(ok, 's24');
  return {id: d.id, name: d.name, pools: ok.length, total: all.length,
    v24: sum(ok, 'v24'), raw24: sum(all, 'v24'), v1: sum(ok, 'v1'), raw1: sum(all, 'v1'), liq: sum(ok, 'r'),
    tx: b24 + s24, buy: b24 + s24 ? b24 / (b24 + s24) * 100 : null, src: d};
}
function rows() {
  const r = state.data.dexes.map(agg);
  const k = state.sort;
  return r.sort((a, b) => ((b[k] ?? -1) - (a[k] ?? -1)));
}
function kpis(r) {
  const T = k => r.reduce((s, x) => s + x[k], 0), v = T('v24'), raw = T('raw24'), top = r.slice().sort((a, b) => b.v24 - a.v24)[0];
  const cut = raw ? (raw - v) / raw * 100 : 0;
  const card = (k, v, s) => `<div class="kpi"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${s}</div></div>`;
  $('#kpis').innerHTML =
    card('DEXes ranked', r.filter(x => x.v24 > 0).length, `of ${state.data.meta.dexes_listed} listed by the API`) +
    card('Volume 24h · counted', usd(v), `top ${state.data.meta.pools_per_dex} pools per DEX, floor ${FLOOR_LABEL[state.floor]}`) +
    card('Volume 24h · reported', usd(raw), 'same pools, no floor') +
    card('Left out by the floor', `<span class="down">${pct(cut)}</span>`, `${usd(raw - v)} of reported volume`) +
    card('Leader', esc(top.name), `${pct(v ? top.v24 / v * 100 : 0)} of counted volume`);
}
function head() {
  const H = (k, t, l) => `<th data-k="${k}" class="${l ? 'l' : ''} ${state.sort === k ? 'sorted' : ''}">${t}${state.sort === k ? ' ▾' : ''}</th>`;
  $('#board thead').innerHTML = `<tr><th class="l">#</th><th class="l" style="cursor:default">DEX</th>${H('v24','Volume 24h · counted')}${H('raw24','Reported 24h')}<th style="cursor:default">Left out</th>${H('v1','Volume 1h')}${H('liq','Liquidity')}${H('tx','Txns 24h')}${H('buy','Buy share')}<th style="cursor:default">Pools</th></tr>`;
}
function subHtml(d) {
  const ps = d.src.pools.slice().sort((a, b) => b.v24 - a.v24).slice(0, 8);
  const rowsH = ps.map(p => { const ok = counted(p), tx = p.b24 + p.s24, bs = tx ? p.b24 / tx * 100 : null;
    const flag = ok ? '' : `<span class="flag cut">${p.r > CAP ? 'reserve not believable' : 'below floor'}</span>`;
    return `<tr class="${ok ? '' : 'out'}"><td class="t">${esc(p.n)} ${flag}</td><td>${usd(p.v24)}</td><td>${usd(p.v1)}</td><td>${usd(p.r)}</td><td>${num(tx)}</td><td>${pct(bs)}</td><td>${sgn(p.c24)}</td></tr>`; }).join('');
  return `<div class="sub-in"><table><thead><tr><th>Top pools by 24h volume</th><th>Vol 24h</th><th>Vol 1h</th><th>Reserve</th><th>Txns 24h</th><th>Buy share</th><th>Price 24h</th></tr></thead><tbody>${rowsH}</tbody></table>
  <p class="sub-note">${d.pools} of ${d.total} pools pass the ${FLOOR_LABEL[state.floor]} floor · greyed rows are left out of the counted numbers</p></div>`;
}
function render() {
  const r = rows(); kpis(r); head();
  const max = Math.max(...r.map(x => x.raw24));
  $('#board tbody').innerHTML = r.map((x, i) => {
    const w = max ? x.v24 / max * 100 : 0, c = max ? (x.raw24 - x.v24) / max * 100 : 0, cutp = x.raw24 ? (x.raw24 - x.v24) / x.raw24 * 100 : 0;
    const open = state.open === x.id;
    return `<tr class="dex ${open ? 'open' : ''}" data-id="${x.id}"><td class="rk">${i + 1}</td><td class="nm"><span class="caret">▸</span>${esc(x.name)}</td>
      <td class="vol"><div class="vbar"><div class="track"><div class="good" style="width:${w}%"></div><div class="cut" style="left:${w}%;width:${c}%"></div></div><b>${usd(x.v24)}</b></div></td>
      <td>${usd(x.raw24)}</td><td class="cutpct ${cutp < 1 ? 'z' : ''}">${pct(cutp)}</td><td>${usd(x.v1)}</td><td>${usd(x.liq)}</td><td>${num(x.tx)}</td>
      <td class="buy ${x.buy >= 52 ? 'hi' : x.buy != null && x.buy <= 48 ? 'lo' : ''}">${pct(x.buy)}</td><td>${x.pools}/${x.total}</td></tr>` +
      (open ? `<tr class="sub"><td colspan="10">${subHtml(x)}</td></tr>` : '');
  }).join('');
}
function buildFloor() {
  $('#floor').innerHTML = state.data.floors.map(f => `<button data-v="${f}" class="${f === state.floor ? 'on' : ''}">${FLOOR_LABEL[f]}</button>`).join('');
  $('#floor-note').textContent = state.floor === 0
    ? 'No floor: every pool counts, except reserves above $100M. Near-empty pools can inflate a DEX\'s volume.'
    : `Pools with less than ${FLOOR_LABEL[state.floor]} reserve are left out of counted volume, liquidity and txns. Their volume still shows in "Reported".`;
}
async function load() {
  try {
    const r = await fetch('/api/snapshot'); const d = await r.json();
    if (!r.ok) throw new Error(d.message || r.status);
    state.data = d; state.floor = d.default_floor;
    $('#asof').textContent = 'snapshot ' + d.as_of.replace('T', ' ').slice(0, 16) + ' UTC';
    $('#foot-meta').textContent = `${d.meta.calls} CoinGecko calls · cached ${Math.round(d.meta.ttl_s / 60)} min · top ${d.meta.pools_per_dex} pools per DEX`;
    buildFloor(); render();
  } catch (e) { $('#board tbody').innerHTML = `<tr><td colspan="10" class="err">Could not load the snapshot: ${esc(e.message)}</td></tr>`; $('#asof').textContent = 'unavailable'; }
}
$('#floor').onclick = e => { const v = e.target.dataset.v; if (v == null) return; state.floor = +v; buildFloor(); render(); };
$('#board thead').onclick = e => { const k = e.target.closest('th')?.dataset.k; if (k) { state.sort = k; render(); } };
$('#board tbody').onclick = e => { const tr = e.target.closest('tr.dex'); if (tr) { state.open = state.open === tr.dataset.id ? null : tr.dataset.id; render(); } };
load();
