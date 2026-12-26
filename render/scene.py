"""3-D render of the driver chip, built from the real GDS shapes with the real SG13G2 layer heights.
~/eda/blender/bin/python render/scene.py CHIP.gds OUT.png VIEW [samples] [width]
VIEW  hero      whole chip, input end           output    output end: pads, ESD, last cells
      frontend  CTLE stages and pre-driver      cell      one distributed output cell
      hbt       its transistors, seen from below with the silicon taken off
DEVICE=CPU renders without the GPU.
CAM='(position), (aim), lens' overrides the camera, FOC='(point), f-number' the focus, both in um; EXP the exposure.
1 Blender unit = 100 um. Colours are not real: the P signal path is amber, the N path blue, emitters glow."""
import sys, os, math, bpy, numpy as np, klayout.db as db
from mathutils import Vector
GDS, OUT, VIEW = sys.argv[1:4]
SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 64
WX = int(sys.argv[5]) if len(sys.argv) > 5 else 1280
U = .01
PITCH = 217.; XC = 4.5*PITCH          # centre of the transistors of output cell 5, the one shown close up
WIDE = VIEW in ("hero", "output"); FLIP = VIEW == "hbt"
WIN = dict(frontend=(-420, -190, 130, 190), cell=(XC-150, -135, XC+190, 135), hbt=(XC-75, -70, XC+95, 70)).get(VIEW)          # only this part of the chip is built, um
CAMS = dict(hero=((-1560, -1010, 860), (110, 10, -125), 40), output=((2560, -560, 420), (1880, 15, -50), 41),
            frontend=((-330, -205, 165), (-138, -4, 0), 46), cell=((XC-52, -92, 150), (XC+18, -1, 4), 43),
            hbt=((XC-24, -43, 46), (XC+1, -4, 0), 42))
FOCS = dict(hero=((-560, -60, 14), 1.6), output=((2010, -60, 14), 1.8), frontend=((-165, -15, 10), 1.6), cell=((XC+8, -12, 4), 1.6), hbt=((XC, -12, 0), 5.))
HP, HA, HL = eval(os.environ["CAM"]) if "CAM" in os.environ else CAMS[VIEW]
FP, FN = eval(os.environ["FOC"]) if "FOC" in os.environ else FOCS[VIEW]
V3 = lambda p: Vector([c*U for c in p])
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene

# --- materials
def mat(n, col, metal=0., rough=.4, emit=0., coat=0., ecol=None):
    m = bpy.data.materials.new(n); m.use_nodes = True; i = m.node_tree.nodes["Principled BSDF"].inputs
    i["Base Color"].default_value = (*col, 1); i["Metallic"].default_value = metal; i["Roughness"].default_value = rough; i["Coat Weight"].default_value = coat
    if emit: i["Emission Color"].default_value = (*(ecol or col), 1); i["Emission Strength"].default_value = emit
    return m
def clear(n, tint, ior):
    """see-through without bending the view: tinted transparency plus surface reflection at outer faces"""
    m = bpy.data.materials.new(n); m.use_nodes = True; T = m.node_tree; N, L = T.nodes, T.links; [N.remove(q) for q in list(N)]
    t, g, f, h, b, o = [N.new("ShaderNode"+k) for k in ("BsdfTransparent", "BsdfGlossy", "Fresnel", "NewGeometry", "MixShader", "OutputMaterial")]
    k, w = N.new("ShaderNodeMath"), N.new("ShaderNodeMath"); k.operation = "SUBTRACT"; k.inputs[0].default_value = 1.; w.operation = "MULTIPLY"
    t.inputs[0].default_value = (*tint, 1); g.inputs["Roughness"].default_value = .05; f.inputs[0].default_value = ior
    for x, y in ((h.outputs["Backfacing"], k.inputs[1]), (k.outputs[0], w.inputs[0]), (f.outputs[0], w.inputs[1]), (w.outputs[0], b.inputs[0]), (t.outputs[0], b.inputs[1]), (g.outputs[0], b.inputs[2]), (b.outputs[0], o.inputs[0])): L.new(x, y)
    return m
