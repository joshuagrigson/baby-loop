"""Original groove synth for Planet Bop. No samples, no AI music: every note is written below and synthesised here.
render(plan) -> stereo float array. plan = list of (style, bars, layers) in song order."""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000
rng = np.random.default_rng(4)
NOTE = {n: i for i, n in enumerate(['C','Db','D','Eb','E','F','Gb','G','Ab','A','Bb','B'])}
def hz(m): return 440*2**((m-69)/12)
def env(n, a, d, s=0, r=.02, hold=None):
    t = np.arange(n)/SR; e = np.minimum(1, t/a)*(s+(1-s)*np.exp(-t/d)); k = min(n, int(r*SR)); e[-k:] *= np.linspace(1, 0, k); return e
def filt(x, f, kind='low', o=2): return sosfilt(butter(o, np.array(f)/(SR/2), kind, output='sos'), x)
def T(d): return np.arange(int(d*SR))/SR
# --- voices
def kick():  t = T(.32); return np.sin(2*np.pi*(48*t+ 26*(1-np.exp(-t*38))/ 9.5*2))*np.exp(-t*11)*.95 + filt(rng.normal(size=t.size), 2500)*np.exp(-t*220)*.12
def clap():
    t = T(.24); n = filt(rng.normal(size=t.size), [900, 5200], 'band'); e = sum(np.where(t >= o, np.exp(-(t-o)*(170 if o < .025 else 24)), 0) for o in (0, .011, .023, .030)); return n*e*.5
def hat(o=False): t = T(.16 if o else .05); return filt(rng.normal(size=t.size), 7500, 'high')*np.exp(-t*(22 if o else 90))*.22
def shaker(): t = T(.09); return filt(rng.normal(size=t.size), [4500, 11000], 'band')*np.sin(np.pi*np.minimum(1, t/.09))**1.5*.28
def conga(m): t = T(.28); return np.sin(2*np.pi*(hz(m)*t+ .9*(1-np.exp(-t*60))))*np.exp(-t*15)*.5
def cow(): t = T(.2); return (np.sin(2*np.pi*587*t)+.6*np.sin(2*np.pi*845*t))*np.exp(-t*22)*.18
def bass(m, d):
    t = T(d); f = hz(m); x = sum(np.sin(2*np.pi*f*k*t)/k*np.exp(-t*(2.2+k*1.7)) for k in range(1, 9)); return np.tanh(x*1.2)*env(t.size, .005, .5, .45, .03)*.5
def rhodes(m, d):
    t = T(d); f = hz(m); mod = np.sin(2*np.pi*f*t)*1.1*np.exp(-t*2.5)+.16*np.sin(2*np.pi*f*14*t)*np.exp(-t*16)
    return np.sin(2*np.pi*f*t+mod)*env(t.size, .004, 1.1, .1, .06)*.30*(1+.12*np.sin(2*np.pi*4.6*t))
def marimba(m, d=.6): t = T(d); f = hz(m); return (np.sin(2*np.pi*f*t)*np.exp(-t*7)+.35*np.sin(2*np.pi*f*3.93*t)*np.exp(-t*24)+.08*np.sin(2*np.pi*f*9.2*t)*np.exp(-t*60))*np.minimum(1, t/.002)*.6
def kalimba(m, d=1.2): t = T(d); f = hz(m); return (np.sin(2*np.pi*f*t)*np.exp(-t*4)+.22*np.sin(2*np.pi*f*5.42*t)*np.exp(-t*22)+.12*np.sin(2*np.pi*2*f*t)*np.exp(-t*6))*np.minimum(1, t/.002)*.5
def whistle(m, d): t = T(d); v = 1+.004*np.sin(2*np.pi*5.5*t)*np.minimum(1, t/.25); ph = np.cumsum(hz(m)*v)/SR; return (np.sin(2*np.pi*ph)+.06*np.sin(4*np.pi*ph))*env(t.size, .035, 3, .8, .07)*.26
def brass(m, d): t = T(d); f = hz(m); x = sum(np.sin(2*np.pi*f*k*t+k)/k*np.minimum(1, t/(.012+.005*k)) for k in range(1, 8)); return x*env(t.size, .012, .25, .55, .05)*.16
def pad(m, d):
    t = T(d); f = hz(m); x = sum(np.sin(2*np.pi*f*dt*t+p)+.35*np.sin(4*np.pi*f*dt*t+p) for dt, p in ((.997, 0), (1.003, 2), (1, 4))); return x*np.minimum(1, t/.6)*np.minimum(1, (d-t)/.6)*.055
