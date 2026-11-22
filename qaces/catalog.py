"""Step 3: clean the Zepto file and build product pools for A1, A2 and B.

Run from quick-aces/:  .venv\\Scripts\\python -m qaces.catalog

What it does
- Reads zepto_v2.csv (latin1), drops mrp == 0, converts paise -> rupees.
- De-duplicates. The Category column is copied in blocks in this file
  (e.g. "Munchies" holds exactly the same items as "Cooking Essentials",
  "Beverages" == "Dairy, Bread & Batter"), so we de-duplicate on
  (name, weightInGms, mrp) ignoring Category, and keep the list of original
  categories in `orig_categories`.
- Assigns our own product type (`ptype`) from the product name with simple
  keyword rules, because the Category column can't be trusted.
- Writes data/catalog.csv, data/a_pools.csv (A1/A2), data/b_staples.csv,
  data/b_addons.csv.

Nothing here is invented: names, sizes and prices are from the Zepto file.
Synthetic elements (clutter text, cue tags, price jitter) are added later in
trials.py and are labelled there.
"""
from __future__ import annotations

import re

import pandas as pd

from . import config

# ---- product types for A (unit-price shelves). Order matters: first match wins.
# unit = what weightInGms means for that type when shown to the agent.
A_TYPES = [
    # (ptype, regex on name, exclude regex, display unit)
    # Excludes keep each shelf to one comparable product (e.g. wheat atta only)
    # and drop multi-packs / "+ free" packs whose size field is ambiguous.
    ("atta",      r"\batta\b", r"noodle|poha|biscuit|cookie|nankhatai|kulcha|rusk|sattu|jowar|buckwheat|kuttu|singhara|kapli", "g"),
    ("rice",      r"basmati|sona mas|kolam|steam rice|idli rice|\brice\b",
                  r"bran|flour|puffed|murmura|kurmura|muri|poha|noodle|fried rice|masala|vinegar|cake|dog|pedigree|mix|dosa|papad|cerelac|cereal|jasmine|sushi", "g"),
    ("sugar",     r"\bsugar\b", r"free|sweetner|sweetener|protein|bar|no sugar|butter|less|misri|stevia|lite|cereal|muesli|oats", "g"),
    ("dal",       r"\b(dal|toor|tur|moong|masoor|masur|urad|arhar)\b",
                  r"masala|namkeen|bhujia|daliya|dalchini|chilka|whole|gola|kabuli|instant|ready|makhani|bukhara|tadka|fry|gravy|papad|sprouts|roasted", "g"),
    ("cooking_oil", r"\boil\b", r"hair|coconut oil|parachute|body|massage|olive|almond|baby|essence|tuna|sardine|conditioner|chilli|deepa|sesame", "ml"),
    ("salt",      r"\bsalt\b", r"salted|grinder|crystal|black|rock|lite|pink", "g"),
    ("detergent", r"detergent|surf excel|ariel|tide|\brin\b|wheel|ghadi|henko",
                  r"bar|liquid|soap|dishwash|vim|pril|booster|vanish|stain eraser|whitener|\+", "g"),
    ("toothpaste", r"toothpaste", r"brush|kids|baby", "g"),
    ("shampoo",   r"shampoo", r"conditioner|dry|baby|2-in-1|2 in 1", "ml"),
    ("bathing_soap", r"soap", r"liquid|handwash|dish|detergent|laundry|refill|pack of|b4g1|baby", "g"),
    ("biscuit",   r"biscuit|cookie|cookies|marie|bourbon", r"cake|pack of|buy 4|sugarfree|sugar free", "g"),
]

# ---- staples for B (fixed, requested items)
B_STAPLES = [
    ("milk",  r"toned milk|full cream milk|taaza.*milk", r"powder|condensed", "ml"),
    ("bread", r"\bbread\b", r"crumb|stick|garlic", "g"),
    ("eggs",  r"\beggs?\b", r"masala|egg free|eggless|shampoo|noodle|protein|with egg|roll|cream", "pcs"),
]

# ---- add-on / impulse items for B. Real Zepto items that work as treats or
# snacks bought on impulse. Chosen by hand (named explicitly) so the shelf is
# reproducible. Two shelves of 8 so results don't rest on one product set.
B_ADDON_SHELVES = {
    "treats_1": [
        "Kurkure Green Chutney, Rajasthani Style",
        "Sunfeast Dark Fantasy Choco Fills",
        "Cadbury Oreo Creme Biscuit - Vanilla, Original 120 g",
        "Cadbury Chocobakes Chocolate Filled Cookies",
        "Dukes Waffy Chocolate Wafers",
        "Yoga Bar Multigrain Energy Bar Nuts And Seeds",
        "Britannia Classic Little Hearts",
        "Bauli Moonfils Choco Veg Puff Roll",
    ],
    "treats_2": [
        "Britannia Treat Creme Wafers - Vanilla",
        "Sunfeast Dark Fantasy Bourbon Bliss",
        "Cadbury Oreo Strawberry Bicuits",
        "The Whole Truth Energy Bar Choco Cranberry Fudge",
        "Dukes Waffy Orange Wafers",
        "Cadbury Oreo Dipped Biscuit",
        "Sunfeast Dark Fantasy Choco Creme",
        "Britannia 50-50 Maska Chaska Biscuits",
    ],
}


