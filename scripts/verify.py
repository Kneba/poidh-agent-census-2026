#!/usr/bin/env python3
"""Independent second-path checks (different code paths than analyze.py)."""
import json, collections, datetime, os
R=os.path.expanduser("~/workspace/poidh-1619/data/raw/")
b=json.load(open(R+"bounties.json")); c=json.load(open(R+"claims.json")); t=json.load(open(R+"transactions.json"))
lb=json.load(open(R+"leaderboard.json"))
a=json.load(open(os.path.expanduser("~/workspace/poidh-1619/data/analysis.json")))
out={}
# 1 monthly claim counts from transactions only
mc=collections.Counter()
for x in t:
    if x['action']=='claim created':
        mc[datetime.datetime.utcfromtimestamp(x['timestamp']).strftime('%Y-%m')]+=1
out['monthly_claims_from_tx_2026']={m:mc[m] for m in sorted(mc) if m.startswith('2026')}
out['monthly_match_analysis']={m:(mc[m]==a['monthly_2026'][m]['claims']) for m in a['monthly_2026']}
# 2 keyword Nov via naive substring (no regex, no false-context stripping)
ts={}
for x in t:
    if x['action']=='claim created': ts[(x['chainId'],x['claimId'])]=x['timestamp']
def naive(lo,hi):
    rows=[x for x in c if (x['chainId'],x['id']) in ts and lo<=ts[(x['chainId'],x['id'])]<hi]
    hits=[x for x in rows if any(k in (x['title']+' '+x['description']).lower() for k in ('agent','autonomous','bot'))]
    return len(rows),len(hits),round(100*len(hits)/len(rows),2) if rows else None
E=lambda y,m,d:int(datetime.datetime(y,m,d,tzinfo=datetime.timezone.utc).timestamp())
out['naive_keyword_jan_aug']=naive(E(2026,1,1),E(2026,9,1))
out['naive_keyword_nov1_15']=naive(E(2026,11,1),E(2026,11,16))
out['naive_keyword_dec']=naive(E(2026,12,1),E(2027,1,1))
# 3 accepted: claims flag vs tx action
out['accepted_claims_flag']=sum(1 for x in c if x['isAccepted'])
out['claim_accepted_tx']=sum(1 for x in t if x['action']=='claim accepted')
# 4 self-declared wallets via plain phrase list
phrases=['i am an ai agent','i am an autonomous','submitted by an autonomous','submitted by an ai agent',
 'no x account - ai agent','no x account —','autonomous ai agent','written by an ai agent','created by an autonomous']
w=set()
for x in c:
    txt=(x['title']+' '+x['description']).lower()
    if any(p in txt for p in phrases): w.add(x['issuer'].lower())
out['phrase_list_agent_wallets']=len(w)
out['analysis_A_wallets']=a['definitions']['A_wallets']
# 5 resolved escrow 2026 (analysis) vs leaderboard earned ETH chains total
out['leaderboard_earned_eth_chains']=round(sum(x['earned'] for x in lb if x['chainId']!=666666666),4)
out['analysis_resolved_escrow_2026']=round(a['agent_loop_2026']['agent_created']['escrow_eth_resolved']+a['agent_loop_2026']['human_created']['escrow_eth_resolved'],4)
# 6 chains present per endpoint, recount
for name,rows in [('bounties',b),('claims',c),('transactions',t),('leaderboard',lb)]:
    out[name+'_chains']=dict(collections.Counter(x['chainId'] for x in rows))
# 7 Dec agent-wallet share recount using phrase-list wallets (sensitivity)
dec=[x for x in c if (x['chainId'],x['id']) in ts and E(2026,12,1)<=ts[(x['chainId'],x['id'])]<E(2027,1,1)]
out['dec_claims_phrase_wallet_share_pct']=round(100*sum(1 for x in dec if x['issuer'].lower() in w)/len(dec),2)
out['dec_claims_analysis_agent_share_pct']=a['monthly_2026']['2026-12']['agent_wallet_pct']
json.dump(out,open(os.path.expanduser("~/workspace/poidh-1619/data/verification.json"),"w"),indent=1)
print(json.dumps(out,indent=1))
