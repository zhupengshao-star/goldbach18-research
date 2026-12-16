"""Replay both proofs from this directory, regardless of the caller's cwd."""

from collections import Counter
from itertools import groupby
from pathlib import Path

from count242 import check_coverage
from verify4 import check_leaf


HERE = Path(__file__).resolve().parent


def partition(rows, fields):
    """A wildcard leaf covers an entire subcube. Internal nodes split 72 ways."""
    if len(rows) == 1:
        assert all(rows[0][i] == -2 for i in fields)
        return 72 ** len(fields)
    for index in reversed(fields):
        if all(row[index] >= 0 for row in rows):
            break
    else:
        raise AssertionError("overlap or missing split")
    children = [[] for _ in range(72)]
    for row in rows:
        children[row[index]].append(row)
    assert all(children)
    rest = [i for i in fields if i != index]
    return sum(partition(child, rest) for child in children)


def check_cert(templates):
    lines = (HERE / "fixed242.cert").read_text(encoding="ascii").splitlines()
    trailer = lines.pop()
    counts = Counter()
    total = 0
    groups = groupby(lines, lambda line: int(line.split()[0]))
    for expected, (table, (index, group)) in enumerate(zip(templates, groups, strict=True)):
        assert index == expected
        holes = [i for i, op in enumerate(table) if op == -2]
        width = len(holes)
        rows = []
        for line in group:
            _, kind, *payload = map(int, line.split())
            picked = payload[:width]
            assert all(op == -2 or 0 <= op < 72 for op in picked)
            rows.append(picked)
            current = list(table)
            for slot, op in zip(holes, picked, strict=True):
                current[slot] = op
            check_leaf(current, kind, payload[width:])
            counts[kind] += 1
        completions = partition(rows, list(range(width)))
        assert completions == 72 ** width
        total += completions
    assert trailer.split() == ["total", str(len(templates)), str(len(lines)), str(counts[8])]
    assert len(lines) == 57339 and counts[8] == 11 and total == 3005614
    print(f"Rejections OK: {len(lines)} leaves, {total} template completions, 0 unresolved.")


def main():
    if not __debug__:
        raise SystemExit("Assertions are required. Disable -O and PYTHONOPTIMIZE.")
    reference = HERE.parents[1] / "machines" / "few19.in"
    first = reference.read_text(encoding="utf-8-sig").splitlines()[0]
    few19 = tuple(map(int, first.split()))
    assert len(few19) == 38 and all(-2 <= x < 76 for x in few19)
    lines = (HERE / "fixed242.in").read_text(encoding="ascii").splitlines()
    templates = [tuple(map(int, row.split())) for row in lines]
    assert len(templates) == len(set(templates)) == 2456
    for table in templates:
        assert len(table) == 36 and table[4] == -1 and table.count(-1) == 1
        assert all(-2 <= x < 72 for x in table)
    assert Counter(t.count(-2) for t in templates) == {0: 1486, 1: 828, 2: 136, 3: 6}
    print("few19 row 0, C(2,9), 242 moves, 2456 partial tables.", flush=True)
    check_coverage(few19, templates, HERE / "all242.rup.gz")
    check_cert(templates)


if __name__ == "__main__":
    main()
