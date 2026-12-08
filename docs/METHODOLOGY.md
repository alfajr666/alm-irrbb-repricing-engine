# Methodology

Units: IDR in billions (IDR bn), USD in millions (USD mn), rates as decimals. FX: one JISDOR rate, 18,392 IDR per USD (2026-11-30, Bank Indonesia; SOURCES.md). Day count: ACT/365 for IDR money-market yields, ACT/360 for USD money-market yields (`params.MM_BASIS_DAYS`).

## Regulatory parameters

Primary text: OJK, SEOJK 12/SEOJK.03/2018, Lampiran II. Cross-check: BCBS Basel Framework SRP31. Values were read through WebFetch (see `data/raw/SEOJK_12_2018_and_BCBS_extract.md` for the caveat). All live in `src/alm_irrbb/params.py`.

| Parameter | Value | Citation |
|---|---|---|
| Time buckets | 19; midpoints 0.0028, 0.0417, 0.1667, 0.375, 0.625, 0.875, 1.25, 1.75, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 12.5, 17.5, 25 years | SEOJK Lampiran II C.3.b Tabel 1 |
| Shock sizes IDR (parallel / short / long) | 400 / 500 / 350 bp | SEOJK Lampiran II D.3.f Tabel 5 |
| Shock sizes USD | 200 / 300 / 150 bp | same |
| Decay constant x | 4 years | SEOJK D.3.d |
| Post-shock floor | 0% | SEOJK D.3.e |
| NMD caps (core share / average maturity) | retail transactional 90% / 5.0y; retail non-transactional 70% / 4.5y; wholesale 50% / 4.0y | SEOJK C.5 Tabel 2 (identical to BCBS SRP31.107/110 Table 4) |
| Non-core NMD | overnight bucket | SEOJK C.5.a.5 |
| Outlier test | max dEVE > 15% of Tier 1 | SEOJK Bagian IV.2 |
| Currency aggregation | per scenario, sum of currency losses only; worst scenario | SEOJK C.1.e Tahap 5 |
| dNII | 12 months, constant balance sheet, parallel up and down | SEOJK Lampiran IV item 2 |

Note on BCBS: SRP31.90 Table 2 as currently published (2024 recalibration, effective 2026-01-01) gives USD 200/300/225 and IDR 400/500/300 bp. SEOJK 12/2018 predates that recalibration. The engine keeps the SEOJK values (USD long 150, IDR long 350) as the binding Indonesian text; the difference is recorded in DECISIONS.md.

## Shock scenarios

With $S_{short}(t)=e^{-t/4}$ and $S_{long}(t)=1-e^{-t/4}$, $\Delta R_{short}=R_{short}S_{short}(t)$, $\Delta R_{long}=R_{long}S_{long}(t)$:

- parallel up/down: $\pm R_{parallel}$
- short up/down: $\pm\Delta R_{short}(t)$
- steepener: $-0.65|\Delta R_{short}|+0.9|\Delta R_{long}|$
- flattener: $+0.8|\Delta R_{short}|-0.6|\Delta R_{long}|$

SEOJK defines the long shock only through the steepener/flattener formulas. $S_{long}=1-S_{short}$ reproduces the printed worked example (100 bp shocks, t = 3.5y: +25.4 bp and -1.6 bp); this is tested. Post-shock rate: $\max(z+\Delta R, 0)$.

## EVE

Cash flows are slotted into the 19 buckets and discounted at bucket midpoints $m_b$ with continuous-compounded zero rates:

$$PV=\sum_b CF_b\,e^{-z(m_b)\,m_b},\qquad \Delta EVE_{i,c}=EVE^{shock}_{i,c}-EVE^{base}_c,\quad EVE=PV_A-PV_L.$$

Sign: $\Delta EVE<0$ is a loss. SEOJK and BCA print losses as positive; `reported_vs_model` and `combined_loss` use the loss-positive convention. Aggregation: $\text{Loss}_i=\sum_c\max(0,-\Delta EVE_{i,c})$ in IDR bn, risk measure $=\max_i \text{Loss}_i$, reported as % of consolidated Tier 1 (IDR 275,068.739 bn, 2026-09-30).

Contract cash flows: fixed contracts pay principal (bullet or linear) and interest at the par risk-free rate for their average life (commercial margins excluded, so a fixed contract is near par at inception). Floating contracts are slotted at the next reset date for the full notional, no margin flows. Non-maturity deposits (NMD) pay no interest in the EVE ladder.

Midpoint-slotting error. Slotting a flow at the bucket midpoint instead of its exact date biases base values. A 5-year bullet at par coupon has principal at exactly 5.0 years, which falls in the (4, 5] bucket and is discounted at 4.5 years, so its bucketed value is about 2.9 per 100 above the exact value (103.4 vs 100.5); a pay-fixed swap built from such a leg shows about -4.9 per 100 at inception. In dEVE the effect is much smaller: on a 40-bond test portfolio (4,000 notional, maturities 1-15 years) the bucketed dEVE differs from the exact-time dEVE by under 1% of dEVE in four scenarios (parallel up -782.2 vs -781.4, parallel down +1,082 vs +1,087, steepener -385.5 vs -386.4, short up -213.9 vs -212.8; test `test_bucketed_delta_eve_close_to_exact_time_delta_eve`), i.e. under 0.2% of notional, while the base-value error on that portfolio is about 0.5% of notional. The method error therefore matters for levels, not for the scenario deltas the regulation measures.

