#!/usr/bin/env python3
"""Gemini labelling + proven-noise dismissal of pending flags.

Contract (Alain, 2026-12-19; gate passed 2026-12-20, see
data/GEMINI-GATE-2026-12-20.md): Gemini labels/orders the pending
queue and may DISMISS a flag only when every guard holds:

* ai_label == "probable-noise", AND
* exact diff (diff_format == check.DIFF_FORMAT), AND
* the diff is complete, OR truncated with omitted_signal=False
  (check.py proved every price/digit unit is shown in full; the
  unseen remainder is signal-free text), AND
* the diff is readable text (no control/binary characters).

Everything else stays queued. Gemini NEVER edits services data or
applies real changes; dismissal advances the snapshot on the next
check run via exact-hash suppression. Every dismissal is appended
to data/triage-log.json (action "ai-dismissed-noise", reason,
model, new_hash). Output data/ai-labels.json lists every label
with "discarded" and a run "status".

Resilience (2026-12-23 queue regrowth: ai-labels.json was stale
since 2026-12-20 -- three daily runs produced nothing and nobody
could tell why): batches are isolated (one failed batch labels
its flags uncertain, the rest still dismiss), labels are cached
by (service_id, new_hash) in ai-labels.json so unchanged flags
never burn quota twice, new labels per run are capped
(MAX_NEW_LABELS, highest priority first), and ai-labels.json +
bot-status ai_* fields are written on EVERY run -- including
no-key and all-batches-failed -- so a dead Gemini step is visible
in the heartbeat instead of silently stale. No GEMINI_API_KEY ->
status "skipped-no-key", exit 0, nothing dismissed. Temperature 0
via ai_backtest.gemini_transport; batches of 10. The key is read
from the environment only, never printed/stored.
"""
import json
import os
import sys
import time
import urllib.error
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_backtest  # noqa: E402
from check import DIFF_FORMAT, SHUTDOWN_VETO  # noqa: E402
from system_improvements import diff_relevance  # noqa: E402
from pipeline_mode import old_bot_shadow  # noqa: E402

ORDER = {"probable-real": 0, "uncertain": 1, "probable-noise": 2}
MAX_NEW_LABELS = 80  # 8 batches/run; cache makes steady state ~new flags only
_CACHEABLE = ("probable-real", "probable-noise", "uncertain")


def _readable(diff):
    return all(ch in "\n\t" or ch.isprintable() for ch in diff)


def discardable(flag, ai_label):
    """True only for proven noise: Gemini noise + exact readable
    diff that is complete or truncated-without-omitted-signal.
    Legacy/binary diffs, and truncated diffs whose omitted part
    may carry price/digit signal, can never prove noise."""
    diff = flag.get("diff_snippet") or ""
    complete = flag.get("diff_truncated") is False or (
        flag.get("diff_truncated") is True
        and flag.get("omitted_signal") is False)
    return (ai_label == "probable-noise"
            and not SHUTDOWN_VETO.search(diff)
            and flag.get("diff_format") == DIFF_FORMAT
            and complete
            and bool(diff.strip())
            and _readable(diff))


def _priority(flag):
    try:
        return int(flag.get("priority"))
    except (TypeError, ValueError):
        return 0


def label_cache(previous, model=None):
    """{(service_id, new_hash): (label, reason)} from a prior
    ai-labels.json payload. Failure/deferred uncertain rows are
    not cached (they must retry); model judgements are. Audit B3:
    empty-reason rows are never cached (they stuck uncertain /
    dismissed unauditably forever), and a model change invalidates
    the cache (old judgements are not the new model's)."""
    if model and (previous or {}).get("model") not in (None, model):
        return {}
    cache = {}
    for row in (previous or {}).get("labels") or []:
        if not isinstance(row, dict):
            continue
        label, reason = row.get("ai_label"), row.get("reason") or ""
        if label not in _CACHEABLE or not row.get("new_hash") \
                or not str(reason).strip():
            continue
        if reason.startswith(("ai batch failed", "deferred",
                              "no exact diff")):
            continue
        cache[(row.get("service_id"), row["new_hash"])] = (label,
                                                           reason)
    return cache


