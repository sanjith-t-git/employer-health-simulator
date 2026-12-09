"""Save the simulator's results for the three presets (5,000 runs each, default inputs)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import simulator as S, workforce as W
r, t = S.preset_results()
r.round(4).to_csv(W.ROOT / "data/tables/sim_presets.csv", index=False); t.round(1).to_csv(W.ROOT / "data/tables/sim_tornado.csv", index=False)
print(r[r.year == 5][["preset", "strategy", "mean", "p5", "p95", "pepm", "prob_saves"]].round(2).to_string())

# ---- figures for the report ----
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
FIG = W.ROOT / "reports/figures"; INK, MUTED, BLUE, ORANGE = "#191919", "#666666", "#257de0", "#f47230"
x = r[(r.preset == "Texas mixed workforce") & (r.year == 5)].sort_values("pepm")
fig, ax = plt.subplots(figsize=(8, 4.6)); y = range(len(x))
ax.hlines(y, x.p5 / 1000 / 60, x.p95 / 1000 / 60, color=BLUE, lw=2, alpha=.45)
ax.plot(x.pepm, y, "o", color=BLUE, ms=8, mec="white", mew=2)
ax.axvline(0, color=MUTED, lw=1); ax.set_yticks(list(y), x.strategy); ax.invert_yaxis()
ax.set_xlabel("Extra cost per employee per month over 5 years ($, 2025)  ·  below 0 = saves money")
ax.set_title("Simulated 5-year result, Texas mixed workforce (1,000 employees)\nDot = average of 5,000 runs; line = middle 90% of runs", loc="right", fontsize=10, color=INK)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.grid(axis="x", color="#e6e6e6"); ax.set_axisbelow(True); fig.tight_layout(); fig.savefig(FIG / "sim_compare_texas.png", dpi=150, bbox_inches="tight"); plt.close(fig)
tt = t[(t.preset == "Texas mixed workforce") & (t.strategy == "GLP-1: all eligible")].iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 3.4)); base = tt.expected_5yr.iloc[0] / 1e6; yy = range(len(tt))
for i, rr in zip(yy, tt.itertuples()):
    ax.barh(i, rr.at_low / 1e6 - base, left=base, color=BLUE, height=.55); ax.barh(i, rr.at_high / 1e6 - base, left=base, color=ORANGE, height=.55)
ax.axvline(base, color=INK, lw=1); ax.set_yticks(list(yy), [f"{l}  ({s})" for l, s in zip(tt.label, tt.status)], fontsize=8)
ax.set_xlabel("5-year extra cost ($ millions)"); ax.set_title(f"What moves the GLP-1 (all eligible) answer most, Texas preset\nBlue = input at its low value, orange = high; line = ${base:.2f}M with all inputs at middle", loc="right", fontsize=10)
for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(FIG / "sim_tornado_glp1.png", dpi=150, bbox_inches="tight"); plt.close(fig)
