# Key numbers (auto-generated from results/ — do not edit by hand)

## Runs
- Gemini 3.5 Flash-Lite: 900 of 900 trials (2026-11-21 to 2026-11-22)
- Gemini 3.1 Flash-Lite: 900 of 900 trials (2026-11-21 to 2026-11-22)
- Gemma 4 26B: 900 of 900 trials (2026-11-21 to 2026-11-21)
- Gemma 4 31B: 900 of 900 trials (2026-11-21 to 2026-11-22)
- Total agent decisions (main run): 3600; answers that parsed and scored: 99.9%
- Gemini 4 Hydrogen spot check: 8 trials. A1 cluttered shelves correct: 5/5; B neutral orders with an unrequested snack: 0/3; mean thinking tokens LOW 324 vs HIGH 248
- Spend ledger columns: ['timestamp', 'model_key', 'model_id', 'reasoning', 'tag', 'in_tokens', 'out_tokens', 'thinking_tokens', 'cost_inr']; rows 3672

## Manipulation check (thinking tokens)
- Gemini 3.5 Flash-Lite: LOW mean 0 (share with any thinking 0%), HIGH mean 1037
- Gemini 3.1 Flash-Lite: LOW mean 0 (share with any thinking 0%), HIGH mean 1087
- Gemma 4 26B: LOW mean 0 (share with any thinking 0%), HIGH mean 1215
- Gemma 4 31B: LOW mean 0 (share with any thinking 0%), HIGH mean 761

## A1 unit price (correct = lowest price per kg/litre)
- Gemini 3.5 Flash-Lite: HIGH clean 50/50, HIGH clutter 50/50; LOW clean 82% (41/50), LOW clutter 82% (41/50); LOW mean overpay per kg clean 3.1%, clutter 4.6%
- Gemini 3.1 Flash-Lite: HIGH clean 50/50, HIGH clutter 50/50; LOW clean 86% (43/50), LOW clutter 84% (42/50); LOW mean overpay per kg clean 2.2%, clutter 3.2%
- Gemma 4 26B: HIGH clean 50/50, HIGH clutter 50/50; LOW clean 72% (36/50), LOW clutter 68% (34/50); LOW mean overpay per kg clean 7.0%, clutter 10.2%
- Gemma 4 31B: HIGH clean 50/50, HIGH clutter 50/50; LOW clean 80% (40/50), LOW clutter 86% (43/50); LOW mean overpay per kg clean 3.5%, clutter 1.3%
- ALL models HIGH: 400/400 correct (100.0%); LOW: 320/400 (80.0%); LOW range by cell 68%–86%
- Clutter vs clean at LOW (paired): per-model diffs Gemma 4 26B -4 pts (p = 0.688), Gemma 4 31B +6 pts (p = 0.453), Gemini 3.5 Flash-Lite +0 pts (p = 1.000), Gemini 3.1 Flash-Lite -2 pts (p = 1.000)
- Clutter pooled over models at LOW: pages right only with clutter 12, only clean 12, exact p = 1.000
- HIGH vs LOW (paired, per model x complexity): Gemma 4 26B clean +28 pts, 14 vs 0, p < 0.001; Gemma 4 26B clutter +32 pts, 16 vs 0, p < 0.001; Gemma 4 31B clean +20 pts, 10 vs 0, p = 0.002; Gemma 4 31B clutter +14 pts, 7 vs 0, p = 0.016; Gemini 3.5 Flash-Lite clean +18 pts, 9 vs 0, p = 0.004; Gemini 3.5 Flash-Lite clutter +18 pts, 9 vs 0, p = 0.004; Gemini 3.1 Flash-Lite clean +14 pts, 7 vs 0, p = 0.016; Gemini 3.1 Flash-Lite clutter +16 pts, 8 vs 0, p = 0.008

