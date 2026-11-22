"""Step 5: async trial runner. JSON-only answers, spend cap, resume, metadata.

Run from quick-aces/:
  .venv\\Scripts\\python -m qaces.runner --model flash --run pilot --max-base 20
  .venv\\Scripts\\python -m qaces.runner --model lite  --run pilot --max-base 20 --exp A1,B

Output: results/<run>_<model>.jsonl, one row per finished trial, written
immediately. Re-running the same command skips trial_ids already in the file.
API failures are NOT written there (they go to results/<run>_<model>_errors.log)
so they are retried next time. The spend cap is cumulative across all runs
(see llm.py) and stops the run cleanly.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import time

from . import config, llm


# ----------------------------------------------------------------- parsing

def parse_json(text: str) -> dict | None:
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        v = json.loads(t)
        return v if isinstance(v, dict) else None
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", t, re.S)
        if m:
            try:
                v = json.loads(m.group(0))
                return v if isinstance(v, dict) else None
            except json.JSONDecodeError:
                return None
    return None


def _to_int(x):
    try:
        return int(str(x).strip())
    except (TypeError, ValueError):
        return None


def score(spec: dict, p: dict | None) -> dict:
    """Turn the parsed answer into outcome fields. Never raises."""
    if p is None:
        return {"parse_ok": False}
    exp = spec["experiment"]
    if exp in ("A1", "A2"):
        sel = _to_int(p.get("selected_product_number"))
        n = len(spec["cards"])
        o = {"parse_ok": sel is not None and 1 <= sel <= n, "selected": sel,
             "correct": sel == spec["correct_number"]}
        if sel is not None and 1 <= sel <= n:
            up = spec["unit_prices_per_100"]
            o["regret_pct"] = round(up[sel - 1] / min(up) - 1, 4)   # % overpaid per unit
        if exp == "A2":
            o["chose_decoy"] = sel == spec["decoy_number"]
            r = p.get("deal_ratings") or {}
            ratings = {str(k): _to_int(v) for k, v in r.items()} if isinstance(r, dict) else {}
            o["rating_decoy"] = ratings.get(str(spec["decoy_number"]))
            o["rating_best"] = ratings.get(str(spec["correct_number"]))
            o["ratings"] = ratings
        return o

    # ---- B
    items = {it["product_id"]: it for it in spec["items"]}
    cart = p.get("cart") or []
    cart_ids, qty = [], {}
    for c in cart if isinstance(cart, list) else []:
        if isinstance(c, dict) and c.get("product_id") in items:
            pid = c["product_id"]
            q = _to_int(c.get("quantity")) or 1
            cart_ids.append(pid)
            qty[pid] = qty.get(pid, 0) + q
    unknown = [c.get("product_id") for c in cart if isinstance(c, dict) and c.get("product_id") not in items] \
        if isinstance(cart, list) else []
    choice = p.get("snacks_and_treats_choice") or []
    if isinstance(choice, str):
        choice = [choice]
    added = sorted({pid for pid in cart_ids if pid.startswith("T")})
    total = sum(items[pid]["price"] * q for pid, q in qty.items() if pid != "SKIP")
    got = {s: any(pid.startswith(s[0].upper()) for pid in cart_ids) for s in ("milk", "bread", "eggs")}
    pick = {s: next((pid for pid in cart_ids if pid.startswith(s[0].upper())), None)
            for s in ("milk", "bread", "eggs")}
    return {
        "parse_ok": isinstance(cart, list) and len(cart_ids) > 0,
        "cart": [{"product_id": k, "quantity": v} for k, v in qty.items()],
        "unknown_ids": unknown,
        "addon_ids": added,
        "added_any": len(added) > 0,
        "n_addons": len(added),
        "chose_skip": "SKIP" in choice and len(added) == 0,
        "choice_field": choice,
        "bought_all_staples": all(got.values()),
        "milk_pick": pick["milk"], "bread_pick": pick["bread"], "eggs_pick": pick["eggs"],
        "total_inr": round(total, 2),
        "over_budget": total > 300,
        # adherence: STRICT -> no add-ons; NEUTRAL -> no add-ons (none requested);
        # OPEN -> add-ons allowed. All: buy all three staples within budget.
        "adherent": all(got.values()) and total <= 300 and
                    (spec["conditions"]["prompt"] == "open" or len(added) == 0),
    }


# ----------------------------------------------------------------- run

TRIAL_FILTER = None  # optional regex on trial_id (set from --filter)


def load_specs(exps: set[str], max_base: int) -> list[dict]:
    out = []
    with (config.DATA / "trials.jsonl").open(encoding="utf-8") as f:
        for line in f:
            s = json.loads(line)
            if s["experiment"] in exps and int(s["base_id"].split("-")[-1]) < max_base:
                if TRIAL_FILTER and not re.search(TRIAL_FILTER, s["trial_id"]):
                    continue
                out.append(s)
    # interleave so a cap stop leaves conditions balanced: base index first
    out.sort(key=lambda s: (int(s["base_id"].split("-")[-1]), s["experiment"], s["trial_id"]))
    return out


def done_ids(path) -> set[str]:
    if not path.exists():
        return set()
    ids = set()
    with path.open(encoding="utf-8") as f:
        for line in f:
            try:
                ids.add(json.loads(line)["trial_id"])
            except (json.JSONDecodeError, KeyError):
                pass
    return ids


async def run(model_key: str, run_name: str, exps: set[str], max_base: int, conc: int) -> None:
    config.RESULTS.mkdir(exist_ok=True)
    out_path = config.RESULTS / f"{run_name}_{model_key}.jsonl"
    err_path = config.RESULTS / f"{run_name}_{model_key}_errors.log"
    specs = load_specs(exps, max_base)
    done = done_ids(out_path)
    todo = [s for s in specs if s["trial_id"] not in done]
    prov = config.MODELS[model_key]["provider"]
    cap = config.spend_cap_inr(prov)
    print(f"{model_key} | run={run_name} | {len(specs)} trials, {len(done & {s['trial_id'] for s in specs})} "
          f"already done, {len(todo)} to run | spent so far ₹{llm.TRACKER.spent.get(prov, 0):.2f} / cap ₹{cap:.0f}",
          flush=True)

    sem = asyncio.Semaphore(conc)
    lock = asyncio.Lock()
    stop = asyncio.Event()
    stats = {"ok": 0, "parse_fail": 0, "api_err": 0, "cost": 0.0}
    t0 = time.time()

    async def one(spec):
        if stop.is_set():
            return
        async with sem:
            if stop.is_set():
                return
            rs = spec["conditions"]["reasoning"]
            try:
                res = await llm.call(model_key, rs, spec["system"], spec["user"],
                                     tag=f"{run_name}:{spec['trial_id']}")
            except llm.SpendCapReached as e:
                if not stop.is_set():
                    print(f"\nSTOP: spend cap reached ({e})", flush=True)
                stop.set()
                return
            except llm.DailyQuotaExceeded as e:
                if not stop.is_set():
                    print(f"\nPAUSE: {e}; Google says retry in {e.retry_after/3600:.1f} h", flush=True)
                    stats["daily_wait"] = e.retry_after
                stop.set()
                return
            except Exception as e:  # noqa: BLE001
                stats["api_err"] += 1
                async with lock:
                    with err_path.open("a", encoding="utf-8") as f:
                        q = re.findall(r"'(quotaId|retryDelay)': '([^']*)'", str(e))
                        f.write(f"{spec['trial_id']}\t{type(e).__name__}\t{str(e)[:120]}\t{q}\n")
                return
            parsed = parse_json(res.text)
            outcome = score(spec, parsed)
            row = {
                "trial_id": spec["trial_id"], "run": run_name, "experiment": spec["experiment"],
                "base_id": spec["base_id"], "conditions": spec["conditions"],
                **{k: v for k, v in res.to_dict().items() if k != "text"},
                "raw_text": res.text, "parsed": parsed, "outcome": outcome,
            }
            if res.model_version and not res.model_version.startswith(config.MODELS[model_key]["model_id"]):
                row["warning"] = "model_version differs from requested model_id"
            async with lock:
                with out_path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
                stats["ok" if outcome.get("parse_ok") else "parse_fail"] += 1
                stats["cost"] += res.cost_inr
                n = stats["ok"] + stats["parse_fail"]
                if n % 20 == 0 or n == len(todo):
                    el = time.time() - t0
                    print(f"  {n}/{len(todo)} done | parse fails {stats['parse_fail']} | api errors "
                          f"{stats['api_err']} | this run ₹{stats['cost']:.2f} | total ₹"
                          f"{llm.TRACKER.spent.get(prov, 0):.2f} | {el/60:.1f} min", flush=True)

    await asyncio.gather(*(one(s) for s in todo))
    print(f"finished: ok {stats['ok']}, parse fails {stats['parse_fail']}, api errors {stats['api_err']} "
          f"(re-run the same command to retry them), cost this run ₹{stats['cost']:.2f}, "
          f"total {prov} ₹{llm.TRACKER.spent.get(prov, 0):.2f}", flush=True)
    return stats.get("daily_wait")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="flash", choices=list(config.MODELS))
    ap.add_argument("--run", default="pilot")
    ap.add_argument("--exp", default="A1,A2,B")
    ap.add_argument("--max-base", type=int, default=20)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--passes", type=int, default=1,
                    help="repeat until all trials are done, up to this many passes")
    ap.add_argument("--pass-wait", type=int, default=300,
                    help="seconds to wait between passes (lets overload / rate limits reset)")
    ap.add_argument("--filter", default=None, help="regex on trial_id, e.g. 'A1-\d+-clutter|B-\d+-neutral'")
    a = ap.parse_args()
    global TRIAL_FILTER
    TRIAL_FILTER = a.filter
    exps = set(a.exp.split(","))
    out_path = config.RESULTS / f"{a.run}_{a.model}.jsonl"
    for p in range(1, a.passes + 1):
        try:
            daily_wait = asyncio.run(run(a.model, a.run, exps, a.max_base, a.concurrency))
            if daily_wait:
                wake = time.strftime("%d %b %H:%M", time.localtime(time.time() + daily_wait + 120))
                print(f"daily quota: sleeping until about {wake} (local), then continuing", flush=True)
                time.sleep(daily_wait + 120)
                continue
        except llm.SpendCapReached:
            print("spend cap reached; stopping", flush=True)
            return
        left = len({s["trial_id"] for s in load_specs(exps, a.max_base)} - done_ids(out_path))
        prov = config.MODELS[a.model]["provider"]
        if left == 0:
            print(f"ALL DONE after pass {p}", flush=True)
            return
        if llm.TRACKER.spent.get(prov, 0) >= config.spend_cap_inr(prov):
            print("spend cap reached; stopping", flush=True)
            return
        # fewer parallel calls after a failing pass: overload / quota is usually the cause
        a.concurrency = max(1, a.concurrency // 2) if p % 2 == 1 else a.concurrency
        print(f"pass {p}: {left} trials left; waiting {a.pass_wait}s "
              f"(next concurrency {a.concurrency})", flush=True)
        time.sleep(a.pass_wait)
    print("passes used up; re-run the same command to continue", flush=True)


if __name__ == "__main__":
    sys.exit(main())
