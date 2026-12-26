"""Sensitivity of the 106 GBd PAM4 driver output (50 ohm, reference receiver) to extraction error, supply impedance, SerDes amplitude/bandwidth and ESD; plus supply currents."""
import sys, os, json, link; from corners import *
def em(s):
    """all full-wave inductances of the front end, feeds and cell risers scaled by s"""
    p = par(); return {**{k: p[k]*s for k in ("LL1", "LL2", "Lw1", "Lw2", "Linb", "Lbt", "Lstub", "Lesd")}, **{k: [[w, l, a*s, c] for w, l, a, c in p[k]] for k in ("fin", "fout")}}
def w(s): return {k: F[k]*s for k in ("Cw", "Cwy", "Cwe", "Cwbf", "Cwt_f")}
C = dict(nominal={}, wiringC_x1p3=w(1.3), wiringC_x0p7=w(.7), EM_L_plus10pc=em(1.1), EM_L_minus10pc=em(.9), inductor_Q_8=dict(QL=8.), peakL_plus15=dict(LL1=par()['LL1']*1.15, LL2=par()['LL2']*1.15), rails=dict(rails=True), ESD_C_x1p5=dict(Cesd=par()['Cesd']*1.5), no_ESD=dict(esd=0), mzm_len_plus10pc=dict(mlen=par()['mlen']*1.1), bias_plus5deg=dict(moff=par()['moff']+5), bias_minus5deg=dict(moff=par()['moff']-5))
def case(k):
    try: o = link4(par(), "typ", 1., n=4, sw=SWG, v50=True, **k); return {q: float(o[q]) for q in ("tdecq", "er", "oma_dB", "outer", "td50", "RLM", "pp")}
    except Exception as e: return dict(err=repr(e)[-150:])
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(int(os.environ.get("NW", 6))) as ex: R = dict(zip(C, ex.map(case, C.values())))
    for c, r in R.items(): print("%-14s" % c, {k: round(v, 3) if k != 'err' else v for k, v in r.items()}, flush=True)
    P = {}
    for c in ("typ", "all_slow", "all_fast"):
        net, p = core(**par(**CORN[c])); d = np.atleast_2d(run(net+"\n"+SRC.format(v=p['VBI'], n=-.5)+load(p), "op", ["i(vcc)", "i(vbb)", "i(vtt)", "i(vcas)", "i(vbi)"]))[0][-5:]; P[c] = dict(I_VCC=-d[0]*1e3, I_VT1=-d[1]*1e3, I_VTT=-d[2]*1e3, I_VCAS=-d[3]*1e3, power_mW=float(-(d[0]*p['VCC']+d[1]*p['VT1']+d[2]*p['VTT']+d[3]*p['VCAS'])*1e3)); print(c, {k: round(float(v), 1) for k, v in P[c].items()})
    json.dump(dict(sens=R, power=P), open(RES+"/sens.json", "w"), indent=1, default=float)
