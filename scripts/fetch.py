#!/usr/bin/env python3
import json, time, urllib.request, urllib.error, os, sys
BASE="https://indexer.poidh.xyz/api/v1"
OUT=os.path.expanduser("~/workspace/poidh-1619/data/raw")
os.makedirs(OUT, exist_ok=True)
ENDPOINTS=["bounties","claims","transactions","participations","leaderboard","users","votes"]
for ep in ENDPOINTS:
    path=os.path.join(OUT, ep+".json")
    if os.path.exists(path):
        print(ep,"exists, skip"); continue
    rows=[]; offset=0
    while True:
        url=f"{BASE}/{ep}?limit=100&offset={offset}"
        for attempt in range(4):
            try:
                req=urllib.request.Request(url, headers={"User-Agent":"poidh-1619-analysis/1.0"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    batch=json.load(r)
                break
            except urllib.error.HTTPError as e:
                if e.code==429:
                    print("429 HARD STOP", ep, offset); 
                    json.dump(rows, open(path+".partial","w"))
                    sys.exit(2)
                print(ep,offset,"HTTP",e.code,"retry",attempt); time.sleep(2*(attempt+1))
            except Exception as e:
                print(ep,offset,"ERR",e,"retry",attempt); time.sleep(2*(attempt+1))
        else:
            print("FAILED",ep,offset); json.dump(rows, open(path+".partial","w")); sys.exit(1)
        if not isinstance(batch,list):
            print(ep,"non-list",str(batch)[:500]); break
        rows.extend(batch)
        if offset%2000==0: print(ep,offset,len(rows),flush=True)
        if len(batch)<100: break
        offset+=100
        time.sleep(0.12)
    json.dump(rows, open(path,"w"))
    print(ep,"DONE",len(rows),flush=True)
print("ALL DONE")
