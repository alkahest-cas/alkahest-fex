"""Two planners behind one interface: fixed rules, and an LLM that sees only the research state."""
import json
import os
import re
import subprocess
import tempfile


class RulePlanner:
    name = "rules"

    def __init__(self):
        self.tried = set()

    def once(self, k):
        if k in self.tried:
            return False
        self.tried.add(k); return True

    def next(self, e):
        L, q = e.ledger, e.src.can_query
        if q:
            if self.once("sym"): return "symmetry halves the problem first", "test_symmetry", {}
            if self.once("add"): return "check whether f is a plain sum", "test_additive", {}
            if L.status("permutation_invariant") != "rejected" and self.once("inner"): return "count the pooled averages and see their inner functions", "measure_inner", {}
            if self.once("acq"): return "collect points that cover the coordinates", "acquire", dict(n=1500)
            if self.once("build"): return "fits on stored data are sharper than the curves: compare models", "select_coordinates", {}
            if L.status("coordinates_selected") == "undecided" and e.src.budget - e.src.used > 2000 and self.once("more"): return "sets of averages tie: collect more points", "acquire", dict(n=1500)
            if "more" in self.tried and self.once("again"): return "compare again with more data", "select_coordinates", {}
        elif self.once("sel"):
            return "compare small sets of averages on the table", "select_coordinates", {}
        b = e.best(); f = b.fit; nm = "; ".join(c.name for c in f.coords)
        if not q and self.once("sym"): return "does position matter?", "test_symmetry", dict(node=b.id)
        if e.position_matters(f) and not any(c.weights is not None for c in f.coords) and self.once("relax"): return "position matters: allow weights", "relax_symmetry", dict(node=b.id)
        if len(f.coords) > 1 and all(len(c.on) == 1 for c in f.comps) and self.once("out" + nm): return "check that the averages act additively", "test_outer_additive", dict(node=b.id)
        if L.status(f"outer_additive[{nm}]") == "rejected" and len(f.coords) < 3 and all(c.weights is None and c.cheb is None for c in f.coords) and self.once("joint" + nm): return "they interact: use one joint function", "build", dict(inner=[c.formula for c in f.coords], structure="joint")
        if self.once("suf" + nm): return "are these averages enough?", "test_sufficiency", dict(node=b.id)
        if L.status(f"coordinates_suffice[{nm}]") == "rejected" and all(c.weights is None for c in f.coords):
            if self.once("addc" + nm) and len(f.coords) < 4: return "something is missing: add an average", "add_coordinate", dict(node=b.id)
            if not q and e.wide and self.once("pair" + nm) and len(f.coords) < 4: return "still missing: learn a neighbour-pair average", "add_learned_pair", dict(node=b.id)
        if e.wide and len(f.coords) > 1 and L.status(f"coordinates_suffice[{nm}]") == "supported" and self.once("drop" + nm): return "the averages suffice: is one of them unnecessary?", "drop_coordinate", dict(node=b.id)
        if any(c.cheb is not None for c in f.coords) and self.once("syminner"): return "name the learned inner function", "symbolise_inner", dict(node=b.id)
        if len(f.comps) == len(f.coords):                           # v3: properties the problem states are checked before formulas are tried
            for i, c in enumerate(f.comps):
                for pr in e.context.get("priors", ()):
                    if pr["coordinate"] == f.coords[c.on[0]].name and self.once(f"prior{i}{nm}{pr['property']}"): return "the problem states a property of this curve: check it and require it", "check_property", dict(node=b.id, component=i, property=pr["property"], require=True, source="problem")
        for i, c in enumerate(f.comps):
            if c.kind == "flex" and len(c.on) == 1 and self.once(f"sym{i}{nm}"): return "try formulas for this component", "symbolise", dict(node=b.id, component=i)
        if q and e.rivals and (e.history[-1]["action"] != "discriminate" or e.history[-1]["ok"]) and self.once(f"disc{sum(str(t).startswith('disc') for t in self.tried)}") and sum(str(t).startswith("disc") for t in self.tried) <= 5: return "two formulas tie: query where they differ", "discriminate", dict(n=300)
        return "nothing left to test", "stop", dict(node=b.id)


