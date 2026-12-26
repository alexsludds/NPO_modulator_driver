"""Large-signal link bench: SerDes levels -> 15 dB trace -> transistor-level driver -> 50 ohm load or travelling-wave MZM."""
import sys, json
from front import *; from link import *
from tb_mzm import prbs, phase_law
VTX = 0.9
def symbols(pam, n):
    if pam == 2: return prbs(n)*2-1.
    a, b = prbs(n, 9), prbs(n, 11, 5); return (2*a+(a ^ b))*2/3-1.
def tx(lv, T, os=32, loss=15., s11=None):
    """periodic Tx and post-trace waveforms at T/os; amplitude 1 = peak level"""
    n = len(lv)*os; F = np.fft.rfftfreq(n, T/os); X = np.fft.rfft(np.kron(lv, np.eye(1, os)[0]))*os*np.sinc(F*T)*serdes(F)
    H = trace(F, loss, s11); H[0] = H[0].real; return np.fft.irfft(X, n), np.fft.irfft(X*H, n)
def tran(baud=BAUD, pam=4, nsym=300, taps=(1.,), pre=0, loss=15., vtx=VTX, dut="50", m=None, probes=(), lv=None, warm=24, timeout=580, ideal=False, s11=None, off=0., **k):
    net, p = core(**k); T = 1/baud; lv = symbols(pam, nsym) if lv is None else lv; y = sum(c*np.roll(lv, i-pre) for i, c in enumerate(taps)); os = 32 if baud > 80e9 else 48
    wt, wr = tx(y, T, os, loss, s11); wr = wt if ideal else wr; w = np.concatenate([wr[-warm*os:], wr]); w = w*np.minimum(np.arange(len(w))/(4*os), 1); t = np.arange(len(w))*T/os       # cyclic warm-up; from the average level, so that the operating point (self-heating) starts at its long-run mean instead of at the first symbol
    A = vtx/2; pw = lambda s: " ".join(f"{a:.7g} {p['VBI']+s*A*b:.6f}" for a, b in zip(t, w))
    src = f"Vsp sp 0 PWL({pw(1)})\nVsn sn 0 PWL({pw(-1)})\nRsp sp rfp 50\nRsn sn rfn 50\n"; N = 0; pr = []
    if dut == "mzm": mz, M = mzm(p, m); N = M['nseg']; end = mz; pr = [f"v(j{s}{i})" for s in "pn" for i in range(N)]
    else: end = load(p)
    d = run(net+"\n"+src+end, f"tran {T/os} {t[-1]} 0 {T/24}", ["v(oppad)-v(onpad)", "v(rfp)-v(rfn)"]+pr+list(probes), post="linearize", timeout=timeout)
    q = d[:, 0] >= (warm-12)*T-1e-16; r = dict(t=d[q, 0]-warm*T, y=d[q, 1], vin=d[q, 2], T=T, lv=lv, tx=wt*vtx, x=d[q, 3+2*N:], dt=T/os)
    if N:
        z = (np.arange(N)+.5)*M['len']/N; dl = (M['len']-z)*1e-3*M['ng']/2.998e8; ph = phase_law(M); J = d[:, 3:3+2*N]
        a = [sum(ph(np.interp(d[:, 0]-dl[i], d[:, 0], J[:, i+j*N])) for i in range(N))*M['len']/N for j in (0, 1)]; r.update(dphi=(a[0]-a[1])[q], P=(.5*(1+np.sin(a[0]-a[1]-np.radians(off))))[q], Jmin=J.min(), Jmax=J.max())
    return r
def meas(t, y, T, lv, skip=2, **_):
    """PAM-M eye: worst-eye height / ideal, width UI, SNDR-like rms ISI, level mismatch RLM, outer swing"""
    n = len(lv); k = np.arange(skip, n-20); L = np.unique(lv); N = len(L)-1; ph = np.arange(-2, 16, 1/32); G = [[s[lv[k] == l] for l in L] for s in (np.interp((k+d)*T, t, y) for d in ph)]
    A = np.array([g[-1].mean()-g[0].mean() for g in G]); r = np.array([min(b.min()-a.max() for a, b in zip(g[:-1], g[1:]))/a_*N if a_ > .2*A.max() else -9 for g, a_ in zip(G, A)]); i = int(np.argmax(np.minimum(r, np.minimum(np.roll(r, 1), np.roll(r, -1))))); g = G[i]; W = []
    for j in range(N):
        q = [(a[j].max(), a[j+1].min()) for a in G[max(i-32, 0):i+33]]; w = 0
        for th in np.linspace(q[len(q)//2][0]-.1*A[i], q[len(q)//2][1]+.1*A[i], 50):
            c = 0
            for a, b in q: c = c+1 if a < th < b else 0; w = max(w, c)
        W.append(min(w/32, 1))
    m = np.array([x.mean() for x in g]); e = np.concatenate([x-x.mean() for x in g]); return dict(height=r[i], width=min(W), delay=ph[i]*T, swing=A[i], RLM=N*np.diff(m).min()/A[i], sndr=10*np.log10(((m-m.mean())**2).mean()/(e**2).mean()), pp=np.ptp(y[t > 2*T]))
def rxffe(t, y, T, lv, n=5):
    k = np.arange(2, len(lv)-20); best = None
    for d in np.arange(-1, 14, 1/16):
        X = np.array([np.interp((k+d-i+n//2)*T, t, y) for i in range(n)]+[np.ones(len(k))]).T; w, *_ = np.linalg.lstsq(X, lv[k], rcond=None); e = ((X@w-lv[k])**2).mean()
        if best is None or e < best[0]: best = (e, w)
    w = best[1]; return sum(w[i]*np.interp(t-(i-n//2)*T, t, y) for i in range(n))+w[-1]
if __name__ == "__main__":
    import time; from concurrent.futures import ThreadPoolExecutor
    p = json.load(open(sys.argv[1])); sg = [("typ", {}), ("vtx .6", dict(vtx=.6)), ("vtx .3", dict(vtx=.3)), ("nrz", dict(pam=2, nsym=130))]; t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        for (n, k), r in zip(sg, ex.map(lambda a: tran(**{**dict(nsym=200, probes=["v(i1p)-v(i1n)", "v(z1p)-v(z1n)", "v(z2p)-v(z2n)", "v(ippad)-v(inpad)"]), **a[1], **p}), sg)):
            print(n, {a: round(float(b), 3) for a, b in meas(**r).items() if a != "delay"}, "vin %.2f stages" % np.ptp(r['vin']), np.ptp(r['x'], axis=0).round(2), "%.0fs" % (time.time()-t0), flush=True)
