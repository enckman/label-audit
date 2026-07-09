import json
import tempfile
import unittest
from pathlib import Path

from labelaudit.audit import AuditError, audit_records, format_report, read_jsonl


class ReadJsonlTest(unittest.TestCase):
    def write_lines(self, lines):
        handle = tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.jsonl', delete=False)
        self.addCleanup(Path(handle.name).unlink, missing_ok=True)
        with handle:
            for line in lines:
                handle.write(line + '\n')
        return handle.name

    def test_skips_blank_lines_and_strips_labels(self):
        path = self.write_lines(['', json.dumps({'text': 'a', 'label': '  spam  '}), ''])
        records = read_jsonl(path)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['label'], 'spam')

    def test_rejects_invalid_json(self):
        path = self.write_lines(['{bad}'])
        with self.assertRaises(AuditError):
            read_jsonl(path)

    def test_rejects_missing_label(self):
        path = self.write_lines([json.dumps({'text': 'a'})])
        with self.assertRaises(AuditError):
            read_jsonl(path)


class AuditRecordsTest(unittest.TestCase):
    def test_counts_rare_labels(self):
        records = [
            {'id': '1', 'label': 'spam'},
            {'id': '2', 'label': 'spam'},
            {'id': '3', 'label': 'ham'},
        ]
        result = audit_records(records, min_count=2)
        self.assertEqual(result['counts'], {'ham': 1, 'spam': 2})
        self.assertEqual(result['rare'], [{'label': 'ham', 'count': 1}])
        self.assertEqual(result['conflicts'], [])

    def test_reports_conflicting_text_duplicates(self):
        records = [
            {'text': 'same', 'label': 'spam'},
            {'text': 'same', 'label': 'ham'},
            {'text': 'other', 'label': 'spam'},
        ]
        result = audit_records(records, min_count=1)
        self.assertEqual(len(result['conflicts']), 1)
        self.assertEqual(result['conflicts'][0]['labels'], ['ham', 'spam'])
        self.assertEqual(result['conflicts'][0]['key'], 'text:same')

    def test_rejects_zero_min_count(self):
        with self.assertRaises(AuditError):
            audit_records([], min_count=0)

    def test_format_report_includes_sections(self):
        result = {
            'total': 3,
            'label_count': 2,
            'counts': {'ham': 1, 'spam': 2},
            'rare': [{'label': 'ham', 'count': 1}],
            'conflicts': [{'key': 'text:same', 'labels': ['ham', 'spam'], 'counts': {'ham': 1, 'spam': 1}}],
        }
        report = format_report(result, 2)
        self.assertIn('rare labels:', report)
        self.assertIn('conflicting duplicates: 1', report)
        self.assertIn('text:same: ham, spam', report)
