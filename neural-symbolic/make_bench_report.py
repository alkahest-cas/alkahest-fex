"""results/bench/*.jsonl -> results/benchmark.md"""
import collections, json, os, re
import numpy as np
from bench_table import load, family
B = "results/bench/"; out = []; add = lambda *a: out.extend(a); get = lambda f: rescore(load(B + f)) if os.path.exists(B + f) else []
good = lambda R: [r for r in R if "failed" not in r]; med = lambda v: "–" if not len(v) else f"{100*np.median(v):.2f}%"
claim = lambda r: r["explained"] and r["suffice"] == "supported"


NM = {"query": "1. query", "broad": "2. table, broad", "iid": "2. table, i.i.d."}


def wil(k, n):
    """95% Wilson interval."""
    if not n: return "–"
    p, z = k/n, 1.96; c = (p + z*z/2/n)/(1 + z*z/n); h = z*np.sqrt(p*(1-p)/n + z*z/4/n/n)/(1 + z*z/n); return f"{k}/{n} ({100*max(c-h, 0):.0f}–{100*min(c+h, 1):.0f}%)"


def rescore(R):
    """bench.py cannot compare a formula on a position-weighted average over the whole range, and leaves 'right' out. Compare the form instead."""
    for r in good(R):
        for f in r["forms"]:
            if f["value"] and "right" not in f: f["right"] = family(f["value"]) == f["true_form"]
    return R


def split(R): ok = good(R); return [r for r in ok if r["structure_ok"] is not None], [r for r in ok if r["structure_ok"] is None]
NM = {"query": "1. query", "broad": "2. table, broad", "iid": "2. table, i.i.d."}
def tables(R, title):
    """Structure, facts and formulas for one test set."""
    G = collections.defaultdict(list); [G[r["arm"], r["sigma"]].append(r) for r in R]; K = sorted(G, key=lambda k: (k[1], list(NM).index(k[0])))
    add(f"\n# {title}\n", "## Structure and facts\n", "| Approach | noise | structure right (95% interval) | same span of inner functions | claimed but wrong | facts wrong / checked | controls: no false claim | runs that crashed |", "|---|---|---|---|---|---|---|---|")
    for a, s in K:
        S, C = split(G[a, s]); add(f"| {NM[a]} | {s:g} | {wil(sum(r['structure_ok'] for r in S), len(S))} | {sum(r['span_ok'] for r in S)}/{len(S)} | {sum(claim(r) and not r['structure_ok'] for r in S)} | {sum(len(r['facts_wrong']) for r in S + C)}/{sum(sum(r['facts_checked'].values()) for r in S + C)} | {sum(not claim(r) for r in C)}/{len(C)} | {len(G[a, s]) - len(good(G[a, s]))} |")
    F = ["single", "additive2", "additive3", "joint", "weighted"]; add("\n## Structure right, by family\n", "| Approach | noise | " + " | ".join(F) + " |", "|---|---|" + "---|"*len(F))
    for k in K: add(f"| {NM[k[0]]} | {k[1]:g} | " + " | ".join((lambda Q: f"{sum(r['structure_ok'] for r in Q)}/{len(Q)}")([r for r in split(G[k])[0] if r["truth"]["family"] == f]) for f in F) + " |")
    add("\n## Formulas for outer functions (components whose structure is right)\n", "| Approach | noise | named / right, true form in library | named / right, other formula | named, no formula exists | left undecided |", "|---|---|---|---|---|---|")
    for k in K:
        F = [f for r in split(G[k])[0] for f in r["forms"]]; q = lambda c: [f for f in F if f["truth"] == c]; sel = lambda L: [f for f in L if f["verdict"] == "selected"]; cell = lambda c: f"{len(sel(q(c)))} of {len(q(c))} / {sum(bool(f.get('right')) for f in sel(q(c)))} right"
        add(f"| {NM[k[0]]} | {k[1]:g} | {cell('library')} | {cell('other formula')} | {len(sel(q('no formula')))} of {len(q('no formula'))} | {sum(f['verdict'] == 'undecided' for f in F)} |")
    return G


