"""TDECQ penalty of the driver's own output noise per corner (IBST and link taps from results/pvt.json; one transistor-level run per corner for the receiver FFE). usage: noise_tdecq.py [corner ...]
Noise into 50 ohm is scaled by OMA / outer swing, filtered by the reference receiver (Bessel) and its trained FFE, and subtracted in power from the noise the receiver may add at the target SER."""
import sys, noise; from corners import *; import tdecq as Q; from concurrent.futures import ThreadPoolExecutor; import os
D = json.load(open(RES+"/pvt.json"))
def one(c):
    d = D[c]; os.environ["NG_INIT"] = "option sparse\n"; f, s = noise.onoise(**{k: v for k, v in par(**CORN[c], ).items() if k not in opt.MK}, boost=d["boost"]); s = np.where(np.isfinite(s), s, 0)
    p = par(); L, r0, P = link_of(p, c, d["boost"]); q = opt_rx.optical(np.array(d["taps"]), m=mzpar(P), off=(P["moff"],), pre=PRE, s11=(r0[0], r0[1]), vtx=opt.VEFF, timeout=3000, **{a: v for a, v in P.items() if a not in opt.MK})[0][0]
    w = q["w"]; T = 1/BAUD; W = abs(np.exp(-2j*np.pi*f[:, None]*T*np.arange(len(w)))@w); H = abs(Q.rx(f, BAUD)); g = np.linspace(1e8, 150e9, 1500); Wg = abs(np.exp(-2j*np.pi*g[:, None]*T*np.arange(len(w)))@w); Hg = abs(Q.rx(g, BAUD))
    sd = np.sqrt(np.trapezoid((s*H*W)**2, f))/d["outer"]; ceq = np.sqrt(np.trapezoid((Hg*Wg)**2, g)/np.trapezoid(Hg**2, g)); sr = ceq/(6*3.414*10**(q["tdecq"]/10)); t2 = q["tdecq"]-5*np.log10(1-(sd/sr)**2)
    return "%-9s output noise %.1f mVrms, TDECQ %.2f -> %.2f dB with driver noise (FFE noise gain %.2f)" % (c, noise.rms(f, s)*1e3, q["tdecq"], t2, ceq)
if __name__ == "__main__":
    with ThreadPoolExecutor(3) as ex:
        for l in ex.map(one, sys.argv[1:] or list(CORN)): print(l, flush=True)
