"""Build paper.html: the whole project on one page (method, worked run, examples, benchmark, FEX follow-up).
Reads results/runs, results/paper_curves.json and fex-v4/results/v4. Run from neural-symbolic/."""
import json, collections, html, re
import numpy as np
import sys; sys.path.insert(0, "."); from make_paper_lib import FN, WAYS, NOTE, pretty, verdict, pct

C = json.load(open("results/paper_curves.json"))["runs"]; V4 = "fex-v4/results/v4/"
esc = html.escape


# ---------------------------------------------------------------- small line charts (inline SVG)
def chart(lines, x0, x1, cover=None, title="", cap="", W=300, H=180, p=28):
    ys = np.concatenate([np.asarray(y, float) for _, y, _ in lines]); lo, hi = float(np.min(ys)), float(np.max(ys)); pad = .08*(hi - lo or 1); lo, hi = lo - pad, hi + pad
    X = lambda v: p + (v - x0)/(x1 - x0)*(W - p - 8); Y = lambda v: 8 + (hi - v)/(hi - lo)*(H - p - 8)
    path = lambda xs, ys: "M" + " L".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(xs, ys))
    cov = f'<rect class=cov x="{X(cover[0]):.1f}" y="8" width="{X(cover[1]) - X(cover[0]):.1f}" height="{H - p - 8}"><title>range covered by the data</title></rect>' if cover else ""
    body = "".join(f'<path class={c} d="{path(x, y)}"/>' for x, y, c in lines)
    return f'''<figure><svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)}">{cov}
<line class=ax x1="{p}" y1="{H-p}" x2="{W-8}" y2="{H-p}"/><text class=tk x="{p}" y="{H-p+14}">{x0:.2f}</text><text class=tk x="{W-8}" y="{H-p+14}" text-anchor=end>{x1:.2f}</text>{body}</svg>
<figcaption><b>{title}</b>{cap}</figcaption></figure>'''


def fig1():
    out = []
    for c, t, cap in zip(C["mixed-query"]["comps"], ("⟨t⟩ → named", "⟨t²⟩ → stays a network"), ("<br><code>0.3·sin(w)</code> wins the comparison", "<br>none of 11 formulas fits g")):
        x0, x1 = min(c["tw"]), max(c["tw"]); out.append(chart([(c["tw"], c["ty"], "tru"), (c["w"], c["y"], "fx")], x0, x1, (c["lo"][0], c["hi"][0]), t, cap))
    return "".join(out)


# ---------------------------------------------------------------- the 21 example runs
def examples():
    mark = {"ok": "●", "bad": "✕", "none": "○"}; rows = ""
    for f in FN:
        cells = ""
        for w in WAYS:
            d = json.load(open(f"results/runs/{f}-{w}-rules-n0.001-s0.json")); v = verdict(d); g = pretty(d["graph"]) if d["kind"] != "fully neural" else "one plain network"
            cells += f'<td><span class={v[0]}>{mark[v[0]]} {v[1]}</span><br><span class=m>{pct(d["error"]["broad"])} error · </span><code>{g}</code></td>'
        rows += f"<tr><td><b>{FN[f][0]}</b><br><span class=m>{FN[f][1]}</span></td>{cells}</tr>"
    return rows


# ---------------------------------------------------------------- FEX follow-up
S = json.load(open(V4 + "b_summary.json"))
def load(p): return [r for r in map(json.loads, open(V4 + p)) if "failed" not in r]
def fam(rows):
    c = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        for f in r["forms"]:
            q = c[(f["truth"], f["true_form"])]; q[0] += 1; q[1] += f["verdict"] == "selected" and bool(f.get("right")) and f["truth"] != "no formula"
    return c
fb, ff = fam(load("b_base.jsonl")), fam(load("b_fex.jsonl"))
def cell(arm, nm, t):
    v = S[f"{arm} {nm}"][t]; return f'{v["named_right"]}<span class=m>/{v["components"]}</span>' + (f' <span class=bad>{v["named_wrong"]} wrong</span>' if v["named_wrong"] else "")
