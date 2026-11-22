# Q&A prep: Session 20 (10 minutes, no slides)

How to use this: each answer is short enough to say in about 30 seconds. Lead with the plain answer, then one fact. If you don't know, say what we would do to find out.

## Our one-line answer

AI agents drop the attention biases once they are allowed to think, and they don't impulse-buy unless asked. But shelf cues like "Bestseller" and "% OFF" still steer them, even when they think hard.

## Design and validity

**Q: Why should we believe an AI's choice on a fake shelf says anything about real shopping?**
The shelf isn't fake in content. Product names, sizes and prices are from the real Zepto file. What we control is the layout and the tags, which is the point: it's an experiment, like ACES. We can change one thing at a time and see what moves the agent. The real world can't give you that.

**Q: You used text (JSON), not screenshots. Isn't that unrealistic?**
The ACES paper ran both and found the same biases in text and screenshot mode. Text also means every model sees exactly the same input, and agents that shop through APIs see text anyway. We say clearly that we did not re-test screenshot mode ourselves.

**Q: You have no human group. How can you talk about "biases"?**
Two ways. In Experiment A there is a correct answer (the lowest price per kg), so a wrong pick is an error whether or not a human also makes it. In Experiment B, the bias is measured against the instruction: the user asked for milk, bread and eggs, so an extra snack is unrequested by definition. We never present human numbers as our data. Where we mention people, it is from published research.

**Q: Isn't the "human" range in your margin chart made up?**
Yes, and we label it that way. We show a range of assumed attach rates (10% to 50%) precisely because we don't have one real number. The agent side of that chart is measured. The human side is a "what if".

**Q: How did you make sure it was the display, not the shelf, that changed the answer?**
Paired design. Each of the 50 base pages is shown under every condition. So for A2, the same shelf with the same prices is seen four times, and only the decoy's display changes. Our tests compare each page with itself.

**Q: Why these thresholds, such as a 25% anchor and tags switched on 25% of the time?**
A 25% MRP gap is a common, believable discount on a quick-commerce shelf. Switching each tag on independently with 25% chance means tags are uncorrelated with each other, with position and with price. That is what lets the choice model separate their effects, as in ACES.

**Q: Are 50 pages per condition enough?**
For the big effects (prompt wording, reasoning level), yes: the confidence intervals are tight and the paired tests are clear. For the smaller tag effects the intervals are wider, and we say so. Even so, 22 of the 32 tag effects we estimated were significant, and every significant effect of a given tag pointed the same way across models.

**Q: Temperature 1.0? Doesn't randomness ruin it?**
It's the default that real agents run at, and ACES used it too. Randomness is why we run many pages and report intervals. Setting temperature to 0 would hide the variation real users would see.

## Results and interpretation

**Q: So does more reasoning remove biases?**
For the attention biases, yes, completely. With thinking on, every model picked the lowest price per kg on all 400 shelves and never fell for the decoy (0 of 799). With thinking off, 1 in 5 unit-price picks were wrong. But reasoning did not remove the shelf-cue effects: "Bestseller" was still significant in all 4 models at HIGH.

**Q: Did the MRP or "% OFF" display fool the agent?**
It changed how good the deal looked more than what was bought. With thinking off, a "25% OFF" badge raised the decoy's deal rating by about half a point out of 10 in three of four models, with the same price. Its effect on choice was small and not significant (15 shelves vs 6, p = 0.08). With thinking on, both effects were zero.

**Q: Do AI agents impulse-buy?**
No. Asked to "buy only these", they added a snack in 0 of 399 orders; with a plain request, 3 of 400. But when the user said "and anything else I might need", 100% of orders added snacks, and with thinking on they added more (about ₹67 of snacks vs ₹38). The impulse moved from the shelf to the instruction.

**Q: Which tags matter to an AI buyer?**
"Bestseller" and "% OFF" with a struck-through MRP pull the agent in. On bread they're worth roughly 12% to 76% and 15% to 39% of price. "Sponsored" pushes it away, worth about −9% to −21%, and "Only 2 left" slightly pushes it away. Agents trust what looks like product information and distrust what looks like selling.

**Q: How did you turn a tag into a rupee value?**

Same way as the ACES paper. The choice model gives one number for how much a tag pulls the agent and one for how much a higher price pushes it away. Dividing the two tells us how much more a tagged bread could cost and still be picked as often. A "Bestseller" bread could cost 12% to 76% more; on a ₹40 loaf that is about ₹5 to ₹30. The lines on the chart are 95% ranges from re-sampling whole pages.

**Q: Why is there no rupee value for Gemma 4 31B or for snacks?**

Because there, price did not clearly change what the agent picked. If price has almost no effect, dividing by it gives a huge, meaningless number. So we only give a rupee value where price clearly mattered, and show odds ratios for the rest: for example, Gemma 4 31B was about 97 times more likely to pick a "Bestseller" bread. We chose not to force a number.

**Q: Is this just about bread? Did you check another product?**

Yes. Every order also bought eggs, with the same random tags on 6 options, so we ran the same model there as a check. 15 of the 16 egg effects point the same way as on bread: Bestseller and "% OFF" pull in, Sponsored and "Only N left" push away. The effects are smaller in price terms on eggs because the agents watched the egg price much more closely. Milk had only 3 options, too few to test.

**Q: Why would an agent avoid "Sponsored"?**
We can only describe it, not prove why. A likely reason is that these models are trained to be helpful to the user, and "Sponsored" signals that someone paid for the spot rather than that the product is good. ACES found the same with frontier models (Claude Sonnet 4, GPT-4.1 and Gemini 2.5 Flash): Sponsored was penalised in all three, while the platform's "Overall Pick" badge was strongly rewarded. For a platform this matters, because paid placement is a big source of income.

