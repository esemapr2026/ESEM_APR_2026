#pragma GCC optimize(1,2,3,"Ofast","inline")
#include<bits/stdc++.h>
using namespace std;
template <typename T>
inline void read(T &x){
    x=0;
    int f=1;	
    char ch=getchar();
    while(!isdigit(ch)){
        if(ch=='-') f=-1;
        ch=getchar();
    }
    while(isdigit(ch)) x=(x<<3)+(x<<1)+(ch^48),ch=getchar();
    x*=f;
    return ;
}
template <typename T>
inline void write(T x){
    if(x<0) putchar('-'),x=-x;
    if(x>9) write(x/10);
    // ################################ Buggy Hunk Start ##############################
    putchar(x%10+'0');
    return ;
}
#define int long long
bool Mbe;
typedef long long ll;
typedef pair<int,int> PII;
    // ################################ Buggy Hunk End ################################
const int N=1e2+5;
// ################################ Buggy Hunk Start ##############################
const int mod=998244353;
int n,x,a[N],f[2][N][N*N],opt;
ll sum;
PII p[N];
#define add(x,y) x=(x+y>=mod?x+y-mod:x+y)
void solve(){
	read(n);read(x);
// ################################ Buggy Hunk End ################################
	for(int i=1;i<=n;i++) read(a[i]),sum+=a[i];
	for(int i=1;i<=n;i++) p[i]=PII(a[i],0);
	for(int i=1;i<=n;i++) p[i+n]=PII(i-1,1);
	sort(p+1,p+2*n+1,greater<PII>());
	int lim=n*(n-1)/2;
	f[opt=0][0][0]=1;
	// ################################ Buggy Hunk Start ##############################
	int cnt0=0,cnt1=0;
	for(int i=1;i<=2*n;i++){
		opt^=1;
		for(int j=0;j<=min(cnt0,cnt1);j++)
			for(int k=0;k<=lim;k++)
				f[opt][j][k]=0;
		if(!p[i].second){			
	// ################################ Buggy Hunk End ################################
			for(int j=0;j<=min(cnt0,cnt1);j++)
				for(int k=0;k<=lim;k++){
					add(f[opt][j][k],f[opt^1][j][k]);
					if(cnt1-j) add(f[opt][j+1][k+p[i].first],1ll*(cnt1-j)*f[opt^1][j][k]%mod);
				}
			++cnt0;
		}
		else{
			for(int j=0;j<=min(cnt0,cnt1);j++)
				for(int k=0;k<=lim;k++){
					add(f[opt][j][k],f[opt^1][j][k]);
					if(cnt0-j) add(f[opt][j+1][k+p[i].first],1ll*(cnt0-j)*f[opt^1][j][k]%mod);
				}
			++cnt1;
		}
	}
	int ans=0;
	for(int i=max(0ll,sum-x);i<=lim;i++) add(ans,f[opt][n][i]);
	write(ans);
	// ################################ Buggy Hunk Start ##############################
	putchar('\n');
}
bool Med;
signed main(){
	int c=1,T=1;
	while(T--) solve();
	return 0;
	// ################################ Buggy Hunk End ################################
}
