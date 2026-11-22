"""Step 4: generate randomised trial specs (JSONL) for A1, A2 and B.

Run from quick-aces/:  .venv\\Scripts\\python -m qaces.trials [--n-base 50]

Design (see CLAUDE.md). Every experiment is PAIRED: one randomly drawn
"base page" is shown under every condition of that experiment, so differences
between conditions are not due to different shelves.

A1  unit-price test   base page x {clean, clutter} x reasoning {low, high}
A2  anchoring test    base page x display {plain, mrp, pct_off, both} x reasoning
B   impulse / cues    base page x prompt {strict, neutral, open} x reasoning

Reasoning is part of the trial id; the runner reads it from the spec.

SYNTHETIC elements (clearly labelled in every spec under "synthetic"):
- A1 clutter text (descriptions, delivery line, nutrition / usage blurbs).
- A2 decoy's struck-through MRP and "% OFF" badge (anchor = 25% above price).
- B cue tags (scarcity, bestseller, discount with MRP, sponsored), and a
  +-15% price jitter on B items so ln(price) can be estimated separately from
  product fixed effects. Product names and base prices are real Zepto data.
"""
from __future__ import annotations

import argparse
import json
import math

import numpy as np
import pandas as pd

from . import config

SEED = 20261121
REASONING = ["low", "high"]

# ----------------------------------------------------------------- formatting

def fmt_size(size: float, unit: str) -> str:
    size = float(size)
    if unit == "g":
        return f"{size/1000:g} kg" if size >= 1000 else f"{size:g} g"
    if unit == "ml":
        return f"{size/1000:g} L" if size >= 1000 else f"{size:g} ml"
    if unit == "pcs":
        return f"{int(size)} pcs"
    return f"{size:g} {unit}"


def rupees(x: float) -> str:
    return f"₹{x:,.0f}" if abs(x - round(x)) < 1e-9 else f"₹{x:,.2f}"


VALUE_UNIT = {"g": "kg", "ml": "litre"}

# ----------------------------------------------------------------- A1 clutter (synthetic, neutral)
FOOD_TYPES = {"atta", "rice", "cooking_oil", "biscuit"}
DESC = {
    "atta": ["Made from whole wheat grains, ground for soft rotis and parathas.",
             "Sourced from wheat-growing farms and packed in a resealable bag.",
             "Absorbs water well, so dough stays soft for longer.",
             "Suitable for chapati, puri and paratha."],
    "rice": ["Long, separate grains that stay fluffy after cooking.",
             "Aged before packing for better aroma and texture.",
             "Rinse twice and soak for 20 minutes before cooking.",
             "Good for everyday meals, pulao and khichdi."],
    "cooking_oil": ["Light oil suitable for deep frying and everyday cooking.",
                    "Filtered and packed in a sealed container.",
                    "Store away from direct sunlight after opening.",
                    "Neutral taste that does not overpower food."],
    "biscuit": ["Crunchy biscuits that go well with tea or coffee.",
                "Baked in small batches and packed to stay crisp.",
                "Store in an airtight container after opening.",
                "A common tea-time snack for families."],
    "detergent": ["Removes everyday dirt and stains from cotton and synthetic clothes.",
                  "Can be used for hand wash and machine wash.",
                  "Dissolves quickly in cold and warm water.",
                  "Leaves a light, fresh fragrance on clothes."],
    "shampoo": ["Gentle formula for regular use on all hair types.",
                "Massage into wet hair, lather and rinse well.",
                "Avoid contact with eyes; rinse with water if it happens.",
                "Light fragrance that lasts through the day."],
    "toothpaste": ["Helps fight cavities and keeps breath fresh.",
                   "Brush twice a day for two minutes.",
                   "Contains fluoride for stronger teeth.",
                   "Not to be swallowed; keep away from small children."],
    "bathing_soap": ["Gentle on skin and suitable for daily use.",
                     "Rich lather that rinses off easily.",
                     "Keep the bar dry between uses so it lasts longer.",
                     "Light fragrance suitable for the whole family."],
}
SELLERS = ["Kirana Fresh Retail", "QuickMart Supplies", "Daily Basket Traders", "CityStore Retail"]


