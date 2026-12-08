---
title: "The 34 Basis Point Squeeze: What a Rate Hike Does to a Fixed-Rate-Heavy Bank"
description: "An illustrative story of a bank whose funding reprices faster than its loans, what a repeat of Bank Indonesia's 2022-23 tightening does to its margin and capital, and what two fixes cost."
pubDate: 2026-12-12
author: "Fajaranz"
tags: ["alm", "treasury", "irrbb", "case study", "risk"]
image:
  url: "/api/images/thirty-four-bps-squeeze.png"
  alt: "Bars comparing net interest margin change and worst economic value loss before and after two hedging actions"
---

*Illustrative scenario. The bank and characters are fictional. Its balance sheet is scaled from BCA's public Q3 2026 disclosures; its fixed-rate loan share is BRI's, and the rate hike is the size of Bank Indonesia's 2022-23 cycle.*

Bank Nusantara Sejahtera is a fictional bank of the size of a large Indonesian lender. About half of its loans carry fixed rates, mostly small-business and consumer credit. The share, 51.2%, is the one Bank Rakyat Indonesia reports for its conventional loans at 30 September 2026, the highest among the large banks that publish the split. BCA, by comparison, reports 23.5%. Its funding looks much like that of its larger peers: mostly current and savings accounts.

In November 2026 Bank Indonesia raised its policy rate by 25 basis points to 6.00%. The Head of Treasury asked a question that the budget had not covered: what if this is the start of a cycle?

## The meeting

The Asset and Liability Committee met on a Monday. The Head of Treasury opened with one slide.

"The last full tightening cycle took the policy rate up 225 basis points, from August 2022 to January 2023," she said. "If that happens again and rates stay there, our net interest income over the next twelve months falls by 34 basis points of earning assets. That is 1,384 billion rupiah."

The CFO asked for the plain-language version. The Head of Treasury gave it. Half of the loan book is fixed rate. Most of the funding is current and savings money, and the model assumes that only a minority of it is truly sticky: depositors would demand a higher rate on the rest within months. When rates rise, the bank pays more on its funding quickly and earns more on its loans slowly. The squeeze is the gap between the two speeds.

The Chief Risk Officer (CRO) added the second number. Under the regulator's standardised test, the worst of six shocks reduces the bank's economic value of equity by 13.2% of Tier 1 capital. The supervisory outlier threshold is 15%.

"We pass," the CRO said. "With less than two points to spare. The earnings problem is a one-year problem. The capital number is where the supervisor looks, and it does not go away when the year ends."

The Head of Corporate Banking asked the obvious question: did the bank have to stop writing fixed-rate loans? Nobody wanted that, because fixed-rate small-business lending was the franchise.

## What the numbers say, and what they do not

The figures came from an engine that follows the regulator's standardised method. It slots every asset and liability into 19 time buckets, shocks the rate curve, and measures the change in value and in twelve-month interest income. The bank's book was scaled to 30% of a large listed Indonesian bank's public balance sheet, so its Tier 1 capital in the model is 82,521 billion rupiah. The deposit behaviour was fitted to what that larger bank publishes about its own sensitivity. The fixed-loan share and the hike size are real figures taken from elsewhere: a different bank's disclosure and Bank Indonesia's own record. The combination describes no real institution.

The CRO was careful about limits. The 225 basis point hike is a historical what-if, not a regulatory scenario. The engine does not model customers prepaying loans or withdrawing deposits early. The deposit assumption matters most: in the same engine, changing how much of the deposit base is treated as sticky moves the worst-case value loss of the real-bank calibration between 6,236 billion and 39,013 billion rupiah across the range tested. No model replaces judgement about how fast depositors would demand higher rates.

## Two options

Treasury brought two mitigants, each tested on the same book.

**Option A: a pay-fixed interest rate swap.** The bank pays a fixed rate and receives a floating rate on a notional amount. When rates rise, the floating leg earns more while the fixed payment stays put. The Head of Treasury sized the swap to halve the earnings loss in the hike scenario. That needs a notional of 36,902 billion rupiah.

