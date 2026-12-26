"""PVT, trace-loss and boost sweeps at 106 GBd PAM4 (measured board, 0.6 Vppd main tap / 0.9 Vppd peak, 55 GHz SerDes, Tx FFE and boost re-adapted per case as in link training), driver into 50 ohm and into the MZM (length and termination from the design file, biased 10 degrees below quadrature).
usage: corners.py pvt | loss | boost   -> results/<name>.json"""
import sys, os, json; from design import *; from polish import *; from tapfit import fit; import opt_rx; from concurrent.futures import ThreadPoolExecutor
RES = opt.RES; VT = opt.VEFF; OFFS = 10.
def one(loss=15., n=3, full_=True, **k):
    """train the Tx taps on the transistor-level link (tapfit), then judge: driver into 50 ohm and into the modulator"""
    p = par(**k); a = metric(p, True, loss=loss, rng=False); cst, c, _ = fit(p, a, n=n, target=4.02, loss=loss, log=lambda *x, **y: 0); o = dict(cost=float(cst), taps=[round(float(x), 4) for x in c], **{q: float(a[q]) for q in ("s11", "dc", "pk", "pw")})
    if full_:
        a = {**a, "taps": c}; e = big(p, a, loss=loss); o.update({q: float(e[q]) for q in ("outer", "tdecq", "height", "eyeouter", "RLM", "pp")}); q = opt_rx.optical(c, m=mzpar({**F, **p}), off=(OFFS,), loss=loss, vtx=VT, s11=a["sfs"], timeout=500, **p)[0][0]; o.update({"o_"+x: float(q[x]) for x in ("tdecq", "omt", "er", "oma_dB", "Jmin", "Jmax")})
    return o
SW = dict(pvt=[(c, CORN[c]) for c in CORN], loss=[(f"{l} dB", dict(loss=float(l))) for l in (6, 8, 10, 12, 15, 17, 19)], boost=[(f"{2*b:.1f} mA", dict(boost=b)) for b in (.05, .25, .5, .75, 1., 1.25, 1.5)])
BO = dict(pvt=(.4, 1., 1.5), loss=(.05, .5, 1., 1.5), boost=(None,))
if __name__ == "__main__":
    m = sys.argv[1]; J = [(n, b, {**k, **({"boost": b} if b else {})}) for n, k in SW[m] for b in BO[m]]; K = dict(SW[m])
    def f(j, **x):
        try: return j[0], j[1], one(**{**j[2], **x})
        except Exception as e: return j[0], j[1], dict(cost=99., err=repr(e)[:120])
    with ThreadPoolExecutor(int(os.environ.get("NW", 6))) as ex:
        r = list(ex.map(lambda j: f(j, n=2, full_=False), J)) if len(BO[m]) > 1 else [(n, b, dict(cost=0)) for n, b, _ in J]; W = [min((x for x in r if x[0] == n), key=lambda x: x[2]["cost"])[:2] for n, _ in SW[m]]                # boost setting with the best link
        R = {n: {**q, "boost": b} for n, b, q in ex.map(lambda w: f((w[0], w[1], {**K[w[0]], **({"boost": w[1]} if w[1] else {})})), W)}
    json.dump(R, open(f"{RES}/{m}.json", "w"), indent=1)
    for c, q in R.items(): print("%-9s" % c, "boost", q["boost"], " ".join("%s %.2f" % (k, q.get(k) or 0) for k in ("outer", "tdecq", "RLM", "pp", "o_tdecq", "o_oma_dB", "o_er", "s11", "dc", "pk")), q["taps"] if "taps" in q else q.get("err"), flush=True)
