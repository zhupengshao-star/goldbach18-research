"""Finite input replays, positive-step targets, and exact blank-start refutations."""
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
O, C, E = 14, 2, 4
# number of states, start label (if known), blank steps and shift
MODELS = {"plus": (18,"Q",39,-1), "all20": (20,"H",56,-2),
          "fast544": (19,"A",46,-2), "few19": (19,None,0,0), "pair": (19,None,0,0)}


def model(name):
    line = (ROOT / "machines" / (name+".in")).read_text().splitlines()[0]
    tab = list(map(int, line.split()))
    assert len(tab) == 2*MODELS[name][0]
    assert tab[2*C] == -1 and all(-2 <= x < 2*len(tab) for x in tab)
    return tab


def prime(m):
    return m >= 2 and all(m % x for x in range(2, m))


def pair(p, q):
    return O, 0, (1 << (p+q+3))-1-(1 << (p+1))


def target(p, q):
    if p == 1:
        return C, 1, (1 << (q+2))-2
    if prime(p) and prime(q):
        return pair(p+q, 2)
    return pair(p-1, q+1)


def move(v, a, b):
    # The LSBs are the immediate left neighbor and the scanned square.
    if v & 2:
        return v >> 2, 2*a+(v&1), b >> 1
    return v >> 2, a >> 1, 2*((b & ~1)+(v&1))+(a&1)


def reach(t, src, goal, limit=5000000):
    s, a, b = src
    x = 0
    for k in range(1, limit+1):
        v = t[2*s+(b&1)]
        if v == -1:
            return "halt", k-1, x
        assert v >= 0, "undefined transition"
        s, a, b = move(v, a, b)
        x += 1 if v&2 else -1
        if (s,a,b) == goal:
            return "hit", k, x
    raise RuntimeError("replay cutoff, inconclusive")


def block(t, state):
    # Exclude an actual first visit to C(2,2) at any shift. A repeated
    # half-tape must reproduce without inspecting the other half. Preserve
    # a 1 on the frozen side which makes the target permanently impossible.
    a = b = x = 0
    seen, last, right, left = set(), {}, {}, {}
    goal = pair(2,2)
    for k in range(4097):
        cfg = state, a, b
        assert cfg != goal
        key = 2*state+(b&1)
        v = t[key]
        if v == -1:
            return "halt"
        assert v >= 0, "read unassigned E0"
        if cfg in seen:
            return "cycle"
        seen.add(cfg)
        if (state,b) in right:
            y,i = right[state,b]
            if y < x and last.get(y-1,-1) < i and a:
                return "right"
        if (key,a) in left:
            y,i = left[key,a]
            if y > x and last.get(y+1,-1) < i and b.bit_length() > 7:
                return "left"
        right[state,b] = left[key,a] = x,k
        last[x] = k
        state,a,b = move(v,a,b)
        x += 1 if v&2 else -1
    raise RuntimeError("no obstruction found")


def no_boot(t):
    assert [i for i,v in enumerate(t) if v == -2] == [2*E]
    fixed = Counter(block(t,s) for s in range(19) if s != E)
    e = Counter()
    for v in range(76):
        u = t.copy()
        u[2*E] = v
        e[block(u,E)] += 1
    assert sum(fixed.values()) == 18 and sum(e.values()) == 76
    print("  Non-E starts",dict(fixed),"E starts",dict(e))


def plus_meeting(t):
    mask = 0
    for p,q,steps in [(3,8,717),(2,9,311)]:
        state,a,b = pair(p,q)
        goal = target(p,q)
        x = 0
        for _ in range(steps):
            key = 2*state+(b&1)
            mask |= 1<<key
            v = t[key]
            assert v >= 0
            state,a,b = move(v,a,b)
            x += 1 if v&2 else -1
            assert (state,a,b) != goal
        assert (state,x,a,b) == (17,7,127,255)
    assert mask == 0xc6ffbffef and target(3,8) == pair(2,9)
    print("  C(3,8) and C(2,9) meet before their targets, mask",hex(mask))


def test():
    if not __debug__:
        raise RuntimeError("keep Python assertions enabled")
    for name,(_,start,steps,shift) in MODELS.items():
        t = model(name)
        if start:
            assert reach(t,(ord(start)-65,0,0),pair(2,2)) == ("hit",steps,shift)
        else:
            no_boot(t)
        checked = 0
        for n in range(3,41):
            for p in range(1,n-1):
                q = n-p
                if name == "plus" and prime(p) and not prime(q):
                    continue
                obj = reach(t,pair(p,q),target(p,q))
                assert obj[0] == "hit", (name,p,q,obj)
                checked += 1
        if name == "plus":
            plus_meeting(t)
            fail = reach(t,pair(2,4),target(2,4))
            assert fail[:2] == ("halt",493)
            print("  C(2,4) stops at step 493 before reaching C(1,5)")
        else:
            assert checked == 741
        print(name, checked, "selected preloads passed for p+q <= 40")


if __name__ == "__main__":
    test()
