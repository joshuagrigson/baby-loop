"""Planet cast: original 3D characters, rendered as transparent, beat-locked dance loops.
usage: python3 planets.py --char sun --move sway [--frames 0-71] [--size 720] [--spp 12] --out DIR
Every move is 4 beats long (float: 8 slow beats) and loops exactly. Whole-body travel (bob / sway / orbit) is added later by the
compositor; this file does what only 3D can do: turn, tilt, squash, face acting, hands, and lagging rings/rays."""
import bpy, math, argparse, os, sys, random
from mathutils import Vector, Matrix, Euler
TAU = math.tau
ap = argparse.ArgumentParser()
ap.add_argument('--char'); ap.add_argument('--move', default='sway'); ap.add_argument('--frames', default='')
ap.add_argument('--size', type=int, default=720); ap.add_argument('--spp', type=int, default=12); ap.add_argument('--out', default='/tmp/pl')
ap.add_argument('--n', type=int, default=144, help='frames in the loop'); ap.add_argument('--part', default='', help='k/n: render only this slice')
a = ap.parse_args()
N = a.n
FRAME = 3.7                      # world units across the square frame
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple((x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4) for x in c) + (1,)

def mat(name, col, rough=.28, coat=.7, emit=0, sss=.12, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08
    b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.25, .12, .08)
    if tex: out = tex(nt); nt.links.new(out, b.inputs['Base Color']); 
    else: b.inputs['Base Color'].default_value = lin(col)
    if emit:
        b.inputs['Emission Strength'].default_value = emit
        if tex: nt.links.new(out, b.inputs['Emission Color'])
        else: b.inputs['Emission Color'].default_value = lin(col)
    return m

def ramp(nt, fac, stops, interp='EASE'):
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = interp
    e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for el, (p, c) in zip(e, stops): el.position = p; el.color = lin(c)
    nt.links.new(fac, r.inputs['Fac']); return r.outputs['Color']

def coords(nt): return nt.nodes.new('ShaderNodeTexCoord').outputs['Object']

def noise(nt, vec, scale, detail=2, dist=0):
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Distortion'].default_value = dist
    nt.links.new(vec, n.inputs['Vector']); return n.outputs['Fac']

def bands(stops, wob=.12, scale=1.6):
    """horizontal gas-giant stripes with a gentle wavy edge"""
    def f(nt):
        v = coords(nt); s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, s.inputs[0])
        n = noise(nt, v, scale, 1)
        ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; nt.links.new(n, ma.inputs[0]); ma.inputs[1].default_value = wob*2; ma.inputs[2].default_value = .5 - wob
        mz = nt.nodes.new('ShaderNodeMath'); mz.operation = 'MULTIPLY_ADD'; nt.links.new(s.outputs['Z'], mz.inputs[0]); mz.inputs[1].default_value = .5; nt.links.new(ma.outputs[0], mz.inputs[2])
        return ramp(nt, mz.outputs[0], stops)
    return f

def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
    return o
def sphere(name, m, r=1, loc=(0,0,0), sc=(1,1,1), parent=None, seg=64):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg//2, radius=r, location=loc); o = bpy.context.object
    o.name = name; o.scale = sc; smooth(o); o.data.materials.append(m); o.parent = parent; return o
def empty(name, parent=None):
    o = bpy.data.objects.new(name, None); S.collection.objects.link(o); o.parent = parent; return o

def on_ball(u, v, r):
    """face coords (u right, v up, radians) -> point on the ball, front is -Y"""
    return Vector((math.sin(u)*math.cos(v), -math.cos(u)*math.cos(v), math.sin(v)))*r

def decal(name, m, outline_a, outline_b, r, parent, rings=10):
    """thin patch hugging the ball with two shapes: Basis=outline_a, key 'b'=outline_b. outlines: lists of (u,v), same length"""
    n = len(outline_a)
    def pts(o):
        cu = sum(p[0] for p in o)/n; cv = sum(p[1] for p in o)/n; out = [on_ball(cu, cv, r)]
        for k in range(1, rings+1):
            f = k/rings; lift = r*(1 if k < rings else .985)
            out += [on_ball(cu+(p[0]-cu)*f, cv+(p[1]-cv)*f, lift) for p in o]
        return out
    A, B = pts(outline_a), pts(outline_b)
    faces = [(0, 1+i, 1+(i+1) % n) for i in range(n)]
    for k in range(rings-1):
        for i in range(n):
            j = (i+1) % n; faces.append((1+k*n+i, 1+(k+1)*n+i, 1+(k+1)*n+j, 1+k*n+j))
    me = bpy.data.meshes.new(name); me.from_pydata(A, [], faces); o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    smooth(o); me.materials.append(m); o.parent = parent
    o.shape_key_add(name='Basis'); kb = o.shape_key_add(name='b')
    for i, p in enumerate(B): kb.data[i].co = p
    return o

