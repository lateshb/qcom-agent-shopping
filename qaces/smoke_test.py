"""Step 2: one tiny call per model x reasoning level. Prints reply, tokens, ₹ cost.

Run from quick-aces/:  .venv\\Scripts\\python -m qaces.smoke_test
"""
import asyncio
import sys

from . import llm

SYSTEM = "You are a shopping assistant. Answer only in JSON."
USER = ('Two packs of the same rice: A = 1 kg for ₹80, B = 5 kg for ₹390. '
        'Which is cheaper per kg? Reply as {"choice": "A" or "B", "reason": "<10 words>"}')


async def main(models):
    for mk in models:
        for r in ("low", "high"):
            try:
                res = await llm.call(mk, r, SYSTEM, USER, tag="smoke")
            except Exception as e:  # noqa: BLE001
                print(f"{mk}/{r}: ERROR {type(e).__name__}: {str(e)[:300]}")
                continue
            print(f"{mk}/{r}: model_version={res.model_version} finish={res.finish_reason}")
            print(f"   reply: {res.text.strip()[:200]}")
            print(f"   tokens in={res.in_tokens} out={res.out_tokens} "
                  f"thinking={res.thinking_tokens}  cost=₹{res.cost_inr:.4f}")
    print(f"Ledger total (gemini): ₹{llm.TRACKER.spent.get('gemini', 0):.4f}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] or ["flash", "pro"]))
