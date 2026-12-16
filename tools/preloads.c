/* First positive visit to each target on an absolute-coordinate tape.
   Compile as C99. All cutoffs fail the check, never certify nonreachability. */
#ifdef NO_HEADERS
extern int printf(const char *, ...), scanf(const char *, ...);
#else
#include <stdio.h>
#endif

enum { SPAN = 16384, START = SPAN / 2, LIMIT = 50000000, O = 14, C = 2 };
typedef unsigned long long Count;
static unsigned char bits[SPAN];
static int tab[40];
static Count used;

static int prime(int n) {
    for (int d=2; d*d<=n; ++d) if (n%d==0) return 0;
    return n>=2;
}

static int visit(int p, int q, int branch) {
    int n=p+q, h=START, state=O, ones=n+2;
    int width=branch==0 ? n+1 : branch==3 ? n+4 : n+2;
    int goal=branch==0 ? C : O;
    int hole=branch==3 ? n+1 : p;
    for (int i=0; i<SPAN; ++i) bits[i]=0;
    for (int i=0; i<=n+2; ++i) bits[h+i]=(i!=p+1);
    for (int t=1; t<=LIMIT; ++t) {
        int key=2*state+bits[h], code=tab[key];
        if (code<0) return code;
        used |= 1ULL<<key;
        ones+=(code&1)-bits[h];
        bits[h]=code&1;
        state=code>>2;
        h+=(code&2)?1:-1;
        if (h<1 || h+width>=SPAN) return -3;
        if (state!=goal || ones!=width) continue;
        if (branch==0) {
            if (bits[h] || !bits[h-1]) continue;
            int i=1;
            while (i<=n && bits[h+i]) ++i;
            if (i>n) return t;
        } else {
            if (bits[h+hole] || !bits[h] || bits[h-1]) continue;
            int i=0;
            while (i<=width && (i==hole || bits[h+i])) ++i;
            if (i>width) return t;
        }
    }
    return -4;
}

int main(void) {
    int states, skip, count[4]={0};
    Count steps=0;
    if (scanf("%d%d",&states,&skip)!=2 || states<18 || states>20) return 2;
    for (int i=0; i<2*states; ++i) {
        if (scanf("%d",&tab[i])!=1 || tab[i]<-2 || tab[i]>=4*states) return 2;
    }
    if (tab[2*C]!=-1) return 2;
    for (int n=3; n<=160; ++n) for (int p=1; p<=n-2; ++p) {
        int q=n-p, branch=p==1 ? 0 : !prime(p) ? 1 : !prime(q) ? 2 : 3;
        if (skip && branch==2) continue;
        int t=visit(p,q,branch);
        if (t<0) {
            printf("C(%d,%d) failed, code %d\n",p,q,t);
            return 1;
        }
        ++count[branch];
        steps+=t;
    }
    printf("%d %d %d %d %llu %llx\n",count[0],count[1],count[2],count[3],steps,used);
    return 0;
}
