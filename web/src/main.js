import './style.css';
import { createFlow } from './flow.js';
import { INK, FAINT, ACCENT, fit, pen, tally, watch } from './ink.js';
import { REPO, STATES, PROGRAMS, PLAIN } from './content.js';
import { simulate, drivers, ranges, YEARS } from './simulator.js';

const $ = (s, root = document) => root.querySelector(s);
const load = (f) => fetch(`./data/${f}.json`).then((r) => { if (!r.ok) throw new Error(f); return r.json(); });
const whole = (v) => Math.round(Math.abs(v)).toLocaleString('en-US');
const sum = (a) => a.reduce((x, y) => x + y, 0);
const TIE = 0.5; // under 50 cents a month either way is a coin flip, not a result
const pick = { state: 'TX', industry: 'All industries', size: 1000, program: 'Wellness program' };
let work, inputs, fixed = {}, results = {}, flow;

const company = () => ({ size: pick.size, ...Object.fromEntries(work.fields.map((f, i) => [f, work.rows[pick.state][pick.industry][i]])) });
/** Whole cents of medical savings for each dollar spent, over five years. */
const cents = (r) => Math.round((-100 * sum(r.mean.medical)) / (sum(r.mean.program) + sum(r.mean.drug)));
const coins = (c) => (c >= 100 ? `$${(c / 100).toFixed(2)}` : `${Math.max(0, c)}¢`);
const show = (p, v) => (p.unit.startsWith('$') ? `${v < 0 ? '−' : ''}$${whole(v)}` : p.unit === 'share' ? `${(100 * v).toFixed(v < 0.1 ? 1 : 0)}%` : p.unit === 'days' ? `${v.toFixed(1)} days` : `${v.toFixed(2)} times`);
const amount = (v) => (Math.abs(v) < TIE ? 'breaks even' : v > 0 ? `$${whole(v)}` : `saves $${whole(v)}`);
const some = (p) => (p < 0.005 ? 'none' : p > 0.995 ? 'nearly all' : `${Math.round(100 * p)}%`);

/* ---------------------------------------------------------------- the dollar */
function setup() {
  $('#programs').innerHTML = Object.entries(PROGRAMS).map(([k, [name]]) => `<button data-s="${k}">${name} <span></span></button>`).join('');
  $('#programs').onclick = (e) => { const b = e.target.closest('button'); if (b) choose(b.dataset.s); };
  flow = createFlow($('#flow canvas'), { back: $('#back'), gone: $('#gone'), spent: $('#spent') });
  setupCloser(); setupAll(); draw(true);
}
function choose(s) { pick.program = s; draw(true); }
/** knobs: also rebuild the sliders, which must not happen while one is being dragged. */
function draw(knobs) {
  const wf = company();
  for (const s in PROGRAMS) results[s] = simulate(s, wf, inputs, { runs: 2000, fixed });
  for (const b of $('#programs').children) { b.setAttribute('aria-pressed', b.dataset.s === pick.program); $('span', b).textContent = coins(cents(results[b.dataset.s])); }
  const r = results[pick.program], c = cents(r), name = PROGRAMS[pick.program][0];
  flow.show(c);
  $('#back').innerHTML = `<b>${coins(c)}</b>${c > 0 ? 'came back' : 'came back. Bills didn’t fall.'}`;
  $('#gone').innerHTML = c < 100 ? `<b>${100 - Math.max(0, c)}¢</b>did not` : '';
  $('#read').innerHTML = `Each line is one cent. ${name === 'Wellness program' ? 'A wellness program' : `“${name}”`} gets ${c > 100 ? `all 100 back in lower medical bills, and ${c - 100} more` : c > 0 ? `${c} of them back in lower medical bills` : 'none of them back in lower medical bills'}, on average.`;
  $('#flow canvas').setAttribute('aria-label', `${name}: ${coins(c)} of each dollar comes back.`);
  closer(knobs); all();
}

