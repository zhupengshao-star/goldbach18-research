"""Replay three arithmetic experiments. Standard library, no network or writes."""
from functools import cache
from math import isqrt
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent


def read(path, cells=36, row=0):
    t = tuple(map(int, path.read_text(encoding="ascii").splitlines()[row].split()))
    assert len(t) == cells and t.count(-1) == 1 and all(-2 <= v < 2*cells for v in t)
    return t


def support(p, q):
    return set(range(p+q+3)) - {p+1}


def walk(t, state, p=0, q=0, cap=200_000):
    # The tape set is live until the next step. Origin 0 is the initial head.
    h = mask = 0
    tape = support(p, q) if p else set()
    for k in range(cap+1):
        yield k, state, h, tape, mask
        slot = 2*state + (h in tape)
        v = t[slot]
        if v < 0:
            return
        mask |= 1 << slot
        if v & 1:
            tape.add(h)
        else:
            tape.discard(h)
        state = v >> 2
        h += (v & 2) - 1
    raise RuntimeError(f"cutoff for {p,q}, inconclusive")


def prime(x):
    return x >= 2 and all(x % d for d in range(2, isqrt(x)+1))


def presets():
    for n in range(3, 41):
        for p in range(1, n-1):
            yield p, n-p


def reached(t, entry, p, q, start=None, either=False):
    """Stop at the required target or a hard halt. Optionally test both successors."""
    if p == 0:
        targets = [support(2, 2)]
    elif p == 1:
        targets = []
    else:
        pair = [support(p-1, q+1), support(p+q, 2)]
        if prime(p) and prime(q):
            pair.reverse()
        targets = pair if either else pair[:1]
    for k, s, h, tape, mask in walk(t, entry if p else start, p, q):
        if k and s == entry and h in tape:
            relative = {i-h for i in tape}
            if relative in targets:
                return targets.index(relative) == 0, k, mask
        if t[2*s+(h in tape)] == -1:
            ok = k > 0 and p == 1 and {i-h for i in tape} == {-1} | set(range(1, q+2))
            return ok, k, mask
    raise RuntimeError("unexpected unassigned action")


def tri723():
    t = read(HERE / "tri723.in")
    assert t[24] == -1 and -2 not in t
    assert reached(t, 10, 0, 0, start=7)[:2] == (True, 43)
    records = {}
    failures = set()
    for p, q in presets():
        ok, k, mask = records[p, q] = reached(t, 10, p, q, either=True)
        if not ok:
            failures.add((p, q))
            # Explicitly confirm the alternative and that no target or halt preceded it.
            for i, s, h, tape, _ in walk(t, 10, p, q):
                if i == k:
                    assert s == 10 and {j-h for j in tape} == support(p+q, 2)
                    break
    assert failures == {(p, q) for p, q in presets() if p >= 2
                        and (p in (25, 35) and prime(q) or q in (25, 35) and prime(p))}
    assert len(records) == 741 and len(failures) == 18
    assert records[2, 25][1] == 131 and records[2, 35][1] == 171
    for bad, good in [((35, 5), (2, 5)), ((7, 25), (2, 7)), ((25, 3), (3, 13))]:
        assert bad in failures and good not in failures
        assert records[bad][2] & ~records[good][2] == 0
        p, q = bad
        while p >= 2 and not (prime(p) and prime(q)):
            p, q = p-1, q+1
        assert (p,q) == {(35,5):(29,11), (7,25):(3,29), (25,3):(23,5)}[bad]
    print("tri723: 723/741 correct first choices, 18 premature advances, 3 mask inclusions")


