# Shot 11: the Godi mark as a 3D object on frost that melts outward from it. One warm key light, transparent film, camera eases to a full stop at 8.0 s.
# Run: D:\Blender\blender.exe -b -P shot11.py -- <ABSOLUTE outdir> 1920 24 [times...]
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, bmesh, math, random
import kit, tracks as T
from mathutils import Vector, Euler, Matrix

OUT, WIDTH, SAMPLES, FLAT, TIMES = kit.args(); END, FPS = 13.0, 25
kit.fresh(); sc = kit.setup(WIDTH, SAMPLES, FPS, world=0.001)
sc.render.film_transparent = True; sc.render.use_motion_blur = os.environ.get('GODI_BLUR', '1') == '1'

def poly_slab(name, pts, z0, z1, material, bevel=0.02, segs=3):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, y, z0)) for x, y in pts]); bm.normal_update()
    if f.normal.z > 0: f.normal_flip()
    res = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [v for v in res['geom'] if isinstance(v, bmesh.types.BMVert)]: v.co.z = z1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(material)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if bevel: b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = segs; b.limit_method = 'ANGLE'
    for p in o.data.polygons: p.use_smooth = True
    return o
def circle(cx, cy, r, n=96): return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]

navy = kit.mat('navy', (0.010, 0.013, 0.07), 0.25, coat=0.8)
saffron = kit.mat('saffron', (0.62, 0.07, 0.002), 0.35, coat=0.4)
rimm = kit.mat('rim', (1.0, 0.55, 0.12), 0.3)
cream = kit.mat('cream', (1.0, 0.72, 0.36), 0.4)
skin = kit.mat('skin', (1.0, 0.55, 0.32), 0.5, sss=0.2)
dark = kit.mat('eye', (0.08, 0.03, 0.02), 0.6)
for m, s in ((cream, 0.5), (skin, 0.25)):
    p = m.node_tree.nodes['Principled BSDF']; p.inputs['Emission Color'].default_value = (1.0, 0.7, 0.4, 1); p.inputs['Emission Strength'].default_value = s

