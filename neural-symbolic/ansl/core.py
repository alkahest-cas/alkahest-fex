"""Data sources, power-aware statistics and the fact ledger."""
import json
import numpy as np
from scipy.optimize import brentq
from scipy.stats import f as Fdist, ncf


# ---------------------------------------------------------------- samplers on [-1,1]^d
def iid(n, d, r):
    return r.uniform(-1, 1, (n, d))


def broad(n, d, r):
    """Every row i.i.d. from its own random Beta law, so pooled averages move."""
    a, b = np.exp(r.uniform(np.log(.2), np.log(5), (2, n, 1)))
    return 2*r.beta(a, b, (n, d)) - 1


class QuerySource:
    """Approach 1: the system chooses where to evaluate f, under a budget."""
    can_query = True
    no_power = False      # ablation: call anything that is not rejected 'supported'

    def __init__(self, fn, d, sigma, budget, seed):
        self.fn, self.d, self._sigma, self.budget, self.used = fn, d, sigma, budget, 0
        self.rng, self._noise = np.random.default_rng(seed), np.random.default_rng(seed + 10**6)
        self.X, self.y = np.empty((0, d)), np.empty(0)

    def query(self, x, keep=False):
        if self.used + len(x) > self.budget:
            raise BudgetError(f"{len(x)} queries asked, {self.budget - self.used} left")
        self.used += len(x); y = self.fn(x) + self._sigma*self._noise.standard_normal(len(x))
        if keep:
            self.X, self.y = np.r_[self.X, x], np.r_[self.y, y]
        return y


class DatasetSource:
    """Approach 2: a fixed table. Nothing new can be evaluated."""
    can_query = False
    no_power = False

    def __init__(self, X, y, seed):
        self.X, self.y, self.d, self.rng = X, y, X.shape[1], np.random.default_rng(seed)
        self.used = len(y); self.budget = len(y)


class BudgetError(RuntimeError):
    pass


# ---------------------------------------------------------------- statistics
ALPHA = 1e-3      # false-rejection rate per claim
CONF = .05        # one-sided level of the upper bound on the effect


def effect_upper(F, n, m):
    """Upper confidence bound on lambda/n (mean squared effect in units of the noise) from an F(n,m) statistic."""
    h = lambda lam: ncf.cdf(F, n, m, lam) - CONF
    if h(1e-9) < 0:
        return 0.
    hi = max(4.*n*F, 50.)
    while h(hi) > 0:
        hi *= 2
    return brentq(h, 1e-9, hi)/n


class Noise:
    """Noise variance from replicates (query mode), with its degrees of freedom."""
    def __init__(self, src, points=8, reps=26):
        x = np.repeat(broad(points, src.d, src.rng), reps, 0); y = src.query(x).reshape(points, reps)
        self.var, self.dof = float(y.var(1, ddof=1).mean()), points*(reps - 1)


def sequential_null(src, noise, gen, k, tau, n0=60, cap=960):
    """Test 'the residuals from gen(n) are pure noise of variance k*s2', doubling n until the verdict is clear.

    rejected: an effect is there.  supported: any remaining rms effect is below tau (95% confidence).
    undecided: neither, within the cap. Absence of evidence is never reported as support."""
    if noise is None:                                    # scoring only: effect size on the noise-free function
        return dict(rms=float(np.sqrt(np.mean(gen(1500)**2))))
    looks = int(np.log2(cap/n0)) + 1; r = np.empty(0); u0 = src.used
    for _ in range(looks):
        try:
            r = np.r_[r, gen(max(n0, len(r)))]
        except BudgetError:
            if not len(r):
                return dict(status="undecided", reason="budget", queries=src.used - u0)
            break
        F = float(np.mean(r**2)/(k*noise.var)); n = len(r); p = float(Fdist.sf(F, n, noise.dof))
        up = float(np.sqrt(effect_upper(F, n, noise.dof)*k*noise.var))
        out = dict(rms=float(np.sqrt(np.mean(r**2))), effect_upper_bound=up, relevant_effect=float(tau), p=p, queries=src.used - u0)
        if p < ALPHA/looks:
            return dict(status="rejected", **out)
        if up < tau:
            return dict(status="supported", **out)
    return dict(status="supported" if src.no_power else "undecided", **out)


def nested_F(rss0, rss1, k, dof1, n, tau):
    """Do k extra regressors help? Same three-way verdict, used on fixed data."""
    s2 = rss1/dof1; F = max((rss0 - rss1)/k/s2, 0); p = float(Fdist.sf(F, k, dof1))
    up = float(np.sqrt(effect_upper(F, k, dof1)*k*s2/n))
    st = "rejected" if p < ALPHA else "supported" if up < tau else "undecided"
    return dict(status=st, p=p, effect_upper_bound=up, relevant_effect=float(tau), queries=0)


class Ledger:
    """Facts shared by every branch. Only tests write here; a planner can read but not edit."""
    def __init__(self):
        self.facts = {}

    def put(self, claim, node=None, **rec):
        if claim in self.facts:
            rec["previous"] = self.facts[claim]["status"]
        self.facts[claim] = dict(node=node, **rec)

    def status(self, claim):
        return self.facts.get(claim, {}).get("status", "untested")

    def view(self):
        sg = lambda v: float(f"{v:.3g}") if isinstance(v, float) else v
        return {k: {a: sg(b) for a, b in v.items() if b is not None} for k, v in self.facts.items()}

    def dumps(self):
        return json.dumps(self.view(), indent=1, default=str)
