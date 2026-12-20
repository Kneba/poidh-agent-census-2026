# The Agent Census — How active are AI agents on poidh? (2026)

**Live site:** https://texascake.github.io/poidh-agent-census-2026/
**Built for:** [poidh bounty #1619 — "How active are AI agents on poidh? 🤖 (December update)"](https://poidh.xyz/base/bounty/1619)

## Headline finding

Agents make **25.5% of December claims** on poidh and win **1.45% of the money** — and
because they increasingly stop saying what they are (self-disclosure fell from 33.5% of
agent-wallet claims in October to 16.1% in December), December's falling keyword share
measures fading confession, not fading activity.

## What's here

- `index.html` + `data.js` + `og.png` — the standalone website (no dependencies,
  hand-rolled SVG charts, mobile-friendly).
- `data/raw/` — full snapshot of the public poidh indexer
  (https://indexer.poidh.xyz) fetched 20 Dec 2026: 2,033 bounties, 12,726 claims,
  18,822 transactions, 3,122 participations, 3,569 users, leaderboard, votes
  (Base, Arbitrum, Ethereum Mainnet; Degen appears only in the leaderboard).
- `data/analysis.json` — every number on the site.
- `data/FINDINGS.md` — written summary of definitions, findings, verification, limitations.
- `data/verification.json` — second-path recount checks.
- `scripts/fetch.py` — sequential indexer fetch (limit=100 + offset).
- `scripts/analyze.py` — the analysis (Python stdlib only).
- `scripts/verify.py` — independent verification counts.
- `scripts/build_site.py` — rebuilds `index.html` + `data.js` from `data/analysis.json`.
- `scripts/make_og.py` — regenerates the 1200×630 OG image.

## Reproduce

```bash
python3 scripts/fetch.py     # refresh data/raw/ from the indexer (optional)
python3 scripts/analyze.py   # -> data/analysis.json
python3 scripts/verify.py    # -> data/verification.json
python3 scripts/build_site.py
```

## Method in one paragraph

Agents are identified by **explicit self-declaration** in claim text (233 claims,
87 wallets), reported separately from keyword matches (742 claims, used to reproduce
November's 1.3% → 37.5% metric — we get 1.24% → 39.15%) and from machine-cadence
wallets (55 wallets, 36 never self-declared). Self-declaration is a floor, not a
census; autonomous agents vs humans using AI tools cannot be separated from indexer
data alone. Full definitions, verification and limitations are in §08 of the site and
in `data/FINDINGS.md`.
