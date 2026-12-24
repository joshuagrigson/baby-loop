"""Sushi cast: six kinds of sushi, transparent beat-locked loops. moves: sway spin clap roll float | stills: plate"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
c = a.char; FEET = -1.30; STILL = a.move in ('plate',)
root = empty(None, (0, 0, FEET)); body = empty(root, (0, 0, -FEET))          # root pivots at the feet, body turns / rolls
RICE, NORI = '#fffaf0', '#1f6b46'
flat = lambda h: (lambda V: np.repeat(L3(h)[None], len(V), 0))
def setv(o, V): o.data.vertices.foreach_set('co', V.ravel()); o.data.update()
def grains(surf, n, seed, keep):
    """rice grains pressed into a surface: surf(k)->(point, normal); keep(point) filters (leaves the face smooth)"""
    rs = np.random.default_rng(seed); out = []
    for i in range(n):
        p, nn = surf(rs)
        if not keep(p): continue
        o = ball(RM, tuple(p+nn*.012), (.048, .048, .092), None, seg=12); o.rotation_euler = Euler(rs.uniform(0, 6.28, 3)); out.append(o)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in out]; bpy.context.view_layer.objects.active = out[0]; bpy.ops.object.join(); out[0].parent = body; return out[0]
RM = mat('rice', RICE, rough=.42, coat=.3, sss=.25); LIMB = RM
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
flop = None; ARM = (.95, -.42)
if not STILL:
    if c in ('salmon', 'shrimp', 'egg'):
        o, sf = loaf(0, -.42, 1.02, .64, .56); face(tree(o), .38, -.33, .95, -.56, .25, '#ff9d8a'); grains(sf, 520, 3, lambda p: not (p[1] < -.2 and abs(p[0]) < .80 and -.90 < p[2] < .02)); ARM = (1.0, -.45)
        if c == 'salmon':
            def col(t, s, k): w = step(np.sin((t*1.0+.22*k*k)*17), .80, .35); return L3('#ff7a3d')*(1-w)+L3('#ffd9bd')*w
            top = Sweep(.74, .17, 1.3, col)
        if c == 'shrimp':
            def col(t, s, k): w = step(np.sin((t+.10*np.abs(k))*19), .05, .7); r_ = L3('#ff8f6b')*(1-w)+L3('#fff1e6')*w; e = step(t, .86, .06); return r_*(1-e)+L3('#ff5a3c')*e
            top = Sweep(.66, .18, 1.3, col, taper=lambda t: 1-.45*ss((t+.1)/1.1)); fan = empty(body); fm = mat('fan', '#ff4b2e'); [ball(fm, (.20*math.cos(an)+.03, dy, .20*math.sin(an)), (.20, .06, .085), fan, rot=(0, -an, 0)) for an, dy in ((.55, -.05), (-.05, .02), (-.65, -.02))]
        if c == 'egg':
            top = Sweep(.70, .24, 1.2, lambda t, s, k: np.repeat(L3('#ffd23a')[None], len(t), 0)*(1-.10*step(np.sin(s*16), .5, .5))); belt = skin([((0, 0, z), (.001, .001, .001)) for z in (0, .01)], flat(NORI), SK, body) if False else None
            nm_ = mat('nori', NORI, rough=.4, coat=.35); bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.01, depth=.01); bpy.data.objects.remove(bpy.context.object)
            band = Sweep(.17, .035, 1, lambda t, s, k: np.repeat(L3(NORI)[None], len(t), 0), n=90, m=20)
        def flop(P, L):
            lag = (P['tilt']-L['tilt'])*5; up = P['sq']*1.7+.05; sp_ = abs(P['yaw']-L['yaw']); fl = min(.30, sp_*.16)
            def line(t): x = t*(1.24 if c != 'egg' else 1.14); base = .155+(.115 if c == 'egg' else 0); dr = (.42 if c != 'egg' else .10)*np.abs(t)**2.6; return x*(1-.05*np.abs(t)**3), base+.10*(1-t*t)-dr+(up+fl)*np.abs(t)**2*(1 if c != 'egg' else .3)-lag*t*np.abs(t)*(1 if c != 'egg' else .25)
            top.set(line)
            if c == 'shrimp': x, z = line(np.array([.93, 1.])); fan.location = (x[1]-.02, .02, z[1]); fan.rotation_euler = Euler((0, math.atan2(z[0]-z[1], x[1]-x[0])*.8-.25+lag*1.2, 0))
            if c == 'egg':       # nori belt, a loop over the egg and round the rice
                q = np.linspace(-1, 1, band.n)*math.pi; z0 = .33+(up)*.1; rz = .31; ry = .75; Y = ry*np.sign(np.sin(q))*np.abs(np.sin(q))**.62; Z = z0+rz*np.sign(np.cos(q))*np.abs(np.cos(q))**.62; dy, dz = np.gradient(Y), np.gradient(Z); k = np.hypot(dy, dz)+1e-9; ny, nz = dz/k, -dy/k; ca, sa = np.cos(band.A), np.sin(band.A); V = np.stack([.0+.15*np.sign(ca)*np.abs(ca)**.4+.0, Y[:, None]+ny[:, None]*sa*.03, Z[:, None]+nz[:, None]*sa*.03], -1); keep = np.ones(1); setv(band.o, V.reshape(-1, 3))
    if c == 'maki':
        def disc(rad, y0, y1, m, seg=128, bev=.06, cz=0.):
            bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=rad, depth=y1-y0, location=(0, (y0+y1)/2, cz), rotation=(math.pi/2, 0, 0)); o = bpy.context.object; bpy.ops.object.transform_apply(location=True, rotation=True); w = o.modifiers.new('b', 'BEVEL'); w.width = bev; w.segments = 5; bpy.ops.object.modifier_apply(modifier='b'); smooth(o); o.data.materials.append(m); o.parent = body; return o
        CZ = -.10; disc(1.06, -.40, .40, mat('nori', NORI, rough=.42, coat=.35), cz=CZ); rf = disc(.95, -.47, .47, RM, bev=.10, cz=CZ); face(tree(rf), .36, -.16, .92, -.42, .24, '#ff9d8a')
        rs0 = lambda rs: (lambda an, q, sd: (np.array([q*math.cos(an), sd*.47, CZ+q*math.sin(an)]), np.array([0, sd, 0])))(rs.uniform(0, TAU), .90*math.sqrt(rs.uniform(0, 1)), rs.choice([-1., 1.])); grains(rs0, 520, 4, lambda p: p[1] > 0 or not ((abs(p[0]) < .72 and -.78 < p[2] < .12) or (p[0]**2+(p[2]-.40)**2 < .30**2)))
        for sd in (-1, 1): [ball(mat('f', h, rough=.3), (x, sd*.47, z), (rx, .07, rz), body, rot=(0, ro, 0)) for h, x, z, rx, rz, ro in (('#ff6a4d', -.12, .47, .17, .14, .2), ('#7ed957', .13, .50, .13, .12, 0), ('#ffd23a', .02, .30, .16, .09, -.1))]
        ARM = (1.02, -.32)
    if c == 'roe':
        pf = lambda an: (1.0*math.copysign(abs(math.sin(an))**.85, math.sin(an)), -.66*math.copysign(abs(math.cos(an))**.85, math.cos(an))); n = 160; Z = [(-1.02, .90), (-.98, .97), (-.90, 1), (-.4, 1.01), (.10, 1), (.22, .985), (.245, .95), (.22, .915), (.05, .90)]; V = [(pf(TAU*j/n)[0]*k, pf(TAU*j/n)[1]*k, z) for z, k in Z for j in range(n)]; F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(Z)-1) for j in range(n)]+[tuple(range(n))[::-1]]
        me = bpy.data.meshes.new('wrap'); me.from_pydata(V, [], F); w = bpy.data.objects.new('wrap', me); COL.objects.link(w); smooth(w); me.materials.append(mat('nori', NORI, rough=.42, coat=.35)); w.parent = body; face(tree(w), .37, -.24, .95, -.50, .25, '#ff8f7a', ring='#fff6e6'); loaf(0, -.25, .92, .60, .42)
        rm_ = mat('roe', '#ff6a1f', rough=.08, coat=1, sss=.5); roe = []; rs = np.random.default_rng(8)
        for lv, (z, sc, cnt) in enumerate(((.24, .80, 26), (.42, .52, 14), (.57, .20, 5))):
            for i in range(cnt): q = math.sqrt((i+.5)/cnt)*sc; an = i*2.39996+lv; p = np.array([1.0*q*math.cos(an), .62*q*math.sin(an), z+rs.uniform(-.03, .03)]); roe.append((ball(rm_, tuple(p), .165, body, seg=28), p, rs.uniform(0, 6.28)))
        def flop(P, L):
            for o, p, h in roe: k = .5+p[2]; o.location = (p[0]-(P['tilt']-L['tilt'])*1.1*k, p[1], p[2]+.045*math.sin(TAU*4*P['p']+h)*k+max(0, P['sq'])*.9*k)
        ARM = (1.0, -.40)
    if c == 'temaki':
        n, m = 160, 40; V = []; prof = lambda t: .10+.86*t**.80
        for i in range(m+1):
            for j in range(n): t = i/m; an = TAU*j/n; z = -1.08+t*(1.26+.20*math.cos(an-.7)); V.append((prof(t)*math.sin(an), -.86*prof(t)*math.cos(an), z))
        F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(m) for j in range(n)]; me = bpy.data.meshes.new('cone'); me.from_pydata(V, [], F); w = bpy.data.objects.new('cone', me); COL.objects.link(w); smooth(w); me.materials.append(mat('nori', NORI, rough=.42, coat=.35)); w.parent = body; face(tree(w), .30, -.12, .84, -.38, .20, '#ff8f7a', ring='#fff6e6'); q = w.modifiers.new('s', 'SOLIDIFY'); q.thickness = .05
        ball(mat('tip', NORI, rough=.42, coat=.35), (0, 0, -1.07), (.12, .11, .10), body); o, sf = loaf(0, .22, .82, .70, .26, 2.2); grains(sf, 260, 6, lambda p: p[2] > .20)
        tops = empty(body, (0, 0, .15)); stick = lambda h, P, r_: skin(chain([(*p, r_) for p in P], 6), flat(h), SK, tops, .024, 4)
        stick('#6fd04f', [(-.42, .10, 0), (-.52, .10, .5), (-.58, .10, .86)], .115); stick('#a6e36b', [(-.18, .22, 0), (-.20, .24, .5), (-.24, .25, .98)], .10); stick('#ff7a3d', [(.12, .0, 0), (.16, -.02, .45), (.26, -.05, .80), (.42, -.08, .92)], .165); stick('#ffd23a', [(.46, .12, 0), (.56, .12, .42), (.64, .12, .70)], .13)
        def flop(P, L): tops.rotation_euler = Euler((0, -(P['tilt']-L['tilt'])*3.2+.05*math.sin(TAU*2*P['p']), 0)); tops.scale = (1, 1, 1+P['sq']*.8)
        ARM = (.70, -.30)
    arms = []; feet = []
    for sx in (-1, 1):
        s = empty(body, (sx*(ARM[0]-.06), -.18, ARM[1])); skin(chain([(0, 0, 0, .12), (sx*.18, -.06, -.06, .105), (sx*.32, -.10, -.08, .135)]), flat('#ffe9d2'), SK, s, .024, 4); arms.append(s)
        fx = .36 if c != 'temaki' else .24; f = empty(body, (sx*fx, -.10, FEET+.16)); ball(mat('shoe', {'salmon': '#ff7a3d', 'shrimp': '#ff5a3c', 'egg': '#ffb800', 'maki': '#7ed957', 'roe': '#ff6a1f', 'temaki': '#7ed957'}[c]), (0, 0, 0), (.21, .28, .16), f); ball(LIMB, (0, .06, .16), (.12, .12, .22), f); feet.append(f)
else:
    P_ = mat('plate', {'salmon': '#4aa8ff', 'shrimp': '#ff8fc0', 'egg': '#8f6bff', 'maki': '#ff6b5a', 'roe': '#45d8c8', 'temaki': '#ffd21f'}[c]); W_ = mat('pw', '#ffffff'); body.rotation_euler = Euler((.30, 0, 0)); ball(P_, (0, 0, -.06), (1.42, 1.42, .11), body, seg=96); ball(W_, (0, 0, -.01), (1.18, 1.18, .09), body, seg=96); ball(P_, (0, 0, .03), (.95, .95, .07), body, seg=96)
def pose(m, p):
    b = p*4; st = lambda x: max(0, math.sin(TAU*x)); P = dict(p=p, yaw=0, tilt=0, sq=0, roll=0, smile=.5, shut=0, la=.15*math.sin(TAU*2*p), ra=.15*math.sin(TAU*2*p), lf=0, rf=0, clap=0)
    if m == 'sway': s = math.sin(TAU*p); P.update(tilt=.17*s, yaw=.40*math.sin(TAU*p-.3), sq=.07*math.cos(2*TAU*p), smile=.55+.45*math.cos(2*TAU*p-.4), la=.9*st(p), ra=.9*st(p+.5), lf=.8*st(p), rf=.8*st(p+.5), shut=1 if .70 < p < .79 else 0)
    if m == 'spin':
        w = ss(p/.16)*(1-ss((p-.16)/.12)); go = ss((p-.16)/.50); q = max(0, p-.62)/.38; ov = math.sin(TAU*q)*math.exp(-3.2*q)*(1-ss((p-.85)/.15)); o = math.sin(math.pi*go)
        P.update(yaw=-.5*w+TAU*go+.25*ov, sq=-.13*w+.09*o+.10*ov, tilt=-.08*ov, smile=.35+.65*ss((p-.2)/.3)*(1-ss((p-.85)/.15)), shut=1 if .08 < p < .19 else 0, la=1.2*o-.2*w, ra=1.2*o-.2*w, lf=.5*o, rf=.5*o)
    if m == 'clap': q = (b % 2)/2; k = math.exp(-((q-.5)/.13)**2); h = abs(math.sin(math.pi*b)); P.update(sq=.12*(h-.45), yaw=.16*math.sin(TAU*p), tilt=.06*math.sin(TAU*p), clap=k, smile=.35+.65*k, shut=1 if .43 < q < .66 else 0, lf=.35*h, rf=.35*h, la=.2, ra=.2)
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
    for o, sx, u in ((arms[0], -1, P['la']), (arms[1], 1, P['ra'])): k = P['clap']; o.rotation_euler = Euler((-.2*k, -sx*(u-.1)*(1-k), sx*-1.75*k)); o.location = Vector((sx*(ARM[0]-.06), -.18, ARM[1])).lerp(Vector((sx*.30, -.84, -.82 if c != 'maki' else -.74)), k)
    for o, sx, u in ((feet[0], -1, P['lf']), (feet[1], 1, P['rf'])): o.location = (sx*(.36 if c != 'temaki' else .24), -.10-.08*u, FEET+.16+.20*u); o.rotation_euler = Euler((-.35*u, 0, 0))
run(c, apply, STILL)
