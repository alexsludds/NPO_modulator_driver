"""Cut the front end (both CTLE stages, pre-driver, upper and lower halves) with its ground plane, label nets from the probe list, for Magic wiring extraction."""
import os, json, klayout.db as db
H = os.path.dirname(os.path.abspath(__file__))+"/out"; D = json.load(open(H+"/drawn.json")); P = json.load(open(H+"/probes.json")); ly = db.Layout(); ly.read(H+"/npo_driver.gds"); t = ly.top_cell()
bx = db.DBox(D["XS1"]-18, -48, D["xend"], 92); xc = bx.center().x; t.flatten(True); n = db.Layout(); n.dbu = .001; c = n.create_cell("pexcell"); ib = bx.to_itype(.001)
for l in ly.layer_indexes():
    i = ly.get_info(l)
    if i.datatype == 0 and i.layer in (1, 5, 6, 8, 10, 30, 50, 67, 126, 134, 19, 29, 49, 66, 125, 133): c.shapes(n.layer(i.layer, 0)).insert(db.Region(t.begin_shapes_rec_touching(l, bx)) & db.Region(ib))
num = dict(M1=8, M2=10, M3=30, M4=50, M5=67, TM1=126, TM2=134); seen = set()
for net, lay, x, y in P:
    if net in seen or not bx.contains(db.DPoint(x, y)): continue
    seen.add(net); c.shapes(n.layer(num[lay], 2)).insert(db.DBox(x-.1, y-.1, x+.1, y+.1)); c.shapes(n.layer(num[lay], 25)).insert(db.DText(net.lower(), x, y))
c.transform(db.DTrans(-xc, 0)); o = db.SaveLayoutOptions(); o.write_context_info = False; n.write(H+"/pex/pexcell.gds", o); print(c.dbbox(), sorted(seen))
