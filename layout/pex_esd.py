"""Cut the input ESD diodes (Metal2 strap and wings, without the feed line) with the ground plane around them for Magic: wiring capacitance that adds to the PDK diode model."""
import os, klayout.db as db
H = os.path.dirname(os.path.abspath(__file__))+"/out"; ly = db.Layout(); ly.read(H+"/npo_driver.gds"); t = ly.top_cell(); t.flatten(True); n = db.Layout(); n.dbu = .001; c = n.create_cell("pexcell"); bx = db.DBox(-580, 102, -330, 124); ib = bx.to_itype(.001)
for l in ly.layer_indexes():
    i = ly.get_info(l)
    if i.datatype == 0 and i.layer in (8, 10, 30, 50, 67, 126, 19, 29, 49, 66, 125): c.shapes(n.layer(i.layer, 0)).insert(db.Region(t.begin_shapes_rec_touching(l, bx)) & db.Region(ib))
for net, lay, x, y in (("p1", 10, -551., 103.5), ("p2", 10, -351., 103.5), ("vcc", 126, -455., 123.), ("gnd", 8, -480., 104.)):
    c.shapes(n.layer(lay, 2)).insert(db.DBox(x-.1, y-.1, x+.1, y+.1)); c.shapes(n.layer(lay, 25)).insert(db.DText(net, x, y))
o = db.SaveLayoutOptions(); o.write_context_info = False; os.makedirs(H+"/pex/esd", exist_ok=True); n.write(H+"/pex/esd/pexcell.gds", o)
