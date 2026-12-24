"""Planet Bop choreography: turns the 3D dance loops into staged scenes at 1080p60, locked to the beat.
python3 planetbop/video.py --frames FRAMES --out OUT [--only 1,4] [--still 3@12.5] [--h 1080] [--fps 60]"""
import numpy as np, cv2, argparse, os, math, subprocess, sys, functools
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
cv2.setNumThreads(1)
W0, H0 = 1920, 1080; SPB = .6; STILL = ('egg',); SKY = 'stars'; TAU = math.tau
CH = ['sun', 'earth', 'saturn', 'jupiter', 'mars', 'neptune']
GLOW = dict(sun=(255, 170, 30), earth=(40, 130, 255), saturn=(255, 150, 90), jupiter=(255, 110, 70), mars=(255, 60, 50), neptune=(130, 80, 255))
FONT = None
# ------------------------------------------------------------------ easing
def ss(x): x = min(1, max(0, x)); return x*x*(3-2*x)
def back(x): x = min(1, max(0, x)); c = 1.4; return 1+(c+1)*(x-1)**3+c*(x-1)**2
def rnd(i): return (math.sin(i*127.1+311.7)*43758.5453) % 1
# ------------------------------------------------------------------ moves -> travel (measured: sway once per 4 beats, bob once per 2)
def I(c, x, y, u, move='sway', ph=0., b=0., travel=1., blur=0, a=1., z=None, rot=0., amp=1.):
    """one character. x,y centre in screen heights from the middle (y up); u = size (1 = body about 40% of the height)"""
    p = (b/4+ph) % 1; dx = dy = 0
    if move == 'sway': dx = .115*math.sin(TAU*p); dy = .062*math.cos(2*TAU*p)
    if move == 'clap': dx = .045*math.sin(TAU*p); dy = .042*math.cos(4*TAU*p)
    if move == 'spin': g = ss((p-.16)/.5); dy = .13*math.sin(math.pi*g)-.035*ss(p/.16)*(1-ss((p-.16)/.12))
    if move == 'float': p = (b/8+ph) % 1; dx = .05*math.sin(TAU*p); dy = .035*math.sin(2*TAU*p)
    return dict(c=c, m=move, p=p, x=x+dx*u*travel*amp, y=y+dy*u*travel*amp, u=u, blur=blur, a=a, z=u if z is None else z, rot=rot)
