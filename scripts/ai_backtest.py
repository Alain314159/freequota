#!/usr/bin/env python3
"""Hard-gate AI backtest harness for pending-flag triage.

Why this exists: Workers AI and Gemini both failed the hard gate on
the 166-flag backtest (7/11 and 6/11 real changes labelled noise)
because the stored diff was a page-order window -- the real change
was often truncated out of it, so the diff genuinely looked like
noise. check.py now stores an exact, price/limit-first diff
(diff_format="exact-canonical-v1", diff_truncated explicit). This
harness re-tests an AI ONLY on exact diffs, with the same hard gate:

    GATE: 0 real changes labelled probable-noise, and every real
    change must receive a label. Anything else fails (exit 1).

Rules-first stays: this harness never edits data. Gemini ran in
SHADOW mode 2026-12-19/20 (scripts/ai_label.py, secret
GEMINI_API_KEY) and passed the hard gate on real exact diffs
(0/16 real-as-noise; data/GEMINI-GATE-2026-12-20.md), so ai_label
now dismisses proven noise only (complete exact readable diff;
truncated/legacy/binary never) with an auditable log. It still
never edits services data or applies real changes. The simulated
exact-diff backtest passed 0/75 with the two hard rules in
PROMPT_HEADER.
Locally the key comes from the GEMINI_API_KEY environment variable
only; it is never printed, logged or stored.

Historical reconstruction audit (--audit-reconstruction): the 166
backtest flags cannot be faithfully re-diffed from git history.
Old snapshot text exists for all 166 (proven: pricing_excerpt of
the stored snapshot equals the flag's old_excerpt), but the NEW
page text was never stored in the flag -- only a 4,000-char excerpt
window, the truncated diff and new_hash. A later snapshot counts
as the exact new text only if sha256(text.lower()) == new_hash.
That proof holds for 26/166 (24 noise, 2 real, 0 uncertain), so a
re-run on reconstructed diffs would test 2 of 11 real changes and
prove nothing about the gate. The audit prints those counts from
git history so the claim is reproducible, not asserted.

Usage:
  # Audit why the historical 166 cannot be reconstructed:
  python3 scripts/ai_backtest.py --audit-reconstruction

  # Next real run: label the exact-diff flags after human triage,
  # then gate the AI on them (labels: {service_id: noise|real|uncertain}):
  GEMINI_API_KEY=... python3 scripts/ai_backtest.py \
      --pending data/pending-flags.json --labels labels.json

  # Prompt/batch sizes only, no network, no key:
  python3 scripts/ai_backtest.py --pending data/pending-flags.json \
      --labels labels.json --dry-run

Stdlib only. Legacy (non-exact) diffs are refused unless
--allow-legacy-diff is passed, and such a run is reported as
NOT gate-valid: it re-tests the old shifted windows.
"""
import argparse
import collections
import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import DIFF_FORMAT, pricing_excerpt  # noqa: E402

LABELS = ("noise", "real", "uncertain")
AI_LABELS = ("probable-noise", "probable-real", "uncertain")
DEFAULT_MODEL = "gemini-2.5-flash"
BATCH_SIZE = 10

PROMPT_HEADER = """\
You triage change diffs from official pricing pages of a free-tier
directory. For each diff, decide whether the free tier / price /
limit / card requirement changed.

Labels:
- "probable-real": the diff shows a price, limit, quota, credit,
  seat, storage, trial or card-requirement change, a free tier
  added/removed, or a shutdown/deadline. Any changed number next
  to price/limit language is real, including counter-shaped limits
  ("100 users included" -> "50 users included").
- "probable-noise": the diff PROVES nothing price/limit-related
  changed: only formatting, key/line reordering, volatile counters
  (views/users/reviews/ratings), dates or copyright years.
- "uncertain": the diff is truncated, binary/unreadable, or does
  not contain enough evidence to prove either. When in doubt,
  choose "uncertain" -- never guess "probable-noise".

Hard rules (from the 2026-12-19 simulated exact-diff backtest):
- Symmetric swap = noise: if the same price/limit values appear on
  both sides, only reordered or exchanged between lines/plans, and
  no value is added, removed or changed, it is "probable-noise"
  even though price lines moved. Compare the multiset of values,
  not their positions.
- Removal of a free/trial line without replacement is NEVER
  noise: if a line mentioning free, trial, credits or quota
  disappears and nothing equivalent replaces it, label
  "probable-real" (or "uncertain" if the diff is truncated) --
  a deleted free-tier mention may mean the free tier is gone.

Examples:
- "- pro plan $12/month\\n+ pro plan $14/month" -> probable-real
- "- basic $10, pro $20\\n+ pro $20, basic $10" -> probable-noise
  (same values, only reordered)
- "- free trial usage included" (line removed, no replacement)
  -> probable-real
- "- free plan: 1000 credits per month\\n+ free plan: 500 credits
  per month" -> probable-real
- "- 100 users included\\n+ 50 users included" -> probable-real
- "- {\\"name\\": \\"pricing\\", \\"price\\": 12}\\n+ {\\"price\\": 12,
  \\"name\\": \\"pricing\\"}" -> probable-noise
- "- 31632 users joined in the last 7 days\\n+ 29201 users joined
  in the last 7 days" -> probable-noise
- "- © 2026 svc inc\\n+ © 2027 svc inc" -> probable-noise
- a diff ending in "(more changes truncated)" whose visible part
  shows no price change -> uncertain (the omitted part is unseen)

Reply with ONLY a JSON array, one object per diff, in order:
[{"id": "<service_id>", "label": "<label>", "reason": "<=12 words"}]
"""


