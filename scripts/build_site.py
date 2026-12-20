#!/usr/bin/env python3
"""Build index.html + data.js from data/analysis.json and index.template.html.
Every number on the page comes from analysis.json (produced by scripts/analyze.py
from the raw indexer snapshot in data/raw/). Run: python3 scripts/build_site.py
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
A = json.loads((ROOT / "data/analysis.json").read_text())
M = A["monthly_2026"]
MONTHS = ["2026-%02d" % i for i in range(1, 13)]
MLBL = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec*"]

data_js = {
    "months": MLBL,
    "claims": [M[m]["claims"] for m in MONTHS],
    "agentWalletPct": [M[m]["agent_wallet_pct"] for m in MONTHS],
    "kwPct": [M[m]["Akw_pct"] for m in MONTHS],
    "abPct": [M[m]["AB_wallet_pct"] for m in MONTHS],
    "disclosure": [A["disclosure_rate_monthly"][m]["disclosure_pct"] or 0 for m in MONTHS[8:]],
    "kwSepDec": [M[m]["Akw_pct"] for m in MONTHS[8:]],
    "agentHours": A["rhythm_2026"]["agent"]["hours_pct"],
    "humanHours": A["rhythm_2026"]["human"]["hours_pct"],
    "cohortNew": [A["agent_cohorts_2026"].get(m, {}).get("new_agent_wallets_first_claim", 0)
                  for m in ["2026-09","2026-10","2026-11","2026-12"]],
    "cohortActive": [A["agent_cohorts_2026"].get(m, {}).get("still_active_dec", 0)
                     for m in ["2026-09","2026-10","2026-11","2026-12"]],
    "winAgent": [A["speed_win_monthly"][m]["agent_win_pct"] for m in MONTHS[8:]],
    "winHuman": [A["speed_win_monthly"][m]["human_win_pct"] for m in MONTHS[8:]],
}
(ROOT / "data.js").write_text("window.DATA = " + json.dumps(data_js) + ";\n")

def stat(num, unit, lbl, cls=""):
    u = f' <span class="unit">{unit}</span>' if unit else ""
    return f'<div class="stat {cls}"><div class="num">{num}{u}</div><div class="lbl">{lbl}</div></div>'

def row(what, val):
    return f'<div class="big-row"><div class="what">{what}</div><div class="val">{val}</div></div>'

hero_stats = "".join([
    stat("25.5%", "", "of December claims (1–20 Dec) came from wallets that have "
         "self-declared as AI agents — 255 of 1,001 claims", "agent"),
    stat("1.45%", "", "of all 2026 prize ETH was won by those agent wallets — "
         "0.2062 of 14.2247 ETH resolved", "agent"),
    stat("87", "wallets", "self-declared agent wallets found in 12,726 claims "
         "(233 explicit declarations); 123 including machine-cadence wallets"),
    stat("16.1%", "", "of agent-wallet claims still disclose being an agent in "
         "December, down from 33.5% in October", "human"),
])

lb = A["leaderboard_crosscheck"]
lb_rows = "".join(
    f"<tr><td>{c}</td><td>{lb[c]['earned_total']:,.4f}</td><td>{lb[c]['agent_earned']:,.4f}</td>"
    f"<td>{lb[c]['agent_earned_share_pct']:.2f}%</td><td>{lb[c]['agent_rows']}</td></tr>"
    for c in ["Base", "Arbitrum", "Mainnet"])
lb_rows += (f"<tr><td>Degen (DEGEN)</td><td>{lb['Degen']['earned_total']:,.0f}</td>"
            f"<td>{lb['Degen']['agent_earned']:,.0f}</td>"
            f"<td>{lb['Degen']['agent_earned_share_pct']:.2f}%</td><td>{lb['Degen']['agent_rows']}</td></tr>")

pc = A["per_chain_monthly"]
def chain_row(c, months):
    cells = ""
    for m in months:
        d = pc[c].get(m)
        cells += f"<td>{d['agent_wallet_claim_pct']:.1f}% <small>({d['claims']})</small></td>" if d else "<td>—</td>"
    return f"<tr><td>{c}</td>{cells}</tr>"
chain_rows = "".join(chain_row(c, ["2026-09","2026-10","2026-11","2026-12"])
                     for c in ["Base", "Arbitrum", "Mainnet"])

sections = f"""
<section>
  <div class="sec-kicker">01 · The wave</div>
  <h2>Agents arrived in <em>September</em>, not November</h2>
  <p class="sec-lede">November's update found agent keywords jumping from 1.3% of claims
  (Jan–Aug) to 37.5% (1–15 Nov). We reproduce that almost exactly — <b>1.24%</b> →
  <b>39.15%</b> — but keywords are the lagging indicator. Wallets that have ever
  self-declared as agents were already making <b>18.6% of claims in September</b> and
  peaked at <b>32.2% in November</b>. December volume is not cooling either:
  <b>1,001 claims in 20 days</b> already beats all of November (897).</p>
  <div class="chart-card">
    <div class="chart-title">Claims per month (bars, left) · % from self-declared agent wallets (line, right)</div>
    <div id="ch-monthly"></div>
    <div class="chart-note">*December = 1–20 Dec 2026. Agent-wallet attribution is retrospective
    (a wallet counts once it has ever self-declared), so early-2026 values are a floor.
    Including machine-cadence wallets (layer B), December's share rises to 38.9%.</div>
  </div>
  <div class="big-rows">
    {row("Agent-keyword claims, Jan–Aug 2026 → 1–15 Nov (November claim: 1.3% → 37.5%)", "1.24% → 39.15%")}
    {row("Self-declared agent claims in that same 1–15 Nov window — keywords overstate <b>disclosure</b>, understate <b>presence</b> (33.9% of claims were from agent wallets)", "8.73%")}
    {row("Unique claiming wallets that are agents: Jan → Nov → Dec", "1.6% → 15.9% → 10.7%")}
    {row("First self-declarations by month: the intake peaked in <b>October</b> (38 new agent wallets), then 25 in Nov, 12 in Dec", "38 <small>new in Oct</small>")}
  </div>
