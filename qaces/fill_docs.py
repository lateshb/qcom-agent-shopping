"""Fill the few run-size placeholders in deliverables/_templates/*.md -> deliverables/*.md.

  .venv\Scripts\python -m qaces.fill_docs

Values are computed from the result files (same sources as key_numbers.py).
"""
from __future__ import annotations

import json
import re

from . import config

R = config.RESULTS
D = config.ROOT / "deliverables"


def load(p):
    with p.open(encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def main() -> None:
    rows = {m: load(R / f"main_{m}.jsonl") for m in ["lite", "lite31", "gemma", "gemma31"]
            if (R / f"main_{m}.jsonl").exists()}
    n = sum(len(v) for v in rows.values())
    ok = sum(r["outcome"].get("parse_ok", False) for v in rows.values() for r in v)
    hs = load(R / "spot_hydrogen.jsonl") if (R / "spot_hydrogen.jsonl").exists() else []
    a1 = [r for r in hs if r["experiment"] == "A1"]
    b = [r for r in hs if r["experiment"] == "B"]
    g31 = len(rows.get("gemma31", []))
    vals = {
        "N_TRIALS": f"{n:,}",
        "PARSE_RATE": f"{100 * ok / n:.1f}%",
        "GEMMA31_N": str(g31),
        "HYDROGEN_N": str(len(hs)),
        "HYDROGEN_A1": f"{sum(r['outcome'].get('correct') is True for r in a1)} of {len(a1)}",
        "HYDROGEN_B": f"{sum(bool(r['outcome'].get('added_any')) for r in b)} of {len(b)}",
    }
    for name in ["report", "qa_prep", "video_script", "findings_summary"]:
        t = (D / "_templates" / f"{name}.md").read_text(encoding="utf-8")
        if g31 >= 900:  # Gemma 4 31B finished: drop the "incomplete" wording
            t = t.replace("Gemini 3.5 Flash-Lite, Gemini 3.1 Flash-Lite and Gemma 4 26B completed all 900 trials each. "
                          "Gemma 4 31B completed {{GEMMA31_N}} of 900: the rest kept failing with \"model overloaded\" "
                          "errors from Google, which have nothing to do with the content of the trial, so we analyse "
                          "what it completed.", "All four models completed all 900 trials each.")
        for k, v in vals.items():
            t = t.replace("{{" + k + "}}", v)
        left = re.findall(r"\{\{[A-Z0-9_]+\}\}", t)
        if left:
            raise SystemExit(f"{name}: unfilled {left}")
        (D / f"{name}.md").write_text(t, encoding="utf-8")
    print("filled:", vals)


if __name__ == "__main__":
    main()
