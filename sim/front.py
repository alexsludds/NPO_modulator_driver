"""Front end of the near-packaged-optics driver: 2-stage split-path CTLE + emitter followers + pre-driver, then the distributed output stage.
Every CTLE stage sums two differential pairs in one cascoded, inductively peaked load:
  LF path  - emitter-degenerated pair (RL1/2): sets dc gain and input linear range
  HF path  - capacitively coupled pair (CH, two tails): gain only at high frequency; its tail current IH is the boost control"""
import re, os, json, numpy as np
from outstage import core as ocore, P as OP, mzm, MZ
from ng import run, lib, MODELS
F = dict(VCC=2.7, VT1=1.85, VCAS=2.35, VBI=1.62, Rz=0, RT=50., Lin_pk=25e-12, Cpadf=30e-15, Lbump=40e-12,
  # stage k: tail currents, emitter counts, networks (see core)
  I1L=6e-3, n1L=3, R1L=70., I1H=8e-3, n1H=4, C1H=60e-15, R1H=5., n1c=6, RL1=45., LL1=50e-12, IE1=4e-3, nE1=4,
  I2L=6e-3, n2L=3, R2L=60., I2H=8e-3, n2H=4, C2H=60e-15, R2H=5., n2c=6, RL2=45., LL2=50e-12, IE2=8e-3, nE2=7,
  I3=26e-3, n3=10, R3=14., C3=60e-15, RL3=50., LL3=20e-12, Rbd=8., boost=1.0, vt=.15,
  # wiring capacitance from the Magic extraction of the layout (layout/pexsum.py): inter-stage net ends / collector load / emitters / follower base / tail
  Cw=7.5e-15, Cwy=15e-15, Cwe=8.5e-15, Cwbf=5e-15, Cwt_f=50e-15, Lw=13e-12, Lw1=None, Lw2=None, Linb=0., QL=14., Ccbf=500e-15, esd=0, Lesd=5e-12, Cesd=21e-15, fin=None, fout=None, Nin=(30e-15, 0., 0., 0.), Nout=(0., 0., 0., 30e-15))      # fin / fout: three (w, l[, L, C]) segments pad - tap - tap - termination and line end - tap - tap - pad; Nin / Nout: extra C at their four nodes (em/lcm.py)
def ind(name, a, b, L, p):
    """peaking inductor: finite Q at 53 GHz + shunt C"""
    if L < 1e-15: return f"R{name} {a} {b} 1m"
    r = 2*np.pi*53e9*L/p['QL']; return f"L{name} {a} {name}m {L}\nR{name} {name}m {b} {r:.4g}\nC{name} {a} 0 {L*1e-4:.4g}"
def sink(name, node, I, p, vb="vbt"):
    """mirror output; device at 1.2 mA/emitter, vt degeneration"""
    m = int(np.ceil(I/1.45e-2-1e-9)); n = min(10, max(1, int(np.ceil(I/m/1.25e-3-1e-9)))); q = "\n".join(f"XT{name}{i} {node} vb{name} et{name} 0 npn13G2 Nx={n}" for i in range(m))      # Nx <= 10 per device (model range)
    return f"RBT{name} {vb} vb{name} {100*p['k_r']}\n{q}\nRT{name} et{name} 0 {p['vt']/I*p['k_r']:.5g}"
T1 = {float(k): v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "em", "tm2_single.json"))).items()}
def feed(name, a, b, w, l, Lt=None, Ct=None):
    """single TopMetal2 feed line (width w, length l in um) between pad, ESD taps and termination: LC ladder, series R at 40 GHz; total L and C from the full-wave extraction if given"""
    if l < 1: return f"R{name} {a} {b} 1m"
    k = sorted(T1); c, i, _, r = [np.interp(w, k, [T1[q][j] for q in k]) for j in range(4)]; n = max(1, int(np.ceil(l/40))); d = l*1e-6/n; i, c = (Lt/n/d, Ct/n/d) if Lt else (i, c); nd = lambda j: a if j == 0 else b if j == n else f"{name}_{j}"
    return "\n".join([f"L{name}{j} {nd(j)} {name}x{j} {i*d:.5g}\nR{name}{j} {name}x{j} {nd(j+1)} {r*1.15*d:.4g}" for j in range(n)]+[f"C{name}{j} {nd(j)} 0 {c*d*(.5 if j in (0, n) else 1):.5g}" for j in range(n+1)])
