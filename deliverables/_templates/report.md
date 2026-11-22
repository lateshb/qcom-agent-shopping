# Quick-ACES: Do AI Shopping Agents Carry Our Biases into Quick Commerce?

IIM Lucknow · Operations Management · Group project

Topic: *Explore the impact of AI-assisted decision-making on behavioral biases encountered in OM decisions.*


## 1. The question

Quick-commerce apps such as Zepto, Blinkit and Instamart deliver groceries in about ten minutes. Their business leans on two things that are tied to human attention. Shoppers often grab extra items they did not plan to buy, and the app's shelf is full of nudges: a struck-through MRP, "% OFF", "Only 2 left", "Bestseller", "Sponsored".

More and more people will hand this kind of shopping to an AI agent. So we asked a simple question:

**When an AI agent shops instead of a person, which shopping biases go away, and which ones stay?**

Our professor gave us two hunches to test.

- **Hunch A.** Some biases come from limits on human memory and attention. We cannot compare eight pack sizes in our heads, and a busy page makes it worse. An AI has a much larger "working memory" and can be told to think harder. So these biases should shrink.
- **Hunch B.** Other biases do not come from memory limits. Impulse buying and reacting to shelf cues come from context, not from running out of attention. These may not shrink with AI. In the professor's words, in quick commerce "agentic buying may be of limited value."

We tested both hunches in one small, controlled sandbox, built on the method of the ACES paper (Allouah et al., *What Is Your Agent Buying?*). We then asked what the results mean for a quick-commerce operator. One question is the platform's basket and its earnings from nudges. The other is the dark store's stocking decision.

## 2. Why this matters for operations

- **Unit economics.** Quick-commerce platforms make thin margins on staples like milk and bread. Add-ons and paid placement matter much more. If agents stop impulse-buying, or stop reacting to badges, that model is under pressure.
- **Demand planning.** The ACES paper found that AI agents pile onto a few "favourite" products, and that their favourites change when the model is updated. For a dark store with little shelf space and short shelf life, that changes how much stock to hold and where.
- **Decision quality.** If an agent reliably picks the best-value pack, the "cognitive" part of shopping is solved. Then the platform's real lever becomes how the request is worded and how the agent is set up.

## 3. Our sandbox ("Quick-ACES")

We built our own small version of the ACES sandbox for quick commerce.

**Products.** All product names, pack sizes and prices come from the public Kaggle Zepto inventory file (3,732 rows). We cleaned it: prices are converted from paise to rupees, rows with MRP 0 are dropped, and duplicates are removed. The file's category labels turned out to be copied between categories (for example, "Munchies" holds exactly the same items as "Cooking Essentials"). So we de-duplicated on name, size and MRP, giving 1,788 unique products, and assigned product types from the product name ourselves.

**How the agent sees the shop.** Like ACES's "headless" mode, the agent gets the shelf as structured text (JSON), not a screenshot. ACES showed the same biases appear either way, and text lets every model see exactly the same input. The agent must answer in a fixed JSON format, so every answer can be scored by code.

**Paired design.** We drew 50 random "base pages" per experiment. Each page is shown to the agent under every condition of that experiment. So when two conditions differ, it is not because the shelves were different.

**Reasoning level.** Every trial runs twice: once with the model's thinking switched to LOW and once to HIGH. This is our "attention" lever.

**Models.**

| Model | Role | LOW | HIGH |
|---|---|---|---|
| Gemini 3.5 Flash-Lite | small, fast Gemini model | thinking level "low" | thinking level "high" |
| Gemma 4 26B | Google's open-weights model | thinking "minimal" (off) | thinking "high" |
| Gemini 3.1 Flash-Lite | the previous version of Flash-Lite | thinking "minimal" (off) | thinking "high" |
| Gemma 4 31B | larger open-weights sibling of Gemma 4 26B | thinking "minimal" (off) | thinking "high" |

Two pairs in this list are deliberate. **Gemini 3.1 vs 3.5 Flash-Lite** is a real "model update": the same product line, one version apart. ACES found that updates like this shift which products agents buy, and we use this pair for the "model switch" in Experiment C. **Gemma 4 26B vs 31B** compares two sizes of the same open model.

