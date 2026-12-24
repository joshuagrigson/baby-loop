"""24 s Short soundtracks, one song part per scene: python3 planetbop/short_audio.py pb|ds|sr out.wav"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(__file__)); import groove as G
full = ['kick', 'clap', 'hat', 'shk', 'bass', 'keys', 'hook', 'fill']; sw = ['switch']
P = dict(pb=('bop', [[], ['stab'], ['hook8', 'stab']]), ds=('stomp', [['fx:knock@0.0,0.2', 'fx:crack@1.0', 'fx:pop@1.0.12', 'fx:roar@2.1.7', 'tom'], ['tom', 'fx:pop@0.0,1.0,2.0'], ['tom', 'stab', 'hook8', 'fx:roar@2.1.7']]), yb=('grill', [['fx:knock@0.0,0.2', 'fx:pop@1.0', 'fx:twinkle@1.2'], ['fx:pop@0.0,1.0,2.0'], ['stab', 'hook8']]), sr=('belt', [['fx:plop@1.0', 'fx:twinkle@1.1'], ['fx:plop@0.0,1.0,2.0'], ['stab', 'hook8', 'fx:whoosh@2.0.6']]))
s, l = P[sys.argv[1]]; x = G.render([(s, 3, full+l[0]), (s+'/2', 3, full+l[1]+sw), (s+'/3', 4, full+l[2]+sw)]); n = int(10*240/G.SONGS[s]['bpm']*48000); x = x[:, :n]; x[:, -12000:] *= np.linspace(1, 0, 12000); G.save(x, sys.argv[2])
