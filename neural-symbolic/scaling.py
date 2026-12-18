"""How many samples separate two outer functions g(w), w = mean_i x_i, that agree to order k-1?  Writes results/bench/scaling.json

Claim. For x i.i.d. uniform on [-1,1]^d, w is close to N(0, 1/(3d)). After fitting all lower orders, what is left of beta*w^k has
variance beta^2 k! (3d)^-k (Hermite polynomials), so a level-alpha test with power 0.9 needs about
    N = lambda* sigma^2 (3d)^k / (k! beta^2)
samples, with lambda* the noncentrality of that test. If w can be set freely in [-1,1] the variance is a constant c_k and N does not depend on d.
The theory column uses the formula only; the simulation column draws data, fits, tests, and searches for the N with 90% power."""
import json, math
import numpy as np
from scipy.optimize import brentq
from scipy.stats import f as F, ncx2, chi2

ALPHA, SIG, BETA = 1e-3, .01, .3
LAM = brentq(lambda l: ncx2.sf(chi2.isf(ALPHA, 1), 1, l) - .9, 1, 100)
CK = {k: np.polynomial.legendre.Legendre.basis(k).convert(kind=np.polynomial.Polynomial).coef[-1]**-2/(2*k+1) for k in (2, 3)}   # variance of w^k after lower orders, uniform w


def need(k, sampler, r, guess, reps=200):
    def pw(N):
        hit = 0
        for _ in range(reps):
            w = sampler(N, r); y = BETA*w**k + SIG*r.standard_normal(N); u = w/np.abs(w).max(); A = np.linalg.qr(np.stack([u**j for j in range(k+1)], 1))[0]; c = A.T@y; rss = y@y - c@c; hit += F.sf(c[-1]**2/(rss/(N-k-1)), 1, N-k-1) < ALPHA
        return hit/reps
    lo, hi = math.log(max(guess/4, k + 4)), math.log(max(guess*4, 4*(k + 4)))
    for _ in range(7):
        m = (lo + hi)/2; lo, hi = (lo, m) if pw(int(round(math.exp(m)))) > .9 else (m, hi)
    return math.exp((lo + hi)/2)


if __name__ == "__main__":
    r = np.random.default_rng(0); out = []
    for k in (2, 3):
        for d in (3, 10, 30, 100, 300, 1000):
            th = LAM*SIG**2*(3*d)**k/(math.factorial(k)*BETA**2); iid = lambda N, r, d=d: sum(r.uniform(-1, 1, N) for _ in range(d))/d if d <= 30 else r.normal(0, (3*d)**-.5, N)
            sim = need(k, iid, r, th, 100) if 8 < th < 3e5 else None; des = need(k, lambda N, r: r.uniform(-1, 1, N), r, LAM*SIG**2/(BETA**2*CK[k]))
            out.append(dict(k=k, d=d, iid_theory=th, iid_simulated=sim, designed_theory=LAM*SIG**2/(BETA**2*CK[k]), designed_simulated=des)); print(out[-1], flush=True)
    json.dump(dict(alpha=ALPHA, sigma=SIG, beta=BETA, noncentrality=LAM, rows=out), open("results/bench/scaling.json", "w"), indent=1)
