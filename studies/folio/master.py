"""Mux the original score with the delivered picture and check the delivery master."""
import subprocess, json, hashlib
from pathlib import Path
out=Path(__file__).resolve().parent/"outputs"
movie=out/"Folio.mp4"
def run(*args):
    return subprocess.run(args,cwd=out,capture_output=True,check=True)
def check(ok,reason):
    if not ok:raise ValueError(reason)
def sha(path):
    return hashlib.sha256((out/path).read_bytes()).hexdigest()
def meter(src):
    data=run("ffmpeg","-nostdin","-hide_banner","-nostats","-i",src,
             "-vn","-af","loudnorm=I=-14:TP=-1.5:LRA=10:print_format=json","-f","null","-").stderr.decode(errors="replace")
    values=json.loads(data[data.rindex("{"):data.rindex("}")+1])
    return dict(lufs=float(values["input_i"]),peak=float(values["input_tp"]),lra=float(values["input_lra"]))
def info(src):
    return json.loads(run("ffprobe","-v","error","-show_streams","-show_format","-of","json",src).stdout)
audio=meter('score.wav')
gain=min(-14-audio["lufs"],-1.8-audio["peak"])
src=info("picture.mp4")["streams"][0]
check(src["nb_frames"]=="720" and src["width"]==1920 and src["height"]==1080 and src["avg_frame_rate"]=="30/1","Missing HD picture")
run("ffmpeg","-nostdin","-v","error","-n","-i","picture.mp4","-i","score.wav","-map","0:v:0","-map","1:a:0",
    "-metadata","title=Folio","-metadata","artist=Laurentium Cultural Industries","-c:v","copy","-c:a","aac","-b:a","256k",
    "-ar","48000","-af",f"volume={gain}dB","-movflags","+faststart",movie.name)
data=info(movie.name)
v,a=data["streams"]
check(a["channels"]==2 and a["sample_rate"]=="48000" and a["codec_name"]=="aac","Wrong sound format")
check(all(abs(float(s['duration'])-24)<.002 for s in [v,a,data["format"]]),"Unexpected duration")
levels=meter(movie.name)
check(-15<=levels["lufs"]<=-13 and levels["peak"]<=-1,"Unexpected audio levels")
receipt=dict(title="Folio",duration_seconds=24,fps=30,frames=int(v["nb_frames"]),dimensions=[v["width"],v["height"]],
             gain_db=round(gain,3),levels=levels,sha256={name:sha(name) for name in ["picture.mp4","score.wav",movie.name]})
(out/"master.json").write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt))
