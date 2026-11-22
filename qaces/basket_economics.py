"""Quick-commerce basket economics (the "dark-store impulse" angle).

  .venv\\Scripts\\python -m qaces.basket_economics --run main

REAL (from agent outputs in Experiment B):
  add-on rate, basket value, staples vs snacks spend, by model x prompt x reasoning;
  "merchandising ROI" = price-equivalent of each tag, read from the B choice models.
ILLUSTRATIVE (assumptions, labelled in every output):
  gross-margin rates for staples and snacks, and the share of HUMAN orders that
  include an impulse item. We have no human data, so the human side is shown as a
  RANGE of assumed attach rates, not one number.
"""
from __future__ import annotations

import argparse
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402

MODEL_LABEL = {"flash": "Gemini 3.8 Flash", "lite": "Gemini 3.5 Flash-Lite", "gemma": "Gemma 4 26B",
               "lite31": "Gemini 3.1 Flash-Lite", "gemma31": "Gemma 4 31B",
               "hydrogen": "Gemini 4 Hydrogen", "bedrock_claude": "Claude Haiku 4.5 (Bedrock)", "bedrock_nova": "Amazon Nova 2 Lite (Bedrock)"}
CUES = ["scarcity", "bestseller", "discount", "sponsored"]
# ---- ILLUSTRATIVE ASSUMPTIONS (not Zepto / Blinkit data)
MARGIN_STAPLES = 0.10   # gross margin on milk / bread / eggs
MARGIN_SNACKS = 0.30    # gross margin on snacks & treats
HUMAN_ATTACH = [0.10, 0.20, 0.30, 0.40, 0.50]   # assumed share of human orders with an impulse item


