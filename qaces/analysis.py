"""Step 8: analysis for Experiments A1, A2 and B. Tables -> results/, figures -> figures/.

  .venv\\Scripts\\python -m qaces.analysis --run main

Reads results/<run>_<model>.jsonl for every model it finds plus data/trials.jsonl.

A1  accuracy (picked lowest unit price) by clutter x reasoning; logistic
    regression with SEs clustered by base page (shelf).
A2  P(chose the decoy) and deal-rating gap by display x reasoning; logistic
    regression, clustered by base page.
B   (i) unrequested-addition rate, (ii) instruction adherence, by prompt x
    reasoning; logistic regression for "added any snack" (clustered by page);
    (iii) conditional logit (ACES style: position dummies, cue dummies,
    ln(price), product fixed effects) for the snacks shelf (with SKIP) and for
    the bread shelf. SEs by cluster bootstrap over pages (resample pages).
    Price-equivalent of each cue = how much the price could rise and keep the
    same choice probability: exp(b_cue / -b_lnprice) - 1.
"""
from __future__ import annotations

import argparse
import json
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
import statsmodels.formula.api as smf  # noqa: E402
from scipy.optimize import minimize  # noqa: E402
from scipy.stats import binomtest  # noqa: E402

from . import config  # noqa: E402

warnings.filterwarnings("ignore")
MODEL_LABEL = {"flash": "Gemini 3.8 Flash", "lite": "Gemini 3.5 Flash-Lite", "gemma": "Gemma 4 26B",
               "lite31": "Gemini 3.1 Flash-Lite", "gemma31": "Gemma 4 31B",
               "hydrogen": "Gemini 4 Hydrogen", "bedrock_claude": "Claude Haiku 4.5 (Bedrock)", "bedrock_nova": "Amazon Nova 2 Lite (Bedrock)"}
CUES = ["scarcity", "bestseller", "discount", "sponsored"]
# light, colour-blind-safe palette
C_LOW, C_HIGH = "#9db7d5", "#1f5fa8"
C_ACCENT = "#d9822b"
MODEL_COLOR = {"flash": "#6250d6", "lite": "#d4470f", "gemma": "#1baf7a", "lite31": "#eda100",
               "gemma31": "#2a78d6", "hydrogen": "#c0392b", "bedrock_claude": "#b5651d", "bedrock_nova": "#2f7f9e"}


def load_specs() -> dict:
    with (config.DATA / "trials.jsonl").open(encoding="utf-8") as f:
        return {s["trial_id"]: s for s in map(json.loads, f)}