/* ---------------------------------------------------------------- a closer look at one program */
function setupCloser() {
  const opts = (list) => list.map(([v, t]) => `<option value="${v}">${t}</option>`).join('');
  $('#closer').innerHTML = `<h2 id="name"></h2><p class="lead" id="cost"></p>
    <p class="soft who">For a company of <select name="size" aria-label="Employees">${opts([100, 250, 500, 1000, 2500, 5000].map((n) => [n, n.toLocaleString('en-US')]))}</select> people in <select name="state" aria-label="State">${opts(Object.entries(STATES).map(([k, t]) => [k, k === 'US' ? 'the whole country' : t]))}</select>, in <select name="industry" aria-label="Industry">${opts(work.industries.map((n) => [n, n.toLowerCase()]))}</select>. <span id="note"></span></p>
    <div class="three">
      <figure><h3 id="t-crowd"></h3><canvas id="crowd" role="img"></canvas></figure>
      <figure><h3>Dollars per employee, each year</h3><canvas id="bars" role="img"></canvas><p class="soft">Black was spent. <span class="green">Green came back.</span></p></figure>
      <figure><h3 id="t-dots"></h3><svg id="dots" role="img"></svg><p class="soft">Each dot is 10 of the 2,000 futures I ran.</p></figure>
    </div>
    <h3 class="sub">Think my numbers are wrong? Change them.</h3><div id="knobs"></div>`;
  for (const k of ['state', 'industry', 'size']) $(`[name=${k}]`).value = pick[k];
  $('#closer').onchange = (e) => { const k = e.target.name; if (!k) return; pick[k] = k === 'size' ? +e.target.value : e.target.value; draw(true); };
  $('#closer').oninput = (e) => { const k = e.target.dataset.k; if (k) { fixed = { ...fixed, [k]: +e.target.value }; draw(false); } };
  $('#closer').onclick = (e) => { if (e.target.closest('.reset')) { fixed = {}; draw(true); } };
}
function closer(knobs) {
  const s = pick.program, [name, what, inside] = PROGRAMS[s], r = results[s], m = r.mean, wf = company();
  $('#name').textContent = name;
  $('#cost').innerHTML = `${what} ${Math.abs(r.pepm) < TIE ? 'It roughly breaks even' : `After savings it ${r.pepm > 0 ? 'costs' : 'saves'} <b>$${whole(r.pepm)}</b> per employee, every month`}.`;
  $('#note').textContent = `${Math.round(100 * wf.share_glp1_elig)}% of them qualify for weight-loss drugs and ${Math.round(100 * wf.diabetes)}% have diabetes.${wf.national && pick.state !== 'US' ? ' Too few people in this industry were surveyed there, so ages come from the whole country.' : ''}${Object.keys(fixed).length ? ' This includes the numbers you changed.' : ''}`;
  const n = Math.round((100 * m.inside[YEARS - 1]) / pick.size);
  $('#t-crowd').textContent = `By year five, ${n < 1 ? 'fewer than 1' : `about ${n}`} in 100 employees ${inside}`;
  crowd(n); bars(m);
  $('#t-dots').textContent = `It saves money in ${some(r.saves)} of futures`; dots(r, $('#dots'));
  if (knobs) {
    const top = drivers(s, wf, inputs, fixed).slice(0, 4);
    $('#knobs').innerHTML = top.map((p) => { const a = Math.min(p.low, p.high), b = Math.max(p.low, p.high); return `<label><span>${PLAIN[p.key] ?? p.label}</span><output></output><input type="range" data-k="${p.key}" min="${a}" max="${b}" step="${(b - a) / 100}" value="${fixed[p.key] ?? p.mid}"><small class="soft">${/^assumed/.test(p.status) ? 'My assumption, not a measured number.' : p.source}</small></label>`; }).join('') + '<button class="link reset">Put my numbers back</button>';
    document.querySelectorAll('#knobs label').forEach((l, i) => { l.p = top[i]; });
  }
  for (const l of document.querySelectorAll('#knobs label')) $('output', l).textContent = show(l.p, fixed[l.p.key] ?? l.p.mid);
  $('.reset').hidden = !Object.keys(fixed).length;
}
function crowd(n) { // 100 people, 20 to a row
  const c = $('#crowd'), { g, w, h } = fit(c), cw = w / 20, ch = h / 5, s = Math.min(cw * 0.34, ch * 0.2);
  g.lineWidth = 1;
  for (let i = 0; i < 100; i++) {
    const x = ((i % 20) + 0.5) * cw, y = Math.floor(i / 20) * ch + s + 3, on = (i * 37) % 100 < n;
    g.strokeStyle = on ? ACCENT : FAINT; g.fillStyle = ACCENT;
    const part = () => (on ? g.fill() : g.stroke());
    g.beginPath(); g.arc(x, y, s * 0.72, 0, 7); part();
    g.beginPath(); g.moveTo(x - s, y + s * 3.3); g.lineTo(x - s, y + s * 2); g.arc(x, y + s * 2, s, Math.PI, 0); g.lineTo(x + s, y + s * 3.3); g.closePath(); part();
  }
  c.setAttribute('aria-label', `${n} of 100 people`);
}
function bars(m) { // two hatched bars for each year
  const c = $('#bars'), { g, w, h } = fit(c), line = pen(g, 7), G = h - 24, rows = m.program.map((p, t) => [(p + m.drug[t]) / pick.size, -m.medical[t] / pick.size]), max = Math.max(1, ...rows.flat()), cw = w / rows.length, bw = cw * 0.36;
  g.textAlign = 'center';
  rows.forEach((r, t) => {
    r.forEach((v, k) => {
      const x = cw * t + cw * 0.12 + k * (bw + 3), y = G - (Math.max(0, v) / max) * (G - 24), color = k ? ACCENT : INK;
      line(x, G, x, y, color); line(x + bw, G, x + bw, y, color); line(x, y, x + bw, y, color);
      for (let q = y + 5; q < G; q += 5) line(x, q, x + bw, q - 4, color, 0.8);
      g.fillStyle = color; g.font = '400 14px Newsreader, Georgia, serif'; g.fillText(`${v < -0.5 ? '−' : ''}$${whole(v)}`, x + bw / 2, y - 6);
    });
    g.fillStyle = '#696357'; g.font = '400 15px Newsreader, Georgia, serif'; g.fillText(`Year ${t + 1}`, cw * (t + 0.5), h - 4);
  });
  line(0, G, w, G, INK, 1.3);
  c.setAttribute('aria-label', rows.map((r, t) => `Year ${t + 1}: $${whole(r[0])} spent, ${r[1] < 0 ? 'minus ' : ''}$${whole(r[1])} came back`).join('. '));
}
function dots(r, svg) {
  const W = Math.max(260, svg.clientWidth), H = 220, bins = Math.floor(W / 11), vals = Array.from(r.totals, (v) => v / r.unit).sort((a, b) => a - b).filter((_, i) => i % 10 === 5);
  const lo = Math.min(-2, vals[0]), hi = Math.max(2, vals.at(-1)), n = new Array(bins + 1).fill(0), at = vals.map((v) => { const b = Math.round(((v - lo) / (hi - lo)) * (bins - 1)); return [b, n[b]++, v]; });
  const gap = Math.min(10.5, (H - 54) / Math.max(...n)), px = (v) => 6 + ((v - lo) / (hi - lo)) * (W - 12), zero = px(0), left = zero > 110;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.setAttribute('aria-label', `${vals.filter((v) => v < 0).length} of ${vals.length} dots save money`);
  svg.innerHTML = at.map(([b, k, v]) => `<circle cx="${6 + (b / (bins - 1)) * (W - 12)}" cy="${H - 28 - k * gap}" r="${Math.min(3.7, gap / 2 - .4)}" fill="${v < 0 ? '#1f6b52' : '#23211d'}"/>`).join('')
    + `<path d="M${zero} 0V${H - 20}" stroke="#23211d" stroke-width="1.2"/><text x="${zero + 7}" y="13">costs more</text>${left ? `<text x="${zero - 7}" y="13" text-anchor="end">saves</text>` : ''}`
    + `<text x="${zero}" y="${H - 3}" text-anchor="${zero < 20 ? 'start' : 'middle'}">$0</text><text x="${W - 2}" y="${H - 3}" text-anchor="end">$${hi.toFixed(0)} a month each</text>`;
}

