"""Replay only the 17 nonhalting slots needed by the insertion example."""
from collections import defaultdict

if not __debug__:
    raise RuntimeError("Run without -O or -OO")

TABLE = dict(token.split("=") for token in """
B0=0LP B1=1LB C1=0RI G0=0RH H0=1RI H1=1RH I0=0LB J1=1RC
K0=1LN N0=0RQ N1=0RO O1=0RJ P0=1LK P1=1LP Q1=0RR R0=0RG R1=1RQ
""".split())


def run(q):
    state, x = "O", 0
    tape = set(range(q+5)) - {3}
    records = defaultdict(list)
    used = set()
    first = None
    for step in range(100):
        key = state + str(int(x in tape))
        if state == "O":
            if q in (7, 11):
                assert tape != set(range(x, x+q+7)) - {x+q+3}
            if first is None and tape == set(range(x, x+q+5)) - {x+2}:
                first = step, x
                assert all(records[i] == ["RH", "LB"] for i in range(3, q+5))
        if key == "C0":
            break
        used.add(key)
        w, direction, state = TABLE[key]
        if w == "1":
            tape.add(x)
        else:
            tape.discard(x)
        y = x + (1 if direction == "R" else -1)
        records[min(x, y)].append(direction + state)
        x = y
    else:
        raise AssertionError("No stop within control window")
    assert first == (2*q+23, 1)
    assert step == 2*q+25 and x == 3
    assert tape == {x-1} | set(range(x+1, x+q+3))
    mask = sum(1 << (2*(ord(a)-65)+int(b)) for a, b in used)
    assert used == TABLE.keys() and len(used) == 17 and mask == 0xeec19d02c
    print(q, first, step, hex(mask))


if __name__ == "__main__":
    for q in (6, 7, 8, 9, 11, 12):
        run(q)
