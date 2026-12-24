"""Sea cast: eight swimmers, transparent beat-locked loops. moves: sway spin clap boogie float | stills: shellfull shellbot shelltop (treasure clam)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import bmesh
c = a.char; FEET = -.70; STILL = a.move.startswith('shell')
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
def pillow(out, ry, colour, cy=0., e=2.4, n=320, m=150, par=None, warp=None, core=0.):
    """puffy cushion with any outline: out(theta)->x,z ; colour(x, y, z, rad)"""
    th = np.linspace(0, TAU, n, endpoint=False); ox, oz = out(th); ph = np.linspace(-math.pi/2, math.pi/2, m+1); k = 2/e; R = np.cos(ph).clip(0)**k; Y = np.sign(np.sin(ph))*np.abs(np.sin(ph))**k*ry
    w_ = (R[:, None] if core else 1.); x = R[:, None]*(ox*w_+(1-w_)*core*np.cos(th)*(1 if abs(ox[0]) > abs(oz[0]) else 0)+(1-w_)*core*np.sin(th)*(0 if abs(ox[0]) > abs(oz[0]) else 1)); z = R[:, None]*(oz*w_+(1-w_)*core*(np.sin(th) if abs(ox[0]) > abs(oz[0]) else np.cos(th))); y = np.repeat((Y+cy)[:, None], n, 1); rad = np.repeat(R[:, None], n, 1); V = np.stack([x, y, z], -1).reshape(-1, 3); C = np.array(colour(V[:, 0], V[:, 1], V[:, 2], rad.ravel()))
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
flop = None; ARM = (.95, -.30); arms = []; tubes = []
class Tube:
    """a soft arm made of n points; set() moves it every frame"""
    def __init__(s, m, r0, r1, par=None, n=26):
        cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.; cu.bevel_resolution = 7; cu.use_fill_caps = True; s.sp = cu.splines.new('POLY'); s.sp.points.add(n-1); s.n = n; s.o = bpy.data.objects.new('t', cu); COL.objects.link(s.o); s.o.parent = par or body; cu.materials.append(m); s.sp.use_smooth = True
        for i, p in enumerate(s.sp.points): t = i/(n-1); p.radius = (r0+(r1-r0)*t**.8)*(1 if t < .93 else max(.25, 1-((t-.93)/.07)**2*.75))
    def set(s, fn):
        for i, p in enumerate(s.sp.points): x, y, z = fn(i/(s.n-1)); p.co = (x, y, z, 1)
        s.o.data.update_tag()
def fin(m, sx, out, r=.34, l=.42, tk=.10, ang=.5):
    """paddle on an empty at the body side, pointing out"""
    s = empty(body, (sx*(ARM[0]-.06), -.18, ARM[1])); ball(m, (sx*l*.75, -.04, -.10), (l, tk, r*.62), s, rot=(0, sx*ang*.6, 0)); arms.append(s); return s
def wave(P, k=2, ph=0.): return math.sin(TAU*(k*P['p']+ph))
rr = np.random.default_rng(6)
if not STILL:
    if c == 'fish':
        def col(x, y, z, r): b1 = step(np.abs(x-.52+.10*z*z), .10, .03)*-1+1; b2 = step(np.abs(x+.80+.1*z*z), .07, .03)*-1+1; k = np.maximum(b1, b2); a_ = lerp('#ffd52a', '#ffab1f', np.clip(.5-z*.6, 0, 1)); return a_*(1-k)+L3('#2f7bff')*k
        ob = pillow(ell(1.04, .86, 0, 2.05), .70, col, e=2.05); face(tree(ob), .33, .10, .98, -.18, .24, '#ff8a5c'); fm = mat('fin', '#2f7bff', rough=.3); ym = mat('fin2', '#ffb52a', rough=.3)
        tl = empty(body, (.92, .05, .02)); [ball(ym, (.36, 0, .24*s_), (.40, .09, .20), tl, rot=(0, -.70*s_, 0)) for s_ in (1, -1)]; ds = empty(body, (.10, .05, .74)); [ball(fm, (.10+.20*i, 0, .10-.04*i), (.24, .08, .22-.03*i), ds, rot=(0, .5, 0)) for i in range(3)]; ball(ym, (.12, .03, -.86), (.22, .07, .16), body, rot=(0, .5, 0))
        ARM = (.86, -.26); fin(fm, -1, 1, .30, .30); fin(fm, 1, 1, .26, .24)
        def flop(P, L): d = -(P['tilt']-L['tilt']); tl.rotation_euler = Euler((0, d*2+.10*wave(P), .75*wave(P, 2, .1)+.15*wave(P, 4))); ds.rotation_euler = Euler((0, d*2.5, 0))
    if c == 'octopus':
        ob = spun([(0, 1.12), (.40, 1.08), (.74, .86), (.92, .50), (.92, .12), (.80, -.22), (.66, -.42), (.60, -.56), (0, -.60)], lambda x, y, z: lerp('#a05cff', '#7b3df0', np.clip(.35-z*.7, 0, 1)), sy=.92); face(tree(ob), .36, .28, 1.0, -.04, .26, '#ff8fc8'); tm = mat('tent', '#9450fb', rough=.28)
        sp = mat('spot', '#c79bff', rough=.3); [ball(sp, (x, y, z), (r_, .05, r_*.8), body) for x, y, z, r_ in ((-.42, -.52, .86, .10), (-.20, -.46, .98, .065), (.52, -.50, .80, .08))]
        T_ = [(Tube(tm, .20, .075), an, i*.17) for i, an in enumerate((-1.25, -.85, -.42, 0, .42, .85, 1.25))]
        def flop(P, L):
            d = -(P['tilt']-L['tilt'])*4; up = P['ra']*.25
            for t_, an, ph in T_:
                def fn(t, an=an, ph=ph): s_ = math.sin(an); w = .20*t*math.sin(TAU*(2*P['p']+ph-.55*t)); return (s_*(.50+.80*t)+w*math.cos(an)+d*t*t, -.30*math.cos(an)*(1+.5*t)-.05, -.42-.62*t*(1.15-abs(s_)*.75)+.42*abs(s_)*t*t+up*abs(s_)*t+.10*t*math.sin(TAU*(2*P['p']+ph)))
                t_.set(fn)
    if c == 'jelly':
        ob = spun([(0, 1.0), (.42, .96), (.80, .76), (1.02, .40), (1.10, .02), (1.08, -.20), (.98, -.30), (.70, -.24), (0, -.16)], lambda x, y, z: lerp('#ff9ad6', '#ff5fb4', np.clip(.6-z*.9, 0, 1)), sy=.92, warp=lambda V: V*np.c_[1+.045*np.sin(np.arctan2(V[:, 0], -V[:, 1])*12)*np.clip(.1-V[:, 2], 0, .4)/.4, 1+.045*np.sin(np.arctan2(V[:, 0], -V[:, 1])*12)*np.clip(.1-V[:, 2], 0, .4)/.4, np.ones(len(V))]); face(tree(ob), .38, .30, 1.0, .02, .25, '#ffd0ea')
        sp = mat('spot', '#ffd3ee', rough=.25); T0 = tree(ob); [ball(sp, tuple(h[0]+h[1]*.004), (r_, r_*.5, r_*.8), body) for x, z, r_ in ((-.55, .70, .09), (-.30, .84, .06), (.48, .76, .08)) for h in [T0.ray_cast(Vector((x, -5, z)), Vector((0, 1, 0)))] if h[0]]
        tm, tw = mat('tent', '#ff86cc', rough=.3), mat('tent2', '#ffd3ee', rough=.3); T_ = [(Tube(tm if i % 2 else tw, .105 if i % 2 else .14, .045), x, i*.21) for i, x in enumerate((-.80, -.52, -.26, 0, .26, .52, .80))]
        def flop(P, L):
            d = -(P['tilt']-L['tilt'])*5; ln = 1.0-P['sq']*1.6
            for t_, x, ph in T_: t_.set(lambda t, x=x, ph=ph: (x*(1-.12*t)+.13*(.25+t)*math.sin(TAU*(2*P['p']+ph-.8*t))+d*t*t, -.18+.20*abs(x), -.22-(1.02-.25*abs(x))*t*ln))
    if c == 'crab':
        ob = pillow(ell(1.10, .72, -.10, 2.35), .72, lambda x, y, z, r: lerp('#ff5242', '#ff8a5a', np.clip(-.1-z, 0, .6)*1.2), e=2.2); face(tree(ob), .38, .06, 1.0, -.24, .27, '#ffc0a8'); rm_ = mat('claw', '#ff4334', rough=.28); T_ = []
        dots = mat('dot', '#ffb199', rough=.3); T0 = tree(ob); [ball(dots, tuple(h[0]), (r_, r_*.5, r_*.75), body) for x, z, r_ in ((-.70, .36, .08), (-.52, .47, .05), (.66, .39, .07)) for h in [T0.ray_cast(Vector((x, -5, z)), Vector((0, 1, 0)))] if h[0]]
        for sx in (-1, 1):
            for i in range(3): T_.append((Tube(rm_, .095, .045, n=14), sx, i))
            s = empty(body, (sx*.92, -.22, .0)); skin(chain([(0, 0, 0, .12), (sx*.20, -.05, .16, .12), (sx*.26, -.06, .38, .14)]), flat('#ff5242'), SK, s, .024, 4); cl = empty(s, (sx*.27, -.06, .44)); ball(rm_, (0, 0, .14), (.27, .18, .25), cl); ball(rm_, (-sx*.15, 0, .40), (.115, .13, .24), cl, rot=(0, sx*.35, 0)); ball(rm_, (sx*.17, 0, .37), (.10, .12, .20), cl, rot=(0, -sx*.45, 0)); arms.append(s); s['cl'] = 1
        ARM = (.98, 0.)
        def flop(P, L):
            for t_, sx, i in T_: k = .5+.5*math.sin(TAU*(2*P['p']+i*.33+(0 if sx > 0 else .5))); t_.set(lambda t, sx=sx, i=i, k=k: (sx*(.62-.16*i+(.44-.05*i)*t+.10*t*t), -.10-.06*i, -.56-.06*i+.16*math.sin(math.pi*t)*(.6+.8*k)-.42*t*t))
    if c == 'turtle':
        def sh(x, y, z, r):
            u_, w_ = x*2.3, z*2.3; row = np.round(w_/.87); cx = np.round(u_-.5*(row % 2))+.5*(row % 2); d = np.maximum(np.abs(u_-cx), np.abs(w_-row*.87)*1.05); e_ = step(d, .42, .06); rim = step(r, .90, .03); a_ = lerp('#2fae5e', '#1f8f55', np.clip(d*1.4, 0, 1))*(1-e_)+L3('#8fe07a')*e_; return a_*(1-rim)+L3('#ffd98a')*rim
        pillow(ell(1.10, .98, .06, 2.1), .50, sh, cy=.30, e=2.2); sk_ = '#8ee06a'; hd = empty(body, (0, 0, 0)); ob = pillow(ell(.72, .64, .10, 2.1), .55, lambda x, y, z, r: lerp('#9bea72', '#74cf58', np.clip(.3-z, 0, 1)), cy=-.42, e=2.1, par=hd); body_, globals()['body'] = body, hd; face(tree(ob), .31, .20, .90, -.08, .23, '#ff9a8a'); globals()['body'] = body_; fm = mat('flip', '#84da62', rough=.3)
        ARM = (.86, -.12); fin(fm, -1, 1, .40, .46, .12, .9); fin(fm, 1, 1, .40, .46, .12, .9); bk = [empty(body, (sx*.55, .05, -.70)) for sx in (-1, 1)]; [ball(fm, (sx*.12, 0, -.20), (.18, .11, .28), o_, rot=(0, -sx*.4, 0)) for sx, o_ in zip((-1, 1), bk)]
        def flop(P, L): d = -(P['tilt']-L['tilt']); hd.location = (d*1.3, 0, .06*P['sq']*6); hd.rotation_euler = Euler((0, d*1.2, 0)); bk[0].rotation_euler = Euler((0, .45*wave(P), 0)); bk[1].rotation_euler = Euler((0, .45*wave(P, 2, .5), 0))
    if c == 'whale':
        def col(x, y, z, r): b_ = step(z+.10*np.cos(x*1.6), -.34, .03)*-1+1; b_ = b_*(y < .25)[:, None]; gr = .5+.5*np.sin(x*19); a_ = lerp('#3f9bff', '#2b78ea', np.clip(.2-z*.7, 0, 1)); bel = lerp('#ffffff', '#cfe4ff', np.clip(gr*1.5-.8, 0, 1)); return a_*(1-b_)+bel*b_
        ob = pillow(ell(1.16, .90, .0, 2.3), .86, col, e=2.15); face(tree(ob), .46, .14, 1.0, -.12, .27, '#ffa0b8'); fm = mat('fin', '#3189f5', rough=.28); tl = empty(body, (.62, .60, .10)); [ball(fm, (sx*.34, 0, .92), (.40, .12, .20), tl, rot=(0, -sx*.45, 0)) for sx in (-1, 1)]; skin(chain([(0, 0, 0, .30), (0, .05, .45, .20), (0, 0, .86, .15)]), flat('#3189f5'), SK, tl, .03, 4)
        ARM = (1.10, -.28); fin(fm, -1, 1, .34, .36, .12, .8); fin(fm, 1, 1, .34, .36, .12, .8); wm = mat('water', '#a9dcff', rough=.08, coat=1); dr = [(ball(wm, (0, 0, 0), (.1,)*3, body, seg=20), i) for i in range(9)]
        def flop(P, L):
            d = -(P['tilt']-L['tilt']); tl.rotation_euler = Euler((.18*wave(P), d*2, 0))
            for o_, i in dr: q = (2*P['p']+i/9*1.0) % 1; sx = ((i*5) % 9)/4-1; o_.location = (-.22+sx*.40*q**.8, -.10, .86+1.75*q-1.55*q*q); k = min(1, q*6)*min(1, (1-q)*4); o_.scale = Vector((.10, .10, .12))*max(.02, k)
    if c == 'star':
        out = lambda th: ((lambda r_: (r_*np.sin(th), r_*np.cos(th)-.04))(.86+.36*np.cos(5*th)+.05*np.cos(10*th)))
        ob = pillow(out, .46, lambda x, y, z, r: lerp('#ff8a4a', '#ff6a4e', np.clip(np.hypot(x, z)*.9-.2, 0, 1)), e=2.0, core=.80); face(tree(ob), .25, .10, .82, -.14, .20, '#ffd0a8'); sp = mat('spot', '#ffd08a', rough=.35); T0 = tree(ob)
        for k in range(5):
            for rad_, r_ in ((.72, .070), (.90, .055), (1.04, .038)): an = TAU*k/5; h = T0.ray_cast(Vector((rad_*math.sin(an), -5, rad_*math.cos(an)-.04)), Vector((0, 1, 0))); h[0] and ball(sp, tuple(h[0]), (r_, .035, r_), body, seg=20)
        base = np.array([v.co for v in ob.data.vertices])
        def flop(P, L): pass
    if c == 'puffer':
        ob = pillow(ell(1.0, .96, 0, 2.05), .92, lambda x, y, z, r: (lambda k: lerp('#1fc7b6', '#14a89e', np.clip(.5+.5*np.sin(x*9)*np.sin(z*9+y*7), 0, 1)*.6)*(1-k)+L3('#fff3d6')*k)((step(z+.12*np.cos(x*2), -.22, .05)*-1+1)*(y < .5)[:, None]), e=2.05); face(tree(ob), .42, .14, 1.05, -.16, .25, '#ff9a8a'); sm = mat('spk', '#ffd76a', rough=.3); T0 = tree(ob)
        for i in range(70):
            z = 1-2*(i+.5)/70; an = i*2.39996; v_ = Vector((math.sqrt(1-z*z)*math.sin(an), -math.sqrt(1-z*z)*math.cos(an), z))
            if v_.y < -.45 and abs(v_.x) < .82 and -.62 < v_.z < .62: continue
            h = T0.ray_cast(Vector((0, 0, 0)), v_)
            if h[0]: bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=.075, radius2=.012, depth=.24, location=h[0]+v_*.08); o = bpy.context.object; o.rotation_euler = v_.to_track_quat('Z', 'Y').to_euler(); smooth(o); o.data.materials.append(sm); o.parent = body
        fm = mat('fin', '#ffb52a', rough=.3); ARM = (.98, -.12); fin(fm, -1, 1, .30, .26); fin(fm, 1, 1, .30, .26); tl = empty(body, (0, .85, .1)); ball(fm, (0, .2, .1), (.10, .3, .32), tl)
        def flop(P, L): k = 1+.10*math.sin(TAU*2*P['p']+.6)+max(0, P['sq'])*.5; body.scale = (k, k, k)
        PUFF = True
else:
    CC = dict(fish='#ffb52a', octopus='#a05cff', jelly='#ff7cc4', crab='#ff5a4a', turtle='#4fc46a', whale='#4a9dff', star='#ff8a4a', puffer='#2fcfc0')[c]; sm_ = mat('pearlin', '#ffe9f3', rough=.2, coat=.8)
    def valve(par, up, z0):
        """scalloped shell half: a fan bowl"""
        n, m = 180, 46; V = []
        for i in range(m+1):
            for j in range(n): t = i/m; an = TAU*j/n; rib = 1+.035*math.cos(an*22)*t; R_ = t*rib; x = 1.24*R_*math.sin(an); y = -.92*R_*math.cos(an); V.append((x, y, z0+up*(.72*(1-t**2.3)**.8+.02*math.cos(an*22)*t)))
        V = np.array(V); F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(m) for j in range(n)]; an = np.arctan2(V[:, 0], -V[:, 1]/.74); C = lerp(CC, '#ffffff', np.clip(.5+.5*np.cos(an*22), 0, 1)**2*.38); o = finish(V, F, C, par=par); q = o.modifiers.new('s', 'SOLIDIFY'); q.thickness = .07; q.offset = -1; return o
    if a.move != 'shelltop': valve(body, -1, -.30)
    if a.move == 'shellfull': valve(body, 1, -.26)
    if a.move == 'shelltop': valve(body, 1, -.36)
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
    if len(arms) == 2:
        for o, sx, u in ((arms[0], -1, P['la']), (arms[1], 1, P['ra'])):
            k = P['clap']; fl = .30*math.sin(TAU*4*p)*(1-k)
            if c == 'crab': o.rotation_euler = Euler((-.15*k, sx*(-.10-.35*u+.05*fl)*(1-k)-sx*.40*k, 0)); o.location = Vector((sx*.92, -.22, 0)).lerp(Vector((sx*.60, -.10, .52)), k)
            else: o.rotation_euler = Euler((-.2*k, -sx*(u*.8-.1+fl)*(1-k), sx*-1.35*k)); o.location = Vector((sx*(ARM[0]-.06), -.18, ARM[1])).lerp(Vector((sx*.62, -.86, ARM[1]-.12)), k)
    pass
run(c, apply, STILL)