@cache
def encode(m):
    if m == 1:
        return "00", 0
    d = next((m // r for r in range(2, isqrt(m)+1) if m % r == 0), 1)
    tail, omega = encode(d)
    return "0" + "1"*(m-d-1) + tail, omega+1


def inverse(s, b):
    # Only for valid words, with the head position known and leading zeros discarded.
    if not s:
        assert b == "0"
        return 2, 2
    if b == "0" and s.endswith("0000000"):
        return len(s)-5, 2
    body = s if b == "0" else s[:-1]
    i = body.index("00")
    r = body.find("1", i+2)
    if r == -1:
        return 2, len(s)-(1 if b == "0" else 3)
    p = r-2 if b == "0" else r
    return p, len(s)-p-3


def factors():
    for bit in (0, 1):
        t = read(HERE / "factor412.in", row=bit)
        if bit:
            assert [i for i,v in enumerate(t) if v != original[i]] == [30]
        else:
            original = t
        assert t[4] == -1 and t[0] == -2 and t[30] == 2+bit
        b = str(bit)
        for m in range(2, 511):
            w, omega = encode(m)
            assert len(w) == m+1 and w.count("1") == m-1-omega
        count = 0
        for n in range(4, 513):
            for p in range(2, n-1):
                q = n-p
                w = encode(p)[0]+b+encode(q)[0]+b
                assert inverse(w.lstrip("0"), b) == (p, q)
                count += 1
        assert count == 129795
        coverage = units = handoffs = 0
        for p, q in presets():
            if p == 1:
                assert reached(t, 0, p, q)[:2] == (True, 2)
                units += 1
                continue
            for _, s, h, tape, mask in walk(t, 0, p, q):
                if t[2*s+(h in tape)] < 0:
                    w = encode(p)[0]+b+encode(q)[0]+b
                    assert s == 0 and h == p+q+4 and h not in tape
                    assert tape == {i for i, v in enumerate(w) if v == "1"}
                    coverage |= mask
                    handoffs += 1
                    break
        assert (units, handoffs, coverage.bit_count()) == (38, 703, 27)
        print(f"factor412 b={bit}: {count} formula inversions, {units} halts, {handoffs} handoffs")


def compare_fast(t, path):
    f = read(path, 38)
    order = [ord(c)-65 for c in "OACDEFGHIJKLMNPQRS"]
    changed = {}
    for i, v in enumerate(t):
        j = 2*order[i//2] + i%2
        u = v if v < 0 else 4*order[v//4] + v%4
        if u != f[j]:
            changed[j] = (f[j], u)
    assert changed == {9: (53, 30), 25: (5, 52), 26: (4, 22)}
    for p, k, state, head in [(4, 7, 1, -1), (5, 48, 13, 0)]:
        goal = support(3, 3) if p == 4 else support(7, 2)
        for i, s, h, tape, _ in walk(f, 14, p, 2):
            assert s != 14 or {j-h for j in tape} != goal
            if i == k:
                assert (s, h) == (state, head)
                assert {j-h for j in tape} == {3, 5, 7, 8, 9}
                break
        else:
            raise RuntimeError("did not reach B/N comparison")
    print("fast544: B/N identical relative tape; hit550 deletes B and changes E1 M1 N0")


def triangle(t, m):
    y, d, i = 0, 2, 4
    port = None
    count = 0
    for k, s, h, tape, _ in walk(t, 0, 2, m, cap=5_000_000):
        if s == 8 and port is None:
            assert h == 4+i and 0 <= y < d <= m-1 and d+2 <= i <= m+1
            assert tape == {1, 2} | (set(range(4, m+5)) - {4+y, 4+d})
            a, b = d-1-y, m+1-i
            if m >= 5:
                assert (a-b-d*(d-1)//2) % (m-3) == 0
            count += 1
            if a and b:
                y, i = y+1, i+1
            elif b:
                y, d, i = 1, d+1, i+1
            elif a and d < m-1:
                d, i = d+1, d+3
        if port is None and s in (0, 10) and h not in tape:
            port = s
            assert h == (m+6 if s == 0 else 4+y)
            assert tape == {1, 2} | (set(range(4, m+5)) - {4+y})
        if k and s == 0 and h in tape:
            rel = {j-h for j in tape}
            if rel == support(1, m+1) or rel == support(m+2, 2):
                plus = rel == support(m+2, 2)
                assert h == 1 and port == (0 if plus else 10)
                assert plus == (m in (2, 3) or m >= 5 and (m-3) & (m-4) == 0)
                return plus, k, count
    raise RuntimeError("no successor")


def hit550(wide, path):
    t = read(HERE / "hit550.in")
    assert t[4] == -1 and -2 not in t
    compare_fast(t, path)
    first = [(0, 0), (1, 2), (1, 4), (2, 2), (2, 5), (5, 2), (2, 7), (2, 9), (4, 2), (2, 4)]
    trials = [reached(t, 0, p, q, start=1) for p, q in first]
    assert all(ok for ok, _, _ in trials)
    assert [k for _, k, _ in trials] == [46, 2, 2, 37, 119, 93, 195, 135, 40, 49]
    runs = {(p, q): reached(t, 0, p, q) for p, q in presets()}
    assert len(runs) == 741 and sum(x[0] for x in runs.values()) == 602
    assert runs[7, 2][:2] == (False, 146)
    assert runs[2, 13] == (False, 235, 0x1ffdfffee)
    assert runs[2, 9] == (True, 135, 0x1ffdfffee)
    assert runs[2, 35][:2] == (False, 29367)
    hi = 260 if wide else 68
    cases = {m: triangle(t, m) for m in range(2, hi+1)}
    assert cases[13][:2] == (False, 233) and cases[35][:2] == (True, 8609)
    print("hit550: 10/10 screen, 602/741 targets, 139 hard halts before target")
    print(f"hit550: m=2..{hi}, {sum(r[2] for r in cases.values())} I checkpoints,",
          "advances", [m for m, r in cases.items() if r[0]])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    parser = argparse.ArgumentParser()
    parser.add_argument("--wide", action="store_true", help="extend C(2,m) replay through m=260")
    parser.add_argument("--fast", type=Path, default=HERE.parents[1] / "machines" / "fast544.in")
    args = parser.parse_args()
    tri723()
    factors()
    hit550(args.wide, args.fast)