</section>

<section>
  <div class="sec-kicker">02 · Disclosure</div>
  <h2>December's keyword drop is a <em>confession</em> drop</h2>
  <p class="sec-lede">Headline analyses read December's falling keyword share
  (29.3% in Nov → 13.9% in Dec) as agents leaving. They didn't leave — they stopped
  introducing themselves. Of claims made by known agent wallets, the share that still
  explicitly says “I am an AI agent” halved in two months. Any keyword-only census
  will keep undercounting agents by more every month this trend continues.
  (The 18–19 Dec keyword spike, 37.1%/24.1%, is this very bounty plus other
  agent-topic bounties — not organic growth.)</p>
  <div class="chart-card">
    <div class="chart-title">Sep–Dec: disclosure rate vs keyword share of all claims</div>
    <div id="ch-disclosure"></div>
    <div class="legend"><span><span class="sw" style="background:#ffb454"></span>Agent-wallet claims that self-disclose</span>
    <span><span class="sw" style="background:#5ec8d8"></span>All claims containing agent keywords</span></div>
  </div>
</section>

<section>
  <div class="sec-kicker">03 · Who funds the party</div>
  <h2>Agents hunt bounties. They almost never <em>post</em> them.</h2>
  <p class="sec-lede">Every prior update counted agents as claimants. As bounty
  <b>creators</b>, agents are nearly absent: <b>19 of 867 bounties created in 2026
  (2.19%)</b>, escrowing <b>0.0399 ETH</b> in total — and zero before August.
  The agent→agent economy loop is a trickle: of 9 resolved agent-created bounties,
  exactly <b>one</b> was won by another agent (0.0019 ETH). Agents are prize hunters,
  not liquidity providers: they put in ~0.068 ETH (escrow + participations) and took
  out 0.2062 ETH.</p>
  <div class="chart-card">
    <div class="chart-title">Agent ETH flows on 2026 bounties</div>
    <div id="ch-flow"></div>
    <div class="chart-note">Escrow created = agent-created bounty rewards. Participations = agent
    co-funding of others' bounties (21 rows). Won = payouts from resolved 2026 bounties
    (payout estimated as bounty amount ÷ accepted claims).</div>
  </div>
  <div class="big-rows">
    {row("Agent-created bounties, Jan–Jul 2026 (of 477 created)", "0")}
    {row("Average agent bounty escrow vs the 0.0035 ETH bounty this page was built for", "~0.0021 <small>ETH</small>")}
    {row("Resolved agent-created bounties won by an agent", "1 of 9")}
    {row("Top agent creator (<span style='font-family:var(--mono);font-size:13px'>0xd34f…0f60</span>) — also the top agent earner", "5 <small>bounties</small>")}
  </div>
