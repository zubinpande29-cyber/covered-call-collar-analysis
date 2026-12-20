"""Covered call / protective put / collar overlays on SPY. MODEL-BASED SIMULATION: options priced
with Black-Scholes from VIX (no traded option prices). Run: python run_analysis.py (after fetch.py)."""
import numpy as np, pandas as pd, json
from scipy.stats import norm
from scipy.optimize import brentq
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

# ---- ASSUMPTIONS (all stated in NOTES.md) ----
PUT_SKEW = 0.005   # +0.5 vol pt per 1% OTM on puts
CALL_SKEW = 0.003  # -0.3 vol pt per 1% OTM on calls (floor 5 vol pts)
HAIRCUT = 0.03     # 3 vol pts: sell at (vol-3), buy at (vol+3)
TC = 0.00015       # 1.5 bps per stock leg, charged (2 legs) when called away
def rd(f): return pd.read_csv(f,index_col=0,parse_dates=True)
spy=rd("spy.csv")["Adj Close"]; vix=rd("vix.csv")["Close"]/100; irx=rd("irx.csv")["Close"]/100
df=pd.concat([spy.rename("S"),vix.rename("v"),irx.rename("r")],axis=1).dropna()
df["r"]=df["r"].clip(lower=0)

def bs(S,K,T,r,v,cp):
    T=np.maximum(T,1e-9); d1=(np.log(S/K)+(r+.5*v*v)*T)/(v*np.sqrt(T)); d2=d1-v*np.sqrt(T)
    return S*norm.cdf(d1)-K*np.exp(-r*T)*norm.cdf(d2) if cp=="c" else K*np.exp(-r*T)*norm.cdf(-d2)-S*norm.cdf(-d1)
def vol_at(v,S,K,cp):
    otm=(K/S-1)*100 if cp=="c" else (1-K/S)*100
    if cp=="c": return max(v-CALL_SKEW*otm,0.05)   # OTM calls cheaper
    return max(v+PUT_SKEW*otm,0.05)                # OTM puts richer (ITM puts get discount)
def px(S,K,T,r,v0,cp,side=0):  # side -1 = we sell (bid), +1 = we buy (ask), 0 = model mid
    return bs(S,K,T,r,max(vol_at(v0,S,K,cp)+side*HAIRCUT,0.03),cp)

STRATS={"Buy&Hold":None,"CC ATM":("cc",1.0),"CC 2% OTM":("cc",1.02),"Protective Put 5%":("pp",.95),
        "Zero-cost Collar":("col",.95),"Put-Spread Collar":("psc",.95)}
def legs(name,S,T,r,v):
    """returns list of (cp,K,qty) qty +1 long / -1 short, and upfront net cash per share"""
    kind,p=STRATS[name]
    if kind=="cc": L=[("c",S*p,-1)]
    elif kind=="pp": L=[("p",S*p,1)]
    else:
        L=[("p",S*p,1)]
        if kind=="psc": L.append(("p",S*.85,-1))
        cost=sum(q*px(S,K,T,r,v,cp,q) for cp,K,q in L)   # >0 = paid (long ask / short bid)
        f=lambda K: -px(S,K,T,r,v,"c",-1)+cost
        K=brentq(f,S*1.0001,S*1.6) if f(S*1.0001)*f(S*1.6)<0 else (S*1.6 if f(S*1.0001)<0 else S*1.0001)
        L.append(("c",K,-1))
    cash=-sum(q*px(S,K,T,r,v,cp,q) for cp,K,q in L)  # q=+1 pays ask, q=-1 receives bid
    return L,cash

months=df.groupby([df.index.year,df.index.month]).head(1).index
def simulate(name):
    cap=1.0; eq=[]; mrets=[]; prem=[]; called=0; calldays=0; strikes=[]
    for i in range(len(months)-1):
        a,b=months[i],months[i+1]; seg=df.loc[a:b]; S0,v0,r0=seg.iloc[0][["S","v","r"]]
        units=cap/S0; T0=(b-a).days/365
        if STRATS[name] is None: L,cash=[],0.0
        else: L,cash=legs(name,S0,T0,r0,v0)
        ret_end=None
        for t,row in seg.iloc[:-1 if False else len(seg)].iterrows():
            Tt=(b-t).days/365
            if t==b: val=lambda cp,K:max(row.S-K,0) if cp=="c" else max(K-row.S,0)
            else: val=lambda cp,K:px(row.S,K,Tt,row.r,row.v,cp,0)
            V=units*(row.S+cash+sum(q*val(cp,K) for cp,K,q in L))
            eq.append((t,V,i))
        Vend=eq[-1][1]
        cc=[x for x in L if x[0]=="c"]
        if cc and seg.iloc[-1].S>cc[0][1]:
            called+=1; calldays+=len(seg)-1; Vend-=units*S0*2*TC
        strikes.append(cc[0][1]/S0 if cc else np.nan)
        prem.append((a.year,sum(-q*px(S0,K,T0,r0,v0,cp,q) for cp,K,q in L if q<0)/S0,cash/S0))
        mrets.append((b,Vend/cap-1)); cap=Vend
    e=pd.DataFrame(eq,columns=["t","V","m"]).drop_duplicates("t",keep="last").set_index("t")["V"]
    m=pd.Series(dict(mrets)); return e,m,prem,called,calldays,strikes
