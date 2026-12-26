"""Linear optimisation of the CTLE/pre-driver (small CMA-ES on the full transistor-level chain incl. trace and output stage)."""
import sys, json, os, time
from concurrent.futures import ThreadPoolExecutor
from front import *; from tb_mzm import MZ; from link import *; from fastrx import Link
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
#            lo      hi     start  (log-scaled)
B = dict(I1L=(3e-3, 11e-3, 5e-3), R1L=(30, 200, 90), I1H=(2e-3, 10e-3, 6e-3), C1H=(15e-15, 250e-15, 100e-15), R1H=(1, 100, 20), RL1=(15, 120, 40), LL1=(10e-12, 45e-12, 40e-12), IE1=(1.8e-3, 5e-3, 3e-3),
         I2L=(3e-3, 12e-3, 7e-3), R2L=(12, 120, 28), I2H=(2e-3, 10e-3, 5e-3), C2H=(15e-15, 250e-15, 40e-15), R2H=(1, 60, 6), RL2=(20, 150, 70), LL2=(9e-12, 45e-12, 20e-12), IE2=(2.5e-3, 8e-3, 5e-3),
         I3=(14e-3, 29e-3, 24e-3), R3=(5.8, 30, 7), C3=(5e-15, 200e-15, 60e-15), LL3=(6e-12, 9e-12, 7e-12), RL3=(45, 150, 65), Rbd=(3, 25, 4), Lin_pk=(5e-12, 50e-12, 35e-12),
         I=(8e-3, 14e-3, 11.5e-3), RE=(12, 40, 20), Cde=(3e-15, 80e-15, 20e-15), pitch=(150, 230, 180), Rbt=(50, 300, 110), Rt=(45, 100, 60), wo1=(2, 8, 4), wo2=(3, 14, 7), wi1=(2, 8, 4), wi2=(2, 6, 2.5), mlen=(1., 2.2, 1.5), mRT=(35, 55, 45), Rcd=(8, 40, 15))
FIX = dict(nxc=4, nx1=5); VEFF = .6; TGT = 3.87                 # main-tap amplitude (Vppd) and settled outer swing (V) the Tx taps are trained for
up = lambda v, d=.05: float(np.ceil(v/d-1e-6)*d)
def bias(p):
    """supplies and device sizes that follow from the currents"""
    em = lambda i, d=1.3e-3, lo=2: max(lo, min(10, int(round(i/d)))); par2 = lambda a, b: a*b/(a+b)
    for k in "12": p[f'n{k}H'] = em(p[f'I{k}H']/2); p[f'n{k}L'] = em(p[f'I{k}L']/2); p[f'n{k}c'] = em((p[f'I{k}L']+p[f'I{k}H'])/2, 1.4e-3, 3); p[f'nE{k}'] = em(p[f'IE{k}'], 1.1e-3)
    p['n3'] = em(p['I3']/2, 1.6e-3, 4); p['VT1'] = up(1.5+.465*p['I3']*par2(p['RL3'], p['Rt'])); p['VTT'] = up(3.28+.465*8*p['I']*par2(p['Rbt'], 50.)); return p
def full(x):
    p = {k: float(np.exp(np.log(l)+np.clip(v, 0, 1)*np.log(h/l))) for (k, (l, h, _)), v in zip(B.items(), x)}; p.update(FIX); p.update(wo=(p['wo1']+p['wo2'])/2, two=p['wo2']-p['wo1'], wi=(p['wi1']+p['wi2'])/2, twi=p['wi2']-p['wi1']); return bias(p)
def power(P): return P['VTT']*.925*8*P['I']+P['VCC']*(P['I1L']+P['I1H']+P['I2L']+P['I2H']+2*P['IE1']+2*P['IE2']+3.5e-3)+P['VT1']*.93*P['I3']+P['VCAS']*4e-3
LV = None
def refl22(P):
    """worst differential S22 up to 53 GHz, dB"""
    net, p = core(**P); src = f"Vsp sp 0 dc {p['VTT']} ac 0.5\nVsn sn 0 dc {p['VTT']} ac -0.5\nRLp oppad sp 50\nRLn onpad sn 50\nRsp rfp vbi 50\nRsn rfn vbi 50"
    d = run(net+"\n"+src, "ac lin 18 3e9 54e9", ["vr(oppad)-vr(onpad)", "vi(oppad)-vi(onpad)"]); return 20*np.log10(abs(2*(d[:, 1]+1j*d[:, 2])-1).max())
def pam():
    global LV
    if LV is None: LV = np.random.default_rng(3).integers(0, 4, 255)*2/3-1
    return LV
