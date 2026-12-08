# Regulatory parameters as retrieved (transcription)

The shell cannot download PDFs. The texts below were read through the WebFetch tool
(retrieval date 2026-12-08) and transcribed here. WebFetch returns a model-written
extract of the page, not the raw bytes, so each value should be re-checked against the PDF
before external publication. All items were internally consistent (see the worked-example
check in docs/METHODOLOGY.md).

## SEOJK 12/SEOJK.03/2018 (OJK), Lampiran II

URL: https://www.ojk.go.id/id/regulasi/Documents/Pages/Penerapan-Manajemen-Risiko-Pengukuran-Risiko-Pendekatan-Standar-untuk-Risiko-Suku-Bunga-dalam-Banking-Book-bagi-Bank-Umum/seojk%2012-2018.pdf

### C.3.b Tabel 1: 19 time buckets (midpoint in years)
1 Overnight 0.0028; 2 >O/N-1M 0.0417; 3 >1M-3M 0.1667; 4 >3M-6M 0.375; 5 >6M-9M 0.625;
6 >9M-1Y 0.875; 7 >1Y-1.5Y 1.25; 8 >1.5Y-2Y 1.75; 9 >2Y-3Y 2.5; 10 >3Y-4Y 3.5; 11 >4Y-5Y 4.5;
12 >5Y-6Y 5.5; 13 >6Y-7Y 6.5; 14 >7Y-8Y 7.5; 15 >8Y-9Y 8.5; 16 >9Y-10Y 9.5; 17 >10Y-15Y 12.5;
18 >15Y-20Y 17.5; 19 >20Y 25.

### D.3.d Scenario formulas
- Parallel up/down: dR = +/- R_parallel
- Short up/down: dR_short(t) = +/- R_short * S_short(t), S_short(t) = exp(-t/x), x = 4
- Steepener: -0.65*|dR_short(t)| + 0.9*|dR_long(t)|
- Flattener: +0.8*|dR_short(t)| - 0.6*|dR_long(t)|
- The text defines the long-rate shock only through these formulas. The worked example
  (short shock 100 bp, long shock 100 bp, t = 3.5y) gives +25.4 bp (steepener) and -1.6 bp
  (flattener), which is only reproduced with S_long(t) = 1 - exp(-t/x). That is the form used.

### D.3.e Floor
"Post shock interest rate ditetapkan minimum sebesar 0% (nol persen)."

### D.3.f Tabel 5 (bp). Columns used here
| | parallel | short | long |
|---|---|---|---|
| IDR | 400 | 500 | 350 |
| USD | 200 | 300 | 150 |

### C.5 / Tabel 2: NMD
| category | core cap | average maturity cap |
|---|---|---|
| Retail / transactional | 90% | 5 years |
| Retail / non-transactional | 70% | 4.5 years |
| Wholesale | 50% | 4 years |
Non-core NMD: cash flows slotted as overnight (C.5.a.5).

### C.1.e Tahap 5: aggregation
EVE risk measure = max over scenarios i of max(0, sum over currencies c of dEVE_{i,c} where dEVE_{i,c} > 0).
dEVE positive = loss. Only positive terms (losses) are summed; gains in one currency do not offset losses
in another.

### Other
- Bagian IV.2: outlier test, maximum dEVE across the six scenarios vs 15% of Tier 1 capital.
- Lampiran IV item 2: dNII over 12 months vs normal-condition projection, constant balance sheet,
  two scenarios (parallel up, parallel down).

## BCBS Basel Framework SRP31 (cross-check only)

URL: https://www.bis.org/committees/bcbs/basel-framework/SRP/standard.pdf (SRP31.90 Table 2,
SRP31.93, SRP31.107/110 Table 4). Page header: effective 01 Jan 2026, last update 16 Jul 2024.
- Shock sizes (bp): USD parallel 200, short 300, long 225. IDR parallel 400, short 500, long 300.
- NMD caps: identical to the SEOJK table above.
- Floors: supervisors may set post-shock floors "not greater than zero".

Differences vs SEOJK Tabel 5: USD long 225 (BCBS) vs 150 (SEOJK); IDR long 300 (BCBS) vs 350 (SEOJK).
The engine uses the SEOJK values because the bank is Indonesian and SEOJK is the binding text.
