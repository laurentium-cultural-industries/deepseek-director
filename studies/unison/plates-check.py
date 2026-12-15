from pathlib import Path
import json,runpy
from PIL import Image
fn=runpy.run_path('plates.py')['select']
test={'strikes':[dict(frame=2,voices=[1]),dict(frame=2,voices=[2,3]),dict(frame=4,voices=[4])]}
assert fn(test,[3,3,3])==[dict(frame=2,voices=[1,2,3]),dict(frame=4,voices=[4])]
assert fn({'strikes':[]},[42])==[]
p=json.loads(Path('../out/selection.json').read_text())
assert len(p)==len(set(r['frame'] for r in p))==12
assert p[-2]==dict(frame=600,voices=list(range(29))) and p[-1]['frame']==719
im=Image.open('../out/Unison-Frames.jpg');assert im.size==(2048,1900);im.verify()
print('All 12 distinct frames, final signature and merged crossing identities present')