mark = kit.empty('mark')   # lies flat, top of the logo toward +Y, camera looks from -Y
disc = poly_slab('disc', circle(0, 0, 1.0), 0, 0.12, navy, 0.03)
ytop = lambda x: -0.22 - 0.20 * (1 - (x / 0.95) ** 2)
a0 = math.radians(180 + 13); a1 = math.radians(360 - 13)
bowl_pts = [(0.97 * math.cos(a0 + (a1 - a0) * i / 40), 0.97 * math.sin(a0 + (a1 - a0) * i / 40)) for i in range(41)]
bowl_pts += [(x, ytop(x)) for x in [0.945 - 1.89 * i / 40 for i in range(1, 40)]]
bowl = poly_slab('bowl', bowl_pts, 0.08, 0.2, saffron, 0.03)
rim_pts = [(x, ytop(x) - 0.0) for x in [-0.84 + 1.68 * i / 30 for i in range(31)]] + [(x, ytop(x) - 0.05) for x in [0.84 - 1.68 * i / 30 for i in range(31)]]
rimstrip = poly_slab('rimstrip', rim_pts, 0.19, 0.215, rimm, 0.006, 2)
# crescent moon = big disc minus offset disc (boolean)
moon = poly_slab('moon', circle(0.06, 0.31, 0.42), 0.1, 0.16, cream, 0, 1); cut = poly_slab('cut', circle(0.2, 0.24, 0.36), 0.05, 0.3, cream, 0, 1)
bm_ = moon.modifiers.new('b', 'BOOLEAN'); bm_.operation = 'DIFFERENCE'; bm_.object = cut; bm_.solver = 'EXACT'
bpy.context.view_layer.objects.active = moon; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(cut)
for p in moon.data.polygons: p.use_smooth = True
bv = moon.modifiers.new('bev', 'BEVEL'); bv.width = 0.012; bv.segments = 3
# baby head resting in the bowl, with two closed-eye arcs
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25, segments=48, ring_count=24); head = bpy.context.object; head.name = 'head'; head.scale = (1, 1, 0.8); head.location = (-0.02, -0.06, 0.26); head.data.materials.append(skin)
for p in head.data.polygons: p.use_smooth = True
def eye(cx, cy):
    cu = bpy.data.curves.new('eye', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.007; sp = cu.splines.new('POLY'); pts = []
    for i in range(9):
        u = -1 + 2 * i / 8; x = cx + 0.045 * u; y = cy - 0.022 * (1 - u * u); r2 = (x + 0.02) ** 2 + (y + 0.06) ** 2
        pts.append((x, y, 0.26 + 0.2 * math.sqrt(max(0.0, 1 - r2 / 0.0625)) + 0.004))
    sp.points.add(len(pts) - 1)
    for p_, c in zip(sp.points, pts): p_.co = (*c, 1)
    o = bpy.data.objects.new('eye', cu); sc.collection.objects.link(o); cu.materials.append(dark); return o
e1, e2 = eye(-0.09, -0.01), eye(0.06, -0.01)
parts = [disc, bowl, rimstrip, moon, head, e1, e2]
for o in parts: o.parent = mark
head.parent = mark; e1.parent = mark; e2.parent = mark
mark.rotation_quaternion = Euler((0, 0, 0)).to_quaternion()

# --- ground: frost that melts outward from the mark. Wet dark ground under it, fading to transparent at the edges.
N = 160; SZ = 20.0
bmg = bmesh.new(); h = SZ / N
vg = [[bmg.verts.new((-SZ / 2 + i * h, -SZ / 2 + j * h, 0)) for j in range(N + 1)] for i in range(N + 1)]
for i in range(N):
    for j in range(N): bmg.faces.new((vg[i][j], vg[i + 1][j], vg[i + 1][j + 1], vg[i][j + 1]))
gme = bpy.data.meshes.new('ground'); bmg.to_mesh(gme); bmg.free()
for pg in gme.polygons: pg.use_smooth = True
gnd = bpy.data.objects.new('ground', gme); sc.collection.objects.link(gnd); gnd.location = (0, 0, -0.001)
gm = bpy.data.materials.new('ground'); gm.use_nodes = True; nt = gm.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial'); tc = nt.nodes.new('ShaderNodeTexCoord')
sp = nt.nodes.new('ShaderNodeSeparateXYZ'); cz = nt.nodes.new('ShaderNodeCombineXYZ'); vl = nt.nodes.new('ShaderNodeVectorMath'); vl.operation = 'LENGTH'
nt.links.new(tc.outputs['Object'], sp.inputs[0]); nt.links.new(sp.outputs['X'], cz.inputs['X']); nt.links.new(sp.outputs['Y'], cz.inputs['Y']); nt.links.new(cz.outputs[0], vl.inputs[0])
fn = nt.nodes.new('ShaderNodeTexNoise'); fn.inputs['Scale'].default_value = 6; fn.inputs['Detail'].default_value = 10; fn.inputs['Roughness'].default_value = 0.65; nt.links.new(tc.outputs['Object'], fn.inputs['Vector'])
fn2 = nt.nodes.new('ShaderNodeTexNoise'); fn2.inputs['Scale'].default_value = 90; fn2.inputs['Detail'].default_value = 6; nt.links.new(tc.outputs['Object'], fn2.inputs['Vector'])
rm = nt.nodes.new('ShaderNodeMath'); rm.operation = 'SUBTRACT'; rm.inputs[1].default_value = 0.6; nt.links.new(vl.outputs['Value'], rm.inputs[0])   # radius minus melt front, keyed in setf
mw = nt.nodes.new('ShaderNodeMath'); mw.operation = 'ADD'; nt.links.new(fn.outputs['Fac'], mw.inputs[0]); nt.links.new(rm.outputs[0], mw.inputs[1])
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.62; mr.inputs['From Max'].default_value = 0.72; mr.clamp = True; nt.links.new(mw.outputs[0], mr.inputs['Value'])
frost = nt.nodes.new('ShaderNodeBsdfPrincipled'); frost.inputs['Base Color'].default_value = (0.10, 0.15, 0.22, 1); frost.inputs['Roughness'].default_value = 0.55
frost.inputs['Emission Color'].default_value = (0.5, 0.7, 1.0, 1); frost.inputs['Emission Strength'].default_value = 0.08
wet = nt.nodes.new('ShaderNodeBsdfPrincipled'); wet.inputs['Base Color'].default_value = (0.006, 0.007, 0.011, 1); wet.inputs['Roughness'].default_value = 0.16
bmp = nt.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.35; bmp.inputs['Distance'].default_value = 0.01; nt.links.new(fn2.outputs['Fac'], bmp.inputs['Height']); nt.links.new(bmp.outputs['Normal'], frost.inputs['Normal'])
mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(wet.outputs[0], mx.inputs[1]); nt.links.new(frost.outputs[0], mx.inputs[2])
tr = nt.nodes.new('ShaderNodeBsdfTransparent'); fade = nt.nodes.new('ShaderNodeMapRange'); fade.inputs['From Min'].default_value = 1.9; fade.inputs['From Max'].default_value = 4.4; fade.inputs['To Min'].default_value = 1.0; fade.inputs['To Max'].default_value = 0.0; fade.clamp = True
nt.links.new(vl.outputs['Value'], fade.inputs['Value'])
mx2 = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(fade.outputs[0], mx2.inputs[0]); nt.links.new(tr.outputs[0], mx2.inputs[1]); nt.links.new(mx.outputs[0], mx2.inputs[2]); nt.links.new(mx2.outputs[0], out.inputs[0])
MELT = rm.inputs[1]
gnd.data.materials.append(gm)

# --- one warm key light
kl = kit.key_light((-5.0, -3.5, 7.0), size=(4.0, 4.0), power=1500, target=(0, 0, 0.1)); kl.data.color = (1.0, 0.68, 0.38)

# --- camera: dolly forward, easing to a full stop at 8.0 s and holding
cam = kit.camera(); cam.data.lens = 85; cam.data.sensor_width = 36
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.0; foc = kit.empty('focus'); cam.data.dof.focus_object = foc; foc.location = (0, 0, 0.1)
dist = T.mono([(0, 18.0), (3.0, 14.5), (6.0, 12.2), (8.0, 11.5), (END, 11.5)])
elev = T.mono([(0, math.radians(52)), (8.0, math.radians(43)), (END, math.radians(43))])
tgt_y = T.mono([(0, -0.1), (8.0, -0.55), (END, -0.55)])
melt = T.mono([(0, 0.55), (1.5, 0.9), (6.0, 1.9), (11.0, 3.0), (END, 3.5)])
settle_z = T.mono([(0, 0.5), (1.6, 0.18), (3.2, 0.0), (END, 0.0)]); tilt = T.mono([(0, math.radians(10)), (1.6, math.radians(4)), (3.2, 0.0), (END, 0.0)])
head_z = T.mono([(0, 0.35), (2.4, 0.2), (4.0, 0.0), (END, 0.0)])
def setf(t):
    c = Vector((0, tgt_y(t), 0)); d, e = dist(t), elev(t)
    eye_ = c + Vector((0, -math.cos(e), math.sin(e))) * d
    kit.look_at(cam, eye_, c)
    mark.location = (0, 0, settle_z(t)); mark.rotation_quaternion = Euler((tilt(t), 0, 0)).to_quaternion()
    head.location = (-0.02, -0.06, 0.26 + head_z(t) * 0.3); e1.location = (0, 0, head_z(t) * 0.3); e2.location = (0, 0, head_z(t) * 0.3)
    MELT.default_value = melt(t); MELT.keyframe_insert('default_value', frame=round(t / END * (int(END * FPS) - 1)) + 1)
for o in (e1, e2): o.rotation_mode = 'QUATERNION'
head.rotation_mode = 'QUATERNION'
kit.render(setf, [cam, mark, head, e1, e2], END, FPS, OUT, TIMES)
