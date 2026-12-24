"""Second and third part of every song: own beat, key, melody and lead, same clock as the animation.
Melodies are scale degrees per bar ("'" = octave up, "," = down, "." = hold, "-" = rest). 8 or 16 slots = straight, 12 = triplets."""
import numpy as np
import groove as G
from groove import SR, T, hz, filt, env, rng, c
# ---------------------------------------------------------------- extra voices
def steelpan(m, d): t = T(max(.5, min(d, 1.2))); f = hz(m); return (np.sin(2*np.pi*f*t)+.55*np.sin(2*np.pi*2*f*t+.4)*np.exp(-t*5)+.25*np.sin(2*np.pi*3.01*f*t)*np.exp(-t*9))*np.exp(-t*4)*np.minimum(1, t/.004)*np.minimum(1, (t[-1]-t)/.05)*.42
def reed(m, d): t = T(d); f = hz(m); return sum(np.sin(2*np.pi*f*k*dt*t+k)/k**1.25 for k in (1, 2, 3, 4, 5, 7) for dt in (.9975, 1.0025))*env(t.size, .02, 2., .75, .05)*.11
def toy(m, d): t = T(.8); f = hz(m); return (np.sin(2*np.pi*f*t)*np.exp(-t*5)+.4*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*12)+.25*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*25))*np.minimum(1, t/.002)*np.minimum(1, (.8-t)/.05)*.48
def flute(m, d): t = T(d); ph = np.cumsum(hz(m)*(1+.0035*np.sin(2*np.pi*5*t)*np.minimum(1, t/.3)))/SR; return (np.sin(2*np.pi*ph)+.25*np.sin(4*np.pi*ph)+.08*np.sin(6*np.pi*ph)+filt(rng.normal(size=t.size), [1500, 5000], 'band')*.02)*env(t.size, .05, 3, .8, .09)*.25
def organ(m, d): t = T(d); f = hz(m); return sum(a*np.sin(2*np.pi*f*k*t) for k, a in ((1, 1), (2, .6), (3, .3), (4, .2)))*env(t.size, .006, .5, .7, .03)*.13
def snap(): t = T(.12); return filt(rng.normal(size=t.size), [1600, 4200], 'band')*np.exp(-t*55)*.5
def brush(): t = T(.11); return filt(rng.normal(size=t.size), [1800, 8000], 'band')*np.exp(-t*38)*.32
def snare(): t = T(.26); return (np.sin(2*np.pi*(185*t+.6*(1-np.exp(-t*50))))*np.exp(-t*22)*.6+filt(rng.normal(size=t.size), [900, 7000], 'band')*np.exp(-t*17)*.45)*.9
def crash(): t = T(1.6); return filt(rng.normal(size=t.size), 3500, 'high')*np.exp(-t*3.2)*np.minimum(1, t/.004)*.30
def boom(): t = T(.6); return np.sin(2*np.pi*(44*t+2.2*(1-np.exp(-t*25))))*np.exp(-t*6)*.95
def rise(): t = T(.6); w = t/.6; return filt(rng.normal(size=t.size), [900, 6000], 'band')*w**2.2*.35
LEAD = dict(steelpan=steelpan, reed=reed, toy=toy, flute=flute, marimba=lambda m, d: G.marimba(m), kalimba=lambda m, d: G.kalimba(m), pluck=lambda m, d: G.pluck(m), whistle=G.whistle, brass=G.brass)
LG = dict(steelpan=.62, reed=.80, toy=.55, flute=.66, marimba=.60, kalimba=.62, pluck=.60, whistle=.60, brass=.95)
# ---------------------------------------------------------------- beats. slots per bar g; each voice = [(slot, gain)]; bass = (slot, chord tone 1/3/5/8, length); keys = (slot, length)
E8 = range(8); X16 = range(16)
FEEL = {
 'shuffle': dict(g=12, kick=[(0, 1), (3, .7), (6, 1), (9, .7)], hat=[(0, .5), (2, .8), (3, .5), (5, .9), (6, .5), (8, .8), (9, .5), (11, .9)], snap=[(3, 1), (9, 1)], bass=[(0, 1, 2), (2, 1, 1), (3, 3, 3), (6, 5, 2), (8, 5, 1), (9, 6, 3)], keys=[(2, 1), (5, 1), (8, 1), (11, 1)], kv='rhodes'),
 'half': dict(g=16, boom=[(0, 1), (7, .6), (10, .8)], snare=[(8, 1)], snap=[(4, .8), (12, .8)], hat=[(i, .8 if i % 4 == 2 else .4) for i in range(0, 14, 2)]+[(13, .4), (14, .7), (15, .5)], bass=[(0, 1, 6), (7, 1, 2), (10, 5, 4)], keys=[(0, 7), (8, 7)], kv='rhodes'),
 'ska': dict(g=16, kick=[(0, 1), (4, .8), (8, 1), (12, .8)], brush=[(i, 1 if i % 4 == 2 else .45) for i in X16 if i % 4 != 0], bass=[(0, 1, 2), (2, 5, 1), (4, 1, 2), (6, 5, 1), (8, 3, 2), (10, 5, 1), (12, 1, 2), (14, 3, 1)], keys=[(2, 1), (6, 1), (10, 1), (14, 1)], kv='organ'),
 'samba': dict(g=16, tomlo=[(4, 1), (12, 1.0), (15, .5)], kick=[(0, .8), (3, .5), (8, .8), (11, .5)], shk=[(i, 1 if i % 4 in (0, 3) else .5) for i in X16], block=[(0, 1), (3, .8), (6, 1), (10, .8), (13, 1)], bass=[(0, 1, 3), (3, 5, 1), (4, 5, 4), (8, 1, 3), (11, 5, 1), (12, 8, 3)], keys=[(0, 2), (3, 2), (6, 2), (10, 2), (13, 2)], kv='rhodes'),
 'reggae': dict(g=16, kick=[(8, 1)], snare=[(8, .55)], hat=[(0, .4), (3, .5), (4, .9), (7, .5), (8, .4), (11, .5), (12, .9), (15, .5)], bass=[(0, 1, 3), (3, 1, 1), (6, 3, 2), (8, 5, 3), (12, 8, 2), (14, 5, 2)], keys=[(4, 1), (12, 1), (6, 1), (14, 1)], kv='organ'),
 'break': dict(g=16, kick=[(0, 1), (3, .6), (6, .9), (10, 1)], snare=[(4, .7), (12, .8), (15, .35)], hat=[(i, .9 if i % 4 == 2 else .45) for i in X16], bass=[(0, 1, 1), (2, 8, 1), (3, 1, 2), (6, 5, 1), (7, 6, 1), (10, 1, 2), (13, 5, 1), (14, 8, 1)], keys=[(0, 1), (5, 2), (11, 2)], kv='brass'),
 'polka': dict(g=16, kick=[(0, 1), (8, 1)], snare=[(4, .5), (12, .5), (14, .25), (15, .3)], brush=[(2, .6), (6, .6), (10, .6), (14, .6)], bass=[(0, 1, 3), (8, 5, 3)], keys=[(4, 2), (12, 2), (6, 1), (14, 1)], kv='reed'),
 'lull': dict(g=12, bass=[(0, 1, 6), (6, 5, 6)], roll=[1, 5, 8, 10, 8, 5], keys=[(0, 12)], kv='pad', soft=1),
 'drift': dict(g=16, bass=[(0, 1, 6), (6, 5, 6), (12, 8, 4)], roll=[1, 8, 5, 10], keys=[(0, 16)], kv='pad', soft=1, tress=1),
}
def S(feel, key, ch, lead, mel): return dict(feel=feel, key=key, ch=[int(x) for x in ch.split()], lead=lead, mel=[b.split() for b in mel.split('|')])
PARTS = {
 'bop/2': S('shuffle', 70, '1 6 2 5', 'toy', "5 - 5 6 - 5 3 - - 5 - - | 6 - 6 1' - 6 5 - 3 1 . . | 2 - 2 4 - 2 6 - 5 4 - - | 2 - 4 5 - 6 7 . . 5 . ."),
 'bop/3': S('ska', 67, '1 4 1 5', 'brass', "1 3 5 5 6 5 3 - | 4 4 6 6 1' . 6 - | 5 5 3 3 1 3 5 - | 4 . 2 . 5 . - -"),
 'orbit/2': S('half', 67, '6 4 1 5', 'flute', "6 . . 1' . . 7 . | 6 . . 4 . . . - | 5 . . 3 . . 5 . | 2' . . 7 . . . -"),
 'orbit/3': S('samba', 62, '1 2 5 1', 'steelpan', "3 - - 5 - - 3 - 1 . - 2 3 . - - | 4 - - 6 - - 4 - 2 . - 3 4 . - - | 5 - - 7 - - 2' - 7 . - 6 5 . - - | 3 - - 5 - - 1' - 1' . . . - - - -"),
 'cumbia/2': S('reggae', 69, '1 4 1 5', 'steelpan', "- 3 5 . 3 . 1 . | - 4 6 . 4 . 1 . | - 3 5 . 1' . 5 . | - 2 5 . 4 . 2 ."),
 'cumbia/3': S('polka', 72, '1 5 5 1', 'reed', "5 - 5 - 3 - 5 - 1' - 5 - 3 - 5 - | 4 - 4 - 2 - 4 - 7 - 4 - 2 - 4 - | 5 - 6 - 7 - 5 - 2' - 7 - 5 - 6 - | 5 - 3 - 3 - 2 - 1 . . . - - - -"),
 'sleepy/2': S('lull', 72, '1 6 4 5', 'toy', "5 . . 3 . . 5 . . 3 . . | 1' . . 6 . . 5 . . . . . | 6 . . 4 . . 6 . . 1' . . | 5 . . 2 . . 5 . . . . -"),
 'sleepy/3': S('drift', 67, '4 1 4 1', 'flute', "6 . . 5 . . 4 . | 3 . . 5 . . . - | 6 . . 1' . . 6 . | 5 . . . . . - -"),
 'stomp/2': S('half', 70, '6 6 4 5', 'brass', "6 - 6 - 1' . 6 - | 3 - 5 - 6 . . - | 4 - 4 - 6 . 1' - | 7 - 6 - 5 . . -"),
 'stomp/3': S('ska', 69, '1 1 4 5', 'whistle', "1 - 1 2 3 - 1 - 5 - 3 - 1 - - - | 1 - 1 2 3 - 5 - 1' - 5 - 3 - - - | 6 - 6 5 4 - 6 - 1' - 6 - 4 - - - | 5 - 5 6 7 - 5 - 2' . . . 5 - - -"),
 'jungle/2': S('samba', 65, '2 5 1 6', 'steelpan', "2 - - 4 - - 6 - 4 . - 2 4 . - - | 5 - - 4 - - 2 - 7, . - 2 5 . - - | 3 - - 5 - - 1' - 5 . - 3 5 . - - | 6 - - 5 - - 3 - 1 . - 3 6 . - -"),
 'jungle/3': S('shuffle', 67, '1 1 4 5', 'marimba', "1 - 3 5 - 3 6 - 5 3 . . | 1 - 3 5 - 3 1' . . - - - | 4 - 6 1' - 6 4 - 6 1' . . | 7 - 6 5 - 4 2 . . - - -"),
 'march/2': S('reggae', 65, '1 6 4 5', 'steelpan', "- 5 3 . 5 . 1' . | - 6 1' . 6 . 5 . | - 4 6 . 1' . 6 . | - 5 7 . 5 . 2 ."),
 'march/3': S('break', 67, '1 5 2 4', 'pluck', "5 - 5 - - 3 - 5 - 6 - - 5 . - - | 2' - 2' - - 7 - 5 - 6 - - 7 . - - | 6 - 6 - - 4 - 2 - 4 - - 6 . - - | 1' - 6 - - 4 - 6 - 5 - - 4 . - -"),
 'dream/2': S('lull', 70, '4 1 2 5', 'toy', "1' . . 6 . . 4 . . 6 . . | 5 . . 3 . . 1 . . . . . | 2 . . 4 . . 6 . . 4 . . | 5 . . 7 . . 2' . . . . -"),
 'dream/3': S('drift', 68, '1 4 1 5', 'flute', "3 . . 5 . . 1' . | 6 . . 4 . . . - | 5 . . 3 . . 1 . | 2 . . . . . - -"),
 'belt/2': S('ska', 72, '1 6 2 5', 'reed', "5 3 5 3 6 5 3 - | 6 1' 6 5 3 . 1 - | 2 4 2 4 6 4 2 - | 5 . 4 . 2 . - -"),
 'belt/3': S('half', 67, '6 5 4 5', 'marimba', "3 . 6 . . 5 3 . | 2 . 5 . . 4 2 . | 1 . 4 . . 6 1' . | 7 . . . 5 . . -"),
 'tumble/2': S('shuffle', 65, '1 4 5 1', 'toy', "3 - 3 5 - 3 1 - 3 5 - - | 4 - 4 6 - 4 1 - 4 6 - - | 5 - 5 7 - 5 2 - 4 5 - - | 3 - 5 1' . . 5 - 3 1 . ."),
 'tumble/3': S('samba', 60, '6 4 1 5', 'whistle', "6 - - 1' - - 3' - 1' . - 6 1' . - - | 4 - - 6 - - 1' - 6 . - 4 6 . - - | 3 - - 5 - - 1' - 5 . - 3 5 . - - | 2 - - 5 - - 7 - 5 . . . - - - -"),
 'picnic/2': S('polka', 67, '1 1 5 1', 'reed', "3 5 3 5 1' . 5 . | 3 5 3 5 1' . . - | 4 5 4 5 2' . 7 . | 1' 5 3 5 1 . . -"),
 'picnic/3': S('break', 64, '1 4 6 5', 'marimba', "3 - 3 - - 5 - 3 - 1 - - 3 . - - | 4 - 4 - - 6 - 4 - 1 - - 4 . - - | 6 - 6 - - 1' - 6 - 5 - - 3 . - - | 5 - 5 - - 7 - 5 - 4 - - 2 . - -"),
 'moon/2': S('lull', 68, '1 4 6 5', 'toy', "1' . . 5 . . 3 . . 5 . . | 6 . . 4 . . 1 . . . . . | 3 . . 6 . . 1' . . 6 . . | 5 . . 4 . . 2 . . . . -"),
 'moon/3': S('drift', 66, '4 5 1 1', 'flute', "4 . . 6 . . 1' . | 7 . . 5 . . . - | 3 . . 5 . . 1' . | 5 . . . . . - -"),
 'grill/2': S('ska', 70, '1 4 5 1', 'reed', "3 5 3 5 1' 5 3 - | 6 4 6 4 1' . 6 - | 7 5 7 5 2' 7 5 - | 1' . 5 . 3 . - -"),
 'grill/3': S('half', 72, '6 4 1 5', 'pluck', "3 - 6 . - 1' 6 . | 4 - 6 . - 6 4 . | 5 - 3 . - 5 1' . | 7 - 5 . 2 . . -"),
 'munch/2': S('shuffle', 67, '1 6 4 5', 'brass', "5 - 5 3 - 5 1' - 5 3 - - | 6 - 6 5 - 3 6 - 5 3 - - | 4 - 4 6 - 4 1' - 6 4 - - | 5 - 7 2' . . 7 - 6 5 . ."),
 'munch/3': S('samba', 65, '1 4 2 5', 'steelpan', "5 - - 3 - - 1 - 3 . - 5 1' . - - | 6 - - 4 - - 1 - 4 . - 6 1' . - - | 6 - - 4 - - 2 - 4 . - 6 1' . - - | 7 - - 5 - - 4 - 2 . . . - - - -"),
 'fair/2': S('reggae', 67, '1 2 4 1', 'toy', "- 5 3 5 1' . 5 . | - 6 4 6 2' . 6 . | - 6 4 6 1' . 6 . | - 5 3 5 1 . . -"),
 'fair/3': S('break', 65, '1 6 4 5', 'reed', "5 - 5 - - 6 - 5 - 3 - - 5 . - - | 6 - 6 - - 1' - 6 - 5 - - 3 . - - | 6 - 4 - - 6 - 1' - 6 - - 4 . - - | 5 - 7 - - 2' - 7 - 5 - - 5 . - -"),
 'crumbs/2': S('lull', 65, '1 4 1 5', 'toy', "3 . . 5 . . 1' . . 5 . . | 6 . . 4 . . 1 . . . . . | 5 . . 3 . . 5 . . 1' . . | 7 . . 5 . . 2 . . . . -"),
 'crumbs/3': S('drift', 70, '6 4 1 1', 'flute', "3 . . 6 . . 5 . | 4 . . 6 . . . - | 5 . . 3 . . 1 . | 3 . . . . . - -"),
 'doodle/2': S('samba', 67, '1 4 5 1', 'steelpan', "3 - - 5 - - 3 - 1' . - 5 3 . - - | 4 - - 6 - - 4 - 1' . - 6 4 . - - | 5 - - 7 - - 5 - 2' . - 7 5 . - - | 3 - - 5 - - 3 - 1 . . . - - - -"),
 'doodle/3': S('shuffle', 65, '1 6 2 5', 'reed', "1 - 3 5 - 5 6 - 5 3 . . | 3 - 5 6 - 6 1' - 6 5 . . | 4 - 6 6 - 4 2 - 4 6 . . | 5 - 4 2 - 7, 5 . . - - -"),
 'mixup/2': S('half', 68, '4 5 3 6', 'toy', "4 - 6 - 1' - 6 - | 5 - 7 - 2' . 7 - | 5 - 3 - 7 . 5 - | 6 . 3 . 1 . - -"),
 'mixup/3': S('ska', 65, '1 4 5 1', 'brass', "1' - 5 - 3 - 5 - | 1' - 6 - 4 - 6 - | 2' - 7 - 5 - 7 - | 1' . 5 . 1' . - -"),
 'arc/2': S('reggae', 72, '4 1 5 1', 'steelpan', "- 6 4 6 1' . 6 . | - 5 3 5 1' . 5 . | - 7 5 4 2 . 5 . | - 3 5 3 1 . . -"),
 'arc/3': S('polka', 70, '1 5 1 4', 'whistle', "5 - 3 5 1' - 5 - 3 - 5 - 3 . . - | 4 - 2 4 7 - 4 - 2 - 4 - 2 . . - | 5 - 3 5 1' - 5 - 3 - 1' - 5 . . - | 6 - 4 6 1' - 6 - 4 . . . - - - -"),
 'hush/2': S('lull', 67, '1 5 6 4', 'toy', "3 . . 5 . . 1' . . 5 . . | 2 . . 5 . . 7 . . . . . | 1' . . 6 . . 3 . . 6 . . | 4 . . 6 . . 1' . . . . -"),
 'hush/3': S('drift', 72, '4 3 4 1', 'flute', "1' . . 6 . . 4 . | 7 . . 5 . . . - | 6 . . 4 . . 1 . | 3 . . . . . - -"),
 'tide/2': S('reggae', 68, '1 5 6 4', 'steelpan', "- 3 5 3 1' . 5 . | - 2 5 2 7 . 5 . | - 3 6 3 1' . 6 . | - 4 6 4 1' . 6 ."),
 'tide/3': S('ska', 72, '1 2 5 1', 'toy', "3 5 1' 5 3 5 1 - | 4 6 2' 6 4 6 2 - | 5 7 2' 7 5 4 2 - | 3 . 5 . 1' . - -"),
 'glitter/2': S('samba', 65, '4 5 6 1', 'steelpan', "6 - - 4 - - 1' - 6 . - 4 6 . - - | 7 - - 5 - - 2' - 7 . - 5 7 . - - | 1' - - 6 - - 3 - 6 . - 1' 6 . - - | 5 - - 3 - - 5 - 1' . . . - - - -"),
 'glitter/3': S('half', 70, '2 5 1 6', 'brass', "2 - 4 - 6 . 4 - | 5 - 7 - 2' . 7 - | 1' - 5 - 3 . 5 - | 6 - 3 . 1 . . -"),
 'reef/2': S('break', 68, '1 4 5 4', 'pluck', "1 - 3 - - 5 - 3 - 1' - - 5 . - - | 1' - 6 - - 4 - 6 - 4 - - 6 . - - | 2' - 7 - - 5 - 7 - 5 - - 7 . - - | 1' - 6 - - 4 - 6 - 1' - - 6 . - -"),
 'reef/3': S('shuffle', 70, '1 6 4 5', 'whistle', "5 - 3 5 - 6 5 - 3 1 . . | 6 - 5 6 - 1' 6 - 5 3 . . | 4 - 6 1' - 6 4 - 6 1' . . | 7 - 6 5 - 4 2 - 4 5 . ."),
 'deep/2': S('lull', 63, '1 4 2 5', 'toy', "5 . . 1' . . 3 . . 1' . . | 6 . . 4 . . 6 . . . . . | 4 . . 6 . . 2 . . 6 . . | 5 . . 7 . . 2' . . . . -"),
 'deep/3': S('drift', 68, '1 6 4 1', 'flute', "5 . . 3 . . 1 . | 3 . . 6 . . . - | 4 . . 6 . . 1' . | 5 . . . . . - -"),
}
SC = (0, 2, 4, 5, 7, 9, 11)
def deg(n): o, i = divmod(n-1, 7); return 12*o+SC[i]
def tok(s): n = int(s.strip("',")); return deg(n)+12*s.count("'")-12*s.count(',')
def chord(r): return [deg(r+k) for k in (0, 2, 4)]
def tone(r, t): return deg(r+t-1)          # 1,3,5,6,8,10 counted from the chord root inside the key
def notes(P):
    """[(bar, start 0..1, length in bars, midi)]"""
    out = []
    for b, bar in enumerate(P['mel']):
        g = len(bar); assert g in (8, 12, 16), (g, bar)
        for i, s in enumerate(bar):
            if s in '.-': continue
            j = i+1
            while j < g and bar[j] == '.': j += 1
            out.append((b, i/g, (j-i)/g, P['key']+tok(s)))
    return out
