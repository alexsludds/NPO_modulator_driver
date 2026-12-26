"""Draws the block diagram, the CTLE stage and the pre-driver schematics from the as-drawn values."""
import os, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D = os.path.dirname(os.path.abspath(__file__))+"/"; K = dict(c="#1a1a1a", lw=1.4, solid_capstyle="round"); B = "#1b64be"
class S:
    def __init__(s, w, h, x0=0, y0=0, k=.62): s.f, s.a = plt.subplots(figsize=(w*k, h*k)); s.a.set(xlim=(x0, x0+w), ylim=(y0, y0+h), aspect="equal"); s.a.axis("off"); s.f.subplots_adjust(0, 0, 1, 1)
    def w(s, *p, **k): s.a.plot([q[0] for q in p], [q[1] for q in p], **{**K, **k})
    def t(s, x, y, m, ha="left", va="center", fs=9, **k): s.a.text(x, y, m, ha=ha, va=va, fontsize=fs, **k)
    def dot(s, x, y): s.a.plot([x], [y], "o", c="#1a1a1a", ms=4)
    def pin(s, x, y, m, ha="right"): s.a.plot([x], [y], "s", c=B, ms=7); s.t(x+(-.25 if ha == "right" else .25), y, m, ha, color=B, weight="bold", fs=10)
    def res(s, x0, y0, x1, y1, m="", side=1, ha=None):
        L = np.hypot(x1-x0, y1-y0); u = np.array([x1-x0, y1-y0])/L; n = np.array([-u[1], u[0]]); c = np.array([x0+x1, y0+y1])/2; r = .45
        z = [c+u*(-r+2*r*(i+.5)/6)+n*.16*(-1)**i for i in range(6)]; s.w((x0, y0), tuple(c-u*r), *map(tuple, z), tuple(c+u*r), (x1, y1))
        if m: s.t(*(c+(np.array([.3*side, 0]) if abs(u[1]) > .5 else np.array([0, .42*side]))), m, (ha or ("left" if side > 0 else "right")) if abs(u[1]) > .5 else "center")
    def cap(s, x0, y0, x1, y1, m="", side=1):
        L = np.hypot(x1-x0, y1-y0); u = np.array([x1-x0, y1-y0])/L; n = np.array([-u[1], u[0]]); c = np.array([x0+x1, y0+y1])/2; g = .09
        s.w((x0, y0), tuple(c-u*g)); s.w(tuple(c+u*g), (x1, y1)); [s.w(tuple(c+q*u*g-n*.3), tuple(c+q*u*g+n*.3), lw=2) for q in (-1, 1)]
        if m: s.t(*(c+(np.array([.42*side, 0]) if abs(u[1]) > .5 else np.array([0, .5*side]))), m, ("left" if side > 0 else "right") if abs(u[1]) > .5 else "center")
    def gnd(s, x, y): [s.w((x-q, y-d), (x+q, y-d)) for q, d in ((.28, 0), (.18, .11), (.08, .22))]
    def rail(s, x, y, m): s.w((x-.35, y), (x+.35, y), lw=2.2, c="#b5302a"); s.t(x, y+.25, m, "center", color="#b5302a", weight="bold")
    def npn(s, x, y, d=1, m="", mx=.3):
        """collector (x, y+.8), emitter (x, y-.8), base (x-d*.8, y)"""
        b = x-d*.38; s.w((x-d*.8, y), (b, y)); s.w((b, y-.42), (b, y+.42), lw=2.6); s.w((b, y+.18), (x, y+.5), (x, y+.8)); s.w((b, y-.18), (x, y-.5), (x, y-.8))
        s.a.annotate("", (x, y-.5), (b, y-.18), arrowprops=dict(arrowstyle="-|>", color="#1a1a1a", lw=1.2, shrinkA=0, shrinkB=0))
        if m: s.t(x+d*mx, y, m, "left" if d > 0 else "right")
    def diode(s, x, y0, y1):
        """cathode at the top y1, anode at y0"""
        c = (y0+y1)/2; s.w((x, y0), (x, c-.2)); s.w((x, c+.2), (x, y1)); s.a.fill([x-.24, x+.24, x], [c-.2, c-.2, c+.2], c="#1a1a1a"); s.w((x-.24, c+.2), (x+.24, c+.2), lw=2)
    def line(s, x0, x1, y, m="", c="#f3d9c8"): s.a.add_patch(plt.Rectangle((x0, y-.14), x1-x0, .28, fc=c, ec="#1a1a1a", lw=1.1, zorder=3)); m and s.t((x0+x1)/2, y+.36, m, "center", fs=8)
    def box(s, x0, y0, x1, y1, m, fc="#eaf2fc", fs=10): s.a.add_patch(plt.Rectangle((x0, y0), x1-x0, y1-y0, fc=fc, ec="#1a1a1a", lw=1.3, zorder=3)); s.t((x0+x1)/2, (y0+y1)/2, m, "center", fs=fs, zorder=4)
    def save(s, n): s.f.savefig(D+n+".svg", facecolor="white"); s.f.savefig(D+n+".png", facecolor="white", dpi=130); plt.close(s.f)

