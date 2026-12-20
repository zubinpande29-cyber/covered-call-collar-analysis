import yfinance as yf, time
for t,f in [("SPY","spy.csv"),("^VIX","vix.csv"),("^BXM","bxm.csv")]:
    for i in range(2):
        d=yf.download(t,start="2007-01-01",auto_adjust=False,progress=False)
        if len(d)>1000: break
        time.sleep(2)
    d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns]
    d.to_csv(f); print(t,len(d),d.index[0],d.index[-1])
