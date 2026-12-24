"""Crayon Jam: crayons that draw, mix colours and make a rainbow. python3 planetbop/show_crayon.py --frames F --out O [...]"""
import sys, os, math; sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, video as v, show_food as sf
from video import ss, back, TAU
v.SPB = .6; v.SKY = 'doodles'; v.STILL = ('box',)
RGB = dict(red=(255, 60, 60), orange=(255, 140, 35), yellow=(255, 215, 40), green=(70, 215, 90), blue=(60, 135, 255), purple=(150, 90, 255), pink=(255, 115, 185), teal=(35, 210, 200))
v.GLOW = dict(RGB); NAME = {k: k.capitalize() for k in RGB}; TOP = dict(red=1.12, orange=.92, yellow=1.24, green=1.02, blue=1.18, purple=.96, pink=1.0, teal=1.08); A8 = list(NAME)
sf.NAME = NAME; sf.FT = FT = .262; sf.A8 = A8; S, B, openbox, label, solo, trio, peek, count, line, conga, ring, rain, dosido, all8, night = (getattr(sf, k) for k in 'S B openbox label solo trio peek count line conga ring rain dosido all8 night'.split())
# ---------------------------------------------------------------- paths (screen heights from the middle), evenly spaced points
def path(P, n=140, close=False):
    P = np.array(list(P)+([P[0]] if close else []), float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; t = np.linspace(0, d[-1], n); return np.stack([np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])], 1)
def curve(fx, a=0., b=TAU, n=200): return path([fx(a+(b-a)*i/n) for i in range(n+1)])
C0 = (0., .15)
circle = lambda cx=0, cy=.15, r=.24: curve(lambda q: (cx+r*math.sin(q), cy-r*math.cos(q)))
poly = lambda P: path(P, close=True)
def star(cx=0, cy=.15, r=.27): return poly([(cx+(r if i % 2 == 0 else r*.45)*math.sin(TAU*i/10), cy+(r if i % 2 == 0 else r*.45)*math.cos(TAU*i/10)) for i in range(10)])
def heart(cx=0, cy=.17, r=.0165): return curve(lambda q: (cx+r*16*math.sin(q)**3, cy+r*(13*math.cos(q)-5*math.cos(2*q)-2*math.cos(3*q)-math.cos(4*q))), math.pi, 3*math.pi)
SHAPE = dict(Circle=circle(), Square=poly([(-.22, -.07), (-.22, .37), (.22, .37), (.22, -.07)]), Triangle=poly([(-.27, -.07), (0, .39), (.27, -.07)]), Star=star(), Heart=heart(), Moon=poly([(.04+.24*math.cos(q), .15+.24*math.sin(q)) for q in np.linspace(.76, TAU-.76, 60)]+[(.235+.168*math.cos(q), .15+.168*math.sin(q)) for q in np.linspace(TAU-1.74, 1.74, 50)]))
def pen(pts, p): m = min(1, max(0, p))*(len(pts)-1); k = min(int(m), len(pts)-2); return pts[k]+(pts[k+1]-pts[k])*(m-k)
def art(items, home, u=.62, w=.030, seq=('boogie', 'clap', 'spin', 'sway'), burst=True):
    """items = [(crayon, path, start beat, beats, fill?)]; home = {crayon: (x, floor)}. each crayon walks to its line, draws it with the tip, comes home and dances"""
    last = max(i[2]+i[3] for i in items)+2
    def f(b, d):
        o = ss((b-(d-2.4))/2.4); L = []; ov = []; pulse = 1+.0*b
        for c, pts, t0, n, fl in items: q = (b-t0)/n; ov.append(('stroke', RGB[c], pts, ss(q) if n > 3 else min(1, max(0, q)), w, 1-o, ss((b-t0-n)/2.2) if fl else 0))
        for j, (c, (hx, hg)) in enumerate(home.items()):
            mine = [i for i in items if i[0] == c]; e = back((b-.3*j)/1.8); X, G = hx, hg; busy = False; at = lambda pt: (pt[0], pt[1]-(TOP[c]*.2+FT)*u)
            for _, pts, t0, n, fl in mine:
                go, stay = ss((b-(t0-1.6))/1.6), ss((b-t0-n)/1.6)
                if go > 0 and stay < 1: q = (b-t0)/n; x1, g1 = at(pen(pts, ss(q) if n > 3 else q)); k = go*(1-stay); X, G = hx+(x1-hx)*k, hg+(g1-hg)*k+.10*math.sin(math.pi*k)*(1 if 0 < k < 1 else 0); busy = True
            m = 'draw' if busy else mix(b, seq) if b > last else 'sway'
            L.append(S(c, X, G-(1-e)*.8-o*1.0, u, m, 0, b, z=2 if busy else 1, pool=not busy))
        return L, ov+([('burst', 0, .12, b)] if burst and last < b < last+4 else []), None
    return f
