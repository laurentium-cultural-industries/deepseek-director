"""Build the film and run its project checks. Execute in a fresh copy of this directory."""
import argparse,os,shutil,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent
out=root/'out'
def run(*args,cwd=root):
    subprocess.run([str(x) for x in args],check=True,cwd=cwd)
def py(*args,cwd=root):run(sys.executable,'-B',*args,cwd=cwd)
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('cut',choices=['wide','phone','both','score','cards'],default='both',nargs='?')
p.add_argument('--proof',action='store_true')
a=p.parse_args()
out.mkdir(exist_ok=True)
if a.cut=='score' or not (out/'score.wav').exists():
    py('audio/score.py')
    py('../score-check.py',cwd=root/'audio')
if a.cut=='score':sys.exit(0)
if not shutil.which('g++'):sys.exit('Install GCC with OpenMP or use a Linux environment.')
run('g++','-std=c++17','-O3','-ffast-math','-fopenmp','-march=native','film/kinetic.cpp','-o',out/'k')
if a.cut=='cards':
    py('master.py','cards')
    sys.exit(0)
for which,filename in [('wide','Unison.mp4'),('phone','Unison-Phone.mp4')]:
    if a.cut not in (which,'both'):continue
    if (out/filename).exists():sys.exit(f'{filename} exists. Move your earlier print before rebuilding.')
    py('master.py',which)
    if which=='wide':
        py('boards/plates.py')
        py('../plates-check.py',cwd=root/'boards')
    if a.proof:
        py(root.parents[1]/'proof.py',out/filename,'--preset','free','--max-hold-frames','4',
           '--allow-hold','637-719','--out',out/('proof-'+which))
if all((out/name).exists() for name in ['Unison.mp4','Unison-Phone.mp4']):py('film-check.py')
