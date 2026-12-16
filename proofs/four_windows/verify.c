/* CHECKPOINT verification. No state renaming. Byte i represents physical coordinate i-24. */
#ifdef NO_HEADERS
extern int printf(const char*,...),scanf(const char*,...);

extern void exit(int);
#else
#include <stdio.h>
#include <stdlib.h>
#endif
typedef unsigned long long U;
typedef struct {int state,head,rem,bad; unsigned char b[64];} cursor;
typedef struct {int state,head; unsigned char b[64];} target;
static int a[36];
static int control,ncases;
static int allow[36];
static target tgt[4];
static cursor ini[4];
static U leaves[4],weight,hits,total,nodes[10],calls;
static void require(int b){if(!b){printf("invalid\n");exit(3);}}
static int get(void){int v; require(scanf("%d",&v)==1);return v;}
static void board(unsigned char b[]){
 int n=get();require(n>=0 && n<=24);
 while(n--){int i=get()+24;require(i>=0&&i<64&&!b[i]);b[i]=1;}
}
static int dist(int i,int j){return i>j?i-j:j-i;}
/* Each mismatch must lie on a walk via both extrema, ending at the required head. */
static int viable(cursor c,target *g){
 if(!c.bad)return 1;
 int lo=0,hi=63;
 while(c.b[lo]==g->b[lo])lo++;
 while(c.b[hi]==g->b[hi])hi--;
 return hi-lo+dist(c.head,lo)+dist(hi,g->head)<=c.rem ||
        hi-lo+dist(c.head,hi)+dist(lo,g->head)<=c.rem;
}
static void rec(cursor c,int k,int depth,U volume){
 ++calls;
 for(;;){
  target *g=&tgt[k];
  if(!c.bad&&g->head==c.head&&g->state==c.state){
   if(++k==ncases){hits++;printf("witness ");for(int i=0;i<36;i++)printf("%d ",a[i]);printf("\n");exit(control?0:4);}
   c=ini[k];continue;
  }
  if(c.rem<1||c.bad>c.rem||dist(c.head,g->head)>c.rem)break;
  int h=c.head,old=c.b[h],j=c.state*2+old,u=a[j];
  if(u==-1)break;
  if(u==-2){
   if(!viable(c,g))break;
   nodes[depth]++;
   for(int d=0;d<4;d++){
    if(j==34&&!(d&2)) continue;
    if(control&&d!=(allow[j]&3)) continue;
    cursor w=c;
    if((d&1)!=old){
     w.bad+=old==g->b[h]?1:-1;
     w.b[h]^=1;
    }
    w.head+= (d&2)?1:-1;w.rem--;
    if(dist(w.head,g->head)>w.rem||w.bad>w.rem||!viable(w,g)){
     weight+=volume/(j==34?2:4);leaves[k]+=18;continue;
    }
    U vol=volume/(j==34?36:72);
    for(int s=0;s<18;s++){
     if(control&&s!=allow[j]>>2)continue;
     w.state=s;
     a[j]=s*4+d;
     rec(w,k,depth+1,vol);
    }
   }
   a[j]=-2;
   return;
  }
  if((u&1)!=old){
   c.bad+=old==g->b[h]?1:-1;
   c.b[h]^=1;
  }
  c.head+=(u&2)?1:-1;c.state=u>>2;c.rem--;
 }
 leaves[k]++;weight+=volume;
}
int main(void){
 require(get()==18);
 ncases=get();require(ncases==3||ncases==4);control=ncases==3;
 total=1;int cnt=0;
 for(int j=0;j<36;j++){a[j]=get();if(a[j]==-2){total*=j==34?36:72;cnt++;}}
 require(cnt==9&&a[34]==-2&&a[4]==-1);
 for(int j=0;j<36;j++)require(a[j]>=-2&&a[j]<72);
 for(int k=0;k<ncases;k++){
  cursor *c=&ini[k];target *g=&tgt[k];
  c->state=get();c->head=get()+24;c->rem=get();g->state=get();g->head=get()+24;
  require(c->state>=0&&c->state<18&&c->rem>=0&&c->rem<64);
  require(c->head-c->rem>=0&&c->head+c->rem<64);
  board(c->b);board(g->b);
  for(int i=0;i<64;i++)c->bad+=c->b[i]!=g->b[i];
 }
 if(control)for(int i=0;i<36;i++){allow[i]=get();require(a[i]==-2?(allow[i]>=0&&allow[i]<72):allow[i]==a[i]);}
 rec(ini[0],0,0,total);
 require(!control);
 printf("failed_by_case");
 for(int i=0;i<4;i++)printf(" %llu",leaves[i]);
 printf("\nopened_at_depth");
 for(int i=0;i<9;i++)printf(" %llu",nodes[i]);
 printf("\ncalls=%llu coverage=%llu / %llu hits=%llu\n",calls,weight,total,hits);
 require(weight==total&&!hits);
 return 0;
}