tables(get("test2.jsonl"), "Final engine (v2), fresh targets (seeds 200 and up)")
T = get("test.jsonl") + get("test_iid.jsonl"); G = tables(T, "First frozen engine (v1), first test set (seeds 0 and up)")
add("\n# Everything below was run with the v1 engine on the first test set\n")
D = collections.defaultdict(dict)
if os.path.exists(B + "ds_test.jsonl"):
    for r in map(json.loads, open(B + "ds_test.jsonl")): D[r["sigma"], r["seed"]][r["config"]] = r
add("\n## Error on noise-free test inputs against tuned DeepSets (same targets)\n", "| noise | targets | ANSL, query | ANSL, same table | DeepSets, best of its configurations per target | ANSL better than DeepSets (same table) | DeepSets, position-weighted targets left out | ANSL, same |", "|---|---|---|---|---|---|---|---|")
for s in sorted({k[0] for k in D}):
    full = max(len(v) for v in D.values()); E = {a: {r["seed"]: r for r in good(G.get((a, s), []))} for a in ("query", "broad")}; I = sorted(i for (q, i), v in D.items() if q == s and len(v) == full and i in E["query"] and i in E["broad"]); ds = {i: min(D[s, i].values(), key=lambda r: r["val"])["error"]["broad"] for i in I}; e = lambda a, J: [E[a][i]["error"]["broad"] for i in J]; J = [i for i in I if E["broad"][i]["truth"]["family"] != "weighted"]
    if I: add(f"| {s:g} | {len(I)} | {med(e('query', I))} | {med(e('broad', I))} | {med([ds[i] for i in I])} | {sum(E['broad'][i]['error']['broad'] < ds[i] for i in I)}/{len(I)} | {med([ds[i] for i in J])} | {med(e('broad', J))} |")
ALL = {(r["seed"], r["arm"], r["sigma"]): r for r in good(T + get("noisy.jsonl"))}
add("\n## More noise (seeds 0–39)\n", "| Approach | noise | structure right | claimed but wrong | facts wrong / checked | named formulas right | median error |", "|---|---|---|---|---|---|---|")
for arm in ("query", "broad"):
    for s in (1e-3, 1e-2, 3e-2, 1e-1):
        S, C = split([r for (i, a, g), r in ALL.items() if i < 40 and a == arm and g == s])
        if S: F = [f for r in S for f in r["forms"] if f["verdict"] == "selected"]; add(f"| {NM[arm]} | {s:g} | {sum(r['structure_ok'] for r in S)}/{len(S)} | {sum(claim(r) and not r['structure_ok'] for r in S)} | {sum(len(r['facts_wrong']) for r in S + C)}/{sum(sum(r['facts_checked'].values()) for r in S + C)} | {sum(bool(f['right']) for f in F)} of {len(F)} | {med([r['error']['broad'] for r in S])} |")
add("\n## Ablations (each row compares the same targets and data; full system / without the part)\n", "| Removed | Approach | noise | targets | structure right | wrong facts / facts asserted | named formulas that are wrong | structure claimed but wrong |", "|---|---|---|---|---|---|---|---|")
for a, nm in (("learned", "learning the span of inner functions"), ("power", "detection limits (undecided counts as supported)"), ("coverage", "range coverage and price for tried formulas"), ("active", "max-disagreement queries (random instead)")):
    A = good(get(f"abl_{a}.jsonl"))
    if a == "power": A = [r for r in A if r["arm"] == "iid" or r["sigma"] > .02]
    for arm in ("query", "broad", "iid"):
        for s in (1e-3, 1e-2, 3e-2, 1e-1):
            P = [(ALL[k], r) for r in A if (k := (r["seed"], r["arm"], r["sigma"])) in ALL and r["arm"] == arm and r["sigma"] == s]
            if not P: continue
            def four(R): F = [f for r in R for f in r["forms"] if f["verdict"] == "selected"]; S = [r for r in R if r["structure_ok"] is not None]; return f"{sum(r['structure_ok'] for r in S)}/{len(S)}", f"{sum(len(r['facts_wrong']) for r in R)}/{sum(sum(r['facts_checked'].values()) for r in R)}", f"{sum(not f['right'] for f in F)} of {len(F)}", f"{sum(claim(r) and not r['structure_ok'] for r in R)}"
            x, y = four([q[0] for q in P]), four([q[1] for q in P]); add(f"| {nm} | {NM[arm]} | {s:g} | {len(P)} | " + " | ".join(f"{u} → {v}" for u, v in zip(x, y)) + " |")