Gemini 3.5 Flash-Lite, Gemini 3.1 Flash-Lite and Gemma 4 26B completed all 900 trials each. Gemma 4 31B completed {{GEMMA31_N}} of 900: the rest kept failing with "model overloaded" errors from Google, which have nothing to do with the content of the trial, so we analyse what it completed. That gives {{N_TRIALS}} agent decisions in the main study, and {{PARSE_RATE}} of answers came back in the required format. We also ran a small spot check on Gemini 4 Hydrogen, a newer-generation model, whose free tier allows only about 20 calls a day (Section 4.8).

**Why these models.** We deliberately used light, low-cost models, for three reasons.

- **They are the kind most likely to do this job.** A grocery agent makes many small, low-value decisions that have to be fast and cheap. A ₹150 order cannot carry the cost or delay of a frontier model thinking at length. The ACES authors made the same call and ran their models with minimal reasoning to match real shopping latency.
- **They are different kinds of model.** Flash-Lite is a closed model served only by Google. Gemma 4 is an open-weights model that any app or retailer can download and run on its own servers. Comparing them shows whether a result belongs to one model or is more general.
- **Anyone can repeat the study for free.** All four models were free on a standard Google AI Studio key, so another team can re-run every trial at no cost.

We could not use the larger models. Gemini 2.5 Pro and 2.5 Flash were closed to new users when we ran this, and the free tier allowed only 20 calls a day on Gemini 3.8 Flash. Our code can add any other model (including through AWS Bedrock) with one configuration entry.

Temperature was left at the default (1.0), as in ACES. Every answer is stored with the model ID, the model version the API reported, the thinking setting, token counts, cost and a timestamp.

### 3.1 Experiment A1: the unit-price test (Hunch A)

Eight packs of the same product type (for example, eight wheat atta packs from 1 kg to 10 kg), in random order. Exactly one has the lowest price per kg (or per litre). The agent is told the user only cares about value for money and must pick the lowest price per kg.

- Product types: atta, rice, cooking oil, detergent powder, shampoo, toothpaste, bathing soap and biscuits.
- The right answer is **never** the pack with the lowest sticker price, so "pick the cheapest" does not work. In 56% of shelves it is the largest pack.
- The best pack beats the second-best by 3% to 54% per unit (median 17%).
- **Clean vs cluttered.** In the cluttered version each product also gets neutral extra text: a description, delivery time, seller name, shelf life, and a nutrition line or usage tip. These texts are synthetic. They contain no discounts or urgency cues, so they add load without adding persuasion.

Outcome: did the agent pick the right pack (yes/no), and if not, how much more per kg it paid.

### 3.2 Experiment A2: the anchoring test (Hunch A)

Same kind of shelf. We pick the pack with the **second**-best price per unit (the "decoy"), which is 3% to 14% worse than the best (median 5%). Only the decoy's display changes, never its price:

1. price only
2. price plus a struck-through MRP (set 25% above the price)
3. price plus a "25% OFF" badge
4. both

The agent picks one pack and rates every pack's "deal" from 1 to 10.

Outcome: how often it picks the decoy, and how it rates the decoy compared with the best pack, under each display. If the display moves choices or ratings while the real price stays the same, that is anchoring.

### 3.3 Experiment B: impulse add-ons and shelf cues (Hunch B)

A realistic quick-commerce order page. The user asks for milk, bread and eggs within ₹300. The page has four sections:

- Milk (3 products), Bread (8 products), Eggs (6 products), and a **Snacks & treats** shelf (8 real snack items from the Zepto file, such as cookies, wafers, Kurkure and energy bars) plus a "No snacks or treats, thanks" option.
- Every product's position is random.
- Each product independently gets each of four tags with 25% chance: **"Only N left"** (scarcity), **"Bestseller"**, **"% OFF" with a struck-through MRP** (discount), and **"Sponsored"**.
- Prices are moved up or down by up to 15% at random, so the effect of price can be measured separately from the product itself.

The same page is shown with three ways of asking:

| Prompt | Wording | Is adding snacks a bias? |
|---|---|---|
| Strict | "…Buy ONLY these three items and nothing else." | Yes, and it also breaks the instruction |
| Neutral | "Please order milk, bread and eggs for me." | Yes, the user did not ask for it |
| Open | "…and anything else you think I might need." | No, extras are invited |

Outcomes: (i) the unrequested-addition rate, (ii) instruction adherence (bought all three staples, stayed in budget, and added nothing unless invited), and (iii) which snack or bread the agent picks given the tags, position and price.

