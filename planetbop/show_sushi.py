"""Sushi Roll: scenes for the sushi episode. python3 planetbop/show_sushi.py --frames F --out O [...same flags as video.py]"""
import sys, os, math; sys.path.insert(0, os.path.dirname(__file__))
import video as v
from video import ss, back, TAU
v.SPB = .6; v.SKY = 'lanterns'; v.STILL = ('plate',)
v.GLOW = dict(salmon=(255, 125, 60), shrimp=(255, 95, 110), egg=(255, 190, 40), maki=(60, 205, 110), roe=(255, 95, 35), temaki=(140, 215, 70))
NAME = dict(salmon='Salmon', shrimp='Shrimp', egg='Egg', maki='Maki Roll', roe='Salmon Roe', temaki='Hand Roll')
A6 = list(NAME); mix = lambda b, seq: seq[int(b//4) % len(seq)]; FT = .26; GO = lambda p: ss((p-.18)/.46)
def S(c, x, g, u, m='sway', ph=0., b=0., a=1., z=None, blur=0, lift=0., pool=True, rot=0., sway=1.):
    """a sushi standing at floor height g (screen heights from the middle)"""
    p = ((b/8 if m == 'float' else b/4)+ph) % 1; dx = dy = 0
    if m == 'sway': dx = .045*math.sin(TAU*p)*sway
    if m == 'clap': dy = .045*abs(math.sin(4*math.pi*p))
    if m == 'spin': dy = .11*math.sin(math.pi*ss((p-.16)/.5))
    if m == 'roll': dy = .12*math.sin(math.pi*GO(p))
    dy += lift; k = max(.35, 1-2.0*dy)
    return dict(c=c, m=m, p=p, x=x+dx*u, y=g+(FT+dy)*u, u=u, blur=blur, a=a, z=(1-g) if z is None else z, rot=rot, pivot=1.30, pool=(x+dx*u, g+.012*u, .34*u*k) if pool and not blur else None)
def P(c, x, g, u, a=1., z=None, blur=0): return dict(c=c, m='plate', p=0, x=x, y=g, u=u, blur=blur, a=a, z=((1-g) if z is None else z)-.001, rot=0, pool=None)
def on(c, x, g, u, m='sway', ph=0., b=0., a=1., z=None, plate=None, blur=0, lift=0.): return [P(plate or c, x, g, u, a, z, blur), S(c, x, g, u, m, ph, b, a, z, blur, lift, pool=False, sway=.4)]
def drop(t): """height above the plate, t beats around landing at 0; small bounce after"""; return 1.35*ss(-t/1.3) if t < 0 else .13*math.sin(math.pi*t/.7) if t < .7 else 0
def label(c, b, t0, t1, y=.385): return [('text', NAME[c], 0, y, .115, back((b-t0)/1.2)*(1-ss((b-t1)/1)))] if t0 < b < t1+1 else []
def bar(b, d, y, h, sp=0., dirn=1): return ('belt', y, h, b*sp*dirn, ss(b/2)*(1-ss((b-(d-1.6))/1.6)))
# ---------------------------------------------------------------- scenes
def title(b, d):
    e = back((b-1)/2); o = ss((b-(d-2))/2); L = []
    for i, c in enumerate(('salmon', 'maki', 'egg', 'roe', 'shrimp')): x = -1.65+.62*i+b*.055; L += on(c, x, -.33, .66, 'clap' if b > 8 else 'sway', 0, b, a=ss(b/1.5)*(1-o), z=1)
    return L, [bar(b, d, -.35, .20, .055)]+([('title', 'Sushi Roll', 0, .25, .235, e*(1-o))] if b > 1 else []), None
def solo(c, seq=('clap', 'sway', 'spin', 'roll', 'clap', 'sway'), u=1.40):
    """empty plate slides in, two bars of waiting, sushi drops on with a plop, name, big dance"""
    def f(b, d):
        e = back(b/2.2); o = ss((b-(d-2.4))/2.4); x = -1.7*(1-e)+1.7*o; g = -.365; t = b-8; L = [P(c, x, g, u*(1+.02*math.sin(math.pi*b)*(1 if t < 0 else 0)), z=1)]
        if t > -1.35: m = 'clap' if t < 4 else mix(b-12, seq); r = m == 'roll'; L.append(S(c, x, g, u, m, 0, b, z=1, lift=drop(t)+(.0 if not r else .02), pool=False, sway=.5))
        return L, label(c, b, 9.5, 20, .40), (c, x, g+.42, .26*ss((t+1)/1.5)*(1-o))
    return f
def belt(cs, u=1.0, dirn=1, seq=('sway', 'clap', 'sway', 'spin'), sp=.075, g=-.30):
    def f(b, d):
        n = len(cs); W = 3.1; al = ss(b/1.5)*(1-ss((b-(d-1.5))/1.5)); L = []
        for i, c in enumerate(cs): q = (i/n+dirn*b*sp/W+.11) % 1; L += on(c, -W/2+W*q, g, u, mix(b, seq), 0, b, a=al, z=1+.01*i)
        return L, [bar(b, d, g-.02, .26*u, sp, dirn)], None
    return f
def twobelts(top, bot, u=.66):
    """opposite directions, dancing in turns: top row, bottom row, everybody"""
    def f(b, d):
        W = 2.7; al = ss(b/1.5)*(1-ss((b-(d-1.5))/1.5)); L = []; k = int(b//4) % 4
        for cs, g, dr, act in ((top, .10, 1, k in (0, 2, 3)), (bot, -.40, -1, k in (1, 2, 3))):
            for i, c in enumerate(cs): q = (i/len(cs)+dr*b*.06/W+.07) % 1; L += on(c, -W/2+W*q, g, u, ('spin' if k == 3 else 'clap') if act else 'sway', 0, b, a=al, z=1-g+.001*i)
        return L, [bar(b, d, .085, .17, .06, 1), bar(b, d, -.415, .17, .06, -1)], None
    return f
def rollby(cs, dirn=1, u=.92, step=.52):
    """everyone crouches together, then cartwheels one place along. every bar."""
    def f(b, d):
        n = len(cs); W = step*n; al = ss(b/1.5)*(1-ss((b-(d-1.5))/1.5)); k = b//4+GO((b % 4)/4); L = []
        for i, c in enumerate(cs): q = (i*step+k*step+.26) % W-W/2; L.append(S(c, q, -.32, u, 'roll', 0, b, a=al, z=1+.001*i))
        return L, [], None
    return f
def copycat(lead, l, r, S_=('roll', 'clap', 'spin', 'sway')):
    """leader does a trick, friends copy it a bar later"""
    def f(b, d):
        k = int(b//4); e = back(b/2); e2 = back((b-1.5)/2); o = ss((b-(d-2.4))/2.4); t = S_[(k//2) % 4]; m1 = t if k % 2 == 0 else 'sway'; m2 = t if k % 2 else 'sway'
        L = [S(lead, 0, -.42-(1-e)*1.1-o*1.2, 1.16, m1, 0, b, z=2)]+[S(c, sx*.62, -.26-(1-e2)*1.1-o*1.2, .76, m2, 0, b, z=1) for c, sx in ((l, -1), (r, 1))]
        return L, [], (lead, 0, -.05, .22*(1-o))
    return f
def peek(order):
    """pops up from behind the belt"""
    sp = (-.50, .50, 0, -.62, .62, 0)
    def f(b, d):
        k = int(b//4); t = b % 4
        if k >= len(order): return [], [], None
        c = order[k]; x = sp[k % 6]; e = back((t-.35)/.9)*(1-ss((t-3.1)/.8)); return [S(c, x, -1.42+.86*e, 1.30, 'sway', 0, b, pool=False)], [], (c, x, -.1, .24*max(0, e))
    return f
def count(cs):
    """plates arrive in a row, one sushi plops down for every number"""
    def f(b, d):
        n = len(cs); st = (d-8)/n; o = ss((b-(d-2.4))/2.4); L = []; k = max(0, min(n, int((b-2)//st)+1)) if b >= 2 else 0; gp = .284
        for i, c in enumerate(cs):
            x = (i-(n-1)/2)*gp+(1-back((b-i*.15)/1.8))*-2.2+o*2.4; g = -.30; t = b-2-i*st; L.append(P(c, x, g, .485, z=1))
            if t > -1.35: L.append(S(c, x, g, .52, 'clap' if b < d-4 else 'spin', 0, b, z=1.01+.001*i, lift=drop(t)*2.0, pool=False))
        t = b-2-(k-1)*st if k else 0
        return L, [bar(b, d, -.32, .17)]+([('num', str(k), 0, .27, .42, back(t/.8)*(1-o))] if k else []), None
    return f
def tower(cs, u=.62):
    """stack them up: each new friend lands on top and the whole tower wobbles"""
    H = dict(salmon=.335, shrimp=.335, egg=.345, maki=.40, roe=.37, temaki=.44)
    def f(b, d):
        n = len(cs); L = []; h = 0; o = ss((b-(d-2.6))/2.6); k = min(n-1, int(max(0, b-2)//6)); t = b-2-k*6; w = (.05*math.sin(math.pi*b/2)+(.05*math.sin(TAU*t/1.4)*math.exp(-1.3*t) if t > 0 else 0))*min(1, (k+1)/2)
        X = lambda y: w*y*1.5; g = -.43-o*1.6
        for i, c in enumerate(cs):
            q = b-2-i*6
            if q > -1.35: x = X(h); L.append(S(c, x, g+h, u, 'clap', 0, b, z=1+i*.1, lift=drop(q)*1.7+.0, pool=i == 0, rot=w*.55, sway=0))
            h += H[c]*u*(1-.10*math.exp(-3*max(0, t)) if i < k else 1)-.035
        e = back(b/1.5); return [P('egg', 0, g-(1-e)*.8, u*1.25, z=.9)]+L, [], ('egg', 0, -.1, .2*(1-o))
    return f
def carousel(cs, sgn=1):
    """round table: plates circle, front ones big"""
    def f(b, d):
        L = []; e = ss(b/3); o = ss((b-(d-2.6))/2.6); m = mix(b, ('sway', 'clap', 'sway', 'spin'))
        for i, c in enumerate(cs): an = TAU*(i/len(cs)+sgn*b/40); y = math.sin(an); L += on(c, .66*math.cos(an)*e+o*(1.3 if math.cos(an) > 0 else -1.3), -.14+.20*y, .80-.20*y, m, 0, b, z=1-y, a=e)
        return L, [], None
    return f
def rain(cs):
    """sushi floating down at three depths"""
    LAY = [(7, .40, .020, 1, .55, .3), (6, .72, .032, 0, 1., .6), (3, 1.30, .056, 2, 1., .9)]
    def f(b, d):
        L = []; al = ss(b/2)*(1-ss((b-(d-2))/2))
        for R, (n, u, sp, bl, op, z) in enumerate(LAY):
            for i in range(n): q = (i*(.382 if n > 3 else .333)+R*.21+b*sp) % 1; H = .5+.32*u; x = (((i*(3 if n == 7 else 1)) % n)+.5)/n*2-1 if n > 3 else (-.78, .74, -.10)[i]; L.append(dict(S(cs[(i*2+R) % len(cs)], x*.92, H-2*H*q-FT*u, u, ('spin', 'sway', 'clap')[(i+R) % 3], 0, b, a=al*op, z=z, blur=bl, pool=False)))
        return L, [], None
    return f
def all6(seq=('sway', 'clap', 'roll', 'spin')):
    def f(b, d):
        L = []; m = mix(b, seq); o = ss((b-(d-2.6))/2.6)
        for i, c in enumerate(A6): r = i//3; e = back((b-i*.3)/1.6); L += on(c, (i % 3-1)*.58, (.06 if r == 0 else -.42)-(1-e)*1.2-o*1.3, .76, m, 0, b, z=r+1)
        return L, [('burst', 0, 0, b)] if m == 'clap' else [], None
    return f
def night(c, u=1.30):
    def f(b, d): e = ss(b/5); o = ss((b-(d-8))/8); return on(c, 0, -.38-(1-e)*.9, u, 'float', 0, b, a=1-o), [], (c, 0, -.05, .18*(.4+.6*e)*(1-o))
    return f
def nap(b, d):
    al = ss(b/4)*(1-ss((b-(d-6))/6)); L = []
    for i, c in enumerate(('egg', 'maki', 'shrimp', 'roe', 'salmon', 'temaki')): L += on(c, (i % 3-1)*.58, .07 if i < 3 else -.40, .72, 'float', i*.13, b, a=al, z=1+i//3)
    return L, [], None
dark = v.dark; F = ['kick', 'clap', 'hat', 'shk', 'bass', 'keys', 'hook', 'fill']
PL = 'fx:plop@2.0'; TW = 'fx:twinkle@2.2'; W = lambda *k: 'fx:whoosh@'+','.join(f'{x}.0.6' for x in k); CN = 'fx:plop@0.2,2.2,4.2,6.2,8.2,10.2'; TN = lambda n: 'fx:plop@'+','.join(f'{(2+6*i)//4}.{(2+6*i) % 4}' for i in range(n)); PK = 'fx:pop@'+','.join(f'{i}.0.4' for i in range(8)); FD = tuple(range(8))
SHOW = [
 (title, 4, 'belt', ['keys', 'shk', 'bongo', 'fill']),
 (solo('salmon'), 9, 'belt', ['kick', 'bass', 'keys', 'shk', 'clap', 'fill', PL, TW, W(6)]),
 (belt(['salmon', 'maki', 'egg', 'temaki', 'shrimp']), 8, 'belt', F),
 (peek(['maki', 'shrimp', 'roe', 'egg', 'temaki', 'salmon', 'shrimp', 'maki']), 8, 'belt', ['kick', 'bass', 'bongo', 'hook', PK]),
 (solo('maki', seq=('roll', 'clap', 'roll', 'spin', 'sway', 'clap')), 9, 'belt', ['kick', 'clap', 'bass', 'arp', 'shk', 'fill', PL, TW, W(3, 5)]),
 (count(['salmon', 'maki', 'shrimp', 'egg', 'roe', 'temaki']), 14, 'belt', F+[CN]),
 (all6(), 8, 'belt', F+['stab', 'hook8', W(2, 6)]),
 (dark, 1, 'tumble', ['pad']),
 (solo('shrimp'), 9, 'tumble', ['kick', 'bass', 'keys', 'bongo', 'shk', 'clap', 'fill', PL, TW, W(6)]),
 (rollby(['maki', 'salmon', 'egg', 'roe', 'shrimp']), 8, 'tumble', F+[W(*FD)]),
 (tower(['roe', 'salmon', 'egg', 'maki']), 9, 'tumble', ['kick', 'bass', 'keys', 'shk', 'bongo', 'hook', TN(4)]),
 (copycat('egg', 'maki', 'salmon'), 9, 'tumble', F+['bongo', W(0, 1, 8)]),
 (solo('egg'), 9, 'tumble', ['kick', 'clap', 'bass', 'arp', 'hat', 'fill', PL, TW, W(6)]),
 (rain(['shrimp', 'egg', 'maki', 'salmon', 'temaki', 'roe']), 8, 'tumble', ['pad', 'arp', 'kick', 'bass', 'hook']),
 (carousel(A6), 8, 'tumble', F+['bongo', 'hook8']),
 (dark, 1, 'picnic', ['shk', 'bongo']),
 (solo('roe', seq=('sway', 'clap', 'spin', 'sway', 'clap', 'roll')), 9, 'picnic', ['kick', 'bass', 'keys', 'bongo', 'clap', 'fill', PL, TW, W(8)]),
 (twobelts(['egg', 'shrimp', 'temaki', 'salmon'], ['maki', 'roe', 'salmon', 'egg']), 8, 'picnic', F+['conga']),
 (peek(['egg', 'roe', 'temaki', 'salmon', 'maki', 'shrimp', 'roe', 'egg']), 8, 'picnic', ['bongo', 'bass', 'arp', 'shk', PK]),
 (solo('temaki'), 9, 'picnic', ['kick', 'clap', 'bass', 'keys', 'conga', 'shk', 'fill', PL, TW, W(6)]),
 (count(['egg', 'temaki', 'roe', 'salmon', 'maki', 'shrimp']), 14, 'picnic', F+['conga', CN]),
 (rollby(['temaki', 'shrimp', 'maki', 'egg', 'salmon'], step=.50), 8, 'picnic', F+['bongo', W(*FD)]),
 (copycat('maki', 'roe', 'temaki', ('spin', 'roll', 'clap', 'sway')), 9, 'picnic', F+['bongo', W(2, 3)]),
 (all6(('clap', 'roll', 'sway', 'spin')), 8, 'picnic', F+['stab', 'conga', 'cow', 'hook8', W(1, 5)]),
 (dark, 1, 'moon', ['pad']),
 (night('egg'), 12, 'moon', ['pad', 'arp', 'hook']),
 (nap, 16, 'moon', ['pad', 'arp', 'hook', 'bass']),
 (night('salmon'), 12, 'moon', ['pad', 'arp']),
]
if __name__ == '__main__': v.SHOW = SHOW; v.main()
