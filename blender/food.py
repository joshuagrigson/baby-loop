"""Food favorites cast: transparent beat-locked loops. moves: sway spin clap boogie float | stills: boxfull boxbot boxtop (lunchbox)"""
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
def pillow(out, ry, colour, cy=0., e=2.4, n=160, m=72, par=None, warp=None):
    """puffy cushion with any outline: out(theta)->x,z ; colour(x, y, z, rad)"""
    th = np.linspace(0, TAU, n, endpoint=False); ox, oz = out(th); ph = np.linspace(-math.pi/2, math.pi/2, m+1); k = 2/e; R = np.cos(ph).clip(0)**k; Y = np.sign(np.sin(ph))*np.abs(np.sin(ph))**k*ry
    x = R[:, None]*ox; z = R[:, None]*oz; y = np.repeat((Y+cy)[:, None], n, 1); rad = np.repeat(R[:, None], n, 1); V = np.stack([x, y, z], -1).reshape(-1, 3); C = np.array(colour(V[:, 0], V[:, 1], V[:, 2], rad.ravel()))
    if warp: V = warp(V)
    return finish(V, [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(m) for j in range(n)], C, par=par)
def spun(prof, colour, par=None, n=128, sy=1., warp=None, off=(0, 0, 0)):
    """lathe: prof = [(r, z)...] top to bottom"""
    P = np.array(prof, float); t = np.linspace(0, 1, len(P)); tt = np.linspace(0, 1, 90); from_ = lambda q: np.interp(tt, t, q); r, z = from_(P[:, 0]), from_(P[:, 1]); kr = np.ones(7)/7; pad = lambda q: np.convolve(np.r_[[q[0]]*3, q, [q[-1]]*3], kr, 'valid'); r, z = pad(r), pad(z); r[0] = r[-1] = .001
    an = np.linspace(0, TAU, n, endpoint=False); V = np.stack([np.outer(r, np.sin(an)), -np.outer(r, np.cos(an))*sy, np.repeat(z[:, None], n, 1)], -1).reshape(-1, 3); C = np.array(colour(V[:, 0], V[:, 1], V[:, 2]))
    if warp: V = warp(V)
    return finish(V+np.array(off), [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(r)-1) for j in range(n)], C, par=par)