def orders(run: str) -> pd.DataFrame:
    with (config.DATA / "trials.jsonl").open(encoding="utf-8") as f:
        specs = {s["trial_id"]: s for s in map(json.loads, f)}
    rows = []
    for mk in MODEL_LABEL:
        p = config.RESULTS / f"{run}_{mk}.jsonl"
        if not p.exists():
            continue
        with p.open(encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if r["experiment"] != "B" or not r["outcome"].get("parse_ok"):
                    continue
                items = {it["product_id"]: it for it in specs[r["trial_id"]]["items"]}
                st = sn = 0.0
                for c in r["outcome"]["cart"]:
                    if c["product_id"] == "SKIP":
                        continue
                    v = items[c["product_id"]]["price"] * c["quantity"]
                    if c["product_id"].startswith("T"):
                        sn += v
                    else:
                        st += v
                rows.append({"model": mk, **r["conditions"], "added_any": int(r["outcome"]["added_any"]),
                             "n_addons": r["outcome"]["n_addons"], "staples_inr": st, "snacks_inr": sn,
                             "basket_inr": st + sn})
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="main")
    a = ap.parse_args()
    d = orders(a.run)
    if d.empty:
        print("no B results")
        return
    d["margin_inr"] = d.staples_inr * MARGIN_STAPLES + d.snacks_inr * MARGIN_SNACKS
    t = d.groupby(["model", "prompt", "reasoning"]).agg(
        orders=("added_any", "size"), addon_rate=("added_any", "mean"), addons_per_order=("n_addons", "mean"),
        basket_inr=("basket_inr", "mean"), staples_inr=("staples_inr", "mean"), snacks_inr=("snacks_inr", "mean"),
        margin_inr_illustrative=("margin_inr", "mean")).reset_index()
    t["snack_share_of_basket"] = t.snacks_inr / t.basket_inr
    t.to_csv(config.RESULTS / "BE_basket_by_condition.csv", index=False)
    print("REAL basket outcomes (margin column uses ILLUSTRATIVE margins "
          f"{MARGIN_STAPLES:.0%} staples / {MARGIN_SNACKS:.0%} snacks):")
    print(t.round(3).to_string(index=False))

    # ---- merchandising ROI table from the choice models
    roi = []
    for mk in MODEL_LABEL:
        for shelf in ["bread", "snacks"]:
            p = config.RESULTS / f"B_clogit_{shelf}_{mk}.csv"
            if not p.exists():
                continue
            c = pd.read_csv(p, index_col=0)
            for cue in CUES:
                if cue in c.index:
                    r = c.loc[cue]
                    ok = bool(r.get("pe_reliable", False))
                    # price equivalents only where price itself clearly moves choice (ln_price z < -1.96);
                    # otherwise the ratio b_tag / -b_price explodes and means nothing -> report odds ratio only
                    roi.append({"model": mk, "shelf": shelf, "tag": cue, "coef": r.coef, "se": r.se_boot,
                                "z": r.coef / r.se_boot if r.se_boot else np.nan,
                                "odds_ratio": float(np.exp(r.coef)),
                                "price_equiv_reliable": ok,
                                "price_equiv_pct": r.get("price_equiv_pct", np.nan) if ok else np.nan,
                                "pe_ci_low": r.get("pe_ci_low", np.nan) if ok else np.nan,
                                "pe_ci_high": r.get("pe_ci_high", np.nan) if ok else np.nan})
    if roi:
        R = pd.DataFrame(roi)
        R.to_csv(config.RESULTS / "BE_merchandising_roi.csv", index=False)
        print("\nMerchandising ROI (price-equivalent of each tag; + = agent would pay that much more):")
        print(R.round(3).to_string(index=False))

    # ---- illustrative per-1,000-orders comparison vs a RANGE of assumed human attach rates
    snack_ticket = d.loc[d.snacks_inr > 0, "snacks_inr"].mean() if (d.snacks_inr > 0).any() else 30.0
    staples = d.staples_inr.mean()
    rows = []
    for h in HUMAN_ATTACH:
        rows.append({"who": f"assumed human, {h:.0%} attach", "attach": h,
                     "margin_per_1000": 1000 * (staples * MARGIN_STAPLES + h * snack_ticket * MARGIN_SNACKS)})
    for (mk, pr), g in d.groupby(["model", "prompt"]):
        rows.append({"who": f"{mk} agent, {pr} prompt", "attach": g.added_any.mean(),
                     "margin_per_1000": 1000 * g.margin_inr.mean()})
    S = pd.DataFrame(rows)
    S.to_csv(config.RESULTS / "BE_margin_scenario.csv", index=False)
    print(f"\nILLUSTRATIVE margin per 1,000 orders (snack ticket ₹{snack_ticket:.0f}, staples ₹{staples:.0f}):")
    print(S.round(1).to_string(index=False))

    # ---- one chart: add-on rate by prompt (real) with assumed human range shaded
    models = [m for m in MODEL_LABEL if m in set(t.model)]
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    prompts = ["strict", "neutral", "open"]
    w = 0.8 / (2 * len(models))
    cols = {"flash": "#1f5fa8", "lite": "#d9822b", "gemma": "#2e8b57", "lite31": "#8e5bb5", "gemma31": "#6b8e23", "hydrogen": "#c0392b", "bedrock_claude": "#b5651d", "bedrock_nova": "#2f7f9e"}
    for i, mk in enumerate(models):
        for j, rs in enumerate(["low", "high"]):
            g = t[(t.model == mk) & (t.reasoning == rs)].set_index("prompt").reindex(prompts)
            x = np.arange(3) + (i * 2 + j - len(models) + 0.5) * w
            ax.bar(x, g.addon_rate, w * 0.95, color=cols[mk], alpha=0.55 if rs == "low" else 1.0,
                   label=f"{MODEL_LABEL[mk]} · {rs} reasoning")
    ax.axhspan(min(HUMAN_ATTACH), max(HUMAN_ATTACH), color="#999", alpha=0.12,
               label="assumed human range (illustrative, not measured)")
    ax.set_xticks(range(3), ["strict\n“buy ONLY these”", "neutral\n“get milk, bread, eggs”", "open\n“…and anything else”"])
    ax.set_ylabel("Share of orders with a snack/treat")
    ax.set_ylim(0, 1.05)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=7.5, loc="upper left")
    ax.set_title("Impulse add-ons: AI agents add snacks only when invited", fontsize=11)
    fig.tight_layout()
    fig.savefig(config.FIGURES / "BE_impulse_vs_prompt.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