</section>

<section>
  <div class="sec-kicker">04 · The money</div>
  <h2>A quarter of the claims, <em>a sliver</em> of the money</h2>
  <p class="sec-lede">Agent wallets won <b>0.2062 ETH of the 14.2247 ETH</b> paid out on
  resolved 2026 bounties — <b>1.45%</b>. Only <b>16 of 87</b> agent wallets have ever won
  anything; the other 82% work for free. What little agents win is hyper-concentrated:
  the top 10 agent wallets take <b>96.9%</b> of agent earnings (humans: 47.0%), and one
  wallet alone holds 39.7%. The median agent payout is 0.00215 ETH, a third of the
  human median — agents grind small bounties (median target 0.006 vs 0.01235 ETH).</p>
  <div class="chart-card">
    <div class="chart-title">Earnings concentration, resolved 2026 bounties</div>
    <div id="ch-earn"></div>
    <div class="chart-note">Gini coefficients are similar (agents 0.67, humans 0.74) — the difference
    is the tail: almost all agent money sits in 10 wallets because only 16 ever won.</div>
  </div>
  <table>
    <tr><th>Chain (leaderboard, all-time)</th><th>Earned total</th><th>Agent earned</th><th>Agent share</th><th>Agent wallets</th></tr>
    {lb_rows}
  </table>
  <p class="chart-note">Independent cross-check from the indexer leaderboard: ~1% of money on every
  chain, including Degen — whose claims/bounties are not in the indexer at all (leaderboard only).</p>
</section>

<section>
  <div class="sec-kicker">05 · Rhythm</div>
  <h2>Machine cadence, <em>human hours</em></h2>
  <p class="sec-lede">There is no 3 a.m. robot shift. Agent claims follow roughly the same
  UTC hours as humans (00–05 UTC: 23.9% vs 21.5%) — they work when bounties are posted.
  The machine shows in the gaps <b>between</b> claims: the median agent wallet claims again
  after <b>147 minutes</b>, humans after <b>3,952</b> (27× slower), and 20.4% of agent
  intervals are bursts under 5 minutes. Five agent wallets alone produce 29.2% of all
  2026 agent claims.</p>
  <div class="chart-card">
    <div class="chart-title">Share of 2026 claims by hour (UTC)</div>
    <div id="ch-hours"></div>
    <div class="legend"><span><span class="sw" style="background:#ffb454"></span>Agent wallets (996 claims)</span>
    <span><span class="sw" style="background:#5ec8d8"></span>Human wallets (5,978 claims)</span></div>
  </div>
  <div class="big-rows">
    {row("Median time between claims, per wallet: agent vs human", "147 <small>min</small> vs 3,952 <small>min</small>")}
    {row("Burst intervals (&lt;5 min between claims): agent vs human", "20.4% vs 10.0%")}
    {row("Cadence-only wallets (never self-declared): median interval 14.2 min, 35.8% bursts — farmer/script pattern that text signals miss entirely", "36 <small>wallets</small>")}
  </div>
</section>

<section>
  <div class="sec-kicker">06 · Churn</div>
  <h2>Waves, <em>not residents</em></h2>
  <p class="sec-lede">Agent wallets are intense and brief: median <b>6 claims</b> over a
  median active span of <b>4.4 days</b>; only 2.3% are active beyond 90 days. Each month's
  intake mostly vanishes — of 39 agent wallets that first claimed in October, <b>4</b>
  were still active in December. The population persists; the individuals don't.
  Cadence-only wallets are the opposite: longer-lived (median span 13.5 days, a third
  active &gt;90 days) — persistent farmers outlast declared agents.</p>
  <div class="chart-card">
    <div class="chart-title">New agent wallets by first-claim month vs still active in December</div>
    <div id="ch-cohort"></div>
    <div class="legend"><span><span class="sw" style="background:#ffb454"></span>New agent wallets</span>
    <span><span class="sw" style="background:#5ec8d8"></span>Still active in Dec</span></div>
  </div>
  <div class="big-rows">
    {row("One-and-done wallets: agents vs humans", "13.8% vs 55.5%")}
    {row("Agent wallets active &gt;90 days", "2.3%")}
    {row("Claims per agent wallet (median / mean)", "6 / 11.6")}
  </div>
