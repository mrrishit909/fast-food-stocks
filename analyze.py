"""Steps 2-4: audit the prices, then describe eight restaurant stocks against the market.   ./venv/bin/python analyze.py -> results/*.csv

Series: MCD, SBUX, YUM, CMG, DPZ, QSR, WEN, DRI, SPY (the S&P 500 fund, "the market") and EW8, an index of the eight stocks, equal weights rebalanced daily (each day's return is the mean of the eight returns).
Prices are Alpaca's split- and dividend-adjusted daily closes (consolidated feed), 2016-01-04 to 2026-10-02. Returns are simple daily returns (P_t / P_t-1 - 1) unless stated.
The window starts at the close of 2016-11-01: on that day YUM fell 29.7% while no other stock moved more than 1.3% and SPY moved -0.7%. This is the first trading day after Yum! Brands spun off Yum China (31 October 2016);
the price adjustment covers splits and cash dividends, not spin-offs, so the drop is not a loss to the shareholder and would corrupt every drawdown, beta and ranking. Nothing before that close is used.
 * performance: growth of 100 at the first close; CAGR over calendar days; annualised volatility (daily standard deviation x sqrt(252)); maximum drawdown (deepest fall from a running peak), its peak, trough and recovery dates;
 * the 2020 shock: each series' lowest close from 2020-02-19 (SPY's closing high before the crash) to 2020-06-30, and its highest close from 2020-01-02 to that low (its own high, because DPZ jumped 25.6% on 2020-02-20 after
   results, a day after SPY's high): the fall, trading days from high to low and from low to regaining the high, and the return one year (to the same date in 2021) after the high;
 * correlation and beta with SPY (OLS slope of daily returns; heteroskedasticity-robust (White, HC0) standard error), in the whole window and before the shock (to the high), during it (to 2020-04-30) and since 2021;
   pairwise correlations of the eight; 126-day rolling correlations with SPY and 126-day rolling mean pairwise correlation, and the 252-day rolling beta of EW8, sampled at month-ends;
 * momentum: at each month-end, rank the eight by their return over the past J months (J = 3, 6, 9, 12); the next month's return of the top two minus the bottom two is the "spread", and the Spearman rank correlation of past
   with next-month return is the "IC". Mean over months, with a 95% bootstrap interval (10,000 resamples of the months, with replacement; random.Random(20261004 + J); percentile limits 251st and 9,750th sorted means);
 * persistence of calendar-year winners: Spearman correlation of one year's returns with the next year's across the eight (2017 to 2025: eight pairs), how many of the two best stay in the top half, bootstrap interval of the mean over the pairs.
"""
import csv
import json
import random
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
R = HERE / "results"
STOCKS = ["MCD", "SBUX", "YUM", "CMG", "DPZ", "QSR", "WEN", "DRI"]
ALL = STOCKS + ["SPY", "EW8"]
START, SHOCK_END, POST_START, JS, B, SEED = "2016-11-01", "2020-04-30", "2021-01-01", (3, 6, 9, 12), 10000, 20261004
FMT = "%.12g"


def load():
    b = pd.read_csv(HERE / "data" / "bars.csv")
    px = b.pivot(index="date", columns="symbol", values="close")[STOCKS + ["SPY"]]; px = px.loc[START:]
    ret = px.pct_change().iloc[1:]; ret["EW8"] = ret[STOCKS].mean(axis=1)
    px["EW8"] = np.concatenate([[100.0], 100 * (1 + ret["EW8"]).cumprod().to_numpy()])          # starts at 100 on the first close
    return px, ret


def drawdown(p):
    pk = 0; best = (0.0, 0, 0)
    for i in range(len(p)):
        if p[i] > p[pk]: pk = i
        dd = p[i] / p[pk] - 1
        if dd < best[0]: best = (dd, pk, i)
    dd, a, z = best; rec = next((j for j in range(z + 1, len(p)) if p[j] >= p[a]), None)
    return dd, a, z, rec


def ols(y, x):
    mx, my = x.mean(), y.mean(); sxx = ((x - mx) ** 2).sum(); b = ((x - mx) * (y - my)).sum() / sxx; a = my - b * mx; e = y - a - b * x
    se = np.sqrt((((x - mx) ** 2) * e ** 2).sum()) / sxx; r2 = 1 - (e ** 2).sum() / ((y - my) ** 2).sum(); return a, b, se, r2


def spearman(u, v):
    ru = np.argsort(np.argsort(u)); rv = np.argsort(np.argsort(v)); assert len(set(u)) == len(u) and len(set(v)) == len(v)
    n = len(u); return 1 - 6 * ((ru - rv) ** 2).sum() / (n * (n * n - 1))


def boot(vals_list, seed):
    """Paired bootstrap of the means of several equally long series; returns (low, high) per series."""
    rng = random.Random(seed); n = len(vals_list[0]); V = np.array(vals_list); means = np.empty((len(vals_list), B))
    for b in range(B):
        idx = [int(rng.random() * n) for _ in range(n)]; means[:, b] = V[:, idx].mean(axis=1)
    means.sort(axis=1); return means[:, 250], means[:, B - 251]


