"""SG13G2 near-packaged-optics driver (CTLE + pre-driver + distributed output stage) layout generator (KLayout Python + IHP PCells) and LVS reference netlist."""
import sys, os
K = os.environ.get("PDK_ROOT_IHP", os.path.expanduser("~/eda/IHP-Open-PDK")) + "/ihp-sg13g2/libs.tech/klayout"
sys.path[:0] = [K+"/python", K+"/python/pycell4klayout-api/source/python"]
import klayout.db as db
_t = db.Technology.create_technology("sg13g2"); _t.load(K+"/tech/sg13g2.lyt")
_o = os.dup(1); os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
import sg13g2_pycell_lib
os.dup2(_o, 1)
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE+"/out"; os.makedirs(OUT, exist_ok=True)
L = dict(Activ=1, GatPoly=5, Cont=6, M1=8, M2=10, M3=30, M4=50, M5=67, TM1=126, TM2=134, V1=19, V2=29, V3=49, V4=66, TV1=125, TV2=133, pSD=14, MIM=36, Vmim=129, Passiv=9)
ORDER = ["M1", "M2", "M3", "M4", "M5", "TM1", "TM2"]
VIA = {("M1", "M2"): ("V1", .19, .29, .06), ("M2", "M3"): ("V2", .19, .29, .06), ("M3", "M4"): ("V3", .19, .29, .06), ("M4", "M5"): ("V4", .19, .29, .06),
       ("M5", "TM1"): ("TV1", .42, .42, .43), ("TM1", "TM2"): ("TV2", .90, 1.06, .5)}
sys.path.insert(0, HERE); from size import V, sizes, nf
R, M = sizes(); PITCH, N = round(V['pitch']), 8
YI, YO, YS = 30., 85., 57.
def tw(i, a, b):
    """tapered line: width of section i = 0..N (same rule as widths() in sim/outstage.py)"""
    return max(2., round(4*(V.get(a, 5. if a == 'wo' else 3.)+(i/8-.5)*V.get(b, 0)))/4)
