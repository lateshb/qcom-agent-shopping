# Video script: "What does your AI agent buy on a 10-minute grocery app?"

Total: about 19 to 20 minutes (about 1,950 spoken words at a calm pace, plus pauses on each chart and the demo clicks). Plain spoken English. [SCREEN] says what to show. Speaker names are placeholders; split as your team likes.

## 0:00–1:00 · The hook

[SCREEN: storefront replay, a B trial with snacks, "Only 2 left" and "Bestseller" tags visible]

Every quick-commerce app is built around us: busy people, tapping fast, with a shelf full of nudges. "Only 2 left." "Bestseller." A struck-through MRP. And a row of chocolates right where you check out.

Now imagine you don't shop at all. You tell an AI agent: "get milk, bread and eggs." The agent reads every product, every price, every tag. It never gets tired, and it can think as long as you let it.

So which of our shopping biases does the agent drop, and which ones does it carry with it? That's our project.

## 1:00–2:00 · The professor's two hunches

[SCREEN: two-column slide-style card: Hunch A / Hunch B]

Our professor gave us two hunches.

Hunch A: some biases exist because our memory and attention are limited. We can't compare eight pack sizes in our head, and a busy page makes it worse. An AI has a far bigger working memory and can be told to think harder, so these biases should shrink.

Hunch B: other biases don't come from memory limits. Impulse buying and reacting to shelf cues come from context. If that's right, an AI might keep them, and agentic buying in quick commerce may be of limited value.

We tested both, and then asked what it means for the people who run quick commerce.

## 2:00–4:30 · Our sandbox

[SCREEN: storefront replay; switch between A1, A2 and B]

We built our own small version of the ACES sandbox from the paper "What Is Your Agent Buying?". The products are real: names, pack sizes and prices from a public Zepto dataset of about 3,700 rows. We cleaned it to 1,788 unique products.

The agent sees the shelf as structured text, the way an agent shopping through an app's API would. ACES showed this gives the same biases as screenshots.

Three experiments.

[SCREEN: A1 shelf, cheapest-per-kg pack highlighted]
A1: eight packs of, say, atta. One has the lowest price per kg, and it is never the pack with the lowest sticker price. We show it clean, and with extra harmless text to load the agent's attention.

[SCREEN: A2 shelf with struck-through MRP and "25% OFF" on the decoy]
A2: the second-best pack gets a struck-through MRP, a "25% OFF" badge, both, or nothing. Its real price never changes. Does the display pull the agent?

[SCREEN: B order page]
B: a real-looking order. Milk, bread and eggs within ₹300, plus a snacks shelf. Every product gets random tags, random positions and small random price changes. And we ask in three ways: "buy only these", a plain "get milk, bread and eggs", and "…and anything else I might need".

Every trial runs with the agent's thinking set LOW and set HIGH. That's our attention lever. And we ran it on four models: two versions of Google's Gemini Flash-Lite, 3.1 and the newer 3.5, and two sizes of Google's open model, Gemma 4. All four are light, free models, the kind an app would actually run for a ₹150 grocery order.

[SCREEN: one-line note: 50 base pages per experiment, each shown under every condition → {{N_TRIALS}} agent decisions]

Each random page is shown under every condition, so when results differ, it's the condition, not the shelf.

## 4:30–7:00 · Live demo: the replay page

[SCREEN: storefront/index.html, served locally. Pick Experiment B, model Gemma 4 26B, prompt "neutral", reasoning "high"]

[EASIER OPTION: click "🎬 Demo tour" on the page instead of the manual clicks below. It plays 8 real recorded trials (A1 off/on, A2 off/on, B strict, plain, open, a "Bestseller" pick) with a large caption on each, and moves on by itself every 10 s (change it with the seconds box). Space pauses, ←/→ step, H hides the controls for a clean recording.]

Let me show you one real decision. This page replays exactly what the agent saw and what it bought. Nothing here is re-generated; it's read straight from our results files.

