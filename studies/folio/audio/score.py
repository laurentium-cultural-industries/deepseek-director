"""FOLIO • Crease, for struck strings, bowed glass, paper and bass.
Twelve 4/4 bars, 120 bpm.  All oscillators, excitation and room responses
are made here, offline.  Run with python -B score.py to print the master.
"""
from pathlib import Path
import wave

import numpy as np
from numpy import sin, cos, exp, pi
from scipy import signal
from scipy.ndimage import uniform_filter1d

SR = 48_000
N = 24 * SR
tau = 2*pi
rng = np.random.default_rng(8516)
mix = np.zeros((2, N))
room = np.zeros_like(mix)
tape = np.zeros_like(mix)


def time(d):
    return np.arange(round(SR*d)) / SR


def hz(note):
    return 440 * 2**((note-69)/12)


def band(x, lo, hi):
    return signal.sosfilt(signal.butter(2, (lo, hi), fs=SR, btype="bandpass", output="sos"), x)


def dust(t, lo, hi):
    x = band(rng.normal(size=t.size), lo, hi)
    return x / (x.std()+1e-9)


def ramp(x):
    return .5-.5*cos(pi*np.clip(x, 0, 1))


def place(start, x, pan=0., send=.3, echo=0.):
    a = round(start*SR)
    n = min(len(x), N-a)
    if n <= 0:
        return
    # Centre is unity. Room and delay get independent sends.
    sl = slice(a, a+n)
    angle = (1+pan)*pi/4
    y = np.array((x*cos(angle), x*sin(angle)))[:, :n]*1.414
    mix[:, sl] += y
    room[:, sl] += y*send
    if echo:
        tape[:, sl] += y*echo


def key(start, note, v=1., pan=0., hold=1., echo=.16, glass=.35):
    """A struck pair of slightly stiff strings. The higher modes decay first.
    Let the glass mallet excite two non-integral modes on harder notes.
    """
    f = hz(note)
    d = hold + .46
    t = time(d)
    x = np.zeros_like(t)
    tilt = np.clip((75-note)/24, 0., 1.)
    u = tau*f*(t + .000042*(1-exp(-t/.023)))
    for k, level in enumerate((1., .51, .28, .17, .085, .07, .039, .028, .015), start=1):
        phase = k*np.sqrt(1+.000092*k*k)*u + rng.uniform(-.25,.25)
        beat = 1 if k > 4 else (.67+.33*cos(t*tau*k*(.44+.16*tilt)))
        tone = level*(.91+.13*tilt)**(k-1)*(.52+.48*v)**(k*.4)
        x += tone*beat*sin(phase)*exp(-t*(1+.3*k+.085*k*k)/(1+tilt))
    x += glass*(.41*sin(u*2.758)*exp(-t*11)+.23*sin(u*5.402)*exp(-t*19))
    x += .106*dust(t, 450, 4200)*exp(-t*95)
    x *= ramp(t/.0035)*exp(-np.maximum(0.,t-hold)*15)*ramp((d-t)/.04)
    place(start,.108*v*x,pan,.42,echo)


def bow(start, note, length, v, pan, crest=.7):
    """Short overlapping bow strokes with drifting intonation and a moving contact point."""
    t = time(length)
    u = t/length
    amp = ramp((u+.018)/crest)**.48 * ramp((1-u)/(1-crest))**.7
    f = hz(note)
    drift = np.interp(t,np.arange(0,length+.08,.08),rng.normal(0,.0012,len(np.arange(0,length+.08,.08))))
    vibr = .002*sin(tau*rng.uniform(4.4,5.4)*t + rng.uniform(0,tau))*amp
    ph = tau*rng.random()+tau*f/SR*np.cumsum(1+drift+vibr+.0019*np.sign(pan))
    x = sin(ph)
    for h in range(2,9):
        x += (.25+.75*amp)*h**(-1.28)*sin(h*ph+1.3*h)
    x += dust(t, 640, 3800)*.052
    place(start, .039*x*v*amp*ramp(t/.08), pan, .66)


def bass(start, note, v, length, slide=0):
    """Short rounded pressure attack, then a darker, smoothly gliding core."""
    t = time(length+.32)
    f = hz(note)
    phase = tau*f*(t+.0028*(1-exp(-t/.021))) + .2
    phase += tau*f*(2**(slide/12)-1)*.048*(1-exp(-t/.048))
    edge = exp(-t*6)
    harmonics = (.23+.24*edge)*sin(2*phase)+(.12+.19*edge)*sin(3*phase+.15)
    core = np.tanh(1.24*(sin(phase)+harmonics+.09*edge*sin(4*phase)))
    env = ramp(t/.022)*(.62+.38*exp(-t*2.8))*ramp((length+.32-t)/.36)
    place(start,.247*v*env*core,0,.075)


