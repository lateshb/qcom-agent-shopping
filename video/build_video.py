"""Build the narrated project video from deliverables/video_script.md.

  .venv\\Scripts\\python video\\build_video.py            # full build
  .venv\\Scripts\\python video\\build_video.py --only 0-5 # quick check of the first scenes

Pipeline (the demo-video skill's approach: HTML scenes -> Playwright -> edge-tts -> ffmpeg):
  1. Parse the script: each [SCREEN: ...] cue starts a scene; the spoken text under it is its narration.
  2. Render one 1920x1080 still per scene: slides (HTML), charts from figures/, or the storefront replay.
  3. Voice each scene in one go with a free Microsoft neural voice at 1.3x (edge-tts; two Indian-English voices,
     alternating by section). Only the narration text is sent to the voice service.
  4. One clip per scene (still + voice + burned-in subtitles), then join them into video/out/.
"""
from __future__ import annotations

import argparse
import asyncio
import html
import json
import re
import subprocess
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "deliverables" / "video_script.md"
FIG = ROOT / "figures"
STORE = ROOT / "storefront" / "index.html"
BUILD = ROOT / "video" / "build"
OUT = ROOT / "video" / "out"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
W, H, FPS, SR = 1920, 1080, 30, 24000
VOICES = ["en-IN-NeerjaExpressiveNeural", "en-IN-PrabhatNeural"]  # alternate by section
RATE = "+30%"   # 1.3x speaking speed
LEAD, TAIL = 0.5, 0.7

# ------------------------------------------------------------------ script parsing

def parse_script() -> list[dict]:
    scenes, section, cur = [], "", None
    for raw in SCRIPT.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("## "):
            section = line[3:]
            continue
        if not line or line.startswith("# ") or line.startswith("Total:"):
            continue
        m = re.match(r"^\[SCREEN: (.*)\]$", line)
        if m:
            cur = {"cue": m.group(1), "section": section, "text": []}
            scenes.append(cur)
            continue
        if line.startswith("[") and line.endswith("]"):  # stage notes (LIVE OPTION etc.)
            continue
        m = re.match(r"^\[SCREEN: ([^\]]*)\](.*)$", line)  # cue and text on one line
        if m:
            cur = {"cue": m.group(1), "section": section, "text": []}
            scenes.append(cur)
            line = m.group(2).strip()
            if not line:
                continue
        if cur is not None:
            cur["text"].append(re.sub(r"\s*\[[^\]]*\]", "", line).strip())
    return scenes


def sentences(paras: list[str]) -> list[str]:
    out = []
    for p in paras:
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“\"'‘(…])", p)
        out += [s.strip() for s in parts if s.strip()]
    return out


def speakable(s: str) -> str:
    """Spelling help for the voice; subtitles keep the original text."""
    s = re.sub(r"₹\s?([\d,]+)", r"\1 rupees", s)
    s = s.replace("per kg", "per kilo").replace("MRP", "M R P").replace("…", "... ")
    s = re.sub(r"\bA1\b", "A-one", s)
    s = re.sub(r"\bA2\b", "A-two", s)
    s = re.sub(r"\bLOW\b", "low", s)
    s = re.sub(r"\bHIGH\b", "high", s)
    s = s.replace("ACES", "Aces").replace("Flash-Lite", "Flash Lite").replace("3,600", "three thousand six hundred")
    return s


# ------------------------------------------------------------------ visuals

CSS = """
*{box-sizing:border-box;margin:0}
body{width:1920px;height:1080px;overflow:hidden;background:#f7f5fb;color:#1d1b26;
 font-family:'Segoe UI',system-ui,sans-serif}
.frame{position:absolute;inset:0 0 150px 0;padding:70px 110px 30px;display:flex;flex-direction:column}
.kicker{font-size:26px;font-weight:700;color:#5b2bd1;letter-spacing:1px;text-transform:uppercase}
h1{font-size:64px;font-weight:800;letter-spacing:-1px;margin-top:10px;line-height:1.1}
h2{font-size:30px;font-weight:500;color:#5a5768;margin-top:14px}
.grid{display:grid;gap:34px;margin-top:50px;align-content:start}
.card{background:#fff;border:2px solid #e6e2ef;border-radius:22px;padding:38px 42px;font-size:34px;line-height:1.4}
.card b{color:#5b2bd1}
.card h3{font-size:40px;margin-bottom:16px}
.pill{display:inline-block;background:#efe9ff;color:#5b2bd1;border-radius:999px;padding:6px 18px;font-size:24px;font-weight:700;margin-bottom:14px}
.big{font-size:110px;font-weight:800;color:#5b2bd1;line-height:1}
.fig{flex:1;display:flex;align-items:center;justify-content:center;margin-top:24px;background:#fff;
 border:2px solid #e6e2ef;border-radius:22px;padding:18px;min-height:0}
.fig img{max-width:100%;max-height:100%;object-fit:contain}
.brand{position:absolute;top:28px;right:44px;font-size:22px;color:#8a879a;font-weight:600}
.row{display:flex;gap:26px;align-items:center}
.arrow{font-size:54px;color:#b9b0d4}
.ok{color:#1a8f4c}.bad{color:#c0392b}
"""


