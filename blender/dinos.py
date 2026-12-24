"""Dino cast: original chibi 3D dinosaurs, transparent beat-locked loops (4 beats; float 8).
python3 dinos.py --char rex --move stomp [--frames 0,10] [--size 720] [--spp 20] [--n 144] [--part 0/2] --out DIR
moves: stomp spin clap roar float | eggfull eggbot eggtop (stills)"""
import bpy, math, argparse, os, time, random
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
TAU = math.tau
ap = argparse.ArgumentParser()
ap.add_argument('--char'); ap.add_argument('--move', default='stomp'); ap.add_argument('--frames', default=''); ap.add_argument('--size', type=int, default=720)
ap.add_argument('--spp', type=int, default=20); ap.add_argument('--n', type=int, default=144); ap.add_argument('--part', default=''); ap.add_argument('--out', default='/tmp/di')
a = ap.parse_args(); N = a.n; FRAME = 3.7; EGG = a.move.startswith('egg')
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
# ---------------------------------------------------------------- cast
DARK = mat('ink', '#0d0a18', rough=.22, coat=.45, sss=0); WHITE = mat('spark', '#ffffff', emit=1, sss=0); TONGUE = mat('tongue', '#ff6f7d'); SK = mat('skin')
C = {
 'rex':    dict(base='#35c948', dark='#12963a', belly='#d9f58a', mark='stripes', eye=(.36, .74, 1.0), mouth=(.40, .30), egg='#35c948'),
 'trike':  dict(base='#2f86ff', dark='#1657d0', belly='#bfe4ff', mark='spots', eye=(.35, .66, .95), mouth=(.34, .27), egg='#2f86ff'),
 'bronto': dict(base='#a05cff', dark='#7434dd', belly='#ecd2ff', mark='spots', eye=(.25, 1.16, .74), mouth=(.93, .21), egg='#a05cff'),
 'stego':  dict(base='#ff8a26', dark='#e0601a', belly='#ffe3a3', mark='spots', eye=(.35, .70, 1.0), mouth=(.38, .27), egg='#ff8a26'),
 'anky':   dict(base='#14c7bd', dark='#0c938f', belly='#d5fff0', mark=None, eye=(.36, .62, 1.0), mouth=(.32, .28), egg='#14c7bd'),
 'para':   dict(base='#ff5fa6', dark='#dd3585', belly='#ffd9e8', mark='stripes', eye=(.36, .74, 1.0), mouth=(.40, .32), egg='#ff5fa6'),
}[a.char]; c = a.char; BR = c == 'bronto'; FEET = -1.40
root = empty(None, (0, 0, FEET)); body = empty(root, (0, 0, -FEET)); Z0, Z1 = ((-.15, .92) if BR else (-.20, .08)); head = empty(body)
pnt = paint(C['base'], C['dark'], C['belly'], C['mark'])
if not EGG:
    bshape = [((0, 0, -.62), (.60, .54, .64)), ((0, .05, -.86), (.64, .56, .44))]+([] if BR else [((0, .02, -.06), (.36, .34, .26))])
    if BR: bshape += chain([(0, .05, -.35, .42), (0, .06, .10, .27), (0, .03, .55, .22), (0, -.02, 1.0, .21)])
    torso = skin(bshape, pnt, SK, body); nT = len(torso.data.vertices); VT = np.empty(nT*3); torso.data.vertices.foreach_get('co', VT); VT = VT.reshape(-1, 3)
    H = {'rex': [((0, 0, .60), (.78, .68, .60)), ((0, -.46, .36), (.56, .44, .34))], 'trike': [((0, -.05, .55), (.76, .66, .58)), ((0, -.55, .30), (.42, .38, .32))],
         'bronto': [((0, -.10, 1.10), (.50, .46, .40)), ((0, -.42, .97), (.38, .32, .25))], 'stego': [((0, 0, .56), (.74, .66, .58)), ((0, -.46, .33), (.46, .40, .30))],
         'anky': [((0, 0, .50), (.86, .70, .54)), ((0, -.46, .28), (.56, .38, .30))], 'para': [((0, 0, .60), (.72, .64, .58)), ((0, -.52, .36), (.60, .36, .24))]}[c]
    sk = skin(H, paint(C['base'], C['dark'], None, C['mark']), SK, head); dg = bpy.context.evaluated_depsgraph_get(); bvh = BVHTree.FromPolygons([v.co.copy() for v in sk.data.vertices], [tuple(p.vertices) for p in sk.data.polygons])
    # face
    ex, ez, es = C['eye']; eyes = []; lids = []; ck = mat('cheek', C['dark'], rough=.35); ck.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .55
    for sx in (-1, 1):
        h = bvh.ray_cast(Vector((sx*ex, -5, ez)), Vector((0, 1, 0))); g = empty(head, h[0]+Vector((0, .015, 0))); nrm = h[1]; g.rotation_euler = Euler((-math.asin(max(-1, min(1, nrm.z)))*.6, 0, math.atan2(nrm.x, -nrm.y)*.8))
        eyes += [ball(DARK, (0, 0, 0), (.165*es, .06, .225*es), g), ball(WHITE, (-.042*es, -.052, .088*es), (.060*es, .013, .068*es), g, seg=20), ball(WHITE, (.055*es, -.050, -.088*es), (.030*es, .010, .032*es), g, seg=14)]
        X = [-1+2*i/23 for i in range(24)]; arc = lambda s: [(sx*ex+x*.20*es, ez-.05+.12*es*(1-x*x)+s*.022*math.sqrt(max(0, 1-x*x))+s*.002) for x in X]; o = arc(1)+arc(-1)[::-1]; lids.append(sheet(o, o, DARK, head, bvh, .02, 3))
        cx, cz = sx*(ex+.20*es), ez-.31*es; o = [(cx+.10*es*math.cos(TAU*i/32), cz+.068*es*math.sin(TAU*i/32)) for i in range(32)]; sheet(o, o, ck, head, bvh, .008, 4)
    mz, mw = C['mouth']; mo = sheet(smile(0, mz, mw*.82, .07, .105), smile(0, mz+.02, mw, .03, .30 if not BR else .22), DARK, head, bvh)
    d = .245 if not BR else .175; tg = sheet([(x*.4, mz-.09+y*.02) for x, y in smile(0, 0, mw, 0, .05)], [(x, y) for x, y in smile(0, mz-d+.06, mw*.55, -.045, .075)], TONGUE, head, bvh, .02, 5)
    for sx in (-1, 1): h = bvh.ray_cast(Vector((sx*.10, -5, mz+.125)), Vector((0, 1, 0))); ball(ck, h[0], (.030, .02, .024), head, seg=16)
    if c == 'rex':     # two soft baby teeth + back ridge
        tw = mat('tooth', '#ffffff', sss=0)
        teeth = [ball(tw, bvh.ray_cast(Vector((sx*.15, -5, mz-.03)), Vector((0, 1, 0)))[0]+Vector((0, -.015, -.015)), (.045, .03, .055), head, seg=20) for sx in (-1, 1)]
        rm = mat('ridge', '#ffd21f'); [ball(rm, (0, y, z), (.07, .15, .15*s), head) for y, z, s in ((-.18, 1.17, .8), (.08, 1.22, 1.05), (.36, 1.10, 1.0), (.58, .86, .9))]
    if c == 'trike':
        fm = mat('frill', '#ff9ac6'); fk = mat('horn', '#ffd84a'); ball(fm, (0, .22, .80), (1.0, .13, .76), head, seg=72); ball(mat('frill2', '#ff6fae'), (0, .13, .80), (.84, .13, .62), head, seg=64)
        for i in range(11): t = -.35+(math.pi+.70)*i/10; ball(fk, (1.0*math.cos(t), .22, .80+.76*math.sin(t)), .105, head, seg=24)
        for p in ([(-.33, -.40, 1.00, .115), (-.40, -.62, 1.22, .085), (-.42, -.70, 1.46, .05)], [(.33, -.40, 1.00, .115), (.40, -.62, 1.22, .085), (.42, -.70, 1.46, .05)], [(0, -.86, .44, .09), (0, -.96, .58, .065), (0, -.98, .70, .04)]):
            skin(chain(p), lambda V: np.repeat(L3('#ffd84a')[None], len(V), 0), SK, head, .02, 4)
    if c == 'stego':
        pm, p2 = mat('plate', '#ffd21f'), mat('plate2', '#35d0c0')
        for i, (x, y, z, s, r) in enumerate([(-.17, -.20, 1.16, .20, -.25), (.17, -.05, 1.22, .24, .25), (-.24, .15, 1.24, .30, -.35), (.26, .30, 1.16, .32, .4), (-.52, .30, 1.0, .30, -.75), (.56, .36, .88, .28, .85), (-.74, .34, .62, .26, -1.2), (.76, .36, .52, .24, 1.3)]):
            o = skin([((0, 0, t*s*1.25), ((1-t)*s*.62+.05,)*3) for t in np.linspace(0, 1, 9)], lambda V, h=('#ffd21f' if i % 2 else '#35d0c0'): np.repeat(L3(h)[None], len(V), 0), SK, head, .022, 5); o.location = (x*.92, y, z-.10); o.rotation_euler = (0, r, 0); o.scale = (1, .38, 1)
    if c == 'anky':
        sm = mat('spike', '#8a5bff'); s2 = mat('knob', '#ffd21f')
        for i in range(5):
            for j in range(3): x = (i-2)*.30; y = .02+j*.27; z = .50+.54*math.sqrt(max(0, 1-(x/.86)**2-(y/.72)**2)); ball(s2 if (i+j) % 2 else sm, (x, y, z), (.105, .105, .115), head, seg=24) if (x/.86)**2+(y/.72)**2 < .93 else 0
        for sx in (-1, 1):
            for x, y, z, r in ((.86, .05, .72, .9), (.93, .10, .42, 1.55)): o = ball(sm, (sx*x, y, z), (.11, .11, .20), head, rot=(0, sx*r, 0), seg=24)
    if c == 'para': skin(chain([(-.02, -.10, .98, .27), (.10, .10, 1.24, .25), (.32, .30, 1.40, .215), (.60, .46, 1.44, .175)]), lambda V: np.where(np.sin(V[:, 0:1]*17+1) > .1, L3('#ffd21f'), L3('#ff8d3a')), SK, head, .022, 5)
    if BR: hm = mat('spotb', '#ffd21f'); [ball(hm, (x, -.02, z), .075, head, seg=20) for x, z in ((-.17, 1.47), (0, 1.52), (.17, 1.47))]
    # tail, curling out to the side so it reads from the front
    tl = 1 if c != 'anky' else .92; tail = skin(chain([(0, .30, -.92, .36), (.42, .52, -1.0, .25), (.90, .50, -.92, .18), (1.24*tl, .42, -.68, .125), (1.38*tl, .36, -.36, .065)]), paint(C['base'], C['dark'], None, C['mark']), SK, body, .028)
    VL = np.empty(len(tail.data.vertices)*3); tail.data.vertices.foreach_get('co', VL); VL = VL.reshape(-1, 3); tp = empty(body)
    if c == 'anky': [ball(mat('club', '#8a5bff'), (1.27+dx, .36, -.32), (.17, .15, .16), tp) for dx in (-.09, .12)]
    if c == 'stego': [ball(mat('plate', '#ffd21f'), p, (.05, .05, .15), tp, rot=(0, r, 0), seg=20) for p, r in (((1.24, .37, -.40), -.9), ((1.52, .37, -.42), .9))]
    # arms + feet
    arms = []; feet = []; nm = mat('nail', '#fff4d6'); lm = mat('limb', C['base']); short = c == 'rex'
    for sx in (-1, 1):
        s = empty(body, (sx*.50, -.22, -.34 if not BR else -.38)); L = .30 if short else .40; skin(chain([(0, 0, 0, .15), (sx*L*.5, -.08, -.10, .125), (sx*L, -.14, -.14, .14)]), lambda V: np.repeat(L3(C['base'])[None], len(V), 0), SK, s, .024, 4); [ball(nm, (sx*L+dx, -.255, -.17+dz), (.032, .03, .036), s, seg=14) for dx, dz in ((-.06, .0), (0, -.03), (.06, .0))]; arms.append(s)
        f = empty(body, (sx*.34, -.08, FEET+.20)); ball(lm, (0, 0, 0), (.27, .36, .205), f); ball(lm, (0, .04, .16), (.22, .24, .25), f); [ball(nm, (dx, -.315+abs(dx)*.25, -.05), (.052, .05, .055), f, seg=16) for dx in (-.13, 0, .13)]; feet.append(f)