## NMD

Core share and core average maturity are expressed as fractions of the SEOJK category caps (`core_fraction`, `avg_mat_fraction`; 1.0 = cap, never above). Core balances are slotted uniformly on $[1, h]$ years; $h$ is solved by bisection so the midpoint-weighted mean maturity equals the chosen average maturity (test: equals it to 1e-4). Non-core goes to the overnight bucket. Giro is mapped to wholesale and savings (tabungan) to retail transactional; no retail non-transactional balance is assigned because the disclosure has no such split (the category is implemented and tested).

## NII

$$\Delta NII=\sum_b (A_b-L_b)\,\big[\max(z_b+\Delta,0)-z_b\big]\,(1-m_b),\quad m_b<1$$

over principal/repricing amounts only. Constant balance sheet: maturing and repricing amounts are replaced at the shocked rate. Core NMD (slotted beyond one year) does not reprice within 12 months; non-core NMD does. BCA's NII table uses the same loss-positive footnote as its EVE table (positive = potential loss; the ratio 2.51% = 2,216,850 / 88,330,685 projected income confirms the convention for the parallel-up IDR entry). With core NMD at the SEOJK caps the engine gives a 12-month IDR dNII roughly 7 times BCA's magnitude and of the opposite sign; the cause is the NMD assumption, not a bucketing or sign error: at the caps most deposits are core and do not reprice, so the book is asset-sensitive, whereas BCA's number implies liabilities repricing about as fast as assets. The fitted core share (about a third of the cap in IDR) removes the gap.

## Discount curves

Par yields are bootstrapped on a semiannual grid: simple yields up to 1 year, then $DF_n=(1-c\sum_{i<n}DF_i)/(1+c)$ with $c$=par/2; zeros are continuous-compounded and linearly interpolated. IDR input: PHEI IGSYC par yields 1Y-30Y at the 2026-11-30 close (reprinted by BCA Sekuritas, secondary reprint of a primary curve), plus two money-market proxies for the short end: the SRBI 3M secondary yield (6.48%, 2026-11-30) and the SRBI 6M auction yield (6.67833%, 2026-11-20). USD input: US Treasury par yields, 14 tenors (2026-11-30, primary). The bootstrap uses monthly nodes up to one year and semiannual coupon dates beyond.

## Synthetic book and calibration

Seeded RNG (`default_rng(20261130)`). Contracts in each product line are lognormal notionals rescaled to the sourced total.

Step (a): anchoring to disclosed repricing. Loan maturity bands come from BCA's Note 42 profile, the floating/fixed loan mix and the reset mix from the repricing gap table (section d.ii, 2026-09-30), and time-deposit tenors from the same table. Fixed-rate securities are placed so that total fixed assets follow the disclosed band shares (up to 3 months 16.1%, 3 months to 1 year 16.1%, beyond 1 year 67.8% of fixed assets): each band's target minus fixed loans and money-market items is the securities residual, rescaled to the securities total. The summary field `calibration.repricing_band_check` compares the model's contractual asset bands (five bands, shares of interest-bearing assets) with the disclosed table; differences are within about 3 percentage points because the disclosed table includes trading assets and funds outside the modelled scope. Derived: fixed share of loans = (fixed assets in the repricing table - securities)/gross loans = 24.8%.

Step (b): fitted behavioural parameters. Three parameters per currency are not observable: `core_fraction` (core share of the SEOJK cap), `avg_mat_fraction` (core average maturity as a fraction of the cap), and the upper residual maturity of securities beyond one year (uniform from 1 year). They are fitted by bounded least squares (`scipy.optimize.least_squares`, three starts) to BCA's consolidated 2026-06-30 dEVE in six scenarios and dNII in two, per currency, in the loss-positive convention, with residuals scaled by 2,000 IDR bn (IDR) or 200 IDR bn (USD). Bounds: core fraction 0.05-1.0, maturity fraction 0.30-1.0 (SEOJK caps never exceeded), securities upper bound 1.5-30 years. The fit is in-sample: it is run on the same disclosure it is compared with, with 8 targets and 3 free parameters per currency, so the residuals show internal consistency, not predictive validity. Fitted values and residuals are in `calibration` and `data/processed/fitted_behaviour.json`; the uncalibrated run (core NMD at the caps, securities uniform 1-10 years) is kept as `reported_vs_model.uncalibrated_regulatory_max_nmd`. The date mismatch (targets 2026-06-30, book 2026-09-30) is part of the residual.

Rupiah/USD split uses the disclosed currency splits of loans, securities and deposits; the USD liquid pool is the plug (FX deposits minus FX loans minus FX securities).
