"""Figures for README. usage: plots.py"""
import sys, os, json, glob; from corners import *; from front import ac; from eyes import FMT; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
DOC = RES+"/../docs"; C1, C2, C3, INK, MUT = "#257de0", "#f47230", "#00b894", "#191919", "#666666"; db = lambda x: 20*np.log10(abs(x))
plt.rcParams.update({"font.size": 10, "axes.titlelocation": "left", "axes.titlesize": 11, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": MUT, "xtick.color": MUT, "ytick.color": MUT, "text.color": INK, "axes.titlecolor": INK})
def tidy(a): a.grid(color="#e7e7e7", lw=.8); a.set_axisbelow(True); [a.spines[q].set_visible(False) for q in ("top", "right")]
def eye(a, t, y, T, lv, d, c=C1):
    n = len(lv); u = (t-d)/T
    for k in range(3, n-21): q = (u >= k-1.02) & (u <= k+1.02); a.plot(u[q]-k, y[q], c=c, lw=.6, alpha=.2 if n > 200 else .35, rasterized=True)
    a.set(xlim=(-1, 1), xlabel=f"unit intervals (1 UI = {T*1e12:.1f} ps)"); tidy(a)
def lag(t, y, T, lv):
    """sampling phase for display when the eye is closed: max correlation with the data"""
    k = np.arange(3, len(lv)-21); g = np.arange(-1, 6, 1/32); return max(g, key=lambda d: np.corrcoef(np.interp((k+d)*T, t, y), lv[k])[0, 1])*T
GR, F0 = "#c2c2c2", 53.125
def MF(a, mf, E):
    """measured EO response of the 2 mm device, the line model behind it, and the dual-drive device used here"""
    x = json.load(open(RES+"/../data/mzm_fit.json")); g = np.arange(1, 121)*1e9; m = E["3"]; k = [(u, v) for u, v in zip(m["f"], m["dB"]) if v is not None]; M = {**MZ, **mzpar({**F, **par()})}
    n = lambda y: db(y)-db(y[0]); a.plot(*zip(*k), "o", c=MUT, ms=4, label="measured, 2 mm, −3 V"); a.plot(g/1e9, n(mf.eo(g, x["L"], x["C"], x["R30"], x["tand"], x["Rt"], mf.CJ(3)/2, 2*mf.RSJ)[0]), c=C1, lw=2, label="line model of that device")
    a.plot(g/1e9, n(mf.eo(g, M["L"], M["Ctl"], M["Rs30"], x["tand"], M["RT"], mf.CJ(3), mf.RSJ, ln=M["len"])[0]), c=C2, lw=2, label=f"dual-drive, {M['len']:.2f} mm, {M['RT']:.0f} Ω: used here"); a.axvline(F0, c=GR, lw=1, ls="--"); a.axhline(-3, c=GR, lw=1); a.set(xlabel="frequency (GHz)", ylabel="electro-optic response (dB)", ylim=(-8, 2), title="Modulator: line model and the measured device"); a.legend(frameon=False, labelcolor=INK, loc="lower left"); tidy(a)
def fin(fig, n, d=130): fig.tight_layout(); fig.savefig(f"{DOC}/{n}.png", dpi=d); plt.close(fig)
if __name__ == "__main__":
    Z = {f: np.load(f"{RES}/eye_{f}.npz") for f in FMT}; R = {f: json.load(open(f"{RES}/eye_{f}.json")) for f in FMT}; p = par(); P = {**F, **p}
    f, s, g = ac(120e9, 240, **p); t = trace(f, 15., (f, s)); at = lambda y: float(np.interp(F0, f/1e9, db(y))); fig, ax = plt.subplots(1, 2, figsize=(12, 4.6)); a = ax[0]
    for y, c, n in ((g, C1, "driver"), (g*t, C3, "trace + driver"), (t, C2, "trace alone (measured board + line)")): a.plot(f/1e9, db(y), c=c, lw=2, label=n)
    a.axvline(F0, c=GR, lw=1, ls="--"); a.text(54, -29, "Nyquist, 53 GHz", color=MUT, fontsize=9); a.set(xlim=(0, 80), ylim=(-32, 34), xlabel="frequency (GHz)", ylabel="differential gain (dB)", title=f"Driver gain: {db(g[0]):.0f} dB at DC, {at(g):.0f} dB at Nyquist"); a.legend(frameon=False, loc="lower left", labelcolor=INK); tidy(a); a = ax[1]
    for b, c, n in ((.05, "#84b9f3", "IBST 0.1 mA"), (.5, "#519ced", "1 mA"), (1, C1, "2 mA (nominal)"), (1.5, "#0e3d7e", "3 mA")): f, s, g = ac(120e9, 240, **par(boost=b)); a.plot(f/1e9, db(g), c=c, lw=2, label=n)
    a.axvline(F0, c=GR, lw=1, ls="--"); a.set(xlim=(0, 80), ylim=(5, 34), xlabel="frequency (GHz)", ylabel="driver gain (dB)", title="Boost control: DC gain stays put, peaking moves"); a.legend(frameon=False, loc="lower left", labelcolor=INK); tidy(a); fin(fig, "response")
    # measured inputs of the link model
    import mzm_fit as mf; E = json.load(open(RES+"/../data/mzm_eo_measured.json")); fig, ax = plt.subplots(1, 2, figsize=(12, 4.3)); a = ax[0]; f = np.linspace(.25, 80, 320)*1e9
    a.plot(f/1e9, db(trace(f, LMEAS)), c=C1, lw=2, label="board as measured"); a.plot(f/1e9, db(trace(f, 15.)), c=C2, lw=2, label="used here, 15 dB"); a.axvline(F0, c=GR, lw=1, ls="--"); a.set(xlabel="frequency (GHz)", ylabel="insertion loss (dB)", title="Channel: measured C2C test board", ylim=(-40, 0)); a.legend(frameon=False, labelcolor=INK); tidy(a); MF(ax[1], mf, E); fin(fig, "measured_inputs")
    z = Z["pam106"]; T, lv = float(z["T"]), z["lv"]; r = R["pam106"]; fig, ax = plt.subplots(2, 3, figsize=(13, 7.8)); tt = np.arange(len(z["tx"]))*T*len(lv)/len(z["tx"])
    for a, (x, y, n, l, yl) in zip(ax.ravel(), ((tt, z["tx"]/2, f"SerDes output with FFE, {.6*r['taps'][2]:.2f} Vppd main tap", (-.4, .4), "differential (V)"), (z["t"], z["vin"], "Driver input, after 15 dB trace", (-.3, .3), "differential (V)"), (z["t"], z["drv"], f"Driver output into 50 Ω, {r['drv']['outer']:.1f} Vppd outer", (-2.4, 2.4), "differential (V)"),
        (z["tm"], z["P"], f"MZM optical output, ER {r['rx']['er']:.1f} dB", (0, 1), "power / maximum"), (z["te"], z["eq"], f"After reference receiver, TDECQ {r['rx']['tdecq']:.1f} dB", None, "equalized power"))): eye(a, x, y, T, lv, lag(x, y, T, lv)); a.set(title=n, ylabel=yl); l and a.set(ylim=l)
    ax[1, 2].axis("off"); fin(fig, "link_pam106")
    fig, ax = plt.subplots(2, 4, figsize=(17, 7.6))
    for j, q in enumerate(FMT):
        z = Z[q]; T, lv, r = float(z["T"]), z["lv"], R[q]; eye(ax[0, j], z["t"], z["drv"], T, lv, lag(z["t"], z["drv"], T, lv)); ax[0, j].set(title=FMT[q][3]+"\ndriver output into 50 Ω", ylabel="differential (V)", ylim=(-2.4, 2.4)); eye(ax[1, j], z["te"], z["eq"], T, lv, lag(z["te"], z["eq"], T, lv)); ax[1, j].set(title="optical, after receiver"+(f": TDECQ {r['rx']['tdecq']:.1f} dB" if "tdecq" in r["rx"] else f": eye {100*r['rx']['h']['height']:.0f} %"), ylabel="equalized power")
    fin(fig, "eyes_formats", 110)