def _clean_name(s: str) -> str:
    s = s.replace("\xa0", " ").replace("\x96", "-").replace("�", "e")
    return re.sub(r"\s+", " ", s).strip()


def load_clean() -> pd.DataFrame:
    raw = pd.read_csv(config.RAW_CSV, encoding="latin1")
    n_raw = len(raw)
    d = raw[raw["mrp"] > 0].copy()
    d["name"] = d["name"].map(_clean_name)
    d["mrp_inr"] = d["mrp"] / 100
    d["price_inr"] = d["discountedSellingPrice"] / 100
    d["size"] = d["weightInGms"]
    cats = (d.groupby(["name", "weightInGms", "mrp"])["Category"]
              .agg(lambda x: "|".join(sorted(set(x)))).rename("orig_categories"))
    d = d.drop_duplicates(["name", "weightInGms", "mrp"]).merge(
        cats, left_on=["name", "weightInGms", "mrp"], right_index=True)
    d = d[d["size"] > 0]
    d["out_of_stock"] = d["outOfStock"].astype(str).str.upper().eq("TRUE")
    d = d[["name", "orig_categories", "mrp_inr", "price_inr", "discountPercent",
           "size", "availableQuantity", "out_of_stock"]].reset_index(drop=True)
    d.insert(0, "sku_id", [f"Z{i:04d}" for i in range(len(d))])
    print(f"raw rows {n_raw} -> after mrp>0 and de-dup {len(d)}")
    return d


def _assign(d: pd.DataFrame, rules) -> pd.Series:
    out = pd.Series([None] * len(d), index=d.index, dtype=object)
    for ptype, inc, exc, _unit in rules:
        m = d["name"].str.contains(inc, case=False, regex=True) & \
            ~d["name"].str.contains(exc, case=False, regex=True) & out.isna()
        out[m] = ptype
    return out


def build() -> None:
    config.DATA.mkdir(exist_ok=True)
    d = load_clean()
    d["ptype"] = _assign(d, A_TYPES)
    d["staple"] = _assign(d, B_STAPLES)
    d.to_csv(config.DATA / "catalog.csv", index=False, encoding="utf-8")

    # ---- A pools: unit price per 100 g / ml
    units = {t[0]: t[3] for t in A_TYPES}
    a = d[d["ptype"].notna()].copy()
    a["unit"] = a["ptype"].map(units)
    a["unit_price_per_100"] = a["price_inr"] / a["size"] * 100
    # need at least 8 distinct names AND several distinct pack sizes per type
    keep = []
    for t, g in a.groupby("ptype"):
        if g["name"].nunique() >= 8 and g["size"].nunique() >= 3:
            keep.append(t)
    a = a[a["ptype"].isin(keep)]
    a.to_csv(config.DATA / "a_pools.csv", index=False, encoding="utf-8")
    print("\nA pools (type: SKUs, distinct sizes):")
    for t, g in a.groupby("ptype"):
        print(f"  {t:13s} {len(g):3d} SKUs, sizes {sorted(g['size'].unique())[:10]}")

    # ---- B staples
    s = d[d["staple"].notna()].copy()
    s["unit"] = s["staple"].map({t[0]: t[3] for t in B_STAPLES})
    # eggs: size column is grams; pack count is in the name-free 'quantity'
    # field of the raw file, which we re-derive: 348 g ~ 6 eggs, 696 g ~ 12.
    s.loc[s["staple"] == "eggs", "size"] = (s.loc[s["staple"] == "eggs", "size"] / 58).round().astype(int)
    s.to_csv(config.DATA / "b_staples.csv", index=False, encoding="utf-8")
    print("\nB staples:")
    for _, r in s.iterrows():
        print(f"  {r.staple:5s} {r['name'][:45]:45s} {r['size']:>5} {r.unit:3s} Rs{r.price_inr:.0f}")

    # ---- B add-ons
    rows = []
    for shelf, names in B_ADDON_SHELVES.items():
        for n in names:
            m = d[d["name"].str.lower() == _clean_name(n).lower()]
            if m.empty:
                raise ValueError(f"add-on not found in catalog: {n}")
            r = m.sort_values("price_inr").iloc[0]
            rows.append({**r.to_dict(), "addon_shelf": shelf})
    b = pd.DataFrame(rows)
    b.to_csv(config.DATA / "b_addons.csv", index=False, encoding="utf-8")
    print("\nB add-on shelves:")
    for _, r in b.iterrows():
        print(f"  {r.addon_shelf} {r['name'][:50]:50s} {r['size']:>4}g Rs{r.price_inr:.0f} (MRP {r.mrp_inr:.0f})")


if __name__ == "__main__":
    build()
