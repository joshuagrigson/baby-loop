"""shared 3D kit: args, vinyl materials, melted skins, face patches, lights, render loop"""
import bpy, math, argparse, os, time, random
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
TAU = math.tau
ap = argparse.ArgumentParser()
ap.add_argument('--char'); ap.add_argument('--move', default='sway'); ap.add_argument('--frames', default=''); ap.add_argument('--size', type=int, default=720)
ap.add_argument('--spp', type=int, default=20); ap.add_argument('--n', type=int, default=144); ap.add_argument('--part', default=''); ap.add_argument('--out', default='/tmp/di')
a = ap.parse_args(); N = a.n; FRAME = 3.7; 
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; COL = S.collection
def lin(h): c = [int(h.lstrip('#')[i:i+2], 16)/255 for i in (0, 2, 4)]; return tuple((x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4) for x in c)+(1,)
def mat(name, col=None, rough=.30, coat=.6, emit=0, sss=.12):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; I = b.inputs
    I['Roughness'].default_value = rough; I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .1; I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = (.25, .14, .1)
    if col: I['Base Color'].default_value = lin(col)
    else: at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'Col'; nt.links.new(at.outputs['Color'], I['Base Color'])
    if emit: I['Emission Color'].default_value = lin(col); I['Emission Strength'].default_value = emit
    return m
def empty(p=None, loc=(0, 0, 0)): o = bpy.data.objects.new('e', None); COL.objects.link(o); o.parent = p; o.location = loc; return o
def smooth(o):
    for f in o.data.polygons: f.use_smooth = True
    return o
def ball(m, loc, sc, p=None, rot=(0, 0, 0), seg=40):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg//2, radius=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = sc if hasattr(sc, '__len__') else (sc,)*3; smooth(o); o.data.materials.append(m); o.parent = p; return o
def chain(pts, k=7):
    """capsule along points [(x,y,z,r)...] as overlapping balls (Catmull-Rom)"""
    out = []; P = [np.array(q, float) for q in pts]; P = [2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]
    for i in range(1, len(P)-2):
        for j in range(k):
            t = j/k; a0, a1, a2, a3 = P[i-1:i+3]; q = .5*((2*a1)+(-a0+a2)*t+(2*a0-5*a1+4*a2-a3)*t*t+(-a0+3*a1-3*a2+a3)*t**3); out.append((tuple(q[:3]), (max(.02, q[3]),)*3))
    out.append((tuple(P[-2][:3]), (P[-2][3],)*3)); return out
def skin(shapes, colour, m, parent, vox=.03, sm=8):
    """melt balls into one smooth vinyl skin and paint it per vertex"""
    os_ = [ball(m, l, s, seg=32) for l, s in shapes]; bpy.ops.object.select_all(action='DESELECT')
    for o in os_: o.select_set(True)
    o = os_[0]; bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.remesh_voxel_size = vox; bpy.ops.object.voxel_remesh(); md = o.modifiers.new('s', 'SMOOTH'); md.factor = .5; md.iterations = sm; bpy.ops.object.modifier_apply(modifier='s'); smooth(o)
    n = len(o.data.vertices); V = np.empty(n*3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); C = np.array(colour(V), float)
    at = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[C, np.ones(n)].ravel()); o.data.color_attributes.active_color = at; o.data.materials.clear(); o.data.materials.append(m); o.parent = parent; return o
def step(x, e, w=.05): t = np.clip((x-e)/w+.5, 0, 1); return (t*t*(3-2*t))[:, None]
def L3(h): return np.array(lin(h)[:3])
def paint(base, dark, belly=None, mark=None, bz=-.55, by=-.2):
    """belly patch in front, darker back, spots or stripes on the back and top"""
    B, D = L3(base), L3(dark); rs = np.random.default_rng(5)
    def f(V):
        x, y, z = V.T; c = np.repeat(B[None], len(V), 0)
        if mark == 'stripes': s = step(np.sin(z*13+np.abs(x)*5), .45, .3)*step(y, -.05, .3); c = c*(1-s)+D*s
        if mark == 'spots':
            for q in rs.normal(size=(34, 3)):
                q = q/np.linalg.norm(q)*np.array([.75, .68, .75]); d = np.linalg.norm(V-q-[0, 0, V[:, 2].mean()], axis=1); s = (1-step(d, rs.uniform(.08, .15), .03))*step(y, -.10, .2); c = c*(1-s)+D*s
        if belly: s = (1-step((x/.40)**2+((z-bz)/.52)**2, 1, .10))*(1-step(y, by, .2)); c = c*(1-s)+L3(belly)*s
        return c
    return f
