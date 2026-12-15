"""Exercise the actual job, handoff, gate and review paths with local fixture outputs."""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import agent, director, dispatch, codex_worker


class Routing(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for obj,attr,name in [(agent,'ROOT','jobs'),(director,'BASE','state')]:
            change=patch.object(obj,attr,Path(temp.name).resolve()/name)
            change.start()
            self.addCleanup(change.stop)
        self.job=dict(id='paper',lane='code',target='panel.json',task='Make a JSON list.',worker='auto')

    def test_preview_and_limits(self):
        preview=dispatch.dispatch(self.job,['aria','artist'])
        self.assertEqual(preview['selected'],'aria')
        self.assertEqual(preview['basis'],'no first reviews in lane code; tie broken by candidate order')
        self.assertFalse(director.BASE.exists())
        for choices in [[],['auto'],['aria','aria'],['codex:--other'],['agent:remote']]:
            with self.assertRaises(ValueError):
                dispatch.dispatch(self.job,choices,'run')
        with self.assertRaises(ValueError):
            dispatch.dispatch(dict(self.job,worker='aria'),['artist'])

    def test_review_changes_next_route_but_not_old_one(self):
        route=dispatch.dispatch(self.job,['aria','artist'],'run')
        self.assertEqual(route['action'],'edit')
        job=dict(id='paper')
        token=agent.call('director_next',job)['token']
        agent.call('director_deliver',dict(**job,token=token,worker='aria',source='[]',note='Empty list.'))
        dispatch.dispatch(self.job,['aria','artist'],'run')
        self.assertEqual(dispatch.rank('code',['aria'])[0]['score'],.5)
        agent.invoke('review','paper','revise','--reviewer','editor','--note','Include a caption.')
        self.assertEqual(dispatch.rank('code',['aria'])[0]['revised'],1)
        self.assertEqual(dispatch.dispatch(self.job,['aria','artist'])['selected'],'aria')
        fresh=dict(self.job,id='paper-two')
        ranked=dispatch.dispatch(fresh,['aria','artist'])
        self.assertEqual(ranked['selected'],'artist')
        self.assertEqual(ranked['basis'],'first-review score 0.50 over 0.33')
        self.assertEqual(dispatch.dispatch(self.job,['aria','artist'])['basis'],'pinned by the existing route')
        tied=[dict(candidate=k,accepted=1,revised=1,score=.5) for k in ('aria','artist')]
        self.assertEqual(dispatch.basis('code',tied),'first-review scores tied at 0.50; tie broken by candidate order')
        self.assertEqual(dispatch.dispatch(dict(fresh,lane='motion'),['aria','artist'])['selected'],'aria')
        with self.assertRaises(ValueError):
            dispatch.dispatch(self.job,['artist'])

    def test_codex_first_review_selection_and_no_double_run(self):
        def invoke(argv,cwd,prompt,session,identity,prior,receipt):
            self.assertEqual(identity['model'],'model-a')
            codex_worker.write(session,dict(**identity,thread_id='be692d50-1cfb-4c15-aea7-2d6af674bd65'))
            (Path(cwd)/'panel.json').write_text('[1]')
            return 'One item.'
        with patch.object(codex_worker,'executable',return_value=['fake']),patch.object(codex_worker,'invoke',side_effect=invoke) as worker:
            keys=['codex:model-a','codex:model-b']
            self.assertEqual(dispatch.dispatch(self.job,keys,'start')['action'],'edit')
            worker.assert_not_called()
            self.assertEqual(dispatch.dispatch(self.job,keys,'run')['action'],'open_for_review')
            self.assertEqual(dispatch.dispatch(self.job,keys,'run')['action'],'open_for_review')
            worker.assert_called_once()
            agent.invoke('review','paper','accept','--reviewer','editor','--note','Read the list.','--opened')
            ranked=dispatch.dispatch(dict(self.job,id='next-list'),keys[::-1])
            self.assertEqual(ranked['selected'],'codex:model-a')
            self.assertEqual(ranked['ranking'][0]['accepted'],1)
