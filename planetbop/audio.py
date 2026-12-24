import sys, os; sys.path.insert(0, os.path.dirname(__file__))
import groove, video, numpy as np
from scipy.signal import find_peaks
x = groove.render([(s[2], s[1], s[3]) for s in video.SHOW]); n = int(sum(s[1] for s in video.SHOW)*2.4*groove.SR); y = x[:, :n]
f = int(6*groove.SR); y[:, -f:] *= np.linspace(1, 0, f)**1.5; groove.save(y, sys.argv[1]); print(y.shape[1]/groove.SR)
