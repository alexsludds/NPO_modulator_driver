"""Clean solid-colour layout pictures for the README (metals drawn bottom to top, annotated)."""
import os, klayout.lay as lay, klayout.db as db
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); G = H+"/out/npo_driver.gds"; D = H+"/../docs/"
# layer, colour, name (drawn in this order)
LY = [(1, "#9fd18b", "active"), (5, "#c0392b", "poly"), (8, "#c9d6e6", "Metal1"), (10, "#a3b8d4", "Metal2"), (30, "#8fb8a8", "Metal3"), (50, "#7fa36b", "Metal4"), (67, "#b9a7d6", "Metal5"), (36, "#7d5fb2", "MIM"), (126, "#e8b04a", "TopMetal1"), (134, "#d9622b", "TopMetal2")]
v = lay.LayoutView(); v.load_layout(G, False); v.max_hier(); v.clear_layers()
for n, c, _ in LY:
    p = lay.LayerPropertiesNode(); p.source = f"{n}/0@1"; q = int(c[1:], 16) | 0xff000000; p.fill_color = p.frame_color = q; p.dither_pattern = 0; p.width = 1; p.visible = True; v.insert_layer(v.end_layers(), p)
v.set_config("background-color", "#ffffff"); v.set_config("grid-visible", "false"); v.set_config("text-visible", "false"); v.set_config("cell-box-visible", "false")
TMP = H+"/out/_shot.png"
def shot(name, box, notes, w=2400, fw=13, fs=9, hide=()):
    for i in v.each_layer(): i.visible = i.source_layer not in hide
    v.zoom_box(db.DBox(*box)); h = int(w*(box[3]-box[1])/(box[2]-box[0])); v.save_image(TMP, w, h)
    f, a = plt.subplots(figsize=(fw, fw*h/w+.75)); a.imshow(plt.imread(TMP), extent=(box[0], box[2], box[1], box[3])); a.set_xlabel("µm"); a.set_ylabel("µm"); a.tick_params(labelsize=8)
    for t, xy, xt in notes: a.annotate(t, xy, xt, fontsize=fs, ha="center", va="center", bbox=dict(boxstyle="round,pad=.25", fc="white", ec="#333", lw=.7), arrowprops=None if xy == xt else dict(arrowstyle="-|>", color="#111", lw=1.1))
    f.legend(handles=[plt.Rectangle((0, 0), 1, 1, fc=c) for n, c, _ in LY if n not in hide], labels=[m for n, _, m in LY if n not in hide], ncol=10, fontsize=8, frameon=False, loc="lower center"); f.tight_layout(rect=(0, .05, 1, 1)); f.savefig(D+name, dpi=130); plt.close(f)
import json
P = lambda t, x, y: (t, (x, y), (x, y)); Q = json.load(open(H+"/out/probes.json")); at = lambda n, l=None: next((x, abs(y)) for m, k, x, y in Q if m == n and l in (None, k)); PX0, PX1 = min(x for m, l, x, y in Q if m == "INP"), max(x for m, l, x, y in Q if m == "OUTP")
VD = json.load(open(H+"/../results/drawn.json")); PT = VD['pitch']; XR = 8*PT; seen = set(); n = []
for m, l, x, y in Q:
    if l == "TM2" and abs(y) in (195, 100) and (x, y) not in seen: seen.add((x, y)); n.append(P(m, x, y))