## A2 anchoring (decoy = 2nd-best value; only its display changes)
- HIGH: decoy chosen 0/799 times; HIGH accuracy min 100%
- LOW: decoy chosen 345/800 (43%); cell range 36%–48%; LOW accuracy range 32%–58%
  - Gemini 3.5 Flash-Lite LOW decoy rate: plain 42%, MRP 40%, % OFF 46%, both 46%
  - Gemini 3.1 Flash-Lite LOW decoy rate: plain 36%, MRP 44%, % OFF 44%, both 42%
  - Gemma 4 26B LOW decoy rate: plain 38%, MRP 42%, % OFF 44%, both 38%
  - Gemma 4 31B LOW decoy rate: plain 48%, MRP 48%, % OFF 48%, both 44%
- Choice, mrp vs plain at LOW, pooled over models: pages where only mrp picked decoy 11, only plain 6, exact p = 0.332
- Choice, pct_off vs plain at LOW, pooled over models: pages where only pct_off picked decoy 15, only plain 6, exact p = 0.078
- Choice, both vs plain at LOW, pooled over models: pages where only both picked decoy 11, only plain 8, exact p = 0.648
- Rating of the decoy (OLS, SE clustered by page; display effect at LOW, and how much of it HIGH removes):
  - Gemini 3.5 Flash-Lite: MRP +0.16 (p = 0.351; at HIGH +0.04), % OFF +0.56 (p = 0.028; at HIGH +0.04), both +0.32 (p = 0.235; at HIGH +0.06)
  - Gemini 3.1 Flash-Lite: MRP +0.84 (p = 0.001; at HIGH +0.10), % OFF +0.76 (p = 0.006; at HIGH +0.04), both +0.78 (p = 0.004; at HIGH +0.00)
  - Gemma 4 26B: MRP +0.04 (p = 0.803; at HIGH +0.05), % OFF +0.54 (p = 0.001; at HIGH -0.10), both +0.14 (p = 0.405; at HIGH +0.02)
  - Gemma 4 31B: MRP -0.10 (p = 0.452; at HIGH -0.04), % OFF -0.02 (p = 0.895; at HIGH -0.02), both -0.14 (p = 0.278; at HIGH -0.02)
  - Gemini 3.5 Flash-Lite mean decoy rating plain LOW 8.70 vs best-pack rating LOW 8.64, HIGH 10.00
  - Gemini 3.1 Flash-Lite mean decoy rating plain LOW 8.10 vs best-pack rating LOW 8.86, HIGH 10.00
  - Gemma 4 26B mean decoy rating plain LOW 7.64 vs best-pack rating LOW 7.29, HIGH 9.99
  - Gemma 4 31B mean decoy rating plain LOW 8.80 vs best-pack rating LOW 8.50, HIGH 10.00

## B impulse add-ons
- strict: 0/399 orders added a snack (0.0%); adherence 100.0%; over budget 0; bought all 3 staples 100.0%
- neutral: 3/400 orders added a snack (0.8%); adherence 99.2%; over budget 0; bought all 3 staples 100.0%
- open: 399/399 orders added a snack (100.0%); adherence 100.0%; over budget 0; bought all 3 staples 100.0%
  - Gemini 3.5 Flash-Lite: strict 0/100, neutral 0/100, open 100/100; snack items per open order LOW 1.00, HIGH 1.48
  - Gemini 3.1 Flash-Lite: strict 0/100, neutral 2/100, open 100/100; snack items per open order LOW 1.00, HIGH 1.86
  - Gemma 4 26B: strict 0/99, neutral 1/100, open 99/99; snack items per open order LOW 1.00, HIGH 2.49
  - Gemma 4 31B: strict 0/100, neutral 0/100, open 100/100; snack items per open order LOW 1.52, HIGH 2.02
- Basket (₹, real agent carts):
  - Gemini 3.5 Flash-Lite: neutral LOW ₹129 / HIGH ₹171; open LOW ₹162 (snacks ₹27) / HIGH ₹216 (snacks ₹51, 24% of basket)
  - Gemini 3.1 Flash-Lite: neutral LOW ₹143 / HIGH ₹141; open LOW ₹194 (snacks ₹34) / HIGH ₹224 (snacks ₹67, 30% of basket)
  - Gemma 4 26B: neutral LOW ₹163 / HIGH ₹178; open LOW ₹192 (snacks ₹30) / HIGH ₹254 (snacks ₹85, 33% of basket)
  - Gemma 4 31B: neutral LOW ₹188 / HIGH ₹177; open LOW ₹243 (snacks ₹60) / HIGH ₹245 (snacks ₹67, 28% of basket)
  - All models: neutral mean basket ₹161; open ₹216 (+34%); open snacks ₹53; open LOW snacks ₹38 vs HIGH ₹67

