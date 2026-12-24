"""python3 planetbop/audio.py out.wav [show]   (show = planets | dinos | sushi)"""
import sys, os, importlib; sys.path.insert(0, os.path.dirname(__file__))
import groove, numpy as np
name = sys.argv[2] if len(sys.argv) > 2 else 'planets'; SHOW = importlib.import_module('video' if name == 'planets' else 'show_'+name).SHOW
x = groove.render([(s[2], s[1], s[3]) for s in SHOW]); n = round(sum(s[1]*240/groove.SONGS[s[2]]['bpm'] for s in SHOW)*groove.SR); y = x[:, :n]
f = int(6*groove.SR); y[:, -f:] *= np.linspace(1, 0, f)**1.5; groove.save(y, sys.argv[1]); print('seconds', y.shape[1]/groove.SR)
