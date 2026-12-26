"""Compact L/C/M models fitted to the full-wave S-parameters (5 to 70 GHz, differential mode, lossless metal): the elements that sim/front.py and sim/outstage.py use.
usage: lcm.py            fits everything found in em/out and writes em/extracted.json
Every wire branch is a uniform line (total L, total C, cut into pi sections) and every port node has an extra C (via stacks, pads, corners)."""
import sys, os, json, numpy as np
from scipy.optimize import least_squares
H = os.path.dirname(os.path.abspath(__file__)); P = json.load(open(H+"/ports.json")); FF = np.arange(5e9, 71e9, 5e9)
def load(name, ex=None):
    n = len(P[name]); S = np.full((99, n, n), np.nan, complex)
    for i in ex or range(n): r = np.load(H+f"/out/{name}_{i+1}.npz"); f = r["f"]; S[:, :, i] = r["S"].T
    j = [np.argmin(abs(f-x)) for x in FF]; return S[j]
def model(port, L, M, C, f=FF):
    """port = node names; L = [(a, b, L)]; M = {(i, j): M}; C = [(a, b or 0, C)] -> S at 50 ohm"""
    nd = list(port)+sorted({x for a, b, _ in L+C for x in (a, b) if x} - set(port)); k = {x: i for i, x in enumerate(nd)}; n = len(nd); A = np.zeros((n, len(L))); Lm = np.diag([l for *_, l in L]); Cm = np.zeros((n, n))
    for j, (a, b, _) in enumerate(L): A[k[a], j] = 1; A[k[b], j] = -1
    for (i, j), m in M.items(): Lm[i, j] = Lm[j, i] = m
    for a, b, c in C:
        Cm[k[a], k[a]] += c
        if b: Cm[k[b], k[b]] += c; Cm[k[a], k[b]] -= c; Cm[k[b], k[a]] -= c
    G = A@np.linalg.inv(Lm)@A.T; g = np.zeros(n); q = len(port); g[:q] = .02; o = []
    for x in f: w = 2*np.pi*x; o.append(2*np.linalg.inv(1j*w*Cm+G/(1j*w)+np.diag(g))[:q, :q]*.02-np.eye(q))
    return np.array(o)
def wire(br, L, C, K={}, ns=3):
    """branches -> pi-section lists"""
    l, c, M = [], [], {}
    for j, (nm, a, b) in enumerate(br):
        nd = lambda i: a if i == 0 else b if i == ns else f"{nm}.{i}"
        for i in range(ns): l.append((nd(i), nd(i+1), L[j]/ns))
        for i in range(ns+1): c.append((nd(i), 0, C[j]/ns*(.5 if i in (0, ns) else 1)))
    for (i, j), k in K.items():
        for q in range(ns): M[i*ns+q, j*ns+q] = k*np.sqrt(abs(L[i]*L[j]))/ns
    return l, M, c
def err(S, T): return np.sqrt(np.nanmean(abs(S-T)**2)), np.nanmax(abs(S-T))
def fit(name, c0, stack=False):
    """tree of wires; a weak regularisation (stack: the Metal5 ports hang on a via stack under the line whose inductance is wanted) pulls the wire C towards the 2-D value c0 (F per branch), the rest goes to the nodes"""
    br = P[name+"_br"]; lab = [p[0] for p in P[name]]; S = load(name); nb, n = len(br), len(lab); c0 = np.array(c0)
    tm = [p[-1] == "TM2" for p in P[name]]; pt = [a+"'" for a in lab]          # the lumped port itself has inductance (a 10 um tall column under TopMetal2, 4 um under Metal5): fitted, then left out of the result
    def un(x): return np.exp(x[:nb])*30e-12, abs(x[nb:2*nb])*c0, abs(x[2*nb:2*nb+n])*1e-15
    def mk(x): L, C, N = un(x); l, M, c = wire(br, L, C); return model(pt, l+[(q, a, (abs(x[-2] if t else x[-1])+.01)*1e-12) for q, a, t in zip(pt, lab, tm)], M, c+[(a, 0, v) for a, v in zip(lab, N)])
    def res(x): d = (mk(x)-S).ravel(); return np.r_[d.real, d.imag, .01*(x[nb:2*nb]-1), .0003*x[2*nb:2*nb+n], .05*(x[-2]-LP[0]), (0 if stack else .05)*(x[-1]-LP[1])]
    r = least_squares(res, np.r_[np.zeros(nb), np.ones(nb), np.full(n, 2.), LP]); L, C, N = un(r.x); print("port L pH", abs(r.x[-2:]).round(2)); e = err(S, mk(r.x)); rd = lambda k, v: {a: round(float(x), 1) for a, x in zip(k, v)}; bn = [b[0] for b in br]
    print(name, "S error rms %.4f max %.4f, reciprocity %.4f" % (*e, abs(S-S.transpose(0, 2, 1)).max())); print("   L pH", rd(bn, L*1e12), " C fF", rd(bn, C*1e15), " node fF", rd(lab, N*1e15))
    return dict(L=dict(zip(bn, L)), C=dict(zip(bn, C)), N=dict(zip(lab, N)), err=e, Lstack=(abs(r.x[-1])-LP[1])*1e-12, S=(S, mk(r.x)))