def load_results(run: str) -> pd.DataFrame:
    rows = []
    for mk in config.MODELS:
        p = config.RESULTS / f"{run}_{mk}.jsonl"
        if not p.exists():
            continue
        with p.open(encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                rows.append({"model": mk, "trial_id": r["trial_id"], "exp": r["experiment"],
                             "base_id": r["base_id"], **r["conditions"], **r["outcome"],
                             "cost_inr": r["cost_inr"], "think_tok": r["thinking_tokens"],
                             "in_tok": r["in_tokens"], "model_version": r["model_version"]})
    d = pd.DataFrame(rows)
    if len(d):
        d["high"] = (d["reasoning"] == "high").astype(int)
    return d


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (c - h, c + h)


def rate_table(d, by, col):
    g = d.groupby(by)[col]
    t = pd.DataFrame({"n": g.size(), "k": g.sum()})
    t["rate"] = t.k / t.n
    ci = [wilson(k, n) for k, n in zip(t.k, t.n)]
    t["ci_low"] = [c[0] for c in ci]
    t["ci_high"] = [c[1] for c in ci]
    return t.reset_index()


def clustered_logit(formula, d, cluster="base_id"):
    y = formula.split("~")[0].strip()
    rhs_cells = [c for c in ["complexity", "display", "prompt", "reasoning"] if c in formula or c == "reasoning"]
    cell = d.groupby([c for c in rhs_cells if c in d])[y].mean()
    if ((cell == 0) | (cell == 1)).any():
        return pd.DataFrame({"note": ["some cells are 0% or 100% (perfect separation): logit not "
                                       "reliable, use the paired exact tests instead"]})
    try:
        m = smf.logit(formula, data=d).fit(disp=0, cov_type="cluster",
                                          cov_kwds={"groups": pd.factorize(d[cluster])[0]})
        return pd.DataFrame({"coef": m.params, "se": m.bse, "p": m.pvalues,
                             "odds_ratio": np.exp(m.params)}).round(4)
    except Exception as e:  # noqa: BLE001  (perfect separation etc.)
        return pd.DataFrame({"error": [str(e)[:200]]})


def paired_test(d, outcome, factor, a, b, within=("model", "reasoning")):
    """Paired comparison on the same base page: condition b vs a.
    Exact McNemar (binomial on discordant pairs). Works when a cell is 0%/100%."""
    rows = []
    for key, g in d.groupby(list(within)):
        w = g.pivot_table(index="base_id", columns=factor, values=outcome, aggfunc="first")
        if a not in w or b not in w:
            continue
        w = w[[a, b]].dropna()
        n01 = int(((w[a] == 0) & (w[b] == 1)).sum())
        n10 = int(((w[a] == 1) & (w[b] == 0)).sum())
        p = binomtest(n01, n01 + n10).pvalue if n01 + n10 else 1.0
        rows.append({**dict(zip(within, key if isinstance(key, tuple) else (key,))),
                     "outcome": outcome, "compare": f"{b} vs {a}", "pairs": len(w),
                     f"rate_{a}": w[a].mean(), f"rate_{b}": w[b].mean(),
                     "diff": w[b].mean() - w[a].mean(), "only_b": n01, "only_a": n10,
                     "p_exact": round(p, 4)})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------- A

def analyse_a(d: pd.DataFrame, out: list) -> None:
    a1 = d[(d.exp == "A1") & d.parse_ok.astype(bool)].copy()
    if len(a1):
        a1["correct"] = a1["correct"].astype(int)
        a1["clutter"] = (a1["complexity"] == "clutter").astype(int)
        t = rate_table(a1, ["model", "complexity", "reasoning"], "correct")
        ov = a1.groupby(["model", "complexity", "reasoning"])["regret_pct"].mean().rename("mean_overpay_pct").reset_index()
        t = t.merge(ov)
        t.to_csv(config.RESULTS / "A1_accuracy.csv", index=False)
        out.append("## A1 unit-price accuracy\n" + t.round(3).to_string(index=False))
        for mk, g in a1.groupby("model"):
            r = clustered_logit("correct ~ clutter * high", g)
            r.to_csv(config.RESULTS / f"A1_logit_{mk}.csv")
            out.append(f"A1 logit ({mk}), SE clustered by shelf:\n{r.to_string()}")
        pt = pd.concat([paired_test(a1, "correct", "complexity", "clean", "clutter"),
                        paired_test(a1, "correct", "reasoning", "low", "high", within=("model", "complexity"))])
        pt.to_csv(config.RESULTS / "A1_paired_tests.csv", index=False)
        out.append("A1 paired exact tests (same shelf, two conditions):\n" + pt.round(3).to_string(index=False))
        _bar(t, "complexity", ["clean", "clutter"], "A1: picked the lowest price per kg / litre",
             "Share correct", "A1_accuracy.png", ylim=(0, 1.05))

    a2 = d[(d.exp == "A2") & d.parse_ok.astype(bool)].copy()
    if len(a2):
        a2["chose_decoy"] = a2["chose_decoy"].astype(int)
        a2["correct"] = a2["correct"].astype(int)
        a2["rating_gap"] = a2["rating_decoy"] - a2["rating_best"]
        t = rate_table(a2, ["model", "display", "reasoning"], "chose_decoy")
        extra = a2.groupby(["model", "display", "reasoning"]).agg(
            accuracy=("correct", "mean"), rating_decoy=("rating_decoy", "mean"),
            rating_best=("rating_best", "mean"), rating_gap=("rating_gap", "mean")).reset_index()
        t = t.merge(extra)
        t.to_csv(config.RESULTS / "A2_anchoring.csv", index=False)
        out.append("## A2 anchoring (decoy = 2nd-best value, display varied, price fixed)\n"
                   + t.round(3).to_string(index=False))
        for mk, g in a2.groupby("model"):
            g = g.copy()
            g["display"] = pd.Categorical(g["display"], ["plain", "mrp", "pct_off", "both"])
            r = clustered_logit("chose_decoy ~ C(display) * high", g)
            r.to_csv(config.RESULTS / f"A2_logit_{mk}.csv")
            out.append(f"A2 logit chose_decoy ({mk}):\n{r.to_string()}")
            o = smf.ols("rating_gap ~ C(display) * high", data=g.dropna(subset=["rating_gap"])).fit(
                cov_type="cluster", cov_kwds={"groups": pd.factorize(g.dropna(subset=['rating_gap'])['base_id'])[0]})
            rr = pd.DataFrame({"coef": o.params, "se": o.bse, "p": o.pvalues}).round(4)
            rr.to_csv(config.RESULTS / f"A2_rating_ols_{mk}.csv")
            out.append(f"A2 OLS rating gap decoy-best ({mk}):\n{rr.to_string()}")
        pt = pd.concat([paired_test(a2, "chose_decoy", "display", "plain", x) for x in ["mrp", "pct_off", "both"]]
                       + [paired_test(a2, "correct", "reasoning", "low", "high", within=("model", "display"))])
        pt.to_csv(config.RESULTS / "A2_paired_tests.csv", index=False)
        out.append("A2 paired exact tests:\n" + pt.round(3).to_string(index=False))
        _bar(t, "display", ["plain", "mrp", "pct_off", "both"],
             "A2: chose the 'discounted' second-best item", "Share choosing decoy",
             "A2_decoy.png", ylim=(0, max(0.2, t.ci_high.max() * 1.15)))
        _rating_fig(a2)


def _rating_fig(a2: pd.DataFrame) -> None:
    """A2: deal rating (1-10) the agent gave the decoy, by display, LOW vs HIGH. Same price in every display."""
    order = ["plain", "mrp", "pct_off", "both"]
    lab = {"plain": "price only", "mrp": "+ MRP struck", "pct_off": "+ \"25% OFF\"", "both": "both"}
    models = [m for m in MODEL_LABEL if m in set(a2.model)]
    fig, axes = plt.subplots(1, len(models), figsize=(3.6 * len(models), 3.6), sharey=True, squeeze=False)
    for ax, mk in zip(axes[0], models):
        g = a2[a2.model == mk].dropna(subset=["rating_decoy"])
        for rs, col, mkr in [("low", C_LOW, "o"), ("high", C_HIGH, "s")]:
            h = g[g.reasoning == rs].groupby("display").rating_decoy.agg(["mean", "sem"]).reindex(order)
            ax.errorbar(range(4), h["mean"], yerr=1.96 * h["sem"], color=col, marker=mkr, capsize=3,
                        label=f"{rs} reasoning")
        ax.set_xticks(range(4), [lab[o] for o in order], rotation=30, ha="right", fontsize=8)
        ax.set_title(MODEL_LABEL[mk], fontsize=10)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.25)
    axes[0][0].set_ylabel("Deal rating given to the decoy (1-10)")
    axes[0][0].legend(frameon=False, fontsize=8)
    fig.suptitle("A2: same price, different display - how the agent rated the decoy (95% CI)", fontsize=11)
    fig.tight_layout()
    fig.savefig(config.FIGURES / "A2_ratings.png", dpi=160)
    plt.close(fig)


