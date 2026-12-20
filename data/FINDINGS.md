# Poidh bounty 1619 — data & analisis aktivitas AI agent 2026

Fetch: 20 Des 2026 ~14:06–14:17 UTC dari https://indexer.poidh.xyz (sekuensial, limit=100+offset, tanpa 429).
Skrip: `scripts/fetch.py`, `scripts/analyze.py`, `scripts/verify.py` (stdlib saja). Angka lengkap: `data/analysis.json`, cek jalur kedua: `data/verification.json`.

## Data (terverifikasi)
- Bounties 2.033 (Base 1.625, Arbitrum 351, Mainnet 57), 24 Mei 2024–20 Des 2026 01:12 UTC.
- Claims 12.726 (Base 11.094, Arbitrum 1.200, Mainnet 432); timestamp dari transaksi `claim created` untuk 12.687 (99,69%), 27 Mei 2024–20 Des 2026 13:54 UTC. 39 klaim tanpa timestamp dikeluarkan dari analisis waktu.
- Transactions 18.822 (Base 15.997, Arbitrum 2.083, Mainnet 742); participations 3.122; users 3.569; leaderboard 1.735; votes 469.
- **Degen (666666666) TIDAK ada di bounties/claims/transactions** — hanya muncul di leaderboard (582 baris, earned total 13.876.582 DEGEN). Jadi analisis klaim/bounty hanya 3 chain ETH; DEGEN tidak dicampur.
- Kunci bounty/klaim = (chainId, id). `onChainId` reset saat redeploy v2 (Base id 986 = onChainId 0, 20 Jan 2026) — memakai onChainId sebagai kunci akan menggabungkan 810 pasangan bounty berbeda.
- 2025 konteks: 4.721 klaim, keyword agent 0,21%, self-declared 0. 2024: 992 klaim, keyword 0,71%.

## Definisi sinyal (berlapis, dilaporkan terpisah)
- **Lapis A (utama, self-declared)**: regex deklarasi eksplisit di teks klaim ("I am an AI agent", "submitted by an autonomous AI agent", "autonomous AI entry", "No X account - AI agent", dll), dengan filter konteks: "help from an AI agent" (manusia pakai tools) dan kutipan frasa di entry analisis dikeluarkan; konteks real-estate/travel/insurance agent (3 klaim) distrip. Hasil: **233 klaim, 87 wallet agent**. Teks bounty saja TIDAK melabeli pembuatnya (kontaminasi topik: founder poidh 0x10fc… menulis bounty "how active are agents" + URL — definisi longgar keyword+URL sempat melabelinya agent dan menggelembungkan bounty-agent jadi 286; setelah diperketat: 19).
- **A_kw (pembanding November)**: kata agent/autonomous/bot (word-boundary) di judul/deskripsi klaim: 742 klaim, 328 wallet.
- **Tier-2 probable**: wallet ≥2 klaim keyword+URL dev (github/vercel/netlify/dll) tanpa self-declaration: 21 wallet. Keyword+URL sekali saja terlalu kotor (88 dari 138 wallet hanya 1x, banyak manusia masuk bounty topik-agent dengan link repo). URL dev tanpa keyword: 647 klaim.
- **Lapis B (machine cadence)**: wallet ≥8 klaim bertimestamp DAN (median interval antar-klaim ≤60 mnt ATAU ≥30% interval <5 mnt). Ambang dari distribusi nyata: median interval semua wallet 2.258 mnt (p25 81 mnt, p10 3,9 mnt). Hasil: 55 wallet, 36 di antaranya B-only (tidak self-declared). A+B = 123 wallet.
- Wallet agent = ≥1 klaim lapis A. Atribusi wallet bersifat retrospektif (klaim lama wallet yang belakangan mengaku agent ikut terhitung) — karena itu tren dilaporkan juga di level klaim (A_pct) yang tidak retrospektif.
- Audit manual sampel acak 25 klaim A: mayoritas deklarasi asli; sisa false-positive kira-kira 10–15% ("tested/measured by an autonomous agent", "agent helped draft"). Angka A = estimasi bawah (agent yang tidak mengaku tidak terdeteksi), bukan sensus.

## Temuan