def play(P, bars, L, put, t0, spb, kickduck):
    """one scene of part 2/3. L = scene layers: more layers = fuller arrangement"""
    put_ = put; up = dict(polka=1.32, reggae=1.22, ska=1.12, drift=1.12).get(P['feel'], 1.)
    def put(x, t, g=1., *a): put_(x, t, g*up, *a)
    F = FEEL[P['feel']]; g = F['g']; bar = 4*spb; at = lambda b, q: t0+b*bar+q*bar; soft = F.get('soft'); drums = L & {'kick', 'clap', 'tom', 'cow', 'conga', 'bongo'} or 'hook' in L; NT = notes(P); low = P['key'] % 12+36; low -= 12 if low > 43 else 0
    for b in range(bars):
        r = P['ch'][b % 4]; ch = chord(r)
        if not soft and drums:
            for nm, fn, gn, pan in (('kick', G.kick, .80, 0), ('boom', boom, .85, 0), ('snare', snare, .42, 0), ('tomlo', G.tom, .62, 0), ('snap', snap, .45, .2), ('brush', brush, .55, -.2), ('hat', G.hat, .34, .25), ('shk', G.shaker, .55, -.35), ('block', G.knock, .30, .45)):
                for q, v in F.get(nm, []):
                    t = at(b, q/g); put(fn() if nm in ('hat', 'shk') else c(fn), t, gn*v, pan, .1 if nm != 'kick' else 0)
                    if nm in ('kick', 'boom'): kickduck(t)
            if 'clap' in L or 'hook8' in L:
                for q in (.25, .75): put(c(G.clap), at(b, q)-.036, .42, .08, .25)
        if 'bass' in L or not soft and drums:
            for q, t_, ln in F['bass']: m = low+tone(r, t_); m -= 12 if m > 55 else 0; put(c(G.bass, m, round(ln/g*bar*.93, 3)), at(b, q/g), .70 if not soft else .42)
        for q, ln in F['keys']:
            for j, x in enumerate(ch):
                m = 60+(P['key']+x) % 12; d = round(ln/g*bar*(.9 if ln > 1 else .7), 3); kv = F['kv']
                if kv == 'pad': put(c(G.pad, m-12, round(d+.6, 3)), at(b, q/g), .95, -.5+.5*j, .4)
                else: put(c(dict(rhodes=G.rhodes, organ=organ, reed=reed, brass=G.brass)[kv], m, d+(.1 if kv == 'rhodes' else 0)), at(b, q/g), dict(rhodes=.46, organ=.55, reed=.34, brass=.42)[kv], -.3+.3*j, .2)
        if soft:
            R = F['roll']; n = 12 if g == 12 else 8
            for i in range(n): put(c(G.kalimba, 60+P['key'] % 12+tone(r, R[i % len(R)])), at(b, i/n), .20, .4*(-1)**i, .5)
        elif 'arp' in L or 'hook8' in L:
            n = 12 if g == 12 else 8
            for i in range(n): put(c(G.kalimba, 72+(P['key']+ch[(i*2) % 3]) % 12), at(b, i/n), .13, .45*(-1)**i, .45)
        if 'bongo' in L or 'conga' in L:
            for q, m in (((0, 69), (2, 64), (3, 69), (5, 64), (6, 69), (8, 64), (9, 69), (11, 64)) if g == 12 else ((0, 69), (3, 64), (6, 69), (8, 64), (11, 69), (14, 64))): put(c(G.conga, m), at(b, q/g), .20, .4, .12)
        enter = 0 if 'hook' in L or soft or bars < 8 else 2       # quieter scenes wait two bars, then the tune comes in
        if b >= enter:
            for b_, q, ln, m in NT:
                if b_ != b % 4: continue
                d = round(max(.12, ln*bar*.95), 3); put(c2(P['lead'], m, d), at(b, q), LG[P['lead']]*(.9+.2*rng.random())*(1 if not soft else .75), -.05, .30)
                if 'hook8' in L or (b//4) % 2 == 1 and not soft: put(G.kalimba(m+12 if m < 82 else m), at(b, q), .16, .35, .4)       # sparkle on every second time round
MEM = {}
def c2(ld, m, d):
    k = (ld, m, d)
    if k not in MEM: MEM[k] = LEAD[ld](m, d)
    return MEM[k]
def split(show):
    """[(scene, bars, song, layers)] -> plan [(style, bars, layers)]: every song is cut in three at the scene changes nearest to its thirds"""
    out = []; i = 0
    while i < len(show):
        j = i
        while j < len(show) and show[j][2] == show[i][2]: j += 1
        grp = show[i:j]; tot = sum(s[1] for s in grp); acc = np.cumsum([0]+[s[1] for s in grp]); N = len(grp); best = min(((abs(acc[a]-tot/3)+abs(acc[z]-2*tot/3), a, z) for a in range(1, N) for z in range(a+1, N) if acc[a] > 1), key=lambda q: q[0]); _, a, z = best
        for k, s in enumerate(grp): p = 1 if k < a else 2 if k < z else 3; out.append((s[2] if p == 1 else f'{s[2]}/{p}', s[1], list(s[3])+(['switch'] if k in (a, z) else [])))
        i = j
    return out
