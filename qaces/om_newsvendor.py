"""Step 9: Experiment C - what agent choice concentration means for stocking.

  .venv\\Scripts\\python -m qaces.om_newsvendor --run main

SCENARIO, NOT REAL DARK-STORE ECONOMICS. All money and demand numbers below
are ASSUMPTIONS chosen to be plausible for packaged bread; only the choice
SHARES come from our experiment (Experiment B, bread shelf, 8 SKUs).

Setup
- One dark store sells bread: total demand LAMBDA_TOTAL loaves/day (assumed).
- Demand for SKU i is Poisson(LAMBDA_TOTAL * share_i).
- Newsvendor: Q_i* = smallest Q with P(D_i <= Q) >= Cu/(Cu+Co).
- Three demand patterns: EVEN (1/8 each - a simple reference for spread-out
  human demand, NOT measured human data), AGENT A shares, AGENT B shares.
- Model-switch shock: the store stocks for agent A's shares, but shoppers'
  agents switch to model B, so demand follows B's shares.
"""
from __future__ import annotations

import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import poisson  # noqa: E402

from . import config  # noqa: E402

# ---- ASSUMPTIONS (labelled everywhere they are used)
LAMBDA_TOTAL = 80        # loaves per day at one dark store
PRICE = 40.0             # ₹ selling price per loaf
COST = 30.0              # ₹ purchase cost
SALVAGE = 25.0           # ₹ value of an unsold loaf (returned / sold off next day)
CU = PRICE - COST        # ₹10 lost margin per loaf short
CO = COST - SALVAGE      # ₹5 lost per loaf left over
CR = CU / (CU + CO)      # critical ratio = 0.667
MODEL_LABEL = {"flash": "Gemini 3.8 Flash", "lite": "Gemini 3.5 Flash-Lite", "gemma": "Gemma 4 26B",
               "lite31": "Gemini 3.1 Flash-Lite", "gemma31": "Gemma 4 31B",
               "hydrogen": "Gemini 4 Hydrogen", "bedrock_claude": "Claude Haiku 4.5 (Bedrock)", "bedrock_nova": "Amazon Nova 2 Lite (Bedrock)"}


def q_star(lam: float) -> int:
    return 0 if lam <= 0 else int(poisson.ppf(CR, lam))


def expected(Q: int, lam: float) -> tuple[float, float]:
    """(expected leftover, expected shortage) for Poisson(lam) demand and stock Q."""
    if lam <= 0:
        return float(Q), 0.0
    k = np.arange(0, int(max(Q, lam) + 12 * np.sqrt(lam) + 30))
    p = poisson.pmf(k, lam)
    over = float(np.sum(np.maximum(Q - k, 0) * p))
    under = float(np.sum(np.maximum(k - Q, 0) * p))
    return over, under


