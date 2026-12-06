"""Original-backed regression for the canonical sound-row compiler exception."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'recovery.json').is_file())
BUILD=Path(os.environ.get('HERC_PORT_BUILD',str(ROOT/'work/checkpoint/build')))


class SoundResidueException(unittest.TestCase):
    def test_inventory_names_the_canonical_fixture(self):
        rows=[line for line in (ROOT/'docs/compiler_exceptions.md').read_text().splitlines()
              if line.startswith('| `src/eng1/sound_od.c`')]
        self.assertEqual(len(rows),1)
        self.assertIn('tests/test_sound_residue_exception.py',rows[0])
        self.assertIn('scripts/eng1_sound_row_residue_replay.py',rows[0])

    @unittest.skipUnless((BUILD/'eng1-compat/section-image/section_image.obj').is_file(),
                         'Set HERC_PORT_BUILD to a configured source smoke build')
    def test_original_prefix_and_both_compilers_agree(self):
        output=ROOT/'work/sound_residue_test'
        command=[sys.executable,'-B',str(ROOT/'scripts/eng1_sound_row_residue_replay.py'),
                 '--compiler','both','--build',str(BUILD),'--output',str(output)]
        result=subprocess.run(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              text=True,timeout=240)
        self.assertEqual(result.returncode,0,result.stdout[-4000:])
        report=json.loads((output/'report.json').read_bytes())
        self.assertTrue(report['all_equal'])
        for compiler in ('vc5','modern'):
            detail=json.loads((output/compiler/'report.json').read_bytes())
            self.assertEqual(len(detail['cases']),72)
            self.assertEqual(len(detail['guards']),0)
            self.assertEqual(len(detail['caller_cases']),126)
            self.assertTrue(detail['all_equal'])
        frontier=ROOT/'work/sound_residue_camera_frontier'
        command=[sys.executable,'-B',str(ROOT/'scripts/eng1_fx_camera_guard_replay.py'),
                 '--compiler','both','--build',str(BUILD),'--output',str(frontier)]
        result=subprocess.run(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              text=True,timeout=240)
        self.assertEqual(result.returncode,0,result.stdout[-4000:])
        report=json.loads((frontier/'report.json').read_bytes())
        self.assertTrue(report['all_equal'])
        for compiler in ('vc5','modern'):
            detail=json.loads((frontier/compiler/'report.json').read_bytes())
            self.assertEqual(len(detail['cases']),15)
            self.assertTrue(detail['passed'])


if __name__=='__main__':
    unittest.main()