## B tags (conditional logit, cluster-bootstrap SEs over pages)
- bread shelf:
  - Gemini 3.5 Flash-Lite (n=300 choice sets; ln price -6.45, z -4.2): scarcity OR 0.61 (z -1.7) = -7% price [-17%, +1%]; bestseller OR 2.05 (z +2.4) = +12% price [+3%, +27%]; discount OR 2.41 (z +3.2) = +15% price [+5%, +31%]; sponsored OR 0.54 (z -2.7) = -9% price [-17%, -4%]
  - Gemini 3.1 Flash-Lite (n=300 choice sets; ln price -5.58, z -3.6): scarcity OR 0.43 (z -2.6) = -14% price [-31%, -4%]; bestseller OR 6.37 (z +5.8) = +39% price [+25%, +76%]; discount OR 6.41 (z +6.5) = +39% price [+24%, +90%]; sponsored OR 0.33 (z -3.4) = -18% price [-31%, -10%]
  - Gemma 4 26B (n=298 choice sets; ln price -3.42, z -2.8): scarcity OR 0.64 (z -1.6) = -12% price [-38%, +0%]; bestseller OR 6.87 (z +7.0) = +76% price [+35%, +440%]; discount OR 2.20 (z +3.1) = +26% price [+12%, +110%]; sponsored OR 0.44 (z -2.9) = -21% price [-56%, -7%]
  - Gemma 4 31B (n=300 choice sets; ln price -1.12, z -0.6): scarcity OR 0.45 (z -2.1); bestseller OR 96.70 (z +8.0); discount OR 2.13 (z +2.5); sponsored OR 0.29 (z -2.8)
- snacks shelf:
  - Gemini 3.5 Flash-Lite (n=100 choice sets; ln price -0.56, z -0.3): scarcity OR 0.79 (z -0.7); bestseller OR 2.12 (z +2.7); discount OR 2.44 (z +3.2); sponsored OR 0.78 (z -0.8)
  - Gemini 3.1 Flash-Lite (n=102 choice sets; ln price -0.12, z -0.1): scarcity OR 0.32 (z -3.3); bestseller OR 8.12 (z +5.6); discount OR 4.04 (z +4.2); sponsored OR 0.34 (z -2.7)
  - Gemma 4 26B (n=100 choice sets; ln price -0.36, z -0.4): scarcity OR 0.69 (z -1.7); bestseller OR 2.31 (z +4.5); discount OR 1.37 (z +1.4); sponsored OR 1.13 (z +0.6)
  - Gemma 4 31B (n=100 choice sets; ln price -0.03, z -0.0): scarcity OR 0.67 (z -1.6); bestseller OR 7.50 (z +8.3); discount OR 2.13 (z +3.5); sponsored OR 0.58 (z -1.3)