def transport_with_retry(transport, sleep=time.sleep, backoff=2.0):
    """One retry with backoff on transient Gemini 429/5xx (audit
    B4: a single 503 cost 10 labels a full day). Other errors
    (timeouts, 4xx, malformed replies) propagate immediately so
    per-batch isolation and the step timeout still bound the run."""
    def call(prompt):
        try:
            return transport(prompt)
        except Exception as e:
            code = getattr(e, "code", None)
            if code != 429 and not (isinstance(code, int)
                                    and 500 <= code < 600):
                raise
            sleep(backoff)
            return transport(prompt)
    return call


def label_flags(flags, transport, batch_size=ai_backtest.BATCH_SIZE,
                cache=None, max_new=MAX_NEW_LABELS):
    """[{service_id, new_hash, ai_label, reason, priority}] sorted
    for triage. transport(prompt)->reply text; injectable.
    Per-batch failures degrade to uncertain for that batch only."""
    cache = cache or {}
    rows, exact = [], []
    for flag in flags:
        base = {"service_id": flag["service_id"],
                "new_hash": flag.get("new_hash"),
                "priority": flag.get("priority")}
        cached = cache.get((flag["service_id"], flag.get("new_hash")))
        if cached:
            rows.append({**base, "ai_label": cached[0],
                         "reason": cached[1], "cached": True})
        elif flag.get("diff_format") == DIFF_FORMAT and \
                (flag.get("diff_snippet") or "").strip():
            exact.append({**base,
                          "diff_snippet": flag["diff_snippet"]})
        else:
            rows.append({**base, "ai_label": "uncertain",
                         "reason": "no exact diff; not sent to AI"})
    # Highest priority first when capping new labels per run.
    exact.sort(key=lambda r: (-_priority(r), r["service_id"]))
    deferred, exact = exact[max_new:], exact[:max_new]
    for item in deferred:
        rows.append({"service_id": item["service_id"],
                     "new_hash": item["new_hash"],
                     "ai_label": "uncertain",
                     "reason": "deferred: per-run label cap",
                     "priority": item["priority"]})
    for start in range(0, len(exact), batch_size):
        batch = exact[start:start + batch_size]
        try:
            reply = transport(ai_backtest.build_prompt(batch))
            parsed = ai_backtest.parse_ai_reply(reply, batch)
            if any(not str(reason).strip()
                   for _label, reason in parsed.values()):
                raise ValueError("AI reply row with empty reason")
        except Exception as e:  # isolate: other batches still act
            for item in batch:
                rows.append({
                    "service_id": item["service_id"],
                    "new_hash": item["new_hash"],
                    "ai_label": "uncertain",
                    "reason": f"ai batch failed: {e}"[:160],
                    "priority": item["priority"]})
            continue
        for item in batch:
            label, reason = parsed[item["service_id"]]
            rows.append({"service_id": item["service_id"],
                         "new_hash": item["new_hash"],
                         "ai_label": label, "reason": reason,
                         "priority": item["priority"]})
    rows.sort(key=lambda r: (ORDER[r["ai_label"]],
                             -_priority(r), r["service_id"]))
    return rows


def apply_labels(flags, rows, today, model):
    """(kept_flags, dismissal_log_entries, rows_with_discarded).
    Pure; no I/O. Dismisses only discardable() proven noise."""
    # Audit B2: key by (service_id, new_hash), never service_id
    # alone -- two flags for one service must not share a verdict.
    by_key = {(r["service_id"], r.get("new_hash")): r for r in rows}
    for row in rows:
        row["discarded"] = False
    kept, log = [], []
    for flag in flags:
        row = by_key.get((flag.get("service_id"),
                          flag.get("new_hash")))
        if row is not None and str(row.get("reason") or "").strip() \
                and discardable(flag, row["ai_label"]):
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