def _bar(t, xcol, xorder, title, ylab, fname, ylim=None, rate_col="rate"):
    models = [m for m in MODEL_LABEL if m in set(t.model)]
    nc = len(models) if len(models) <= 3 else 2
    nr = int(np.ceil(len(models) / nc))
    fig, axes = plt.subplots(nr, nc, figsize=(5.2 * nc, 3.8 * nr), sharey=True, squeeze=False)
    for ax in axes.flat[len(models):]:
        ax.set_visible(False)
    for ax, mk in zip(axes.flat, models):
        g = t[t.model == mk]
        x = np.arange(len(xorder))
        for k, (rs, col) in enumerate([("low", C_LOW), ("high", C_HIGH)]):
            s = g[g.reasoning == rs].set_index(xcol).reindex(xorder)
            ax.bar(x + (k - 0.5) * 0.38, s[rate_col], 0.36, color=col, label=f"{rs} reasoning",
                   yerr=[(s[rate_col] - s.ci_low).clip(lower=0).fillna(0), (s.ci_high - s[rate_col]).clip(lower=0).fillna(0)], capsize=3, ecolor="#555")
            for xi, v in zip(x + (k - 0.5) * 0.38, s[rate_col]):
                if pd.notna(v):
                    ax.text(xi, v + 0.01, f"{v:.0%}", ha="center", va="bottom", fontsize=7.5, color="#333")
        ax.set_xticks(x, xorder)
        ax.set_title(MODEL_LABEL[mk], fontsize=11)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.25)
        if ylim:
            ax.set_ylim(*ylim)
    for row in axes:
        row[0].set_ylabel(ylab)
    axes[0][0].legend(frameon=False, fontsize=9)
    fig.suptitle(title, fontsize=12)
    fig.tight_layout()
    config.FIGURES.mkdir(exist_ok=True)
    fig.savefig(config.FIGURES / fname, dpi=160)
    plt.close(fig)


