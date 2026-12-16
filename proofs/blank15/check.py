"""Verify the two prefix bounds and all four local witnesses. No SAT search."""

import csv
import gzip
import json
from hashlib import sha256
from pathlib import Path

from pysat.solvers import Minisat22

from formulas import binary_cnf, onehot_cnf

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "machines" / "all20.in"
PAIR = {0, 1, 2, 4, 5, 6, 7, 8, 9}
REFERENCE_HASH = "52c2a35c1c18f808b189cb2036bdb2776bee64865c84e8ea62e229f7bfed76ae"


def source_path(table, blank, steps):
    """Reference simulation by the absolute positions of all ones."""
    tape = set() if blank else PAIR.copy()
    state = 7 if blank else 14
    head = 0
    path = []
    for step in range(steps):
        read = int(head in tape)
        op = table[2 * state + read]
        assert op >= 0
        left = sum(1 << (head - x - 1) for x in tape if x < head)
        right = sum(1 << (x - head) for x in tape if x >= head)
        path.append((step, head, left, right, read, op & 1,
                     "R" if op & 2 else "L", chr(state + 65) + str(read)))
        if op & 1:
            tape.add(head)
        else:
            tape.discard(head)
        head += 1 if op & 2 else -1
        state = op // 4
    return path, (state, head, tape)


def replay(table, state, blank, expected):
    """Independent integer stacks. The current cell is bit 0 of right."""
    head = left = mask = 0
    right = 0 if blank else (1 << 10) - 1 - (1 << 3)
    rows = []
    for step, ref in enumerate(expected):
        read = right & 1
        slot = 2 * state + read
        op = table[slot]
        assert op >= 0, ("early halt", blank, step)
        mask |= 1 << slot
        w = op % 2
        move = op // 2 % 2
        actual = (step, head, left, right, read, w, "LR"[move])
        assert actual == ref[:-1], (actual, ref)
        rows.append(("blank" if blank else "C25", *ref, chr(65 + state) + str(read)))
        if move:
            left, right = 2 * left + w, right >> 1
            head += 1
        else:
            left, right = left >> 1, 4 * (right >> 1) + 2 * w + (left & 1)
            head -= 1
        state = op // 4
    return mask, rows


def check_traces():
    # The archived source line ends with CRLF. Accept checkouts using LF.
    raw = SOURCE.read_text(encoding="ascii").replace("\n", "\r\n").encode("ascii")
    assert sha256(raw).hexdigest() == REFERENCE_HASH
    ref = list(map(int, raw.split()))
    assert len(ref) == 40 and ref[4] == -1
    pair, end = source_path(ref, False, 109)
    assert end == (0, 9, {1, 2, 5, 6, 7, 8, 9, 11, 12})
    blank, end = source_path(ref, True, 15)
    assert end == (5, -5, {-4, -2, -1, 0, 1})
    extended, _ = source_path(ref, True, 17)
    assert extended[:15] == blank

    for name, n, p, b, mask in (
        ("boot14_cd19.json", 18, 109, 14, "0xbffffffff"),
        ("sh1_g4.json", 18, 108, 16, "0xfbfffffff"),
        ("nineteen_g4.json", 19, 109, 16, "0x2fffffffff"),
    ):
        data = json.loads((HERE / name).read_text(encoding="ascii"))
        jobs, size, stop, ((entry, start), table, recorded) = data
        assert jobs == [[2, 5, p], [0, 0, b]] and size == n and stop is True
        assert 0 <= entry < n and 0 <= start < n and len(table) == 2 * n
        assert all(-1 <= op < 4 * n for op in table)
        assert table[2 * entry] >= 0
        assert any(s != entry and table[2 * s] == -1 for s in range(n))
        m, _ = replay(table, entry, False, pair[:p])
        k, _ = replay(table, start, True, extended[:b])
        assert hex(m | k) == recorded == mask
        print(f"{name}: {n} states, C25={p}, blank={b}, halt reserved")

    start, *table = map(int, (HERE / "c109_17f.in").read_text(encoding="ascii").split())
    assert 0 <= start < 18 and len(table) == 36 and all(0 <= op < 72 for op in table)
    m, first = replay(table, 0, False, pair)
    k, second = replay(table, start, True, blank)
    assert m | k == (1 << 36) - 1
    replay(table, start, True, extended)
    with (HERE / "trace.tsv").open(encoding="ascii", newline="") as f:
        lines = csv.reader(f, delimiter="\t")
        assert next(lines) == ("input step_before head stack_left stack_right "
                               "read write direction original witness").split()
        assert list(lines) == [list(map(str, row)) for row in first + second]
    print("c109_17f.in: 18 states, C25=109, blank=17, no halt, trace.tsv OK")

    def actions(rows):
        return [(r[4], r[5] + 2 * (r[6] == "R")) for r in rows]

    return actions(pair), actions(blank)


def verify_rup(cnf, name, length, expected_digest, header=None):
    """Only unit propagation on negated literals, then add the checked clause."""
    upper = max(abs(lit) for c in cnf for lit in c)
    digest = sha256()
    print(f"{name}: replaying {length} additions over {len(cnf)} clauses", flush=True)
    with Minisat22(bootstrap_with=cnf) as solver, gzip.open(HERE / name, "rb") as f:
        if header:
            line = f.readline()
            digest.update(line)
            assert line.decode("ascii").strip() == header
        empty = False
        for i, line in enumerate(f, 1):
            digest.update(line)
            assert not empty
            clause = list(map(int, line.split()))
            assert clause.pop() == 0 and all(1 <= abs(x) <= upper for x in clause)
            ok, _ = solver.propagate(assumptions=[-x for x in clause])
            assert ok is False, (name, "invalid RUP addition", i)
            solver.add_clause(clause)
            empty = not clause
        assert empty and i == length and digest.hexdigest() == expected_digest
    print(f"{name}: verified through empty clause", flush=True)


def main():
    if not __debug__:
        raise SystemExit("Assertions required. Run Python without -O or -OO.")
    pair, blank = check_traces()
    binary = list(binary_cnf(pair, blank))
    assert len(binary) == 82293
    text = "".join(" ".join(map(str, c)) + " 0\n" for c in binary)
    assert sha256(text.encode("ascii")).hexdigest() == (
        "7a468e7df95f94fef119c4fe8b9304d8e672497292473035ccf9a7627e222e4c")
    onehot = onehot_cnf(pair, blank)
    assert len(onehot) == 78423
    header = sha256(json.dumps(onehot).encode("ascii")).hexdigest()
    assert header == "384fff37741661b5441d3284224eb667b4f7dd983be4d988c0a240242f8d5d55"
    verify_rup(binary, "c109_15.rup.gz", 104786,
               "20407355397a8a43783fc190069e20b4e5e9d2eace02343c18397b5f3cbf9fb3")
    verify_rup(onehot, "sh2_g4.rup.gz", 107288,
               "f573ae76f625ede5876a15299f9b6380b0e8bb9c1418965da6ad0d5970ce54fb",
               header)
    print("PASS: blank 15 + C(2,5) 109 with the stated halt condition requires 19 states.")


if __name__ == "__main__":
    main()