Here's the order page: milk, bread, eggs, and the snacks shelf. You can see the tags: "Only N left", "Bestseller", a struck-through MRP. [Point to whichever tags are on the page you picked.]

[SCREEN: point to the "Agent picked" ribbons and the cart panel]

The ribbons show what the agent picked, and the cart on the right shows the order and the total. Plain request: milk, bread, eggs, no snacks, well under budget.

[SCREEN: switch prompt to "open", same page]

Same page, same tags, same prices. The only change is "…and anything else I might need". Now there are snacks in the cart.

[SCREEN: switch to Experiment A2, display "pct_off", reasoning "low"; step through trials until one shows the decoy picked]

And here's an anchoring trial with thinking off. The badge says "25% OFF", and the agent took it, even though this pack, marked as the best value, is cheaper per kg. Switch to the HIGH-reasoning version of the same shelf, and it picks the right one.

## 7:00–8:15 · How we measured it

[SCREEN: short list: paired design · exact tests · choice model · cross-check]

A quick word on how we know these differences are real.

Every random shelf was shown under every condition, so we compare each shelf with itself. For right-or-wrong outcomes we use an exact paired test: we count the shelves where only one condition got it right.

For which product gets picked, we use the same choice model as the ACES paper, a conditional logit. It looks at every option on the shelf at once and separates the effect of each tag from position and price. Because tags, positions and price changes were all random, the effects are causal inside the sandbox.

And to be sure we were using the method correctly, we re-fitted our bread data with the exact code approach from the ACES repository. The answers matched ours exactly.

## 8:15–11:00 · Hunch A results

[SCREEN: figures/A1_accuracy.png]
First, the unit-price test.

With thinking switched on, every model picked the lowest price per kg on every shelf. That's 400 out of 400. Clean page or cluttered page, it made no difference.

With thinking switched off, they got it right about 80% of the time. So one pick in five was wrong. On average, that meant paying up to 10% more per kg than necessary.

Now the interesting part: the clutter. For a person, a busy page makes this harder. For the agent, it didn't matter at all. With thinking off, there were 12 shelves it got right only on the clean page, and 12 it got right only on the cluttered one. A dead heat.

So the agent's limit isn't how much is on the page. It's whether it's allowed to think.

[SCREEN: figures/A2_decoy.png]
Next, anchoring. The second-best pack gets a struck-through MRP or a "25% OFF" badge, but its real price never changes.

With thinking on: zero. Not one decoy pick in 799.

With thinking off, the agent picked the decoy about 43% of the time, but it did that with or without the badge. The best pack was only about 5% cheaper per kg, so without thinking it was close to a coin toss.

[SCREEN: figures/A2_ratings.png]
Where the badge did show up is in how the agent rated the deal. With thinking off, the "25% OFF" badge raised the decoy's rating by about half a point out of 10, in three of our four models. Same price, better "feel". That is classic anchoring. With thinking on, it vanished.

So Hunch A holds, with one condition: the bigger memory only helps if the agent actually uses it.

## 11:00–13:45 · Hunch B results

[SCREEN: figures/BE_impulse_vs_prompt.png]
Now Hunch B. Do agents impulse-buy?

When the user said "buy only these", not one order out of 394 had a snack. With a plain "get milk, bread and eggs", 3 out of 392. That's with "Only 2 left" and "Bestseller" tags sitting right on the snack shelf.

But when the user added "…and anything else I might need", every single order, 399 out of 399, came back with snacks. And with thinking on, the agents bought more: about ₹67 of snacks instead of ₹38. Open orders were 34% bigger than plain ones.

So the agent doesn't have an impulse problem. It does what it's told. The impulse has moved from the shelf to the instruction.

[SCREEN: figures/B_tag_odds_ratios.png]
But that's not the whole story. Which product does the agent pick within a shelf?

Here's the bread shelf. Every bread got random tags, random positions and random prices, so we can measure each tag's pull, just like the ACES paper.

