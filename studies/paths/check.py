"""Compare five suffixes and replay the two 19-state tables on physical tape."""
from pathlib import Path
import sys
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from machines import model, prime, O


def interval(a, b):
    return set(range(a, b + 1))


def pair(p, q, h=0):
    return O, h, interval(h, h+p+q+2) - {h+p+1}


def port(p, q, h=0):
    return O, p+q+4+h, interval(h+1, h+p) | interval(h+p+3, h+p+q+2)


def run(table, cfg, ticks, goal, stop_at_goal=True):
    s, h, tape = cfg
    tape = tape.copy()
    uses = Counter()
    for t in range(ticks):
        key = 2*s + int(h in tape)
        uses[key] += 1
        v = table[key]
        assert v >= 0
        (tape.add if v & 1 else tape.discard)(h)
        h += 1 if v & 2 else -1
        s = v >> 2
        if stop_at_goal and s == O and h == min(tape, default=0):
            if tape == {z+h-goal[1] for z in goal[2]}:
                assert t+1 == ticks, ("earlier hit",t+1,ticks)
    assert (s,h,tape) == goal, (s,h,sorted(tape),goal)
    return uses


def suffix():
    pack = list(map(int,(ROOT/"studies/virtual/a4pack24.in").read_text().split()))
    for name,offset in [("plus",17),("all20",19),("few19",15),("pair",17),("a4pack24",15)]:
        table = pack if name=="a4pack24" else model(name)
        if name in ("plus","all20","a4pack24"):
            start, count, shift = {"plus":("Q",16,-2),"all20":("H",31,-3),
                                   "a4pack24":("N",6,-4)}[name]
            run(table,(ord(start)-65,0,set()),count,port(0,2,shift),False)
        checks = 0
        for n in range(2,41):
            for q in range(2,n+1):
                if name=="pair" and n==q:
                    continue  # the extra left step at K requires a nonempty left block
                run(table,port(n-q,q),n+2*q+offset,pair(n,2,1))
                checks += 1
        print(name, "W inputs", checks)


def factor(x):
    return next(i for i in range(2,x+1) if x%i==0)


def through(t, p, q, extra):
    n = p+q
    tape = pair(p,q)[2]
    g = p+1
    if not prime(p):
        d = factor(p)
        cut = 10,d-1,tape-{d-1}
        ticks, goal, k = 2*p-d+9+extra,pair(p-1,q+1),1
    elif not prime(q):
        e = factor(q)
        cut = 10,g+e,tape-{0,g+e}
        ticks, goal, k = p+q*q+9*q+12-e+2*extra,pair(p-1,q+1,1),2
        def gap(r):
            return O,g,interval(1,n+3)-{g,g+r}
        run(t,cut,2*q+8-e+extra,gap(q+1),False)
        for r in range(q+1,2,-1):
            run(t,gap(r),2*r+4,gap(r-1),False)
        run(t,gap(2),p+12+extra,goal)
    else:
        cut = port(p,q)
        ticks, goal, k = n+2*q+15+extra,pair(n,2,1),1
    s,h,x = pair(p,q)
    for step in range(2000000):
        key = 2*s + int(h in x)
        if key in (20,28):
            break
        v = t[key]
        assert v >= 0
        (x.add if v & 1 else x.discard)(h)
        h += 1 if v & 2 else -1
        s = v >> 2
        if s == O:
            assert x != {z+h-goal[1] for z in goal[2]}
    assert (s,h,x)==cut
    assert run(t,cut,ticks,goal)[20]==k
    return step+ticks


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled")
    suffix()
    a, b = model("few19"), model("pair")
    assert [i for i in range(len(a)) if a[i]!=b[i]]==[20]
    cases, diff = 0, 0
    for n in range(4,41):
        for p in range(2,n-1):
            q = n-p
            d = through(b,p,q,2)-through(a,p,q,0)
            assert d==(4 if prime(p) and not prime(q) else 2)
            cases += 1
            diff += d
    assert cases==703
    assert 2*(9104+2*2441+858)==882372165-882342477
    print("checked",cases,"pairs per table, extra steps",diff)