def page(body: str, brand: bool = True) -> str:
    b = '<div class="brand">Quick-ACES · IIM Lucknow · Operations Management</div>' if brand else ""
    return f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{b}{body}</body></html>"


def slide(kicker: str, title: str, sub: str = "", inner: str = "") -> str:
    return page(f'<div class="frame"><div class="kicker">{kicker}</div><h1>{title}</h1>'
                + (f"<h2>{sub}</h2>" if sub else "") + inner + "</div>")


def cards(items: list[tuple[str, str]], cols: int) -> str:
    return (f'<div class="grid" style="grid-template-columns:repeat({cols},1fr)">'
            + "".join(f'<div class="card"><h3>{h}</h3>{t}</div>' for h, t in items) + "</div>")


def figure(kicker: str, title: str, img: str) -> str:
    return page(f'<div class="frame"><div class="kicker">{kicker}</div><h1 style="font-size:50px">{title}</h1>'
                f'<div class="fig"><img src="{(FIG / img).as_uri()}"></div></div>')


FIG_TITLES = {
    "A1_accuracy.png": ("Hunch A · Experiment A1", "Unit price: with thinking on, right every time"),
    "A2_decoy.png": ("Hunch A · Experiment A2", "Anchoring: the decoy is never picked with thinking on"),
    "A2_ratings.png": ("Hunch A · Experiment A2", "“25% OFF” lifts the deal rating, only with thinking off"),
    "BE_impulse_vs_prompt.png": ("Hunch B · Experiment B", "Snacks only when the request invites them"),
    "B_tag_odds_ratios.png": ("Hunch B · Experiment B", "Which way each shelf tag pushes the agent"),
    "B_price_equivalents.png": ("Hunch B · Experiment B", "What a tag is worth, in price terms"),
    "B_cues_by_reasoning.png": ("Hunch B · Experiment B", "Thinking harder does not remove the tag effects"),
    "C_newsvendor.png": ("OM link · Experiment C (assumed costs)", "Dark store: easier to stock, but fragile"),
}


def agent_io_slide(trial: str = "B-000-strict-high", model: str = "lite") -> str:
    """The real message the agent got (shortened) and its real answer, for one recorded trial."""
    spec = next(json.loads(l) for l in (ROOT / "data" / "trials.jsonl").open(encoding="utf-8") if f'"{trial}"' in l)
    res = next(json.loads(l) for l in (ROOT / "results" / f"main_{model}.jsonl").open(encoding="utf-8")
               if json.loads(l)["trial_id"] == trial)
    req = spec["user"].split(chr(10))[0]
    milk = spec["page"]["Milk"][1:2]  # one product with several tags is enough to show the format
    rest = sum(len(v) for v in spec["page"].values()) - len(milk)
    shelf = json.dumps({"Milk": milk}, indent=2, ensure_ascii=False)
    shelf = shelf.rstrip("}").rstrip() + "," + chr(10) + f"  ... {rest} more products: Bread, Eggs, Snacks & treats" + chr(10) + "}"
    ans = json.loads(res["raw_text"])
    ans_txt = json.dumps(ans, ensure_ascii=False, indent=2)
    ans_txt = re.sub(r'\{\s+"product_id": "(\w+)",\s+"quantity": (\d+)\s+\}', r'{"product_id": "\1", "quantity": \2}', ans_txt)
    pre = "font-family:Consolas,monospace;font-size:21px;line-height:1.35;white-space:pre-wrap;background:#1d1b26;color:#e8e6f0;border-radius:16px;padding:22px 26px;margin-top:12px"
    left = (f'<div class="card" style="font-size:26px"><div class="pill">IN: one message</div><br>'
            f'{html.escape(req)}<pre style="{pre}">{html.escape(shelf)}</pre></div>')
    right = (f'<div class="card" style="font-size:26px"><div class="pill">OUT: one answer</div><br>'
             f'The agent’s reply, exactly as saved<pre style="{pre}">{html.escape(ans_txt)}</pre>'
             f'<div style="font-size:22px;color:#6b6878;margin-top:10px">{html.escape(trial)} · {html.escape(res["model_id"])}</div></div>')
    return slide("What the agent sees", "No screen, no clicks: shelf as text in, answer as text out", "",
                 f'<div class="grid" style="grid-template-columns:1.15fr 1fr;margin-top:30px">{left}{right}</div>')


