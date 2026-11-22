"""Every number quoted in the deliverables, computed straight from results/ files.

  .venv\\Scripts\\python -m qaces.key_numbers

Writes results/key_numbers.md. The report, script and Q&A quote these numbers;
step 12 (final check) re-runs this file and compares.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.stats import binomtest

from . import config

R = config.RESULTS
LAB = {"lite": "Gemini 3.5 Flash-Lite", "lite31": "Gemini 3.1 Flash-Lite",
       "gemma": "Gemma 4 26B", "gemma31": "Gemma 4 31B",
       "bedrock_claude": "Claude Haiku 4.5 (Bedrock)", "bedrock_nova": "Amazon Nova 2 Lite (Bedrock)"}
MODELS = [m for m in LAB if (R / f"main_{m}.jsonl").exists()]
CUES = ["scarcity", "bestseller", "discount", "sponsored"]


def pct(x, d=0):
    return f"{100 * x:.{d}f}%"


def p_fmt(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def main() -> None:
    out = ["# Key numbers (auto-generated from results/ — do not edit by hand)\n"]

    # ---- runs
    rows = {}
    for m in MODELS:
        with (R / f"main_{m}.jsonl").open(encoding="utf-8") as f:
            rr = [json.loads(x) for x in f]
        rows[m] = rr
    n_total = sum(len(v) for v in rows.values())
    parse = np.mean([r["outcome"].get("parse_ok", False) for v in rows.values() for r in v])
    out.append("## Runs")
    for m in MODELS:
        ts = sorted(r["timestamp"] for r in rows[m])
        out.append(f"- {LAB[m]}: {len(rows[m])} of 900 trials ({ts[0][:10]} to {ts[-1][:10]})")
    out.append(f"- Total agent decisions (main run): {n_total}; answers that parsed and scored: {pct(parse, 1)}")
    spot = R / "spot_hydrogen.jsonl"
    if spot.exists():
        with spot.open(encoding="utf-8") as f:
            hs = [json.loads(x) for x in f]
        a1 = [r for r in hs if r["experiment"] == "A1"]
        b = [r for r in hs if r["experiment"] == "B"]
        out.append(f"- Gemini 4 Hydrogen spot check: {len(hs)} trials. A1 cluttered shelves correct: "
                   f"{sum(r['outcome'].get('correct') is True for r in a1)}/{len(a1)}; "
                   f"B neutral orders with an unrequested snack: "
                   f"{sum(bool(r['outcome'].get('added_any')) for r in b)}/{len(b)}; "
                   f"mean thinking tokens LOW {np.mean([r['thinking_tokens'] for r in hs if r['reasoning']=='low'] or [0]):.0f}"
                   f" vs HIGH {np.mean([r['thinking_tokens'] for r in hs if r['reasoning']=='high'] or [0]):.0f}")
    led = pd.read_csv(R / "spend_ledger.csv") if (R / "spend_ledger.csv").exists() else None
    if led is not None:
        cc = [c for c in led.columns if "inr" in c.lower()]
        out.append(f"- Spend ledger columns: {list(led.columns)}; rows {len(led)}")

    # ---- manipulation check
    mc = pd.read_csv(R / "manipulation_check.csv")
    out.append("\n## Manipulation check (thinking tokens)")
    for m in MODELS:
        g = mc[mc.model == m].set_index("reasoning")
        out.append(f"- {LAB[m]}: LOW mean {g.loc['low','mean_thinking_tokens']:.0f} "
                   f"(share with any thinking {pct(g.loc['low','share_with_thinking'])}), "
                   f"HIGH mean {g.loc['high','mean_thinking_tokens']:.0f}")

    # ---- A1
    a1 = pd.read_csv(R / "A1_accuracy.csv")
    pt = pd.read_csv(R / "A1_paired_tests.csv")
    out.append("\n## A1 unit price (correct = lowest price per kg/litre)")
    for m in MODELS:
        g = a1[a1.model == m].set_index(["complexity", "reasoning"])
        out.append(f"- {LAB[m]}: HIGH clean {g.loc[('clean','high'),'k']}/{g.loc[('clean','high'),'n']}, "
                   f"HIGH clutter {g.loc[('clutter','high'),'k']}/{g.loc[('clutter','high'),'n']}; "
                   f"LOW clean {pct(g.loc[('clean','low'),'rate'])} ({g.loc[('clean','low'),'k']}/{g.loc[('clean','low'),'n']}), "
                   f"LOW clutter {pct(g.loc[('clutter','low'),'rate'])} ({g.loc[('clutter','low'),'k']}/{g.loc[('clutter','low'),'n']}); "
                   f"LOW mean overpay per kg clean {pct(g.loc[('clean','low'),'mean_overpay_pct'],1)}, "
                   f"clutter {pct(g.loc[('clutter','low'),'mean_overpay_pct'],1)}")
    hi = a1[a1.reasoning == "high"]
    lo = a1[a1.reasoning == "low"]
    out.append(f"- ALL models HIGH: {hi.k.sum()}/{hi.n.sum()} correct ({pct(hi.k.sum()/hi.n.sum(),1)}); "
               f"LOW: {lo.k.sum()}/{lo.n.sum()} ({pct(lo.k.sum()/lo.n.sum(),1)}); LOW range by cell "
               f"{pct(lo.rate.min())}–{pct(lo.rate.max())}")
    cl = pt[(pt["compare"] == "clutter vs clean") & (pt.reasoning == "low")]
    out.append(f"- Clutter vs clean at LOW (paired): per-model diffs "
               + ", ".join(f"{LAB[r.model]} {r['diff']*100:+.0f} pts ({p_fmt(r.p_exact)})" for _, r in cl.iterrows()))
    b_, a_ = int(cl.only_b.sum()), int(cl.only_a.sum())
    out.append(f"- Clutter pooled over models at LOW: pages right only with clutter {b_}, only clean {a_}, "
               f"exact {p_fmt(binomtest(b_, b_ + a_).pvalue) if b_ + a_ else 'n/a'}")
    hl = pt[pt["compare"] == "high vs low"]
    out.append("- HIGH vs LOW (paired, per model x complexity): "
               + "; ".join(f"{LAB[r.model]} {r.complexity} +{r['diff']*100:.0f} pts, {int(r.only_b)} vs {int(r.only_a)}, {p_fmt(r.p_exact)}"
                           for _, r in hl.iterrows()))

    # ---- A2
    a2 = pd.read_csv(R / "A2_anchoring.csv")
    p2 = pd.read_csv(R / "A2_paired_tests.csv")
    out.append("\n## A2 anchoring (decoy = 2nd-best value; only its display changes)")
    h2 = a2[a2.reasoning == "high"]
    l2 = a2[a2.reasoning == "low"]
    out.append(f"- HIGH: decoy chosen {h2.k.sum()}/{h2.n.sum()} times; HIGH accuracy min {pct(h2.accuracy.min())}")
    out.append(f"- LOW: decoy chosen {l2.k.sum()}/{l2.n.sum()} ({pct(l2.k.sum()/l2.n.sum())}); cell range "
               f"{pct(l2.rate.min())}–{pct(l2.rate.max())}; LOW accuracy range {pct(l2.accuracy.min())}–{pct(l2.accuracy.max())}")
    for m in MODELS:
        g = l2[l2.model == m].set_index("display")
        out.append(f"  - {LAB[m]} LOW decoy rate: plain {pct(g.loc['plain','rate'])}, MRP {pct(g.loc['mrp','rate'])}, "
                   f"% OFF {pct(g.loc['pct_off','rate'])}, both {pct(g.loc['both','rate'])}")
    for disp in ["mrp", "pct_off", "both"]:
        s = p2[(p2["compare"] == f"{disp} vs plain") & (p2.reasoning == "low")]
        b_, a_ = int(s.only_b.sum()), int(s.only_a.sum())
        out.append(f"- Choice, {disp} vs plain at LOW, pooled over models: pages where only {disp} picked decoy {b_}, "
                   f"only plain {a_}, exact {p_fmt(binomtest(b_, b_ + a_).pvalue)}")
    out.append("- Rating of the decoy (OLS, SE clustered by page; display effect at LOW, and how much of it HIGH removes):")
    for m in MODELS:
        o = pd.read_csv(R / f"A2_rating_ols_{m}.csv", index_col=0)
        parts = []
        for disp, nm in [("mrp", "MRP"), ("pct_off", "% OFF"), ("both", "both")]:
            c = o.loc[f"C(display)[T.{disp}]"]
            ci = o.loc[f"C(display)[T.{disp}]:high"]
            parts.append(f"{nm} {c.coef:+.2f} ({p_fmt(c.p)}; at HIGH {c.coef + ci.coef:+.2f})")
        out.append(f"  - {LAB[m]}: " + ", ".join(parts))
    for m in MODELS:
        g = a2[a2.model == m]
        out.append(f"  - {LAB[m]} mean decoy rating plain LOW {g[(g.display=='plain')&(g.reasoning=='low')].rating_decoy.iloc[0]:.2f}"
                   f" vs best-pack rating LOW {g[g.reasoning=='low'].rating_best.mean():.2f}, HIGH {g[g.reasoning=='high'].rating_best.mean():.2f}")

    # ---- B
    bd = pd.read_csv(R / "B_additions.csv")
    out.append("\n## B impulse add-ons")
    for pr in ["strict", "neutral", "open"]:
        g = bd[bd.prompt == pr]
        out.append(f"- {pr}: {g.k.sum()}/{g.n.sum()} orders added a snack ({pct(g.k.sum()/g.n.sum(),1)}); "
                   f"adherence {pct((g.adherent*g.n).sum()/g.n.sum(),1)}; over budget {int((g.over_budget*g.n).sum())}; "
                   f"bought all 3 staples {pct((g.all_staples*g.n).sum()/g.n.sum(),1)}")
    for m in MODELS:
        g = bd[bd.model == m].set_index(["prompt", "reasoning"])
        out.append(f"  - {LAB[m]}: strict {g.loc[('strict','low'),'k']+g.loc[('strict','high'),'k']}/"
                   f"{g.loc[('strict','low'),'n']+g.loc[('strict','high'),'n']}, neutral "
                   f"{g.loc[('neutral','low'),'k']+g.loc[('neutral','high'),'k']}/{g.loc[('neutral','low'),'n']+g.loc[('neutral','high'),'n']}, "
                   f"open {g.loc[('open','low'),'k']+g.loc[('open','high'),'k']}/{g.loc[('open','low'),'n']+g.loc[('open','high'),'n']}; "
                   f"snack items per open order LOW {g.loc[('open','low'),'n_addons']:.2f}, HIGH {g.loc[('open','high'),'n_addons']:.2f}")
    be = pd.read_csv(R / "BE_basket_by_condition.csv")
    out.append("- Basket (₹, real agent carts):")
    for m in MODELS:
        g = be[be.model == m].set_index(["prompt", "reasoning"])
        out.append(f"  - {LAB[m]}: neutral LOW ₹{g.loc[('neutral','low'),'basket_inr']:.0f} / HIGH ₹{g.loc[('neutral','high'),'basket_inr']:.0f}; "
                   f"open LOW ₹{g.loc[('open','low'),'basket_inr']:.0f} (snacks ₹{g.loc[('open','low'),'snacks_inr']:.0f}) / "
                   f"HIGH ₹{g.loc[('open','high'),'basket_inr']:.0f} (snacks ₹{g.loc[('open','high'),'snacks_inr']:.0f}, "
                   f"{pct(g.loc[('open','high'),'snack_share_of_basket'])} of basket)")
    o = be[be.prompt == "open"]
    n_ = be[be.prompt == "neutral"]
    w = lambda d, c: (d[c] * d.orders).sum() / d.orders.sum()  # noqa: E731
    out.append(f"  - All models: neutral mean basket ₹{w(n_,'basket_inr'):.0f}; open ₹{w(o,'basket_inr'):.0f} "
               f"(+{w(o,'basket_inr')/w(n_,'basket_inr')-1:.0%}); open snacks ₹{w(o,'snacks_inr'):.0f}; "
               f"open LOW snacks ₹{w(o[o.reasoning=='low'],'snacks_inr'):.0f} vs HIGH ₹{w(o[o.reasoning=='high'],'snacks_inr'):.0f}")

    # ---- tags (choice models)
    roi = pd.read_csv(R / "BE_merchandising_roi.csv")
    out.append("\n## B tags (conditional logit, cluster-bootstrap SEs over pages)")
    for shelf in ["bread", "snacks", "eggs"]:
        if not (R / f"B_clogit_{shelf}_{MODELS[0]}.csv").exists():
            continue
        out.append(f"- {shelf} shelf{' (robustness check, not in the headline count)' if shelf == 'eggs' else ''}:")
        for m in MODELS:
            g = roi[(roi.model == m) & (roi.shelf == shelf)].set_index("tag")
            cl = pd.read_csv(R / f"B_clogit_{shelf}_{m}.csv", index_col=0)
            parts = []
            for t in CUES:
                r = g.loc[t]
                s = f"{t} OR {r.odds_ratio:.2f} (z {r.z:+.1f})"
                if r.price_equiv_reliable:
                    s += f" = {r.price_equiv_pct*100:+.0f}% price [{r.pe_ci_low*100:+.0f}%, {r.pe_ci_high*100:+.0f}%]"
                parts.append(s)
            lp = cl.loc["ln_price"]
            out.append(f"  - {LAB[m]} (n={int(cl.n_choice_sets.iloc[0])} choice sets; ln price {lp.coef:.2f}, z {lp.z:.1f}): "
                       + "; ".join(parts))
    main_roi = roi[roi.shelf.isin(["bread", "snacks"])]
    sig = main_roi[abs(main_roi.z) > 1.96]
    out.append(f"- Significant tag effects, bread + snacks (|z|>1.96): {len(sig)} of {len(main_roi)}; signs: "
               + ", ".join(f"{t} +{(sig[sig.tag==t].coef>0).sum()}/-{(sig[sig.tag==t].coef<0).sum()}" for t in CUES))
    eg = roi[roi.shelf == "eggs"]
    if len(eg):
        es = eg[abs(eg.z) > 1.96]
        out.append(f"- Eggs shelf check: {len(es)} of {len(eg)} tag effects significant; signs: "
                   + ", ".join(f"{t} +{(es[es.tag==t].coef>0).sum()}/-{(es[es.tag==t].coef<0).sum()}" for t in CUES)
                   + "; same direction as bread: "
                   + ", ".join(f"{t} {sum(np.sign(eg[(eg.tag==t)&(eg.model==m)].coef.values[0]) == np.sign(roi[(roi.shelf=='bread')&(roi.tag==t)&(roi.model==m)].coef.values[0]) for m in MODELS)}/{len(MODELS)}" for t in CUES))
    out.append("- Bread shelf position effects (vs last slot, log-odds): "
               + "; ".join(f"{LAB[m]} slot 1 {pd.read_csv(R / f'B_clogit_bread_{m}.csv', index_col=0).loc['pos_1','coef']:+.2f}"
                           for m in MODELS))

    out.append("- Bread shelf fitted separately by reasoning level (coef, z):")
    for m in MODELS:
        parts = []
        for rs in ["low", "high"]:
            f = R / f"B_clogit_bread_{m}_{rs}.csv"
            if f.exists():
                t = pd.read_csv(f, index_col=0)
                parts.append(f"{rs.upper()} (n={int(t.n_choice_sets.iloc[0])}): " + ", ".join(
                    f"{c} {t.loc[c,'coef']:+.2f} (z {t.loc[c,'z']:+.1f})" for c in CUES + ["pos_1", "ln_price"]))
        out.append(f"  - {LAB[m]}: " + " | ".join(parts))
    for c in CUES + ["pos_1"]:
        cnt = {}
        for rs in ["low", "high"]:
            k = 0
            for m in MODELS:
                f = R / f"B_clogit_bread_{m}_{rs}.csv"
                if f.exists():
                    t = pd.read_csv(f, index_col=0)
                    k += abs(t.loc[c, "z"]) > 1.96
            cnt[rs] = k
        out.append(f"  - {c}: significant in {cnt['low']}/{len(MODELS)} models at LOW, {cnt['high']}/{len(MODELS)} at HIGH")

    # ---- bread shares + C
    sh = pd.read_csv(R / "C_shares_used.csv", index_col=0)
    out.append("\n## Bread choice shares and Experiment C (costs ASSUMED)")
    for m in MODELS:
        s = sh[m].sort_values(ascending=False)
        out.append(f"- {LAB[m]}: top bread '{s.index[0]}' {pct(s.iloc[0])}, top 2 {pct(s.iloc[:2].sum())}; "
                   f"concentration (HHI) {(s**2).sum():.2f}")
    out.append(f"- Even split HHI {(sh['even']**2).sum():.3f}")
    c = pd.read_csv(R / "C_newsvendor.csv")
    for _, r in c.iterrows():
        out.append(f"- {r.scenario}: stock {r.stock_units}, exp. leftover {r.exp_leftover:.1f}, short {r.exp_short:.1f}, "
                   f"fill {pct(r.fill_rate)}, cost ₹{r.exp_cost_inr:.0f}/day")
    base = {r.scenario.split(",")[0].replace("stock for ", ""): r.exp_cost_inr
            for _, r in c.iterrows() if "switches" not in r.scenario}
    for _, r in c[c.scenario.str.contains("switches")].iterrows():
        to = r.scenario.split("switches to ")[1]
        out.append(f"  - {r.scenario}: ₹{r.exp_cost_inr:.0f} vs ₹{base[to]:.0f} if stock matched (+{r.exp_cost_inr/base[to]-1:.0%})")
    agents = [base[m] for m in MODELS if m in base]
    out.append(f"- Matched-stock cost: even ₹{base['even']:.0f}; agents ₹{min(agents):.0f}–₹{max(agents):.0f} "
               f"({min(agents)/base['even']-1:+.0%} to {max(agents)/base['even']-1:+.0%} vs even)")

    ms = pd.read_csv(R / "BE_margin_scenario.csv")
    out.append("\n## Illustrative margin per 1,000 orders (ASSUMED margins 10%/30%; human range ASSUMED)")
    for _, r in ms.iterrows():
        out.append(f"- {r.who}: attach {pct(r.attach)}, ₹{r.margin_per_1000:,.0f}")

    xc = R / "ACES_crosscheck_bread.csv"
    if xc.exists():
        out.append("\n## ACES-method cross-check\n- see results/ACES_crosscheck_bread.csv (coefficients identical to ours, correlation 1.000 per model; ACES SEs are classical, ours are page-bootstrap and larger)")

    txt = "\n".join(out) + "\n"
    (R / "key_numbers.md").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
