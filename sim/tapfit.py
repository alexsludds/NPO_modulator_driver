"""Tx tap training on transistor-level waveforms by space mapping: the difference between transistor-level and fast-model phase / pad waveforms is added to the fast model, the taps are re-optimized, and the pair is re-simulated. Mimics link training against the real driver."""
import sys, json; from polish import *; import fastrx as fr; from scipy.optimize import minimize
def onmodel(t, y): return np.interp(np.arange(fr.N)*fr.TS/fr.OS, t, y)
def align(z, Y): C = np.fft.irfft(np.fft.rfft(Y-Y.mean())*np.conj(np.fft.rfft(z-z.mean())), fr.N); return int(np.argmax(C))
def swing(y): i0 = int(np.argmax(np.fft.irfft(np.fft.rfft(y)*fr.LC, fr.N))); return y[(63*fr.OS+i0+np.arange(-32, 33)) % fr.N].mean()-y[(69*fr.OS+i0-16+np.arange(-32, 33)) % fr.N].mean()
def fit(p, m=None, n=3, target=3.95, off=10., wo=.6, loss=15., log=print):
    """returns (cost, taps, info) of the best transistor-level run out of n"""
    P = {**F, **p}; m = m or metric(p, True, loss=loss, rng=False); L = m["LK"]; c = np.array(m["taps"], float); so = np.sin; o = np.radians(off); best = None; W = []
    def fields(c): y = L.wave(c, both=True); return y[0], np.arcsin(np.clip(2*y[1]-1, -1, 1))+o
    q = lambda ph: .5*(1+so(ph-o)); T_ = lambda x: np.r_[x[:2], 1, x[2:]]
    for i in range(n):
        r = tran(lv=fr.LV, taps=c, pre=PRE, dut="mzm", m=mzpar(P), s11=m["sfs"], loss=loss, timeout=580, vtx=opt.VEFF, **p); y, ph = onmodel(r["t"], r["y"]), onmodel(r["t"], r["dphi"]); v, oma, _ = fr.rxfast(q(ph)); w = swing(y); cost = v-wo*10*np.log10(oma)+30*max(0, np.log(target/w)); log(i, "taps", c.round(3).tolist(), "TD* %.2f OMA %.2f swing %.2f cost %.3f" % (v, 10*np.log10(oma), w, cost), flush=True)
        if best is None or cost < best[0]: best = (cost, c, dict(TD=v, OMA=10*np.log10(oma), OS=w))
        if i == n-1: break
        zy, zp = fields(c); s = align(zp, ph); ey, ep = np.roll(y, -s)-zy, np.roll(ph, -s)-zp; W.append((c, ey, ep))
        def corr(c1): u = np.array([1/(np.sum((c1-a[0])**2)+1e-6) for a in W]); u /= u.sum(); return sum(k*a[1] for k, a in zip(u, W)), sum(k*a[2] for k, a in zip(u, W))
        def f(x):
            c1 = T_(x); zy, zp = fields(c1); dy, dp = corr(c1); v, om, _ = fr.rxfast(q(zp+dp), (-6, -2, 2, 6)); return v-wo*10*np.log10(om)+30*max(0, np.log(target/swing(zy+dy)))+20*max(0, abs(c1).sum()-fr.SMAX)
        x0 = np.delete(best[1], 2); c = T_(minimize(f, x0, method="Nelder-Mead", options=dict(maxfev=160, xatol=2e-3, fatol=5e-3, initial_simplex=np.array([x0]+[x0+.05*np.eye(4)[i] for i in range(4)]))).x)
    return best
if __name__ == "__main__": b = fit(json.load(open(sys.argv[1])), n=int(sys.argv[2]) if len(sys.argv) > 2 else 4); print(b)