TM2 = mat("top metal 2", (.93, .80, .60), 1., .25); TM1 = mat("top metal 1", (.55, .62, .80), 1., .3); PAD = mat("pad", (1., .74, .36), 1., .2)
M1, M2, M3, M4, M5 = [mat(f"metal{i+1}", c, 1., .3) for i, c in enumerate(((.62, .27, .11), (.96, .70, .36), (.80, .84, .92), (.45, .60, .92), (.70, .56, .86)))]
W_ = mat("tungsten", (.62, .64, .68), 1., .35); MIM = mat("mim plate", (.05, .30, 1.), 0., .4, .6)
ACT = mat("active silicon", (.05, .55, .50), .1, .3, .12); POLY = mat("polysilicon", (.80, .16, .30), .1, .35, .1); EM = mat("emitter", (1., .42, .05), 0., .4, 14.)
SUB = mat("silicon", (.055, .075, .12), .25, .35, coat=.3); OX = clear("oxide", (.90, .95, 1.), 1.18); FL = mat("floor", (.006, .008, .014), .2, .3)
GLOW = dict(hero=1.6, output=1.6, frontend=.8, cell=.5).get(VIEW, 0.)
SIG = [mat("P path", (1., .50, .14), .8, .3, GLOW, ecol=(1., .30, .04)), mat("N path", (.20, .50, 1.), .8, .3, GLOW, ecol=(.04, .28, 1.))]

# --- geometry
def raw(n, V, F, m):
    e = bpy.data.meshes.new(n); e.from_pydata(V, [], F); e.update(); o = bpy.data.objects.new(n, e); S.collection.objects.link(o); e.materials.append(m); return o
def mesh(n, polys, z0, z1, m):
    """extrude hole-free counter-clockwise polygons (um) from z0 to z1"""
    if FLIP: z0, z1 = -z1, -z0
    V, F = [], []
    for p in polys:
        k, b = len(p), len(V); V += [(x*U, y*U, z0*U) for x, y in p]+[(x*U, y*U, z1*U) for x, y in p]
        F += [tuple(range(b+k, b+2*k)), tuple(range(b+k-1, b-1, -1))]+[(b+i, b+(i+1) % k, b+k+(i+1) % k, b+k+i) for i in range(k)]
    return raw(n, V, F, m) if V else None
L = db.Layout(); L.read(GDS); T = L.top_cell(); DU = L.dbu
def reg(*k):
    r = db.Region(T.begin_shapes_rec(L.layer(*k))).merged(); r = r.transformed(db.Trans(db.Trans.M0)) if FLIP else r
    return r & db.Region(db.DBox(*WIN).to_itype(DU)) if WIN else r
def pts(r):
    return [[(a.x*DU, a.y*DU) for a in q.each_point_hull()][::-1] for q in (r.decompose_trapezoids_to_region() if any(a.holes() for a in r.each()) else r).each()]
bb = T.dbbox(L.layer(39, 4)); BX = WIN or (bb.left, bb.bottom, bb.right, bb.top)
def box(n, z0, z1, m, g=0.): return mesh(n, [[(BX[0]-g, BX[1]-g), (BX[2]+g, BX[1]-g), (BX[2]+g, BX[3]+g), (BX[0]-g, BX[3]+g)]], z0, z1, m)

# --- signal path: TopMetal2 pieces hit by these points (input, both CTLE loads, pre-driver output, output line)
r2 = reg(134, 0); hit = [db.Region(), db.Region()]
for x, y in ((-650, 100), (-236, 22), (-197, 25), (-133, 25), (-79, 30), (XC, 30), (XC, 85), (2030, 100)):
    for i, s in enumerate((1, -1)): hit[i].insert(db.DBox(x-2, s*y-2.5, x+2, s*y+2.5).to_itype(DU))
sig = [r2.interacting(h) for h in hit]; pad = reg(9, 0); rest = r2-sig[0]-sig[1]