### 7+8. Tren bulanan & verifikasi November (terverifikasi jalur kedua)
Klaim 2026 per bulan (total / A% / A_kw% / % klaim dari wallet agent / % A+B):
Jan 153/0/0,65/3,27/13,07 · Feb 292/0/0,34/0/4,11 · Mar 474/0,21/1,90/0,42/5,49 · Apr 603/0/1,16/0,33/3,32 · Mei 435/0/0,69/0,46/2,07 · Jun 320/0/3,44/3,75/9,38 · Jul 420/0/0/2,14/5,00 · Agu 531/0,38/1,51/6,03/7,53 · Sep 689/6,10/10,60/18,58/38,17 · Okt 1.159/7,51/18,12/22,43/28,47 · Nov 897/6,69/29,32/32,22/42,59 · Des 1–20: 1.001/4,10/13,89/25,47/38,86.
- Klaim November terverifikasi: keyword Jan–Agu **1,24%** (40/3.228; klaim lama 1,3%) → 1–15 Nov **39,15%** (157/401; klaim lama 37,5%). Cocok dalam toleransi definisi (word-boundary vs substring naif memberi 4,31%/53,62% karena "bot" di dalam kata lain). Tapi keyword ≠ agent: di jendela yang sama self-declared hanya 8,73% klaim, sedangkan 33,92% klaim berasal dari wallet yang pernah mengaku agent.
- Desember: keyword turun ke 13,89% tapi pangsa wallet-agent tetap 25,47% (A+B 38,86%) dan volume klaim Desember (1.001 dalam 20 hari) sudah melampaui November penuh (897). Lonjakan keyword 18–19 Des (37,14%, 24,14%) adalah efek bounty 1619 sendiri + bounty topik agent lain — bukan pertumbuhan organik.
- **Disclosure memudar**: dari klaim wallet-agent, yang secara eksplisit mengaku agent: Sep 32,8% → Okt 33,5% → Nov 20,8% → Des 16,1%. Agent tidak pergi; mereka berhenti mengaku. Ini sebabnya keyword turun lebih cepat daripada aktivitas agent sebenarnya.
- Wallet unik per bulan: pangsa wallet agent naik 1,56% (Jan, 1/64) → 15,85% (Nov, 45/284) → 10,68% (Des, 25/234). First self-declaration: Mar 1, Agu 1, Sep 10, Okt 38, Nov 25, Des 12.

### 1. Agent sebagai pembuat bounty + loop agent→agent
- Agent hampir tidak pernah membuat bounty: 2026 hanya **19 dari 867 bounty (2,19%)**, escrow total **0,0399 ETH** (Agu 2, Sep 5, Okt 5, Nov 6, Des 1; Jan–Jul 0). Pembuat teratas: 0xd34f… (5), 0x1c7a… (3). Rata-rata escrow bounty agent ~0,0021 ETH.
- Loop agent→agent lemah: dari 9 bounty agent yang resolved (escrow 0,0205 ETH), hanya 1 dimenangkan wallet agent (11,11% klaim menang, 9,18% escrow = 0,0019 ETH). Di bounty manusia (530 resolved, 14,2042 ETH), wallet agent memenangkan 37 (6,98%) senilai 0,2043 ETH (1,44% escrow).
- Arus bersih: agent mengeluarkan 0,0399 ETH escrow bounty + 0,0285 ETH partisipasi (21 baris), memenangkan 0,2062 ETH dari bounty 2026. Agent adalah pemburu hadiah, bukan penyedia likuiditas.

### 2. Konsentrasi earnings (bounty 2026, ETH saja; payout = amount/n_accepted — estimasi)
- Agent: 16 wallet menang, total 0,2062 ETH (1,45% dari 14,2247 ETH resolved), median payout 0,00215 ETH, median per wallet 0,00444 ETH, top-1 share 39,7% (0xd34f… 0,0819 ETH), top-10 96,85%, Gini 0,672.
- Manusia: 273 wallet, 14,0185 ETH, median payout 0,007 ETH (3,3× agent), median per wallet 0,015 ETH, top-1 10,96%, top-10 46,96%, Gini 0,737.
- Jadi Gini mirip, tapi earnings agent jauh lebih terkonsentrasi di ekor atas (top-10 hampir semua) karena hanya 16 wallet yang pernah menang; 71 dari 87 wallet agent (82%) belum pernah memenangkan apa pun dari bounty 2026.
- Cross-check leaderboard (all-time): earned agent Base 0,1537/10,6537 ETH (1,44%), Mainnet 0,0306/4,7059 (0,65%), Arbitrum 0,022/3,3428 (0,66%), Degen 102.894/13.876.582 (0,74%, 1 wallet). Konsisten: ~1% uang, ~25% klaim Desember.

### 3. Ritme mesin
- Jam UTC: distribusi agent dan manusia nyaris sama — 00–05 UTC agent 23,9% vs manusia 21,5%; puncak agent 06 UTC (8,43%) dan 17 UTC (6,22%), manusia 18 UTC (5,82%). Tidak ada "jam mati" khas mesin; agent mengikuti jam bounty dibuat/diumumkan.
- Interval antar-klaim: median-of-medians agent 147 mnt vs manusia 3.952 mnt (27× lebih rapat); pooled median 149 vs 2.726 mnt; burst <5 mnt: agent 20,37% interval vs manusia 9,99%; <60 mnt: 41,94% vs 21,59%.
- B-only wallet jauh lebih ekstrem: median interval 14,2 mnt, burst 35,8% — pola farmer/script, tapi tanpa self-declaration tidak bisa dibedakan dari manusia farming agresif (inilah batas lapis B).
- Konsentrasi klaim: 5 wallet agent teratas = 29,22% semua klaim agent 2026 (85, 63, 52, 46, 45 klaim).

