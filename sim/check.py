"""Transistor-level check of a parameter set or optimizer state. usage: check.py file.json|file.npy [json overrides] [out.json]"""
import sys, json; from polish import *
if __name__ == "__main__":
    a = sys.argv[1]; p = full(np.load(a)) if a.endswith(".npy") else json.load(open(a)); p.update(json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}); m = metric(p, True); P = {**F, **p}
    with ThreadPoolExecutor(2) as ex:
        A = ex.submit(big, p, m); B_ = ex.submit(opt_rx.optical, m["taps"], m=mzpar(P), off=(0., 5., 10., 15., 20.), vtx=opt.VEFF, s11=m["sfs"], timeout=600, **p); e = A.result(); o = B_.result()
    print("model", {k: round(float(m[k]), 2) for k in ("TD", "OMA", "OS", "PPS", "dc", "pk", "pk_lo", "s11", "pw", "L1", "H1", "L2", "H2", "PD", "DA")}, m["taps"], "MZM", mzpar(P)); print("50ohm", {k: round(float(e[k]), 3) for k in ("outer", "tdecq", "height", "RLM", "pp")}); [print(opt_rx.show(q)) for q, _, _ in o]
    if len(sys.argv) > 3: json.dump(p, open(sys.argv[3], "w"), indent=1)
