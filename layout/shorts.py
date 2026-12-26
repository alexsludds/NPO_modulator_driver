"""Fast connectivity check on the layout without ground mesh (gen.py with NOMESH=1): lists, per metal net, the probe labels it touches."""
import klayout.db as db, os, sys, collections, json
H = os.path.dirname(os.path.abspath(__file__))+"/out/"; ly = db.Layout(); ly.read(H+(sys.argv[1] if len(sys.argv) > 1 else "raw.gds")); t = ly.top_cell(); t.flatten(True)
l = db.LayoutToNetlist(db.RecursiveShapeIterator(ly, t, [])); N = dict(M1=8, M2=10, M3=30, M4=50, M5=67, TM1=126, TM2=134); V = [("M1", 19, "M2"), ("M2", 29, "M3"), ("M3", 49, "M4"), ("M4", 66, "M5"), ("M5", 125, "TM1"), ("TM1", 133, "TM2")]
mk = lambda n: l.make_layer(ly.layer(n, 0), "l%d" % n); R = {k: mk(v) for k, v in N.items()}; mim = mk(36); vm = mk(129)
for a, v, b in V:
    x = mk(v); x = x-mim if v == 125 else x
    if v == 125: l.register(x, "tv1x")
    l.connect(x); l.connect(R[a], x); l.connect(x, R[b])
for k in R.values(): l.connect(k)
l.connect(vm); l.connect(vm, R["TM1"]); l.extract_netlist()
P = json.load(open(H+"probes.json")); g = collections.defaultdict(list)
for net, lay, x, y in P:
    n = l.probe_net(R[lay], db.DPoint(x, y)); g[(n.circuit().name, n.expanded_name()) if n else ("-", net)].append(net)
bad = 0
for k, v in g.items():
    if len(set(v)) > 1: bad += 1; print("SHORT", k, sorted(set(v)))
c = collections.Counter(n for v in g.values() for n in set(v)); op = [n for n, q in c.items() if q > 1]; print("shorts", bad, "opens", op)
