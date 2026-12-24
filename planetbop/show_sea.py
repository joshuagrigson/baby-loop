"""Deep Sea Disco: underwater episode. python3 planetbop/show_sea.py --frames F --out O [...]"""
import sys, os, math; sys.path.insert(0, os.path.dirname(__file__))
import video as v, show_food as sf
from video import ss, back, TAU
v.SPB = .6; v.SKY = 'bubbles'; v.STILL = ('shell',)
v.GLOW = dict(fish=(70, 150, 255), octopus=(130, 80, 255), jelly=(255, 90, 180), crab=(255, 80, 70), turtle=(70, 210, 110), whale=(50, 130, 255), star=(255, 130, 70), puffer=(40, 200, 190))
NAME = dict(fish='Fish', octopus='Octopus', jelly='Jellyfish', crab='Crab', turtle='Turtle', whale='Whale', star='Starfish', puffer='Pufferfish'); A8 = list(NAME)
sf.NAME = NAME; sf.FT = FT = .255; sf.A8 = A8; sf.BX = 'shell'; sf.BFT = .235; sf.POOL = False
S0, B, openbox, label, solo, trio, peek, line, conga, ring, dosido, all8, night, shadow = (getattr(sf, k) for k in 'S B openbox label solo trio peek line conga ring dosido all8 night shadow'.split()); mix = sf.mix
def S(c, x, g, u, m='sway', ph=0., b=0., **k):
    """same as on land, plus a slow swell so nobody ever hangs still in the water"""
    i = S0(c, x, g, u, m, ph, b, **k); q = A8.index(c)*.9; i['y'] += .022*u*math.sin(TAU*b/8+q); i['x'] += .012*u*math.sin(TAU*b/16+q); return i
sf.S = S
def lit(f, a=1.):
    """add the mirror-ball spots to a scene"""
    def h(b, d): L, ov, g = f(b, d); return L, [('spots', b*.6, a*ss(b/3)*(1-ss((b-(d-2))/2)))]+list(ov), g
    return h
# ---------------------------------------------------------------- scenes
def title(b, d):
    e = back((b-1)/2); o = ss((b-(d-2))/2); L = [S(c, (i-2)*.36, -.40-(1-back((b-.6-i*.35)/1.4))*.9-o*.9, .62, 'boogie' if b > 8 else 'sway', 0, b, z=1+.01*i) for i, c in enumerate(('turtle', 'fish', 'octopus', 'crab', 'star'))]
    return L, [('spots', b*.6, ss(b/3)*(1-o))]+([('title', 'Deep Sea Disco', 0, .24, .185, e*(1-o))] if b > 1 else []), None