mix = sf.mix
def title(b, d):
    e = back((b-1)/2); o = ss((b-(d-2))/2); cs = ('red', 'orange', 'yellow', 'green', 'blue', 'purple'); sq = path([(-.80+1.6*i/120, -.005+.022*math.sin(i*.55)) for i in range(121)]); p = ss((b-3)/6); x = pen(sq, p)
    L = [S(c, (i-2.5)*.27, -.46-(1-back((b-.6-i*.3)/1.4))*.9-o*.9, .54, 'boogie' if b > 10 else 'sway', 0, b, z=1+.01*i) for i, c in enumerate(cs)]
    return L, [('stroke', RGB['pink'], sq, p, .026, 1-o, 0)]+([('title', 'Crayon Jam', 0, .22, .235, e*(1-o))] if b > 1 else []), None
def shapes(lst):
    """one crayon, one shape, four bars each: draw it, colour it in, say it"""
    def f(b, d):
        k = min(len(lst)-1, int(b//16)); t = b-16*k; c, nm = lst[k]; L, ov, g = art([(c, SHAPE[nm], 2.5, 7.5, True)], {c: (-.62, -.44)}, u=.84, w=.036, burst=False)(t, 16)
        if t > 10: ov.append(('text', nm, .60, .15, .115, back((t-10)/1.1)*(1-ss((t-14.4)/1))))
        return L, ov, (c, 0, .12, .16*ss((t-9)/2)*(1-ss((t-14)/2)))
    return f
def blob(r): return curve(lambda q: (r*(1+.10*math.sin(5*q+.5)+.05*math.sin(8*q))*math.sin(q)*1.3, -.07-r*(1+.10*math.sin(5*q+.5)+.05*math.sin(8*q))*math.cos(q)))
BL = {k: blob(.06+.32*k/24) for k in range(25)}
def mixing(lst):
    """two colours meet, whirl together, and a new colour pops out"""
    def f(b, d):
        k = min(len(lst)-1, int(b//16)); t = b-16*k; p, q, n = lst[k]; e = back(t/1.6); go = ss((t-5.6)/2.4); o = ss((t-14)/2); L = []; ov = []; an = TAU*1.25*go**1.5; r = .50*(1-go)
        if t < 8:
            for j, c in enumerate((p, q)): sx = 1 if j else -1; L.append(S(c, sx*r*math.cos(an)+sx*(1-e)*1.2, -.36+sx*.12*math.sin(an)*(1-go), 1.02*(1-.35*go), 'sway' if t < 4 else 'boogie' if t < 5.6 else 'spin', 0, b, z=1+(math.sin(an)*-sx)*.2, a=1-ss((t-7.4)/.6)))
            if 1.5 < t < 6: ov.append(('text', '+', 0, .02, .24, back((t-1.5)/1)*(1-ss((t-5)/.7))))
        else:
            z = back((t-8)/1.2); ov.append(('stroke', RGB[n], BL[24] if t > 9 else BL[int(24*ss((t-8)/1.0))], 1, .03, (1-o)*.8, 1)); L.append(S(n, 0, -.44-o*1.3, 1.24*(.3+.7*z), 'clap' if t < 12 else 'boogie', 0, b, z=2, a=min(1, (t-8)/.3))); ov.append(('text', NAME[n]+'!', 0, .41, .125, back((t-8.6)/1)*(1-o)))
            if t < 10: ov.append(('burst', 0, 0, 1+(t-8)))
        return L, ov, (n, 0, 0, .25*ss((t-8)/1)*(1-o)) if t >= 8 else None
    return f
def rainbow():
    cs = ('red', 'orange', 'yellow', 'green', 'teal', 'blue', 'purple'); it = []; hm = {}
    for i, c in enumerate(cs): r = .53-.052*i; it.append((c, curve(lambda q, r=r: (-r*1.45*math.cos(q), -.10+r*math.sin(q)), 0, math.pi), 3+2.5*i, 7.5, False)); hm[c] = ((i-3)*.25, -.47)
    return art(it, hm, u=.52, w=.050, seq=('boogie', 'clap', 'boogie', 'spin'))
line_ = lambda P: path(P)
def flower():
    petals = curve(lambda q: ((.115+.045*math.cos(5*q))*1.12*math.sin(q), .235+(.115+.045*math.cos(5*q))*1.12*math.cos(q)))
    stem = line_([(0, -.16), (.012, -.06), (0, .07)]); leaf = curve(lambda q: (.085*(1-math.cos(q))*.95, -.075+.045*math.sin(q)*1.1+.03*(1-math.cos(q))))
    return art([('green', stem, 2, 3, False), ('green', leaf, 6.6, 3.2, True), ('pink', petals, 11, 5.5, True), ('yellow', circle(0, .235, .052), 18, 3, True)], {'green': (-.55, -.46), 'pink': (0, -.50), 'yellow': (.55, -.46)}, u=.60)
def boat():
    hull = poly([(-.27, .0), (.27, .0), (.17, -.13), (-.17, -.13)]); sail = poly([(.0, .05), (.0, .39), (.23, .05)]); wave = line_([(-.52+1.04*i/100, -.185+.020*math.sin(i*.42)) for i in range(101)])
    return art([('red', hull, 2, 5, True), ('orange', sail, 8, 5, True), ('blue', wave, 14, 5, False), ('yellow', circle(-.50, .30, .085), 20, 3.2, True)], {'red': (-.66, -.47), 'orange': (-.22, -.50), 'blue': (.22, -.50), 'yellow': (.66, -.47)}, u=.54)
def smiley():
    return art([('yellow', circle(0, .16, .25), 2, 6, True), ('blue', circle(-.085, .22, .022), 9.5, 2, True), ('blue', circle(.085, .22, .022), 13, 2, True), ('red', curve(lambda q: (.13*math.sin(q), .15-.12*math.cos(q)), -1.15, 1.15), 16.5, 3.4, False)], {'yellow': (-.55, -.47), 'blue': (0, -.50), 'red': (.55, -.47)}, u=.60, w=.034)
def nap(b, d): al = ss(b/4)*(1-ss((b-(d-6))/6)); return [S(c, (i % 4-1.5)*.40, .04 if i < 4 else -.44, .70, 'float', i*.11, b, a=al, z=1+i//4) for i, c in enumerate(('teal', 'red', 'yellow', 'purple', 'green', 'pink', 'blue', 'orange'))], [], None
dark = v.dark; F = ['kick', 'clap', 'hat', 'shk', 'bass', 'keys', 'hook', 'fill']; OP = sf.OP; PK = sf.PK; CN = sf.CN
MX = 'fx:whoosh@1.2,5.2,9.2'; MP = 'fx:pop@2.0,6.0,10.0'; MT = 'fx:twinkle@2.1,6.1,10.1'; SH = 'fx:twinkle@2.2,6.2,10.2'; TW = lambda b: f'fx:twinkle@{int(b)//4}.{int(b) % 4}'
SHOW = [
 (title, 4, 'doodle', ['keys', 'shk', 'bongo', 'fill']),
 (solo('red'), 9, 'doodle', ['kick', 'bass', 'keys', 'shk', 'clap', 'fill']+OP),
 (shapes([('red', 'Heart'), ('blue', 'Circle'), ('yellow', 'Star')]), 12, 'doodle', ['kick', 'bass', 'keys', 'bongo', 'hook', 'shk', SH]),
 (line(['red', 'orange', 'yellow', 'green', 'blue', 'purple'], u=.80, gap=.29), 8, 'doodle', F+['stab']),
 (mixing([('red', 'yellow', 'orange'), ('blue', 'yellow', 'green'), ('red', 'blue', 'purple')]), 12, 'doodle', ['kick', 'clap', 'bass', 'keys', 'hook', 'shk', MX, MP, MT]),
 (all8(('sway', 'boogie', 'clap', 'spin'), A8), 8, 'doodle', F+['stab', 'hook8']),
 (dark, 1, 'mixup', ['pad']),
 (solo('blue'), 9, 'mixup', ['kick', 'bass', 'keys', 'bongo', 'clap', 'fill']+OP),
 (flower(), 9, 'mixup', ['kick', 'bass', 'arp', 'hook', 'shk', TW(23)]),
 (peek(['green', 'pink', 'orange', 'purple', 'teal', 'red', 'yellow', 'blue']), 8, 'mixup', ['kick', 'bass', 'bongo', 'hook', PK]),
 (count(['red', 'orange', 'yellow', 'green', 'teal', 'blue', 'purple', 'pink']), 15, 'mixup', F+[CN]),
 (boat(), 9, 'mixup', ['kick', 'clap', 'bass', 'keys', 'hook', 'bongo', TW(24)]),
 (conga(['pink', 'teal', 'orange', 'purple', 'green']), 8, 'mixup', F+['hook8']),
 (dark, 1, 'arc', ['shk', 'bongo']),
 (solo('yellow'), 9, 'arc', ['kick', 'bass', 'keys', 'bongo', 'clap', 'fill']+OP),
 (shapes([('green', 'Triangle'), ('orange', 'Square'), ('purple', 'Moon')]), 12, 'arc', ['kick', 'bass', 'keys', 'bongo', 'hook', 'shk', SH]),
 (trio('purple', 'pink', 'teal'), 8, 'arc', F+['conga']),
 (smiley(), 8, 'arc', ['kick', 'clap', 'bass', 'arp', 'hook', 'shk', TW(21)]),
 (ring(A8), 8, 'arc', F+['bongo', 'hook8']),
 (rainbow(), 12, 'arc', F+['arp', TW(28)]),
 (all8(('boogie', 'clap', 'boogie', 'spin'), ('pink', 'blue', 'yellow', 'red', 'purple', 'green', 'orange', 'teal')), 8, 'arc', F+['stab', 'conga', 'cow', 'hook8']),
 (dark, 1, 'hush', ['pad']),
 (night('teal'), 12, 'hush', ['pad', 'arp', 'hook']),
 (nap, 16, 'hush', ['pad', 'arp', 'hook', 'bass']),
 (night('purple'), 12, 'hush', ['pad', 'arp']),
]
if __name__ == '__main__': v.SHOW = SHOW; v.main()
