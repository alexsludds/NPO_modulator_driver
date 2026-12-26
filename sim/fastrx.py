"""Quick approximation of the P802.3dj reference receiver (tdecq.py) and of the driver's compression, for optimisation loops. Final numbers always come from transistor-level waveforms and tdecq.py."""
import os, numpy as np; from scipy.special import erfc, log_ndtr; from scipy.optimize import minimize; import link; from link import *; from tb_mzm import prbs
OS = 32; NF, NP = 15, 3; TS = 1/BAUD; S0 = (1/6/3.414)**2
def pat(n=170):
    k = int(os.environ.get("POFF", 300)); a, b = prbs(n+k, 9)[k:], prbs(n+k, 11, 5)[k:]; l = (2*a+(a ^ b))*2/3-1.; return np.concatenate([l[:60], [1.]*7, [-1.]*6, l[60:]])
LV = pat(int(os.environ.get("NPAT", 300))); N = len(LV)*OS; FR = np.fft.rfftfreq(N, TS/OS); IX = np.round((LV+1)*1.5).astype(int); K0 = np.arange(14, len(LV)-14); BE = bess(FR); XT = np.fft.rfft(np.kron(LV, np.eye(1, OS)[0]))*OS*np.sinc(FR*TS)*serdes(FR); LC = np.conj(np.fft.rfft(np.kron(LV, np.eye(1, OS)[0])))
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
_IP = np.arange(NF) != NP; _BD = list(zip(np.r_[LOT[_IP], 0., [-.01]*3], np.r_[HIT[_IP], .3, [.01]*3])); _TH = np.array([-1/3, 0, 1/3]); LS = np.log(4.8e-4)
def lse(x): m = x.max(); return m+np.log(np.exp(x-m).sum())
def serfit(X, ix, fb, R, w0, tol=2e-3, maxiter=40, v0=None):
    """reference receiver on samples X (one matrix of NF tap columns per histogram side, in units of the OMA, mean removed), levels ix, previous symbols fb (+-1/2 full scale).
    lowest TDECQ in dB, with taps in the draft's limits, thresholds free by +-1 % and DFE 0...0.3: minimizes ln(SER) at fixed noise and lowers the noise (Newton on the envelope) until min SER = 4.8e-4. Starting from high noise keeps every step smooth, also on long patterns"""
    a = np.mean([x[ix == 3].mean(0)-x[ix == 0].mean(0) for x in X], 0); af = fb[ix == 3].mean()-fb[ix == 0].mean(); n = len(ix); XX = np.concatenate(X); FB = np.r_[fb, fb]; I2 = np.r_[ix, ix]; lo_, hi_ = np.array(_BD).T
    U = [(k, np.where(I2[k] > j, 1., -1.), int((k < n).sum())) for j in range(3) for k in [np.flatnonzero((I2 == j) | (I2 == j+1))]]
    def ser(v, ls):
        """ln SER (smooth maximum of the two sides), gradient, slope in ls = ln(noise before the equalizer)"""
        w = np.empty(NF); w[_IP] = v[:NF-1]; w[NP] = 1; b = v[NF-1]; A = a@w/(1+b*af); y = XX@w-b*A*FB; Rw = R@w; c2 = w@Rw; sg = np.exp(ls)*np.sqrt(c2); th = A*(_TH+v[NF:]); L = [[], []]; Q = []
        for j, (k, s, m) in enumerate(U): u = s*(y[k]-th[j])/sg; l = log_ndtr(-u); L[0].append(l[:m]); L[1].append(l[m:]); Q.append((u, l))
        P = [lse(np.concatenate(l))-np.log(n) for l in L]; m = lse(8*np.array(P))/8-np.log(2)/8; c = np.exp(8*(np.array(P)-m))/2; c /= c.sum(); dy = np.zeros(2*n); dt = np.zeros(3); sl = 0.
        for j, ((k, s, h), (u, l)) in enumerate(zip(U, Q)): i1 = np.arange(len(k)) < h; W = np.exp(np.minimum(-u*u/2-.9189385-np.where(i1, P[0], P[1]), 50))*np.where(i1, c[0], c[1])/n; g = -W*s/sg; dy[k] += g; dt[j] = -g.sum(); sl += W@u
        sA = -b*(dy@FB)+dt@(_TH+v[NF:]); gw = dy@XX+a/(1+b*af)*sA+sl*Rw/c2; gb = -A*(dy@FB)-A*af/(1+b*af)*sA; q = v[NP]-v[NP-1]-b; e = q-np.clip(q, -.4, .25); gv = np.r_[gw[_IP], gb, dt*A]; gv[[NP, NP-1, NF-1]] += 4e3*e*np.array([1, -1, -1.]); return m+2e3*e*e, gv, sl        # with the draft's pre-post limit -0.4...0.25
    m = max(w0[NP], .3); v = np.clip(np.r_[(w0[:NF]/m)[_IP], np.clip(-w0[NF], 0, .3), 0, 0, 0], lo_, hi_) if v0 is None else v0[:-1]; w = np.insert(v[:NF-1], NP, 1.); A = max(a@w, .2); ls = np.log(A/6/3.414/np.sqrt(w@R@w))-.35 if v0 is None else v0[-1]+.03
    for r in range(14):
        q = minimize(lambda v: ser(v, ls)[:2], v, jac=True, method="L-BFGS-B", bounds=_BD, options=dict(maxiter=maxiter, ftol=1e-7)); v = q.x; e, _, sl = ser(v, ls); d = float(np.clip((e-LS)/max(sl, .3), -.5, .5))
        if abs(d) < tol: break
        ls -= d
    ls -= d; w = np.insert(v[:NF-1], NP, 1.); return -10*np.log10(6*3.414)-10/np.log(10)*ls, np.r_[v, ls]