def _write_state(rows, kept, dismissals, model, status, note):
    out = {"generated_at": datetime.now(timezone.utc).isoformat(),
           "model": model, "shadow_mode": old_bot_shadow(), "status": status,
           "note": note, "labels": rows}
    _atomic_write(DATA / "ai-labels.json", out)
    status_path = DATA / "bot-status.json"
    if status_path.exists():
        try:
            bot = json.loads(status_path.read_text(encoding="utf-8"))
            bot["pending_total"] = len(kept)
            bot["pending_services"] = len(
                {e.get("service_id") for e in kept})
            bot["pending_after_triage"] = len(kept)
            bot["ai_label_status"] = status
            bot["ai_dismissed_today"] = len(dismissals)
            bot["ai_labelled"] = len(rows)
            _atomic_write(status_path, bot)
        except (OSError, ValueError):
            pass


def main() -> int:
    pending_path = DATA / "pending-flags.json"
    flags = _load(pending_path, [])
    model = os.environ.get("GEMINI_MODEL", ai_backtest.DEFAULT_MODEL)
    if not flags:
        print("ai-label: no pending flags, nothing to label")
        _write_state([], [], [], model, "no-pending",
                     "Queue empty; nothing labelled.")
        return 0
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        # Visible, not silent: stale ai-labels.json hid a dead
        # Gemini step for three runs (2026-12-21..23).
        print("::warning::ai-label: GEMINI_API_KEY not set; "
              "labelling skipped, nothing dismissed")
        rows = [{"service_id": f["service_id"],
                 "new_hash": f.get("new_hash"),
                 "ai_label": "uncertain",
                 "reason": "deferred: no GEMINI_API_KEY",
                 "priority": f.get("priority"), "discarded": False}
                for f in flags]
        _write_state(rows, flags, [], model, "skipped-no-key",
                     "GEMINI_API_KEY not set; nothing dismissed.")
        return 0
    try:
        previous = _load(DATA / "ai-labels.json", {})
    except (OSError, ValueError):
        previous = {}
    rows = label_flags(
        flags,
        transport_with_retry(
            lambda prompt: ai_backtest.gemini_transport(
                prompt, model, api_key, timeout=60)),
        cache=label_cache(previous, model=model))
    today = date.today().isoformat()
    kept, dismissals, rows = apply_labels(flags, rows, today, model)
    failed = sum(1 for r in rows
                 if r["reason"].startswith("ai batch failed"))
    deferred = sum(1 for r in rows
                   if r["reason"].startswith("deferred"))
    status = ("partial-failure" if failed else
              "capped" if deferred else "ok")
    if failed:
        print(f"::warning::ai-label: {failed} flags in failed "
              f"batches labelled uncertain; other batches acted")
    if dismissals and old_bot_shadow():
        # Shadow (2026-12-29): labels only, no dismissal authority.
        for row in rows:
            row["would_discard"] = bool(row.get("discarded"))
            row["discarded"] = False
        kept, dismissals = flags, []
        print("ai-label: shadow mode, nothing dismissed")
    if dismissals:
        log_path = DATA / "triage-log.json"
        log = _load(log_path, [])
        log.extend(dismissals)
        _atomic_write(log_path, log)
        _atomic_write(pending_path, kept)
    _write_state(rows, kept, dismissals, model, status,
                 "Probable-noise with a complete exact diff (or "
                 "truncated with no omitted signal) is dismissed "
                 "and logged; real/uncertain/legacy flags stay "
                 "queued. Never edits services data.")
    counts = {k: sum(1 for r in rows if r["ai_label"] == k)
              for k in ORDER}
    print(f"ai-label: {len(rows)} flags labelled {counts} "
          f"status={status} failed={failed} deferred={deferred}; "
          f"{len(dismissals)} proven-noise dismissed, "
          f"{len(kept)} kept queued")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