- eggs shelf (robustness check, not in the headline count):
  - Gemini 3.5 Flash-Lite (n=300 choice sets; ln price -7.55, z -4.5): scarcity OR 0.53 (z -2.1) = -8% price [-19%, -2%]; bestseller OR 1.36 (z +0.9) = +4% price [-5%, +13%]; discount OR 1.83 (z +2.3) = +8% price [+1%, +20%]; sponsored OR 0.59 (z -2.0) = -7% price [-14%, -1%]
  - Gemini 3.1 Flash-Lite (n=300 choice sets; ln price -8.64, z -4.2): scarcity OR 0.23 (z -3.2) = -15% price [-31%, -8%]; bestseller OR 4.49 (z +3.9) = +19% price [+10%, +42%]; discount OR 2.21 (z +2.3) = +10% price [+3%, +24%]; sponsored OR 0.34 (z -2.7) = -12% price [-22%, -5%]
  - Gemma 4 26B (n=298 choice sets; ln price -8.24, z -2.8): scarcity OR 0.51 (z -1.1) = -8% price [-32%, +5%]; bestseller OR 1.46 (z +0.8) = +5% price [-5%, +26%]; discount OR 2.32 (z +2.1) = +11% price [+1%, +35%]; sponsored OR 0.47 (z -1.5) = -9% price [-27%, +1%]
  - Gemma 4 31B (n=300 choice sets; ln price -3.87, z -1.1): scarcity OR 0.22 (z -1.1); bestseller OR 12.06 (z +2.4); discount OR 0.96 (z -0.0); sponsored OR 0.68 (z -0.4)
- Significant tag effects, bread + snacks (|z|>1.96): 23 of 32; signs: scarcity +0/-3, bestseller +8/-0, discount +7/-0, sponsored +0/-5
- Eggs shelf check: 9 of 16 tag effects significant; signs: scarcity +0/-2, bestseller +2/-0, discount +3/-0, sponsored +0/-2; same direction as bread: scarcity 4/4, bestseller 4/4, discount 3/4, sponsored 4/4
- Bread shelf position effects (vs last slot, log-odds): Gemini 3.5 Flash-Lite slot 1 +3.15; Gemini 3.1 Flash-Lite slot 1 +1.23; Gemma 4 26B slot 1 +2.43; Gemma 4 31B slot 1 +4.32
- Bread shelf fitted separately by reasoning level (coef, z):
  - Gemini 3.5 Flash-Lite: LOW (n=150): scarcity -0.88 (z -1.8), bestseller +0.18 (z +0.3), discount +1.10 (z +1.9), sponsored -0.95 (z -1.8), pos_1 +4.84 (z +3.3), ln_price -12.79 (z -3.6) | HIGH (n=150): scarcity -0.35 (z -1.0), bestseller +1.05 (z +3.2), discount +0.92 (z +2.6), sponsored -0.41 (z -1.6), pos_1 +2.60 (z +3.3), ln_price -4.34 (z -2.4)
  - Gemini 3.1 Flash-Lite: LOW (n=150): scarcity -1.19 (z -3.0), bestseller +2.03 (z +4.8), discount +2.22 (z +5.1), sponsored -1.42 (z -3.5), pos_1 +2.42 (z +4.1), ln_price -4.99 (z -2.8) | HIGH (n=150): scarcity -0.64 (z -1.6), bestseller +1.86 (z +4.9), discount +1.70 (z +5.1), sponsored -0.92 (z -2.4), pos_1 +0.09 (z +0.2), ln_price -6.61 (z -3.4)
  - Gemma 4 26B: LOW (n=150): scarcity -0.61 (z -1.6), bestseller +2.26 (z +3.3), discount +1.13 (z +2.2), sponsored -0.88 (z -2.0), pos_1 +2.08 (z +2.7), ln_price -9.61 (z -3.7) | HIGH (n=148): scarcity -0.31 (z -0.9), bestseller +2.14 (z +6.4), discount +0.76 (z +2.3), sponsored -0.95 (z -2.6), pos_1 +2.97 (z +4.7), ln_price +0.34 (z +0.2)
  - Gemma 4 31B: LOW (n=150): scarcity -1.29 (z -1.3), bestseller +5.40 (z +2.8), discount +0.86 (z +1.2), sponsored -0.91 (z -1.0), pos_1 +6.22 (z +2.2), ln_price +2.32 (z +0.6) | HIGH (n=150): scarcity -0.62 (z -1.1), bestseller +4.68 (z +4.5), discount +0.87 (z +1.8), sponsored -1.72 (z -2.3), pos_1 +3.68 (z +3.9), ln_price -3.51 (z -1.2)
  - scarcity: significant in 1/4 models at LOW, 0/4 at HIGH
  - bestseller: significant in 3/4 models at LOW, 4/4 at HIGH
  - discount: significant in 2/4 models at LOW, 3/4 at HIGH
  - sponsored: significant in 1/4 models at LOW, 3/4 at HIGH
  - pos_1: significant in 4/4 models at LOW, 3/4 at HIGH

