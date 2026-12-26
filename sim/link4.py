"""Transistor-level link training and judgement at any PVT corner. The fast model is corrected by the waveform difference to the last transistor-level run (space mapping), taps and amplitude are re-trained, and the pair is re-simulated; the final TDECQ comes from tdecq.py on the 1500-symbol pattern.
usage: link4.py design.json out.json [corner,corner,... | all] [boost,boost,...]"""
import sys, json, os; from concurrent.futures import ThreadPoolExecutor
from opt4 import *; import opt4; from tb import tran, meas; import opt_rx; from tapfit import onmodel, align
X_ = json.load(open(RES+"/taps_start.json")); start = lambda c: np.array(X_["all_slow" if c in ("all_slow", "hbt_slow", "T100", "V_lo", "R_hi", "C_hi") else "all_fast" if c == "all_fast" else "typ"])       # link training starts from known-good taps
# ermin: training target on the short pattern; the 1500-symbol judgement comes out 0.2-0.45 dB lower
def link4(p, c="typ", boost=None, n=3, sw=1.2, ermin=3.95, loss=15., judge=True, v50=False, x0=None, wo=.15, tdmax=99., **k):
    L, r0, P = link_of({**p, **k}, c, boost, loss); ph0 = lambda x: np.arcsin(np.clip(2*x-1, -1, 1))+L.off; mz = mzpar(P); x0 = start(c) if x0 is None else x0; f, s = r0[0], r0[1]; kw = dict(pre=PRE, s11=(f, s), loss=loss, timeout=3000, vtx=opt.VEFF, **{q: v for q, v in P.items() if q not in MK}); W = []; best = None
    t, i = L.train(sw, x0=x0, nfev=250, ermin=ermin, wo=wo, tdmax=tdmax); x = i["x"]
    for j in range(n):
        t = L.taps(x); r = tran(lv=fr.LV, taps=t, dut="mzm", m=mz, **kw); y, ph = onmodel(r["t"], r["y"]), onmodel(r["t"], r["dphi"]); Pw = .5*(1+np.sin(ph-L.off)); v, o, _ = fr.rxtrue(Pw); w, e = fr.settled(y), fr.er(Pw); cst = v-10*wo*np.log10(o)+10*max(0, v-tdmax)+30*max(0, np.log(sw/w))+3*max(0, ermin-e)
        if best is None or cst < best[0]: best = (cst, t, x, v, w)
        if j == n-1: break
        zy, zP = L.wave(t, both=True); zp = ph0(zP); a = align(zp, ph); W = [(np.roll(y, -a)-zy, np.roll(ph, -a)-zp)]; x = L.train(sw, x0=x, nfev=250, ermin=ermin, wo=wo, tdmax=tdmax, dy=W[0][0], dp=W[0][1])[1]["x"]
    o = dict(corner=c, boost=P["boost"], taps=best[1].round(4).tolist(), cost=float(best[0]), td_fast=float(best[3]), swing=float(best[4]), x=best[2].tolist())
    if judge:
        q = opt_rx.optical(best[1], m=mz, off=(P["moff"],), **kw)[0][0]; o.update({a: float(q[a]) for a in ("tdecq", "er", "oma_dB", "Jmin", "Jmax")})
    if v50:
        r = tran(lv=opt_rx.LV, taps=best[1], **kw); q, w = opt_rx.receive(r["t"], .5+r["y"]/12); g = lambda k0, u: np.interp((k0+q["d"]+np.linspace(-1, 1, 33)+u)*r["T"], r["t"], r["y"]).mean(); o.update(outer=float(g(63, 0)-g(69, .5)), td50=float(q["tdecq"]), RLM=float(meas(**r)["RLM"]), pp=float(np.ptp(r["y"][r["t"] > 2*r["T"]])))
    return o
def line(o): return "%-9s b %.2f TDECQ %.2f (fast %.2f) ER %.2f OMA %.2f swing %.2f %s" % (o["corner"], o["boost"], o.get("tdecq", 0), o["td_fast"], o.get("er", 0), o.get("oma_dB", 0), o["swing"], np.round(o["taps"], 3).tolist())+("" if "outer" not in o else " | 50 ohm: outer %.2f TDECQ %.2f RLM %.2f pp %.2f" % (o["outer"], o["td50"], o["RLM"], o["pp"]))
def sweep(p, cs, boosts, nw=11, **k):
    """best boost per corner on trained links, then the full judgement"""
    J = [(c, b) for c in cs for b in boosts]
    with ThreadPoolExecutor(nw) as ex:
        if len(boosts) > 1: r = list(ex.map(lambda a: link4(p, a[0], a[1], n=2, judge=False, **k), J)); J = [(c, min((x for x in r if x["corner"] == c), key=lambda x: x["cost"])["boost"]) for c in cs]
        return list(ex.map(lambda a: link4(p, a[0], a[1], n=4, v50=True, **k), J))
if __name__ == "__main__":
    a = sys.argv[1]; p = full(np.load(a)) if a.endswith(".npy") else json.load(open(a)); cs = list(CORN) if len(sys.argv) < 4 or sys.argv[3] == "all" else sys.argv[3].split(","); bs = [float(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else [None]
    R = sweep(p, cs, bs, int(os.environ.get("NW", 11)), sw=float(os.environ.get("SW", 1.2)), ermin=float(os.environ.get("ER", 3.95))); [print(line(o)) for o in R]; json.dump(R, open(sys.argv[2], "w"), indent=1)
