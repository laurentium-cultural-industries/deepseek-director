"""Admission, recall and effort policies. Never starts a model."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import director
import native
from focus import target
from receipts import read
import test_director as fixture
import test_learn

class Focus(unittest.TestCase):
    def setUp(self):
        self.w=fixture.Workflow()
        self.addCleanup(self.w.doCleanups)
        self.w.setUp()
        self.cmd=['init','one','--lane','code','--engine','native','--focus','shape.js',
                  '--cwd',str(self.w.cwd),'--task','Create the aperture','--require','syntax=node --check shape.js']

    def test_root_file_only(self):
        for name in ('../src','c:/shape.js','folder/x.js','.env','NUL','lpt4.md','com1','bad.'):
            with self.assertRaises(ValueError,msg=name):target(self.w.cwd,name)
        with self.assertRaises(ValueError):self.w.go(*self.cmd,'--engine','mdl')
        with self.assertRaises(ValueError):self.w.go(*self.cmd,'--visual-scope','x')
        self.assertFalse((director.BASE/'one').exists())

    def test_short_prompt_and_unmodified_target(self):
        self.w.go(*self.cmd)
        folder=director.BASE/'one'
        job=read(folder/'job.json')
        self.assertEqual(job['team_plan'],[])
        self.assertEqual(job['matches'],[])
        self.assertIn('Create the aperture',(folder/'brief.md').read_text())
        self.assertNotIn('Foundry',(folder/'brief.md').read_text())
        self.assertEqual(self.w.go('memory','one')['automatic_memory']['bytes'],0)
        self.w.job=folder
        self.w.run=folder/'native'
        self.w.fake()
        self.assertEqual(self.w.go('next','one')['action'],'investigate')
        with self.assertRaises(ValueError):
            self.w.go('gate','one','syntax','--','node','--check','shape.js')
        (self.w.cwd/'shape.js').write_text('function form() {}')
        self.assertEqual(self.w.go('next','one')['action'],'run_checks')

    def test_no_overwrite_on_changed_target(self):
        self.w.go(*self.cmd)
        (self.w.cwd/'shape.js').write_text('new file')
        with patch.object(native,'runtime',return_value=([],{'DEEPSEEK_API_KEY':'fixture'})), patch.dict(os.environ,DIRECTOR_DSH_AUTH='environment'):
            with self.assertRaisesRegex(ValueError,'changed since preparation'):self.w.go('start','one')
        self.assertFalse((director.BASE/'one'/'native').exists())

    def test_effective_profiles(self):
        with fixture.deepseek_defaults(), patch.dict(os.environ,DIRECTOR_DSH_AUTH='environment'):
            small=native.config(focused=True)
            team=native.config()
        self.assertIn('defaultEnabled: false',small)
        self.assertNotIn('mcp-',small)
        self.assertNotIn('customSkillDirs',small)
        self.assertIn('thresholdRatio: 0.0625',small)
        self.assertIn('retainTokens: 8192',small)
        self.assertIn('thresholdChars: 4096',small)
        self.assertEqual(small.count('reasoningEffort: high'),2)
        self.assertIn('defaultEnabled: true',team)
        self.assertIn('retainTokens: 24576',team)
        self.assertIn('thresholdRatio: 0.125',team)
        self.assertIn('mcp-lci-director',team)
        self.assertIn('customSkillDirs',team)

    def test_lesson_boundary_and_budget(self):
        pairs=[dict(id='lesson-'+i*20,rule='形'*135,counterexample='例'*100) for i in '01']
        with patch('relevance.select',return_value=pairs):
            self.w.go(*self.cmd)
        result=self.w.go('memory','one')
        memory=result['automatic_memory']
        self.assertEqual(memory['lessons'],pairs[:1])
        self.assertLessEqual(memory['bytes'],1024)
        self.assertIn('例'*100,(director.BASE/'one'/'brief.md').read_text(encoding='utf8'))
        with (director.BASE/'one'/'brief.md').open('ab') as f:f.write(b'x')
        with self.assertRaises(ValueError):self.w.go('memory','one')

    def test_staged_vault_and_explicit_optout(self):
        with patch.object(director,'LESSON_BASE',self.w.root/'permanent'),patch('relevance.select',return_value=[]) as select:
            self.w.go(*self.cmd)
            self.assertEqual(select.call_args.kwargs['base'],self.w.root/'permanent')
            self.w.go(*self.cmd[:1],'empty',*self.cmd[2:],'--no-memory')
            self.assertEqual(select.call_count,1)
        self.assertEqual(self.w.go('memory','empty')['automatic_memory']['mode'],'off')

class AutomaticMemory(unittest.TestCase):
    def test_full_repair_holdout_recall_rollback(self):
        expr=test_learn.LearnTests()
        self.addCleanup(expr.doCleanups)
        expr.setUp()
        expr.holdout()
        expr.approve()
        w=expr.w
        def draft(name):
            w.go('init',name,'--lane','code','--cwd',str(w.cwd),'--task','Preserve selector focus',
                 '--require','diff=git diff --check')
            return w.go('memory',name)['automatic_memory']
        result=draft('approved')
        self.assertEqual(len(result['lessons']),1)
        self.assertEqual(set(result['lessons'][0]),{'id','rule','counterexample'})
        self.assertLessEqual(result['bytes'],1024)
        text=(director.BASE/'approved'/'brief.md').read_text(encoding="utf8")
        self.assertNotIn('Selector lost focus',text)
        self.assertEqual(text.count("Retain selector focus"),1)
        with patch("learn.recall",side_effect=AssertionError("Opt-out must skip the vault")):
            w.go("init","without","--no-memory","--lane","code","--cwd",str(w.cwd),
                 "--task","Keep selector focus","--require","diff=git diff --check")
        self.assertNotIn("Retain selector focus",(director.BASE/"without"/"brief.md").read_text(encoding="utf8"))
        test_learn.learn.rollback(expr.key,'Bot','fixture rollback')
        self.assertEqual(draft('after')['bytes'],0)
        self.assertEqual(w.go('memory','approved')['automatic_memory'],result)
