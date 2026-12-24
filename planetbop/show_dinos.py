"""Dino Stomp: scenes for the dinosaur episode. python3 planetbop/show_dinos.py --frames F --out O [...same flags as video.py]"""
import sys, os, math; sys.path.insert(0, os.path.dirname(__file__))
import video as v
from video import ss, back, TAU
v.SPB = 60/96; v.SKY = 'fireflies'
v.GLOW = dict(rex=(60, 220, 90), trike=(60, 140, 255), bronto=(150, 90, 255), stego=(255, 150, 50), anky=(40, 210, 200), para=(255, 100, 170))
NAME = dict(rex='T. rex', trike='Triceratops', bronto='Brachiosaurus', stego='Stegosaurus', anky='Ankylosaurus', para='Parasaurolophus')
A6 = list(NAME); mix = lambda b, seq: seq[int(b//4) % len(seq)]
def D(c, x, g, u, m='stomp', ph=0., b=0., a=1., z=None, blur=0, lift=0., pool=True, rot=0.):
    """a dinosaur standing at floor height g (screen heights from the middle); u=1 is a little over half the screen tall"""
    p = ((b/8 if m == 'float' else b/4)+ph) % 1; dx = dy = 0
    if m == 'stomp': dx = .035*math.sin(TAU*p)
    if m == 'clap': dy = .045*abs(math.sin(4*math.pi*p))
    if m == 'spin': dy = .11*math.sin(math.pi*ss((p-.16)/.5))
    dy += lift; k = max(.35, 1-2.2*dy)
    return dict(c=c, m=m, p=p, x=x+dx*u, y=g+(.28+dy)*u, u=u, blur=blur, a=a, z=(1-g) if z is None else z, rot=rot, pivot=1.40, pool=(x+dx*u, g+.012*u, .34*u*k) if pool and not blur else None)
def E(c, x, g, u, kind='eggfull', rot=0., dy=0., a=1., z=None, pool=True): return dict(c=c, m=kind, p=0, x=x, y=g+.28*u+dy, u=u, blur=0, a=a, z=(1-g) if z is None else z, rot=rot, pivot=1.40 if kind != 'eggtop' else -.2, pool=(x, g+.012*u, .28*u) if pool else None)
def wob(t, n=2, amp=.13): """egg rocks n times then rests, over one beat pair"""; t = t % 2; return amp*math.sin(TAU*n*t/1.2)*math.exp(-1.6*t) if t < 1.2 else 0
def hatch_at(c, x, g, u, t, b, m='stomp', z=None):
    """t beats after the crack: lid flies off, baby pops up and climbs out while the shell sinks away"""
    z = (1-g) if z is None else z; up = back((t-.0)/1.1); out = ss((t-2.6)/1.2); L = []
    if t < 0: return [E(c, x, g, u, rot=wob(b), z=z)]
    if t < 3.9: L.append(E(c, x, g-.55*u*out, u, 'eggbot', z=z+.02, a=1-out, pool=t < 2.6))
    d = D(c, x, g, u*(.80+.20*out), m if t > 2.6 else 'clap', 0, b, z=z, lift=(-.16+.30*up)*(1-out), pool=t > 2.6); L.append(d)
    if t < 2.4: q = t/2.4; L.append(E(c, x+.42*u*q, g+u*(.95*q-1.55*q*q)*1.0, u, 'eggtop', rot=2.6*q, a=1-ss((t-1.7)/.7), z=z+.03, pool=False))
    return L
def label(c, b, t0, t1, y=.41, sz=None): n = NAME[c]; return [('text', n, 0, y, sz or (.115 if len(n) < 13 else .095), back((b-t0)/1.2)*(1-ss((b-t1)/1)))] if t0 < b < t1+1 else []
# ---------------------------------------------------------------- scenes
def title(b, d):
    o = ss((b-(d-2))/2); e = back((b-1)/2); s = [E(c, k*.36, -.40-(1-back((b-.6-i*.4)/1.4))*.9-o*.9, .62, rot=wob(b-i*.5)) for i, (c, k) in enumerate(zip(('rex', 'trike', 'stego', 'para'), (-1.5, -.5, .5, 1.5)))]
    return s, [('title', 'Dino Stomp', 0, .24, .235, e*(1-o))] if b > 1 else [], None
def solo(c, seq=('stomp', 'roar', 'clap', 'spin', 'stomp', 'roar'), u=1.34):
    """egg wobbles two bars, hatches, name appears, big dance"""
    def f(b, d):
        o = ss((b-(d-2))/2); t = b-8; g = -.44-(1-back(b/2))*1.1-o*1.2; m = 'clap' if t < 4 else mix(b-12, seq); L = hatch_at(c, 0, g, u, t, b, m)
        return L, label(c, b, 13, 24) if u < 1.5 else [], (c, 0, g+.42, .26*(1-o)*ss(b/2))
    return f
def walkin(c, side=-1, u=1.34, seq=('stomp', 'spin', 'roar', 'clap', 'stomp', 'roar', 'clap', 'spin')):
    def f(b, d):
        e = ss(b/4); o = ss((b-(d-3))/3); x = side*(1-e)*1.35-side*o*1.35; g = -.44+.018*abs(math.sin(math.pi*b))*(1-e+o)
        return [D(c, x, g, u, 'stomp' if b < 4 or b > d-4 else mix(b-4, seq), 0, b)], label(c, b, 5, 16), (c, x, g+.42, .26)
    return f
def roars(lead, l, r):
    """call and response: leader roars, friends roar back"""
    def f(b, d):
        k = int(b//4) % 4; e = back(b/2); e2 = back((b-1.5)/2); o = ss((b-(d-2.4))/2.4); m1 = ('roar', 'stomp', 'roar', 'clap')[k]; m2 = ('stomp', 'roar', 'stomp', 'clap')[k]; g = -.42-(1-e)*1.1-o*1.2
        return [D(lead, 0, g, 1.28, m1, 0, b, z=2), D(l, -.60, -.36-(1-e2)*1.1-o*1.2, .86, m2, 0, b), D(r, .60, -.36-(1-e2)*1.1-o*1.2, .86, m2, 0, b)], [], (lead, 0, 0, .2*(1-o))
    return f
def peek(order):
    spots = [(-.48, 0), (.48, 0), (0, 0), (-1, 1), (1, 1)]
    def f(b, d):
        k = int(b//4); t = b % 4
        if k >= len(order): return [], [], None
        c = order[k]; sx, side = spots[k % 5]; e = back((t-.35)/.9)*(1-ss((t-3.1)/.8)); u = 1.35
        if side: return [D(c, sx*(1.45-.86*e), -.40, u*.95, 'stomp', .5 if sx < 0 else 0, b, pool=False, rot=-sx*.16*e)], [], (c, sx*.7, 0, .2*max(0, e))
        return [D(c, sx, -1.50+(.62 if c != 'bronto' else .60)*e, u, 'stomp', 0, b, pool=False)], [], (c, sx, -.2, .22*max(0, e))
    return f
def count(cs):
    """six eggs, one hatches for every number"""
    P = [(-.33, .04), (.13, .04), (.59, .04), (-.33, -.46), (.13, -.46), (.59, -.46)]
    def f(b, d):
        n = len(cs); st = (d-8)/n; o = ss((b-(d-2.4))/2.4); L = []; k = max(0, min(n, int((b-2)//st)+1)) if b >= 2 else 0
        for i, c in enumerate(cs): x, g = P[i]; en = back((b-i*.25)/1.4); L += hatch_at(c, x, g-(1-en)*1.2-o*1.3, .74, b-2-i*st, b, 'clap' if b < d-8 else 'roar', z=1-g)
        t = b-2-(k-1)*st if k else 0
        return L, [('num', str(k), -.70, .02, .46, back(t/.8)*(1-o))] if k else [], None
    return f
def line(cs, u=.80, gap=.36, seq=('stomp', 'clap', 'stomp', 'spin'), canon=.0):
    def f(b, d):
        n = len(cs); m = mix(b, seq); L = []
        for i, c in enumerate(cs): k = i-(n-1)/2; e = back((b-i*.5)/1.8); o = ss((b-(d-2.4)-i*.12)/1.6); L.append(D(c, k*gap, -.26-(1-e)*1.1-o*1.2, u, m, -canon*i if m in ('spin', 'roar') else (.5*(i % 2) if m == 'stomp' else 0), b, z=1+.01*i))
        return L, [], None
    return f
def march(cs, dirn=1):
    """follow-the-leader across the screen, everyone stomping in step"""
    def f(b, d):
        n = len(cs); L = []; al = ss(b/1.5)*(1-ss((b-(d-1.5))/1.5))
        for i, c in enumerate(cs): q = (i/n+b/30*dirn) % 1; x = -1.45+2.9*q; L.append(D(c, x, -.30+.02*abs(math.sin(math.pi*b+i*0)), .92, 'stomp', 0, b, a=al, z=1+.001*i))
        return L, [], None
    return f
def herd(cs):
    """three rows at three depths drifting past each other"""
    def f(b, d):
        al = ss(b/2)*(1-ss((b-(d-2))/2)); L = []
        for R, (n, u, g, sp, bl, op, w) in enumerate(((6, .42, .06, 1/90, 1, .55, 1.15), (5, .80, -.28, -1/52, 0, 1, 1.30), (3, 1.50, -.88, 1/30, 2, 1, 1.75))):
            for i in range(n): q = (i/n+b*sp+R*.13) % 1; L.append(D(cs[(i*2+i//3+R) % len(cs)], -w+2*w*q, g, u, 'stomp', .5*(i % 2), b, a=al*op, z=R, blur=bl))
        return L, [], None
    return f
def bigsmall(big, small):
    """copycat: big one does it, little one copies a bar later"""
    def f(b, d):
        S = ('roar', 'clap', 'spin', 'stomp'); k = int(b//4); e = back(b/2); o = ss((b-(d-2.4))/2.4); m1 = S[(k//2) % 4] if k % 2 == 0 else 'stomp'; m2 = S[(k//2) % 4] if k % 2 else 'stomp'; ov = []
        if 2 < b < 15: ov = [('text', 'BIG', -.70, .34, .12, back((b-2)/1)*(1-ss((b-14)/1))), ('text', 'little', .52, .02, .075, back((b-5)/1)*(1-ss((b-14)/1)))] if b > 5 else [('text', 'BIG', -.70, .34, .12, back((b-2)/1))]
        return [D(big, -.36-(1-e)*1.4-o*1.5, -.44, 1.48, m1, 0, b), D(small, .52+(1-back((b-3)/2))*1.0+o*1.2, -.40, .60, m2, 0, b)], ov, None
    return f
def all6(seq=('stomp', 'clap', 'roar', 'spin')):
    def f(b, d):
        L = []; m = mix(b, seq); o = ss((b-(d-2.6))/2.6)
        for i, c in enumerate(A6): r = i // 3; x = (i % 3-1)*.60+(0 if r else .0); e = back((b-i*.3)/1.6); L.append(D(c, x, (.05 if r == 0 else -.46)-(1-e)*1.2-o*1.3, .78, m, .5*(i % 2) if m == 'stomp' else 0, b, z=r+1))
        return L, [('burst', 0, 0, b)] if m == 'clap' else [], None
    return f
def ring(cs):
    def f(b, d):
        L = []; e = ss(b/3); o = ss((b-(d-2.6))/2.6); m = mix(b, ('stomp', 'stomp', 'clap', 'spin'))
        for i, c in enumerate(cs): an = TAU*(i/len(cs)+b/40); y = math.sin(an); L.append(D(c, .70*math.cos(an)*e+o*(1.2 if math.cos(an) > 0 else -1.2), -.20+.23*y, .78-.22*y, m, 0, b, z=1-y, a=e))
        return L, [], None
    return f
def sleepy(c, u=1.36):
    def f(b, d): e = ss(b/5); o = ss((b-(d-8))/8); return [D(c, 0, -.44-(1-e)*.9, u, 'float', 0, b, a=1-o)], [], (c, 0, -.05, .18*(.4+.6*e)*(1-o))
    return f
def nest(b, d):
    """everyone asleep in two rows, fireflies out"""
    al = ss(b/4)*(1-ss((b-(d-6))/6)); return [D(c, (i % 3-1)*.58, .04 if i < 3 else -.45, .74, 'float', i*.13, b, a=al, z=1+i//3) for i, c in enumerate(('stego', 'bronto', 'trike', 'para', 'rex', 'anky'))], [], None
dark = v.dark; F = ['kick', 'clap', 'hat', 'shk', 'bass', 'keys', 'hook', 'fill']
HX = 'fx:knock@0.0,0.2,1.0,1.2'; H1 = ['fx:crack@2.0', 'fx:pop@2.12', 'fx:twinkle@3.0']; R = lambda *b: 'fx:roar@'+','.join(f'{x}.1.7' for x in b)
SHOW = [
 (title, 4, 'stomp', ['tom', 'shk', 'keys', 'bongo', 'fill']),
 (solo('rex'), 9, 'stomp', ['tom', 'bass', 'keys', 'shk', 'kick', 'clap', 'fill', HX, R(4, 8)]+H1),
 (roars('rex', 'trike', 'stego'), 8, 'stomp', F+['tom', R(0, 1, 2, 4, 5, 6)]),
 (peek(['bronto', 'para', 'anky', 'trike', 'stego', 'rex', 'bronto', 'para']), 8, 'stomp', ['tom', 'bass', 'bongo', 'hook', 'shk', 'fx:pop@0.0.4,1.0.4,2.0.4,3.0.4,4.0.4,5.0.4,6.0.4,7.0.4']),
 (march(['rex', 'para', 'trike', 'anky', 'stego']), 8, 'stomp', F+['tom', 'stab']),
 (solo('trike', u=1.22), 9, 'stomp', ['tom', 'bass', 'keys', 'hat', 'kick', 'clap', 'arp', 'fill', HX, R(4, 8)]+H1),
 (count(['rex', 'trike', 'stego', 'anky', 'para', 'bronto']), 14, 'stomp', F+['tom', 'fx:crack@0.2,2.2,4.2,6.2,8.2,10.2', 'fx:pop@0.2.12,2.2.12,4.2.12,6.2.12,8.2.12,10.2.12', 'fx:roar@12.1.7,13.1.7']),
 (all6(), 8, 'stomp', F+['tom', 'stab', 'hook8', R(2, 6)]),
 (dark, 1, 'jungle', ['pad']),
 (walkin('bronto', u=1.30), 9, 'jungle', ['pad', 'arp', 'kick', 'bass', 'bongo', 'fill', R(3, 6)]),
 (bigsmall('bronto', 'rex'), 9, 'jungle', ['kick', 'clap', 'bass', 'keys', 'bongo', 'shk', 'hook', R(0, 1)]),
 (herd(['trike', 'stego', 'para', 'rex', 'anky', 'bronto']), 8, 'jungle', ['pad', 'arp', 'bass', 'kick', 'hook', 'bongo']),
 (solo('para', seq=('clap', 'stomp', 'spin', 'roar', 'clap', 'stomp')), 9, 'jungle', ['kick', 'bass', 'keys', 'bongo', 'shk', 'fill', HX, R(6)]+H1),
 (line(['stego', 'para', 'rex', 'trike', 'anky'], canon=.08), 8, 'jungle', F+['bongo', 'arp']),
 (peek(['stego', 'rex', 'trike', 'bronto', 'para', 'anky', 'stego', 'bronto']), 8, 'jungle', ['bongo', 'bass', 'arp', 'shk', 'fx:pop@0.0.4,1.0.4,2.0.4,3.0.4,4.0.4,5.0.4,6.0.4,7.0.4']),
 (ring(A6), 8, 'jungle', F+['bongo', 'hook8']),
 (dark, 1, 'march', ['shk', 'tom']),
 (walkin('stego', side=1), 9, 'march', ['tom', 'kick', 'bass', 'keys', 'shk', 'fill', R(3, 6)]),
 (march(['anky', 'bronto', 'stego', 'para', 'trike'], -1), 8, 'march', F+['tom']),
 (bigsmall('anky', 'para'), 9, 'march', ['tom', 'clap', 'bass', 'keys', 'shk', 'hook', R(0, 1)]),
 (count(['para', 'anky', 'bronto', 'stego', 'rex', 'trike']), 14, 'march', F+['tom', 'conga', 'fx:crack@0.2,2.2,4.2,6.2,8.2,10.2', 'fx:pop@0.2.12,2.2.12,4.2.12,6.2.12,8.2.12,10.2.12', 'fx:roar@12.1.7,13.1.7']),
 (solo('anky'), 9, 'march', ['tom', 'kick', 'clap', 'bass', 'keys', 'conga', 'fill', HX, R(4, 8)]+H1),
 (roars('trike', 'para', 'anky'), 8, 'march', F+['tom', 'stab', R(0, 1, 2, 4, 5, 6)]),
 (all6(('clap', 'stomp', 'spin', 'roar')), 8, 'march', F+['tom', 'cow', 'conga', 'stab', 'hook8', R(3, 7)]),
 (dark, 1, 'dream', ['pad']),
 (sleepy('trike'), 12, 'dream', ['pad', 'arp', 'hook']),
 (nest, 16, 'dream', ['pad', 'arp', 'hook', 'bass']),
 (sleepy('rex'), 12, 'dream', ['pad', 'arp']),
]
if __name__ == '__main__': v.SHOW = SHOW; v.main()