def visual_for(cue: str) -> dict:
    c = cue.lower()
    m = re.search(r"figures/([\w]+\.png)", cue)
    if m:
        k, t = FIG_TITLES[m.group(1)]
        return {"kind": "html", "fig": True, "html": figure(k, t, m.group(1))}
    m = re.search(r"demo tour scene (\d)", c)
    if m:
        return {"kind": "tour", "n": int(m.group(1)) - 1}
    if "b trial with snacks" in c:
        return {"kind": "trial", "id": "B-004-open-high", "model": "gemma"}
    if c.startswith("a1 shelf"):
        return {"kind": "trial", "id": "A1-004-clutter-high", "model": "lite"}
    if c.startswith("a2 shelf"):
        return {"kind": "trial", "id": "A2-001-pct_off-low", "model": "lite"}
    if c.startswith("b order page"):
        return {"kind": "trial", "id": "B-000-neutral-low", "model": "lite"}
    if "hunch a / hunch b" in c:
        return {"kind": "html", "html": slide("The professor's question", "Which shopping biases does an AI agent drop?", "",
            cards([("Hunch A: attention &amp; memory biases",
                    "Comparing 8 pack sizes, anchoring on MRP.<br>An AI has a far bigger working memory, so these should <b>shrink</b>."),
                   ("Hunch B: context &amp; impulse biases",
                    "Impulse buys, shelf tags.<br>Not about memory, so an AI may <b>keep</b> them: “agentic buying may be of limited value” in quick commerce.")], 2))}
    if "switch between a1, a2 and b" in c:
        flow = ('<div class="grid" style="grid-template-columns:1fr"><div class="row" style="justify-content:center;margin-top:30px">'
                + '<span class="arrow">→</span>'.join(f'<div class="card" style="text-align:center;min-width:300px"><div class="pill">{a}</div><br>{b}</div>'
                    for a, b in [("Real data", "Zepto products<br><b>1,788</b> unique"), ("Shelf", "8 products as<br>structured text"),
                                 ("AI agent", "picks / fills cart<br>thinking off or on"), ("Analysis", "paired tests +<br>ACES choice model")])
                + '</div><div class="card" style="font-size:28px;text-align:center;margin-top:10px">Our own version of the <b>ACES sandbox</b> '
                  '(Allouah et al., “What Is Your Agent Buying?”). Tags, positions and price changes are synthetic and random.</div></div>')
        return {"kind": "html", "html": slide("Our sandbox", "A small quick-commerce store for AI agents", "", flow)}
    if "what the agent sees" in c:
        return {"kind": "html", "html": agent_io_slide()}
    if "models and thinking" in c:
        return {"kind": "html", "html": slide("Two levers", "Four free models × thinking off / on", "",
            cards([("Models", "Gemini 3.1 Flash-Lite<br>Gemini 3.5 Flash-Lite<br>Gemma 4 26B<br>Gemma 4 31B<br><span style='color:#6b6878;font-size:24px'>light, free models an app would really run</span>"),
                   ("Thinking: the attention lever", "<b>LOW</b>: answer straight away (0 thinking tokens)<br><br><b>HIGH</b>: think first (about 700–2,000 tokens)")], 2))}
    if "50 base pages" in c:
        inner = ('<div class="grid" style="grid-template-columns:repeat(3,1fr)">'
                 + "".join(f'<div class="card" style="text-align:center"><div class="big">{n}</div><br>{t}</div>'
                           for n, t in [("50", "random pages per experiment"), ("×", "every page shown under every condition"),
                                        ("3,600", "agent decisions in total")]) + "</div>")
        return {"kind": "html", "html": slide("Design", "Same page, every condition", "So a difference comes from the condition, not the shelf", inner)}
    if "paired design" in c:
        return {"kind": "html", "html": slide("How we measured it", "Is the difference real?", "",
            cards([("Paired design", "each shelf compared with itself"), ("Exact paired tests", "count shelves where only one condition was right"),
                   ("ACES choice model", "conditional logit: tag vs position vs price"), ("Cross-check", "re-fitted with the ACES code method: identical coefficients")], 2))}
    if "merchandising roi" in c:
        return {"kind": "html", "html": slide("What it means", "Three lessons for quick commerce", "",
            cards([("1 · Impulse moves to the instruction", "“only these”: no snacks<br>“anything else”: <b>+34%</b> basket<br>Platforms compete for the agent's defaults"),
                   ("2 · Merchandising changes", "“Bestseller”, “% OFF” still work<br>“Sponsored” <b class='bad'>backfires</b><br>Honest labels matter more"),
                   ("3 · The dark store", "Agents pile onto a few products<br>→ newsvendor model")], 3))}
    if cue.strip().lower() == "short list":
        return {"kind": "html", "html": slide("Honest limits", "What we can and cannot claim", "",
            cards([("No human group", "human behaviour comes from published research"), ("Synthetic parts", "clutter text, MRP anchor, tags, price changes; products are real"),
                   ("Light, free models", "+ a small spot check on Gemini 4 Hydrogen"), ("Assumed money", "stocking and margin numbers show the mechanism, not real profit")], 2))}
    if "one-line answer" in c:
        return {"kind": "html", "html": slide("The answer", "What happens to our biases when an AI shops?", "",
            cards([("Attention biases", "<b class='ok'>Disappear</b>, if the agent is allowed to think"),
                   ("Impulse buying", "<b class='ok'>Disappears</b> from the agent; it moves into the instruction"),
                   ("Shelf cues", "<b class='bad'>Persist</b>: “Bestseller”, “% OFF” still steer it"),
                   ("Operations", "Demand is <b>homogeneous</b>: easier to stock, but fragile")], 2))}
    raise ValueError(f"no visual for cue: {cue}")