def egg_mesh(kind):
    """egg cut by a soft zigzag; full = closed shell"""
    n, m_ = 288, 150; me = bpy.data.meshes.new('egg'); V = []; F = []
    prof = lambda t: (math.sin(math.pi*t)**.92*(.86-.13*math.cos(math.pi*(1-t))*-1*0-.10*(t-.5)*2), -1.12*math.cos(math.pi*t))
    cut = lambda ang: .56+.045*(abs(((ang/TAU*9) % 1)*2-1)*2-1)
    for i in range(m_+1):
        for j in range(n):
            an = TAU*j/n; k = i/m_; k = k if kind == 'full' else (k*cut(an) if kind == 'bot' else cut(an)+k*(1-cut(an))); r, z = prof(max(.0001, min(.9999, k))); V.append((r*math.sin(an), -r*math.cos(an), z-.28))
    F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(m_) for j in range(n)]; me.from_pydata(V, [], F); o = bpy.data.objects.new('egg', me); COL.objects.link(o); smooth(o); P = np.array(V); rs = np.random.default_rng(3); col = np.repeat(L3('#fff6e2')[None], len(P), 0)
    for q in rs.normal(size=(44, 3)): q = q/np.linalg.norm(q)*np.array([.84, .84, 1.12])-[0, 0, .28]; s = 1-step(np.linalg.norm(P-q, axis=1), rs.uniform(.10, .21), .03); col = col*(1-s)+L3(C['egg'])*s
    at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[col, np.ones(len(P))].ravel()); me.materials.append(SK); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .05; s.offset = -1; o.parent = body