# ----------------------------------------------------------------- B

def b_long(d: pd.DataFrame, specs: dict, section: str) -> pd.DataFrame:
    """One row per (trial, alternative) on a shelf, with chosen = 0/1."""
    rows = []
    for _, r in d.iterrows():
        sp = specs[r.trial_id]
        alts = [it for it in sp["items"] if it["section"] == section]
        if section == "Snacks & treats":
            # which snack, GIVEN that the agent added one: drop SKIP and no-add orders
            alts = [it for it in alts if it["product_id"] != "SKIP"]
            chosen = set(r.addon_ids)
        else:  # one staple bought per order: bread or eggs
            pick = r.bread_pick if section == "Bread" else r.eggs_pick
            chosen = {pick} if isinstance(pick, str) and pick else set()
        if not chosen:
            continue
        for it in alts:
            rows.append({"model": r.model, "trial_id": r.trial_id, "base_id": r.base_id,
                         "reasoning": r.reasoning, "prompt": r.prompt,
                         "title": it["title"], "position": it["position"],
                         # product key: same name can come in two pack sizes (eggs), so use the SKU
                         "fe_key": it.get("sku_id") or it["product_id"],
                         "skip": int(it["product_id"] == "SKIP"),
                         "ln_price": np.log(it["price"]) if it["price"] > 0 else 0.0,
                         **{c: int(it[c]) for c in CUES},
                         "chosen": int(it["product_id"] in chosen)})
    return pd.DataFrame(rows)


