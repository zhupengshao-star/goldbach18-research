"""Finite part of the odd-length return bound. No SAT solver or external package."""
import argparse
from itertools import combinations, product
from pathlib import Path

O, FREE = 14, -2


def fixed(path):
    f = list(map(int, path.read_text(encoding="ascii").splitlines()[0].split()))
    assert len(f) == 38
    for i in (8, 18, 28, 30, 32, 33, 34, 35):
        f[i] = FREE
    f[20] = 62
    assert f[:36] == [41, 1, 50, 4, -1, 15, 58, 16, -2, 53, 51, 20,
                      27, 30, 35, 31, 0, 44, -2, 11, 62, 39, 21, 45,
                      26, 5, 4, 52, -2, 38, -2, 63, -2, -2, -2, -2]
    return f[:36]


def six_steps(base):
    # Keep exactly the read-1, write-1, move-left transitions.
    nxt = [v//4 if v >= 0 and v%4 == 1 else -1 for v in base[1::2]]
    runs = 0
    for nxt[16], nxt[17] in product(range(-1, 18), repeat=2):
        for start in range(18):
            path = [start]
            while len(path) < 7 and nxt[path[-1]] >= 0:
                path.append(nxt[path[-1]])
            if len(path) == 7:
                runs += 1
                assert any(path[i] == path[j] for i in range(5) for j in range(i+2, 7, 2))
    assert runs == 844
    print("361 projections, 844 six-step runs, all have an even repetition")


def W(p, q):
    return set(range(1, p+1)) | set(range(p+3, p+q+3))


def words(p, q):
    """Choose all walks with at most two right moves. Vary every nonfinal write."""
    a = p+q+4
    initial = W(p, q)
    for length in range(1, a+4):
        for r in range(3):
            for right in combinations(range(length), r):
                h = a
                xs = []
                for j in range(length):
                    xs.append(h)
                    h += 1 if j in right else -1
                target = set(range(h, h+a+1)) - {h+a-3}
                if (target ^ initial) - set(xs):
                    continue
                last = {x:j for j, x in enumerate(xs)}
                for writes in product((0, 1), repeat=length-len(last)):
                    bits = iter(writes)
                    tape = initial.copy()
                    word = []
                    for j, x in enumerate(xs):
                        w = int(x in target) if last[x] == j else next(bits)
                        word.append((int(x in tape), 2*(j in right) + w))
                        if w:
                            tape.add(x)
                        else:
                            tape.discard(x)
                    assert tape == target
                    yield word


def match(base, word):
    """Search assignments backwards. A free cell gets a single value for the entire path."""
    table = base.copy()

    def extend(j, end):
        if j < 0:
            assert end == O
            yield tuple(table)
            return
        bit, dw = word[j]
        code = 4*end + dw
        for state in range(18) if j else (O,):
            i = 2*state + bit
            if table[i] == FREE:
                table[i] = code
                yield from extend(j-1, state)
                table[i] = FREE
            elif table[i] == code:
                yield from extend(j-1, state)

    yield from extend(len(word)-1, O)


def trace(base, p, q, steps):
    tape = set(range(p+q+3)) - {p+1}
    state, h = O, 0
    goal = (p+q, 2) if (p, q) == (3, 3) else (p-1, q+1)
    target = set(range(sum(goal)+3)) - {goal[0]+1}
    for k in range(steps+1):
        if state == O:
            assert {z-h for z in tape} != target
        if k == steps:
            return state, h, tape
        code = base[2*state + (h in tape)]
        assert code >= 0
        if code & 1:
            tape.add(h)
        else:
            tape.discard(h)
        h += (code & 2)-1
        state = code//4


def main(path):
    base = fixed(path)
    assert trace(base, 3, 3, 38) == (O, 10, W(3, 3))
    six_steps(base)
    count = grids = 0
    for p, q in product(range(3, 14, 2), range(3, 16, 2)):
        tested = 0
        for word in words(p, q):
            assert next(match(base, word), None) is None, (p, q, word)
            tested += 1
        assert tested == 8*(p+q)+50
        count += tested
        grids += 1
    assert (grids, count) == (42, 7812)
    print("42 odd pairs, 7812 transcripts, zero compatible assignments")
    for p, q, cell, n in [(2, 2, None, 372), (3, 3, 20, 588), (3, 3, 31, 1094)]:
        t = base.copy()
        if cell is not None:
            t[cell] = FREE
        assert len({row for w in words(p, q) for row in match(t, w)}) == n
    # Merge P into H with H0 unchanged. Verify the collision before either target.
    t = base.copy()
    t[20], t[31] = 30, FREE
    for p, q, k, x in [(2, 6, 83, 1), (4, 3, 359, -1)]:
        assert trace(t, p, q, k) == (1, x, {x+j for j in (0, 5, 7, 8, 9, 10)})
    print("controls 372/588/1094, H=P collision verified")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    parser = argparse.ArgumentParser()
    parser.add_argument("--fast", type=Path,
                        default=Path(__file__).resolve().parents[2] / "machines" / "fast544.in")
    main(parser.parse_args().fast)
