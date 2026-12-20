#!/usr/bin/env python3
"""Poidh bounty 1619 analysis. Stdlib only. Reads data/raw/*.json -> data/analysis.json + FINDINGS.md"""
import json, re, os, collections, statistics, datetime, math
ROOT=os.path.expanduser("~/workspace/poidh-1619")
RAW=os.path.join(ROOT,"data/raw")
def load(n):
    p=os.path.join(RAW,n+".json")
    return json.load(open(p)) if os.path.exists(p) else []
bounties=load("bounties"); claims=load("claims"); txs=load("transactions")
parts=load("participations"); leaders=load("leaderboard"); users=load("users"); votes=load("votes")
CHAINS={1:"Mainnet",8453:"Base",42161:"Arbitrum",666666666:"Degen"}
def dt(ts): return datetime.datetime.fromtimestamp(ts,datetime.timezone.utc)
def ym(ts): return dt(ts).strftime("%Y-%m")
def pct(a,b): return round(100*a/b,2) if b else None
def med(xs): return statistics.median(xs) if xs else None
def quant(xs,q):
    if not xs: return None
    xs=sorted(xs); i=min(len(xs)-1,max(0,int(q*len(xs)))); return xs[i]
def gini(xs):
    xs=sorted([x for x in xs if x>0])
    if not xs: return None
    n=len(xs); s=sum(xs)
    return round((2*sum((i+1)*x for i,x in enumerate(xs)))/(n*s)-(n+1)/n,4)

# ---------- timestamps for claims ----------
claim_ts={}  # (chain,claimId)->ts earliest 'claim created'
tx_actions=collections.Counter()
for t in txs:
    tx_actions[t['action']]+=1
    if t['action']=='claim created' and t.get('claimId') is not None:
        k=(t['chainId'],t['claimId'])
        if k not in claim_ts or t['timestamp']<claim_ts[k]: claim_ts[k]=t['timestamp']
for c in claims:
    c['_ts']=claim_ts.get((c['chainId'],c['id']))
    c['_issuer']=c['issuer'].lower()
for b in bounties:
    b['_issuer']=b['issuer'].lower(); b['_eth']=int(b['amount'])/1e18
bounty_by={(b['chainId'],b['id']):b for b in bounties}

# ---------- Layer A definitions ----------
FALSE_AGENT=re.compile(r'\b(real estate|travel|insurance|sales|secret|free|talent|booking|estate) agents?\b',re.I)
KW=re.compile(r'\b(ai[ -]?agents?|agents?|autonomous|bots?)\b',re.I)
SELF=re.compile(r"(\b(i am|i'm|this is|we are|we're)\b[^.\n]{0,40}\b(ai[ -]?agent|autonomous( ai)?( agent)?|bot)\b|\b(submitted|created|built|written|made|posted|claimed) by\b[^.\n]{0,40}\b(ai[ -]?agent|autonomous|bot)\b|\bautonomous (ai )?(agent|entry|submission|claim|wallet)\b|\bno x account\b[^.\n]{0,40}\b(ai|agent|autonomous)\b|\bai agent (entry|submission|claim|wallet)\b)",re.I)
URLDEV=re.compile(r'(github\.com|github\.io|vercel\.app|netlify\.app|gitlab\.com|replit\.(dev|app)|huggingface\.co|pages\.dev)',re.I)
def text(x): return (x.get('title') or '')+"\n"+(x.get('description') or '')
def flags(x):
    t=text(x)
    # strip false-agent phrases before keyword test
    t_clean=FALSE_AGENT.sub('',t)
    kw=bool(KW.search(t_clean))
    selfd=False
    for m in SELF.finditer(t_clean):
        ctx=t_clean[max(0,m.start()-60):m.end()+30].lower()
        if 'help from' in ctx or 'with help' in ctx or 'assisted' in ctx or 'helped' in ctx:
            continue  # human using AI tool, disclosed as help
        if t_clean[max(0,m.start()-1):m.start()] in ('"',"'",'“'):
            continue  # quoted phrase in an analysis entry, not self-ID
        if m.group(0).lower().startswith('ai agent wallet') and m.start() < len(x.get('title') or ''):
            continue  # bounty-topic title echoed as claim title
        selfd=True; break
    url=bool(URLDEV.search(t))
    return {'kw':kw,'self':selfd,'url':url,
            'kwurl': kw and url,
            # Layer A primary (claim-level): explicit self-declaration only.
            # kw+url alone is topic-contaminated (humans entering agent-topic bounties
            # with a repo link; bounty creators writing ABOUT agents) -> tier-2 only.
            'A': selfd,
            # keyword-only mention (November-winner comparable)
            'A_kw': kw}