n += [P("IBST", -310, 195), P("IREF", 570, 195), P("GND", -530, 195), P("GND", -530, -195), P("ESD", -455, 139), P("ESD", XR+113, 156), P("ESD", -455, -139), P("ESD", XR+113, -156)]; n = [q for q in n if not (q[0] in ("GND", "VBI") and q[1] in ((-310, 195), (570, 195)))]
n += [P("GND", x, y) for x in (PX0, PX1) for y in (200, 0, -200)]+[P("front end", -130, 0)]+[P(f"cell {i+1}", PT*(i+.5), 0) for i in range(8)]
shot("layout_full.png", (PX0-90, -290, PX1+90, 290), n, 3000, 17, 6)
x1, x2, xd, z1, z2 = at("x1p")[0], at("x2p")[0], at("epp")[0], at("z1p", "M5")[0], at("z2p", "M5")[0]
shot("layout_frontend.png", (-300, -110, -15, 116), [(f"CTLE 1 load\n({VD['LL1']*1e12:.0f} pH line + {VD['RL1']:.0f} Ω)", (x1-6, 82), (x1-62, 98)), ("CTLE 2 load", (x2, 42), (x2-24, 68)), ("VCC decoupling", (z1, 60), (z1-6, 108)), ("cascode-base\ndecoupling", (-219, 30), (-262, 52)), ("50 Ω input\ntermination", (-237, 6), (-262, -14)), ("input pair + HF pair", (x1, 12), (-262, 20)), ("follower", (z1, 24), (z1+14, 44)), ("pre-driver", (xd, 12), (-40, 42)), ("to output stage", (-30, 30), (-34, 14)), ("VT1 decoupling", (-62, 70), (-36, 100)), ("tail bus and\nbias lines", (-70, 0), (-32, -14)), ("lower half: mirrored, opposite polarity", (-140, -60), (-140, -104))], 2600, 14, 8)
shot("layout_frontend_core.png", (-232, -30, -36, 32), [("HF coupling caps", (at("ch1p")[0]+9, 10), (-196, -27)), ("LF degeneration", (x1-5, 6), (-218, -27)), ("current sinks", (z1, 12), (-160, -27)), ("cascode", (x1, 20), (-214, 29)), ("follower", (z1, 23), (-180, 29.5)), ("cascode", (x2, 20), (x2-9, 29.5)), ("follower", (z2, 23), (z2-7, 29.5)), ("pre-driver pair", (xd, 13), (xd, 28)), ("pre-driver tail", (-52, 13), (-50, 28)), ("pre-driver emitter\nresistors", (xd, 5), (-85, -26))], 2800, 15, 8, hide=(126, 134, 36))
c0 = PT/2; shot("layout_cell.png", (c0-67, -45, c0+73, 45), [("npn13G2 input pair", (c0, 7), (c0-32, 20)), ("npn13G2V cascodes", (c0, 16), (c0-32, 38)), ("cascode-base decoupling, 0.9 pF", (c0+35, 17), (c0+38, 38)), ("tail snubber\n13 Ω + 400 fF", (c0+51, 0), (c0+60, -24)), ("13 mA tail", (c0-28, 0), (c0-52, 9)), ("emitter peaking capacitor", (c0+22, -5), (c0+24, -32)), (f"{VD['Rcd']:.0f} Ω damping resistor", (c0+11.5, -5), (c0-4, -40)), ("emitter resistors", (c0, -2.6), (c0-32, -32))], hide=(126, 134), fw=11)
shot("layout_esd.png", (XR-10, 55, PX1+45, 200), [("output line", (XR+8, 85), (XR+30, 66)), ("diode to VTT", (XR+32, 112), (XR+20, 142)), ("diode to ground", (XR+194, 112), (XR+215, 142)), ("feed line, 4 µm", (XR+110, 100), (XR+110, 84)), ("two supply clamps in series\n(HV NMOS, MIM on top)", (XR+113, 160), (XR+113, 194)), ("OUTP pad", (PX1, 100), (PX1, 100)), ("VTT bias line", (XR+2, 109), (XR+12, 124))], 2600, 14, 9)
for i in v.each_layer(): i.visible = True
shot("layout_clamp.png", (XR+113-47, 121, XR+113+47, 157), [("two rows of 92 × 10 µm HV NMOS", (XR+100, 134), (XR+95, 154.5)), ("rail bus", (XR+130, 124), (XR+140, 122.6)), ("100 kΩ gate and\nbleeder resistors", (XR+150, 142), (XR+146, 154))], 2600, 13, 9, hide=(126, 134, 36, 67, 50))
