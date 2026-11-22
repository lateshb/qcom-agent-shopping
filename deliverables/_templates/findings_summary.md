# Quick-ACES: summary of findings

**Question.** When an AI agent does the shopping on a quick-commerce app, which shopping biases go away and which stay? We tested the professor's two hunches in a small, controlled sandbox built on the ACES method, using real Zepto products. We ran four free Google models (Gemini 3.5 and 3.1 Flash-Lite, Gemma 4 26B and 31B), each with thinking switched off (LOW) and on (HIGH): {{N_TRIALS}} agent decisions in all.

**One-line answer.** *AI agents drop the attention biases once they are allowed to think, and they do not impulse-buy unless asked. But shelf cues like "Bestseller" and "% OFF" still steer them, even when they think hard.*

## Hunch A: memory and attention biases shrink → supported, if the agent thinks

| Test | Thinking OFF (LOW) | Thinking ON (HIGH) |
|---|---|---|
| A1: pick the lowest price per kg among 8 packs | 80% right (320/400) | **100% right (400/400)** |
| A1: effect of a cluttered page | none (12 vs 12 shelves) | none |
| A2: picked the 2nd-best pack shown with MRP / "% OFF" | 43%, about the same as with a plain price | **0 of 799** |
| A2: "25% OFF" raised the decoy's deal rating (1–10) | +0.5 to +0.8 in 3 of 4 models | about zero |

## Hunch B: impulse and context biases persist → split

- **Impulse buying did not persist.** Unrequested snacks: 0 of 399 orders with "buy only these", and 3 of 400 with a plain request. With "…and anything else I might need": 399 of 399. With thinking on, open orders also got bigger (₹67 of snacks vs ₹38). **The impulse moved from the shelf to the instruction.**
- **Shelf cues did persist, even with thinking on.** In the ACES-style choice model, the tags had these effects:

| Tag | Effect on the agent | Worth on the bread shelf (price equivalent) | Still significant at HIGH |
|---|---|---|---|
| "Bestseller" | pulls in (8 of 8 shelf × model fits) | +12% to +76% | 4 of 4 models |
| "% OFF" + struck MRP | pulls in (7 of 8) | +15% to +39% | 3 of 4 |
| "Sponsored" | pushes away (5 of 8) | −9% to −21% | 3 of 4 |
| "Only N left" | weakly pushes away (3 of 8) | −7% to −14% | 0 of 4 |

A check on a second shelf (eggs) points the same way in 15 of 16 effects. The Sponsored, endorsement and scarcity directions match the ACES paper's frontier-model results. The discount/MRP effect is new. Our coefficients match the ACES code's method exactly (correlation 1.000).

## What it means for quick commerce

1. **Shoppers:** agents fix unit-price and anchoring mistakes, but only with thinking on (about 1,000 extra tokens per decision).
2. **Platform revenue:** impulse margin depends on the agent's instructions and default settings, not on shelf nudges. The professor's "limited value" hunch holds from the platform's side.
3. **Merchandising:** "Bestseller" and discount badges still work on agents. "Sponsored", the label on paid placements, works against them. Because agents trust these labels, honest labelling becomes more important.
4. **Dark store (Experiment C, assumed costs):** agents concentrate on a few breads, so stocking costs 7–17% less than for an even spread. But a model switch raises the mismatch cost by +49% (Flash-Lite 3.1 → 3.5) to +181% (Gemma 26B → 31B). **Easier to stock, but fragile.**

## Read with care

No human group: human patterns come from published research, not from us. The clutter text, the MRP anchor, the tags and the price changes are synthetic; the products are real. All money figures in Experiment C and the basket scenario are assumptions. We used light, free models only, plus a small spot check on Gemini 4 Hydrogen ({{HYDROGEN_N}} trials).