def ctle(k, ip, in_, yp, yn, zp, zn, p):
    """ip,in_ -> collectors yp,yn (non-inverting naming: yp rises with ip) -> follower outputs zp,zn"""
    o = []; kr, kc = p['k_r'], p['k_c']; g = lambda s: p[s.replace('#', str(k))]
    for a, b, nin, y in (("p", "n", ip, "n"), ("n", "p", in_, "p")):
        s = f"{k}{a}"
        o += [f"XL{s} x{k}{y} {nin} eL{s} 0 npn13G2 Nx={g('n#L')}", f"RL{s} eL{s} tL{k} {g('R#L')*kr}",
              f"XH{s} x{k}{y} {nin} eH{s} 0 npn13G2 Nx={g('n#H')}", f"RH{s} eH{s} cH{s} {g('R#H')*kr}",
              sink(f"H{s}", f"eH{s}", g('I#H')/2, p, "vbh"),
              f"CweL{s} eL{s} 0 {p['Cwe']}", f"CweH{s} eH{s} 0 {p['Cwe']}", f"Cwx{s} x{k}{a} 0 {p['Cwe']}", f"Cwi{s} {nin} 0 {p['Cw']}"]
    o += [f"CH{k}p cH{k}p tL{k} {2*g('C#H')*kc}", f"CH{k}n cH{k}n tL{k} {2*g('C#H')*kc}", f"CHg{k}a cH{k}p 0 3f", f"CHg{k}b cH{k}n 0 3f", *[sink(f"L{k}{a}", f"tL{k}", g('I#L')/2, p) for a in "pn"]]
    o.append(f"CwtF{k} tL{k} 0 {p['Cwt_f']}")
    for a, y, z in (("p", yp, zp), ("n", yn, zn)):
        s = f"{k}{a}"
        o += [f"XC{s} {y} vcb{s} x{k}{a} 0 npn13G2 Nx={g('n#c')}", f"Lcb{s} vcb{s} vcbx{s} 5p\nCcb{s} vcbx{s} 0 {p['Ccbf']*kc}\nRcbf{s} vcbx{s} vcas {20*kr}",
              ind(f"ld{s}", y, f"ld{s}", g('LL#'), p), f"RLoad{s} ld{s} vcc {g('RL#')*kr}", f"Cwy{s} {y} 0 {p['Cwy']}",
              f"Rbf{s} {y} bf{s} {p['Rbd']*kr}\nCwbf{s} bf{s} 0 {p['Cwbf']}", f"XE{s} vcc bf{s} {z}e 0 npn13G2 Nx={g('nE#')}", sink(f"E{s}", f"{z}e", g('IE#'), p), f"Lwz{s} {z}e {z} {p.get(f'Lw{k}') or p['Lw']}", f"Cwz{s} {z}e 0 {p['Cw']+3e-15}"]
    return "\n".join(o)
