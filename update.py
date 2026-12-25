#!/usr/bin/env python3
"""台股看盤儀表板資料更新：Yahoo Finance 公開日線 -> data.json
訊號定義（與盤後追蹤頁一致方向）：
- 趨勢雙確認：均線5/20 多頭 + 收盤突破前20日高點進場持有，收盤跌破 MA20 出場（狀態機）
- 投票5票：均線5/20、突破持有中、EMA20/50、RSI超賣(<35)、布林下軌附近；>=3票偏多
抓不到的股票標 error，不造假。"""
import json, urllib.request, datetime, os, statistics

STOCKS = [
 ("6147","頎邦","otc"),("2330","台積電","tse"),("4174","浩鼎","otc"),
 ("3596","智易","tse"),("2379","瑞昱","tse"),("9939","宏全","tse"),
 ("6614","資拓宏宇","tse"),("7750","新代","tse"),("6919","康霈*","tse"),
 ("7765","中華資安","tse"),("6199","天品","otc"),("8272","全景軟體","otc"),
 ("3685","元創精密","otc"),("3260","威剛","tse"),("00406A","00406A","tse"),
]

def fetch(symbol, rng="1y"):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range={rng}&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        d = json.load(r)
    res = d["chart"]["result"][0]
    ts, q = res["timestamp"], res["indicators"]["quote"][0]
    rows = []
    for i,t in enumerate(ts):
        c = q["close"][i]
        if c is None: continue
        rows.append({"date": datetime.datetime.fromtimestamp(t, datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d"),
                     "close": round(c,2), "volume": q["volume"][i] or 0})
    return rows

def sma(v,n): return round(statistics.mean(v[-n:]),2) if len(v)>=n else None
def ema_series(v,n):
    k=2/(n+1); e=v[0]; out=[e]
    for x in v[1:]: e=x*k+e*(1-k); out.append(e)
    return out
def rsi(v,n=14):
    if len(v)<=n: return None
    gains=[max(v[i]-v[i-1],0) for i in range(1,len(v))]
    losses=[max(v[i-1]-v[i],0) for i in range(1,len(v))]
    ag,al=statistics.mean(gains[-n:]),statistics.mean(losses[-n:])
    return round(100-100/(1+ag/al),1) if al else 100.0

def dual_state(closes):
    """雙確認狀態機：MA5>MA20 且突破前20高進場；收盤<MA20出場。回傳狀態與買賣點索引"""
    hold=False; since=None; signals=[]
    for i in range(20,len(closes)):
        ma5=statistics.mean(closes[i-4:i+1]); ma20=statistics.mean(closes[i-19:i+1])
        if not hold and ma5>ma20 and closes[i]>max(closes[i-20:i]):
            hold=True; since=i; signals.append({"i":i,"type":"buy"})
        elif hold and closes[i]<ma20:
            hold=False; since=None; signals.append({"i":i,"type":"sell"})
    return hold, since, signals

def ma_series(closes,n):
    return [round(statistics.mean(closes[i-n+1:i+1]),2) if i>=n-1 else None for i in range(len(closes))]

def analyze(code,name,market):
    sym = code + (".TWO" if market=="otc" else ".TW")
    try: rows = fetch(sym)
    except Exception:
        try: rows = fetch(code + (".TW" if market=="otc" else ".TWO"))
        except Exception as e:
            return {"code":code,"name":name,"market":market,"error":f"抓取失敗:{e}"}
    closes=[r["close"] for r in rows]; vols=[r["volume"] for r in rows]
    ma5,ma20,ma60 = sma(closes,5),sma(closes,20),sma(closes,60)
    e20,e50 = ema_series(closes,20)[-1], ema_series(closes,50)[-1]
    hold,since,signals = dual_state(closes)
    start = max(0, len(rows)-120)
    chart = {"dates":[r["date"] for r in rows[start:]],
             "closes":closes[start:],
             "ma5":ma_series(closes,5)[start:],
             "ma20":ma_series(closes,20)[start:],
             "signals":[{"date":rows[s["i"]]["date"],"price":closes[s["i"]],"type":s["type"]}
                        for s in signals if s["i"]>=start]}
    r = rsi(closes)
    sd = statistics.pstdev(closes[-20:]); lower = ma20-2*sd
    votes = {"均線5/20": ma5>ma20, "突破持有": hold, "EMA20/50": e20>e50,
             "RSI超賣": (r is not None and r<35), "布林下軌": closes[-1]<=lower*1.02}
    vc = sum(votes.values())
    trend = "多頭" if (ma5>ma20>ma60) else ("空頭" if (ma5<ma20<ma60) else "盤整")
    if hold and vc>=3: hint="持有（雙確認+投票≥3），跌破MA20出場"
    elif hold: hint="持有中但投票偏弱，留意跌破MA20"
    elif vc>=3: hint="偏多觀察，等突破20日高確認進場"
    elif trend=="空頭": hint="空頭趨勢，避開／出場"
    else: hint="空手觀察"
    return {"code":code,"name":name,"market":market,"date":rows[-1]["date"],
      "close":closes[-1],"changePct":round((closes[-1]/closes[-2]-1)*100,2),
      "volumeLots":round(vols[-1]/1000),"ma5":ma5,"ma20":ma20,"ma60":ma60,
      "prior20High":max(closes[-21:-1]),"high60":max(closes[-60:]),"low60":min(closes[-60:]),
      "rsi":r,"trend":trend,"dualConfirm":hold,
      "holdSince":rows[since]["date"] if since else None,
      "votes":votes,"voteCount":vc,"hint":hint,"chart":chart,
      "closes90":[r["close"] for r in rows[-90:]]}

def index_block():
    rows = fetch("%5ETWII","1y"); closes=[r["close"] for r in rows]; vols=[r["volume"] for r in rows]
    ma5,ma20,ma60=sma(closes,5),sma(closes,20),sma(closes,60)
    hi60,lo60=max(closes[-60:]),min(closes[-60:])
    vol_ratio=round(vols[-1]/statistics.mean(vols[-20:]),2) if statistics.mean(vols[-20:]) else None
    if ma5>ma20>ma60: trend,verdict="多頭排列","偏多：均線多頭，順勢操作、回檔不破MA20續抱"
    elif ma5<ma20<ma60: trend,verdict="空頭排列","偏空：均線空頭，保守避開，選擇權留意賣權方向"
    else: trend,verdict="盤整","中性：均線糾結，等突破60日高/低再定方向"
    return {"name":"加權指數","date":rows[-1]["date"],"close":closes[-1],
      "change":round(closes[-1]-closes[-2],2),"changePct":round((closes[-1]/closes[-2]-1)*100,2),
      "ma5":ma5,"ma20":ma20,"ma60":ma60,"high60":hi60,"low60":lo60,
      "nearHigh60":closes[-1]>=hi60*0.99,"nearLow60":closes[-1]<=lo60*1.01,
      "volRatio20":vol_ratio,"trend":trend,"verdict":verdict,
      "closes90":[r["close"] for r in rows[-90:]]}

if __name__=="__main__":
    now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    data={"updatedAt":now.strftime("%Y-%m-%d %H:%M"),"source":"Yahoo Finance 公開日線",
          "index":index_block(),"stocks":[analyze(*s) for s in STOCKS]}
    out=os.path.join(os.path.dirname(os.path.abspath(__file__)),"data.json")
    with open(out,"w",encoding="utf-8") as f: json.dump(data,f,ensure_ascii=False,indent=1)
    print("OK",data["updatedAt"],"index",data["index"]["date"],data["index"]["close"],
          "stocks",sum(1 for s in data["stocks"] if "error" not in s),"/",len(data["stocks"]))