def evaluate(stock_shares: pd.Series, demand_shares: pd.Series) -> dict:
    Q = {s: q_star(LAMBDA_TOTAL * stock_shares[s]) for s in stock_shares.index}
    left = short = 0.0
    for s in stock_shares.index:
        o, u = expected(Q[s], LAMBDA_TOTAL * demand_shares.get(s, 0.0))
        left += o
        short += u
    total_q = sum(Q.values())
    return {"stock_units": total_q, "safety_stock": total_q - LAMBDA_TOTAL,
            "exp_leftover": left, "exp_short": short,
            "fill_rate": 1 - short / LAMBDA_TOTAL,
            "exp_cost_inr": CO * left + CU * short,
            "hhi": float((demand_shares ** 2).sum())}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="main")
    a = ap.parse_args()
    sh = pd.read_csv(config.RESULTS / "B_bread_shares.csv")
    # all 8 breads on the shelf (some may never be chosen by an agent)
    st = pd.read_csv(config.DATA / "b_staples.csv")
    breads = st[st.staple == "bread"]["name"].tolist()
    shares = {"even": pd.Series(1 / len(breads), index=breads)}
    for mk in sh.model.unique():
        s = sh[sh.model == mk].set_index("title")["share"].reindex(breads).fillna(0.0)
        shares[mk] = s / s.sum()
    models = [m for m in MODEL_LABEL if m in shares]

    rows = []
    for name, s in shares.items():
        rows.append({"scenario": f"stock for {name}, demand {name}", **evaluate(s, s)})
    # switch scenarios: a real version update first, then a change of model family
    pairs = [("lite31", "lite"), ("lite", "gemma"), ("gemma", "gemma31"), ("lite", "hydrogen")]
    for A, B in pairs:
        if A in shares and B in shares:
            rows.append({"scenario": f"stock for {A}, demand switches to {B}", **evaluate(shares[A], shares[B])})
    if models:
        A = "lite" if "lite" in shares else models[0]
        rows.append({"scenario": f"stock for even, demand switches to {A}", **evaluate(shares["even"], shares[A])})
    T = pd.DataFrame(rows)
    T.to_csv(config.RESULTS / "C_newsvendor.csv", index=False)
    pd.DataFrame(shares).to_csv(config.RESULTS / "C_shares_used.csv")
    print("ASSUMED: demand", LAMBDA_TOTAL, "/day, price ₹", PRICE, "cost ₹", COST, "salvage ₹", SALVAGE,
          f"-> Cu ₹{CU:.0f}, Co ₹{CO:.0f}, critical ratio {CR:.3f}")
    print(pd.DataFrame(shares).round(3).to_string())
    print(T.round(2).to_string(index=False))

    # ---- one figure, two panels
    fig, ax = plt.subplots(1, 2, figsize=(14, 5))
    same = T[T.scenario.str.contains("demand switches") == False]  # noqa: E712
    lab = [s.split(",")[0].replace("stock for ", "") for s in same.scenario]
    lab = ["Even split (reference)" if x == "even" else MODEL_LABEL.get(x, x) for x in lab]
    lab = [x.replace("Gemini ", "").replace(" Flash-Lite", "\nFlash-Lite").replace("Gemma 4 ", "Gemma 4\n")
           .replace("Even split (reference)", "Even split\n(reference)") for x in lab]
    # Left panel: expected daily mismatch cost when stock matches demand. (Total
    # safety stock is shown in the table; at 80 loaves/day whole-loaf rounding
    # makes it nearly equal across patterns, so cost is the clearer measure.)
    ax[0].bar(lab, same.exp_cost_inr, color=["#b8c4d6"] + ["#1f5fa8"] * (len(same) - 1))
    top = same.exp_cost_inr.max()
    for i, (v, h, f) in enumerate(zip(same.exp_cost_inr, same.hhi, same.fill_rate)):
        ax[0].text(i, v + top * 0.02, f"₹{v:.0f}\nconc. {h:.2f}\nfill {f:.0%}", ha="center", fontsize=7.5)
    ax[0].set_ylim(0, top * 1.3)
    ax[0].tick_params(axis="x", labelsize=8)
    ax[0].set_ylabel("Expected daily cost of over/under stock (₹, assumed)")
    ax[0].set_title("Concentrated demand is cheaper to stock", fontsize=11)
    sw = T[T.scenario.str.contains("switches")]
    base_cost = same.set_index(same.scenario.str.split(",").str[0])["exp_cost_inr"]
    names, vals_match, vals_switch = [], [], []
    for _, r in sw.iterrows():
        stock_for = r.scenario.split(",")[0].replace("stock for ", "")
        to = r.scenario.split("switches to ")[1]
        short = lambda k: "even split" if k == "even" else (  # noqa: E731
            MODEL_LABEL[k].replace("Gemini ", "").replace("Flash-Lite", "Lite"))
        names.append(f"planned: {short(stock_for)}\nactual: {short(to)}")
        vals_match.append(base_cost[f"stock for {to}"])
        vals_switch.append(r.exp_cost_inr)
    x = np.arange(len(names))
    ax[1].bar(x - 0.2, vals_match, 0.38, color="#9db7d5", label="stock matched to demand")
    ax[1].bar(x + 0.2, vals_switch, 0.38, color="#c0392b", label="stock planned for other pattern")
    ax[1].set_xticks(x, names, fontsize=7.5)
    ax[1].set_ylabel("Expected daily cost of mismatch (₹, assumed costs)")
    ax[1].set_title("Cost when demand follows a different pattern", fontsize=11)
    ax[1].legend(frameon=False, fontsize=8.5)
    for a_ in ax:
        a_.spines[["top", "right"]].set_visible(False)
        a_.grid(axis="y", alpha=0.25)
    fig.suptitle(f"Experiment C (scenario): bread, {LAMBDA_TOTAL} loaves/day, Poisson demand, "
                 f"critical ratio {CR:.2f} — all costs ASSUMED; shares from Experiment B", fontsize=10)
    fig.tight_layout()
    fig.savefig(config.FIGURES / "C_newsvendor.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
