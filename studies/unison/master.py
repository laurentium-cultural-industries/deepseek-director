"""Stream a fresh UNISON print through FFmpeg. The renderer emits RGB frames 0–599.
The final red bob on the optical axis becomes the dot in the wordmark."""
from pathlib import Path
import os, subprocess as sp, sys, json, math
from PIL import Image,ImageFont,ImageDraw,ImageChops
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'out'
def typography(w,h,revision=False):
    portrait=h>w
    size=round(w*(.265 if portrait else .208))
    title=ImageFont.truetype(str(ROOT/'fonts/Geist-Bold.ttf'),size)
    sub=ImageFont.truetype(str(ROOT/'fonts/Geist-Medium.ttf'),round(w*(.043 if portrait else (.034 if revision else .025))))
    spacing=round(-.045*size)
    word="unison"
    adv=[round(title.getlength(ch))+spacing for ch in word]
    left=round((w-sum(adv)+spacing)/2); baseline=round(h*.5+.17*size)
    alpha=Image.new('L',(w,h)); d=ImageDraw.Draw(alpha)
    for i,ch in enumerate(word):
        if ch=='i':
            glyph=Image.new('L',(size,size))
            ImageDraw.Draw(glyph).text((0,round(.86*size)),'i',font=title,anchor='ls',fill=255)
            x0,y0,x1,y1=glyph.getbbox()
            gap=next(y for y in range(y0+1,y1) if not glyph.crop((0,y,size,y+1)).getbbox())
            box=glyph.crop((0,0,size,gap)).getbbox()
            dx,dy=left+(box[0]+box[2])/2,baseline-round(.86*size)+(box[1]+box[3])/2
            dr=(box[2]-box[0])/2
            glyph.paste(0,(0,0,size,gap))
            alpha.paste(glyph,(left,baseline-round(.86*size)),glyph)
        else:d.text((left,baseline),ch,font=title,anchor='ls',fill=255)
        left+=adv[i]
    credit=Image.new('L',(w,h))
    ImageDraw.Draw(credit).text((w//2,baseline+(.31 if revision else .25)*size),'Laurentium Cultural Industries',font=sub,fill=255,anchor='mm')
    return alpha,credit,dx,dy,dr

def smooth(u):
    u=max(0,min(1,u))
    return u*u*u*(10-15*u+6*u*u)
def title_sequence(w,h,revision=False):
    alpha,credit,dx,dy,dr=typography(w,h,revision)
    p=sp.check_output([str(OUT/'k'),str(w),str(h),'600','601'],env=dict(os.environ,OMP_NUM_THREADS='1'))
    hero=Image.frombytes('RGB',(w,h),p)
    radius=w*.481/(2.2 if h>w else 2.65)
    square=round(radius)
    ball=hero.crop((w//2-square,h//2-square,w//2+square,h//2+square))
    bg=Image.new('RGB',(w,h),(244,245,246))
    base=hero.copy()
    # Use the same optical falloff as the last physical shot.
    grad=Image.new('RGB',(192,192))
    for j in range(192):
        for i in range(192):
            x,y=i/192-.42,j/192-.385
            g=int(246-23*(x*x+y*y)+6*y)
            grad.putpixel((i,j),(g-1,g,g+1))
    back=grad.resize((w,h),Image.Resampling.BICUBIC)
    for f in range(45):
        if f==0:
            yield hero
            continue
        u=smooth(f/(21 if revision else 24))
        r=radius+(dr-radius)*u
        x=w/2+(dx-w/2)*u
        y=h/2+(dy-h/2)*u-.106*min(w,h)*math.sin(math.pi*u)
        bg=Image.blend(back,Image.new('RGB',(w,h),(246,247,248)),u)
        if f<10:
            boundary=round((h/2-radius)*(1-smooth(f/9)))
            if boundary:bg.paste(base.crop((0,0,w,boundary)),(0,0))
        if f>(7 if revision else 12):
            box=alpha.getbbox()
            amt=smooth((f-7)/14) if revision else smooth((f-12)/15)
            top=round(box[3]-(box[3]-box[1])*amt)
            if top<box[3]:
                window=(box[0],top,box[2],box[3])
                bg.paste((10,12,14),window,alpha.crop(window))
        if f>22:
            a=smooth((f-22)/17)
            bg.paste((14,16,18),(0,0,w,h),credit.point(lambda k:round(k*a)))
        s=round(2*r); mask=Image.new('L',(s*3,s*3))
        ImageDraw.Draw(mask).ellipse((0,0,3*s-1,3*s-1),fill=255)
        pix=Image.blend(ball.resize((s,s),Image.Resampling.LANCZOS),Image.new('RGB',(s,s),(247,53,21)),smooth(f/18))
        bg.paste(pix,(round(x-r),round(y-r)),mask.resize((s,s),Image.Resampling.LANCZOS))
        yield bg

def build(w,h,samples,revision=False):
    tag='closing' if revision else ('Unison-Phone' if h>w else 'Unison')
    filename=OUT/(tag+'.mp4')
    if filename.exists():raise SystemExit('Choose a new output folder or move the current print.')
    cmd=['ffmpeg','-nostdin','-n','-hide_banner','-v','error','-f','rawvideo','-pix_fmt','rgb24',
         '-s',f'{w}x{h}','-r','30','-i','pipe:0','-i',str(OUT/'score.wav'),
         '-filter_threads','2','-vf','tpad=stop_mode=clone:stop=75,scale=out_color_matrix=bt709,format=yuv420p',
         '-c:v','libx264','-preset','veryfast','-threads:v','3','-crf','16','-colorspace','bt709',
         '-color_primaries','bt709','-color_trc','bt709','-af','volume='+os.getenv('GAIN','0.45')+'dB',
         '-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart','-metadata','title=Unison',
         '-metadata','artist=Laurentium Cultural Industries',str(filename)]
    with sp.Popen(cmd,stdin=sp.PIPE) as encoder:
        sp.run([str(OUT/'k'),str(w),str(h),'540' if revision else '0','600','1',str(samples)],check=True,
               env=dict(os.environ,OMP_NUM_THREADS=os.environ.get('OMP_NUM_THREADS','4')),stdout=encoder.stdin)
        for img in title_sequence(w,h,revision): encoder.stdin.write(img.tobytes())
        encoder.stdin.close()
        if encoder.wait():raise SystemExit("Encoding failed")
if __name__=='__main__':
    if 'cards' in sys.argv:
        for w,h in [(960,540),(540,960)]:
            for f,img in enumerate(title_sequence(w,h)):
                if f in [0,10,18,25,41]:img.save(OUT/f'{w}-{f}.png')
    else:build(*((1080,1920) if 'phone' in sys.argv else (1920,1080)),int(os.getenv('SAMPLES','1')))