def bubbles(cs):
    """someone floats up inside a bubble. wait for it... pop! then a dance. four bars each"""
    def f(b, d):
        k = int(b//16)
        if k >= len(cs): return [], [], None
        c = cs[k]; t = b-16*k; o = ss((t-14)/2); up = ss(t/4.5); x = .22*math.sin(t*.55)*(1-ss((t-4)/2)); y = -.95+.95*up+.02*math.sin(t*1.3); r = .40; ov = []
        if t < 8: u = .92; L = [S(c, x, y-FT*u, u, 'float' if t < 4 else 'sway', 0, b, z=1)]; ov.append(('bubble', x, y, r*(1+.03*math.sin(math.pi*t)*(t > 4)), 1, t*3))
        else: z = back((t-8)/1.1); u = .92+(.40 if c != 'whale' else .20)*z; L = [S(c, 0, -.02-(.07 if c == 'whale' else .02)*z-o*1.3-FT*u, u, 'clap' if t < 12 else 'boogie', 0, b, z=1)]; ov += [('pop', 0, 0, r, (t-8)/1.4), ('text', NAME[c], 0, .41, .115, back((t-8.6)/1)*(1-o))]
        return L, ov, (c, 0, 0, .08+.20*ss((t-8)/1)*(1-o))
    return f
def count(cs):
    """eight bubbles, one pops for every number"""
    P = [(-.33+.35*(i % 4), .24 if i < 4 else -.24) for i in range(8)]
    def f(b, d):
        n = len(cs); st = (d-12)/n; o = ss((b-(d-2.4))/2.4); L = []; ov = []; k = max(0, min(n, int((b-2)//st)+1)) if b >= 2 else 0
        for i, c in enumerate(cs):
            x, y = P[i]; en = back((b-i*.2)/1.6); y = y-(1-en)*1.2-o*1.4+.012*math.sin(b*.9+i); t = b-2-i*st; u = .50+(.16*back(t/1) if t > 0 else 0); L.append(S(c, x, y-FT*u, u, 'float' if t < 0 else 'clap' if b < d-8 else 'boogie', 0, b, z=1-y))
            if t < 0: ov.append(('bubble', x, y, .165, 1, b*2+i))
            elif t < 1.4: ov.append(('pop', x, y, .165, t/1.4))
        t = b-2-(k-1)*st if k else 0
        return L, ov+([('num', str(k), -.70, .0, .46, back(t/.8)*(1-o))] if k else []), None
    return f
def school(big, small):
    """a big slow one glides past while little ones stream by, near and far"""
    def f(b, d):
        al = ss(b/2)*(1-ss((b-(d-2))/2)); L = []
        for R, (n, u, sp, bl, op, z, y0) in enumerate(((7, .34, 1/60, 1, .55, .2, .16), (6, .60, 1/40, 0, 1., .5, -.02))):
            for i in range(n): q = (i/n+b*sp*(1 if R else -1)) % 1; x = -1.35+2.7*q; L.append(S(small[(i+R) % len(small)], x, y0+.20*math.sin(i*2.3+R)-FT*u, u, 'sway' if R else 'float', (i*.25) % 1, b, a=al*op, z=z, blur=bl))
        q = ss(b/(d-1)); L.append(S(big, -1.5+3.0*q, -.42+.05*math.sin(b*.4), 1.25, 'sway', 0, b, a=al, z=2)); return L, [], None
    return f
def drift(cs):
    LAY = [(7, .40, .018, 1, .55, .3), (6, .70, .030, 0, 1., .6), (3, 1.20, .050, 2, 1., .9)]
    def f(b, d):
        L = []; al = ss(b/2)*(1-ss((b-(d-2))/2))
        for R, (n, u, sp, bl, op, z) in enumerate(LAY):
            for i in range(n): q = (i*(.382 if n > 3 else .333)+R*.21+b*sp) % 1; H = .5+.34*u; x = (((i*(3 if n == 7 else 1)) % n)+.5)/n*2-1 if n > 3 else (-.78, .74, -.10)[i]; L.append(S(cs[(i*3+R) % len(cs)], x*.92+.05*math.sin(b*.3+i), -H+2*H*q-FT*u, u, ('spin', 'sway', 'clap')[(i+R) % 3], 0, b, a=al*op, z=z, blur=bl))
        return L, [], None
    return f
def nap(b, d): al = ss(b/4)*(1-ss((b-(d-6))/6)); return [S(c, (i % 4-1.5)*.42, .04 if i < 4 else -.44, .68, 'float', i*.11, b, a=al, z=1+i//4) for i, c in enumerate(('whale', 'star', 'octopus', 'fish', 'crab', 'turtle', 'jelly', 'puffer'))], [], None
dark = v.dark; F = ['kick', 'clap', 'hat', 'shk', 'bass', 'keys', 'hook', 'fill']; OP = sf.OP; PK = sf.PK; CN = sf.CN; BP = lambda n: 'fx:pop@'+','.join(f'{4*i+2}.0' for i in range(n)); BT = lambda n: 'fx:twinkle@'+','.join(f'{4*i+2}.1' for i in range(n))
SHOW = [
 (title, 4, 'tide', ['keys', 'shk', 'bongo', 'fill', 'arp']),
 (solo('fish'), 9, 'tide', ['kick', 'bass', 'keys', 'shk', 'clap', 'fill']+OP),
 (trio('turtle', 'star', 'crab'), 8, 'tide', F),
 (bubbles(['jelly', 'puffer']), 8, 'tide', ['pad', 'arp', 'bass', 'kick', 'hook', BP(2), BT(2)]),
 (school('whale', ['fish', 'puffer']), 8, 'tide', ['pad', 'arp', 'bass', 'kick', 'shk', 'hook']),
 (lit(all8(('sway', 'boogie', 'clap', 'spin'), A8)), 8, 'tide', F+['stab', 'hook8']),
 (dark, 1, 'glitter', ['pad']),
 (solo('octopus'), 9, 'glitter', ['kick', 'bass', 'keys', 'bongo', 'clap', 'fill']+OP),
 (peek(['whale', 'crab', 'fish', 'turtle', 'jelly', 'star', 'puffer', 'octopus']), 8, 'glitter', ['kick', 'bass', 'bongo', 'hook', PK]),
 (count(['fish', 'crab', 'turtle', 'star', 'octopus', 'jelly', 'puffer', 'whale']), 15, 'glitter', F+[CN]),
 (lit(line(['star', 'octopus', 'fish', 'crab', 'turtle'])), 8, 'glitter', F+['stab']),
 (solo('crab'), 9, 'glitter', ['kick', 'clap', 'bass', 'arp', 'hat', 'fill']+OP),
 (lit(dosido(('fish', 'puffer'), ('octopus', 'star'), ('turtle', 'crab'))), 8, 'glitter', F+['bongo', 'hook8']),
 (dark, 1, 'reef', ['shk', 'bongo']),
 (solo('turtle'), 9, 'reef', ['kick', 'bass', 'keys', 'bongo', 'clap', 'fill']+OP),
 (conga(['fish', 'octopus', 'puffer', 'star', 'whale']), 8, 'reef', F+['conga']),
 (shadow(['whale', 'crab', 'jelly']), 9, 'reef', ['kick', 'bass', 'bongo', 'hook', 'shk', sf.RV(3)]),
 (bubbles(['star', 'whale']), 8, 'reef', ['kick', 'clap', 'bass', 'keys', 'hook', 'arp', BP(2), BT(2)]),
 (drift(A8), 8, 'reef', ['pad', 'arp', 'kick', 'bass', 'hook']),
 (trio('jelly', 'fish', 'octopus', ('spin', 'boogie', 'clap', 'sway')), 8, 'reef', F+['bongo']),
 (lit(ring(A8)), 8, 'reef', F+['bongo', 'hook8']),
 (lit(all8(('boogie', 'clap', 'boogie', 'spin'), ('jelly', 'whale', 'crab', 'turtle', 'star', 'puffer', 'octopus', 'fish'))), 8, 'reef', F+['stab', 'conga', 'cow', 'hook8']),
 (dark, 1, 'deep', ['pad']),
 (night('whale', 1.16), 12, 'deep', ['pad', 'arp', 'hook']),
 (nap, 16, 'deep', ['pad', 'arp', 'hook', 'bass']),
 (night('turtle', 1.2), 12, 'deep', ['pad', 'arp']),
]
if __name__ == '__main__': v.SHOW = SHOW; v.main()
