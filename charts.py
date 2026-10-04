"""Step 6: charts.   ./venv/bin/python charts.py -> charts/00_cover.png, 01_performance.png, 02_drawdowns.png, 03_correlation.png, 04_beta_strength.png, 05_momentum.png
Charts show our own aggregates and index-numbers of the eight stocks; the price file is never published."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from analyze import ALL, STOCKS, load

HERE = Path(__file__).parent
R = HERE / "results"
INK, DIM, GRID, BG, BLUE, ORANGE, GRAY, GREEN = "#f2f2f0", "#8a8a87", "#1d1d1d", "#0b0b0b", "#3987e5", "#d95926", "#9a9a96", "#3aa876"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": INK,
                     "axes.edgecolor": "#3a3a3a", "axes.labelcolor": DIM, "xtick.color": DIM, "ytick.color": DIM,
                     "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 1,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "axes.titlesize": 13,
                     "axes.titlelocation": "left", "axes.titlepad": 12})
PF = pd.read_csv(R / "perf.csv").set_index("series"); SH = pd.read_csv(R / "shock.csv").set_index("series"); CB = pd.read_csv(R / "corr.csv").set_index("series"); PA = pd.read_csv(R / "pairs.csv"); RL = pd.read_csv(R / "rolling.csv", parse_dates=["month_end"])
MO = pd.read_csv(R / "momentum.csv").set_index("J"); RS = pd.read_csv(R / "rs12.csv", parse_dates=["month_end"]); PE = pd.read_csv(R / "persistence.csv"); SU = pd.read_csv(R / "summary.csv").set_index("key")["value"]
px, ret = load(); X = pd.to_datetime(px.index)


def save(fig, name):
    fig.tight_layout(); fig.savefig(HERE / "charts" / name, dpi=150); plt.close(fig)


def growth(ax, fs=9):
    for s in STOCKS: ax.plot(X, 100 * px[s] / px[s].iloc[0], color=GRAY, linewidth=0.9, alpha=0.55)
    ax.plot(X, 100 * px["SPY"] / px["SPY"].iloc[0], color=BLUE, linewidth=2.4, label="SPY (S&P 500)"); ax.plot(X, px["EW8"], color=ORANGE, linewidth=2.4, label="the eight, equal weights")
    ax.plot([], [], color=GRAY, linewidth=1, label="each of the eight"); ax.set_yscale("log"); ax.set_yticks([50, 100, 200, 400, 800]); ax.set_yticklabels(["50", "100", "200", "400", "800"]); ax.minorticks_off()
    ax.set_ylabel("value of 100 invested on 1 Nov 2016 (log scale)"); ax.legend(frameon=False, labelcolor=INK, fontsize=fs, loc="upper left"); ax.set_title("Growth of 100, dividends included", fontsize=12)


def cagr_panel(ax):
    d = PF.sort_values("cagr", ascending=False); x = np.arange(len(d)); cols = [BLUE if s == "SPY" else ORANGE if s == "EW8" else GRAY for s in d.index]
    ax.bar(x, 100 * d["cagr"], color=cols, width=0.62)
    for i, (v, s) in enumerate(zip(d["cagr"], d.index)): ax.text(i, 100 * v + (0.4 if v >= 0 else -0.4), f"{100 * v:.1f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=8.5, color=INK)
    ax.axhline(0, color=DIM, linewidth=0.9); ax.set_xticks(x); ax.set_xticklabels(d.index, fontsize=8.5); ax.set_ylabel("growth per year, % (CAGR)"); ax.grid(axis="x", visible=False); ax.set_ylim(-5, 19); ax.set_title(f"{int((PF.loc[STOCKS, 'cagr'] > PF.loc['SPY', 'cagr']).sum())} of the 8 beat the market", fontsize=12)


def underwater(ax):
    for s in STOCKS + ["SPY", "EW8"]:
        p = px[s]; dd = 100 * (p / p.cummax() - 1); big = s in ("SPY", "EW8")
        ax.plot(X, dd, color=BLUE if s == "SPY" else ORANGE if s == "EW8" else GRAY, linewidth=1.8 if big else 0.7, alpha=1 if big else 0.5, label={"SPY": "SPY", "EW8": "the eight"}.get(s))
    ax.set_ylim(-80, 0); ax.set_ylabel("fall from the highest price so far (%)"); ax.legend(frameon=False, labelcolor=INK, fontsize=9, loc="lower left"); ax.set_title("Fall from the running peak", fontsize=12)


def shock_panel(ax):
    d = SH.drop("EW8").sort_values("fall"); y = np.arange(len(d))[::-1]; cols = [BLUE if s == "SPY" else GRAY for s in d.index]
    ax.barh(y, -100 * d["fall"], color=cols, height=0.62)
    for yi, (s, row) in zip(y, d.iterrows()):
        rec = "not by 2026" if pd.isna(row["trading_days_trough_to_recovery"]) else f"back after {int(row['trading_days_trough_to_recovery'])} days"; ax.text(-100 * row["fall"] + 1, yi, f"{-100 * row['fall']:.0f}%  {rec}", va="center", fontsize=8.2, color=INK)
    ax.set_yticks(y); ax.set_yticklabels(d.index, fontsize=9); ax.set_xlim(0, 125); ax.set_xlabel("fall from each stock's high to its low, Jan to Jun 2020 (%)"); ax.grid(axis="y", visible=False); ax.set_title("The 2020 shock: how far, how long to recover", fontsize=12)


def rolling(ax):
    for s in STOCKS: ax.plot(RL["month_end"], RL[f"corr_{s}"], color=GRAY, linewidth=0.9, alpha=0.5)
    ax.plot(RL["month_end"], RL[[f"corr_{s}" for s in STOCKS]].mean(axis=1), color=BLUE, linewidth=2.4, label="with SPY (mean of the eight)"); ax.plot(RL["month_end"], RL["avg_pair_corr"], color=ORANGE, linewidth=2.4, label="with each other (mean of 28 pairs)")
    ax.plot([], [], color=GRAY, linewidth=1, label="each stock with SPY"); ax.set_ylim(0, 1); ax.set_ylabel("correlation of daily returns, last 126 days"); ax.legend(frameon=False, labelcolor=INK, fontsize=8.5, loc="upper right"); ax.set_title("Correlations jump in a crash", fontsize=12)


def matrix(ax):
    m = pd.DataFrame(1.0, index=STOCKS, columns=STOCKS)
    for _, r in PA.iterrows(): m.loc[r["a"], r["b"]] = m.loc[r["b"], r["a"]] = r["full"]
    from matplotlib.colors import LinearSegmentedColormap
    ax.imshow(m.values, cmap=LinearSegmentedColormap.from_list("c", [BG, BLUE]), vmin=0, vmax=1); ax.grid(False)
    for i in range(8):
        for j in range(8): ax.text(j, i, f"{m.values[i, j]:.2f}", ha="center", va="center", fontsize=8.5, color=INK if m.values[i, j] < 0.8 else BG)
    ax.set_xticks(range(8)); ax.set_xticklabels(STOCKS, fontsize=8.5); ax.set_yticks(range(8)); ax.set_yticklabels(STOCKS, fontsize=8.5); ax.spines[:].set_visible(False); ax.set_title("Each pair, whole window", fontsize=12)


def beta_panel(ax):
    d = CB.loc[STOCKS + ["EW8"]]; x = np.arange(len(d)); w = 0.2
    ax.bar(x, d["beta"], width=0.5, color=[ORANGE if s == "EW8" else GRAY for s in d.index], yerr=1.96 * d["beta_se"], error_kw={"ecolor": INK, "elinewidth": 1, "capsize": 3}, label="whole window (95% interval)")
    ax.scatter(x + w, d["beta_pre"], marker="o", s=28, color=BLUE, zorder=3, label="to Feb 2020"); ax.scatter(x + w, d["beta_shock"], marker="D", s=28, color=GREEN, zorder=3, label="Feb 20 - Apr 30, 2020"); ax.scatter(x + w, d["beta_post"], marker="s", s=28, color=INK, zorder=3, label="since 2021")
    ax.axhline(1, color=DIM, linestyle="--", linewidth=1); ax.set_xticks(x); ax.set_xticklabels([s if s != "EW8" else "the 8" for s in d.index], fontsize=8.5); ax.set_ylabel("beta to SPY (slope of daily returns)"); ax.set_ylim(0, 2.2); ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, labelcolor=INK, fontsize=7.5, loc="upper left", ncol=2); ax.set_title("Betas: mostly below 1, above 1 in the crash", fontsize=12)


def heat(ax):
    from matplotlib.colors import LinearSegmentedColormap
    p = RS.pivot(index="series", columns="month_end", values="rel_12m").loc[STOCKS]; t = p.columns
    im = ax.imshow(100 * p.values, aspect="auto", cmap=LinearSegmentedColormap.from_list("d", [ORANGE, BG, BLUE]), vmin=-100, vmax=100, extent=[mdates_num(t[0]), mdates_num(t[-1]), -0.5, 7.5]); ax.grid(False); ax.xaxis_date()
    ax.set_yticks(range(8)); ax.set_yticklabels(STOCKS[::-1], fontsize=8.5); ax.spines[:].set_visible(False); ax.set_title("12-month return minus SPY's (blue: ahead, orange: behind)", fontsize=11)
    cb = plt.colorbar(im, ax=ax, pad=0.02, fraction=0.04); cb.set_label("points, capped at +-100", color=DIM, fontsize=8.5); cb.ax.tick_params(labelsize=8, colors=DIM); cb.outline.set_visible(False)


def mdates_num(t):
    import matplotlib.dates as md; return md.date2num(t)


def mom_panel(ax):
    x = np.arange(4); m = 100 * MO["mean_spread"]; lo = 100 * MO["spread_ci_low"]; hi = 100 * MO["spread_ci_high"]
    ax.bar(x, m, width=0.5, color=BLUE, yerr=[m - lo, hi - m], error_kw={"ecolor": INK, "elinewidth": 1.3, "capsize": 4})
    for i, v in enumerate(m): ax.text(i + 0.3, v, f"{v:.1f}", fontsize=9, color=INK, va="center")
    ax.axhline(0, color=DIM, linewidth=0.9); ax.set_xticks(x); ax.set_xticklabels([f"{j} months" for j in MO.index]); ax.set_ylim(-3, 2); ax.set_xlabel("how far back winners and losers are judged"); ax.set_ylabel("next month: top two minus bottom two (%)"); ax.grid(axis="x", visible=False)
    ax.set_title("Winners minus losers (95% bootstrap interval)", fontsize=12)


def persist_panel(ax):
    x = np.arange(len(PE)); ax.bar(x, PE["spearman"], width=0.55, color=[BLUE if v >= 0 else ORANGE for v in PE["spearman"]]); ax.axhline(0, color=DIM, linewidth=0.9)
    for i, v in enumerate(PE["spearman"]): ax.text(i, v + (0.03 if v >= 0 else -0.03), f"{v:.2f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=8.5, color=INK)
    ax.axhline(float(SU["mean_spearman_years"]), color=GREEN, linestyle="--", linewidth=1.3)
    ax.text(len(PE) - 0.5, float(SU["mean_spearman_years"]) + 0.04, f"mean {float(SU['mean_spearman_years']):.2f}", ha="right", fontsize=8.5, color=GREEN)
    ax.set_xticks(x); ax.set_xticklabels([f"{a} to\n{b}" for a, b in zip(PE["year"], PE["next_year"] % 100 if False else PE["next_year"])], fontsize=7.5); ax.set_ylim(-0.8, 0.8); ax.set_ylabel("rank correlation of one year with the next"); ax.grid(axis="x", visible=False)
    ax.set_title("Did last year's winners keep winning?", fontsize=12)


def main():
    (HERE / "charts").mkdir(exist_ok=True); e, s_ = PF.loc["EW8", "cagr"], PF.loc["SPY", "cagr"]
    fig, axes = plt.subplots(1, 2, figsize=(14, 8)); growth(axes[0], 10); axes[0].set_title("Growth of 100, dividends included", fontsize=14); mom_panel(axes[1]); axes[1].set_title("Winners minus losers, next month (95% interval)", fontsize=14)
    fig.suptitle(f"Eight restaurant stocks grew {100 * e:.1f}% a year against SPY's {100 * s_:.1f}%, and last year's winners did not keep winning", x=0.01, ha="left", fontsize=19, color=INK, y=0.98)
    fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(HERE / "charts" / "00_cover.png", dpi=100); plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.0), gridspec_kw={"width_ratios": [1.3, 1]}); growth(axes[0]); cagr_panel(axes[1]); save(fig, "01_performance.png")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), gridspec_kw={"width_ratios": [1, 1.05]}); underwater(axes[0]); shock_panel(axes[1]); save(fig, "02_drawdowns.png")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), gridspec_kw={"width_ratios": [1.15, 1]}); rolling(axes[0]); matrix(axes[1]); save(fig, "03_correlation.png")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), gridspec_kw={"width_ratios": [1, 1.15]}); beta_panel(axes[0]); heat(axes[1]); save(fig, "04_beta_strength.png")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.0)); mom_panel(axes[0]); persist_panel(axes[1]); save(fig, "05_momentum.png")


if __name__ == "__main__":
    main()