def pair(a, b, x0, x1, C, L, ns, t):
    """coupled IN / OUT line section between node pairs"""
    d = (x1-x0)*1e-6/ns; l, c, M = [], [], {}; nd = lambda q, i: a[q] if i == 0 else b[q] if i == ns else f"{t}{q}{i}"
    for i in range(ns):
        for q in (0, 1): l.append((nd(q, i), nd(q, i+1), L[q]*d))
        M[2*i, 2*i+1] = L[2]*d
    for i in range(ns+1): h = d*(.5 if i in (0, ns) else 1); c += [(nd(0, i), 0, (C[0]-C[2])*h), (nd(1, i), 0, (C[1]-C[2])*h), (nd(0, i), nd(1, i), C[2]*h)]
    return l, M, c
def join(*s):
    l, c, M = [], [], {}
    for a, m, b in s: M.update({(i+len(l), j+len(l)): v for (i, j), v in m.items()}); l = l+a; c = c+b
    return l, M, c
def lines(t):
    """per-length C, L [IN, OUT, mutual] of the straight pair, from the 110 and 220 um cuts together; port parasitics common to both"""
    lab = ["il", "ir", "ol", "or"]; S = [load(f"l{t}{n}", (0, 2)) for n in (110, 220)]
    def mk(x): return [model([q+"'" for q in lab], *join(pair(("il", "ol"), ("ir", "or"), 0, n, x[:3]*1e-10, x[3:6]*1e-7, 8, "s"), ([(q+"'", q, x[7]*1e-12) for q in lab], {}, [(q, 0, x[6]*1e-15) for q in lab]))) for n in (110, 220)]
    def res(x): d = np.concatenate([(a-b).ravel() for a, b in zip(mk(x), S)]); d = d[~np.isnan(d)]; return np.r_[d.real, d.imag]
    x = least_squares(res, [.8, .8, .01, 5, 5, .1, 1., 3.]).x; e = [err(a, b) for a, b in zip(S, mk(x))]; print("line", t, "C fF/um", (x[:3]*.1).round(4), "L pH/um", (x[3:6]*.1).round(4), "port fF %.2f pH %.2f" % (x[6], x[7]), "S error", np.round(e, 4).tolist()); return dict(C=(x[:3]*1e-10).tolist(), L=(x[3:6]*1e-7).tolist(), Lp=x[7])
def cell(Li, x0=868., xt=965.8, xc=976.5, x1=1085.):
    """output cell: line pair + base riser + collector riser. Line C and L start from the straight-line values (Li) and may scale by a common factor each"""
    lab = [p[0] for p in P["cell"]]; S = load("cell"); C0, L0 = np.array(Li["C"]), np.array(Li["L"])
    def mk(x):
        C, L = C0*np.r_[x[0], x[1], 1], L0*np.r_[x[2], x[3], 1]; a = ("inl", "oul"); b, c, d = ("ti", "o1"), ("i2", "to"), ("inr", "our")
        return model([q+"'" for q in lab], *join(([(q+"'", q, (LP[0] if P["cell"][i][-1] == "TM2" else LP[1])*1e-12) for i, q in enumerate(lab)], {}, []), pair(a, b, x0, xt, C, L, 3, "a"), pair(b, c, xt, xc, C, L, 1, "b"), pair(c, d, xc, x1, C, L, 3, "c"), wire([("rb", "ti", "base"), ("rc", "to", "coll")], abs(x[4:6])*1e-11, abs(x[6:8])*1e-15, {(0, 1): x[8]}), ([], {}, [("base", 0, abs(x[9])*1e-15), ("coll", 0, abs(x[10])*1e-15), ("base", "coll", abs(x[11])*1e-15)])))
    def res(x): d = (mk(x)-S).ravel(); return np.r_[d.real, d.imag, .003*(x[:4]-1), .0003*x[6:8]]
    x = least_squares(res, [1, 1, 1, 1, 1.5, 3, 3, 8, 0, 1, 2, 1.]).x; print("cell S error rms %.4f max %.4f" % err(S, mk(x)), "line scale C", x[:2].round(3), "L", x[2:4].round(3), "| base riser %.1f pH, %.1f + %.1f fF | collector riser %.1f pH, %.1f + %.1f fF | k %.3f | base-collector %.2f fF" % (abs(x[4])*10, abs(x[6]), abs(x[9]), abs(x[5])*10, abs(x[7]), abs(x[10]), x[8], abs(x[11])))
    return dict(sC=x[:2].tolist(), sL=x[2:4].tolist(), Lb=abs(x[4])*1e-11, Lc=abs(x[5])*1e-11, Cb=abs(x[6])*1e-15, Cb0=abs(x[9])*1e-15, Cc=abs(x[7])*1e-15, Cc0=abs(x[10])*1e-15, k=x[8], Cbc=abs(x[11])*1e-15)
