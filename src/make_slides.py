"""
Step 4 — build the slide deck reports/slides.pdf from the figures.
Run after analysis.py:   python src/make_slides.py
"""
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "reports" / "figures"
OUT = ROOT / "reports" / "slides.pdf"

INK, MUTED, BLUE, RED, BG = "#1d2433", "#6b7685", "#2a6fdb", "#d64545", "#ffffff"
W, H = 13.333, 7.5  # 16:9


def slide(pdf, n, kicker, title, sub=None, img=None, bullets=None, img_box=(0.40, 0.08, 0.58, 0.80)):
    fig = plt.figure(figsize=(W, H), facecolor=BG)
    narrow = img is not None
    fig.text(0.04, 0.90, kicker.upper(), fontsize=13, color=BLUE, fontweight="bold")
    title_lines = title.count("\n") + 1
    fig.text(0.04, 0.84, title, fontsize=32 if narrow else 36, color=INK, fontweight="bold", va="top",
             linespacing=1.1)
    y = 0.84 - 0.085 * title_lines - 0.04
    if sub:
        t = textwrap.fill(sub, 34 if narrow else 80)
        fig.text(0.04, y, t, fontsize=17, color=MUTED, va="top", linespacing=1.3)
        y -= 0.048 * (t.count("\n") + 1) + 0.05
    for b in bullets or []:
        t = textwrap.fill(b, 38 if narrow else 85, subsequent_indent="   ")
        fig.text(0.04, y, "•  " + t, fontsize=15 if narrow else 19, color=INK, va="top", linespacing=1.3)
        y -= (0.042 if narrow else 0.052) * (t.count("\n") + 1) + 0.03
    if img:
        ax = fig.add_axes(img_box)
        ax.imshow(mpimg.imread(FIG / img))
        ax.axis("off")
    fig.text(0.96, 0.03, str(n), fontsize=11, color=MUTED, ha="right")
    fig.text(0.04, 0.03, "Izbasarov Isadin · Is FACEIT just a coin flip? · 1,467 of my CS2 matches", fontsize=11, color=MUTED)
    pdf.savefig(fig)
    plt.close(fig)


def big_numbers(pdf, n):
    fig = plt.figure(figsize=(W, H), facecolor=BG)
    fig.text(0.04, 0.90, "THE DATA", fontsize=13, color=BLUE, fontweight="bold")
    fig.text(0.04, 0.81, "2.5 years of my own FACEIT history", fontsize=30, color=INK, fontweight="bold", va="top")
    nums = [("1,467", "matches with\nfull stats"), ("300", "gaming\nsessions"),
            ("~40", "stats per match\n(kills, entries, utility…)"), ("17", "regular teammates\n(anonymised)")]
    for i, (big, small) in enumerate(nums):
        x = 0.04 + i * 0.24
        fig.text(x, 0.58, big, fontsize=54, color=BLUE, fontweight="bold", va="top")
        fig.text(x, 0.40, small, fontsize=16, color=MUTED, va="top")
    fig.text(0.04, 0.20, "Source: official FACEIT Data API · June 2024 – Nov 2026 · win rate 49.4%, K/D 1.08, ADR 72.8",
             fontsize=15, color=INK)
    fig.text(0.96, 0.03, str(n), fontsize=11, color=MUTED, ha="right")
    pdf.savefig(fig)
    plt.close(fig)


def main():
    with PdfPages(OUT) as pdf:
        # 1 title
        fig = plt.figure(figsize=(W, H), facecolor=INK)
        fig.text(0.06, 0.62, "Is FACEIT just\na coin flip?", fontsize=60, color="white", fontweight="bold", va="center")
        fig.text(0.06, 0.34, "Testing CS2 gamer myths on 1,467 of my own matches", fontsize=22, color="#c9d3e0")
        fig.text(0.06, 0.12, "Izbasarov Isadin  ·  FACEIT: Parad1s3B  ·  DSA course project", fontsize=15, color="#8c99ab")
        pdf.savefig(fig); plt.close(fig)

        # 2 question + myths
        slide(pdf, 2, "The question", "Every CS player \"knows\" these rules.\nAre they true?",
              bullets=["Don't play tilted — after losses you keep losing",
                       "Don't play at night — you're worse at 3 am",
                       "Stop after a few games — you get tired",
                       "Play in a full stack — friends win more",
                       "…and can a win be predicted before the match?"])
        # 3 data
        big_numbers(pdf, 3)
        # 4 myths
        slide(pdf, 4, "Myths", "Tilt is a myth\n(at least for me)",
              sub="Win rate barely moves after 0, 1, 2 or 3+ losses in a row.",
              bullets=["Tilt: p = 0.81", "Night vs evening: 52% vs 50%, p = 0.35",
                       "Long sessions: no drop, p = 0.70", "Full 5-stack vs smaller: p = 0.39"],
              img="h1_tilt.png")
        # 5 coin flip
        slide(pdf, 5, "Before the match", "It's a coin flip",
              sub="Nothing known before the match predicts the result — not even FACEIT's own odds.",
              bullets=["FACEIT's win probability is always 45–55%", "Matchmaking makes teams this even"],
              img="model_auc.png")
        # 6 ADR
        slide(pdf, 6, "Inside the match", "It's me who decides",
              sub="My win rate almost doubles with my damage per round.",
              bullets=["ADR < 58  →  35% wins", "ADR 87+   →  67% wins"],
              img="h6_adr.png")
        # 7 drivers
        slide(pdf, 7, "What exactly matters", "Don't die.",
              sub="Of all my stats, deaths per round hurt the most; kills and assists help.",
              bullets=["Headshot % and flashes: no effect", "Many clutch kills = team already losing",
                       "Caveat: losing rounds also causes deaths"],
              img="h6_drivers.png")
        # 8 trend
        slide(pdf, 8, "2.5 years", "+600 Elo, same me",
              sub="My team's Elo rose from ~1480 to ~2080, but my K/D and win rate stayed flat.",
              bullets=["Every new level brings stronger opponents", "Matchmaking pulls everyone back to 50%"],
              img="trend.png")
        # 9 takeaways
        slide(pdf, 9, "Takeaways", "What I learned",
              bullets=["Gamer myths (tilt, night, fatigue, stack) don't show up in 1,467 matches",
                       "Before the match it's 50/50 — matchmaking works",
                       "Inside the match: survive, deal damage, help teammates",
                       "Methods: χ², Mann-Whitney, logistic regression, gradient boosting, time-based split",
                       "Limits: observational data, small effects may stay hidden",
                       "Code & data: github.com/isadinizbasarov-gif/Isadin_project_faceit"],
              img=None)
    print(f"Saved {OUT}")


if __name__ == "__main__":
    main()