if EGG: egg_mesh(a.move[3:])
# ---------------------------------------------------------------- moves
def ss(x): x = max(0, min(1, x)); return x*x*(3-2*x)
def pose(m, p):
    b = p*4; P = dict(yaw=0, tilt=0, sq=0, bend=0, nod=0, smile=.5, shut=0, la=0, ra=0, lf=0, rf=0, clap=0, tail=math.sin(TAU*2*p)); st = lambda x: max(0, math.sin(TAU*x))**1.0
    if m == 'stomp':      # heavy side-to-side stomp: weight on one foot, the other lifts; lands on beats
        s = math.sin(TAU*p); P.update(tilt=.13*s, bend=.20*math.sin(TAU*p-.45), yaw=.34*math.sin(TAU*p-.3), sq=.055*math.cos(TAU*2*p+math.pi)*-1, smile=.55+.45*math.cos(2*TAU*p), la=.95*st(p), ra=.95*st(p+.5), lf=st(p), rf=st(p+.5), nod=.06*math.sin(2*TAU*p), shut=1 if .70 < p < .79 else 0)
    if m == 'spin':
        w = ss(p/.16)*(1-ss((p-.16)/.12)); go = ss((p-.16)/.50); q = max(0, p-.62)/.38; ov = math.sin(TAU*q)*math.exp(-3.2*q)*(1-ss((p-.85)/.15)); o = math.sin(math.pi*go)
        P.update(yaw=-.5*w+TAU*go+.25*ov, sq=-.12*w+.08*o+.09*ov, bend=.12*math.sin(TAU*go)-.10*ov, smile=.35+.65*ss((p-.2)/.3)*(1-ss((p-.85)/.15)), shut=1 if .08 < p < .19 else 0, la=1.1*o-.2*w, ra=1.1*o-.2*w, lf=.5*o, rf=.5*o, tail=-1.6*o+1.2*ov)
    if m == 'clap':       # hop on every beat, clap on 2 and 4
        q = (b % 2)/2; k = math.exp(-((q-.5)/.13)**2); h = abs(math.sin(math.pi*b)); P.update(sq=.09*(h-.45), bend=.10*math.sin(TAU*p), yaw=.16*math.sin(TAU*p), tilt=.05*math.sin(TAU*p), clap=k, smile=.35+.65*k, shut=1 if .43 < q < .66 else 0, lf=.35*h, rf=.35*h, nod=-.10*h, la=.25, ra=.25)
    if m == 'roar':       # breathe in... happy roar on beat 3, wiggle, settle
        i_ = ss(p/.36)*(1-ss((p-.40)/.10)); r = ss((p-.42)/.08)*(1-ss((p-.80)/.16)); wg = r*math.sin(TAU*8*p)
        P.update(sq=-.10*i_+.10*r, nod=.22*i_-.30*r, smile=.15*(1-i_)+1.45*r+.25*(1-r)*(1-i_), shut=1 if .52 < p < .76 else 0, la=1.35*r-.3*i_, ra=1.35*r-.3*i_, tilt=.022*wg, bend=.05*wg, tail=math.sin(TAU*2*p)*(1-r)+1.4*wg)
    if m == 'float':
        P.update(tilt=.05*math.sin(TAU*p), bend=.16*math.sin(TAU*p-.5), sq=.03*math.sin(2*TAU*p), nod=.10+.06*math.sin(2*TAU*p), smile=.10+.08*math.sin(TAU*p), shut=1 if (.30 < p < .86 or .10 < p < .13) else 0, tail=.5*math.sin(TAU*p))
    return P