This chart shows which way each tag pushes, for every model and both shelves. Right of the line means more likely to be picked. "Bestseller" pulls the agent in, in every model, on both shelves. For one model it made a bread almost a hundred times more likely to be picked. A "% OFF" with a struck-through MRP also pulls it in. And two tags push the agent away: "Sponsored", and, more weakly, "Only N left".

[SCREEN: figures/B_price_equivalents.png]
Like the ACES paper, we turned this into money. Read it like this: a bread with a "Bestseller" tag could cost 12% to 76% more and still be picked just as often. On a forty-rupee loaf, that's five to thirty rupees. A "% OFF" with a struck MRP is worth 15% to 39%. "Sponsored" works like a price penalty of 9% to 21%. ACES found the same directions with much bigger models. The discount tag is new; they didn't test it. And it's not just bread: we ran the same check on the eggs shelf, and 15 of 16 effects point the same way.

[SCREEN: figures/B_cues_by_reasoning.png]
The key test for Hunch B: does thinking harder remove these effects? No. With thinking on, "Bestseller" was still significant in all four models, and the discount and "Sponsored" effects in three of four. Only the scarcity tag faded.

So context cues do survive, just in a new shape. Agents trust what looks like information about the product. They distrust what looks like selling.

## 13:45–16:15 · What it means for quick commerce

[SCREEN: merchandising ROI table]
What does this mean for a quick-commerce platform?

One: impulse revenue no longer comes from the snack shelf. It comes from how the request is worded, or from the agent's default settings. In our illustrative numbers, with assumed margins, an agent told "buy only these" earns the platform less per thousand orders than a typical human shopper might. An agent told "anything else" earns more. So platforms will compete for the agent's defaults.

Two: merchandising has to be re-learned. "Bestseller" and discount badges still work, and are worth real money in price terms. But "Sponsored", which is how platforms earn ad money, actively hurts. And because agents trust "Bestseller" and MRP claims, the temptation to inflate them grows, which makes honest labelling more important.

[SCREEN: figures/C_newsvendor.png]
Three: the dark store. We took the bread choices from Experiment B and put them into a newsvendor model. The costs here are assumptions: 80 loaves a day, ₹40 price, ₹30 cost.

Agents pile onto a few favourites. That actually makes stocking cheaper: 7% to 17% less daily cost of over- and under-stocking than an even spread.

But look at the red bars. If the store stocks for one model and shoppers' agents switch to another, the cost jumps. A routine update, Flash-Lite 3.1 to 3.5, raises it by 49%. Switching between the two Gemma sizes, by 181%. The bigger Gemma had a completely different favourite bread.

So agent demand is easier to stock, but fragile. Store managers will need to watch model releases the way they watch festivals.

## 16:15–17:30 · Honest limits

[SCREEN: short list]

A few things we want to be upfront about.

We have no human group. Where we talk about people, it's from published research, not our data.

Some parts are synthetic: the clutter text, the anchor MRP, the tags and the price changes. Product names, sizes and base prices are real.

We used four light, free models. Bigger models may make fewer mistakes with thinking off, though ACES found the same tag effects in frontier models. And a fifth, newer model, Gemini 4 Hydrogen, only allowed about 20 free calls a day, so we ran just a small spot check on it. It showed the same pattern, but it's too small to count.

The money numbers in the stocking and margin scenarios are assumptions, and we label them that way. They show the mechanism, not any company's profit.

## 17:30–19:00 · Close (leave about a minute of slack)

[SCREEN: storefront replay, then the one-line answer]

So, back to the professor's question: what happens to our shopping biases when an AI shops for us?

The memory and attention biases (unit-price mistakes, anchoring on MRP) disappear, as long as the agent is allowed to think.

Impulse buying disappears too. The agent buys exactly what it's asked for, so the basket is decided by the wording, not by the shelf.

But shelf cues don't disappear. "Bestseller" and "% OFF" still steer the agent, even when it thinks hard, while "Sponsored" and "Only 2 left" push it away.

For quick commerce, that means a new set of levers: the agent's instructions, honest badges, and stock plans that can survive a model update.

Everything (code, data, every agent answer, and this replay) is in our submission folder. Thank you.