def core(front_only=False, mzm_on=False, **k):
    p = {**OP, **F, "Lin": 75.0, "Cpad": 3e-15, "VBB": 0, **k}; p['VBB'] = p['VT1']; kr, kc = p['k_r'], p['k_c']; o = []
    if not front_only:                               # output stage; its two input pads become the internal nodes dp, dn
        pp = {q: v for q, v in p.items() if q in OP or q in ('two', 'twi')}; net, _ = ocore(**pp); net = net.replace("\nCpop oppad 0 "+str(p['Cpad']), "\nCpop oppad 0 30f").replace("\nCpon onpad 0 "+str(p['Cpad']), "\nCpon onpad 0 30f"); o.append(net)
    else: o += [lib(p['corner']), f".temp {p['T']}", f"Vbb vbb 0 {p['VT1']}", f"Vcas vcas 0 {p['VCAS']}", "RXp ippad vbb 50\nRXn inpad vbb 50"]
    o += [f"Vcc vcc 0 {p['VCC']}", f"Vbi vbi 0 {p['VBI']}"]
    for a in "pn":                                   # bump, pad, termination with series L
        o += [f"Lbu{a} rf{a} pd{a} {p['Lbump']}", f"Cpd{a} pd{a} 0 {p['Nin'][0] if p['fin'] else p['Cpadf']}", *([f"Lpi{a} pd{a} i1{a} {p['Lin_pk']}"] if not p['fin'] else [feed(f"fi{q}{a}", x, y, *g) for q, x, y, g in zip("abc", (f"pd{a}", f"ea{a}", f"eb{a}"), (f"ea{a}", f"eb{a}", f"i0{a}"), p['fin'])]+[f"Lpi{a} i0{a} i1{a} {p['Linb']+1e-15}"]+[f"Cni{q}{a} {x}{a} 0 {v+1e-20}" for q, x, v in zip("123", ("ea", "eb", "i0"), p['Nin'][1:])]), f"Rti{a} {'i0' if p['fin'] else 'i1'}{a} vbi {p['RT']*kr}"]
    o += [ctle(1, "i1p", "i1n", "y1p", "y1n", "z1p", "z1n", p), ctle(2, "z1p", "z1n", "y2p", "y2n", "z2p", "z2n", p)]
    for a, y, nin in (("p", "inpad", "z2p"), ("n", "ippad", "z2n")):
        o += [f"XP{a} pc{a} {nin} eP{a} 0 npn13G2 Nx={p['n3']}", f"Lpc{a} pc{a} {y} {p['LL3']}", f"RP{a} eP{a} tP {p['R3']*kr}", f"Rld3{a} {y} vbb {p['RL3']*kr}", f"CwP{a} eP{a} 0 {2*p['Cwe']}", f"CwPc{a} pc{a} 0 {p['Cwy']}", f"CwPi{a} {nin} 0 {p['Cw']}"]
    o += [f"CwtFP tP 0 {1.5*p['Cwt_f']}", f"CPp ePp tP {2*p['C3']*kc}", f"CPn ePn tP {2*p['C3']*kc}", *[sink(f"PD{a}", "tP", p['I3']/2, p) for a in "pn"]]
    # bias: fixed sinks hang on the output-stage mirror bus vbt (beta helper from VCAS); the HF pairs have their own 1 mA reference = boost control pin
    for vb, sup, sc in ((("vbt", "vcas", 1),) if front_only else ())+(("vbh", "vcc", p['boost']),):
        o += [f"Ir{vb} {sup} r{vb} {2e-3*sc}", f"RBR{vb} {vb} vbr{vb} {100*kr}", f"XR{vb} r{vb} vbr{vb} er{vb} 0 npn13G2 Nx=2", f"RR{vb} er{vb} 0 {p['vt']/2e-3*kr}", f"XB{vb} {sup} r{vb} {vb} 0 npn13G2 Nx=2\nRB{vb} {vb} 0 {1000*kr}\nCB{vb} {vb} 0 2p\nCr{vb} r{vb} 0 2p"]
    if p['fout'] and not front_only:                 # output launch: line end -> ESD tap -> ESD tap -> pad
        o = [re.sub(r"\b(o[pn])pad\b", r"\1x", o[0]).replace("Cpop opx 0 30f", f"Cpop oppad 0 {p['Nout'][3]}").replace("Cpon onx 0 30f", f"Cpon onpad 0 {p['Nout'][3]}")]+o[1:]+[f"Cno{q}{a} {x} 0 {v+1e-20}" for a in "pn" for q, x, v in zip("012", (f"o{a}x", f"oa{a}", f"ob{a}"), p['Nout'])]
        o += [feed(f"fo{q}{a}", x, y, *g) for a in "pn" for q, x, y, g in zip("abc", (f"o{a}x", f"oa{a}", f"ob{a}"), (f"oa{a}", f"ob{a}", f"o{a}pad"), p['fout'])]
    if p['esd']:                                     # one 2 kV diode pair per RF pad (PDK models), upper and lower diode spread along the feed line, with strap L and C. The supply clamps are off and sit on the rails (sim/esd.py)
        o.append(f".include {MODELS}/sg13g2_esd.lib")
        for n, x, y, v in [("i"+a, *((f"ea{a}", f"eb{a}") if p['fin'] else (f"pd{a}",)*2), "vcc") for a in "pn"]+([] if front_only else [("o"+a, *((f"oa{a}", f"ob{a}") if p['fout'] else (f"o{a}pad",)*2), "vtt") for a in "pn"]):
            for d, z, m in (("U", x, "diodevdd_2kv"), ("D", y, "diodevss_2kv")): o += [f"Lesd{d}{n} {z} x{d}{n} {p['Lesd']}", f"XE{d}{n} {v} x{d}{n} 0 {m}", f"Cesd{d}{n} x{d}{n} 0 {p['Cesd']}"]
    net = "\n".join(o)
    if p.get('rails'):                               # non-ideal supplies: bump/package L in series, on-chip decoupling with ESR
        for r, l, c in (("vcc", 60e-12, 150e-12), ("vbb", 60e-12, 100e-12), ("vtt", 40e-12, 200e-12), ("vcas", 60e-12, 100e-12)):
            net = re.sub(rf"^(V\S+) {r} 0 (\S+)$", rf"\1 {r}_s 0 \2\nLs{r} {r}_s {r} {l}\nRd{r} {r} {r}_d 0.3\nCd{r} {r}_d 0 {c}", net, flags=re.M)
    return net, p