import sys; sys.path.insert(0, D+"../sim"); from design import D as V; from front import F; p = {**F, **V}
m = lambda k: f"{p[k]*1e3:.3g} mA"; o = lambda v: f"{v:.3g} Ω"; ph = lambda k: f"{p[k]*1e12:.3g} pH"; ff = lambda k, x=1: f"{p[k]*x*1e15:.3g} fF"; RED = "#b5302a"
# ------------------------------------------------------------ block diagram
s = S(36.8, 7, -.4, -4, .46); y = .55
for q in (1, -1): s.w((.2, q*y), (34.6, q*y))
bl = [(0, 2.4, "SerDes\n0.6 Vppd, FFE\n55 GHz", "#efefef"), (3.2, 6.4, "package trace\n15 dB at 53 GHz", "#efefef"), (7.9, 9.4, "ESD", "#f7e3e3"), (10, 11.8, "50 Ω\nterm.", "#fff"), (12.6, 15.4, "CTLE 1", "#eaf2fc"), (16, 17.6, "EF", "#fff"), (18.4, 21.2, "CTLE 2", "#eaf2fc"), (21.8, 23.4, "EF", "#fff"), (24.2, 26.6, "pre-\ndriver", "#e8f4e6"), (27.4, 31.6, "output stage\n8 distributed\ncascode cells", "#fbeee5"), (32.2, 33.7, "ESD", "#f7e3e3")]
for a, b, t, c in bl: s.box(a, -1.3, b, 1.3, t, c, 10)
s.a.add_patch(plt.Rectangle((7.4, -2.05), 26.8, 4.1, fc="none", ec="#888", ls="--", lw=1.2)); s.t(20.8, 2.4, "driver chip, SG13G2 130 nm SiGe", "center", weight="bold"); s.box(34.6, -1.3, 36.3, 1.3, "MZM", "#fbe7b2")
s.w((14, -1.3), (14, -2.6), (19.8, -2.6), (19.8, -1.3)); s.w((16.9, -2.6), (16.9, -2.8)); s.t(16.9, -3.0, "IBST (boost current, 0.1 to 3 mA)", "center", "top", 9, color=B)
for x, t in ((10.9, "VBI 1.62 V"), (16.8, "VCC 2.7 V"), (24.4, f"VT1 {p['VT1']:.2f} V"), (29.6, f"VTT {p['VTT']:.2f} V, VCAS 2.35 V")): s.t(x, -2.35, t, "center", color=RED, fs=9)
s.save("schematic_top")
# ------------------------------------------------------------ ESD at the RF pads and the supply clamp
um = lambda k: [f"{q[1]:.0f} µm" for q in p[k]]
def rf(s, x0, name, lens, rail, end, stack):
    """pad - line - diode - line - diode - line - circuit; input: upper diode next to the pad, output: lower diode next to the pad"""
    s.pin(x0, 3, name); xs = [x0, x0+2.6, x0+6.2, x0+9.2]; s.w((x0, 3), (xs[3], 3)); [(s.line(a+.5, b-.5, 3), s.t((a+b)/2, 2.6, l, "center", fs=8.5)) for a, b, l in zip(xs, xs[1:], lens)]; s.dot(xs[1], 3); s.dot(xs[2], 3)
    u, d = (xs[2], xs[1]) if stack else (xs[1], xs[2]); xc = u-1.7 if stack else u+1.7; s.w((u, 3), (u, 3.7)); s.diode(u, 3.7, 4.7); s.w((u, 4.7), (u, 5.6), (xc, 5.6)); s.w((u-.4, 5.6), (u+.4, 5.6), lw=2.2, c=RED); s.t(u, 5.9, rail, "center", color=RED, weight="bold")
    s.w((d, 3), (d, 1.7)); s.diode(d, .9, 1.7); s.w((d, .9), (d, .5)); s.gnd(d, .5); s.t(xs[3]+.15, 3, end); s.box(xc-.95, 4.25, xc+.95, 5.2, "clamp"+(" × 2\nin series" if stack else ""), "#f7e3e3", 8.5); s.w((xc, 5.6), (xc, 5.2)); s.w((xc, 4.25), (xc, 3.95)); s.gnd(xc, 3.95)
