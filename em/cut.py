"""Export RF conductors of the drawn layout as rectangles / trapezoids for openEMS. usage: cut.py name x0 y0 x1 y1 net,net,...   (layout/out/raw.gds, upper half) -> em/geo_<name>.json
RF nets keep their own Metal5 / TopMetal1 / TopMetal2 shapes. Every other shape on these layers is ac ground: shields and grounded plates through their vias, supply plates through the MIM they form with grounded Metal5.
Metal1 is one solid ground plane (it is solid under the lines and a fine mesh elsewhere)."""
import sys, os, json, klayout.db as db
H = os.path.dirname(os.path.abspath(__file__)); name = sys.argv[1]; b = [float(v) for v in sys.argv[2:6]]; nets = sys.argv[6].split(",")
ly = db.Layout(); ly.read(H+"/../layout/out/raw.gds"); t = ly.top_cell(); t.flatten(True)
l = db.LayoutToNetlist(db.RecursiveShapeIterator(ly, t, [])); N = dict(M1=8, M2=10, M3=30, M4=50, M5=67, TM1=126, TM2=134); V = [("M1", 19, "M2"), ("M2", 29, "M3"), ("M3", 49, "M4"), ("M4", 66, "M5"), ("M5", 125, "TM1"), ("TM1", 133, "TM2")]
mk = lambda n: l.make_layer(ly.layer(n, 0), "l%d" % n); R = {k: mk(v) for k, v in N.items()}; mim = mk(36); vm = mk(129); VL = {}
for a, v, c in V:
    x = VL[v] = mk(v); y = x-mim if v == 125 else x
    if v == 125: l.register(y, "tv1x"); VL[v] = y
    l.connect(y); l.connect(R[a], y); l.connect(y, R[c])
for k in R.values(): l.connect(k)
l.connect(vm); l.connect(vm, R["TM1"]); l.extract_netlist()
bx = db.Region(db.DBox(*b).to_itype(.001)); pr = json.load(open(H+"/../layout/out/probes.json")); out = dict(box=b, sig={}, gnd=[])
Z = dict(M1=(1.04, 1.46), M5=(5.09, 5.58), TM1=(6.43, 8.43), TM2=(11.23, 14.23)); tot = {k: db.Region() for k in ("M5", "TM1", "TM2")}
def tr(r, z0, z1): return [[z0, z1, [[p.x/1000, p.y/1000] for p in q.each_point_hull()]] for q in (r & bx).merged().decompose_trapezoids_to_region().each()]
for n in nets:
    _, lay, x, y = next(q for q in pr if q[0] == n and q[3] > 0 and q[1] in ("TM2", "TM1", "M5")); net = l.probe_net(R[lay], db.DPoint(x, y)); o = []
    for k in tot: s = l.shapes_of_net(net, R[k], True).merged(); tot[k] += s; o += tr(s, *Z[k])
    for v, lo, hi in ((125, "M5", "TM1"), (133, "TM1", "TM2")): o += tr(l.shapes_of_net(net, VL[v], True).sized(1200).merged().sized(-1200), Z[lo][1], Z[hi][0])
    out["sig"][n] = o
flat = lambda n: db.Region(t.begin_shapes_rec(ly.layer(n, 0))).merged(); allv = {v: db.Region() for v in (66, 125, 133)}
sig = tot["M5"]+tot["TM1"]+tot["TM2"]; sig.merge()
for k in tot: out["gnd"] += tr((flat(N[k])-tot[k]).sized(-250).sized(250), *Z[k])
mm = flat(36); g5 = flat(67)-tot["M5"]
stack = (flat(66).sized(700).merged().sized(-700).merged()-sig.sized(300)) & (flat(19).sized(700).merged()); out["gnd"] += tr(stack & g5, Z["M1"][1], Z["M5"][0]); out["gnd"] += tr(mm & (flat(126)-tot["TM1"]), Z["M5"][1], Z["TM1"][0])
for v, lo, hi in ((125, "M5", "TM1"), (133, "TM1", "TM2")): out["gnd"] += tr(flat(v).sized(1200).merged().sized(-1200)-sig.sized(300), Z[lo][1], Z[hi][0])
out["gnd"] = [q for q in out["gnd"] if max(p[0] for p in q[2])-min(p[0] for p in q[2]) > .4 and max(p[1] for p in q[2])-min(p[1] for p in q[2]) > .4]
json.dump(out, open(H+f"/geo_{name}.json", "w")); print(name, {k: len(v) for k, v in out["sig"].items()}, "gnd", len(out["gnd"]))
for n, o in out["sig"].items(): print(n, [(z0, [round(min(p[i] for p in q), 1) for i in (0, 1)]+[round(max(p[i] for p in q), 1) for i in (0, 1)]) for z0, z1, q in o])