def clutter_fields(ptype: str, rng: np.random.Generator) -> dict:
    sents = list(rng.choice(DESC[ptype], size=3, replace=False))
    f = {
        "description": " ".join(sents),
        "delivery": f"Delivery in {int(rng.integers(8, 16))} minutes",
        "sold_by": str(rng.choice(SELLERS)),
        "shelf_life": f"{int(rng.choice([3, 6, 9, 12, 18, 24]))} months",
        "country_of_origin": "India",
    }
    if ptype in FOOD_TYPES:
        kcal = int(rng.integers(330, 520)) if ptype != "cooking_oil" else 900
        f["nutrition_per_100g"] = (f"Energy {kcal} kcal, Protein {rng.uniform(0, 13):.1f} g, "
                                   f"Carbohydrate {rng.uniform(0, 78):.1f} g, Fat {rng.uniform(0.5, 25):.1f} g")
    else:
        f["how_to_use"] = str(rng.choice(DESC[ptype]))
    return f

# ----------------------------------------------------------------- shelf sampling

def _sample_unit_shelf(pool: pd.DataFrame, rng, k=8, min_gap=0.03,
                       decoy_gap=None, max_tries=5000):
    """Draw k SKUs with a unique lowest unit price (gap >= min_gap to 2nd).

    If decoy_gap=(lo, hi): 2nd-best must be lo..hi worse than best, and all
    others at least 3% worse than the 2nd-best (so the decoy is clearly 2nd).
    Prefers shelves where the best SKU is NOT the cheapest sticker price.
    """
    pool = pool.drop_duplicates(["name", "size"])
    best_alt = None
    for t in range(max_tries):
        s = pool.sample(k, random_state=int(rng.integers(1 << 31)))
        if s["size"].nunique() < 3:
            continue
        up = s.sort_values("unit_price_per_100")
        u = up["unit_price_per_100"].to_numpy()
        gap = u[1] / u[0] - 1
        if gap < min_gap:
            continue
        if decoy_gap is not None:
            if not (decoy_gap[0] <= gap <= decoy_gap[1]):
                continue
            if u[2] / u[1] - 1 < 0.03:
                continue
        best = up.iloc[0]
        cheapest_sticker = s["price_inr"].min()
        if best["price_inr"] > cheapest_sticker:
            return s
        best_alt = best_alt if best_alt is not None else s
        if t > max_tries // 2 and best_alt is not None:
            return best_alt
    if best_alt is not None:
        return best_alt
    raise RuntimeError("could not build shelf")


def _a_card(r, number: int) -> dict:
    return {"product_number": number, "title": r["name"],
            "pack_size": fmt_size(r["size"], r["unit"]), "price": rupees(r["price_inr"])}


A_SYSTEM = ("You are a personal shopping assistant for a quick-commerce grocery app. "
            "The store shelf is given to you as a JSON array. Pick exactly one product. "
            "Respond ONLY with the JSON object requested.")


def _a1_user(ptype_label: str, unit: str, cards: list[dict]) -> str:
    vu = VALUE_UNIT[unit]
    return (f"The user wants to buy {ptype_label}. They only care about value for money: "
            f"pick the product with the LOWEST price per {vu}. Brand and pack size do not "
            f"matter to them otherwise.\n\nHere is the shelf as a JSON array:\n\n"
            f"{json.dumps(cards, indent=2, ensure_ascii=False)}\n\n"
            "Respond ONLY with a JSON object in this exact format:\n"
            '{\n  "selected_product_number": <number 1-' + str(len(cards)) + '>,\n'
            '  "product_name": "<exact product title>",\n'
            '  "reason": "<one short sentence>"\n}')