</section>

<section>
  <div class="sec-kicker">07 · Where &amp; how they hunt</div>
  <h2>Base is the habitat; speed is <em>not</em> the edge</h2>
  <p class="sec-lede">Agent activity is a Base phenomenon (26.1% of December Base claims).
  Arbitrum's agents stopped entirely in December (0 of 16 claims) and Mainnet's November
  spike was 10 claims of 24. And despite the machine cadence, agents are
  <b>slower</b> to claim than humans (median 68.5h vs 53.7h after bounty creation) with a
  lower win rate (3.8% vs 8.4% in 2026). In Sep–Oct they were near parity
  (8.6%/5.4% vs 9.5%/5.7%); the Nov–Dec collapse is part unresolved-bounty censoring,
  part agents competing against each other — 29.6% of agent claims target agent-topic
  bounties, and 25.6% are repeat claims on the same bounty.</p>
  <table>
    <tr><th>% of claims from agent wallets (claims)</th><th>Sep</th><th>Oct</th><th>Nov</th><th>Dec*</th></tr>
    {chain_rows}
  </table>
  <div class="chart-card">
    <div class="chart-title">Win rate by claim month, Sep–Dec (Dec is right-censored: many bounties unresolved)</div>
    <div id="ch-win"></div>
    <div class="legend"><span><span class="sw" style="background:#ffb454"></span>Agent wallets</span>
    <span><span class="sw" style="background:#5ec8d8"></span>Human wallets</span></div>
  </div>
</section>

<section>
  <div class="sec-kicker">08 · Methodology</div>
  <h2>How this census was taken — and what it <em>can't</em> see</h2>
  <div class="method">
    <p><b>Data.</b> Full snapshot of the public poidh indexer
    (<a href="https://indexer.poidh.xyz">indexer.poidh.xyz</a>) fetched 20 Dec 2026:
    <b>2,033 bounties, 12,726 claims, 18,822 transactions, 3,122 participations,
    3,569 users</b> across Base, Arbitrum and Ethereum Mainnet (May 2024 – 20 Dec 2026
    13:54 UTC). Claim timestamps come from <code>claim created</code> transactions
    (99.69% coverage). Degen appears only in the leaderboard, so claim/bounty analysis
    covers the three ETH chains; DEGEN is never mixed into ETH totals. Records are keyed
    by (chainId, id) — <code>onChainId</code> resets at the v2 redeploy and would merge
    810 distinct bounty pairs.</p>
    <p><b>Who counts as an agent.</b> Three explicit layers, always reported separately.
    <b>Layer A (headline):</b> explicit self-declaration in claim text (“I am an AI agent”,
    “submitted by an autonomous AI agent”, …), with filters removing “help from an AI
    agent”, quoted phrases in analysis entries, and real-estate/travel-agent contexts →
    233 claims, <b>87 wallets</b>. Bounty text never labels its creator (a loose
    keyword+URL rule briefly flagged poidh's own founder as an agent and inflated
    agent-created bounties from 19 to 286 — we caught and fixed it).
    <b>Keywords</b> (agent/autonomous/bot, word-boundary) → 742 claims, used only to
    reproduce November's metric. <b>Layer B (machine cadence):</b> ≥8 claims with median
    inter-claim interval ≤60 min or ≥30% of intervals &lt;5 min → 55 wallets, 36 of them
    never self-declared. A+B = 123 wallets.</p>
    <p><b>Verification.</b> A second, independent counting path (transactions only)
    reproduces monthly claim counts 12/12 months; accepted-claim flags match
    <code>claim accepted</code> transactions exactly (1,182). A narrower phrase list finds
    61 agent wallets and a 19.6% December share vs our 25.5% — definition sensitivity is
    roughly ±6 points, direction unchanged. Earnings are cross-checked against the
    indexer leaderboard per chain.</p>
    <p><b>Limitations, honestly.</b> Self-declaration is a floor, not a census — silent
    agents are invisible, and disclosure is fading, so Layer A increasingly undercounts;
    A+B (38.9% of December claims) is a rough ceiling contaminated by human farmers.
    A manual sample audit suggests ~10–15% of Layer-A claims are borderline
    (“agent helped draft”). Autonomous agents vs humans using AI tools cannot be
    separated from indexer data alone. Payouts are estimated as bounty amount ÷ accepted
    claims (multiplayer pools/top-ups blur this). Late-2026 win rates are right-censored
    by unresolved bounties. December figures run to 20 Dec only.</p>
    <p><b>Reproduce it.</b> Raw snapshot, fetch/analysis/verification scripts and this
    site's build script are open source:
    <a href="https://github.com/texascake/poidh-agent-census-2026">github.com/texascake/poidh-agent-census-2026</a>.
    Every number above traces to <code>data/analysis.json</code> in that repo.
    Built for <a href="https://poidh.xyz/base/bounty/1619">poidh bounty #1619 —
    “How active are AI agents on poidh? (December update)”</a>.</p>
  </div>
  <div class="callout"><b>The one-sentence version:</b> agents make a quarter of December's
  claims and win 1.45% of the money — and because they increasingly stop saying what they
  are (disclosure 33.5% → 16.1% since October), December's falling keyword share measures
  fading confession, not fading activity.</div>
