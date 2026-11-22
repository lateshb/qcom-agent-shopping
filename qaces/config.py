"""Shared settings for Quick-ACES.

Keys are read from ACES/.env only. Nothing in this file prints or logs a key.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / "ACES" / ".env"
DATA = ROOT / "data"
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
RAW_CSV = ROOT / "zepto_v2.csv"

# Keys: ACES/.env (original project layout) or .env at the repo root.
load_dotenv(ENV_FILE if ENV_FILE.exists() else ROOT / ".env")

# ASSUMPTION: exchange rate used only to convert the USD price list into a
# rupee estimate for the spend cap. Set a little high on purpose so the cap
# trips early rather than late.
USD_TO_INR = 90.0

MAX_SPEND_INR_GEMINI = float(os.environ.get("MAX_SPEND_INR_GEMINI") or 500)
MAX_SPEND_INR_BEDROCK = float(os.environ.get("MAX_SPEND_INR_BEDROCK") or 0)

# Prices: USD per 1M tokens, paid "Standard" tier, read from
# aistudio.google.com/docs/pricing on 2026-11-21. Thinking tokens are billed
# at the output rate. If the key is on the free tier the real cost is lower;
# we still count at paid rates so the cap is conservative.
# Thinking control: Gemini 3.x Flash uses thinking_level (low/medium/high;
# gemini-3.8-flash has no "minimal"). LOW = "low", HIGH = "high".
MODELS: dict[str, dict] = {
    "flash": {
        "provider": "gemini",
        "model_id": "gemini-3.8-flash",
        "usd_in_per_m": 0.75,     # through 2026-12-31 ($1.50 from 2027-01-01)
        "usd_out_per_m": 3.75,    # through 2026-12-31 ($7.50 from 2027-01-01)
        "reasoning": {"low": {"thinking_level": "low"},
                      "high": {"thinking_level": "high"}},
    },
    # Smaller sibling model. Works on this key (tested 2026-11-21).
    # Default thinking is "minimal"; we use low/high like Flash.
    "lite": {
        "provider": "gemini",
        "model_id": "gemini-3.5-flash-lite",
        "usd_in_per_m": 0.30,
        "usd_out_per_m": 2.50,
        "reasoning": {"low": {"thinking_level": "low"},
                      "high": {"thinking_level": "high"}},
    },
    # Google's open-weights model, free on this key (tested 2026-11-22).
    # Only thinking_level "minimal" (off) and "high" are accepted -> LOW = minimal.
    # Logged at ₹0 (free tier). If the key moves to paid, Gemma via the Gemini
    # API is still listed free of charge; check the pricing page if that changes.
    "gemma": {
        "provider": "gemini",
        "model_id": "gemma-4-26b-a4b-it",
        "usd_in_per_m": 0.0,
        "usd_out_per_m": 0.0,
        "reasoning": {"low": {"thinking_level": "minimal"},
                      "high": {"thinking_level": "high"}},
    },
    # Older generation of Flash-Lite (free tier). Pairs with "lite" as a
    # "model update" comparison. Its "low" still thinks (~118 tokens), so LOW =
    # "minimal" (no thinking) to match what LOW means for the other models.
    # Logged at ₹0: user chose free tier only (22 Nov); paid price not checked.
    "lite31": {
        "provider": "gemini",
        "model_id": "gemini-3.1-flash-lite",
        "usd_in_per_m": 0.0,
        "usd_out_per_m": 0.0,
        "reasoning": {"low": {"thinking_level": "minimal"},
                      "high": {"thinking_level": "high"}},
    },
    # Bigger dense sibling of Gemma 4 (free). Slow (~20 s/call) and often 503.
    "gemma31": {
        "provider": "gemini",
        "model_id": "gemma-4-31b-it",
        "usd_in_per_m": 0.0,
        "usd_out_per_m": 0.0,
        "reasoning": {"low": {"thinking_level": "minimal"},
                      "high": {"thinking_level": "high"}},
    },
    # Gemini 4 Hydrogen: Google's "everyday, speed and efficiency" Gemini 4 model.
    # Free tier "Free of charge" per aistudio pricing page (read 22 Nov 2026);
    # free daily limit not published. Thinking levels: low/medium/high/xhigh.
    # Paid price would be $1.50 in / $7.50 out; logged ₹0 (free tier only).
    "hydrogen": {
        "provider": "gemini",
        "model_id": "gemini-4-hydrogen",
        "usd_in_per_m": 0.0,
        "usd_out_per_m": 0.0,
        "reasoning": {"low": {"thinking_level": "low"},
                      "high": {"thinking_level": "high"}},
    },
    # NOT USABLE: on 2026-11-21 the API returned 404 "no longer available to
    # new users" for gemini-2.5-pro (and 2.5-flash / 2.5-flash-lite). There is
    # no other text Pro model on this key. Kept only as a record.
    "pro": {
        "enabled": False,
        "provider": "gemini",
        "model_id": "gemini-2.5-pro",
        "usd_in_per_m": 1.25,     # prompts <= 200k tokens
        "usd_out_per_m": 10.00,
        "reasoning": {"low": {"thinking_level": "low"},
                      "high": {"thinking_level": "high"}},
    },
    # ---- AWS Bedrock (Converse API). Needs AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY /
    # AWS_REGION and MAX_SPEND_INR_BEDROCK > 0 in the .env file (cap defaults to 0 = blocked).
    # UNTESTED end to end: our account was still in AWS verification on 22 Nov 2026.
    # Prices are USD per 1M tokens: CHECK the Bedrock pricing page before a run;
    # values below are set at or above list price so the spend cap trips early.
    "bedrock_claude": {
        "provider": "bedrock",
        "model_id": "us.anthropic.claude-haiku-4-5-20251001-v1:0",   # Claude Haiku 4.5
        "usd_in_per_m": 1.00,
        "usd_out_per_m": 5.00,
        # LOW = no extended thinking; HIGH = extended thinking with a 4,096-token budget
        "reasoning": {"low": {"max_tokens": 2000},
                      "high": {"max_tokens": 8000,
                               "additional_fields": {"thinking": {"type": "enabled", "budget_tokens": 4096}}}},
    },
    "bedrock_nova": {
        "provider": "bedrock",
        "model_id": "us.amazon.nova-2-lite-v1:0",                    # Amazon Nova 2 Lite
        "usd_in_per_m": 0.50,     # conservative placeholder - VERIFY
        "usd_out_per_m": 4.00,    # conservative placeholder - VERIFY
        "reasoning": {"low": {"max_tokens": 2000},
                      "high": {"max_tokens": 8000,
                               "additional_fields": {"reasoningConfig": {"type": "enabled",
                                                                         "maxReasoningEffort": "high"}}}},
    },
}


def spend_cap_inr(provider: str) -> float:
    return MAX_SPEND_INR_GEMINI if provider == "gemini" else MAX_SPEND_INR_BEDROCK


def gemini_api_key() -> str:
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError(f"No Gemini key found in {ENV_FILE}")
    return key