if __name__ == "__main__":
    c2, c3, c5 = .072e-15, .077e-15, .086e-15; o = {}                          # 2-D line C, F/um, for 2, 3 and 5 um lines
    a, b = lines("a"), lines("b"); h = (a["Lp"]+b["Lp"])/2; LP = np.array([h, h*(5.09-1.46)/(11.23-1.46)]); print("port L pH", LP.round(2)); o["fi"] = fit("fi", [60*c3, 200*c3, 170*c3], True); o["fo"] = fit("fo", [30*c5, 170*c5, 60*c5], True); o["fe"] = fit("fe", [88*c2, 3e-15, 78*c2, 78*c2, 4e-15, 2e-15, 60*c5]); o["la"], o["lb"] = a, b; o["cell"] = cell(dict(C=((np.array(a["C"])+b["C"])/2).tolist(), L=((np.array(a["L"])+b["L"])/2).tolist())); 
    sys.path[:0] = [H, H+"/../sim"]; from ms2d import rlgc; o["kC"], o["kL"] = [], []      # ratio to the 2-D line model (sim/outstage.py), per taper end: [IN, OUT]
    PL = {k: o[k].pop("S") for k in ("fi", "fo", "fe")}
    if "plot" in sys.argv:                                                      # docs/em_fit.png: full wave (dots) against the fitted elements (lines)
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; fig, ax = plt.subplots(1, 3, figsize=(13.5, 4.2)); db = lambda x: 20*np.log10(abs(x))
        for ax_, k, t, C in zip(ax, ("fi", "fo", "fe"), ("Input feed with ESD taps", "Output feed with ESD taps", "Front-end wiring, reflection at one end"), ((("pad to termination", 3, 0), ("pad to first diode", 1, 0), ("reflection at the pad", 0, 0)), (("line end to pad", 3, 0), ("line end to first diode", 1, 0), ("reflection at the pad", 3, 3)), (("CTLE 1 load line", 3, 3), ("CTLE 2 load line", 5, 5), ("follower 1 to CTLE 2", 7, 7)))):
            for (n, i, j), c in zip(C, ("#257de0", "#f47230", "#00b894")): S, T = PL[k]; ax_.plot(FF/1e9, db(T[:, i, j]), c=c, lw=2, label=n); ax_.plot(FF/1e9, db(S[:, i, j]), "o", c=c, ms=4)
            ax_.set_title(t, loc="left", fontsize=11); ax_.set(xlabel="frequency (GHz)", xlim=(0, 72)); ax_.grid(color="#e7e7e7", lw=.8); ax_.set_axisbelow(True); ax_.legend(frameon=False, fontsize=9); [ax_.spines[q].set_visible(False) for q in ("top", "right")]
        ax[0].set_ylabel("S-parameter, 50 Ω ports (dB)"); fig.tight_layout(); fig.savefig(H+"/../docs/em_fit.png", dpi=130)
    for (wi, wo), e in zip(((5.75, 2.5), (2., 5.)), (a, b)):
        c = [(-85-wo/2, -85+wo/2, "TM2"), (-30-wi/2, -30+wi/2, "TM2"), (30-wi/2, 30+wi/2, "TM2"), (85-wo/2, 85+wo/2, "TM2")]; C2, L2, *_ = rlgc(c, 1.46, xmax=200, gnds=[(q*57-2, q*57+2, l) for q in (-1, 1) for l in ("TM2", "TM1", "M5")])
        for k, M, v in (("kC", C2, e["C"]), ("kL", L2, e["L"])): o[k].append([v[0]/(M[2, 2]-M[2, 1]), v[1]/(M[3, 3]-M[3, 0])])
    print("full wave / 2-D: C", np.round(o["kC"], 3).tolist(), "L", np.round(o["kL"], 3).tolist()); json.dump(o, open(H+"/extracted.json", "w"), indent=1)
