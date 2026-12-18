"""Verify 36 pairwise conflicts, the two remaining covers and a RUP proof."""
from pathlib import Path
from hashlib import sha256
from itertools import combinations
import argparse
import gzip
import json

from pysat.solvers import Minisat22
from witness import build

if not __debug__:
    raise SystemExit("Assertions required. Run without -O and -OO.")
W=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("--repo", type=Path, default=W.parents[1])
ref=parser.parse_args().repo/"machines"/"all20.in"
raw=ref.read_bytes().splitlines()[0]
assert sha256(raw+b"\r\n").hexdigest()=="52c2a35c1c18f808b189cb2036bdb2776bee64865c84e8ea62e229f7bfed76ae"
source=list(map(int,raw.split()))
assert len(source)==40 and source[4]==-1

def unroll(p,q,lim,ref=source,s=14):
    a=0;b=(1<<(p+q+3))-1-(2<<p);T=[]
    for j in range(lim):
        d=b&1;v=ref[2*s+d];assert v>=0
        T.append((d,v%4))
        if v&2:a,b=2*a+v%2,b//2
        else:a,b=a//2,2*(b^d^(v&1))+(a&1)
        s=v//4
    return T
def check(x,y,T,z=None):
    R=[unroll(*x),unroll(*y)];assert len(T)==19
    if z:R.append(unroll(*z))
    for row in T:
        assert 1<=len(row)<=len(R)
        # Shared initial state and equal reads force equal states at these times.
        H=set()
        for i,j in row:
            assert i in range(len(R)) and 0<=j<len(R[i])
            H.add(tuple(v[0]for v in R[i][:j]))
        assert len(H)==1
    for l,r in combinations(T,2):
        conflict=False
        for a,b in l:
            for c,d in r:
                for (u,z),(v,w) in zip(R[a][b:],R[c][d:]):
                    if u!=v:break
                    if z!=w:conflict=True;break
        assert conflict

def verify():
    E=set();nodes={}
    for x,y,pf in json.loads((W/'prefix.json').read_text()):
        check(x,y,pf)
        for p,q,n in (x,y):
            assert 1<p<=12 and 1<q<10
            assert nodes.setdefault(p*10+q,n)==n
        E.add((x[0]*10+x[1],y[0]*10+y[1]))
    assert len(E)==len({tuple(sorted(x)) for x in E})==36
    assert nodes=={22:24,23:43,32:41,33:60,25:127,52:121,42:36,62:70,82:112,92:239,102:162,122:220,24:44,26:80,28:124,29:252,34:61,36:97,38:141,39:269,54:141}
    match=[(92,24),(32,29),(22,39),(25,28),(52,38),(82,54)]
    assert set(match)<=E and len(set(z for e in match for z in e))==12
    print('prefixes',sorted(nodes.items()))
    print('edges',len(E),'clique pairs',len(E)*171)
    for v in match:print('disjoint',v,[nodes[u]for u in v])
    covers=[z for z in combinations(sorted(nodes),6) if all(a in z or b in z for a,b in E)]
    print('size 6 covers',covers)
    assert covers==[(25,29,39,52,54,92),(28,29,38,39,54,92)]
    x,y,z,pf=json.loads((W/'triple.json').read_text());check(x,y,pf,z)
    assert [x,y,z]==[[2,4,44],[5,2,121],[8,2,112]]
    assert not set(covers[1])&{24,52,82}
    assert not set(covers[0])&{24,32,82}
    print('19-clique triple',x,y,z,'remaining cover',covers[0])
    a=list(map(int,(W/'left18.in').read_text().split()))
    assert len(a)==37 and 0<=a[0]<18 and all(0<=i<72 for i in a[1:])
    s=a.pop(0)
    for z in set(nodes)-set(covers[0]):
        t=(z//10,z%10,nodes[z])
        assert unroll(*t)==unroll(*t,a,s)
    print('18-state control all 36 cells assigned, no stop, 15 prefixes valid')


def check_rup():
    cnf=build([unroll(2,4,44),unroll(3,2,41),unroll(8,2,112)])
    assert len(cnf)==97112
    raw="".join(" ".join(map(str,c))+" 0\n" for c in cnf)
    assert sha256(raw.encode("ascii")).hexdigest()=="f5c7a7f5cc9c40f422497f9823e801172cca6a544a0810765a9019df2d94e967"
    upper=max(abs(i) for c in cnf for i in c)
    digest=sha256()
    empty=False
    with Minisat22(bootstrap_with=cnf) as solver, gzip.open(W/"three.rup.gz","rb") as fd:
        for i,line in enumerate(fd,1):
            assert not empty
            digest.update(line)
            clause=list(map(int,line.split()))
            assert clause.pop()==0 and all(1<=abs(k)<=upper for k in clause)
            ok,_=solver.propagate(assumptions=[-k for k in clause])
            assert ok is False, ("invalid proof",i)
            solver.add_clause(clause)
            empty=not clause
    assert empty and i==19611
    assert digest.hexdigest()=="aee3a420dbcac56dd74d0ddb9a12b4732bb30e76f72e8aa3674890ad84cd02ab"
    print("RUP: 97112 original clauses, 19611 additions through contradiction")


if __name__=="__main__":
    verify()
    check_rup()
    print("PASS cover")