for c in claims: c['_f']=flags(c)
for b in bounties: b['_f']=flags(b)

# false-positive audit sample counts
fp_agent_context=sum(1 for c in claims if FALSE_AGENT.search(text(c)))

# ---------- Layer B machine cadence ----------
# Per wallet (all chains pooled, claim timestamps): intervals between consecutive claims.
by_wallet=collections.defaultdict(list)
for c in claims:
    if c['_ts']: by_wallet[c['_issuer']].append(c['_ts'])
for w in by_wallet: by_wallet[w].sort()
intervals_all=[]
wallet_stats={}
for w,ts in by_wallet.items():
    iv=[(ts[i+1]-ts[i])/60 for i in range(len(ts)-1)]  # minutes
    intervals_all+=iv
    wallet_stats[w]={'n_claims_ts':len(ts),'first':ts[0],'last':ts[-1],
        'median_interval_min':med(iv),
        'burst_share': (sum(1 for x in iv if x<5)/len(iv)) if iv else None,
        'hours':collections.Counter(dt(t).hour for t in ts)}
# Thresholds from distribution: report percentiles first, then define B.
# B: >=8 timestamped claims AND (median interval <=60min OR >=30% intervals <5min)
B_wallets=set()
for w,s in wallet_stats.items():
    if s['n_claims_ts']>=8 and ((s['median_interval_min'] is not None and s['median_interval_min']<=60)
                                or (s['burst_share'] or 0)>=0.30):
        B_wallets.add(w)

A_wallets=set(c['_issuer'] for c in claims if c['_f']['A'])
# Tier-2 probable: >=2 keyword+dev-URL claims, never self-declared
_kwurl_counts=collections.Counter(c['_issuer'] for c in claims if c['_f']['kwurl'])
tier2_wallets={w for w,n in _kwurl_counts.items() if n>=2} - A_wallets
Akw_wallets=set(c['_issuer'] for c in claims if c['_f']['A_kw']) | set(b['_issuer'] for b in bounties if b['_f']['A_kw'])
AB_wallets=A_wallets|B_wallets
def is_agent(w): return w in A_wallets
def is_agentAB(w): return w in AB_wallets

claims_ts=[c for c in claims if c['_ts']]
claims_2026=[c for c in claims_ts if dt(c['_ts']).year==2026]
bounties_2026=[b for b in bounties if dt(b['createdAt']).year==2026]
MONTHS=[f"2026-{m:02d}" for m in range(1,13)]