**Q: Isn't 100% add-ons under "anything else" obvious?**
That it goes up, yes. The interesting part is the contrast. Under the plain request it was 3 in 392, even with "Only 2 left" and "Bestseller" tags on the snacks. So the shelf alone does almost nothing, and the wording does almost everything. Also, with thinking on, the open baskets got bigger, about ₹67 of snacks instead of ₹38.

**Q: Why is HIGH reasoning at 100%? Is the task too easy?**
For a model that thinks, yes, and that is the finding. The same shelves fooled the same models 20% of the time with thinking off, and 43% in the close-call anchoring test. So the task isn't trivial; the thinking is what makes it easy.

**Q: Is that causal?**
Yes, within the sandbox. Tags, positions and prices were assigned at random, independently of each other, so a difference in choice can only come from what we changed. What it does not tell you is how big the effect would be on a real app with real images and reviews.

**Q: Your results depend on the model. Isn't that a weakness?**
It's one of the findings. ACES showed that model updates move demand around. We see differences between models too. Three models made the same bread their favourite (38–41% of orders), but Gemma 4 31B preferred a different one. The size of a tag's effect also differs: "% OFF" raised the odds of being picked 6.4× for Gemini 3.1 Flash-Lite and 2.4× for its newer version. For an operator, that means agent demand can shift overnight when a model is updated. That's Experiment C.

## Operations link

**Q: What's the OM point of all this?**
Two things. First, the basket: if agents only add extras when invited, impulse revenue depends on how the request is worded and how the agent is set up, not on shelf nudges. Second, stocking: agents concentrate choices, which changes how much safety stock a dark store needs, and a model update can strand that stock. In our scenario, stocking for agent demand cost 7% to 17% less per day than for an even spread. But a routine model update (Flash-Lite 3.1 to 3.5) raised the daily mismatch cost by 49%, and a switch between Gemma sizes by 181%.

**Q: Where did the costs in the newsvendor come from?**
They are assumptions for a scenario: bread at ₹40, cost ₹30, salvage ₹25, 80 loaves a day. We say so on the chart. The point is the mechanism (concentration vs a switch shock), not a profit estimate for any company.

**Q: Why not use real Zepto margins?**
They aren't public, and the dataset doesn't have them. Inventing them and calling them real would be wrong, so we label every assumed number.

## Scope and choices

**Q: Why not Gemini Pro, GPT or Claude?**
On purpose, we used light models, because that's what a grocery agent is most likely to run on. Each order is small and has to be fast and cheap, and ACES also used minimal reasoning for that reason. We used two closed Gemini Flash-Lite versions (3.1 and 3.5, a real model update) and two sizes of the open Gemma 4 model that any retailer can host. All four were free, so anyone can repeat our study. We also ran a small spot check on Gemini 4 Hydrogen, whose free tier allowed only about 20 calls a day. Bigger models weren't practical: Gemini 2.5 Pro was closed to new users, and the free tier gave only 20 calls a day on Gemini 3.8 Flash. The code takes any other model with one config entry.

**Q: Wouldn't a bigger model behave differently?**
Possibly, and mainly on Hunch A. ACES found newer, bigger models make fewer simple mistakes, so the LOW-reasoning errors we see would likely shrink. Hunch B is less about intelligence. Whether the agent adds snacks depends on how it's asked, so we'd expect that pattern to hold. That's a testable next step, not something we claim.

**Q: Isn't Google's own shopping data an advantage for Gemini?**
Google does run a large product database for Google Shopping, but our agents didn't use it: they saw only our shelf, with no web search or tools. So our results show how the model reasons over what's on screen, not what it knows from Google's catalogue.

**Q: Why didn't you do the AI-SEO title-rewrite test from the paper?**
We kept scope to the professor's two hunches about biases. Title rewriting is about seller strategy, not shopper bias, and doing it properly needs its own experiment.

**Q: What would you do next?**
Run the same shelves with people (a short classroom survey) to get a real human baseline. Add screenshot mode. Repeat after the next model update to measure the "switch shock" directly.

## Numbers to have at your fingertips

- **Scale:** 4 free models, 900 planned trials each, {{N_TRIALS}} decisions in total; {{PARSE_RATE}} of answers parsed.
- **Thinking switch:** LOW = 0 thinking tokens in every trial; HIGH = 757–1,215 on average.
- **A1 unit price:** HIGH 400/400 correct; LOW 80% (320/400); clutter: 12 vs 12 shelves, no effect.
- **A2 anchoring:** HIGH decoy 0/799; LOW decoy 43%, about the same with or without the badge; "% OFF" lifted the decoy's rating +0.5 to +0.8 (3 of 4 models), zero at HIGH.
- **B impulse:** strict 0/399, neutral 3/400, open 399/399 added a snack; open basket ₹216 vs ₹161 (+34%).
- **B tags (bread, price-equivalent):** Bestseller +12% to +76%; % OFF +15% to +39%; Sponsored −9% to −21%; Only N left −7% to −14% (weak).
- **Tags at HIGH:** Bestseller significant 4/4 models, % OFF 3/4, Sponsored 3/4, Only N left 0/4.
- **C (assumed costs):** agent demand 7–17% cheaper to stock; model switch +49% (3.1 → 3.5 Lite) to +181% (Gemma 26B → 31B).
- **ACES cross-check:** our choice-model coefficients match the ACES code's method exactly (correlation 1.000).
