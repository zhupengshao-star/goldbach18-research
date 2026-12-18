"""Finite controls for the three necessary-read arguments. No transition search."""

from pathlib import Path

if not __debug__:
    raise RuntimeError("Run without -O or -OO")

ROOT = Path(__file__).resolve().parents[2]


def table(path, row=0):
    t = tuple(map(int, (ROOT / path).read_text("ascii").splitlines()[row].split()))
    assert t[4] == -1 and len(t) % 2 == 0
    return t


def seg(a, b):
    return set(range(a, b + 1))


def pair(p, q, x=0):
    return seg(x, x + p + q + 2) - {x + p + 1}


def divisor(m):
    return next((d for d in range(2, m) if m % d == 0), m)


def walk(t, h, bits, *, state="O", limit=200000):
    """Each yielded tape is valid until the next step. Read the head only on resume."""
    s = ord(state) - 65
    b = set(bits)
    for k in range(limit + 1):
        key = 2*s + int(h in b)
        yield k, chr(s+65) + str(key % 2), h, b
        a = t[key]
        assert a >= 0, ("stop or unassigned", k, s, h)
        if (a ^ key) & 1:
            b.symmetric_difference_update((h,))
        h += (a & 2) - 1
        s = a >> 2
    raise AssertionError("replay limit")


def edge(t):
    for q in range(2, 41):
        prime = divisor(q) == q
        goal = (q+2, 2) if prime else (1, q+1)
        right = 0
        for k, tag, h, b in walk(t, 0, pair(2, q)):
            if k and tag == "O1" and b == pair(*goal, h):
                break
            right = max(right, h)
        delta = h + 2*int(prime)
        bound = q + 4 + (max(0, delta) if delta else 1)
        assert right >= bound and k >= 2*bound - h


def seam(t):
    for k, tag, h, b in walk(t, 0, pair(7, 3)):
        if k == 135:
            break
        assert tag != "O1" or b != pair(10, 2, h)
    assert (tag, h, b) == ("C1", 5, seg(1, 12) - {8})
    first = []
    for k, tag, h, b in walk(t, 0, pair(3, 2)):
        if k == 35:
            break
        assert h < 5
        first.append((tag, h))
    assert (tag, h) == ("O1", 5)
    # Conditional state after a hypothetical short routine. No such routine assumed.
    for k, tag, h, b in walk(t, 1, seg(1, 12) - {5, 8}):
        if k < 35:
            assert (tag, h-1) == first[k]
        if k == 35:
            assert tag == "O1" and h == 6 and 7 in b
        assert 8 not in b and max(b) == 12
        if k == 37:
            assert (tag, h) == ("C0", 8)
            break


def exit_m(t, x, bits, m):
    for _, tag, h, b in walk(t, x, bits):
        if tag == "M1":
            break
    d = divisor(m)
    assert (h, b) == (x+d+2, bits - seg(x+1, x+d))


def controls(t):
    counts = [0, 0, 0]
    for m in range(4, 41):
        if divisor(m) == m:
            continue
        copies = 1 if divisor(m-1) == m-1 else 2
        if divisor(m-copies) != m-copies:
            continue
        counts[copies] += 1
        for _, tag, h, b in walk(t, 0, pair(2, m)):
            assert tag != "O1" or b != pair(1, m+1, h)
            if tag == "O1" and h == 4:
                assert b == {0, 2} | seg(4, m+4)
                break
        for i in range(copies):
            u = m-i
            bits = {0, 2} | pair(u, i-1, 4) if i else {0, 2} | seg(4, m+4)
            assert {j-4 for j in bits if 3 <= j <= m+5} == pair(u, 2) & seg(-1, m+1)
            exit_m(t, 4, bits, u)
            exit_m(t, 0, pair(u, 2), u)
        # Start directly at the forced result of the final hypothetical copy.
        u = m-copies
        bits = {0, 2} | pair(u, copies-1, 4)
        r = u+6
        for _, tag, h, b in walk(t, 4, bits):
            assert tag != "O1" or b != pair(1, m+1, h)
            if tag == "O1" and h == r:
                assert b == bits - {5}
                break
        if copies == 2:
            for k, tag, h, v in walk(t, r, b):
                if k == 2:
                    assert (tag, h) == ("C0", r+2)
                    assert v != {h-1} | seg(h+1, h+m+2)
                    break
        else:
            assert b == {0, 2, 4, r} | seg(6, r-2)
            seq = ("O1 J0 I0 A0 " + "K1 "*(r-7) + "K0 B0 B0 B1 M0 "
                   + "P0 "*(r-7) + "P1 R0").split()
            for k, tag, h, v in walk(t, r, b):
                if k == len(seq):
                    assert k == 2*r-3 and (tag, h) == ("O1", r+1)
                    assert v == {0, 2, 4, r+1} | seg(6, r-1)
                    break
                assert tag == seq[k]
    assert counts == [0, 11, 6]


if __name__ == "__main__":
    best = table("studies/virtual/a4best.in")
    for t in [best, table("machines/fast544.in"), table("machines/all20.in")]:
        edge(t)
    print("C(2,q): 3 x 39 checks")
    seam(best)
    print("a4best: 135-step prefix, 35-step trial and 2-step stop")
    controls(table("studies/pilot4/run29.in", 1))
    print("run29 row 1: 11 one-copy and 6 two-copy endpoint checks")
