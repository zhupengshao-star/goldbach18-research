"""Replay fixed-layout exclusions and finite machine traces. Python 3.11+."""
import argparse
from collections import defaultdict, deque
import gzip
from pathlib import Path
import sys

if not __debug__:
    raise SystemExit("Run without -O, -OO or PYTHONOPTIMIZE")

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--repo', type=Path, default=HERE.parents[1])
parser.add_argument('--part', choices=['alpha', 'beta', 'gamma', 'examples', 'all'], default='all')
args = parser.parse_args()
sys.path.insert(0, str(args.repo / 'proofs' / 'few242'))
import verify4 as v


def table(path, row=0):
    line = path.read_text(encoding="utf-8-sig").splitlines()[row]
    return list(map(int, line.split()))


def renamed(t):
    # The letter O is the pair entry. In certificates the entry is 0.
    def f(k):
        return {0:14, 14:0}.get(k,k)
    return [x if x<0 else 4*f(x//4)+x%4 for i in range(len(t))
            for x in (t[2*f(i//2)+i%2],)]


def row(s):
    return ord(s)-65


FAST = table(args.repo / 'machines' / 'fast544.in')
CORE = FAST[:30]+[-2]*6
for i in [8,18,20,28]:
    CORE[i] = -2
assert sum(1<<i for i,x in enumerate(CORE) if x>=0)==0x2febfeef
assert CORE[4]==-1 and CORE.count(-1)==1


def extend(eqs):
    t = CORE.copy()
    for eq in eqs.split():
        a,b,_,w,d,s = eq
        i=2*row(a)+int(b)
        assert t[i]==-2
        t[i]=4*row(s)+2*(d=='R')+int(w)
    return t


ALPHA = extend('R0=1LQ R1=1LR Q0=1LP Q1=1LQ P0=0RD P1=0LR E0=0RD')
BETA = extend('K0=0RP P1=1RP O0=0RE E0=1LQ Q0=1LI')
GAMMA = extend('O0=0RP P0=1LP P1=0LQ Q0=1LJ Q1=1LQ J0=1LR R0=0RO R1=1LR E0=1LQ')


def partition(rows, fields):
    if len(rows)==1:
        assert all(rows[0][i]==-2 for i in fields)
        return 72**len(fields)
    index = next(i for i in fields if all(r[i]>=0 for r in rows))
    groups = [[] for _ in range(72)]
    for r in rows:
        groups[r[index]].append(r)
    assert all(groups)
    return sum(partition(g, fields-{index}) for g in groups)


def beta_meeting(t, data):
    kind,p,q,i,r,s,j,mask=data
    if kind in (2,6):
        v.meet(t,data)
        return
    a,_=v.frontier(t,p,q,i)
    if kind==1:
        assert t[2*a[0]+(a[2]&1)]==-1
    else:
        assert kind==3 and (p,q)==(r,s) and i>j
        assert v.frontier(t,p,q,j)[0]==a


def verify(name, template, count):
    base=renamed(template)
    holes=[i for i,x in enumerate(base) if x==-2]
    n=len(holes)
    rows=[]
    with gzip.open(HERE/(name+'.gz'),'rt',encoding='ascii') as fd:
        for line in fd:
            nums=list(map(int,line.split()))
            fill,kind,data=nums[:n],nums[n],nums[n+1:]
            assert all(x==-2 or 0<=x<72 for x in fill)
            t=base.copy()
            for i,x in zip(holes,fill,strict=True):
                t[i]=x
            rows.append(fill)
            if name=='alpha':
                assert kind in range(1,7) or kind==8
                assert data[:2] in ([2,2],[4,2])
            else:
                assert kind in range(1,8) or kind==12
            if kind==12:
                beta_meeting(t,data)
            elif kind==8:
                p,q,k,side=data
                assert unreachable(t,p,q,k,side)
            else:
                v.check_leaf(t,kind,data)
    assert len(rows)==count and partition(rows,set(range(n)))==72**n
    print(name, count, 'leaves,', 72**n, 'completions, no open cases',flush=True)


def continuous(name,start,checkpoints):
    t=table(args.repo/'machines'/(name+'.in'))
    state,h,left,right=row(start),0,0,0
    p,q=2,2
    goal=v.word(p,q)
    target=max(checkpoints)
    first_pc=next(k for k,x in checkpoints.items() if x[1:]==(89,9))
    for j in range(target+1):
        if j in checkpoints:
            x,b,ones=checkpoints[j]
            assert (state,h)==(14,x)
            if b==0:
                assert (left,right)==(6,0)  # only -3 and -2 relative to head
            else:
                assert (left,right)==(0,v.word(b,ones))
                if (b,ones)==(101,2):
                    assert (p,q)==(88,10)
                else:
                    assert (p,q)==(b,ones)
        if state==14 and not left and right==goal:
            if v.prime(p) and not v.prime(q) and j<=first_pc:
                assert (p,q)==(89,9)
            p,q=v.successor(p,q)
            goal=v.word(p,q)
        if j<target:
            op=t[2*state+(right&1)]
            state,left,right=v.advance(left,right,op)
            h+=1 if op&2 else -1
    print(name,'continuous tape checked through step',target,flush=True)


def handoffs(name,line,mask):
    t=table(HERE/(name+'.in'),line)
    seen=total=cases=0
    for n in range(3,41):
        for p in range(1,n-1):
            q=n-p
            state,h,left,right=14,0,0,v.word(p,q)
            goal=v.word(*v.successor(p,q)) if p>1 else 0
            for j in range(200000):
                assert (state,left,right)!=(14,0,goal)
                key=2*state+(right&1)
                op=t[key]
                if op<0:
                    break
                seen|=1<<key
                state,left,right=v.advance(left,right,op)
                h+=1 if op&2 else -1
            else:
                raise AssertionError("no handoff")
            total+=j
            cases+=1
            if p==1:
                assert (j,key,h,left,right)==(2,4,2,1,(1<<(q+2))-2)
                continue
            support=set(range(n+3))-{p+1}
            if v.prime(p) and v.prime(q):
                expected=(28,n+4)
                support-={0,p+2} if name=='dual' else {1,p+3}
            else:
                a,m=(p+2,q) if v.prime(p) else (0,p)
                d=next(i for i in range(2,m) if m%i==0)
                if name=='dual':
                    expected=(20,a+d-1)
                    support.discard(a+d-1)
                    if a:
                        support.remove(0)
                else:
                    expected=(25,a+d+2)
                    support-=set(range(a+1,a+d+1))
                    if a:
                        support.remove(1)
            assert (key,h)==expected
            assert left==sum(1<<(h-1-i) for i in support if i<h)
            assert right==sum(1<<(i-h) for i in support if i>=h)
    assert cases==741 and seen==mask==sum(1<<i for i,x in enumerate(t) if x>=0)
    print(name,line,cases,'handoff/stop cases,',total,'steps',flush=True)


def examples():
    continuous('plus','Q',{16:(4,0,0),39:(-1,2,2),180328:(18,40,2),
                           6052778:(46,89,9),6463753:(45,101,2)})
    continuous('all20','H',{31:(3,0,0),56:(-2,2,2),180455:(17,40,2),
                            6053119:(45,89,9),7688309:(49,100,2)})
    handoffs('dual',0,0xe5ebffef)
    handoffs('run29',0,0xfe1fbffaf)
    handoffs('run29',1,0xfe1ffff2f)


def unreachable(t,p,q,k,side):
    """Exact stack in one direction (including head), k nearby bits in the other."""
    assert side in (0,1) and 1<=k<=9 and min(t)>=-1
    size=1<<k
    count=len(t)//2*size

    def split(pair):
        bits=v.word(*pair)
        # Side 1 mirrors the tape and the movement directions.
        if side:
            return (bits>>1)%size,bits&1
        return 0,bits

    initial,u=split((p,q))
    goal,g=split(v.successor(p,q))
    assert g>0
    accept=count+g.bit_length()-1
    edges=[set() for _ in range(2*(accept+1))]
    first=defaultdict(list)
    second=defaultdict(set)
    todo=deque()

    def add(i,j):
        if j not in edges[i]:
            edges[i].add(j)
            todo.append((i,j))

    # Seed the goal and allow an arbitrary tail of blank symbols.
    for h in range(g.bit_length()):
        add(2*(goal if not h else count+h-1)+((g>>h)&1),count+h)
    add(2*accept,accept)
    for slot,op in enumerate(t):
        if op<0:
            continue
        for near in range(size):
            before=2*((slot//2)*size+near)+(slot&1)
            dest=(op//4)*size
            if (op>>1&1)!=side:
                add(before,dest+(2*near+(op&1))%size)
            else:
                for extra in (0,size//2):
                    mid=dest+near//2+extra
                    first[2*mid+(near&1)].append((before,op&1))
    while todo:
        key,node=todo.popleft()
        for before,bit in first[key]:
            tail=2*node+bit
            if before not in second[tail]:
                second[tail].add(before)
                for sink in tuple(edges[tail]):
                    add(before,sink)
        for before in second[key]:
            add(before,node)
    for key,rules in first.items():
        for before,bit in rules:
            for mid in edges[key]:
                assert edges[2*mid+bit]<=edges[before]
    active={initial}
    while u:
        active={j for i in active for j in edges[2*i+(u&1)]}
        u>>=1
    reached=set(active)
    while active:
        for j in edges[2*active.pop()]:
            if j not in reached:
                active.add(j)
                reached.add(j)
    return accept not in reached


def gamma():
    params={}
    for line in (HERE/'gamma.txt').read_text().splitlines():
        pq,k,e,w,side=map(int,line.split())
        params[pq,k,e]=w,side
    for pq in (42,24):
        p,q=divmod(pq,10)
        for k in range(72):
            for e in (range(72) if pq==42 else [65]):
                t=GAMMA.copy()
                t[20],t[8]=k,e
                bits,side=params.pop((pq,k,e),(3,0))
                assert unreachable(renamed(t),p,q,bits,side)
    assert not params
    print("gamma: 5184 C(4,2) and 72 C(2,4) unreachable",flush=True)


def controls():
    for side in (0,1):
        for p,q in [(2,2),(4,2),(2,4)]:
            for width in (1,3,5):
                assert not unreachable(renamed(FAST),p,q,width,side)
    for p,o,j,k,expected in [(2,33,69,42,33),(4,36,68,42,50)]:
        t=ALPHA.copy()
        t[28],t[18],t[20]=o,j,k
        goal=v.word(*v.successor(p,2))
        state,left,right=14,0,v.word(p,2)
        for i in range(100000):
            if (state,left,right)==(14,0,goal):
                break
            state,left,right=v.advance(left,right,t[2*state+(right&1)])
        else:
            raise AssertionError("missing witness")
        assert i == expected
        print('alpha individual witness',p,2,'steps',i,flush=True)


def main():
    controls()
    if args.part in ('all','examples'):
        examples()
    if args.part in ('all','gamma'):
        gamma()
    if args.part in ('all','alpha'):
        verify('alpha',ALPHA,66741)
    if args.part in ('all','beta'):
        verify('beta',BETA,282723)
    print('PASS',args.part)


if __name__=='__main__':
    main()