s = S(36, 8.4, -1.6, -1.2, .5); rf(s, 0, "INP", um("fin"), "VCC", "50 Ω\nCTLE 1", False); rf(s, 13.6, "OUTP", um("fout")[::-1], "VTT", "output\nline", True)
s.t(-1.4, 6.8, "RF pads: PDK 2 kV diode pair spread along the feed line", fs=11, weight="bold"); s.t(27.2, 6.8, "Supply clamp, one per DC pad", fs=11, weight="bold")
x = 32; s.rail(x-1.5, 5.4, "supply"); s.w((x-3.6, 5.4), (x, 5.4)); s.cap(x-2.6, 5.4, x-2.6, 3, "3.6 pF", -1); s.res(x-2.6, 3, x-2.6, .6, "100 kΩ", -1); s.dot(x-2.6, 3); s.w((x-2.6, 3), (x-.6, 3)); s.w((x-.6, 2.4), (x-.6, 3.6), lw=2.2); s.w((x-.42, 2.4), (x-.42, 3.6), lw=2.6); s.w((x-.42, 3.45), (x, 3.45), (x, 5.4)); s.w((x-.42, 2.55), (x, 2.55), (x, .6)); s.w((x-2.6, .6), (x, .6)); s.w((x-1.3, .6), (x-1.3, .4)); s.gnd(x-1.3, .4); s.t(x+.25, 3, "HV NMOS\n1840 / 0.45 µm", fs=8.5)
s.save("schematic_esd")
# ------------------------------------------------------------ CTLE stage (stage 1 values / stage 2 values)
v = lambda f: f(1)+" / "+f(2)
s = S(25, 19.4, -12.5, -7.2, .56)
s.rail(0, 9.7, "VCC 2.7 V"); s.w((-3.2, 9.7), (3.2, 9.7)); s.dot(0, 9.7)
for q in (-1, 1):
    x = q*3.2; d = -q; lab = q > 0
    s.res(x, 9.7, x, 8.1, v(lambda k: f"{p[f'RL{k}']:.3g}")+" Ω" if lab else "", 1); xs = np.linspace(0, 1, 60); s.w(*[(x+q*.22*abs(np.sin(4*np.pi*u)), 8.1-1.1*u) for u in xs]); lab and s.t(x+.45, 7.55, v(lambda k: f"{p[f'LL{k}']*1e12:.3g}")+" pH")
    s.dot(x, 6.6); s.w((x, 7.0), (x, 6.0)); s.npn(x, 5.2, d, "cascode" if lab else "", .35); s.w((x-d*.8, 5.2), (x+q*1.4, 5.2)); s.rail(x+q*1.4, 5.2, ""); s.t(x+q*1.4, 5.6, "VCAS 2.35 V", "center", color=RED, fs=8.5, weight="bold")
    # follower
    s.w((x, 6.6), (x+q*3.4, 6.6)); s.npn(x+q*4.2, 6.6, q); s.w((x+q*4.2, 7.4), (x+q*4.2, 8.2)); s.rail(x+q*4.2, 8.2, "VCC"); s.w((x+q*4.2, 5.8), (x+q*4.2, 4.6)); s.dot(x+q*4.2, 5.2); s.w((x+q*4.2, 5.2), (x+q*5.6, 5.2)); s.a.plot([x+q*5.6], [5.2], "s", c=B, ms=7); s.t(x+q*5.6, 5.65, "OUT+" if q > 0 else "OUT−", "center", color=B, weight="bold")
    s.a.add_patch(plt.Circle((x+q*4.2, 4.2), .4, fc="white", ec="#1a1a1a", lw=1.4)); s.gnd(x+q*4.2, 3.5); s.w((x+q*4.2, 3.8), (x+q*4.2, 3.5)); s.t(x+q*4.75, 4.2, v(lambda k: f"{p[f'IE{k}']*1e3:.3g}")+" mA" , "left" if q > 0 else "right", fs=8.5)
    # collectors: LF device inside, HF device outside
    s.w((x, 4.4), (x, 3.7)); s.dot(x, 3.7); s.w((q*1.5, 3.7), (q*5.6, 3.7) if False else (x+q*1.9, 3.7)); s.w((q*1.5, 3.7), (q*1.5, 3.3)); s.w((x+q*1.9, 3.7), (x+q*1.9, 3.3))
    s.npn(q*1.5, 2.5, -q); s.npn(x+q*1.9, 2.5, -q); s.w((q*2.3, 2.5), (q*2.5, 2.5), (q*2.5, 1.35), (x+q*3.1, 1.35)); s.w((x+q*2.7, 2.5), (x+q*3.1, 2.5), (x+q*3.1, 1.35)); s.dot(x+q*3.1, 1.35); s.w((x+q*3.1, 1.35), (x+q*5.6, 1.35)); s.a.plot([x+q*5.6], [1.35], "s", c=B, ms=7); s.t(x+q*5.6, .9, "IN−" if q > 0 else "IN+", "center", color=B, weight="bold")
    s.res(q*1.5, 1.7, q*1.5, -.4, "", 1); s.w((q*1.5, -.4), (0, -.4))
    e = x+q*1.9; s.w((e, 1.7), (e, -2.4)); s.dot(e, -2.4); s.res(e, -2.4, q*1.6, -2.4, v(lambda k: f"{p[f'R{k}H']:.3g}")+" Ω" if q < 0 else "", 1); s.w((e, -2.4), (e, -3.6)); s.a.add_patch(plt.Circle((e, -4.0), .4, fc="white", ec="#1a1a1a", lw=1.4)); s.w((e, -4.4), (e, -4.9)); s.gnd(e, -4.9); s.t(e+q*.55, -4.0, v(lambda k: f"{p[f'I{k}H']*5e2:.3g}")+" mA", "left" if q > 0 else "right", fs=8.5); s.t(e+q*.55, -4.55, "IBST", "left" if q > 0 else "right", color=B, weight="bold", fs=9)
