"""Fast-model comparison of design variants (trained link, no transistor transient): TDECQ estimate, S11, peaking. Used for the v5 trade-offs around ESD and EM-extracted parasitics."""
from corners import *; from concurrent.futures import ProcessPoolExecutor
def one(a):
    n, c, k, b = a; p = {**par(), **k}
    try:
        L, r, P = link_of(p, c, b); x = json.load(open(RES+"/pvt.json"))[c]["x"]; t, i = L.train(SWG, x0=np.array(x), nfev=250, ermin=3.8 if c == "all_slow" else 3.95); f, s, g = r[0], abs(r[1]), abs(r[2]); y = fr.rxtrue(L.wave(t, both=True)[1]) if False else None
        return n, c, float(i.get("tdecq", i.get("td", np.nan))), 20*np.log10(s[f < 54e9].max()), 20*np.log10(np.interp(FN, f, g)/g[0]), {q: v for q, v in i.items() if np.isscalar(v)}
    except Exception as e: return n, c, repr(e)[-200:]
def table(J, nw=5):
    with ProcessPoolExecutor(nw) as ex:
        for r in ex.map(one, J): print("%-26s %-9s" % r[:2], r[2] if len(r) < 4 else "S11 %.1f pk %.1f " % (r[3], r[4])+str({q: round(float(v), 3) for q, v in r[5].items()}), flush=True)
FI = ((3., 10.), (3., 120.), (3., 50.))
if __name__ == "__main__":
    V = [("v4", {}), ("esd in", dict(esd=1, fin=FI)), ("esd out 2.5", dict(esd=1, fin=FI, Lout=20., fout=((2.5, 1.), (2.5, 100.), (2.5, 40.)))), ("esd out 5", dict(esd=1, fin=FI, Lout=20., fout=((5., 1.), (5., 100.), (5., 40.)))), ("esd out 5 short", dict(esd=1, fin=FI, Lout=20., fout=((5., 1.), (5., 60.), (5., 20.))))]
    table([(n, c, k, 1.5) for c in ("typ", "all_slow") for n, k in V])
