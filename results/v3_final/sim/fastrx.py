"""Quick approximation of the P802.3dj reference receiver (tdecq.py) and of the driver's compression, for optimisation loops. Final numbers always come from transistor-level waveforms and tdecq.py."""
import numpy as np; from scipy.special import erfc; from scipy.optimize import minimize; import link; from link import *; from tb_mzm import prbs
OS = 32; NF, NP = 15, 3; TS = 1/BAUD; S0 = (1/6/3.414)**2
def pat(n=170):
    a, b = prbs(n, 9), prbs(n, 11, 5); l = (2*a+(a ^ b))*2/3-1.; return np.concatenate([l[:60], [1.]*7, [-1.]*6, l[60:]])
LV = pat(); N = len(LV)*OS; FR = np.fft.rfftfreq(N, TS/OS); IX = np.round((LV+1)*1.5).astype(int); K0 = np.arange(14, len(LV)-14); BE = bess(FR); XT = np.fft.rfft(np.kron(LV, np.eye(1, OS)[0]))*OS*np.sinc(FR*TS)*serdes(FR); LC = np.conj(np.fft.rfft(np.kron(LV, np.eye(1, OS)[0])))
def rxfast(y, phases=(-8, -4, 0, 4, 8), it=2, irls=2):
    """TDECQ estimate (dB) of a periodic waveform y for LV: MMSE taps with the draft's limits, re-weighted towards the worst symbols; exact SER-based noise loading"""
    z = np.fft.irfft(np.fft.rfft(y)*BE, N); i0 = int(np.argmax(np.fft.irfft(np.fft.rfft(z)*LC, N))); best = (99., 0, None); S = np.arange(len(LV))*OS; t = LV[K0]/2; d1 = np.roll(LV, 1)[K0]/2; ix = IX[K0]
    o = z[(S[63]+i0+np.arange(-32, 33)) % N].mean()-z[(S[69]+i0-16+np.arange(-32, 33)) % N].mean()
    if o <= 0: return 99., 1e-3, None
    s2 = S0*.3
    for i in phases:
        XA = [np.c_[np.array([np.roll(z[(S+i0+i+h) % N], j-NP)[K0] for j in range(NF)]).T/o, d1, np.ones(len(K0))] for h in (-2, 2)]; A = np.r_[XA[0], XA[1]]; T2 = np.r_[t, t]; wt = np.ones(len(T2)); x = .05
        for r in range(it+irls):
            Aw = A*wt[:, None]; G = Aw.T@A/wt.sum()+1e-9*np.eye(NF+2); G[:NF, :NF] += s2*RNOISE[:NF, :NF]; r0 = Aw.T@T2/wt.sum(); fix = {}; w = np.linalg.solve(G, r0)
            for _ in range(3):
                m0 = w[NP]; bad = [(k, (LOT[k] if w[k] < LOT[k]*m0 else HIT[k])*m0) for k in range(NF) if k != NP and not LOT[k]*m0-1e-3 <= w[k] <= HIT[k]*m0+1e-3]+([(NF, .3*np.sign(w[NF]))] if abs(w[NF]) > .301 else [])
                if not bad: break
                fix.update(bad); K = [k for k in range(NF+2) if k not in fix]; q = list(fix); v0 = np.array([fix[k] for k in q]); w = np.zeros(NF+2); w[q] = v0; w[K] = np.linalg.solve(G[np.ix_(K, K)], r0[K]-G[np.ix_(K, q)]@v0)
            ce = w[:NF]@RNOISE[:NF, :NF]@w[:NF]; e = [a@w-t for a in XA]; b = max(.5, 1+(np.r_[e[0], e[1]]@T2)/(T2@T2)); E = [np.concatenate([(u+1/6*b)[ix > 0]/b, (1/6*b-u)[ix < 3]/b]) for u in ((a@w-b*t) for a in XA)]; lo, hi = -7.5, -2.3
            for _ in range(10):
                md = (lo+hi)/2; sr = max((.5*erfc(v/np.exp(md)/2**.5)).sum() for v in E)/len(t); lo, hi = (lo, md) if sr > 4.8e-4 else (md, hi)
            x = np.exp(2*lo)*b*b/ce/S0; v = -5*np.log10(x)+60*max(0, .0-min(q.min() for q in E)); s2 = S0*np.clip(x, .03, 1)
            if v < best[0]: best = (v, o, w)
            u = np.abs(np.r_[e[0], e[1]]); wt = 1+(u/u.std())**2 if r >= it-1 else wt
    return best
