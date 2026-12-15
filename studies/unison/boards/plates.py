"""Print the frame choices from the actual master rather than re-rendering."""
from pathlib import Path
import json,sys,subprocess as sp
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'out'
def select(data,requests):
    pool={}
    for row in data['strikes']:
        pool.setdefault(row['frame'],[]).extend(row['voices'])
    result=[]
    for f in requests:
        if not pool:break
        n=min(pool,key=lambda k:(abs(f-k),k))
        result.append(dict(frame=n,voices=pool.pop(n)))
    return sorted(result,key=lambda x:x['frame'])
def frames(source,ids,w,h):
    filt='select='+ '+'.join('eq(n\\,%d)'%n for n in ids)+f',scale={w}:{h}:flags=lanczos'
    raw=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(source),
        '-filter_threads','1','-an','-vf',filt,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'])
    stride=w*h*3
    if len(raw)!=len(ids)*stride:raise RuntimeError('Missing selected frames')
    return [Image.frombytes('RGB',(w,h),raw[i*stride:(i+1)*stride]) for i in range(len(ids))]
def print_sheet():
    data=json.loads((OUT/'cues.json').read_text())
    picks=select(data,[15,60,120,225,285,315,360,465,525,585,600])
    picks.append(dict(frame=data['frames']-1,voices=[]))
    ids=[r['frame'] for r in picks]
    w,h=640,360
    grid=frames(OUT/'Unison.mp4',ids,w,h)
    W=2048;H=1900
    ink=(15,16,18); stock=(238,239,241); accent=(244,54,24)
    img=Image.new('RGB',(W,H),stock); d=ImageDraw.Draw(img)
    def typeface(size,b=False):
        return ImageFont.truetype(str(ROOT/'fonts'/('Geist-Bold.ttf' if b else 'Geist-Medium.ttf')),size)
    d.text((48,120),'Unison',fill=ink,font=typeface(100,True),anchor='ls')
    d.ellipse((409,92,439,122),fill=accent)
    d.text((W-54,84),'Laurentium Cultural Industries',fill=ink,font=typeface(36,True),anchor='rs')
    d.text((W-54,125),'29 pendulums     /     24 seconds     /     30 fps',fill=ink,font=typeface(27),anchor='rs')
    for i,(im,n) in enumerate(zip(grid,ids)):
        x=48+(i%3)*656; y=182+(i//3)*422
        img.paste(im,(x,y))
        d.text((x,y+393),f'{n/30:.2f} s',fill=ink,font=typeface(24,True),anchor='ls')
        label='29 pendulums aligned' if n==600 else f'F{n:03d}'
        d.text((x+w,y+393),label,fill=accent if n==600 else ink,font=typeface(23),anchor='rs')
    img.save(OUT/'Unison-Frames.jpg',quality=94,subsampling=0)
    (OUT/'selection.json').write_text(json.dumps(picks,indent=2))
    print(ids)
if __name__=='__main__':print_sheet()
