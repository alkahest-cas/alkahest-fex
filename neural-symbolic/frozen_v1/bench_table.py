"""Aggregate bench.py output: python bench_table.py FILE.jsonl [--by family]"""
import collections, json, re, sys
import numpy as np


def family(v):
    """'(31/19)/(1+(13/5)^2*w^2)' -> 'a/(1+b^2*w^2)'"""
    n = iter("abce"); return re.sub(r"\(-?\d+(/\d+)?\)", lambda m: next(n), v)


def load(f):
    R = {}
    for r in map(json.loads, open(f)):
        R[r["seed"], r["arm"], r["sigma"], r["d"], r["n"], r["budget"], r["rep"], r["planner"], r["model"], tuple(r["ablate"])] = r
    return list(R.values())


def row(R):
    ok = [r for r in R if "failed" not in r]; S = [r for r in ok if r["structure_ok"] is not None]; C = [r for r in ok if r["structure_ok"] is None]; F = [f for r in S for f in r["forms"]]; sel = [f for f in F if f["verdict"] == "selected" and "right" in f]
    claim = lambda r: r["explained"] and r["suffice"] == "supported"; lib = [f for f in F if f["truth"] == "library"]; nof = [f for f in F if f["truth"] == "no formula"]
    return dict(runs=len(R), failed=len(R) - len(ok), structure_right=f"{sum(r['structure_ok'] for r in S)}/{len(S)}", span_right=f"{sum(r['span_ok'] for r in S)}/{len(S)}", claimed_but_wrong=sum(claim(r) and not r["structure_ok"] for r in S), claimed_and_right=sum(claim(r) and r["structure_ok"] for r in S),
                facts=sum(sum(r["facts_checked"].values()) for r in ok), facts_wrong=sum(len(r["facts_wrong"]) for r in ok), controls_flagged=f"{sum(not claim(r) for r in C)}/{len(C)}", forms_selected_right=f"{sum(f['right'] for f in sel)}/{len(sel)}",
                library_forms_found=f"{sum(f['verdict'] == 'selected' and f.get('right', False) for f in lib)}/{len(lib)}", no_formula_named=f"{sum(f['verdict'] == 'selected' for f in nof)}/{len(nof)}", median_error_pct=round(100*float(np.median([r["error"]["broad"] for r in S])), 3) if S else None, median_error_inside_pct=round(100*float(np.median([r["error"]["broad_inside"] or np.nan for r in S])), 3) if S else None, sec=round(float(np.median([r["seconds"] for r in ok])), 1) if ok else None)


if __name__ == "__main__":
    R = load(sys.argv[1]); by = sys.argv[3:] if "--by" in sys.argv else []; G = collections.defaultdict(list)
    for r in R:
        if "failed" in r and by: continue
        G[(r["arm"], r["sigma"], *[str(r["truth"].get(b, r.get(b))) for b in by])].append(r)
    for k in sorted(G, key=str): print(*k, "|", " ".join(f"{a}={b}" for a, b in row(G[k]).items()))
