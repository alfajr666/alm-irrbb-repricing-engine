---
title: "The 40 Basis Point Squeeze: What a Rate Hike Does to a Fixed-Rate-Heavy Bank"
description: "An illustrative story of a bank whose funding reprices faster than its loans, what a 200 basis point hike does to its margin and capital, and what two fixes cost."
pubDate: 2026-12-12
author: "Fajaranz"
tags: ["alm", "treasury", "irrbb", "case study", "risk"]
image:
  url: "/api/images/forty-bps-squeeze.png"
  alt: "Bars comparing net interest margin change and worst economic value loss before and after two hedging actions"
---

*Illustrative scenario. The bank and characters are fictional; balance sheet scale is calibrated to public Q3 2026 disclosures.*

Bank Nusantara Sejahtera is a fictional bank of the size of a large Indonesian lender. Its model is a mortgage-and-vehicle franchise: long, fixed-rate loans, funded by a deposit base that looks much like that of its larger peers. In November 2026 Bank Indonesia raised its policy rate by 25 basis points to 6.00%. The Head of Treasury asked a question that the budget had not covered: what if this is the start of a cycle?

## The meeting

The Asset and Liability Committee met on a Monday. The Head of Treasury opened with one slide.

"If rates rise 200 basis points and stay there, our net interest income over the next twelve months falls by 40 basis points of earning assets," she said. "That is 1,654 billion rupiah."

The CFO asked for the plain-language version. The Head of Treasury gave it. About 63% of the loan book is fixed rate. Most of the funding is current and savings money, and the model assumes that only a minority of it is truly sticky, meaning that depositors would demand a higher rate on the rest within months. When rates rise, the bank pays more on its funding quickly and earns more on its loans slowly. The squeeze is the gap between the two speeds.

The Chief Risk Officer (CRO) added the second number. Under the regulator's own standardised test, the worst of six shocks reduces the bank's economic value of equity by 17.2% of Tier 1 capital. The supervisory outlier threshold is 15%.

"The earnings problem is a one-year problem," the CRO said. "The capital problem does not go away when the year ends."

The Head of Corporate Banking asked the obvious question: did the bank have to stop writing fixed-rate loans? Nobody wanted that, because fixed-rate lending was the franchise.

## What the numbers say, and what they do not

The figures came from an engine that follows the regulator's standardised method. It slots every asset and liability into 19 time buckets, shocks the rate curve, and measures the change in value and in twelve-month interest income. The bank's book was scaled to 30% of a large listed Indonesian bank's public balance sheet, so its Tier 1 capital in the model is 82,521 billion rupiah. The deposit behaviour was fitted to what that larger bank publishes about its own sensitivity, and the fixed-loan share was set for the story. Neither describes a real institution.

The CRO was careful about limits. The 200 basis point hike is a what-if chosen by the committee, not a regulatory scenario. The engine does not model customers prepaying loans or withdrawing deposits early. The deposit assumption matters most: in the same engine, changing how much of the deposit base is treated as sticky moves the worst-case value loss of the real-bank calibration between 6,236 billion and 39,013 billion rupiah across the range tested. No model replaces judgement about how fast depositors would demand higher rates.

## Two options

Treasury brought two mitigants, each tested on the same book.

**Option A: a pay-fixed interest rate swap.** The bank pays a fixed rate and receives a floating rate on a notional amount. When rates rise, the floating leg earns more while the fixed payment stays put. The Head of Treasury sized the swap to halve the earnings loss in the hike scenario. That needs a notional of 49,616 billion rupiah.

She then compared tenors from two to twenty years. The worst value loss was 11,253 billion rupiah with a two-year swap, 9,978 with three years, 7,224 with five, 5,091 with seven, 4,599 with ten, 6,844 with fifteen and 9,645 with twenty. The answer is interior to the range: a very long swap starts to hurt in a falling-rate scenario. She chose ten years. The cost is the carry: paying the fixed rate and receiving the shorter floating rate costs about 645 billion rupiah a year in the base case.

After the swap, the margin loss in the hike falls from 40 to 20 basis points, and the worst economic value loss falls from 17.2% to 5.6% of Tier 1. That is well under the 15% line.

**Option B: converting part of the fixed loan book to floating.** The Head of Corporate Banking offered to move 35% of the fixed loans, 65,101 billion rupiah, to floating rates tied to a three-month reference, in exchange for a concession of 15 basis points on the converted amount. That concession is a fictional assumption, and it costs about 98 billion rupiah a year.

Alone, the conversion cuts the margin loss to 23 basis points. The worst economic value loss falls to 10.3% of Tier 1, inside the line. It is cheaper than the swap, and it leaves roughly half of the earnings exposure in place.

## The combination

Together the two actions leave a margin loss of 3 basis points in the hike scenario. In rupiah terms the twelve-month earnings loss drops from 1,654 billion to 128 billion.

The combination is not strictly better on capital. The worst value loss is 6.4% of Tier 1 with both actions, against 5.6% with the swap alone, because converting loans to floating shortens the asset side and makes a flattening of the curve the binding scenario. The CRO noted the difference. It is small, and both figures are far from the threshold.

The CFO did the arithmetic on the carry and the concession. About 743 billion rupiah a year before tax buys protection against a 1,654 billion rupiah loss in the hike case. If rates stay flat, the bank pays the premium and receives nothing visible in return. The CFO's view was that this is what insurance looks like on a bank's income statement.

The CRO's view was different: the capital number was the one that mattered. Without action, the bank would be an outlier against the supervisory test, and an outlier invites a conversation with the supervisor about capital that nobody wanted.

## What the committee did not know

Three things limit the conclusion, and the CRO listed them in the minutes.

First, the model assumes that deposits behave according to a pattern fitted to a larger bank's disclosure. If this bank's depositors are more rate-sensitive, the real exposure is larger. The same engine is very sensitive to this assumption.

Second, the swap is sized to a 200 basis point hike. If rates fall instead, the swap loses money. The test of all six regulatory shocks shows that the combined action keeps the worst case at 6.4% of Tier 1, but it does not remove the risk of a falling-rate path.

Third, the engine's agreement with the larger bank's published figures comes from fitting three behavioural parameters per currency to those same figures. Without the fit, the engine gets the sign of the rupiah value change wrong in four of six scenarios. The calibration is a reasonable description of how that bank reports, not a proof that the engine forecasts any bank.

## Decisions

| Decision | Owner | Cost |
|---|---|---|
| Execute a ten-year pay-fixed swap, 49,616 billion rupiah notional | Head of Treasury | About 645 billion rupiah a year in carry |
| Convert 35% of fixed loans, 65,101 billion rupiah, to floating at a 15 basis point concession | Head of Corporate Banking | About 98 billion rupiah a year |
| Report the worst-case value loss against the 15% threshold at every committee, with the deposit assumption stated | CRO | No direct cost; reporting time |
| Approve the combined premium of about 743 billion rupiah a year against a 1,654 billion rupiah earnings exposure | CFO | Reduces pre-tax income if rates stay flat |

The committee approved all four items and asked Treasury to return in a quarter with an update on deposit behaviour. The Head of Treasury's closing line was short: the bank had not removed the exposure, it had decided how much of it to keep.