TITLE_HTML = page('<div class="frame" style="justify-content:center;padding-bottom:120px">'
                  '<div class="kicker">IIM Lucknow · Operations Management · Group project</div>'
                  '<h1 style="font-size:96px;margin-top:24px">What does your AI agent buy<br>on a 10-minute grocery app?</h1>'
                  '<h2 style="font-size:38px;margin-top:30px">Quick-ACES: AI-assisted decisions and behavioural biases in quick commerce</h2></div>', brand=False)
END_HTML = page('<div class="frame" style="justify-content:center;align-items:center;text-align:center">'
                '<h1 style="font-size:90px">Thank you</h1><h2 style="font-size:34px;margin-top:30px">Code, data, every agent answer and the replay page are in our submission folder.</h2>'
                '<div class="kicker" style="margin-top:40px">Quick-ACES</div></div>', brand=False)


def render_stills(scenes: list[dict]) -> None:
    (BUILD / "img").mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        for name, h_ in [("title", TITLE_HTML), ("end", END_HTML)]:
            f = BUILD / f"{name}.html"
            f.write_text(h_, encoding="utf-8")
            pg.goto(f.as_uri())
            pg.screenshot(path=str(BUILD / "img" / f"{name}.png"))
        sp = b.new_page(viewport={"width": W, "height": H})
        sp.goto(STORE.as_uri())
        sp.wait_for_function("window.TRIALS && window.TRIALS.length > 0")
        sp.add_style_tag(content=".hint{display:none!important} body{zoom:1.45} main{max-width:1300px;grid-template-columns:1fr 300px} .caption{max-width:1300px}")
        sp.evaluate("document.body.classList.add('clean')")
        for i, s in enumerate(scenes):
            v = s["visual"]
            out = BUILD / "img" / f"s{i:02d}.png"
            if v["kind"] == "html":
                f = BUILD / f"s{i:02d}.html"
                f.write_text(v["html"], encoding="utf-8")
                pg.goto(f.as_uri())
                pg.wait_for_load_state("networkidle")
                pg.screenshot(path=str(out))
            elif v["kind"] == "tour":
                sp.evaluate(f"setPlaying(false); showScene({v['n']}); setPlaying(false); window.scrollTo(0,0)")
                sp.evaluate("document.getElementById('capBar').style.width='0'")
                if v.get("scroll"):
                    sp.evaluate(f"window.scrollTo(0,{v['scroll']})")
                sp.wait_for_timeout(400)
                sp.screenshot(path=str(out))
            elif v["kind"] == "trial":
                sp.evaluate("stopTour()")
                t = json.dumps(v["id"])
                sp.evaluate(f"showTrial(TRIALS.find(x => x.trial_id === {t} && x.model === {json.dumps(v['model'])}))")
                sp.wait_for_timeout(400)
                sp.evaluate("window.scrollTo(0,0)")
                sp.screenshot(path=str(out))
        b.close()


