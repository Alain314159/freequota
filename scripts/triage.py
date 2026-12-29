#!/usr/bin/env python3
"""Auto-triage pending bot flags: dismiss high-confidence noise only.

The manual queue is the bottleneck (98 flags on 2026-12-18, most of
them dynamic-page noise). This script removes a flag from
data/pending-flags.json ONLY when the evidence in the flag itself
proves the change is volatile noise:

* the stored diff itself is identical once volatile JSON-LD keys
  (reviewCount, ratingValue, dateModified, image/logo URLs, ...) are
  stripped, and the diff is not truncated -- the Aragon/FaceApp flag
  class. Excerpt equality alone is NOT enough: excerpts are truncated
  pricing-line subsets, and a real price change can hide outside them
  (a $12->$10 change proved this). Truncated/inconclusive flags stay
  pending; if only volatile keys changed, the fixed bot auto-resolves
  them on its next run via canonical snapshot comparison;
* every changed token in the diff is a volatile key/value, a date, or
  a review/rating counter;
* the flag is a superseded duplicate (a newer flag for the same
  service exists) or expired (>30 days; the snapshot is still held,
  so a still-changed page re-flags fresh) -- logged queue-pruned,
  never as proven noise, so its hash is never suppressed;
* the stored full-diff proof (change_class from
  check.classify_change, computed before snippet capping) shows a
  volatile/menu/reorder/text-only change with zero price/digit
  units -- valid even when the snippet itself is truncated.

Everything else stays pending for a human. Triage NEVER edits
services.json, snapshots, or limits: a real change can only be
applied by a reviewer reading the official page. Dismissals carry
new_hash into the log; check.py suppresses that exact page text
and advances the snapshot to it on the next run (any further
change re-flags). Every dismissal is
appended to data/triage-log.json with its reason and canonical
diff_relevance score (scripts/system_improvements.py -- import it,
don't re-implement keyword heuristics).

Usage: python3 scripts/triage.py [--dry-run] [--today YYYY-MM-DD]
Stdlib only, no network.
"""
import argparse
from collections import Counter
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import (DIFF_FORMAT, PROOF_NOISE_CLASSES, SHUTDOWN_VETO,  # noqa: E402
                   canonical_for_compare, is_bare_limit_line,
                   is_noise_token as _is_noise_token, prune_pending)
from system_improvements import diff_relevance, relevance_reasons  # noqa: E402
from pipeline_mode import old_bot_shadow  # noqa: E402

VOLATILE_TOKEN = re.compile(
    r"(reviewcount|ratingcount|ratingvalue|upvotecount|downvotecount|"
    r"answercount|commentcount|viewcount|likecount|followercount|"
    r"datemodified|datepublished|thumbnailurl)", re.I)
DATE_TOKEN = re.compile(
    r"^(\d{4}-\d{2}-\d{2}([t ]\d{2}:\d{2}(:\d{2})?)?|\d{1,2}/\d{1,2}/\d{2,4}|"
    r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?|"
    r"\d{1,2},?|\d{4})$", re.I)
COUNTER_CONTEXT = re.compile(
    r"(©|\bcopyright\b|\bupdated\b|\bago\b|\bjoined\b|\brated\b|"
    r"\b(users?|views?|reviews?|ratings?|stars?|votes?|downloads?|"
    r"subscribers?|followers?|customers?|members?|visitors?|signups?|"
    r"installs?|likes?|forks?|watchers?)\b|"
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b)",
    re.I)
# Any of these in the diff means "could be a real limit change":
# never auto-dismiss, however small the diff looks. Counter nouns
# alone (users/views/reviews) are not vetoes -- bare counter churn
# is noise -- but limit language around them is: "100 users
# included" -> "50 users included" must keep, exactly like credits.
PRICE_TOKEN = re.compile(
    r"(\$|€|£|\bfree\b|\bplan\b|\blimit\b|\bquota\b|\bcredits?\b|"
    r"\btokens?\b|\brequests?\b|\btier\b|\bpricing\b|\bprice\b|"
    r"\btrial\b|\bcard\b|\bincluded?\b|\bincludes?\b|\bup to\b|"
    r"\bmaximum\b|\bmax\b|\ballowance\b|\bcapacity\b|\bsupports?\b|"
    r"\bseats?\b|\bstorage\b|\bbandwidth\b|\bminutes?\b|\bhours?\b|"
    r"\bgb\b|\btb\b|\bmb\b|\bunlimited\b|\bmonth\b|\bmonthly\b|"
    r"\bannually\b|\byearly\b|\brequired\b|"
    r"per\s+(day|week|month|year|user|seat)|"
    r"/\s*(mo|day|week|month|year)\b|\busd\b|\beur\b|"
    r"\bshut\w*|\bclosing\b|\bclosure\b|\bdiscontinu\w*|\bsunset\w*|"
    r"end of life|\bremoved\b|no longer|\bdeprecat\w*|\bmigrat\w*|"
    r"export your data)", re.I)