/* ---------------------------------------------------------------- all nine */
function setupAll() {
  $('#all').innerHTML = `<h2>Which one costs the least?</h2><p class="lead">What each program costs per employee, every month, after the savings. Click one to look closer.</p><div id="rows"></div>`;
  $('#rows').onclick = (e) => { const b = e.target.closest('button'); if (b) { choose(b.dataset.s); $('#closer').scrollIntoView(); } };
}
function all() {
  const list = Object.keys(PROGRAMS).map((s) => [s, results[s].pepm]).sort((a, b) => a[1] - b[1]), max = Math.max(1, ...list.map(([, v]) => Math.abs(v)));
  $('#rows').innerHTML = list.map(([s, v]) => `<button class="row" data-s="${s}" aria-pressed="${s === pick.program}"><span>${PROGRAMS[s][0]}</span><span class="track"><i class="${v < TIE ? 'good' : ''}" style="width:${Math.abs(v) < TIE ? 0 : (100 * Math.abs(v)) / max}%"></i><b class="${v < TIE ? 'green' : ''}">${amount(v)}</b></span></button>`).join('');
}

/* ---------------------------------------------------------------- why they look better than they are */
const STEPS = [[2231, 'comparing everyone who exercises with everyone who doesn’t'], [1978, 'with the same age, sex, race, income, region and year'], [1449, 'and the same weight, smoking and illnesses'], [790, 'and the same self-rated health and past medical bills'], [730, 'is my best estimate, from two methods together. It could be anywhere from $228 to $1,144']];
function setupWhy() {
  $('#why').innerHTML = `<h2>People who exercise cost less. That doesn’t mean the gym did it.</h2>
    <p class="lead">People who exercise also tend to be healthier to begin with. I compared 19,045 working adults, and here is how much less the active ones cost in a year, as the comparison gets fairer. Each stroke is $10.</p>
    ${STEPS.map(([v, t]) => `<div class="sum"><canvas></canvas><p><b>$${v.toLocaleString('en-US')}</b> ${t}</p></div>`).join('')}
    <div class="three">
      <div><h3>Healthy people sign up</h3><p>Two thirds of the gap goes away once you compare similar people. What’s left may still be partly the same effect, so I treat it as the most that getting active could save.</p></div>
      <div><h3>A real experiment agrees</h3><p>In the Illinois Workplace Wellness Study, people who joined cost $137 a month less. The researchers had offered the program at random, and using that random draw, the difference was $18 more. That’s too close to zero to call.</p></div>
      <div><h3>Past bills miss people</h3><p>Black, Hispanic and lower-income employees spent less than others with the same health needs. A program aimed at the most expensive employees would pass over many of them.</p></div>
    </div>`;
  document.querySelectorAll('.sum canvas').forEach((c, i) => watch(c, () => tally(c, Math.round(STEPS[i][0] / 10), 223, i === 4 ? ACCENT : INK, i + 2)));
}

