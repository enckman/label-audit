# label-audit

Classification datasets often arrive as JSONL exports from labeling tools. A model may look healthy while a handful of labels have only a few examples, and repeated records may carry different labels. This auditor checks those conditions before training or evaluation.

## What it checks

- Reads one JSON object per line; blank lines are ignored.
- Requires a non-empty string `label` field on every record.
- Counts labels and reports classes below `--min-count` as rare.
- Groups records by `id` when present, otherwise by `text`, and reports keys whose labels disagree.
- Emits either a readable report or a JSON object.

## Usage

```sh
python -m labelaudit.cli train.jsonl --min-count 20
```

Example output:

```text
records: 1240
labels: 9
min count: 20
rare labels:
  billing_issue: 7
  shipping_delay: 12
conflicting duplicates: 2
  id:abc123: billing_issue, refund_request
  id:def456: shipping_delay, delivery_issue
```

To fail a batch job when either condition appears:

```sh
python -m labelaudit.cli train.jsonl --min-count 20 --fail-on-rare --fail-on-conflict
```

Use `--json` for a machine-readable result.

## Caveats

- The auditor does not normalize label text; `Refund` and `refund` are distinct.
- Records without `id` or `text` cannot participate in duplicate-conflict checks.
- `--min-count` must be at least 1.
- Exit status is 0 on a clean report, 1 for requested failures, and 2 for input or argument errors.

## Tests

```sh
python -m unittest discover -s tests
```