def refine(z, i0, i, w0, maxiter=40, v0=None, tol=2e-3):
    """serfit of the periodic, receiver-filtered waveform z at sampling phase i0 + i (T/OS), +-0.06 UI histograms. w0: MMSE solution (NF taps, DFE, constant)"""
    S = np.arange(len(LV))*OS; g = np.arange(-32, 33); o = z[(S[63]+i0+g) % N].mean()-z[(S[69]+i0-16+g) % N].mean()
    zf = lambda h: .15*z[(S+i0+i+h) % N]+.85*z[(S+i0+i+2*h) % N]; ix = IX[K0]; X = [np.array([np.roll(q, j-NP)[K0] for j in range(NF)]).T/o for q in (zf(-1), zf(1))]; mu = np.mean([[x[ix == j, NP].mean() for j in range(4)] for x in X]); X = [x-mu for x in X]
    r, v = serfit(X, ix, np.roll(LV, 1)[K0]/2, RNOISE[:NF, :NF], w0, tol, maxiter, v0); return r, o, v
def rxtrue(y, phases=(-9, -5, -1, 3), around=(2, 1), maxiter=40, state=None):
    """TDECQ of the periodic waveform y with the reference receiver at its best phase, within about 0.1 dB of tdecq.py. state: dict kept between calls on similar waveforms; searches only around the last phase, from the last receiver"""
    z = np.fft.irfft(np.fft.rfft(y)*BE, N); i0 = int(np.argmax(np.fft.irfft(np.fft.rfft(z)*LC, N))); Q = [(99., 0, None)]; o = 1e-3; quick = state is not None and "v" in state
    def go(i, v0=None):
        nonlocal o
        w = rxfast(y, (i,), 1, 1)[2] if v0 is None else np.zeros(17)
        if w is not None: v, o, x = refine(z, i0, i, w, maxiter, v0, 1e-2 if quick else 2e-3); Q.append((v if v < 20 else 99., i, x))
    if quick:
        p = (state["i"]-i0+N//2) % N-N//2
        if abs(p) > 24: quick = False
        else: [go(p+d, state["v"]) for d in (0, -2, 2)]; b = min(Q, key=lambda q: q[0]); quick = b[0] < 12
    if not quick:
        [go(i) for i in phases]; b = min(Q, key=lambda q: q[0])
        if b[2] is None: return 99., 1e-3, None
        for r in around: [go(b[1]+d, b[2]) for d in (-r, r)]; b = min(Q, key=lambda q: q[0])
    if state is not None and b[2] is not None and np.isfinite(b[2]).all(): state.update(i=b[1]+i0, v=b[2])
    return b[0], o, b[2]
def grid(f, H): a, b = with_dc(f, H); z = np.interp(FR, a, b.real)+1j*np.interp(FR, a, b.imag); return np.where(FR > f[-1], 0, z)
X0 = (.07, -.40, 0., .05, .95)
def settled(z, ratio=False):
    """level of the settled run of 3s minus (or over) the run of 0s"""
    i0 = int(np.argmax(np.fft.irfft(np.fft.rfft(z)*LC, N))); a, b = z[(63*OS+i0+np.arange(-32, 33)) % N].mean(), z[(69*OS+i0-16+np.arange(-32, 33)) % N].mean(); return a/max(b, 1e-3) if ratio else a-b
def er(P): return 10*np.log10(max(1e-3, settled(P, True)))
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
    def __init__(s, f, s11, g, d, ymax, loss=15., gj=None, kphi=0., off=10., cell=(5.9e-3, 20., 1e-15, 0.), T=60.):
        s.cell = cell; I0, RE, C, RS = cell; C = max(2*C, 2e-15); RS = max(RS, 1.); s.cell = (I0, RE, C, RS); s.VT = VT = .0287*(273+T)/333; G = lambda f: 1/(2*(VT/I0+1/(1/RE+1/(RS+1/(2j*np.pi*f*C))))); H = trace(FR, loss, (f, s11)); H[0] = H[0].real; s.a = XT*H*grid(f, d); s.p = grid(f, g/d/G(f)); s.H1 = [np.exp(-2j*np.pi*FR*(k-PRE)*TS) for k in range(5)]; s.j = None if gj is None else grid(f, gj/d/G(f)); s.kphi = kphi; s.off = np.radians(off)
    def wave(s, c, veff=.6, both=False, lin=False, dy=0., dp=0.):
        y = veff/2*np.fft.irfft(s.a*sum(a*h for a, h in zip(c, s.H1)), N); I0, RE, C, RS = s.cell; e = 1e-3 if lin else 1.; Y = np.fft.rfft(pair(y*s.KV*e, I0*s.KI, RE, C, RS, s.VT)/s.KV/e); y = np.fft.irfft(Y*s.p, N)
        return (y+dy, .5*(1+np.sin(s.kphi*np.fft.irfft(Y*s.j, N)+dp-s.off))) if both else y
    @staticmethod
    def taps(x):
        """x = four side taps relative to the main tap (c-2, c-1, c+1, c+2) and the main-tap amplitude relative to 0.6 Vppd -> absolute taps"""
        return x[4]*np.r_[x[:2], 1, x[2:4]]
    def train(s, target=2.5, x0=X0, nfev=150, smax=SMAX, sw=30., wo=.15, ermin=3.5, dy=0., dp=0., quick=False, tdmax=99., **k):
        """Tx taps and amplitude for the lowest TDECQ (minus wo x OMA in dB) with at least the wanted settled pad swing and extinction ratio. returns taps, dict"""
        x0 = np.array(x0, float); st = {}
        def ev(x, *a): y, P = s.wave(s.taps(x), both=True, dy=dy, dp=dp); v, o, _ = rxfast(P, *a) if quick else (rxtrue(P) if a else rxtrue(P, maxiter=25, state=st)); return v, o, max(1e-3, settled(y)), er(P), y
        def c(x): v, o, w, e, _ = ev(x); return v-wo*10*np.log10(o)+10*max(0, v-tdmax)+sw*max(0, np.log(target/w))+3*max(0, ermin-e)+20*max(0, abs(s.taps(x)).sum()-smax)+50*max(0, x[4]-1)+20*max(0, .3-x[4])
        x = minimize(c, x0, method="Nelder-Mead", options=dict(maxfev=nfev, xatol=2e-3, fatol=5e-3, initial_simplex=np.array([x0]+[x0+np.array([.05, -.06, .05, .05, -.12])[i]*np.eye(5)[i] for i in range(5)]))).x; v, o, w, e, y = ev(x, 1); return s.taps(x), dict(TD=v, OMA=10*np.log10(o), OS=w, ER=e, PPS=float(np.ptp(y)), x=x, cost=c(x))
