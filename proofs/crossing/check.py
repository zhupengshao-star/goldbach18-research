"""Replay the two crossing lemmas with Python 3.11+ and no dependencies."""

from collections import Counter, namedtuple
import csv
from hashlib import sha256
from pathlib import Path
from typing import NamedTuple


HERE = Path(__file__).resolve().parent
STATES = "ABCDEFGHIJKLMNOPQRST"
P0 = 2 * STATES.index("P")
TABLE_HASH = "52c2a35c1c18f808b189cb2036bdb2776bee64865c84e8ea62e229f7bfed76ae"


def read_machine():
    words = (HERE.parents[1] / "machines" / "all20.in").read_bytes().split()
    # The original single line ended in CRLF. Accept an LF checkout as well.
    assert sha256(b" ".join(words) + b"\r\n").hexdigest() == TABLE_HASH
    table = tuple(map(int, words))
    assert len(table) == 40 and table[P0] == 76  # 0LT
    return table


class Frame(NamedTuple):
    state: str
    head: int
    ones: frozenset[int]

    @property
    def key(self):
        return 2 * STATES.index(self.state) + (self.head in self.ones)

    def relative(self):
        return self.state, frozenset(x - self.head for x in self.ones)


def run(table, start):
    """Yield physical configurations before the next action, including halt."""
    state, head, support = start
    tape = set(support)
    while True:
        frame = Frame(state, head, frozenset(tape))
        yield frame
        code = table[frame.key]
        if code == -1:
            return
        if code & 1:
            tape.add(head)
        else:
            tape.discard(head)
        head += 1 if code & 2 else -1
        state = STATES[code // 4]


def block(lo, hi):
    return frozenset(range(lo, hi + 1))


# For each p, times of U(d,m) for d=p+2,...,7, measured from A@g or L@g.
STAGES = {
    (23, "A"): {2: (10, 746, 1446, 2114), 3: (11, 711, 1379), 5: (13,)},
    (23, "L"): {2: (66, 856, 1612, 2334), 3: (67, 823, 1545), 5: (69,)},
    (83, "A"): {2: (10, 7646, 15174, 22602), 3: (11, 7539, 14967), 5: (13,)},
    (83, "L"): {2: (186, 7996, 15700, 23302), 3: (187, 7891, 15493), 5: (189,)},
}


def check_crossings(table):
    mask = 0
    for (n, state), cases in STAGES.items():
        z = n + 3
        m = z + (state == "L")
        assert all(m % d for d in (4, 5, 6))
        finals = set()
        for p, times in cases.items():
            start = Frame(state, p + 1, block(1, z) - {p + 1})
            expected = dict(zip(times, range(p + 2, 8), strict=True))
            for t, frame in enumerate(run(table, start)):
                assert frame.state != "O"
                if t in expected:
                    d = expected[t]
                    assert frame == Frame("B", -1, block(d + 2, m) | {d})
                if t == times[-1]:
                    finals.add(frame)
                    break
                mask |= 1 << frame.key
            else:
                raise AssertionError((n, state, p, "premature halt"))
        assert len(finals) == 1
        print(f"n={n} {state} -> U(7,{m})  p=2,3,5: {[v[-1] for v in cases.values()]}")
    assert mask == 0x110FEBFEAF
    print(f"Crossings: 12 traces, union of read cells = {mask:#x}")


# First P0 and first target in all20, counted from the original input.
TIMES = {(2, 4): (36, 53), (3, 8): (129, 151), (2, 9): (239, 261),
         (5, 6): (167, 189), (7, 4): (295, 317)}


def segment(table, pair, steps, *, hit=False):
    """Check the whole prefix. Return frames from P0 to the named endpoint."""
    p, q = pair
    n = p + q
    start = Frame("O", 0, block(0, n + 2) - {p + 1})
    target = ("O", block(0, n + 2) - {p})
    first, _ = TIMES[pair]
    assert steps >= 0
    frames = []
    for t, frame in enumerate(run(table, start)):
        if t < first:
            assert frame.key != P0
        if t == first:
            assert frame == Frame("P", n + 4, block(1, n + 3) - {p + 1})
        if t >= first:
            frames.append(frame)
        at_end = t == first + steps
        assert (frame.relative() == target) == (hit and at_end)
        if at_end:
            return frames
    raise AssertionError((pair, "premature halt"))


def mask(frames):
    return sum(1 << k for k in {frame.key for frame in frames})


def check_action(table, row):
    """Verify exactly the witness in one line of p0.tsv. No timeout verdicts."""
    if row.kind == "all-five":
        assert row.action == "0LT"
        for pair, (start, end) in TIMES.items():
            assert segment(table, pair, end - start, hit=True)[-1].head == 1
        return
    pair = int(row.p), int(row.q)
    t = int(row.t)
    if row.kind == "halt":
        a = segment(table, pair, t)
        assert table[a[-1].key] == -1
        used = mask(a)
    elif row.kind == "meet":
        other = int(row.p2), int(row.q2)
        assert pair != other and sum(pair) == sum(other) == 11
        a = segment(table, pair, t)
        b = segment(table, other, int(row.t2))
        assert a[-1].relative() == b[-1].relative()
        used = mask(a[:-1]) | mask(b[:-1])
    elif row.kind == "drift":
        assert pair == (int(row.p2), int(row.q2)) and t < int(row.t2)
        a = segment(table, pair, int(row.t2))
        left, right = a[t], a[-1]
        assert left.state == right.state and left.head < right.head
        assert all(max(f.ones, default=f.head - 1) < f.head for f in (left, right))
        assert all(f.head >= left.head and f.state != "O" for f in a[t:])
        used = mask(a[:-1])
    else:
        raise ValueError(row.kind)
    assert used == int(row.mask, 16)


def check_p0(original):
    counts = Counter()
    seen = set()
    with (HERE / "p0.tsv").open(encoding="ascii", newline="") as file:
        rows = csv.reader(file, delimiter="\t")
        Row = namedtuple("Row", next(rows))
        for fields in rows:
            row = Row(*fields)
            bit, direction, state = row.action
            code = 4 * STATES.index(state) + 2 * "LR".index(direction) + "01".index(bit)
            assert code not in seen
            seen.add(code)
            table = list(original)
            table[P0] = code
            check_action(table, row)
            counts[row.kind] += 1
    assert seen == set(range(80))
    assert counts == {"meet": 35, "drift": 25, "halt": 19, "all-five": 1}
    print(f"P0: {len(seen)} actions verified, {dict(counts)}; survivor 0LT")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O: this verifier uses assertions.")
    machine = read_machine()
    check_crossings(machine)
    check_p0(machine)