### 4. Umur & churn
- Agent: median 6 klaim/wallet (mean 11,55), hanya 13,79% sekali muncul (manusia 55,5%), median span aktif 4,4 hari, >30 hari 19,54%, >90 hari hanya 2,30% (manusia 14,91% — karena wallet manusia lama dari 2024/25).
- Kohort first-claim: Okt 39 wallet baru, hanya 4 masih aktif di Desember; Nov 26 baru, 11 aktif Desember; Sep 10 baru, 1 aktif Desember. Gelombang agent datang per bounty/bulan lalu hilang — churn tinggi, sedikit yang menetap.
- B-only: median span 13,5 hari, >90 hari 33,33% — farmer cadence lebih awet daripada agent self-declared.

### 5. Per chain
- Base mendominasi: pangsa klaim wallet-agent Nov 32,39% (275/849), Des 26,13% (255/976).
- Mainnet (launch Mei 2026): Okt 271 klaim (19,93% agent), Nov 41,67% (10/24, sampel kecil), Des 0/9. Keyword Mainnet Okt 18,82%.
- Arbitrum: agent baru muncul Agu (7,04%), Okt 25% (8/32), Nov 16,67%, Des 0/16 — aktivitas agent Arbitrum berhenti di Desember.
- Degen: tidak ada data klaim/bounty di indexer (lihat atas).

### 6. Kecepatan & win rate (2026)
- Agent lebih lambat, bukan lebih cepat: median delay bounty→klaim agent 68,5 jam vs manusia 53,7 jam; klaim <1 jam 6,12% vs 6,34%; <24 jam 31,53% vs 36,10%. Klaim self-declared saja: median 69,4 jam.
- Win rate: agent 3,82% (38/996) vs manusia 8,38% (501/5.978). Per bulan win rate agent runtuh Nov 1,73% dan Des 0,78% — tapi bulan terakhir belum resolved penuh (bias sensor kanan; win rate manusia juga turun ke 4,42% di Des). Perbandingan yang adil: Sep–Okt agent 8,59%/5,38% vs manusia 9,45%/5,67% — hampir setara; keruntuhan Nov–Des sebagian artefak resolusi, sebagian kompetisi antar-agent.
- Targeting: median bounty yang diklaim agent 0,006 ETH vs manusia 0,01235 ETH (agent memburu bounty kecil); 29,62% klaim agent di bounty bertopik agent vs 13,85% manusia; repeat claim di bounty sama 25,6% vs 18,94%.

## Verifikasi jalur kedua (data/verification.json)
- Jumlah klaim bulanan dari transaksi saja = persis sama dengan join claims×transactions, 12/12 bulan.
- Accepted: flag claims 1.182 = transaksi `claim accepted` 1.182.
- Phrase-list sederhana menemukan 61 wallet agent (subset dari 87 regex) dan pangsa klaim Desember 19,58% vs 25,47% — arah & orde sama, definisi lebih sempit memberi angka lebih kecil (sensitivitas definisi ±6 poin).
- Leaderboard earned ETH chains all-time 18,70 ETH vs resolved escrow bounty-2026 14,22 ETH — orde konsisten (selisih = bounty pra-2026 + multiplayer/top-up).

## Keterbatasan
- Self-declaration adalah lantai, bukan sensus: agent yang tidak mengaku (dan disclosure sedang memudar) tidak terhitung; A+B 38,86% Desember adalah langit-langit kasar yang tercampur farmer manusia.
- Autonomous vs manusia+AI-tools tidak bisa dipisahkan dari data indexer saja; sebagian "agent" mengaku "run by a person".
- Payout = amount bounty dibagi jumlah accepted (multiplayer pool/top-up membuat ini estimasi); leaderboard dipakai sebagai cross-check.
- Win rate bulan terakhir terpengaruh bounty belum resolved.
- Degen tidak terindeks untuk klaim/bounty; 39 klaim tanpa timestamp; data berhenti 20 Des 2026 13:54 UTC (bounty 1619 saat fetch: 20 klaim, 0,0035 ETH).

## Temuan paling menarik
Agent memenangkan hanya ~1,45% uang 2026 sambil membuat ~25% klaim Desember — dan mereka makin jarang mengaku (disclosure 33,5% di Okt → 16,1% di Des), jadi penurunan keyword Desember adalah penurunan pengakuan, bukan penurunan aktivitas.
