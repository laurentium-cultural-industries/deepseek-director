"""Materialise an Eve revision in an ordinary unstarted Director job."""
import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import director

def main():
    request=json.loads(sys.stdin.buffer.read())
    directory=Path(request['source']).resolve(strict=True)
    if directory != director.BASE or not directory.name.startswith('.prepare-'):
        raise ValueError("Invalid Eve staging directory")
    director.LESSON_BASE=directory.parent
    project=json.loads((directory/'project.json').read_text('utf8'))
    lane={'motion':'motion','web':'site','code':'code'}[request['lane']]
    args=['init',request['job'],'--engine','native','--cwd',request['workspace'],'--lane',lane,
          '--task='+project['brief'],'--eve',project['template'],'--cue',str(directory/'cue.json'),
          '--context',str(directory/'context.md'),'--require','diff=["git","diff","--check"]']
    if request.get('memory','auto')=='off':
        args.append('--no-memory')
    if lane=='site':
        args+=['--url',request['url']]
    director.main(args)
if __name__=='__main__':
    main()