# --- SG13G2 stack, um above the silicon: (GDS layer, bottom, top, material)
STACK = [((1, 0), -.27, 0., ACT), ((5, 0), .03, .25, POLY), ((8, 0), .64, 1.06, M1), ((10, 0), 1.60, 2.09, M2), ((30, 0), 2.63, 3.12, M3), ((50, 0), 3.66, 4.15, M4),
         ((67, 0), 4.69, 5.18, M5), ((36, 0), 5.23, 5.38, MIM), ((126, 0), 6.03, 8.03, TM1), ((133, 0), 8.03, 10.83, W_), ((134, 0), 10.83, 13.83, TM2)]
VIAS = [((6, 0), 0., .64, W_), ((19, 0), 1.06, 1.60, W_), ((29, 0), 2.09, 2.63, W_), ((49, 0), 3.12, 3.66, W_), ((66, 0), 4.15, 4.69, W_), ((125, 0), 5.18, 6.03, W_), ((129, 0), 5.38, 6.03, W_)]
HBT = [((k, 0), -.52, -.27, EM) if FLIP else ((k, 0), .0, .3, EM) for k in (33, 156)]          # drawn just outside the active silicon, or it would be hidden
for k, a, b, m in STACK+HBT+([] if WIDE else VIAS):
    if k[0] == 134: mesh("P", pts(sig[0]), a, b, SIG[0]); mesh("N", pts(sig[1]), a, b, SIG[1]); mesh("tm2", pts(rest), a, b, m)
    else: mesh("%d/%d" % k, pts(reg(*k)), a, b, m)
if WIDE: mesh("pads", pts(pad & r2), 13.83, 14.1, PAD)
if not FLIP: box("die", -140. if WIDE else -40., -.28, SUB)
if WIDE: box("oxide", -.27, 13.7, OX)
bpy.ops.mesh.primitive_plane_add(size=900, location=(XC*U, 0, (-140.2 if WIDE else -40.2 if not FLIP else -30.)*U)); bpy.context.object.data.materials.append(FL)

# --- light rig: scaled to the size of the subject
W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; bg = W.node_tree.nodes["Background"].inputs; bg[0].default_value = (.012, .02, .045, 1); bg[1].default_value = 1.6
Q = Vector((HA[0]*U, HA[1]*U, 0)); K = (Vector((HP[0]*U, HP[1]*U, 0))-Q).length; fx = -1. if VIEW == "output" else 1.
def area(loc, sx, sy, e, col):
    """position and size in units of the camera distance, power corrected so the brightness stays the same"""
    p = Q+Vector((loc[0]*fx, loc[1], loc[2]))*K; l = bpy.data.lights.new("a", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y, l.energy, l.color = sx*K, sy*K, e*K*K, col
    o = bpy.data.objects.new("a", l); o.location = p; o.rotation_euler = (Q-p).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o)
area((.3, 1.7, 1.2), 3., .9, 45, (.55, .72, 1.)); area((-1.3, -.9, 1.), 1., 1., 26, (1., .82, .62)); area((1.9, -.5, 1.5), 2., 1., 28, (.75, .62, 1.))

# --- camera, render
C = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", C); S.collection.objects.link(o); S.camera = o
o.location = V3(HP); o.rotation_euler = (V3(HA)-V3(HP)).to_track_quat("-Z", "Y").to_euler(); C.lens = HL; C.clip_start = .005; C.clip_end = 2000
C.dof.use_dof = True; C.dof.focus_distance = (V3(FP)-V3(HP)).length; C.dof.aperture_fstop = FN
S.render.engine = "CYCLES"
if os.environ.get("DEVICE") != "CPU":          # DEVICE=CPU is slower but safe: two Metal renders at once reset the GPU and give dark or hung pictures
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices(); S.cycles.device = "GPU"
    for d in pr.devices: d.use = d.type == "METAL"
S.cycles.samples = SPP; S.cycles.use_denoising = True; S.cycles.max_bounces = 12; S.cycles.transparent_max_bounces = 48
S.render.resolution_x = WX; S.render.resolution_y = WX*9//16; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"
S.view_settings.exposure = float(os.environ.get("EXP", dict(hbt=.1).get(VIEW, .3)))
S.render.filepath = OUT; S.render.image_settings.file_format = "PNG"; bpy.ops.render.render(write_still=True); print("rendered", OUT)
