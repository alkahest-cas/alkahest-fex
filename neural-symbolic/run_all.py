"""All runs behind the README tables. python run_all.py rules|llm"""
import itertools, json, os, sys, traceback
from multiprocessing import Pool

def one(a):
    t, (ap, sm), sg, seed, pl = a; fn = f"results/runs/{t}-{ap}{'-' + sm if ap == 'data' else ''}-{pl}-n{sg:g}-s{seed}.json"
    if os.path.exists(fn): return fn, "kept"
    try:
        from run_demo import study
        r = study(t, ap, pl, sm, sg, seed, verbose=False, baselines=pl == "rules" and sg == 1e-3 and seed < 3); json.dump(r, open(fn, "w"), indent=1, default=str); return fn, r["structure_correct"]
    except Exception:
        return fn, "FAILED " + traceback.format_exc()[-600:]

if __name__ == "__main__":
    from ansl.targets import TARGETS
    os.makedirs("results/runs", exist_ok=True); A = [("query", "broad"), ("data", "broad"), ("data", "iid")]
    jobs = list(itertools.product(TARGETS, A, (1e-3, 1e-2), range(5), ["rules"])) if sys.argv[1] == "rules" else list(itertools.product(TARGETS, A, (1e-3,), range(1), ["llm"]))
    with Pool(20 if sys.argv[1] == "rules" else 4, maxtasksperchild=4) as p:
        for q in p.imap_unordered(one, jobs, chunksize=1): print(*q, flush=True)