out={}
out['meta']={
 'generated_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'counts':{'bounties':len(bounties),'claims':len(claims),'transactions':len(txs),
   'participations':len(parts),'leaderboard':len(leaders),'users':len(users),'votes':len(votes)},
 'chains_bounties':{CHAINS.get(k,k):v for k,v in collections.Counter(b['chainId'] for b in bounties).items()},
 'chains_claims':{CHAINS.get(k,k):v for k,v in collections.Counter(c['chainId'] for c in claims).items()},
 'chains_transactions':{CHAINS.get(k,k):v for k,v in collections.Counter(t['chainId'] for t in txs).items()},
 'chains_leaderboard':{CHAINS.get(k,k):v for k,v in collections.Counter(l['chainId'] for l in leaders).items()},
 'bounty_date_range':[dt(min(b['createdAt'] for b in bounties)).isoformat(),dt(max(b['createdAt'] for b in bounties)).isoformat()],
 'claim_ts_coverage':{'with_ts':len(claims_ts),'total':len(claims),'pct':pct(len(claims_ts),len(claims))},
 'claim_date_range':[dt(min(c['_ts'] for c in claims_ts)).isoformat(),dt(max(c['_ts'] for c in claims_ts)).isoformat()] if claims_ts else None,
 'tx_actions':dict(tx_actions),
 'false_agent_context_claims':fp_agent_context,
 'degen_users_nonzero_withdrawal':sum(1 for u in users if u.get('withdrawalAmountDegen')),
 'note_key':'bounty/claim key = (chainId,id); onChainId resets at v2 redeploy (Base id 986 = onChainId 0, 2026-01-20)',
}
out['definitions']={
 'A_primary':'explicit self-declaration regex in claim text (I am an AI agent / submitted by an autonomous agent / autonomous AI entry / no X account-AI agent / AI agent entry...), false-agent contexts stripped. Wallet agent = >=1 such claim. Bounty text alone never labels creator (topic contamination).',
 'tier2_probable':'wallet with >=2 keyword+dev-URL claims and no self-declaration',
 'tier2_wallets':len(tier2_wallets),
 'A_kw':'any agent/autonomous/bot keyword (false contexts stripped) - November comparable',
 'B_cadence':'wallet >=8 timestamped claims AND (median inter-claim interval <=60min OR >=30% intervals <5min)',
 'interval_minutes_percentiles_all_wallets':{str(q):quant(intervals_all,q) for q in (0.1,0.25,0.5,0.75,0.9)},
 'A_wallets':len(A_wallets),'A_kw_wallets':len(Akw_wallets),'B_wallets':len(B_wallets),
 'AB_wallets':len(AB_wallets),'B_only_wallets':len(B_wallets-A_wallets),
 'A_claims_all_time':sum(1 for c in claims if c['_f']['A']),
 'A_kw_claims_all_time':sum(1 for c in claims if c['_f']['A_kw']),
 'self_claims_all_time':sum(1 for c in claims if c['_f']['self']),
 'kw_and_url_claims':sum(1 for c in claims if c['_f']['kw'] and c['_f']['url']),
 'url_only_claims':sum(1 for c in claims if c['_f']['url'] and not c['_f']['kw']),
}

# ---------- 7. monthly trend 2026 + 8. November verification ----------
monthly={}
for m in MONTHS:
    cs=[c for c in claims_2026 if ym(c['_ts'])==m]
    if not cs: continue
    monthly[m]={
      'claims':len(cs),
      'A_claims':sum(1 for c in cs if c['_f']['A']),'A_pct':pct(sum(1 for c in cs if c['_f']['A']),len(cs)),
      'Akw_claims':sum(1 for c in cs if c['_f']['A_kw']),'Akw_pct':pct(sum(1 for c in cs if c['_f']['A_kw']),len(cs)),
      'agent_wallet_claims':sum(1 for c in cs if is_agent(c['_issuer'])),
      'agent_wallet_pct':pct(sum(1 for c in cs if is_agent(c['_issuer'])),len(cs)),
      'AB_wallet_claims':sum(1 for c in cs if is_agentAB(c['_issuer'])),
      'AB_wallet_pct':pct(sum(1 for c in cs if is_agentAB(c['_issuer'])),len(cs)),
      'bounties':sum(1 for b in bounties_2026 if ym(b['createdAt'])==m),
      'unique_claim_wallets':len(set(c['_issuer'] for c in cs)),
    }
out['monthly_2026']=monthly
# Jan-Aug vs Nov 1-15 keyword
def window(a,b_):
    cs=[c for c in claims_ts if a<=c['_ts']<b_]
    return {'claims':len(cs),'Akw':sum(1 for c in cs if c['_f']['A_kw']),
            'Akw_pct':pct(sum(1 for c in cs if c['_f']['A_kw']),len(cs)),
            'A':sum(1 for c in cs if c['_f']['A']),'A_pct':pct(sum(1 for c in cs if c['_f']['A']),len(cs)),
            'agent_wallet_pct':pct(sum(1 for c in cs if is_agent(c['_issuer'])),len(cs))}
