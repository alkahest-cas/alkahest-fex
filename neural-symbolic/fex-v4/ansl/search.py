"""v3: ways to spend a fixed number of planner decisions on one problem.

- greedy: one investigation, as before.
- best_of: N independent investigations from the start, the best kept (AutoSR's proposed 'flat best-of-N' control).
- pw_mcts: AutoSR's progressive-widening Monte Carlo tree search over research states, ported from AutoSR's
  agonsr/scripts/mcts.py (same defaults: UCB c = 10, widening k = 1, alpha = 0.5, midrank percentile rewards,
  subtree reward sum over visits). One expansion = up to `depth` planner decisions from a copy of the parent state.

Every investigation has its own models, history and reasoning (a branch sees its ancestors, not its siblings). The ledger,
the data, the record of formulas tried and the run's false-rejection budget are shared (v3 scoping: a branch sees target
facts and the candidate facts about models it holds). The score of a state uses only the data the system has:
first the sufficiency verdict on its best model (supported > not decided > rejected), then BIC."""
import copy
import math
import time

RANK = {"supported": 2, "rejected": 0}


def score(e):
    """Like AutoSR's reviewer, which reruns key computations before it scores: a state whose best model has not been
    tested for sufficiency is tested now (a tool, not an LLM; cached in the shared ledger, counted in the error budget)."""
    b = e.final if e.done and e.final is not None else e.best()
    if b is None:
        return (-1, -math.inf)
    nm = "; ".join(c.name for c in b.fit.coords); k = f"coordinates_suffice[{nm}]"
    if e.ledger.status(k) in ("untested", "reopened"):
        try:
            e.do_test_sufficiency(node=b.id)
        except Exception:
            pass
    return (RANK.get(e.ledger.status(k), 1), -float(b.fit.bic))


def clone(e):
    memo = {id(o): o for o in (e.src, e.src.X, e.src.y, e.ledger, e.pool_, e.shared, e.planner, e.log)}
    return copy.deepcopy(e, memo)


def begun_with(states):
    return [f"{h['action']} {h['args']}" for s in states for h in s.history[:1]]


def run_steps(e, k, counter, budget):
    for _ in range(k):
        if e.done or counter[0] >= budget:
            break
        e.step(); counter[0] += 1


def finish(e):
    if e.final is None and e.nodes:
        e.final = e.best()
    e.snap(); return e


def greedy(make, budget):
    e = make(); t0 = time.time(); e.max_steps = budget; e.run(); e.seconds = time.time() - t0; e.search_log = [dict(states=1, decisions=len(e.history))]; return e


def best_of(make, budget, n=3):
    root = make(); t0 = time.time(); counter = [0]; done = []; per = budget//n
    for j in range(n):
        e = clone(root); e.hint = ("Other investigations of this problem began with: " + "; ".join(begun_with(done)) + ". Start differently if that is reasonable.") if done else None
        run_steps(e, per, counter, budget); e.hint = None; done.append(e)
    b = max(done, key=score); finish(b); b.seconds = time.time() - t0
    b.search_log = [dict(investigation=j, decisions=len(s.history), score=list(score(s))) for j, s in enumerate(done)]; return b


def midrank(s, scores):
    below = sum(1 for q in scores if q < s); at = sum(1 for q in scores if q <= s); return 10.*(below + at)/2/len(scores)


def pw_mcts(make, budget, depth=3, c=10., pw_k=1., pw_alpha=.5):
    root = dict(id=0, parent=None, children=[], visits=0, state=make(), score=None, terminal=False); T = [root]; t0 = time.time(); counter = [0]

    def rewards():
        sc = [n["score"] for n in T if n["score"] is not None]; return {n["id"]: midrank(n["score"], sc) for n in T if n["score"] is not None}

    def subtree(R, n):
        return R.get(n["id"], 0.) + sum(subtree(R, T[k]) for k in n["children"])

    def ucb(R, p, ch):
        if ch["visits"] == 0: return math.inf
        return subtree(R, ch)/ch["visits"] + c*math.sqrt(math.log(max(p["visits"], 1))/ch["visits"])

    def widen(n):
        return len(n["children"]) < pw_k*(max(n["visits"], 1)**pw_alpha)

    def select():
        R = rewards()
        def search(n, w):
            if not n["terminal"] and (not w or widen(n)):
                return n
            for k in sorted(n["children"], key=lambda k: ucb(R, n, T[k]), reverse=True):
                got = search(T[k], w)
                if got is not None: return got
            return None
        return search(root, True) or root if not root["terminal"] else search(root, False)

    while counter[0] < budget:
        p = select()
        if p is None: break
        e = clone(p["state"]); sib = [T[k]["state"] for k in p["children"]]
        if sib:   # siblings' first moves only, as in best_of; never their results or reasoning
            moves = [f"{h['action']} {h['args']}" for s in sib for h in s.history[len(p["state"].history):len(p["state"].history) + 1]]
            e.hint = "Other investigations from this same state began with: " + "; ".join(moves) + ". Start differently if that is reasonable."
        before = counter[0]; run_steps(e, depth, counter, budget); e.hint = None
        if counter[0] == before: break
        n = dict(id=len(T), parent=p["id"], children=[], visits=0, state=e, score=score(e), terminal=e.done); T.append(n); p["children"].append(n["id"])
        q = n
        while q is not None:
            q["visits"] += 1; q = T[q["parent"]] if q["parent"] is not None else None
    best = max((n for n in T if n["score"] is not None), key=lambda n: n["score"]); b = finish(best["state"]); b.seconds = time.time() - t0
    b.search_log = [dict(id=n["id"], parent=n["parent"], visits=n["visits"], depth_steps=len(n["state"].history), score=None if n["score"] is None else list(n["score"]), terminal=n["terminal"],
                         moves=[h["action"] for h in n["state"].history[len(T[n["parent"]]["state"].history) if n["parent"] is not None else 0:]]) for n in T]
    b.chosen = best["id"]; return b
