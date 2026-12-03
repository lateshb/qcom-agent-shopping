# Quick-ACES: do AI shopping agents carry our biases into quick commerce?

IIM Lucknow, Operations Management, group project.
Topic: *Explore the impact of AI-assisted decision-making on behavioral biases encountered in OM decisions.*

We built a small, quick-commerce version of the ACES sandbox (Allouah et al., "What Is Your Agent
Buying?") and tested the professor's two hunches:

- **Hunch A**: biases that come from limited human memory and attention should shrink when an AI decides.
  Tested with **A1** (pick the lowest price per kg among 8 packs, with and without extra clutter text)
  and **A2** (does a struck-through MRP or "% OFF" badge pull the agent to a worse-value pack when the real price is unchanged?).
- **Hunch B**: biases that don't come from memory limits (impulse buying, shelf cues) may survive.
  Tested with **B** (a milk / bread / eggs order with a snacks shelf, random "Only 2 left", "Bestseller",
  "% OFF" and "Sponsored" tags, and three ways of asking: strict, neutral, open).
- **C** links the results to OM: what concentrated agent choices mean for newsvendor stocking, and what
  happens when shoppers' agents switch model.

Each condition is run at two reasoning levels (thinking LOW vs HIGH) on four free Google models:
Gemini 3.5 Flash-Lite, Gemini 3.1 Flash-Lite (the previous version, used as a "model update" pair),
Gemma 4 26B and Gemma 4 31B (open-weights models). A small spot check on Gemini 4 Hydrogen, whose free
tier allows only about 20 calls a day, is reported separately (`results/spot_hydrogen.jsonl`).
All runs used the free tier of a Google AI Studio key, so no money was charged. As a safety margin, the code
still counts Gemini 3.5 Flash-Lite calls at Google's paid list price: `results/spend_ledger.csv` shows about ₹160
"would-have-cost" for its pilot and main runs (well under the ₹500 cap in the code). The other models are logged at ₹0.

## What is real and what is made up

| Item | Source |
|---|---|
| Product names, pack sizes, selling prices | Real: Kaggle Zepto inventory file (`zepto_v2.csv`), prices converted from paise to ₹ |
| Clutter text in A1 (descriptions, delivery time, nutrition) | **Synthetic**, neutral, labelled in every trial |
| MRP / "% OFF" on the A2 decoy | **Synthetic**: MRP set 25% above the real price |
| Tags in B (scarcity, bestseller, discount, sponsored) | **Synthetic**, switched on at random (25% each) |
| ±15% price changes in B | **Synthetic**, so the price effect can be separated from the product |
| Demand, costs and salvage value in C | **Assumed** for a scenario; not real Zepto / Blinkit economics |
| Agent decisions | Real outputs from the Gemini API (Gemini and Gemma models), every call logged |
| Margins and "human attach rate" in the basket scenario | **Assumed / illustrative** (10% staples, 30% snacks; 10–50% human range); not measured |

There is **no human comparison group**. Where we mention people, it is from published literature, not our data.

## Folder

```
qaces/                  code (Python 3.11)
  config.py             models, prices, spend cap (keys are read from .env, never stored in code)
  llm.py                model calls (Gemini API + AWS Bedrock), token + ₹ cost logging, hard spend cap
  catalog.py            cleans Zepto data -> data/catalog.csv and shelves
  trials.py             builds the 900 randomised trials (seeded) -> data/trials.jsonl
  runner.py             runs trials, resumable, writes results/<run>_<model>.jsonl
  analysis.py           tables + figures for A1, A2, B (+ manipulation check)
  aces_crosscheck.py    re-fits the bread-shelf choice model with the ACES repo's method
  om_newsvendor.py      Experiment C
  basket_economics.py   basket value, add-on rate, tag "merchandising ROI", illustrative margins
  build_docs.py         turns deliverables/*.md into Word and PDF
  export_storefront.py  data for the replay page
  key_numbers.py        every number quoted in the write-up -> results/key_numbers.md
  fill_docs.py          fills run-size numbers into deliverables/_templates -> deliverables/
data/                   cleaned catalog, shelves, trial specs
results/                raw agent answers (JSONL), spend ledger, result tables (CSV), analysis text
figures/                charts used in the video
video/build_video.py    builds the narrated video from the video script (see "Making the video")
storefront/index.html   replay of recorded trials as a shop shelf (open via a local web server)
                        "🎬 Demo tour" button plays 8 captioned examples for the video (Space pause, H hide controls)
deliverables/           this README, report, findings summary, video script, Q&A prep (.md, .docx, .pdf)
results/key_numbers.md  every number quoted in the deliverables, generated from the result files
```

## Main findings

- **Hunch A, supported if the agent thinks.** With thinking on, every model picked the lowest price per kg on all
  400 shelves and never fell for the MRP / "% OFF" decoy (0 of 799). With thinking off, 1 in 5 unit-price picks
  were wrong, and a "% OFF" badge raised the decoy's deal rating in 3 of 4 models. A cluttered page made no difference.
- **Hunch B, split.** Agents did **not** impulse-buy: unrequested snacks in 0 of 399 "buy only these" orders and
  3 of 400 plain orders, but 399 of 399 when the user added "…and anything else I might need". Shelf cues **did**
  persist, even with thinking on: "Bestseller" and "% OFF" pull the agent in, while "Sponsored" and "Only N left"
  push it away (same directions as the ACES paper for the tags it tested).
- **Operations (scenario, assumed costs).** Agent demand is concentrated, so it is 7–17% cheaper to stock, but a
  model switch raises the daily mismatch cost by 49% to 181%.

Full details: `deliverables/report.md` (also .docx / .pdf); every number: `results/key_numbers.md`.

## How to reproduce

The trial specifications (`data/trials.jsonl`, seeded) and every raw agent answer (`results/*.jsonl`) are
included, so the analysis can be re-run without any API calls.

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env      # then add your GEMINI_API_KEY (and AWS keys if you use Bedrock)

# (optional) rebuild the cleaned catalog and the 900 trial specs - seeded, gives the same files
.venv\Scripts\python -m qaces.catalog
.venv\Scripts\python -m qaces.trials --n-base 50

# one run per model; resumable (re-run the same command to continue). On the free tier the runner
# waits for the daily quota reset by itself.
.venv\Scripts\python -m qaces.runner --model lite    --run main --max-base 50 --passes 20
.venv\Scripts\python -m qaces.runner --model lite31  --run main --max-base 50 --passes 20
.venv\Scripts\python -m qaces.runner --model gemma   --run main --max-base 50 --passes 20
.venv\Scripts\python -m qaces.runner --model gemma31 --run main --max-base 50 --passes 30
.venv\Scripts\python -m qaces.runner --model hydrogen --run spot --max-base 50 --filter "A1-\d+-clutter|B-\d+-neutral"

# analysis (no API calls)
.venv\Scripts\python -m qaces.analysis --run main
.venv\Scripts\python -m qaces.aces_crosscheck
.venv\Scripts\python -m qaces.om_newsvendor --run main
.venv\Scripts\python -m qaces.basket_economics --run main
.venv\Scripts\python -m qaces.key_numbers
.venv\Scripts\python -m qaces.export_storefront --run main
.venv\Scripts\python -m http.server 8765 --directory storefront   # then open http://localhost:8765
```

## Making the video

The video file is not stored in this repository (it is large). Build it yourself in about 15 minutes:

```
pip install -r requirements.txt
.venv\Scripts\python -m playwright install chromium
.venv\Scripts\python videouild_video.py
```

Output: `video/out/QuickACES_video.mp4` (1080p, subtitles burned in) and `QuickACES_video.srt`.

How it works: every `[SCREEN: ...]` line in `deliverables/video_script.md` starts a scene, and the spoken text under it is the narration. Each scene gets a slide, a chart from `figures/` or a storefront screenshot; each sentence is voiced with a free Microsoft voice (`edge-tts`, needs internet; only the narration text is sent); `ffmpeg` joins it all.

To change the video:
- **Words:** edit `deliverables/_templates/video_script.md`, run `python -m qaces.fill_docs`, then rebuild. Only changed sentences are re-voiced.
- **Voices or speed:** `VOICES` and `rate=` near the top and in `_tts()` of `video/build_video.py` (e.g. `en-IN-NeerjaNeural`, `en-IN-PrabhatNeural`; list all with `python -m edge_tts --list-voices`). After changing the speed, delete `video/build/tts/` so everything is re-voiced.
- **Slides:** the `visual_for()` function in `video/build_video.py` maps each `[SCREEN]` cue to its slide.
- **Quick check:** `python videouild_video.py --only 0-5` builds just scenes 0 to 5.
- **Your own voices:** record one audio file per scene and replace `video/build/aNN.wav`, or use the subtitles as a teleprompter.

## Repeating the experiment on AWS Bedrock (Claude, Amazon Nova)

The runner can also call models on AWS Bedrock through the Converse API, with the **same prompts, same JSON
answer format, same spend cap and the same output files**. Two models are set up in `qaces/config.py`:

| key | model | LOW | HIGH |
|---|---|---|---|
| `bedrock_claude` | Claude Haiku 4.5 (`us.anthropic.claude-haiku-4-5-20251001-v1:0`) | no extended thinking | extended thinking, 4,096-token budget |
| `bedrock_nova` | Amazon Nova 2 Lite (`us.amazon.nova-2-lite-v1:0`) | no reasoning | reasoning effort "high" |

**Status: untested end to end.** Our AWS account was still in verification when we wrote this, so the code has
only been checked up to AWS's "Operation not allowed" response. Check the model IDs and prices (USD per million
tokens in `config.py`) against the Bedrock console before a paid run.

1. In AWS: create an IAM user with the `AmazonBedrockLimitedAccess` policy (not root keys), create an access key,
   and in the Bedrock console make sure the model is available to you (Anthropic models ask for a short use-case form).
2. In `.env`: set `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION` (e.g. `us-east-1`) and a budget,
   e.g. `MAX_SPEND_INR_BEDROCK=1500`. The cap is 0 by default, which blocks all Bedrock calls.
3. Try a small pilot first (20 base pages = 360 calls), then the full run:

```powershell
.venv\Scripts\python -m qaces.runner --model bedrock_claude --run pilot --max-base 20 --concurrency 2
.venv\Scripts\python -m qaces.runner --model bedrock_claude --run main  --max-base 50 --concurrency 4 --passes 10
.venv\Scripts\python -m qaces.analysis --run main      # picks up every results/main_<model>.jsonl
```

Rough cost for a full 900-trial run with Claude Haiku 4.5 (at $1 / $5 per million tokens): inputs in our runs
averaged about 1,200 tokens and answers about 120 tokens (about US$1.60 in total), plus 1,000–4,096 thinking tokens on
each of the 450 HIGH trials (about US$2–9). So expect roughly US$4–11; check `results/spend_ledger.csv` after the
pilot for the real per-call cost. Other Bedrock models can be added with one entry in `config.MODELS`.

### Asking Claude Code to repeat it

This repo works well with [Claude Code](https://claude.com/claude-code). Open the folder and ask, for example:

> Read the README. Using my AWS keys in .env, run a 20-page pilot of this experiment on `bedrock_claude`,
> show me the cost per call, then ask me before running the full 900 trials and the analysis.

Keys stay in `.env` (git-ignored); the code never prints them.

Model outputs vary from call to call (temperature left at the default of 1.0, as in ACES), so a re-run will give
close but not identical numbers. Every row in `results/*.jsonl` records the model ID, the model version the API
reported, the thinking setting, token counts, estimated cost and a timestamp.


## Viewing the 50 base pages

The viewer reads the 900 seeded trial specifications in `data/trials.jsonl` (50 base pages in each of A1, A2 and B).

**Recommended:** Open a terminal in the repository root (the folder containing both `experiment-viewer.html` and the `data` folder), then run:

```powershell
python -m http.server 8765
```

Open `http://localhost:8765/experiment-viewer.html`.

The viewer now shows a load status and reports errors instead of leaving the page selectors silently empty. If you opened the HTML directly from your computer and automatic loading is blocked by browser file restrictions, use the file picker at the top of the viewer to select `data/trials.jsonl`.

Note: the GitHub `blob` page displays the HTML source code; it is not a live hosted viewer. Experiment C reuses the bread-choice data from B and does not have separate base pages.