def sheet(outA, outB, m, parent, bvh, lift=.012, rings=8):
    """thin face patch dropped onto a surface from the front; two shapes (Basis, 'b')"""
    n = len(outA)
    def pts(o):
        cx = sum(p[0] for p in o)/n; cz = sum(p[1] for p in o)/n; q = [(cx, cz)]+[(cx+(p[0]-cx)*k/rings, cz+(p[1]-cz)*k/rings) for k in range(1, rings+1) for p in o]; r = []
        for i, (x, z) in enumerate(q):
            h = bvh.ray_cast(Vector((x, -5, z)), Vector((0, 1, 0))); co, nn = (h[0], h[1]) if h[0] else (Vector((x, 0, z)), Vector((0, -1, 0))); r.append(co+nn*(lift if i <= (rings-1)*n else -.004))
        return r
    A, B = pts(outA), pts(outB); F = [(0, 1+i, 1+(i+1) % n) for i in range(n)]+[(1+k*n+i, 1+(k+1)*n+i, 1+(k+1)*n+(i+1) % n, 1+k*n+(i+1) % n) for k in range(rings-1) for i in range(n)]
    me = bpy.data.meshes.new('p'); me.from_pydata(A, [], F); o = bpy.data.objects.new('p', me); COL.objects.link(o); smooth(o); me.materials.append(m); o.parent = parent; o.shape_key_add(name='Basis'); kb = o.shape_key_add(name='b')
    for i, p in enumerate(B): kb.data[i].co = p
    return o
def smile(cx, cz, w, top, bot, n=48):
    X = [-1+2*i/(n//2-1) for i in range(n//2)]; return [(cx+x*w, cz-top*(1-x*x)) for x in X]+[(cx-x*w, cz-bot*(1-x*x)**.55-.012) for x in X]
# ---------------------------------------------------------------- light + camera (same rig as the planets)
def area(loc, size, power, col): d = bpy.data.lights.new('l', 'AREA'); d.energy = power; d.size = size; d.color = lin(col)[:3]; o = bpy.data.objects.new('l', d); COL.objects.link(o); o.location = loc; o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-3.2, -5.5, 4.5), 3.4, 560, '#fff6ea'); area((3.5, -5.5, .3), 4, 170, '#e6ecff'); area((4.2, 3.2, 2.2), 2.2, 480, '#6fd0ff'); area((-4.2, 3.2, .2), 2.2, 420, '#ffc05a')
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs[0].default_value = (.6, .62, .75, 1); bg.inputs[1].default_value = .34
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); COL.objects.link(cam); S.camera = cam; D = 14; cam.location = (0, -D, 0); cam.rotation_euler = (math.pi/2, 0, 0); cd.sensor_width = 36; cd.lens = 36*D/FRAME
r = S.render; r.engine = 'CYCLES'; r.film_transparent = True; r.resolution_x = r.resolution_y = a.size; r.use_persistent_data = False; cy = S.cycles; cy.samples = a.spp; cy.use_denoising = True; cy.max_bounces = 3; cy.diffuse_bounces = 1; cy.glossy_bounces = 2; cy.transparent_max_bounces = 6; cy.caustics_reflective = False; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .05
S.view_settings.view_transform = 'Standard'; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.image_settings.compression = 20; os.makedirs(a.out, exist_ok=True)

def run(name, apply, still=False):
    fr = [int(x) for x in a.frames.split(',')] if a.frames else list(range(N))
    if still: fr = [0]
    elif a.part: k_, n_ = map(int, a.part.split('/')); fr = fr[k_::n_]
    for f in fr:
        fn = f'{a.out}/{name}-{a.move}-{f:03d}.png'
        if os.path.exists(fn): continue
        t = time.time(); still or apply(f); r.filepath = fn; bpy.ops.render.render(write_still=True); print(f'DONE {name} {a.move} {f} {time.time()-t:.1f}s', flush=True)
def ss(x): x = max(0, min(1, x)); return x*x*(3-2*x)