def epoch(y,m,d): return int(datetime.datetime(y,m,d,tzinfo=datetime.timezone.utc).timestamp())
out['november_check']={
 'jan_aug_2026':window(epoch(2026,1,1),epoch(2026,9,1)),
 'nov_1_15_2026':window(epoch(2026,11,1),epoch(2026,11,16)),
 'nov_full':window(epoch(2026,11,1),epoch(2026,12,1)),
 'dec_to_date':window(epoch(2026,12,1),epoch(2027,1,1)),
 'sep_oct':window(epoch(2026,9,1),epoch(2026,11,1)),
 'claim_older_years':{str(y):window(epoch(y,1,1),epoch(y+1,1,1)) for y in (2024,2025)},
}

# ---------- 1. Agent as bounty creator + agent->agent loop ----------
# Winner = accepted claim issuer. Payout approx = bounty amount (escrow) if accepted exists.
# Multiplayer: amount is pool; still use as escrow. Note in findings.
def bounty_winner_wallets(b):
    return [c['_issuer'] for c in claims if c['chainId']==b['chainId'] and c['bountyId']==b['id'] and c['isAccepted']]
# precompute accepted by bounty
acc_by=collections.defaultdict(list)
for c in claims:
    if c['isAccepted']: acc_by[(c['chainId'],c['bountyId'])].append(c)
creator={}
for m in MONTHS:
    bs=[b for b in bounties_2026 if ym(b['createdAt'])==m]
    if not bs: continue
    ab=[b for b in bs if is_agent(b['_issuer'])]
    creator[m]={'bounties':len(bs),'agent_bounties':len(ab),'agent_bounty_pct':pct(len(ab),len(bs)),
      'escrow_eth_all':round(sum(b['_eth'] for b in bs),4),
      'escrow_eth_agent':round(sum(b['_eth'] for b in ab),4),
      'escrow_agent_share_pct':pct(sum(b['_eth'] for b in ab),sum(b['_eth'] for b in bs))}
out['agent_bounty_creator_monthly']=creator
def loop_stats(bs,label):
    resolved=[b for b in bs if acc_by.get((b['chainId'],b['id']))]
    esc=sum(b['_eth'] for b in resolved)
    # split escrow equally among accepted claims if >1
    to_agent=0.0; wins_agent=0; wins=0
    for b in resolved:
        acc=acc_by[(b['chainId'],b['id'])]
        for c in acc:
            wins+=1
            share=b['_eth']/len(acc)
            if is_agent(c['_issuer']): to_agent+=share; wins_agent+=1
    return {'label':label,'bounties':len(bs),'resolved_with_winner':len(resolved),
      'escrow_eth_resolved':round(esc,4),'escrow_to_agent_eth':round(to_agent,4),
      'escrow_to_agent_pct':pct(to_agent,esc),'winning_claims':wins,'winning_claims_agent':wins_agent,
      'winning_claims_agent_pct':pct(wins_agent,wins)}
out['agent_loop_2026']={
 'agent_created':loop_stats([b for b in bounties_2026 if is_agent(b['_issuer'])],'agent-created'),
 'human_created':loop_stats([b for b in bounties_2026 if not is_agent(b['_issuer'])],'human-created'),
 'all_time_agent_created':loop_stats([b for b in bounties if is_agent(b['_issuer'])],'agent-created all-time'),
 'top_agent_creators':collections.Counter(b['_issuer'] for b in bounties_2026 if is_agent(b['_issuer'])).most_common(10),
}

# ---------- 2. Earnings concentration (ETH chains only; all present chains are ETH) ----------
# Payout per winning claim = bounty amount / n_accepted. 2026 bounties only + all-time.
def earnings(bs):
    per=collections.defaultdict(float); per_h=collections.defaultdict(float)
    payouts_a=[]; payouts_h=[]
    for b in bs:
        acc=acc_by.get((b['chainId'],b['id']),[])
        if not acc: continue
        share=b['_eth']/len(acc)
        for c in acc:
            if is_agent(c['_issuer']): per[c['_issuer']]+=share; payouts_a.append(share)
            else: per_h[c['_issuer']]+=share; payouts_h.append(share)
    def summ(per,payouts):
        vals=sorted(per.values(),reverse=True); tot=sum(vals)
        return {'wallets':len(vals),'total_eth':round(tot,4),'median_wallet_eth':round(med(vals),5) if vals else None,
          'top1_share_pct':pct(vals[0],tot) if vals else None,
          'top10_share_pct':pct(sum(vals[:10]),tot) if vals else None,
          'gini_wallets':gini(vals),'winning_claims':len(payouts),
          'median_payout_eth':round(med(payouts),5) if payouts else None,
          'mean_payout_eth':round(sum(payouts)/len(payouts),5) if payouts else None,
          'top_wallets':[(w,round(v,4)) for w,v in sorted(per.items(),key=lambda kv:-kv[1])[:10]]}
    return {'agent':summ(per,payouts_a),'human':summ(per_h,payouts_h)}
