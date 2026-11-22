"""Cross-check our bread-shelf choice model against the ACES team's own method.

  .venv\\Scripts\\python -m qaces.aces_crosscheck --run main

Mirrors ACES experiments/analysis/choice_model_headless.py::fit_choice_model:
statsmodels ConditionalLogit, Newton method, position dummies 1-7 (position 8 =
reference), log price, tag dummies and C(title) product fixed effects, fitted per
model. Differences, all forced by our data: our products have no rating or review
counts (terms dropped), and our tags are scarcity / bestseller / discount /
sponsored (ACES: sponsored / overall pick / scarcity).
Output: results/ACES_crosscheck_bread.csv with ACES-method coefficients next to
ours (qaces.analysis, scipy + page bootstrap).
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
import statsmodels.api as sm
from patsy import dmatrices

from . import config
from .analysis import CUES, b_long, load_results, load_specs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="main")
    a = ap.parse_args()
    d = load_results(a.run)
    b = d[(d.exp == "B") & d.parse_ok.astype(bool)]
    L = b_long(b, load_specs(), "Bread")
    L["position_in_experiment"] = L["position"] - 1          # ACES uses 0-7
    for pos in range(8):
        L[f"position_{pos + 1}_dummy"] = (L.position_in_experiment == pos).astype(int)
    L["log_price"] = L["ln_price"]
    L = L.rename(columns={"scarcity": "scarcity_tag", "sponsored": "sponsored_tag",
                          "bestseller": "bestseller_tag", "discount": "discount_tag"})
    L["choice_set_id"] = pd.factorize(L.trial_id)[0]
    pos_terms = " + ".join(f"position_{i}_dummy" for i in range(1, 8))
    formula = (f"chosen ~ -1 + {pos_terms} + log_price + sponsored_tag + bestseller_tag + "
               "discount_tag + scarcity_tag + C(title)")
    rows = {}
    for mk, g in L.groupby("model"):
        try:
            y, x = dmatrices(formula, data=g, return_type="dataframe")
            m = sm.ConditionalLogit(y, x, groups=g["choice_set_id"])
            res = m.fit(method="newton", disp=0)
            keep = ~res.params.index.str.startswith("C(title)")
            p = res.params[keep]
            se = res.bse[keep]
            rows[(mk, "ACES_coef")] = p
            rows[(mk, "ACES_se")] = se
        except Exception as e:  # noqa: BLE001
            print(f"{mk}: ACES-method fit failed ({str(e)[:120]}); trying BFGS")
            try:
                res = m.fit(method="bfgs", maxiter=1000, disp=0)
                keep = ~res.params.index.str.startswith("C(title)")
                rows[(mk, "ACES_coef")] = res.params[keep]
            except Exception as e2:  # noqa: BLE001
                print(f"{mk}: failed again ({str(e2)[:120]})")
        ours = config.RESULTS / f"B_clogit_bread_{mk}.csv"
        if ours.exists():
            o = pd.read_csv(ours, index_col=0)
            ren = {c: f"{c}_tag" for c in CUES}
            ren.update({f"pos_{i}": f"position_{i}_dummy" for i in range(1, 8)})
            ren["ln_price"] = "log_price"
            o = o.rename(index=ren)
            rows[(mk, "ours_coef")] = o["coef"]
            rows[(mk, "ours_se_boot")] = o["se_boot"]
    T = pd.DataFrame(rows)
    T.columns = pd.MultiIndex.from_tuples(T.columns)
    T.to_csv(config.RESULTS / "ACES_crosscheck_bread.csv")
    print(T.round(3).to_string())
    for mk in sorted({c[0] for c in T.columns}):
        if (mk, "ACES_coef") in T and (mk, "ours_coef") in T:
            both = T[[(mk, "ACES_coef"), (mk, "ours_coef")]].dropna()
            if len(both) > 2:
                print(f"{mk}: correlation ACES-method vs ours across {len(both)} coefficients = "
                      f"{np.corrcoef(both.iloc[:, 0], both.iloc[:, 1])[0, 1]:.3f}")


if __name__ == "__main__":
    main()
