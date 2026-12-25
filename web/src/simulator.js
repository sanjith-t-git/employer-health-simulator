// The strategy simulator from src/simulator.py, in the browser. Positive money = extra cost to the
// employer compared with doing nothing. test/simulator.test.js checks it against Python.

export const YEARS = 5;
const WELL = {
  'Wellness program': ['well_part', 'well_cost', null],
  'Gym subsidy': ['gym_part', 'gym_cost', 'gym_new'],
  'Coaching or trainer': ['coach_part', 'coach_cost', 'coach_new'],
};
const zeros = (n) => new Array(n).fill(0);

export function random(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
/** How many of n people say yes. Without a random source, the expected number. */
function people(n, p, rnd) {
  if (!rnd) return Math.max(0, n) * p;
  n = Math.round(Math.max(0, n)); p = Math.min(1, Math.max(0, p));
  if (!n || !p) return 0;
  if (p === 1) return n;
  const sd = Math.sqrt(n * p * (1 - p));
  if (n > 60 && sd > 3) { // close to a bell curve when the group is large
    const z = Math.sqrt(-2 * Math.log(1 - rnd())) * Math.cos(2 * Math.PI * rnd());
    return Math.min(n, Math.max(0, Math.round(n * p + sd * z)));
  }
  let k = 0;
  for (let i = 0; i < n; i++) if (rnd() < p) k++;
  return k;
}
/** One value between low and high, most often near the middle. */
export function triangular(p, rnd) {
  const lo = Math.min(p.low, p.high), hi = Math.max(p.low, p.high), m = Math.min(hi, Math.max(lo, p.mid));
  if (hi === lo) return lo;
  const u = rnd(), cut = (m - lo) / (hi - lo);
  return u < cut ? lo + Math.sqrt(u * (hi - lo) * (m - lo)) : hi - Math.sqrt((1 - u) * (hi - lo) * (hi - m));
}

/** One possible future: money by year, and how many people were in the program each year. */
export function run(strategy, wf, v, rnd = null, years = YEARS) {
  const program = zeros(years), drug = zeros(years), medical = zeros(years), inside = zeros(years);
  const N = wf.size, tau = v.turnover;
  if (WELL[strategy]) {
    const [part, cost, fresh] = WELL[strategy];
    for (let t = 0; t < years; t++) {
      const n = people(N, v[part], rnd);
      program[t] = n * v[cost]; inside[t] = n;
      const effect = fresh ? (1 - wf.active) * v.part_inactive * v[fresh] * v.active_effect * wf.cost_ratio : v.well_effect;
      medical[t] = n * effect * v.plan_share * (t === 0 ? 0.5 : 1);
    }
  }
  const mix = strategy.startsWith('Mix');
  if (mix || strategy === 'Diabetes prevention program') {
    const eligible = N * wf.share_dpp_elig * v.dpp_prediab;
    let done = 0, prevented = 0;
    for (let t = 0; t < years; t++) {
      done *= 1 - tau; prevented *= 1 - tau; // people who leave take the benefit with them
      const n = people(Math.max(eligible - done, 0), v.dpp_enroll / (t === 0 ? 1 : 2), rnd);
      program[t] += n * v.dpp_cost; done += n; inside[t] += done;
      prevented += done * v.dpp_incidence * v.dpp_rr;
      medical[t] -= prevented * v.diab_cost * v.diab_new_factor * v.plan_share;
    }
  }
  if (mix || strategy.startsWith('GLP-1')) {
    const high = mix || strategy.includes('higher-risk');
    const eligible = N * (high ? wf.share_glp1_highrisk : wf.share_glp1_elig);
    let start = v.glp_start, first = v.glp_persist1, extra = 0;
    if (strategy.includes('lifestyle')) { start *= v.lifestyle_uptake; first = Math.min(first + v.lifestyle_persist, 0.95); extra = 518; }
    const limit = strategy.includes('time-limited') ? 2 : 99;
    const offset = v.glp_offset * (v.glp_offset < 0 && high ? v.glp_hr_mult : 1);
    let on = zeros(years + 1), ever = 0; // on[k] = people in year k+1 on the drug
    for (let t = 0; t < years; t++) {
      on = on.map((n) => n * (1 - tau)); ever *= 1 - tau;
      const s = people(Math.max(eligible - ever, 0), start, rnd); ever += s;
      const stay = people(s, first, rnd);
      let spend = stay * v.glp_price + (s - stay) * v.glp_price * v.glp_stop_frac, users = 0;
      const next = zeros(years + 1); next[0] = stay;
      for (let k = 1; k <= years && k < limit; k++) {
        next[k] = k > 1 ? people(on[k - 1], v.glp_persist2, rnd) : on[k - 1];
        spend += next[k] * v.glp_price; users += next[k];
      }
      medical[t] += users * offset * v.plan_share;
      drug[t] += spend * v.drug_share; program[t] += s * extra;
      inside[t] += s + users;
      on = next;
    }
  }
  return { program, drug, medical, inside, net: program.map((p, t) => p + drug[t] + medical[t]) };
}

/** The inputs' ranges for one workforce, with any the visitor has changed. */
export const ranges = (inputs, wf) => inputs.map((p) => (p.key === 'turnover'
  ? { ...p, low: 0.5 * wf.turnover_upper, mid: 0.75 * wf.turnover_upper, high: wf.turnover_upper } : p));

/** Many possible futures, each with its own draw of every input. */
export function simulate(strategy, wf, inputs, { runs = 2000, seed = 1, fixed = {} } = {}) {
  const rnd = random(seed), ps = ranges(inputs, wf), totals = new Float64Array(runs);
  const mean = { program: zeros(YEARS), drug: zeros(YEARS), medical: zeros(YEARS), inside: zeros(YEARS) };
  for (let r = 0; r < runs; r++) {
    const v = {};
    for (const p of ps) { const x = triangular(p, rnd); v[p.key] = fixed[p.key] ?? x; }
    const out = run(strategy, wf, v, rnd);
    totals[r] = out.net.reduce((a, b) => a + b, 0);
    for (const k in mean) for (let t = 0; t < YEARS; t++) mean[k][t] += out[k][t] / runs;
  }
  const sorted = Float64Array.from(totals).sort(), at = (q) => sorted[Math.min(runs - 1, Math.floor(q * runs))];
  const unit = wf.size * 12 * YEARS; // per employee per month
  const avg = totals.reduce((a, b) => a + b, 0) / runs;
  return { mean, totals, pepm: avg / unit, low: at(0.05) / unit, high: at(0.95) / unit, saves: totals.filter((x) => x < 0).length / runs, unit };
}

/** The inputs that move the 5-year answer most, one at a time. */
export function drivers(strategy, wf, inputs, fixed = {}) {
  const ps = ranges(inputs, wf), mid = Object.fromEntries(ps.map((p) => [p.key, fixed[p.key] ?? p.mid]));
  const total = (v) => run(strategy, wf, v).net.reduce((a, b) => a + b, 0);
  return ps.map((p) => ({ ...p, swing: Math.abs(total({ ...mid, [p.key]: p.high }) - total({ ...mid, [p.key]: p.low })) }))
    .filter((p) => p.swing > 1e-6).sort((a, b) => b.swing - a.swing);
}