def grid(f, H): a, b = with_dc(f, H); z = np.interp(FR, a, b.real)+1j*np.interp(FR, a, b.imag); return np.where(FR > f[-1], 0, z)
def pair(v, I0, RE, C, RS=1., VT=.0287, os=OS):
    """differential current of an emitter-coupled pair, I0 per side; from each emitter to the tail RE in parallel with C + RS: v = 2 VT atanh(i/I0) + 2 vz. Periodic v at TS/os; every symbol is integrated with two symbols of lead-in, all in parallel"""
    V = v.reshape(-1, os); V = np.concatenate([np.roll(V, 2, 0), np.roll(V, 1, 0), V], 1).T; k = TS/os/(RS*C); g = 1/((1+k)*RS); a = 1/(1/RE+g); x = np.arctanh(np.clip(V[0]/2/(VT/I0+RE)/I0, -.95, .95)); c = RE*I0*np.tanh(x); o = np.empty_like(V)
    for n, u in enumerate(V):                                                  # unknown x = atanh(i/I0); c = capacitor voltage
        for _ in range(3): t = np.tanh(x); x = np.clip(x-(2*VT*x+2*a*(I0*t+g*c)-u)/(2*VT+2*a*I0*(1-t*t)), -12, 12)
        t = I0*np.tanh(x); c = (c+k*a*(t+g*c))/(1+k); o[n] = t
    return o[2*os:].T.ravel()
class Link:
    """compression-aware driver + modulator: linear up to the output cells' input, large-signal emitter-coupled pair there, linear to the pads (g) and to the junctions (gj = velocity-matched mean differential junction voltage). KV, KI: drive and current scale fitted to transistor-level waveforms"""
    KV, KI = .87, .94
    def __init__(s, f, s11, g, d, ymax, loss=15., gj=None, kphi=0., off=10., cell=(5.9e-3, 20., 1e-15, 0.)):
        s.cell = cell; I0, RE, C, RS = cell; C = max(2*C, 2e-15); RS = max(RS, 1.); s.cell = (I0, RE, C, RS); G = lambda f: 1/(2*(.0287/I0+1/(1/RE+1/(RS+1/(2j*np.pi*f*C))))); H = trace(FR, loss, (f, s11)); H[0] = H[0].real; s.a = XT*H*grid(f, d); s.p = grid(f, g/d/G(f)); s.H1 = [np.exp(-2j*np.pi*FR*(k-2)*TS) for k in range(5)]; s.j = None if gj is None else grid(f, gj/d/G(f)); s.kphi = kphi; s.off = np.radians(off)
    def wave(s, c, veff=.6, both=False, lin=False):
        y = veff/2*np.fft.irfft(s.a*sum(a*h for a, h in zip(c, s.H1)), N); I0, RE, C, RS = s.cell; e = 1e-3 if lin else 1.; Y = np.fft.rfft(pair(y*s.KV*e, I0*s.KI, RE, C, RS)/s.KV/e); y = np.fft.irfft(Y*s.p, N)
        return (y, .5*(1+np.sin(s.kphi*np.fft.irfft(Y*s.j, N)-s.off))) if both else y
    def train(s, target=3.95, x0=(.03, -.36, -.02, .06), nfev=110, smax=SMAX, sw=30., wo=.6, **k):
        """Tx taps for the lowest TDECQ (minus wo x OMA in dB) at the wanted settled pad swing. returns taps, dict"""
        T_ = lambda x: np.r_[x[:2], 1, x[2:]]
        def swing(y): z = y*1.; i0 = int(np.argmax(np.fft.irfft(np.fft.rfft(z)*LC, N))); return z[(63*OS+i0+np.arange(-32, 33)) % N].mean()-z[(69*OS+i0-16+np.arange(-32, 33)) % N].mean()
        def ev(x, *a): y, P = s.wave(T_(x), both=True) if s.j is not None else (s.wave(T_(x)),)*2; v, o, _ = rxfast(P, *a); return v, o, max(1e-3, swing(y)), y
        def c(x): v, o, w, _ = ev(x, (-4, 2), 1, 1); return v-(wo*10*np.log10(o) if s.j is not None else 0)+sw*max(0, np.log(target/w))+20*max(0, 1+abs(x).sum()-smax)
        x = minimize(c, x0, method="Nelder-Mead", options=dict(maxfev=nfev, xatol=2e-3, fatol=5e-3, initial_simplex=np.array([x0]+[np.array(x0)+.06*np.eye(4)[i]*(-1 if i == 1 else 1) for i in range(4)]))).x; v, o, w, y = ev(x); return T_(x), dict(TD=v, OMA=10*np.log10(o), OS=w, PPS=float(np.ptp(y)))
