"""PDK Activ/GatPoly fill without Docker or GUI: runs the PDK's own filler macro as a batch DRC script of the local KLayout and merges the fill into the layout. usage (from layout/fill.sh, NATIVE=1): fill_native.py in.gds out.gds"""
import sys, os, re, html, subprocess, tempfile, klayout.db as db
P = os.environ.get("PDK_ROOT_IHP", os.path.expanduser("~/eda/IHP-Open-PDK"))+"/ihp-sg13g2/libs.tech/klayout/tech/macros/sg13g2_filler_ActGatP.lym"; KL = os.environ.get("KLAYOUT", "/Applications/KLayout/klayout.app/Contents/MacOS/klayout")
i, o = map(os.path.abspath, sys.argv[1:3]); d = tempfile.mkdtemp(); x = html.unescape(re.search(r"<text>(.*)</text>", open(P).read(), re.S).group(1)); f = d+"/fill.gds"
open(d+"/f.drc", "w").write(f'source("{i}", "npo_driver")\ntarget("{f}")\n'+x); subprocess.run([KL, "-b", "-r", d+"/f.drc"], check=True)
a = db.Layout(); a.read(i); t = a.cell("npo_driver"); b = db.Layout(); b.read(f); assert abs(a.dbu-b.dbu) < 1e-9; n = a.create_cell("FILL"); n.copy_tree(b.top_cell()); t.insert(db.DCellInstArray(n.cell_index(), db.DTrans()))
print("fill shapes", {k: db.Region(n.begin_shapes_rec(a.layer(k, 22))).count() for k in (1, 5)}); s = db.SaveLayoutOptions(); s.write_context_info = False; a.write(o, s)
