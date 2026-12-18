"""Replay two shared starts and a repeating suffix. Python 3.11+, no dependencies."""

from pathlib import Path

if not __debug__:
    raise RuntimeError("Run without -O or -OO")

ROOT = Path(__file__).resolve().parent


def load(name, states):
    table = tuple(map(int, (ROOT / (name + ".in")).read_text("ascii").split()))
    assert len(table) == 2 * states
    assert table[4] == -1 and table.count(-1) == 1
    assert all(0 <= v < 4 * states for i, v in enumerate(table) if i != 4)
    return table


def span(a, b):
    return set(range(a, b + 1))


def pair(p, q, h=0):
    return span(h, h + p + q + 2) - {h + p + 1}


def prime(m):
    return m >= 2 and all(m % d for d in range(2, m))


def slot(i):
    return chr(65 + i // 2) + str(i % 2)


def run(table, state, head, tape, target, limit, *, trace=None, used=None):
    """Positive first hit, allowing arbitrary translation and incidental O visits."""
    tape = set(tape)
    state = ord(state) - 65
    if target[0] == "stop":
        need = {-1} | span(1, target[1] + 1)
        goal = 2
    else:
        need = pair(*target)
        goal = 14
    for step in range(limit + 1):
        key = 2 * state + int(head in tape)
        if trace is not None:
            trace.append((slot(key), head, tape.copy()))
        if step and state == goal and len(tape) == len(need):
            if all(head + i in tape for i in need):
                if goal == 2:
                    assert table[key] == -1
                return step, head
        if step == limit:
            break
        code = table[key]
        assert code >= 0, ("premature stop", step, slot(key), head)
        if used is not None:
            used.add(key)
        if (code ^ key) & 1:
            tape.symmetric_difference_update((head,))
        head += (code & 2) - 1
        state = code >> 2
    raise AssertionError(("replay limit", limit, target))


def blank(table, start, steps, h):
    trace = []
    assert run(table, start, 0, set(), (2, 2), steps, trace=trace) == (steps, h)
    return trace


def paths(table, is_pack, start):
    all_used = set()
    total = 0
    cases = 0
    for n in range(3, 41):
        for p in range(1, n - 1):
            q = n - p
            pp = prime(p) and prime(q)
            target = ("stop", q) if p == 1 else (n, 2) if pp else (p - 1, q + 1)
            steps, h = run(table, "O", 0, pair(p, q), target, 100_000, used=all_used)
            assert h == (2 if p == 1 else int(is_pack and pp))
            total += steps
            cases += 1
    assert cases == 741
    assert all_used == set(range(len(table))) - {4}
    assert {k for k, _, _ in start[:-1]} <= {slot(i) for i in all_used}
    print(f"{len(table)//2} states: {cases} presets, {total} steps, "
          f"{len(all_used)} nonhalt slots, 0 start-only slots")


def best(table):
    boot = blank(table, "T", 44, -4)
    assert boot[8] == ("R0", -2, {-1, 0})
    assert boot[12] == ("O1", -2, {-2, -1, 0})
    assert boot[24] == ("O0", 2, {-2, 0})
    core, comp, primes = set(), set(), set()
    right_composite = set()
    scan = set("R1 R0 Q1 Q0 J1 J0 D1".split())
    for p, q in [(4, 2), (2, 4), (9, 2), (2, 9), (2, 2), (2, 3),
                 (3, 2), (2, 5), (3, 3), (5, 2), (2, 7), (7, 2)]:
        trace = []
        pp = prime(p) and prime(q)
        goal = (p + q, 2) if pp else (p - 1, q + 1)
        steps, h = run(table, "O", 0, pair(p, q), goal, 500, trace=trace)
        assert h == 0
        labels = [s for s, _, _ in trace[:-1]]
        where = next(i for i, s in enumerate(labels) if s in ("P1", "O0"))
        assert labels[where] == ("O0" if pp else "P1")
        core.update(labels[:where])
        (primes if pp else comp).update(labels[where:])
        if prime(p) and not prime(q):
            right_composite.update(labels)
        if (p, q) == (2, 2):
            assert steps == 46
            assert {s for s, _, _ in boot[:-1]} - set(labels) == {"S0"}
    assert len(core) == 23 and not core & (primes | comp)
    assert "S0" in right_composite
    assert scan <= comp & primes
    assert comp - scan == set("E0 E1 P1 S0 S1 T1".split())
    assert primes - comp == set("D0 O0 T0 U0 U1".split())
    assert len(core | comp | primes) == 41
    print("a4best: 44 steps, 23+7+6+5, only S0 beyond C(2,2)")
    paths(table, False, boot)


def pack(table):
    boot = blank(table, "N", 27, -3)
    assert boot[6] == ("O0", 2, {-1, 0})
    assert boot[19] == ("Q0", 1, {-2, -1, 0, 2, 3})
    assert {h for _, h, _ in boot[:24]} == span(-3, 3)
    assert boot[24] == ("Q0", -4, pair(2, 2, -3))
    trace = []
    assert run(table, "O", 0, pair(2, 2), (4, 2), 43, trace=trace) == (43, 1)
    assert trace[14] == ("N0", 6, {1, 2})
    assert {h for _, h, _ in trace[14:38]} == span(3, 9)
    assert all(trace[14 + i][:2] == (s, h + 6)
               for i, (s, h, _) in enumerate(boot[:24]))
    suffix = [s for s, _, _ in trace[14:-1]]
    assert suffix[24:26] == ["Q1", "Q1"]
    assert suffix[:24] + suffix[26:] == [s for s, _, _ in boot[:-1]]
    checked = 0
    for n in range(2, 161):
        for p in range(n - 1):
            q = n - p
            bits = span(1, p) | span(p + 3, n + 2)
            trace = []
            end = n + 2*q + 15
            assert run(table, "O", n + 4, bits, (n, 2), end, trace=trace) == (end, 1)
            assert trace[2*q + 9] == ("Q0", n + 3, span(1, n + 5) - {p + 1, n + 3})
            assert all(s[0] != "O" for s, _, _ in trace[1:-1])
            checked += 1
    assert checked == 12720
    print(f"a4pack24: 27 steps, startup embedded in C(2,2), {checked} suffixes")
    paths(table, True, boot)


def growth(table):
    boot = blank(table, "D", 118, -4)
    for q in (0, 1, 2):
        assert boot[36 + 41*q] == ("O1", -2 - q, pair(2, q, -2 - q))
    _, x, tape = boot[77]
    h = boot[-1][1]
    m = max(i for _, i, _ in boot[77:-1])
    assert (x, h, m) == (-3, -4, 0)
    assert x >= h and m <= h + 6 and m >= x + 3
    assert {i for i in tape if i <= m} == span(x, m) - {x + 3}
    for q in (2, 4, 9):
        trace = []
        assert run(table, "O", x, pair(2, q, x), (2, q + 1), 41,
                   trace=trace) == (41, h)
        assert [v[:2] for v in trace[:-1]] == [v[:2] for v in boot[77:-1]]
    print("grow41: 118 steps, final 41 repeat, x=-3 h=-4 M=0")


if __name__ == "__main__":
    best(load("a4best", 21))
    pack(load("a4pack24", 24))
    growth(load("grow41", 18))
