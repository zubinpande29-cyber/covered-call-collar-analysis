# Covered Call, Protective Put and Collar Analysis (SPY overlays)

A **model-based simulation** of monthly-rolled option overlays on a long SPY position, built to show what each structure does to return, risk and capture in a client-pitch format. Strategies: covered call (ATM, 2% OTM), protective put (5% OTM), zero-cost collar (long 5% OTM put, short call with strike solved so net premium = 0), and a put-spread collar (long 95% put, short 85% put, short call solved for zero cost). **These are NOT traded option prices** - historical option quotes are not free, so options are priced with Black-Scholes from VIX (SPY, 2007-01-03 to 2026-09-25, yfinance).

## How to run
Python 3 with: matplotlib, numpy, scipy, yfinance.
```
pip install matplotlib numpy scipy yfinance
python3 fetch.py   # optional: refresh data
python3 run_analysis.py
```
Run from this folder. Cached data files are included, so no network is needed unless noted.

## Results (from the included run)
| Strategy | Ann. return | Vol | Sharpe | Max DD | Worst month | Up capture | Down capture | Short-option prem. %/yr | Called away (% months) |
|---|---|---|---|---|---|---|---|---|---|
| Buy & Hold | 10.9% | 17.2% | 0.61 | -55.2% | -19.9% | 1.00 | 1.00 | - | - |
| CC ATM | 6.1% | 10.1% | 0.49 | -35.6% | -16.4% | 0.53 | 0.52 | 24.1% | 65.7% |
| CC 2% OTM | 9.3% | 12.4% | 0.66 | -39.9% | -17.3% | 0.77 | 0.73 | 13.5% | 48.7% |
| Protective Put 5% | 3.3% | 13.6% | 0.19 | -49.6% | -9.2% | 0.72 | 0.98 | (net cost 12.4%/yr) | - |
| Zero-cost Collar | 1.9% | 9.1% | 0.08 | -33.3% | -5.0% | 0.51 | 0.73 | 12.4% (call), net 0 | 46.6% |
| Put-Spread Collar | 3.1% | 10.0% | 0.21 | -34.6% | -9.9% | 0.57 | 0.75 | 12.4% (call), net 0 | 45.3% |

Calendar-year returns:
| Strategy | 2008 | 2009 | 2020 | 2021 | 2022 |
|---|---|---|---|---|---|
| Buy & Hold | -43.2% | +39.1% | +19.7% | +24.8% | -8.2% |
| CC ATM | -25.0% | +20.0% | +2.7% | +19.3% | -5.4% |
| CC 2% OTM | -29.5% | +24.3% | +5.3% | +27.3% | -6.8% |
| Protective Put 5% | -37.0% | +20.0% | +14.3% | +10.1% | -17.7% |

(Full results in [NOTES.md](NOTES.md).)

Full details: [NOTES.md](NOTES.md).

## Limitations
- Model prices, not market prices: VIX is typically above realized vol and skew/haircut are my guesses, so option premium (and hence covered-call income and collar cost) is likely overstated versus real markets in calm periods and understated in crashes. Results are sensitive to the skew and haircut parameters; I did not run a sensitivity sweep.
- Zero-cost collar returns look poor mostly because the 5%-put/2%-call band is narrow and skew makes the put expensive; the ~2% return is a feature of these assumptions, not a universal result.
- 2007-2026 is a single path with a huge bull market; the ATM-call underperformance partly reflects that.
- No taxes, no early assignment, no dividend timing, no interest on premium; SPY-adjusted-close strikes are approximate. Monthly (not weekly/third-Friday) rolls.
- The BXM check used PBP as a proxy, not the index.