fexrows = "".join(f"<tr><td>{lab}</td><td>{cell('query','library',t)}</td><td>{cell('query','library+FEX',t)}</td><td>{cell('broad','library',t)}</td><td>{cell('broad','library+FEX',t)}</td></tr>"
                  for t, lab in (("library", "in the 11-formula library"), ("other formula", "closed form, not in the library"), ("no formula", "no closed form")))
famrows = "".join(f"<tr><td><code>{esc(k[1])}</code></td><td>{fb[k][1]}<span class=m>/{fb[k][0]}</span></td><td>{ff[k][1]}<span class=m>/{ff[k][0]}</span></td></tr>" for k in sorted([k for k in fb if k[0] == "other formula"], key=lambda k: -ff[k][1]))
def fexfig(p, form, title):
    r = next(r for r in json.load(open(V4 + p)) if r["true_form"] == form and r["formula_curve"]); z, t, g = r["z"], np.array(r["truth_curve"]), np.array(r["formula_curve"])
    return chart([(z, t, "tru"), (z, g, "fx")], z[0], z[-1], r["data_range"], f"{title} · error {100*np.std(g - t)/np.std(t):.2g}%", f'<br>true <code>{esc(form)}</code><br>named <code>{esc(r["formula"])}</code>')
fexfigs = "".join(fexfig(p, f, t) for p, f, t in (("ex_595.json", "sin(b*w+c)", "shifted sine"), ("ex_624.json", "exp(-(b*(w-c))^2)", "Gaussian bump"),
                                                   ("ex_671.json", "w/(1+b^2*w^2)", "rational"), ("ex_610.json", "GP sample", "false name: no closed form")))
sec = lambda a, n: S[f"{a} {n}"]["mean_seconds"]; ft = S["fex_time"]

# ---------------------------------------------------------------- every benchmark run, for the scrollable browser
CTRL = {"six averages": "control: depends on six averages (more than the system looks for)", "mlp": "control: a random network of all inputs", "neighbours": "control: products of neighbouring inputs"}
def avg(i): return "⟨aᵢt⟩" if i == "weighted t" else f"⟨{i}⟩"
def hidden(t):
    if t["family"] == "control": return CTRL.get(t["kind"], "control")
    if t["kind"] == "joint": return f"G({', '.join(avg(i) for i in t['inner'])}), G = {t['outer'][0][1]} (no formula)"
    return " + ".join(f"g{j+1}({avg(i)}) [no formula]" if o[0] == "no formula" else o[1].replace("w", avg(i)) for j, (i, o) in enumerate(zip(t["inner"], t["outer"])))
def status(r):
    claim = bool(r["explained"]) and r["suffice"] == "supported"
    if r["structure_ok"] is None: return "fc" if claim else "nc"
    return "ok" if r["structure_ok"] else "bad" if claim else "none"
def formtxt(f):
    v = f["verdict"]; tail = {"selected": ("right" if f.get("right") and f["truth"] != "no formula" else "wrong"), "undecided": "undecided", "neural": "stays a network"}.get(v, v)
    return f"{f['true_form']} → {html.unescape(pretty(f['value'])) if f.get('value') else '—'} ({tail})"
ACTS = []
def act(a):
    if a not in ACTS: ACTS.append(a)
    return ACTS.index(a)
RUNS = []
for path, label in (("results/bench/test2.jsonl", "benchmark"), (V4 + "b_base.jsonl", "FEX study: library"), (V4 + "b_fex.jsonl", "FEX study: +FEX")):
    for r in map(json.loads, open(path)):
        if "failed" in r: continue
        fw = len(r["facts_wrong"]); fc = sum(r["facts_checked"].values())
        RUNS.append([label, r["seed"], r["arm"], r["sigma"], hidden(r["truth"]), html.unescape(pretty(r["graph"])), status(r), [formtxt(f) for f in r["forms"]],
                     round(100*r["error"]["broad"], 3), fc, fw, r["used"], [act(a) + (0 if ok else 1000) for a, ok in r["actions"]]])
