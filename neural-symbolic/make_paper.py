"""Build paper.html from paper.src.html, results/runs, results/paper_curves.json and results/bench/scaling.json."""
import json, math, re
from html import escape

C = json.load(open("results/paper_curves.json")); S = json.load(open("results/bench/scaling.json"))
FN = {  # name: (short label, hidden function)
    "mixed": ("One formula, one network", "g(⟨t²⟩) + 0.3 sin⟨t⟩"), "three_coords": ("Three averages", "g(⟨t²⟩) + 0.3 sin⟨t⟩ + tanh(2⟨t³⟩)"),
    "symbolic": ("Fully symbolic", "⟨sin 2t + t²⟩"), "exotic": ("Outside the library", "tanh(4z) + 0.2z, z = ⟨t e<sup>−3t²</sup>⟩"),
    "interacting": ("Interacting averages", "g(⟨t²⟩) · (1 + 0.5⟨t⟩)"), "weighted": ("Position matters", "g(⟨t²⟩) + 0.3 sin⟨a<sub>i</sub>t⟩, a<sub>i</sub> from 0.5 to 1.5"),
    "unstructured": ("No such structure", "a random network of all 100 inputs")}
WAYS = {"query": "Queries", "data-broad": "Broad table", "data-iid": "I.i.d. table"}
NOTE = {
    "mixed-query": "It names the sine and leaves g as a small network, because none of the 11 formulas it tried fits g.",
    "mixed-data-broad": "A cubic and a sine fit the table equally well (BIC gap 0.2), so it uses the cubic but records the form as undecided. It asks for rows where the average of x<sub>i</sub> is close to 1.",
    "mixed-data-iid": "The average of x<sub>i</sub> never leaves ±0.21 here, where a sine is a straight line. It fits a line, marks four claims undecided, and its error on broad inputs is 92%.",
    "three_coords-query": "All three averages are found, two outer functions are named correctly, and g stays a network.",
    "three_coords-data-broad": "The tanh is named. Sine or cubic is again left undecided.",
    "three_coords-data-iid": "It merges ⟨t⟩ and ⟨t³⟩ into one average of t + 6.64t³ inside an arctangent. It does mark that formula as undecided.",
    "symbolic-query": "The whole function is recovered with three fitted numbers.",
    "symbolic-data-broad": "Same result from a fixed table.",
    "symbolic-data-iid": "The inner function is right even here. The outer function looks like the identity, but the data cover too little of the range to say so.",
    "exotic-query": "The inner function is not in the library, so it is learned as a curve. The outer function is named tanh, which is within 5% of the true tanh(4z) + 0.2z. When Claude chose the steps instead of the rules, it also named the inner function: t·exp(−3t²).",
    "exotic-data-broad": "The learned inner function and tanh again, from 2,500 rows.",
    "exotic-data-iid": "The inner function is right. It prefers an arctangent outside and marks that as undecided.",
    "interacting-query": "It explains the product by adding three terms instead of one joint function. The fit is good (0.4% error), but the structure is not the true one. Its own test of additivity came back undecided.",
    "interacting-data-broad": "One joint network of two averages. They are mixtures of ⟨t⟩ and ⟨t²⟩ that carry the same information.",
    "interacting-data-iid": "The right joint structure, although its accuracy does not carry over to broad inputs. Where ⟨t⟩ is ±0.5 the table has no data, so no learned curve is drawn.",
    "weighted-query": "It rejects permutation symmetry and learns the 100 position weights. The sine fits best but stays undecided.",
    "weighted-data-broad": "The weights are found from the table. Cubic or sine is undecided.",
    "weighted-data-iid": "The weights are found, but over this narrow range the sine looks like a line.",
    "unstructured-query": "It reports that its best model does not explain the data. No structure is claimed.",
    "unstructured-data-broad": "The structure search fails, so it falls back to a plain network and says so.",
    "unstructured-data-iid": "It reports that its best model does not explain the data."}


def num(m):
    v = float(m[0]); s = f"{v:.3g}" if abs(v) < 1000 else f"{v:.0f}"; return s.replace("-", "−")


