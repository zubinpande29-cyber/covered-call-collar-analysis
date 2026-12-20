# Covered Call, Protective Put and Collar Analysis (SPY overlays): detailed notes

## What it is
A **model-based simulation** of monthly-rolled option overlays on a long SPY position, built to show what each structure does to return, risk and capture in a client-pitch format. Strategies: covered call (ATM, 2% OTM), protective put (5% OTM), zero-cost collar (long 5% OTM put, short call with strike solved so net premium = 0), and a put-spread collar (long 95% put, short 85% put, short call solved for zero cost). **These are NOT traded option prices** - historical option quotes are not free, so options are priced with Black-Scholes from VIX (SPY, 2007-01-03 to 2026-09-25, yfinance).

## Results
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
| Zero-cost Collar | -23.7% | +7.7% | +0.7% | +12.9% | -15.7% |
| Put-Spread Collar | -24.8% | +23.6% | +2.3% | +13.9% | -13.6% |

**BXM sanity check.** `^BXM` history is not retrievable from yfinance (returns one row), so I used the **PBP ETF (Invesco S&P 500 BuyWrite, tracks the BXM idea, net of fees)** from 2008-02 (224 months): PBP 5.3%/yr vs my simulated ATM covered call 6.0%/yr (tracking difference +0.7%/yr; monthly correlation 0.90; tracking-error vol 5.5%/yr; PBP vol 12.3% vs sim 10.3%). Direction and magnitude agree, but this is a loose check: PBP has fees (~0.75%), different roll dates (third Friday), and my vol/skew assumptions differ, so it validates the ballpark, not the pricing.

**One-page client summary (read with caveats).** Selling 2% OTM calls gave the best risk-adjusted result (Sharpe 0.66 vs 0.61) but gave up about a quarter of upside and barely helped in a 2008-style crash. Collars cut the worst month to -5% and roughly halved vol, but in this sample cost 8-9 points a year of return. The 5% OTM put alone was expensive (12.4% of notional a year in modelled premium) and had the lowest Sharpe. See charts for payoff shapes.

## Tech
Python (pandas, numpy, scipy `brentq` for zero-cost strike, matplotlib), Black-Scholes pricing and vol-skew adjustment, options strategy payoff construction, daily mark-to-market backtest, capture-ratio and drawdown analytics, benchmark reconciliation.

## Limitations
- Model prices, not market prices: VIX is typically above realized vol and skew/haircut are my guesses, so option premium (and hence covered-call income and collar cost) is likely overstated versus real markets in calm periods and understated in crashes. Results are sensitive to the skew and haircut parameters; I did not run a sensitivity sweep.
- Zero-cost collar returns look poor mostly because the 5%-put/2%-call band is narrow and skew makes the put expensive; the ~2% return is a feature of these assumptions, not a universal result.
- 2007-2026 is a single path with a huge bull market; the ATM-call underperformance partly reflects that.
- No taxes, no early assignment, no dividend timing, no interest on premium; SPY-adjusted-close strikes are approximate. Monthly (not weekly/third-Friday) rolls.
- The BXM check used PBP as a proxy, not the index.