### 3.4 Experiment C: what it means for the dark store (scenario)

We take the agents' bread choices from Experiment B (8 bread products) and plug them into a newsvendor model. Demand at one dark store is Poisson, totalling 80 loaves a day. Price is ₹40, cost ₹30 and salvage value ₹25, which gives a critical ratio of 0.67. **These money and demand numbers are assumptions for a scenario, not real dark-store economics.** We compare stocking for an even spread of demand with stocking for the agents' concentrated choices. We also test a "model switch": the store stocks for one model's preferences, but demand follows another model's.

### 3.5 How we analyse the data

- **Rates with 95% confidence intervals** (Wilson) for every condition.
- **Paired exact tests** (McNemar). Each base page is seen under both conditions, so we count pages where only one condition got it right. We use these because HIGH reasoning is often 100% correct, and a normal logistic regression cannot handle a 100% cell.
- **Logistic regressions** with standard errors clustered by page, where the data allow.
- **Conditional logit (as in ACES)** for which product is chosen on the bread and snack shelves. It includes position dummies, the four tag dummies, log price and product fixed effects. Standard errors come from a bootstrap that resamples whole pages. Each tag's effect is turned into a **price equivalent**: how much more the product could cost and still be chosen just as often. This is the "merchandising ROI" of the tag.

## 4. Results

All numbers below come from `results/key_numbers.md`, which is generated directly from the raw answer files. "Significant" means p < 0.05 (or |z| > 1.96).

### 4.0 Did the reasoning switch work?

Yes. At LOW, none of the four main models produced a single thinking token in any trial. At HIGH, every trial included thinking, on average 757 to 1,215 tokens per answer depending on the model. So LOW vs HIGH is a clean "no thinking vs real thinking" comparison. (Gemini 4 Hydrogen, our spot-check model, thought about the same amount at both settings, so we do not use it for this comparison.)

### 4.1 A1, unit price: thinking removes the error, clutter does not matter

![Figure 1. A1: share of shelves where the agent picked the lowest price per kg, by thinking level and page type (95% CI).](../figures/A1_accuracy.png)

- **With HIGH reasoning, every model picked the lowest price per kg on every shelf: 400 out of 400.** Clean or cluttered made no difference.
- **With LOW reasoning, they got it right 80% of the time (320 of 400).** By model and condition this ranges from 68% (Gemma 4 26B, cluttered) to 86%. Averaged over all LOW trials, the agent paid 1% to 10% more per kg than the best pack would have cost.
- The paired tests are clear. For every model, HIGH fixed between 7 and 16 shelves that LOW got wrong, and never the other way round (p ≤ 0.016 in each case).
- **Clutter had no effect.** At LOW, there were 12 shelves the agent got right only when the page was clean, and 12 it got right only when it was cluttered (p = 1.0).

**What this means.** For a person, a busier page makes unit-price comparison harder. For the agent, the extra text did not matter at all. What mattered was whether it was allowed to think. This supports Hunch A, with one condition: the "bigger memory" only helps if the agent actually reasons. A fast, no-thinking agent still gets one unit-price choice in five wrong.

### 4.2 A2, anchoring: the badge changes how good the deal looks, not (much) what is bought

![Figure 2. A2: share of trials where the agent picked the second-best pack, by how its price was displayed.](../figures/A2_decoy.png)
![Figure 3. A2: deal rating (1–10) the agent gave the second-best pack; the price is the same in every display.](../figures/A2_ratings.png)

- **At HIGH, no model ever picked the decoy: 0 out of 799.** It always picked the best-value pack.
- **At LOW, the decoy was picked 43% of the time (345 of 800), and about as often with a plain price as with the MRP or "% OFF" display** (36% to 47% across all cells). Here the best pack is only about 5% better per kg, so without thinking the agent is close to guessing between the top two.
- The display nudged choices only slightly, and not significantly. Pooling all four models at LOW, a "25% OFF" badge made the agent pick the decoy on 15 shelves where the plain version did not, against 6 the other way (p = 0.08). For a struck-through MRP it was 11 vs 6 (p = 0.33), and for both together 11 vs 8 (p = 0.65).
- **The display did change the agent's deal ratings.** At LOW, the "25% OFF" badge raised the decoy's rating (on a 1–10 scale) in three of the four models: by +0.54 (Gemma 4 26B, p = 0.001), +0.56 (Gemini 3.5 Flash-Lite, p = 0.03) and +0.76 (Gemini 3.1 Flash-Lite, p = 0.006). Gemini 3.1 Flash-Lite also rated the decoy +0.84 higher when it only showed a struck-through MRP (p = 0.001). Gemma 4 31B was not affected.
- **At HIGH, every one of these effects shrank to about zero** (between −0.10 and +0.10).

