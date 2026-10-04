"""Step 5: recompute every number in results/ from data/ in plain Python (csv, math, random, loops; no pandas, numpy, scipy).   ./venv/bin/python check.py

All results are recomputed with different code than analyze.py, to a relative tolerance of 1e-8 (counts, dates and ranks exactly). The bootstrap uses the standard library's random.Random with the fixed seeds stated in
analyze.py (the same stream of draws, so the intervals can be compared exactly); everything else is plain arithmetic.
"""
import csv
import math
import random
from datetime import date as D
from pathlib import Path

HERE = Path(__file__).parent
R = HERE / "results"
STOCKS = ["MCD", "SBUX", "YUM", "CMG", "DPZ", "QSR", "WEN", "DRI"]
ALL = STOCKS + ["SPY", "EW8"]
START, SHOCK_END, POST_START, JS, B, SEED = "2016-11-01", "2020-04-30", "2021-01-01", (3, 6, 9, 12), 10000, 20261004
n_ok = [0]


def eq(name, got, want, rel=1e-8, absol=1e-11):
    if got is None or want == "":
        if not (got is None and want == ""): raise SystemExit(f"MISMATCH {name}: recomputed {got!r} vs stored {want!r}")
        n_ok[0] += 1; return
    want = float(want)
    if not (abs(got - want) <= rel * abs(want) + absol): raise SystemExit(f"MISMATCH {name}: recomputed {got!r} vs stored {want!r}")
    n_ok[0] += 1


def exact(name, got, want):
    if str(got) != str(want): raise SystemExit(f"MISMATCH {name}: recomputed {got!r} vs stored {want!r}")
    n_ok[0] += 1


def table(name): return list(csv.DictReader(open(R / name)))


def mean(x): return sum(x) / len(x)


def sd(x): m = mean(x); return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))


def corr(x, y):
    mx, my = mean(x), mean(y); return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))


def ols(y, x):
    mx, my = mean(x), mean(y); sxx = sum((a - mx) ** 2 for a in x); b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sxx; a0 = my - b * mx; e = [c - a0 - b * a for a, c in zip(x, y)]
    return a0, b, math.sqrt(sum((a - mx) ** 2 * u * u for a, u in zip(x, e))) / sxx, 1 - sum(u * u for u in e) / sum((c - my) ** 2 for c in y)


def ranks(v): order = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v); [r.__setitem__(i, k) for k, i in enumerate(order)]; return r


def spearman(u, v):
    assert len(set(u)) == len(u) and len(set(v)) == len(v); a, b = ranks(u), ranks(v); n = len(u); return 1 - 6 * sum((p - q) ** 2 for p, q in zip(a, b)) / (n * (n * n - 1))


def boot(series, seed):
    rng = random.Random(seed); n = len(series[0]); out = [[] for _ in series]
    for _ in range(B):
        idx = [int(rng.random() * n) for _ in range(n)]
        for k, s in enumerate(series): out[k].append(sum(s[i] for i in idx) / n)
    for o in out: o.sort()
    return [(o[250], o[B - 251]) for o in out]


def drawdown(p):
    pk = 0; best = (0.0, 0, 0)
    for i, v in enumerate(p):
        if v > p[pk]: pk = i
        if v / p[pk] - 1 < best[0]: best = (v / p[pk] - 1, pk, i)
    dd, a, z = best
    for j in range(z + 1, len(p)):
        if p[j] >= p[a]: return dd, a, z, j
    return dd, a, z, None