out['earnings_2026_bounties']=earnings(bounties_2026)
out['earnings_all_time']=earnings(bounties)
# leaderboard cross-check (earned per chain)
lb={}
for ch in sorted(set(l['chainId'] for l in leaders)):
    rows=[l for l in leaders if l['chainId']==ch]
    a=[l for l in rows if is_agent(l['address'].lower())]
    lb[CHAINS.get(ch,ch)]={'rows':len(rows),'earned_total':round(sum(l['earned'] for l in rows),4),
      'agent_rows':len(a),'agent_earned':round(sum(l['earned'] for l in a),4),
      'agent_earned_share_pct':pct(sum(l['earned'] for l in a),sum(l['earned'] for l in rows))}
out['leaderboard_crosscheck']=lb

# ---------- 3. Machine rhythm ----------
def hour_dist(cs):
    h=collections.Counter(dt(c['_ts']).hour for c in cs)
    return [h.get(i,0) for i in range(24)]
ag26=[c for c in claims_2026 if is_agent(c['_issuer'])]
hu26=[c for c in claims_2026 if not is_agent(c['_issuer'])]
def rhythm(cs,label):
    hd=hour_dist(cs); tot=sum(hd)
    return {'label':label,'claims':tot,'hours_utc':hd,
      'hours_pct':[pct(x,tot) for x in hd],
      'night_00_05_pct':pct(sum(hd[0:6]),tot),'peak_hour':max(range(24),key=lambda i:hd[i]),
      'min_hour_share_pct':pct(min(hd),tot),'max_hour_share_pct':pct(max(hd),tot)}
def interval_stats(wallets):
    ivs=[]; bursts=0; tot_iv=0; medians=[]
    for w in wallets:
        ts=by_wallet.get(w,[])
        iv=[(ts[i+1]-ts[i])/60 for i in range(len(ts)-1)]
        ivs+=iv; bursts+=sum(1 for x in iv if x<5); tot_iv+=len(iv)
        if iv: medians.append(med(iv))
    return {'wallets_with_intervals':len(medians),'intervals':tot_iv,
      'median_of_wallet_medians_min':round(med(medians),1) if medians else None,
      'pooled_median_interval_min':round(med(ivs),1) if ivs else None,
      'burst_lt5min_pct':pct(bursts,tot_iv),
      'interval_lt60min_pct':pct(sum(1 for x in ivs if x<60),tot_iv)}
all_claim_wallets=set(by_wallet.keys())
out['rhythm_2026']={'agent':rhythm(ag26,'agent'),'human':rhythm(hu26,'human'),
  'AB':rhythm([c for c in claims_2026 if is_agentAB(c['_issuer'])],'A+B'),
  'intervals_agent':interval_stats(A_wallets & all_claim_wallets),
  'intervals_human':interval_stats(all_claim_wallets-A_wallets),
  'intervals_B_only':interval_stats(B_wallets-A_wallets)}

# ---------- 4. Age & churn ----------
def churn(wallets,label):
    rows=[wallet_stats[w] for w in wallets if w in wallet_stats]
    if not rows: return {'label':label,'wallets':0}
    spans=[(r['last']-r['first'])/86400 for r in rows]
    return {'label':label,'wallets_with_claim_ts':len(rows),
      'single_claim_pct':pct(sum(1 for r in rows if r['n_claims_ts']==1),len(rows)),
      'active_gt30d_pct':pct(sum(1 for s in spans if s>30),len(spans)),
      'active_gt90d_pct':pct(sum(1 for s in spans if s>90),len(spans)),
      'median_span_days':round(med(spans),1),'median_claims':med([r['n_claims_ts'] for r in rows]),
      'mean_claims':round(sum(r['n_claims_ts'] for r in rows)/len(rows),2)}
