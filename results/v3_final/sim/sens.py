"""Sensitivity of the 106 GBd PAM4 driver output (50 ohm, reference receiver) to extraction error, supply impedance, SerDes amplitude/bandwidth and ESD; plus supply currents."""
import sys, os, json, link; from corners import *
def w(s): return {k: F[k]*s for k in ("Cw", "Cwy", "Cwe", "Cwbf", "Cwt_f")}
C = dict(nominal={}, wiringC_x1p3=w(1.3), wiringC_x0p7=w(.7), wiringL_x2=dict(Lw=26e-12), inductor_Q_8=dict(QL=8.), peakL_plus15=dict(LL1=par()['LL1']*1.15, LL2=par()['LL2']*1.15), rails=dict(rails=True), ESD_50fF=dict(Cpadf=80e-15), vtx_0p5=dict(vtx=.5), vtx_0p7=dict(vtx=.7), vtx_0p9_boost_min=dict(vtx=.9, boost=.5))
def case(k):
    v = k.get("vtx", VT); p = par(**{a: b for a, b in k.items() if a != "vtx"}); a = opt.metric(p, True, rng=False); a["taps"] = fit(p, a, n=3, target=4.02*v/VT, log=lambda *x, **y: 0)[1] if v == VT else a["taps"]; e = big(p, a, vtx=v) if v != VT else big(p, a); return {q: float(e[q]) for q in ("outer", "tdecq", "RLM", "pp")}
if __name__ == "__main__":
    with ThreadPoolExecutor(int(os.environ.get("NW", 6))) as ex: R = dict(zip(C, ex.map(case, C.values())))
    for c, r in R.items(): print("%-14s" % c, {k: round(v, 3) for k, v in r.items() if k != "delay"}, flush=True)
    P = {}
    for c in ("typ", "all_slow", "all_fast"):
        net, p = core(**par(**CORN[c])); d = np.atleast_2d(run(net+"\n"+SRC.format(v=p['VBI'], n=-.5)+load(p), "op", ["i(vcc)", "i(vbb)", "i(vtt)", "i(vcas)", "i(vbi)"]))[0][-5:]; P[c] = dict(I_VCC=-d[0]*1e3, I_VT1=-d[1]*1e3, I_VTT=-d[2]*1e3, I_VCAS=-d[3]*1e3, power_mW=float(-(d[0]*p['VCC']+d[1]*p['VT1']+d[2]*p['VTT']+d[3]*p['VCAS'])*1e3)); print(c, {k: round(float(v), 1) for k, v in P[c].items()})
    json.dump(dict(sens=R, power=P), open(RES+"/sens.json", "w"), indent=1, default=float)