def main():
    allpx = {s: {} for s in STOCKS + ["SPY"]}
    for row in csv.DictReader(open(HERE / "data" / "bars.csv")): allpx[row["symbol"]][row["date"]] = float(row["close"])
    alld = sorted(allpx["SPY"]); assert all(sorted(allpx[s]) == alld for s in allpx)
    dates = [d for d in alld if d >= START]; n = len(dates); P = {s: [allpx[s][d] for d in dates] for s in STOCKS + ["SPY"]}
    r = {s: [P[s][t] / P[s][t - 1] - 1 for t in range(1, n)] for s in STOCKS + ["SPY"]}; r["EW8"] = [mean([r[s][t] for s in STOCKS]) for t in range(n - 1)]
    P["EW8"] = [100.0]
    for v in r["EW8"]: P["EW8"].append(P["EW8"][-1] * (1 + v))
    rd = dates[1:]
    # audit
    A = {x["check"]: x["value"] for x in table("audit.csv")}; i1 = alld.index(START); ret1 = {s: allpx[s][START] / allpx[s][alld[i1 - 1]] - 1 for s in allpx}
    exact("first", dates[0], A["first close used"]); exact("last", dates[-1], A["last close"]); exact("n", n, A["closes per series"]); exact("nr", n - 1, A["daily returns per series"]); exact("missing", 0, A["missing closes"])
    eq("yum", 100 * ret1["YUM"], A["YUM return on 2016-11-01 (%)"], absol=6e-4); eq("others", 100 * max(abs(v) for s, v in ret1.items() if s != "YUM"), A["largest |return| of the other stocks and SPY that day (%)"], absol=6e-4)
    base20 = max((d for d in dates if "2020-01-02" <= d <= "2020-03-31"), key=lambda d: P["SPY"][dates.index(d)]); exact("base20", base20, A["SPY closing high before the 2020 crash"]); exact("partial", dates[-1][:7], A["partial month dropped from the monthly tests"])
    for row in table("top_moves.csv"):
        s = row["series"]; k = sorted(range(n - 1), key=lambda i: (-abs(r[s][i]), i))[int(row["rank"]) - 1]; exact("top date", rd[k], row["date"]); eq("top ret", 100 * r[s][k], row["return_pct"], absol=6e-5)
    # performance
    days = (D.fromisoformat(dates[-1]) - D.fromisoformat(dates[0])).days; dd = lambda a, b: (D.fromisoformat(dates[b]) - D.fromisoformat(dates[a])).days
    for row in table("perf.csv"):
        s = row["series"]; p = P[s]; m, a, z, rec = drawdown(p)
        eq(f"end {s}", 100 * p[-1] / p[0], row["end_value"]); eq(f"cagr {s}", (p[-1] / p[0]) ** (365.25 / days) - 1, row["cagr"]); eq(f"vol {s}", sd(r[s]) * math.sqrt(252), row["ann_vol"]); eq(f"mdd {s}", m, row["max_drawdown"])
        exact("peak", dates[a], row["peak_date"]); exact("trough", dates[z], row["trough_date"]); exact("rec", dates[rec] if rec is not None else "", row["recovery_date"]); exact("d1", dd(a, z), row["days_peak_to_trough"])
        eq(f"d2 {s}", dd(z, rec) if rec is not None else None, row["days_trough_to_recovery"]); eq(f"cur {s}", p[-1] / max(p) - 1, row["current_drawdown"])
    i0 = next(i for i, d in enumerate(dates) if d >= "2020-01-02"); ib = dates.index(base20); iend = max(i for i, d in enumerate(dates) if d <= "2020-06-30")
    for row in table("shock.csv"):
        s = row["series"]; p = P[s]; z = min(range(ib, iend + 1), key=lambda i: (p[i], i)); b = min(range(i0, z + 1), key=lambda i: (-p[i], i)); rec = next((j for j in range(z + 1, n) if p[j] >= p[b]), None)
        one = next(i for i, d in enumerate(dates) if D.fromisoformat(d) >= D.fromisoformat(dates[b]).replace(year=2021))
        exact("high", dates[b], row["high_date"]); exact("tr", dates[z], row["trough_date"]); eq(f"fall {s}", p[z] / p[b] - 1, row["fall"]); exact("td", z - b, row["trading_days_to_trough"]); exact("rec", dates[rec] if rec is not None else "", row["recovery_date"])
        eq(f"rd {s}", rec - z if rec is not None else None, row["trading_days_trough_to_recovery"]); eq(f"one {s}", p[one] / p[b] - 1, row["return_one_year_after_high"])
    # correlation and beta
    per = {"full": list(range(n - 1)), "pre": [i for i, d in enumerate(rd) if d <= base20], "shock": [i for i, d in enumerate(rd) if base20 < d <= SHOCK_END], "post": [i for i, d in enumerate(rd) if d >= POST_START]}
    pick = lambda s, ix: [r[s][i] for i in ix]
    for row in table("corr.csv"):
        s = row["series"]
        for k, ix in per.items():
            y, x = pick(s, ix), pick("SPY", ix); a, b, se, r2 = ols(y, x); c = corr(y, x)
            if k == "full": eq(f"corr {s}", c, row["corr"]); eq(f"beta {s}", b, row["beta"]); eq(f"se {s}", se, row["beta_se"]); eq(f"alpha {s}", 252 * a, row["alpha_ann"], absol=1e-10); eq(f"r2 {s}", r2, row["r2"])
            else: eq(f"corr {k} {s}", c, row[f"corr_{k}"]); eq(f"beta {k} {s}", b, row[f"beta_{k}"])
    pcs = {k: [] for k in per}
    for row in table("pairs.csv"):
        for k, ix in per.items(): c = corr(pick(row["a"], ix), pick(row["b"], ix)); pcs[k].append(c); eq(f"pair {row['a']}{row['b']}{k}", c, row[k])
    last = {}
    for i, d in enumerate(dates): last[d[:7]] = i
    me = [last[m] for m in sorted(last)][:-1]; K = len(me)
    for row in table("rolling.csv"):
        t = dates.index(row["month_end"]); t0 = t - 1; assert t in me and t0 - 251 >= 0; w = list(range(t0 - 125, t0 + 1))
        for s in STOCKS: eq(f"roll {s}{row['month_end']}", corr(pick(s, w), pick("SPY", w)), row[f"corr_{s}"])
        eq("avgpair", mean([corr(pick(a, w), pick(b, w)) for i, a in enumerate(STOCKS) for b in STOCKS[i + 1:]]), row["avg_pair_corr"]); w2 = list(range(t0 - 251, t0 + 1)); eq("beta252", ols(pick("EW8", w2), pick("SPY", w2))[1], row["beta252_EW8"])
    exact("n rolling", sum(1 for t in me if t - 1 - 251 >= 0), len(table("rolling.csv")))
    # momentum
    MP = {s: [P[s][i] for i in me] for s in ALL}
    for row in table("momentum.csv"):
        J = int(row["J"]); sp, ic, wn, ls = [], [], [], []
        for m in range(J, K - 1):
            f = [MP[s][m] / MP[s][m - J] - 1 for s in STOCKS]; nx = [MP[s][m + 1] / MP[s][m] - 1 for s in STOCKS]; od = sorted(range(8), key=lambda i: (-f[i], i)); w, l = od[:2], od[-2:]
            wn.append(mean([nx[i] for i in w])); ls.append(mean([nx[i] for i in l])); sp.append(wn[-1] - ls[-1]); ic.append(spearman(f, nx))
        exact("months", len(sp), row["months"]); eq(f"spread {J}", mean(sp), row["mean_spread"]); eq(f"sd {J}", sd(sp), row["sd_spread"]); eq(f"t {J}", mean(sp) / (sd(sp) / math.sqrt(len(sp))), row["t_naive"])
        eq(f"pos {J}", sum(1 for v in sp if v > 0) / len(sp), row["share_positive"]); eq(f"ic {J}", mean(ic), row["mean_ic"]); eq(f"win {J}", mean(wn), row["mean_winners"]); eq(f"los {J}", mean(ls), row["mean_losers"])
        (slo, shi), (ilo, ihi) = boot([sp, ic], SEED + J); eq(f"slo {J}", slo, row["spread_ci_low"]); eq(f"shi {J}", shi, row["spread_ci_high"]); eq(f"ilo {J}", ilo, row["ic_ci_low"]); eq(f"ihi {J}", ihi, row["ic_ci_high"])
    got = {}
    for row in table("rs12.csv"):
        s, d = row["series"], row["month_end"]; m = me.index(dates.index(d)); eq(f"rs12 {s}{d}", (MP[s][m] / MP[s][m - 12] - 1) - (MP["SPY"][m] / MP["SPY"][m - 12] - 1), row["rel_12m"]); got[(s, d)] = 1
    exact("rs12 rows", len(got), 9 * (K - 12))
    # calendar years
    ye = {}
    for i, d in enumerate(dates): ye[d[:4]] = i
    years = [str(y) for y in range(2017, 2026)]; ann = {y: {s: P[s][ye[y]] / P[s][ye[str(int(y) - 1)]] - 1 for s in ALL} for y in years}
    for row in table("annual.csv"):
        for s in ALL: eq(f"annual {row['year']}{s}", ann[row["year"]][s], row[s])
    sp_ = []
    for row in table("persistence.csv"):
        y = row["year"]; f = [ann[y][s] for s in STOCKS]; nx = [ann[row["next_year"]][s] for s in STOCKS]; top = sorted(range(8), key=lambda i: (-f[i], i))[:2]; rk = lambda i: 1 + sum(1 for j in range(8) if nx[j] > nx[i])
        sp_.append(spearman(f, nx)); eq(f"spear {y}", sp_[-1], row["spearman"]); exact("top2", sum(1 for i in top if rk(i) <= 4), row["top2_in_top_half_next"]); exact("best", STOCKS[top[0]], row["best_stock"]); exact("brank", rk(top[0]), row["best_stock_rank_next"])
    S = {x["key"]: x["value"] for x in table("summary.csv")}; ((lo, hi),) = boot([sp_], SEED + 100)
    exact("pairs", len(sp_), S["pairs_of_years"]); eq("mean sp", mean(sp_), S["mean_spearman_years"], absol=1e-10); eq("sp lo", lo, S["spearman_ci_low"]); eq("sp hi", hi, S["spearman_ci_high"])
    for k in per: eq(f"avg pair {k}", mean(pcs[k]), S[f"avg_pair_corr_{k}"])
    exact("months", K, S["months"]); exact("returns", n - 1, S["returns"]); exact("B", B, S["bootstrap_resamples"]); exact("seed", SEED, S["bootstrap_seed"])
    tot = 0
    for row in table("persistence.csv"): tot += int(row["top2_in_top_half_next"])
    exact("top2 sum", tot, S["top2_in_top_half_total"]); exact("cases", 2 * len(sp_), S["top2_cases"])
    print(f"check.py: {n_ok[0]} recomputed numbers agree with results/")


if __name__ == "__main__":
    main()