SYSTEM = """You are the research planner of a system that learns an unknown function f on [-1,1]^d as a neural-symbolic graph:
f(x) = const + sum of outer functions of pooled averages <phi> = mean_i phi(x_i). Outer functions N(.) are neural until a formula replaces them.
Tests write facts with a status: supported, rejected or undecided ('undecided' means the test lacked power, so do not rely on it).
Aim for the simplest graph that explains the data: get the structure right first, then turn neural parts into formulas when the data support it.
Keep a part neural if no formula fits. A formula is only 'selected' (best of those tested); trying many formulas raises the bar. chi2_per_dof near 1 means the fit is at noise level; far above 1 means structure is missing.
Use 'propose' when the built-in library fails: look at the curve tables and suggest formulas of your own.
If the state has a 'problem' statement, use it: turn what it says about the function into checks (check_property), and require a property only when the
problem or solid domain knowledge says so. A check is decided by a test on the data, never by you; a required property the data reject is dropped.
Facts are scoped: 'target' facts hold for f whatever model you hold; other facts hold only for the model named in their key.
Reply with ONE JSON object and nothing else: {"why": "<one short sentence>", "action": "<name>", "args": {...}}"""


class LLMPlanner:
    name = "llm"

    def __init__(self, model="sonnet", url=None):
        self.url = url; self.model, self.calls, self.cost, self.dir = model, 0, 0., tempfile.mkdtemp(prefix="ansl-planner-")

    def ask(self, prompt):
        """No tools, no settings, empty working directory: the model cannot read the target's code."""
        if self.url:                                                 # any OpenAI-compatible server, e.g. a local vLLM
            import urllib.request
            b = dict(model=self.model, max_tokens=6000, temperature=.3, messages=[dict(role="system", content=SYSTEM), dict(role="user", content=prompt)])
            o = json.loads(urllib.request.urlopen(urllib.request.Request(self.url + "/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=900).read())
            self.calls += 1; return re.sub(r"(?s)^.*</think>", "", o["choices"][0]["message"]["content"] or "")
        r = subprocess.run(["claude", "-p", "--model", self.model, "--tools", "", "--setting-sources", "", "--no-session-persistence", "--system-prompt", SYSTEM, "--output-format", "json"],
                           input=prompt, capture_output=True, text=True, timeout=300, cwd=self.dir, env={k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_CODE_SESSION")})
        o = json.loads(r.stdout.strip().splitlines()[-1]); self.calls += 1; self.cost += o.get("total_cost_usd") or 0
        if o.get("is_error"):
            raise RuntimeError(str(o.get("result"))[:300])
        return o["result"]

    def next(self, e):
        hist = [dict(step=h["step"], action=h["action"], args=h["args"], result=json.loads(json.dumps(h["result"], default=str)) if h["step"] > len(e.history) - 3 else str(h["result"])[:160]) for h in e.history]
        msg = json.dumps(dict(state=e.view(), actions=e.legal(), history=hist, **({"note": e.hint} if getattr(e, "hint", None) else {})), default=str); err = ""
        for _ in range(3):
            t = self.ask(msg + err); m = re.search(r"\{.*\}", t, re.S)
            try:
                o = json.loads(m[0]); a = o.get("args") or {}
                if o["action"] in e.legal() and isinstance(a, dict):
                    return str(o.get("why", ""))[:300], o["action"], a
                err = f"\nYour last reply used an unavailable action: {o['action']}"
            except (TypeError, KeyError, ValueError):
                err = "\nYour last reply was not a valid JSON object."
        return "planner gave no valid action", "stop", {}