def _changed_tokens(entry):
    """Tokens present in the new excerpt but not the old (and vice
    versa), from the stored excerpts -- the evidence a reviewer sees."""
    old = set((entry.get("old_excerpt") or "").split())
    new = set((entry.get("new_excerpt") or "").split())
    return old ^ new


def _diff_evidence(entry):
    """(minus_lines, plus_lines, truncated) from the stored diff."""
    diff = entry.get("diff_snippet") or ""
    minus, plus = [], []
    for line in diff.splitlines():
        if line.startswith("-") and not line.startswith("---"):
            minus.append(line[1:].strip())
        elif line.startswith("+") and not line.startswith("+++"):
            plus.append(line[1:].strip())
    # Exact diffs (diff_format="exact-canonical-v1") carry an explicit
    # completeness flag: any omitted/abbreviated change sets it, and
    # a complete diff proves noise even at the 2000-char cap. Legacy
    # queue entries have no flag: old diffs were capped at 2000 chars
    # in page order, so a diff at the cap may hide the changed token
    # and proves nothing.
    explicit = entry.get("diff_truncated")
    if isinstance(explicit, bool):
        truncated = explicit or "more changes truncated" in diff
    else:
        truncated = len(diff) >= 2000 or "more changes truncated" in diff
    return minus, plus, truncated


def _token_multiset(lines):
    return Counter(t.strip('",:{}[]()').lower()
                   for t in " ".join(lines).split())


def classify(entry):
    """(is_noise, reason). High-confidence noise only; default keep."""
    # Full-diff proof stored at flag time (check.classify_change):
    # computed before the snippet was capped, so truncation cannot
    # block it -- the deadlock that regrew the queue to 143 on
    # 2026-12-23. Cross-check the unit stats so a corrupt/inconsistent
    # proof never dismisses a signal-bearing flag.
    # Audit A1: shutdown/closure/removal text is never auto-dismissed,
    # whatever proof class a pre-fix flag carries.
    evidence_text = entry.get("diff_snippet") or " ".join(
        [entry.get("old_excerpt") or "", entry.get("new_excerpt") or ""])
    if SHUTDOWN_VETO.search(evidence_text):
        return False, "shutdown/closure/removal language; keeping"
    change_class = entry.get("change_class")
    if change_class in PROOF_NOISE_CLASSES:
        # Audit A8: proof stats must be present, exact ints and
        # internally consistent; missing fields (None) used to pass.
        stats = [entry.get(k) for k in
                 ("changed_units", "price_units", "digit_units",
                  "text_units")]
        if entry.get("diff_format") != DIFF_FORMAT or not all(
                isinstance(v, int) and not isinstance(v, bool)
                for v in stats) or stats[1] != 0 or stats[2] != 0 \
                or stats[0] != stats[1] + stats[2] + stats[3] \
                or stats[0] <= 0:
            return False, (f"change_class={change_class} proof stats "
                           f"missing/inconsistent; keeping")
        return True, (f"full-diff proof: {change_class}-only change "
                      f"({entry.get('changed_units')} units, no "
                      f"price/digit signal)")
    old = entry.get("old_excerpt") or ""
    new = entry.get("new_excerpt") or ""
    if not old or not new:
        # Uncomparable (legacy snapshot without text): needs a human.
        return False, "no baseline excerpt to diff"
    minus, plus, truncated = _diff_evidence(entry)
    diff_text = entry.get("diff_snippet") or ""
    if diff_text.startswith("(no line diff") or \
            diff_text.startswith("(no token diff"):
        if entry.get("diff_truncated") is not False:
            return False, ("no-diff diff without proven completeness; "
                           "keeping")
        return True, "stored diff shows no change after normalization"
    if minus or plus:
        if truncated:
            return False, ("diff evidence truncated; cannot prove noise "
                           "(auto-resolves next bot run if volatile-only)")
        if sorted(canonical_for_compare(l) for l in minus) == \
                sorted(canonical_for_compare(l) for l in plus):
            return True, ("diff identical after stripping volatile "
                          "JSON-LD keys")
        diff_text_all = " ".join(minus + plus)
        # Menu/feature-list reordering: identical token multiset, only
        # order moved. Vetoed by any price/limit language or any
        # digit-bearing token, so a plan-value swap ("Free 100 ...
        # Pro 1000" -> "Free 1000 ... Pro 100", same multiset) keeps.
        if _token_multiset(minus) == _token_multiset(plus) \
                and not PRICE_TOKEN.search(diff_text_all) \
                and not any(ch.isdigit() for ch in diff_text_all):
            return True, "diff is token reordering only (menu/list order)"
        diff_changed = set(" ".join(minus).split()) ^ \
            set(" ".join(plus).split())
        # A bare number change inside a pricing line ("100 credits" ->
        # "50 credits") has number-only changed tokens but is exactly
        # the signal we must keep: pricing/limit context anywhere in
        # the diff lines vetoes the counter-noise path, and the diff
        # must actually show counter/date context -- a context-free
        # number change proves nothing and stays pending.
        if diff_changed and not any(
                is_bare_limit_line(l) for l in minus + plus) \
                and not PRICE_TOKEN.search(diff_text_all) \
                and (COUNTER_CONTEXT.search(diff_text_all)
                     or VOLATILE_TOKEN.search(diff_text_all)) \
                and all(_is_noise_token(t) for t in diff_changed):
            return True, "diff changed tokens are only volatile counters/dates"
        return False, "diff contains non-noise changed tokens"
    # No diff evidence stored: fall back to excerpt tokens, strictly.
    if canonical_for_compare(old) == canonical_for_compare(new):
        return False, "excerpts match after volatile strip but no diff evidence"
    changed = _changed_tokens(entry)
    if not changed:
        return False, "no excerpt token change but no diff evidence"
    if PRICE_TOKEN.search(" ".join(sorted(changed))):
        return False, "changed tokens include pricing/limit language"
    relevance = diff_relevance(old, new)
    if relevance > 0:
        return False, f"diff_relevance={relevance} ({', '.join(relevance_reasons(old, new))})"
    if all(_is_noise_token(t) for t in changed):
        return True, "changed tokens are only volatile counters/dates/URLs"
    return False, "changed tokens are not recognisable noise"