def press(start,v=1):
    """Weight of the platen, wood and a low drumhead."""
    t = time(.65)
    x = .82*sin(tau*(56*t+2.15*(1-exp(-t/.024))))*exp(-t*10.7)
    x += (.28*sin(tau*128*t)+.18*sin(tau*191*t)+.36*dust(t, 100, 520))*exp(-t*33)
    x += .09*dust(t, 900, 6800)*exp(-t*166)
    place(start,.32*v*x*ramp(t/.002)*ramp((.65-t)/.04),0,.24)


def tick(start,v,pan,pitch=1):
    t = time(.118)
    f = rng.uniform(530,780)*pitch
    x = dust(t, 1700, 9600)*exp(-t*350)*.59 + dust(t,270,1250)*exp(-t*96)*.46
    x += sum(sin(t*tau*f*k)*exp(-t*(61+20*k))/k for k in (1,1.69,2.84))
    place(start,.077*v*x*ramp(t/.00023),pan,.29,.061)


def paper(start,d,v,left,right,peak=.73):
    """A brush over fibres punctuated by clustered tiny folds and a moving air resonance."""
    t = time(d)
    u = t/d
    amp = ramp(u/peak)**1.6*ramp((1-u)/(1-peak))
    grain = np.abs(dust(t,17,57))
    cracks = np.zeros_like(t)
    for i in range(round(165*d)):
        j = rng.integers(0,t.size)
        size = min(rng.integers(70,530),t.size-j)
        cracks[j:j+size] += rng.uniform(.25,3)*np.hanning(size)
    rasp = dust(t, 1200, 8100)*(.28+.38*grain+1.03*cracks)
    body = (.87+.84*grain)*dust(t,230,1520)+2.33*dust(t, 75, 315)
    x = (rasp+body)*amp
    place(start,.0103*v*x,left+(right-left)*ramp(u),.42)


# Dmaj9   Amaj9/C#   Bm11   E6/9   F#m9   E/G#   Dmaj9   C#m7
# Bm9     E7sus4     Aadd9.  Chord voicings cross at the inner voices.
harmony = [
    (38, [50,57,61,64,66]), (37, [49,56,59,64,69]),
    (35, [47,54,57,62,64]), (40, [52,56,61,66,71]),
    (30, [49,57,61,64,68]), (32, [47,52,59,64,68]),
    (38, [50,57,61,64,66]), (37, [49,56,59,64,68]),
    (35, [47,54,57,61,62]), (28, [47,52,57,62,66]),
    (33, [45,52,59,61,64,69]),
]
for bar,(root, chord) in enumerate(harmony):
    down = bar*2
    weight = [.82,.63,.79,.73,.86,.78,1,.85,.83,.84,1][bar]
    bass(down,root,weight,[1.52,1.38,.91,1.,1.55,1.3,1.62,1.15,.84,.61,2.46][bar], -2 if bar in (4,6) else 0)
    press(down,[.95,.46,.87,.62,.94,.65,1.17,.67,.82,.63,1.04][bar])
    for i,n in enumerate(chord):
        key(down+.011*i,n,(.64-.053*i)*weight,(i-2)*.198, 2.87 if bar==10 else 1.37, .037, .046)
        swell = [.34,.49,.56,.73,.56,.91,1.28,1.04,.74,.85,.55][bar]
        length = 3.54 if bar==10 else 1.91 if bar==9 else 2.34
        for side in (-1,1):
            bow(max(.0,down-.131+.026*i),n,length,swell*(1-.054*i),side*(.3+.116*i), .33 if bar in (6,10) else .62)
for at,n,v,l in [(5.24,42,.62,.35),(7.25,35,.58,.32),(11.5,35,.62,.19),(15.5,32,.52,.18),
                  (17,42,.59,.31),(17.5,35,.51,.22),(18.75,40,.63,.39)]:
    bass(at,n,v,l)

