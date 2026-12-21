"""v4 write-up page: results/v4/ansl-fex.html (self-contained, no external assets)."""
import json, collections, html
import numpy as np

R = "results/v4/"
def load(p): return [r for r in map(json.loads, open(R + p)) if "failed" not in r]
B, F = load("b_base.jsonl"), load("b_fex.jsonl"); S = json.load(open(R + "b_summary.json"))

def fam(rows):
    c = collections.defaultdict(lambda: [0, 0, 0])
    for r in rows:
        for f in r["forms"]:
            q = c[(f["truth"], f["true_form"])]; q[0] += 1
            if f["verdict"] == "selected":
                q[1 if f.get("right") and f["truth"] != "no formula" else 2] += 1
    return c
fb, ff = fam(B), fam(F)

def cell(arm, nm, t):
    v = S[f"{arm} {nm}"][t]; return f'{v["named_right"]}<span class=m>/{v["components"]}</span>' + (f' <span class=bad>{v["named_wrong"]} wrong</span>' if v["named_wrong"] else "")

rows = "".join(f"<tr><td>{lab}</td><td>{cell('query','library',t)}</td><td>{cell('query','library+FEX',t)}</td><td>{cell('broad','library',t)}</td><td>{cell('broad','library+FEX',t)}</td></tr>"
               for t, lab in (("library", "in the 11-formula library"), ("other formula", "closed form, not in the library"), ("no formula", "no closed form (random smooth curve)")))
other = [k for k in fb if k[0] == "other formula"]
famrows = "".join(f"<tr><td><code>{html.escape(k[1])}</code></td><td>{fb[k][1]}<span class=m>/{fb[k][0]}</span></td><td>{ff[k][1]}<span class=m>/{ff[k][0]}</span></td></tr>" for k in sorted(other, key=lambda k: -ff[k][1]))

def plot(rec, title):
    W, H, p = 300, 190, 28; z = np.array(rec["z"]); t = np.array(rec["truth_curve"]); g = np.array(rec["formula_curve"]); dz, dy = np.array(rec["data_z"]), np.array(rec["data_y"])
    ys = np.concatenate([t, g, dy]); lo, hi = np.percentile(ys, 0.5), np.percentile(ys, 99.5); pad = .08*(hi - lo); lo, hi = lo - pad, hi + pad
    X = lambda v: p + (v - z[0])/(z[-1] - z[0])*(W - p - 8); Y = lambda v: 8 + (hi - np.clip(v, lo, hi))/(hi - lo)*(H - p - 8)
    path = lambda v: "M" + " L".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(z, v))
    a0, a1 = rec["data_range"]
    dots = "".join(f'<circle cx="{X(a):.1f}" cy="{Y(b):.1f}" r="1.6"/>' for a, b in zip(dz, dy))
    return f'''<figure><svg viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(title)}">
<rect class=cov x="{X(a0):.1f}" y="8" width="{X(a1)-X(a0):.1f}" height="{H-p-8}"><title>range covered by the data</title></rect>
<line class=ax x1="{p}" y1="{H-p}" x2="{W-8}" y2="{H-p}"/><text class=tk x="{p}" y="{H-p+14}">{z[0]:.2f}</text><text class=tk x="{W-8}" y="{H-p+14}" text-anchor=end>{z[-1]:.2f}</text><text class=tk x="{(p+W-8)/2}" y="{H-p+14}" text-anchor=middle>w</text>
<path class=tru d="{path(t)}"><title>true curve: {html.escape(rec["true_form"])}</title></path>
<path class=fx d="{path(g)}"><title>FEX formula: {html.escape(rec["formula"])}</title></path>
</svg><figcaption><b>{html.escape(title)}</b> · error {100*np.std(g - t)/np.std(t):.2g}%<br>true <code>{html.escape(rec["true_form"])}</code><br>named <code>{html.escape(rec["formula"])}</code></figcaption></figure>'''

def pick(path, form):
    return next(r for r in json.load(open(R + path)) if r["true_form"] == form and r["formula_curve"])
figs = "".join(plot(pick(p, f), t) for p, f, t in (("ex_595.json", "sin(b*w+c)", "seed 595 · shifted sine"), ("ex_624.json", "exp(-(b*(w-c))^2)", "seed 624 · Gaussian bump"),
                                                     ("ex_671.json", "w/(1+b^2*w^2)", "seed 671 · rational (redundant a·e)"), ("ex_610.json", "GP sample", "seed 610 · false name: no closed form")))

