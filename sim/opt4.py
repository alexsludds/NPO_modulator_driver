"""Corner-robust optimization: minimizes the worst optical TDECQ over typical, all-slow and all-fast. Device values, modulator length / termination / bias are common; Tx taps, SerDes amplitude (up to 0.6 Vppd main tap) and boost are per corner, as in link training.
usage: opt4.py tag generations seed [start.json]"""
import sys, json, os, time; import opt; from opt import *; import fastrx as fr; from design import CORN; from stab import sp, mu
B.update(I3=(14e-3, 34e-3, 24e-3), R1L=(20, 200, 90), pitch=(120, 230, 180), Rbt=(50, 300, 110), mlen=(.5, 1.6, 1.), mRT=(30, 55, 40), moff=(8, 45, 25), IE1=(1.8e-3, 7e-3, 3e-3), IE2=(2.5e-3, 10e-3, 5e-3), RL1=(12, 120, 40), R2L=(10, 120, 28), R3=(4, 30, 7))
CS = dict(typ=1., all_slow=1.5, all_fast=.6); SWMIN, ERMIN = 1.2, 3.65; GAP = dict(typ=.35, all_slow=.55, all_fast=.1)       # GAP: transistor level minus fast model, dB
XF = os.environ.get("XF"); B["Rcd"] = (15, 40, 18); B["mlen"] = (.5, float(os.environ.get("MLEN", 1.6)), 1.)      # XF: file with the trained link settings of the best design so far: warm start
def warm():
    try: d = json.load(open(XF))["x"]
    except Exception: d = {}
    return {c: np.clip(d.get(c, fr.X0), None, [9, 9, 9, 9, .97]) for c in CS}
def corner(P, c):
    k = CORN[c]; return {**P, **{q: (P[q]*(1.05 if c in ("all_fast", "V_hi") else .95) if q in ("VCC", "VTT", "VT1", "VCAS") else v) for q, v in k.items()}}
def link_of(P, c="typ", boost=None, loss=15.):
    P = {**F, **P}; P = {**corner(P, c), "boost": CS.get(c, 1.) if boost is None else boost}; mz = mzpar(P); r = ac_link(P, mz); f, s, g, d, gj, v = r
    return fr.Link(f, s, g, d, 1., loss, gj, np.pi/(mz.get('VpiL', MZ['VpiL'])*10)*mz['len'], P['moff'], (P['I']/2, P['RE']*P.get('k_r', 1), P['Cde']*P.get('k_c', 1), P['Rcd']*P.get('k_r', 1)), T=P.get('T', 60.)), r, P
def total(p, verbose=False, nfev=110):
    P = {**F, **p}; C = {}; W = warm()
    for c in CS:
        L, r, Q = link_of(P, c); t, i = L.train(SWMIN, x0=W[c], nfev=nfev, ermin=ERMIN, wo=.3); C[c] = {**i, "taps": t}
        if c == "typ": R = r; tt = t
    f, s, g, d, gj, v = R; t = trace(f, 15., (f, s))*Hffe(f, tt, 1/BAUD); w = [C[c]["cost"]+GAP[c] for c in CS]; J = .25*np.log(np.mean(np.exp((np.array(w)-max(w))/.25)))+max(w)+.15*np.mean(w)
    I = dict(L1=v[0]/P['R1L']/P['I1L'], H1=(v[1]-v[2])/P['R1H']/P['I1H'], L2=v[3]/P['R2L']/P['I2L'], H2=(v[4]-v[5])/P['R2H']/P['I2H'], PD=v[6]/P['R3']/P['I3']); M = {k: peak(f, x*t) for k, x in I.items()}; lim = dict(L1=.55, H1=.5, L2=.55, H2=.5, PD=.55); pw = power(P); s11 = 20*np.log10(abs(s[f < 54e9])).max()
    st, xp = fast_stab({**P, "boost": 1.5}); pen = 4*sum(max(0, M[k]-lim[k]) for k in lim)+30*max(0, pw-.600)+.5*pw+.05*max(0, s11+11)+20*max(0, 1.02-st)+.5*max(0, xp-6)+.15*1.85*P['mlen']
    pen += 6*sum(max(0, P[f'RL{k}']*(P[f'I{k}L']+P[f'I{k}H'])/2-(P['VCC']-a))+max(0, b-P[f'RL{k}']*(P[f'I{k}L']+P[f'I{k}H'])/2) for k, a, b in (('1', 2.40, .13), ('2', 2.27, .28)))
    return (J+pen, dict(C=C, M=M, pw=pw, s11=s11, st=st, xp=xp, pen=pen)) if verbose else J+pen
def cost4(x):
    try:
        c, i = total(full(x), True, 45)
        if XF and c < json.load(open(XF))["J"]-.01: t = f"{XF}.{os.getpid()}"; json.dump(dict(J=c, x={k: list(map(float, v["x"])) for k, v in i["C"].items()}), open(t, "w")); os.replace(t, XF)
        return (c if np.isfinite(c) else 99)+10*np.sum(np.clip(-x, 0, 9)**2+np.clip(x-1, 0, 9)**2)
    except Exception: return 99.
enc = lambda p: np.clip([np.log(p.get(k, s)/l)/np.log(h/l) for k, (l, h, s) in B.items()], 0, 1)
def show(p):
    J, i = total(p, True, 200); print("J %.3f pen %.3f pw %.3f s11 %.1f mu %.2f xp %.1f mlen %.2f RT %.1f off %.0f" % (J, i["pen"], i["pw"], i["s11"], i["st"], i["xp"], p["mlen"], p["mRT"], p["moff"]), {k: round(float(v), 2) for k, v in i["M"].items()})
    for c, q in i["C"].items(): print("  %-9s" % c, "TD %.2f ER %.2f OMA %.2f swing %.2f" % (q["TD"], q["ER"], q["OMA"], q["OS"]), q["taps"].round(3).tolist(), flush=True)
if __name__ == "__main__":
    tag, it, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); opt.tag = tag; XF = os.environ["XF"] = f"{RES}/xw_{tag}.json"; json.dump(dict(J=99, x=json.load(open("results/taps_start.json")) if os.path.exists("results/taps_start.json") else {}), open(XF, "w")); p = json.load(open(sys.argv[4] if len(sys.argv) > 4 else RES+"/../sim/values.json")); p.setdefault("moff", 25.); show(full(enc(p))); b = opt.cma(cost4, enc(p), float(os.environ.get('SG', .1)), it, 22, seed, int(os.environ.get('NW', 11))); q = full(b[1]); json.dump(q, open(f"{RES}/opt4_{tag}.json", "w"), indent=1); show(q); print({k: float('%.3g' % v) for k, v in q.items()})
