"""PVT, trace-loss, boost and swing sweeps at 106 GBd PAM4 (measured board, main tap up to 0.6 Vppd / 0.9 Vppd peak, 55 GHz SerDes). Tx taps, amplitude and boost are re-trained per case on the transistor-level link (link4.py); judged into the MZM (length, termination, bias from the design file) and into 50 ohm.
usage: corners.py pvt | loss | boost | swing [case,case,...]   -> results/<name>.json"""
import sys, os, json, hashlib, threading; from design import *; from link4 import *
SWG = 1.2; LK_ = threading.Lock()
SW = dict(pvt=[(c, c, {}) for c in CORN], loss=[(f"{l} dB", "typ", dict(loss=float(l))) for l in (6, 8, 10, 12, 15, 17, 19)], boost=[(f"{2*b:.1f} mA", "typ", dict(boost=b)) for b in (.05, .25, .5, .75, 1., 1.25, 1.5)], swing=[(f"{w} V", "typ", dict(sw=w)) for w in (3., 3.5, 4.)])
BO = dict(pvt=(.6, 1., 1.5), loss=(.05, .5, 1., 1.5), boost=(None,), swing=(1.,))
def small(p, c, b, loss):
    _, r, P = link_of(p, c, b, loss); f, s, g = r[0], abs(r[1]), abs(r[2]); return dict(s11=float(20*np.log10(s[f < 54e9].max())), dc=float(20*np.log10(g[0])), pk=float(20*np.log10(np.interp(FN, f, g)/g[0])), pw=float(power(P)))
def tag_(): return hashlib.md5((json.dumps(par(), sort_keys=True)+str((SWG, opt_rx.LV.size))).encode()).hexdigest()[:8]
def cache(m):
    """finished cases of this very design, for resuming after an interruption"""
    f = f"{RES}/cache_{m}.jsonl"; t = tag_(); return {tuple(q["key"]): q["r"] for q in map(json.loads, open(f)) if q["key"][0] == t} if os.path.exists(f) else {}
def run_(a):
    """one case in a worker process: m = sweep, (n, c, k) = name, PVT corner, overrides; b = boost, x0 = starting taps, x = options"""
    m, (n, c, k), b, x0, x = a; k = {"sw": SWG, "boost": b, **k, **x}; key = (tag_(), n, str(b), json.dumps(x, sort_keys=True)); D = cache(m)
    if key in D: return tuple(D[key])
    p = par(); err = ""
    for t in (0, 1):
        try:
            o = link4(p, c, x0=(start(c) if x0 is None else np.array(x0))*np.array([1, 1, 1, 1, 1-.03*t]), **k); r = (n, k["boost"], {**o, **small(p, c, k["boost"], k.get("loss", 15.))})
            open(f"{RES}/cache_{m}.jsonl", "a").write(json.dumps(dict(key=key, r=r))+"\n"); return r
        except Exception as e: err = repr(e)[-150:]
    return n, b, dict(cost=99., err=err)
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    m = sys.argv[1]; J = [j for j in SW[m] if len(sys.argv) < 3 or j[0] in sys.argv[2].split(",")]
    with ProcessPoolExecutor(int(os.environ.get("NW", 8))) as ex:
        W = [(m, j, b, None, dict(n=2, judge=False)) for j in J for b in BO[m]]; F2 = dict(n=4, v50=True)
        if len(BO[m]) > 1:
            r = list(ex.map(run_, W)); W = []
            for j in J: q = min((x for x in r if x[0] == j[0]), key=lambda x: x[2]["cost"]); W.append((m, j, q[1], q[2].get("x"), F2))
            if m == "pvt": W = [(w[0], w[1], 1.5, w[3], {**F2, "ermin": 3.8}) if w[1][0] == "all_slow" else w for w in W]      # all-slow: extinction ratio to spare at the common target, and full boost judged better than the quick runs suggest
        else: W = [(*w[:4], F2) for w in W]
        r = list(ex.map(run_, W))
        if m != "boost":           # extinction ratio under the 3.5 dB minimum: train again with a higher target
            lo = [i for i, x in enumerate(r) if "er" in x[2] and x[2]["er"] < 3.5]
            for i, y in zip(lo, ex.map(run_, [(*W[i][:4], {**W[i][4], "ermin": round(3.95+3.58-r[i][2]["er"], 2)}) for i in lo])): r[i] = y
        R = {}
        for n, b, q in r: R[n] = {**q, "boost": b}; print("%-9s" % n, line(q) if "err" not in q else q["err"], "s11 %.1f dc %.1f pk %.1f" % (q.get("s11", 0), q.get("dc", 0), q.get("pk", 0)), flush=True)
    F_ = f"{RES}/{m}.json"; old = json.load(open(F_)) if len(sys.argv) > 2 and os.path.exists(F_) else {}; json.dump({**old, **R}, open(F_, "w"), indent=1)
