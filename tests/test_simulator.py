import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pytest
import simulator as S

WF = dict(size=1000, share_glp1_elig=.4, share_glp1_highrisk=.2, share_dpp_elig=.6, turnover_upper=.3)
CONST = dict(plan_paid_share=.8, diabetes_excess=dict(low=6000, mid=7500, high=9000))


def mid(**over):
    v = {p.key: np.array([float(p.mid)]) for p in S.params(CONST, WF)}
    v.update({k: np.array([float(x)]) for k, x in over.items()}); return v


def net(s, years=5, **over):
    return S.run(s, WF, mid(**over), years=years, stochastic=False)


def test_glp1_first_year_cost_by_hand():
    v = mid(turnover=0); r = S.run("GLP-1: all eligible", WF, v, years=1, stochastic=False)
    starters = 1000 * .4 * v["glp_start"][0]; p1 = v["glp_persist1"][0]
    want = (starters * p1 + starters * (1 - p1) * v["glp_stop_frac"][0]) * v["glp_price"][0] * v["drug_share"][0]
    assert r["drug"][0, 0] == pytest.approx(want) and r["medical"][0, 0] == 0


def test_time_limited_never_costs_more():
    assert net("GLP-1: time-limited (2 years)")["drug"].sum() <= net("GLP-1: all eligible")["drug"].sum()


def test_higher_risk_has_fewer_users_than_all():
    assert net("GLP-1: higher-risk only")["drug"].sum() < net("GLP-1: all eligible")["drug"].sum()


def test_turnover_shrinks_savings_that_follow_people():
    lo = net("Diabetes prevention program", turnover=0)["medical"].sum(); hi = net("Diabetes prevention program", turnover=.5)["medical"].sum()
    assert lo < hi <= 0       # savings are negative; more turnover = smaller savings


def test_zero_effect_wellness_costs_exactly_the_program():
    r = net("Gym subsidy", active_effect=0)
    assert r["medical"].sum() == 0 and r["net"].sum() == pytest.approx(r["program"].sum())


def test_price_raises_cost():
    assert net("GLP-1: all eligible", glp_price=8000)["net"].sum() > net("GLP-1: all eligible", glp_price=5000)["net"].sum()


def test_discount_lowers_later_years_only():
    a = S.run("GLP-1: all eligible", WF, mid(), years=3, stochastic=False); b = S.run("GLP-1: all eligible", WF, mid(), years=3, stochastic=False, discount=.03)
    assert b["net"][0, 0] == pytest.approx(a["net"][0, 0]) and b["net"][0, 2] < a["net"][0, 2]


def test_monte_carlo_mean_close_to_expected():
    ps = S.params(CONST, WF); v = S.draw(ps, 4000, np.random.default_rng(0), fixed={p.key: p.mid for p in ps})
    sto = S.run("GLP-1: all eligible", WF, v, stochastic=True, rng=np.random.default_rng(1))["net"].sum(1).mean()
    exp = net("GLP-1: all eligible")["net"].sum()
    assert abs(sto / exp - 1) < .02


def test_tornado_pins_fixed_inputs():
    ps = S.params(CONST, WF); _, t = S.tornado("GLP-1: all eligible", WF, ps, fixed={"glp_price": 6000})
    assert "glp_price" not in set(t.key)


def test_gym_depends_on_workforce_activity_and_cost():
    v = mid()
    a = S.run("Gym subsidy", {**WF, "active": .3, "cost_ratio": 1.2}, v, stochastic=False)["medical"].sum()
    b = S.run("Gym subsidy", {**WF, "active": .7, "cost_ratio": .8}, v, stochastic=False)["medical"].sum()
    assert a < b < 0      # less active, costlier workforce = larger savings


def test_break_even_uses_the_average_path():
    res = dict(net=np.array([[100., -300., 50.], [100., 100., -500.]]), program=np.zeros((2, 3)), drug=np.zeros((2, 3)), medical=np.zeros((2, 3)), nonmedical=np.zeros((2, 3)))
    _, be = S.summarize(res, dict(size=10), years=(3,))
    assert be["break_even_year"] == 3 and be["prob_saves_final"] == 1.0   # average cumulative path: 100, 0, -225
