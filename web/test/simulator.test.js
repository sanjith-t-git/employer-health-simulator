import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { run, simulate, drivers, triangular, random } from '../src/simulator.js';

const read = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url)));
const { fields, industries, rows } = read('../public/data/workforces.json'), { inputs, strategies } = read('../public/data/inputs.json');
const { cases, texas } = read('./cases.json');
const workforce = (state, industry, size) => ({ size, ...Object.fromEntries(fields.map((f, i) => [f, rows[state][industry][i]])) });

test('every strategy matches Python to the cent', () => {
  assert.equal(cases.length, 108);
  for (const c of cases) {
    const r = run(c.strategy, workforce(c.state, c.industry, c.size), c.values);
    for (const k of ['program', 'drug', 'medical', 'net']) c[k].forEach((x, t) => assert.ok(Math.abs(x - r[k][t]) < 0.01, `${c.strategy} ${k} year ${t + 1}: ${x} vs ${r[k][t]}`));
  }
});
test('2,000 random futures agree with the published Texas results', () => {
  const wf = workforce('TX', 'All industries', 1000);
  for (const p of texas) {
    const s = simulate(p.strategy, wf, inputs, { runs: 4000 }), width = (p.p95 - p.p5) / s.unit;
    assert.ok(Math.abs(s.pepm - p.pepm) < 0.05 * width, `${p.strategy} average ${s.pepm} vs ${p.pepm}`);
    assert.ok(Math.abs(s.low - p.p5 / s.unit) < 0.08 * width && Math.abs(s.high - p.p95 / s.unit) < 0.08 * width, `${p.strategy} range`);
    assert.ok(Math.abs(s.saves - p.prob_saves) < 0.04, `${p.strategy} chance ${s.saves} vs ${p.prob_saves}`);
  }
});
test('every workforce and strategy gives usable numbers', () => {
  for (const st in rows) for (const ind of industries) for (const s in strategies) {
    const v = Object.fromEntries(inputs.map((p) => [p.key, p.mid])); v.turnover = 0.3;
    const wf = workforce(st, ind, 500), r = run(s, wf, v);
    assert.ok(r.net.every(Number.isFinite) && r.inside.every((n) => n >= 0 && n <= 1000.001), `${st} ${ind} ${s}`);
  }
});
test('draws stay in range, and the biggest driver of GLP-1 cost is uptake', () => {
  const rnd = random(2), p = { low: 2, mid: 3, high: 9 };
  for (let i = 0; i < 2000; i++) { const x = triangular(p, rnd); assert.ok(x >= 2 && x <= 9); }
  assert.equal(drivers('GLP-1: all eligible', workforce('TX', 'All industries', 1000), inputs)[0].key, 'glp_start');
});
