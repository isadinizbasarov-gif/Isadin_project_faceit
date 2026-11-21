"""
Step 3 — test the hypotheses, build a win-prediction model, save charts.

Usage:
    python src/analysis.py
Outputs:
    reports/figures/*.png
    reports/results.md   (all numbers, copy the key ones into README)
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
OUT = []

plt.rcParams.update({
    "figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": .25, "font.size": 13, "axes.titlesize": 16,
    "axes.labelsize": 13, "legend.fontsize": 12, "axes.titlepad": 12,
})
C_MAIN, C_ALT, C_BAD = "#2a6fdb", "#9aa5b1", "#d64545"

# human-readable names for charts
PRETTY = {
    "adr": "Damage per round (ADR)", "kr": "Kills per round", "deaths_pr": "Deaths per round",
    "assists_pr": "Assists per round", "hs_pct": "Headshot %", "first_kills_pr": "Opening kills per round",
    "clutch_kills_pr": "Clutch kills per round", "utility_damage_pr": "Grenade damage per round",
    "flash_successes_pr": "Successful flashes per round", "sniper_kills_pr": "AWP kills per round",
    "hour": "Hour of day", "is_weekend": "Weekend", "match_in_session": "Match # in session",
    "loss_streak_before": "Losses in a row before", "streak_before": "Win/loss streak before",
    "party_size": "Friends in team", "days_since_prev": "Days since last match", "elo_diff": "Elo difference",
}


def say(text=""):
    print(text)
    OUT.append(text)


def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan
    p = k / n
    d = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / d
    return c - h, c + h


def winrate_bar(df, col, title, fname, order=None, min_n=10, xlabel=None):
    g = df.groupby(col, observed=True)["win"].agg(["sum", "count"])
    g = g[g["count"] >= min_n]
    if order is not None:
        g = g.reindex([o for o in order if o in g.index])
    g["wr"] = g["sum"] / g["count"]
    ci = np.array([wilson(k, n) for k, n in zip(g["sum"], g["count"])])
    base = df["win"].mean()
    fig, ax = plt.subplots(figsize=(9, 5))
    colors = [C_MAIN if w >= base else C_BAD for w in g["wr"]]
    ax.bar(g.index.astype(str), g["wr"] * 100, color=colors,
           yerr=[(g["wr"] - ci[:, 0]) * 100, (ci[:, 1] - g["wr"]) * 100], capsize=3, ecolor="#555")
    ax.axhline(base * 100, ls="--", c="#333", lw=1, label=f"overall {base:.0%}")
    for i, (wr, n) in enumerate(zip(g["wr"], g["count"])):
        ax.text(i, 2, f"n={n}", ha="center", fontsize=11, color="white")
    ax.set_ylabel("Win rate, %")
    ax.set_xlabel(xlabel or col)
    ax.set_title(title, loc="left", fontweight="bold")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / fname)
    plt.close(fig)
    return g


def chi2(df, col):
    t = pd.crosstab(df[col], df["win"])
    t = t[t.sum(axis=1) >= 10]
    if t.shape[0] < 2:
        return np.nan
    return stats.chi2_contingency(t)[1]


def main():
    df = pd.read_csv(ROOT / "data" / "matches.csv")
    df["start"] = pd.to_datetime(df["start"], utc=True)
    has_elo = df["elo_diff"].notna().mean() > 0.5
    ctrl = " + elo_diff" if has_elo else ""

    say("# Results\n")
    say(f"- Matches: **{len(df)}**, period {df['start'].min():%Y-%m-%d} → {df['start'].max():%Y-%m-%d}")
    say(f"- Overall win rate: **{df['win'].mean():.1%}**, mean K/D {df['kd'].mean():.2f}, mean ADR {df['adr'].mean():.1f}")
    say(f"- Sessions: {df['session_id'].nunique()}, mean matches per session {df.groupby('session_id').size().mean():.1f}\n")

    # ---------- H1: tilt ----------
    say("## H1. Tilt: do I lose more after a losing streak?")
    df["loss_streak_grp"] = df["loss_streak_before"].clip(upper=3).map({0: "0", 1: "1", 2: "2", 3: "3+"})
    g = winrate_bar(df, "loss_streak_grp", "Win rate after N losses in a row", "h1_tilt.png",
                    order=["0", "1", "2", "3+"], xlabel="Losses in a row before the match")
    for k, r in g.iterrows():
        say(f"- after {k} losses: {r['wr']:.1%} (n={int(r['count'])})")
    m = smf.logit(f"win ~ loss_streak_before{ctrl}", df.dropna(subset=["elo_diff"] if has_elo else [])).fit(disp=0)
    coef, p = m.params["loss_streak_before"], m.pvalues["loss_streak_before"]
    say(f"- Logistic regression{' (controlling for Elo difference)' if has_elo else ''}: "
        f"each extra loss in a row changes odds of winning ×{np.exp(coef):.2f}, p = {p:.3f}")
    say(f"- **Verdict:** {'supported' if p < .05 and coef < 0 else 'not supported'} at α = 0.05\n")



if __name__ == "__main__":
    main()