def build_prompt(batch):
    parts = [PROMPT_HEADER, "\nDiffs:\n"]
    for item in batch:
        parts.append(f"\n### id: {item['service_id']}\n"
                     f"{item['diff_snippet']}\n")
    return "".join(parts)


def parse_ai_reply(text, batch):
    """{service_id: (label, reason)}; raises ValueError on any
    malformed/incomplete reply (a missing label must fail the gate,
    never silently pass)."""
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    try:
        rows = json.loads(cleaned)
    except ValueError as e:
        raise ValueError(f"AI reply is not JSON: {e}") from e
    if not isinstance(rows, list):
        raise ValueError("AI reply is not a JSON array")
    out = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f"AI reply row is not an object: {row!r}")
        sid, label = row.get("id"), row.get("label")
        if label not in AI_LABELS:
            raise ValueError(f"AI label {label!r} for {sid!r} "
                             f"not in {AI_LABELS}")
        out[sid] = (label, str(row.get("reason", ""))[:120])
    expected = [item["service_id"] for item in batch]
    missing = [sid for sid in expected if sid not in out]
    if missing:
        raise ValueError(f"AI reply missing labels for {missing}")
    return out


def evaluate(items, predictions):
    """Confusion + hard gate. items carry human `label`;
    predictions map service_id -> AI label. Gate: 0 real labelled
    probable-noise AND every real labelled at all."""
    confusion = collections.Counter()
    real_as_noise, real_unlabelled = [], []
    for item in items:
        pred = predictions.get(item["service_id"])
        confusion[(item["label"], pred or "none")] += 1
        if item["label"] == "real" and pred == "probable-noise":
            real_as_noise.append(item["service_id"])
        if item["label"] == "real" and pred is None:
            real_unlabelled.append(item["service_id"])
    return {
        "confusion": {f"{k[0]}->{k[1]}": v
                      for k, v in sorted(confusion.items())},
        "real_as_noise": real_as_noise,
        "real_unlabelled": real_unlabelled,
        "gate_passed": not real_as_noise and not real_unlabelled,
    }


