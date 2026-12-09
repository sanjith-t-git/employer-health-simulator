"""Employer Health Strategy Simulator: Streamlit dashboard. Run: .venv/bin/streamlit run app/app.py"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import altair as alt, numpy as np, pandas as pd, streamlit as st
import simulator as S, workforce as W

st.set_page_config(page_title="Employer Health Strategy Simulator", layout="wide")
BLUE, ORANGE, AQUA, YELLOW, GRAY = "#257de0", "#f47230", "#00b894", "#f2a600", "#8c8c8c"


@st.cache_data
def tables():
    return W.load()


@st.cache_data(show_spinner="Running simulations...")
def simulate(state, industry, size, age_mix, runs, years, discount, nonmed, delay, fixed_items, seed):
    T = tables(); _, wf = W.employer(state, industry, size, list(age_mix) if age_mix else None, T)
    out, ps, _ = S.compare(wf, T["const"], runs=runs, years=years, discount=discount, nonmedical=nonmed, seed=seed, fixed=dict(fixed_items), delay=delay)
    return wf, {k: (res, sm, be) for k, (res, sm, be) in out.items()}


T = tables()
money = lambda x: f"-${-x:,.0f}" if x < 0 else f"${x:,.0f}"

# ---------------- sidebar: the employer ----------------
with st.sidebar:
    st.header("Workforce")
    mode = st.radio("Start from", list(W.PRESETS) + ["Custom"], index=2)
    if mode == "Custom":
        states = ["US"] + sorted(W.STATES.values()); inds = list(W.JOLTS)[:-1]
        state = st.selectbox("State", states, index=states.index("TX"))
        industry = st.selectbox("Industry", inds)
        size = st.number_input("Employees on the plan", 50, 100_000, 500, step=50)
        if st.checkbox("Set my own age mix"):
            a = [st.slider(f"Age {b} (%)", 0, 100, d) for b, d in zip(W.AGES, [30, 25, 25, 20])]
            age_mix = tuple(x / max(sum(a), 1) for x in a)
        else:
            age_mix = None
    else:
        p = W.PRESETS[mode]; state, industry, size = p["state"], p["industry"], p["size"]; age_mix = tuple(p["age_mix"]) if p["age_mix"] else None
        st.caption(p["note"])
    st.header("Simulation")
    years = st.select_slider("Years", [1, 2, 3, 4, 5], 5)
    discount = st.slider("Discount rate (%/year)", 0.0, 7.0, 0.0, .5) / 100
    nonmed = st.toggle("Include sick days (assumed values)", False)
    delay = st.select_slider("GLP-1 savings start in drug year", [1, 2, 3], 2, help="Assumed. 2 = savings begin in a person's second year on the drug.") - 1
    runs = st.select_slider("Runs", [500, 1000, 2000, 5000], 2000)

ps_all = S.params(T["const"], W.employer(state, industry, size, list(age_mix) if age_mix else None, T)[1])
fixed = st.session_state.get("fixed", {})
wf, out = simulate(state, industry, size, age_mix, runs, years, discount, nonmed, delay, tuple(sorted(fixed.items())), 0)

st.title("Employer Health Strategy Simulator")
st.caption("Group-level cost planning from public survey data and published trials. Not advice about any individual. "
           "Positive numbers are extra cost to the employer's health plan compared with doing nothing; negative numbers are savings. 2025 dollars.")
if fixed:
    st.info(f"{len(fixed)} input(s) pinned on the Assumptions tab. Results reflect them.")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Compare strategies", "One strategy", "Workforce", "Assumptions and sources", "Method and limits"])

# ---------------- compare ----------------
with tab1:
    rows = []
    for s, (res, sm, be) in out.items():
        r = sm.iloc[-1]; rows.append(dict(Strategy=s, mean=r["mean"], p5=r.p5, p95=r.p95, pepm=r.pepm, saves=r.prob_saves))
    df = pd.DataFrame(rows).sort_values("pepm")
    best = df.iloc[0]
    c1, c2, c3 = st.columns(3)
    c1.markdown(f"<div style='font-size:.9rem'>Lowest average {years}-year cost</div><div style='font-size:1.6rem;font-weight:600;line-height:1.25'>{best.Strategy}</div>"
                f"<div style='color:#666'>{money(best['mean'])} in total</div>", unsafe_allow_html=True)
    c2.metric("Chance it saves money", f"{best.saves:.0%}")
    if .3 < best.saves < .7:
        c2.caption("Close to a coin flip: not clearly better than doing nothing.")
    c3.metric("Eligible for GLP-1 coverage", f"{wf['share_glp1_elig'] * wf['size']:,.0f} / {wf['size']:,}")
    c3.caption(f"{wf['share_glp1_elig']:.0%} of employees qualify. Eligible is not the same as using the drug.")
    df["lo_pepm"] = df.p5 / wf["size"] / (12 * years); df["hi_pepm"] = df.p95 / wf["size"] / (12 * years)
    base = alt.Chart(df).encode(y=alt.Y("Strategy:N", sort=list(df.Strategy), title=None, axis=alt.Axis(labelLimit=320)))
    chart = (base.mark_rule(strokeWidth=2, color=BLUE, opacity=.45).encode(x=alt.X("lo_pepm:Q", title=f"Extra cost per employee per month over {years} year(s) ($)"), x2="hi_pepm:Q")
             + base.mark_circle(size=110, color=BLUE, stroke="white", strokeWidth=2, opacity=1).encode(
                 x="pepm:Q", tooltip=[alt.Tooltip("Strategy:N"), alt.Tooltip("pepm:Q", title="Average $ PEPM", format=",.2f"),
                                      alt.Tooltip("mean:Q", title=f"{years}-year total $", format=",.0f"), alt.Tooltip("p5:Q", title="5th percentile $", format=",.0f"),
                                      alt.Tooltip("p95:Q", title="95th percentile $", format=",.0f"), alt.Tooltip("saves:Q", title="Chance of saving", format=".0%")])
             + alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=GRAY).encode(x="x:Q"))
    st.altair_chart(chart.properties(height=360, title="Simulated outcomes: dot = average, line = middle 90% of runs"), width="stretch")
    show = df.assign(**{f"{years}-year average": df["mean"].map(money), "5th-95th percentile": [f"{money(a)} to {money(b)}" for a, b in zip(df.p5, df.p95)],
                        "Per employee per month": df.pepm.map(lambda x: f"-${-x:,.2f}" if x < 0 else f"${x:,.2f}"), "Chance of saving": df.saves.map("{:.0%}".format)})
    st.dataframe(show[["Strategy", f"{years}-year average", "5th-95th percentile", "Per employee per month", "Chance of saving"]], hide_index=True, width="stretch")
    st.caption("Wellness program effects come from two randomized trials that found no significant savings, so its range is wide and centred near zero. "
               "Gym and coaching effects use this project's selection-bias study as a ceiling.")

# ---------------- one strategy ----------------
with tab2:
    s = st.selectbox("Strategy", list(S.STRATEGIES)); st.caption(S.STRATEGIES[s])
    res, sm, be = out[s]
    parts = pd.DataFrame([dict(Year=y + 1, Part=k.capitalize(), Dollars=res[k][:, y].mean()) for y in range(years) for k in ["program", "drug", "medical", "nonmedical"] if res[k].any()])
    colors = alt.Scale(domain=["Program", "Drug", "Medical", "Nonmedical"], range=[BLUE, ORANGE, AQUA, YELLOW])
    st.altair_chart(alt.Chart(parts).mark_bar(cornerRadius=3, stroke="white", strokeWidth=2).encode(
        x=alt.X("Year:O", axis=alt.Axis(labelAngle=0)), y=alt.Y("sum(Dollars):Q", title="Average $ in the year (savings below 0)"), color=alt.Color("Part:N", scale=colors, title=None),
        tooltip=["Year", "Part", alt.Tooltip("Dollars:Q", format=",.0f")]).properties(height=300, title="Where the money goes, by year (simulated averages)"), width="stretch")
    cum = np.cumsum(res["net"], 1)
    band = pd.DataFrame(dict(Year=np.arange(1, years + 1), p5=np.percentile(cum, 5, 0), p50=np.median(cum, 0), p95=np.percentile(cum, 95, 0)))
    st.altair_chart((alt.Chart(band).mark_area(opacity=.2, color=BLUE).encode(x=alt.X("Year:O", axis=alt.Axis(labelAngle=0)), y=alt.Y("p5:Q", title="Cumulative $"), y2="p95:Q")
                     + alt.Chart(band).mark_line(color=BLUE, strokeWidth=2, point=True).encode(x="Year:O", y="p50:Q", tooltip=[alt.Tooltip("p50:Q", title="Median $", format=",.0f"),
                                                                                                          alt.Tooltip("p5:Q", format=",.0f"), alt.Tooltip("p95:Q", format=",.0f")])
                     + alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=GRAY).encode(y="y:Q")).properties(height=260, title="Cumulative result: median and middle 90% of runs"), width="stretch")
    st.write((f"**Break-even:** the average result is below zero from year {be['break_even_year']} on." if be["break_even_year"]
              else f"**Break-even:** the average result does not break even within {years} year(s).")
             + f" {be['prob_saves_final']:.0%} of runs end ahead of doing nothing.")
    base_v, tor = S.tornado(s, wf, ps_all, years, discount, nonmed, delay, fixed)
    st.subheader("Which assumptions change the answer most")
    st.caption(f"Each input moved to its low and high value with the others at their middle. Middle-case {years}-year result: {money(base_v)}.")
    tshow = tor.head(8).assign(Low=lambda d: d.at_low.map(money), High=lambda d: d.at_high.map(money), Swing=lambda d: d.swing.map(money))
    st.dataframe(tshow[["label", "status", "Low", "High", "Swing"]].rename(columns=dict(label="Input", status="Status")), hide_index=True, width="stretch")

# ---------------- workforce ----------------
with tab3:
    cells, wf2 = W.employer(state, industry, size, list(age_mix) if age_mix else None, T)
    a, b, c, d = st.columns(4)
    a.metric("Average age", f"{wf2['mean_age']:.0f}"); b.metric("BMI 30+", f"{wf2['obese']:.0%}"); c.metric("Diabetes", f"{wf2['diabetes']:.0%}")
    d.metric("Predicted plan cost / person / yr", money(wf2["cost_per_person"] * T["const"]["plan_paid_share"]))
    g = cells.groupby(["age", "bmi"], as_index=False).people.sum()
    st.altair_chart(alt.Chart(g).mark_bar(cornerRadius=3, stroke="white", strokeWidth=2).encode(
        x=alt.X("age:N", title="Age", axis=alt.Axis(labelAngle=0)), y=alt.Y("people:Q", title="Employees"), color=alt.Color("bmi:N", sort=W.BMIS, title="BMI",
        scale=alt.Scale(domain=W.BMIS, range=["#b6d5f8", "#6aabf1", "#2370cd", "#0e3d7e"])), order=alt.Order("bmi:N"),
        tooltip=["age", "bmi", alt.Tooltip("people:Q", format=",.0f")]).properties(height=280, title="Synthetic workforce by age and BMI"), width="stretch")
    st.markdown(f"""
