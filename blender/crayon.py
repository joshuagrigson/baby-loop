"""Crayon cast: eight bendy crayons, transparent beat-locked loops. moves: sway spin clap boogie draw float | stills: boxfull boxbot boxtop"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import bmesh
c = a.char; FEET = -1.30; STILL = a.move.startswith('box')
root = empty(None, (0, 0, FEET)); body = empty(root, (0, 0, -FEET))
RM = mat('body', '#ffffff'); flat = lambda h: (lambda V: np.repeat(L3(h)[None], len(V), 0))
def setv(o, V): o.data.vertices.foreach_set('co', V.ravel()); o.data.update()
class Sweep:
    """soft slab: rounded cross-section swept along a line; set() rebuilds it every frame so it can flop"""
    def __init__(s, w, h, L, colour, n=70, m=36, taper=lambda t: 1.):
        s.n, s.m, s.w, s.h, s.L, s.tp = n, m, w, h, L, taper; F = [(i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j) for i in range(n-1) for j in range(m)]; me = bpy.data.meshes.new('sw'); me.from_pydata([(0, 0, 0)]*(n*m), [], F); s.o = bpy.data.objects.new('sw', me); COL.objects.link(s.o); s.o.parent = body; smooth(s.o)
        T, A = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, TAU, m, endpoint=False), indexing='ij'); C = np.array(colour(T.ravel(), np.sin(A).ravel(), np.cos(A).ravel())); at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[C, np.ones(len(C))].ravel()); me.materials.append(SK); s.T, s.A = T, A
    def set(s, line):
        """line(t in -1..1) -> x, z"""
        t = np.linspace(-1, 1, s.n); x, z = line(t); dx, dz = np.gradient(x), np.gradient(z); q = np.hypot(dx, dz)+1e-9; nx, nz = -dz/q, dx/q; end = np.clip(1-np.abs(t)**14, 0, 1)**.5; tp = np.array([s.tp(k) for k in t])
        ca, sa = np.cos(s.A), np.sin(s.A); sq = lambda v: np.sign(v)*np.abs(v)**.55; oy = sq(ca)*s.w*(end*tp)[:, None]; on = sq(sa)*s.h*end[:, None]
        setv(s.o, np.stack([x[:, None]+nx[:, None]*on, oy+.02, z[:, None]+nz[:, None]*on], -1).reshape(-1, 3))
DARK = mat('ink', '#0d0a18', rough=.22, coat=.45, sss=0); WHITE = mat('spark', '#ffffff', emit=1, sss=0); TONGUE = mat('tongue', '#ff6f7d'); SK = mat('skin')
eyes, lids, dyn = [], [], []
def face(bvh, ex, ez, es, mz, mw, cheek, ring=None):
    global mo, tg
    ck = mat('cheek', cheek, rough=.35); ck.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .75 if ring else .6
    for sx in (-1, 1):
        h = bvh.ray_cast(Vector((sx*ex, -5, ez)), Vector((0, 1, 0))); g = empty(body, h[0]+Vector((0, .012, 0))); n = h[1]; g.rotation_euler = Euler((-math.asin(max(-1, min(1, n.z)))*.6, 0, math.atan2(n.x, -n.y)*.8))
        if ring: eyes.append(ball(mat('ring', ring, sss=0), (0, .015, 0), (.205*es, .05, .27*es), g))
        eyes.extend([ball(DARK, (0, -.01, 0), (.165*es, .06, .225*es), g), ball(WHITE, (-.042*es, -.063, .088*es), (.060*es, .013, .068*es), g, seg=20), ball(WHITE, (.055*es, -.060, -.088*es), (.030*es, .010, .032*es), g, seg=14)])
        X = [-1+2*i/23 for i in range(24)]; arc = lambda s: [(sx*ex+x*.20*es, ez-.05+.12*es*(1-x*x)+s*.024*math.sqrt(max(0, 1-x*x))+s*.002) for x in X]; o = arc(1)+arc(-1)[::-1]; lids.append(sheet(o, o, DARK if not ring else mat('lid', ring, sss=0), body, bvh, .02, 3))
        cx, cz = sx*(ex+.23*es), ez-.31*es; o = [(cx+.11*es*math.cos(TAU*i/32), cz+.07*es*math.sin(TAU*i/32)) for i in range(32)]; sheet(o, o, ck, body, bvh, .010, 4)
    if ring: q = lambda s, d: [(x*1.22, mz+(y-mz)*1.18+d) for x, y in s]; dyn.append(sheet(q(smile(0, mz, mw*.82, .07, .125), .012), q(smile(0, mz+.02, mw, .03, .31), .012), mat('lip', ring, sss=0), body, bvh, .008))
    mo = sheet(smile(0, mz, mw*.82, .07, .105), smile(0, mz+.02, mw, .03, .30), DARK, body, bvh, .02); tg = sheet([(x*.4, mz-.09+y*.02) for x, y in smile(0, 0, mw, 0, .05)], [(x, y) for x, y in smile(0, mz-.185, mw*.55, -.045, .075)], TONGUE, body, bvh, .028, 5); dyn.append(mo)
def tree(o): return BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
def loaf(cx, cz, rx, ry, rz, e=2.6):
    """rounded rice block as a superellipsoid, plus its sampler"""
    n, m = 96, 64; V = []; sp = lambda v, k: math.copysign(abs(v)**k, v); k = 2/e
    for i in range(m+1):
        for j in range(n): f, g = -math.pi/2+math.pi*i/m, TAU*j/n; V.append((cx+rx*sp(math.cos(f), k)*sp(math.cos(g), k), ry*sp(math.cos(f), k)*sp(math.sin(g), k), cz+rz*sp(math.sin(f), k)))
    F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(m) for j in range(n)]; me = bpy.data.meshes.new('loaf'); me.from_pydata(V, [], F); o = bpy.data.objects.new('loaf', me); COL.objects.link(o); smooth(o); me.materials.append(RM); o.parent = body; P = np.array(V)
    def surf(rs): i = rs.integers(6, m-5)*n+rs.integers(n); p = P[i]; q = (p-[cx, 0, cz])/np.array([rx, ry, rz])**2; return p, q/np.linalg.norm(q)
    return o, surf
def finish(V, F, col=None, m=None, par=None):
    me = bpy.data.meshes.new('p'); me.from_pydata([tuple(v) for v in V], [], F); b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); o = bpy.data.objects.new('p', me); COL.objects.link(o); o.parent = par or body; smooth(o)
    if col is not None: at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[col, np.ones(len(col))].ravel())
    me.materials.append(m or SK); return o
def spun(prof, colour, par=None, n=360, sy=1., warp=None, off=(0, 0, 0)):
    """lathe: prof = [(r, z)...] top to bottom"""
    P = np.array(prof, float); t = np.linspace(0, 1, len(P)); tt = np.linspace(0, 1, 260); from_ = lambda q: np.interp(tt, t, q); r, z = from_(P[:, 0]), from_(P[:, 1]); kr = np.ones(7)/7; pad = lambda q: np.convolve(np.r_[[q[0]]*3, q, [q[-1]]*3], kr, 'valid'); r, z = pad(r), pad(z); r[0] = r[-1] = .001
    an = np.linspace(0, TAU, n, endpoint=False); V = np.stack([np.outer(r, np.sin(an)), -np.outer(r, np.cos(an))*sy, np.repeat(z[:, None], n, 1)], -1).reshape(-1, 3); C = np.array(colour(V[:, 0], V[:, 1], V[:, 2]))
    if warp: V = warp(V)
    return finish(V+np.array(off), [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(r)-1) for j in range(n)], C, par=par)
lerp = lambda a_, b_, w: L3(a_)*(1-w[:, None])+L3(b_)*w[:, None]
flop = None; KB = 0.
# colour, radius, top of the wax, pattern
CAST = dict(red=('#ff3434', .60, 1.12, 'bands'), orange=('#ff8417', .70, .92, 'dots'), yellow=('#ffd21a', .56, 1.24, 'zig'), green=('#38cc46', .64, 1.02, 'wave'), blue=('#2c78ff', .58, 1.18, 'dots'), purple=('#8b4dff', .68, .96, 'zig'), pink=('#ff66b0', .60, 1.00, 'wave'), teal=('#16c7bd', .62, 1.08, 'bands'))
HEX, R0, TOP, PAT = CAST[c]; FX = .28; ARM = (R0+.02, -.38); LIMB_ = HEX; SHOE = '#ffffff'; lat = None
if not STILL:
    ZW = TOP-.50; ZB_ = -.98      # wrapper runs from ZB_ to ZW, bare wax above
    def col(x, y, z):
        q = np.arctan2(x, -y); wax = np.repeat(L3(HEX)[None], len(x), 0); paper = wax*.90+.10*np.array([1., .97, .92]); dark_ = wax*.50; ink = np.array([1., .98, .93]); C = np.where((z > ZW)[:, None], wax, paper)
        for lo, hi in ((ZW-.26, ZW-.07), (ZB_+.09, ZB_+.28)):
            m = (z > lo) & (z < hi); C[m] = dark_[m]; t = (z-lo)/(hi-lo); n_ = 12
            if PAT == 'bands': k = (.16-np.abs(t-.5))/.10
            if PAT == 'dots': k = (.060-np.hypot(((q*n_/TAU) % 1-.5)*TAU*R0/n_, (t-.5)*(hi-lo)))/.022
            if PAT == 'zig': k = (.16-np.abs(t-.5-.26*(2*np.abs(((q*n_/TAU) % 1)-.5)-.5)*2))/.12
            if PAT == 'wave': k = (.16-np.abs(t-.5-.24*np.sin(q*n_)))/.12
            w = (np.clip(k+.5, 0, 1)*m)[:, None]; C = C*(1-w)+ink*w
        return C
    r = R0; prof = [(0, TOP), (.10, TOP), (.17, TOP-.03), (.21, TOP-.09), (r*.80, TOP-.40), (r*.90, TOP-.45), (r*.94, TOP-.485), (r*.94, ZW+.004), (r+.012, ZW), (r+.015, ZW-.03)]+[(r+.015, ZW-.03-(ZW-.03-ZB_)*i/14) for i in range(1, 15)]+[(r+.01, ZB_-.01), (r*.95, ZB_-.02), (r*.94, ZB_-.05), (r*.90, ZB_-.10), (r*.80, ZB_-.12), (0, ZB_-.12)]
    P_ = np.array(prof); d_ = np.r_[0, np.cumsum(np.hypot(np.diff(P_[:, 0]), np.diff(P_[:, 1])))]; dd = np.linspace(0, d_[-1], 260); rz = np.stack([np.interp(dd, d_, P_[:, 0]), np.interp(dd, d_, P_[:, 1])], 1)      # even spacing keeps the printed bands crisp
    ob = spun(rz, col); face(tree(ob), R0*.43, .02 if TOP > 1 else -.10, .86, -.25 if TOP > 1 else -.37, .23, '#ff9aa8' if c not in ('red', 'pink') else '#ffb3bd')
    lat = bpy.data.lattices.new('lat'); lat.points_u = lat.points_v = 2; lat.points_w = 9; lo_ = bpy.data.objects.new('lat', lat); COL.objects.link(lo_); lo_.parent = body; lo_.location = (0, 0, .05); lo_.scale = (4, 4, .375)
    for o in list(COL.objects):
        if o.type == 'MESH': q = o.modifiers.new('bend', 'LATTICE'); q.object = lo_
    BN = lambda z: max(0, (z+1.1)/2.2)**2
    BL = {'red': .9, 'orange': 1.1, 'yellow': 1.35, 'green': 1., 'blue': 1.2, 'purple': 1.05, 'pink': 1., 'teal': 1.1}[c]
    def flop(P, L):
        global KB
        KB = max(-.55, min(.55, ((P['tilt']-L['tilt'])*-5.0+P.get('wig', 0)*1.5)*BL))
        for i, p in enumerate(lat.points): w = i//4; z = .05+3*(w/8-.5); p.co_deform = Vector((p.co.x+KB*BN(z)/4, p.co.y, p.co.z-abs(KB)*.35*BN(z)*(p.co.x*4*(1 if KB > 0 else -1)+.0)/.375))
        lat.update_tag(); lo_.update_tag()
    arms = []; feet = []; LM = mat('limb', LIMB_, rough=.35); fz = FEET+.16
    for sx in (-1, 1):
        s = empty(body, (sx*(ARM[0]-.06), -.18, ARM[1])); skin(chain([(0, 0, 0, .115), (sx*.18, -.06, -.06, .10), (sx*.32, -.10, -.08, .13)]), flat(LIMB_), SK, s, .024, 4); arms.append(s)
        f = empty(body, (sx*FX, -.10, fz)); ball(mat('shoe', SHOE), (0, 0, 0), (.21, .28, .16), f); ball(LM, (0, .06, .16), (.12, .12, .22), f); feet.append(f)
else:
    flop = None
    bm_ = mat('box', HEX, rough=.32, coat=.5); in_ = mat('inner', '#fff6e6', rough=.5, coat=.1); pa = mat('paper', '#fff6e6', rough=.35)
    def rbox(m_, cx, cy, cz, sx, sy, sz, bev, par):
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = (sx, sy, sz); bpy.ops.object.transform_apply(scale=True); w = o.modifiers.new('b', 'BEVEL'); w.width = bev; w.segments = 8; bpy.ops.object.modifier_apply(modifier='b'); smooth(o); o.data.materials.append(m_); o.parent = par; o.location = (cx, cy, cz); return o
    def cutter(o, x, y, z, sx, sy, sz, bev): k_ = rbox(in_, x, y, z, sx, sy, sz, bev, None); k_.hide_render = True; bpy.context.view_layer.update(); q = o.modifiers.new('c', 'BOOLEAN'); q.object = k_; q.operation = 'DIFFERENCE'; q.solver = 'EXACT'
    ZB, ZT = -1.42, .02
    def bottom(): o = rbox(bm_, 0, 0, (ZB+ZT)/2, 1.86, 1.36, ZT-ZB, .10, body); cutter(o, 0, 0, ZT, 1.70, 1.20, 2.4, .08); flatcut(o, ZT-.05); return o
    def flatcut(o, z): k_ = rbox(bm_, 0, 0, z+2, 4, 4, 4, .001, None); k_.hide_render = True; bpy.context.view_layer.update(); q = o.modifiers.new('f', 'BOOLEAN'); q.object = k_; q.operation = 'DIFFERENCE'; q.solver = 'EXACT'
    def scribble():       # a doodled smile-arc rainbow on the front of the carton
        for k, h in enumerate(('#ff4b4b', '#ffd21a', '#2c78ff') if c not in ('red', 'yellow', 'blue') else ('#ffffff', '#ffd9ec' if c != 'yellow' else '#ff66b0', '#8bf0e6' if c != 'blue' else '#ffd21a')):
            r_ = .52-.15*k; skin(chain([(r_*math.cos(math.pi*i/16), -.69, -1.02+r_*math.sin(math.pi*i/16), .062) for i in range(17)], 3), flat(h), SK, body, .022, 4)
    def lid(par, z0): rbox(bm_, 0, 0, z0+.20, 1.92, 1.42, .44, .12, par); rbox(pa, 0, -.70, z0+.17, 1.93, .05, .12, .02, par)
    if a.move != 'boxtop': bottom(); scribble()
    if a.move == 'boxfull': lid(body, ZT-.06)
    if a.move == 'boxtop': lid(body, -.20)
def pose(m, p):
    b = p*4; st = lambda x: max(0, math.sin(TAU*x)); P = dict(p=p, yaw=0, tilt=0, sq=0, roll=0, smile=.5, shut=0, la=.15*math.sin(TAU*2*p), ra=.15*math.sin(TAU*2*p), lf=0, rf=0, clap=0)
    if m == 'sway': s = math.sin(TAU*p); P.update(tilt=.17*s, yaw=.40*math.sin(TAU*p-.3), sq=.07*math.cos(2*TAU*p), smile=.55+.45*math.cos(2*TAU*p-.4), la=.9*st(p), ra=.9*st(p+.5), lf=.8*st(p), rf=.8*st(p+.5), shut=1 if .70 < p < .79 else 0)
    if m == 'spin':
        w = ss(p/.16)*(1-ss((p-.16)/.12)); go = ss((p-.16)/.50); q = max(0, p-.62)/.38; ov = math.sin(TAU*q)*math.exp(-3.2*q)*(1-ss((p-.85)/.15)); o = math.sin(math.pi*go)
        P.update(yaw=-.5*w+TAU*go+.25*ov, sq=-.13*w+.09*o+.10*ov, tilt=-.08*ov, smile=.35+.65*ss((p-.2)/.3)*(1-ss((p-.85)/.15)), shut=1 if .08 < p < .19 else 0, la=1.2*o-.2*w, ra=1.2*o-.2*w, lf=.5*o, rf=.5*o)
    if m == 'clap': q = (b % 2)/2; k = math.exp(-((q-.5)/.13)**2); h = abs(math.sin(math.pi*b)); P.update(sq=.12*(h-.45), yaw=.16*math.sin(TAU*p), tilt=.06*math.sin(TAU*p), clap=k, smile=.35+.65*k, shut=1 if .43 < q < .66 else 0, lf=.35*h, rf=.35*h, la=.2, ra=.2)
    if m == 'boogie':     # double-time wiggle: hips left-right on every beat, two big jumps in the last half
        s = math.sin(2*TAU*p); hop = abs(math.sin(2*TAU*p)) if p >= .5 else 0; P.update(tilt=.13*s*(1 if p < .5 else .45), yaw=.30*math.sin(TAU*p), sq=.10*math.cos(4*TAU*p)*(1 if p < .5 else 0)+(.16*(hop-.45) if p >= .5 else 0)*ss((p-.5)/.05)*ss((1-p)/.05), smile=.7+.3*math.cos(2*TAU*p), la=.35+.9*(hop if p >= .5 else st(2*p)), ra=.35+.9*(hop if p >= .5 else st(2*p+.5)), lf=.6*(hop if p >= .5 else st(2*p)), rf=.6*(hop if p >= .5 else st(2*p+.5)), shut=1 if .86 < p < .96 else 0)
    if m == 'draw': P.update(tilt=.05*math.sin(2*TAU*p), wig=.16*math.sin(2*TAU*p+1.2), yaw=.22*math.sin(TAU*p), la=1.35+.12*math.sin(4*TAU*p), ra=1.35-.12*math.sin(4*TAU*p), smile=.75+.2*math.sin(2*TAU*p), lf=.35*st(2*p), rf=.35*st(2*p+.5), sq=.03*math.cos(4*TAU*p), shut=1 if .44 < p < .50 else 0)
    if m == 'boogie': P['wig'] = .22*math.sin(2*TAU*p-.6)*(1 if p < .5 else .4)
    if m == 'float': P['wig'] = .10*math.sin(TAU*p+.8)
    if m == 'roll':       # crouch, one full cartwheel in the air, land and giggle (travel is added by the compositor)
        w = ss(p/.18)*(1-ss((p-.18)/.10)); go = ss((p-.18)/.46); q = max(0, p-.62)/.38; ov = math.sin(TAU*1.5*q)*math.exp(-3.5*q)*(1-ss((p-.85)/.15)); o = math.sin(math.pi*go)
        P.update(roll=TAU*go, sq=-.17*w+.05*o-.13*ov, smile=.3+.7*ss((p-.2)/.2)*(1-ss((p-.88)/.12)), shut=1 if .66 < p < .82 else 0, la=1.1*o+.5*w, ra=1.1*o+.5*w)
    if m == 'float': P.update(tilt=.06*math.sin(TAU*p), sq=.035*math.sin(2*TAU*p), smile=.10+.08*math.sin(TAU*p), shut=1 if (.30 < p < .86 or .10 < p < .13) else 0, yaw=.12*math.sin(TAU*p))
    return P
def apply(f):
    p = (f % N)/N; P = pose(a.move, p); L = pose(a.move, (p-.06) % 1); s = P['sq']; mid = -.25
    root.scale = (1-s*.6, 1-s*.6, 1+s); root.rotation_euler = Euler((0, P['tilt'], 0))
    body.matrix_basis = Matrix.Translation((0, 0, mid-FEET)) @ Euler((0, P['roll'], P['yaw'])).to_matrix().to_4x4() @ Matrix.Translation((0, 0, -mid))
    if flop: flop(P, L)
    for o in eyes: o.hide_render = bool(P['shut'])
    for o in lids: o.hide_render = not P['shut']
    for o in dyn: o.data.shape_keys.key_blocks['b'].value = P['smile']
    tg.data.shape_keys.key_blocks['b'].value = P['smile']; tg.hide_render = P['smile'] < .42
    for o, sx, u in ((arms[0], -1, P['la']), (arms[1], 1, P['ra'])): k = P['clap']; o.rotation_euler = Euler((-.2*k, -sx*(u-.1)*(1-k), sx*-1.75*k)); o.location = Vector((sx*(ARM[0]-.06)+KB*BN(ARM[1]), -.18, ARM[1])).lerp(Vector((sx*.27, -.84, -.74)), k)
    for o, sx, u in ((feet[0], -1, P['lf']), (feet[1], 1, P['rf'])): o.location = (sx*FX, -.10-.08*u, FEET+.16+.20*u); o.rotation_euler = Euler((-.35*u, 0, 0))
run(c, apply, STILL)