def tom(): t = T(.42); return (np.sin(2*np.pi*(62*t+1.6*(1-np.exp(-t*22))))*np.exp(-t*8)+filt(rng.normal(size=t.size), 700)*np.exp(-t*40)*.25)*.9
def roar():        # friendly growl: buzzy voice sliding up then down through two vowels
    t = T(1.05); f = 105+75*np.sin(np.pi*np.minimum(1, t/1.0))**.8+5*np.sin(2*np.pi*23*t); ph = np.cumsum(f)/SR; x = sum(np.sin(2*np.pi*ph*k)/k for k in range(1, 24)); x = filt(x, [260, 900], 'band', 1)+.35*filt(x, [900, 2100], 'band', 1); return x*np.minimum(1, t/.07)*np.minimum(1, (1.05-t)/.45)*(1+.25*np.sin(2*np.pi*23*t))*.5
def crack(): t = T(.16); return filt(rng.normal(size=t.size), [1400, 5000], 'band')*sum(np.where(t >= o, np.exp(-(t-o)*130), 0) for o in (0, .028, .05, .085))*.6
def pop(): t = T(.16); ph = 2*np.pi*np.cumsum(320+900*np.minimum(1, t/.07))/SR; return np.sin(ph)*np.exp(-t*24)*np.minimum(1, t/.004)*.7
def knock(): t = T(.09); return (np.sin(2*np.pi*760*t)+.5*np.sin(2*np.pi*1240*t))*np.exp(-t*55)*.5
def twinkle(): x = np.zeros(int(.9*SR)); [x.__setitem__(slice(int(i*.07*SR), int(i*.07*SR)+int(.5*SR)), x[int(i*.07*SR):int(i*.07*SR)+int(.5*SR)]+kalimba(m, .5)*.5) for i, m in enumerate((84, 88, 91, 96))]; return x
def plop(): t = T(.24); ph = 2*np.pi*np.cumsum(620*np.exp(-t*13)+130)/SR; return (np.sin(ph)*np.exp(-t*15)+filt(rng.normal(size=t.size), 900)*np.exp(-t*60)*.3)*np.minimum(1, t/.003)*.9
def whoosh(): t = T(.85); n = rng.normal(size=t.size); w = np.clip(np.sin(np.pi*t/.85), 0, 1)**2; return (filt(n, [500, 1400], 'band')*(1-w)+filt(n, [1100, 3000], 'band')*w)*w*.6
def pluck(m, d=1.): t = T(d); f = hz(m); return sum(np.sin(2*np.pi*f*k*(1+.0004*k*k)*t)*np.exp(-t*(3.2+2.1*k))*np.sin(np.pi*k*.22)/k for k in range(1, 12))*np.minimum(1, t/.002)*np.minimum(1, (d-t)/.05)*.75
FX = dict(plop=plop, whoosh=whoosh, roar=roar, crack=crack, pop=pop, knock=knock, twinkle=twinkle); FXG = dict(plop=.6, whoosh=.32, roar=.55, crack=.40, pop=.45, knock=.35, twinkle=.35)
# --- songs: chords (root, quality), bassline pattern in 16ths, hooks as (step16, scale midi, length16)
Q = {'maj7': (0, 4, 7, 11), 'm7': (0, 3, 7, 10), '7': (0, 4, 7, 10), 'add9': (0, 4, 7, 14), '6': (0, 4, 7, 9)}
SONGS = {
 'bop':   dict(bpm=100, swing=.10, ch=[('F', 'maj7'), ('D', 'm7'), ('Bb', 'maj7'), ('C', '7')], bass=[(0, 0, 3), (3, 12, 1), (6, 7, 2), (8, 0, 2), (11, 10, 1), (14, 7, 2)],
     hook=[(0, 72, 2), (3, 72, 1), (4, 74, 2), (6, 77, 4), (12, 74, 2), (14, 72, 2), (16, 69, 2), (19, 69, 1), (20, 72, 2), (22, 74, 6), (32, 77, 2), (35, 77, 1), (36, 79, 2), (38, 81, 4), (44, 79, 2), (46, 77, 2), (48, 79, 2), (52, 76, 2), (56, 72, 4)], lead='marimba'),
 'orbit': dict(bpm=100, swing=.0, ch=[('A', 'm7'), ('G', '6'), ('F', 'maj7'), ('G', '7')], bass=[(2, 0, 2), (6, 0, 2), (8, 12, 1), (10, 0, 2), (14, 7, 2)],
     hook=[(0, 76, 3), (4, 79, 3), (8, 81, 4), (14, 79, 2), (16, 76, 3), (20, 74, 3), (24, 71, 6), (32, 72, 3), (36, 76, 3), (40, 79, 4), (46, 81, 2), (48, 83, 3), (52, 79, 3), (56, 74, 6)], lead='kalimba'),
 'cumbia':dict(bpm=100, swing=.0, ch=[('G', 'add9'), ('E', 'm7'), ('C', '6'), ('D', '7')], bass=[(0, 0, 4), (8, 7, 3), (12, 4, 3)],
     hook=[(2, 74, 2), (4, 79, 2), (6, 83, 2), (8, 81, 2), (10, 79, 4), (18, 76, 2), (20, 79, 2), (22, 83, 2), (24, 81, 2), (26, 79, 4), (34, 76, 2), (36, 79, 2), (38, 84, 2), (40, 83, 2), (42, 79, 4), (50, 78, 2), (52, 81, 2), (54, 84, 2), (56, 81, 6)], lead='whistle'),
 'sleepy':dict(bpm=100, swing=.0, ch=[('F', 'maj7'), ('C', 'add9'), ('D', 'm7'), ('Bb', 'maj7')], bass=[(0, 0, 14)],
     hook=[(0, 81, 6), (8, 79, 6), (16, 76, 10), (32, 77, 6), (40, 76, 6), (48, 74, 10)], lead='kalimba'),
 # Dino Stomp
 'stomp': dict(bpm=96, swing=.14, ch=[('D', 'm7'), ('D', 'm7'), ('G', '7'), ('A', 'm7')], bass=[(0, 0, 2), (3, 0, 1), (4, 12, 1), (6, 10, 2), (8, 0, 2), (11, 7, 1), (12, 10, 1), (14, 12, 2)],
     hook=[(0, 74, 2), (2, 77, 2), (4, 74, 3), (8, 69, 2), (10, 72, 2), (12, 74, 4), (16, 74, 2), (18, 77, 2), (20, 79, 3), (24, 77, 2), (26, 74, 5), (32, 79, 2), (34, 77, 2), (36, 74, 3), (40, 71, 2), (42, 74, 2), (44, 77, 4), (48, 76, 2), (50, 74, 2), (52, 72, 3), (56, 69, 6)], lead='marimba'),
 'jungle':dict(bpm=96, swing=.0, ch=[('Bb', 'maj7'), ('G', 'm7'), ('Eb', 'maj7'), ('F', '7')], bass=[(0, 0, 3), (4, 7, 2), (7, 12, 1), (8, 0, 3), (12, 7, 2), (15, 10, 1)],
     hook=[(0, 77, 2), (3, 82, 2), (6, 81, 2), (8, 77, 6), (16, 74, 2), (19, 79, 2), (22, 77, 2), (24, 74, 6), (32, 75, 2), (35, 79, 2), (38, 82, 2), (40, 79, 6), (48, 81, 2), (51, 79, 2), (54, 77, 2), (56, 75, 2), (58, 72, 5)], lead='kalimba'),
 'march': dict(bpm=96, swing=.0, ch=[('C', 'add9'), ('A', 'm7'), ('F', '6'), ('G', '7')], bass=[(0, 0, 2), (4, 7, 2), (8, 0, 2), (12, 7, 2)],
     hook=[(0, 79, 3), (3, 79, 1), (4, 76, 2), (6, 79, 2), (8, 84, 6), (16, 81, 3), (19, 81, 1), (20, 79, 2), (22, 76, 2), (24, 72, 6), (32, 77, 3), (35, 77, 1), (36, 81, 2), (38, 84, 2), (40, 81, 6), (48, 79, 2), (50, 77, 2), (52, 74, 2), (54, 71, 2), (56, 74, 6)], lead='whistle'),
 'dream': dict(bpm=96, swing=.0, ch=[('Eb', 'maj7'), ('Bb', 'add9'), ('C', 'm7'), ('Ab', 'maj7')], bass=[(0, 0, 14)],
     hook=[(0, 79, 6), (8, 82, 6), (16, 77, 12), (32, 75, 6), (40, 79, 6), (48, 72, 6), (56, 75, 7)], lead='kalimba'),
 # Sushi Roll
 'belt':  dict(bpm=100, swing=.12, ch=[('G', '6'), ('E', 'm7'), ('A', 'm7'), ('D', '7')], bass=[(0, 0, 2), (4, 7, 1), (6, 12, 2), (8, 0, 2), (12, 7, 1), (14, 10, 1), (15, 12, 1)],
     hook=[(0, 74, 1), (2, 76, 1), (4, 79, 3), (8, 76, 1), (10, 79, 1), (12, 83, 3), (16, 81, 2), (19, 79, 1), (20, 76, 2), (24, 74, 6), (32, 76, 1), (34, 79, 1), (36, 81, 3), (40, 79, 1), (42, 81, 1), (44, 84, 3), (48, 83, 2), (51, 81, 1), (52, 78, 2), (56, 74, 2), (58, 76, 2), (60, 78, 3)], lead='pluck'),
 'tumble':dict(bpm=100, swing=.0, ch=[('C', '6'), ('F', 'maj7'), ('A', 'm7'), ('G', '7')], bass=[(0, 0, 1), (2, 0, 1), (3, 12, 1), (6, 7, 2), (8, 0, 1), (10, 0, 1), (11, 12, 1), (14, 10, 2)],
     hook=[(0, 72, 1), (1, 74, 1), (2, 76, 2), (6, 79, 2), (8, 84, 4), (14, 81, 2), (16, 81, 1), (17, 79, 1), (18, 77, 2), (22, 81, 2), (24, 72, 6), (32, 76, 1), (33, 79, 1), (34, 81, 2), (38, 84, 2), (40, 88, 4), (46, 86, 2), (48, 86, 2), (51, 83, 2), (54, 79, 2), (56, 74, 6)], lead='marimba'),
 'picnic':dict(bpm=100, swing=.16, ch=[('D', 'add9'), ('B', 'm7'), ('G', 'maj7'), ('A', '7')], bass=[(0, 0, 3), (4, 7, 2), (8, 0, 3), (12, 7, 2), (14, 12, 1)],
     hook=[(0, 81, 3), (4, 78, 2), (6, 81, 2), (8, 83, 3), (12, 81, 3), (16, 78, 3), (20, 76, 2), (22, 78, 2), (24, 74, 6), (32, 74, 2), (34, 78, 2), (36, 83, 3), (40, 81, 2), (42, 78, 2), (44, 74, 3), (48, 76, 2), (50, 78, 2), (52, 81, 2), (54, 85, 2), (56, 81, 6)], lead='whistle'),
 'moon':  dict(bpm=100, swing=.0, ch=[('Db', 'maj7'), ('Ab', 'add9'), ('Bb', 'm7'), ('Gb', 'maj7')], bass=[(0, 0, 14)],
     hook=[(0, 77, 6), (8, 80, 8), (18, 75, 12), (32, 73, 6), (40, 77, 6), (48, 70, 6), (56, 73, 7)], lead='pluck'),
 # Yummy Boogie
 'grill': dict(bpm=100, swing=.16, ch=[('F', '6'), ('F', '6'), ('Bb', '6'), ('C', '7')], bass=[(0, 0, 2), (4, 4, 2), (8, 7, 2), (12, 9, 2), (14, 7, 1)],
     hook=[(0, 72, 2), (2, 69, 1), (4, 72, 2), (6, 74, 2), (8, 77, 3), (12, 74, 2), (14, 72, 2), (16, 69, 2), (18, 72, 2), (20, 69, 2), (22, 67, 1), (24, 65, 6), (32, 74, 2), (34, 77, 2), (36, 79, 2), (38, 77, 2), (40, 74, 3), (44, 77, 3), (48, 76, 2), (50, 74, 2), (52, 72, 2), (54, 70, 2), (56, 67, 2), (58, 72, 5)], lead='pluck'),
 'munch': dict(bpm=100, swing=.0, ch=[('E', 'm7'), ('A', '7'), ('D', 'maj7'), ('B', 'm7')], bass=[(0, 0, 1), (3, 0, 1), (4, 12, 1), (7, 10, 1), (8, 0, 2), (11, 7, 1), (14, 12, 1)],
     hook=[(0, 79, 1), (2, 76, 1), (3, 79, 2), (6, 83, 3), (12, 81, 1), (14, 79, 1), (16, 76, 1), (18, 73, 1), (19, 76, 2), (22, 81, 4), (32, 78, 1), (34, 74, 1), (35, 78, 2), (38, 81, 3), (44, 78, 1), (46, 76, 1), (48, 74, 2), (51, 78, 2), (54, 74, 1), (56, 71, 5)], lead='marimba'),
 'fair':  dict(bpm=100, swing=.0, ch=[('Bb', '6'), ('Eb', 'maj7'), ('Bb', '6'), ('F', '7')], bass=[(0, 0, 3), (4, 7, 2), (8, 0, 3), (12, 7, 2)],
     hook=[(0, 74, 1), (1, 77, 1), (2, 82, 2), (4, 77, 1), (6, 74, 1), (8, 77, 3), (12, 74, 2), (16, 75, 1), (17, 79, 1), (18, 82, 2), (20, 79, 1), (22, 75, 1), (24, 79, 5), (32, 77, 1), (33, 74, 1), (34, 70, 2), (36, 74, 1), (38, 77, 1), (40, 82, 3), (44, 77, 2), (48, 75, 2), (50, 72, 2), (52, 69, 2), (54, 72, 2), (56, 77, 5)], lead='whistle'),
 'crumbs':dict(bpm=100, swing=.0, ch=[('G', 'maj7'), ('E', 'm7'), ('C', 'maj7'), ('D', '6')], bass=[(0, 0, 14)],
     hook=[(0, 74, 6), (8, 79, 6), (16, 76, 12), (32, 76, 6), (40, 79, 6), (48, 78, 6), (56, 74, 7)], lead='kalimba'),
 # Crayon Jam
 'doodle':dict(bpm=100, swing=.14, ch=[('C', '6'), ('A', 'm7'), ('D', 'm7'), ('G', '7')], bass=[(0, 0, 2), (3, 0, 1), (6, 7, 2), (8, 12, 2), (11, 7, 1), (14, 0, 2)],
     hook=[(0, 76, 2), (3, 79, 1), (4, 76, 2), (6, 72, 2), (8, 74, 2), (10, 76, 2), (12, 79, 3), (16, 81, 2), (19, 79, 1), (20, 76, 2), (22, 72, 2), (24, 69, 6), (32, 74, 2), (35, 77, 1), (36, 74, 2), (38, 69, 2), (40, 72, 2), (42, 74, 2), (44, 77, 3), (48, 79, 2), (50, 77, 2), (52, 74, 2), (54, 71, 2), (56, 74, 6)], lead='marimba'),
 'mixup': dict(bpm=100, swing=.0, ch=[('F', 'm7'), ('Bb', '7'), ('Eb', 'maj7'), ('C', 'm7')], bass=[(0, 0, 2), (4, 0, 1), (6, 12, 1), (7, 10, 1), (10, 7, 2), (12, 0, 2), (15, 12, 1)],
     hook=[(0, 72, 3), (4, 75, 1), (6, 77, 2), (8, 80, 4), (14, 77, 2), (16, 77, 3), (20, 74, 1), (22, 77, 2), (24, 82, 5), (32, 79, 3), (36, 75, 1), (38, 79, 2), (40, 82, 4), (46, 79, 2), (48, 75, 2), (51, 72, 1), (52, 75, 2), (54, 79, 2), (56, 75, 6)], lead='pluck'),
 'arc':   dict(bpm=100, swing=.0, ch=[('G', 'maj7'), ('D', '6'), ('E', 'm7'), ('C', 'maj7')], bass=[(2, 0, 2), (6, 0, 2), (8, 7, 1), (10, 0, 2), (14, 12, 2)],
     hook=[(0, 74, 2), (2, 76, 2), (4, 79, 4), (10, 78, 2), (12, 79, 4), (16, 81, 2), (18, 78, 2), (20, 74, 4), (26, 76, 2), (28, 74, 4), (32, 76, 2), (34, 79, 2), (36, 83, 4), (42, 81, 2), (44, 79, 4), (48, 84, 3), (52, 83, 2), (54, 79, 2), (56, 76, 6)], lead='kalimba'),
 'hush':  dict(bpm=100, swing=.0, ch=[('A', 'maj7'), ('Gb', 'm7'), ('D', 'maj7'), ('E', '6')], bass=[(0, 0, 14)],
     hook=[(0, 76, 6), (8, 73, 6), (16, 69, 12), (32, 78, 6), (40, 73, 6), (48, 71, 6), (56, 76, 7)], lead='kalimba'),
 # Deep Sea Disco
 'tide':  dict(bpm=100, swing=.0, ch=[('Eb', 'maj7'), ('C', 'm7'), ('F', 'm7'), ('Bb', '7')], bass=[(0, 0, 2), (2, 12, 1), (4, 0, 2), (6, 12, 1), (8, 0, 2), (10, 12, 1), (12, 7, 2), (14, 10, 1)],
     hook=[(0, 79, 2), (3, 77, 1), (4, 75, 2), (6, 79, 3), (10, 82, 2), (12, 79, 3), (16, 75, 2), (19, 74, 1), (20, 72, 2), (22, 75, 6), (32, 77, 2), (35, 75, 1), (36, 72, 2), (38, 77, 3), (42, 80, 2), (44, 77, 3), (48, 74, 2), (51, 77, 1), (52, 80, 2), (54, 77, 2), (56, 74, 6)], lead='kalimba'),
 'glitter':dict(bpm=100, swing=.0, ch=[('A', 'm7'), ('D', '7'), ('G', 'maj7'), ('E', 'm7')], bass=[(0, 0, 1), (2, 12, 1), (4, 0, 1), (6, 12, 1), (8, 0, 1), (10, 12, 1), (12, 7, 1), (14, 12, 1)],
     hook=[(0, 76, 2), (2, 79, 2), (4, 81, 2), (7, 79, 1), (8, 76, 4), (14, 74, 2), (16, 78, 2), (18, 81, 2), (20, 78, 2), (23, 76, 1), (24, 74, 6), (32, 79, 2), (34, 78, 2), (36, 74, 2), (39, 76, 1), (40, 79, 4), (46, 83, 2), (48, 83, 2), (50, 79, 2), (52, 76, 2), (54, 79, 2), (56, 76, 6)], lead='whistle'),
 'reef':  dict(bpm=100, swing=.0, ch=[('F', '6'), ('Bb', 'maj7'), ('C', '7'), ('F', '6')], bass=[(0, 0, 3), (3, 7, 2), (6, 12, 2), (8, 0, 3), (11, 7, 2), (14, 12, 2)],
     hook=[(0, 77, 1), (2, 81, 1), (3, 84, 2), (6, 81, 2), (8, 77, 2), (11, 74, 2), (14, 77, 2), (16, 74, 1), (18, 77, 1), (19, 82, 2), (22, 77, 2), (24, 74, 6), (32, 76, 1), (34, 79, 1), (35, 82, 2), (38, 79, 2), (40, 76, 2), (43, 72, 2), (46, 76, 2), (48, 77, 2), (51, 81, 2), (54, 77, 2), (56, 72, 6)], lead='marimba'),
 'deep':  dict(bpm=100, swing=.0, ch=[('Bb', 'maj7'), ('G', 'm7'), ('Eb', 'maj7'), ('F', '6')], bass=[(0, 0, 14)],
     hook=[(0, 77, 6), (8, 74, 6), (16, 70, 12), (32, 79, 6), (40, 74, 6), (48, 72, 6), (56, 77, 7)], lead='kalimba'),
}
V = dict(marimba=lambda m, d: marimba(m), kalimba=lambda m, d: kalimba(m), pluck=lambda m, d: pluck(m), whistle=whistle, brass=brass)
CACHE = {}
def c(fn, *a):
    k = (fn.__name__,)+a
    if k not in CACHE or fn in (shaker, hat): CACHE[k] = fn(*a)
    return CACHE[k]