# The upper voice: an open fifth, step up, fifth down.  Its second statement
# picks up a beat early and the third opens into octaves on the wide turn.
lead = [
    (.004,69,1.14,1.09),(.755,76,.86,.55),(1.25,78,.91,.52),(1.506,73,.97,.79),
    (2.26,71,.69,.57),(2.748,68,.81,.82),(3.505,64,.48,.51),
    (4,69,1.01,.85),(4.75,76,.78,.45),(5.253,78,.92,.49),(5.501,74,.91,.62),
    (6,73,.87,.72),(6.75,71,.69,.47),(7.25,68,.66,.53),(7.75,71,.52,.46),
    (8,73,.86,.91),(8.746,68,.62,.84),(9.5,69,.89,.71),(10,71,.84,.85),
    (10.75,76,.77,.65),(11.505,71,.61,.42),
    (12,69,1.14,1.22),(12.751,76,.97,.65),(13.25,78,1.04,.71),(13.5,73,1.01,.83),
    (14.255,71,.82,.48),(14.752,68,.86,.58),(15.25,64,.62,.47),(15.75,66,.57,.36),
    (16,69,.93,.81),(16.75,73,.8,.52),(17.25,74,.86,.52),(17.505,78,.76,.53),
    (18,76,.92,.72),(18.75,71,.87,.55),(19.248,68,.68,.43),
    (20,69,1.09,2.58),(20.753,76,.57,.91),(21.255,73,.45,1.09),(21.5,69,.49,1.26)]
for at,n,v,l in lead:
    key(at,n,v,.13*sin(at*2.4),l,.214,.54)
    if 12 <= at < 15 or at==20:
        key(at+.019,n-12,v*.54,-.28,l,.1,.17)

# Fan of plucked strings. The traveling wave passes between the two channels.
for bar,fig in enumerate(([54,61,64,69,66,64,62,57],[56,59,64,68,71,73,68,64],
                          [54,61,64,68,69,64,61,57],[56,59,64,68,71,76,71,64],
                          [57,61,66,69,73,69,66,61],[56,59,64,68,71,68,64,59]),2):
    for i,n in enumerate(fig):
        if bar==2 and i in (0,2,3): continue
        at = bar*2+i*.25+(.009 if i%2 else 0.)
        p = sin(2.33*(at-4))
        key(at,n,(.38 if i%2 else .31)*(.91+.22*p),.66*p,.278,.24,.77)

# Densifying leaves. Play the last turn into a sixteenth-rest of air.
for beat,count in enumerate([2,2,2,3,3,4,5,5]):
    for i in range(count):
        at = 16+.5*(beat+i/count)
        if at>=19.81: continue
        ix = sum((2,2,2,3,3,4,5,5)[:beat])+i
        n = ([54,61,66,69,74,78,74,69,66] if beat<4 else [52,59,66,69,71,76,74,71,68,64,59,56,52,47,44,40,35])[ix if beat<4 else ix-9]
        p = .73*cos(ix*.51)
        key(at,n,.34+.095*i/count,p,.22,.076,.71)
        tick(at,.35+.16*i/count,p,1.4-.54*beat/8)

for at,v in [(1.5,.39),(3.5,.23),(5.25,.52),(6.75,.34),(7.5,.39),(9.5,.48),(10.75,.42),
             (11.5,.45),(12.75,.46),(13.5,.62),(15.5,.48),(17,.5),(17.5,.4),(18.75,.37),(19.25,.3)]:
    press(at,v)
for at,v in [(0,1.04),(.5,.48),(1,.66),(1.5,.72),(2,.66),(2.5,.42),(3,.72),(3.498,.41),
             (4,.87),(4.5,.66),(5,.44),(5.5,.77),(6,.52),(6.5,.68),(7,.74),(7.5,.63),
             (8,.93),(8.5,.32),(9,.58),(9.5,.39),(10,.65),(10.5,.38),(11,.53),(11.5,.73),
             (12,1),(12.5,.34),(13,.6),(13.5,.58),(14,.8),(14.5,.33),(15,.65),(15.5,.65),
             (20,1.12),(21.5,.42)]:
    p = .39*cos(at*3.87)
    tick(at,v,p)
    if v>.6:
        tick(at+.027,.42*v,-p,1.49)
for a,b,num in [(3.51,3.98,7),(4.51,5.02,9),(5.7,6.01,6),(6.96,7.57,12),(15.44,15.98,8)]:
    for u in np.linspace(.03,.98,num):
        tick(a+(b-a)*u**.76,.13+.26*u,1.5*u-.75,.66+.74*u)