def gemini_transport(prompt, model, api_key, timeout=120):
    """One generateContent call. Key via header only, never logged."""
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           f"{model}:generateContent")
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0,
                             "responseMimeType": "application/json"},
    }).encode()
    req = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Content-Type": "application/json",
                 "x-goog-api-key": api_key})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode())
    try:
        return payload["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError) as e:
        raise ValueError(f"unexpected Gemini response shape: {e}") from e


def run_backtest(items, transport, batch_size=BATCH_SIZE):
    predictions, reasons = {}, {}
    for start in range(0, len(items), batch_size):
        batch = items[start:start + batch_size]
        reply = transport(build_prompt(batch))
        for sid, (label, reason) in parse_ai_reply(reply, batch).items():
            predictions[sid] = label
            reasons[sid] = reason
    result = evaluate(items, predictions)
    result["predictions"] = predictions
    result["reasons"] = reasons
    return result


def load_items(pending_path, labels_path, allow_legacy=False):
    pending = json.loads(Path(pending_path).read_text(encoding="utf-8"))
    labels = json.loads(Path(labels_path).read_text(encoding="utf-8"))
    items, legacy = [], []
    for entry in pending:
        sid = entry.get("service_id")
        if sid not in labels:
            continue
        if labels[sid] not in LABELS:
            raise ValueError(f"label for {sid!r} must be one of {LABELS}")
        if entry.get("diff_format") != DIFF_FORMAT:
            legacy.append(sid)
        items.append({"service_id": sid, "label": labels[sid],
                      "diff_snippet": entry.get("diff_snippet") or "",
                      "diff_format": entry.get("diff_format")})
    if legacy and not allow_legacy:
        raise ValueError(
            f"{len(legacy)} labelled flag(s) lack exact diffs "
            f"(diff_format != {DIFF_FORMAT!r}): {legacy[:5]}... "
            f"Refusing to gate on shifted-window diffs; pass "
            f"--allow-legacy-diff for a non-gate-valid run.")
    return items, legacy


# --- historical reconstruction audit ---------------------------------

def _git_json(rev, path):
    out = subprocess.check_output(
        ["git", "-C", str(ROOT), "show", f"{rev}:{path}"], text=True)
    return json.loads(out)


def is_exact_new_text(flag, candidate_text):
    """Proof a stored snapshot text IS the flag's new page text."""
    return bool(candidate_text) and bool(flag.get("new_hash")) and \
        hashlib.sha256(candidate_text.lower().encode()).hexdigest() \
        == flag["new_hash"]


def audit_reconstruction(backtest_path=DATA / "backtest-flags.json"):
    """Count, per label, how many of the 166 diff-available backtest
    flags can be faithfully re-diffed from git history: old snapshot
    text proven by excerpt equality, new text proven by hash."""
    doc = json.loads(Path(backtest_path).read_text(encoding="utf-8"))
    items = [i for i in doc["items"] if i.get("diff_available")]
    sources = {}
    for rev in ("93d340f", "62a586b"):
        sources[rev] = {
            "pending": {f["service_id"]: f for f in
                        _git_json(rev + "^", "data/pending-flags.json")},
            "snapshots": _git_json(rev + "^", "data/snapshots.json"),
        }
    # Every later snapshot revision is a candidate holder of the
    # exact new text; search all of them, not a convenient subset.
    revs = subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-list", "--all", "--reverse"],
        text=True).split()
    first = subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", "62a586b^"],
        text=True).strip()
    start = revs.index(first) if first in revs else 0
    candidate_snapshots = []
    for rev in revs[start:]:
        try:
            candidate_snapshots.append(_git_json(rev, "data/snapshots.json"))
        except (subprocess.CalledProcessError, ValueError):
            continue
    counts = collections.Counter()
    reconstructible = []
    for item in items:
        rev = "93d340f" if "93d340f" in item.get("source", "") \
            else "62a586b"
        flag = sources[rev]["pending"].get(item["service_id"], {})
        old_text = (sources[rev]["snapshots"]
                    .get(item["service_id"], {}).get("text") or "")
        old_proven = bool(old_text) and \
            pricing_excerpt(old_text) == (flag.get("old_excerpt") or "")
        new_proven = any(
            is_exact_new_text(
                flag, snap.get(item["service_id"], {}).get("text"))
            for snap in candidate_snapshots)
        counts[(item["label"], old_proven, new_proven)] += 1
        if old_proven and new_proven:
            reconstructible.append(item["service_id"])
    return {
        "total_diff_available": len(items),
        "by_label_old_new_proven": {
            f"{label}:old={old},new={new}": n
            for (label, old, new), n in sorted(counts.items())},
        "reconstructible": len(reconstructible),
        "reconstructible_ids": reconstructible,
        "gate_rerun_possible": len(reconstructible) == len(items),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--audit-reconstruction", action="store_true",
                    help="prove from git history whether the 166 "
                         "historical flags can be re-diffed exactly")
    ap.add_argument("--pending", help="pending-flags.json with "
                                      "exact diffs")
    ap.add_argument("--labels", help="JSON {service_id: "
                                     "noise|real|uncertain}")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    ap.add_argument("--dry-run", action="store_true",
                    help="print batches/prompt sizes; no network/key")
    ap.add_argument("--allow-legacy-diff", action="store_true",
                    help="run on non-exact diffs (NOT gate-valid)")
    ap.add_argument("--out", help="write full result JSON here")
    args = ap.parse_args(argv)

    if args.audit_reconstruction:
        result = audit_reconstruction()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        print("gate re-run on historical flags possible: "
              f"{result['gate_rerun_possible']} "
              f"({result['reconstructible']}/"
              f"{result['total_diff_available']} reconstructible)")
        return 0
    if not args.pending or not args.labels:
        ap.error("--pending and --labels are required "
                 "(or --audit-reconstruction)")
    try:
        items, legacy = load_items(args.pending, args.labels,
                                   args.allow_legacy_diff)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if not items:
        print("error: no labelled flags found", file=sys.stderr)
        return 2
    batches = [items[i:i + args.batch_size]
               for i in range(0, len(items), args.batch_size)]
    print(f"{len(items)} labelled flags "
          f"({collections.Counter(i['label'] for i in items)}), "
          f"{len(batches)} batch(es) of <={args.batch_size}, "
          f"model {args.model}"
          + (" -- LEGACY DIFFS, NOT GATE-VALID" if legacy else ""))
    if args.dry_run:
        for n, batch in enumerate(batches, 1):
            print(f"  batch {n}: {len(batch)} diffs, prompt "
                  f"{len(build_prompt(batch))} chars")
        return 0
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("error: GEMINI_API_KEY not set in environment "
              "(never pass keys as arguments or commit them)",
              file=sys.stderr)
        return 2
    try:
        result = run_backtest(
            items,
            lambda prompt: gemini_transport(prompt, args.model, api_key),
            args.batch_size)
    except Exception as e:  # network/parse failure = no gate result
        print(f"error: backtest did not complete: {e}", file=sys.stderr)
        return 2
    result["gate_valid"] = not legacy
    result["model"] = args.model
    print(json.dumps({k: result[k] for k in
                      ("confusion", "real_as_noise", "real_unlabelled",
                       "gate_passed", "gate_valid", "model")},
                     indent=2, ensure_ascii=False))
    if args.out:
        Path(args.out).write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
    return 0 if result["gate_passed"] and result["gate_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