# ------------------------------------------------------------------ audio

async def _tts(text: str, voice: str, path: Path) -> list[tuple[float, float, str]]:
    """Voice a whole scene in ONE call (natural flow, no glued sentences). Returns word timings."""
    c = edge_tts.Communicate(text, voice, rate=RATE, boundary="WordBoundary")
    words = []
    with path.open("wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append((ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]))
    return words


def to_wav(mp3: Path, wav: Path) -> None:
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", str(SR), str(wav)], check=True)


def wav_seconds(p: Path) -> float:
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def _nwords(t: str) -> int:
    return len(re.findall(r"[A-Za-z0-9]+(?:[.,'’-][A-Za-z0-9]+)*", t))


def sentence_cues(sents: list[str], words: list, total: float) -> list[tuple[float, float, str]]:
    """Map the voice's word timings back to our sentences (for subtitles)."""
    counts = [_nwords(speakable(x)) for x in sents]
    if words and abs(sum(counts) - len(words)) <= max(3, len(words) // 20):
        cues, k = [], 0
        for n, sent in zip(counts, sents):
            a = words[min(k, len(words) - 1)][0]
            k = min(k + n, len(words))
            b = words[k - 1][1] if k else a
            cues.append((a, b, sent))
        return cues
    # fallback: share the time by sentence length
    tot = sum(len(x) for x in sents)
    t, cues = 0.0, []
    for x in sents:
        d = total * len(x) / tot
        cues.append((t, t + d, x))
        t += d
    return cues


def build_audio(scenes: list[dict]) -> None:
    (BUILD / "tts").mkdir(parents=True, exist_ok=True)
    sections = list(dict.fromkeys(s["section"] for s in scenes))
    for i, s in enumerate(scenes):
        voice = VOICES[sections.index(s["section"]) % 2]
        s["voice"] = voice
        text = " ".join(speakable(x) for x in s["sentences"])
        mp3 = BUILD / "tts" / f"scene{i:02d}.mp3"
        wav, key, wj = mp3.with_suffix(".wav"), mp3.with_suffix(".key"), mp3.with_suffix(".json")
        want = f"{voice}|{RATE}|{text}"
        if not (wav.exists() and key.exists() and wj.exists() and key.read_text(encoding="utf-8") == want):
            words = asyncio.run(_tts(text, voice, mp3))
            to_wav(mp3, wav)
            wj.write_text(json.dumps(words), encoding="utf-8")
            key.write_text(want, encoding="utf-8")
        words = json.loads(wj.read_text(encoding="utf-8"))
        d = wav_seconds(wav)
        s["cues"] = [(LEAD + a, LEAD + b, x) for a, b, x in sentence_cues(s["sentences"], words, d)]
        with wave.open(str(wav)) as w:
            speech = w.readframes(w.getnframes())
        silence = lambda sec: bytes(2 * int(SR * sec))  # noqa: E731
        tail = TAIL + (1.0 if s["visual"].get("fig") else 0)
        out = BUILD / f"a{i:02d}.wav"
        with wave.open(str(out), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes(silence(LEAD) + speech + silence(tail))
        s["dur"] = wav_seconds(out)


# ------------------------------------------------------------------ subtitles + clips

def _ts(t: float, srt: bool = False) -> str:
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    if srt:
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s % 1) * 1000)) % 1000:03d}"
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def split_sub(text: str, start: float, end: float, max_chars: int = 84) -> list[tuple[float, float, str]]:
    words, chunks, cur = text.split(), [], ""
    for w_ in words:
        if len(cur) + len(w_) + 1 > max_chars and cur:
            chunks.append(cur)
            cur = w_
        else:
            cur = f"{cur} {w_}".strip()
    chunks.append(cur)
    total = sum(len(c) for c in chunks)
    out, t = [], start
    for c in chunks:
        d = (end - start) * len(c) / total
        out.append((t, t + d, c))
        t += d
    return out


