"""Check the read/write prefix, forced conflicts and first661 counterexample."""
from itertools import combinations
from math import isqrt
from pathlib import Path

if not __debug__:
    raise SystemExit("Run with assertions enabled.")

T = tuple(map(int, Path(__file__).with_name('first661.in').read_text('ascii').split()))
assert len(T) == 36 and T[4] == -1
assert all(0 <= op < 72 for j, op in enumerate(T) if j != 4)
O = 14


def key(label):
    return 2 * (ord(label[0]) - 65) + int(label[1])


def prefix(m):
    names = ('O1M1C1' + 'B1'*(m-2) + 'B0M0' + 'G0'*(m-2) +
             'G1H0I0A1A0D0' + 'N0'*(m-3) + 'N1B0M0' + 'G0'*(m-3) +
             'G1H0I1L1L0' + 'F0'*(m-3) + 'F1')
    assert len(names) == 2*(5*m+7)
    h, s = 0, O
    tape = set(range(m+1))
    word = []
    times = (m+1, m+2, m+3, 2*m+2, 2*m+3, 2*m+6, 3*m+3, 4*m+8, 5*m+5)
    pos = {times[4]: -1, times[6]: m-1, times[8]: m-1}
    for i in range(5*m+7):
        assert -1 <= h <= m+1
        if i in pos:
            assert h == pos[i]
        bit = int(h in tape)
        cell = 2*s + bit
        assert cell == key(names[2*i:2*i+2])
        op = T[cell]
        assert op >= 0
        word.append((bit, op % 4))
        if op & 1:
            tape.add(h)
        else:
            tape.discard(h)
        h += (op & 2) - 1
        s = op // 4
    return word, times


# Forced part of an arbitrary candidate. Atom = (written bit + twice R, next state).
F = {'R': ((1, 'Q'), (1, 'R')), 'Q': ((1, 'J'), (1, 'Q')),
     'J': ((2, 'D'), (0, 'R')), 'D': (None, (2, 'O'))}


def excluded(word, t, state, with_o):
    while t < len(word):
        bit, act = word[t]
        if state == 'O':
            required = (3, 'R') if with_o and not bit else None
        else:
            required = F[state][bit]
        if required is None:
            return False
        if act != required[0]:
            return True
        state = required[1]
        t += 1
    return False


def conflicts(m):
    w, times = prefix(m)
    assert [w[i] for i in times] == [(0, a) for a in [0,1,0,1,2,3,2,3,2]]
    for i, j in combinations(times, 2):
        k = 0
        while w[i+k] == w[j+k]:
            k += 1
        assert w[i+k][0] == w[j+k][0]  # same read, different required output
        assert k == m-2 if (i,j) == (times[5], times[7]) else k <= 1
    for fixed, extra, size in [("", False, 9), ("RQ", False, 7), ("RQJO", True, 5)]:
        for t in times:
            assert all(excluded(w, t, state, extra) for state in fixed)
        assert 9+size > 17-len(fixed)


def pair(p, q):
    return set(range(p+q+3)) - {p+1}


def prime(x):
    return x >= 2 and all(x % d for d in range(2, isqrt(x)+1))


def replay(p, q):
    blank = (p, q) == (0, 0)
    s, h, mask = O, 0, 0
    tape = set() if blank else pair(p, q)
    branch = ('blank' if blank else 'unit' if p == 1 else 'CP' if not prime(p)
              else 'PC' if not prime(q) else 'PP')
    goal = (pair(2,2) if blank else {-1}|set(range(1, q+2)) if p == 1
            else pair(p+q,2) if branch == 'PP' else pair(p-1, q+1))
    checkpoint = pair(p+q+1, 0) if branch == 'PC' else None
    for k in range(250000):
        slot = 2*s + int(h in tape)
        if k and s == (2 if p == 1 else O) and len(tape) == len(goal):
            if {i-h for i in tape} == goal:
                assert branch != 'PC'
                assert h == {'blank':-1, 'unit':2, 'CP':0, 'PP':0}[branch]
                if p == 1:
                    assert k == 2 and T[slot] == -1
                return branch, k, mask
        if checkpoint is not None and s == O and h == 0 and tape == checkpoint:
            return branch, k, mask
        op = T[slot]
        assert op >= 0
        mask |= 1 << slot
        if (op ^ slot) & 1:
            tape.symmetric_difference_update((h,))
        s, h = op // 4, h + (op & 2) - 1
    raise AssertionError(("cutoff", p, q))


def main():
    for m in range(4, 1001):
        conflicts(m)
    print("first661: 997 prefixes, 36 conflicts each; bounds 5m+5, 3m+3, 2m+3")
    assert replay(0, 0) == ('blank', 35, 0xff33561a7)
    totals = {b: [0, 0] for b in ('unit', 'CP', 'PC', 'PP')}
    for n in range(3, 41):
        for p in range(1, n-1):
            b, t, mask = replay(p, n-p)
            totals[b][0] += 1
            totals[b][1] |= mask
    assert totals == {'unit':[38,0x22000000], 'CP':[432,0xfefdffeef],
                      'PC':[171,0xfefdfffef], 'PP':[100,0xbeffffdef]}
    assert replay(3,8)[:2] == ('PC',228)
    assert replay(2,9)[:2] == ('PC',396)
    print("first661: blank 35, 570 preset targets, 171 off-domain checkpoints")
    print("C(3,8) at 228 and C(2,9) at 396: O@0, support [0,12] plus 14")


if __name__ == '__main__':
    main()
