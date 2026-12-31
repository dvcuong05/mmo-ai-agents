"""Offline tools bundled as samples. No external requests or customer data."""
import csv
import json
from collections import Counter


def safe(value):
    if isinstance(value, int):
        return str(value)
    text = str(value)
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def clean(rows):
    """Trim whitespace and remove exact duplicate rows, preserving order."""
    if not rows or not rows[0]:
        raise ValueError("Missing header")
    seen = set()
    result = []
    for i, row in enumerate(rows):
        if len(row) != len(rows[0]):
            raise ValueError(f"Column count mismatch at row {i+1}")
        key = tuple(value.strip() for value in row)
        if i and key in seen:
            continue
        if i:
            seen.add(key)
        result.append(key)
    return result


def reconcile(rows):
    """Compare the two lists in the first two columns as multisets."""
    if not rows or any(len(row) != 2 for row in rows):
        raise ValueError("Expected two columns with a header")
    a, b = (Counter(row[i].strip() for row in rows[1:] if row[i].strip()) for i in (0, 1))
    return [("key", "left", "right", "difference", "status")] + [
        (k, a[k], b[k], a[k]-b[k],
         "left only" if not b[k] else "right only" if not a[k] else
         "same" if a[k] == b[k] else "count mismatch")
        for k in sorted(a.keys() | b.keys())]


def convert(items):
    """Convert a JSON array of records to CSV, preserving nested data as JSON."""
    if not isinstance(items, list) or not items or not all(isinstance(item, dict) for item in items):
        raise ValueError("Expected a nonempty array of objects")
    keys = sorted(set().union(*(item.keys() for item in items)))
    if not keys or len(keys)*len(items) > 2000000:
        raise ValueError("Empty or oversized table")
    return [keys]+[[v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
                    for v in (item.get(k, "") for k in keys)] for item in items]


def check():
    assert clean([["id"], [" A"], ["A"]]) == [("id",), ("A",)]
    assert reconcile([["L", "R"], ["X", "X"], ["X", ""]])[-1] == ("X", 2, 1, 1, "count mismatch")
    assert convert([{"id": 0}, {"name": "A"}])[1:] == [["0", ""], ["", "A"]]
    assert safe(" =1") == "' =1"


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="HIVE offline sample. UTF-8 with headers.")
    parser.add_argument("mode", choices=["clean", "reconcile", "convert"])
    parser.add_argument("source")
    parser.add_argument("output")
    args = parser.parse_args()
    check()
    with open(args.source, encoding="utf-8-sig", newline="") as src:
        if args.mode == "convert":
            result = convert(json.load(src))
        else:
            result = (clean if args.mode == "clean" else reconcile)(list(csv.reader(src)))
    with open(args.output, "x", encoding="utf-8-sig", newline="") as dst:
        csv.writer(dst).writerows([safe(v) for v in row] for row in result)
    print(len(result)-1, "rows written")