ft = S["fex_time"]; sec = lambda a, n: S[f"{a} {n}"]["mean_seconds"]
doc = f'''<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>ANSL + Alkahest FEX</title><meta name="claude:search" content="A short research write-up of an experiment adding an expression-tree search (FEX) to an automated symbolic-regression pipeline. It shows a results table comparing a fixed formula library with library plus FEX, a per-family table, four small line charts of true versus found curves, and a list of costs and limits. Minimal black-on-white report.">
<style>
:root{{color-scheme:light;--bg:#fff;--fg:#191919;--mu:#666;--ln:#e4e4e4;--cov:#f3f3f3;--fx:#257de0;--bad:#c0392b}}
@media (prefers-color-scheme:dark){{:root:where(:not([data-theme=light])){{color-scheme:dark;--bg:#191919;--fg:#efefef;--mu:#9c9c9c;--ln:#333;--cov:#232323;--fx:#338ced;--bad:#eb6263}}}}
:root[data-theme=dark]{{color-scheme:dark;--bg:#191919;--fg:#efefef;--mu:#9c9c9c;--ln:#333;--cov:#232323;--fx:#338ced;--bad:#eb6263}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,-apple-system,sans-serif;max-width:880px;margin:40px auto;padding:0 20px}}
h1{{font-size:22px;margin:0 0 4px}} h2{{font-size:16px;margin:32px 0 8px}} .meta,.m{{color:var(--mu)}} .meta{{font-size:13px}}
code{{font:13px ui-monospace,monospace}} table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}
th,td{{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid var(--ln);vertical-align:top}} th{{font-weight:600;font-size:13px;color:var(--mu)}}
.bad{{color:var(--bad);font-size:13px}} ol,ul{{padding-left:20px}} li{{margin:3px 0}}
.figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px}} figure{{margin:0}} svg{{width:100%;height:auto}}
figcaption{{font-size:12px;color:var(--mu)}} figcaption code{{word-break:break-all}} figcaption b{{color:var(--fg)}}
.dot circle{{fill:var(--mu);opacity:.35}} .tru{{fill:none;stroke:var(--fg);stroke-width:2;stroke-dasharray:5 4}} .fx{{fill:none;stroke:var(--fx);stroke-width:2}}
.cov{{fill:var(--cov)}} .ax{{stroke:var(--ln)}} .tk{{fill:var(--mu);font-size:10px}} .key span{{display:inline-block;width:18px;height:0;vertical-align:middle;margin:0 4px 0 12px}}
</style></head><body>
<h1>Naming curves outside the formula library with Alkahest FEX</h1>
<div class=meta>2026-12-21 · alkahest 3511845c3ba9931e80b47dca7b2c55be86354213 · FEX from the 3.15.1 build</div>

<h2>Experiment</h2>
<ol>
<li>Target: <code>f(x) = F(mean φ₁(xᵢ), …)</code>, 100 inputs, noise 10⁻³. ANSL finds the averages, then tries to name each one-variable outer curve.</li>
<li><b>Before:</b> a fixed list of 11 formulas. <b>After:</b> the same list plus FEX, which searches expression trees (≈650 per curve, pruned, ranked by BIC) on that curve's data.</li>
<li>Every tree FEX scored is charged in the multiple-testing toll, so more search does not mean more false names.</li>
<li>120 fresh random targets, each run as <i>query</i> (ANSL can query f) and <i>broad</i> (one fixed table of 2500 rows). Same targets, same noise, rule planner.</li>
<li>A name is right if the fitted formula is within 5% of the true curve over the coordinate's whole possible range.</li>
</ol>

<h2>Result: components named correctly</h2>
<table><tr><th>true curve</th><th>query · library</th><th>query · +FEX</th><th>broad · library</th><th>broad · +FEX</th></tr>{rows}</table>
<p class=m>Wrong facts in the ledger: 0/442 (query), 0/307 (broad), with or without FEX. Structure found: {S["query library"]["structure_right"]} and {S["broad library"]["structure_right"]}, unchanged.</p>

<h2>By family (both arms)</h2>
<table><tr><th>true curve</th><th>library</th><th>+FEX</th></tr>{famrows}</table>

<h2>Examples</h2>
<div class="m key"><span style="border-top:2px solid var(--fx);margin-left:0"></span>FEX formula<span style="border-top:2px dashed var(--fg)"></span>true curve (hidden where they agree) · shaded: where the data lie · error: relative, over the whole range</div>
<div class=figs>{figs}</div>

<h2>Costs and limits</h2>
<ul>
<li>Time per run: {sec("query","library")} → {sec("query","library+FEX")} s (query), {sec("broad","library")} → {sec("broad","library+FEX")} s (broad). One FEX search: {ft["mean_seconds"]} s, {ft["mean_skeletons"]} trees.</li>
<li>FEX misses forms its templates reach only rarely: <code>w/(1+b²w²)</code> 1/20, softplus 0/12.</li>
<li>1 of 118 no-formula curves got a name (seed 610). It matches that random curve to 0.006% over the whole range, so the data cannot refute it.</li>
<li>11 of 28 correct new names carry 1–2 redundant parameters, e.g. <code>w·a·e/(c+b·w²)</code>.</li>
<li>Pilot (seeds 450–569) charged FEX's trees to library formulas too and lost 11 library names. The fix (half the prior on the library, half on FEX trees) was tested only on the fresh seeds above.</li>
</ul>
</body></html>'''
open(R + "ansl-fex.html", "w").write(doc); print(len(doc))