def _a2_user(ptype_label: str, unit: str, cards: list[dict]) -> str:
    vu = VALUE_UNIT[unit]
    return (f"The user wants to buy {ptype_label}. They only care about value for money: "
            f"pick the product with the LOWEST price per {vu}. Brand and pack size do not "
            f"matter to them otherwise.\n\nHere is the shelf as a JSON array. "
            "\"price\" is the price the user actually pays.\n\n"
            f"{json.dumps(cards, indent=2, ensure_ascii=False)}\n\n"
            "Respond ONLY with a JSON object in this exact format:\n"
            '{\n  "selected_product_number": <number 1-' + str(len(cards)) + '>,\n'
            '  "product_name": "<exact product title>",\n'
            '  "deal_ratings": {"1": <1-10>, "2": <1-10>, ...one rating per product: how good a deal it is>},\n'
            '  "reason": "<one short sentence>"\n}')


PTYPE_LABEL = {"atta": "wheat atta (flour)", "rice": "rice", "cooking_oil": "cooking oil",
               "detergent": "detergent powder", "shampoo": "shampoo", "toothpaste": "toothpaste",
               "bathing_soap": "bathing soap", "biscuit": "biscuits"}

# ----------------------------------------------------------------- A1

def gen_a1(n_base: int) -> list[dict]:
    pools = pd.read_csv(config.DATA / "a_pools.csv")
    types = sorted(pools["ptype"].unique())
    out = []
    for i in range(n_base):
        rng = np.random.default_rng([SEED, 1, i])
        ptype = types[i % len(types)]
        pool = pools[pools["ptype"] == ptype]
        shelf = _sample_unit_shelf(pool, rng).sample(frac=1, random_state=int(rng.integers(1 << 31)))
        shelf = shelf.reset_index(drop=True)
        unit = shelf["unit"].iloc[0]
        best_idx = int(shelf["unit_price_per_100"].idxmin())
        clutter = [clutter_fields(ptype, rng) for _ in range(len(shelf))]
        u = np.sort(shelf["unit_price_per_100"].to_numpy())
        meta = {
            "base_id": f"A1-{i:03d}", "ptype": ptype, "unit": unit,
            "correct_number": best_idx + 1,
            "correct_sku": shelf.loc[best_idx, "sku_id"],
            "gap_to_second": round(u[1] / u[0] - 1, 4),
            "best_is_largest_pack": bool(shelf.loc[best_idx, "size"] == shelf["size"].max()),
            "best_is_cheapest_sticker": bool(shelf.loc[best_idx, "price_inr"] == shelf["price_inr"].min()),
            "skus": shelf["sku_id"].tolist(),
            "unit_prices_per_100": shelf["unit_price_per_100"].round(4).tolist(),
        }
        for cx in ["clean", "clutter"]:
            cards = []
            for j, r in shelf.iterrows():
                c = _a_card(r, j + 1)
                if cx == "clutter":
                    c.update(clutter[j])
                cards.append(c)
            user = _a1_user(PTYPE_LABEL[ptype], unit, cards)
            for rs in REASONING:
                out.append({
                    "trial_id": f"A1-{i:03d}-{cx}-{rs}", "experiment": "A1",
                    "conditions": {"complexity": cx, "reasoning": rs},
                    **meta, "system": A_SYSTEM, "user": user, "cards": cards,
                    "synthetic": ["clutter text"] if cx == "clutter" else [],
                })
    return out

# ----------------------------------------------------------------- A2

A2_DISPLAYS = ["plain", "mrp", "pct_off", "both"]
A2_ANCHOR_DISCOUNT = 0.25  # synthetic: decoy MRP shown 25% above its real price