ASS_HEAD = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Segoe UI,40,&H00FFFFFF,&H00FFFFFF,&H00261B1D,&H00261B1D,0,0,0,0,100,100,0,0,3,14,0,2,120,120,40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def make_clip(i: int, s: dict, img: Path) -> Path:
    ass = BUILD / f"c{i:02d}.ass"
    lines = []
    for a, b_, text in s.get("cues", []):
        for x, y, c in split_sub(text, a, b_):
            lines.append(f"Dialogue: 0,{_ts(x)},{_ts(y)},Sub,,0,0,0,,{c}")
    ass.write_text(ASS_HEAD + "\n".join(lines) + "\n", encoding="utf-8")
    out = BUILD / f"c{i:02d}.mp4"
    d = s["dur"]
    vf = f"fps={FPS},format=yuv420p,ass=c{i:02d}.ass,fade=t=in:st=0:d=0.3,fade=t=out:st={max(0, d - 0.3):.2f}:d=0.3"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-loop", "1", "-framerate", str(FPS), "-i", str(img),
                    "-i", f"a{i:02d}.wav", "-t", f"{d:.3f}", "-vf", vf, "-c:v", "libx264", "-preset", "medium",
                    "-crf", "20", "-tune", "stillimage", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                    "-af", f"afade=t=in:st=0:d=0.2,afade=t=out:st={max(0, d - 0.25):.2f}:d=0.25",
                    "-shortest", str(out.name)], check=True, cwd=BUILD)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None, help="scene range, e.g. 0-5 (title/end cards skipped)")
    a = ap.parse_args()
    BUILD.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    scenes = parse_script()
    for s in scenes:
        s["visual"] = visual_for(s["cue"])
        s["sentences"] = sentences(s["text"])
    sel = range(len(scenes))
    if a.only:
        lo, hi = map(int, a.only.split("-"))
        sel = range(lo, hi + 1)
    print(f"{len(scenes)} scenes, {sum(len(s['sentences']) for s in scenes)} sentences")
    render_stills(scenes)
    build_audio(scenes)
    # title and end cards: short, music-free holds
    for name, sec in [("title", 4.0), ("end", 5.0)]:
        with wave.open(str(BUILD / f"a_{name}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(b"\x00\x00" * int(SR * sec))
    clips = []
    t0 = BUILD / "c_title.mp4"
    srt, t_abs = [], 0.0
    if not a.only:
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-loop", "1", "-framerate", str(FPS), "-i", "img/title.png",
                        "-i", "a_title.wav", "-t", "4", "-vf", f"fps={FPS},format=yuv420p,fade=t=out:st=3.6:d=0.4",
                        "-c:v", "libx264", "-crf", "20", "-tune", "stillimage", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                        t0.name], check=True, cwd=BUILD)
        clips.append(t0)
        t_abs = 4.0
    for i in sel:
        s = scenes[i]
        clips.append(make_clip(i, s, BUILD / "img" / f"s{i:02d}.png"))
        for a_, b_, text in s["cues"]:
            for x, y, c in split_sub(text, a_, b_):
                srt.append((t_abs + x, t_abs + y, c))
        t_abs += s["dur"]
        print(f"  scene {i:02d} {s['dur']:5.1f}s  {s['cue'][:60]}", flush=True)
    if not a.only:
        te = BUILD / "c_end.mp4"
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-loop", "1", "-framerate", str(FPS), "-i", "img/end.png",
                        "-i", "a_end.wav", "-t", "5", "-vf", f"fps={FPS},format=yuv420p,fade=t=in:st=0:d=0.4",
                        "-c:v", "libx264", "-crf", "20", "-tune", "stillimage", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                        te.name], check=True, cwd=BUILD)
        clips.append(te)
        t_abs += 5.0
    lst = BUILD / "list.txt"
    lst.write_text("".join(f"file '{c.name}'\n" for c in clips), encoding="utf-8")
    name = "QuickACES_video" + ("" if not a.only else f"_part_{a.only}")
    final = OUT / f"{name}.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy",
                    "-movflags", "+faststart", str(final)], check=True, cwd=BUILD)
    (OUT / f"{name}.srt").write_text("\n".join(f"{k + 1}\n{_ts(x, True)} --> {_ts(y, True)}\n{c}\n"
                                               for k, (x, y, c) in enumerate(srt)), encoding="utf-8")
    print(f"wrote {final}  ({t_abs / 60:.1f} min, {final.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
