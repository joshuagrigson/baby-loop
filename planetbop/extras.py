"""thumbnail + vertical Short:  python3 planetbop/extras.py FRAMES OUTDIR"""
import sys, os, subprocess, numpy as np, cv2, glob; sys.path.insert(0, os.path.dirname(__file__))
import video as v, groove
v.FONT = glob.glob(os.path.dirname(os.path.abspath(__file__))+'/../assets/fonts/*redoka*.ttf')[0]; F, O = sys.argv[1:3]; os.makedirs(O, exist_ok=True)
def P(c, x, y, u, m, p, z): return dict(c=c, m=m, p=p, x=x, y=y, u=u, blur=0, a=1, z=z, rot=0)
def thumb(b, d):
    return [P('saturn', .50, -.10, 1.62, 'sway', .02, 3), P('sun', -.52, -.12, 1.50, 'sway', .03, 4), P('earth', .0, -.20, 1.12, 'clap', .02, 5), P('neptune', .76, .27, .62, 'sway', .55, 1), P('mars', -.80, .30, .58, 'sway', .97, 1)], \
           [('title', 'Planet Bop', 0, .315, .255, 1.0)], ('earth', 0, 0, .35)
im = v.Stage(F, 1080).frame(thumb, 0, 1, 0); cv2.imwrite(O+'/planet-bop-thumbnail.jpg', cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA)[..., ::-1], [1, 93])
S = v.Stage(F, 1920, 1080)
def one(b, d): e = v.back(b/1.2); o = v.ss((b-(d-1))/1); return [v.I('sun', 0, .06-(1-e)*1.2+o*1.5, 1.55, 'sway' if b < 4 else 'spin' if b < 8 else 'clap', 0, b, amp=.8)], [('text', 'Sun', 0, -.52, .16, v.back((b-2)/1)*(1-o))] if b > 2 else [], ('sun', 0, .06, .3*e*(1-o))
def cnt(b, d):
    cs = ('mars', 'saturn', 'neptune'); k = min(3, int(b//4)+1); t = b-(k-1)*4; o = v.ss((b-(d-1))/1); ys = {1: [0], 2: [.20, -.34], 3: [.34, -.10, -.54]}; g = v.ss(t/1); out = []
    for i in range(k):
        y1 = ys[k][i]; y = y1 if i == k-1 else ys[k-1][i]+(y1-ys[k-1][i])*g; e = v.back(t/1) if i == k-1 else 1; u = {1: 1.25, 2: 1.08, 3: .95}[k]; out.append(v.I(cs[i], .08+(1-e)*1.2+o*1.3, y-.06, u, 'clap', 0, b, amp=.7))
    return out, [('num', str(k), -.30, .60, .34, v.back(t/.8)*(1-o))], None
def fin(b, d):
    g = [(-.24, .30), (.24, .30), (-.24, -.12), (.24, -.12), (-.24, -.54), (.24, -.54)]
    return [v.I(c, x+(1 if x > 0 else -1)*(1-v.back((b-i*.3)/1.5))*1.0, y, .80, 'clap' if b < 12 else 'spin', 0, b, amp=.7) for i, (c, (x, y)) in enumerate(zip(('sun', 'earth', 'neptune', 'jupiter', 'mars', 'saturn'), g))], [('title', 'Planet Bop', 0, .69, .165, v.back((b-1)/1.2))] if b > 1 else [], None
seq = [(one, 3), (cnt, 3), (fin, 4)]; full = v.FULL
x = groove.render([('bop', 3, full), ('bop', 3, full+['stab']), ('bop', 4, full+['hook8', 'stab'])]); n = int(24*48000); x = x[:, :n]; x[:, -12000:] *= np.linspace(1, 0, 12000); groove.save(x, O+'/short.wav')
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '60', '-i', '-', '-i', O+'/short.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', O+'/planet-bop-short.mp4'], stdin=subprocess.PIPE); T = 0
for fn, bars in seq:
    for k in range(bars*144): b = k/36; p.stdin.write(S.frame(fn, b, bars*4, T+k/60).tobytes())
    T += bars*2.4
p.stdin.close(); print('short', p.wait(), T)