def pretty(s):
    """const + (0.299683)*<t>+(-0.0478842)*<t>^3 + N(t^2)  ->  readable HTML"""
    s = s.replace("weighted t", "aᵢt").replace("const + ", "").replace("learned_1", "φ₁").replace("learned_2", "φ₂").replace("<learned>", "<φ>").replace("(learned)", "(φ)")
    s = re.sub(r"\((-?\d+)/(\d+)\)", lambda m: f"({int(m[1])/int(m[2]):.6g})", s)
    s = re.sub(r"N\((.*?)\)(?= \+|$)", lambda m: "N(" + ", ".join(f"<{q}>" for q in m[1].split(", ")) + ")", s)
    s = re.sub(r"(?<![\w^])-?\d+\.?\d*(?:e-?\d+)?", num, s); s = re.sub(r"\((−?[\d.]+)\)", r"\1", s)
    s = re.sub(r"(?<![\d.])1\*", "", s).replace("*", "·").replace("^2", "²").replace("^3", "³").replace("+−", " − ").replace("+ −", "− ")
    s = re.sub(r"(?<=\S)\+(?=\S)", " + ", s); s = s.replace("<", "⟨").replace(">", "⟩")
    return escape(s)


def verdict(d):
    o = len(d["undecided"])
    if not d["structure_explains_data"]: return ["none", "Reports no structure"]
    if not d["structure_correct"]: return ["bad", "Wrong structure"]
    return ["ok", "Right structure" + (f", {o} claim{'s' if o > 1 else ''} undecided" if o else "")]


def r3(v):
    return [float(f"{q:.3g}") for q in v]


def pct(v):
    v *= 100; return f"{v:.2g}%" if v < 10 else f"{v:.0f}%"


runs = {}
for k, q in C["runs"].items():
    assert q["same_graph"], k
    d = json.load(open(f"results/runs/{k}-rules-n0.001-s0.json")); comps = []
    for c in q["comps"]:
        if "w" not in c: continue
        if c["text"] and max(map(abs, c["y"])) > 50:     # exported to 4 digits: too coarse here, so evaluate the formula itself
            c["y"] = [eval(c["text"].replace("^", "**"), {"exp": math.exp, "w": w}) for w in c["w"]]
        m = sum(c["y"])/len(c["y"]); m = m if abs(m) > 5*(max(c["y"]) - min(c["y"])) else 0; c["y"] = [v - m for v in c["y"]]   # a large constant would swamp the curve
        on = c["on"][0]; e = dict(x="φ" if on.startswith("learned") else on.replace("^2", "²").replace("^3", "³"), net=c["kind"] == "flex", w=r3(c["w"]), y=r3(c["y"]))
        e["x"] = re.sub(r"\(?(-?\d+\.\d+)\)?", lambda m: num([m[1]]), e["x"]).replace("*", "·").replace("+−", " − ").replace("+", " + ").replace("1·sin", "sin")
        if "tw" in c: e.update(tw=r3(c["tw"]), ty=r3(c["ty"]))
        comps.append(e)
    inner = [dict(t=r3(i["t"]), phi=r3(i["phi"]), true=r3(i["true"])) for i in q["inner"] if i["learned"] and i.get("mismatch", 1) < .05]
    runs[k] = dict(g=pretty(d["graph"]) if d["kind"] != "fully neural" else "one plain network of all inputs", v=verdict(d), n=d["rows_or_queries"], p=d["parameters"], e=[pct(d["error"]["iid"]), pct(d["error"]["broad"])],
                   note=NOTE[k], comps=comps if d["kind"] != "fully neural" else [], inner=inner, sc=[r3(q["scatter"][0]), r3(q["scatter"][1])], sl=[dict(v=s["v"], u=r3(s["u"]), m=r3(s["model"]), t=r3(s["true"]), i=s["inside"]) for s in q.get("slices", [])])
    print(f"{k:26}", runs[k]["g"], "|", runs[k]["v"][1], "|", [c["x"] for c in comps])

mark = {"ok": "●", "bad": "✕", "none": "○"}
table = "".join(f"<tr><th scope=row>{FN[f][0]}<small>{FN[f][1]}</small></th>" + "".join(f"<td class={runs[f'{f}-{w}']['v'][0]}><b>{mark[runs[f'{f}-{w}']['v'][0]]}</b> {runs[f'{f}-{w}']['v'][1]}<small>{runs[f'{f}-{w}']['e'][1]} error</small></td>" for w in WAYS) + "</tr>" for f in FN)
data = dict(fn=FN, ways=WAYS, runs=runs, scale=[[q["d"], q["iid_theory"], q["iid_simulated"]] for q in S["rows"] if q["k"] == 3])
src = open("paper.src.html").read(); assert src.count("/*DATA*/") == src.count("<!--EXAMPLES-->") == 1
out = src.replace("<!--EXAMPLES-->", table).replace("/*DATA*/", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
open("paper-v1.html", "w").write(out); print(len(out)//1024, "KB")
