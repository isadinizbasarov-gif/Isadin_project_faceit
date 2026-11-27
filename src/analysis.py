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

    # ---------- H2: time of day ----------
    say("## H2. Time of day: do I play worse at night?")
    order = ["morning 6-12", "day 12-18", "evening 18-24", "night 0-6"]
    g = winrate_bar(df, "daypart", "Win rate by time of day", "h2_daypart.png", order=order, xlabel="Local time")
    for k, r in g.iterrows():
        say(f"- {k}: {r['wr']:.1%} (n={int(r['count'])})")
    say(f"- Chi-square test p = {chi2(df, 'daypart'):.3f}")
    night = df["daypart"] == "night 0-6"
    if night.sum() >= 10:
        t = stats.mannwhitneyu(df.loc[night, "adr"].dropna(), df.loc[~night, "adr"].dropna())
        say(f"- ADR at night {df.loc[night, 'adr'].mean():.1f} vs other {df.loc[~night, 'adr'].mean():.1f}, "
            f"Mann-Whitney p = {t.pvalue:.3f}")
    # hourly ADR line
    h = df.groupby("hour")["adr"].agg(["mean", "count"])
    h = h[h["count"] >= 5]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.plot(h.index, h["mean"], marker="o", c=C_MAIN)
    ax.axhline(df["adr"].mean(), ls="--", c="#333", lw=1)
    ax.set(xlabel="Hour (local)", ylabel="Mean ADR", xticks=range(0, 24, 2))
    ax.set_title("My damage per round by hour of day", loc="left", fontweight="bold")
    fig.tight_layout(); fig.savefig(FIG / "h2_adr_by_hour.png"); plt.close(fig)
    say("")

    # ---------- H3: fatigue within a session ----------
    say("## H3. Fatigue: does performance drop the longer I play in one sitting?")
    df["mis_grp"] = df["match_in_session"].clip(upper=5).astype(int).astype(str).replace({"5": "5+"})
    g = winrate_bar(df, "mis_grp", "Win rate by match number in a session", "h3_session.png",
                    order=["1", "2", "3", "4", "5+"], xlabel="Match # in the session")
    for k, r in g.iterrows():
        say(f"- match #{k}: {r['wr']:.1%} (n={int(r['count'])})")
    rho, p = stats.spearmanr(df["match_in_session"], df["adr"], nan_policy="omit")
    say(f"- Spearman correlation (match # vs ADR): ρ = {rho:.3f}, p = {p:.3f}")
    m = smf.logit(f"win ~ match_in_session{ctrl}", df.dropna(subset=["elo_diff"] if has_elo else [])).fit(disp=0)
    say(f"- Logistic regression: each next match changes odds ×{np.exp(m.params['match_in_session']):.2f}, "
        f"p = {m.pvalues['match_in_session']:.3f}\n")

    # ---------- H4: friends ----------
    say("## H4. Friends: does a full stack win more, and with whom do I win most?")
    df["stack"] = df["party_size"].clip(lower=2).map({2: "duo (or solo)", 3: "3-stack", 4: "4-stack", 5: "full 5-stack"})
    g = winrate_bar(df, "stack", "Win rate by how many regular friends are in my team", "h4_stack.png",
                    order=["duo (or solo)", "3-stack", "4-stack", "full 5-stack"], xlabel="")
    for k, r in g.iterrows():
        say(f"- {k}: {r['wr']:.1%} (n={int(r['count'])})")
    say(f"- Chi-square p = {chi2(df, 'stack'):.3f}")
    m = smf.logit(f"win ~ party_size{ctrl}", df).fit(disp=0)
    say(f"- Logistic regression: each extra friend changes odds ×{np.exp(m.params['party_size']):.2f}, "
        f"p = {m.pvalues['party_size']:.3f}")
    rho, p = stats.spearmanr(df["party_size"], df["kd"])
    say(f"- My own K/D vs party size: Spearman ρ = {rho:.3f}, p = {p:.3f}")
    # per-friend effect (anonymised F1, F2, ...)
    fr = sorted({f for s_ in df["friends"].dropna() for f in s_.split("|")}, key=lambda x: int(x[1:]))
    rows = []
    for f in fr:
        w = df["friends"].fillna("").str.split("|").apply(lambda l: f in l)
        if w.sum() < 50 or (~w).sum() < 50:
            continue
        rows.append(dict(friend=f, games=int(w.sum()), wr_with=df.loc[w, "win"].mean(),
                         wr_without=df.loc[~w, "win"].mean(), my_kd_with=df.loc[w, "kd"].mean(),
                         p=stats.chi2_contingency(pd.crosstab(w, df["win"]))[1]))
    if rows:
        fr_df = pd.DataFrame(rows).set_index("friend")
        fr_df["delta_pp"] = (fr_df["wr_with"] - fr_df["wr_without"]) * 100
        fr_df = fr_df.sort_values("delta_pp")
        say("\nWin rate with vs without each regular teammate (anonymised):\n")
        say(fr_df.round(3).to_markdown())
        fig, ax = plt.subplots(figsize=(9, 0.42 * len(fr_df) + 1.8))
        ax.barh(fr_df.index + "  (n=" + fr_df["games"].astype(str) + ")", fr_df["delta_pp"],
                color=[C_MAIN if v > 0 else C_BAD for v in fr_df["delta_pp"]])
        ax.axvline(0, c="#333", lw=1)
        ax.set_xlabel("Win rate with this friend minus without (percentage points)")
        ax.set_title("Who is my lucky teammate?", loc="left", fontweight="bold")
        fig.tight_layout(); fig.savefig(FIG / "h4_friends.png"); plt.close(fig)
        say(f"- Note: {len(fr_df)} comparisons → with Bonferroni correction significance needs p < {0.05/len(fr_df):.4f}")
    say("")

    # ---------- H5: maps ----------
    say("## H5. Maps: where am I actually good?")
    mp = df.groupby("map").agg(n=("win", "size"), wr=("win", "mean"), adr=("adr", "mean"), kd=("kd", "mean"))
    mp = mp[mp["n"] >= 15].sort_values("wr", ascending=False)
    say(mp.round(3).to_markdown())
    say(f"- Chi-square p (win rate differs between maps) = {chi2(df[df['map'].isin(mp.index)], 'map'):.3f}")
    winrate_bar(df[df["map"].isin(mp.index)], "map", "Win rate by map", "h5_maps.png",
                order=list(mp.index), min_n=15, xlabel="")
    say("")

    # ---------- Long-term trend ----------
    say("## Progress over time: Elo vs my stats")
    q = df.set_index("start").resample("QE").agg(
        {"my_team_elo": "mean", "kd": "mean", "adr": "mean", "win": ["mean", "size"]})
    q.columns = ["team_elo", "kd", "adr", "wr", "n"]
    q = q[q["n"] >= 20]
    q.index = q.index.tz_localize(None).to_period("Q").astype(str)
    say(q.round(2).to_markdown())
    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax1.plot(q.index, q["team_elo"], c=C_MAIN, marker="o", label="Avg Elo of my team")
    ax1.set_ylabel("Elo", color=C_MAIN)
    ax2 = ax1.twinx()
    ax2.plot(q.index, q["wr"] * 100, c=C_BAD, marker="s", label="Win rate %")
    ax2.plot(q.index, q["kd"] * 50, c=C_ALT, marker="^", label="K/D × 50")
    ax2.set_ylim(20, 80); ax2.set_ylabel("Win rate % / K/D×50", color="#666"); ax2.grid(False)
    ax1.set_title("Elo goes up, win rate & K/D stay flat", loc="left", fontweight="bold")
    fig.legend(loc="upper left", bbox_to_anchor=(0.09, 0.86), frameon=False, fontsize=12)
    ax1.tick_params(axis="x", rotation=45)
    fig.tight_layout(); fig.savefig(FIG / "trend.png"); plt.close(fig)
    rho, p = stats.spearmanr(df["match_index"], df["my_team_elo"], nan_policy="omit")
    rho2, p2 = stats.spearmanr(df["match_index"], df["kd"], nan_policy="omit")
    say(f"- Team Elo over time: ρ = {rho:.3f} (p = {p:.3g}); my K/D over time: ρ = {rho2:.3f} (p = {p2:.3f})\n")

    # ---------- H6: in-match — what do I do in winning games? ----------
    say("## H6. In the game: which of MY actions matter for the win?")
    _, edges = pd.qcut(df["adr"], 5, retbins=True)
    adr_lbl = [f"<{edges[1]:.0f}"] + [f"{a:.0f}–{b:.0f}" for a, b in zip(edges[1:-2], edges[2:-1])] + [f"{edges[-2]:.0f}+"]
    df["adr_q"] = pd.qcut(df["adr"], 5, labels=adr_lbl)
    g = winrate_bar(df.dropna(subset=["adr_q"]), "adr_q", "The more damage I deal, the more I win",
                    "h6_adr.png", order=adr_lbl, xlabel="My damage per round (ADR), 5 equal groups of matches")
    for k, r in g.iterrows():
        say(f"- ADR {k}: {r['wr']:.1%} (n={int(r['count'])})")
    df["kill_rank_lbl"] = df["kill_rank_in_team"].clip(upper=5).astype(int).astype(str)
    g = df.groupby("kill_rank_lbl")["win"].agg(["mean", "count"])
    say("- Win rate by my kill rank inside the team (1 = top-fragger): " +
        ", ".join(f"#{k}: {r['mean']:.0%}" for k, r in g.iterrows()) +
        f" — chi² p = {chi2(df, 'kill_rank_lbl'):.3f}")
    cand = ["adr", "kr", "deaths_pr", "assists_pr", "hs_pct", "first_kills_pr", "clutch_kills_pr",
            "utility_damage_pr", "flash_successes_pr", "sniper_kills_pr"]
    cand = [c for c in cand if c in df and df[c].notna().mean() > .9]
    x = df.dropna(subset=cand + ["win"])
    Z = (x[cand] - x[cand].mean()) / x[cand].std()
    m = smf.logit("win ~ " + " + ".join(cand), pd.concat([Z, x["win"]], axis=1)).fit(disp=0)
    co = pd.DataFrame({"odds_x_per_1sd": np.exp(m.params[cand]), "p": m.pvalues[cand]}).sort_values("odds_x_per_1sd")
    say("\nLogistic regression on my standardized in-match stats (odds multiplier per +1 SD, all together):\n")
    say(co.round(3).to_markdown())
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.barh([PRETTY.get(c, c) for c in co.index], (co["odds_x_per_1sd"] - 1) * 100,
            color=[(C_MAIN if v > 1 else C_BAD) if p < .05 else C_ALT for v, p in zip(co["odds_x_per_1sd"], co["p"])])
    ax.axvline(0, c="#333", lw=1)
    ax.set_xlabel("Change in odds of winning when the stat is higher than usual, %\n(blue = helps, red = hurts, grey = no real effect)")
    ax.set_title("Which of my in-game stats drive wins", loc="left", fontweight="bold")
    fig.tight_layout(); fig.savefig(FIG / "h6_drivers.png"); plt.close(fig)
    say(f"- Pseudo R² = {m.prsquared:.3f}\n")

    # ---------- Model: what predicts a win? ----------
    say("## Model: can I predict a win before the match starts?")
    pre = ["hour", "is_weekend", "match_in_session", "loss_streak_before", "streak_before",
           "party_size", "days_since_prev"] + (["elo_diff"] if has_elo else [])
    d = df.dropna(subset=pre + ["win"]).copy()
    d["days_since_prev"] = d["days_since_prev"].clip(upper=30)
    cut = int(len(d) * 0.8)  # time-based split: train on past, test on most recent 20%
    tr, te = d.iloc[:cut], d.iloc[cut:]
    if te["win"].nunique() == 2 and len(te) >= 30:
        lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(tr[pre], tr["win"])
        gb = GradientBoostingClassifier(max_depth=2, n_estimators=150, learning_rate=.05,
                                        random_state=0).fit(tr[pre], tr["win"])
        auc_lr = roc_auc_score(te["win"], lr.predict_proba(te[pre])[:, 1])
        auc_gb = roc_auc_score(te["win"], gb.predict_proba(te[pre])[:, 1])
        say(f"- Pre-match features: {', '.join(pre)}")
        if te["faceit_win_prob"].notna().all():
            say(f"- Baseline — FACEIT's own pre-match win probability: AUC {roc_auc_score(te['win'], te['faceit_win_prob']):.3f}")
        say(f"- Test ROC AUC (last 20% of matches): logistic {auc_lr:.3f}, gradient boosting {auc_gb:.3f} "
            f"(0.5 = coin flip)")
        imp = permutation_importance(gb, te[pre], te["win"], scoring="roc_auc", n_repeats=20, random_state=0)
        s = pd.Series(imp.importances_mean, index=pre).sort_values()
        fig, ax = plt.subplots(figsize=(9, 5))
        ax.barh([PRETTY.get(c, c) for c in s.index], s.values, color=[C_MAIN if v > 0 else C_ALT for v in s.values])
        ax.set_xlabel("Drop in AUC when feature is shuffled")
        ax.set_title("What predicts my wins (before the match)", loc="left", fontweight="bold")
        fig.tight_layout(); fig.savefig(FIG / "model_importance.png"); plt.close(fig)
        aucs = {"Coin flip": 0.5, "FACEIT's own\nwin probability": roc_auc_score(te["win"], te["faceit_win_prob"]),
                "My model\n(logistic)": auc_lr, "My model\n(boosting)": auc_gb}
        fig, ax = plt.subplots(figsize=(9, 5))
        b = ax.bar(list(aucs), [v * 100 for v in aucs.values()], color=[C_ALT, C_BAD, C_MAIN, C_MAIN])
        ax.bar_label(b, labels=[f"{v:.2f}" for v in aucs.values()], padding=4, fontsize=14, fontweight="bold")
        ax.set_ylim(0, 100); ax.axhline(50, ls="--", c="#333", lw=1)
        ax.set_ylabel("Prediction quality (ROC AUC × 100)")
        ax.set_title("Predicting a win before the match = coin flip", loc="left", fontweight="bold")
        fig.tight_layout(); fig.savefig(FIG / "model_auc.png"); plt.close(fig)
        say("- Feature importance (permutation, AUC drop): " +
            ", ".join(f"{k} {v:+.3f}" for k, v in s.sort_values(ascending=False).items()))
    else:
        say("- Not enough data for a test split.")

    (ROOT / "reports" / "results.md").write_text("\n".join(OUT), encoding="utf-8")
    print(f"\nSaved reports/results.md and {len(list(FIG.glob('*.png')))} figures in reports/figures/")


if __name__ == "__main__":
    main()