def load(p): return f"RLp oppad vtt {p['RL']}\nRLn onpad vtt {p['RL']}"
SRC = "Vsp sp 0 dc {v} ac 0.5\nVsn sn 0 dc {v} ac {n}\nRsp sp rfp 50\nRsn sn rfn 50\n"
def ac(fmax=160e9, n=160, mode="d", front_only=False, nodes=None, extra="", **k):
    """returns f, S11, S21(pad to 50-ohm output) or voltage gain to internal nodes"""
    net, p = core(front_only=front_only, **k); out = nodes or ([("ippad", "inpad")] if front_only else [("oppad", "onpad")])
    e = lambda a, b: [f"vr({a})-vr({b})", f"vi({a})-vi({b})"] if mode == "d" else [f"(vr({a})+vr({b}))/2", f"(vi({a})+vi({b}))/2"]
    v = e("rfp", "rfn")+sum((e(*x) for x in out), [])
    d = run(net+"\n"+SRC.format(v=p['VBI'], n=-0.5 if mode == "d" else 0.5)+("" if front_only else load(p))+extra, f"ac lin {n} {fmax/n} {fmax}", v)
    c = [d[:, i]+1j*d[:, i+1] for i in range(1, d.shape[1], 2)]; m = 1 if mode == "d" else 2
    return (d[:, 0], 2*m*c[0]-1, *[2*m*x for x in c[1:]])
def op(front_only=True, **k):
    net, p = core(front_only=front_only, **k); v = "i1p tL1 eH1p x1p vcb1p y1p z1p tL2 eH2p x2p y2p z2p ePp tP pcp vbt vbh".split()
    d = run(net+"\n"+SRC.format(v=p['VBI'], n=-.5)+("" if front_only else load(p)), "op", [f"v({x})" for x in v]+["i(vcc)", "i(vbb)"]); d = np.atleast_2d(d)[0]
    return dict(zip(v+["icc", "ibb"], d[-len(v)-2:].round(4)))
if __name__ == "__main__":
    import time; from link import *
    print(op()); db = lambda x: 20*np.log10(abs(x))
    t = time.time(); f, s, g = ac(front_only=True); print(time.time()-t); print([(int(a/1e9), round(b, 1), round(c, 1)) for a, b, c in zip(f, db(g), db(s))][::8])
    t = time.time(); f, s, g = ac(); print(time.time()-t); print([(int(a/1e9), round(b, 1), round(c, 1), round(e, 1)) for a, b, c, e in zip(f, db(g), db(s), db(g*trace(f)))][::8]); print(isi(pulse(f, g*trace(f))))
