"""Lightly doped junction for the modulator (data/junction_family.json): body dose scale js, anode bias Va. jn(js, v) -> line parameters at v volts of reverse bias; phase(js) -> phase table; doping loss plus 0.5 dB/cm of undoped guide."""
import json, os, numpy as np; from functools import lru_cache; from scipy.optimize import least_squares
FAM = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "junction_family.json")))["fam"]; LPAS = .5; HEAVY = 16.4      # dB/cm: undoped guide; total for the measured, heavily doped device
@lru_cache(None)
def table(js):
    x, S = np.log(js), [np.log(q["s"]) for q in FAM]; g = lambda k: np.exp([np.interp(x, S, [np.log(max(1e-9, q[k][i])) for q in FAM]) for i in range(len(FAM[0]["V"]))]); t = dict(V=np.array(FAM[0]["V"]), phi=g("phi"), C=g("C"), Rs=g("Rs"), loss=g("loss")); t["phi"][0] = 0; return t
def phase(js): t = table(js); s0 = t["phi"][1]/t["V"][1]; return lambda v: np.where(np.asarray(v) < 0, np.asarray(v)*s0, np.interp(v, t["V"], t["phi"]))
@lru_cache(None)
def jn(js, v):
    t = table(js); i = t["V"] <= 4; r = least_squares(lambda q: q[0]*(1+t["V"][i]/q[1])**-q[2]/t["C"][i]-1, [t["C"][0], .9, .4], bounds=([10, .3, .1], [900, 4, 1.2])).x; ph = phase(js); a, b = max(v-.7, 0), v+.7; at = lambda k: float(np.interp(v, t["V"], t[k]))
    return dict(Cj0=r[0]*1e-15, Vbi=r[1], mj=r[2], Rs=at("Rs"), VpiL=float(np.pi/10*(b-a)/(ph(b)-ph(a))), loss=at("loss")+LPAS, C=at("C"))
if __name__ == "__main__":
    for s in (.7, .85, 1., 1.07, 1.25, 1.5, 2.):
        for v in (1., 1.5, 2.5, 3.5): print(s, v, {k: round(float(x), 3) for k, x in jn(s, v).items() if k in ("VpiL", "C", "Rs", "loss")})
