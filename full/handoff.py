"""Materialise an Eve revision in an ordinary unstarted Director job."""
import json, sys, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import director
from direction import foundry

def main():
    request=json.loads(sys.stdin.buffer.read())
    directory=Path(request['source'])
    project=json.loads((directory/'project.json').read_text('utf8'))
    lane={'motion':'motion','web':'site','code':'code'}[request['lane']]
    args=['init',request['job'],'--engine','native','--cwd',request['workspace'],'--lane',lane,
          '--task='+project['brief'],'--eve',project['template'],'--cue',str(directory/'cue.json'),
          '--context',str(directory/'context.md'),'--require','diff=["git","diff","--check"]']
    if lane=='site':
        args+=['--url',request['url']]
    director.main(args)
if __name__=='__main__':
    main()