def bend(V, A):
    """curve everything above Z0 sideways; rigid beyond Z1"""
    if abs(A) < 1e-4: return V
    L = Z1-Z0; t = np.clip((V[:, 2]-Z0)/L, 0, 1); f = A*t; x = L*(1-np.cos(f))/A; z = Z0+L*np.sin(f)/A; e = np.maximum(0, V[:, 2]-Z1); O = V.copy(); dn = np.minimum(0, V[:, 2]-Z0); O[:, 0] = x+V[:, 0]*np.cos(f)+e*np.sin(f); O[:, 2] = z-V[:, 0]*np.sin(f)+e*np.cos(f)+dn; return O
def setv(o, V): o.data.vertices.foreach_set('co', V.ravel()); o.data.update()
def apply(f):
    p = (f % N)/N; P = pose(a.move, p); L = pose(a.move, (p-.06) % 1); s = P['sq']; K = .92 if BR else 1; root.scale = (K*(1-s*.5), K*(1-s*.5), K*(1+s)); root.rotation_euler = Euler((0, P['tilt'], 0)); body.rotation_euler = Euler((0, 0, P['yaw']))
    A = P['bend']*(1.5 if BR else 1); setv(torso, bend(VT, A)); q = bend(np.array([[0, 0, Z1], [0, 0, Z1+1.]]), A); head.matrix_basis = Matrix.Translation(Vector(q[0])+Vector((0, 0, 0 if BR else -.13))) @ Euler((P['nod'], A, 0)).to_matrix().to_4x4() @ Matrix.Translation(Vector((0, 0, -Z1)))
    w = .22*L['tail']; T = VL.copy(); k = np.clip((VL[:, 0]-.15)/1.0, 0, 1)**1.3; an = -w*k*1.6; dx, dz = VL[:, 0]-.2, VL[:, 2]+.95; T[:, 0] = .2+dx*np.cos(an)+dz*np.sin(an); T[:, 2] = -.95-dx*np.sin(an)+dz*np.cos(an); setv(tail, T)
    e = -w*1.6; tp.matrix_basis = Matrix.Translation((.2, 0, -.95)) @ Euler((0, e, 0)).to_matrix().to_4x4() @ Matrix.Translation((-.2, 0, .95))
    for o in eyes: o.hide_render = bool(P['shut'])
    for o in lids: o.hide_render = not P['shut']
    mo.data.shape_keys.key_blocks['b'].slider_max = 2; mo.data.shape_keys.key_blocks['b'].value = P['smile']; tg.data.shape_keys.key_blocks['b'].slider_max = 2; tg.data.shape_keys.key_blocks['b'].value = min(1.25, P['smile']); tg.hide_render = P['smile'] < .4
    if c == 'rex': [setattr(o, 'hide_render', P['smile'] < .35) for o in teeth]
    for o, sx, u, k in ((arms[0], -1, P['la'], P['clap']), (arms[1], 1, P['ra'], P['clap'])): o.rotation_euler = Euler((-.75*k, -sx*(u*1.0-.15)*(1-k)-sx*.25*k, sx*-1.95*k*(1 if c != 'rex' else .95)))
    for o, sx, u in ((feet[0], -1, P['lf']), (feet[1], 1, P['rf'])): o.location = (sx*.34, -.08-.10*u, FEET+.20+.24*u); o.rotation_euler = Euler((-.35*u, 0, 0))
