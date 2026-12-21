"""Export one real research state for the project page: the worked example (mixed target, queries, fixed rules), captured
just before the planner's decision while a formula question is open. Writes results/research_state.json."""
import json
import numpy as np
from ansl.core import QuerySource
from ansl.engine import Engine
from ansl.planner import RulePlanner
from ansl.targets import TARGETS

np.seterr(all="ignore"); fn = TARGETS["mixed"][0]; src = QuerySource(fn, 100, 1e-3, 8000, 0); pl = RulePlanner(); snaps = []
nxt = pl.next
def watch(e):
    v = e.view(); d = nxt(e); snaps.append(dict(step=len(e.history) + 1, state=v, decision=dict(why=d[0], action=d[1], args=d[2]))); return d
pl.next = watch
e = Engine(src, pl); e.run()
open_q = [s for s in snaps if any(f.get("status") == "undecided" and k.startswith("form of") for k, f in s["state"]["facts"].items())]
pick = open_q[0] if open_q else snaps[len(snaps)//2]
json.dump(dict(picked=pick, steps=[(s["step"], s["decision"]["action"]) for s in snaps], final=e.final.describe(e.noise)["graph"]), open("results/research_state.json", "w"), indent=1, default=str)
print(pick["step"], pick["decision"], e.final.describe(e.noise)["graph"]); print(json.dumps(pick["state"], default=str)[:3000])
