"""v4: library-only formula search vs library + Alkahest FEX, same seeds, same engine otherwise."""
import json, sys, collections
def load(p): return {(r["seed"], r["arm"]): r for r in map(json.loads, open(p)) if "failed" not in r}
pre = sys.argv[1] if len(sys.argv) > 1 else ""; B, F = load(f"results/v4/{pre}base.jsonl"), load(f"results/v4/{pre}fex.jsonl"); keys = sorted(set(B) & set(F))
out = dict(runs=len(keys), failed=[sum("failed" in json.loads(l) for l in open(p)) for p in (f"results/v4/{pre}base.jsonl", f"results/v4/{pre}fex.jsonl")])
for arm in ("query", "broad"):
    for nm, D in (("library", B), ("library+FEX", F)):
        c = collections.defaultdict(lambda: [0, 0, 0, 0]); st = fw = fc = 0; sec = 0
        for k in keys:
            if k[1] != arm: continue
            r = D[k]; st += bool(r["structure_ok"]); fw += len(r["facts_wrong"]); fc += sum(r["facts_checked"].values()); sec += r["seconds"]
            for f in r["forms"]:
                q = c[f["truth"]]; q[0] += 1
                if f["verdict"] == "selected": q[1 if f.get("right") and f["truth"] != "no formula" else 2] += 1   # any name for a no-formula curve is a false formula
                elif f["verdict"] == "undecided": q[3] += 1
        n = sum(k[1] == arm for k in keys)
        out[f"{arm} {nm}"] = dict(structure_right=f"{st}/{n}", facts_wrong=f"{fw}/{fc}", mean_seconds=round(sec/n, 1), **{t: dict(components=v[0], named_right=v[1], named_wrong=v[2], undecided=v[3]) for t, v in sorted(c.items())})
ex = []
for k in keys:                                                   # components whose verdict differs between the arms
    for a, b in zip(B[k]["forms"], F[k]["forms"]):
        if (a["verdict"], a.get("right")) != (b["verdict"], b.get("right")):
            ex.append(dict(seed=k[0], arm=k[1], truth=a["truth"], true_form=a["true_form"], library=(a["verdict"], a["value"], a.get("right")), fex=(b["verdict"], b["value"], b.get("right"), b.get("error_full_range"))))
out["differences"] = ex
out["fex_time"] = dict(searches=sum(len(F[k]["fex_log"]) for k in keys), mean_seconds=round(sum(x["seconds"] for k in keys for x in F[k]["fex_log"])/max(1, sum(len(F[k]["fex_log"]) for k in keys)), 1), mean_skeletons=round(sum(x["scored"] for k in keys for x in F[k]["fex_log"])/max(1, sum(len(F[k]["fex_log"]) for k in keys))))
json.dump(out, open(f"results/v4/{pre}summary.json", "w"), indent=1, default=str); print(json.dumps(out, indent=1, default=str))
