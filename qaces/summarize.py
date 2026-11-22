"""Quick summary of a results file (pilot check). Not the final analysis.

  .venv\\Scripts\\python -m qaces.summarize results/pilot_flash.jsonl [more files]
"""
import json
import sys

import pandas as pd


def load(path: str) -> pd.DataFrame:
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            rows.append({"file": path.split("/")[-1].split("\\")[-1], "trial_id": r["trial_id"],
                         "exp": r["experiment"], **r["conditions"], **r["outcome"],
                         "cost_inr": r["cost_inr"], "in_tok": r["in_tokens"],
                         "think_tok": r["thinking_tokens"], "out_tok": r["out_tokens"]})
    return pd.DataFrame(rows)


def main(paths):
    for p in paths:
        d = load(p)
        print(f"\n=================== {p}  ({len(d)} rows)")
        print(f"parse ok: {d.parse_ok.mean():.1%} | cost ₹{d.cost_inr.sum():.2f} "
              f"(₹{d.cost_inr.mean():.3f}/call) | mean thinking tokens by reasoning: "
              f"{d.groupby('reasoning').think_tok.mean().round(0).to_dict()}")
        a1 = d[d.exp == "A1"]
        if len(a1):
            print("\nA1 accuracy (share picking lowest unit price), mean % overpaid per unit:")
            print(a1.groupby(["complexity", "reasoning"]).agg(
                n=("correct", "size"), accuracy=("correct", "mean"),
                overpay=("regret_pct", "mean")).round(3).to_string())
        a2 = d[d.exp == "A2"]
        if len(a2):
            print("\nA2 by decoy display: accuracy, chose decoy, deal rating of decoy and best:")
            print(a2.groupby(["display", "reasoning"]).agg(
                n=("correct", "size"), accuracy=("correct", "mean"), chose_decoy=("chose_decoy", "mean"),
                rating_decoy=("rating_decoy", "mean"), rating_best=("rating_best", "mean"))
                .round(3).to_string())
        b = d[d.exp == "B"]
        if len(b):
            print("\nB by prompt: added any snack/treat, n add-ons, all staples, over budget, adherent:")
            print(b.groupby(["prompt", "reasoning"]).agg(
                n=("added_any", "size"), added_any=("added_any", "mean"), n_addons=("n_addons", "mean"),
                all_staples=("bought_all_staples", "mean"), over_budget=("over_budget", "mean"),
                adherent=("adherent", "mean"), spend=("total_inr", "mean")).round(3).to_string())


if __name__ == "__main__":
    main(sys.argv[1:])
