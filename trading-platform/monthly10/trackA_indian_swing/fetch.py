import urllib.request, urllib.error, json, time, os, csv
DIR=os.path.expanduser("~/workspace/trading-platform/monthly10/trackA_indian_swing/data")
os.makedirs(DIR,exist_ok=True)
TICKERS="RELIANCE TCS HDFCBANK INFY ICICIBANK HINDUNILVR ITC SBIN BHARTIARTL KOTAKBANK LT AXISBANK ASIANPAINT MARUTI TITAN SUNPHARMA ULTRACEMCO BAJFINANCE WIPRO HCLTECH NESTLEIND ONGC NTPC POWERGRID TATAMOTORS TATASTEEL ADANIENT ADANIPORTS COALINDIA JSWSTEEL TECHM INDUSINDBK BAJAJFINSV HEROMOTOCO EICHERMOT GRASIM DRREDDY CIPLA APOLLOHOSP BRITANNIA DIVISLAB HDFCLIFE SBILIFE BPCL TATACONSUM LTIM SHRIRAMFIN TRENT BEL".split()
ALL=[t+".NS" for t in TICKERS]+["^NSEI"]
P1=1420070400; P2=1797120000
for sym in ALL:
    fn=os.path.join(DIR,sym.replace("^","")+".csv")
    if os.path.exists(fn) and os.path.getsize(fn)>10000:
        print(sym,"cached"); continue
    url=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?period1={P1}&period2={P2}&interval=1d&events=div,splits"
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"})
    try:
        with urllib.request.urlopen(req,timeout=30) as r:
            data=json.load(r)
    except urllib.error.HTTPError as e:
        print(sym,"HTTP",e.code)
        if e.code==429:
            print("STOP 429"); break
        time.sleep(1); continue
    except Exception as e:
        print(sym,"ERR",e); time.sleep(1); continue
    try:
        res=data["chart"]["result"][0]
        ts=res["timestamp"]; q=res["indicators"]["quote"][0]
        adj=None
        if "adjclose" in res["indicators"]:
            adj=res["indicators"]["adjclose"][0]["adjclose"]
        rows=0
        with open(fn,"w",newline="") as f:
            w=csv.writer(f); w.writerow(["date","open","high","low","close","adjclose","volume"])
            for i,t in enumerate(ts):
                if q["close"][i] is None: continue
                import datetime
                d=datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d")
                w.writerow([d,q["open"][i],q["high"][i],q["low"][i],q["close"][i], adj[i] if adj else q["close"][i], q["volume"][i]])
                rows+=1
        print(sym,rows)
    except Exception as e:
        print(sym,"PARSE ERR",e, str(data)[:300])
    time.sleep(0.7)
print("done", len(os.listdir(DIR)))
