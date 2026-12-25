// One dollar as 100 pen lines, a cent each. Lines that come back in lower medical bills rise to
// the right; the rest drop to the ground. Past $1, extra lines join along the way.
import { INK, ACCENT, fit, animate, still } from './ink.js';
const ease = (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2), LINES = 170;

export function createFlow(canvas, marks) {
  let cents = 0, before = null, mix = 1, drawn = 0, stop = () => {}, raf = 0;
  const shape = (i, n, W, H) => { // where line i goes when n cents come back
    const phone = W < 700, x0 = phone ? 16 : W * 0.0445, xe = W * (phone ? 0.7 : 0.815), start = H * (phone ? 0.42 : 0.6), gap = H * 0.0028, y0 = start + Math.min(i, 99) * gap;
    if (i < n) {
      const s = Math.min(H * 0.0038, (H * 0.36) / n), y1 = H * (phone ? 0.27 : 0.4) + (i - (n - 1) / 2) * s;
      return { p: [x0, y0, x0 + (xe - x0) * 0.62, y0, x0 + (xe - x0) * 0.62, y1, xe, y1], c: 1 };
    }
    const k = (i - n) / Math.max(1, 99 - n), x1 = W * (phone ? 0.3 : 0.37) + k * W * (phone ? 0.42 : 0.38), y1 = H * 0.94;
    return { p: [x0, y0, x0 + (x1 - x0) * 0.55, y0, x1 - W * 0.05, y0 + H * 0.02, x1, y1], c: 0 };
  };
  const at = (p, t) => { const u = 1 - t; return [0, 1].map((k) => u ** 3 * p[k] + 3 * u * u * t * p[2 + k] + 3 * u * t * t * p[4 + k] + t ** 3 * p[6 + k]); };
  function draw(time = 0) {
    const { g, w: W, h: H } = fit(canvas), total = Math.max(100, cents, before ?? 0), dots = [];
    for (let i = 0; i < Math.min(LINES, total); i++) {
      const b = shape(i, cents, W, H), a = before == null ? b : shape(i, before, W, H), k = ease(Math.min(1, Math.max(0, mix * 1.5 - (i / total) * 0.5)));
      const extra = i >= 100, shown = !extra ? 1 : (i < cents ? k : 0) + (before != null && i < before ? 1 - k : 0);
      if (extra && shown < 0.02) continue;
      const p = b.p.map((v, n) => a.p[n] + (v - a.p[n]) * k), back = k > 0.5 ? b.c : a.c, from = extra ? 0.12 + (0.4 * (i - 99)) / (total - 99) : 0, to = from + (1 - from) * Math.min(1, drawn);
      g.strokeStyle = back ? ACCENT : INK; g.globalAlpha = (back ? 1 : 0.75) * Math.min(1, shown); g.lineWidth = W < 700 ? 0.7 : 1;
      g.beginPath(); for (let s = 0; s <= 36; s++) { const [x, y] = at(p, from + ((to - from) * s) / 36); s ? g.lineTo(x, y) : g.moveTo(x, y); } g.stroke();
      if (!back && drawn >= 1) { g.fillStyle = INK; g.beginPath(); g.arc(p[6], p[7] + 3, W < 700 ? 1.2 : 1.9, 0, 7); g.fill(); }
      if (time && drawn >= 1 && i % 4 === 1) dots.push([p, back, from]);
    }
    g.globalAlpha = 1;
    dots.forEach(([p, back, from], n) => { const t = from + (1 - from) * ((time / 9000 + n * 0.381966) % 1), [x, y] = at(p, t); g.fillStyle = back ? ACCENT : INK; g.beginPath(); g.arc(x, y, 2.3, 0, 7); g.fill(); });
    const phone = W < 700, mid = H * (phone ? 0.27 : 0.4), tall = Math.min(H * 0.0038 * cents, H * 0.36) / 2 + 3, xe = W * (phone ? 0.7 : 0.815) + 10;
    if (cents > 0 && drawn >= 1 && mix >= 1) { g.strokeStyle = ACCENT; g.lineWidth = 1.3; g.beginPath(); g.moveTo(xe, mid - tall); g.lineTo(xe, mid + tall); g.stroke(); }
    const put = (e, x, y) => { e.style.transform = `translate(${x}px, ${y}px)`; };
    put(marks.back, xe + (phone ? 6 : 16), mid - marks.back.offsetHeight / 2); put(marks.gone, W * (phone ? 0.75 : 0.785), H * 0.95 - marks.gone.offsetHeight); put(marks.spent, phone ? 16 : W * 0.0445, H * (phone ? 0.42 : 0.6) + H * 0.28 + 8);
  }
  let seen = true, last = 0;
  new IntersectionObserver(([e]) => { seen = e.isIntersecting; }).observe(canvas);
  const loop = (t) => { raf = requestAnimationFrame(loop); if (seen && drawn >= 1 && mix >= 1 && t - last > 30) { last = t; draw(t); } };
  if (!still()) raf = requestAnimationFrame(loop);
  new ResizeObserver(() => draw()).observe(canvas);
  return {
    /** n: whole cents that come back for each dollar. */
    show(n) {
      n = Math.max(0, Math.min(LINES, n)); if (n === cents && drawn) return;
      stop();
      if (!drawn) { cents = n; stop = animate(1700, (t) => { drawn = t; draw(); }); return; }
      drawn = 1; before = cents; cents = n; mix = 0; stop = animate(1100, (t) => { mix = t; draw(); if (t === 1) before = null; });
    },
  };
}