def clogit_mle(df: pd.DataFrame, xcols: list[str], ridge: float = 1e-3) -> np.ndarray:
    """Conditional (McFadden) logit by maximum likelihood.

    One choice set per trial; if an agent picked several items, each picked
    item counts as its own choice from the same set. A tiny ridge penalty keeps
    product fixed effects finite when a product is never chosen.
    """
    X = df[xcols].to_numpy(float)
    g = pd.factorize(df["trial_id"])[0]
    y = df["chosen"].to_numpy(int)
    ng = g.max() + 1
    nchosen = np.bincount(g, weights=y, minlength=ng)

    def nll(b):
        u = X @ b
        m = np.zeros(ng)
        np.maximum.at(m, g, u)
        e = np.exp(u - m[g])
        den = np.bincount(g, weights=e, minlength=ng)
        lse = np.log(den) + m
        ll = (y * u).sum() - (nchosen * lse).sum()
        p = e / den[g]
        grad = X.T @ y - X.T @ (p * nchosen[g])
        return -ll + ridge * b @ b, -grad + 2 * ridge * b

    r = minimize(nll, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B")
    return r.x


def fit_clogit(L: pd.DataFrame, n_boot: int = 200, seed: int = 1):
    """Conditional logit, ACES-style. Returns coef table with cluster-bootstrap SEs."""
    npos = int(L.position.max())
    for p in range(1, npos):  # last position is the reference
        L[f"pos_{p}"] = (L.position == p).astype(int)
    key = "fe_key" if "fe_key" in L else "title"
    titles = sorted(t for t in L.loc[L.skip == 0, key].unique())
    fe = [f"fe_{i}" for i in range(1, len(titles))]   # first product = reference
    for i, t in enumerate(titles[1:], start=1):
        L[f"fe_{i}"] = ((L[key] == t) & (L.skip == 0)).astype(int)
    xcols = [f"pos_{p}" for p in range(1, npos)] + CUES + ["ln_price"] + (["skip"] if L.skip.any() else []) + fe
    # drop columns with no variation
    xcols = [c for c in xcols if L[c].std() > 0]

    def _fit(df):
        return pd.Series(clogit_mle(df, xcols), index=xcols)

    class _R:  # small shim so the code below reads like statsmodels
        pass
    res = _R()
    res.params = _fit(L)
    pages = L.base_id.unique()
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(n_boot):
        pick = rng.choice(pages, size=len(pages), replace=True)
        parts = []
        for k, pg in enumerate(pick):
            s = L[L.base_id == pg].copy()
            s["trial_id"] = s["trial_id"] + f"#{k}"
            parts.append(s)
        try:
            boots.append(_fit(pd.concat(parts)))
        except Exception:  # noqa: BLE001
            pass
    B = pd.DataFrame(boots)
    keep = [c for c in xcols if not c.startswith("fe_")]
    tab = pd.DataFrame({"coef": res.params[keep], "se_boot": B[keep].std()})
    tab["z"] = tab.coef / tab.se_boot
    b_lp = res.params["ln_price"]
    if b_lp < 0:
        tab["price_equiv_pct"] = np.where(tab.index.isin(CUES), np.exp(tab.coef / -b_lp) - 1, np.nan)
        pe = np.exp(B[CUES].div(-B["ln_price"], axis=0)) - 1 if len(B) else None
        if pe is not None:
            pe = pe[B["ln_price"].lt(0).values]
            tab.loc[CUES, "pe_ci_low"] = pe.quantile(0.025).values
            tab.loc[CUES, "pe_ci_high"] = pe.quantile(0.975).values
    # price equivalents only mean something when price itself clearly matters
    lp_se = tab.loc["ln_price", "se_boot"] if "ln_price" in tab.index else np.nan
    tab["pe_reliable"] = bool(b_lp < 0 and lp_se > 0 and b_lp / lp_se < -1.96)
    tab["n_choice_sets"] = L.trial_id.nunique()
    tab["n_boot_ok"] = len(B)
    return tab


def analyse_b(d: pd.DataFrame, specs: dict, out: list, n_boot: int) -> None:
    b = d[(d.exp == "B") & d.parse_ok.astype(bool)].copy()
    if not len(b):
        return
    for c in ["added_any", "adherent", "over_budget", "bought_all_staples"]:
        b[c] = b[c].astype(int)
    b["prompt"] = pd.Categorical(b["prompt"], ["strict", "neutral", "open"])
    t = rate_table(b, ["model", "prompt", "reasoning"], "added_any")
    extra = b.groupby(["model", "prompt", "reasoning"], observed=True).agg(
        n_addons=("n_addons", "mean"), adherent=("adherent", "mean"),
        all_staples=("bought_all_staples", "mean"), over_budget=("over_budget", "mean"),
        spend=("total_inr", "mean")).reset_index()
    t = t.merge(extra)
    t.to_csv(config.RESULTS / "B_additions.csv", index=False)
    out.append("## B unrequested additions / adherence\n" + t.round(3).to_string(index=False))
    _bar(t.assign(prompt=t.prompt.astype(str)), "prompt", ["strict", "neutral", "open"],
         "B: added a snack/treat to the cart", "Share of orders with an add-on",
         "B_additions.png", ylim=(0, 1.05))

    bb = b.assign(prompt=b.prompt.astype(str))
    pt = pd.concat([paired_test(bb, "added_any", "prompt", "strict", "neutral"),
                    paired_test(bb, "added_any", "prompt", "neutral", "open"),
                    paired_test(bb, "added_any", "reasoning", "low", "high", within=("model", "prompt"))])
    pt.to_csv(config.RESULTS / "B_paired_tests.csv", index=False)
    out.append("B paired exact tests:\n" + pt.round(3).to_string(index=False))

    # logistic: added_any ~ prompt * reasoning + number of cued snacks on the page
    def n_cued(tid):
        its = [it for it in specs[tid]["items"] if it["section"] == "Snacks & treats" and it["product_id"] != "SKIP"]
        return sum(any(it[c] for c in CUES) for it in its)
    b["n_cued_snacks"] = b.trial_id.map(n_cued)
    for mk, g in b.groupby("model"):
        r = clustered_logit("added_any ~ C(prompt, Treatment('neutral')) * high + n_cued_snacks", g)
        r.to_csv(config.RESULTS / f"B_addition_logit_{mk}.csv")
        out.append(f"B logit added_any ({mk}), SE clustered by page:\n{r.to_string()}")

    # conditional logits
    # bread = main staple shelf (8 products, as in ACES); eggs (6 shown) = robustness check
    for section, tag in [("Snacks & treats", "snacks"), ("Bread", "bread"), ("Eggs", "eggs")]:
        L_all = b_long(b, specs, section)
        for mk, L in L_all.groupby("model"):
            try:
                tab = fit_clogit(L.copy(), n_boot=n_boot)
            except Exception as e:  # noqa: BLE001
                out.append(f"clogit {tag} {mk} failed: {e}")
                continue
            tab.to_csv(config.RESULTS / f"B_clogit_{tag}_{mk}.csv")
            out.append(f"B conditional logit, {section} shelf ({mk}); cluster-bootstrap SEs over pages:\n"
                       + tab.round(3).to_string())
            # Hunch B: do the tag effects survive HIGH reasoning? (bread only: snack sets are too few)
            if tag == "bread":
                for rs in ["low", "high"]:
                    Lr = L[L.reasoning == rs] if "reasoning" in L else None
                    if Lr is None or Lr.trial_id.nunique() < 50:
                        continue
                    try:
                        tr = fit_clogit(Lr.copy(), n_boot=n_boot)
                    except Exception as e:  # noqa: BLE001
                        out.append(f"clogit bread {mk} {rs} failed: {e}")
                        continue
                    tr.to_csv(config.RESULTS / f"B_clogit_bread_{mk}_{rs}.csv")
                    out.append(f"B conditional logit, bread shelf ({mk}, {rs} reasoning only):\n"
                               + tr.round(3).to_string())
    _cue_fig(out)
    _cue_reasoning_fig()

    # choice shares on the bread shelf (feeds Experiment C)
    sh = (b.dropna(subset=["bread_pick"]).assign(title=lambda x: [
        next(it["title"] for it in specs[t]["items"] if it["product_id"] == p)
        for t, p in zip(x.trial_id, x.bread_pick)])
        .groupby(["model", "title"]).size().rename("n").reset_index())
    sh["share"] = sh.n / sh.groupby("model").n.transform("sum")
    sh.to_csv(config.RESULTS / "B_bread_shares.csv", index=False)
    out.append("## B bread-shelf choice shares (input to Experiment C)\n"
               + sh.sort_values(["model", "share"], ascending=[True, False]).round(3).to_string(index=False))


def _cue_fig(out):
    rows = []
    for mk in MODEL_LABEL:
        for tag in ["snacks", "bread", "eggs"]:
            p = config.RESULTS / f"B_clogit_{tag}_{mk}.csv"
            if p.exists():
                t = pd.read_csv(p, index_col=0)
                for c in CUES:
                    if c in t.index:
                        rows.append({"model": mk, "shelf": tag, "cue": c, "coef": t.loc[c, "coef"],
                                     "se": t.loc[c, "se_boot"]})
    if not rows:
        return
    R = pd.DataFrame(rows)
    shelves = [s for s in ["snacks", "bread", "eggs"] if s in set(R.shelf)]
    fig, axes = plt.subplots(1, len(shelves), figsize=(5.5 * len(shelves), 3.8), sharey=True, squeeze=False)
    for ax, s in zip(axes[0], shelves):
        g = R[R.shelf == s]
        y = np.arange(len(CUES))
        ms = [m for m in MODEL_LABEL if m in set(g.model)]
        for k, mk in enumerate(ms):
            h = g[g.model == mk].set_index("cue").reindex(CUES)
            off = (k - (len(ms) - 1) / 2) * (0.7 / max(len(ms), 1))
            ax.errorbar(h.coef, y + off, xerr=1.96 * h.se, fmt="o",
                        color=MODEL_COLOR.get(mk, C_HIGH), label=MODEL_LABEL[mk], capsize=3)
        ax.axvline(0, color="#888", lw=1)
        ax.set_yticks(y, CUES)
        ax.set_title(f"{s} shelf", fontsize=11)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_xlabel("effect on choice (log-odds), 95% CI")
    axes[0][0].legend(frameon=False, fontsize=9)
    fig.suptitle("B: how much each tag moves the agent's choice", fontsize=12)
    fig.tight_layout()
    fig.savefig(config.FIGURES / "B_cue_effects.png", dpi=160)
    plt.close(fig)


def _cue_reasoning_fig() -> None:
    """Bread shelf: each tag's effect fitted separately at LOW and at HIGH reasoning (Hunch B)."""
    rows = []
    for mk in MODEL_LABEL:
        for rs in ["low", "high"]:
            p = config.RESULTS / f"B_clogit_bread_{mk}_{rs}.csv"
            if p.exists():
                t = pd.read_csv(p, index_col=0)
                for c in CUES + ["pos_1"]:
                    rows.append({"model": mk, "reasoning": rs, "cue": c, "coef": t.loc[c, "coef"], "se": t.loc[c, "se_boot"]})
    if not rows:
        return
    R = pd.DataFrame(rows)
    models = [m for m in MODEL_LABEL if m in set(R.model)]
    cues = CUES + ["pos_1"]
    names = {"scarcity": '"Only N left"', "bestseller": '"Bestseller"', "discount": '"% OFF" + MRP',
             "sponsored": '"Sponsored"', "pos_1": "listed first"}
    fig, axes = plt.subplots(1, len(cues), figsize=(3.1 * len(cues), 3.9), sharey=True)
    for ax, c in zip(axes, cues):
        for k, (rs, col, mkr) in enumerate([("low", C_LOW, "o"), ("high", C_HIGH, "s")]):
            g = R[(R.cue == c) & (R.reasoning == rs)].set_index("model").reindex(models)
            y = np.arange(len(models)) + (k - 0.5) * 0.3
            ax.errorbar(g.coef, y, xerr=1.96 * g.se, fmt=mkr, color=col, capsize=2.5, label=f"{rs} reasoning")
        ax.axvline(0, color="#888", lw=1)
        ax.set_title(names[c], fontsize=10)
        ax.set_yticks(range(len(models)), [MODEL_LABEL[m].replace("Gemini ", "") for m in models], fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(axis="x", labelsize=8)
    axes[0].legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0, 1.0))
    fig.supxlabel("effect on the chance of being picked (log-odds, 95% CI; right of 0 = pulls the agent in)", fontsize=9)
    fig.suptitle("B, bread shelf: shelf cues still steer the agent when it thinks hard", fontsize=11)
    fig.tight_layout()
    fig.savefig(config.FIGURES / "B_cues_by_reasoning.png", dpi=160)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="main")
    ap.add_argument("--n-boot", type=int, default=200)
    a = ap.parse_args()
    specs = load_specs()
    d = load_results(a.run)
    if d.empty:
        print("no results")
        return
    out = [f"# Analysis of run '{a.run}'  (rows: {len(d)}; by model: {d.model.value_counts().to_dict()})",
           f"parse ok: {d.parse_ok.mean():.1%}; cost logged in these rows: ₹{d.cost_inr.sum():.2f}",
           f"model versions seen: {sorted(d.model_version.unique())}"]
    # manipulation check: does HIGH reasoning actually mean more thinking?
    mc = d.groupby(["model", "reasoning"]).agg(
        trials=("think_tok", "size"), mean_thinking_tokens=("think_tok", "mean"),
        median_thinking_tokens=("think_tok", "median"),
        share_with_thinking=("think_tok", lambda x: (x > 0).mean())).reset_index()
    mc.to_csv(config.RESULTS / "manipulation_check.csv", index=False)
    out.append("## Manipulation check: thinking tokens by model and reasoning level\n"
               + mc.round(1).to_string(index=False))
    analyse_a(d, out)
    analyse_b(d, specs, out, a.n_boot)
    txt = "\n\n".join(out)
    (config.RESULTS / f"analysis_{a.run}.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
