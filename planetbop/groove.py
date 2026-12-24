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
}
V = dict(marimba=lambda m, d: marimba(m), kalimba=lambda m, d: kalimba(m), whistle=whistle, brass=brass)
CACHE = {}
def c(fn, *a):
    k = (fn.__name__,)+a
    if k not in CACHE or fn in (shaker, hat): CACHE[k] = fn(*a)
    return CACHE[k]

def render(plan):
    beats = sum(b*4 for _, b, _ in plan); n = int(beats*.6*SR)+SR*4
    dry = np.zeros((2, n)); wet = np.zeros((2, n)); duck = np.ones(n)
    def put(x, t, g=1., pan=0., send=.0, bus=None):
        i = int((t+rng.normal()*.0022)*SR) if t > .01 else int(t*SR); i = max(0, i); x = x[:n-i]; l, r = np.cos((pan+1)*np.pi/4)*g, np.sin((pan+1)*np.pi/4)*g
        dry[0, i:i+x.size] += x*l; dry[1, i:i+x.size] += x*r
        if send: wet[0, i:i+x.size] += x*l*send; wet[1, i:i+x.size] += x*r*send
    t0 = 0.
    for style, bars, lay in plan:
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
                for k in range(0, 16, 2 if style != 'sleepy' else 4): put(c(kalimba, 72+(vo[(k//2) % 4]) % 12+(12 if k % 8 == 6 else 0)), at(b, k), .20, .45*(-1)**(k//2), .5)
            if 'stab' in L and b % 2 == 1:
                for st in (10, 13):
                    for x in Q[q][:3]: put(c(brass, 60+(root+x) % 12, round(1.6*s16, 3)), at(b, st), .55, .2, .25)
            if last and 'fill' in L:
                for i_, st in enumerate((8, 10, 12, 13, 14, 15)): put(c(conga, 48+i_*2), at(b, st), .5, -.4+.16*i_, .2)
            for nm in ('hook', 'hook8'):
                if nm in L:
                    for st, m, ln in S['hook']:
                        if st//16 == b % 4:
                            ld = V[S['lead']]; x = ld(m, round(ln*s16, 3)); vel = .9+.2*rng.random()
                            put(x, at(b, st % 16), .60*vel, -.05, .30)
                            if nm == 'hook8': put(kalimba(m+12), at(b, st % 16), .22, .35, .4)
        t0 += bars*4*spb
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
