#!/usr/bin/env python3
"""Gemini labelling + proven-noise dismissal of pending flags.

Contract (Alain, 2026-12-19; gate passed 2026-12-20, see
data/GEMINI-GATE-2026-12-20.md): Gemini labels/orders the pending
queue and may DISMISS a flag only when every guard holds:

* ai_label == "probable-noise", AND
* exact diff (diff_format == check.DIFF_FORMAT), AND
* diff_truncated is False (a truncated diff proves nothing; in the
  gate sample Gemini labelled 3 truncated diffs noise, so this
  guard lives in code, not in the prompt), AND
* the diff is readable text (no control/binary characters).

Everything else stays queued. Gemini NEVER edits services data,
applies real changes or advances snapshots: a real change still
needs human evidence. Every dismissal is appended to
data/triage-log.json (action "ai-dismissed-noise", reason, model,
new_hash); check.py uses that hash to suppress re-flagging the
exact page text already judged noise, and only that text.
Output data/ai-labels.json lists every label with "discarded".

Only exact diffs are sent to the model -- legacy shifted-window
diffs are labelled "uncertain" locally without a call. No
GEMINI_API_KEY in env -> clean skip, exit 0, nothing dismissed.
Any API/parse failure -> exit 0 with a warning, nothing written
or dismissed (all-or-nothing; never blocks the daily bot).
Temperature 0 via ai_backtest.gemini_transport; batches of 10.
The key is read from the environment only, never printed/stored.
"""
import json
import os
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_backtest  # noqa: E402
from check import DIFF_FORMAT  # noqa: E402
from system_improvements import diff_relevance  # noqa: E402

ORDER = {"probable-real": 0, "uncertain": 1, "probable-noise": 2}


def _readable(diff):
    return all(ch in "\n\t" or ch.isprintable() for ch in diff)


def discardable(flag, ai_label):
    """True only for proven noise: Gemini noise + complete exact
    readable diff. Truncated/legacy/binary diffs can never prove
    noise, whatever the model said."""
    diff = flag.get("diff_snippet") or ""
    return (ai_label == "probable-noise"
            and flag.get("diff_format") == DIFF_FORMAT
            and flag.get("diff_truncated") is False
            and bool(diff.strip())
            and _readable(diff))


def label_flags(flags, transport, batch_size=ai_backtest.BATCH_SIZE):
    """[{service_id, ai_label, reason, priority}] sorted for triage.
    transport(prompt)->reply text; injectable for tests."""
    rows, exact = [], []
    for flag in flags:
        if flag.get("diff_format") == DIFF_FORMAT and \
                (flag.get("diff_snippet") or "").strip():
            exact.append({"service_id": flag["service_id"],
                          "diff_snippet": flag["diff_snippet"],
                          "priority": flag.get("priority")})
        else:
            rows.append({"service_id": flag["service_id"],
                         "ai_label": "uncertain",
                         "reason": "no exact diff; not sent to AI",
                         "priority": flag.get("priority")})
    for start in range(0, len(exact), batch_size):
        batch = exact[start:start + batch_size]
        reply = transport(ai_backtest.build_prompt(batch))
        parsed = ai_backtest.parse_ai_reply(reply, batch)
        for item in batch:
            label, reason = parsed[item["service_id"]]
            rows.append({"service_id": item["service_id"],
                         "ai_label": label, "reason": reason,
                         "priority": item["priority"]})
    rows.sort(key=lambda r: (ORDER[r["ai_label"]],
                             -(int(r["priority"])
                               if str(r["priority"]).isdigit() else 0),
                             r["service_id"]))
    return rows


def apply_labels(flags, rows, today, model):
    """(kept_flags, dismissal_log_entries, rows_with_discarded).
    Pure; no I/O. Dismisses only discardable() proven noise."""
    by_id = {r["service_id"]: r for r in rows}
    kept, log = [], []
    for flag in flags:
        row = by_id.get(flag.get("service_id"))
        if row is not None and discardable(flag, row["ai_label"]):
            row["discarded"] = True
            log.append({
                "date": today,
                "action": "ai-dismissed-noise",
                "service_id": flag.get("service_id"),
                "service": flag.get("service"),
                "flag_date": flag.get("date"),
                "check_kind": flag.get("check_kind"),
                "reason": row["reason"],
                "model": model,
                "diff_relevance": diff_relevance(
                    flag.get("old_excerpt", ""),
                    flag.get("new_excerpt", "")),
                "new_hash": flag.get("new_hash"),
            })
        else:
            if row is not None:
                row["discarded"] = False
            kept.append(flag)
    return kept, log, rows


def _atomic_write(path, payload):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False)
                   + "\n", encoding="utf-8")
    tmp.replace(path)


def _load(path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    pending_path = DATA / "pending-flags.json"
    flags = _load(pending_path, [])
    if not flags:
        print("ai-label: no pending flags, nothing to label")
        return 0
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ai-label: GEMINI_API_KEY not set; labelling skipped, "
              "nothing dismissed (bot unaffected)")
        return 0
    model = os.environ.get("GEMINI_MODEL", ai_backtest.DEFAULT_MODEL)
    try:
        rows = label_flags(
            flags,
            lambda prompt: ai_backtest.gemini_transport(
                prompt, model, api_key))
    except Exception as e:  # never blocks the bot, dismisses nothing
        print(f"::warning::ai-label failed, queue unlabelled and "
              f"nothing dismissed: {e}")
        return 0
    today = date.today().isoformat()
    kept, dismissals, rows = apply_labels(flags, rows, today, model)
    out = {"generated_at": datetime.now(timezone.utc).isoformat(),
           "model": model, "shadow_mode": False,
           "note": "Probable-noise with a complete exact diff is "
                   "dismissed and logged; real/uncertain/truncated/"
                   "legacy flags stay queued. Never edits data.",
           "labels": rows}
    # All-or-nothing: labels computed above; write state now.
    if dismissals:
        log_path = DATA / "triage-log.json"
        log = _load(log_path, [])
        log.extend(dismissals)
        _atomic_write(log_path, log)
        _atomic_write(pending_path, kept)
        status_path = DATA / "bot-status.json"
        if status_path.exists():
            try:
                status = json.loads(
                    status_path.read_text(encoding="utf-8"))
                status["pending_total"] = len(kept)
                status["pending_services"] = len(
                    {e.get("service_id") for e in kept})
                status["pending_after_triage"] = len(kept)
                _atomic_write(status_path, status)
            except (OSError, ValueError):
                pass
    _atomic_write(DATA / "ai-labels.json", out)
    counts = {k: sum(1 for r in rows if r["ai_label"] == k)
              for k in ORDER}
    print(f"ai-label: {len(rows)} flags labelled {counts}; "
          f"{len(dismissals)} proven-noise dismissed, "
          f"{len(kept)} kept queued")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