# ---------------------------------------------------------------- light + camera (same rig as the planets)
def area(loc, size, power, col): d = bpy.data.lights.new('l', 'AREA'); d.energy = power; d.size = size; d.color = lin(col)[:3]; o = bpy.data.objects.new('l', d); COL.objects.link(o); o.location = loc; o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-3.2, -5.5, 4.5), 3.4, 560, '#fff6ea'); area((3.5, -5.5, .3), 4, 170, '#e6ecff'); area((4.2, 3.2, 2.2), 2.2, 480, '#6fd0ff'); area((-4.2, 3.2, .2), 2.2, 420, '#ffc05a')
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs[0].default_value = (.6, .62, .75, 1); bg.inputs[1].default_value = .34
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); COL.objects.link(cam); S.camera = cam; D = 14; cam.location = (0, -D, 0); cam.rotation_euler = (math.pi/2, 0, 0); cd.sensor_width = 36; cd.lens = 36*D/FRAME
r = S.render; r.engine = 'CYCLES'; r.film_transparent = True; r.resolution_x = r.resolution_y = a.size; r.use_persistent_data = False; cy = S.cycles; cy.samples = a.spp; cy.use_denoising = True; cy.max_bounces = 3; cy.diffuse_bounces = 1; cy.glossy_bounces = 2; cy.transparent_max_bounces = 6; cy.caustics_reflective = False; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .05
S.view_settings.view_transform = 'Standard'; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.image_settings.compression = 20; os.makedirs(a.out, exist_ok=True)
fr = [int(x) for x in a.frames.split(',')] if a.frames else list(range(N))
if EGG: fr = [0]
elif a.part: k_, n_ = map(int, a.part.split('/')); fr = fr[k_::n_]
for f in fr:
    fn = f'{a.out}/{c}-{a.move}-{f:03d}.png'
    if os.path.exists(fn): continue
    t = time.time(); EGG or apply(f); r.filepath = fn; bpy.ops.render.render(write_still=True); print(f'DONE {c} {a.move} {f} {time.time()-t:.1f}s', flush=True)