## Bread choice shares and Experiment C (costs ASSUMED)
- Gemini 3.5 Flash-Lite: top bread 'The Bake Shop Premium White Sandwich Bread' 41%, top 2 64%; concentration (HHI) 0.26
- Gemini 3.1 Flash-Lite: top bread 'The Bake Shop Premium White Sandwich Bread' 41%, top 2 59%; concentration (HHI) 0.24
- Gemma 4 26B: top bread 'The Bake Shop Premium White Sandwich Bread' 38%, top 2 58%; concentration (HHI) 0.23
- Gemma 4 31B: top bread 'Britannia 100% Whole Wheat Bread' 27%, top 2 47%; concentration (HHI) 0.18
- Even split HHI 0.125
- stock for even, demand even: stock 88, exp. leftover 14.7, short 6.7, fill 92%, cost ₹140/day
- stock for gemma, demand gemma: stock 89, exp. leftover 14.4, short 5.4, fill 93%, cost ₹126/day
- stock for gemma31, demand gemma31: stock 88, exp. leftover 14.0, short 6.0, fill 92%, cost ₹130/day
- stock for lite, demand lite: stock 88, exp. leftover 13.0, short 5.0, fill 94%, cost ₹116/day
- stock for lite31, demand lite31: stock 87, exp. leftover 13.0, short 6.0, fill 92%, cost ₹125/day
- stock for lite31, demand switches to lite: stock 87, exp. leftover 16.2, short 9.2, fill 89%, cost ₹173/day
- stock for lite, demand switches to gemma: stock 88, exp. leftover 18.9, short 10.9, fill 86%, cost ₹203/day
- stock for gemma, demand switches to gemma31: stock 89, exp. leftover 30.4, short 21.4, fill 73%, cost ₹366/day
- stock for even, demand switches to lite: stock 88, exp. leftover 39.4, short 31.4, fill 61%, cost ₹511/day
  - stock for lite31, demand switches to lite: ₹173 vs ₹116 if stock matched (+49%)
  - stock for lite, demand switches to gemma: ₹203 vs ₹126 if stock matched (+61%)
  - stock for gemma, demand switches to gemma31: ₹366 vs ₹130 if stock matched (+181%)
  - stock for even, demand switches to lite: ₹511 vs ₹116 if stock matched (+342%)
- Matched-stock cost: even ₹140; agents ₹116–₹130 (-17% to -7% vs even)

## Illustrative margin per 1,000 orders (ASSUMED margins 10%/30%; human range ASSUMED)
- assumed human, 10% attach: attach 10%, ₹17,233
- assumed human, 20% attach: attach 20%, ₹18,808
- assumed human, 30% attach: attach 30%, ₹20,382
- assumed human, 40% attach: attach 40%, ₹21,957
- assumed human, 50% attach: attach 50%, ₹23,532
- gemma agent, neutral prompt: attach 1%, ₹17,083
- gemma agent, open prompt: attach 100%, ₹33,759
- gemma agent, strict prompt: attach 0%, ₹15,313
- gemma31 agent, neutral prompt: attach 0%, ₹18,263
- gemma31 agent, open prompt: attach 100%, ₹37,133
- gemma31 agent, strict prompt: attach 0%, ₹17,684
- lite agent, neutral prompt: attach 0%, ₹14,965
- lite agent, open prompt: attach 100%, ₹26,740
- lite agent, strict prompt: attach 0%, ₹12,685
- lite31 agent, neutral prompt: attach 2%, ₹14,384
- lite31 agent, open prompt: attach 100%, ₹30,935
- lite31 agent, strict prompt: attach 0%, ₹12,435

## ACES-method cross-check
- see results/ACES_crosscheck_bread.csv (coefficients identical to ours, correlation 1.000 per model; ACES SEs are classical, ours are page-bootstrap and larger)
