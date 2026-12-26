"""One-minute pre-check (tiled) of the rules that parameter changes tend to break; the full DRC is verify.sh. usage: quick.py file.gds"""
import klayout.db as db, sys, os
H = os.path.dirname(os.path.abspath(__file__))+"/out/"; ly = db.Layout(); ly.read(H+sys.argv[1]); t = ly.top_cell(); bad = 0; O = {}; AR = db.Region(t.bbox()).area()
tp = db.TilingProcessor(); tp.tile_size(100, 100); tp.tile_border(4, 4); tp.threads = 4; tp.dbu = .001
for n, l, w, s in (("M1", 8, .16, .18), ("M2", 10, .2, .21), ("M3", 30, .2, .21), ("M4", 50, .2, .21), ("M5", 67, .2, .21), ("TM1", 126, 1.64, 1.64), ("TM2", 134, 2., 2.)):
    tp.input(n, t.begin_shapes_rec(ly.layer(l, 0)))
    for k, e in (("w", f"{n}.merged.width_check({int(w*1000)}).polygons(1) & _tile"), ("s", f"({n}.merged.space_check({int(s*1000)}).polygons(1)+{n}.merged.notch_check({int(s*1000)}).polygons(1)) & _tile"), ("a", f"({n}.merged & _tile).area")): O[n, k] = db.Region() if k != "a" else None; k != "a" and (tp.output(n+k, O[n, k]), tp.queue(f"_output({n+k}, {e}, false)"))
tp.execute("quick")
for (n, k), r in O.items():
    if k != "a" and not r.is_empty(): r.merge(); bad += r.count(); print(n, dict(w="width", s="space")[k], r.count(), [str(x.bbox().to_dtype(.001)) for i, x in zip(range(4), r.each())])
for n, l in (("M1", 8), ("M2", 10), ("M3", 30), ("M4", 50), ("M5", 67), ("TM1", 126), ("TM2", 134)):
    r = db.Region(t.begin_shapes_rec(ly.layer(l, 0))); g = r.grid_check(5, 5).count(); a = sum(1 for p in r.non_rectilinear().each() for e in p.each_edge() if abs(e.dx()) != abs(e.dy()) and e.dx() and e.dy()); bad += g+a; (g or a) and print(n, "off-grid", g, "odd angles", a)
print("TM2 density %.1f %% (minimum 25)" % (100*db.Region(t.begin_shapes_rec(ly.layer(134, 0))).merged().area()/AR)); print("violations", bad)