print(len(RUNS), "runs in the browser"); DJ = json.dumps(RUNS, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"); AJ = json.dumps(ACTS)

STEPS = [("Does order matter?", "Supported: shuffling the inputs changes nothing larger than 0.0006; an effect of 0.0053 would matter.", "120"),
         ("Is f a plain sum?", "Rejected: the mismatch is 0.37, about 70 times the size that matters.", "240"),
         ("How many averages?", "At least two. The measured curves match t and t².", "1,700"),
         ("Collect and compare models", "N(⟨t⟩) + N(⟨t²⟩) fits to noise level. The next best pair, t² and eᵗ, is 1,010 BIC points worse.", "1,500"),
         ("Do the averages add up?", "Supported: no interaction larger than 0.0017.", "240"),
         ("Are two averages enough?", "Supported: nothing larger than 0.0004 is left over.", "120"),
         ("A formula for N(⟨t²⟩)?", "No. The best of 11 formulas is 16,400 BIC points worse than the network, so the network stays.", "0"),
         ("A formula for N(⟨t⟩)?", "Undecided at first: sine leads cubic by 4.5 points. Queries where the two disagree most push the lead past 10.", "4 × 300")]
steps = "".join(f"<tr><td>{a}</td><td>{b}</td><td class=n>{c}</td></tr>" for a, b, c in STEPS)

doc = f'''<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Neural-symbolic learning with evidence</title>
<meta name="description" content="ANSL learns an unknown function of 100 inputs as a graph of averages, small networks and formulas, and records every structural claim as supported, rejected or undecided with its detection limit. Includes a worked run, 21 example runs, a benchmark on unseen random functions, and a follow-up where Alkahest's FEX names curves outside the formula library.">
<style>
:root,:root[data-theme]{{color-scheme:light;--bg:#fff;--fg:#191919;--mu:#666;--ln:#e4e4e4;--cov:#f3f3f3;--fx:#257de0;--bad:#c0392b;--ok:#1a7f37}}
*{{box-sizing:border-box;min-width:0}}
body{{background:var(--bg);color:var(--fg);font:15px/1.55 system-ui,-apple-system,sans-serif;max-width:880px;margin:40px auto;padding:0 20px}}
h1{{font-size:24px;line-height:1.2;margin:0 0 6px}} h2{{font-size:17px;margin:40px 0 8px}} h3{{font-size:15px;margin:20px 0 4px}} .meta,.m{{color:var(--mu)}} .meta{{font-size:13px}}
a{{color:var(--fx)}} code{{font:13px ui-monospace,monospace;overflow-wrap:anywhere}} .eq{{font:15px ui-monospace,monospace;margin:10px 0 10px 16px}}
table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}} th,td{{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid var(--ln);vertical-align:top}}
th{{font-weight:600;font-size:13px;color:var(--mu)}} td.n{{white-space:nowrap;text-align:right}} .scroll{{overflow-x:auto}} .ex td{{font-size:13px}}
.bad{{color:var(--bad)}} .ok{{color:var(--ok)}} .none{{color:var(--mu)}} ol,ul{{padding-left:20px}} li{{margin:4px 0}}
.figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:16px;margin:12px 0}} figure{{margin:0}} svg{{width:100%;height:auto}}
figcaption{{font-size:12px;color:var(--mu)}} figcaption b{{color:var(--fg)}}
.tru{{fill:none;stroke:var(--fg);stroke-width:2;stroke-dasharray:5 4}} .fx{{fill:none;stroke:var(--fx);stroke-width:2}} .cov{{fill:var(--cov)}} .ax{{stroke:var(--ln)}} .tk{{fill:var(--mu);font-size:10px}}
.key span{{display:inline-block;width:18px;height:0;vertical-align:middle;margin:0 4px 0 12px}} .key span:first-child{{margin-left:0}}
.filters{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:8px 0}} select,input{{font:inherit;font-size:14px;padding:6px 8px;border:1px solid var(--ln);border-radius:6px;background:var(--bg);color:var(--fg)}} input{{flex:1;min-width:180px}}
.box{{max-height:520px;overflow:auto;border:1px solid var(--ln);border-radius:6px}} .box table{{font-size:12px;min-width:980px}} .box th{{position:sticky;top:0;background:var(--bg);z-index:1}} .box td,.box th{{padding:5px 8px}}
.box tbody tr{{cursor:pointer}} .box tbody tr:hover{{background:var(--cov)}} .box tr.st td{{color:var(--mu);font-size:11px;cursor:default;background:var(--cov)}} .box ul{{margin:0;padding-left:14px}} .box li{{margin:0}}
.big td:first-child{{font-size:20px;font-weight:600;white-space:nowrap;width:1%;padding-right:16px}}
</style></head><body>
<h1>Learning an unknown function of 100 inputs, with evidence for each claim</h1>
<div class=meta>Autonomous neural-symbolic learning (ANSL), building on <a href="https://arxiv.org/abs/2608.16876">AutoSR</a> · working draft, 21 December 2026, not peer reviewed · Alkahest 3.15.1 · <a href="https://github.com/alkahest-cas/alkahest-fex/tree/main/neural-symbolic">code and raw runs</a></div>

<h2>In short</h2>
<table class=big>
<tr><td>92%</td><td>of structures right on 540 runs over random functions it had never seen, with queries or broad tables (496 of 540)</td></tr>
<tr><td>195/195</td><td>formulas it named are right</td></tr>
<tr><td>3/2,131</td><td>recorded facts are wrong. 80 of 80 controls without such structure get no false claim</td></tr>
<tr><td>0 → 14</td><td>of 31 curves outside the formula library named right per arm, once Alkahest's FEX joins the formula search, with none wrong</td></tr>
</table>

<h2>The problem</h2>
<p>An unknown f of 100 inputs x₁…x₁₀₀ in [−1, 1] depends on them through a few averages:</p>
<div class=eq>f(x) = F( avg φ₁(xᵢ), …, avg φᵣ(xᵢ) )</div>
<p>The number of averages r, the inner functions φ and the outer function F are all unknown. Some parts may have no formula at all. Below, ⟨t²⟩ is the average of xᵢ² and N(·) is a small network.</p>
<p>AutoSR searches over research states for one formula. ANSL keeps the research state but changes what it holds: a ledger of facts with their statistics, plus a graph of averages, networks and formulas. A part with no formula stays a network.</p>

<h2>How it works</h2>
<ol>
<li><b>Every claim is supported, rejected or undecided.</b> Each test also reports how large an effect could still be hidden. If that is above 2% of f's spread, the answer is undecided.</li>
<li><b>Test the structure.</b> Does the order of the inputs matter? Is f a plain sum? Are these averages enough? Do they add up?</li>
<li><b>Learn the inner functions</b> without a library: first the space the φ's span, then its additive parts. A curve is named only if a library function fits it.</li>
<li><b>Replace a network by a formula only when the data justify it.</b> The formula must beat the network on BIC after a charge for every formula tried, lead its closest rival by 10 points, and the data must cover half the range the average can take.</li>
<li><b>Spend queries on open questions.</b> When two formulas tie, evaluate f where they disagree most; with a fixed table, report which measurement would settle it. Fixed rules or a language model choose the next step; neither sees the hidden function.</li>
</ol>

<h3>The formula libraries</h3>
<table><tr><th>for</th><th>shapes tried (a, b are fitted constants)</th></tr>
<tr><td>outer curves, 11</td><td><code>a·w</code>, <code>a·w²</code>, <code>a·w + b·w²</code>, <code>a·w + b·w³</code>, <code>a·sin(b·w)</code>, <code>a·cos(b·w)</code>, <code>a·tanh(b·w)</code>, <code>a·exp(b·w)</code>, <code>a·atan(b·w)</code>, <code>a·log(1 + b²w²)</code>, <code>a/(1 + b²w²)</code></td></tr>
<tr><td>inner functions, 11</td><td><code>t</code>, <code>t²</code>, <code>t³</code>, <code>t⁴</code>, <code>|t|</code>, <code>sin 2t</code>, <code>cos 2t</code>, <code>sin 3t</code>, <code>cos 3t</code>, <code>eᵗ</code>, <code>tanh 3t</code>, and p + a·q for any two of them</td></tr></table>
<p class=m>An outer curve that none of the 11 fits stays a network. An inner function that none fits stays a learned curve. The FEX follow-up below adds a search over expression trees to the outer list.</p>

<h2>A worked run</h2>
<p>f(x) = g(⟨t²⟩) + 0.3 sin⟨t⟩, where g is the path of a forced Duffing oscillator and has no elementary formula. The system chooses where to evaluate f; noise 0.001, budget 8,000.</p>
<div class="m key"><span style="border-top:2px solid var(--fx)"></span>learned<span style="border-top:2px dashed var(--fg)"></span>true (hidden where they agree) · shaded: where the data lie</div>
<div class=figs>{fig1()}</div>
<table><tr><th>question</th><th>answer</th><th>queries</th></tr>{steps}</table>
<p>Result: <code>0.3·sin⟨t⟩ + N(⟨t²⟩)</code>, 0.05% error on broad inputs, from 5,478 evaluations. Alkahest bounds the named part with interval arithmetic: |network(w) − 0.3 sin w| ≤ 0.000243 for all w in [−0.94, 0.95].</p>

<h2>Choosing the inputs matters more than having many</h2>
<p>An average of many independent inputs barely moves, so an i.i.d. table shows only a thin slice of the outer function, and inside it different functions look alike. If two outer functions agree up to order k − 1, the i.i.d. samples needed grow like</p>
<div class=eq>N ≈ λσ²(3d)<sup>k</sup> / (k! β²),  λ ≈ 21</div>
<p>where β is the first term that differs, σ the noise and d the number of inputs (a derivation checked by simulation, not a theorem). For the sine above against a straight line, 10,000 i.i.d. samples were enough in 15% of trials; 30 designed samples in all of them. Hence three ways to see f: <b>queries</b>, a <b>broad table</b> (each row drawn from its own random distribution, so the averages vary), and an <b>i.i.d. table</b>.</p>

<h2>Seven functions, three ways to see them</h2>
<p class=m>100 inputs, noise 0.001, fixed rules, first seed. Error is on broad inputs, relative to f's spread.</p>
<div class=scroll><table class=ex><tr><th>hidden function</th><th>queries</th><th>broad table</th><th>i.i.d. table</th></tr>{examples()}</table></div>

<h2>On random functions it had never seen</h2>
<p>The seven functions above were chosen by hand, and an early version was overfitted to them (24 of 24 there, 4 of 9 on random functions). So the benchmark uses random functions: one to three inner functions, 40% outside the library, additive or interacting outer functions, sometimes position weights. The final system ran once on 150 new ones.</p>
<table><tr><th>way of seeing f</th><th>right structure</th><th>wrong structure claimed</th></tr>
<tr><td>queries or broad table</td><td>496/540</td><td>32/540</td></tr><tr><td>i.i.d. table</td><td>123/180</td><td class=m>no formula named</td></tr></table>
<h3>What else was measured</h3>
<ul>
<li><b>Accuracy is not the advantage.</b> A tuned DeepSets network is as accurate at low noise (0.08% vs 0.10% median error); at noise 0.01 ANSL is better (0.19% vs 0.32%). What ANSL adds is a small graph that can be read and checked.</li>
<li><b>A language model is not needed to plan.</b> Claude Sonnet and the fixed rules both get 18 of 18 structures. Two small open models get 40 and 31 of 72, against 70 for the rules.</li>
<li><b>More inputs do not hurt.</b> From 10 to 1,000 inputs, 33 to 36 of 36 structures are right at every size.</li>
<li><b>More noise means fewer answers, not wrong facts.</b> At noise 0.1, 15 of 36 structures are found and none of 84 facts is wrong.</li>
</ul>
<h3>Ablations</h3>
<table><tr><th>part removed</th><th>measure</th><th>with</th><th>without</th></tr>
<tr><td>learning inner functions without a library</td><td>right structures of 45 (queries, noise 0.01)</td><td>42</td><td>18</td></tr>
<tr><td>detection limits (undecided counted as supported)</td><td>wrong facts (queries, noise 0.1)</td><td>0/70</td><td>21/134</td></tr>
<tr><td>detection limits, broad tables</td><td>wrong facts (noise 0.1)</td><td>0/142</td><td>3/133</td></tr>
<tr><td>range coverage and the charge per formula</td><td>wrong among named formulas (i.i.d.)</td><td>none named</td><td>8/17</td></tr>
<tr><td>querying where formulas disagree (random points instead)</td><td>right structures of 45</td><td>42</td><td>42</td></tr></table>
<p class=m>The last row is a negative result. The comparisons in this section were measured with the previous version of the system on its own 150 functions.</p>

<h2 id=fex>Naming curves outside the library with Alkahest FEX</h2>
<p>The rules named none of the 162 formulas outside their 11-formula library. In this follow-up, Alkahest's FEX searches expression trees for each outer curve once the ledger has fixed its average, so the search is over one variable, not 100. About 650 trees per curve are scored, pruned and ranked by BIC; the best few join the library. Every tree scored is charged in the toll, with half the prior on the library and half on FEX's trees. A name is right if it is within 5% of the true curve over the whole possible range. 120 fresh random functions, noise 0.001, rule planner, same seeds with and without FEX.</p>
<table><tr><th>true curve</th><th>query · library</th><th>query · +FEX</th><th>broad · library</th><th>broad · +FEX</th></tr>{fexrows}</table>
<p class=m>Wrong facts: 0/442 (queries) and 0/307 (broad), with or without FEX. Structures found: {S["query library"]["structure_right"]} and {S["broad library"]["structure_right"]}, unchanged.</p>
<table><tr><th>outside-library family (both arms)</th><th>library</th><th>+FEX</th></tr>{famrows}</table>
<div class="m key" style="margin-top:16px"><span style="border-top:2px solid var(--fx)"></span>FEX formula<span style="border-top:2px dashed var(--fg)"></span>true (hidden where they agree) · shaded: where the data lie</div>
<div class=figs>{fexfigs}</div>
<ul>
<li>Time per run: {sec("query","library")} → {sec("query","library+FEX")} s (queries), {sec("broad","library")} → {sec("broad","library+FEX")} s (broad); one FEX search takes {ft["mean_seconds"]} s.</li>
<li>FEX rarely reaches <code>w/(1+b²w²)</code> (1/20) and never softplus (0/12) within its search.</li>
<li>1 of 118 no-formula curves got a name; it matches that random curve to 0.006% over the whole range, so the data cannot refute it.</li>
<li>11 of 28 correct new names carry 1–2 redundant parameters, e.g. <code>w·a·e/(c+b·w²)</code>.</li>
<li>A pilot on other seeds charged FEX's trees to library formulas too and lost 11 library names; the two-tier charge was tested only on the fresh seeds above.</li>
</ul>

<h2 id=runs>Every run</h2>
<p class=m>All {len(RUNS)} runs behind the numbers above: the final benchmark (150 unseen random functions, three ways, two noise levels) and both arms of the FEX study. Each row gives the hidden equation, the model found, the verdict and every formula decision. In hidden equations a, b, c are constants drawn for that run, and g is a random smooth curve with no formula. Click a row to see the steps taken.</p>
<div class=filters><select id=fs aria-label="study"><option value="">all studies</option><option>benchmark</option><option>FEX study: library</option><option>FEX study: +FEX</option></select>
<select id=fw aria-label="way"><option value="">all ways</option><option value=query>queries</option><option value=broad>broad table</option><option value=iid>i.i.d. table</option></select>
<select id=fv aria-label="verdict"><option value="">all verdicts</option><option value=ok>right structure</option><option value=bad>wrong structure claimed</option><option value=none>no structure claimed</option><option value=nc>control, no claim</option><option value=fc>control, false claim</option></select>
<input id=fq type=search placeholder="search equations, e.g. sin(b*w+c)" aria-label="search"><span id=fn class=m></span></div>
<div class=box><table id=rt><thead><tr><th>study</th><th>seed</th><th>way · noise</th><th>hidden equation</th><th>found</th><th>verdict</th><th>formulas: true → named</th><th>error</th><th>facts wrong</th></tr></thead><tbody></tbody></table></div>

<h2>What is new, and what is not</h2>
<p>Close precedents, from a short search rather than a systematic review: searching research states (AutoSR, OptScientist), learning from failed fits (A-SR), choosing informative experiments (LLM-AutoSciLab; active learning in symbolic regression with physical constraints; experimental design for missing physics), turning networks into formulas (SymTorch), interactive benchmarks (NewtonBench). What we did not find elsewhere is the combination: a ledger of structural facts, each with its evidence and detection limit, that decides where to sample, what to rule out and which parts stay neural.</p>

<h2>Limits</h2>
<ul>
<li>One class of functions: every structured target is a function of averages.</li>
<li>Wrong structures still happen: in 32 of 540 query and broad-table runs a close but wrong model passes the system's own tests.</li>
<li>I.i.d. tables are hard: 123 of 180 structures right, no formula named. Position weights are weak on tables (17 of 30, against 29 of 30 with queries).</li>
<li>"Right" uses our tolerances: 2% for inner functions, 5% for formulas over the whole range.</li>
<li>No comparison with AutoSR itself on these targets yet. Synthetic functions throughout.</li>
</ul>
<p class=meta>Experiments and text by Claude Code. Earlier interactive draft: <a href="paper-v1.html">paper-v1.html</a>.</p>
<script>{{
const D={DJ},A={AJ};
const V={{ok:["ok","right structure"],bad:["bad","wrong structure claimed"],none:["none","no structure claimed"],nc:["ok","control: no claim"],fc:["bad","control: false claim"]}},W={{query:"queries",broad:"broad",iid:"i.i.d."}};
const e=s=>String(s).replace(/[&<>"']/g,c=>({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[c]));
const tb=document.querySelector("#rt tbody"),$=i=>document.getElementById(i);
function row(r,i){{const v=V[r[6]];return `<tr data-i="${{i}}"><td>${{e(r[0])}}</td><td>${{r[1]}}</td><td>${{W[r[2]]}} · ${{r[3]}}</td><td><code>${{e(r[4])}}</code></td><td><code>${{e(r[5])}}</code></td><td class=${{v[0]}}>${{v[1]}}</td><td>${{r[7].length?"<ul>"+r[7].map(f=>`<li><code>${{e(f)}}</code></li>`).join("")+"</ul>":"<span class=m>—</span>"}}</td><td>${{r[8]}}%</td><td>${{r[10]}}/${{r[9]}}</td></tr>`}}
function draw(){{const s=$("fs").value,w=$("fw").value,v=$("fv").value,q=$("fq").value.trim().toLowerCase();let n=0,h="";
D.forEach((r,i)=>{{if((s&&r[0]!==s)||(w&&r[2]!==w)||(v&&r[6]!==v)||(q&&!(r[4]+" "+r[5]+" "+r[7].join(" ")).toLowerCase().includes(q)))return;n++;h+=row(r,i)}});
tb.innerHTML=h;$("fn").textContent=n+" of "+D.length+" runs"}}
tb.addEventListener("click",ev=>{{const tr=ev.target.closest("tr[data-i]");if(!tr)return;const nx=tr.nextElementSibling;if(nx&&nx.classList.contains("st")){{nx.remove();return}}
const r=D[+tr.dataset.i],t=document.createElement("tr");t.className="st";t.innerHTML=`<td colspan=9>${{r[11]}} evaluations or rows used · steps: ${{r[12].map(a=>e(A[a%1000])+(a>=1000?" (failed)":"")).join(" → ")}}</td>`;tr.after(t)}});
["fs","fw","fv"].forEach(i=>$(i).addEventListener("change",draw));$("fq").addEventListener("input",draw);draw();
}}</script>
</body></html>'''
open("paper.html", "w").write(doc); print(len(doc)//1024, "KB")
