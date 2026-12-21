# Godi opening shot: a phone on a dark woven blanket at night, one cold key light, a red alert on the screen.
# Run: D:\Blender\blender.exe -b -P scene.py -- <outdir> 1280 24 [times...]
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, bmesh, math, random
import kit, tracks as T
from mathutils import Vector, Euler

OUT, WIDTH, SAMPLES, FLAT, TIMES = kit.args(); END, FPS = 9.0, 25
kit.fresh(); sc = kit.setup(WIDTH, SAMPLES, FPS, world=0.0015)
sc.render.film_transparent = False
sc.render.use_motion_blur = os.environ.get('GODI_BLUR', '1') == '1'
sc.cycles.volume_bounces = 2

PW, PL, PT = 0.72, 1.50, 0.075     # phone width, length, frame thickness (1 unit is about 10 cm)
PHONE_YAW = 0.21

def rrect(w, l, r, n=10):
    pts = []
    for cx, cy, a0 in ((w/2-r, l/2-r, 0), (-w/2+r, l/2-r, 90), (-w/2+r, -l/2+r, 180), (w/2-r, -l/2+r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def slab(name, w, l, r, z0, z1, material, bevel=0.01):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((x, y, z0)) for x, y in rrect(w, l, r)]
    f = bm.faces.new(vs); bm.normal_update()
    if f.normal.z > 0: f.normal_flip()
    res = bmesh.ops.extrude_face_region(bm, geom=[f]); top = [v for v in res['geom'] if isinstance(v, bmesh.types.BMVert)]
    for v in top: v.co.z = z1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); me.materials.append(material)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 4; b.limit_method = 'ANGLE'
    for p in o.data.polygons: p.use_smooth = True
    return o

# --- materials
frame_m = kit.mat('frame', (0.025, 0.027, 0.032), 0.28, metal=0.9)
glass_m = kit.mat('glass', (0.004, 0.004, 0.006), 0.04, coat=1.0)
tex = bpy.data.images.load(os.path.join(HERE, 'screen.png')); tex.colorspace_settings.name = 'sRGB'
screen_m = bpy.data.materials.new('screen'); screen_m.use_nodes = True; nt = screen_m.node_tree; p = nt.nodes['Principled BSDF']
ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = tex; ti.interpolation = 'Cubic'
p.inputs['Base Color'].default_value = (0, 0, 0, 1); p.inputs['Roughness'].default_value = 0.06; p.inputs['Coat Weight'].default_value = 1.0
nt.links.new(ti.outputs['Color'], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = 0.8

# --- phone (z up, top of phone toward +Y)
phone = kit.empty('phone'); phone.rotation_quaternion = Euler((0, 0, PHONE_YAW)).to_quaternion()
FZ = 0.0
frame = slab('frame', PW, PL, 0.115, FZ, FZ + PT, frame_m, 0.012)
glass = slab('glass', PW - 0.016, PL - 0.016, 0.108, FZ + PT - 0.002, FZ + PT + 0.008, glass_m, 0.003)
sw, sl = 0.664, 0.664 * 2250 / 1080
bpy.ops.mesh.primitive_plane_add(size=1); scr = bpy.context.object; scr.name = 'screen'; scr.scale = (sw, sl, 1); scr.location = (0, 0, FZ + PT + 0.0082)
scr.data.materials.append(screen_m)
uv = scr.data.uv_layers.active.data  # default plane UV already maps image top to +Y
for o in (frame, glass, scr): o.parent = phone
# phone rests on the surface with its underside at z=0
# --- surface: dark woven cotton blanket. Soft folds are real geometry (flat under the phone), the weave is a bump map
from mathutils import noise
import bmesh as _bm
N = 320; SZ = 24.0
bmg = _bm.new(); h = SZ / N
vgrid = [[bmg.verts.new((-SZ / 2 + i * h, -SZ / 2 + j * h, 0)) for j in range(N + 1)] for i in range(N + 1)]
for i in range(N):
    for j in range(N): bmg.faces.new((vgrid[i][j], vgrid[i + 1][j], vgrid[i + 1][j + 1], vgrid[i][j + 1]))
def smoothstep(a, b, x): k = max(0.0, min(1.0, (x - a) / (b - a))); return k * k * (3 - 2 * k)
for i in range(N + 1):
    for j in range(N + 1):
        v = vgrid[i][j]; x, y = v.co.x, v.co.y
        fold = noise.fractal(Vector((x * 0.45, y * 0.9, 1.3)), 0.5, 2.0, 4) * 0.55 + 0.35 * abs(noise.noise(Vector((x * 0.3 + 5, y * 0.3, 2.0))))
        v.co.z = fold * 0.55 * smoothstep(0.9, 2.4, math.hypot(x, y)) - 0.002
bmg.normal_update(); gme = bpy.data.meshes.new('blanket'); bmg.to_mesh(gme); bmg.free()
for pg in gme.polygons: pg.use_smooth = True
gnd = bpy.data.objects.new('blanket', gme); sc.collection.objects.link(gnd)
wm = bpy.data.materials.new('cloth'); wm.use_nodes = True; wt = wm.node_tree; wp = wt.nodes['Principled BSDF']
tc = wt.nodes.new('ShaderNodeTexCoord')
def band(scale, rot):
    mp = wt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, rot); wv = wt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
    wv.inputs['Scale'].default_value = scale; wv.inputs['Distortion'].default_value = 0.6; wv.inputs['Detail'].default_value = 1; wv.inputs['Detail Scale'].default_value = 8
    wt.links.new(tc.outputs['Object'], mp.inputs['Vector']); wt.links.new(mp.outputs['Vector'], wv.inputs['Vector']); return wv