def triage(pending, today):
    """Returns (kept, dismissed_log_entries). Pure; no I/O."""
    # Lifecycle first (supersede/expire/priority), logging what it drops.
    kept, stats = prune_pending(list(pending), today)
    kept_ids = {id(e) for e in kept}
    log = []
    for entry in pending:
        if isinstance(entry, dict) and id(entry) not in kept_ids:
            # Audit A2: prune drops are UNREVIEWED, not proven noise.
            # Logging them auto-dismissed-noise made check.py suppress
            # the hash and advance the snapshot past unreviewed text.
            log.append(_log_entry(
                entry, today,
                "superseded duplicate or expired flag",
                action="queue-pruned"))
    still_pending = []
    for entry in kept:
        is_noise, reason = classify(entry)
        if is_noise:
            log.append(_log_entry(entry, today, reason))
        else:
            entry["triage"] = {"kept": reason, "date": today.isoformat()}
            still_pending.append(entry)
    return still_pending, log


def _log_entry(entry, today, reason, action="auto-dismissed-noise"):
    return {
        "date": today.isoformat(),
        "action": action,
        "service_id": entry.get("service_id"),
        "service": entry.get("service"),
        "flag_date": entry.get("date"),
        "check_kind": entry.get("check_kind"),
        "reason": reason,
        "diff_relevance": diff_relevance(entry.get("old_excerpt", ""),
                                         entry.get("new_excerpt", "")),
        "new_hash": entry.get("new_hash"),
    }


def _load(path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _atomic_write(path, payload):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true",
                    help="report classifications; write nothing")
    ap.add_argument("--today", help="override date (YYYY-MM-DD), for tests")
    ap.add_argument("--pending", default=str(DATA / "pending-flags.json"))
    ap.add_argument("--log", default=str(DATA / "triage-log.json"))
    args = ap.parse_args(argv)
    today = date.fromisoformat(args.today) if args.today else date.today()

    pending_path, log_path = Path(args.pending), Path(args.log)
    pending = _load(pending_path, [])
    kept, dismissed = triage(pending, today)
    for entry in dismissed:
        print(f"  noise  {entry['service_id']}: {entry['reason']}")
    for entry in kept:
        print(f"  keep   {entry.get('service_id')} "
              f"[priority {entry.get('priority')}]: "
              f"{entry.get('triage', {}).get('kept', '')}")
    print(f"triage: {len(pending)} pending -> {len(kept)} kept, "
          f"{len(dismissed)} auto-dismissed as noise"
          + (" (dry-run, nothing written)" if args.dry_run else ""))
    if args.dry_run:
        return 0
    if old_bot_shadow() and pending_path == DATA / "pending-flags.json":
        # Shadow (2026-12-29): report would-dismiss, touch nothing.
        _atomic_write(DATA / "bot-shadow-triage.json", {
            "date": today.isoformat(), "authority": "shadow-none",
            "pending": len(pending), "would_keep": len(kept),
            "would_dismiss": dismissed})
        print("triage: shadow mode, pending/log untouched")
        return 0
    log = _load(log_path, [])
    log.extend(dismissed)
    _atomic_write(pending_path, kept)
    _atomic_write(log_path, log)
    # Keep the heartbeat's pending counts honest after triage.
    status_path = DATA / "bot-status.json"
    if pending_path == DATA / "pending-flags.json" and status_path.exists():
        try:
            status = json.loads(status_path.read_text(encoding="utf-8"))
            status["pending_total"] = len(kept)
            status["pending_services"] = len(
                {e.get("service_id") for e in kept})
            status["pending_after_triage"] = len(kept)
            _atomic_write(status_path, status)
        except (OSError, ValueError):
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
