"""thumbnail + 24 s vertical Short for a show:  python3 planetbop/extras_show.py dinos|sushi FRAMES OUTDIR"""
import sys, os, subprocess, numpy as np, cv2, glob; sys.path.insert(0, os.path.dirname(__file__))
import video as v, groove
from video import ss, back
W, F, O = sys.argv[1:4]; v.FONT = sorted(glob.glob(os.path.dirname(os.path.abspath(__file__))+'/../assets/fonts/*redoka*.ttf'))[0]; os.makedirs(O, exist_ok=True)
if W == 'dinos':
    import show_dinos as s; X = lambda c, x, g, u, m, b, **k: [s.D(c, x, g, u, m, 0, b, **k)]; TITLE, SLUG, SONG = 'Dino Stomp', 'dino-stomp', 'stomp'
    def thumb(b, d): return s.D('trike', -.56, -.50, 1.42, 'roar', 0, 2, z=3) and [s.D('trike', -.58, -.52, 1.40, 'stomp', 0, .3, z=3), s.D('rex', .56, -.52, 1.46, 'roar', 0, 2, z=4), s.E('para', 0, -.47, .92, 'eggbot', z=6), s.D('para', 0, -.36, .74, 'clap', 0, 1, z=5, pool=False)], [('title', TITLE, 0, .365, .235, 1.)], ('trike', 0, 0, .35)
    def one(b, d): o = ss((b-(d-1))/1); return s.hatch_at('rex', 0, -.44-o*1.5, 1.45, b-4, b, 'clap' if b < 8 else 'roar'), s.label('rex', b, 7, 11, .47, .15), ('rex', 0, 0, .3*(1-o))
    CNT, SIX = ('trike', 'para', 'anky'), s.A6; LAY = [['fx:knock@0.0,0.2', 'fx:crack@1.0', 'fx:pop@1.0.12', 'fx:roar@2.1.7', 'tom'], ['tom', 'fx:pop@0.0,1.0,2.0'], ['tom', 'stab', 'hook8', 'fx:roar@2.1.7']]; LAST = 'roar'
elif W == 'food':
    import show_food as s; X = lambda c, x, g, u, m, b, **k: [s.S(c, x, g, u, m, 0, b, **k)]; TITLE, SLUG, SONG = 'Yummy Boogie', 'yummy-boogie', 'grill'
    def thumb(b, d): return [s.S('burger', -.55, -.50, 1.30, 'sway', 0, .2, z=3), s.S('taco', .55, -.50, 1.30, 'boogie', 0, 2.5, z=4, lift=-.08), s.B('hotdog', 0, -.47, .80, 'boxbot', z=6), s.S('apple', 0, -.36, .62, 'clap', 0, 1, z=5, pool=False)], [('title', TITLE, 0, .36, .205, 1.)], ('burger', 0, 0, .35)
    def one(b, d): o = ss((b-(d-1))/1); return s.openbox('burger', 0, -.44-o*1.5, 1.40, b-4, b, 'clap' if b < 8 else 'boogie'), s.label('burger', b, 7, 11, .47), ('burger', 0, 0, .3*(1-o))
    CNT, SIX = ('taco', 'apple', 'hotdog'), ('burger', 'taco', 'corndog', 'chip', 'steak', 'potato'); LAY = [[]]*3; LAST = 'boogie'
elif W == 'crayon':
    import show_crayon as s; X = lambda c, x, g, u, m, b, **k: [s.S(c, x, g, u, m, 0, b, **k)]; TITLE, SLUG, SONG = 'Crayon Jam', 'crayon-jam', 'doodle'
    import math; arcs = [(c, s.curve(lambda q, r=r: (-r*1.5*math.cos(q), -.34+r*math.sin(q)), 0, math.pi)) for c, r in (('red', .60), ('yellow', .535), ('green', .47), ('blue', .405), ('purple', .34))]
    def thumb(b, d): return [s.S('red', -.62, -.49, 1.22, 'boogie', 0, 2.5, z=3), s.S('yellow', 0, -.49, 1.05, 'clap', 0, 1, z=5), s.S('blue', .62, -.49, 1.22, 'boogie', 0, .4, z=4)], [('stroke', s.RGB[c], p, 1, .062, 1, 0) for c, p in arcs]+[('title', TITLE, 0, .375, .215, 1.)], None
    HT = s.path([(x*.95, y-.02) for x, y in s.SHAPE['Heart']])
    def one(b, d): L, ov, g = s.art([('red', HT, 1, 6, True)], {'red': (0, -.62)}, u=1.0, w=.036, burst=False)(b, 60); o = ss((b-(d-1))/1); [i.update(y=i['y']-o*1.4) for i in L]; return L, [(q[:6]+(1-o,)+q[7:] if False else q[:5]+(1-o,)+q[6:]) if q[0] == 'stroke' else q for q in ov]+([('text', 'Heart', 0, .56, .15, back((b-7)/1)*(1-o))] if b > 7 else []), None
    CNT, SIX = ('red', 'blue', 'yellow'), ('red', 'orange', 'yellow', 'green', 'blue', 'purple'); LAST = 'boogie'