for event in [
    (0,.34,.93,-.72,.4,.14),(.37,.68,.68,.2,-.54,.82),(1.29,.35,.82,-.56,.56,.57),
    (1.8,.38,.58,.49,-.6,.48),(2.72,.41,.52,-.6,.24,.65),(3.23,.84,1.29,-.81,.75,.84),
    (4.03,.62,.75,.42,-.63,.68),(4.57,.55,.82,-.54,.52,.68),(5.19,.45,.66,.56,-.62,.72),
    (5.48,.73,.92,-.7,.63,.66),(6.3,.53,.58,.5,-.45,.32),(6.84,1.31,1.12,-.74,.7,.85),
    (8,.97,.72,.78,-.76,.43),(8.79,.85,.64,-.77,.68,.73),(9.66,.96,.81,.63,-.7,.37),
    (10.35,1.8,1.32,-.8,.76,.87),(12,.75,.89,.37,-.74,.14),(12.49,1.21,.71,-.75,.63,.76),
    (13.57,1.09,.87,.65,-.65,.54),(14.33,1.,.65,-.56,.75,.68),(15.11,1.03,1.09,.72,-.74,.78),
    (16,.65,.71,-.8,.56,.7),(16.57,.51,.71,.63,-.72,.76),(17.1,.52,.73,-.8,.7,.76),
    (17.51,.65,.81,.63,-.72,.62),(18,.83,.86,-.78,.75,.71),(18.55,1.31,1.39,.68,-.55,.84),
    (20,.56,.98,-.47,.5,.095),(21.18,.39,.5,.45,-.48,.72)]:
    paper(*event)

# Air pushed by the moving mass, and a reverse resonance leading into each reveal.
for end,d,v in [(4,1.32,.62),(8,1.74,.74),(12,2.39,1.),(16,1.45,.58),(19.88,1.78,.91)]:
    t = time(d)
    x = dust(t,39,137)*.036 + dust(t,185,470)*.011
    y = np.zeros_like(t)
    for n in harmony[round(end/2)][1][1:]:
        y += sin(tau*t*hz(n))*.014
    place(end-d,(x+y)*v*(t/d)**2.7*ramp((d-t)/.062),.44*sin(5*t),.49)

# Dotted eighth tape returns with a filtered crossfeed.
for i,gain in enumerate((.91,.42,.21),1):
    offset = round(i*.375*SR)
    repeat = band(tape[::-1 if i%2 else 1,:-offset],290,4200)*gain
    mix[:,offset:] += repeat
    room[:,offset:] += repeat*.41

# Synthetic concert hall with sparse early reflections and a frequency-dependent decay.
for ch in range(2):
    t = time(3.2)
    ir = (dust(t,120,1150)*exp(-t*2.5)+dust(t,1150,4200)*.55*exp(-t*3.8)
          +dust(t,4200,10500)*.31*exp(-t*5.9))*ramp((t-.016)/.058)
    ir *= .65/np.linalg.norm(ir)
    for j in (.016,.024,.036,.048,.063,.081,.1):
        ir[round((j+rng.uniform(0,.004))*SR)] += rng.choice([-1,1])*.29*exp(-10*j)
    feed = .68*room[ch]+.32*room[1-ch]
    mix[ch] += signal.fftconvolve(band(feed,140,10700),ir)[:N]

# Linked gain, conservative soft saturation and a half-cosine tail.
x = band(mix,26,19300)
rms = np.sqrt(np.maximum(0,uniform_filter1d(np.mean(x*x,axis=0),round(SR*.13))))
x *= (1+(rms/.205)**3)**(-.116)
x = np.tanh(x*1.64)
x *= ramp((N-1-np.arange(N))/(.88*SR))
x *= (10**(-2/20))/np.max(np.abs(x))

# Dithered 24-bit little-endian PCM.
target = Path(__file__).resolve().parent.parent/'outputs'/'score.wav'
target.parent.mkdir(exist_ok=True)
pcm = (np.rint(x.T.reshape(-1)*(2**23-1)+rng.triangular(-1.,0.,1.,2*N))).astype('<i4')
pcm[-480:] = 0
with wave.open(str(target),'wb') as file:
    file.setparams((2,3,SR,N,'NONE','not compressed'))
    file.writeframes(pcm.view('u1').reshape(-1,4)[:,:3].tobytes())
print('Rendered',target,'peak',20*np.log10(np.max(np.abs(x))), 'rms',20*np.log10(np.mean(x*x)**.5))