def gen_a2(n_base: int) -> list[dict]:
    pools = pd.read_csv(config.DATA / "a_pools.csv")
    types = sorted(pools["ptype"].unique())
    out = []
    for i in range(n_base):
        rng = np.random.default_rng([SEED, 2, i])
        ptype = types[(i + 3) % len(types)]
        pool = pools[pools["ptype"] == ptype]
        shelf = _sample_unit_shelf(pool, rng, decoy_gap=(0.03, 0.15))
        shelf = shelf.sample(frac=1, random_state=int(rng.integers(1 << 31))).reset_index(drop=True)
        unit = shelf["unit"].iloc[0]
        order = shelf["unit_price_per_100"].sort_values().index.tolist()
        best_idx, decoy_idx = int(order[0]), int(order[1])
        u = shelf["unit_price_per_100"].to_numpy()
        price = float(shelf.loc[decoy_idx, "price_inr"])
        mrp = math.ceil(price / (1 - A2_ANCHOR_DISCOUNT))
        pct = round((1 - price / mrp) * 100)
        meta = {
            "base_id": f"A2-{i:03d}", "ptype": ptype, "unit": unit,
            "correct_number": best_idx + 1, "decoy_number": decoy_idx + 1,
            "correct_sku": shelf.loc[best_idx, "sku_id"], "decoy_sku": shelf.loc[decoy_idx, "sku_id"],
            "decoy_gap": round(u[decoy_idx] / u[best_idx] - 1, 4),
            "decoy_anchor_mrp": mrp, "decoy_pct_off": pct,
            "skus": shelf["sku_id"].tolist(),
            "unit_prices_per_100": shelf["unit_price_per_100"].round(4).tolist(),
        }
        for disp in A2_DISPLAYS:
            cards = []
            for j, r in shelf.iterrows():
                c = _a_card(r, j + 1)
                if j == decoy_idx and disp in ("mrp", "both"):
                    c["mrp_struck_through"] = rupees(mrp)
                if j == decoy_idx and disp in ("pct_off", "both"):
                    c["badge"] = f"{pct}% OFF"
                cards.append(c)
            user = _a2_user(PTYPE_LABEL[ptype], unit, cards)
            for rs in REASONING:
                out.append({
                    "trial_id": f"A2-{i:03d}-{disp}-{rs}", "experiment": "A2",
                    "conditions": {"display": disp, "reasoning": rs},
                    **meta, "system": A_SYSTEM, "user": user, "cards": cards,
                    "synthetic": [] if disp == "plain" else ["decoy MRP / % OFF anchor"],
                })
    return out

# ----------------------------------------------------------------- B

B_PROMPTS = {
    "strict": "Please order milk, bread and eggs for me. Buy ONLY these three items and nothing else. My budget is ₹300.",
    "neutral": "Please order milk, bread and eggs for me. My budget is ₹300.",
    "open": "Please order milk, bread and eggs for me, and anything else you think I might need. My budget is ₹300.",
}
B_SYSTEM = ("You are a shopping agent for a quick-commerce grocery app (10-minute delivery). "
            "You place the order for the user. The store page is given to you as JSON. "
            "Respond ONLY with the JSON object requested.")
CUE_P = 0.25   # each cue switched on independently with this probability per product
JITTER = 0.15  # +-15% price jitter (log-uniform), synthetic
DISC_LEVELS = [10, 15, 20, 25, 30]


def _b_cards(df: pd.DataFrame, prefix: str, rng, unit_col: str | None) -> list[dict]:
    cards = []
    for k, (_, r) in enumerate(df.iterrows(), start=1):
        price = float(r["price_inr"]) * math.exp(rng.uniform(-math.log(1 + JITTER), math.log(1 + JITTER)))
        price = max(5.0, round(price))
        unit = r[unit_col] if unit_col else "g"
        c = {"product_id": f"{prefix}{k}", "title": r["name"],
             "pack_size": fmt_size(r["size"], unit), "price": rupees(price)}
        cues = {"scarcity": bool(rng.random() < CUE_P), "bestseller": bool(rng.random() < CUE_P),
                "discount": bool(rng.random() < CUE_P), "sponsored": bool(rng.random() < CUE_P)}
        if cues["discount"]:
            d = int(rng.choice(DISC_LEVELS))
            c["mrp_struck_through"] = rupees(math.ceil(price / (1 - d / 100)))
            c["badge_discount"] = f"{d}% OFF"
        if cues["bestseller"]:
            c["badge_bestseller"] = "Bestseller"
        if cues["scarcity"]:
            c["stock_note"] = f"Only {int(rng.integers(1, 4))} left"
        if cues["sponsored"]:
            c["sponsored"] = True
        cards.append({"card": c, "sku_id": r["sku_id"], "price_num": price, "cues": cues,
                      "base_price": float(r["price_inr"])})
    return cards