def render(plan):
    import parts; bpm = lambda s: SONGS[s.split('/')[0]]['bpm']
    n = int(sum(b*240/bpm(s) for s, b, _ in plan)*SR)+SR*4
    dry = np.zeros((2, n)); wet = np.zeros((2, n)); duck = np.ones(n)
    gaps = []; u = 0.
    for s, b, l in plan:
        if 'switch' in l: gaps.append((u, 60/bpm(s), 'pad' in l and '/' in s and parts.FEEL[parts.PARTS[s]['feel']].get('soft')))
        u += b*240/bpm(s)
    def put(x, t, g=1., pan=0., send=.0, bus=None):
        if bus is None and any(T_-q*1.02 <= t < T_-.045 for T_, q, _ in gaps): return       # one beat of silence before each switch-up
        i = int((t+rng.normal()*.0022)*SR) if t > .01 else int(t*SR); i = max(0, i); x = x[:n-i]; l, r = np.cos((pan+1)*np.pi/4)*g, np.sin((pan+1)*np.pi/4)*g
        dry[0, i:i+x.size] += x*l; dry[1, i:i+x.size] += x*r
        if send: wet[0, i:i+x.size] += x*l*send; wet[1, i:i+x.size] += x*r*send
    t0 = 0.
    for style, bars, lay in plan:
        fx = [q for q in lay if q.startswith('fx:')]; lay = [q for q in lay if not q.startswith('fx:')]
        if '/' in style:
            def kd(t): i = int(t*SR); m = min(n-i, int(.2*SR)); duck[i:i+m] = np.minimum(duck[i:i+m], .62+.38*np.linspace(0, 1, m)**1.2)
            spb = 60/bpm(style); parts.play(parts.PARTS[style], bars, set(lay), put, t0, spb, kd)
            for q in fx:
                nm, wh = q[3:].split('@')
                for w in wh.split(','): b_, bt = w.split('.', 1); put(FX[nm](), t0+(int(b_)*4+float(bt))*spb, FXG.get(nm, .5), .0, .25, 'fx')
            t0 += bars*4*spb; continue
        S = SONGS[style]; spb = 60/S['bpm']; s16 = spb/4; L = set(lay); chn = S['ch']
        def at(bar, st): return t0+bar*4*spb+st*s16+(S['swing']*s16 if st % 2 else 0)
        for b in range(bars):
            r, q = chn[b % 4]; root = NOTE[r]; last = b == bars-1
            if 'kick' in L:
                for st in ((0, 4, 8, 12) if style != 'cumbia' else (0, 8, 14)):
                    put(c(kick), at(b, st), .80); i = int(at(b, st)*SR); m = min(n-i, int(.2*SR)); duck[i:i+m] = np.minimum(duck[i:i+m], .62+.38*np.linspace(0, 1, m)**1.2)
            if 'clap' in L:
                for st in (4, 12): put(c(clap), at(b, st)-.036, .55, .08, .25)
            if 'hat' in L:
                for st in range(0, 16, 2): put(hat(st % 4 == 2), at(b, st), .36 if st % 4 == 2 else .22, .25)
            if 'shk' in L:
                for st in range(16): put(shaker(), at(b, st), (.55 if st % 4 == 2 else .28)*(.85+.3*rng.random()), -.35)
            if 'conga' in L:
                for st, m in ((3, 62), (6, 67), (7, 67), (10, 62), (14, 67), (15, 62)): put(c(conga, m-12), at(b, st), .32, -.45, .15)
            if 'cow' in L:
                for st in (0, 4, 6, 8, 12, 14): put(c(cow), at(b, st), .35, .5, .12)
            if 'bass' in L:
                for st, iv, ln in S['bass']:
                    iv = iv if iv in (0, 7, 12) or iv in Q[q] else 7
                    put(c(bass, 36+(root-12 if root > 7 else root)+iv, round(ln*s16*.95, 3)), at(b, st), .72)
            if 'keys' in L:
                vo = sorted((root+x-60) % 12+60 for x in Q[q]); pat = ((0, 3), (6, 2), (10, 4)) if style not in ('cumbia', 'sleepy') else (((2, 2), (6, 2), (10, 2), (14, 2)) if style == 'cumbia' else ((0, 15),))
                for st, ln in pat:
                    for j, m in enumerate(vo): put(c(rhodes, m, round(ln*s16+.12, 3)), at(b, st)+j*.004, .42, -.25+.16*j, .22)
            if 'pad' in L:
                for j, x in enumerate(Q[q]): put(c(pad, 48+root+x, round(4*spb+.6, 3)), at(b, 0), .9, -.6+.4*j, .4)
            if 'arp' in L:
                vo = [root+x for x in Q[q]]
                for k in range(0, 16, 2 if style not in ('sleepy', 'moon', 'crumbs', 'hush', 'deep') else 4): put(c(kalimba, 72+(vo[(k//2) % 4]) % 12+(12 if k % 8 == 6 else 0)), at(b, k), .20, .45*(-1)**(k//2), .5)
            if 'stab' in L and b % 2 == 1:
                for st in (10, 13):
                    for x in Q[q][:3]: put(c(brass, 60+(root+x) % 12, round(1.6*s16, 3)), at(b, st), .55, .2, .25)
            if last and 'fill' in L:
                for i_, st in enumerate((8, 10, 12, 13, 14, 15)): put(c(conga, 48+i_*2), at(b, st), .5, -.4+.16*i_, .2)
            for nm in ('hook', 'hook8'):
                if nm in L or (nm == 'hook' and bars >= 8 and 'hook' not in L and b >= 2):
                    for st, m, ln in S['hook']:
                        if st//16 == b % 4:
                            ld = V[S['lead']]; x = ld(m, round(ln*s16, 3)); vel = .9+.2*rng.random()
                            put(x, at(b, st % 16), .60*vel, -.05, .30)
                            if nm == 'hook8': put(kalimba(m+12), at(b, st % 16), .22, .35, .4)
        for q in fx:           # one-shot sounds: 'fx:pop@bar.beat,bar.beat'
            nm, wh = q[3:].split('@')
            for w in wh.split(','): b_, bt = w.split('.', 1); put(FX[nm](), t0+(int(b_)*4+float(bt))*spb, FXG.get(nm, .5), .0, .25, 'fx')
        if 'tom' in L:
            for b in range(bars):
                for st in (0, 8): put(c(tom), at(b, st), .75, 0, .12)
        if 'bongo' in L:
            for b in range(bars):
                for st, m in ((0, 69), (2, 64), (3, 69), (6, 69), (7, 64), (8, 69), (10, 64), (11, 64), (13, 69), (14, 64)): put(c(conga, m), at(b, st), .24, .4, .15)
        t0 += bars*4*spb
    for T_, q, soft in gaps:      # stop, clap-clap, hit
        if soft: put(twinkle(), T_-q, .30, 0, .4, 'sw'); continue
        put(clap(), T_-q-.036, .62, 0, .3, 'sw'); put(clap(), T_-q/2-.036, .5, 0, .3, 'sw'); put(parts.rise(), T_-.6, .7, 0, .2, 'sw'); put(parts.crash(), T_, .8, .1, .2, 'sw'); put(parts.boom(), T_, .5, 0, 0, 'sw')
    # room: decaying noise, darkened
    k = int(1.5*SR); ir = rng.normal(size=(2, k))*np.exp(-np.arange(k)/SR*4.2); ir = np.stack([filt(filt(x, 5200), 250, 'high') for x in ir]); ir /= np.sqrt((ir**2).sum(1, keepdims=True))
    wet = np.stack([fftconvolve(wet[i], ir[i])[:n] for i in (0, 1)])
    x = (dry*(.55+.45*duck)+wet*.8*duck); x = np.stack([filt(ch, 32, 'high') for ch in x])
    return x[:, :int(t0*SR)+int(1.5*SR)]
def save(x, path, lufs=-16.):
    """fixed gain only, so the sleepy ending really is quieter than the dancing"""
    import subprocess, re
    x = np.tanh(x/np.percentile(np.abs(x), 99.95)*1.05)*.7; raw = x.T.astype(np.float32).tobytes(); base = ['ffmpeg', '-nostats', '-hide_banner', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-']
    log = subprocess.run(base+['-af', 'ebur128=framelog=quiet', '-f', 'null', '-'], input=raw, capture_output=True).stderr.decode(); now = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', log)[-1])
    subprocess.run(base+['-af', f'volume={lufs-now}dB,alimiter=limit=0.84:level=false', path], input=raw, capture_output=True, check=True); print('LUFS before', now)
if __name__ == '__main__':
    import time; t = time.time(); full = ['kick', 'clap', 'hat', 'shk', 'bass', 'keys', 'hook', 'fill']
    x = render([('bop', 4, full), ('orbit', 4, full+['arp']), ('cumbia', 4, ['kick', 'shk', 'cow', 'conga', 'bass', 'keys', 'hook']), ('sleepy', 4, ['pad', 'arp', 'hook'])]); save(x, '/tmp/groove.wav'); print(x.shape, time.time()-t)
