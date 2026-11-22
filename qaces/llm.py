"""Model client with token counting, rupee cost estimate and a hard spend cap.

Every call is appended to results/spend_ledger.csv. The cap is CUMULATIVE
across all runs (pilot + main), per provider, so restarting a run never
resets the budget.
"""
from __future__ import annotations

import asyncio
import csv
import os
import random
import threading
from dataclasses import dataclass, asdict
from datetime import datetime, timezone

from . import config

LEDGER = config.RESULTS / "spend_ledger.csv"
LEDGER_COLS = ["timestamp", "model_key", "model_id", "reasoning", "tag",
               "in_tokens", "out_tokens", "thinking_tokens", "cost_inr"]


class SpendCapReached(RuntimeError):
    pass


class DailyQuotaExceeded(RuntimeError):
    """Free-tier requests-per-day limit hit; retry_after = seconds Google suggests."""
    def __init__(self, msg: str, retry_after: float):
        super().__init__(msg)
        self.retry_after = retry_after


def _daily_quota(e: Exception):
    s = str(e)
    if "429" in s and "PerDay" in s:
        import re as _re
        m = _re.search(r"'retryDelay': '([\d.]+)s'", s)
        return float(m.group(1)) if m else 3600.0
    return None


class SpendTracker:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.spent: dict[str, float] = {}
        if LEDGER.exists():
            with LEDGER.open(newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    prov = config.MODELS.get(row["model_key"], {}).get("provider", "gemini")
                    self.spent[prov] = self.spent.get(prov, 0.0) + float(row["cost_inr"])

    def check(self, provider: str) -> None:
        cap = config.spend_cap_inr(provider)
        if self.spent.get(provider, 0.0) >= cap:
            raise SpendCapReached(
                f"{provider}: spent ₹{self.spent.get(provider, 0):.2f} >= cap ₹{cap:.0f}")

    def add(self, row: dict, provider: str) -> None:
        with self._lock:
            self.spent[provider] = self.spent.get(provider, 0.0) + row["cost_inr"]
            config.RESULTS.mkdir(exist_ok=True)
            new = not LEDGER.exists()
            with LEDGER.open("a", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=LEDGER_COLS)
                if new:
                    w.writeheader()
                w.writerow({k: row[k] for k in LEDGER_COLS})


TRACKER = SpendTracker()


@dataclass
class LLMResult:
    text: str
    model_key: str
    model_id: str
    model_version: str       # what the API says actually answered
    reasoning: str
    gen_params: dict
    in_tokens: int
    out_tokens: int
    thinking_tokens: int
    cost_inr: float
    timestamp: str
    finish_reason: str

    def to_dict(self) -> dict:
        return asdict(self)


def cost_inr(model_key: str, in_tok: int, out_tok: int, think_tok: int) -> float:
    m = config.MODELS[model_key]
    usd = (in_tok * m["usd_in_per_m"] + (out_tok + think_tok) * m["usd_out_per_m"]) / 1e6
    return usd * config.USD_TO_INR


_gemini_client = None


def _gemini():
    global _gemini_client
    if _gemini_client is None:
        # Silence the SDK's "both keys set" notice; we pass the key explicitly.
        from google import genai
        from google.genai import types
        # Without a timeout an overloaded model can leave a call hanging for
        # minutes. 120 s covers HIGH-thinking calls; slower ones are retried.
        _gemini_client = genai.Client(
            api_key=config.gemini_api_key(),
            http_options=types.HttpOptions(timeout=120_000))
    return _gemini_client


def _is_retryable(e: Exception) -> bool:
    s = str(e)
    return any(x in s for x in ("429", "RESOURCE_EXHAUSTED", "500", "502", "503",
                                "504", "UNAVAILABLE", "DEADLINE", "INTERNAL",
                                "timed out", "Timeout", "Connection"))


async def call(model_key: str, reasoning: str, system: str, user: str,
               tag: str = "", max_retries: int = 6, json_mode: bool = True) -> LLMResult:
    m = config.MODELS[model_key]
    if m.get("enabled") is False:
        raise RuntimeError(f"{model_key} is disabled in config")
    TRACKER.check(m["provider"])
    if m["provider"] == "bedrock":
        return await _call_bedrock(model_key, m, reasoning, system, user, tag, max_retries)
    if m["provider"] != "gemini":
        raise NotImplementedError(f"unknown provider {m['provider']}")

    from google.genai import types
    think = types.ThinkingConfig(**m["reasoning"][reasoning])
    cfg = types.GenerateContentConfig(
        system_instruction=system,
        thinking_config=think,
        response_mime_type="application/json" if json_mode else None,
        # temperature left at the model default (1.0), as in ACES.
    )
    gen_params = {"thinking": m["reasoning"][reasoning], "temperature": "default",
                  "response_mime_type": "application/json" if json_mode else "text"}

    for attempt in range(max_retries + 1):
        try:
            resp = await _gemini().aio.models.generate_content(
                model=m["model_id"], contents=user, config=cfg)
            break
        except Exception as e:  # noqa: BLE001
            ra = _daily_quota(e)
            if ra is not None:  # retrying today is pointless
                raise DailyQuotaExceeded(f"{m['model_id']}: daily quota reached", ra) from e
            if attempt == max_retries or not _is_retryable(e):
                raise
            await asyncio.sleep(min(90, 5 * 2 ** attempt) + 3 * random.random())

    u = resp.usage_metadata
    in_tok = u.prompt_token_count or 0
    out_tok = u.candidates_token_count or 0
    th_tok = u.thoughts_token_count or 0
    c = cost_inr(model_key, in_tok, out_tok, th_tok)
    fr = ""
    if resp.candidates:
        fr = str(resp.candidates[0].finish_reason)
    res = LLMResult(
        text=resp.text or "", model_key=model_key, model_id=m["model_id"],
        model_version=getattr(resp, "model_version", "") or "",
        reasoning=reasoning, gen_params=gen_params,
        in_tokens=in_tok, out_tokens=out_tok, thinking_tokens=th_tok,
        cost_inr=c, timestamp=datetime.now(timezone.utc).isoformat(),
        finish_reason=fr)
    TRACKER.add({**res.to_dict(), "tag": tag}, m["provider"])
    return res


# ----------------------------------------------------------------- AWS Bedrock
# Same prompts, same JSON answer format, same ledger and spend cap. Uses the
# Converse API (one request shape for Claude, Nova and other Bedrock models).
# Reasoning level -> config.MODELS[key]["reasoning"][level]["additional_fields"],
# passed as additionalModelRequestFields (e.g. Claude extended thinking).
# NOTE: written 22 Nov 2026 while our AWS account was still in verification,
# so it has only been tested up to the "Operation not allowed" error.

_bedrock_client = None


def _bedrock():
    global _bedrock_client
    if _bedrock_client is None:
        import boto3
        from botocore.config import Config
        _bedrock_client = boto3.client(
            "bedrock-runtime", region_name=os.environ.get("AWS_REGION", "us-east-1"),
            config=Config(read_timeout=180, retries={"max_attempts": 1}))
    return _bedrock_client


async def _call_bedrock(model_key, m, reasoning, system, user, tag, max_retries) -> LLMResult:
    from botocore.exceptions import ClientError
    lvl = m["reasoning"][reasoning]
    extra = lvl.get("additional_fields") or {}
    req = {
        "modelId": m["model_id"],
        "system": [{"text": system}],
        "messages": [{"role": "user", "content": [{"text": user}]}],
        "inferenceConfig": {"maxTokens": lvl.get("max_tokens", 8000)},  # temperature: model default
    }
    if extra:
        req["additionalModelRequestFields"] = extra
    gen_params = {"thinking": lvl, "temperature": "default", "response_format": "JSON requested in prompt"}
    retry_codes = {"ThrottlingException", "ServiceUnavailableException", "ModelNotReadyException",
                   "InternalServerException", "ModelTimeoutException"}
    for attempt in range(max_retries + 1):
        try:
            resp = await asyncio.to_thread(_bedrock().converse, **req)
            break
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            if attempt == max_retries or code not in retry_codes:
                raise
            await asyncio.sleep(min(90, 5 * 2 ** attempt) + 3 * random.random())
        except Exception as e:  # noqa: BLE001  (network errors)
            if attempt == max_retries or not _is_retryable(e):
                raise
            await asyncio.sleep(min(90, 5 * 2 ** attempt) + 3 * random.random())

    blocks = resp.get("output", {}).get("message", {}).get("content", [])
    text = "".join(b.get("text", "") for b in blocks if "text" in b)
    think_txt = "".join(b["reasoningContent"].get("reasoningText", {}).get("text", "")
                        for b in blocks if "reasoningContent" in b)
    u = resp.get("usage", {})
    in_tok = int(u.get("inputTokens", 0))
    out_all = int(u.get("outputTokens", 0))     # Bedrock counts thinking inside output tokens
    th_tok = min(out_all, len(think_txt) // 4)  # ESTIMATE (~4 characters per token)
    c = cost_inr(model_key, in_tok, out_all - th_tok, th_tok)
    res = LLMResult(
        text=text, model_key=model_key, model_id=m["model_id"],
        model_version=m["model_id"], reasoning=reasoning, gen_params=gen_params,
        in_tokens=in_tok, out_tokens=out_all - th_tok, thinking_tokens=th_tok,
        cost_inr=c, timestamp=datetime.now(timezone.utc).isoformat(),
        finish_reason=str(resp.get("stopReason", "")))
    TRACKER.add({**res.to_dict(), "tag": tag}, m["provider"])
    return res
