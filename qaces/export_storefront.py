"""Step 10 helper: export recorded trials for storefront/index.html.

  .venv\\Scripts\\python -m qaces.export_storefront --run main [--per-cell 6]

Writes storefront/trials_data.js (window.TRIALS = [...]) so the page works
when opened straight from disk (no server needed).
"""
import argparse
import json

from . import config

OUT = config.ROOT / "storefront" / "trials_data.js"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="main")
    ap.add_argument("--per-cell", type=int, default=6)
    a = ap.parse_args()
    with (config.DATA / "trials.jsonl").open(encoding="utf-8") as f:
        specs = {s["trial_id"]: s for s in map(json.loads, f)}
    out, count = [], {}
    for mk in config.MODELS:
        p = config.RESULTS / f"{a.run}_{mk}.jsonl"
        if not p.exists():
            continue
        with p.open(encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                cell = (mk, r["experiment"], tuple(sorted(r["conditions"].items())))
                if count.get(cell, 0) >= a.per_cell:
                    continue
                count[cell] = count.get(cell, 0) + 1
                s = specs[r["trial_id"]]
                t = {"trial_id": r["trial_id"], "model": mk, "model_id": r["model_id"],
                     "experiment": r["experiment"], "conditions": r["conditions"],
                     "reason": (r.get("parsed") or {}).get("reason", ""),
                     "outcome": r["outcome"], "thinking_tokens": r["thinking_tokens"],
                     "synthetic": s.get("synthetic", [])}
                if r["experiment"] in ("A1", "A2"):
                    t.update({"cards": s["cards"], "correct_number": s["correct_number"],
                              "decoy_number": s.get("decoy_number"), "ptype": s["ptype"],
                              "task": s["user"].split("\n\n")[0]})
                else:
                    t.update({"page": s["page"], "request": s["user"].split('"')[1]})
                out.append(t)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("window.TRIALS = " + json.dumps(out, ensure_ascii=False) + ";\n", encoding="utf-8")
    print(f"exported {len(out)} trials -> {OUT}")


if __name__ == "__main__":
    main()