WIS, WOS = [tw(i, 'wi', 'twi') for i in range(9)], [tw(i, 'wo', 'two') for i in range(9)]; WO = WOS[-1]
XL, XR = 0., N*PITCH                      # line section start / end
ly = db.Layout(); ly.dbu = .001; ly.technology_name = "sg13g2"
li = {k: ly.layer(v, 0) for k, v in L.items()}
g5 = lambda v: round(v*200)/200
def box(x0, y0, x1, y1): return db.DBox(g5(min(x0, x1)), g5(min(y0, y1)), g5(max(x0, x1)), g5(max(y0, y1)))
class C:
    def __init__(s, name): s.c = ly.create_cell(name); s.gnd = db.Region()   # gnd: M1 shapes allowed to touch the plane
    def r(s, lay, x0, y0, x1, y1, gnd=False):
        b = box(x0, y0, x1, y1)
        if gnd and lay == "M1": s.gnd.insert(b.to_itype(.001))
        s.c.shapes(li[lay]).insert(b)
    def poly(s, lay, pts, w):
        """horizontal - 45deg - horizontal trace with all vertices on the 5 nm grid"""
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts; k = g5(w/2*.41421)*(1 if y2 < y1 else -1); h = w/2
        s.c.shapes(li[lay]).insert(db.DPolygon([db.DPoint(g5(x), g5(y)) for x, y in [(x0, y0+h), (x1+k, y1+h), (x2+k, y2+h), (x3, y3+h), (x3, y3-h), (x2-k, y2-h), (x1-k, y1-h), (x0, y0-h)]]))
    def vias(s, a, b, x0, y0, x1, y1):
        v, sz, sp, enc = VIA[(a, b)]
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        nx, ny = [int((d-2*enc+sp+1e-6)//(sz+sp)) for d in (x1-x0, y1-y0)]
        assert nx > 0 and ny > 0, (a, b, x0, y0, x1, y1)
        px = py = sz+sp; ox = g5((x0+x1)/2-(nx*sz+(nx-1)*sp)/2); oy = g5((y0+y1)/2-(ny*sz+(ny-1)*sp)/2)
        for i in range(nx):
            for j in range(ny): s.r(v, ox+i*px, oy+j*py, ox+i*px+sz, oy+j*py+sz)
        return nx*ny
    def stack(s, a, b, x0, y0, x1, y1, gnd=False):
        i, j = ORDER.index(a), ORDER.index(b)
        for k in range(i, j+1): s.r(ORDER[k], x0, y0, x1, y1, gnd)
        for k in range(i, j): s.vias(ORDER[k], ORDER[k+1], x0, y0, x1, y1)
    def inst(s, name, p, x, y, rot=0, mir=False):
        c = ly.create_cell(name, "SG13_dev", p); assert c, name
        s.c.insert(db.DCellInstArray(c.cell_index(), db.DTrans(rot, mir, g5(x), g5(y)))); return c
    def res(s, x, y, t, w, l, rot=0): return s.inst(t, dict(w=f"{w}u", l=f"{l}u", Calculate="R"), x, y, rot)
    def mim(s, x, y, w, l): return s.inst("cmim", dict(w=f"{w}u", l=f"{l}u", Calculate="C"), x, y)
    def ring(s, x0, x1, y0, y1):
        """substrate-ring contacts on a vertical Activ strip x0..x1, with ground M1"""
        s.r("M1", x0-.1, y0, x1+.1, y1, True); xc = (x0+x1)/2; n = int((y1-y0-.3)//.4)
        for i in range(n): s.r("Cont", xc-.08, y0+.15+i*.4, xc+.08, y0+.31+i*.4)

# ---------------------------------------------------------------- half cell (upper: IN at +YI, OUT at +YO)
hw = g5(R['RE'][1]/2-.02)
h = C("half")
h.res(-R['RE'][1]/2, 1.9, *R["RE"]); re_t = 1.9+R["RE"][2]
h.r("M1", -hw, 0, hw, 1.83); h.r("M2", -hw, 0, hw, 1.8); h.vias("M1", "M2", -hw, .1, hw, 1.7)                    # tail node
h.r("M1", -hw, re_t+.07, hw, re_t+1.0); h.vias("M1", "M2", -hw, re_t+.07, hw, re_t+1.0)
qy = 7.6; h.inst("npn13G2", dict(Nx=5), -3.7, qy)
h.r("M2", -hw, re_t+.05, hw, 4.9); h.r("M2", -4.6, 4., 4.6, qy+.77)                                                   # emitter
h.ring(-6.75, -6.25, qy-.7, qy+3.2); h.ring(6.25, 6.75, qy-2.9, qy+3.2)
# base tap: M1 strip -> M5 riser -> IN
h.r("M1", -6.8, qy-2.0, 4.6, qy-1.02); h.stack("M1", "M5", -6.8, qy-2.1, -5.8, qy-1.02)
h.r("M5", -11.4, qy-2.1, -5.8, qy-1.0); h.r("M5", -11.4, qy-2.1, -10.0, YI+1); h.stack("M5", "TM2", -11.7, YI-1.0, -9.7, YI+1.0)
# Q1 collector -> cascode emitter
h.r("M1", -4.65, qy+1.02, 4.65, qy+2.1); h.r("M2", -4.65, qy+1.4, 4.65, 14.); h.vias("M1", "M2", -4.65, qy+1.4, 4.65, qy+2.1)
cy = 10.9; h.inst("npn13G2V", dict(Nx=4, le="5u"), -7.38, cy)
h.ring(-7.08, -6.58, cy+.5, cy+10.7); h.ring(6.58, 7.08, cy+3., cy+10.7)
# cascode base -> 0.9 pF MIM (M5 plate = ground)
h.r("M1", 4.0, cy+1.45, 7., cy+2.1); h.r("M1", 6.2, cy+.3, 9., cy+2.4); h.stack("M1", "TM1", 6.6, cy+.3, 9.0, cy+2.4); h.r("TM1", 6.6, cy+.3, 12.5, cy+3.0)   # short, wide: loop inductance sets stability
bx, by = 10.5, 11.5; bw, bh = M["CB"]; h.mim(bx, by, bw, bh)
h.r("M5", bx-.6, by-.6, bx+bw+.6, by+bh+2.0); h.r("M5", bx+3, by-2.0, bx+bw+.6, by)
for y0, y1, xa in ((by+bh+.9, by+bh+2.0, bx), (by-2.0, by-.9, bx+3)): h.stack("M1", "M5", xa, y0, bx+bw, y1, True)
# bias feed resistor to VCAS rail (M3, y 49..52)
rx = bx+bw+3.0; h.r("TM1", bx+bw-3, by+3, rx+1.4, by+5.4); h.stack("M3", "TM1", rx-1.0, by+3, rx+1.4, by+5.4)
h.r("M3", rx-.8, by+3, rx+.8, 45.); h.res(rx-4, 46., *R["RCC"]); h.stack("M1", "M3", rx-2, 44.6, rx+2, 45.92); h.stack("M1", "M3", rx-2, 46.58, rx+2, 50.5)
# collector -> OUT (TM1 under IN and shield)
h.stack("M1", "TM1", -4.7, cy+9.1, 4.7, cy+10.9); h.r("TM1", -1., cy+9.2, 1., YO+1.5); h.stack("TM1", "TM2", -2., YO-1.9, 2., YO+1.9)
# emitter peaking capacitor (emitter = top plate, tail = bottom plate)
dw_, dh_ = M["CDE"]; dy = 4.7; _, wq, lq = R["RCD"]; xq0 = 8.3; xq1 = g5(xq0+lq); dx = g5(xq1+3.4+dw_/2); h.mim(dx-dw_/2, dy-dh_/2, dw_, dh_); h.res(xq1, 4.5-wq/2, *R["RCD"], 1)      # damping resistor in series: keeps the cell's input resistance positive
h.r("M2", 5.2, 3.4, xq0-.1, 5.6); h.r("M1", 7.15, 4.5-wq/2+.1, xq0-.07, 4.5+wq/2-.1); h.vias("M1", "M2", 7.15, max(3.4, 4.5-wq/2+.1), xq0-.1, min(5.6, 4.5+wq/2-.1))
h.r("M1", xq1+.07, 4.5-wq/2+.1, xq1+1., 4.5+wq/2-.1); h.stack("M1", "TM1", xq1+.2, 3.4, xq1+2.2, 5.6); h.r("TM1", xq1+.2, max(.9, min(3.4, dy-dh_/2+.2)), dx, max(5.6, dy+dh_/2-.2)); h.r("M5", dx-dw_/2-.6, 0, dx+dw_/2+.6, dy)

# ---------------------------------------------------------------- full gain cell
u = C("gaincell")
u.c.insert(db.DCellInstArray(h.c.cell_index(), db.DTrans())); u.c.insert(db.DCellInstArray(h.c.cell_index(), db.DTrans(db.DTrans.M0)))
tx = -38.; u.inst("npn13G2", dict(Nx=10), tx, 0)
u.ring(tx-3.05, tx-2.55, .5, 3.); u.ring(tx-3.05, tx-2.55, -2.9, -1.6); u.ring(tx+19.2, tx+19.7, -2.9, 3.)
u.r("M1", tx-.9, 1.02, tx+17.5, 2.9); u.stack("M1", "M4", tx-.9, 1.75, tx+17.5, 2.9)
for m in ("M3", "M4"): u.r(m, tx-.9, -2.4, 6., 2.9); u.r(m, 5., -1.2, dx+1, 1.2)
u.stack("M2", "M4", -5.98, -1.2, 5.98, 1.2); u.stack("M4", "M5", dx-2, -1.2, dx+1, 1.2)
_, rw, rl = R["RT"]; ry = -6.2+.66-rl; u.res(tx+8.3-rw/2, ry, *R["RT"])                                                                # tail degeneration
u.r("M2", tx-.9, ry+rl+.07, tx+17.5, .7); u.r("M1", tx-1.5, ry+rl+.07, tx+18.1, ry+rl+1.2); u.vias("M1", "M2", tx-.9, ry+rl+.1, tx+17.5, ry+rl+1.2)
u.r("M1", tx+8.3-rw/2+.1, ry-2.5, tx+8.3+rw/2-.1, ry-.1, True)
# tail base: 100R + 0.5pF to VBT rail (M3, y 62..65)
u.r("M1", -51., -1.7, -48., -.7); u.r("M1", -49., -1.26, tx-.9, -1.02); u.res(-50.5, 1.0, *R["RBT"])
u.r("M1", -50.4, -1.0, -48.6, .93); u.stack("M1", "M4", -50.4, 1.57, -48.6, 3.5); u.r("M4", -50.2, 2.0, -48.8, 65.); u.stack("M3", "M4", -50.5, 62., -48.5, 65.)
cw, ch = M["CT"]; u.mim(-72., -20., cw, ch); u.stack("M1", "TM1", -51., -3.6, -48., -.7); u.r("TM1", -56., -3.6, -48., -1.6)
u.r("M5", -72.6, -22.0, -72.+cw+.6, -19.); u.stack("M1", "M5", -72., -22., -72.+cw, -20.9, True)

# common-mode snubber: tail -> 13 ohm -> 0.4 pF -> ground (virtual ground in differential mode)
_, sw, sl = R["RSN"]; u.res(51., -sw/2, *R["RSN"], 1); u.r("M5", dx, -1.3, 50.4, 1.3); u.stack("M1", "M5", 48.6, -sw/2+.1, 51.-sl-.08, sw/2-.1)
u.stack("M1", "TM1", 51.08, -sw/2+.1, 53., sw/2-.1); u.r("TM1", 51.08, -sw/2+.1, 57., sw/2-.1); cs = M["CSN"][0]; u.mim(54.2, -cs/2, cs, cs)
u.r("M5", 53.6, -cs/2-.6, 54.2+cs+2., cs/2+.6); u.stack("M1", "M5", 54.2+cs+.75, -cs/2, 54.2+cs+2., cs/2, True)


# ---------------------------------------------------------------- front end, upper half (mirrored about y = 0 for the other polarity)
YQ = 12.6; YC = YQ+7.6; YE = YC+3.24; YT = 82.; LPUM = .545; LYV = 92.   # device rows, top of vertical load lines, pH/um of a 2 um TM2 line, VCC rail
fe = C("frontend"); FI = 1.85; n1 = lambda k: int(V[k]); EXTRA = []                            # EXTRA: decoupling MIMs (net, w, l)
def npn(x0, y, n, lg=False, rg=False, base=1.):
    """HBT with ring contacts; lg/rg opens the ring metal on the base side for a Metal1 base exit; widened base strap"""
    fe.inst("npn13G2", dict(Nx=n), x0, y); xr = x0+FI*(n-1)
    fe.ring(x0-3.05, x0-2.55, y-(.7 if lg else 2.9), y+3.2); fe.ring(xr+2.55, xr+3.05, y-(.7 if rg else 2.9), y+3.2)
    fe.r("M1", x0-.95, y-1.02-base, xr+.95, y-1.02); return xr
def vres(xc, y0, k, bot=1., top=1.):
    """vertical resistor with Metal1 terminal bars; returns y of the upper body end"""
    t_, w, l = k; fe.res(g5(xc-w/2), y0, t_, w, l); fe.r("M1", xc-w/2+.1, y0-bot, xc+w/2-.1, y0-.07); fe.r("M1", xc-w/2+.1, y0+l+.07, xc+w/2-.1, y0+l+top); return y0+l
def em_res(x0, xr, k, gnd):
    """emitter degeneration below an HBT of the YQ row; returns (centre x, y of lower body end)"""
    xc = g5((x0+xr)/2); t_, w, l = k; y0 = g5(YQ-5.54-l); vres(xc, y0, k, 1.5 if gnd else 1.1, 1.1)
    fe.r("M2", x0-.9, y0+l+.1, xr+.9, YQ+.7); a = max(x0-.9, xc-w/2+.1); b = min(xr+.9, xc+w/2-.1); fe.vias("M1", "M2", a, y0+l+.1, b, y0+l+1.1)
    if gnd: fe.r("M1", xc-w/2+.1, y0-1.5, xc+w/2-.1, y0-.07, True)
    return xc, y0
def sink(x0, n, k, bus):
    """current sink: HBT, emitter resistor to ground, 100 ohm base resistor and its tap to the axis bus"""
    xr = npn(x0, YQ, n, lg=True); em_res(x0, xr, k, True); xb = x0-5.0
    fe.res(xb-1, YQ-3.1, *R["RBT"]); fe.r("M1", xb-1, YQ-2.6+.03, xb+1, YQ-1.02); fe.r("M1", xb-.9, YQ-2.02, x0-.9, YQ-1.02)
    fe.stack("M1", bus, xb-.8, YQ-4.7, xb+.8, YQ-3.17); fe.r(bus, xb-.4, 0, xb+.4, YQ-3.5); fe.r("M1", x0-.9, YQ+1.02, xr+.9, YQ+2.9); return xr, xb
def spans(a, b, avoid, d=.75):
    o = [(a, b)]
    for v in avoid: o = [q for x, y in o for q in ((x, min(y, v-d)), (max(x, v+d), y)) if q[1]-q[0] > .9]
    return o
def decap(net, x, y, w, l, side="lr", gaps=()):
    """supply MIM: TM1 = supply, M5 = ground, tied to the plane along the sides"""
    fe.mim(x, y, w, l); EXTRA.append((net, w, l)); fe.r("M5", x-(1.9 if "l" in side else .6), y-.6, x+w+(1.9 if "r" in side else .6), y+l+.6)
    ys = [(y, y+l)]
    for g0, g1 in gaps: ys = [q for a, b in ys for q in ((a, min(b, g0)), (max(a, g1), b)) if q[1]-q[0] > 1]
    for a, b in ys:
        if "l" in side: fe.stack("M1", "M5", x-1.9, a, x-.8, b, True)
        if "r" in side: fe.stack("M1", "M5", x+w+.8, a, x+w+1.9, b, True)
CUT = 3.                                                                     # stage-1 supply MIM narrower by this much, where the load line of stage 2 reaches over it
TAP = []
def gaps(k):
    """extra room (um) beyond the default pitch: right of QH for a wide R_H next to the HF sink's base resistor, and left of the follower sink so that the follower base resistor clears the cascode's guard ring"""
    nl, nh, nc, ne = [n1(q) for q in (f"n{k}L", f"n{k}H", f"n{k}c", f"nE{k}")]; sth, ste = nf(V[f"I{k}H"]/2), nf(V[f"IE{k}"]); a = max(0, R[f"R{k}H"][1]/2+6.7-FI*(nh-1)/2-9.9)
    d = max(7.05, (R[f'R{k}L'][1]+R[f'R{k}H'][1])/2+.95-FI*(nl+nh-2)/2); c = FI*(nc-1)/2+3.3+1.3+4.4+R["Rbd"][2]+FI*(ne-1)/2      # follower centre minus riser centre, at least
    stl = nf(V[f"I{k}L"]/2); b = max(0, (R[f"R{k}L"][1]+R[f"RTL{k}"][1])/2+.9-FI*(stl+nl-2)/2-7.05)                 # R_L next to the LF sink's emitter resistor
    return g5(b+.005), g5(a+.005), g5(max(0, c-(d/2+FI*(nh-1)+9.9+a+FI*(sth-1)+9.9+FI*(ste-1)/2))+.005)
def ctle(k, X, xin):
    """one CTLE stage; X = left edge. Order: LF sink, QL, QH, HF sink, follower sink (follower above it, cascode above QL/QH)."""
    nl, nh, nc, ne = [n1(q) for q in (f"n{k}L", f"n{k}H", f"n{k}c", f"nE{k}")]; stl, sth, ste = nf(V[f"I{k}L"]/2), nf(V[f"I{k}H"]/2), nf(V[f"IE{k}"])
    xs = X+9.5; xsr, b1 = sink(xs, stl, R[f"RTL{k}"], "M3"); g0, ga, gb = gaps(k); xl = g5(xsr+7.05+g0); xlr = npn(xl, YQ, nl, rg=True); xh = g5(xlr+7.05); xh = g5(max(xh, xlr+7.05+max(0, (R[f'R{k}L'][1]+R[f'R{k}H'][1])/2+.95-(FI*(nl+nh-2)/2+7.05)))); xhr = npn(xh, YQ, nh, lg=True)
    xt = g5(xhr+9.9+ga); xtr, b2 = sink(xt, sth, R[f"RTH{k}"], "M4"); xe = g5(xtr+9.9+gb); xer, b3 = sink(xe, ste, R[f"RTE{k}"], "M3"); xce = g5((xe+xer)/2)
    # input riser between QL and QH, Metal5 in-line
    xm = g5((xlr+xh)/2); fe.r("M1", xlr, YQ-2.02, xh, YQ-1.02); fe.stack("M1", "M5", xm-1, YQ-2.6, xm+1, YQ-1.0); fe.r("M5", xin, YQ-2.6, xm+1, YQ-.6)
    # LF pair: degeneration to the tail strip; LF sink strap
    xcl, yl = em_res(xl, xlr, R[f"R{k}L"], False); w = R[f"R{k}L"][1]; fe.r("M1", xcl-w/2+.1, .3, xcl+w/2-.1, yl-.07); fe.vias("M1", "M2", xcl-w/2+.1, .3, xcl+w/2-.1, 1.8)
    fe.stack("M1", "M3", xs-.9, YQ+1.4, xsr+.9, YQ+2.9); fe.r("M3", xs-.9, .8, xsr+.9, YQ+2.9); fe.vias("M2", "M3", xs-.9, .8, xsr+.9, 1.8)
    # HF pair: series R, coupling MIM (top = cH, bottom = tail)
    xch, yh = em_res(xh, xhr, R[f"R{k}H"], False); assert yh > 3.5, yh; w = max(R[f"R{k}H"][1]/2-.1, 1.2); fe.r("M1", xch-w, yh-1.1, xch+w, yh-.07); fe.r("M1", xch-1.2, 2.4, xch+1.2, yh-.1); fe.stack("M1", "TM1", xch-1.2, 2.4, xch+1.2, 4.8 if yh > 4.9 else yh-.1)
    cw, ch = M[f"C{k}H"]; xm0, ym0 = g5(xch+3.2), 2.6; fe.r("TM1", xch-1.2, 2.4, xm0+min(3, cw/2), 4.6); fe.mim(xm0, ym0, cw, ch); fe.r("M5", xm0-.6, .8, xm0+cw+.6, ym0+1)
    assert xm0+cw+.6 < xce-1.6 or ym0+ch+.6 < YQ+3.1, "CH too large"
    for a, b in spans(xm0-.4, xm0+cw+.4, (b2, b3)): fe.stack("M2", "M5", a, .8, b, 1.8)
    fe.r("M2", xs-.9, 0, xm0+cw+.6, 1.9)
    fe.r("M2", xhr, YQ-.78, xhr+3.4, YQ+.7); fe.r("M2", xhr+1.4, YQ-.78, xhr+3.4, YQ+2.9); fe.r("M2", xhr+1.4, YQ+1.4, xtr+.9, YQ+2.9); fe.vias("M1", "M2", xt-.9, YQ+1.4, xtr+.9, YQ+2.9)
    # summing node -> cascode
    for a, b in ((xl, xlr), (xh, xhr)): fe.r("M1", a-.9, YQ+1.02, b+.9, YQ+2.9); fe.vias("M1", "M2", a-.9, YQ+1.4, b+.9, YQ+2.9)
    fe.r("M2", xl-.9, YQ+1.4, xhr+.9, YQ+2.9); xc = g5(xm-FI*(nc-1)/2); xcr = npn(xc, YC, nc, lg=True, rg=False); fe.r("M2", xc-.9, YQ+1.4, xcr+.9, YC+.7)
    # cascode base: MIM to ground, RC to VCAS rail
    xb = xc-4.9; fe.r("M1", xb-.9, YC-2.02, xc-.9, YC-1.02); fe.stack("M1", "TM1", xb-.9, YC-2.7, xb+.9, YC-.9); bw = g5(math.floor((xb-2.8-X)*2)/2); bh = 22.; yb = YQ+6.
    fe.mim(X, yb, bw, bh); CB.append((bw, bh)); fe.r("TM1", X+2, YC-2.8, xb+.9, YC-.6); fe.r("M5", X-.6, yb-2., X+bw+.6, yb+bh+2.)
    for y0 in (yb-2., yb+bh+.9): fe.stack("M1", "M5", X, y0, X+bw, y0+1.1, True)
    xr = g5(X+bw/2); fe.r("TM1", xr-1.5, yb+bh-3, xr+1.5, 44.6); fe.stack("M1", "TM1", xr-1.5, 42.9, xr+1.5, 44.6); vres(xr, 45.8, R["RCC"], 1.3, 1.); fe.stack("M1", "M3", xr-2, 46.4, xr+2, 50.5)
    # output node: follower base and shunt-peaked load
    xcc = g5((xc+xcr)/2); fe.r("M1", xc-.9, YC+1.02, xcr+.9, YC+2.9); fe.vias("M1", "M2", xc-.9, YC+1.4, xcr+.9, YC+2.9); q0 = g5(xce-FI*(ne-1)/2); fe.r("M1", xcc-1.3, YC+2.9, xcc+1.3, YC+6.1); fe.stack("M1", "TM2", xcc-1.3, YC+3.7, xcc+1.3, YC+6.3)
    kb = R["Rbd"]; xrb = g5(q0-4.4-kb[2]); yr = g5(max(YC+2.15, YQ+3.5+kb[1]/2)); fe.r("M2", xc-.9, YC+1.4, xrb-.07, YC+2.9); fe.res(xrb+kb[2], yr-kb[1]/2, *kb, 1); fe.r("M1", xrb-1.3, yr-kb[1]/2+.1, xrb-.07, yr+kb[1]/2-.1); fe.vias("M1", "M2", xrb-1.3, YC+1.4, xrb-.07, YC+2.9)
    qr = npn(q0, YE, ne, lg=True); fe.r("M1", q0-4.4+.07, YE-2.02, q0-.9, YE-1.02); fe.r("M1", q0-4.4+.07, yr-kb[1]/2+.1, q0-3.5, yr+kb[1]/2-.1)
    # follower: emitter down to its sink and out on Metal5; collector to VCC
    fe.r("M2", min(q0, xe)-.9, YQ+1.4, max(qr, xer)+.9, YE+.7); fe.vias("M1", "M2", xe-.9, YQ+1.4, xer+.9, YQ+2.9); fe.stack("M2", "M5", xce-1.4, YQ+3.4, xce+1.4, YQ+5.4); xz = g5(xer+4.6); fe.r("M5", xce-1.4, YQ+3.4, xz+1, YQ+5.4); fe.r("M5", xz-1, YQ-2.6, xz+1, YQ+5.4)
    fe.r("M1", q0-.9, YE+1.02, qr+.9, YE+2.9); fe.r("M1", xce-2, YE+1.4, xce+2, YE+5.4); fe.stack("M1", "TM1", xce-2, YE+3.6, xce+2, YE+6.); X1 = xz+2.2
    dw = g5(min(X1-2.2-(xce-5.5), 14.)-(CUT if k == "1" else 0)); dx = g5(xce-dw/2+.5); decap("VCC", dx, YE+8., dw, 88.-YE-8., "lr", ((47., 57.),)); fe.r("TM1", xce-2, YE+3.6, xce+2, YE+11.); fe.r("TM1", dx+1, 84., dx+dw-1, LYV+2)
    # load line: vertical, then left over the cascode-base capacitor if longer
    y0 = YC+5.; ln = V[f"LL{k}"]*1e12/LPUM; ve = min(ln, YT-y0); hz = g5(ln-ve); ye = g5(y0+ve); kl = R[f"RL{k}"]; tp_ = ye+5.1+kl[2]; ye = g5(ye-(tp_-48.6)) if 48.6 < tp_ < 54.8 else ye; DRAWN[f"LL{k}"] = (ye-y0+hz)*LPUM*1e-12; xo = g5(xcc-hz); fe.r("TM2", xcc-1, y0, xcc+1, ye+1); fe.r("TM2", xo-1, ye-1, xcc+1, ye+1); LL.append((k, xcc, xo, ye)); assert xo-1.5 > X-8
    kl = R[f"RL{k}"]; fe.stack("M1", "TM2", xo-1.5, ye-1.5, xo+1.5, ye+1.5); yt = vres(xo, ye+2.9, kl, 1.5, 2.2); w = max(1.5, kl[1]/2-.1); fe.stack("M1", "TM1", xo-w, yt+.45, xo+w, yt+2.2); fe.r("TM1", xo-w, yt+.45, xo+w, LYV+2)
    TAP.append((k, b1, b2, b3))
    PR.extend([("z"+k, "M5", xce, YQ+4.4), ("y"+k, "TM2", xcc, YC+5), ("x"+k, "M2", xm, YQ+2.2), ("eh"+k, "M2", xhr+2.4, YQ+2.), ("el"+k, "M2", (xl+xlr)/2, YQ-3), ("ch"+k, "TM1", xch, 3.5), ("*tl"+k, "M2", (xs+xsr)/2, 1.3), ("vb"+k, "TM1", xb, YC-1.8),
               ("*VBT", "M3", b1, YQ-4), ("*VBH", "M4", b2, YQ-4), ("*VBT", "M3", b3, YQ-4), ("*VCAS", "M3", xr, 50.4), ("*VCC", "TM1", xce, YE+5), ("*VCC", "TM1", xo, LYV+1), ("bf"+k, "M1", q0, YE-1.5), ("in"+k, "M1", xm, YQ-1.5), ("*GND", "M5", X+3, yb-1.5)])
    return X1, xz
DRAWN = {}; CB, LL, PR = [], [], []; import math
def widths():
    """dry run of the x bookkeeping: stage widths"""
    o = []
    for k in "12":
        nl, nh = n1(f"n{k}L"), n1(f"n{k}H"); a = 9.5+FI*(nf(V[f"I{k}L"]/2)-1)+7.05+FI*(nl-1)+max(7.05, (R[f'R{k}L'][1]+R[f'R{k}H'][1])/2+.95-FI*(nl+nh-2)/2)+FI*(nh-1)+9.9+FI*(nf(V[f"I{k}H"]/2)-1)+9.9+FI*(nf(V[f"IE{k}"])-1)+6.8+sum(gaps(k)); o.append(a+.02)
    return o
# pre-driver geometry (right-aligned to x = -38)
np_, ns_ = n1("n3"), nf(V["I3"]/2); xpt = g5(-38-3.4-FI*(ns_-1)); xp = g5(xpt-max(9.9, (R['R3'][1]+R['RTP'][1])/2+.95-FI*(ns_+np_-2)/2, R['R3'][1]/2+6.4-FI*(np_-1)/2)-FI*(np_-1)); XPD = g5(xp-7.); W1, W2 = widths(); XS2 = g5(XPD-W2); XS1 = g5(XS2-W1)
yin = YQ-1.6; _x, xz1 = ctle("1", XS1, XS1-11.); assert abs(_x-XS2) < .2, (_x, XS2); _x, xz2 = ctle("2", XS2, xz1-1); assert abs(_x-XPD) < .2, (_x, XPD)
# pre-driver
xpr = npn(xp, YQ, np_, lg=True); fe.r("M1", xp-6., YQ-2.02, xp-.9, YQ-1.02); fe.stack("M1", "M5", xp-6., YQ-2.6, xp-4., YQ-1.0); fe.r("M5", xz2-1, YQ-2.6, xp-4., YQ-.6); xcp = g5((xp+xpr)/2)
_, y3 = em_res(xp, xpr, R["R3"], False); w3 = R["R3"][1]; w3 = min(w3, FI*(np_-1)+12); fe.r("M1", xcp-w3/2+.1, .3, xcp+w3/2-.1, y3-.07); fe.stack("M1", "M2", xcp-w3/2+.1, .8, xcp+w3/2-.1, 4.); [fe.stack("M2", "M4", a, .8, b, 4.) for a, b in spans(xcp-w3/2+.1, xcp+w3/2-.1, (xpt-5.,))]
_, bp = sink(xpt, ns_, R["RTP"], "M3"); xptr = xpt+FI*(ns_-1); fe.stack("M1", "M4", xpt-.9, YQ+1.4, xptr+.9, YQ+2.9); fe.r("M4", xpt-.9, 0, xptr+.9, YQ+2.9)
for m in ("M2", "M4"): fe.r(m, xcp-w3/2+.1, 0, xptr+.9, 4.)
for a, b in spans(xpt-.9, xptr+.9, (bp,)): fe.stack("M2", "M4", a, .8, b, 1.8)
cw, ch = M["C3"]; x0 = g5(xpr+6.5); fe.r("M2", xpr, YQ-.78, xpr+3.4, YQ+.7); fe.stack("M2", "TM1", xpr+1.5, YQ-1.1, xpr+3.4, YQ+1.3); fe.r("TM1", xpr+1.5, YQ-1.1, x0+3, YQ+1.3); fe.mim(x0, g5(YQ+3-ch), cw, ch); fe.r("M5", x0-.6, .8, x0+cw+.6, YQ+3-ch+1); fe.stack("M4", "M5", x0-.4, .8, x0+cw+.4, 1.8)
fe.r("M1", xp-.9, YQ+1.02, xpr+.9, YQ+2.9); fe.stack("M1", "M2", xp-.9, YQ+1.4, xpr+.9, YQ+2.9); fe.r("M1", xcp-3.5, YQ+2.8, xcp+3.5, YQ+7); fe.r("M2", xcp-3.5, YQ+2.8, xcp+3.5, YQ+7); fe.stack("M1", "TM2", xcp-3.5, YQ+4.2, xcp+3.5, YQ+7.); fe.r("TM2", xcp-1.5, YQ+5, xcp+1.5, YI+7.)
dy = g5(max(0, WIS[0]/2-2.)); fe.stack("M1", "TM2", xcp-3, YI+4.3+dy, xcp+3, YI+6.9+dy); kl = R["RL3"]; yt = vres(xcp, YI+8.3+dy, kl, 1.6, 3.); fe.stack("M1", "TM1", xcp-kl[1]/2+.1, yt+.5, xcp+kl[1]/2-.1, yt+3.); fe.r("TM1", xcp-3, yt+.5, xcp+3, 120.)
dw = 14.; dx = g5(xcp+kl[1]/2+4.); decap("VT1", dx, 38., dw, 62., "lr", ((47., 57.),)); fe.r("TM1", xcp, 60., dx+3, 90.); fe.stack("M3", "TM1", xcp-2, 52.6, xcp+2, 54.4)
fe.r("TM1", XS1+4, LYV, xz2, LYV+14)                                                          # VCC rail with decoupling underneath
for a in (XS1+8., XS2+8.): decap("VCC", g5(a), LYV+1, 40., 12., "lr")
# input: 50-ohm termination and series peaking line
xrt = g5(XS1-10.); k = R["RIN"]; y0 = g5(YQ-4.4-k[2]); vres(xrt, y0, k, 1.2, 1.); fe.stack("M1", "TM2", xrt-1.6, YQ-3.9, xrt+1.6, YQ-.6); fe.r("M5", xrt-1.6, YQ-2.6, XS1, YQ-.6)
fe.r("M1", xrt-k[1]/2+.1, 0, xrt+k[1]/2-.1, y0-.1); XT2 = -351.; xlp = XT2+74.; fe.r("TM2", xrt-1.5, YQ-2.6, xrt+1.5, YI+1.5); fe.r("TM2", xlp, YI-1.5, xrt+1.5, YI+1.5)      # XT2: tap of the lower input ESD diode
PR += [("d", "TM2", xcp, YI), ("ep", "M2", xcp, YQ-3), ("*tp", "M2", xcp, 1.), ("*tp", "M4", xpt+3, YQ+2), ("*VBT", "M3", bp, YQ-4), ("*VT1", "TM1", xcp, 70.), ("in1", "TM2", xrt, YI), ("*VBI", "M1", xrt, 1.)]

# ---------------------------------------------------------------- ESD
NF, WF, CLC = 92, 10., (86., 27.5)                                            # supply clamp: two rows of NF fingers of WF x 0.45 um HV NMOS, coupling MIM rail -> gate above them
ESD = []                                                                      # reference netlist lines
def clamp(kind):
    """RC-coupled NMOS supply clamp, 88 x 32 um, origin bottom centre, rail at the top on TopMetal1. The MIM pulls the gate up during a fast pulse, Rg (100k) keeps it off otherwise.
    kind: single = source on the ground ring; lo = the same plus a drain-source bleeder; up = source on a Metal4 bar (floating, for two in series) plus bleeder"""
    k = C("clamp_"+kind); xa = -42.; p = .83; ya, yb = 2.8, 15.8; tg = lambda y: k.c.shapes(ly.layer(44, 0)).insert(box(xa-.6, y-.9, xa+NF*p+.9, y+WF+.9))
    for x in (-43.9, 43.4): k.ring(x, x+.5, .95, 27.); k.r("M1", x-.1, 0., x+.6, 28.2, True)
    for y in (.2, 27.2): k.r("Activ", -43.9, y, 43.9, y+.6); k.r("pSD", -43.95, y-.05, 43.95, y+.65); k.r("M1", -44., y-.1, 44., y+(1.7 if y < 1 and kind != "up" else .7), True); [k.r("Cont", -43.4+.4*i, y+.22, -43.24+.4*i, y+.38) for i in range(217)]
    for x in (-43.9, 43.4): k.r("Activ", x, .2, x+.5, 27.8); k.r("pSD", x-.05, .2, x+.55, 27.8)
    M2S = [(ya+.3, 0), (ya+2.75, 1), (ya+5.2, 0), (ya+7.65, 1), (yb+.3, 1), (yb+2.75, 0), (yb+5.2, 1), (yb+7.65, 0)]                    # Metal2 straps: 0 source, 1 drain
    for y, up in ((ya, 1), (yb, 0)):
        k.inst("nmosHV", dict(w=f"{NF*WF:g}u", ws=f"{WF:g}u", l="0.45u", ng=str(NF)), xa, y); tg(y)
        g0 = y+WF+.18 if up else y-.58; k.r("GatPoly", xa+.34, g0-.05, xa+NF*p-.04, g0+.4); [k.r("Cont", xa+.6+.4*i, g0+.14, xa+.76+.4*i, g0+.3) for i in range(189)]
        for i in range(NF+1):
            x = g5(xa+.15+i*p); k.r("M1", x-.15, y, x+.15, y+WF)
            for a, d in M2S:
                if y <= a < y+WF and i % 2 == d: [k.r("V1", x-.095, a+.2+.41*j, x+.095, a+.39+.41*j) for j in range(4)]
    k.r("M1", xa+.4, ya+WF+.2, xa+NF*p+2.6, yb-.2)                            # gate bar
    pt = NF*p/10
    for j in range(10):                                                       # Metal3 stripes, source / drain alternating
        x0, x1 = xa+j*pt+.25, xa+(j+1)*pt-.25; d = j % 2; k.r("M3", x0, 3. if d else .1, x1, 31.8 if d else yb+WF-.2)
        for a, e in M2S:
            if e == d: k.vias("M2", "M3", x0, a, x1, a+2.05)
        if not d: k.stack("M3", "M4", x0, .1, x1, 1.9) if kind == "up" else (k.r("M2", x0, .1, x1, 1.9), k.vias("M1", "M2", x0, .1, x1, 1.9), k.vias("M2", "M3", x0, .1, x1, 1.9))
    xe = xa+NF*p; [k.r("M2", xa-.1, a, {(ya+7.65): xe+2.6, (yb+2.75): xe+7.}.get(a, xe+.4), a+2.05) for a, _ in M2S]
    if kind == "up": k.r("M4", -43., 0., 43., 2.)
    k.stack("M3", "TM1", -42.5, 29.4, 42.5, 31.8); w, l = CLC; k.mim(-w/2, 0., w, l); k.r("M5", -w/2-.6, -.6, w/2+.6, l+.6); k.r("TM1", -w/2+.5, .5, w/2-.5, 31.8)
    # gate stack Metal1 -> Metal5 beside the array, gate resistor above and bleeder below it; common source node on the right
    k.r("M1", xe, 13.2, xe+2.7, 15.2); k.stack("M1", "M5", xe+.5, 13.3, xe+2.5, 15.1)
    rg = dict(w="0.5u", l="9u", b="3", ps="0.18u"); k.inst("rhigh", rg, xe+2.9, 16.4); k.r("M1", xe+2.0, 15.0, xe+3.35, 16.25); k.r("M1", xe+2.92, 15.6, xe+3.38, 16.25)
    k.r("M1", xe+5.42, 15.95, xe+5.88, 16.25); k.r("M1", xe+5.42, 15.6, xe+7., 16.2); k.r("M1", xe+6.2, 11.0 if kind != "single" else 15.6, xe+7., 20.4); k.vias("M1", "M2", xe+6.2, 18.7, xe+7., 20.4)
    if kind != "single": k.inst("rhigh", rg, xe+2.9, 12.0, 0, True); k.r("M1", xe+5.42, 12.1, xe+7., 12.6); k.r("M1", xe+1.6, 12.12, xe+3.38, 12.5); k.r("M1", xe+1.6, 11.2, xe+2.5, 12.5); k.vias("M1", "M2", xe+1.6, 11.2, xe+2.5, 12.45)
    return k
CLS = {q: clamp(q) for q in ("single", "up", "lo")}; NCL = [0]
def clnet(kind, d, src):
    """reference netlist of one clamp unit between nets d and src"""
    i = NCL[0]; NCL[0] += 1; ESD.extend([f"MCL{i}{a} {d} gcl{i} {src} GND sg13_hv_nmos w={NF*WF:g}u l=0.45u ng={NF} m=1" for a in "ab"]+[f"CCL{i} {d} gcl{i} cap_cmim w={CLC[0]}u l={CLC[1]}u m=1", f"RCL{i} gcl{i} {src} GND rhigh w=0.5u l=9.845u b=3 ps=0.18u m=1"]+([] if kind == "single" else [f"RBL{i} {d} {src} GND rhigh w=0.5u l=9.845u b=3 ps=0.18u m=1"]))
def dio(c, m, x, y, rot, mir=False): c.inst("esd", dict(model=m), x, y, rot, mir)
def dnet(m, vdd, pad): ESD.append(f"DE{len(ESD)} {vdd} {pad} GND {m} m=1")
def rfesd(name, xt, xb, yl, ta, tb):
    """diode pair for one RF pad above the feed line at y = yl: diode to the supply centred at xt and tapped at ta, diode to ground at xb / tb; supply bar on TopMetal1. Returns the cell"""
    e = C(name); y0 = yl+7.2
    for m, x, q in (("diodevdd_2kv", xt, ta), ("diodevss_2kv", xb, tb)):
        dio(e, m, x+18.525, y0, 1); e.r("M2", x-10.7, y0-2.1, x+10.7, y0+1.); e.r("M2", q-2., yl-1.5, q+2., y0); e.stack("M2", "TM2", q-1.5, yl-1.5, q+1.5, yl+1.5)
    for a, b in ((xt-22., xt-17.5), (xt+17.5, xt+22.)): e.r("M1", a, y0+3., b, y0+6.7, True)                # guard ring of the upper diode to the ground plane
    e.r("M2", xb-10.7, y0+7.5, xb+10.7, y0+14.); e.stack("M1", "M2", xb-10.7, y0+11.4, xb+10.7, y0+14., True)                       # lower diode to ground
    e.stack("M2", "TM1", xt-14., y0+7.4, xt+14., y0+10.8); e.r("TM1", xt-14., y0+7.4, xt+14., y0+16.8); e.r("TM1", xt-14., y0+13., xb-17.4, y0+16.8)      # supply bar; n-well ring of the lower diode
    e.stack("M1", "TM1", xb-21., y0+1.8, xb-17.4, y0+7.8); e.r("TM1", xb-21., y0+1.8, xb-17.4, y0+16.8)
    return e

# ---------------------------------------------------------------- top
KIND = {-3: "IBST", -2: "VCC", -1: "VT1", 0: "VTT", 1: "VTT", 3: "VCAS", 5: "IREF", 7: "VCAS"}
t = C("npo_driver"); XC = [PITCH*(i+.5) for i in range(N)]
for x in XC: t.c.insert(db.DCellInstArray(u.c.cell_index(), db.DTrans(g5(x), 0.)))
for q in (db.DTrans(), db.DTrans(db.DTrans.M0)): t.c.insert(db.DCellInstArray(fe.c.cell_index(), q))
xc_ = XS1-24.5; KM = int(XR//110); xk = lambda k: 20.+110*k                                 # last dc pad column
PX1, PX0, PH = XR+294., -651., 40.; WF1, WF2, XT1, XO1, XO2 = 3., 4., -551., XR+24., XR+194.      # feeds: input pad edge - 60 - ESD tap XT1 - 200 - tap XT2 - 170 um - termination; line end - 30 - tap XO1 - 170 - tap XO2 - 60 um - output pad edge
def pad(x, y, stack=None):
    t.r("TM2", x-PH, y-PH, x+PH, y+PH); t.c.shapes(ly.layer(41, 0)).insert(box(x-PH, y-PH, x+PH, y+PH)); t.r("Passiv", x-PH+2.5, y-PH+2.5, x+PH-2.5, y+PH-2.5)
def label(net, lay, x, y): t.c.shapes(ly.layer(L[lay], 25)).insert(db.DText(net, x, y)); t.c.shapes(ly.layer(L[lay], 2)).insert(box(x-5, y-5, x+5, y+5))
for s in (1, -1):
    for i in range(N+1):                                                      # widths step at the cell centres
        a = XC[i-1] if i else None; b = XC[i] if i < N else None; w = WIS[i]; t.r("TM2", xcp-1.5 if i == 0 else a, s*YI-w/2, XR+2 if b is None else b, s*YI+w/2)
        w = WOS[i]; t.r("TM2", XL-3 if i == 0 else a, s*YO-w/2, XR+6 if b is None else b, s*YO+w/2)
    t.poly("TM2", [(PX0+37, s*100), (XT2+3, s*100), (XT2+73, s*30), (XT2+75, s*30)], WF1); t.poly("TM2", [(XR+5, s*YO), (XR+6, s*YO), (XR+21, s*100), (PX1-37, s*100)], WF2)
    pad(PX0, s*100); pad(PX1, s*100)
    # shield strips, TM1/M5 opened at collector risers
    t.r("TM2", XL-15, s*YS-2, XR+4, s*YS+2)
    ed = [XL-15]+[v for x in XC for v in (x-5, x+5)]+[XR+4]
    for a, b in zip(ed[::2], ed[1::2]):
        t.r("TM1", a, s*YS-2, b, s*YS+2); t.r("M5", a, s*YS-2, b, s*YS+2)
        k = int((b-a)//22)
        for q in range(k+1):
            xq = a+3+q*(b-a-6)/k
            for v in [x-49.5 for x in XC]+[xk(z)-4 for z in KIND if KIND[z] == 'VCAS']:   # keep clear of VBT / VCAS drops
                if abs(xq-v) < 5.5: xq = v+6. if v+6. <= b-3 else v-6.
            t.stack("M1", "TM2", xq-2, s*YS-2, xq+2, s*YS+2, True)
    # output back-termination
    _, w, l = R["RB"]; t.res(-3.5, s*YO-w/2, *R["RB"], 1)                        # rotated: body from x=-3.5 toward -x
    xa, xb = -3.5, -3.5-l
    for x0, x1 in ((xa+.08, xa+3.5), (xb-3.5, xb-.08)): t.stack("M1", "TM1", x0, s*YO-w/2+.7, x1, s*YO+w/2-.7)
    nv = t.vias("TM1", "TM2", xa+.5, s*YO-4.9, xa+3.5, s*YO+4.9); t.r("TM2", xa+.5, s*YO-4.9, xa+3.5, s*YO+4.9); assert nv >= 4   # 23 mA dc, 10 mA/TopVia2
    t.r("TM1", -31., s*(YO-w/2+.7), xb-.1, s*150)
    if xb < -20: t.r("TM1", xb-1., s*143.5, -20., s*150)                       # close the slot to the VTT pad zone
    # input termination
    _, w, l = R["RI"]; xi = XR+3.; t.res(xi+l, s*YI-w/2, *R["RI"], 1)
    t.stack("M1", "TM1", xi-3.5, s*YI-6, xi-.08, s*YI+6); t.stack("TM1", "TM2", xi-3.5, s*YI-1., xi-.6, s*YI+1.); t.r("M1", xi-1.5, s*YI-w/2+.1, xi-.08, s*YI+w/2-.1)
    t.stack("M1", "M4", xi+l+.08, s*YI-w/2+.1, xi+l+4, s*YI+w/2-.1)
    # rails
    t.r("M3", XS1, s*50.5-1.5, XR-6, s*50.5+1.5); t.r("M3", xcp-2, s*52.6, xi+l+4, s*54.4); t.stack("M3", "M5", XR-9, s*50.5-1.5, XR-6, s*50.5+1.5); t.stack("M3", "M4", xi+l+.5, s*52.6, xi+l+4, s*54.4)
xv = xi+l
t.r("M4", xv+.5, -111, xv+4, 111)                                      # VBB
for s in (1, -1):                                                           # join pad zones of one supply
    t.r("TM1", 50, s*149, 100, s*152.5)
t.r("TM1", -31., -65, -28., 65); t.r("M5", XR-9, -52, XR-6, 52)
t.r("M3", XC[0]-52, 62, XC[-1]-48, 65)                                      # VBT rail (top side)
# DC pad zones
gz = [(-530., 195.), (-530., -195.), (PX0, 0), (PX0, 200), (PX0, -200), (PX1, 0), (PX1, 200), (PX1, -200)]; 
KIND[KM] = "VT1"; assert KM > 8; PL = []
def place(c, x, y, s, flip=False): q = db.DTrans(db.DTrans.M0 if (s < 0) != flip else db.DTrans.R0, g5(x), g5(s*y)); t.c.insert(db.DCellInstArray(c.c.cell_index(), q)); PL.append((c, q.to_itype(.001)))
for k in range(-3, KM+1):
    for s in (1, -1):
        net = KIND.get(k, "GND"); x = xk(k); net = "VBI" if net == "IBST" and s < 0 else net
        if net == "IREF" and s < 0: net = "GND"
        if net == "GND": gz.append((x, s*195)); continue
        pad(x, s*195)
        if net in ("IREF", "IBST"): continue
        kind = {0: "up", 1: "lo"}.get(k, "single"); y0 = 124. if net == "VBI" else 113.; e_ = "tb"[s < 0]      # supply clamp at the foot of every dc pad; VTT: two in series over the two VTT pads
        place(CLS[kind], x, y0, s); clnet(kind, *{"up": ("VTT", "VM"+e_), "lo": ("VM"+e_, "GND")}.get(kind, (net, "GND")))
        t.r("TM1", x-40.5, s*(149. if kind == "lo" else y0+20), x+40.5, s*158); t.stack("TM1", "TM2", x-40., s*155.6, x+40., s*158)
        if kind == "up": t.r("M4", x+42, s*113, x+64, s*115); t.r("M4", x+46, s*113, x+64, s*144.8); t.r("M4", x+46, s*142.4, x+70, s*144.8)
        if net == "VCAS": t.r("TM1", x-6, s*106, x-2, s*120); t.stack("M4", "TM1", x-6, s*106, x-2, s*109.5); t.r("M4", x-6, s*49, x-2, s*109); t.stack("M3", "M4", x-6, s*49, x-2, s*52)
        if net == "VT1" and k == KM: t.stack("M4", "TM1", xv+.5, s*107, xv+4, s*111); t.r("TM1", xv+.5, s*107, xv+4, s*118); t.r("TM1", min(x+30, xv+.5), s*113, max(x-30, xv+4), s*118)
for x, y in gz: pad(x, y); [t.stack("M1", "TM2", x+a-1.1, y-36, x+a+1.1, y+36, True) for a in (-37.5, 37.5)]
# ESD at the RF pads: diode pair along the feed, local supply clamp above it (upside down, rail next to the diodes)
ei, eo = rfesd("esd_in", XT1-2, XT2-4., 100., XT1, XT2), rfesd("esd_out", XO1+8, XO2, 100., XO1, XO2); xi_, xo_ = -455., XR+113.
for s, a in ((1, "P"), (-1, "N")):
    place(ei, 0, 0, s); place(eo, 0, 0, s); dnet("diodevdd_2kv", "VCC", "IN"+a); dnet("diodevss_2kv", "VCC", "IN"+a); dnet("diodevdd_2kv", "VTT", "OUT"+a); dnet("diodevss_2kv", "VTT", "OUT"+a)
    place(CLS["single"], xi_, 155., s, True); clnet("single", "VCC", "GND"); t.r("TM1", xi_-42, s*120.2, xi_+30, s*126)
    place(CLS["up"], xo_, 155., s, True); clnet("up", "VTT", "OM"+a); t.r("TM1", xo_-42, s*120.2, xo_+24, s*126); place(CLS["lo"], xo_, 189., s, True); clnet("lo", "OM"+a, "GND"); t.r("M4", xo_-42., s*153., xo_+42., s*159.6)
    t.r("TM1", XT2-25., s*110., xc_+2., s*114.); t.r("TM1", xc_-2., s*90., xc_+2., s*114.)                       # VCC to the input diodes and clamp
    t.stack("M2", "TM1", -30., s*107., -23., s*111.); t.r("M2", -30., s*110.5, 12., s*112.5); t.r("M2", 10., s*108., 12., s*112.5); t.r("M2", 10., s*108., XR+20., s*110.)      # VTT bias of the output diodes and clamp (no dc current)
def pinesd(x, sup, pin):
    """diode pair of a dc control pin, vertical, below its pad"""
    y = 116.; xa, xb = x+36.6, x+39.6; t.inst("esd", dict(model="diodevdd_2kv"), xa, y, 2, True); t.inst("esd", dict(model="diodevss_2kv"), xb, y); dnet("diodevdd_2kv", sup, pin); dnet("diodevss_2kv", sup, pin)
    t.r("M2", x+36.6, y+7.8, x+39.6, 160.); t.stack("M2", "TM2", x+36.2, 155.6, x+40., 160.); t.vias("M2", "M3", x+25.7, 128., x+29.2, 144.); t.r("M3", x+25.7, 128., x+29.2, 144.)
    t.stack("M1", "M3", x+42.4, y+35.8, x+46.6, y+38.2); t.r("M3", x+42.4, 128., x+46.6, y+38.2)
    t.r("M2", x+47., y+3.8, x+52.7, y+33.2); t.stack("M1", "M2", x+50.7, y+3.8, x+52.7, y+33.2, True); t.r("M1", x+27.1, y-1.5, x+36.4, y+1., True)
for a, b in ((PX0+52., -400.), (XR+45., PX1-52.)):                              # TopMetal2 ground strips between the two feeds (density, return path)
    k = int((b-a+6)//26); w = (b-a+6)/k-6
    for i in range(k):
        x0 = g5(a+i*(w+6)); t.r("TM2", x0, -55., g5(x0+w), 55.)
        for y in (-50., -25., 0., 25., 50.): t.stack("M1", "TM2", x0+5., y-1.5, x0+8., y+1.5, True)
    t.r("TM2", a, -2., b, 2.)
# bias reference: IREF pad -> 2x mirror diode with beta helper
def biasgen(x, rtr, xs, yo):
    q1 = (x-20, 122.); q2 = (x+12, 122.)
    for q in (q1, q2): t.inst("npn13G2", dict(Nx=2), *q); t.ring(q[0]-3.05, q[0]-2.55, q[1]-2.9, q[1]+3.2); t.ring(q[0]+4.4, q[0]+4.9, q[1]-2.9, q[1]-1.6); t.ring(q[0]+4.4, q[0]+4.9, q[1]-.6, q[1]+3.2)
    t.r("M1", q1[0]-.9, 123.02, q1[0]+2.7, 124.5); t.stack("M1", "M4", q1[0]-.9, 123.4, q1[0]+2.7, 124.5)                         # IREF node
    t.stack("M4", "TM2", q1[0]-1.0, 125.5, q1[0]+3.0, 160.); t.r("M4", q1[0]-.9, 123.4, q1[0]+2.7, 127.)
    t.r("M1", q2[0]-1.6, 120.74, q2[0]+.5, 120.98); t.stack("M1", "M4", q2[0]-2.0, 119.9, q2[0]-.95, 121.); t.r("M4", q1[0]+1, 126., q2[0]-.95, 127.5); t.r("M4", q2[0]-2.0, 119.9, q2[0]-.95, 127.5)
    _, wr, lr = rtr; t.res(q1[0]+.925-wr/2, 115.8, *rtr); t.r("M1", q1[0]-1.0, 115.8+lr+.07, q1[0]+2.85, 117.8); t.r("M2", q1[0]-.9, 115.8+lr+.1, q1[0]+2.7, 122.7); t.vias("M1", "M2", q1[0]-.9, 115.8+lr+.1, q1[0]+2.7, 117.8)
    t.r("M1", q1[0]-.9, 113.5, q1[0]+2.75, 115.7, True)
    t.r("M1", q1[0]+2.6, 120.74, q1[0]+10., 120.98); t.res(q1[0]+10., 122.0, *R["RBT"]); t.r("M1", q1[0]+9.5, 120.74, q1[0]+11.9, 121.93)     # vbtr, 100R
    t.stack("M1", "M3", q1[0]+10.1, 122.57, q1[0]+11.9, 124.4); t.r("M3", q1[0]+10.1, 112., q1[0]+11.9, 124.4)                        # VBT
    t.r("M2", q2[0]-.9, 121.3, q2[0]+2.7, 122.7); t.r("M2", q2[0]-.5, 112., q2[0]+2.3, 122.); t.stack("M2", "M3", q2[0]-.5, 112., q2[0]+2.3, 114.)
    t.r("M3", q1[0]+10.1, 112., q2[0]+10, 114.); t.r("M3", q1[0]+10.1, yo, q1[0]+13., 114.)
    t.res(q2[0]+8.5, 116., *R["RBH"]); t.stack("M1", "M3", q2[0]+8.6, 113.9, q2[0]+10.4, 115.93); t.r("M3", q2[0]+8.6, 112., q2[0]+10.4, 115.9)
    t.r("M1", q2[0]+8.6, 123.5, q2[0]+10.4, 126.5, True)
    t.r("M1", q2[0]-.9, 123.02, q2[0]+2.7, 124.5); t.stack("M1", "M3", q2[0]-.9, 123.4, q2[0]+2.7, 124.5)                         # helper collector = VCAS
    t.r("M3", q2[0]+.2, 123.4, q2[0]+2.7, 130.); t.r("M3", q2[0]+.2, 128., xs-50, 130.); t.stack("M3", "TM1", xs-52.5, 127., xs-49.5, 130.); t.r("TM1", xs-52.5, 127., xs-40, 130.)
    cw, ch = M["CV"]; t.mim(x-46, 127., 18., 18.); t.r("TM1", x-34, 138., q1[0]+3., 141.); t.r("M5", x-46.6, 126.4, x-27.4, 128.); t.stack("M1", "M5", x-47.9, 127., x-46.8, 145., True); t.r("M5", x-47.9, 127., x-46., 145.)


import json
def probes():
    o = []
    for n, l, x, y in PR:
        for s in (1, -1): o.append([n[1:] if n[0] == "*" else {"in1": "INP" if s > 0 else "INN", "in2": "z1p" if s > 0 else "z1n"}.get(n, n+("p" if s > 0 else "n")), l, x, s*y])
    for s, a in ((1, "p"), (-1, "n")):
        o += [["INP" if s > 0 else "INN", "TM2", PX0, s*100], ["OUT"+a.upper(), "TM2", PX1, s*100], ["OUT"+a.upper(), "TM2", XL+50, s*YO], ["d"+a, "TM2", XR-5, s*YI]]
        for x in XC: o += [["VCAS", "M3", x, s*50.5], ["OUT"+a.upper(), "M1", x, s*20.9]]
        for k in range(-3, KM+1):
            net = KIND.get(k, "GND"); net = {"IBST": "VBI", "IREF": "GND"}.get(net, net) if s < 0 else net; o.append([net, "TM2", xk(k), s*195])
    for i, x in enumerate(XC): o += [["VBT", "M4", x-49.5, 40], ["t%d" % i, "M2", x, 0], ["m%dp" % i, "M2", x, 12], ["m%dn" % i, "M2", x, -12]]
    return o
biasgen(xk(5), R["RTR"], xk(7), 62.); biasgen(xk(-3), R["RTRB"], xk(-2), 106.); pinesd(xk(5), "VCAS", "IREF"); pinesd(xk(-3), "VCC", "IBST")
# front-end axis: bias buses (VBT Metal3, VBH Metal4), summing-node tails are in the cells, VBI strip
xq = XC[0]-49.5; t.r("M4", -26.6, 3., xq+.7, 4.6); t.stack("M3", "M4", -26.6, -.8, -25., .8); t.r("M4", -26.6, -.8, -25., 4.6); t.r("M3", XS1+1., -.4, -25., .4)
xh_ = g5(min([XS1-1.6]+[xo-max(1.5, R['RL'+k][1]/2-.1)-1.4 for k, _, xo, _ in LL if xo < XS1+15])); t.r("M4", xh_-.4, -.4, TAP[1][2]+.4, .4); t.r("M4", xh_-.8, 0, xh_+.8, 109.); t.stack("M3", "M4", xh_-.8, 106., xh_+.8, 109.); t.r("M3", xk(-3)-9.9, 106., xh_+.8, 109.)
w = R["RIN"][1]/2-.1; t.stack("M1", "M2", xrt-w, -1.5, xrt+w, 1.5); xb_ = g5(xrt-38.); t.r("M2", xb_-14., -1.5, xrt+w, 1.5)      # VBI: virtual ground of the 50-ohm terminations, 0.9 pF to ground, pad
t.stack("M2", "TM1", xb_+11, -1.5, xb_+14, 1.5); t.mim(xb_-16, -12., 24., 24.); XB = xb_; t.r("TM1", xb_, -1.5, xb_+14, 1.5); t.r("M5", xb_-18.5, -12.6, xb_+8.6, 12.6); [t.stack("M1", "M5", xb_-18.5, a, xb_-17., a+9., True) for a in (-12., 3.)]
xj = xk(-3)+30.; t.r("M4", xj-1, -122., xj+1, 1.); t.r("M2", xj-1, -1.5, xb_, 1.5); t.stack("M2", "M4", xj-1.5, -1.5, xj+1.5, 1.5); t.stack("M4", "TM1", xj-2, -122., xj+2, -118.); t.r("TM1", xj-2, -126., xj+2, -118.)
t.r("TM1", xc_-2, -LYV-6, xc_+2, LYV+6)                                        # VCC top-bottom strap
for s in (1, -1):
    t.r("TM1", xc_-2, s*LYV, XS1+6, s*(LYV+6)); t.r("TM1", xk(-2)-10, s*(LYV+10), xk(-2)+10, s*118.)

# ---------------------------------------------------------------- ground system
X0, X1, Y0, Y1 = PX0-50., PX1+50., -248., 248.
for s in (1, -1): t.r("TM2", X0+2, s*239., X1-2, s*247.); [t.r("TM2", x-30, s*230., x+30, s*240.) for x, y in gz if y*s > 150]      # TopMetal2 ground rails along the long edges (density, return path)
flat = lambda lay: db.Region(t.c.begin_shapes_rec(li[lay])).merged()
if os.environ.get("NOMESH"): (ly.write(OUT+"/raw.gds"), json.dump(probes(), open(OUT+"/probes.json", "w")), sys.exit())
allg = db.Region(); [allg.insert(p) for p in t.gnd.each()]
for it in t.c.each_inst():
    if it.cell.name == "gaincell":
        T = it.trans; allg += u.gnd.transformed(T)
        for q in (db.Trans(), db.Trans(db.Trans.M0)): allg += h.gnd.transformed(T*q)
for q in (db.Trans(), db.Trans(db.Trans.M0)): allg += fe.gnd.transformed(q)
for c_, q in PL: allg += c_.gnd.transformed(q)
allg.merge(); um = lambda v: int(round(v*1000)); rb = lambda *a: db.Region(box(*a).to_itype(.001))
def mesh(ox, oy, per=10., hole=6.4):
    c = db.Region(); [c.insert(box(X0+ox+i*per, Y0+oy+j*per, X0+ox+i*per+hole, Y0+oy+j*per+hole).to_itype(.001)) for i in range(int((X1-X0)/per)+1) for j in range(int((Y1-Y0)/per)+1)]
    return rb(X0, Y0, X1, Y1)-c
keep_dev = db.Region(t.c.begin_shapes_rec(ly.layer(26, 0))) + db.Region(t.c.begin_shapes_rec(li["GatPoly"])) + db.Region(t.c.begin_shapes_rec(ly.layer(128, 0)))
m1sig = flat("M1")-allg
solid = db.Region()
for s in (1, -1): solid += rb(XL-15, s*18, XR+15, s*42) + rb(XL-15, s*73, XR+20, s*97) + rb(XR, s*87, PX1-45, s*113) + rb(XR+4, s*76, XR+22, s*108)
solid += rb(xlp, 17, XS1-2, 43)+rb(xlp, -43, XS1-2, -17)+rb(XS1-22, -14, XS1-2, 14)+rb(XS1-2, -43, -20, 43)+rb(PX0+45, 87, XT2+3, 113)+rb(PX0+45, -113, XT2+3, -87)
for s in (1, -1):
    for q in range(15): xs_ = g5(XT2+3+5*q); solid += rb(xs_-12, s*(100-5*q-12), xs_+12, s*(100-5*q+12))
for _, a, b, y in LL: solid += rb(a-11, 20, a+11, y+6)+rb(a-11, -y-6, a+11, -20)+rb(min(a, b)-11, y-10, a+11, y+10)+rb(min(a, b)-11, -y-10, a+11, 10-y)
p1 = (mesh(1.8, 1.8)+solid).merged()-m1sig.sized(um(.65))-keep_dev.sized(um(.3)); p1 = p1.sized(-um(.25)).sized(um(.25)); p1 = p1.merged()
m1p = (p1+allg).merged().sized(um(.1)).sized(-um(.1)).merged(); m1p = (m1p.sized(-um(.09)).sized(um(.09))+allg).merged()
nogo = m1sig.sized(um(.35))
for _ in range(2): m1p = (m1p+((m1p.space_check(um(.18)).polygons(0).extents()+m1p.notch_check(um(.18)).polygons(0).extents()).snapped(5, 5)-nogo)).merged()             # close ground-to-ground slots
for _ in range(2): m1p = (m1p-(m1p.width_check(um(.18)).polygons(0).extents().sized(um(.1)).snapped(5, 5)-allg)).merged()          # and drop corner-to-corner slivers
# drop floating plane islands: keep polygons above 200 um2 or touching ground shapes
m1p = db.Region([q for q in m1p.each() if q.area() > 200e6 or not db.Region(q).interacting(allg).is_empty()])
def brk(r):
    # tile large mesh polygons: keeps GDS polygons below the point limit (abutting tiles stay connected)
    o = db.Region(); o.merged_semantics = False
    for i in range(int((X1-X0)/60)+1):
        for j in range(int((Y1-Y0)/60)+1): o += r & rb(X0+60*i, Y0+60*j, X0+60*(i+1), Y0+60*(j+1))
    return o
t.c.shapes(li["M1"]).insert(brk(m1p.dup()))
lines = db.Region()
for s in (1, -1): lines += rb(-30, s*14, XR+20, s*46) + rb(XL-40, s*69, X1, s*101) + rb(XR, s*69, PX1-46, s*112)
lines += rb(PX0+46, -112, -24, 112); cells = db.Region(); [cells.insert(box(x-76, -48, x+74, 48).to_itype(.001)) for x in XC]
padk = db.Region(); [padk.insert(box(x-46, y-46, x+46, y+46).to_itype(.001)) for x, y in [(PX0, 100), (PX0, -100), (PX1, 100), (PX1, -100)]]
prev = m1p
for n_, (a, b) in enumerate((("M1", "M2"), ("M2", "M3"), ("M3", "M4"), ("M4", "M5"))):
    r = mesh(1.8+5*((n_+1) % 2), 1.8+5*((n_+1) % 2), 10., 6.0)-flat(b).sized(um(.8))-lines-cells-padk; r = r.sized(-um(.3)).sized(um(.3)).sized(um(.25)).sized(-um(.25)).merged()-flat(b).sized(um(.6))
    r = r.merged().sized(-um(.12)).sized(um(.12)); r = (r-r.width_check(um(.21)).polygons(0).extents().sized(um(.15)).snapped(5, 5)).merged(); tot = (r+flat(b)).merged(); r = (r-(tot.space_check(um(.21)).polygons(0)+tot.notch_check(um(.21)).polygons(0)).extents().sized(um(.25)).snapped(5, 5)).merged(); r = (r-r.width_check(um(.21)).polygons(0).extents().sized(um(.15)).snapped(5, 5)).merged(); r = db.Region([q for q in r.each() if q.area() > 150e6])
    v = db.Region(); ok = (prev & r).sized(-um(.35))
    for i in range(int((X1-X0)/10)):
        for j in range(int((Y1-Y0)/10)):
            for ox, oy in ((9., 4.), (4., 9.)):
                q = box(X0+i*10+ox, Y0+j*10+oy, X0+i*10+ox+.19, Y0+j*10+oy+.19).to_itype(.001); v.insert(q)
    v = v.merged() & ok; v = v.with_area(um(.19)**2, False)
    # only vias not near other vias of the layer
    v = v.outside(flat(VIA[(a, b)][0]).sized(um(.4)))
    t.c.shapes(li[VIA[(a, b)][0]]).insert(v); t.c.shapes(li[b]).insert(brk(r.dup())); prev = r
# TopMetal1 ground mesh outside the RF area (density + supply decoupling), tied to the Metal5 mesh
area = rb(X0, 104, X1, Y1)+rb(X0, Y0, X1, -104)+rb(X0, -46, PX0+46, 46)+rb(XR+25, -46, X1, 46)
r = (mesh(1.8, 1.8, 10., 4.4) & area)-flat("TM1").sized(um(1.8))-lines-padk; r = r.sized(-um(.85)).sized(um(1.75)).sized(-um(.9)).merged()-flat("TM1").sized(um(1.7)); r = r.sized(-um(.85)).sized(um(.85))
for _ in range(8):                                                          # trim residual corner-to-corner notches / necks
    tot = (r+flat("TM1")).merged(); bad = tot.space_check(um(1.66)).polygons(um(.05))+tot.notch_check(um(1.66)).polygons(um(.05))+tot.width_check(um(1.66)).polygons(um(.05))
    bad = bad & r.sized(um(.1))
    if bad.is_empty(): break
    r = (r-bad.extents().sized(um(.6)).snapped(100, 100)).sized(-um(.85)).sized(um(.85)).merged()
print("TM1 mesh residual", bad.count(), "non-manhattan", r.non_rectilinear().count())
r = db.Region([q for q in r.each() if q.area() > 100e6]); v = db.Region(); ok = (prev & r).sized(-um(.45))
for i in range(int((X1-X0)/10)):
    for j in range(int((Y1-Y0)/10)): v.insert(box(X0+i*10+8.8, Y0+j*10+8.8, X0+i*10+9.22, Y0+j*10+9.22).to_itype(.001))
v = v.inside(ok); v = v.outside(flat("TV1").sized(um(.5))); r = r.interacting(v); t.c.shapes(li["TV1"]).insert(v); t.c.shapes(li["TM1"]).insert(brk(r))
for net, lay, xx, yy in [("INP", "TM2", PX0, 100), ("INN", "TM2", PX0, -100), ("OUTP", "TM2", PX1, 100), ("OUTN", "TM2", PX1, -100), ("GND", "TM2", PX0, 0)]: label(net, lay, xx, yy)
for k, net in KIND.items(): label(net, "TM2", xk(k), 195)
label("VBI", "TM2", xk(-3), -195)
for k in (-2, -1, 0, 3, KM): label(KIND[k], "TM2", xk(k), -195)
SW, SH = X1-X0+60, Y1-Y0+60
sr = t.inst("sealring", dict(l=f"{SW}u", w=f"{SH}u", addLabel="nil", addSlit="nil", edgeBox="25u"), 0, 0); bb = sr.dbbox()
i = [q for q in t.c.each_inst() if q.cell.cell_index() == sr.cell_index()][0]; i.dtrans = db.DTrans(g5((X0+X1)/2-bb.center().x), g5((Y0+Y1)/2-bb.center().y))
o = db.SaveLayoutOptions(); o.write_context_info = False
ly.write(OUT+"/npo_driver.gds", o); print("bbox", t.c.dbbox(), "area mm2 %.2f" % (t.c.dbbox().area()/1e6))


# ---------------------------------------------------------------- reference netlist (written from the schematic, not extracted)
n = ["* LVS reference: near-packaged-optics driver", ".SUBCKT npo_driver INP INN OUTP OUTN VTT VCAS VT1 VCC VBI IREF IBST GND"]
def q(i, c, b, e, m, nx, le=None): n.append(f"Q{i} {c} {b} {e} GND {m} "+("le=900.0n we=70.00n" if m == "npn13G2" else f"le={le}u we=120.00n")+f" Nx={int(nx)} m=1")
def r(i, a, b, k): n.append(f"R{i} {a} {b} GND {R[k][0]} w={R[k][1]}u l={R[k][2]}u m=1")
def c(i, a, b, k): n.append(f"C{i} {a} {b} cap_cmim w={k[0]}u l={k[1]}u m=1")
def snk(i, d, nx, rt, bus): q("S"+i, d, "sb"+i, "se"+i, "npn13G2", nx); r("ST"+i, "se"+i, "GND", rt); r("SB"+i, "sb"+i, bus, "RBT")
for a, z0 in (("p", "INP"), ("n", "INN")):
    z = z0
    for j, k in enumerate("12"):
        s = k+a; q("L"+s, "x"+s, z, "el"+s, "npn13G2", V[f"n{k}L"]); r("L"+s, "el"+s, "tl"+k, f"R{k}L"); q("H"+s, "x"+s, z, "eh"+s, "npn13G2", V[f"n{k}H"]); r("H"+s, "eh"+s, "ch"+s, f"R{k}H"); c("H"+s, "ch"+s, "tl"+k, M[f"C{k}H"])
        snk("L"+s, "tl"+k, nf(V[f"I{k}L"]/2), f"RTL{k}", "VBT"); snk("H"+s, "eh"+s, nf(V[f"I{k}H"]/2), f"RTH{k}", "VBH"); snk("E"+s, "z"+s, nf(V[f"IE{k}"]), f"RTE{k}", "VBT")
        q("C"+s, "y"+s, "vb"+s, "x"+s, "npn13G2", V[f"n{k}c"]); c("B"+s, "vb"+s, "GND", CB[j]); r("CB"+s, "vb"+s, "VCAS", "RCC"); r("LD"+s, "y"+s, "VCC", f"RL{k}"); r("BF"+s, "y"+s, "bf"+s, "Rbd"); q("E"+s, "VCC", "bf"+s, "z"+s, "npn13G2", V[f"nE{k}"]); z = "z"+s
    q("P"+a, "d"+a, z, "ep"+a, "npn13G2", V["n3"]); r("P"+a, "ep"+a, "tp", "R3"); c("P"+a, "ep"+a, "tp", M["C3"]); snk("P"+a, "tp", nf(V["I3"]/2), "RTP", "VBT"); r("LP"+a, "d"+a, "VT1", "RL3"); r("IN"+a, z0, "VBI", "RIN")
    for i, (net, w, l) in enumerate(EXTRA): c(f"X{a}{i}", net, "GND", (w, l))
    o_ = "OUT"+a.upper(); r("term_o"+a, o_, "VTT", "RB"); r("term_i"+a, "d"+a, "VT1", "RI")
for i in range(1, N+1):
    for a, o_ in (("p", "OUTP"), ("n", "OUTN")):
        q(f"1{a}{i}", f"m{a}{i}", "d"+a, f"e{a}{i}", "npn13G2", 5); q(f"2{a}{i}", o_, f"vb{a}{i}", f"m{a}{i}", "npn13G2v", 4, "5.0")
        r(f"E{a}{i}", f"e{a}{i}", f"t{i}", "RE"); r(f"CC{a}{i}", f"vb{a}{i}", "VCAS", "RCC"); c(f"B{a}{i}", f"vb{a}{i}", "GND", M["CB"]); r(f"DE{a}{i}", f"e{a}{i}", f"cd{a}{i}", "RCD"); c(f"DE{a}{i}", f"cd{a}{i}", f"t{i}", M["CDE"])
    q(f"T{i}", f"t{i}", f"vbt{i}", f"et{i}", "npn13G2", 10); r(f"T{i}", f"et{i}", "GND", "RT"); r(f"BT{i}", f"vbt{i}", "VBT", "RBT"); c(f"T{i}", f"vbt{i}", "GND", M["CT"]); r(f"SN{i}", f"t{i}", f"sn{i}", "RSN"); c(f"SN{i}", f"sn{i}", "GND", M["CSN"])
for i, sup, bus, k in (("IREF", "VCAS", "VBT", "RTR"), ("IBST", "VCC", "VBH", "RTRB")): q("R"+i, i, "br"+i, "er"+i, "npn13G2", 2); q("B"+i, sup, i, bus, "npn13G2", 2); r("R"+i, "er"+i, "GND", k); r("B"+i, "br"+i, bus, "RBT"); r("H"+i, bus, "GND", "RBH"); c(i, i, "GND", M["CV"])
c("VBI", "VBI", "GND", (24., 24.))
n += ESD
n.append(".ENDS"); open(OUT+"/npo_driver.cdl", "w").write("\n".join(n)+"\n"); print("devices", len(n)-3)
DRAWN.update({"CB1": CB[0], "CB2": CB[1], "XS1": XS1, "xend": -24., "Lin": -xcp, "LL": LL}); json.dump(DRAWN, open(OUT+"/drawn.json", "w")); json.dump(probes(), open(OUT+"/probes.json", "w"))
