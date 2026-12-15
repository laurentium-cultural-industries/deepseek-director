"""Choose a worker from local first reviews. Preview by default, one Codex turn with --run."""
import argparse
import json
from pathlib import Path
import re
import subprocess

import agent
import codex_worker
import director
from receipts import digest, need, read, write


def split(candidate):
    worker, sep, model = candidate.partition(':')
    agent.validate('director_next', {'id': worker})
    need(worker != 'auto', 'Give a concrete worker for each candidate')
    if sep:
        need(worker == 'codex' and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}', model),
             'Only codex:MODEL can select a CLI model. Use worker labels for external hosts.')
    return worker, model or None


def first_review(folder, lane):
    """Credit a single reviewed first delivery, never a retry or an unreviewed gate."""
    record = min((folder/'reviews').glob('*.json'), default=None)
    if not record:
        return
    job = read(folder/'job.json')
    if (job['id'] != folder.name or job['lane'] != lane or job['engine'] != 'handoff'
            or job.get('attached') or not (folder/'packet.json').is_file()):
        return
    packet = read(folder/'packet.json')
    agent.validate('director_start', packet)
    if any(packet[k] != job[k] for k in ('worker','lane','task','id')) or job['focus'] != packet['target']:
        return
    key = job['worker']
    rev = read(record)
    meta = read(folder/'handoff/meta.json')
    sid = meta['session']
    if (rev['cycle'] != 1 or not rev['reviewer'].strip() or not rev['note'].strip()
            or meta['worker'] != key or meta['brief_hash'] != job['brief_hash']
            or digest(folder/'brief.md') != job['brief_hash']):
        return
    with (folder/'handoff/events.jsonl').open(encoding='utf8') as stream:
        events = (json.loads(line) for line in stream if line.strip())
        event = next((e for e in events if e.get('event') in ('deliver','resume')), None)
    if not event or event['event'] != 'deliver' or event['session'] != sid or event['worker'] != key:
        return
    target = event['target']
    if not re.fullmatch('[a-f0-9]{64}', target):
        return
    if rev['decision'] == 'accept':
        scope = rev['scope']
        if (rev['opened'] is not True or scope['session'] != sid or scope['cycle'] != 1
                or scope['focus_sha256'] != target or not job['gates'] or set(rev['gates']) != set(job['gates'])):
            return
        accepted = True
    elif rev['decision'] == 'revise' and rev['rejected_work']['focus_sha256'] == target:
        accepted = False
    else:
        return
    if key == 'codex' and (folder/'codex').exists():
        session = read(folder/'codex/session.json')
        turn = read(folder/'codex/turn-1.json')
        if (session['job'] != job['id'] or session['session'] != sid or session['brief_hash'] != job['brief_hash']
                or turn['delivered'] is not True or turn['target_sha256'] != target):
            return
        if session['model']:
            key += ':' + session['model']
    return sid, key, accepted


def rank(lane, candidates):
    stats = {key:dict(candidate=key,accepted=0,revised=0) for key in candidates}
    seen = set()
    for folder in sorted(director.BASE.glob('*')):
        if not folder.is_dir() or folder.is_symlink() or folder.name.startswith('.'):
            continue
        try:
            scored = first_review(folder, lane)
            if scored:
                sid,key,ok = scored
                if key in stats and sid not in seen:
                    seen.add(sid)
                    stats[key]['accepted' if ok else 'revised'] += 1
        except (ValueError, OSError, KeyError, AttributeError, TypeError, RecursionError):
            continue
    rows = list(stats.values())
    for row in rows:
        row['score'] = (1 + row['accepted']) / (2 + row['accepted'] + row['revised'])
    return sorted(rows,key=lambda row:-row['score'])


def basis(lane, ranking):
    """Say why the top candidate won, so a tie never passes for a measured preference."""
    if not any(row['accepted'] or row['revised'] for row in ranking):
        return f'no first reviews in lane {lane}; tie broken by candidate order'
    top = ranking[0]['score']
    if len(ranking) > 1 and ranking[1]['score'] == top:
        return f'first-review scores tied at {top:.2f}; tie broken by candidate order'
    return f'first-review score {top:.2f}' + (f" over {ranking[1]['score']:.2f}" if len(ranking) > 1 else '')


def dispatch(packet, candidates, mode='preview'):
    agent.validate('director_start', packet)
    need(mode in ('preview','start','run'), 'Invalid operation')
    need(1 <= len(candidates) <= 32 and len(set(candidates)) == len(candidates), 'Specify 1–32 distinct candidates')
    for key in candidates:
        worker,_ = split(key)
        need(packet['worker'] in ('auto', worker), 'Use worker auto to choose between different workers')
        agent.validate('director_start', dict(packet,worker=worker))
    ranking = rank(packet['lane'], candidates)
    job = packet['id']
    folder = director.BASE/job
    route = folder/'dispatch.json'
    if folder.exists():
        plan = read(route)
        need(plan['candidate'] in candidates and plan['request']==packet,
             'The existing job uses a different request or candidate')
        selected = plan['candidate']
        why = 'pinned by the existing route'
    else:
        selected = ranking[0]['candidate']
        why = basis(packet['lane'], ranking)
    worker,model = split(selected)
    result = dict(id=job, selected=selected, basis=why, ranking=ranking, action='preview')
    if mode=='preview':
        return result
    assignment = dict(packet, worker=worker)
    state = agent.call('director_start',assignment)
    if not route.exists():
        write(route, dict(request=packet,candidate=selected))
    pinned = read(route)
    need(pinned == dict(request=packet,candidate=selected), 'Concurrent routing conflict')
    key = dict(id=job)
    if mode=='run' and worker=='codex' and state['action']=='edit':
        # Only explicit local --run may launch the installed CLI. Never auto-retry.
        codex_worker.run(job,model)
        state = agent.call('director_next',key)
    if mode=='run' and state['action']=='run_checks':
        state = agent.call('director_check',key)
    result.update(action=state['action'],cycle=state['cycle'],target=state['target'])
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet',type=Path)
    parser.add_argument('--candidate',action='append',required=True,help='Worker label or codex:MODEL. Repeat for alternatives.')
    action=parser.add_mutually_exclusive_group()
    action.add_argument('--start',action='store_true',help='Prepare the chosen handoff without launching a model')
    action.add_argument('--run',action='store_true',help='Run one Codex turn if selected, or prepare an external handoff')
    args=parser.parse_args()
    try:
        mode='run' if args.run else 'start' if args.start else 'preview'
        print(json.dumps(dispatch(read(args.packet),args.candidate,mode),indent=2))
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as exc:
        parser.error(str(exc)[:280])
