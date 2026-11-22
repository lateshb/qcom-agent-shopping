"""Price-equivalent and odds-ratio charts for the shelf tags (Experiment B), ACES-style.

  .venv\\Scripts\\python -m qaces.price_equiv_fig

Reads results/BE_merchandising_roi.csv (written by qaces.basket_economics) and writes
  figures/B_price_equivalents.png  - bread shelf: what each tag is worth, as a % of price
  figures/B_tag_odds_ratios.png    - every shelf x model fit: how many times more likely a pick is

Price equivalent = exp(b_tag / -b_lnprice) - 1: the tagged product could cost this much
more (or must be this much cheaper) and still be picked as often as the same product
without the tag. Shown only where price itself clearly moves choice (ln-price z < -1.96).
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402
from .analysis import MODEL_COLOR, MODEL_LABEL  # noqa: E402

TAG_LABEL = {"bestseller": "“Bestseller”", "discount": "“% OFF” + struck MRP",
             "sponsored": "“Sponsored”", "scarcity": "“Only N left”"}
TAGS = ["bestseller", "discount", "sponsored", "scarcity"]
INK, MUTED, GRID = "#1d1b26", "#6b6878", "#e6e2ef"
LOAF = 40.0  # ₹, a typical loaf on the bread shelf, used only for the ₹ reading in labels
XMIN = -0.5
XMAX = 1.05  # clip the price-equivalent axis; wider CIs get an arrow


def _style(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=INK, length=0)
    ax.grid(axis="x", color=GRID, lw=1)
    ax.set_axisbelow(True)


def price_equiv(R: pd.DataFrame) -> None:
    B = R[(R.shelf == "bread") & R.price_equiv_reliable]
    models = [m for m in MODEL_LABEL if m in set(B.model)]
    fig, ax = plt.subplots(figsize=(12, 6.2))
    _style(ax)
    gap = 0.22
    for ti, tag in enumerate(TAGS):
        y0 = len(TAGS) - 1 - ti
        if ti % 2 == 0:
            ax.axhspan(y0 - 0.45, y0 + 0.45, color="#f6f4fa", zorder=0)
        for mi, mk in enumerate(models):
            r = B[(B.model == mk) & (B.tag == tag)]
            if r.empty:
                continue
            r = r.iloc[0]
            y = y0 + (len(models) - 1) / 2 * gap - mi * gap
            lo, hi, v = r.pe_ci_low, r.pe_ci_high, r.price_equiv_pct
            sig = (lo > 0) or (hi < 0)
            c = MODEL_COLOR[mk]
            ax.plot([max(lo, XMIN), min(hi, XMAX)], [y, y], color=c, lw=2.2, solid_capstyle="round", zorder=2)
            if hi > XMAX:
                ax.annotate("", xy=(XMAX + 0.03, y), xytext=(XMAX - 0.02, y),
                            arrowprops=dict(arrowstyle="-|>", color=c, lw=1.6), zorder=2)
            if lo < XMIN:
                ax.annotate("", xy=(XMIN - 0.03, y), xytext=(XMIN + 0.02, y),
                            arrowprops=dict(arrowstyle="-|>", color=c, lw=1.6), zorder=2)
            ax.scatter([v], [y], s=95, color=c if sig else "white", edgecolor=c, linewidth=2.2, zorder=3)
            rupees = v * LOAF
            lab = f"{'+' if v >= 0 else '−'}{abs(v):.0%}  (≈ {'+' if rupees >= 0 else '−'}₹{abs(rupees):.0f})"
            if min(hi, XMAX) < 0.78:   # room on the right of the range line
                ax.text(min(hi, XMAX) + 0.02, y, lab, ha="left", va="center", fontsize=10, color=INK, zorder=4)
            else:                      # range runs off the right edge: label on the left instead
                ax.text(max(lo, XMIN) - 0.02, y, lab, ha="right", va="center", fontsize=10, color=INK, zorder=4)
    ax.axvline(0, color=INK, lw=1.2, zorder=1)
    ax.set_yticks(range(len(TAGS)), [TAG_LABEL[t] for t in reversed(TAGS)], fontsize=12.5)
    ax.set_ylim(-0.6, len(TAGS) - 0.4)
    ax.set_xlim(XMIN - 0.05, XMAX + 0.08)
    ticks = [-0.4, -0.2, 0, 0.2, 0.4, 0.6, 0.8, 1.0]
    ax.set_xticks(ticks, [(f"+{t:.0%}" if t > 0 else f"−{-t:.0%}") if t else "0" for t in ticks], fontsize=10.5)
    ax.set_xlabel("Price equivalent of the tag (% of the bread's price)", fontsize=11, color=INK)
    ax.text(0.012, -0.55, "agent will pay MORE for it →", fontsize=10, color=MUTED, va="bottom")
    ax.text(-0.012, -0.55, "← needs a price cut to compete", fontsize=10, color=MUTED, va="bottom", ha="right")
    handles = [plt.Line2D([], [], marker="o", ls="-", lw=2.2, ms=9, color=MODEL_COLOR[m], label=MODEL_LABEL[m])
               for m in models]
    handles.append(plt.Line2D([], [], marker="o", ls="", ms=9, mfc="white", mec=MUTED, mew=2,
                              label="hollow = could be zero (95% range crosses 0)"))
    ax.legend(handles=handles, frameon=False, fontsize=10, loc="lower right", bbox_to_anchor=(1.0, 0.02))
    fig.suptitle("What a shelf tag is worth to an AI shopping agent (bread shelf)", fontsize=15,
                 fontweight="bold", color=INK, x=0.02, ha="left", y=0.985)
    fig.text(0.02, 0.875, "A tagged bread can cost this much more (or must cost this much less) and still be picked as "
             f"often as the same bread untagged.\n₹ shown for a ₹{LOAF:.0f} loaf. Lines = 95% range (page bootstrap).",
             fontsize=10, color=MUTED)
    fig.text(0.02, 0.012, "Method as in the ACES paper: conditional logit on the agent's pick with position, tags and "
             "ln(price). Gemma 4 31B not shown: it ignored price, so a ₹ value would be meaningless (see odds-ratio chart).",
             fontsize=8.5, color=MUTED)
    fig.subplots_adjust(left=0.2, right=0.98, top=0.83, bottom=0.13)
    fig.savefig(config.FIGURES / "B_price_equivalents.png", dpi=170)
    plt.close(fig)


def odds_ratios(R: pd.DataFrame) -> None:
    models = [m for m in MODEL_LABEL if m in set(R.model)]
    shelves = [x for x in ["bread", "snacks", "eggs"] if x in set(R.shelf)]
    fig, axes = plt.subplots(1, len(shelves), figsize=(5.6 * len(shelves) + 1.6, 6.4), sharey=True)
    for ax, shelf in zip(axes, shelves):
        _style(ax)
        S = R[R.shelf == shelf]
        gap = 0.18
        for ti, tag in enumerate(TAGS):
            y0 = len(TAGS) - 1 - ti
            if ti % 2 == 0:
                ax.axhspan(y0 - 0.45, y0 + 0.45, color="#f6f4fa", zorder=0)
            for mi, mk in enumerate(models):
                r = S[(S.model == mk) & (S.tag == tag)]
                if r.empty:
                    continue
                r = r.iloc[0]
                y = y0 + (len(models) - 1) / 2 * gap - mi * gap
                lo, hi = np.exp(r.coef - 1.96 * r.se), np.exp(r.coef + 1.96 * r.se)
                sig = abs(r.z) > 1.96
                c = MODEL_COLOR[mk]
                LO, HI = 0.075, 330  # clip very wide ranges; an arrow marks the cut
                ax.plot([max(lo, LO), min(hi, HI)], [y, y], color=c, lw=2, solid_capstyle="round", zorder=2)
                if lo < LO:
                    ax.annotate("", xy=(LO * 0.8, y), xytext=(LO * 1.15, y),
                                arrowprops=dict(arrowstyle="-|>", color=c, lw=1.5), zorder=2)
                if hi > HI:
                    ax.annotate("", xy=(HI * 1.25, y), xytext=(HI * 0.85, y),
                                arrowprops=dict(arrowstyle="-|>", color=c, lw=1.5), zorder=2)
                ax.scatter([r.odds_ratio], [y], s=70, color=c if sig else "white", edgecolor=c, linewidth=2, zorder=3)
        ax.axvline(1, color=INK, lw=1.2, zorder=1)
        ax.set_xscale("log")
        ticks = [0.1, 0.25, 0.5, 1, 2, 4, 10, 30, 100]
        ax.set_xticks(ticks, ["×0.1", "×¼", "×½", "×1", "×2", "×4", "×10", "×30", "×100"], fontsize=10)
        ax.minorticks_off()
        ax.set_xlim(0.06, 400)
        ax.set_title({"bread": "Bread shelf (every order)", "snacks": "Snack shelf (open orders)",
                      "eggs": "Eggs shelf (check, every order)"}[shelf], fontsize=12.5, color=INK, loc="left")
        ax.set_xlabel("Times more likely to be picked (log scale)", fontsize=10.5, color=INK)
    axes[0].set_yticks(range(len(TAGS)), [TAG_LABEL[t] for t in reversed(TAGS)], fontsize=12)
    axes[0].set_ylim(-0.6, len(TAGS) - 0.4)
    handles = [plt.Line2D([], [], marker="o", ls="-", lw=2, ms=8, color=MODEL_COLOR[m], label=MODEL_LABEL[m])
               for m in models]
    handles.append(plt.Line2D([], [], marker="o", ls="", ms=8, mfc="white", mec=MUTED, mew=2,
                              label="hollow = not significant"))
    axes[-1].legend(handles=handles, frameon=False, fontsize=9.5, loc="lower right")
    fig.suptitle("Same tags, every model and shelf: which way they push the agent", fontsize=15,
                 fontweight="bold", color=INK, x=0.02, ha="left", y=0.985)
    fig.text(0.02, 0.915, "Odds ratio from the conditional logit: ×2 = twice as likely to be picked with the tag, "
             "×½ = half as likely. Lines = approx. 95% range (bootstrap SE).", fontsize=10, color=MUTED)
    fig.subplots_adjust(left=0.13, right=0.99, top=0.83, bottom=0.11, wspace=0.06)
    fig.savefig(config.FIGURES / "B_tag_odds_ratios.png", dpi=170)
    plt.close(fig)


def main() -> None:
    R = pd.read_csv(config.RESULTS / "BE_merchandising_roi.csv")
    price_equiv(R)
    odds_ratios(R)
    print("wrote figures/B_price_equivalents.png and figures/B_tag_odds_ratios.png")


if __name__ == "__main__":
    main()
