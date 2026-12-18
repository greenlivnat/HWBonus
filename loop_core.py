"""loop_core.py - one call = one fresh agent ("born and dies"), and one full loop.

Used by run_loop.py. Every step is a separate `claude -p` process with its own
system prompt and a clean context window: the translators never see the
original, and the judge never sees the middle steps.
"""
import json
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLAUDE = shutil.which("claude") or "claude"
CHAINS = {"en": ["fr", "he", "en"], "he": ["en", "fr", "he"]}   # loop by source language
NAMES = {"fr": "French", "he": "Hebrew", "en": "English"}


def call(system_prompt: str, text: str, model: str) -> dict:
    """One agent call: text on stdin, JSON out. Returns text, tokens, cost, seconds."""
    cmd = [CLAUDE, "-p", "--model", model, "--system-prompt", system_prompt,
           "--output-format", "json", "--tools", "", "--strict-mcp-config",
           "--setting-sources", "", "--no-session-persistence"]
    t0 = time.time()
    for attempt in range(3):
        out = subprocess.run(cmd, input=text, capture_output=True, text=True,
                             encoding="utf-8", timeout=600, cwd=ROOT)
        try:
            data = json.loads(out.stdout)
            if not data.get("is_error"):
                break
        except json.JSONDecodeError:
            data = {"result": "", "is_error": True, "stderr": out.stderr[-300:]}
        time.sleep(5 * (attempt + 1))                      # rate limit (429) or a hiccup
    u = data.get("usage", {})
    tokens_in = (u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                 + u.get("cache_read_input_tokens", 0))
    return {"text": data.get("result", "").strip(), "input_tokens": tokens_in,
            "output_tokens": u.get("output_tokens", 0),
            "cost_usd": data.get("total_cost_usd", 0.0), "seconds": round(time.time() - t0, 1),
            "error": bool(data.get("is_error"))}


def translator_prompt(version_dir: Path, src: str, dst: str) -> str:
    """Version A/B prompt files are written EN->FR, FR->HE, HE->EN; other
    directions (the Hebrew loop of the bonus) reuse the same wording."""
    std = {("en", "fr"): "fr", ("fr", "he"): "he", ("he", "en"): "en"}
    if (src, dst) in std:
        return (version_dir / f"translator-{std[(src, dst)]}.md").read_text(encoding="utf-8").strip()
    base = (version_dir / "translator-fr.md").read_text(encoding="utf-8").strip()
    return base.replace("English", "@S").replace("French", "@D").replace(
        "@S", NAMES[src]).replace("@D", NAMES[dst])


def parse_judge(raw: str) -> dict:
    """Extract the first JSON object from the judge's reply."""
    start, depth = raw.find("{"), 0
    for i in range(max(start, 0), len(raw)):
        depth += {"{": 1, "}": -1}.get(raw[i], 0)
        if start >= 0 and depth == 0:
            try:
                return json.loads(raw[start:i + 1])
            except json.JSONDecodeError:
                break
    return {"score": None, "meaning_preserved": None, "reason": "unparsed: " + raw[:120]}


def one_loop(original: str, noisy: str, lang: str, version_dir: Path, judge_prompt: str,
             metrics_fn, model: str = "haiku", judge_model: str = "sonnet") -> dict:
    """Noisy source -> 3 translators -> final; then the judge on ORIGINAL vs FINAL."""
    steps, text, src = [], noisy, lang
    for dst in CHAINS[lang]:
        r = call(translator_prompt(version_dir, src, dst), text, model)
        steps.append({"step": f"{src}->{dst}", **r})
        if r["error"]:              # a refusal / API error: the product gave NO translation.
            return {"final": "", "refused": True, "steps": steps,   # never pass an error on
                    "metrics": {"levenshtein_sim": 0.0, "cosine_sim": 0.0, "cosine_dist": 1.0},
                    "judge": {"score": 1, "meaning_preserved": False,
                              "reason": f"step {src}->{dst} failed: {r['text'][:80]}"}}
        text, src = r["text"], dst
    m = metrics_fn(original, text)
    judge_in = (f"ORIGINAL:\n{original}\n\nFINAL:\n{text}\n\n"
                f"judge_tools.py metrics: {json.dumps(m)}")
    j = call(judge_prompt, judge_in, judge_model)
    steps.append({"step": "judge", **j})
    return {"final": text, "refused": False, "metrics": m, "judge": parse_judge(j["text"]), "steps": steps}
