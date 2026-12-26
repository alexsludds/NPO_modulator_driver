"""Fast search of the modulator for the drawn chip: maximise OMA - TDECQ, phase-shifter loss included, under a TDECQ cap. usage: omafast.py mod | drv   -> results/omafast_<mod|drv><SFX>.json; env FTX = SerDes bandwidth, DK = doping-loss factor, SFX = file suffix, NW = workers (drv also moves driver values at unchanged current)"""
from corners import *; from concurrent.futures import ProcessPoolExecutor; from junction import jn, HEAVY, LPAS
DK = float(os.environ.get("DK", 1.))          # multiplies the calculated doping loss of the light junction (2.2: the co-designed project's version 6 assumption)
def loss(p): m = mzpar(p); return (LPAS+DK*(m["loss"]-LPAS) if "loss" in m else HEAVY)*m["len"]/10
def ev(a, x0=None, nfev=160):
    """a = parameter overrides + corner c, cap td; returns dict"""
    a = dict(a); c = a.pop("c", "typ"); td = a.pop("td", 1.95); er = a.pop("er", 3.5); p = {**par(), **a}
    try: L, r, P = link_of(p, c, 1.5); t, i = L.train(.5, x0=np.array(json.load(open(RES+"/pvt.json"))[c]["x"]) if x0 is None else x0, nfev=nfev, wo=1., ermin=er, tdmax=td); l = loss(p); return dict(td=float(i["TD"]), oma=float(i["OMA"]), er=float(i["ER"]), sw=float(i["OS"]), loss=l, net=float(i["OMA"]-i["TD"]-l), x=i["x"].tolist())
    except Exception as e: return dict(net=-99., err=repr(e)[-150:])
MB = dict(mjs=(.8, 2., 1.3), mVa=(1.4, 2.2, 2.), mlen=(1.5, 5., 3.), mCtl=(80e-15, 180e-15, 120e-15), mL=(.55e-9, .75e-9, .667e-9), mRT=(25., 70., 40.))          # modulator: light junction and electrode
DB = dict(Rbt=(40., 150., 50.7), RE=(20., 45., 39.1), Cde=(10e-15, 60e-15, 31.7e-15), R3=(6., 14., 10.35), Rt=(42., 70., 50.6), RL1=(20., 45., 27.), RL2=(50., 110., 82.7), R2H=(3., 15., 6.4), C2H=(20e-15, 80e-15, 34e-15), Rcd=(8., 30., 16.8))          # driver values that a re-tune may move at unchanged current
def cma(B, tag, gens=14, pop=16, nw=8, fix={}, sg=.18, x0=None):
    """small CMA-ES (diagonal) in log-scaled bounds"""
    K = list(B); lo, hi = [np.log([B[k][i] for k in K]) for i in (0, 1)]; m = (np.log([B[k][2] for k in K])-lo)/(hi-lo) if x0 is None else (np.log([x0[k] for k in K])-lo)/(hi-lo); n = len(K); C = np.ones(n); ps = np.zeros(n); mu = pop//2; w = np.log(mu+.5)-np.log(np.arange(1, mu+1)); w /= w.sum(); me = 1/(w**2).sum(); cs = (me+2)/(n+me+5); cc = min(1, 3*(me/(n+me)*2+1)/(n+4)/2); rng = np.random.default_rng(1); best = (99., None, None); tx = None
    par_ = lambda x: {**fix, **{k: float(np.exp(l+np.clip(v, 0, 1)*(h-l))) for k, l, h, v in zip(K, lo, hi, x)}}
    with ProcessPoolExecutor(nw) as ex:
        for g in range(gens):
            z = rng.standard_normal((pop, n)); X = m+sg*np.sqrt(C)*z; R = list(ex.map(ev, [par_(x) for x in X], [tx]*pop)); J = np.array([-r["net"]+5*(np.maximum(0, abs(x-.5)-.5)**2).sum() for r, x in zip(R, X)]); o = np.argsort(J)[:mu]
            if J[o[0]] < best[0]: best = (float(J[o[0]]), par_(X[o[0]]), R[o[0]]); tx = best[2]["x"]; json.dump(best, open(f"{RES}/omafast_{tag}.json", "w"), indent=1)
            m = m+sg*np.sqrt(C)*(w@z[o]); ps = (1-cs)*ps+np.sqrt(cs*(2-cs)*me)*(w@z[o]); C = (1-cc)*C+cc*C*(w@z[o]**2); sg *= np.exp(cs*(np.linalg.norm(ps)/np.sqrt(n)-1)*.6)
            print(g, "best %.2f median %.2f sg %.3f" % (-best[0], -np.median(J), sg), {k: float("%.3g" % v) for k, v in best[1].items()}, {k: round(v, 2) for k, v in best[2].items() if k not in ("x", "err")}, flush=True)
if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "mod"; sfx = os.environ.get("SFX", ""); nw = int(os.environ.get("NW", 8))
    if a == "mod": cma(MB, "mod"+sfx, nw=nw, fix=dict(moff=0., er=3.5, td=2.))
    else: b = json.load(open(RES+"/omafast_mod"+sfx+".json"))[1]; cma({**MB, **DB}, "drv"+sfx, 16, 20, min(nw, 5), fix=dict(moff=0., td=2.), x0={**{k: v[2] for k, v in DB.items()}, **{k: b[k] for k in MB}}, sg=.1)
