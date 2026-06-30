'''Command line interface for label balance auditing.'''
import argparse
import json
import sys

from .audit import AuditError, audit_records, format_report, read_jsonl


def build_parser():
    parser = argparse.ArgumentParser(
        prog='labelaudit',
        description='Audit JSONL classification labels for rare classes and conflicting duplicates.',
    )
    parser.add_argument('jsonl', help='JSONL file with a label field on each record')
    parser.add_argument(
        '--min-count',
        type=int,
        default=20,
        help='labels below this count are reported as rare (default: 20)',
    )
    parser.add_argument('--json', action='store_true', dest='as_json', help='emit the audit as JSON')
    parser.add_argument('--fail-on-rare', action='store_true', help='exit 1 when rare labels are present')
    parser.add_argument('--fail-on-conflict', action='store_true', help='exit 1 when conflicting duplicates are present')
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.min_count < 1:
        print('labelaudit: --min-count must be >= 1', file=sys.stderr)
        return 2
    try:
        records = read_jsonl(args.jsonl)
        result = audit_records(records, args.min_count)
    except AuditError as exc:
        print('labelaudit: {}'.format(exc), file=sys.stderr)
        return 2
    if args.as_json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(format_report(result, args.min_count))
    if args.fail_on_conflict and result['conflicts']:
        return 1
    if args.fail_on_rare and result['rare']:
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
