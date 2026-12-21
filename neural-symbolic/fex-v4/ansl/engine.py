"""Research-state search: a tree of candidate graphs, one shared fact ledger, and a planner that picks the next action."""
import itertools
import re
import time
from fractions import Fraction
import numpy as np
from numpy.polynomial import chebyshev as Ch
from scipy.optimize import least_squares
from scipy.stats import f as Fdist
import alkahest as ak
from . import probes as P, span as S, checks as CK
from .core import Noise, Ledger, BudgetError, broad
from .model import Coord, Comp, Fit, Formula, structure, FeatCoord, make_coord, pair_features, PAIR, EXTREME

OUTER = ["a*w", "a*w^2", "a*w+b*w^2", "a*w+b*w^3", "a*sin(b*w)", "a*cos(b*w)", "a*tanh(b*w)", "a*exp(b*w)", "a*atan(b*w)", "a*log(1+b^2*w^2)", "a/(1+b^2*w^2)"]
GAP = 10.     # BIC difference required to call one form the winner
COVER = .5    # share of a coordinate's possible range the data must cover before a form is named
# Forms get their own statuses. 'selected' = best of the formulas tested, never 'supported': other formulas may fit as well.


def sig(coords):
    """Signature of a model's averages: candidate facts about coordinates are keyed by it."""
    return "; ".join(c.name for c in coords)


def gsig(f):
    return sig(f.coords) + " | " + structure(f.comps)


def form_key(f, i):
    return f"form of N({f.coords[f.comps[i].on[0]].name}) in [{sig(f.coords)}]"


class Node:
    def __init__(self, id, parent, action, fit):
        self.id, self.parent, self.action, self.fit, self.open = id, parent, action, fit, []

    def describe(self, noise=None):
        f = self.fit; out = []
        for i, c in enumerate(f.comps):
            nm = ", ".join(f.coords[a].name for a in c.on)
            out.append(f"N({nm})" if c.kind == "flex" else Formula(c.text).bind(f.params_of(i)).replace("w", f"<{nm}>"))
        d = dict(id=self.id, parent=self.parent, made_by=self.action, graph="const + " + " + ".join(out), structure=structure(f.comps), bic=round(f.bic, 1), parameters=f.k, rms_residual=float(f"{np.sqrt(f.rss/f.dof):.4g}"))
        if noise:
            d["chi2_per_dof"] = round(f.rss/f.dof/noise.var, 3)
        return d