lerp = lambda a_, b_, w: L3(a_)*(1-w[:, None])+L3(b_)*w[:, None]
ell = lambda rx, rz, cz=0., e=2.: (lambda th: (rx*np.sign(np.cos(th))*np.abs(np.cos(th))**(2/e), cz+rz*np.sign(np.sin(th))*np.abs(np.sin(th))**(2/e)))
def squig(pts, r_, h, par, sm=6): return skin(chain([(*p, r_) for p in pts], sm), flat(h), SK, par, .022, 4)
flop = None; ARM = (.95, -.42); FX = .36; LIMB_, SHOE = {'taco': ('#ffd98a', '#59c94a'), 'burger': ('#ffcf8a', '#ff5a4a'), 'chip': ('#ffe27a', '#4aa8ff'), 'apple': ('#ff6a5e', '#59c94a'), 'hotdog': ('#ffd9a0', '#ff5a3c'), 'corndog': ('#f2b45a', '#ffd21f'), 'steak': ('#d9705e', '#ffffff'), 'potato': ('#e0ab6c', '#8f6bff')}[c]
if not STILL:
    if c == 'taco':
        def arc(k, z0=-.92): return lambda th: (1.20*k*np.sign(np.cos(th))*np.abs(np.cos(th))**.9, np.where(np.sin(th) > 0, z0+.30+1.32*k*np.abs(np.sin(th))**.92, z0+.30-.30*np.abs(np.sin(th))**.55))
        rs = np.random.default_rng(5); SP = rs.uniform(-1.1, 1.1, (26, 2))
        def shell(x, y, z, r): d = np.min([np.hypot(x-p, z-q)/w for (p, q), w in zip(SP, rs.uniform(.03, .065, 26))], 0); return lerp('#ffc64a', '#f0a12e', np.clip(1.25-d, 0, 1)*.8)
        pillow(arc(1.0), .13, shell, cy=.40, e=2.6); fr = pillow(arc(.93), .20, shell, cy=-.30, e=2.6); face(tree(fr), .37, -.20, .95, -.46, .25, '#ff8a5c')
        fill = empty(body, (0, 0, -.6)); pos = lambda an, k: (1.12*k*math.cos(an), -.62+.6+1.30*k*math.sin(an))
        ring_ = [(1.0+.06*math.sin(i*2.1), math.pi*(.04+.92*i/46)) for i in range(47)]; squig([(pos(an, k)[0], .06+.10*math.sin(i*1.9), pos(an, k)[1]) for i, (k, an) in enumerate(ring_)], .10, '#5fcf4a', fill, 3)
        tm, chs = mat('tom', '#ff4b3a', rough=.15, coat=.8), mat('chs', '#ffd21f', rough=.35)
        for i in range(9): an = math.pi*(.10+.80*i/8); x, z = pos(an, 1.06); ball(tm if i % 2 else chs, (x, -.04 if i % 2 else .08, z), (.135,)*3 if i % 2 else (.15, .07, .06), fill, rot=(0, -an*2, 0))
        def flop(P, L): fill.rotation_euler = Euler((0, -(P['tilt']-L['tilt'])*1.4, 0)); k = 1+max(-.02, P['sq'])*.35; fill.scale = (1, 1, k)
        ARM = (1.12, -.52)
    if c == 'burger':
        bn = lambda x, y, z: lerp('#ffb648', '#e88a2a', np.clip((z-.2)/.9, 0, 1)*.55)
        g = [empty(body) for _ in range(6)]
        spun([(0, -.66), (.80, -.67), (.98, -.74), (1.0, -.88), (.90, -1.02), (.60, -1.08), (0, -1.08)], lambda x, y, z: np.repeat(L3('#ffbe5c')[None], len(x), 0), g[0], sy=.86)
        spun([(0, -.40), (.94, -.41), (1.07, -.48), (1.07, -.60), (.94, -.68), (0, -.68)], lambda x, y, z: lerp('#8a4526', '#6d3219', np.clip(.5+.5*np.sin(x*23)*np.sin(y*19+z*31), 0, 1)), g[1], sy=.86)
        def sq(th): q = 1/np.maximum(np.abs(np.cos(th)), np.abs(np.sin(th))); return q
        n_ = 160; V = [(0, 0, -.36)]; an = np.linspace(0, TAU, n_, endpoint=False)
        for r in np.linspace(.06, 1, 26): rr = r*np.minimum(1.42, .98*sq(an+math.pi/4)); x, y = rr*np.sin(an), -rr*np.cos(an)*.88; ov = np.maximum(0, np.hypot(x, y/.88)-1.03); V += [(float(p*(1 if o_ == 0 else (1.03+.10*o_)/(1.03+o_))), float(q*(1 if o_ == 0 else (1.03+.10*o_)/(1.03+o_))), float(-.37-o_*.95)) for p, q, o_ in zip(x, y, ov)]
        ch = finish(V, [(0, 1+j, 1+(j+1) % n_) for j in range(n_)]+[(1+i*n_+j, 1+i*n_+(j+1) % n_, 1+(i+1)*n_+(j+1) % n_, 1+(i+1)*n_+j) for i in range(25) for j in range(n_)], None, mat('cheese', '#ffd21f', rough=.3, coat=.5), g[2]); q_ = ch.modifiers.new('s', 'SOLIDIFY'); q_.thickness = .05
        spun([(0, -.20), (.90, -.21), (1.0, -.26), (1.0, -.32), (.9, -.36), (0, -.36)], lambda x, y, z: np.repeat(L3('#ff4b3a')[None], len(x), 0), g[3], sy=.86)
        squig([((1.00+.05*math.sin(i*2.3))*math.sin(TAU*i/44), -(1.00+.05*math.sin(i*2.3))*.86*math.cos(TAU*i/44), -.17+.05*math.sin(i*1.7)) for i in range(45)], .085, '#6fdc4e', g[4], 3)
        tp = spun([(0, .98), (.35, .95), (.70, .80), (.96, .50), (1.08, .18), (1.08, -.02), (.98, -.12), (.6, -.14), (0, -.14)], bn, g[5], sy=.88); FB = body
        import types; body_, globals()['body'] = body, g[5]; face(tree(tp), .37, .42, .95, .18, .25, '#ff8a5c'); globals()['body'] = body_
        sd = mat('seed', '#fff3d0', rough=.4); T_ = tree(tp); rs = np.random.default_rng(3)
        for i in range(26):
            an, k = i*2.39996, math.sqrt((i+.5)/26)*.80; x, y = k*math.sin(an), k*.88*math.cos(an); h = T_.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1)))
            if h[0] and h[0].z > .62: o = ball(sd, tuple(h[0]+h[1]*.01), (.032, .058, .03), g[5], seg=12); o.rotation_euler = Euler((0, 0, rs.uniform(0, 3)))
        def flop(P, L):
            d = -(P['tilt']-L['tilt'])
            for i, o in enumerate(g): o.location = (d*.55*i, 0, max(0, P['sq'])*.30*i); o.rotation_euler = Euler((0, 0, (L['yaw']-P['yaw'])*.05*(5-i) if abs(P['yaw']-L['yaw']) < 1.2 else 0))
        ARM = (1.06, -.42)
    if c == 'chip':
        def col(x, y, z, r): rid = .5+.5*np.sin(x*17); ed = step(r, .90, .10); a_ = lerp('#ffd84a', '#ffc22e', rid*.8); return a_*(1-ed*.55)+L3('#e8942a')*ed*.55
        out = lambda th: (1.16*(1+.03*np.sin(3*th+1)+.02*np.sin(5*th))*np.cos(th), -.10+.98*(1+.03*np.sin(2*th+2)+.02*np.sin(5*th+1))*np.sin(th))
        def warp(V): V = V.copy(); V[:, 1] += .16*(V[:, 0]/1.16)**2*-1+.10*((V[:, 2]+.1))**2+.030*np.sin(V[:, 0]*17); return V
        ob = pillow(out, .13, col, warp=warp, e=2.2); face(tree(ob), .38, -.04, 1.0, -.32, .27, '#ff9a4a'); base = np.array([v.co for v in ob.data.vertices]); ARM = (1.12, -.40)
    if c == 'apple':
        def col(x, y, z): q = np.arctan2(x, -y); s_ = .5+.5*np.sin(q*9+z*3+2*np.sin(q*4)); top_ = np.clip((z-.25)/.7, 0, 1); return lerp('#ff3b35', '#ff7a4a', s_*.25+top_*.35)
        ob = spun([(0, .52), (.12, .56), (.30, .78), (.55, .86), (.86, .70), (1.08, .30), (1.08, -.12), (.95, -.58), (.70, -.94), (.42, -1.04), (.20, -.98), (0, -.90)], col, sy=.90); face(tree(ob), .38, .06, 1.0, -.24, .27, '#ffb0a0')
        st = empty(body, (0, 0, .55)); squig([(0, 0, 0), (.03, 0, .30), (.12, 0, .58)], .065, '#8a5a2e', st); lf = empty(st, (.06, 0, .34)); ball(mat('leaf', '#5fcf4a', rough=.3, coat=.4), (.30, 0, .10), (.32, .07, .15), lf, rot=(0, -.35, 0))
        def flop(P, L): d = -(P['tilt']-L['tilt']); st.rotation_euler = Euler((0, d*2.6, 0)); lf.rotation_euler = Euler((0, d*4-P['sq']*2.4, 0))
        ARM = (1.02, -.34)
    if c == 'hotdog':
        bun = lambda x, y, z, r: lerp('#ffc877', '#e8963c', np.clip((z+.75)/1.0, 0, 1)*.6)
        pillow(ell(1.20, .50, -.42, 2.7), .34, bun, cy=.42, e=2.5); fr = pillow(ell(1.24, .56, -.48, 2.7), .40, bun, cy=-.30, e=2.5); face(tree(fr), .40, -.36, .95, -.60, .26, '#ff8a5c')
        dog = empty(body, (0, .04, .10)); skin(chain([(-1.32, 0, .06, .30), (-.7, 0, -.02, .345), (0, 0, -.04, .35), (.7, 0, -.02, .345), (1.32, 0, .06, .30)], 8), flat('#e8553a'), SK, dog, .03, 5)
        squig([(-1.15+2.3*i/36, -.17+.0*i, .20+.095*math.sin(i*math.pi/3)) for i in range(37)], .062, '#ffd21f', dog, 4)
        def flop(P, L): d = -(P['tilt']-L['tilt']); dog.location = (d*1.2, .04, .10+max(0, P['sq'])*.9); dog.rotation_euler = Euler((0, d*.9, 0))
        ARM = (1.14, -.50)
    if c == 'corndog':
        rs = np.random.default_rng(2); col = lambda x, y, z: lerp('#f0a13c', '#c9762a', np.clip(.5+.5*np.sin(x*9+1.7*np.sin(z*5))*np.sin(z*8+y*7), 0, 1)*.55)
        ob = spun([(.66*math.sin(math.pi/2*i/12), .46+.66*math.cos(math.pi/2*i/12)) for i in range(13)]+[(.68, .1), (.69, -.3)]+[(.68*math.cos(math.pi/2*i/10), -.45-.54*math.sin(math.pi/2*i/10)) for i in range(11)], col, sy=.95, warp=lambda V: V*(1+.007*np.sin(V[:, :1]*11+V[:, 2:]*9))); face(tree(ob), .28, .06, .88, -.22, .20, '#ff8a5c')
        T_ = tree(ob); zz = [(.26*(-1)**i*(.55+.09*i if i < 5 else 1), 1.02-.115*i) for i in range(6)]; hits = [T_.ray_cast(Vector((x, -5, z)), Vector((0, 1, 0)))[0] for x, z in zz]; squig([(h.x, h.y-.02, h.z) for h in hits if h], .062, '#ffd21f', body, 6); stk = mat('stick', '#ffe6b8', rough=.5, coat=.1); ball(stk, (0, .02, -1.12), (.10, .08, .34), body)
        ARM = (.66, -.36); FX = .30
        def flop(P, L): pass
    if c == 'steak':
        out = lambda th: (1.16*(1+.10*np.sin(th*2+.6)+.06*np.sin(3*th+2.2))*np.cos(th)+.02, -.12+.98*(1+.07*np.sin(2*th+.3)+.06*np.cos(3*th+.5))*np.sin(th))
        def col(x, y, z, r):
            fat = step(r, .87, .025); g_ = np.clip((np.abs(((x*.8+z*.6)*2.1) % 1-.5)-.40)/.05, 0, 1)*(z > .02); a_ = lerp('#b5462f', '#7a2a1c', g_*.75); mb = np.clip(np.sin(x*8+2.5*np.sin(z*5))*np.sin(z*11+x*3)-.72, 0, 1)*2.2*(1-g_); a_ = a_*(1-mb[:, None]*.6)+L3('#e8907a')*mb[:, None]*.6; return a_*(1-fat)+L3('#ffe3c2')*fat
        ob = pillow(out, .36, col, e=3.0); face(tree(ob), .38, -.20, .95, -.46, .26, '#ff8a70', ring='#fff0dc')
        bone = squig([(-.42, -.37, .62), (-.14, -.40, .58), (.16, -.40, .56), (.46, -.37, .58)], .085, '#fff6e6', body); squig([(.02, -.40, .56), (.03, -.40, .34), (.05, -.395, .20)], .075, '#fff6e6', body)
        base = np.array([v.co for v in ob.data.vertices]); ARM = (1.10, -.40)
        def flop(P, L): pass
    if c == 'potato':
        rs = np.random.default_rng(11); SP = [(rs.uniform(-1, 1), rs.uniform(-.8, .7)) for _ in range(16)]
        def col(x, y, z, r): d = np.min([np.hypot((x-p)/.075, (z-q)/.035) for p, q in SP], 0); return lerp('#d99a58', '#a86a34', np.clip(1.3-d, 0, 1)*.7)
        ob = pillow(lambda th: (1.08*(1+.04*np.sin(2*th+1)+.03*np.sin(3*th))*np.cos(th), -.18+.92*(1+.03*np.sin(3*th+2))*np.sin(th)), .82, col, e=2.05); face(tree(ob), .38, -.06, 1.0, -.34, .27, '#ff9a70')
        ck = mat('cream', '#fffdf5', rough=.25, coat=.5); hat = empty(body, (0, -.08, .72)); [ball(ck, p, r_, hat) for p, r_ in (((0, 0, .00), (.56, .46, .17)), ((-.34, -.16, -.05), (.17, .15, .13)), ((.30, -.20, -.07), (.15, .14, .15)))]
        bpy.ops.mesh.primitive_cube_add(size=1); bt = bpy.context.object; bt.scale = (.46, .40, .28); bpy.ops.object.transform_apply(scale=True); w = bt.modifiers.new('b', 'BEVEL'); w.width = .055; w.segments = 5; smooth(bt); bt.data.materials.append(mat('butter', '#ffe04a', rough=.25, coat=.6)); bt.parent = hat; bt.location = (0, 0, .27); bt.rotation_euler = Euler((0, 0, .35))
        gm = mat('chive', '#4fc244', rough=.35); [ball(gm, (.44*math.cos(i*2.4)*(.5+.5*(i % 2)), .30*math.sin(i*2.4)*.8-.05, .150), (.035, .07, .03), hat, rot=(0, 0, i), seg=12) for i in range(9)]
        def flop(P, L): d = -(P['tilt']-L['tilt']); hat.location = (d*1.5, -.08, .72+max(0, P['sq'])*.5); bt.location = (d*2.2, 0, .27+max(0, P['sq'])*1.3); bt.rotation_euler = Euler((0, d*1.5, .35))
        ARM = (1.02, -.40)
    arms = []; feet = []; LM = mat('limb', LIMB_, rough=.35); fz = FEET+.16
    for sx in (-1, 1):
        s = empty(body, (sx*(ARM[0]-.06), -.18, ARM[1])); skin(chain([(0, 0, 0, .12), (sx*.18, -.06, -.06, .105), (sx*.32, -.10, -.08, .135)]), flat(LIMB_), SK, s, .024, 4); arms.append(s)
        f = empty(body, (sx*FX, -.10, fz)); ball(mat('shoe', SHOE), (0, 0, 0), (.21, .28, .16), f); ball(LM, (0, .06, .16), (.12, .12, .22), f); feet.append(f)
