"""ESD network as drawn (PDK diode and HV-MOS models): human-body-model pulses (100 pF through 1.5 kohm and 7.5 uH, about 10 ns rise) on every pin type against ground, clamp leakage and supply ramp. A simulation with compact models, not a qualification:
the PDK models have no snapback, no thermal failure and no fitted high-current region for the clamp transistors. -> results/esd.json"""
import os, json, numpy as np; from concurrent.futures import ThreadPoolExecutor as T
os.environ["NG_INIT"] = "osdi '%s/eda/osdi-sg13g2/psp103.osdi'\n" % os.path.expanduser("~")
from ng import run, MODELS; RES = os.path.dirname(os.path.abspath(__file__))+"/../results"
LIB = f".lib {MODELS}/cornerMOShv.lib mos_tt\n.include {MODELS}/sg13g2_esd.lib\n"; RW = .3                 # ohm of rail wiring in the discharge path
def unit(n, d, s, bleed=False): return f"XM{n} {d} g{n} {s} 0 sg13_hv_nmos w=20u l=0.45u ng=2 m=92\nCc{n} {d} g{n} 3.56p\nRg{n} g{n} {s} 100k"+(f"\nRb{n} {d} {s} 100k" if bleed else "")
clamp = lambda n, r, two: f"Rw{n} {r} {r}w{n} {RW}\n"+(unit(n+"u", f"{r}w{n}", f"m{n}", True)+"\n"+unit(n+"l", f"m{n}", "0", True) if two else unit(n, f"{r}w{n}", "0"))
pair = lambda r: f"XDU {r} pin 0 diodevdd_2kv\nXDL {r} pin 0 diodevss_2kv"
PIN = {"supply 2.7 / 2.35 / 2.0 V": clamp("a", "pin", False), "VTT 4.5 V": clamp("a", "pin", True), "INP / INN": pair("rail")+"\n"+clamp("a", "rail", False), "OUTP / OUTN": pair("rail")+"\n"+clamp("a", "rail", True), "IREF / IBST": pair("rail")+"\n"+clamp("a", "rail", False)}
def hbm(a):
    n, v = a; r = "rail" if "rail" in PIN[n] else "pin"
    for opt, st in (("", .2), (".options method=gear", .1), (".options method=gear gmin=1e-10", .05), (".options method=gear reltol=5e-3 gmin=1e-10", .02)):        # the fast edge sometimes needs smaller steps
        try: d = np.atleast_2d(run(LIB+PIN[n]+f"\nCr {r} 0 1p\nCh h 0 100p ic={v}\nRh h hl 1500\nLh hl pin 7.5u\nRl h 0 1g\n.temp 27\n{opt}", f"tran {st}n 400n 0 {st}n uic", ["v(pin)", "v(h)", f"v({r})"], timeout=100))
        except Exception as e: continue
        if d.shape[1] == 4 and d[-1, 0] > 390e-9: break
    else: return n, v, None
    i = abs(d[:, 1]).argmax(); return n, v, dict(pin=float(d[i, 1]), rail=float(d[abs(d[:, 3]).argmax(), 3]), t=float(d[i, 0]*1e9), at200=float(np.interp(200e-9, d[:, 0], d[:, 1])))
def dc(two, V, t): d = run(LIB+clamp("a", "r", two)+f"\nV1 r 0 {V}\n.temp {t}", "op", ["i(v1)"]); return float(-np.atleast_2d(d)[0][-1])
def ramp(two, V, tr): d = run(LIB+clamp("a", "r", two)+f"\nV1 r 0 PWL(0 0 {tr} {V})", f"tran {tr/400} {tr*1.5} 0 {tr/400}", ["i(v1)"]); return float(-d[:, 1].min())
if __name__ == "__main__":
    J = [(n, s*v) for n in PIN for v in (500, 1000, 2000) for s in (1, -1)]
    with T(6) as ex: R = [q for q in ex.map(hbm, J)]
    o = dict(hbm={}, leak={}, ramp={})
    for n, v, q in R: o["hbm"].setdefault(n, {})[str(v)] = q; print("%-28s %6d V " % (n, v), "no convergence" if q is None else "pin peak %.1f V at %.1f ns, rail %.1f V, after 200 ns %.1f V" % (q["pin"], q["t"], q["rail"], q["at200"]))
    for nm, two, V in (("2.7 V", False, 2.835), ("VTT", True, 4.725)):
        o["leak"][nm] = {str(t): dc(two, V, t) for t in (27, 100)}; o["ramp"][nm] = {str(tr): ramp(two, V, tr) for tr in (1e-6, 1e-5, 1e-4)}; print(nm, "leakage nA", {k: round(v*1e9, 2) for k, v in o["leak"][nm].items()}, "peak current mA on a supply ramp of", {k: round(v*1e3, 3) for k, v in o["ramp"][nm].items()})
    json.dump(o, open(RES+"/esd.json", "w"), indent=1)