w1, w2 = band(260, 0), band(260, math.pi / 2)
weave = wt.nodes.new('ShaderNodeMath'); weave.operation = 'MULTIPLY'; wt.links.new(w1.outputs['Fac'], weave.inputs[0]); wt.links.new(w2.outputs['Fac'], weave.inputs[1])
wsum = wt.nodes.new('ShaderNodeMath'); wsum.operation = 'ADD'; wt.links.new(w1.outputs['Fac'], wsum.inputs[0]); wt.links.new(w2.outputs['Fac'], wsum.inputs[1])
nz = wt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 700; nz.inputs['Detail'].default_value = 6; wt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
nz2 = wt.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 2.5; nz2.inputs['Detail'].default_value = 2; wt.links.new(tc.outputs['Object'], nz2.inputs['Vector'])
hgt = wt.nodes.new('ShaderNodeMath'); hgt.operation = 'ADD'; wt.links.new(wsum.outputs[0], hgt.inputs[0]); wt.links.new(nz.outputs['Fac'], hgt.inputs[1])
ramp = wt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.0015, 0.0011, 0.0009, 1); ramp.color_ramp.elements[1].color = (0.0055, 0.004, 0.003, 1)
wt.links.new(nz2.outputs['Fac'], ramp.inputs['Fac'])
mulc = wt.nodes.new('ShaderNodeMix'); mulc.data_type = 'RGBA'; mulc.blend_type = 'MULTIPLY'; mulc.inputs[0].default_value = 0.35; wt.links.new(ramp.outputs['Color'], mulc.inputs[6]); wt.links.new(hgt.outputs[0], mulc.inputs[7])
vl = wt.nodes.new('ShaderNodeVectorMath'); vl.operation = 'LENGTH'; zz = wt.nodes.new('ShaderNodeCombineXYZ'); sp = wt.nodes.new('ShaderNodeSeparateXYZ')
wt.links.new(tc.outputs['Object'], sp.inputs[0]); wt.links.new(sp.outputs['X'], zz.inputs['X']); wt.links.new(sp.outputs['Y'], zz.inputs['Y']); wt.links.new(zz.outputs[0], vl.inputs[0])
cr = wt.nodes.new('ShaderNodeMath'); cr.operation = 'SUBTRACT'; cr.inputs[1].default_value = 6.0   # radius minus creep front (keyed in setf)
fn = wt.nodes.new('ShaderNodeTexNoise'); fn.inputs['Scale'].default_value = 28; fn.inputs['Detail'].default_value = 8; wt.links.new(tc.outputs['Object'], fn.inputs['Vector'])
fm = wt.nodes.new('ShaderNodeMath'); fm.operation = 'ADD'; wt.links.new(fn.outputs['Fac'], fm.inputs[0]); wt.links.new(cr.outputs[0], fm.inputs[1])
wt.links.new(vl.outputs['Value'], cr.inputs[0])
fr = wt.nodes.new('ShaderNodeMapRange'); fr.inputs['From Min'].default_value = 0.45; fr.inputs['From Max'].default_value = 0.6; fr.clamp = True; wt.links.new(fm.outputs[0], fr.inputs['Value'])
fcol = wt.nodes.new('ShaderNodeMix'); fcol.data_type = 'RGBA'; fcol.inputs[7].default_value = (0.17, 0.23, 0.31, 1); wt.links.new(fr.outputs[0], fcol.inputs[0]); wt.links.new(ramp.outputs['Color'], fcol.inputs[6])
wt.links.new(fcol.outputs[2], wp.inputs['Base Color'])
CREEP = cr.inputs[1]
bump = wt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.9; bump.inputs['Distance'].default_value = 0.004
wt.links.new(hgt.outputs[0], bump.inputs['Height']); wt.links.new(bump.outputs['Normal'], wp.inputs['Normal']); wp.inputs['Roughness'].default_value = 0.9
wp.inputs['Sheen Weight'].default_value = 0.06; wp.inputs['Sheen Roughness'].default_value = 0.5
gnd.data.materials.append(wm)

