"""openEMS full-wave run of a geometry from cut.py, one excited port; differential mode (electric wall at y = 0). usage (in the ihp-ems container): fdtd.py name port   env: MF mesh factor, NT threads, TAG
em/ports.json: name -> [[label, x0, y0, x1, y1, layer], ...], lumped 50-ohm ports from the Metal1 ground plane up to that layer. Lossless metal: gives L, C and all couplings; resistance comes from the skin-effect model (ms2d.py)."""
import sys, os, json, numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS
name, ex = sys.argv[1], int(sys.argv[2]); H = os.path.dirname(os.path.abspath(__file__)); G = json.load(open(H+f"/geo_{name}.json")); P = json.load(open(H+"/ports.json"))[name]
q = float(os.environ.get("MF", "1")); DG = float(os.environ.get("DG", "1")); TAG = os.environ.get("TAG", ""); x0, y0, x1, y1 = G["box"]; ZB = dict(M5=5.09, TM1=6.43, TM2=11.23)
F = openEMS(NrTS=300000, EndCriteria=3e-5); F.SetGaussExcite(55e9, 55e9); F.SetBoundaryCond(["PEC"]*6); C = ContinuousStructure(); F.SetCSX(C); m = C.GetGrid(); m.SetDeltaUnit(1e-6); X0, X1, Y1, zb, zt = x0-25, x1+25, y1+20, -12., 50.; Y0 = 0. if y0 == 0 else y0-20
for n, e, k, a, b in (("si", 11.9, 2.0, zb, 0), ("ox", 4.1, 0, 0, 15.73), ("pas", 6.6, 0, 15.73, 16.13)): C.AddMaterial(n, epsilon=e, kappa=k).AddBox([X0, Y0, a], [X1, Y1, b], priority=1)
pec = C.AddMetal("pec"); px, py = {x0, x1}, {max(y0, 0.)}
pec.AddBox([X0, Y0, 1.04], [X1, Y1, 1.46], priority=10)
def add(l, lines):
    for a, b, p in l:
        u = np.array(p).T
        if len(p) == 4 and len(set(u[0])) == 2 and len(set(u[1])) == 2: pec.AddBox([u[0].min(), u[1].min(), a], [u[0].max(), u[1].max(), b], priority=10)
        else: pec.AddLinPoly(u, "z", a, b-a, priority=10)
        if lines and b-a < 3.05 and not (len(set(u[0])) == 2 and len(set(u[1])) == 2) and min(np.ptp(u[0]), np.ptp(u[1])) > 8:      # 45-degree run: fine uniform mesh, otherwise the staircase breaks the line
            st = DG; px.update(np.arange(u[0].min(), u[0].max(), st)); py.update(np.arange(u[1].min(), u[1].max(), st))
        if lines and b-a < 3.05 and a not in (5.58, 8.43): px.update(u[0]); py.update(u[1])
add(G["gnd"], False); [add(s, True) for s in G["sig"].values()]
for _, a, b, c, d, l in P: px.update((a, c)); py.update((b, d))
def mesh(p, lo, hi, res, edge, g=1.4):
    p = sorted(set(np.round([v for v in p if lo <= v <= hi], 3)) | {lo, hi}); s = [p[0]]
    for v in p[1:]:
        if v-s[-1] >= .5*edge or v == hi: s.append(v)
    o = [s[0]]
    for a, b in zip(s[:-1], s[1:]):
        A, B, l, r = [], [], edge, edge
        while sum(A)+sum(B) < b-a:
            if len(A) <= len(B): A.append(min(l, res)); l *= g
            else: B.append(min(r, res)); r *= g
        o += list(a+np.cumsum(np.array(A+B[::-1])*(b-a)/(sum(A)+sum(B))))
    return np.array(o)
xs, ys = mesh(px, X0, X1, 5*q, 1.*q), mesh(py, Y0, Y1, 5*q, 1.*q); zs = mesh({zb, 0, 1.04, 1.46, 5.09, 5.58, 6.43, 8.43, 11.23, 14.23, 15.73, 16.13, zt}, zb, zt, 6*q, .8*q)
for d, v in zip("xyz", (xs, ys, zs)): m.AddLine(d, v)
ports = [F.AddLumpedPort(i+1, 50., [a, b, 1.46], [c, d, ZB[l]], "z", 1. if i+1 == ex else 0, priority=20) for i, (_, a, b, c, d, l) in enumerate(P)]
W = f"/tmp/{name}{ex}"; print("grid", len(xs), len(ys), len(zs), flush=True); F.Run(W, cleanup=True, verbose=1, numThreads=int(os.environ.get("NT", "5"))); f = np.linspace(2e9, 100e9, 99); [p.CalcPort(W, f) for p in ports]
S = np.array([p.uf_ref/ports[ex-1].uf_inc for p in ports]); np.savez(H+f"/out/{name}{TAG}_{ex}.npz", f=f, S=S); print("cells", len(xs)*len(ys)*len(zs), "sum|S|^2", (abs(S)**2).sum(0)[[4, 26, 51, 78]].round(3))