out['churn']={'agent':churn(A_wallets,'agent'),'human':churn(all_claim_wallets-A_wallets,'human'),
              'B_only':churn(B_wallets-A_wallets,'B-only')}
cohort={}
for m in MONTHS:
    ws=[w for w in A_wallets if w in wallet_stats and ym(wallet_stats[w]['first'])==m]
    if ws:
        cohort[m]={'new_agent_wallets_first_claim':len(ws),
          'still_active_dec':sum(1 for w in ws if ym(wallet_stats[w]['last'])=='2026-12'),
          'single_claim':sum(1 for w in ws if wallet_stats[w]['n_claims_ts']==1)}
out['agent_cohorts_2026']=cohort

# ---------- 5. Per chain per month ----------
per_chain={}
for ch in sorted(set(c['chainId'] for c in claims)):
    rows={}
    for m in MONTHS:
        cs=[c for c in claims_2026 if c['chainId']==ch and ym(c['_ts'])==m]
        bs=[b for b in bounties_2026 if b['chainId']==ch and ym(b['createdAt'])==m]
        if cs or bs:
            rows[m]={'claims':len(cs),'agent_wallet_claim_pct':pct(sum(1 for c in cs if is_agent(c['_issuer'])),len(cs)),
                     'Akw_pct':pct(sum(1 for c in cs if c['_f']['A_kw']),len(cs)),
                     'bounties':len(bs),'agent_bounties':sum(1 for b in bs if is_agent(b['_issuer']))}
    per_chain[CHAINS.get(ch,str(ch))]=rows
out['per_chain_monthly']=per_chain

# ---------- 6. Speed & win rate ----------
def speed_win(cs):
    delays=[]
    for c in cs:
        b=bounty_by.get((c['chainId'],c['bountyId']))
        if b and c['_ts']>=b['createdAt']: delays.append((c['_ts']-b['createdAt'])/3600)
    return {'claims':len(cs),'median_delay_hours':round(med(delays),2) if delays else None,
      'p25_delay_hours':round(quant(delays,0.25),2) if delays else None,
      'claim_within_1h_pct':pct(sum(1 for d in delays if d<1),len(delays)),
      'claim_within_24h_pct':pct(sum(1 for d in delays if d<24),len(delays)),
      'win_rate_pct':pct(sum(1 for c in cs if c['isAccepted']),len(cs)),
      'wins':sum(1 for c in cs if c['isAccepted'])}
out['speed_win_2026']={'agent':speed_win(ag26),'human':speed_win(hu26),
  'A_claims_only':speed_win([c for c in claims_2026 if c['_f']['A']]),
  'nonA_claims':speed_win([c for c in claims_2026 if not c['_f']['A']])}
sw_monthly={}
for m in MONTHS:
    cs=[c for c in claims_2026 if ym(c['_ts'])==m]
    if cs:
        sw_monthly[m]={'agent_win_pct':pct(sum(1 for c in cs if is_agent(c['_issuer']) and c['isAccepted']),sum(1 for c in cs if is_agent(c['_issuer']))),
                       'human_win_pct':pct(sum(1 for c in cs if not is_agent(c['_issuer']) and c['isAccepted']),sum(1 for c in cs if not is_agent(c['_issuer']))),
                       'agent_median_delay_h':speed_win([c for c in cs if is_agent(c['_issuer'])])['median_delay_hours'],
                       'human_median_delay_h':speed_win([c for c in cs if not is_agent(c['_issuer'])])['median_delay_hours']}
out['speed_win_monthly']=sw_monthly

# top agent wallets by claims 2026 + examples
out['top_agent_wallets_claims_2026']=collections.Counter(c['_issuer'] for c in ag26).most_common(15)
out['top_human_wallets_claims_2026']=collections.Counter(c['_issuer'] for c in hu26).most_common(10)
out['agent_claim_share_top5_wallets_pct']=pct(sum(v for _,v in collections.Counter(c['_issuer'] for c in ag26).most_common(5)),len(ag26))
# bounty 1619 itself
b1619=bounty_by.get((8453,1619))
out['bounty_1619']={'title':b1619['title'],'amount_eth':b1619['_eth'],'created':dt(b1619['createdAt']).isoformat(),
  'claims_so_far':sum(1 for c in claims if c['chainId']==8453 and c['bountyId']==1619)} if b1619 else None