res={}
for n in STRATS: res[n]=simulate(n); print(n,"done",flush=True)
rf=df["r"].resample("ME").mean().reindex(res["Buy&Hold"][1].index,method="ffill")/12
def stats(n):
    e,m,prem,called,cd,k=res[n]; bh=res["Buy&Hold"][1]
    yrs=len(m)/12; ann=(1+m).prod()**(1/yrs)-1; vol=m.std()*np.sqrt(12)
    ex=m.values-rf.values; sh=ex.mean()/ex.std()*np.sqrt(12)
    dd=(e/e.cummax()-1).min()
    up=bh>0; dn=bh<0
    P=pd.DataFrame(prem,columns=["y","short","net"])
    return dict(ann=ann,vol=vol,sharpe=sh,maxdd=dd,worst_month=m.min(),
      upcap=m[up].mean()/bh[up].mean(),dncap=m[dn].mean()/bh[dn].mean(),
      short_prem_pct_yr=P.short.sum()/yrs,net_prem_pct_yr=P.net.sum()/yrs,
      months_called=called,called_pct_months=called/len(m),avg_call_strike=np.nanmean(k) if not np.all(np.isnan(k)) else np.nan)
S=pd.DataFrame({n:stats(n) for n in STRATS}).T
def yr(n,y): 
    m=res[n][1]; x=m[m.index.year==y]; return (1+x).prod()-1
S_y=pd.DataFrame({n:{y:yr(n,y) for y in [2008,2009,2020,2021,2022]} for n in STRATS}).T
pd.set_option("display.width",250); pd.set_option("display.float_format","{:.4f}".format)
print(S); print(S_y)
S.to_csv("summary_metrics.csv"); S_y.to_csv("calendar_year_returns.csv")
# ---- BXM sanity check via PBP ETF (^BXM history unavailable from yfinance) ----
pbp=rd("PBP.csv")["Adj Close"]; pm=pbp.reindex(pbp.index.union(months)).ffill().reindex(months).pct_change().dropna()
sim=res["CC ATM"][1]; idx=pm.index.intersection(sim.index); pm=pm[idx]; sm=sim[idx]
a=lambda x:(1+x).prod()**(12/len(x))-1
chk=dict(n_months=len(idx),start=str(idx[0].date()),pbp_ann=a(pm),sim_ann=a(sm),bh_ann=a(res["Buy&Hold"][1][idx]),
  te_ann=a(sm)-a(pm),corr=float(np.corrcoef(pm,sm)[0,1]),te_vol=float((sm-pm).std()*np.sqrt(12)),
  pbp_vol=float(pm.std()*np.sqrt(12)),sim_vol=float(sm.std()*np.sqrt(12)))
print(chk); json.dump(chk,open("bxm_check.json","w"),indent=1)
# ---- charts ----
cols=["#888","#1f77b4","#17becf","#d62728","#2ca02c","#9467bd"]
fig,ax=plt.subplots(1,2,figsize=(13,5),gridspec_kw={"width_ratios":[1.4,1]})
for (n,c) in zip(STRATS,cols): 
    e=res[n][0]; ax[0].plot(e.index,e/e.iloc[0],label=n,color=c,lw=1.6 if n=="Buy&Hold" else 1.2)
ax[0].set_yscale("log"); ax[0].set_title("Simulated equity curves (log), monthly-rolled overlays on SPY"); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
for n in ["Buy&Hold","CC ATM","Zero-cost Collar"]:
    e=res[n][0]; ax[1].plot(e.index,e/e.cummax()-1,label=n,color=dict(zip(STRATS,cols))[n],lw=1)
ax[1].set_title("Drawdown"); ax[1].legend(fontsize=8); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig("equity_curves.png",dpi=130); plt.close()
# payoff at expiry per share of SPY, S0=100, using typical premiums from median VIX
v0=df.v.median(); T=1/12; r=.02; x=np.linspace(80,120,401)
fig,axs=plt.subplots(1,2,figsize=(13,5))
for n,c in zip(list(STRATS)[1:],cols[1:]):
    L,cash=legs(n,100.,T,r,v0)
    pay=x-100+cash+sum(q*(np.maximum(x-K,0) if cp=="c" else np.maximum(K-x,0)) for cp,K,q in L)
    axs[0].plot(x,pay,label=n,color=c)
axs[0].plot(x,x-100,"--",color="#888",label="Buy&Hold"); axs[0].axhline(0,color="k",lw=.5)
axs[0].set_title(f"Expiry P&L per 100 of SPY (1M, VIX={v0*100:.1f}, incl. haircut)"); axs[0].set_xlabel("SPY at expiry"); axs[0].legend(fontsize=8); axs[0].grid(alpha=.3)
for n,c in zip(list(STRATS)[1:],cols[1:]):
    L,cash=legs(n,100.,T,r,v0); axs[1].plot(x,x-100+cash+sum(q*(np.maximum(x-K,0) if cp=="c" else np.maximum(K-x,0)) for cp,K,q in L)-(x-100),color=c,label=n)
axs[1].set_title("Overlay-only P&L (vs holding stock)"); axs[1].grid(alpha=.3); axs[1].legend(fontsize=8)
plt.tight_layout(); plt.savefig("payoff_diagrams.png",dpi=130); plt.close()
for n in list(STRATS)[1:]:
    L,cash=legs(n,100.,T,r,v0); print(n,[(cp,round(K,2),q) for cp,K,q in L],"net cash",round(cash,3))
