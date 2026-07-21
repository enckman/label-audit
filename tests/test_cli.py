import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from labelaudit.cli import main


class CliTest(unittest.TestCase):
    def make_file(self, records):
        handle = tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.jsonl', delete=False)
        self.addCleanup(Path(handle.name).unlink, missing_ok=True)
        with handle:
            for record in records:
                handle.write(json.dumps(record) + '\n')
        return handle.name

    def test_reports_rare_labels(self):
        path = self.make_file([
            {'id': '1', 'label': 'spam'},
            {'id': '2', 'label': 'spam'},
            {'id': '3', 'label': 'ham'},
        ])
        output = StringIO()
        with redirect_stdout(output):
            code = main([path, '--min-count', '2'])
        self.assertEqual(code, 0)
        self.assertIn('rare labels:', output.getvalue())
        self.assertIn('ham: 1', output.getvalue())

    def test_json_output_is_parseable(self):
        path = self.make_file([{'id': '1', 'label': 'spam'}])
        output = StringIO()
        with redirect_stdout(output):
            code = main([path, '--min-count', '1', '--json'])
        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload['counts'], {'spam': 1})

    def test_fail_on_conflict_returns_one(self):
        path = self.make_file([
            {'text': 'same', 'label': 'spam'},
            {'text': 'same', 'label': 'ham'},
        ])
        with redirect_stdout(StringIO()):
            code = main([path, '--min-count', '1', '--fail-on-conflict'])
        self.assertEqual(code, 1)

    def test_missing_file_returns_two(self):
        error = StringIO()
        with redirect_stderr(error):
            code = main(['does-not-exist.jsonl'])
        self.assertEqual(code, 2)
        self.assertIn('file not found', error.getvalue())

    def test_rejects_zero_min_count(self):
        error = StringIO()
        with redirect_stderr(error):
            code = main(['anything.jsonl', '--min-count', '0'])
        self.assertEqual(code, 2)
        self.assertIn('--min-count', error.getvalue())
