---
title: "Building a Standardised IRRBB Engine for an Indonesian Bank: Repricing Ladder, dEVE and dNII"
description: "A reproducible implementation of the SEOJK 12/SEOJK.03/2018 standardised IRRBB framework, run on a synthetic book calibrated to Bank Central Asia's 2026 disclosures, with the calibration and its limits shown in full."
pubDate: 2026-12-10
author: "Fajaranz"
tags: ["alm", "treasury", "irrbb", "python", "risk"]
image:
  url: "/api/images/irrbb-repricing-engine.png"
  alt: "Repricing ladder of IDR assets and liabilities across 19 time buckets with the cumulative gap line"
---

Interest rate risk in the banking book (IRRBB) is the exposure of a bank's capital and earnings to rate moves on positions it does not trade. In Indonesia the standardised measurement method sits in Surat Edaran OJK 12/SEOJK.03/2018, which follows the Basel Committee's SRP31. I implemented that method as a small Python package, `alm_irrbb`, and ran it on a book scaled to Bank Central Asia's (BCA) published figures. This post explains the method, shows the code that matters, and reports how far the engine agrees with BCA's own disclosure before and after fitting three behavioural parameters per currency.

Repository: [github.com/alfajr666/alm-irrbb-repricing-engine](https://github.com/alfajr666/alm-irrbb-repricing-engine). Notebook: [Open in Colab](https://colab.research.google.com/github/alfajr666/alm-irrbb-repricing-engine/blob/main/notebooks/irrbb_repricing_ladder.ipynb). Data cutoff: 30 November 2026.

## What the regulation asks for

The standard has two outputs. The first is the change in economic value of equity (ΔEVE) under six prescribed shocks. The second is the change in net interest income (ΔNII) over twelve months under two parallel shocks, holding the balance sheet constant.

For EVE, a bank slots every interest-sensitive cash flow into 19 time buckets, from overnight to beyond 20 years. Each bucket has a midpoint, for example 4.5 years for the bucket between four and five years. Cash flows are discounted at the midpoint with a risk-free zero rate, once with the base curve and once with the shocked curve.

The shock sizes per currency are in Table 5 of Lampiran II. For rupiah the parallel, short and long shocks are 400, 500 and 350 basis points. For US dollars they are 200, 300 and 150. With $S_{short}(t)=e^{-t/4}$ and $S_{long}(t)=1-S_{short}(t)$, the six scenarios are:

- parallel up and down: $\pm R_{parallel}$;
- short rate up and down: $\pm R_{short}\,S_{short}(t)$;
- steepener: $-0.65\,|\Delta R_{short}(t)| + 0.9\,|\Delta R_{long}(t)|$;
- flattener: $+0.8\,|\Delta R_{short}(t)| - 0.6\,|\Delta R_{long}(t)|$.

Post-shock rates are floored at zero. The text I could retrieve states the short-rate shape and the steepener and flattener coefficients but gives the long-rate shape only through a worked example: a 100 basis point short and long shock at 3.5 years produces +25.4 and -1.6 basis points. Only $S_{long}=1-e^{-t/4}$ reproduces those two numbers, so that is the form used, and a unit test checks it.

One more detail matters for a multi-currency bank. The aggregate EVE risk measure sums the losses across currencies within each scenario, ignores gains, and takes the worst scenario:

$$\text{EVE risk}=\max_i\ \sum_c \max\!\big(0,\,-\Delta EVE_{i,c}\big).$$

A gain in dollars therefore never offsets a loss in rupiah. The result is compared with 15% of Tier 1 capital in the outlier test.

## The code that matters

The shock function is a direct transcription of the formulas:

```python
def shock_vector(scenario, t_years, sizes):
    t = np.asarray(t_years, dtype=float)
    d_short = sizes.short_dec * s_short(t)
    d_long = sizes.long_dec * s_long(t)
    if scenario == "steepener":
        return STEEPENER_SHORT_COEF * np.abs(d_short) + STEEPENER_LONG_COEF * np.abs(d_long)
    ...
```

Bucketed present value is a dot product of the 19-element cash-flow vector with midpoint discount factors:

```python
def pv_buckets(bucket_cf, curve, delta_dec=None, floor_dec=POST_SHOCK_FLOOR_DEC):
    mid = buckets.MIDPOINTS
    z = curve.zero(mid)
    if delta_dec is not None:
        z = shocked_rate(z, delta_dec, floor_dec)
    return float((bucket_cf * np.exp(-z * mid)).sum())
```

ΔEVE is shocked EVE minus base EVE, where EVE is the present value of assets minus the present value of liabilities. In the engine a negative number is a loss. SEOJK and BCA print losses as positive, so every comparison with BCA converts to that convention first.

Floating-rate contracts are slotted at their next reset date for the full notional, with no margin flows. Fixed-rate contracts pay principal and interest at the par risk-free rate for their average life, so a fixed contract starts close to par and commercial margins stay out of the calculation. BCA states that it does not include commercial margins either.

## Non-maturity deposits

Demand and savings deposits have no contractual maturity, yet they fund most of an Indonesian bank's balance sheet. SEOJK treats them with caps. A retail transactional deposit can be at most 90% core with an average maturity of at most 5 years. Retail non-transactional is 70% and 4.5 years, wholesale is 50% and 4 years. The non-core part goes into the overnight bucket.

The engine slots the core part uniformly from one year to a horizon $h$. It solves $h$ by bisection so that the midpoint-weighted mean maturity equals the chosen average maturity, and a test checks this to four decimals. The core share and the average maturity are expressed as fractions of the SEOJK caps and can never exceed them. BCA's disclosure describes the same shape: uniform slotting above one year, 4 years average, 7 years longest.

The retail and wholesale split of BCA's deposits is not disclosed. I mapped giro (demand deposits) to wholesale and savings to retail transactional, an assumption listed in `docs/DECISIONS.md`. With the fitted parameters described below, the rupiah book has 602,636 IDR bn of savings of which 197,823 is core (3.8 years average), and 394,732 IDR bn of giro of which 71,987 is core (3.0 years average).

## The synthetic book and its calibration

The disclosure gives aggregates, not contracts. I generated 11,904 synthetic contracts with a seeded random number generator and rescaled every product line so its total equals the disclosed figure. A test checks the sums to 0.01%.

The inputs from BCA's consolidated statements at 30 September 2026 are loans by currency (984,142 IDR bn in rupiah, 55,301 IDR bn in foreign currency), securities by type, deposits by type and currency, a loan maturity profile and a repricing gap table. The fixed share of loans is derived rather than assumed: fixed-rate assets in the repricing table minus the securities portfolio, divided by gross loans, gives 24.8%.

The first calibration step anchors repricing to the disclosed table. Fixed-rate securities are placed so that total fixed assets follow the disclosed band shares. The model's five asset bands then track the disclosed shares within about three percentage points. For example the share of interest-bearing assets that is fixed-rate beyond one year is 29.4% in the table and 26.4% in the model, and floating up to three months is 54.8% against 57.1%. The remaining gap exists because the disclosed table also contains trading assets and funds that I exclude.

The US dollar side is converted at the JISDOR rate of 18,392 rupiah per dollar on 30 November 2026. The dollar liquid pool is a plug: foreign-currency deposits minus foreign-currency loans and securities. BCA does not disclose the currency split of its placements, so this plug is an assumption. Tier 1 capital is 275,068.739 IDR bn (consolidated, 30 September 2026).

### What remains unobservable, and how I fitted it

Three things the disclosure does not reveal drive the answer: how much of the deposit base is core, how long the core is slotted, and how long the securities beyond one year run. The first version of this engine took the SEOJK caps for deposits (90%, 70% and 50% core) and a uniform 1 to 10 year securities ladder. That version produced the wrong rupiah sign in four of six scenarios, and a 12-month net interest income change roughly seven times BCA's size, as described below.

I then fitted these three parameters per currency by bounded least squares to BCA's consolidated June 2026 table: six dEVE scenarios and two dNII scenarios. The fitted rupiah values are a core share of 0.36 of the cap, a core average maturity of 0.76 of the cap, and an upper maturity of 1.6 years for securities beyond one year. The dollar values are 0.99, 0.85 and 1.5 years, and the last one sits on its lower bound. The caps are never exceeded.

This is an in-sample fit: 3 parameters against 8 targets per currency, and the targets are the same numbers I then compare with. The fitted values act as effective parameters. They also absorb hedges, deposit pass-through and trading positions that the engine does not model, so they should not be read as measurements of BCA's balance sheet. The fitted securities range in particular is shorter than one would expect from a government bond portfolio, which is a signal that something else in the real book is shortening the asset side.

## Results

The engine's ΔEVE by scenario as a share of Tier 1, with a negative sign meaning a loss:

| Scenario | IDR | USD |
|---|---|---|
| Parallel up | -4.66% | +0.97% |
| Parallel down | +6.36% | -1.04% |
| Steepener | +1.54% | +0.10% |
| Flattener | -1.87% | +0.13% |
| Short up | -4.05% | +0.52% |
| Short down | +4.10% | -0.54% |

The aggregate worst case is parallel up, a loss of 12,831 IDR bn or 4.66% of Tier 1. That is below the 15% outlier threshold. The twelve-month ΔNII for a parallel move in rupiah is -2,103 IDR bn for an increase and +2,103 IDR bn for a decrease. For dollars the move is +44.8 USD mn for an increase and -44.8 USD mn for a decrease.

## Comparison with BCA's own numbers

BCA's June 2026 consolidated IRRBB table is the latest available, since consolidated IRRBB is published semiannually. BCA prints losses as positive and its footnote applies to both the EVE and the NII table. The NII ratio (2.51% of projected income) confirms the convention for the parallel-up entry. I convert the engine to the same convention before comparing.

After the fit the signs agree in every scenario for both currencies. In rupiah, BCA's parallel-up EVE loss is 13,762 IDR bn and the engine gives 12,831. The parallel-down gain is 16,596 against 17,501, the flattener loss is 5,267 against 5,141, and the short-up loss is 11,334 against 11,142. The rupiah NII loss under a parallel rise is 2,217 against 2,103. The largest absolute rupiah residual is 931 IDR bn and the largest dollar residual is 119 IDR bn.

Two reservations apply. The fit is in-sample, so this agreement shows that the structure can reproduce the disclosure, not that the structure predicts it. And the disclosure is dated 30 June while the balance sheet is dated 30 September, so part of every residual is the date mismatch.

The uncalibrated run is the more informative result. With core deposits at the regulatory caps and securities spread over 1 to 10 years, the aggregate worst loss is 23,837 IDR bn (8.67% of Tier 1) under parallel down, and the engine shows gains where BCA reports losses in parallel up and short up. The twelve-month rupiah NII under parallel up is a gain of 16,641 IDR bn against BCA's 2,217 loss. That is about seven times BCA's magnitude with the opposite sign.

The cause is the deposit assumption and not a bucketing or sign error. At the caps most deposits are core. Core deposits are slotted beyond one year and do not reprice within twelve months, so the book looks asset-sensitive in NII and liability-long in EVE. BCA's numbers imply liabilities that reprice about as fast as assets. Lowering the core share toward one third of the cap removes the discrepancy.

Sensitivity to the fitted inputs is large, which is the main message of this section. With the rupiah core share set at 0.25, 0.5, 0.75 and 1.0 of the cap, and everything else as fitted, the aggregate worst loss is 21,064, 6,236, 17,895 and 39,013 IDR bn. With the securities upper bound at 1.5, 3, 5, 10 and 20 years it is 12,349, 17,816, 24,505, 37,509 and 53,921 IDR bn. A published IRRBB number for a bank with this much non-maturity funding depends heavily on assumptions that the disclosure does not reveal.

## Limitations

- The calibration is in-sample and its parameters are effective, not observed. Out-of-sample validation would need a second disclosure date, which I do not have.
- Regulatory text was obtained through a web fetch tool that returns extracts. The Tabel 5 shock sizes, the Tabel 2 deposit caps, the zero floor and the aggregation rule were checked against the OJK PDF by the project architect.
- The Basel Framework as currently published lists a US dollar long shock of 225 and a rupiah long shock of 300 basis points, reflecting its 2024 recalibration. SEOJK Table 5 says 150 and 350. I use SEOJK as the binding text for an Indonesian bank.
- The midpoint method biases base values. A 5-year bullet at a par coupon values about 2.9 per 100 above its exact value because the principal at 5.0 years is discounted at the 4.5 year midpoint. The effect on ΔEVE is small: on a 40-bond test portfolio the bucketed and exact-time ΔEVE differ by under 1% in four scenarios.
- Behavioural options (prepayment, early withdrawal) are not modelled beyond the NMD treatment.
- The synthetic book is not BCA's book, and the securities ladder is the least constrained part of it.

## Data

All inputs are listed with URL, as-of date and primary or secondary status in `data/raw/SOURCES.md`.

- Regulation: OJK SEOJK 12/SEOJK.03/2018, Lampiran II; BIS Basel Framework SRP31.
- BCA: consolidated financial statements at 30 September 2026 (Notes 12, 14, 19, 42 and the repricing gap table); Pillar 3 report at 30 September 2026 for Tier 1; Pillar 3 report at 30 June 2026 for the IRRBB table.
- Bank Indonesia: JISDOR of 18,392 on 30 November 2026; BI-Rate of 6.00% decided on 18 November 2026.
- US Treasury: par yield curve for 30 November 2026.
- Indonesian government yields: the PHEI IGSYC par yield curve at the 30 November 2026 close, as reprinted in the BCA Sekuritas FI Daily Notes of 1 December 2026 (secondary reprint of a primary curve, 1 to 30 years). For the short end I use two Bank Indonesia SRBI yields as money-market proxies: 6.48% for three months on 30 November and 6.67833% for six months from the 20 November auction.

The full list of gaps and decisions is in `docs/DATA_GAPS.md` and `docs/DECISIONS.md`. Every number in this post comes from `outputs/summary.json` or `SOURCES.md`.