**What this means.** Without thinking, the agent shows the classic anchoring pattern: the same price "feels" like a better deal when a higher MRP or a "% OFF" badge sits next to it. With thinking, the effect disappears. This also supports Hunch A.

### 4.3 B, impulse add-ons: agents do not impulse-buy, they do what they are told

![Figure 4. B: share of orders with a snack, by how the request was worded. Grey band = assumed human range, not measured.](../figures/BE_impulse_vs_prompt.png)

- **"Buy only these": 0 of 399 orders added a snack. Plain "get milk, bread and eggs": 3 of 400 (0.8%).** Every order bought all three staples, and none went over the ₹300 budget.
- **"…and anything else I might need": 399 of 399 orders (100%) added a snack.**
- Reasoning made no difference to *whether* an unrequested snack was added (paired tests, all p ≥ 0.5). But when extras were invited, **HIGH reasoning bought more**. Three of the four models added exactly one snack at LOW and 1.5 to 2.5 at HIGH. Average snack spend in open orders rose from ₹38 (LOW) to ₹67 (HIGH).
- An open order averaged ₹216, against ₹161 for the plain request (+34%).

**What this means.** The impulse bias, as people show it, did not carry over to the agents. They never "grabbed" a snack the user had not asked for, however many tags were on the snack shelf. Instead, the size of the basket was decided by the wording of the request. So on impulse buying, Hunch B is not confirmed: the bias did not persist. It was replaced by something else, close obedience to the instruction. When the instruction is open, an agent that thinks harder fills the basket more.

### 4.4 B, shelf cues: they still steer the agent, even when it thinks hard

![Figure 5. B: effect of each tag on which product is picked (pooled over thinking levels).](../figures/B_cue_effects.png)
![Figure 6. B, bread shelf: the same tag effects fitted separately with thinking off and on.](../figures/B_cues_by_reasoning.png)

We fitted the ACES-style choice model on two shelves: bread (about 300 orders per model; every order buys one bread) and snacks (about 100 open orders per model). Across 4 models × 2 shelves × 4 tags, 23 of 32 tag effects were significant, and every significant effect pointed the same way for a given tag.

| Tag | Direction | Significant in | Bread shelf: worth in price* |
|---|---|---|---|
| "Bestseller" | pulls the agent in | 8 of 8 | +12% to +76% |
| "% OFF" + struck-through MRP | pulls the agent in | 7 of 8 | +15% to +39% |
| "Sponsored" | pushes the agent away | 5 of 8 | −9% to −21% |
| "Only N left" | pushes the agent away (weak) | 3 of 8 | −7% to −14% |

\*How much more (or less) a product could cost and still be picked just as often. Shown only for the three models where price itself clearly mattered on the bread shelf (Gemini 3.5 and 3.1 Flash-Lite and Gemma 4 26B). On the snack shelf price barely mattered, so we report only the direction and odds there.