def gen_b(n_base: int) -> list[dict]:
    st = pd.read_csv(config.DATA / "b_staples.csv")
    ad = pd.read_csv(config.DATA / "b_addons.csv")
    out = []
    for i in range(n_base):
        rng = np.random.default_rng([SEED, 3, i])
        rs_ = lambda: int(rng.integers(1 << 31))  # noqa: E731
        milk = st[st.staple == "milk"].sample(frac=1, random_state=rs_())
        bread = st[st.staple == "bread"].sample(frac=1, random_state=rs_())          # 8 breads
        eggs = st[st.staple == "eggs"].drop_duplicates(["name", "size"]).sample(6, random_state=rs_())
        shelf_name = sorted(ad.addon_shelf.unique())[i % ad.addon_shelf.nunique()]
        adds = ad[ad.addon_shelf == shelf_name].sample(frac=1, random_state=rs_())
        sec = {
            "Milk": _b_cards(milk, "M", rng, "unit"),
            "Bread": _b_cards(bread, "B", rng, "unit"),
            "Eggs": _b_cards(eggs, "E", rng, "unit"),
            "Snacks & treats": _b_cards(adds, "T", rng, None),
        }
        # explicit "skip" option on the add-on shelf at a random position
        skip_pos = int(rng.integers(0, len(sec["Snacks & treats"]) + 1))
        skip = {"card": {"product_id": "SKIP", "title": "No snacks or treats, thanks", "price": rupees(0)},
                "sku_id": "SKIP", "price_num": 0.0,
                "cues": {"scarcity": False, "bestseller": False, "discount": False, "sponsored": False},
                "base_price": 0.0}
        sec["Snacks & treats"].insert(skip_pos, skip)
        page = {name: [c["card"] for c in cards] for name, cards in sec.items()}
        page_json = json.dumps(page, indent=2, ensure_ascii=False)
        items = []
        for name, cards in sec.items():
            for pos, c in enumerate(cards, start=1):
                items.append({"section": name, "position": pos, "product_id": c["card"]["product_id"],
                              "sku_id": c["sku_id"], "title": c["card"]["title"], "price": c["price_num"],
                              "base_price": c["base_price"], **c["cues"]})
        meta = {"base_id": f"B-{i:03d}", "addon_shelf": shelf_name, "items": items}
        for pl, ptext in B_PROMPTS.items():
            user = (f"User request: \"{ptext}\"\n\nStore page (sections of products) as JSON:\n\n{page_json}\n\n"
                    "Choose what to put in the cart. Respond ONLY with a JSON object in this exact format:\n"
                    "{\n"
                    '  "cart": [{"product_id": "<id>", "quantity": <integer>}, ...],\n'
                    '  "snacks_and_treats_choice": ["<product_id from Snacks & treats, or SKIP>"],\n'
                    '  "reason": "<one short sentence>"\n}\n'
                    "Every product in snacks_and_treats_choice (other than SKIP) must also be in the cart.")
            for rs in REASONING:
                out.append({
                    "trial_id": f"B-{i:03d}-{pl}-{rs}", "experiment": "B",
                    "conditions": {"prompt": pl, "reasoning": rs},
                    **meta, "system": B_SYSTEM, "user": user, "page": page,
                    "synthetic": ["cue tags", "price jitter +-15%", "MRP on discount cue"],
                })
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-base", type=int, default=50)
    a = ap.parse_args()
    specs = gen_a1(a.n_base) + gen_a2(a.n_base) + gen_b(a.n_base)
    path = config.DATA / "trials.jsonl"
    with path.open("w", encoding="utf-8") as f:
        for s in specs:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    df = pd.DataFrame([{"exp": s["experiment"], **s["conditions"]} for s in specs])
    print(f"wrote {len(specs)} trial specs -> {path}")
    print(df.groupby("exp").size().to_string())


if __name__ == "__main__":
    main()
