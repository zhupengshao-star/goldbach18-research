"""Offline check of deterministic action equations and first returns. No dependencies."""
from itertools import combinations

if not __debug__:
    raise SystemExit("Run without -O, -OO or PYTHONOPTIMIZE")


def eq(text):
    return dict(entry.split("=") for entry in text.split())


# fast544 row 0 in the public machines directory, in natural order.
FAST = [41,1,50,4,-1,15,58,16,38,53,51,20,27,30,35,31,0,44,69,11,
        63,39,21,45,26,5,4,52,39,38,71,63,14,65,64,73,0,56]
FULL = {chr(65+i//2)+str(i%2): '-' if x<0 else str(x%2)+'LR'[x//2%2]+chr(65+x//4)
        for i,x in enumerate(FAST)}
CORE = {k:x for k,x in FULL.items() if k[0]<='O' and k not in ('E0','J0','K0','O0')}
F = eq('R1=1LR R0=1LQ Q1=1LQ Q0=1LU U1=0LR U0=0RV V1=0RO')
A = eq('R1=1LR R0=1LQ Q1=1LQ Q0=1LU U1=0LR U0=0RD E0=0RD')
BRIDGE = eq('K0=0RP P1=1RP P0=0RX X1=1LQ X0=0LJ J0=0LR')
KEYS = {'A0','B0','F0','L0','N0'}
SMALL = {k:x for k,x in CORE.items() if k[1]=='1' or k in KEYS}


def names(t):
    return sorted({k[0] for k in t}|{v[-1] for v in t.values() if v!='-'})


def merge(t, pairs, distinct=False):
    """Least forced equivalence or None if a transition conflicts."""
    f={x:x for x in names(t)}
    pending=list(pairs)
    while True:
        while pending:
            x,y=pending.pop()
            a,b=sorted((f[x],f[y]))
            if a!=b:
                f={k:a if v==b else v for k,v in f.items()}
        if distinct and f['C']==f['O']:
            return None
        q={}
        for k,w in t.items():
            key=f[k[0]]+k[1]
            op='-' if w=='-' else w[:2]+f[w[2]]
            old=q.setdefault(key,op)
            if old[:2]!=op[:2]:
                return None
            if old!=op:
                pending.append((old[2],op[2]))
        if not pending:
            return f,q


def check_rigid(t,n):
    assert len(names(t))==n
    assert all(merge(t,[p]) is None for p in combinations(names(t),2))
    # Independent check by propagation of distinguishing bit strings.
    diff={}
    for _ in range(n*n):
        before=len(diff)
        for x,y in combinations(names(t),2):
            for b in '01':
                u,w=t.get(x+b),t.get(y+b)
                if not u or not w or u==w:
                    continue
                if u[:2]!=w[:2]:
                    diff[x+y]=b
                elif (pair:=''.join(sorted([u[2],w[2]]))) in diff:
                    diff.setdefault(x+y,b+diff[pair])
        if len(diff)==before:
            break
    assert len(diff)==n*(n-1)//2
    for (x,y),word in diff.items():
        for bit in word[:-1]:
            a,b=t[x+bit],t[y+bit]
            assert a[:2]==b[:2]
            x,y=a[2],b[2]
        assert t[x+word[-1]][:2]!=t[y+word[-1]][:2]
    print(len(t),'equations,',n,'rows,',len(diff),'conflicts')


def drop(t,k):
    return {a:b for a,b in t.items() if a!=k}


def matching():
    t=drop(drop(FULL,'C1'),'O0')
    zero,one=[[k[0] for k in t if k[1]==b] for b in '01']
    for distinct in [True,False]:
        for col in [zero,one]:
            assert len(col)==18
            assert all(not merge(t,[p],distinct) for p in combinations(col,2))
        edges={(i,j) for i in zero for j in one if merge(t,[(i,j)],distinct)}
        # Identity gives 17 disjoint edges. C0 can only pair with O1.
        common=set(zero)&set(one)
        assert len(common)==17 and all((i,i) in edges for i in common)
        assert {j for i,j in edges if i=='C'}==(set() if distinct else {'O'})
        print('C != O required:',distinct,'matching',17 if distinct else 18)


def quotients(t):
    """Enumerate all non-identity compatible partitions, including coarser ones."""
    out={}
    def visit(pairs):
        data=merge(t,pairs)
        if not data:
            return
        f,q=data
        label='+'.join(''.join(k for k in f if f[k]==r)
                       for r in sorted(set(f.values())) if list(f.values()).count(r)>1)
        if label in out:
            return
        out[label]=q
        for pair in combinations(sorted(set(f.values())),2):
            visit(pairs+[pair])
    visit([])
    del out['']
    return out


def interval(a,b):
    return set(range(a,b+1))


def pair(p,q):
    return interval(0,p+q+2)-{p+1}


def walk(t,state,h,cells,steps):
    cells=set(cells)
    for j in range(steps+1):
        yield j,state,h,cells
        if j==steps:
            break
        w,d,state=t[state+str(int(h in cells))]
        (cells.add if w=='1' else cells.discard)(h)
        h+=1 if d=='R' else -1


def before(t,p,q,j):
    def prime(n):
        return n >= 2 and all(n % i for i in range(2,n))
    goal=pair(p+q,2) if prime(p) and prime(q) else pair(p-1,q+1)
    for _,s,h,b in walk(t,'O',0,pair(p,q),j):
        z={x-h for x in b}
        assert not(s=='O' and z==goal)
    return s,z


def relaxation():
    expected={'A0':{'AL','AQ','AR'},'B0':{'BF','BN','BN+EM'},'F0':{'BF','FN'},
              'L0':{'AL','LQ','LR'},'N0':{'FN','BN','BN+EM'}}
    rejected=0
    for key in CORE:
        if key[1]=='1' or key=='C0':
            continue
        variants=quotients(drop(CORE|F,key))
        assert set(variants)==expected.get(key,set())
        for name,t in variants.items():
            if name=='AL':
                assert before(t,2,4,17)==before(t,2,3,17)
            elif name in ('AQ','LQ','LR'):
                q,j={'AQ':(3,30),'LQ':(4,30),'LR':(6,29)}[name]
                s,z=before(t,2,q,j)
                assert 0 not in z and t[s+'0']=='-'
            elif name=='AR':
                assert before(t,3,2,19)==('O',pair(2,2))
            elif key=='B0' and name=='BF':
                assert before(t,3,6,101)==before(t,2,7,187)
            elif key=='B0':
                s,z=before(t,2,3,14)
                assert t[s+'0']=='0L'+s and all(x>0 for x in z)
            elif key=='F0' and name=='BF':
                assert before(t,2,5,29)==before(t,2,5,31)
            else:
                assert key=='N0' or (key,name)==('F0','FN')
                continue
            rejected+=1
    assert rejected==10
    print('14 quotient cases, 10 rejected by actual traces, 4 not excluded')


def sweep():
    def back(t,a):
        for j,s,x,w in walk(t,'R',a,tape,24):
            if s=='O':
                return j,x,w
        raise AssertionError('no first return')
    count=[0,0,0]
    alpha=CORE|A
    for h in [-3,0,1]:
        for length in range(3,11):
            b=h+length-1
            domain=interval(h,b)
            for a in range(h-1,b+2):
                for mask in range(1<<length):
                    tape={x for x in domain if mask>>(x-h)&1}
                    j,x,w=back(alpha,a)
                    assert back(F,a)==(j-2,x,w)
                    holes=sorted(domain-tape)
                    kind=0
                    if len(holes)==2:
                        y,c=holes
                        if h<=y<=a<c<b:
                            kind=1
                    if len(holes)==3:
                        y,u,z=holes
                        c=u-1
                        if h<=y<c and c+2<=z<=a<=b:
                            kind=2
                    missing=domain-w
                    ok=x==h and w<=domain and len(missing)==1 and h<min(missing)<b
                    assert ok==bool(kind)
                    count[0]+=1
                    if kind:
                        assert j==a-h+6 and w==domain-{c}
                        count[kind]+=1
    assert count==[67512,990,1386]
    print('first return tests',count)
    for op,delta,period in [('0RE',3,3),('1RE',3,3),('0LE',1,3),('1LE',1,5)]:
        t=alpha|{'O0':op}
        for j,s,x,w in walk(t,'O',0,pair(2,2),8+period):
            assert s!='O' or {p-x for p in w}!=pair(4,2)
            if j==8:
                assert (s,x,w)==('O',8,{1,2,5,6})
            elif j>8:
                assert (s=='O')==(j==8+period)
        assert x==8+delta and max(w)<x


if __name__=='__main__':
    for system,n in [(SMALL,15),(CORE,15),(CORE|F,19),(CORE|F|BRIDGE,21),(CORE|A,18)]:
        check_rigid(system,n)
    for system,n in [(SMALL|drop(F,'U0'),19),(SMALL|drop(drop(F,'U0'),'V1'),18)]:
        check_rigid(system,n)
        for slot in system:
            t=drop(system,slot)
            assert len(names(t))<n or any(merge(t,[p]) for p in combinations(names(t),2))
    matching()
    relaxation()
    sweep()
    print('PASS roles')
