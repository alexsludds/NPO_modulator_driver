"""Eye suite, typical corner, trained amplitude; run pam106 first. usage: eyes.py <fmt>...   -> results/eye_<fmt>.npz/json : Tx, driver input, driver output into 50 ohm, MZM optical output, after the receiver.
Receiver: 106 and 53 GBd PAM4 use the TDECQ reference receiver (15-tap FFE + 1-tap DFE); NRZ uses a 5-tap FFE."""
import sys, os, json; from corners import *; from tb import rxffe, symbols; from front import ac
FMT = dict(nrz53=(53.125e9, 2, 130, "53 GBd NRZ (53 Gb/s)"), nrz106=(106.25e9, 2, 150, "106 GBd NRZ (106 Gb/s)"), pam53=(53.125e9, 4, 200, "53 GBd PAM4 (106 Gb/s)"), pam106=(106.25e9, 4, 420, "106 GBd PAM4 (212 Gb/s)"))
PRB = ["v(oppad)", "v(onpad)", "v(op1)-v(mn1)", "v(op8)-v(mn8)", "v(y1p)-v(x1p)", "v(y2p)-v(x2p)", "v(vcc)-v(z1pe)", "v(vcc)-v(z2pe)", "v(pcp)-v(ePp)"]
def one(fmt):
    b, M, n, _ = FMT[fmt]; T = 1/b; p = par(); P = {**F, **p}; OFFS = p['moff']; _, rr, _ = link_of(p, "typ", 1.); f, s = rr[0], rr[1]; q0 = f"{RES}/taps_typ.json"; dev = {x: v for x, v in p.items() if x not in ('mlen', 'mRT', 'moff')}; L = opt_rx.Q.pattern(symbols(M, n)) if M == 4 else symbols(M, n); g = ac(150e9, 75, **dev)[2]; fa = np.arange(1, 76)*2e9
    if fmt == "pam106": c = np.array(link4(p, "typ", 1., n=5, sw=SWG, judge=False)["taps"]); json.dump(c.tolist(), open(q0, "w"))
    else: c = ffe_taps(pulse(fa, g*trace(fa, 15., (f, s)), T)); c = c*min(1, 1.5/abs(c).sum(), 1.15*sum(json.load(open(q0)))/c.sum())      # same settled swing (+15 %) as at 106 GBd PAM4
    k = dict(baud=b, pam=M, lv=L, pre=PRE, vtx=opt.VEFF, s11=(f, s), timeout=580, **dev)
    with ThreadPoolExecutor(3) as ex:
        r0, r, m = list(ex.map(lambda j: tran(taps=j[0], dut=j[1], m=mzpar(P), probes=PRB if j[1] == "mzm" else (), off=OFFS, **k), ((np.array([0, 0, c[2], 0, 0]), "50"), (c, "50"), (c, "mzm"))))
    e = meas(**r); q = lambda d: {x: float(v) for x, v in d.items() if np.isscalar(v)}; o = dict(taps=c.round(4).tolist(), drv=q(e), nofe=q(meas(**r0)), stress={x: [float(u), float(v)] for x, u, v in zip(PRB, m["x"].min(0), m["x"].max(0))}, J=[float(m["Jmin"]), float(m["Jmax"])], vmzm_pp=float(np.ptp(m["y"][m["t"] > 2*T])))
    mm = dict(t=m["t"], y=m["P"], T=T, lv=L); o["opt"] = q(meas(**mm))
    if fmt == "pam106": d0 = opt_rx.receive(r["t"], .5+r["y"]/12, L, T)[0]["d"]; v = lambda k0, c: np.interp((k0+d0+np.linspace(-1, 1, 33)+c)*T, r["t"], r["y"]).mean(); o["drv"]["outer"] = float(v(63, 0)-v(69, .5))      # settled runs of 3s and 0s
    if M == 4: w = opt_rx.receive(m["t"], m["P"], L, T); o["rx"] = {**q(w[0]), "h": q(meas(w[1]["g"], w[1]["eq"], T, L))}; te, ye = w[1]["g"], w[1]["eq"]; o["drv_tdecq"] = float(opt_rx.receive(r["t"], .5+r["y"]/12, L, T)[0]["tdecq"])
    else: te, ye = m["t"], rxffe(**mm); o["rx"] = dict(h=q(meas(te, ye, T, L))); kk = np.arange(3, len(L)-20); v = np.interp(kk*T+o["opt"]["delay"], m["t"], m["P"]); o["rx"]["er"] = float(10*np.log10(v[L[kk] == 1].mean()/v[L[kk] == -1].mean()))
    np.savez(f"{RES}/eye_{fmt}.npz", lv=L, T=T, t0=r0["t"], drv0=r0["y"], t=r["t"], drv=r["y"], vin=r["vin"], tx=r["tx"], dt=r["dt"], tm=m["t"], P=m["P"], te=te, eq=ye); json.dump(o, open(f"{RES}/eye_{fmt}.json", "w"), indent=1); return fmt, o
if __name__ == "__main__":
    for x in sys.argv[1:] or FMT:
        f_, o = one(x); print(f_, o["taps"], "drv", {q: round(o["drv"][q], 3) for q in ("height", "outer", "swing", "pp", "RLM") if q in o["drv"]}, "rx", {k: (round(v, 2) if not isinstance(v, dict) else round(v["height"], 2)) for k, v in o["rx"].items()}, "J", np.round(o["J"], 2), "\n  stress", {k: np.round(v, 2).tolist() for k, v in o["stress"].items()}, flush=True)
