import unittest

from labelaudit.audit import format_report


class ReportFormatTest(unittest.TestCase):
    def test_clean_report_has_no_issue_sections(self):
        result = {
            'total': 2,
            'label_count': 1,
            'counts': {'spam': 2},
            'rare': [],
            'conflicts': [],
        }
        report = format_report(result, 2)
        self.assertIn('rare labels: none', report)
        self.assertIn('conflicting duplicates: none', report)