elif W == 'sea':
    import show_sea as s; X = lambda c, x, g, u, m, b, **k: [s.S(c, x, g, u, m, 0, b, **k)]; TITLE, SLUG, SONG = 'Deep Sea Disco', 'deep-sea-disco', 'tide'
    def thumb(b, d): return [s.S('octopus', -.58, -.47, 1.20, 'boogie', 0, 2.5, z=3), s.S('whale', .55, -.47, 1.16, 'sway', 0, .2, z=4), s.S('fish', 0, -.40, .80, 'clap', 0, 1, z=5)], [('spots', 40, 1.6), ('bubble', .02, -.20, .265, 1, 0), ('title', TITLE, 0, .365, .188, 1.)], ('whale', 0, 0, .35)
    def one(b, d): L, ov, g = s.bubbles(['jelly'])(b+1.5, 16); return L, [('text', 'Jellyfish', 0, .47, .15, q[5]) if q[0] == 'text' else q for q in ov], g
    CNT, SIX = ('fish', 'turtle', 'crab'), ('octopus', 'fish', 'whale', 'star', 'turtle', 'jelly'); LAST = 'boogie'
else:
    import show_sushi as s; X = lambda c, x, g, u, m, b, **k: s.on(c, x, g, u, m, 0, b, **k); TITLE, SLUG, SONG = 'Sushi Roll', 'sushi-roll', 'belt'
    def thumb(b, d): return s.on('salmon', -.56, -.36, 1.32, 'sway', 0, .2, z=3)+s.on('shrimp', .56, -.36, 1.32, 'clap', 0, 1, z=4)+s.on('maki', 0, -.42, 1.05, 'clap', 0, 1, z=5), [('belt', -.40, .30, .1, 1.), ('title', TITLE, 0, .345, .25, 1.)], ('salmon', 0, 0, .35)
    def one(b, d): o = ss((b-(d-1))/1); g = -.36-o*1.5; t = b-4; return [s.P('salmon', 0, g-(1-back(b/1.5))*.9, 1.5, z=1)]+([s.S('salmon', 0, g, 1.5, 'clap' if b < 8 else 'spin', 0, b, z=1, lift=s.drop(t), pool=False, sway=.4)] if t > -1.35 else []), s.label('salmon', b, 5, 11, .42), ('salmon', 0, 0, .3*(1-o))
    CNT, SIX = ('maki', 'egg', 'roe'), s.A6; LAY = [['fx:plop@1.0', 'fx:twinkle@1.1'], ['fx:plop@0.0,1.0,2.0'], ['stab', 'hook8', 'fx:whoosh@2.0.6']]; LAST = 'roll'
im = v.Stage(F, 1080).frame(thumb, 0, 1, 0); cv2.imwrite(f'{O}/{SLUG}-thumbnail.jpg', cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA)[..., ::-1], [1, 93])
S = v.Stage(F, 1920, 1080)
def cnt(b, d):
    k = min(3, int(b//4)+1); t = b-(k-1)*4; o = ss((b-(d-1))/1); L = []; Y = (.10, -.34, -.78)
    for i in range(k): e = back(t/1) if i == k-1 else 1; L += X(CNT[i], .12+(1-e)*1.2+o*1.3, Y[i]+.02, .82, 'clap', b)
    return L, [('num', str(k), -.31, .62, .32, back(t/.8)*(1-o))], None
def fin(b, d):
    g = [(-.24, .15), (.24, .15), (-.24, -.30), (.24, -.30), (-.24, -.75), (.24, -.75)]; L = []
    for i, (c, (x, y)) in enumerate(zip(SIX, g)): L += X(c, x+(1 if x > 0 else -1)*(1-back((b-i*.3)/1.5)), y, .74, 'clap' if b < 8 else LAST if b < 12 else 'spin', b)
    return L, [('title', TITLE, 0, .70, .165 if len(TITLE) < 11 else .132 if len(TITLE) < 13 else .115, back((b-1)/1.2))] if b > 1 else [], None
SQ = [(one, 3), (cnt, 3), (fin, 4)]; full = v.FULL; bs = 4*v.SPB
if '--check' in sys.argv:
    cv2.imwrite(f'/tmp/{SLUG}-chk.jpg', np.hstack([cv2.resize(S.frame(f, b, n*4, 1), (270, 480), interpolation=cv2.INTER_AREA) for f, n, b in ((one, 3, 5), (one, 3, 10), (cnt, 3, 10), (fin, 4, 6), (fin, 4, 10))])[..., ::-1]); sys.exit()
subprocess.run([sys.executable, os.path.dirname(os.path.abspath(__file__))+'/short_audio.py', dict(dinos='ds', sushi='sr', food='yb', crayon='cj', sea='dd')[W], O+'/short.wav'], check=True)
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '60', '-i', '-', '-i', O+'/short.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', f'{O}/{SLUG}-short.mp4'], stdin=subprocess.PIPE); T = 0
for fn, bars in SQ:
    for k in range(round(bars*bs*60)): p.stdin.write(S.frame(fn, k/60/v.SPB, bars*4, T+k/60).tobytes())
    T += bars*bs; S.lib.clear()
p.stdin.close(); print('short', p.wait(), T)
