"""python3 planetbop/audio.py out.wav [show]   (show = planets | dinos | sushi)"""
import sys, os, importlib; sys.path.insert(0, os.path.dirname(__file__))
import groove, parts, numpy as np
name = sys.argv[2] if len(sys.argv) > 2 else 'planets'; SHOW = importlib.import_module('video' if name == 'planets' else 'show_'+name).SHOW
plan = parts.split(SHOW); x = groove.render(plan); n = round(sum(s[1]*240/groove.SONGS[s[2]]['bpm'] for s in SHOW)*groove.SR); y = x[:, :n]
f = int(6*groove.SR); y[:, -f:] *= np.linspace(1, 0, f)**1.5; groove.save(y, sys.argv[1]); print('seconds', y.shape[1]/groove.SR)
t = 0; prev = ''
for (st, b, l) in plan:
    if st != prev: print(f'{int(t//60)}:{t%60:04.1f}  {st}' + (f"  {parts.PARTS[st]['feel']}, {parts.PARTS[st]['lead']}" if '/' in st else f"  {groove.SONGS[st]['lead']}")); prev = st
    t += b*240/groove.SONGS[st.split('/')[0]]['bpm']