s.cap(-1.6, -2.4, 1.6, -2.4, v(lambda k: f"{p[f'C{k}H']*1e15:.3g}")+" fF", -1)
s.t(0, .95, v(lambda k: f"{p[f'R{k}L']:.3g}")+" Ω\neach side", "center", fs=8.5); s.dot(0, -.4); s.w((0, -.4), (0, -.75)); s.a.add_patch(plt.Circle((0, -1.05), .3, fc="white", ec="#1a1a1a", lw=1.4)); s.gnd(0, -1.38); s.t(.42, -1.05, v(lambda k: f"{p[f'I{k}L']*1e3:.3g}")+" mA", fs=8.5)
s.t(-12.2, 11.6, "CTLE stage", fs=12, weight="bold"); s.t(-12.2, 10.3, "values: stage 1 / stage 2\nHBTs: npn13G2, 0.07 × 0.9 µm fingers\n"+f"LF pair {p['n1L']} / {p['n2L']},  HF pair {p['n1H']} / {p['n2H']},\ncascode {p['n1c']} / {p['n2c']},  follower {p['nE1']} / {p['nE2']} fingers", va="top", fs=9)
s.t(0, -5.9, "Inner pair (resistor-degenerated) sets DC gain and input range. Outer pair (capacitor-coupled) adds gain only at high frequency;\nits tail current is the boost control. All current sources are degenerated HBT mirrors.", "center", fs=9, style="italic"); s.save("schematic_ctle")
# ------------------------------------------------------------ pre-driver
s = S(17, 11, -8.5, -3.8, .56)
for q in (-1, 1):
    x = q*2.2; s.npn(x, 2, -q, f"npn13G2\n{p['n3']} fingers" if q > 0 else "", 1.0); s.w((x+q*.8, 2), (x+q*3, 2)) if q < 0 else s.w((x+.8, 2), (x+3, 2)); 
    s.a.plot([x+q*3], [2], "s", c=B, ms=7); s.t(x+q*3, 1.5, "from EF+" if q < 0 else "from EF−", "center", color=B, weight="bold"); s.w((x, 2.8), (x, 3.6)); s.dot(x, 3.6); s.res(x, 3.6, x, 5.4, f"{p['RL3']:.3g} Ω", 1 if q > 0 else -1); s.rail(x, 5.4, "VT1")
    s.w((x, 3.6), (x+q*3.2, 3.6)); s.line(x+q*3.2 if q > 0 else x-5.2, x+q*5.2 if q > 0 else x-3.2, 3.6, "OUTN-side input line" if False else "", c="#d9e8d4"); s.t(x+q*4.2, 4.1, "output-stage\ninput line, 50 Ω", "center", "bottom", 8.5)
    s.w((x, 1.2), (x, .6)); s.dot(x, .6); s.w((x, .6), (q*1.2, .6)); s.res(x, .6, x, -1.2, f"{p['R3']:.3g} Ω", 1 if q > 0 else -1)
s.cap(-1.2, .6, 1.2, .6, f"{p['C3']*1e15:.3g} fF", 1); s.w((-2.2, -1.2), (2.2, -1.2)); s.dot(0, -1.2); s.w((0, -1.2), (0, -1.8)); s.a.add_patch(plt.Circle((0, -2.2), .4, fc="white", ec="#1a1a1a", lw=1.4)); s.w((0, -2.6), (0, -3)); s.gnd(0, -3); s.t(.55, -2.2, m("I3")); s.t(-8.2, 6.5, "Pre-driver", fs=12, weight="bold"); s.save("schematic_predriver")