/* ---------------------------------------------------------------- how it works */
function setupHow() {
  const kinds = inputs.filter((p) => !p.group.startsWith('Non-medical'));
  $('#how').innerHTML = `<h2>How I built it</h2>
    <div class="three">
      <div><h3>The people</h3><p>Ages come from the Census, by state and industry. Weight and diabetes come from a CDC survey. Medical costs come from a federal survey of 6,176 adults with employer insurance.</p></div>
      <div><h3>The futures</h3><p>Each run draws every uncertain number from its likely range and follows the company for five years. When someone quits, their future savings leave with them, which is a big reason prevention pays back slowly.</p></div>
      <div><h3>The gaps</h3><p>I count medical and drug bills only, not sick days, morale or hiring. Better health can be worth paying for even when it doesn’t cut the bill. How many people start weight-loss drugs is my own assumption, and it matters a lot.</p></div>
    </div>
    <details><summary>All ${kinds.length} numbers behind it</summary><div class="scroll"><table><thead><tr><th>Input</th><th>Low</th><th>Middle</th><th>High</th><th>Where it comes from</th></tr></thead><tbody>${ranges(kinds, company()).map((p) => `<tr><td>${p.label}</td><td>${show(p, p.low)}</td><td>${show(p, p.mid)}</td><td>${show(p, p.high)}</td><td>${p.source.startsWith('No source') ? 'My assumption' : p.source}</td></tr>`).join('')}</tbody></table></div></details>
    <p class="end"><a href="${REPO}">Code, reports and sources on GitHub</a><br>Money is in 2025 dollars. This is about groups, not any one person, and it isn’t medical advice.</p>`;
}

Promise.all(['workforces', 'inputs'].map(load)).then(([w, d]) => {
  work = w; inputs = d.inputs;
  setup(); setupWhy(); setupHow();
  for (const id of ['#crowd', '#bars', '#dots']) watch($(id), () => closer(false));
  document.fonts?.ready.then(() => closer(false));
}).catch((e) => { console.error(e); $('#read').textContent = 'This page could not load its data. Please refresh and try again.'; });