# --- fog: very thin world volume
wn = sc.world.node_tree; vol = wn.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value = 0.004
vol.inputs['Color'].default_value = (0.7, 0.85, 1.0, 1); vol.inputs['Anisotropy'].default_value = 0.4
wn.links.new(vol.outputs[0], wn.nodes['World Output'].inputs['Volume'])

# --- light: one dominant cold blue-white key from the top left, plus a thin faint cold rim on the far edge
kl = kit.key_light((-3.2, -1.6, 4.2), size=(3.0, 3.0), power=900, target=(0, 0, 0)); kl.data.color = (0.62, 0.8, 1.0)
rim = kit.key_light((1.4, 3.6, 0.9), size=(0.9, 3.0), power=22, target=(0, 0.55, 0.05)); rim.data.color = (0.55, 0.75, 1.0); rim.name = 'rim'

# --- camera: one continuous pull-back and descent, 75 mm, f/2.8, focus locked on the red card
cam = kit.camera(); cam.data.lens = 75; cam.data.sensor_width = 36
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
focus = kit.empty('focus'); cam.data.dof.focus_object = focus
phone.rotation_mode = 'QUATERNION'; bpy.context.view_layer.update()
def W(local): return phone.matrix_world @ Vector(local)
focus.location = W((0.0, 0.006, PT + 0.008))   # centre of the red card
tgt = T.tracks([(0, (0.00, 0.01)), (2.6, (0.01, 0.04)), (5.2, (0.005, 0.015)), (7.4, (0.0, 0.0)), (END, (0.0, 0.006))])   # local x,y the camera looks at
DEND = float(os.environ.get('GODI_DEND', '5.4'))
dist = T.mono([(0, 2.1), (2.6, 3.0), (5.2, 4.2), (7.4, DEND), (END, 1.2)])   # pull back to 7.4 s, then push into the screen
elev = T.mono([(0, math.radians(62)), (2.6, math.radians(50)), (5.2, math.radians(38)), (7.4, math.radians(31)), (END, math.radians(80))])
azi = T.mono([(0, math.radians(-2)), (7.4, math.radians(8)), (END, PHONE_YAW)])   # slow sideways drift for parallax
drift = lambda t: Vector((0.03 * t, 0.0, -0.045 * t))
def buzz(t):   # two short phone buzzes at 5.0 s and 5.32 s, about 2 px at the pulled-back distance
    for t0 in (5.0, 5.32):
        if t0 <= t < t0 + 0.2: return 0.0028 * math.sin((t - t0) / 0.2 * math.pi) * (1 if int(round((t - t0) * 50)) % 2 == 0 else -1)
    return 0.0
