#include<bits/stdc++.h>
#define int long long
using namespace std;
const int QAQ=110,mo=998244353;
// ################################ Buggy Hunk Start ##############################
int n,a[QAQ],b[QAQ];
struct xxx {int op,x;} c[QAQ];
// ################################ Buggy Hunk End ################################
bool cmp(xxx a,xxx b) {return a.x>b.x;}
// ################################ Buggy Hunk Start ##############################
int qz0[QAQ],qz1[QAQ];
// ################################ Buggy Hunk End ################################
int ksm(int x,int k)
{
	int da=1;
	for(;k;k>>=1,x=x*x%mo) if(k&1) da=da*x%mo;
	return da;
}
// ################################ Buggy Hunk Start ##############################
int x,f[QAQ*2][QAQ*QAQ],g[QAQ*2][QAQ*QAQ];
// ################################ Buggy Hunk End ################################
signed main()
{
	cin>>n>>x;
	// ################################ Buggy Hunk Start ##############################
	int sum=0;
	for(int i=1;i<=n;i++) cin>>a[i],x-=a[i],a[i]=min(a[i],n),c[i]={0,a[i]};
	// ################################ Buggy Hunk End ################################
	for(int i=1;i<=n;i++) c[n+i]={1,i-1};
	sort(c+1,c+n*2+1,cmp);
	for(int i=1;i<=2*n;i++)
	{
		qz0[i]=qz0[i-1],qz1[i]=qz1[i-1];
		if(c[i].op==0) qz0[i]++;
		else qz1[i]++;
	}
	f[0][0]=1;
	for(int i=1;i<=2*n;i++)
	{
		for(int j=0;j<=n;j++)
			for(int s=0;s<=n*n;s++)
			{
				// ################################ Buggy Hunk Start ##############################
				g[j][s]=(g[j][s]+f[j][s]);
				// ################################ Buggy Hunk End ################################
				if(s>=c[i].x)
				{
					// ################################ Buggy Hunk Start ##############################
					if(c[i].op==0) g[j][s]+=f[j-1][s-c[i].x]*(qz1[i]-(j-1))%mo;
					else g[j][s]+=f[j-1][s-c[i].x]*(qz0[i]-(j-1))%mo;
					// ################################ Buggy Hunk End ################################
				}
				// ################################ Buggy Hunk Start ##############################
				g[j][s]%=mo;
				// ################################ Buggy Hunk End ################################
			}
		for(int j=0;j<=n;j++)
			for(int s=0;s<=n*n;s++)
				f[j][s]=g[j][s],g[j][s]=0;
	}
	int ans=0;
	for(int i=max(-x,0ll);i<=n*n;i++) ans=(ans+f[n][i])%mo;
	cout<<ans;
	return 0;
}
