# Data gaps

1. **IDR curve construction.** The 1Y-30Y par yields are the PHEI IGSYC curve at the 2026-11-30 close as reprinted by BCA Sekuritas (secondary reprint of a primary curve); no PHEI file was retrievable directly. The reprint omits 11-14Y and 16-19Y tenors, which are interpolated. The 3M and 6M nodes are Bank Indonesia SRBI yields used as money-market proxies, and the 6M node is the 2026-11-20 auction, not a 2026-11-30 print. No illustrative placeholder is used.
2. **IRRBB disclosure date.** BCA's latest IRRBB table is 2026-06-30 (consolidated IRRBB is semiannual); no 2026-09-30 table was found. The balance sheet and Tier 1 are 2026-09-30. The calibration and `reported_vs_model` mix the dates.
3. **Currency split of placements, current accounts and borrowings.** Not disclosed in the pages retrieved. The USD liquid pool is a derived plug; borrowings and other small liabilities are assumed Rupiah.
4. **Securities maturity ladder, retail/wholesale split of CASA, off-balance-sheet hedges, deposit pass-through.** Not retrieved. Three behavioural parameters per currency are fitted to BCA's disclosed IRRBB (in-sample); the uncalibrated run is reported alongside.
5. **IndONIA at 2026-11-30.** Not published on the BI page retrieved. Not an engine input.
6. **Regulation text.** Obtained through WebFetch extracts of the OJK and BIS PDFs, not raw files. The architect verified the SEOJK Tabel 5, Tabel 2, floor and aggregation rule against the PDF.
7. **BCBS recalibration.** Current BCBS SRP31 long shocks (USD 225, IDR 300) differ from SEOJK Tabel 5 (USD 150, IDR 350); SEOJK is used.