FRONT = T.mono([(0, 7.0), (7.4, 1.6), (END, 1.2)])   # frost front radius, creeping in
def setf(t):
    x, y = tgt(t); c = W((x, y, PT + 0.008)); d, e, a = dist(t), elev(t), azi(t)
    eye = c + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d
    kit.look_at(cam, eye, c); frost.location = drift(t)
    b = buzz(t); phone.location = (b, b * 0.7, 0)
    CREEP.default_value = FRONT(t); CREEP.keyframe_insert('default_value', frame=round(t / END * (int(END * FPS) - 1)) + 1)

# --- frost glints: tiny smooth spheres, few, kept out of the camera path and out of the phone's footprint in frame at every moment
from bpy_extras.object_utils import world_to_camera_view as w2cv
frost_m = bpy.data.materials.new('frost'); frost_m.use_nodes = True; fp = frost_m.node_tree.nodes['Principled BSDF']
fp.inputs['Base Color'].default_value = (0.8, 0.9, 1.0, 1); fp.inputs['Roughness'].default_value = 0.15; fp.inputs['Transmission Weight'].default_value = 0.6
fp.inputs['Emission Color'].default_value = (0.6, 0.8, 1.0, 1); fp.inputs['Emission Strength'].default_value = 1.2
frost = bpy.data.objects.new('frost', bpy.data.meshes.new('frost')); sc.collection.objects.link(frost); frost.rotation_mode = 'QUATERNION'
samples_t = [i * 0.2 for i in range(int(END / 0.2) + 1)]
views = []   # per sample time: camera matrix state, camera position, image-space box of the phone
corners = [(-PW / 2, -PL / 2), (PW / 2, -PL / 2), (PW / 2, PL / 2), (-PW / 2, PL / 2)]
for t in samples_t:
    setf(t); bpy.context.view_layer.update()
    pts = [w2cv(sc, cam, W((x, y, PT))) for x, y in corners]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; mx, my = 0.10, 0.12
    views.append((cam.matrix_world.copy(), cam.matrix_world.translation.copy(), drift(t), (min(xs) - mx, max(xs) + mx, min(ys) - my, max(ys) + my)))
random.seed(11); bmf = bmesh.new(); kept = 0; tries = 0
while kept < 220 and tries < 20000:
    tries += 1
    p = Vector((random.uniform(-4.0, 4.0), random.uniform(-3.5, 3.5), random.uniform(0.1, 3.2)))
    ok = True
    for mw, cpos, dr, box in views:
        wp_ = p + dr
        if (wp_ - cpos).length < 1.2: ok = False; break
    if ok:
        for t, (mw, cpos, dr, box) in zip(samples_t, views):
            setf(t); bpy.context.view_layer.update(); v = w2cv(sc, cam, p + dr)
            if v.z > 0 and box[0] < v.x < box[1] and box[2] < v.y < box[3]: ok = False; break
    if not ok: continue
    r = random.choice((0.004, 0.006, 0.007, 0.010, 0.014))
    bmesh.ops.create_icosphere(bmf, subdivisions=3, radius=r, matrix=__import__('mathutils').Matrix.Translation(p)); kept += 1
bmf.to_mesh(frost.data); bmf.free(); frost.data.materials.append(frost_m)
for pg in frost.data.polygons: pg.use_smooth = True
print('FROST kept', kept, flush=True)
setf(END); bpy.context.view_layer.update()
pts = [w2cv(sc, cam, W((x, y, PT))) for x, y in corners]; print('PHONE WIDTH FRACTION at END', round(max(p.x for p in pts) - min(p.x for p in pts), 3), 'centre x', round(sum(p.x for p in pts) / 4, 3), 'centre y', round(sum(p.y for p in pts) / 4, 3), flush=True)
kit.render(setf, [cam, frost, phone], END, FPS, OUT, TIMES)
