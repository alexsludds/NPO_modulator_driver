"""Optical link at 106 GBd PAM4: transistor-level driver + travelling-wave MZM, judged by the P802.3dj reference receiver (53 GHz Bessel, 15-tap FFE, 1-tap DFE; tdecq.py)."""
import os, warnings; warnings.filterwarnings("ignore")
from tb import *; import tdecq as Q
LV = Q.pattern(symbols(4, int(os.environ.get('NJ', 1500))));       # judged pattern: 433 symbols reads up to 0.7 dB low when the driver compresses
TB = 1/BAUD
def receive(t, P, lv=LV, T=TB, modes=("dj",)):
    g = np.arange(0, len(lv)*T, T/32); p = np.interp(g, t, P); n = len(g); fr = np.fft.rfftfreq(2*n, g[1]); y = np.fft.irfft(np.fft.rfft(np.r_[p, np.full(n, p[-1])]-p[0])*Q.rx(fr, 1/T), 2*n)[:n]+p[0]
    s = np.arange(len(lv)); k0 = np.arange(20, len(lv)-26); smp = lambda d: np.interp((s+d)*T, g, y); d0 = max(np.arange(0, 24, 1/16), key=lambda d: (smp(d)[k0]*lv[k0]).mean()); ph = d0+np.arange(-.25, .26, .125)
    m = Q.tdecq(smp, lv, k0, ph, modes[0]) or dict(tdecq=99., omt=-99., er=0., oma_dB=-99., d=d0, b=0., w=np.eye(1, 15, 3)[0], B=0.)
    for q in modes[1:]: r = Q.tdecq(smp, lv, k0, ph, q); m[q] = r["tdecq"] if r else None
    e = sum(m["w"][i]*np.interp(g-(i-3)*T, g, y) for i in range(15))-m["B"]/2*lv[np.clip(np.round(g/T-m["d"]).astype(int)-1, 0, len(lv)-1)]
    return m, dict(g=g, rx=y, eq=e)
def optical(taps, m=None, off=(0.,), pre=PRE, modes=("dj",), **k):
    """returns one result per bias offset (degrees below quadrature)"""
    k = {q: v for q, v in k.items() if q != 'lv'}; r = tran(BAUD, 4, lv=LV, taps=taps, pre=pre, dut="mzm", m=m, **k); o = []
    for a in off: q, w = receive(r["t"], .5*(1+np.sin(r["dphi"]-np.radians(a))), modes=modes); q.update(off=a, pave=float(.5*(1+np.sin(r["dphi"]-np.radians(a))).mean()), Jmin=float(r["Jmin"]), Jmax=float(r["Jmax"])); o.append((q, w, r))
    return o
show = lambda q: "TDECQ %.2f ER %.2f OMA %.2f O-T %.2f b %.2f off %g J %.1f..%.1f" % (q["tdecq"], q["er"], q["oma_dB"], q["omt"], q["b"], q["off"], q["Jmin"], q["Jmax"])