ND = [("eL1p", "eL1n"), ("eH1p", "eH1n"), ("cH1p", "cH1n"), ("eL2p", "eL2n"), ("eH2p", "eH2n"), ("cH2p", "cH2n"), ("ePp", "ePn")]
def peak(f, H):
    """0.5 % - 99.5 % half-range of the linear PAM4 waveform, main tap VEFF"""
    q = pulse(f, H); w = np.fft.irfft(np.fft.rfft(np.pad(q, (0, 255*32-len(q))))*np.fft.rfft(np.kron(pam(), np.eye(1, 32)[0])), 255*32); return VEFF/2*np.diff(np.quantile(w, [.005, .995]))[0]/2
def ac_link(P, m, f1=150e9, n=150):
    """small-signal response with the modulator attached: f, S11, pads, cell input, mean junction voltage, ND nodes"""
    net, p = core(**P); mz, M = mzm(p, {'nseg': 10, **m}); N = M['nseg']; e = lambda a, b: [f"vr({a})-vr({b})", f"vi({a})-vi({b})"]; pr = [("rfp", "rfn"), ("oppad", "onpad"), ("ip1", "in1")]+ND+[(f"jp{i}", f"jn{i}") for i in range(N)]
    d = run(net+"\n"+SRC.format(v=p['VBI'], n=-0.5)+mz, f"ac lin {n} {f1/n} {f1}", sum((e(*x) for x in pr), [])); f = d[:, 0]; c = [2*(d[:, i]+1j*d[:, i+1]) for i in range(1, d.shape[1], 2)]; z = (np.arange(N)+.5)*M['len']/N; k = len(pr)-N
    return f, c[0]-1, c[1], c[2], sum(x*np.exp(-2j*np.pi*f*(M['len']-a)*1e-3*M['ng']/2.998e8) for x, a in zip(c[k:], z))/N, c[3:k]
def fast_stab(P):
    """all-fast corner to 160 GHz: smallest mu factor and gain peak relative to 53 GHz (dB)"""
    from stab import sp, mu; from design import CORN
    c = dict(CORN["all_fast"]); r = sp("d", 160e9, 80, **{**P, **{k: (P[k]*1.05 if k in ("VCC", "VTT", "VT1", "VCAS") else v) for k, v in c.items()}}); a = 20*np.log10(abs(r[2])); return float(mu(*r[1:]).min()), float(a.max()-np.interp(FN, r[0], a))
MK = ("mlen", "mRT", "moff", "mjs", "mVa", "mCtl", "mL"); VPADQ = 3.55          # modulator keys of a parameter set; dc level of the output pads
def mzpar(p):
    m = dict(len=p.get('mlen', 1.5), RT=p.get('mRT', 50.)); m.update({b: p[a] for a, b in (("mCtl", "Ctl"), ("mL", "L"), ("mVa", "Va")) if a in p})
    if p.get("mjs"): from junction import jn; m.update(js=p["mjs"], **{k: v for k, v in jn(p["mjs"], round(VPADQ-m.get("Va", 0.), 3)).items() if k in ("Cj0", "Vbi", "mj", "Rs", "VpiL", "loss")})
    return m
def metric(p, verbose=False, loss=15., rng=True, off=10., wo=.6, **kw):
    P = {**F, **p, **kw}; mz = mzpar(P); f, s, g, d, gj, v = ac_link(P, mz); t0 = trace(f, loss, (f, s)); LK = Link(f, s, g, d, 2*P["I"]*.96*8*50*P["Rbt"]/(50+P["Rbt"]), loss, gj, np.pi/(MZ['VpiL']*10)*mz['len'], off, (P['I']/2, P['RE'], P['Cde'], P.get('Rcd', 0.))); c, LR = LK.train(TGT, wo=wo); TD, OS, PPS, OMA = [LR[k] for k in ("TD", "OS", "PPS", "OMA")]; t = t0*Hffe(f, c, 1/BAUD); h = g*t; s11 = 20*np.log10(abs(s[f < 54e9])).max(); sc = abs(c).sum()
    i = dict(L1=v[0]/P['R1L']/P['I1L'], H1=(v[1]-v[2])/P['R1H']/P['I1H'], L2=v[3]/P['R2L']/P['I2L'], H2=(v[4]-v[5])/P['R2H']/P['I2H'], PD=v[6]/P['R3']/P['I3'])
    M = {k: peak(f, x*t) for k, x in i.items()}; vo = peak(f, h)*2; M['DA'] = vo/(2*P['I']*.96*8*50*P['Rbt']/(50+P['Rbt'])); pw = power(P); pk = 20*np.log10(abs(np.interp(FN, f, abs(g)))/abs(g[0])); lo = pk
    if rng: f2, _, g2 = ac(54e9, 27, **{**P, 'boost': .1}); lo = 20*np.log10(np.interp(FN, f2, abs(g2))/abs(g2[0]))
    lim = dict(L1=.6, H1=.55, L2=.6, H2=.55, PD=.6); pen = TD+30*max(0, np.log(3.93/OS))+.05*max(0, s11+11)+4*sum(max(0, M[k]-lim[k]) for k in lim)+20*max(0, pw-.593)+1.*pw+2*max(0, sc-1.5)+wo*(1.85*mz['len']-OMA)+.08*max(0, 7.5-(pk-lo))
    if rng: st, xp = fast_stab(P); pen += 20*max(0, 1.02-st)+1.*max(0, xp-3.5)
    pen += 6*sum(max(0, P[f'RL{k}']*(P[f'I{k}L']+P[f'I{k}H'])/2-(P['VCC']-lohi[0]))+max(0, lohi[1]-P[f'RL{k}']*(P[f'I{k}L']+P[f'I{k}H'])/2) for k, lohi in (('1', (2.40, .13)), ('2', (2.27, .28))))
    return dict(sfs=(f, s), TD=TD, OS=OS, PPS=PPS, OMA=OMA, LK=LK, dc=20*np.log10(abs(g[0])), pk=pk, pk_lo=lo, s11=s11, pp=vo, pw=pw, txpk=sc*VEFF, taps=c.round(3).tolist(), **M) if verbose else pen