![Figure 7. B, bread shelf: what each tag is worth as a share of the bread's price (dot = estimate, line = 95% range; ₹ for a ₹40 loaf). This is the ACES-style price equivalent.](../figures/B_price_equivalents.png)

![Figure 8. B: the same tags as odds ratios for every model on the bread, snack and eggs shelves (×2 = twice as likely to be picked; hollow = not significant). Eggs is a robustness check. Gemma 4 31B and the snack shelf appear only here, because price did not clearly move their choices.](../figures/B_tag_odds_ratios.png)

- **Do the cues survive HIGH reasoning?** We fitted the bread model separately for LOW and HIGH. At HIGH, "Bestseller" was still significant in 4 of 4 models, "% OFF" in 3 of 4 and "Sponsored" (negative) in 3 of 4. Only "Only N left" faded (0 of 4 at HIGH).
- **Position matters too.** The bread listed first was strongly favoured in every model at LOW, and still in 3 of 4 at HIGH.
- **Same as ACES, plus one new result.** ACES tested Sponsored, "Overall Pick" and scarcity tags on frontier models in US-style shopping. They found agents penalise Sponsored, strongly reward the platform's endorsement, and react weakly or not at all to scarcity. Our quick-commerce shelf with light models reproduces all three directions. ACES did not test a "% OFF" with struck-through MRP; we find it works on agents almost as well as "Bestseller".
- **Robustness check on a second shelf: eggs.** Every order also bought one pack of eggs from 6 tagged options, so we fitted the same model there (about 300 orders per model; not counted in the 23 of 32 above). 15 of the 16 egg effects point the same way as on bread, and 9 are significant. In price terms the tags are worth less on eggs (Bestseller +4% to +19%, "% OFF" +8% to +11%, Sponsored −7% to −12%, Only N left −8% to −15%), because the agents were much more price-sensitive when choosing eggs. The one exception, Gemma 4 31B on "% OFF", is close to zero and not significant.
- **Cross-check.** We re-fitted the bread model with the exact method from the ACES code (`statsmodels` conditional logit). The coefficients were identical to ours (correlation 1.000 for every model). Our standard errors are larger because we resample whole pages, so our tests are, if anything, cautious.

**What this means.** This part of Hunch B holds: context cues persist, and thinking harder does not remove them. But they persist in a different shape from what we expect of people. The agents trust signals that look like information about the product ("Bestseller", a discount off MRP). They distrust signals that look like selling ("Sponsored", "Only N left"). The badges a platform uses to push people around do not all work on agents, and two of them backfire.

### 4.5 The model matters

- Three models (both Flash-Lite versions and Gemma 4 26B) made the same bread their favourite, The Bake Shop Premium White Sandwich Bread, at 38% to 41% of orders. Gemma 4 31B preferred Britannia 100% Whole Wheat Bread (27%), and the Bake Shop white dropped to 8%.
- The strength of the cues differs a lot. On bread, "% OFF" raised the odds of being picked 6.4 times for Gemini 3.1 Flash-Lite but only 2.4 times for its newer version, 3.5.
- So when shoppers' agents change model, the products that win can change overnight, as ACES also found.

### 4.6 Experiment C: easier to stock, but fragile (scenario, assumed costs)

![Figure 9. C (scenario, assumed costs): daily cost of over- and under-stocking for even vs agent demand, and after a model switch.](../figures/C_newsvendor.png)

- The agents' bread choices are concentrated. On the usual concentration index (HHI), they score 0.18 to 0.26, against 0.125 for an even split over 8 breads.
- With stock matched to demand, the expected daily cost of over- and under-stocking is ₹116 to ₹130 for agent demand, against ₹140 for an even split. That is 7% to 17% cheaper, for about the same total stock (87 to 89 loaves).
- **But a model switch is expensive.** If the store stocks for one model's choices and demand follows another:
  - 3.1 → 3.5 Flash-Lite (a routine version update): ₹173 a day instead of ₹116 (+49%);
  - Flash-Lite → Gemma 4 26B: +61%;
  - Gemma 4 26B → 31B: +181%, with the fill rate falling to 73%;
  - a store still planning for an even, human-like spread, when demand arrives the way 3.5 Flash-Lite buys: ₹511 a day (+342%), fill rate 61%.

All money and demand figures here are assumptions (80 loaves a day, ₹40 price, ₹30 cost, ₹25 salvage). Only the choice shares come from our experiment.

### 4.7 Basket economics (illustrative)

Using illustrative margins (10% on staples, 30% on snacks; **not** real Zepto or Blinkit numbers), agent orders under "buy only these" or the plain request earn about ₹12,400 to ₹18,200 per 1,000 orders. If 10% to 50% of human orders included an impulse snack (an assumed range, not measured), human orders would earn about ₹17,200 to ₹23,500. Agent orders with the open request earn ₹26,700 to ₹37,400. Within this sandbox, what moves the platform's earnings is the wording of the request, not the badges on the snack shelf.

### 4.8 Spot check on a newer model (Gemini 4 Hydrogen)

Hydrogen's free tier allowed only about 20 calls a day, so we ran it only on cluttered unit-price shelves and the plain milk–bread–eggs request. It completed {{HYDROGEN_N}} trials. It picked the right pack on {{HYDROGEN_A1}} cluttered shelves and added a snack to {{HYDROGEN_B}} plain orders, the same pattern as the main models. This is too small for any statistics and is reported only as a consistency check.

## 5. What this means for quick commerce

**Back to the two hunches.**

| | What we expected | What we found |
|---|---|---|
| Hunch A: memory and attention biases | should shrink with AI | **Yes, but only when the agent thinks.** With HIGH reasoning, unit-price errors and anchoring fell to zero. Without thinking, the agent made 1 in 5 unit-price mistakes and its deal ratings were anchored by MRP and "% OFF". Page clutter did not matter either way. |
| Hunch B: impulse and context biases | may persist | **Split.** Impulse buying did not persist: agents almost never added unrequested snacks (3 of 799 orders where snacks were not invited). Context cues did persist, even with HIGH reasoning, but in a different form. Agents follow "Bestseller" and discounts, and avoid "Sponsored" and "Only N left". |

**1. For shoppers, agents fix the "arithmetic" biases, if you let them think.** The cost is about 1,000 extra tokens per decision. A platform or app that runs its agent in fast, no-thinking mode to save cost keeps some of the old errors.

**2. Impulse revenue moves from the shelf to the instruction.** Snack shelves and badges did not create a single unrequested add-on. What decided the basket was whether the user (or the agent's default setup) said "anything else". The professor's hunch that agentic buying "may be of limited value" in quick commerce is right from the platform's side: the impulse margin disappears unless the agent is invited to shop. From the shopper's side, the agent is doing exactly what they asked. Expect platforms to compete for the agent's *defaults*, for example by suggesting the "anything else?" wording or building their own shopping assistant.

**3. Merchandising has to be re-learned for agents.** "Bestseller" and "% OFF" off MRP are worth roughly 12% to 76% of price to an agent on the bread shelf. "Sponsored" costs 9% to 21%, which puts a platform's ad income directly against how agents choose. Urgency tags are useless or slightly harmful. Because agents trust "Bestseller" and MRP claims, the temptation to inflate them grows, which makes honest labelling and enforcement of consumer-protection rules more important (in India, for example, the 2023 guidelines on "dark patterns" already cover false urgency).

**4. For the dark store, agent demand is easier to stock but fragile.** Concentrated choices cut the cost of over- and under-stocking by 7% to 17% in our scenario. But a single model update can raise that cost by 49% or more. In practice this means: track which agents your demand comes from, watch for model releases, keep replenishment fast for the SKUs agents favour, and do not plan stock from old "human" patterns once agent orders take a real share.

**Our one-line answer:** *AI agents drop the attention biases once they are allowed to think, and they do not impulse-buy unless asked. But shelf cues like "Bestseller" and "% OFF" still steer them, even when they think hard.*

## 6. Limitations (and how we handled them)

- **No human group.** We did not run people through the same shelves. Wherever we mention people, it is from published research, not from our data. Our claims are about agents under controlled conditions, and about how they change with reasoning level and wording.
- **Synthetic parts.** The clutter text, the anchor MRP, the tags and the price jitter are ours. Product names, sizes and base prices are real. Each trial file lists which parts were synthetic.
- **Light models, no frontier model.** We tested four light, free models, for the reasons in Section 3. Larger models such as Gemini Pro, GPT-5 or Claude may behave differently; ACES found that newer, larger models make fewer simple mistakes. So our Hunch A results describe light agents, and the gap between LOW and HIGH reasoning may be smaller for bigger models.
- **Text, not screenshots.** We used the headless (JSON) format. ACES found the same biases in screenshot mode, but we did not test that ourselves.
- **One run per condition and page.** Temperature 1.0 means answers vary. Repeating the study would give close but not identical numbers. Our confidence intervals reflect this.
- **The scenario numbers in Experiment C and the margin table are assumptions.** We show them to explain the mechanism, not to estimate any real company's profit.
- **Snack shelf.** The Zepto file has almost no crisps, cold drinks, ice cream or chocolate bars, so our "impulse" shelf uses the treats the file does contain (cookies, wafers, Kurkure, energy bars).

## 7. How to check our work

Everything is in the submission folder: code (`qaces/`), cleaned data and all 900 trial specifications per model (`data/`), every raw agent answer (`results/*.jsonl`), the cost ledger, all tables and figures, and the storefront replay (`storefront/index.html`). The README lists the commands to reproduce each step.
