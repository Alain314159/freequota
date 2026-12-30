#!/usr/bin/env python3
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

MODELS = {
    "qwen3-1.7b": (
        "https://huggingface.co/bartowski/Qwen_Qwen3-1.7B-GGUF/resolve/main/Qwen_Qwen3-1.7B-Q4_K_M.gguf",
        "72c5c3cb38fa32d5256e2fe30d03e7a64c6c79e668ad84057e3bd66e250b24fb"),
    "granite-1b": (
        "https://huggingface.co/ibm-granite/granite-4.0-h-1b-GGUF/resolve/main/granite-4.0-h-1b-Q4_K_M.gguf",
        "da3d737121a96f3c9a316685212376257a7f167b74380855666dd488d6af3bcb"),
    "eurollm-1.7b": (
        "https://huggingface.co/QuantFactory/EuroLLM-1.7B-Instruct-GGUF/resolve/main/EuroLLM-1.7B-Instruct.Q4_K_M.gguf",
        "f22ab4b628f6e3cd12ec2e5aa6d1e460be2fa83f25cb6a8f5dd6d4d77b285b66"),
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    name = sys.argv[1]
    url, expected = MODELS[name]
    cache = Path("model-cache")
    cache.mkdir(exist_ok=True)
    path = cache / (name + ".gguf")
    if not path.exists():
        urllib.request.urlretrieve(url, path)
    digest = sha256(path)
    print("model", name, "sha256", digest, "expected", expected, flush=True)
    if expected and digest != expected:
        raise SystemExit("hash mismatch")
    from llama_cpp import Llama
    sample = json.loads(Path(
        "scripts/observatorio/data-sombra/ia-sample.json").read_text())[:10]
    t0 = time.monotonic()
    llm = Llama(model_path=str(path), n_ctx=4096, n_threads=4, verbose=False)
    print("load_seconds", round(time.monotonic() - t0, 1), flush=True)
    results = []
    for item in sample:
        text = item["zone_text"][:6000]
        t0 = time.monotonic()
        out = llm.create_chat_completion(
            messages=[
                {"role": "system", "content":
                 "JSON only. Extract free_plan_exists, paid_from, "
                 "card_required, trial_days, limits, citations. "
                 "Unknown honest if absent. Citation literal exact "
                 "substring for known fields. /no_think"},
                {"role": "user", "content": text}],
            temperature=0, max_tokens=250)
        elapsed = time.monotonic() - t0
        raw = out["choices"][0]["message"]["content"]
        try:
            parsed = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
            valid = True
        except Exception:
            parsed, valid = {}, False
        citations = parsed.get("citations") or {}
        if not isinstance(citations, dict):
            citations = {}
        verified = sum(1 for v in citations.values()
                       if isinstance(v, str) and v in text)
        row = {"service_id": item["service_id"],
               "seconds": round(elapsed, 1), "valid_json": valid,
               "citations": len(citations), "verified": verified,
               "parsed": parsed}
        results.append(row)
        print(row["service_id"], row["seconds"], valid,
              verified, "/", len(citations), flush=True)
    Path(f"results-{name}.json").write_text(json.dumps(
        {"model": name, "sha256": digest, "results": results},
        indent=1, ensure_ascii=False) + "\n")
    print("avg_seconds", round(sum(r["seconds"] for r in results) / 10, 1),
          "max_seconds", max(r["seconds"] for r in results),
          "valid", sum(r["valid_json"] for r in results),
          "citations_verified", sum(r["verified"] for r in results),
          "/", sum(r["citations"] for r in results))


if __name__ == "__main__":
    main()
