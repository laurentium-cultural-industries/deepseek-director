"""Unison / 20 seconds of swing, 4 seconds of resonance. No samples."""
import json, math
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile
SR=48000
FPS=30
N=SR*24
OUT=Path(__file__).resolve().parents[1]/'out'
def groups(pairs):
    result={}
    for time,item in pairs:
        result.setdefault(round(time*FPS),[]).append(item)
    return dict(sorted(result.items()))
def swings():
    # Equilibrium crossings, two per pendulum period.
    return groups((k/(1+i/20),i) for i in range(29) for k in range(21+i))
def accents(events,beats):
    # Each beat requests at most one strike. Retain the full set of coincident voices.
    pool=set(events)
    out={}
    for target in beats:
        if not pool: break
        f=min(pool,key=lambda k:(abs(k-target),k))
        if abs(f-target)>2: continue
        out[f]=events[f]
        pool.remove(f)
    return dict(sorted(out.items()))
CHORDS=[[38,57,61,64,69],[35,54,57,62,66],[31,50,57,59,66],[33,52,57,59,64],
        [35,54,62,64,69],[31,50,57,59,66],[38,54,57,61,64],[33,52,59,62,64],
        [31,50,57,59,62],[33,52,56,59,64],[38,50,57,61,64,69,78]]
def compose():
    rng=np.random.default_rng(29)
    mix=np.zeros((N,2)); send=np.zeros_like(mix)
    def add(time,x,vol,pan=0,wet=.3):
        p=round(time*SR)
        end=min(N,p+len(x))
        if end<=p:return
        s=(vol*x[:end-p])[:,None]*np.sqrt([1-pan,1+pan])
        mix[p:end]+=s
        send[p:end]+=wet*s
    def tt(length): return np.arange(round(SR*length))/SR
    def hz(n):return 440*2**((n-69)/12)
    def bell(t,n,v=.13,pan=0,sustain=1):
        a=tt(3*sustain); p=2*np.pi*hz(n)*a
        tone=sum(g*np.sin(p*r+0.18*np.sin(2.01*p)*np.exp(-a*15))*np.exp(-a*d/sustain)
                 for r,g,d in [(1,.91,2.0),(2.003,.39,3.3),(3.012,.09,4.7),(4.17,.16,8),(6.73,.07,12)])
        tone+=rng.normal(size=len(a))*.085*np.exp(-a*78)
        add(t,tone*(1-np.exp(-a*610)),v,pan,.57)
    def felt(t,n,pan,final):
        a=tt(4 if final else 2.7); p=2*np.pi*hz(n)*a
        x=np.sin(p+.41*np.sin(2.001*p)*np.exp(-a*2.6))+.35*np.sin(1.002*p)+.27*np.sin(1.997*p)
        env=(1-np.exp(-a*18))*np.exp(-a*(.78 if final else 1.65))
        add(t,x*env,.054,pan,.55)
    def air(t,dur,hz,g,pan=0):
        a=tt(dur)
        s=signal.sosfilt(signal.butter(2,[hz,hz*2.3],'bandpass',fs=SR,output='sos'),rng.normal(size=len(a)))
        add(t,s*np.sin(np.pi*a/dur)**2,g,pan,.26)
    def kick(t,v):
        a=tt(.48)
        add(t,np.sin(2*np.pi*(49*a+2.35*(1-np.exp(-26*a))))*(1-np.exp(-a*2400))*np.exp(-a*10),v,0,.05)
    for k,ch in enumerate(CHORDS):
        time=2*k
        for j,n in enumerate(ch[1:]): felt(time,n,(-1)**j*(.18+j*.092),k==10)
        a=tt(3.95 if k==10 else 2.05); p=a*2*np.pi*hz(ch[0])
        env=(1-np.exp(-a*20))*np.exp(-a*(.82 if k==10 else .56))*np.minimum(1,(len(a)/SR-a)*8)
        add(time,(np.sin(p)+.17*np.sin(2*p)+.11*np.sin(3*p))*env,.17 if k>1 else .12,0,.1)
        if k:air(time-.63,.78,820,.027+.004*(k%4),.22*(-1)**k)
        if 2<=k<10:
            for d,v in [(0,.31),(.75,.16),(1,.26),(1.75,.1)]:
                if k in (5,7) and d>.5: continue
                kick(time+d,v)
            for h in range(8):
                if h%2==1 or k>=8:air(time+h*.25,.053,5100,.026 if h%2 else .013,.33*(-1)**(h//2))
        else:kick(time,.25)
    # Five-note phrase. Overtones move across the stereo field with the swing.
    events=swings()
    targets=[0,15,30,53,60,83,90,105]+list(range(120,480,15))+[round(480+k*7.5) for k in range(16)]+[600]
    hits=accents(events,targets)
    motif=[2,4,3,1,4,3,1,2]
    rendered={}
    for j,(f,voices) in enumerate(hits.items()):
        ch=CHORDS[f//60]
        pitches=[ch[motif[j%8]]+(12 if j%8 in (1,4,6) else 0)]
        if f==600:pitches=[62,69,76,78,85]
        for p,n in enumerate(pitches):
            pan=(voices[(p*7)%len(voices)]-14)/20
            bell(f/FPS,n,(.156 if j<8 else .112) if f!=600 else .081,pan,1.3 if f==600 else .84)
        rendered[f]=pitches
    for k in (3.98,7.96,11.96,15.96,19.96):
        for j,n in enumerate([76,78,81,85,88]):
            bell(k-.36+.075*j,n,.034+.006*j, -.7+.35*j,.63)
    air(18.12,1.94,330,.105);air(19.15,1.07,2350,.069)
    # Two seeded, decorrelated impulse responses and short cross-delays.
    for ch in (0,1):
        a=tt(2.4)
        ir=signal.lfilter([.45],[1,-.55],rng.normal(size=len(a)))*np.exp(-a*3.25)
        ir[:1240]=0
        ir *= .84/np.linalg.norm(ir)
        mix[:,ch]+=signal.fftconvolve(send[:,ch],ir)[:N]
        for delay,gain in [(.375,.25),(.75,.12)]:
            q=round(SR*delay)
            mix[q:,ch]+=gain*send[:-q,1-ch]
    mix=signal.sosfilt(signal.butter(2,29,'highpass',fs=SR,output='sos'),mix,axis=0)
    mix=np.tanh(mix*1.42)
    mix[:240]*=np.linspace(0,1,240)[:,None]
    mix[-SR:]*=np.cos(np.linspace(0,np.pi/2,SR))[:,None]**2
    mix*=.79/np.abs(mix).max()
    OUT.mkdir(exist_ok=True)
    wavfile.write(OUT/'score.wav',SR,np.round(mix*32767).astype('<i2'))
    cues=dict(fps=FPS,rate=SR,frames=FPS*24,crossings=sum(map(len,events.values())),distinct=len(events),
              strikes=[dict(frame=f,sample=f*1600,voices=v,notes=rendered[f]) for f,v in hits.items()])
    (OUT/'cues.json').write_text(json.dumps(cues,indent=2))
    print(len(hits),'accents',cues['strikes'][-1])
if __name__=='__main__':compose()
