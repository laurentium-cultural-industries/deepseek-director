from pathlib import Path
import json,runpy
import numpy as np
from scipy.io import wavfile
s=runpy.run_path('score.py')
test=s['groups']([(1.,11),(1.001,12),(1.003,13),(2.,14)])
assert s['accents'](test,[30,30,30,60,60])=={30:[11,12,13],60:[14]}
assert s['accents']({},[0,30])=={}
cue=json.loads(Path('../out/cues.json').read_text())
hits=cue['strikes']
assert len(set(row['frame'] for row in hits))==len(hits)>=40
end=hits[-1]
assert end['frame']==600 and end['voices']==list(range(29)) and len(end['notes'])==5
assert all(row['frame']*1600==row['sample'] for row in hits)
sr,y=wavfile.read('../out/score.wav')
assert sr==48000 and y.shape==(24*48000,2)
assert 0.6<np.abs(y.astype(float)).max()/32768<.9
assert (y[-1]==0).all() and not np.array_equal(y[:,0],y[:,1])
assert min(np.std(y[i*sr:(i+1)*sr]) for i in range(24))>20
print(cue['crossings'],cue['distinct'],len(hits),y.shape,end)
