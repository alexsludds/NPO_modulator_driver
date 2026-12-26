"""Back-annotation 1: element values as drawn (grid, minimum sizes, capped lines) -> results/drawn.json, used by sim/design.py."""
import json, os; from size import V, sizes, rval, cval
H = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(H+"/out/drawn.json")); R, M = sizes(); o = dict(V)
for a, b in (("RE", "RE"), ("Rbt", "RB"), ("Rt", "RI"), ("R3", "R3"), ("RL3", "RL3"), ("Rbd", "Rbd"), *[(f"R{k}{x}",)*2 for k in "12" for x in "LH"], *[(f"RL{k}",)*2 for k in "12"]): o[a] = rval(R[b])
o.update(Rcd=rval(R['RCD']), Cde=cval(M["CDE"])/2, C3=cval(M["C3"])/2, C1H=cval(M["C1H"])/2, C2H=cval(M["C2H"])/2, LL1=D["LL1"], LL2=D["LL2"], pitch=float(round(V["pitch"])), Lin=D["Lin"], RT=rval(R["RIN"]), Ccbf=(cval(D["CB1"])+cval(D["CB2"]))/2)
E = json.load(open(H+"/../em/extracted.json")); W = lambda k, w, l: [[w, x, E[k]["L"][b], E[k]["C"][b]] for x, b in zip(l, "abc")]; N = lambda k: list(E[k]["N"].values())      # full-wave extraction (em/lcm.py)
o.update(esd=1, fin=W("fi", 3., (60., 200., 170.)), fout=W("fo", 4., (30., 170., 60.)), Nin=N("fi"), Nout=N("fo"), Lesd=3e-12+(E["fi"]["Lstack"]+E["fo"]["Lstack"])/2, Cesd=21e-15, Linb=E["fe"]["L"]["inb"], Lw1=E["fe"]["L"]["z1"], Lw2=E["fe"]["L"]["z2"], LL1=E["fe"]["L"]["ld1"], LL2=E["fe"]["L"]["ld2"], Lout=1., Lbt=E["cell"]["Lb"], Lstub=E["cell"]["Lc"], Cio=E["cell"]["Cbc"])
if __name__ == "__main__":
    json.dump(o, open(H+"/../results/drawn.json", "w"), indent=1)
    for k in o: print(k, V.get(k, "-"), o[k])