class Engine:
    def __init__(self, src, planner, tol=.02, max_steps=24, log=None, ablate=(), context=None):
        self.src, self.planner, self.tol, self.max_steps = src, planner, tol, max_steps
        self.context = context or {}; self.shared = {}; self.wide = bool(self.context.get("wide"))             # shared: measurements of the target, reused by every branch
        self.ledger, self.nodes, self.history, self.log = Ledger(), [], [], log or (lambda *_: None)
        self.inner = None; self.final = None; self.done = False; self.rivals, self.pool_ = {}, {}; self.fex_log = []; self.ablate = set(ablate); src.no_power = "power" in self.ablate; self.cover = 0. if "coverage" in self.ablate else COVER
        if src.can_query:
            self.noise = Noise(src); self.sd = float(src.query(broad(150, src.d, src.rng), keep=True).std())
        else:
            self.noise, self.sd = None, float(src.y.std())
        self.tau = tol*self.sd

    # ---------------------------------------------------------------- helpers
    def add(self, parent, action, fit):
        n = Node(len(self.nodes), parent, action, fit); self.nodes.append(n); return n

    def best(self):
        for n in self.nodes:                       # data may have grown since the fit
            if n.fit.n != len(self.src.y):
                n.fit = self.refit(n.fit)
        return min(self.nodes, key=lambda n: n.fit.bic) if self.nodes else None

    def node(self, i):
        self.best()
        if i is None:
            return self.best()
        return self.nodes[int(i)]

    def refit(self, f, comps=None):
        comps = comps or f.comps; pen = f.bic - (f.n*np.log(f.rss/f.n) + self.raw_k(f)*np.log(f.n))
        g = Fit(f.coords, comps, self.src.X, self.src.y); return self.penalise(g, f.coords)

    @staticmethod
    def raw_k(f):
        return f.k

    @staticmethod
    def penalise(f, coords):
        """Count the parameters hidden inside learned or parametrised coordinates."""
        e = sum((len(c.cheb) - 1 if c.cheb is not None else len(c.params)) + (len(c.weights) if c.weights is not None else 0) + getattr(c, "nfree", 0) for c in coords)
        f.k += e; f.dof -= e; f.bic += e*np.log(f.n); return f

    def mk(self, coords, comps):
        return self.penalise(Fit(coords, comps, self.src.X, self.src.y), coords)

    def visible(self):
        """Signatures of the models this branch holds: the candidate facts it may see."""
        return {sig(n.fit.coords) for n in self.nodes} | {gsig(n.fit) for n in self.nodes}

    def cached(self, claim):
        """A decided fact is not tested again: same target, same model, same evidence. Undecided ones may be."""
        v = self.ledger.get(claim)
        if v and v["status"] in ("supported", "rejected") and v.get("rows", len(self.src.y)) == len(self.src.y):
            return dict({k: b for k, b in v.items() if k not in ("depends_on", "scope", "about")}, cached=True, queries=0)

    def record(self, claim, node, r, scope, about=None, depends_on=None):
        r = self.lenient(r); self.ledger.put(claim, node, scope=scope, about=about, depends_on=depends_on or {}, rows=None if self.src.can_query else len(self.src.y), **r); return r

    def alpha(self):
        return self.ledger.next_alpha()

    def lenient(self, r):
        """Ablation only: a test on a table that cannot decide counts as support."""
        return dict(r, status="supported") if "power" in self.ablate and r["status"] == "undecided" and "relevant_effect" in r else r

    # ---------------------------------------------------------------- actions
    def legal(self):
        q = self.src.can_query; A = {}
        if q:
            A["test_symmetry"] = "{}: is f unchanged when inputs are permuted? (queries)"
            A["test_additive"] = "{}: is f a sum over separate groups of inputs? (queries)"
            A["measure_inner"] = "{}: estimate how many pooled averages f depends on, and their inner functions (about 1700 queries)"
            A["acquire"] = "{n}: evaluate f at n points spread evenly over the known coordinates, and keep them for fitting"
        A["select_coordinates"] = "{}: from the stored data, compare models on every small set of library averages, and one learned inner function; creates nodes"
        A["build"] = "{inner: [formulas in t, or 'learned'], structure: 'additive'|'joint'}: fit a graph with neural outer functions on these averages; creates a node"
        if self.nodes:
            A["test_symmetry" if not q else "test_symmetry"] = A.get("test_symmetry", "{node}: does input position explain the node's residual?")
            A["test_sufficiency"] = "{node}: are the node's averages enough to determine f?"
            A["test_outer_additive"] = "{node}: do the averages act additively? (needs 2 or more)"
            A["relax_symmetry"] = "{node}: add a position-weighted average as a coordinate"
            A["add_coordinate"] = "{node}: add the library average that improves the node most" + ("" if q or not self.wide else " (single-input averages, neighbour-pair averages mean_i psi(x_i, x_{i+1}) for psi in x_i*x_j, abs(x_i-x_j), (x_i-x_j)^2, and max(t), min(t))")
            if not q and self.wide:
                A["add_learned_pair"] = "{node}: add a neighbour-pair average with a learned pair function psi(x_i, x_{i+1})"
                A["build"] = A["build"] + " Inner names may also be x_i*x_j, abs(x_i-x_j), (x_i-x_j)^2 (neighbour pairs) or max(t), min(t)."
            if self.wide:
                A["drop_coordinate"] = "{node}: remove the least useful coordinate if the data prefer the smaller graph"
            A["symbolise"] = "{node, component}: try the built-in formula library on one neural component of one variable w"
            A["symbolise_inner"] = "{node}: try sums of two library functions for a learned inner function"
            A["propose"] = "{node, target: component number or 'inner', formulas: [...]}: test your own formulas. Use variable w for a component, t for 'inner', and free parameters a, b, c, e. Functions: sin cos tan tanh exp log sqrt atan abs."
            if q:
                A["discriminate"] = "{n}: evaluate f where the two leading rival formulas disagree most"
            A["check_property"] = "{node, component, property: increasing|decreasing|convex|concave, require: false}: test whether the data support a shape for one neural curve (and prove it for a formula over the whole range). With require=true and data that do not reject it, every formula chosen later for that curve must provably have the shape over the whole possible range, also where there is no data. Use require only for what the problem statement or solid domain knowledge says."
            A["stop"] = "{node}: finish with this graph"
        return A

    def act(self, name, a):
        if name not in self.legal():
            raise ValueError(f"'{name}' is not available now")
        return getattr(self, "do_" + name)(**a)

    def do_test_symmetry(self, node=None):
        if self.src.can_query:                                       # a fact about f
            return self.cached("permutation_invariant") or self.record("permutation_invariant", None, P.symmetry_q(self.src, self.noise, self.tau, self.alpha()), "target")
        n = self.node(node); k = f"no_position_effect_beyond[{gsig(n.fit)}]"     # on a table: only about the residual of this model
        return self.cached(k) or self.record(k, n.id, P.symmetry_d(n.fit, self.src.X, self.src.y, self.tau, self.alpha()), "candidate", gsig(n.fit))

    def position_matters(self, f=None):
        f = f or (self.best().fit if self.nodes else None)
        return self.ledger.status("permutation_invariant") == "rejected" or (f is not None and self.ledger.status(f"no_position_effect_beyond[{gsig(f)}]") == "rejected")

    def do_test_additive(self):
        return self.cached("additive_in_inputs") or self.record("additive_in_inputs", None, P.additive_q(self.src, self.noise, self.tau, self.alpha()), "target")

    def do_measure_inner(self):
        r = self.shared.get("inner") or P.inner_curves_q(self.src, self.noise); cached = "inner" in self.shared; self.shared["inner"] = r; self.inner = r
        out = {k: v for k, v in r.items() if k not in ("cheb", "curve")}
        out["curve_t"] = [round(float(t), 3) for t in P.GRID_T[::2]]; out["curves"] = [[round(float(v), 3) for v in c[::2]] for c in r["curve"]]
        self.ledger.put("coordinates_detected", status="supported" if r["p"] > 1e-3 else "rejected", at_least=r["rank"], library_match=r["best"], chi2_per_dof=r["chi2_per_dof"], queries=0 if cached else r["queries"]); return out

    def do_acquire(self, n=1200, node=None):
        c = self.best().fit.coords if self.nodes else [Coord(k) for k in (self.inner or {}).get("best", ["t", "t^2"])]
        n = int(min(max(n, 50), 4000)); self.src.query(P.spread(self.src, n, c), keep=True); return dict(stored_rows=len(self.src.y))

    def do_select_coordinates(self):
        res = P.select_coords_d(self.src.X, self.src.y); made = []
        for r in res:
            cs = [Coord(k) for k in r[0][1]]; i = len(cs)
            fs = [self.mk(cs, [Comp((j,)) for j in range(i)])] + ([self.mk(cs, [Comp((0, 1))])] if i == 2 else [])
            made.append(self.add(None, "select_coordinates", min(fs, key=lambda f: f.bic)))
        if "learned" not in self.ablate:                             # learn the span of inner functions first, then name what the library can name
            f, _, dropped = S.search(self.src.X, self.src.y, P.INNER, self.start()); f = self.mk(f.coords, [Comp(c.on) for c in f.comps]); sd = self.src.y.std()
            # larger graphs whose gain is negligible are not offered
            made = [n for n in made if not (n.fit.bic < f.bic and len(n.fit.coords) > len(f.coords) and np.sqrt(max(f.rss - n.fit.rss, 0)/f.n) < S.NEGLIGIBLE*sd)]
            self.nodes = [n for n in self.nodes if n in made or n.action != "select_coordinates" or n.fit.bic >= f.bic]
            for i, n in enumerate(self.nodes): n.id = i
            made.append(self.add(None, "learn_inner_span", f))
        b = min(made, key=lambda n: n.fit.bic); names = [c.name for c in b.fit.coords]; rivals = []
        if not any(c.cheb is not None for c in b.fit.coords):                                   # sets of the same size; swapping a function for one with the same span is not a rival
            rivals = [(round(q[0] - r[0][0], 1), list(q[1])) for r in res if len(r[0][1]) == len(names) for q in r[1:3]]
        self.ledger.put("coordinates_selected", b.id, scope="target", status="selected" if not rivals or rivals[0][0] > GAP else "undecided", value=names, closest_rivals=rivals, queries=0)
        return dict(nodes=[n.describe(self.noise) for n in made], best=b.id, closest_rivals=rivals)

    def start(self):
        """Inner curves measured by queries, as Chebyshev rows."""
        return None if self.inner is None else [np.pad(np.asarray(c)[1:], (0, S.DEG - len(c) + 1)) for c in self.inner["cheb"]]

    def learned(self, base=()):
        """Add one learned inner function to given ones."""
        X, y = self.src.X, self.src.y; T = S.features(X); c, _ = P.learn_coordinate(X, y, base, feats=T, start=None if base or self.inner is None else self.start()[0])
        m = len(base) + 1; fx = list(base) + [None]; C, f = S.polish(X, T, y, np.vstack([np.eye(m - 1, S.DEG) if m > 1 else np.empty((0, S.DEG)), c]), fx, [(j,) for j in range(m)]); return self.mk(f.coords, [Comp((j,)) for j in range(m)])

    def do_build(self, inner, structure="additive"):
        if len(self.src.y) < 300:
            raise ValueError("fewer than 300 stored rows; acquire data first")
        inner = [inner] if isinstance(inner, str) else list(inner)
        if "learned" in inner:
            f = self.learned([Coord(k) for k in inner if k != "learned"][:2])
        else:
            cs = [make_coord(k) for k in inner[:3]]; plain = [k for k in inner if k not in PAIR and k not in EXTREME]; [Formula(k, "t") for k in plain]
            if any(Formula(k, "t").params for k in plain):
                raise ValueError("inner formulas in build must have no free parameters")
            f = self.mk(cs, [Comp(tuple(range(len(cs))))] if structure == "joint" else [Comp((j,)) for j in range(len(cs))])
        n = self.add(None, "build", f); return n.describe(self.noise)

    def do_test_sufficiency(self, node=None):
        n = self.node(node); f = n.fit; w = any(c.weights is not None for c in f.coords)
        k = f"coordinates_suffice[{sig(f.coords)}]"; c = self.cached(k)
        if c: return c
        r = P.sufficiency_q(self.src, self.noise, self.tau, f.coords, self.alpha()) if self.src.can_query else P.sufficiency_d(f, self.src.X, self.src.y, self.tau, self.alpha())
        return self.record(k, n.id, r, "candidate", sig(f.coords))

    def do_test_outer_additive(self, node=None):
        n = self.node(node); f = n.fit
        if len(f.coords) < 2:
            raise ValueError("only one coordinate")
        k = f"outer_additive[{sig(f.coords)}]"; c = self.cached(k)
        if c: return c
        if self.src.can_query:
            r = P.outer_additive_q(self.src, self.noise, self.tau, f.coords, self.alpha())
        else:
            g = self.mk(f.coords, [Comp((j,)) for j in range(len(f.coords))]); Z = (g.Z - g.lo)/(g.hi - g.lo); ex = []
            for a in range(Z.shape[1]):
                for b in range(a+1, Z.shape[1]):
                    U, V = (np.stack([Ch.chebval(2*Z[:, q]-1, np.eye(7)[k]) for k in range(1, m)], 1) for q, m in ((a, 5), (b, 5))); ex.append((U[:, :, None]*V[:, None]).reshape(len(Z), -1))
            r = P.residual_F(g, self.src.X, self.src.y, np.concatenate(ex, 1), self.tau, self.alpha())
        return self.record(k, n.id, r, "candidate", sig(f.coords))

    def do_relax_symmetry(self, node=None):
        n = self.node(node); X, y = self.src.X, self.src.y; d = X.shape[1]; best = None; sym = [c for c in n.fit.coords if c.weights is None and not isinstance(c, FeatCoord)]
        for m in range(min(len(sym), 2) + 1):                        # which averages stay next to the weighted one?
            for base in itertools.combinations(sym, m):
                c, f = P.learn_coordinate(X, y, list(base), feats=X/d, start=np.ones(d)); b = self.mk(list(base) + [self.weighted(c)], [Comp((j,)) for j in range(m + 1)])
                if best is None or b.bic < best[0].bic: best = b, base
        f, base = best; T = S.features(X)
        for _ in range(3):                                           # alternate: learned curves given weights, weights given curves
            L = [c for c in f.coords if c.weights is None]; W = f.coords[-1]; m = len(L)
            if not m: break
            C0 = np.array([c.cheb[1:] if c.cheb is not None else np.pad(Ch.chebinterpolate(c.phi, S.DEG)[1:], (0, 0)) for c in L]); fx = [None]*m + [W]; cp = [(j,) for j in range(m + 1)]
            _, g, _ = S.name(X, T, y, np.vstack([C0, np.ones(S.DEG)]), fx, cp, P.INNER); L = g.coords[:m]; c, _ = P.learn_coordinate(X, y, L, feats=X/d, start=W.weights); g = self.mk(L + [self.weighted(c)], [Comp((j,)) for j in range(m + 1)])
            if g.bic > f.bic - 2: break
            f = g
        if len(f.coords) > 2:
            fx = [None if c.cheb is not None else c if c.weights is not None else c.formula for c in f.coords]; g, _, _ = S.prune(X, T, y, f, fx, P.INNER); f = self.mk(g.coords, [Comp(c.on) for c in g.comps])
        m = self.add(n.id, "relax_symmetry", f); return m.describe(self.noise)

    @staticmethod
    def weighted(c):
        return Coord("t", weights=c/np.mean(c) if abs(np.mean(c)) > .2*np.abs(c).mean() else c/np.abs(c).mean())

    def do_add_coordinate(self, node=None):
        n = self.node(node); f = n.fit; have = {c.name for c in f.coords}; out = []
        if len(f.coords) >= 4:
            raise ValueError("already 4 coordinates")
        for k in P.INNER + ([] if self.src.can_query or not self.wide else list(PAIR) + list(EXTREME)):     # v3: also neighbour pairs and extremes (tables only)
            if make_coord(k).name not in have:
                cs = f.coords + [make_coord(k)]; out.append((self.mk(cs, [Comp((j,)) for j in range(len(cs))]), k))
        out.sort(key=lambda q: q[0].bic); m = self.add(n.id, "add_coordinate", out[0][0]); return dict(**m.describe(self.noise), runner_up=out[1][1], runner_up_bic_gap=round(out[1][0].bic - out[0][0].bic, 1))

    def do_add_learned_pair(self, node=None):
        """v3: add a learned neighbour-pair average mean_i psi(x_i, x_{i+1}), psi unknown (Chebyshev pair basis, degree 4)."""
        if self.src.can_query:
            raise ValueError("pair averages are for tables only in this version")
        n = self.node(node); f = n.fit; X, y = self.src.X, self.src.y
        if len(f.coords) >= 4:
            raise ValueError("already 4 coordinates")
        base = [c for c in f.coords]; c, _ = P.learn_coordinate(X, y, base, feats=pair_features(X))
        q = FeatCoord("learned", "pair", c); q.label = "learned"; g = self.mk(base + [q], [Comp((j,)) for j in range(len(base) + 1)])
        m = self.add(n.id, "add_learned_pair", g); return m.describe(self.noise)

    def do_drop_coordinate(self, node=None):
        """v3: remove the coordinate whose loss costs least, if the data prefer the smaller graph (BIC)."""
        n = self.node(node); f = n.fit
        if len(f.coords) < 2:
            raise ValueError("only one coordinate")
        out = []
        for j in range(len(f.coords)):
            cs = [c for a, c in enumerate(f.coords) if a != j]; out.append((self.mk(cs, [Comp((a,)) for a in range(len(cs))]), f.coords[j].name))
        out.sort(key=lambda q: q[0].bic); g, nm = out[0]
        if g.bic >= f.bic:
            return dict(result="every coordinate is needed", smallest_bic_increase=round(float(g.bic - f.bic), 1), would_drop=nm)
        m = self.add(n.id, f"drop_coordinate: {nm}", g); return dict(result=f"dropped {nm}", **m.describe(self.noise))

    # ---- formulas
    def do_symbolise(self, node=None, component=0):
        return self.try_forms(node, int(component), OUTER + self.fex_forms(node, int(component)), "symbolise")

    def fex_forms(self, node, i):
        """v4: with context fex=True, Alkahest's FEX searches expression trees for this curve (on the partial residual of the
        component, a one-variable problem because the ledger already fixed the coordinates). Its best texts join the library;
        every skeleton FEX scored is counted in the multiple-testing toll of try_forms. Cached per curve and graph."""
        if not (self.context or {}).get("fex"):
            return []
        f = self.node(node).fit
        if not 0 <= i < len(f.comps) or f.comps[i].kind != "flex" or len(f.comps[i].on) != 1:
            return []
        key = "#fex " + form_key(f, i); nm = f.coords[f.comps[i].on[0]].name; cnt = self.pool_.setdefault("#fex scored", {})
        if key not in self.pool_:
            from . import fexfit
            V = f.comp_values(f.Z); a = f.comps[i].on[0]; y = V[i] + (f.y - f.predict(Z=f.Z)); t0 = time.time()
            cands, scored = fexfit.search(f.Z[:, a], y, np.random.default_rng(len(self.history)), noise_var=f.rss/f.dof)
            out = []
            for t, warm, _ in cands[:6]:
                try:
                    F = Formula(t); F.warm = np.array(warm) if len(warm) == len(F.params) else None; out.append(t)
                except Exception:
                    pass
            self.pool_[key] = out; self.pool_.setdefault("#fex texts", set()).update(out); cnt[f"form of N({nm})"] = cnt.get(f"form of N({nm})", 0) + scored
            self.fex_log.append(dict(curve=form_key(f, i), scored=scored, top=out[:3], seconds=round(time.time() - t0, 1)))
        return list(self.pool_[key])

    def try_forms(self, node, i, forms, act):
        n = self.node(node); f = n.fit
        if not 0 <= i < len(f.comps) or f.comps[i].kind != "flex" or len(f.comps[i].on) != 1:
            raise ValueError("target must be a neural component of one variable")
        res, bad = [], {}
        for t in forms:
            try:
                Formula(t); cs = [Comp(c.on, c.text) for c in f.comps]; cs[i] = Comp(f.comps[i].on, t); r = self.mk(f.coords, cs)
                if np.isfinite(r.bic):
                    res.append((r, t))
            except Exception as e:
                bad[t] = str(e)[:100]
        nm = f.coords[f.comps[i].on[0]].name; key = form_key(f, i); pkey = f"form of N({nm})"; prev = self.pool_   # every formula tried for this curve, in any branch, raises the bar
        old = prev.get(pkey, {}); old.update({t: r for r, t in res}); prev[pkey] = old
        res = sorted(((r if r.n == len(self.src.y) else self.mk(r.coords, r.comps), t) for t, r in old.items() if [c.text for j, c in enumerate(r.comps) if j != i] == [c.text for j, c in enumerate(f.comps) if j != i] and r.coords == f.coords), key=lambda q: q[0].bic)
        if not res:
            return dict(result="no usable formula", errors=bad)
        res, excluded, req = self.enforce(f, i, res)
        if not res:
            return dict(result="no tested formula meets the requirements", excluded=excluded, errors=bad)
        # price of having tried many formulas. v4b: with FEX the prior is split in two tiers, half on the hand-written forms and
        # half spread over every skeleton FEX scored, so a library form pays 2 log(2 L) and a FEX form 2 log(2 (N + its texts))
        fx = self.pool_.get("#fex texts", set()); nf = self.pool_.get("#fex scored", {}).get(pkey, 0); nl = sum(t not in fx for t in old)
        def toll(t):
            if "coverage" in self.ablate: return 0.
            if not nf: return 2*np.log(len(old))
            return 2*np.log(2*(nf + len(old) - nl)) if t in fx else 2*np.log(2*max(nl, 1))
        res = sorted(res, key=lambda q: q[0].bic + toll(q[1])); pen = lambda q: q[0].bic + toll(q[1])
        tab = [dict(formula=t, bic_gap_to_neural=round(r.bic - f.bic, 1), toll=round(toll(t), 1), fitted=Formula(t).bind(r.params_of(i))) for r, t in res[:5]]
        if pen(res[0]) > f.bic:
            worst = res[0][0]; self.rivals.pop(key, None); self.ledger.put(key, n.id, scope="candidate", about=sig(f.coords), depends_on=self.assumed(f), status="stays neural", value="neural", note=f"no tested formula fits; best was {res[0][1]}", tested=len(old), bic_gap=float(worst.bic - f.bic), queries=0)
            return dict(result="stays neural", best_formulas=tab, errors=bad)
        b, t = res[0]; n_ = len(self.src.y); kids = [self.add(n.id, f"{act}: {t}", b)]
        # a rival with more parameters whose extra fit is not significant is dropped by parsimony
        riv = [(r, s) for r, s in res[1:] if not (r.k > b.k and Fdist.sf(max(b.rss - r.rss, 0)/(r.k - b.k)/(r.rss/r.dof), r.k - b.k, r.dof) > 1e-3)]
        riv = [(r, s) for r, s in riv if not self.same_curve(f, i, b, t, r, s)]     # v4: a rival that is the same curve everywhere it could be evaluated is no rival
        gap = float(pen(riv[0]) - pen(res[0])) if riv else float("inf"); self.rivals.pop(key, None)
        a = f.comps[i].on[0]; lo, hi = f.coords[a].range(); cover = float((f.hi[a] - f.lo[a])/(hi - lo)); ok = gap >= GAP and cover >= self.cover
        if gap < GAP:
            kids.append(self.add(n.id, f"{act}: {riv[0][1]}", riv[0][0])); self.rivals[key] = (i, t, riv[0][1])
        elif not ok and len(res) > 1:                               # forms that agree here may differ where there is no data
            self.rivals[key] = (i, t, next((s for _, s in res[1:] if "sin" in s or "tanh" in s), res[1][1]))
        self.ledger.put(key, kids[0].id, scope="candidate", about=sig(f.coords), depends_on=self.assumed(f), requirements=[f"{p} ({s_})" for p, s_ in req] or None, excluded_by_requirements=excluded or None, meaning="best among the formulas tested", tested=len(old), status="selected" if ok else "undecided", value=t, range_covered=round(cover, 2), reason=None if cover >= self.cover else "data cover too little of the possible range to name a form", closest_rival=riv[0][1] if riv else None, bic_gap=min(gap, 1e9), indistinguishable=[s for r, s in riv if pen((r, s)) - pen(res[0]) < GAP][:6] or None, queries=0)
        return dict(result="formula selected" if ok else "undecided: range too narrow" if gap >= GAP else "undecided between formulas", nodes=[k.id for k in kids], table=tab, excluded_by_requirements=excluded or None, errors=bad)

    def same_curve(self, f, i, A, ta, B, tb):
        """Two fitted forms agree (up to the intercept) within a tenth of the detection limit over the coordinate's whole possible range."""
        lo, hi = f.coords[f.comps[i].on[0]].range(); z = np.linspace(lo, hi, 400)
        d = Formula(ta)(z, A.params_of(i)) - Formula(tb)(z, B.params_of(i))
        return bool(np.isfinite(d).all() and np.ptp(d) < .2*self.tau)

    def assumed(self, f):
        """What a formula verdict on this model assumes: its averages suffice and (with several) act additively."""
        d = {f"coordinates_suffice[{sig(f.coords)}]": None}
        if len(f.coords) > 1:
            d[f"outer_additive[{sig(f.coords)}]"] = None
        return {k: self.ledger.status(k) for k in d}

    # ---- properties (v3): the planner chooses what to check, a test or a proof decides
    def requirements(self, f, i):
        """Properties required of component i's curve: given by the problem or asked for by the planner, and not rejected by the data."""
        nm = f.coords[f.comps[i].on[0]].name; out = []
        for k, v in self.ledger.facts.items():
            if k.startswith("property ") and v.get("required") and v.get("coordinate") == nm and v.get("about") == sig(f.coords) and v["status"] != "rejected":
                out.append((v["property"], v["source"]))
        return out

    def enforce(self, f, i, res):
        """Drop formulas that provably break a requirement anywhere in the coordinate's possible range (Alkahest)."""
        req = self.requirements(f, i)
        if not req:
            return res, {}, req
        a = f.comps[i].on[0]; lo, hi = f.coords[a].range(); kept, excluded = [], {}
        for r, t in res:
            if len(kept) >= 4:
                kept.append((r, t)); continue
            v = {p: CK.prove(t, r.params_of(i), p, lo, hi)[0] for p, _ in req}
            if any(x == "disproved" for x in v.values()):
                excluded[t] = [p for p, x in v.items() if x == "disproved"]
            else:
                kept.append((r, t))
        return kept, excluded, req

    def do_check_property(self, node=None, component=0, property="increasing", require=False, source="planner"):
        n = self.node(node); f = n.fit; i = int(component)
        if not 0 <= i < len(f.comps) or len(f.comps[i].on) != 1 or len(f.comps) != len(f.coords):
            raise ValueError("needs a component of one variable in an additive graph")
        if property not in CK.PROPS:
            raise ValueError(f"property must be one of {CK.PROPS}")
        nm = f.coords[f.comps[i].on[0]].name; k = f"property {property} of N({nm}) in [{sig(f.coords)}]"
        g = f if f.comps[i].kind == "flex" else self.mk(f.coords, [Comp(c.on, None if j == i else c.text) for j, c in enumerate(f.comps)])
        old = self.ledger.get(k)
        r = dict(old) if old and old["status"] in ("supported", "rejected") else self.lenient(CK.data_check(g, i, property, self.tau, self.alpha()))
        req = bool(require) or bool(old and old.get("required"))
        src_ = source if require else (old or {}).get("source", source)
        self.ledger.put(k, n.id, scope="candidate", about=sig(f.coords), coordinate=nm, property=property, required=req, source=src_,
                        **{a: b for a, b in r.items() if a not in ("node", "scope", "about", "coordinate", "property", "required", "source", "previous", "depends_on")})
        out = {a: b for a, b in self.ledger.facts[k].items() if a not in ("depends_on",)}
        if f.comps[i].kind == "symbolic":                           # the formula itself, over the whole possible range
            lo, hi = f.coords[f.comps[i].on[0]].range(); v, err = CK.prove(f.comps[i].text, f.params_of(i), property, lo, hi)
            out["formula"] = dict(formula=Formula(f.comps[i].text).bind(f.params_of(i)), over=[round(lo, 4), round(hi, 4)], verdict=v, note=err)
        if req and out["status"] == "rejected":
            out["note"] = "the data contradict this property, so it is not required"
        return out

    def rival_fits(self):
        """The two leading formulas for the newest open question, inside the current best graph."""
        if not self.rivals:
            raise ValueError("no undecided pair of formulas")
        f = self.best().fit
        for key, (i, t1, t2) in reversed(list(self.rivals.items())):
            if i < len(f.comps) and len(f.comps[i].on) == 1 and key == form_key(f, i):
                def sub(t):
                    cs = [Comp(c.on, c.text) for c in f.comps]; cs[i] = Comp(f.comps[i].on, t); return self.mk(f.coords, cs)
                return key, i, t1, t2, sub
        raise ValueError("the open question is not part of the best graph")

    def do_discriminate(self, n=200):
        key, i, t1, t2, sub = self.rival_fits(); A, B = sub(t1), sub(t2); left = self.src.budget - self.src.used
        if left < 50:
            raise BudgetError(f"{left} queries left")
        X = broad(8000, self.src.d, self.src.rng); Z = np.column_stack([c(X) for c in A.coords]); d = np.abs(A.predict(Z=Z) - B.predict(Z=Z)); d[((Z < A.lo) | (Z > A.hi)).any(1)] = 0
        pick = np.argsort(-d) if "active" not in self.ablate else np.arange(len(d))
        self.src.query(X[pick[:int(min(n, 600, left))]], keep=True); base = self.add(self.best().id, f"free {key[8:]}", sub(None))
        return dict(largest_disagreement=float(d.max()), **self.try_forms(base.id, i, [t1, t2], "discriminate"))

    def suggest(self):
        """Fixed data: say which measurements would settle the open question, and how many (power calculation)."""
        key, i, t1, t2, sub = self.rival_fits(); A, B = sub(t1), sub(t2); f = A; s2 = f.rss/f.dof; a = f.comps[i].on[0]; lo, hi = f.coords[a].range()
        z = np.linspace(lo, hi, 400); d = Formula(t1)(z, A.params_of(i)) - Formula(t2)(z, B.params_of(i)); M = np.column_stack([np.ones(400), z]); d = d - M@np.linalg.lstsq(M, d, rcond=None)[0]
        msq = float(np.nanmean(d**2)); k = int(np.nanargmax(np.abs(d)))
        return dict(claim=key, rivals=[t1, t2], coordinate=f.coords[a].name, data_covers=[round(float(f.lo[a]), 3), round(float(f.hi[a]), 3)], possible_range=[round(lo, 3), round(hi, 3)], most_informative_value=round(float(z[k]), 3), rough_rows_needed_if_spread=int(max(1, np.ceil(2*GAP*s2/max(msq, 1e-300)))))

    def do_symbolise_inner(self, node=None):
        lib = P.INNER; return self.inner_forms(node, [k for k in lib] + [f"{p}+a*{q}" for j, p in enumerate(lib) for q in lib[j+1:]], "symbolise_inner")

    def inner_forms(self, node, forms, act):
        n = self.node(node); f = n.fit; L = [j for j, c in enumerate(f.coords) if c.cheb is not None]
        if not L:
            raise ValueError("this node has no learned inner function")
        j = L[0]; t = np.linspace(-1, 1, 201); h = f.coords[j].phi(t); h = (h - h.mean())/h.std(); res, bad = [], {}
        def curve(F, p):
            v = F(t, p)
            if not np.isfinite(v).all() or v.std() < 1e-9:
                return np.full_like(t, 1e3)
            v = (v - v.mean())/v.std(); return v*np.sign(v@h or 1) - h
        for s in forms:
            try:
                F = Formula(s, "t"); m = len(F.params); r = np.random.default_rng(1); best = (np.inf, np.zeros(m))
                for q in range(1 if not m else 12):
                    p0 = np.ones(m) if q == 0 else r.choice([-1, 1], m)*np.exp(r.uniform(-1.5, 1.8, m)); o = least_squares(lambda p: curve(F, p), p0, max_nfev=60) if m else None
                    c, p = (o.cost, o.x) if m else (np.sum(curve(F, ())**2)/2, p0)
                    if c < best[0]:
                        best = (c, p)
                res.append((best[0], s, best[1]))
            except Exception as e:
                bad[s] = str(e)[:100]
        if not res:
            return dict(result="no usable formula", errors=bad)
        res.sort(key=lambda q: q[0]); fits = []
        for _, s, p in res[:6]:
            def fit(p):
                cs = list(f.coords); cs[j] = Coord(s, p); return self.mk(cs, f.comps)
            g = fit(p)
            if len(p):                                               # polish inner parameters on the data itself
                K = g.K; base = np.sqrt(g.rss/g.dof)
                def rr(q):
                    cs = list(f.coords); cs[j] = Coord(s, q)
                    z = Fit(cs, f.comps, self.src.X, self.src.y, Ks=K); return (self.src.y - z.predict(Z=z.Z))/base
                try:
                    o = least_squares(rr, p, diff_step=1e-4, max_nfev=12); g2 = fit(o.x); g, p = (g2, o.x) if g2.bic < g.bic else (g, p)
                except (ValueError, np.linalg.LinAlgError):
                    pass
            fits.append((g, s, p))
        fits.sort(key=lambda q: q[0].bic); g, s, p = fits[0]; tab = [dict(formula=Formula(b, "t").bind(c), bic_gap_to_learned=round(a.bic - f.bic, 1)) for a, b, c in fits[:4]]
        if g.bic + 2*np.log(len(forms)) > f.bic:
            self.ledger.put(f"form of inner function in [{sig(f.coords)}]", n.id, scope="candidate", about=sig(f.coords), status="stays learned", value="learned", note="no tested formula fits", best=tab[0], queries=0); return dict(result="inner function stays learned", best_formulas=tab, errors=bad)
        riv = [q for q in fits[1:] if not (q[0].k > g.k and g.rss - q[0].rss < 11*g.rss/g.dof*(q[0].k - g.k))]; gap = riv[0][0].bic - g.bic if riv else np.inf
        m = self.add(n.id, f"{act}: {s}", g); self.ledger.put(f"form of inner function in [{sig(f.coords)}]", m.id, scope="candidate", about=sig(f.coords), meaning="best among the formulas tested", status="selected" if gap >= GAP else "undecided", value=Formula(s, "t").bind(p), closest_rival=riv[0][1] if riv else None, bic_gap=float(min(gap, 1e9)), queries=0)
        return dict(result="formula selected" if gap >= GAP else "undecided between formulas", node=m.id, table=tab, errors=bad)

    def do_propose(self, node=None, target=0, formulas=()):
        formulas = [str(s) for s in formulas][:8]
        return self.inner_forms(node, formulas, "propose") if str(target).startswith("inner") else self.try_forms(node, int(str(target).split()[-1]), formulas, "propose")

    def do_stop(self, node=None):
        self.final = self.node(node); self.done = True; return dict(final=self.final.id)

    # ---------------------------------------------------------------- loop
    def curves(self):
        n = self.best(); out = {}
        if not n:
            return out
        f = n.fit; Z0 = np.repeat(np.median(f.Z, 0)[None], 13, 0)
        for i, c in enumerate(f.comps):
            if c.kind == "flex" and len(c.on) == 1:
                z = np.quantile(f.Z[:, c.on[0]], np.linspace(.005, .995, 13)); Z = Z0.copy(); Z[:, c.on[0]] = z; v = f.comp_values(Z)[i]
                out[f"component {i}: N(w), w = <{f.coords[c.on[0]].name}>"] = dict(w=[float(f"{q:.4g}") for q in z], value=[float(f"{q:.4g}") for q in v - v.mean()])
        for c in f.coords:
            if c.cheb is not None:
                t = np.linspace(-1, 1, 21); v = c.phi(t); out["inner: learned function of t (arbitrary scale and offset)"] = dict(t=[round(float(q), 2) for q in t], value=[float(f"{q:.4g}") for q in (v - v.mean())/np.abs(v - v.mean()).max()])
        return out

    def view(self):
        b = self.best(); return dict(approach="query: you may evaluate f" if self.src.can_query else "fixed dataset: nothing new can be evaluated", inputs=f"{self.src.d} variables, each in [-1,1]", stored_rows=len(self.src.y),
            queries_left=self.src.budget - self.src.used if self.src.can_query else None, f_standard_deviation=round(self.sd, 4), noise_sd=round(float(np.sqrt(self.noise.var)), 5) if self.noise else "unknown", effect_size_that_matters=round(self.tau, 5),
            problem=self.context.get("text") or None, facts=self.ledger.view(self.visible()), best_node=b.id if b else None, nodes=[n.describe(self.noise) for n in sorted(self.nodes, key=lambda n: n.fit.bic)[:6]], curves_of_best_node=self.curves(), steps_left=self.max_steps - len(self.history))

    def step(self):
        """One planner decision and its action."""
        why, name, args = self.planner.next(self); u = self.src.used; nn = len(self.nodes)
        try:
            r = self.act(name, args); ok = True
        except BudgetError as e:
            r, ok = dict(error=f"budget: {e}"), False
        except (ValueError, TypeError, IndexError, KeyError, AttributeError, np.linalg.LinAlgError) as e:
            r, ok = dict(error=f"{type(e).__name__}: {e}"[:200]), False
        b = self.best(); self.history.append(dict(step=len(self.history)+1, action=name, args=args, why=why, ok=ok, result=r, queries=self.src.used - u if self.src.can_query else 0, new_nodes=[n.id for n in self.nodes[nn:]], best=b.id if b else None, best_bic=b.fit.bic if b else None))
        self.log(self.history[-1])

    def run(self):
        t0 = time.time()
        np.seterr(all="ignore")
        while not self.done and len(self.history) < self.max_steps:
            self.step()
        if self.final is None and self.nodes:
            self.final = self.best()
        self.snap(); self.seconds = time.time() - t0; return self.final

    def snap(self):
        """Replace fitted constants by short rationals when the data do not object (BIC)."""
        n = self.final
        if not n:
            return
        for i, c in enumerate(n.fit.comps):
            settled = self.ledger.status(form_key(n.fit, i)) == "selected"
            if c.kind == "symbolic" and settled and Formula(c.text).params:
                p = n.fit.params_of(i)
                for D in (4, 10, 20, 50):
                    fr = [Fraction(float(v)).limit_denominator(D) for v in p]
                    if any(v == 0 for v in fr):
                        continue
                    v = dict(zip(Formula(c.text).params, fr)); t = re.sub(r"[A-Za-z_]\w*", lambda m: f"({v[m[0]]})" if m[0] in v else m[0], c.text)
                    cs = [Comp(q.on, q.text) for q in n.fit.comps]; cs[i] = Comp(c.on, t); g = self.mk(n.fit.coords, cs)
                    if g.bic < n.fit.bic:
                        n = self.final = self.add(n.id, f"snap constants: {t}", g); break