- **Age and sex mix:** {wf2['source']}
- **BMI and diabetes:** {wf2['health_source']}
- **Costs and other traits:** MEPS panels 23, 25 and 27 ({T['const']['donors']:,} employer-insured adults with measured BMI), predicted by the project's cost model and rescaled to the latest test year
- **Eligible for GLP-1 coverage:** {wf2['share_glp1_elig']:.0%} all-eligible rule, {wf2['share_glp1_highrisk']:.0%} higher-risk rule; **diabetes prevention:** {wf2['share_dpp_elig']:.0%} have BMI 25+ without diabetes
- **Turnover:** at most {wf2['turnover_upper']:.0%} a year (BLS JOLTS 2025, {industry if industry in set(T['turnover'].industry) else 'all industries'})

The workforce is built from population averages; it is a plausible group, not anyone's real employees.""")

# ---------------- assumptions ----------------
with tab4:
    st.write("Every input, its range and where it comes from. **Status:** *sourced* = read in a published study; *measured* = from public data; "
             "*modeled* = from this project's analysis; *assumed* = no source, a judgment you can change. Runs draw each input from a triangular distribution between low and high.")
    nice = lambda x: f"{x:,.0f}" if abs(x) >= 100 else f"{x:.3g}"
    tab = pd.DataFrame([dict(Input=p.label, Low=nice(p.low), Middle=nice(p.mid), High=nice(p.high), Unit=p.unit, Status=p.status, Group=p.group, Source=p.source) for p in ps_all])
    st.dataframe(tab, hide_index=True, width="stretch", height=520)
    st.subheader("Pin an input")
    keys = {p.label: p for p in ps_all}; pick = st.selectbox("Input", list(keys)); p = keys[pick]
    lo, hi = sorted([p.low, p.high]); val = st.slider(f"{pick} ({p.unit})", float(min(lo, hi)), float(max(lo, hi)) if hi > lo else float(lo) + 1, float(fixed.get(p.key, p.mid)))
    c1, c2 = st.columns(2)
    if c1.button("Pin this value"):
        st.session_state["fixed"] = {**fixed, p.key: val}; st.rerun()
    if c2.button("Clear all pins"):
        st.session_state["fixed"] = {}; st.rerun()
    ev = pd.read_csv(ROOT / "data/evidence/effect_sizes.csv")
    with st.expander("Full evidence table (43 rows, with links and page locations)"):
        st.dataframe(ev, hide_index=True, width="stretch")

# ---------------- method ----------------
with tab5:
    st.markdown((ROOT / "app/method.md").read_text())
