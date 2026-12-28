import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from offline_oj import db as store
from offline_oj import judge


class OutputSymlinkTest(unittest.TestCase):
    def test_symlink_to_expected_answer_is_wrong_answer(self):
        with tempfile.TemporaryDirectory() as directory:
            problems = Path(directory)
            (problems / 'SUM').mkdir()
            (problems / 'SUM' / 'tests.json').write_text(json.dumps([{'points': 100}]), encoding='utf-8')
            (problems / 'SUM' / '1.in').write_bytes(b'1 2\n')
            expected = problems / 'SUM' / '1.out'
            expected.write_bytes(b'3\n')
            try:
                os.symlink(expected, problems / 'probe')
            except OSError:
                self.skipTest('symlinks not permitted on this host')

            def fake_run(args, **kwargs):
                # Mimic a contestant replacing /out/output with a link to the answer file.
                out_dir = next(Path(a.split('source=')[1].split(',')[0]) for a in args
                               if isinstance(a, str) and 'target=/out' in a and 'readonly' not in a)
                os.symlink(expected, out_dir / 'output')
                return subprocess.CompletedProcess(args, 0, b'', b'')

            problem = {'time_limit': 1, 'memory_limit': 256, 'checker': 'exact'}
            fake_db = mock.MagicMock()
            fake_db.__enter__.return_value.execute.return_value.fetchone.return_value = problem
            with mock.patch.object(store, 'PROBLEMS_DIR', problems), \
                    mock.patch.object(store, 'transaction', return_value=fake_db), \
                    mock.patch.object(judge.os, 'chown', create=True), \
                    mock.patch.object(judge, 'docker_run', side_effect=fake_run):
                result, points, _ = judge.judge_submission(
                    {'id': 1, 'problem_code': 'SUM', 'language': 'PY3', 'source': 'pass'})
            self.assertEqual((result, points), ('WA', 0.0))


if __name__ == '__main__':
    unittest.main()