for f, key, ttl in (("dim.jsonl", "d", "Number of inputs d (noise 0.001)"), ("rows.jsonl", "n", "Rows in the table (noise 0.01, broad)")):
    R = get(f); base = [r for r in T if r["seed"] < 40 and r["arm"] != "iid" and r["sigma"] == (1e-3 if key == "d" else 1e-2) and (key == "d" or r["arm"] == "broad")]; H = collections.defaultdict(list)
    for r in R + (base if R else []): H[r[key], r["arm"]].append(r)
    if H:
        add(f"\n## {ttl}\n", f"| {key} | approach | structure right | claimed but wrong | median error | crashed |", "|---|---|---|---|---|---|")
        for k in sorted(H): S, C = split(H[k]); add(f"| {k[0]} | {NM[k[1]]} | {sum(r['structure_ok'] for r in S)}/{len(S)} | {sum(claim(r) and not r['structure_ok'] for r in S)} | {med([r['error']['broad'] for r in S])} | {len(H[k]) - len(good(H[k]))} |")
rows = []
for nm in ("sonnet", "qwen3.5-4b", "olmo3-7b"):
    A = get(f"llm_{nm}.jsonl")
    for r in A:                                                    # a planner that never built a model has failed, not crashed
        if "failed" in r: r.update(structure_ok=None if (tw := ALL[r["seed"], r["arm"], 1e-3])["structure_ok"] is None else False, forms=[], explained=False, suffice="untested", calls=float("nan"))
    for arm in ("query", "broad"):
        Q = {r["seed"]: r for r in A if r["arm"] == arm}; W = {r["seed"]: r for r in good(G.get((arm, 1e-3), [])) if r["seed"] in Q}; I = [i for i in Q if i in W]
        if not I: continue
        def cells(X):
            S = [X[i] for i in I if X[i]["structure_ok"] is not None]; F = [f for r in S for f in r["forms"]]; se = [f for f in F if f["verdict"] == "selected"]; oth = [f for f in F if f["truth"] == "other formula"]; return f"{sum(r['structure_ok'] for r in S)}/{len(S)} | {sum(claim(r) and not r['structure_ok'] for r in S)} | {sum(bool(f.get('right')) for f in se)} of {len(se)} | {sum(f['verdict'] == 'selected' and bool(f.get('right')) for f in oth)} / {sum(f['verdict'] == 'undecided' and bool(f.get('right')) for f in oth)} of {len(oth)}"
        rows += [f"| {nm} | {NM[arm]} | {len(I)} ({sum('failed' in Q[i] for i in I)} built no model) | {cells(Q)} | {np.nanmean([Q[i]['calls'] for i in I]):.1f} |", f"| fixed rules, same targets | {NM[arm]} | {len(I)} | {cells(W)} | 0 |"]
if rows: add("\n## Planners (noise 0.001)\n", "| Planner | approach | runs | structure right | claimed but wrong | named formulas that are right | outside-library formulas: named and right / right but undecided | calls per run |", "|---|---|---|---|---|---|---|---|", *rows)
if os.path.exists(B + "scaling.json"):
    s = json.load(open(B + "scaling.json")); f = lambda v: "–" if v is None else f"{v:,.0f}"
    add(f"\n## Samples needed to separate two outer functions that agree up to order k−1 (noise {s['sigma']}, power 90%)\n", "| k | d | i.i.d., formula | i.i.d., simulated | designed, simulated |", "|---|---|---|---|---|", *[f"| {r['k']} | {r['d']} | {f(r['iid_theory'])} | {f(r['iid_simulated'])} | {f(r['designed_simulated'])} |" for r in s["rows"]])
open("results/benchmark.md", "w").write("\n".join(out) + "\n"); print("\n".join(out))