def cost(x):
    try: c = metric(full(x)); return (c if np.isfinite(c) else 99)+10*np.sum(np.clip(-x, 0, 9)**2+np.clip(x-1, 0, 9)**2)
    except Exception: return 99.
def cma(fun, x0, sg, it, lam, seed=0, nw=8):
    n = len(x0); rng = np.random.default_rng(seed); mu = lam//2; w = np.log(mu+.5)-np.log(np.arange(1, mu+1)); w /= w.sum(); me = 1/(w**2).sum()
    cc = (4+me/n)/(n+4+2*me/n); cs = (me+2)/(n+me+5); c1 = 2/((n+1.3)**2+me); cm = min(1-c1, 2*(me-2+1/me)/((n+2)**2+me)); ds = 1+2*max(0, np.sqrt((me-1)/(n+1))-1)+cs; ch = np.sqrt(n)*(1-1/4/n+1/21/n/n)
    m = np.array(x0, float); C = np.eye(n); ps = np.zeros(n); pc = np.zeros(n); best = (99, m)
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(nw) as ex:
        for g in range(it):
            D, Q = np.linalg.eigh(C); D = np.sqrt(np.maximum(D, 1e-12)); y = (rng.standard_normal((lam, n))*D)@Q.T; X = m+sg*y; c = np.array(list(ex.map(fun, X))); i = np.argsort(c)
            if c[i[0]] < best[0]: best = (c[i[0]], X[i[0]].copy())
            Y = y[i[:mu]]; yw = w@Y; m = m+sg*yw; ps = (1-cs)*ps+np.sqrt(cs*(2-cs)*me)*(Q@((Q.T@yw)/D)); hs = np.linalg.norm(ps)/np.sqrt(1-(1-cs)**(2*g+2)) < (1.4+2/(n+1))*ch
            pc = (1-cc)*pc+hs*np.sqrt(cc*(2-cc)*me)*yw; C = (1-c1-cm)*C+c1*np.outer(pc, pc)+cm*(Y.T*w)@Y; sg *= np.exp(min(1, cs/ds*(np.linalg.norm(ps)/ch-1)))
            if g % 10 == 0 or g == it-1: np.save(f'{RES}/cma_{tag}.npy', best[1]) if 'tag' in globals() else 0; print(g, "%.3f %.3f sg %.3f" % (best[0], c[i[0]], sg), flush=True)
    return best
if __name__ == "__main__":
    tag, it, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); FIX.update(json.loads(sys.argv[4]) if len(sys.argv) > 4 else {})
    prev = f'{RES}/opt_{tag}.x.npy'; x0 = np.load(prev) if os.path.exists(prev) and '--cold' not in sys.argv else [np.log(s/l)/np.log(h/l) for l, h, s in B.values()]; t = time.time(); b = cma(cost, x0, float(os.environ.get('SG', .2)), it, 18, seed, int(os.environ.get('NW', 5))); np.save(prev, b[1]); p = full(b[1]); print(time.time()-t, metric(p, True)); print({k: float('%.3g' % v) for k, v in p.items()}); json.dump(p, open(f"{RES}/opt_{tag}.json", "w"), indent=1)
