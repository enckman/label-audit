'''Audit JSONL classification labels for balance and duplicate conflicts.'''
import json
import pathlib


class AuditError(Exception):
    '''Raised when a dataset cannot be audited.'''


def _record_key(record):
    if 'id' in record and isinstance(record['id'], str) and record['id'].strip():
        return 'id:' + record['id'].strip()
    if 'text' in record and isinstance(record['text'], str) and record['text'].strip():
        return 'text:' + record['text'].strip()
    return None


def read_jsonl(path):
    source = pathlib.Path(path)
    if not source.exists():
        raise AuditError('file not found: {}'.format(source))
    records = []
    with source.open('r', encoding='utf-8') as handle:
        for line_number, raw_line in enumerate(handle, 1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise AuditError('line {}: invalid JSON: {}'.format(line_number, exc.msg)) from exc
            if not isinstance(record, dict):
                raise AuditError('line {}: expected a JSON object'.format(line_number))
            label = record.get('label')
            if not isinstance(label, str) or not label.strip():
                raise AuditError('line {}: missing non-empty label'.format(line_number))
            record['label'] = label.strip()
            records.append(record)
    return records


def audit_records(records, min_count=20):
    if min_count < 1:
        raise AuditError('min_count must be at least 1')
    counts = {}
    grouped = {}
    for record in records:
        label = record['label']
        counts[label] = counts.get(label, 0) + 1
        key = _record_key(record)
        if key is None:
            continue
        labels = grouped.setdefault(key, {})
        labels[label] = labels.get(label, 0) + 1
    conflicts = []
    for key in sorted(grouped):
        labels = grouped[key]
        if len(labels) > 1:
            conflicts.append({
                'key': key,
                'labels': sorted(labels),
                'counts': {label: labels[label] for label in sorted(labels)},
            })
    rare = []
    for label in sorted(counts, key=lambda item: (counts[item], item)):
        if counts[label] < min_count:
            rare.append({'label': label, 'count': counts[label]})
    return {
        'total': len(records),
        'label_count': len(counts),
        'counts': {label: counts[label] for label in sorted(counts)},
        'rare': rare,
        'conflicts': conflicts,
    }


def format_report(result, min_count):
    lines = [
        'records: {}'.format(result['total']),
        'labels: {}'.format(result['label_count']),
        'min count: {}'.format(min_count),
    ]
    if result['rare']:
        lines.append('rare labels:')
        for item in result['rare']:
            lines.append('  {}: {}'.format(item['label'], item['count']))
    else:
        lines.append('rare labels: none')
    if result['conflicts']:
        lines.append('conflicting duplicates: {}'.format(len(result['conflicts'])))
        for item in result['conflicts'][:10]:
            labels = ', '.join(item['labels'])
            lines.append('  {}: {}'.format(item['key'], labels))
        if len(result['conflicts']) > 10:
            lines.append('  ...')
    else:
        lines.append('conflicting duplicates: none')
    return '\n'.join(lines)