else:
    H_ = {'taco': '#4aa8ff', 'burger': '#ff6b5a', 'chip': '#ff8fc0', 'apple': '#59d06a', 'hotdog': '#ffb02e', 'corndog': '#8f6bff', 'steak': '#45d8c8', 'potato': '#ff7a3d'}[c]; bm_ = mat('box', H_, rough=.28, coat=.6); in_ = mat('inner', '#fff6e6', rough=.5, coat=.1); lt = mat('latch', '#ffffff', rough=.25)
    def rbox(m_, cx, cy, cz, sx, sy, sz, bev, par):
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = (sx, sy, sz); bpy.ops.object.transform_apply(scale=True); w = o.modifiers.new('b', 'BEVEL'); w.width = bev; w.segments = 8; bpy.ops.object.modifier_apply(modifier='b'); smooth(o); o.data.materials.append(m_); o.parent = par; o.location = (cx, cy, cz); return o
    def cutter(o, x, y, z, sx, sy, sz, bev): k_ = rbox(in_, x, y, z, sx, sy, sz, bev, None); k_.hide_render = True; bpy.context.view_layer.update(); q = o.modifiers.new('c', 'BOOLEAN'); q.object = k_; q.operation = 'DIFFERENCE'; q.solver = 'EXACT'
    ZB, ZT = -1.42, -.12
    def bottom(): o = rbox(bm_, 0, 0, (ZB+ZT)/2, 2.5, 1.5, ZT-ZB, .22, body); cutter(o, 0, 0, ZT, 2.26, 1.26, 2.1, .16); flatcut(o, ZT-.10); return o
    def flatcut(o, z): k_ = rbox(bm_, 0, 0, z+2, 4, 4, 4, .001, None); k_.hide_render = True; bpy.context.view_layer.update(); q = o.modifiers.new('f', 'BOOLEAN'); q.object = k_; q.operation = 'DIFFERENCE'; q.solver = 'EXACT'
    def lid(par, z0): rbox(bm_, 0, 0, z0+.26, 2.54, 1.54, .60, .24, par); [ball(lt, (x, 0, z0+.60), (.09, .09, .16), par) for x in (-.36, .36)]; ball(lt, (0, 0, z0+.76), (.46, .10, .09), par)
    def star():
        n_ = 10; P_ = [((.34 if i % 2 == 0 else .18)*math.sin(TAU*i/n_), -.80+(.34 if i % 2 == 0 else .18)*math.cos(TAU*i/n_)) for i in range(n_)]; skin([((x*k, -.74, -.80+(z+.80)*k), (.085, .035, .085)) for x, z in P_ for k in (0, .35, .7, 1)], flat('#fff3c4'), SK, body, .024, 5)
    if a.move != 'boxtop': bottom(); star()
    if a.move == 'boxfull': lid(body, ZT-.10); rbox(lt, 0, -.78, ZT-.10, .34, .10, .26, .05, body)
    if a.move == 'boxtop': lid(body, -.30)
