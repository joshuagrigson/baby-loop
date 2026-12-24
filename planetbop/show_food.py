"""Yummy Boogie: scenes for the food favorites episode. python3 planetbop/show_food.py --frames F --out O [...same flags as video.py]"""
import sys, os, math; sys.path.insert(0, os.path.dirname(__file__))
import video as v
from video import ss, back, TAU
v.SPB = .6; v.SKY = 'sprinkles'; v.STILL = ('box',)
v.GLOW = dict(taco=(255, 190, 50), burger=(255, 140, 50), chip=(255, 215, 60), apple=(255, 60, 60), hotdog=(255, 95, 60), corndog=(240, 150, 50), steak=(230, 80, 60), potato=(215, 145, 80))
NAME = dict(taco='Taco', burger='Burger', chip='Chip', apple='Apple', hotdog='Hot Dog', corndog='Corn Dog', steak='Steak', potato='Potato')
A8 = list(NAME); mix = lambda b, seq: seq[int(b//4) % len(seq)]; FT = .29; BX = 'box'; BFT = .285; POOL = True
def S(c, x, g, u, m='sway', ph=0., b=0., a=1., z=None, blur=0, lift=0., pool=True, rot=0., sway=1., sil=0.):
    """food standing at floor height g"""
    p = ((b/8 if m == 'float' else b/4)+ph) % 1; dx = dy = 0
    if m == 'sway': dx = .045*math.sin(TAU*p)*sway
    if m == 'clap': dy = .045*abs(math.sin(4*math.pi*p))
    if m == 'spin': dy = .11*math.sin(math.pi*ss((p-.16)/.5))
    if m == 'boogie': dx = .05*math.sin(2*TAU*p)*(1 if p < .5 else 0)*sway; dy = .10*abs(math.sin(2*TAU*p)) if p >= .5 else 0
    dy += lift; k = max(.35, 1-2.0*max(0, dy))
    return dict(c=c, m=m, p=p, x=x+dx*u, y=g+(FT+dy)*u, u=u, blur=blur, a=a, z=(1-g) if z is None else z, rot=rot, pivot=1.40, pool=(x+dx*u, g+.012*u, .34*u*k) if pool and POOL and not blur else None, sil=sil)
def B(c, x, g, u, kind='boxfull', rot=0., dy=0., a=1., z=None, pool=True): return dict(c=c, m=kind.replace('box', BX), p=0, x=x, y=g+BFT*u+dy, u=u, blur=0, a=a, z=(1-g) if z is None else z, rot=rot, pivot=1.42 if kind != 'boxtop' else 0, pool=(x, g+.012*u, .34*u) if pool and POOL else None)
def shake(t): t = t % 2; return .075*math.sin(TAU*3*t/1.2)*math.exp(-1.5*t) if t < 1.2 else 0
def openbox(c, x, g, u, t, b, m='sway', z=None):
    """t beats after the latch pops: lid flies, food springs up, hops out while the box sinks"""
    z = (1-g) if z is None else z
    if t < 0: return [B(c, x, g, u, rot=shake(b), z=z)]
    up = back(t/1.1); out = ss((t-2.6)/1.2); L = []
    if t < 3.9: L.append(B(c, x, g-.55*u*out, u, 'boxbot', z=z+.02, a=1-out, pool=t < 2.6))
    L.append(S(c, x, g, u*(.76+.24*out), m if t > 2.6 else 'clap', 0, b, z=z, lift=(-.20+.42*up)*(1-out), pool=t > 2.6))
    if t < 2.4: q = t/2.4; L.append(B(c, x-.50*u*q, g+u*(1.05*q-1.65*q*q), u, 'boxtop', rot=-2.2*q, a=1-ss((t-1.7)/.7), z=z+.03, pool=False))
    return L
def label(c, b, t0, t1, y=.41): return [('text', NAME[c], 0, y, .115, back((b-t0)/1.2)*(1-ss((b-t1)/1)))] if t0 < b < t1+1 else []
# ---------------------------------------------------------------- scenes
def title(b, d):
    e = back((b-1)/2); o = ss((b-(d-2))/2); L = [S(c, (i-2)*.34, -.42-(1-back((b-.6-i*.35)/1.4))*.9-o*.9, .66, 'boogie' if b > 8 else 'sway', 0, b, z=1+.01*i) for i, c in enumerate(('apple', 'hotdog', 'burger', 'taco', 'corndog'))]
    return L, [('title', 'Yummy Boogie', 0, .24, .215, e*(1-o))] if b > 1 else [], None
def solo(c, seq=('sway', 'boogie', 'clap', 'spin', 'boogie', 'sway'), u=1.30):
    def f(b, d):
        o = ss((b-(d-2))/2); t = b-8; g = -.44-(1-back(b/2))*1.1-o*1.3; m = 'clap' if t < 4 else mix(b-12, seq)
        return openbox(c, 0, g, u, t, b, m), label(c, b, 12.5, 24), (c, 0, g+.42, .26*(1-o)*ss(b/2))
    return f
def shadow(cs):
    """who is that? a dancing shadow, two bars to guess, then the lights come on. two bars each"""
    def f(b, d):
        k = int(b//12)
        if k >= len(cs): return [], [], None
        c = cs[k]; t = b-12*k; e = back(t/1.6); o = ss((t-10.6)/1.4); r = ss((t-6)/.5); m = 'sway' if t < 4 else 'spin' if t < 6 else 'boogie' if t >= 8 else 'clap'; m = 'sway' if t < 6 else m; g = -.42-(1-e)*1.2-o*1.3
        ov = [('text', '?', .62, .10, .42, back((t-1.5)/1)*(1-ss((t-5.4)/.6)))] if 1.5 < t < 6 else [('text', NAME[c], 0, .41, .115, back((t-6.2)/1)*(1-o))] if t > 6.2 else []
        return [S(c, 0, g, 1.28, m, 0, b, sil=1-r, pool=r > .5)], ov, (c, 0, -.02, .10+.20*r) if o < .5 else None
    return f
def trio(lead, l, r, seq=('boogie', 'sway', 'clap', 'spin')):
    """leader and friends trade moves bar by bar"""
    def f(b, d):
        k = int(b//4); e = back(b/2); e2 = back((b-1.5)/2); o = ss((b-(d-2.4))/2.4); t = seq[(k//2) % 4]; m1 = t if k % 2 == 0 else 'sway'; m2 = t if k % 2 else 'sway'
        return [S(lead, 0, -.44-(1-e)*1.1-o*1.3, 1.16, m1, 0, b, z=2)]+[S(c, sx*.62, -.28-(1-e2)*1.1-o*1.3, .78, m2, 0, b, z=1) for c, sx in ((l, -1), (r, 1))], [], (lead, 0, -.05, .22*(1-o))
    return f
def peek(order):
    sp = [(-.48, 0), (.48, 0), (0, 0), (-1, 1), (1, 1)]
    def f(b, d):
        k = int(b//4); t = b % 4
        if k >= len(order): return [], [], None
        c = order[k]; sx, side = sp[k % 5]; e = back((t-.35)/.9)*(1-ss((t-3.1)/.8)); u = 1.30
        if side: return [S(c, sx*(1.50-.88*e), -.42, u*.95, 'sway', 0, b, pool=False, rot=-sx*.16*e)], [], (c, sx*.7, 0, .2*max(0, e))
        return [S(c, sx, -1.46+.82*e, u, 'sway', 0, b, pool=False)], [], (c, sx, -.15, .22*max(0, e))
    return f
def count(cs):
    """eight lunchboxes, one opens for every number"""
    P = [(-.345+.35*(i % 4), .05 if i < 4 else -.44) for i in range(8)]
    def f(b, d):
        n = len(cs); st = (d-12)/n; o = ss((b-(d-2.4))/2.4); L = []; k = max(0, min(n, int((b-2)//st)+1)) if b >= 2 else 0
        for i, c in enumerate(cs): x, g = P[i]; en = back((b-i*.2)/1.4); L += openbox(c, x, g-(1-en)*1.2-o*1.4, .60, b-2-i*st, b, 'clap' if b < d-8 else 'boogie', z=1-g)
        t = b-2-(k-1)*st if k else 0
        return L, [('num', str(k), -.70, .0, .46, back(t/.8)*(1-o))] if k else [], None
    return f
def line(cs, seq=('boogie', 'clap', 'boogie', 'spin'), canon=.08, u=.80, gap=.36):
    def f(b, d):
        n = len(cs); m = mix(b, seq); L = []
        for i, c in enumerate(cs): e = back((b-i*.5)/1.8); o = ss((b-(d-2.4)-i*.12)/1.6); L.append(S(c, (i-(n-1)/2)*gap, -.28-(1-e)*1.1-o*1.3, u, m, -canon*i if m == 'spin' else 0, b, z=1+.01*i))
        return L, [], None
    return f
def conga(cs, dirn=1):
    """follow the leader"""
    def f(b, d):
        n = len(cs); al = ss(b/1.5)*(1-ss((b-(d-1.5))/1.5)); W = .46*n; L = []
        for i, c in enumerate(cs): q = (i/n+b*.09/W*dirn+.03) % 1; L.append(S(c, -W/2+W*q, -.30, .96, ('sway', 'boogie')[int(b//4) % 2], 0, b, a=al, z=1+.001*i))
        return L, [], None
    return f
def dosido(p1, p2, p3):
    """three pairs circle round each other"""
    def f(b, d):
        e = back(b/2); o = ss((b-(d-2.4))/2.4); L = []
        for k, pr in enumerate((p1, p2, p3)):
            cx = (k-1)*.58; an = math.pi*(b//4+ss((b % 4-1.6)/2.2))
            for j, c in enumerate(pr): q = an+math.pi*j+math.pi/2; y = math.sin(q); L.append(S(c, cx+.15*math.cos(q), -.20+.15*y-(1-e)*1.1-o*1.3, .74-.10*y, 'clap', 0, b, z=1-y))
        return L, [], None
    return f
def ring(cs, sgn=1):
    def f(b, d):
        L = []; e = ss(b/3); o = ss((b-(d-2.6))/2.6); m = mix(b, ('sway', 'boogie', 'clap', 'spin'))
        for i, c in enumerate(cs): an = TAU*(i/len(cs)+sgn*b/44); y = math.sin(an); L.append(S(c, .72*math.cos(an)*e+o*(1.3 if math.cos(an) > 0 else -1.3), -.17+.26*y, .70-.20*y, m, 0, b, z=1-y, a=e))
        return L, [], None
    return f
def rain(cs):
    LAY = [(7, .40, .020, 1, .55, .3), (6, .70, .032, 0, 1., .6), (3, 1.25, .056, 2, 1., .9)]
    def f(b, d):
        L = []; al = ss(b/2)*(1-ss((b-(d-2))/2))
        for R, (n, u, sp, bl, op, z) in enumerate(LAY):
            for i in range(n): q = (i*(.382 if n > 3 else .333)+R*.21+b*sp) % 1; H = .5+.34*u; x = (((i*(3 if n == 7 else 1)) % n)+.5)/n*2-1 if n > 3 else (-.78, .74, -.10)[i]; L.append(S(cs[(i*3+R) % len(cs)], x*.92, H-2*H*q-FT*u, u, ('spin', 'sway', 'clap')[(i+R) % 3], 0, b, a=al*op, z=z, blur=bl, pool=False))
        return L, [], None
    return f
def all8(seq=('sway', 'boogie', 'clap', 'spin'), order=A8):
    def f(b, d):
        L = []; m = mix(b, seq); o = ss((b-(d-2.6))/2.6)
        for i, c in enumerate(order): r = i//4; e = back((b-i*.25)/1.6); L.append(S(c, (i % 4-1.5)*.42, (.05 if r == 0 else -.44)-(1-e)*1.2-o*1.4, .72, m, 0, b, z=r+1))
        return L, [('burst', 0, 0, b)] if m == 'clap' else [], None
    return f
def night(c, u=1.26):
    def f(b, d): e = ss(b/5); o = ss((b-(d-8))/8); return [S(c, 0, -.42-(1-e)*.9, u, 'float', 0, b, a=1-o)], [], (c, 0, -.05, .18*(.4+.6*e)*(1-o))
    return f
def nap(b, d): al = ss(b/4)*(1-ss((b-(d-6))/6)); return [S(c, (i % 4-1.5)*.42, .05 if i < 4 else -.44, .70, 'float', i*.11, b, a=al, z=1+i//4) for i, c in enumerate(('potato', 'apple', 'burger', 'chip', 'taco', 'steak', 'corndog', 'hotdog'))], [], None
dark = v.dark; F = ['kick', 'clap', 'hat', 'shk', 'bass', 'keys', 'hook', 'fill']
OP = ['fx:knock@0.0,0.2,1.0,1.2', 'fx:pop@2.0', 'fx:twinkle@2.2']; PK = 'fx:pop@'+','.join(f'{i}.0.4' for i in range(8)); CN = 'fx:pop@'+','.join(f'{(2+6*i)//4}.{(2+6*i) % 4}' for i in range(8)); RV = lambda n: 'fx:twinkle@'+','.join(f'{3*i+1}.2' for i in range(n))
SHOW = [
 (title, 4, 'grill', ['keys', 'shk', 'bongo', 'fill']),
 (solo('burger'), 9, 'grill', ['kick', 'bass', 'keys', 'shk', 'clap', 'fill']+OP),
 (trio('taco', 'apple', 'chip'), 8, 'grill', F),
 (shadow(['hotdog', 'potato', 'apple']), 9, 'grill', ['kick', 'bass', 'bongo', 'hook', 'shk', RV(3)]),
 (solo('taco'), 9, 'grill', ['kick', 'clap', 'bass', 'keys', 'hat', 'fill']+OP),
 (line(['apple', 'burger', 'corndog', 'hotdog', 'potato']), 8, 'grill', F+['stab']),
 (all8(), 8, 'grill', F+['stab', 'hook8']),
 (dark, 1, 'munch', ['pad']),
 (solo('chip'), 9, 'munch', ['kick', 'bass', 'keys', 'bongo', 'clap', 'fill']+OP),
 (peek(['corndog', 'steak', 'chip', 'taco', 'apple', 'potato', 'hotdog', 'burger']), 8, 'munch', ['kick', 'bass', 'bongo', 'hook', PK]),
 (count(['taco', 'burger', 'chip', 'apple', 'hotdog', 'corndog', 'steak', 'potato']), 15, 'munch', F+[CN]),
 (solo('corndog'), 9, 'munch', ['kick', 'clap', 'bass', 'arp', 'hat', 'fill']+OP),
 (rain(A8), 8, 'munch', ['pad', 'arp', 'kick', 'bass', 'hook']),
 (dosido(('taco', 'steak'), ('burger', 'chip'), ('apple', 'hotdog')), 8, 'munch', F+['bongo', 'hook8']),
 (dark, 1, 'fair', ['shk', 'bongo']),
 (solo('hotdog'), 9, 'fair', ['kick', 'bass', 'keys', 'bongo', 'clap', 'fill']+OP),
 (conga(['burger', 'potato', 'taco', 'corndog', 'apple']), 8, 'fair', F+['conga']),
 (solo('steak'), 9, 'fair', ['kick', 'clap', 'bass', 'keys', 'conga', 'shk', 'fill']+OP),
 (shadow(['corndog', 'chip', 'steak']), 9, 'fair', ['kick', 'bass', 'bongo', 'hook', 'shk', RV(3)]),
 (trio('potato', 'hotdog', 'corndog', ('spin', 'boogie', 'clap', 'sway')), 8, 'fair', F+['bongo']),
 (ring(A8), 8, 'fair', F+['bongo', 'hook8']),
 (solo('apple'), 9, 'fair', ['kick', 'clap', 'bass', 'arp', 'hat', 'fill']+OP),
 (all8(('boogie', 'clap', 'boogie', 'spin'), ('hotdog', 'chip', 'steak', 'apple', 'potato', 'taco', 'corndog', 'burger')), 8, 'fair', F+['stab', 'conga', 'cow', 'hook8']),
 (dark, 1, 'crumbs', ['pad']),
 (night('potato'), 12, 'crumbs', ['pad', 'arp', 'hook']),
 (nap, 16, 'crumbs', ['pad', 'arp', 'hook', 'bass']),
 (night('burger'), 12, 'crumbs', ['pad', 'arp']),
]
if __name__ == '__main__': v.SHOW = SHOW; v.main()