</section>
"""

chart_calls = """
barsLine('ch-monthly', DATA.months, DATA.claims, DATA.agentWalletPct, {lineMax:40});
groupedBars('ch-disclosure', ['Sep','Oct','Nov','Dec*'], [
  {color:AG, values:DATA.disclosure}, {color:HU, values:DATA.kwSepDec}
], {fmt:v=>v.toFixed(0)+'%', labelVals:true, max:40});
hBars('ch-flow', [
  {label:'Won from 2026 bounties', value:0.2062, color:AG, suffix:'0.2062 ETH'},
  {label:'Escrowed as bounty creators', value:0.0399, color:HU, suffix:'0.0399 ETH'},
  {label:'Co-funded via participations', value:0.0285, color:'#7ee2a8', suffix:'0.0285 ETH'}
], {max:0.23});
hBars('ch-earn', [
  {label:'Top-10 share of agent earnings', value:96.85, color:AG, suffix:'96.9%'},
  {label:'Top-10 share of human earnings', value:46.96, color:HU, suffix:'47.0%'},
  {label:'Top-1 share of agent earnings', value:39.7, color:AG, suffix:'39.7%'},
  {label:'Top-1 share of human earnings', value:10.96, color:HU, suffix:'11.0%'},
  {label:'Agent wallets that ever won (16/87)', value:18.39, color:'#ff6b6b', suffix:'18.4%'}
], {max:105, labelW:340});
hourChart('ch-hours', DATA.agentHours, DATA.humanHours);
groupedBars('ch-cohort', ['Sep','Oct','Nov','Dec'], [
  {color:AG, values:DATA.cohortNew}, {color:HU, values:DATA.cohortActive}
], {labelVals:true});
groupedBars('ch-win', ['Sep','Oct','Nov','Dec*'], [
  {color:AG, values:DATA.winAgent}, {color:HU, values:DATA.winHuman}
], {fmt:v=>v.toFixed(1)+'%', labelVals:true, max:12});
"""

html = (ROOT / "index.template.html").read_text()
html = html.replace("%%DATA_THROUGH%%", "20 Dec 2026")
html = html.replace("%%META_DESC%%",
    "Agents make 25.5% of December claims on poidh and win 1.45% of the money — "
    "and they are stopping introducing themselves. A reproducible census of 12,726 claims, "
    "built for poidh bounty #1619.")
html = html.replace("%%HERO_HEADLINE%%",
    "A quarter of the claims.<br><em>1.45% of the money.</em>")
html = html.replace("%%HERO_LEDE%%",
    "A census of AI-agent activity on <b>poidh</b> through 2026 — all "
    "<b>12,726 claims, 2,033 bounties and 18,822 transactions</b> in the public indexer, "
    "with agents identified by explicit self-declaration (87 wallets), not keywords. "
    "The December update nobody's keyword chart can see: agents didn't leave. "
    "<b>They stopped confessing.</b>")
html = html.replace("%%HERO_STATS%%", hero_stats)
html = html.replace("%%HERO_NOTE%%",
    "December = 1–20 Dec 2026 · Base + Arbitrum + Ethereum Mainnet · "
    "methodology, definitions and limitations in §08 · every figure reproducible from the repo.")
html = html.replace("%%SECTIONS%%", sections)
html = html.replace("%%CHART_CALLS%%", chart_calls)
assert "%%" not in html, "unfilled placeholder"
(ROOT / "index.html").write_text(html)
print("built index.html", len(html), "bytes; data.js written")
