"""Wait until a model accepts calls again (quota reset / billing enabled / overload over).

  .venv\\Scripts\\python -m qaces.probe flash --every 600 --max-hours 14
Exits 0 as soon as one tiny call succeeds; prints the error type each try.
"""
import argparse
import re
import time

from google import genai

from . import config


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model", default="flash")
    ap.add_argument("--every", type=int, default=600)
    ap.add_argument("--max-hours", type=float, default=14)
    a = ap.parse_args()
    mid = config.MODELS[a.model]["model_id"]
    c = genai.Client(api_key=config.gemini_api_key())
    end = time.time() + a.max_hours * 3600
    while time.time() < end:
        try:
            c.models.generate_content(model=mid, contents="Reply ok.")
            print(f"{time.strftime('%H:%M')} {mid}: OK", flush=True)
            return 0
        except Exception as e:  # noqa: BLE001
            s = str(e)
            q = re.findall(r"'quotaId': '([^']*)'", s)
            print(f"{time.strftime('%H:%M')} {mid}: {s[:40]} {q[:1]}", flush=True)
        time.sleep(a.every)
    print("gave up", flush=True)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
