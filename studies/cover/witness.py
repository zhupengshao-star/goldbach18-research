"""Rebuild the prefix trie and one-hot CNF. No fixed internal states or SAT search."""
from itertools import combinations, count


def build(paths):
    G=[{}]
    for path in paths:
        node=0
        for d,w in path:
            if d not in G[node]:
                G[node][d]=(w,len(G))
                G.append({})
            assert G[node][d][0]==w
            node=G[node][d][1]
    assert len(G)==181
    # Later read conflicts propagate backwards along a common input.
    ad=[0]*len(G)
    for i in range(len(G)-1,-1,-1):
        for j in range(i+1,len(G)):
            for bit in G[i].keys() & G[j].keys():
                u,x=G[i][bit]
                v,y=G[j][bit]
                if u!=v or (ad[x]>>y)&1:
                    ad[i]|=1<<j
                    ad[j]|=1<<i
                    break
    H=[0,2,104,97,3,55,1,58,74,117,79,96,78,40,123,163]
    assert all((ad[i]>>j)&1 for i,j in combinations(H,2))
    l,k=len(H),18
    clauses=[]
    fresh=count(1).__next__
    add=clauses.append
    def one(n):
        v=[fresh() for _ in range(n)]
        add(v)
        for x,y in combinations(v,2):add([-x,-y])
        return v
    X=[one(k) for _ in G];A=[one(5) for _ in range(2*k)];D=[one(k) for _ in range(2*k)]
    add([A[2*j][4] for j in range(k)])
    for j in range(k):add([-X[0][j],-A[2*j][4]])
    for j,i in enumerate(H):add([X[i][j]])
    used=[0]*k
    for i,h in enumerate(G):
        for j in range(k):
            a=X[i][j]
            if j<l and (ad[i]>>H[j]&1):add([-a]);continue
            if j>=l:
                if j>l:add([-a]+([prev[j-1]] if i else []))
                u=fresh();add([-a,u]);add([-u,a]+([used[j]] if i else []))
                if i:add([-used[j],u])
                used[j]=u
            for d,(w,y) in h.items():
                key=j*2+d;add([-a,A[key][w]])
                for col in range(k):
                    add([-a,-D[key][col],X[y][col]])
                    add([-a,D[key][col],-X[y][col]])
        prev=used.copy()
    return clauses