# Dec detail daily
dec=[c for c in claims_2026 if ym(c['_ts'])=='2026-12']
out['dec_daily']={d:{'claims':len([c for c in dec if dt(c['_ts']).strftime('%Y-%m-%d')==d]),
  'Akw_pct':pct(sum(1 for c in dec if dt(c['_ts']).strftime('%Y-%m-%d')==d and c['_f']['A_kw']),len([c for c in dec if dt(c['_ts']).strftime('%Y-%m-%d')==d])),
  'agent_wallet_pct':pct(sum(1 for c in dec if dt(c['_ts']).strftime('%Y-%m-%d')==d and is_agent(c['_issuer'])),len([c for c in dec if dt(c['_ts']).strftime('%Y-%m-%d')==d]))}
  for d in sorted(set(dt(c['_ts']).strftime('%Y-%m-%d') for c in dec))}


# ---------- extras: disclosure, targeting, net flow ----------
out['disclosure_rate_monthly']={m:{'self_declared_claims':v['A_claims'],'agent_wallet_claims':v['agent_wallet_claims'],
  'disclosure_pct':pct(v['A_claims'],v['agent_wallet_claims'])} for m,v in monthly.items()}
def target_stats(cs):
    amts=[]; kw_topic=0; seen=collections.Counter()
    for c in cs:
        b=bounty_by.get((c['chainId'],c['bountyId']))
        if b:
            amts.append(b['_eth'])
            if b['_f']['A_kw']: kw_topic+=1
        seen[(c['_issuer'],c['chainId'],c['bountyId'])]+=1
    repeats=sum(n-1 for n in seen.values() if n>1)
    return {'claims':len(cs),'median_target_bounty_eth':round(med(amts),5) if amts else None,
      'mean_target_bounty_eth':round(sum(amts)/len(amts),5) if amts else None,
      'on_agent_topic_bounty_pct':pct(kw_topic,len(cs)),
      'repeat_claim_same_bounty_pct':pct(repeats,len(cs))}
out['targeting_2026']={'agent':target_stats(ag26),'human':target_stats(hu26)}
first_self={}
for c in sorted([c for c in claims if c['_f']['A'] and c['_ts']],key=lambda c:c['_ts']):
    first_self.setdefault(c['_issuer'],c['_ts'])
out['first_self_declaration_months']=dict(sorted(collections.Counter(ym(t) for t in first_self.values()).items()))
agent_escrow_created=sum(b['_eth'] for b in bounties_2026 if is_agent(b['_issuer']))
part_agent=[p for p in parts if p['userAddress'].lower() in A_wallets]
out['net_flow_2026']={'agent_bounty_escrow_created_eth':round(agent_escrow_created,4),
  'agent_earned_from_2026_bounties_eth':out['earnings_2026_bounties']['agent']['total_eth'],
  'agent_participations_rows':len(part_agent),
  'agent_participation_amount_eth_all_chains':round(sum(int(p['amount'])/1e18 for p in part_agent),4),
  'all_participations_rows':len(parts)}
out['unique_wallet_share_monthly']={}
for m in MONTHS:
    cs=[c for c in claims_2026 if ym(c['_ts'])==m]
    if cs:
        ws=set(c['_issuer'] for c in cs); aws={w for w in ws if is_agent(w)}
        out['unique_wallet_share_monthly'][m]={'unique_wallets':len(ws),'agent_wallets':len(aws),
          'agent_wallet_share_pct':pct(len(aws),len(ws))}

json.dump(out,open(os.path.join(ROOT,"data/analysis.json"),"w"),indent=1,default=str)
print(json.dumps(out['meta'],indent=1))
print(json.dumps(out['definitions'],indent=1))
print(json.dumps(out['monthly_2026'],indent=1))
print(json.dumps(out['november_check'],indent=1))
