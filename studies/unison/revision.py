"""Rebuild the alternate title from the wide project and preserve its original audio."""
from pathlib import Path
import json, os, subprocess as sp, tempfile
import master


def combine(original, closing, destination):
    def ff(*args):
        sp.run(['ffmpeg','-hide_banner','-v','error','-nostdin','-n',*args],check=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        d=Path(folder)
        ff('-i',original,'-map','0:v:0','-c:v','copy','-frames:v','540',d/'opening.mp4')
        ff('-i',closing,'-map','0:v:0','-c:v','copy',d/'tail.mp4')
        parts=d/'parts.txt'
        parts.write_text('file opening.mp4\nduration 18.000000\nfile tail.mp4\n',encoding='ascii')
        result=d/'revised.mp4'
        ff('-f','concat','-safe','1','-i',parts,'-i',original,'-map','0:v:0','-map','1:a:0',
           '-c','copy','-movflags','+faststart','-metadata','title=Unison • second cut',
           '-metadata','artist=Laurentium Cultural Industries',result)
        probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries',
               'stream=codec_type,duration,nb_frames,start_time','-of','json',result]))
        video,audio=probe['streams']
        if video.get('nb_frames')!='720' or audio['codec_type']!='audio' or any(
             abs(float(t['duration'])-24)>.001 or abs(float(t['start_time']))>.001 for t in (video,audio)):
            raise ValueError('Expected the 720-frame Unison timeline with 24 seconds of audio.')
        with destination.open('xb') as target:
            target.write(result.read_bytes())


if __name__=='__main__':
    out=master.OUT
    original=out/'Unison.mp4'
    destination=out/'Unison-Revision.mp4'
    if destination.exists() or not all(p.is_file() for p in (original,out/'score.wav',out/'k')):
        raise SystemExit('Build the wide project first and use a fresh output path.')
    master.build(1920,1080,int(os.getenv('SAMPLES','1')),revision=True)
    combine(original,out/'closing.mp4',destination)
    print(destination)
