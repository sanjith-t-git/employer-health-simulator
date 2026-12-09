"""Cost and high-cost models shared by training, SHAP and the simulator."""
import numpy as np, pandas as pd
import lightgbm as lgb
from sklearn.base import BaseEstimator, RegressorMixin, ClassifierMixin
from sklearn.impute import SimpleImputer
from sklearn.linear_model import GammaRegressor, LogisticRegression, TweedieRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

CONDITIONS = ["hypertension", "heart", "stroke", "emphysema", "high_cholesterol", "cancer", "diabetes", "arthritis", "asthma"]
MONEY = ["spend_base", "rx_spend", "inpatient_spend", "er_spend", "office_spend", "outpatient_spend"]
COUNTS = ["office_visits", "outpatient_visits", "er_visits", "hospital_stays", "rx_fills"]
# Race/ethnicity and income are deliberately absent: they are used only to audit (Step 4).
FEATURES = ["age", "female", "policyholder", "northeast", "midwest", "south", "active", "smoker",
            "self_rated_health", "mental_health", "n_conditions", *CONDITIONS, *MONEY, *COUNTS]


def design(X):
    """Linear models need help with skew and curves; trees do not."""
    Z = X.astype(float).copy()
    Z["age_sq"] = (Z["age"] - 40) ** 2 / 100
    Z["age_female"] = Z["age"] * Z["female"]
    if "bmi" in Z:
        Z["bmi_sq"] = (Z["bmi"] - 28) ** 2 / 100
    Z["any_spend_base"] = (Z["spend_base"] > 0).astype(float)
    for c in MONEY + COUNTS:
        Z[c] = np.log1p(Z[c])
    return Z


def prep():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler())


class AgeSexMean(BaseEstimator, RegressorMixin):
    def _key(self, X):
        return pd.cut(X["age"], [17, 24, 34, 44, 54, 64], labels=False) * 2 + X["female"]

    def fit(self, X, y, w):
        k = self._key(X).values
        self.means_ = {g: np.average(y[k == g], weights=w[k == g]) for g in np.unique(k)}
        return self

    def predict(self, X):
        return self._key(X).map(self.means_).values


class LastYear(BaseEstimator, RegressorMixin):
    def fit(self, X, y, w):
        return self

    def predict(self, X):
        return X["spend_base"].values


class TweedieGLM(BaseEstimator, RegressorMixin):
    def __init__(self, alpha=.1, power=1.5):
        self.alpha, self.power = alpha, power

    def fit(self, X, y, w):
        self.prep_ = prep().fit(design(X))
        self.scale_ = np.average(y, weights=w)
        self.m_ = TweedieRegressor(power=self.power, alpha=self.alpha, link="log", max_iter=2000).fit(self.prep_.transform(design(X)), y / self.scale_, w)
        return self

    def predict(self, X):
        return self.m_.predict(self.prep_.transform(design(X))) * self.scale_


class TwoPart(BaseEstimator, RegressorMixin):
    """P(any spending) x E(spending | any)."""
    def __init__(self, alpha=.1, C=.1):
        self.alpha, self.C = alpha, C

    def fit(self, X, y, w):
        self.prep_ = prep().fit(design(X)); Z = self.prep_.transform(design(X)); p = y > 0
        self.any_ = LogisticRegression(C=self.C, max_iter=2000).fit(Z, p, w)
        self.scale_ = np.average(y[p], weights=w[p])
        self.amt_ = GammaRegressor(alpha=self.alpha, max_iter=2000).fit(Z[p], y[p] / self.scale_, w[p])
        return self

    def predict(self, X):
        Z = self.prep_.transform(design(X))
        return self.any_.predict_proba(Z)[:, 1] * self.amt_.predict(Z) * self.scale_


LGB = dict(learning_rate=.03, subsample=.8, subsample_freq=1, colsample_bytree=.7, reg_lambda=5, random_state=0, n_jobs=4,
           deterministic=True, force_row_wise=True, verbose=-1)


class LGBCost(BaseEstimator, RegressorMixin):
    def __init__(self, n_estimators=200, num_leaves=7, min_child_samples=100, power=1.5):
        self.n_estimators, self.num_leaves, self.min_child_samples, self.power = n_estimators, num_leaves, min_child_samples, power

    def fit(self, X, y, w):
        self.m_ = lgb.LGBMRegressor(objective="tweedie", tweedie_variance_power=self.power, n_estimators=self.n_estimators,
                                    num_leaves=self.num_leaves, min_child_samples=self.min_child_samples, **LGB).fit(X.astype(float), y, sample_weight=w)
        return self

    def predict(self, X):
        return self.m_.predict(X.astype(float))


class LogitHigh(BaseEstimator, ClassifierMixin):
    def __init__(self, C=.1):
        self.C = C

    def fit(self, X, y, w):
        self.prep_ = prep().fit(design(X))
        self.m_ = LogisticRegression(C=self.C, max_iter=2000).fit(self.prep_.transform(design(X)), y, w)
        return self

    def score_(self, X):
        return self.m_.decision_function(self.prep_.transform(design(X)))


class LGBHigh(BaseEstimator, ClassifierMixin):
    def __init__(self, n_estimators=150, num_leaves=4, min_child_samples=100):
        self.n_estimators, self.num_leaves, self.min_child_samples = n_estimators, num_leaves, min_child_samples

    def fit(self, X, y, w):
        self.m_ = lgb.LGBMClassifier(n_estimators=self.n_estimators, num_leaves=self.num_leaves, min_child_samples=self.min_child_samples, **LGB).fit(X.astype(float), y, sample_weight=w)
        return self

    def score_(self, X):
        return self.m_.predict(X.astype(float), raw_score=True)


class LastYearScore(BaseEstimator, ClassifierMixin):
    def fit(self, X, y, w):
        return self

    def score_(self, X):
        return np.log1p(X["spend_base"].values)


class Calibrated(BaseEstimator):
    """Platt scaling fitted on out-of-panel scores, then applied to the model refitted on all training panels."""
    def __init__(self, model, platt):
        self.model, self.platt = model, platt

    def predict_proba1(self, X):
        return self.platt.predict_proba(self.model.score_(X).reshape(-1, 1))[:, 1]
