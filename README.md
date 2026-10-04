# Did fast-food stocks beat the market, and did the winners keep winning?

Eight restaurant stocks (McDonald's, Starbucks, Yum!, Chipotle, Domino's, Restaurant Brands, Wendy's and Darden) against the S&P 500 fund (SPY), 2,493 daily closes from 1 November 2016 to 2 October 2026. A historical description, not investment advice. Five questions:
- how did each stock, and the eight together, grow, and how risky was the ride;
- how deep were the drawdowns, how long did recovery take, and what did the 2020 shock do to each;
- how correlated are the stocks with the market and with each other, and does that change in a crisis;
- what is each stock's beta, and how strongly has each stock lately been ahead of or behind the market;
- does momentum work with eight stocks: do the stocks that did best over the last 3 to 12 months, or last year, keep doing best, with the uncertainty stated.

The questions follow DataCamp's "Exploring Stock Market Trends with Plotly" (fast-food stock prices and sector momentum); the charts here are static matplotlib figures in the site's house style, not Plotly. The page with the results and the charts is the build log:

Build log: https://mrrishit909.github.io/projects/fast-food-stocks/

## Data

Daily bars from the Alpaca Markets market-data API (https://data.alpaca.markets/v2/stocks/bars: 1-day bars, split- and dividend-adjusted, consolidated feed `feed=sip`, retrieved 2026-10-04 with a free paper-trading account; the keys are read from a local `.env` and never printed or stored). The free `iex` feed starts only in July 2020 and would miss the 2020 shock. Alpaca's market-data terms forbid redistributing the raw data, so **the price file is not in this repository** (`data/` is ignored) and everything published here is our own statistics. The 1.2 MB file for these nine symbols was cut from the download of the sibling stock-time-series project (the same API call, the same day); `download.py` can also fetch it directly. Checksums are in `results/pull.json`.

```
./venv/bin/pip install pandas numpy matplotlib certifi       # in a venv
./venv/bin/python download.py    # data/bars.csv (needs ALPACA_API_KEY and ALPACA_SECRET_KEY in a .env; ENV_FILE sets its path)
./venv/bin/python analyze.py     # results/*  (about 2 seconds)
./venv/bin/python check.py       # about 1 second
./venv/bin/python charts.py
```

## Steps

1. **Download** the bars of the eight stocks and SPY, with a checksum.
2. **Audit.** All nine series have the same 2,493 trading days from the start of the window, with no missing close. On 1 November 2016 YUM fell 29.7% in one day while no other stock moved more than 1.3%: the first trading day after Yum! Brands spun off Yum China. The adjustment covers splits and cash dividends, not spin-offs, so this is not a loss to a shareholder, and **the window starts at that day's close** (2,492 returns). Everything before it is dropped.
3. **Performance and drawdowns.** Growth of 100 invested at the first close (dividends included), the compound annual growth rate (CAGR), annualised volatility, the maximum drawdown with its peak, trough and recovery dates, and, for 2020, each stock's fall from its own January or February high to its lowest close by June, and the days to regain that high.
4. **Correlation and beta.** Daily returns against SPY's: correlation, and beta with a heteroskedasticity-robust standard error, for the whole window, before the shock, in the shock (20 February to 30 April 2020) and since 2021; the correlation of each pair of stocks; 126-day rolling correlations and the 252-day rolling beta of the eight combined (an equal-weight index, rebalanced daily), at month-ends; the 12-month return of each stock minus SPY's, at month-ends.
5. **Momentum.** At each month-end (119 of them), rank the eight by their return over the past J months (J = 3, 6, 9, 12); the "spread" is the next month's return of the top two minus the bottom two, and the "IC" is the Spearman rank correlation of past with next-month return. Means, with 95% bootstrap intervals (10,000 resamples of the months, fixed seed). Also the rank correlation of one calendar year's returns with the next year's (2017 to 2025: 8 pairs) and how many of each year's two best stayed in the top half.
6. **Check.** `check.py` recomputes everything in plain Python (csv, math, random and loops: no pandas, numpy or scipy): 2,669 numbers, to a relative tolerance of 1e-8, including the drawdown and recovery dates, the betas and their standard errors, the rolling statistics and both bootstraps (the standard library's `random.Random` with the stated seeds, so the intervals can be compared exactly).
7. **Charts.**

## Results

- **They did not beat the market.** 100 invested on 1 November 2016 became 425 in SPY (CAGR 15.7%) and 304 in the eight combined (11.9%). By stock: CMG 16.4%, DRI 15.3%, YUM 10.5%, MCD 10.2%, SBUX 8.4%, QSR 8.0%, DPZ 7.2%, WEN -2.3%. 1 of the eight (CMG) grew faster than SPY. The eight were also more volatile: 21.3% a year combined against SPY's 17.7%, and 20.7% (MCD) to 39.8% (WEN) singly.
- **Deep, long drawdowns.** SPY's worst fall was 33.8% (19 February to 23 March 2020, regained on 10 August 2020); the eight combined fell 49.7%; single stocks from 37% (MCD) to 73% (WEN). On 2 October 2026, 4 stocks (SBUX, CMG, DPZ, WEN) were still below the peak of their worst drawdown, WEN 73% and CMG 53% below their highs. Where the worst drawdown was the 2020 crash, the time from the low to regaining the old peak was 163 calendar days for MCD, 299 for DRI, 385 for YUM and 1,126 for QSR.
- **The 2020 shock.** From its own high to its low, DPZ fell 22%, MCD 37%, SBUX 40%, YUM 47%, CMG 50%, QSR 57%, WEN 69% and DRI 72% (SPY 34%). The low-to-recovery times ranged from 24 trading days (DPZ) to 244 (QSR). A year after its high, CMG was up 58% and SPY 17%, but QSR, WEN and DPZ were below it.
- **Correlation with the market, and with each other.** Each stock's correlation with SPY over the window is 0.33 (DPZ) to 0.60 (SBUX), and 0.68 for the eight combined. The mean correlation between pairs of the eight was 0.26 before the shock, 0.69 from 20 February to 30 April 2020, and 0.37 since 2021. The 126-day correlation with SPY, averaged over the eight, peaked at 0.70 (August 2020) and was 0.01 on 30 September 2026, when the restaurant stocks were moving almost independently of the index (the mean pairwise correlation was still 0.35).
- **Sector beta.** The eight combined have a beta of 0.82 to SPY (standard error 0.05; R-squared 0.46), and single stocks from 0.56 (DPZ) to 1.08 (DRI). In the shock the betas rose to 0.46 to 1.90 (1.22 combined), and since 2021 they were 0.67 combined.
- **Relative strength.** Across the 107 month-ends with a full year of history, the eight combined had a better trailing 12-month return than SPY in 41% of them; by stock, from 27% (QSR) to 60% (CMG).
- **Winners did not keep winning.** Buying the top two stocks on past return and shorting the bottom two, the next month's spread averaged -1.0% (3 months), -0.1% (6 months), -0.6% (9 months), -1.1% (12 months): negative in 4 of 4 formation periods, and every 95% bootstrap interval includes zero (for 12 months: -2.5% to +0.3%; share of positive months 41%). The mean rank correlation of past with next-month return was -0.05, +0.01, -0.03, -0.07, with intervals including zero. Year to year, the mean rank correlation of one year's returns with the next's was +0.00 (95% interval -0.26 to +0.25, 8 pairs), and 6 of 16 of the best two stayed in the top half of the eight (8 expected by chance). The best stock of the year was best again the next year in 3 of 8 years (CMG each time; 1 expected by chance).

## Not done, and caveats

- The eight were chosen by hand and are all still listed: survivors by construction, so the sector's returns are probably flattered, and Darden (casual dining) is not fast food. A different list, or an index of all listed restaurants, could give different numbers.
- With only eight stocks the momentum tests are weak: the bootstrap resamples months, so it measures noise over time, not whether these eight are representative; IC and spread each use a ranking of just eight; four formation periods and two statistics were tried, with no correction for multiple testing. "No evidence of momentum" is not evidence of no momentum. No skip-month, transaction costs, risk-adjustment, or longer holding periods were tried.
- One crash (2020) is the whole shock evidence. The sub-periods (to 19 February 2020, to 30 April 2020, from 2021) were chosen after seeing the price, and betas in a 50-day window are noisy.
- The window starts on 1 November 2016 because of the Yum China spin-off; no other corporate action was adjusted, and no daily move looks like an unadjusted split (CMG's 50-for-1 split of June 2024 is in the adjusted series). The extreme March 2020 moves are as Alpaca publishes them and were not checked against a second source. The near-zero correlation with SPY in 2026 is a feature of these closes (SPY itself matches FRED's S&P 500 at a daily correlation of 0.994 in the sibling project), not tested further.
- Returns are price returns of adjusted closes, so dividends are reinvested, for the stocks and for SPY alike. Annualised volatility is the daily standard deviation times the square root of 252.
- The raw prices are not published (Alpaca's terms), only our statistics; the feed is `sip`, not `iex`. Plotly was not used (the original uses it); the charts are static.
- A historical description only, not investment advice.