def mix(b, k=16, seq=('sway', 'sway', 'sway', 'spin')):
    """sway for three bars, spin on the fourth"""
    return seq[int(b//4) % len(seq)]
def enter(b, d, side, dur=2.5):
    """offset (dx,dy) for sliding in at the start and out at the end"""
    e = back(b/dur); o = ss((b-(d-2.0))/2.0); vx, vy = side; return vx*(1-e)+vx*o*1.0, vy*(1-e)+vy*o*1.0
# ------------------------------------------------------------------ scenes: f(b, d) -> (instances, overlays, glow)
def solo(c, side=(0, -1.25), out=(0, 1.3), name=True, u=1.32, seq=('sway', 'clap', 'sway', 'spin')):
    def f(b, d):
        e = back(b/2.5); o = ss((b-(d-2))/2); x = side[0]*(1-e)+out[0]*o; y = side[1]*(1-e)+out[1]*o
        ov = [('text', c.capitalize(), 0, -.385, .115, back((b-3)/1.2)*(1-ss((b-13)/1)))] if name and 3 < b < 14 else []
        return [I(c, x, y+.05, u, mix(b, seq=seq), 0, b)], ov, (c, x, y+.05, .30*e*(1-o))
    return f
def trio(c, l, r, u=1.18, su=.74, seq=('sway', 'sway', 'clap', 'spin'), burst=False):
    def f(b, d):
        m = mix(b, seq=seq); ex, ey = enter(b, d, (0, -1.3)); e1 = back((b-3)/2); o = ss((b-(d-2.5))/2)
        s = [I(c, ex, ey+.02, u, m, 0, b)]
        for k, (cc, sx) in enumerate(((l, -1), (r, 1))):
            s.append(I(cc, sx*(.60+(1-e1)*.9+o*.9), -.06, su, 'sway' if m == 'spin' else m, .25*k if m == 'sway' else 0, b))
        return s, [('burst', 0, .02, b)] if burst and m == 'clap' else [], (c, ex, ey, .22)
    return f
def row(cs, u=.70, canon=.09, move=('clap', 'clap', 'sway', 'spin'), gap=.335, y=0., arc=0.):
    n = len(cs)
    def f(b, d):
        m = mix(b, seq=move); out = []
        for i, c in enumerate(cs):
            k = i-(n-1)/2; e = back((b-i*.5)/2); o = ss((b-(d-2.4)-i*.12)/1.6)
            out.append(I(c, k*gap, y+(e-1)*1.1+o*1.2-arc*k*k, u, m, -canon*i if m != 'clap' else 0, b))
        return out, [], None
    return f
def peek(order, u=.95):
    """black, then someone pops up from an edge, waves a dance bar, ducks away. Surprise + pause, the oldest baby game."""
    spots = [(-.52, -1), (.52, -1), (0, -1), (-1, .05), (1, .05), (0, 1)]
    def f(b, d):
        k = int(b//4); t = b % 4
        if k >= len(order): return [], [], None
        c = order[k]; sx, sy = spots[k % len(spots)]; e = back((t-.35)/.9)*(1-ss((t-3.1)/.8))
        if abs(sy) == 1: x, y = sx, sy*(1.05-.80*e)
        else: x, y = sx*(1.50-.98*e), sy
        return [I(c, x, y, u, 'sway', 0, b, amp=.35)], [], (c, x, y, .22*max(0, e))
    return f
def count(cs, base='clap'):
    pos = {1: [(0, 0)], 2: [(-.29, 0), (.33, 0)], 3: [(-.42, 0), (.03, 0), (.48, 0)], 4: [(-.38, .23), (.38, .23), (-.38, -.24), (.38, -.24)],
           5: [(-.42, .23), (.05, .23), (.52, .23), (-.19, -.24), (.29, -.24)], 6: [(-.42, .23), (.05, .23), (.52, .23), (-.42, -.24), (.05, -.24), (.52, -.24)]}
    def f(b, d):
        step = d/len(cs); k = min(len(cs), int(b//step)+1); t = b-(k-1)*step; g = ss(t/1.2); out = []; o = ss((b-(d-2.6))/2.6)
        U = {1: 1.0, 2: .92, 3: .74, 4: .68, 5: .66, 6: .66}
        for i in range(k):
            x1, y1 = pos[k][i]; u = U[k]
            if i < k-1: x0, y0 = pos[k-1][i]; x, y = x0+(x1-x0)*g, y0+(y1-y0)*g; u = U[k-1]+(U[k]-U[k-1])*g
            else: e = back(t/1.2); x, y = x1, y1-(1-e)*1.0; 
            out.append(I(cs[i], x+.17, y-o*1.3, u, base, 0, b, amp=.8))
        return out, [('num', str(k), -.70, .02, .46, back(t/.8)*(1-o))], None
    return f
def fly(cs, seed=1):
    """everyone floats up past the window in three depths: far ones small and dim, near ones big and soft"""
    LAY = [(7, .34, .020, 1, .60, .3), (6, .66, .034, 0, 1., .6), (3, 1.25, .060, 2, 1., .9)]       # how many, size, speed, blur, alpha, depth
    def f(b, d):
        out = []; al = ss(b/2)*(1-ss((b-(d-2))/2))
        for L, (n, u, v, bl, op, z) in enumerate(LAY):
            for i in range(n):
                q = (i*(.382 if n > 3 else .333)+L*.21+seed*.13+b*v) % 1; H = .5+.30*u; y = -H+2*H*q
                x = (((i*(3 if n == 7 else 1)) % n)+.5)/n*2.0-1.0+(.10*(rnd(i+L*9+seed)-.5)); x = x*.92 if n > 3 else (-.78, .74, -.10)[i]*(1 if seed % 2 else -1)
                out.append(I(cs[(i*2+L+seed) % len(cs)], x, y, u, ('sway', 'spin', 'clap')[(i+L) % 3], (i*.25) % 1 if (i+L) % 3 != 2 else 0, b, blur=bl, a=al*op, z=z, amp=.7))
        return out, [], None
    return f
def orbit(b, d):
    e = back(b/2.5); o = ss((b-(d-2.4))/2.4); out = [I('sun', 0, .02-(1-e)*1.3, .80*(1-.0*o), mix(b, seq=('sway', 'clap')), 0, b, z=1.0, amp=.6)]
    for i, c in enumerate(('mars', 'earth', 'jupiter', 'saturn', 'neptune')):
        an = TAU*(i/5+b/32)-1.2; g = back((b-2-i*.6)/2); r = .70*g+o*1.0; dz = -math.sin(an)
        out.append(I(c, r*math.cos(an), .30*math.sin(an)*g+(1-g)*1.2, (.48+.14*dz)*(1 if c != 'jupiter' else 1.1), 'sway', i*.2, b, z=1+dz*.5, amp=.5))
    out[0]['y'] += 1.3*ss((b-(d-2.4))/2.4)
    return out, [], ('sun', 0, 0, .32*e*(1-o))
def parade(cs, dirn=1, lanes=2, u=.66):
    def f(b, d):
        out = []; n = len(cs)
        for L in range(lanes):
            for i in range(5):
                q = ((i/5)+b/28*(1 if L % 2 == 0 else -1)*dirn+L*.1) % 1; x = -1.35+2.7*q
                out.append(I(cs[(i+L*2) % n], x, (.25 if L == 0 else -.25), u, 'spin' if L == 0 else 'sway', i*.2, b, amp=.8))
        al = ss(b/2)*(1-ss((b-(d-1.5))/1.5)); [q.update(a=al) for q in out]
        return out, [], None
    return f
def wheel(cs, u=.62, r=.33, spd=1/32):
    def f(b, d):
        g = back(b/3); o = ss((b-(d-2.4))/2.4); out = []; n = len(cs)
        for i, c in enumerate(cs):
            an = TAU*(i/n+b*spd); rr = r*g*(1+.10*math.cos(TAU*b/2))+o*1.2
            out.append(I(c, rr*1.70*math.cos(an), rr*math.sin(an), u*g, mix(b+i*0, seq=('sway', 'sway', 'clap', 'spin')), 0, b, amp=.35))
        return out, [('burst', 0, 0, b)] if int(b//4) % 4 == 2 else [], None
    return f
def swap(cs):
    """six on a grid; every bar the whole grid steps round one place"""
    P = [(-.55, .23), (0, .23), (.55, .23), (.55, -.24), (0, -.24), (-.55, -.24)]
    def f(b, d):
        k = int(b//4); g = ss((b % 4-2.6)/1.4); out = []; e = back(b/2); o = ss((b-(d-2))/2)
        for i, c in enumerate(cs):
            (x0, y0), (x1, y1) = P[(i+k) % 6], P[(i+k+1) % 6]; out.append(I(c, x0+(x1-x0)*g, y0+(y1-y0)*g+(e-1)*1.4-o*1.4, .68, 'clap', 0, b, amp=.8))
        return out, [], None
    return f
def close(cs):
    """big friendly faces, one per two bars"""
    def f(b, d):
        k = min(len(cs)-1, int(b//8)); t = b-k*8; e = ss(t/2)*(1-ss((t-6)/2)); c = cs[k]; sx = 1 if k % 2 else -1
        return [I(c, sx*(1-e)*1.9, -.02, 1.62, 'sway' if t < 4 else 'clap', 0, b, amp=.55)], [], (c, sx*(1-e)*1.9, 0, .3*e)
    return f
def title(b, d):
    e = back((b-1)/2.5); o = ss((b-(d-1.5))/1.5); s = [I(c, k*.40, -.30-(1-back((b-1.5-i*.5)/1.8))*1.0-o*.9, .64, 'clap' if b > 8 else 'sway', 0 if b > 8 else i*.1, b, amp=.7) for i, (c, k) in enumerate((('mars', -1), ('sun', 0), ('earth', 1)))]
    return s, [('title', 'Planet Bop', 0, .20, .25, e*(1-o))] if b > 1 else [], None
def dream(b, d):
    out = []; al = ss(b/4)*(1-ss((b-(d-6))/6)); P = [(-.60, .20, .52), (.02, .27, .46), (.60, .16, .55), (-.36, -.22, .50), (.30, -.25, .58), (-.86, -.18, .36)]
    for i, (c, (x, y, u)) in enumerate(zip(('mars', 'earth', 'neptune', 'sun', 'saturn', 'jupiter'), P)): out.append(I(c, x+.05*math.sin(TAU*b/64+i), y, u, 'float', i*.17, b, a=al))
    return out, [], None
def night(c):
    def f(b, d):
        e = ss(b/7); o = ss((b-(d-8))/8); return [I(c, .0, .0-(1-e)*.85-o*.25, 1.1, 'float', 0, b, a=1-o)], [], (c, 0, -(1-e)*.85, .20*(.4+.6*e)*(1-o))
    return f
def dark(b, d): return [], [], None
FULL = ['kick', 'clap', 'hat', 'shk', 'bass', 'keys', 'hook', 'fill']
A6 = CH
# (scene, bars, song, music layers)
SHOW = [
 (title, 4, 'bop', ['keys', 'shk', 'pad', 'fill']),
 (solo('sun'), 8, 'bop', ['kick', 'clap', 'bass', 'keys', 'shk', 'fill']),
 (trio('jupiter', 'mars', 'neptune'), 8, 'bop', FULL),
 (peek(['earth', 'mars', 'saturn', 'neptune', 'sun', 'jupiter', 'earth', 'saturn']), 8, 'bop', ['kick', 'bass', 'shk', 'hook']),
 (row(['mars', 'earth', 'sun', 'neptune', 'jupiter']), 8, 'bop', FULL+['stab']),
 (solo('saturn', side=(-2, 0), out=(2, 0)), 8, 'bop', ['kick', 'clap', 'bass', 'keys', 'hat', 'arp', 'fill']),
 (count(['earth', 'mars', 'sun', 'neptune', 'saturn', 'jupiter']), 12, 'bop', FULL),
 (fly(['mars', 'neptune', 'earth', 'sun', 'saturn']), 8, 'bop', ['pad', 'arp', 'kick', 'bass', 'hook']),
 (wheel(A6), 8, 'bop', FULL+['stab', 'hook8']),
 (dark, 1, 'orbit', ['pad']),
 (solo('earth', side=(0, 1.3), out=(0, -1.3)), 8, 'orbit', ['pad', 'arp', 'kick', 'bass', 'fill']),
 (orbit, 16, 'orbit', ['kick', 'clap', 'hat', 'bass', 'keys', 'arp', 'hook', 'fill']),
 (peek(['neptune', 'jupiter', 'sun', 'mars', 'saturn', 'earth', 'jupiter', 'neptune']), 8, 'orbit', ['kick', 'shk', 'bass', 'arp']),
 (solo('neptune', side=(2, 0), out=(0, 1.3)), 8, 'orbit', ['kick', 'clap', 'bass', 'keys', 'hook', 'shk', 'fill']),
 (parade(['saturn', 'earth', 'mars', 'jupiter', 'neptune']), 8, 'orbit', ['kick', 'clap', 'hat', 'bass', 'keys', 'hook8', 'hook', 'fill']),
 (close(['sun', 'earth', 'jupiter', 'neptune']), 8, 'orbit', ['pad', 'arp', 'bass', 'kick', 'hook']),
 (trio('saturn', 'sun', 'earth', seq=('clap', 'sway', 'clap', 'spin'), burst=True), 8, 'orbit', FULL+['arp']),
 (dark, 1, 'cumbia', ['shk', 'conga']),
 (solo('mars', side=(0, -1.25), out=(-2, 0)), 8, 'cumbia', ['kick', 'cow', 'shk', 'conga', 'bass', 'keys', 'fill']),
 (row(['saturn', 'neptune', 'mars', 'sun', 'earth'], canon=.125, move=('sway', 'spin', 'sway', 'clap'), arc=.05, y=.06), 8, 'cumbia', ['kick', 'cow', 'shk', 'conga', 'bass', 'keys', 'hook', 'clap']),
 (count(['sun', 'saturn', 'earth', 'jupiter', 'mars', 'neptune'], base='sway'), 12, 'cumbia', ['kick', 'shk', 'conga', 'bass', 'keys', 'hook', 'cow', 'fill']),
 (solo('jupiter', side=(-2, 0), out=(0, -1.35), u=1.1), 8, 'cumbia', ['kick', 'clap', 'conga', 'bass', 'keys', 'shk']),
 (fly(A6, seed=4), 8, 'cumbia', ['pad', 'conga', 'bass', 'hook', 'arp']),
 (swap(['sun', 'mars', 'jupiter', 'neptune', 'earth', 'saturn']), 8, 'cumbia', ['kick', 'clap', 'cow', 'shk', 'conga', 'bass', 'keys', 'hook', 'hook8', 'fill']),
 (wheel(['earth', 'saturn', 'sun', 'neptune', 'mars', 'jupiter'], spd=-1/32), 8, 'cumbia', ['kick', 'clap', 'cow', 'shk', 'conga', 'bass', 'keys', 'hook', 'hook8', 'stab', 'fill']),
 (dark, 1, 'sleepy', ['pad']),
 (night('earth'), 12, 'sleepy', ['pad', 'arp', 'hook']),
 (dream, 16, 'sleepy', ['pad', 'arp', 'hook', 'bass']),
 (night('sun'), 12, 'sleepy', ['pad', 'arp']),
]
# ------------------------------------------------------------------ drawing
class Stage:
    def __init__(s, frames, H, W=None):
        s.dir = frames; s.H = H; s.W = W or H*16//9; s.U = H if s.W > H else int(s.W*1.05); s.k = s.U/H0; s.lib = {}; s.tx = {}
        r = np.random.default_rng(9); s.stars = [(int(r.uniform(0, s.W)), int(r.uniform(0, s.H)), r.uniform(.8, 2.1)*s.k, r.uniform(0, TAU), int(r.integers(1, 4)), r.uniform(.25, .7)) for _ in range(70)]
        g = np.linspace(-1, 1, 160); xx, yy = np.meshgrid(g, g); s.gl = np.clip(1-np.hypot(xx, yy), 0, 1)**2.2
    def sprite(s, c, m, f):
        k = (c, m, f)
        if k not in s.lib:
            im = cv2.imread(f'{s.dir}/{c}-{m}-{f:03d}.webp', cv2.IMREAD_UNCHANGED); assert im is not None, k
            a = im[..., 3]; ys, xs = np.where(a > 0); y0, y1, x0, x1 = max(0, ys.min()-3), ys.max()+4, max(0, xs.min()-3), xs.max()+4; h = im.shape[0]
            im = im[y0:y1, x0:x1]; al = im[..., 3:4].astype(np.uint16); rgb = ((im[..., 2::-1].astype(np.uint16)*al+127)//255).astype(np.uint8)
            s.lib[k] = (np.dstack([rgb, im[..., 3]]), x0-h/2, y0-h/2, h)
        return s.lib[k]
    def blit(s, F, src, M, w, h, alpha=1., blur=0):
        cor = np.array([[0, 0], [w, 0], [0, h], [w, h]], float)@M[:, :2].T+M[:, 2]; pad = 3+blur*8
        x0, y0 = np.floor(cor.min(0)-pad).astype(int); x1, y1 = np.ceil(cor.max(0)+pad).astype(int); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(s.W, x1), min(s.H, y1)
        if X1 <= X0 or Y1 <= Y0: return
        M2 = M.copy(); M2[:, 2] -= (X0, Y0); sc = math.hypot(M[0, 0], M[1, 0])
        o = cv2.warpAffine(src, M2, (X1-X0, Y1-Y0), flags=cv2.INTER_LINEAR if sc > .6 else cv2.INTER_AREA)
        if blur:
            q = 4; sm = cv2.resize(o, (max(1, o.shape[1]//q), max(1, o.shape[0]//q)), interpolation=cv2.INTER_AREA); sm = cv2.GaussianBlur(sm, (0, 0), blur*1.4*s.k+.3); o = cv2.resize(sm, (o.shape[1], o.shape[0]))
        if alpha < .995: o = cv2.convertScaleAbs(o, alpha=max(0, alpha))
        R = F[Y0:Y1, X0:X1]; inv = cv2.cvtColor(255-o[..., 3], cv2.COLOR_GRAY2RGB); R[:] = cv2.add(cv2.multiply(R, inv, scale=1/255), o[..., :3])
    def pool(s, F, i, k):
        """soft light on the floor under the feet, tinted like the character"""
        px, py, w = i['pool']; g = (s.gl[..., None]*np.array(GLOW[i['c']])*.42*i['a']).astype(np.uint8); g = np.dstack([g, np.zeros(g.shape[:2], np.uint8)]); a = 2*w*s.U/160
        s.blit(F, g, np.array([[a, 0, s.W/2+px*s.U-80*a], [0, a*.24, s.H/2-py*s.U-80*a*.24]], float), 160, 160)
    def belt(s, F, y, h, off, a=1.):
        """conveyor belt: slats slide by `off` (screen heights); y = centre line, h = height"""
        U = s.U; Y0 = s.H/2-(y+h/2)*U; Y1 = s.H/2-(y-h/2)*U; f = lambda c: tuple(int(q*a) for q in c); q = lambda X, Y: (int(round(X*16)), int(round(Y*16)))
        if a < .02: return
        cv2.rectangle(F, q(0, Y0), q(s.W, Y1), f((38, 30, 66)), -1, cv2.LINE_AA, 4); sp = .30*U; x = (off*U) % sp-sp; sl = .10*U
        while x < s.W+sp: cv2.fillPoly(F, [np.array([q(x+sl, Y0), q(x+sl+.012*U, Y0), q(x+.012*U, Y1), q(x, Y1)], np.int32)], f((62, 50, 104)), cv2.LINE_AA, 4); x += sp
        cv2.rectangle(F, q(0, Y0-.008*U), q(s.W, Y0), f((104, 84, 168)), -1, cv2.LINE_AA, 4); cv2.rectangle(F, q(0, Y1), q(s.W, Y1+.045*U), f((78, 60, 136)), -1, cv2.LINE_AA, 4); cv2.rectangle(F, q(0, Y1+.045*U), q(s.W, Y1+.052*U), f((22, 16, 42)), -1, cv2.LINE_AA, 4)
    def spots(s, F, t, a):
        """mirror-ball light: big soft coloured spots gliding along slow curves"""
        for i in range(9):
            col = ((255, 80, 160), (70, 160, 255), (120, 255, 190), (255, 190, 70), (170, 100, 255))[i % 5]; x = .95*math.sin(t*.11*(1+.13*(i % 3))+i*2.4); y = .42*math.sin(t*.083*(1+.17*(i % 4))+i*1.7); R = (.15+.05*(i % 3))*s.U; g = (s.gl[..., None]**.6*np.array(col)*.20*a).astype(np.uint8); g = np.dstack([g, np.zeros(g.shape[:2], np.uint8)]); k = 2*R/160; s.blit(F, g, np.array([[k, 0, s.W/2+x*s.U-R], [0, k*.72, s.H/2-y*s.U-R*.72]], float), 160, 160)
    def bubble(s, F, x, y, r, a=1., wob=0.):
        if a < .02 or r <= 0: return
        if 'bub' not in s.tx:
            n = 400; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); d = np.hypot(xx-n/2, yy-n/2)/(n/2-3); inn = np.clip((1-d)*(n/2-3)/1.5, 0, 1); rim = np.clip((d-.62)/.38, 0, 1)**3.2*inn; an = np.arctan2(yy-n/2, xx-n/2); c_ = np.stack([150+90*np.sin(an*2+.5), 200+40*np.sin(an+2), np.full_like(an, 255)], -1); A = rim*.85+.05*inn; hl = np.exp(-(((xx-n*.31)/(n*.075))**2+((yy-n*.25)/(n*.05))**2)); hl2 = np.exp(-(((xx-n*.68)/(n*.03))**2+((yy-n*.76)/(n*.024))**2)); rgb = c_*A[..., None]+255*np.maximum(hl, hl2*.7)[..., None]; al = np.clip(A*.45+np.maximum(hl, hl2*.7), 0, 1)*255
            s.tx['bub'] = np.dstack([np.clip(rgb, 0, 255), al]).astype(np.uint8)
        kx = 2*r*s.U/400*(1+.035*math.sin(wob)); ky = 2*r*s.U/400*(1-.035*math.sin(wob)); s.blit(F, s.tx['bub'], np.array([[kx, 0, s.W/2+x*s.U-200*kx], [0, ky, s.H/2-y*s.U-200*ky]], float), 400, 400, a)
    def popring(s, F, x, y, r, t):
        """a bubble bursting: a dozen droplets fly out and fade, t 0..1"""
        if not 0 <= t < 1: return
        for i in range(14): an = TAU*i/14+.2; q = r*(1+.55*ss(t))*(1+.08*(i % 3)); v = 1-t; cv2.circle(F, (int((s.W/2+(x+q*math.cos(an))*s.U)*8), int((s.H/2-(y+q*math.sin(an)-.10*t*t)*s.U)*8)), max(8, int((.018+.010*(i % 2))*s.U*v*8)), (int(150*v), int(215*v), int(255*v)), -1, cv2.LINE_AA, 3)
    def stroke(s, F, col, pts, p, w, a=1., fill=0.):
        """waxy crayon line: the first p of pts (n,2 screen heights from the middle), w thick; fill = how much of the inside is scribbled in"""
        if a < .01 or p <= 0 or len(pts) < 2: return
        if not hasattr(s, 'grain'): g = np.random.default_rng(3).random((s.H, s.W)).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), 1.1*s.k+.2); g = (g-g.mean())/g.std(); s.grain = np.clip(230+32*g, 110, 255).astype(np.uint8); yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32); s.hatch = np.clip(200+75*np.sin((xx*.8+yy*.6+9*s.k*np.sin(yy/(60*s.k)))/(6.2*s.k)), 60, 255).astype(np.uint8); s.diag = (xx*.8+yy*.6)
        P = np.stack([s.W/2+pts[:, 0]*s.U, s.H/2-pts[:, 1]*s.U], 1); m = p*(len(P)-1); k = int(m); Q = P[:k+1]
        if k < len(P)-1: Q = np.vstack([Q, P[k]+(P[k+1]-P[k])*(m-k)])
        pad = w*s.U+3; lo = np.maximum(0, np.floor(P.min(0)-pad)).astype(int); hi = np.minimum((s.W, s.H), np.ceil(P.max(0)+pad)).astype(int)
        if (hi <= lo).any(): return
        M = np.zeros((hi[1]-lo[1], hi[0]-lo[0]), np.uint8); cv2.polylines(M, [np.round((Q-lo)*16).astype(np.int32)], False, 255, max(2, int(w*s.U)), cv2.LINE_AA, 4); sl = (slice(lo[1], hi[1]), slice(lo[0], hi[0])); M = cv2.multiply(M, s.grain[sl], scale=1/255)
        if fill > .01:
            I = np.zeros_like(M); cv2.fillPoly(I, [np.round((P-lo)*16).astype(np.int32)], 255, cv2.LINE_AA, 4); D = s.diag[sl]; d0, d1 = float(D.min()), float(D.max()); wipe = np.clip((d0+(d1-d0+40*s.k)*fill-D)/(20*s.k), 0, 1); I = cv2.multiply(I, cv2.multiply(s.hatch[sl], s.grain[sl], scale=1/255), scale=.92/255); I = (I*wipe).astype(np.uint8); M = cv2.max(M, I)
        if a < .995: M = cv2.convertScaleAbs(M, alpha=a)
        M3 = cv2.cvtColor(M, cv2.COLOR_GRAY2RGB); R = F[sl]; R[:] = cv2.add(cv2.multiply(R, 255-M3, scale=1/255), cv2.multiply(M3, np.array(col, np.float64).reshape(1, 3).tolist()[0]+[0], scale=1/255) if False else (M3.astype(np.uint16)*np.array(col, np.uint16)//255).astype(np.uint8))
    def text(s, t, px, kind):
        k = (t, px, kind)
        if k not in s.tx:
            f = ImageFont.truetype(FONT, px); 
            try: f.set_variation_by_axes([700])
            except Exception: pass
            sw = max(2, px//11); w = int(f.getlength(t))+sw*6; h = int(px*1.7); im = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(im); x = sw*3
            cols = ['#ffd21f', '#4fb4ff', '#ff6b5a', '#8f6bff', '#45d86a', '#ff8fc0'] if kind == 'title' else ['#ffffff'] if kind == 'text' else ['#ffd21f']
            X = [x+f.getlength(t[:i]) for i in range(len(t))]; ink = '#1a1440' if kind != 'num' else '#7a3cff'; sk = sw if kind != 'text' else sw//2
            for q, ch in zip(X, t): d.text((q, h*.5), ch, font=f, fill=ink, anchor='lm', stroke_width=sk, stroke_fill=ink)
            for i, (q, ch) in enumerate(zip(X, t)): d.text((q, h*.5), ch, font=f, fill=cols[i % len(cols)], anchor='lm')
            A = np.array(im); A[..., :3] = (A[..., :3].astype(np.uint16)*A[..., 3:4]//255).astype(np.uint8); s.tx[k] = A
        return s.tx[k]
    def star5(s, col):
        k = ('star', col)
        if k not in s.tx:
            n = 96; P = [(n/2+math.sin(i*TAU/10)*(n*.36 if i % 2 == 0 else n*.19), n/2-math.cos(i*TAU/10)*(n*.36 if i % 2 == 0 else n*.19)) for i in range(10)]; m = np.zeros((n, n), np.uint8)
            cv2.fillPoly(m, [np.array(P, np.int32)], 255, cv2.LINE_AA); cv2.polylines(m, [np.array(P, np.int32)], True, 255, 12, cv2.LINE_AA); a = m[..., None].astype(np.uint16); s.tx[k] = np.dstack([(np.array(col, np.uint16)[None, None]*a//255).astype(np.uint8), m])
        return s.tx[k]
    def frame(s, scene, b, d, T):
        F = np.zeros((s.H, s.W, 3), np.uint8); ins, ov, gl = scene(b, d)
        for x, y, r, p, q, a in s.stars:
            v = int(255*a*(.55+.45*math.sin(TAU*T*q/9.6+p)))
            if SKY == 'fireflies':
                w = max(0, math.sin(TAU*T*q/14+p))**2; X, Y = (x+40*s.k*math.sin(T*.21*q+p)) % s.W, (y-T*7*q*s.k) % s.H; cv2.circle(F, (int(X*8), int(Y*8)), int(r*14), (int(190*w), int(230*w), int(70*w)), -1, cv2.LINE_AA, 3); continue
            if SKY == 'lanterns':     # a few big soft warm lights, drifting slowly
                j = int(p*1000) % 7
                if j < 2: R = int((60+70*a)*s.k); X, Y = (x+30*s.k*math.sin(T*.13+p)) % s.W, (y-T*5*s.k) % (s.H+2*R)-R; col = ((255, 120, 60), (255, 90, 120))[j]; g = (s.gl[..., None]*np.array(col)*.16*(.7+.3*math.sin(T*.4+p))).astype(np.uint8); g = np.dstack([g, np.zeros(g.shape[:2], np.uint8)]); k = 2*R/160; s.blit(F, g, np.array([[k, 0, X-R], [0, k, Y-R]], float), 160, 160)
                continue
            if SKY == 'sprinkles':   # slow drift of dim candy sprinkles
                X, Y = (x+18*s.k*math.sin(T*.2*q+p)) % s.W, (y+T*9*q*s.k) % s.H; an = p+T*.25*(-1)**q; dx, dy = 6*s.k*math.cos(an), 6*s.k*math.sin(an); w = a*.55; col = ((255, 90, 110), (255, 200, 50), (80, 200, 110), (90, 160, 255), (255, 140, 60))[int(p*1000) % 5]
                cv2.line(F, (int((X-dx)*8), int((Y-dy)*8)), (int((X+dx)*8), int((Y+dy)*8)), tuple(int(c_*w) for c_ in col), max(2, int(4*s.k)), cv2.LINE_AA, 3); continue
            if SKY == 'bubbles':     # little bubbles wobbling up
                R = (3+7*a)*s.k; X, Y = (x+14*s.k*math.sin(T*(.5+.2*q)+p)) % s.W, (y-T*(14+10*q)*s.k) % (s.H+4*R)-2*R; g = .30+.3*a; cv2.circle(F, (int(X*8), int(Y*8)), int(R*8), (int(90*g), int(170*g), int(255*g)), max(1, int(1.6*s.k)), cv2.LINE_AA, 3); cv2.circle(F, (int((X-R*.35)*8), int((Y-R*.35)*8)), int(R*1.6), (int(200*g), int(230*g), int(255*g)), -1, cv2.LINE_AA, 3); continue
            if SKY == 'doodles':     # faint little pencil marks drifting about
                X, Y = (x+16*s.k*math.sin(T*.17*q+p)) % s.W, (y-T*6*q*s.k) % s.H; j = int(p*1000); col = tuple(int(c_*a*.34) for c_ in ((255, 90, 110), (255, 210, 60), (90, 210, 120), (90, 150, 255), (190, 120, 255))[j % 5]); R = (5+j % 5)*s.k; th = max(1, int(2*s.k)); q8 = lambda u_, w_: (int(u_*8), int(w_*8))
                if j % 3 == 0: cv2.circle(F, q8(X, Y), int(R*8), col, th, cv2.LINE_AA, 3)
                elif j % 3 == 1: cv2.line(F, q8(X-R, Y), q8(X+R, Y), col, th, cv2.LINE_AA, 3); cv2.line(F, q8(X, Y-R), q8(X, Y+R), col, th, cv2.LINE_AA, 3)
                else: cv2.polylines(F, [np.array([q8(X+(i-6)*R*.35, Y+R*.5*math.sin(i*1.05)) for i in range(13)], np.int32)], False, col, th, cv2.LINE_AA, 3)
                continue
            if SKY == 'none': continue
            cv2.circle(F, (x*8, y*8), int(r*8), (v, v, min(255, int(v*1.15))), -1, cv2.LINE_AA, 3)
        if gl and gl[3] > .01:
            c, x, y, a = gl; R = int(.95*s.U); g = (s.gl[..., None]*np.array(GLOW[c])*a).astype(np.uint8); g = np.dstack([g, np.zeros(g.shape[:2], np.uint8)]); k = 2*R/160
            s.blit(F, g, np.array([[k, 0, s.W/2+x*s.U-R], [0, k, s.H/2-y*s.U-R]], float), 160, 160)
        for o in ov:
            if o[0] == 'burst':
                t = (o[3] % 2)-1
                if t >= 0:
                    for i in range(12):
                        an = TAU*i/12+int(o[3]//2)*.26; r = (.30+.62*ss(t/1.0)); q = .85*(1-ss((t-.35)/.65))*s.k; im = s.star5([(255, 214, 60), (110, 200, 255), (255, 130, 170)][i % 3])
                        cx, cy = s.W/2+(o[1]+r*1.35*math.cos(an))*s.U, s.H/2-(o[2]+r*.9*math.sin(an))*s.U; co, si = math.cos(an+t)*q, math.sin(an+t)*q
                        if q > .01: s.blit(F, im, np.array([[co, -si, cx-48*co+48*si], [si, co, cy-48*si-48*co]]), 96, 96)
        for o in ov:
            if o[0] == 'belt': s.belt(F, *o[1:])
            if o[0] == 'stroke': s.stroke(F, *o[1:])
            if o[0] == 'spots': s.spots(F, *o[1:])
        for i in sorted(ins, key=lambda i: i['z']):
            if i['a'] <= .01: continue
            f = 0 if i['m'].startswith(STILL) else int(i['p']*144+1e-6) % 144; im, ox, oy, h = s.sprite(i['c'], i['m'], f); k = i['u']*.40*s.U/(2.0/3.7*h)
            if i.get('sil', 0) > .01:      # mystery shadow: flat blue shape that fades into the real thing
                al = im[..., 3:4].astype(np.float32); im = np.dstack([(im[..., :3]*(1-i['sil'])+al*np.array([.17, .20, .42])*i['sil']).astype(np.uint8), im[..., 3]])
            if i.get('pool'): s.pool(F, i, k)
            if i.get('rot'):
                co, si = math.cos(i['rot'])*k, math.sin(i['rot'])*k; pv = i.get('pivot', 0)*h/3.7; X = s.W/2+i['x']*s.U; Y = s.H/2-i['y']*s.U+pv*k
                s.blit(F, im, np.array([[co, -si, X+co*ox-si*(oy-pv)], [si, co, Y+si*ox+co*(oy-pv)]], float), im.shape[1], im.shape[0], i['a'], i['blur']); continue
            s.blit(F, im, np.array([[k, 0, s.W/2+i['x']*s.U+ox*k], [0, k, s.H/2-i['y']*s.U+oy*k]], float), im.shape[1], im.shape[0], i['a'], i['blur'])
        for o in ov:
            if o[0] == 'bubble': s.bubble(F, *o[1:])
            if o[0] == 'pop': s.popring(F, *o[1:])
        for o in ov:
            if o[0] in ('text', 'num', 'title') and o[5] > .02:
                im = s.text(o[1], int(o[4]*s.U), o[0]); k = min(1.15, o[5]); hh, ww = im.shape[:2]; s.blit(F, im, np.array([[k, 0, s.W/2+o[2]*s.U-ww*k/2], [0, k, s.H/2-o[3]*s.U-hh*k/2]], float), ww, hh, min(1, o[5]*1.5))
        return F
def main():
    global FONT
    ap = argparse.ArgumentParser(); ap.add_argument('--frames', required=True); ap.add_argument('--out', default='/tmp/pb'); ap.add_argument('--only', default=''); ap.add_argument('--still', default='')
    ap.add_argument('--h', type=int, default=1080); ap.add_argument('--fps', type=int, default=60); ap.add_argument('--font', default=''); ap.add_argument('--crf', default='16'); a = ap.parse_args()
    import glob; here = os.path.dirname(os.path.abspath(__file__)); FONT = a.font or sorted(glob.glob(here+'/../assets/fonts/*redoka*.ttf'))[0]
    st = Stage(a.frames, a.h); os.makedirs(a.out, exist_ok=True); starts = np.cumsum([0]+[s[1]*4*SPB for s in SHOW])
    if a.still:
        for q in a.still.split(','):
            i, b = q.split('@'); i = int(i); d = SHOW[i][1]*4; b = float(b) if float(b) >= 1 else float(b)*d; F = st.frame(SHOW[i][0], b, d, starts[i]+b*SPB); cv2.imwrite(f'{a.out}/s{i:02d}-{b:05.2f}.jpg', F[..., ::-1], [1, 92]); st.lib.clear()
        return
    for i in ([int(x) for x in a.only.split(',')] if a.only else range(len(SHOW))):
        fn, bars, *_ = SHOW[i]; d = bars*4; n = int(round(d*SPB*a.fps)); out = f'{a.out}/{i:02d}.mp4'
        if os.path.exists(out): continue
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{st.W}x{st.H}', '-r', str(a.fps), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', a.crf, '-tune', 'animation', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-g', str(a.fps*2), '-video_track_timescale', '15360', out+'.tmp.mp4'], stdin=subprocess.PIPE)
        for k in range(n): b = k/a.fps/SPB; p.stdin.write(st.frame(fn, b, d, starts[i]+b*SPB).tobytes())
        p.stdin.close(); assert p.wait() == 0; os.rename(out+'.tmp.mp4', out); st.lib.clear(); print('SCENE', i, n, flush=True)
if __name__ == '__main__': main()