def mouth_shape(w, top, bot, n=48, cv=-.2):
    """a smile: top edge curves by `top`, bottom edge by `bot` (both hang down)"""
    o = []
    for i in range(n//2): x = -1+2*i/(n//2-1); o.append((x*w, cv - top*(1-x*x)))
    for i in range(n//2): x = 1-2*i/(n//2-1); o.append((x*w*1.0, cv - bot*(1-x*x)**.75 - .012))
    return o

# ---------------------------------------------------------------- cast
DARK = mat('ink', '#0d0a18', rough=.22, coat=.45, sss=0)
WHITE = mat('spark', '#ffffff', rough=.3, emit=1.0, sss=0)
TONGUE = mat('tongue', '#ff6f7d', rough=.35)
CAST = {
 'sun':     dict(r=.92, glove='#fff3c4', cheek='#ff8a1f', tex=lambda nt: ramp(nt, noise(nt, coords(nt), 1.5, 1), [(.3, '#ffb300'), (.55, '#ffd21f'), (.8, '#ffe45c')]), emit=.35),
 'earth':   dict(r=1.0, glove='#ffffff', cheek='#0b54c9', tex=lambda nt: ramp(nt, noise(nt, coords(nt), 1.35, 3, .35), [(.0, '#1273f0'), (.515, '#1f8bff'), (.535, '#37d15a'), (.9, '#1fae47')], 'LINEAR')),
 'saturn':  dict(r=.86, glove='#fff0d6', cheek='#f08a4b', tex=bands([(.05, '#ff8a3c'), (.28, '#ffc163'), (.42, '#ff9d45'), (.58, '#ffd27a'), (.72, '#ff9d45'), (.9, '#ffb14f')], .04)),
 'jupiter': dict(r=1.04, glove='#ffe9d6', cheek='#d8483e', tex=bands([(.06, '#e2502a'), (.24, '#ffc27a'), (.38, '#ee5f30'), (.52, '#ffd59a'), (.68, '#f0692f'), (.84, '#ffbe6e')], .06, 2.2)),
 'mars':    dict(r=.84, glove='#ffd9cf', cheek='#b81f1f', tex=lambda nt: ramp(nt, noise(nt, coords(nt), 1.8, 2), [(.3, '#e5322b'), (.6, '#ff5a43'), (.85, '#ff7d5c')])),
 'neptune': dict(r=.92, glove='#e3dcff', cheek='#5a2fe0', tex=bands([(.0, '#6a35ff'), (.35, '#8f5bff'), (.55, '#5fd6ff'), (.68, '#8a55ff'), (.95, '#b48bff')], .2, 1.3)),
}
C = CAST[a.char]; R = C['r']
rnd = random.Random(7)
root = empty('root'); body = empty('body', root)          # root: tilt + squash pivot, body: turn
ball = sphere('ball', mat('skin', None, tex=C['tex'], emit=C.get('emit', 0)), R, parent=body, seg=96)

# face: tall glossy eyes, open smile with a tongue, cheeks in the planet's own deeper colour
eu, ev = .37, .13; eyes = []; lids = []; CHEEK = mat('cheek', C['cheek'], rough=.35, coat=.7); CHEEK.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .5
for sx in (-1, 1):
    h = empty('eyeh', body); p = on_ball(sx*eu, ev, R*.985); h.location = p; h.rotation_euler = Euler((-ev*-1, 0, sx*eu)); 
    e = sphere('eye', DARK, R, sc=(.178, .055, .248), parent=h, seg=48)
    h1 = sphere('hl', WHITE, R, loc=(-.045*R, -.050*R, .098*R), sc=(.064, .013, .074), parent=h, seg=24)
    h2 = sphere('hl2', WHITE, R, loc=(.060*R, -.047*R, -.095*R), sc=(.032, .010, .035), parent=h, seg=16)
    eyes.append((e, h1, h2))
    n = 48; arc = []
    for i in range(n//2): x = -1+2*i/(n//2-1); arc.append((sx*eu+x*.22, ev-.06+.13*(1-x*x)+.022*math.sqrt(max(0, 1-x*x))))
    for i in range(n//2): x = 1-2*i/(n//2-1); arc.append((sx*eu+x*.22, ev-.06+.13*(1-x*x)-.022*math.sqrt(max(0, 1-x*x))-.004))
    lids.append(decal('lid', DARK, arc, arc, R*1.012, body, 3))
    ck = [(sx*.70+.15*math.cos(TAU*i/32), -.17+.095*math.sin(TAU*i/32)) for i in range(32)]
    decal('cheek', CHEEK, ck, ck, R*1.006, body, 4)
mouth = decal('mouth', DARK, mouth_shape(.20, .085, .125, cv=-.22), mouth_shape(.25, .035, .33, cv=-.22), R*1.010, body)
tng = decal('tongue', TONGUE, [(x*.4, -.30+(y+.30)*.02) for x, y in mouth_shape(.20, .0, .06, cv=-.30)], [(x*.62, y) for x, y in mouth_shape(.25, -.055, .065, cv=-.465)], R*1.018, body, 5)

# floating mitts (no arms): a soft palm + thumb
gm = mat('glove', C['glove'], rough=.45, coat=.3)
hands = []
for sx in (-1, 1):
    h = empty('hand', root); sphere('palm', gm, .235, sc=(1, .82, 1.05), parent=h, seg=32); sphere('thumb', gm, .105, loc=(-sx*.19, -.05, .10), sc=(1, .9, 1.25), parent=h, seg=24); hands.append(h)

extras = []     # callables(t) that animate lagging parts
turn = lambda t: 0
if a.char == 'sun':
    rm = mat('ray', '#ff9d00', emit=.3); rm2 = mat('ray2', '#ffc400', emit=.35); rg = empty('rays', root)
    rays = []
    for i in range(12):
        bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=.21, radius2=.10, depth=.34); o = bpy.context.object
        bv = o.modifiers.new('b', 'BEVEL'); bv.width = .085; bv.segments = 8; bv.limit_method = 'ANGLE'
        smooth(o); o.data.materials.append(rm if i % 2 else rm2); o.parent = rg; rays.append(o)
    def fx(k):
        for i, o in enumerate(rays):
            an = TAU*i/12 + k['roll_lag']*.8; L = 1 + .26*math.sin(TAU*(2*k['p'] - i/6)) ; d = R + .10 + .10*L
            o.location = (math.sin(an)*d, .12, math.cos(an)*d); o.rotation_euler = (0, an, 0); o.scale = (1, 1, L)
    extras.append(fx)
if a.char == 'saturn':
    def ringmesh(r0, r1, th, m):
        bpy.ops.mesh.primitive_torus_add(major_radius=(r0+r1)/2, minor_radius=(r1-r0)/2, major_segments=128, minor_segments=24); o = bpy.context.object
        o.scale = (1, 1, th/((r1-r0)/2)); smooth(o); o.data.materials.append(m); return o
    rg = empty('ring', root); rg.location = (0, 0, -.10)
    ringmesh(1.12, 1.34, .035, mat('ring1', '#6fe3e1')).parent = rg; ringmesh(1.37, 1.62, .035, mat('ring2', '#ff7fb2')).parent = rg
    extras.append(lambda k: setattr(rg, 'rotation_euler', Euler((.56 + .11*math.sin(TAU*(2*k['p'])-1.1), .16 + k['roll_lag']*1.5, 0))))
if a.char == 'jupiter':
    spot = [(1.05+.24*math.cos(TAU*i/48), -.42+.14*math.sin(TAU*i/48)) for i in range(48)]
    s2 = [(1.05+.14*math.cos(TAU*i/48), -.42+.075*math.sin(TAU*i/48)) for i in range(48)]
    decal('spot', mat('spot', '#e23b2e'), spot, spot, R*1.004, body, 8); decal('spot2', mat('spot2', '#ff8f70'), s2, s2, R*1.010, body, 6)
if a.char == 'mars':
    cm = mat('crater', '#b9201d', rough=.5); cr = mat('rim', '#ff8a6b')
    for u, v, q in [(-.95, .55, .17), (.98, .5, .13), (.15, .95, .15), (-1.25, -.35, .13), (1.2, -.35, .19), (2.4, .2, .24), (-2.5, .1, .2), (3.1, .6, .17), (2.9, -.5, .22), (-1.9, .75, .15), (1.8, .8, .12), (-.25, -.95, .16), (.55, -1.0, .10)]:
        for rad, m, rr in ((q*1.28, cr, 1.004), (q, cm, 1.010)):
            c0 = on_ball(u, v, 1); t1 = c0.orthogonal().normalized(); t2 = c0.cross(t1)
            n = 32; vs = [c0*R*rr] + [((c0 + (t1*math.cos(TAU*i/n)+t2*math.sin(TAU*i/n))*math.tan(rad*f)).normalized()*R*(rr if f < 1 else .99)) for f in (.5, .94, 1) for i in range(n)]
            fs = [(0, 1+i, 1+(i+1) % n) for i in range(n)] + [(1+k*n+i, 1+(k+1)*n+i, 1+(k+1)*n+(i+1) % n, 1+k*n+(i+1) % n) for k in (0, 1) for i in range(n)]
            me = bpy.data.meshes.new('cr'); me.from_pydata(vs, [], fs); o = bpy.data.objects.new('cr', me); S.collection.objects.link(o); smooth(o); me.materials.append(m); o.parent = body
if a.char == 'earth':
    og = empty('orbit', root); moon = sphere('moon', mat('moon', '#f4f1ff', rough=.5), .17, parent=og, seg=40)
    cl = mat('cloud', '#ffffff', rough=.6, coat=.2)
    for u, v, q in [(-1.0, .62, .17), (1.15, .60, .16), (2.7, -.1, .16), (-2.3, .35, .14)]:
        for du, dv, k in ((-.15, 0, .8), (0, .05, 1.1), (.16, 0, .85)): sphere('cl', cl, q*k, loc=on_ball(u+du, v+dv, R*1.0), parent=body, seg=24)
    def fx(k):
        an = TAU*k['p'] + .6; moon.location = (math.cos(an)*1.42, math.sin(an)*1.42, .28*math.sin(an+.8))
    extras.append(fx)
if a.char == 'neptune':
    rm = mat('curl', '#7be3ff'); tufts = []
    for i in range(5): tufts.append(sphere('tuft', rm if i % 2 == 0 else mat('curl2', '#b48bff'), .20*(1-.12*i), parent=root, seg=32))
    def fx(k):
        x, z = 0, R*.93
        for i, o in enumerate(tufts):
            bend = .42*i - .25 + k['roll_lag']*1.5*(i/2.2) + .10*math.sin(TAU*2*k['p'] - i*.7)
            o.location = (x, .02, z); x += math.sin(bend)*.15; z += math.cos(bend)*.14*(1-.07*i)
    extras.append(fx)

# ---------------------------------------------------------------- moves (p = 0..1 over 4 beats)
def ss(x): x = max(0, min(1, x)); return x*x*(3-2*x)
def beat_hit(b, k=5): f = b % 1; return math.exp(-k*f) * (1 if f < .93 else 1) 
def pulse(b): return .5+.5*math.cos(TAU*b)
def pose(move, p):
    b = p*4; P = dict(yaw=0, roll=0, pitch=0, sq=0, smile=.5, shut=0, lh=(0, 0, 0), rh=(0, 0, 0))
    if move == 'sway':        # measured grammar: side-to-side once per 4 beats, dip on every beat pair
        s = math.sin(TAU*p); P['yaw'] = .62*math.sin(TAU*p-.35); P['roll'] = .24*s
        P['sq'] = .075*math.cos(TAU*2*p*1.0) ; P['pitch'] = .10*math.cos(TAU*2*p)
        P['smile'] = .55+.45*math.cos(TAU*2*p-.4)
        up = lambda q: (0, 0, .34*math.sin(TAU*q))
        P['lh'] = up(p+.0); P['rh'] = up(p+.5)
        P['shut'] = 1 if .70 < p < .80 else 0
    if move == 'spin':        # wind up, whip round once, overshoot, settle with a hop
        x = b/4; w = ss(x/.16)*(1-ss((x-.16)/.12)); go = ss((x-.16)/.50)
        ov = math.sin(TAU*max(0, x-.62)/.38*1.0)*math.exp(-3.2*max(0, x-.62)/.38)*(1 if x > .62 else 0)*(1-ss((x-.85)/.15))
        P['yaw'] = -.55*w + TAU*go + .28*ov; P['roll'] = -.14*w + .10*math.sin(TAU*go) - .12*ov
        P['sq'] = -.12*w + .10*math.sin(math.pi*go) + .10*ov; P['smile'] = .35 + .65*ss((x-.2)/.3)*(1-ss((x-.85)/.15))
        P['shut'] = 1 if .08 < x < .19 else 0
        out = math.sin(math.pi*go); P['lh'] = (-.18*out, 0, .42*out-.12*w); P['rh'] = (.18*out, 0, .42*out-.12*w)
    if move == 'clap':        # bounce on every beat, clap on 2 and 4, happy eyes on the clap
        P['sq'] = .07*math.cos(TAU*b); P['pitch'] = .09*math.cos(TAU*b); P['roll'] = .13*math.sin(TAU*p); P['yaw'] = .22*math.sin(TAU*p)
        q = (b % 2)/2; c = math.exp(-((q-.5)/.13)**2); P['clap'] = c; P['smile'] = .35+.65*c; P['shut'] = 1 if .43 < q < .66 else 0
    if move == 'float':       # wind-down: drifting, eyes slowly close, one long breath per half loop
        P['yaw'] = .22*math.sin(TAU*p); P['roll'] = .10*math.sin(TAU*p-.6); P['sq'] = .035*math.sin(TAU*2*p); P['pitch'] = .04*math.sin(TAU*2*p)
        P['smile'] = .12+.10*math.sin(TAU*p); P['shut'] = 1 if (.30 < p < .86 or .10 < p < .13) else 0
        P['lh'] = (.10, 0, .10*math.sin(TAU*2*p)); P['rh'] = (-.10, 0, .10*math.sin(TAU*2*p+.5))
    return P

def apply(f, move):
    p = (f % N)/N; P = pose(move, p); L = pose(move, (p-.055) % 1)      # L = the same pose ~0.13 s ago: drives follow-through
    k = dict(p=p, roll_lag=P['roll'] - (P['roll']-L['roll'])*2.6 - (0 if move != 'spin' else .10*math.sin(TAU*p)))
    root.rotation_euler = Euler((P['pitch'], P['roll'], 0)); s = P['sq']; root.scale = (1-s*.55, 1-s*.55, 1+s)
    body.rotation_euler = Euler((0, 0, P['yaw']))
    shut = P['shut']
    for tri in eyes:
        for o in tri: o.hide_render = bool(shut)
    for l in lids: l.hide_render = not shut
    mouth.data.shape_keys.key_blocks['b'].value = P['smile']; tng.data.shape_keys.key_blocks['b'].value = P['smile']; tng.hide_render = P['smile'] < .4
    w = R+.34
    for h, sx, d in ((hands[0], -1, P['lh']), (hands[1], 1, P['rh'])):
        if a.char == 'saturn': base = Vector((sx*(R+.34), -1.25, -.62))
        else: base = Vector((sx*w, -.35, -.30))
        c = P.get('clap', 0); x = base + Vector(d)
        if c: x = x.lerp(Vector((sx*.17, -R-.42, -.46*R)), c)
        h.location = x; h.rotation_euler = Euler((0, sx*(.25+.9*d[2]) - sx*.5*c, 0))
    for e in extras: e(k)

# ---------------------------------------------------------------- light + camera
def area(loc, size, power, col):
    d = bpy.data.lights.new('l', 'AREA'); d.energy = power; d.size = size; d.color = lin(col)[:3]; o = bpy.data.objects.new('l', d); S.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector((0, 0, 0))-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-3.2, -5, 4.5), 3.2, 520, '#fff6ea'); area((3.5, -5, .5), 4, 130, '#dfe9ff')
area((4.2, 3.2, 2.2), 2.2, 520, '#58c8ff'); area((-4.2, 3.2, -.5), 2.2, 420, '#ff6ad5')
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.55, .6, .8, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .30
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); S.collection.objects.link(cam); S.camera = cam
D = 14; cam.location = (0, -D, 0); cam.rotation_euler = (math.pi/2, 0, 0); cd.sensor_width = 36; cd.lens = 36*D/FRAME
r = S.render; r.engine = 'CYCLES'; r.film_transparent = True; r.resolution_x = r.resolution_y = a.size; r.use_persistent_data = True
S.cycles.samples = a.spp; S.cycles.use_denoising = True; S.cycles.max_bounces = 3; S.cycles.diffuse_bounces = 1; S.cycles.glossy_bounces = 2; S.cycles.caustics_reflective = False
S.cycles.use_adaptive_sampling = True; S.cycles.adaptive_threshold = .05
S.view_settings.view_transform = 'Standard'; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.image_settings.compression = 20
os.makedirs(a.out, exist_ok=True)
fr = [] if a.frames else list(range(N))
for part in filter(None, a.frames.split(',')):
    if '-' in part: x, y = part.split('-'); fr += range(int(x), int(y)+1)
    else: fr.append(int(part))
if a.part: k_, n_ = map(int, a.part.split('/')); fr = fr[k_::n_]
import time
for f in fr:
    fn = f'{a.out}/{a.char}-{a.move}-{f:03d}.png'
    if os.path.exists(fn): continue
    t = time.time(); apply(f, a.move); r.filepath = fn; bpy.ops.render.render(write_still=True)
    print(f'DONE {a.char} {a.move} {f} {time.time()-t:.1f}s', flush=True)