def month_ends(dates):
    last = {}
    for i, d in enumerate(dates): last[d[:7]] = i
    return [last[m] for m in sorted(last)][:-1]          # the last month (October 2026) is incomplete


def main():
    R.mkdir(exist_ok=True); px, ret = load(); dates = list(px.index); n = len(px); P = {s: px[s].to_numpy() for s in ALL}; r = {s: ret[s].to_numpy() for s in ALL}; rd = dates[1:]
    full = pd.read_csv(HERE / "data" / "bars.csv").pivot(index="date", columns="symbol", values="close")[STOCKS + ["SPY"]]; fr = full.pct_change()
    yum = float(fr.loc["2016-11-01", "YUM"]); oth = fr.loc["2016-11-01"].drop("YUM")
    base20 = max((d for d in dates if "2020-01-02" <= d <= "2020-03-31"), key=lambda d: P["SPY"][dates.index(d)])
    au = {"first close used": dates[0], "last close": dates[-1], "closes per series": n, "daily returns per series": n - 1, "missing closes": int(px.isna().sum().sum()),
          "YUM return on 2016-11-01 (%)": round(100 * yum, 3), "largest |return| of the other stocks and SPY that day (%)": round(100 * float(oth.abs().max()), 3),
          "SPY closing high before the 2020 crash": base20, "partial month dropped from the monthly tests": dates[-1][:7]}
    pd.DataFrame({"check": list(au), "value": list(au.values())}).to_csv(R / "audit.csv", index=False)
    rows = []
    for s in ALL:
        a = np.abs(r[s])
        for rk, k in enumerate(np.argsort(-a, kind="stable")[:3], 1): rows.append({"series": s, "rank": rk, "date": rd[k], "return_pct": round(100 * float(r[s][k]), 4)})
    pd.DataFrame(rows).to_csv(R / "top_moves.csv", index=False)
    # performance and drawdowns
    from datetime import date as D
    days = (D.fromisoformat(dates[-1]) - D.fromisoformat(dates[0])).days; perf = []
    for s in ALL:
        p = P[s]; dd, a, z, rec = drawdown(p)
        perf.append({"series": s, "end_value": 100 * p[-1] / p[0], "cagr": (p[-1] / p[0]) ** (365.25 / days) - 1, "ann_vol": r[s].std(ddof=1) * np.sqrt(252), "max_drawdown": dd, "peak_date": dates[a], "trough_date": dates[z],
                     "recovery_date": dates[rec] if rec is not None else "", "days_peak_to_trough": (D.fromisoformat(dates[z]) - D.fromisoformat(dates[a])).days,
                     "days_trough_to_recovery": (D.fromisoformat(dates[rec]) - D.fromisoformat(dates[z])).days if rec is not None else "", "current_drawdown": p[-1] / p.max() - 1})
    pd.DataFrame(perf).to_csv(R / "perf.csv", index=False, float_format=FMT)
    i0 = dates.index(next(d for d in dates if d >= "2020-01-02")); ib = dates.index(base20); iend = max(i for i, d in enumerate(dates) if d <= "2020-06-30"); sh = []
    for s in ALL:
        p = P[s]; z = ib + int(np.argmin(p[ib:iend + 1])); b = i0 + int(np.argmax(p[i0:z + 1])); rec = next((j for j in range(z + 1, n) if p[j] >= p[b]), None)
        one = next(i for i, d in enumerate(dates) if D.fromisoformat(d) >= D.fromisoformat(dates[b]).replace(year=2021))
        sh.append({"series": s, "high_date": dates[b], "trough_date": dates[z], "fall": p[z] / p[b] - 1, "trading_days_to_trough": z - b, "recovery_date": dates[rec] if rec is not None else "",
                   "trading_days_trough_to_recovery": rec - z if rec is not None else "", "return_one_year_after_high": p[one] / p[b] - 1})
    pd.DataFrame(sh).to_csv(R / "shock.csv", index=False, float_format=FMT)
    # correlation and beta
    per = {"full": slice(None), "pre": [i for i, d in enumerate(rd) if d <= base20], "shock": [i for i, d in enumerate(rd) if base20 < d <= SHOCK_END], "post": [i for i, d in enumerate(rd) if d >= POST_START]}
    cb = []
    for s in STOCKS + ["EW8"]:
        row = {"series": s}
        for k, ix in per.items():
            y, x = r[s][ix], r["SPY"][ix]; a, b, se, r2 = ols(y, x); c = np.corrcoef(y, x)[0, 1]
            if k == "full": row.update({"corr": c, "beta": b, "beta_se": se, "alpha_ann": 252 * a, "r2": r2})
            else: row.update({f"corr_{k}": c, f"beta_{k}": b})
        cb.append(row)
    pd.DataFrame(cb).to_csv(R / "corr.csv", index=False, float_format=FMT)
    pr = []; pcs = {k: [] for k in per}
    for i, a in enumerate(STOCKS):
        for b in STOCKS[i + 1:]:
            row = {"a": a, "b": b}
            for k, ix in per.items(): c = np.corrcoef(r[a][ix], r[b][ix])[0, 1]; row[k] = c; pcs[k].append(c)
            pr.append(row)
    pd.DataFrame(pr).to_csv(R / "pairs.csv", index=False, float_format=FMT)
    me = month_ends(dates); roll = []
    for t in me:
        t0 = t - 1                                              # index into returns (return j is for dates[j + 1])
        if t0 - 251 < 0: continue
        w = slice(t0 - 125, t0 + 1); row = {"month_end": dates[t]}
        for s in STOCKS: row[f"corr_{s}"] = np.corrcoef(r[s][w], r["SPY"][w])[0, 1]
        cs = [np.corrcoef(r[a][w], r[b][w])[0, 1] for i, a in enumerate(STOCKS) for b in STOCKS[i + 1:]]; row["avg_pair_corr"] = float(np.mean(cs))
        row["beta252_EW8"] = ols(r["EW8"][t0 - 251:t0 + 1], r["SPY"][t0 - 251:t0 + 1])[1]; roll.append(row)
    pd.DataFrame(roll).to_csv(R / "rolling.csv", index=False, float_format=FMT)
    # momentum
    K = len(me); sym = STOCKS; MP = {s: np.array([P[s][i] for i in me]) for s in ALL}; mom = []; rs12 = []
    for J in JS:
        spreads, ics, wins, loss = [], [], [], []
        for m in range(J, K - 1):
            f = np.array([MP[s][m] / MP[s][m - J] - 1 for s in sym]); nx = np.array([MP[s][m + 1] / MP[s][m] - 1 for s in sym]); order = sorted(range(8), key=lambda i: (-f[i], i))
            w, l = order[:2], order[-2:]; wins.append(nx[w].mean()); loss.append(nx[l].mean()); spreads.append(nx[w].mean() - nx[l].mean()); ics.append(spearman(f, nx))
        sp, ic = np.array(spreads), np.array(ics)
        lo, hi = boot([sp, ic], SEED + J)
        mom.append({"J": J, "months": len(sp), "mean_spread": sp.mean(), "sd_spread": sp.std(ddof=1), "t_naive": sp.mean() / (sp.std(ddof=1) / np.sqrt(len(sp))), "share_positive": (sp > 0).mean(), "spread_ci_low": lo[0], "spread_ci_high": hi[0],
                    "mean_ic": ic.mean(), "ic_ci_low": lo[1], "ic_ci_high": hi[1], "mean_winners": np.mean(wins), "mean_losers": np.mean(loss)})
    pd.DataFrame(mom).to_csv(R / "momentum.csv", index=False, float_format=FMT)
    for m in range(12, K):
        for s in STOCKS + ["EW8"]: rs12.append({"month_end": dates[me[m]], "series": s, "rel_12m": (MP[s][m] / MP[s][m - 12] - 1) - (MP["SPY"][m] / MP["SPY"][m - 12] - 1)})
    pd.DataFrame(rs12).to_csv(R / "rs12.csv", index=False, float_format=FMT)
    # calendar-year winners
    ye = {}
    for i, d in enumerate(dates): ye[d[:4]] = i
    years = [str(y) for y in range(2016, 2026)]; ann = {y: {s: P[s][ye[y]] / P[s][ye[str(int(y) - 1)]] - 1 for s in STOCKS + ["SPY", "EW8"]} for y in years[1:]}
    pd.DataFrame([{"year": y, **ann[y]} for y in years[1:]]).to_csv(R / "annual.csv", index=False, float_format=FMT)
    pers = []
    for y in years[1:-1]:
        f = np.array([ann[y][s] for s in sym]); nx = np.array([ann[str(int(y) + 1)][s] for s in sym]); top = sorted(range(8), key=lambda i: (-f[i], i))[:2]; rk_next = {i: 1 + sum(1 for j in range(8) if nx[j] > nx[i]) for i in range(8)}
        pers.append({"year": y, "next_year": str(int(y) + 1), "spearman": spearman(f, nx), "top2_in_top_half_next": sum(1 for i in top if rk_next[i] <= 4), "best_stock": sym[top[0]], "best_stock_rank_next": rk_next[top[0]]})
    pd.DataFrame(pers).to_csv(R / "persistence.csv", index=False, float_format=FMT)
    sp_ = np.array([p["spearman"] for p in pers]); lo, hi = boot([sp_], SEED + 100)
    summ = {"pairs_of_years": len(pers), "mean_spearman_years": sp_.mean(), "spearman_ci_low": lo[0], "spearman_ci_high": hi[0], "top2_in_top_half_total": sum(p["top2_in_top_half_next"] for p in pers), "top2_cases": 2 * len(pers),
            "bootstrap_resamples": B, "bootstrap_seed": SEED, **{f"avg_pair_corr_{k}": float(np.mean(v)) for k, v in pcs.items()}, "months": K, "returns": n - 1}
    pd.DataFrame({"key": list(summ), "value": list(summ.values())}).to_csv(R / "summary.csv", index=False, float_format=FMT)
    print("done")


if __name__ == "__main__":
    main()
