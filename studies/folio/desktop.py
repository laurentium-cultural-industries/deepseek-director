"""Render from Windows Python with Pillow, Windows FFmpeg and WSL g++ with OpenMP."""
from film import folio
import subprocess
import sys
from pathlib import Path

if sys.platform != "win32":
    raise SystemExit("For Linux use python film/folio.py --aa 2")
out=folio.OUT.resolve()
path="/mnt/"+out.drive[0].lower()+out.as_posix()[2:]
cmd=["wsl.exe","--cd",path,"--exec"]
bounds=folio.art()
subprocess.run([*cmd,"g++","-x","c++","-","-std=c++17","-fopenmp","-march=native",
                "-O3","-ffast-math","-o","expose-win"],cwd=out,input=folio.SOURCE.encode(),check=True)
with subprocess.Popen([*cmd,"./expose-win","1920","2",*map(str,bounds)],stdout=subprocess.PIPE,cwd=out) as pipe:
    subprocess.run(["ffmpeg","-nostdin","-v","error","-n","-f","rawvideo","-s","1920x1080",
        "-r","30","-pix_fmt","rgb24","-i","pipe:0","-filter_threads","1","-vf",
        "scale=in_range=full:out_range=limited:out_color_matrix=bt709,format=yuv420p",
        "-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709","-c:v","libx264",
        "-threads","3","-preset","fast","-crf","15","-movflags","+faststart","picture.mp4"],
        cwd=out,stdin=pipe.stdout,check=True)
if pipe.returncode:
    raise SystemExit("Renderer failed")