She then compared tenors from two to twenty years. The worst value loss was 8,762 billion rupiah with a two-year swap, 7,814 with three years, 5,765 with five, 4,179 with seven, 4,104 with ten, 5,704 with fifteen and 7,788 with twenty. The answer is interior to the range: a very long swap starts to hurt in a falling-rate scenario. Seven and ten years are almost level; she chose ten. The cost is the carry: paying the fixed rate and receiving the shorter floating rate costs about 480 billion rupiah a year in the base case.

After the swap, the margin loss in the hike falls from 34 to 17 basis points, and the worst economic value loss falls from 13.2% to 5.0% of Tier 1.

**Option B: converting part of the fixed loan book to floating.** The Head of Corporate Banking offered to move 35% of the fixed loans, 52,874 billion rupiah, to floating rates tied to a three-month reference, in exchange for a concession of 15 basis points on the converted amount. The fraction and the concession are assumptions of the story, not market terms. The concession costs about 79 billion rupiah a year.

Alone, the conversion cuts the margin loss to 18 basis points and the worst economic value loss to 7.6% of Tier 1. It is far cheaper than the swap and does almost as much for earnings, but less for capital.

## The combination

Together the two actions leave a margin loss of about one basis point in the hike scenario. In rupiah terms the twelve-month earnings loss drops from 1,384 billion to 48 billion.

The combination is not strictly better on capital. The worst value loss is 5.6% of Tier 1 with both actions, against 5.0% with the swap alone, because converting loans to floating shortens the asset side and makes a flattening of the curve the binding scenario. The CRO noted the difference. It is small, and both figures are far from the threshold.

The CFO did the arithmetic on the carry and the concession. About 559 billion rupiah a year before tax buys protection against a 1,384 billion rupiah loss in the hike case. If rates stay flat, the bank pays the premium and receives nothing visible in return. The CFO's view was that this is what insurance looks like on a bank's income statement, and that the conversion alone, at 79 billion, was the better first step.

The CRO's view was different. Before any action the bank sits 1.8 points under the outlier line. A small change in the deposit assumption, or a book that grows faster on the fixed side, would put it over. The swap is what moves the capital number decisively.

## What the committee did not know

Three things limit the conclusion, and the CRO listed them in the minutes.

First, the model assumes that deposits behave according to a pattern fitted to a larger bank's disclosure. If this bank's depositors are more rate-sensitive, the real exposure is larger. The same engine is very sensitive to this assumption.

Second, the swap is sized to a 225 basis point hike. If rates fall instead, the swap loses money. The test of all six regulatory shocks shows that the combined action keeps the worst case at 5.6% of Tier 1, but it does not remove the risk of a falling-rate path.

Third, the engine's agreement with the larger bank's published figures comes from fitting three behavioural parameters per currency to those same figures. Without the fit, the engine gets the sign of the rupiah value change wrong in four of six scenarios. The calibration is a reasonable description of how that bank reports, not a proof that the engine forecasts any bank.

## Decisions

| Decision | Owner | Cost |
|---|---|---|
| Convert 35% of fixed loans, 52,874 billion rupiah, to floating at a 15 basis point concession | Head of Corporate Banking | About 79 billion rupiah a year |
| Execute a ten-year pay-fixed swap, 36,902 billion rupiah notional | Head of Treasury | About 480 billion rupiah a year in carry |
| Report the worst-case value loss against the 15% threshold at every committee, with the deposit assumption stated | CRO | No direct cost; reporting time |
| Approve the combined premium of about 559 billion rupiah a year against a 1,384 billion rupiah earnings exposure | CFO | Reduces pre-tax income if rates stay flat |

The committee approved all four items and asked Treasury to return in a quarter with an update on deposit behaviour. The Head of Treasury's closing line was short: the bank had not removed the exposure, it had decided how much of it to keep.

*Sources: BRI interim consolidated financial statements, 30 September 2026, Note 39 (fixed-rate share); Bank Indonesia press release No.25/13/DKom, 19 January 2023 (the 225 basis point cycle); BCA Q3 2026 disclosures (balance sheet scale and deposit behaviour).*
