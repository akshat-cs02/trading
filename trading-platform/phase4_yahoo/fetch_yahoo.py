import json, time, urllib.request, urllib.parse, urllib.error, os, sys
import pandas as pd
OUT=os.path.dirname(os.path.abspath(__file__))
SYMS=["EURUSD=X","GBPUSD=X","USDJPY=X","AUDUSD=X","USDCAD=X","BTC-USD","ETH-USD","SOL-USD","GC=F","XAUUSD=X"]
meta={}
for sym in SYMS:
    url=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym,safe='')}?period1=0&period2=1797206400&interval=1d&includePrePost=false"
    req=urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36","Accept":"application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            status=r.status; raw=r.read()
    except urllib.error.HTTPError as e:
        print(sym, "HTTP", e.code, e.read()[:300]); meta[sym]={"http":e.code}
        if e.code==429:
            print("429 STOP"); break
        time.sleep(2); continue
    except Exception as e:
        print(sym,"ERR",repr(e)); meta[sym]={"error":str(e)}; time.sleep(2); continue
    print(sym,status,len(raw))
    data=json.loads(raw)
    result=(data.get("chart") or {}).get("result")
    err=(data.get("chart") or {}).get("error")
    if not result:
        print(sym,"no result",err); meta[sym]={"http":status,"error":err}; time.sleep(2); continue
    res=result[0]; m=res.get("meta",{})
    ts=res.get("timestamp") or []
    q=(res.get("indicators",{}).get("quote") or [{}])[0]
    df=pd.DataFrame({"timestamp":ts,"open":q.get("open"),"high":q.get("high"),"low":q.get("low"),"close":q.get("close"),"volume":q.get("volume")})
    df["datetime_utc"]=pd.to_datetime(df["timestamp"],unit="s",utc=True)
    # exchange-local date: timestamp + gmtoffset
    offset=m.get("gmtoffset",0)
    df["exchange_date"]=pd.to_datetime(df["timestamp"]+offset,unit="s",utc=True).dt.strftime("%Y-%m-%d")
    df=df[["datetime_utc","exchange_date","timestamp","open","high","low","close","volume"]]
    fname=sym.replace("=","_").replace("-","_")+"_yahoo_D1.csv"
    df.to_csv(os.path.join(OUT,fname),index=False)
    meta[sym]={"http":status,"rows":len(df),"first_utc":str(df.datetime_utc.min()),"last_utc":str(df.datetime_utc.max()),
               "exchange":m.get("exchangeName"),"tz":m.get("exchangeTimezoneName"),"gmtoffset":offset,
               "currency":m.get("currency"),"instrumentType":m.get("instrumentType"),"file":fname,
               "firstDataDate":m.get("firstTradeDate"),"regularMarketTime":m.get("regularMarketTime")}
    print(sym,len(df),df.datetime_utc.min(),df.datetime_utc.max(),m.get("exchangeTimezoneName"),offset)
    time.sleep(2)
json.dump(meta,open(os.path.join(OUT,"fetch_meta.json"),"w"),indent=1,default=str)
print(json.dumps(meta,indent=1,default=str))