def pose(m, p):
    b = p*4; st = lambda x: max(0, math.sin(TAU*x)); P = dict(p=p, yaw=0, tilt=0, sq=0, roll=0, smile=.5, shut=0, la=.15*math.sin(TAU*2*p), ra=.15*math.sin(TAU*2*p), lf=0, rf=0, clap=0)
    if m == 'sway': s = math.sin(TAU*p); P.update(tilt=.17*s, yaw=.40*math.sin(TAU*p-.3), sq=.07*math.cos(2*TAU*p), smile=.55+.45*math.cos(2*TAU*p-.4), la=.9*st(p), ra=.9*st(p+.5), lf=.8*st(p), rf=.8*st(p+.5), shut=1 if .70 < p < .79 else 0)
    if m == 'spin':
        w = ss(p/.16)*(1-ss((p-.16)/.12)); go = ss((p-.16)/.50); q = max(0, p-.62)/.38; ov = math.sin(TAU*q)*math.exp(-3.2*q)*(1-ss((p-.85)/.15)); o = math.sin(math.pi*go)
        P.update(yaw=-.5*w+TAU*go+.25*ov, sq=-.13*w+.09*o+.10*ov, tilt=-.08*ov, smile=.35+.65*ss((p-.2)/.3)*(1-ss((p-.85)/.15)), shut=1 if .08 < p < .19 else 0, la=1.2*o-.2*w, ra=1.2*o-.2*w, lf=.5*o, rf=.5*o)
    if m == 'clap': q = (b % 2)/2; k = math.exp(-((q-.5)/.13)**2); h = abs(math.sin(math.pi*b)); P.update(sq=.12*(h-.45), yaw=.16*math.sin(TAU*p), tilt=.06*math.sin(TAU*p), clap=k, smile=.35+.65*k, shut=1 if .43 < q < .66 else 0, lf=.35*h, rf=.35*h, la=.2, ra=.2)
    if m == 'boogie':     # double-time wiggle: hips left-right on every beat, two big jumps in the last half
        s = math.sin(2*TAU*p); hop = abs(math.sin(2*TAU*p)) if p >= .5 else 0; P.update(tilt=.13*s*(1 if p < .5 else .45), yaw=.30*math.sin(TAU*p), sq=.10*math.cos(4*TAU*p)*(1 if p < .5 else 0)+(.16*(hop-.45) if p >= .5 else 0)*ss((p-.5)/.05)*ss((1-p)/.05), smile=.7+.3*math.cos(2*TAU*p), la=.35+.9*(hop if p >= .5 else st(2*p)), ra=.35+.9*(hop if p >= .5 else st(2*p+.5)), lf=.6*(hop if p >= .5 else st(2*p)), rf=.6*(hop if p >= .5 else st(2*p+.5)), shut=1 if .86 < p < .96 else 0)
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
    for o, sx, u in ((arms[0], -1, P['la']), (arms[1], 1, P['ra'])): k = P['clap']; o.rotation_euler = Euler((-.2*k, -sx*(u-.1)*(1-k), sx*-1.75*k)); o.location = Vector((sx*(ARM[0]-.06), -.18, ARM[1])).lerp(Vector((sx*.30, -.90, -.78 if c not in ('burger',) else -.42)), k)
    for o, sx, u in ((feet[0], -1, P['lf']), (feet[1], 1, P['rf'])): o.location = (sx*FX, -.10-.08*u, FEET+.16+.20*u); o.rotation_euler = Euler((-.35*u, 0, 0))
run(c, apply, STILL)
