#!/usr/bin/env python3
"""Validate data/services.json against the dataset schema.

Errors (exit 1) are things that break consumers or contradict the
schema's own definitions: missing required fields, duplicate ids or
duplicate (normalised) names, duplicate keys inside a JSON object,
non-slug ids, unsafe url/source_url (anti-SSRF: https only, no
userinfo, no localhost/.local/.internal host, no private/reserved IP
literal), values outside the closed enums (category, use_cases,
access_type, specialty, quality_tier -- adding a category/use_case
means adding it here deliberately, not inventing a near-duplicate in
the data), wrong types (card_required must be bool|null,
has_free_tier bool, use_cases a non-empty list), malformed or
impossibly future verified_at dates, placeholder strings such as
free_models: "None", benchmark/regions without their source URL (or
vice versa), and cross-field contradictions (has_free_tier=true with
a trial-only expires, has_free_tier=false with expires="never", a
free_tier that starts "No free tier." while has_free_tier=true,
has_free_tier=true whose own text explicitly says trial/one-time
only / no recurring free tier or plan, has_free_tier=false whose
free_tier starts "Free tier" without a one-time/trial clarification,
and changes.json schema breaks (summary starting with "{" -- a raw
dict repr -- or containing "None ->", exact duplicate entries, or
entries not sorted by date descending).

Warnings (exit stays 0) are drift and review queues, not breakage:
explicit-null vs missing counts per field (they mean different
things -- see below), unknown fields, stale verified_at buckets,
duplicate url/source_url shared by two ids, singleton categories,
non-canonical free-text expires values, tracking parameters or
fragments in URLs, and entries marked has_free_tier=true whose own
text mentions shutdown/discontinuation/closed sign-ups (dead-service
risk a human must re-check; the text often describes a predecessor,
so this is never auto-fixed), has_free_tier=true entries whose text
mentions trial/one-time credits without explicitly negating a
recurring tier (often a recurring tier plus a one-time bonus --
review queue with a count, not an error), and changes.json entries
dated after the service's verified_at. Null means "checked, not stated on an
official page"; a missing optional field means "not checked / not
applicable". Both render the same, so the counts are printed split
so neither can grow unnoticed.

Usage: python3 scripts/validate.py [path/to/services.json]
(a sibling changes.json next to the services file is validated too)
"""
import ipaddress
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import parse_qsl, urlparse

ROOT = Path(__file__).resolve().parent.parent
# Strict slug: no leading/trailing/consecutive hyphens ("-x-", "a--b").
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ISO_DATE_IN_TEXT = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
# Own-text signals that a supposedly-live free tier may be dead,
# winding down, or closed to new users. Warning only: several entries
# legitimately mention a discontinued predecessor/successor.
DEAD_RISK_RE = re.compile(
    r"shut ?down|discontinued|end of life|sunset|winding down|"
    r"sign-?ups? (?:reported )?closed|closed to new|maintenance mode|"
    r"no longer available",
    re.IGNORECASE,
)

REQUIRED_FIELDS = (
    "id", "name", "category", "tagline", "free_tier", "card_required",
    "expires", "url", "source_url", "verified_at", "has_free_tier",
    "access_type", "paid_from", "use_cases", "specialty",
)
OPTIONAL_STRING_FIELDS = (
    "notes", "decision_notes", "free_models", "paid_models",
    "context_window", "benchmark", "best_for", "regions", "over_limit_behavior",
)
OPTIONAL_BOOL_FIELDS = (
    "trains_on_data_free", "ads_free_tier", "commercial_use_free",
    "watermark_free", "is_free_model_benchmarked",
)
REGION_SCOPES = {"unknown", "terms-restricted", "supported-list", "excluded-list"}
# check_url: optional secondary official page the bot hashes only when
# source_url cannot be fetched (see scripts/check.py docstring). Same
# anti-SSRF rules as every other URL the bot may fetch.
OPTIONAL_URL_FIELDS = ("benchmark_source_url", "regions_source_url", "check_url")
KNOWN_FIELDS = set(
    REQUIRED_FIELDS + OPTIONAL_STRING_FIELDS + OPTIONAL_BOOL_FIELDS
    + OPTIONAL_URL_FIELDS + ("quality_tier", "region_scope",
                             "excluded_countries", "supported_country_count")
)

ACCESS_TYPES = {"api", "app", "both"}
SPECIALTIES = {"generalist", "specialist"}
QUALITY_TIERS = {"frontier", "strong", "good", "basic"}
# Closed enums (audit 2026-12-18, data/AUDIT-SCHEMA.md): 59 categories
# and 43 use_cases were in use, several of them near-duplicates
# (image/ai-image-editing, translation/ai-translation, ...). Free
# invention is how that happened; a genuinely new value is added
# here in the same PR that first uses it.
CATEGORIES = {
    "ai-agents", "ai-app", "ai-audio", "ai-coding", "ai-data",
    "ai-design", "ai-ecommerce", "ai-education", "ai-finance",
    "ai-health", "ai-image-editing", "ai-infra", "ai-legal",
    "ai-marketing", "ai-presentations", "ai-productivity",
    "ai-real-estate", "ai-resume", "ai-support", "ai-translation",
    "ai-video", "ai-writing", "analytics", "auth", "chat", "ci",
    "cms", "database", "design", "docs", "email", "embeddings",
    "error-tracking", "feature-flags", "forms", "hosting", "image",
    "llm-api", "maps", "monitoring", "music-audio", "observability",
    "ocr", "other-dev", "payments", "queues", "scheduling",
    "scraping", "search-api", "secrets", "security", "sms", "speech",
    "storage", "testing", "translation", "uptime", "video",
    "workflow-automation",
}
USE_CASES = {
    "agents", "analytics", "auth", "automation", "career", "chat",
    "ci", "cms", "code", "data", "database", "design", "docs",
    "ecommerce", "email", "finance", "forms", "health", "hosting",
    "images", "legal", "maps", "marketing", "meetings", "monitoring",
    "music", "payments", "presentations", "productivity", "queues",
    "real-estate", "realtime", "research", "scheduling", "security",
    "storage", "study", "support", "testing", "translate", "video",
    "voice", "write",
}
PLACEHOLDER_STRINGS = {
    "none", "null", "n/a", "unknown", "tbd", "-", "—", "?",
    "not stated", "not specified", "not available", "not disclosed",
}
# Canonical expires spellings; anything else is free text (102/456
# non-null values at audit time) and counted as a warning so the
# vocabulary cannot keep fragmenting unnoticed.
CANONICAL_EXPIRES = {"never", "monthly reset", "daily reset"}
TRIAL_EXPIRES_RE = re.compile(r"^trial \d+ days$")


def is_canonical_expires(value: str) -> bool:
    return value in CANONICAL_EXPIRES or bool(TRIAL_EXPIRES_RE.match(value))


# Explicit text saying the offer is trial/one-time *only* (no standing
# free tier). Keep in sync with _CLEAR_ONLY_RE / _expires_one_time_only
# in scripts/export_dataset.py, which derives offer_type from the
# same signals: explicit-only text with has_free_tier=true is an
# error here and offer_type="unknown" there.
EXPLICIT_TRIAL_OR_ONE_TIME_ONLY_RE = re.compile(
    r"^(trial only|one-time trial)\b"
    r"|\bno (recurring|perpetual|standing|ongoing) (monthly )?(free )?(tier|plan)\b"
    r"|\bno recurring free\b",
    re.IGNORECASE,
)
RECURRING_CUE_RE = re.compile(
    r"\b(monthly|daily|weekly|per month|per day|per week|/month|/mo\b|"
    r"/day|unlimited|forever|reset|every month|every day|each month|"
    r"each day)\b",
    re.IGNORECASE,
)
# Broader trial/one-time mention: often a recurring tier plus a
# one-time bonus, so this is a counted review warning, never an error.
TRIAL_OR_ONE_TIME_MENTION_RE = re.compile(
    r"\b(trial|one-time|one-off|sign-?up (?:credit|bonus)|"
    r"welcome credits?|lifetime (?:credit|allowance|cap)|"
    r"does not replenish|do not refresh|no refresh|does not renew|"
    r"do not renew|never renew|no renewal)\b",
    re.IGNORECASE,
)


def explicit_trial_or_one_time_only(s: dict) -> bool:
    """Own text explicitly negates a standing free tier."""
    free_tier = s.get("free_tier") if isinstance(s.get("free_tier"), str) else ""
    expires = s.get("expires") if isinstance(s.get("expires"), str) else ""
    return bool(EXPLICIT_TRIAL_OR_ONE_TIME_ONLY_RE.search(free_tier)
                or re.match(r"trial \d", expires, re.IGNORECASE))


def expires_one_time_only(s: dict) -> bool:
    """expires says one-time/non-replenishing, free_tier shows no
    recurring cue. Ambiguous enough to warn, not error: expires may
    describe a credit that coexists with standing features."""
    expires = (s.get("expires") or "").strip() \
        if isinstance(s.get("expires"), str) else ""
    if "unconfirmed" in expires.lower():
        return False
    if not re.match(r"one-time\b", expires, re.IGNORECASE) \
            and "does not replenish" not in expires.lower():
        return False
    free_tier = s.get("free_tier") if isinstance(s.get("free_tier"), str) else ""
    return not RECURRING_CUE_RE.search(free_tier)


def normalised_name(name: str) -> str:
    """Case/punctuation/accent-insensitive name for duplicate checks."""
    decomposed = unicodedata.normalize("NFKD", name.lower())
    ascii_only = "".join(c for c in decomposed if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", ascii_only).strip()


def url_error(value: object) -> str | None:
    """Anti-SSRF check for contributor-supplied URLs the bot will fetch.

    Returns None when safe, else a reason. Only https, no userinfo, and
    the host must not be localhost, a .local/.internal name, or a
    non-global (private/reserved/loopback/link-local/multicast) IP
    literal. DNS names are not resolved here -- check.py must still
    guard redirects/resolution at fetch time.
    """
    if not isinstance(value, str) or not value.strip():
        return "must be a non-empty https URL string"
    if any(ch.isspace() or ord(ch) < 0x20 for ch in value):
        return "URL contains whitespace/control characters"
    try:
        parsed = urlparse(value)
        host = parsed.hostname
        _ = parsed.port  # raises ValueError on a malformed port
    except ValueError as e:
        return f"unparseable URL ({e})"
    if parsed.scheme != "https":
        return f"scheme must be https, got {parsed.scheme!r}"
    if parsed.username or parsed.password:
        return "URL must not contain userinfo (user:pass@host)"
    if not host:
        return "URL has no host"
    host = host.rstrip(".").lower()
    if host == "localhost" or host.endswith(".localhost"):
        return "host must not be localhost"
    if host.endswith((".local", ".internal")):
        return "host must not end in .local/.internal"
    if "%" in host:
        return "host must not contain a zone id / percent-encoding"
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        # Reject numeric encodings resolvers may still treat as IPs
        # (2130706433, 0x7f000001, 0177.0.0.1) instead of DNS names.
        if re.fullmatch(r"[0-9.]+|0x[0-9a-f]+", host):
            return f"host is a non-standard IP encoding ({host})"
        return None  # ordinary DNS name
    if not ip.is_global:
        return f"host is a non-global IP literal ({host}); private/reserved/loopback addresses are forbidden"
    return None


def is_https_url(value: object) -> bool:
    return url_error(value) is None


def validate(services: object, changes: object = None) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(services, list):
        return ["top level: expected a JSON list of service objects"], warnings
    if not services:
        return ["top level: empty list; the dataset must not be empty"], warnings

    seen_ids: Counter = Counter()
    seen_names: dict[str, list[str]] = defaultdict(list)
    seen_urls: dict[str, list[str]] = defaultdict(list)
    seen_source_urls: dict[str, list[str]] = defaultdict(list)
    explicit_null: Counter = Counter()
    missing: Counter = Counter()
    unknown_fields: Counter = Counter()
    category_counts: Counter = Counter()
    stale_buckets: Counter = Counter()
    oldest_verified: date | None = None
    dead_risk: list[str] = []
    trial_one_time_mentions: list[str] = []
    verified_by_id: dict[str, str] = {}
    name_to_id: dict[str, str] = {}
    free_models_without_free_tier: list[str] = []
    noncanonical_expires = 0
    host_mismatch = 0
    today = date.today()

    for index, s in enumerate(services):
        if not isinstance(s, dict):
            errors.append(f"entry {index}: expected an object, got {type(s).__name__}")
            continue
        label = s.get("id") if isinstance(s.get("id"), str) else f"entry {index}"

        def err(field: str, message: str) -> None:
            errors.append(f"{label}: {field}: {message}")

        for field in REQUIRED_FIELDS:
            if field not in s:
                err(field, "required field missing")
        for field in s:
            if field not in KNOWN_FIELDS:
                unknown_fields[field] += 1
            if s[field] is None:
                explicit_null[field] += 1
        for field in KNOWN_FIELDS:
            if field not in s:
                missing[field] += 1
        # Whitespace drift in any string field (renderers do not trim).
        for field, value in s.items():
            if isinstance(value, str) and value != value.strip():
                err(field, "leading/trailing whitespace")

        sid = s.get("id")
        if not isinstance(sid, str) or not SLUG.match(sid):
            err("id", f"must be a strict slug ^[a-z0-9]+(-[a-z0-9]+)*$, got {sid!r}")
        else:
            seen_ids[sid] += 1
            if isinstance(s.get("verified_at"), str):
                verified_by_id[sid] = s["verified_at"]
        if isinstance(s.get("name"), str) and s["name"].strip():
            seen_names[normalised_name(s["name"])].append(str(label))
            if isinstance(sid, str):
                name_to_id[s["name"].strip().lower()] = sid
        if isinstance(s.get("category"), str):
            category_counts[s["category"]] += 1

        for field in ("name", "category", "tagline", "free_tier"):
            value = s.get(field)
            if not isinstance(value, str) or not value.strip():
                err(field, f"must be a non-empty string, got {value!r}")
        category = s.get("category")
        if isinstance(category, str) and category not in CATEGORIES:
            err("category", f"{category!r} is not a known category; reuse an "
                            "existing one or add it to CATEGORIES in validate.py")
        if isinstance(s.get("tagline"), str) and len(s["tagline"]) > 120:
            warnings.append(f"{label}: tagline: {len(s['tagline'])} chars (>120); "
                            "tagline is one line")
        if isinstance(s.get("free_tier"), str) and len(s["free_tier"]) > 500:
            warnings.append(f"{label}: free_tier: {len(s['free_tier'])} chars "
                            "(>500); move caveats to notes")

        for field in ("url", "source_url"):
            if field in s and (reason := url_error(s[field])):
                err(field, f"unsafe URL {s[field]!r}: {reason}")
        for field in OPTIONAL_URL_FIELDS:
            if s.get(field) is not None and (reason := url_error(s[field])):
                err(field, f"unsafe URL {s[field]!r}: {reason}")
        for field in ("url", "source_url") + OPTIONAL_URL_FIELDS:
            value = s.get(field)
            if not isinstance(value, str) or url_error(value):
                continue
            parsed = urlparse(value)
            if parsed.netloc != parsed.netloc.lower():
                warnings.append(f"{label}: {field}: host not lowercase: {value!r}")
            tracking = [k for k, _ in parse_qsl(parsed.query)
                        if k.lower().startswith("utm_") or k.lower() in ("ref", "affiliate")]
            if tracking:
                warnings.append(f"{label}: {field}: tracking parameter(s) "
                                f"{tracking} in {value!r}; link the clean page")
            if parsed.fragment and field in ("source_url", "check_url"):
                warnings.append(f"{label}: {field}: fragment #{parsed.fragment} "
                                "is never sent to the server; the bot hashes "
                                "the whole page, anchor or not")
        if isinstance(s.get("url"), str):
            seen_urls[s["url"].rstrip("/").lower()].append(str(label))
        if isinstance(s.get("source_url"), str):
            seen_source_urls[s["source_url"].rstrip("/").lower()].append(str(label))
        if isinstance(s.get("url"), str) and isinstance(s.get("source_url"), str):
            url_host = (urlparse(s["url"]).hostname or "").removeprefix("www.")
            source_host = (urlparse(s["source_url"]).hostname or "").removeprefix("www.")
            if url_host and source_host and url_host != source_host:
                host_mismatch += 1

        if "card_required" in s and s["card_required"] is not None \
                and not isinstance(s["card_required"], bool):
            err("card_required", f"must be true, false or null, got {s['card_required']!r}")
        # Own note says the card value is null/unstated: the field must
        # agree (cycle19: 9 entries said null in notes, false in data).
        _note = " ".join(str(s.get(k) or "") for k in ("notes", "decision_notes"))
        # Cycle25: any bool (true or false) beside an own note saying
        # the card requirement is not stated is a contradiction
        # (34 entries; grain literally said "so null" with false).
        # Sudowrite shape ("no credit card (length/credits not
        # stated") is explicit no-card and must not match.
        if isinstance(s.get("card_required"), bool) and re.search(
                r"card_required is null|silent on a card|"
                r"card requirement[^.]{0,80}\b(not stated|not specified|"
                r"unknown|unclear|is null)\b|"
                r"whether[^.]{0,60}\bcard\b[^.]{0,30}\bnot stated\b|"
                r"(does not|did not|not) state[^.]{0,60}card requirement|"
                r"pages conflict on whether a card is required", _note, re.I):
            err("card_required", "bool but own note says card requirement "
                "is null/not stated/conflicting; use null")
        # Finite quota must not claim expires=never (cycle25:
        # durable/fellow/dora-ai finite totals said never).
        if s.get("has_free_tier") is True and \
                str(s.get("expires") or "").strip().lower() == "never" and \
                re.search(r"\bcredits? total\b|"
                          r"\blifetime of the account\b|"
                          r"\bcredits? at signup\b",
                          s.get("free_tier") or "", re.I):
            err("expires", "finite quota (total/lifetime/signup credits) "
                "must not say expires=never; state the finite terms")
        if "has_free_tier" in s and not isinstance(s["has_free_tier"], bool):
            err("has_free_tier", f"must be true or false, got {s['has_free_tier']!r}")
        for field in OPTIONAL_BOOL_FIELDS:
            if s.get(field) is not None and not isinstance(s[field], bool):
                err(field, f"must be true, false or null, got {s[field]!r}")

        for field in ("expires", "paid_from"):
            value = s.get(field)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                err(field, f"must be a non-empty string or null, got {value!r}")
            elif isinstance(value, str) and value.strip().lower() in PLACEHOLDER_STRINGS:
                err(field, f"placeholder {value!r}; use null when not stated officially")

        if s.get("access_type") not in ACCESS_TYPES:
            err("access_type", f"must be one of {sorted(ACCESS_TYPES)}, got {s.get('access_type')!r}")
        if s.get("specialty") not in SPECIALTIES:
            err("specialty", f"must be one of {sorted(SPECIALTIES)}, got {s.get('specialty')!r}")
        quality = s.get("quality_tier")
        if quality is not None and quality not in QUALITY_TIERS:
            err("quality_tier", f"must be one of {sorted(QUALITY_TIERS)} or absent, got {quality!r}")

        use_cases = s.get("use_cases")
        if not isinstance(use_cases, list) or not use_cases:
            err("use_cases", f"must be a non-empty list, got {use_cases!r}")
        else:
            for case in use_cases:
                if not isinstance(case, str) or not SLUG.match(case):
                    err("use_cases", f"entries must be strict slugs, got {case!r}")
                elif case not in USE_CASES:
                    err("use_cases", f"{case!r} is not a known use_case; reuse an "
                                     "existing one or add it to USE_CASES in validate.py")
            if len(set(use_cases)) != len(use_cases):
                err("use_cases", f"duplicate entries in {use_cases!r}")
            if len(use_cases) > 6:
                warnings.append(f"{label}: use_cases: {len(use_cases)} entries "
                                "(>6) dilutes search matching")

        verified = s.get("verified_at")
        if not isinstance(verified, str) or not DATE_RE.match(verified):
            err("verified_at", f"must be a YYYY-MM-DD date, got {verified!r}")
        else:
            try:
                parsed = date.fromisoformat(verified)
            except ValueError:
                err("verified_at", f"not a real calendar date: {verified!r}")
            else:
                age = (today - parsed).days
                if age < -1:
                    err("verified_at", f"{verified} is {-age} days in the future; "
                                       "a check cannot be verified before it happens")
                elif age == -1:
                    warnings.append(f"{label}: verified_at: {verified} is tomorrow "
                                    "(timezone ahead of the validator?)")
                else:
                    if oldest_verified is None or parsed < oldest_verified:
                        oldest_verified = parsed
                    for threshold in (90, 180, 365):
                        if age > threshold:
                            stale_buckets[threshold] += 1

        for field in OPTIONAL_STRING_FIELDS:
            value = s.get(field)
            if value is None:
                continue
            if not isinstance(value, str) or not value.strip():
                err(field, f"must be a non-empty string when present, got {value!r}")
            elif value.strip().lower() in PLACEHOLDER_STRINGS:
                err(field, f"placeholder {value!r}; omit the field or state the real value")

        if s.get("check_url") and s["check_url"] == s.get("source_url"):
            warnings.append(f"{label}: check_url duplicates source_url; "
                            "the fallback would fetch the same page")
        # Sourced-claim pairing is an error, not a warning: the dataset's
        # one rule is "no official source, no merge" (CONTRIBUTING.md).
        for value_field, source_field in (
            ("benchmark", "benchmark_source_url"),
            ("regions", "regions_source_url"),
        ):
            if s.get(value_field) and not s.get(source_field):
                err(value_field, f"present without {source_field}")
            if s.get(source_field) and not s.get(value_field):
                err(source_field, f"present without {value_field}; orphan source")
        if bool(s.get("quality_tier")) != bool(s.get("benchmark")):
            warnings.append(f"{label}: quality_tier/benchmark present without "
                            "the other; ratings should cite a benchmark")
        if "is_free_model_benchmarked" in s and s["is_free_model_benchmarked"] is not None \
                and not isinstance(s["is_free_model_benchmarked"], bool):
            err("is_free_model_benchmarked", "must be true, false or null (unknown)")
        if s.get("is_free_model_benchmarked") is not None and not s.get("benchmark"):
            err("is_free_model_benchmarked", "set without benchmark text to classify")
        if "region_scope" in s and s.get("region_scope") not in REGION_SCOPES:
            err("region_scope", f"must be one of {sorted(REGION_SCOPES)}")
        ec = s.get("excluded_countries", [])
        if not isinstance(ec, list) or any(not isinstance(c, str) or not re.fullmatch(r"[A-Z]{2}(?:-[A-Z0-9]{2})?", c) for c in ec):
            err("excluded_countries", "must be a list of ISO country codes")
        elif ec and not s.get("regions"):
            err("excluded_countries", "set without sourced regions text")
        scc = s.get("supported_country_count")
        if scc is not None and (not isinstance(scc, int) or isinstance(scc, bool) or scc <= 0):
            err("supported_country_count", "must be a positive integer or null")
        if s.get("benchmark") and not re.search(r"\b20\d\d\b", s["benchmark"]):
            warnings.append(f"{label}: benchmark: no year in the text; "
                            "benchmarks go stale silently without a date")

        # Cross-field contradictions against CONTRIBUTING definitions:
        # has_free_tier=true means a real recurring free tier (trial-only
        # and one-time-credit-only are false); expires="never" means a
        # standing free plan.
        has_free = s.get("has_free_tier")
        expires = s.get("expires")
        if isinstance(expires, str) and not is_canonical_expires(expires):
            noncanonical_expires += 1
        if has_free is True and isinstance(expires, str) \
                and re.match(r"trial\b", expires, re.IGNORECASE):
            err("expires", f"trial-only expiry {expires!r} but has_free_tier=true; "
                           "trial-only is has_free_tier=false, or expires must "
                           "describe the standing free plan")
        if has_free is False and expires == "never":
            err("expires", '"never" but has_free_tier=false; expires describes '
                           "how the free offer ends, and there is none")
        if has_free is True and isinstance(s.get("free_tier"), str) \
                and re.match(r"No free tier[.:]", s["free_tier"]):
            err("free_tier", "starts 'No free tier' but has_free_tier=true")
        if has_free is True and explicit_trial_or_one_time_only(s):
            err("free_tier", "text explicitly says trial/one-time only "
                             "(no recurring free tier/plan) but "
                             "has_free_tier=true; trial/one-time-only "
                             "is has_free_tier=false, or the text must "
                             "describe the standing free plan")
        elif has_free is True and (
                expires_one_time_only(s)
                or TRIAL_OR_ONE_TIME_MENTION_RE.search(
                    f"{s.get('free_tier') or ''} {expires or ''}")):
            # Mixed/ambiguous: often recurring tier + one-time bonus.
            # Counted warning below, not an error (would flag ~50).
            trial_one_time_mentions.append(str(label))
        if has_free is False and isinstance(s.get("free_tier"), str) \
                and s["free_tier"].startswith("Free tier") \
                and not re.search(r"one-time|one-off|\btrial\b",
                                  f"{s['free_tier']} {expires or ''}",
                                  re.IGNORECASE):
            err("free_tier", "starts 'Free tier' but has_free_tier=false "
                             "with no one-time/trial clarification; "
                             "state the one-time/trial nature or flip "
                             "has_free_tier")
        if has_free is True and isinstance(expires, str):
            for match in ISO_DATE_IN_TEXT.finditer(expires):
                try:
                    end = date.fromisoformat(match.group(1))
                except ValueError:
                    continue
                if end < today:
                    warnings.append(f"{label}: expires: date {end} already passed "
                                    "but has_free_tier=true; re-verify or retire")
        if has_free is False and s.get("free_models"):
            free_models_without_free_tier.append(str(label))
        if has_free is True:
            own_text = " ".join(
                str(s.get(f) or "") for f in ("free_tier", "notes", "expires")
            )
            if DEAD_RISK_RE.search(own_text):
                dead_risk.append(str(label))

    for sid, count in seen_ids.items():
        if count > 1:
            errors.append(f"{sid}: id: duplicate id, appears {count} times")
    for name, ids in sorted(seen_names.items()):
        if len(ids) > 1:
            errors.append(f"{', '.join(ids)}: name: duplicate normalised name {name!r}")
    # A shared url/source_url can be legitimate (two products, one
    # pricing page), so it is a review warning, not an error.
    for field, seen in (("url", seen_urls), ("source_url", seen_source_urls)):
        for url, ids in sorted(seen.items()):
            if len(ids) > 1:
                warnings.append(f"duplicate {field}: {', '.join(ids)} share {url}")

    total = len(services)
    for field in sorted(KNOWN_FIELDS):
        nulls, absent = explicit_null[field], missing[field]
        if nulls or absent:
            warnings.append(
                f"null/missing: {field}: {nulls + absent}/{total} "
                f"(explicit null={nulls}, missing={absent})"
            )
    for field, count in sorted(unknown_fields.items()):
        warnings.append(f"unknown field: {field}: on {count} entries (add it to the schema or remove it)")

    singletons = sorted(c for c, n in category_counts.items() if n == 1)
    if singletons:
        warnings.append(f"singleton categories ({len(singletons)}): "
                        f"{', '.join(singletons)}; merge into a neighbour or "
                        "grow them deliberately")
    if noncanonical_expires:
        warnings.append(f"expires: {noncanonical_expires} non-canonical free-text "
                        "values (canonical: never / monthly reset / daily reset "
                        "/ trial N days); see data/AUDIT-SCHEMA.md")
    if host_mismatch:
        warnings.append(f"url/source_url host differs on {host_mismatch}/{total} "
                        "entries (often docs vs pricing; review, not error)")
    if free_models_without_free_tier:
        warnings.append(
            f"free_models present but has_free_tier=false on "
            f"{len(free_models_without_free_tier)} entries "
            f"({', '.join(free_models_without_free_tier[:8])}"
            f"{', ...' if len(free_models_without_free_tier) > 8 else ''}); "
            "models may be trial/one-time only -- check the wording"
        )
    if dead_risk:
        warnings.append(
            f"dead-service risk: has_free_tier=true but own text mentions "
            f"shutdown/discontinued/closed sign-ups on {len(dead_risk)} entries: "
            f"{', '.join(dead_risk)}; re-verify each (some mention a predecessor)"
        )
    if trial_one_time_mentions:
        warnings.append(
            f"trial/one-time mention: has_free_tier=true but own text "
            f"mentions trial/one-time credits on "
            f"{len(trial_one_time_mentions)} entries "
            f"({', '.join(trial_one_time_mentions)}); often a recurring "
            "tier plus a one-time bonus -- review, not auto-error; "
            "explicit trial/one-time-only text is an error above"
        )
    if changes is not None:
        change_errors, change_warnings = validate_changes(
            changes, verified_by_id, name_to_id)
        errors.extend(change_errors)
        warnings.extend(change_warnings)
    if oldest_verified is not None:
        warnings.append(f"verified_at: oldest {oldest_verified} "
                        f"({(today - oldest_verified).days} days ago); "
                        + ", ".join(f">{t}d: {stale_buckets[t]}"
                                    for t in (90, 180, 365)))

    return errors, warnings


CHANGE_NAME_ALIASES = {
    "inception mercury api": "inception-labs-mercury",
    "mistral": "mistral-la-plateforme",
    "cockroachdb": "cockroachdb-cloud",
}


def validate_changes(changes: object,
                     verified_by_id: dict[str, str],
                     name_to_id: dict[str, str] | None = None
                     ) -> tuple[list[str], list[str]]:
    """Schema for data/changes.json (the public changes feed).

    Errors: not a list of objects, missing/non-string date/service/
    summary/source_url, malformed date, a summary that is a raw dict
    repr (starts with "{") or contains "None ->" (an unrendered
    diff), exact duplicate entries, or entries not sorted by date
    descending. Summaries must be human sentences written from the
    diff, never the diff object itself.
    Warning: a change dated after its service's verified_at (the
    feed claims a change newer than the last verification), counted
    in one line. Entries without service_id cannot be checked that
    way and are counted in the same line when it fires.
    """
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(changes, list):
        return ["changes: top level: expected a JSON list"], warnings
    seen_exact: Counter = Counter()
    dates: list[str] = []
    after_verified: list[str] = []
    without_service_id = 0
    for index, c in enumerate(changes):
        label = f"changes[{index}]"
        if not isinstance(c, dict):
            errors.append(f"{label}: expected an object, "
                          f"got {type(c).__name__}")
            continue
        if isinstance(c.get("service_id"), str):
            label = f"changes[{index}] {c['service_id']}"
        else:
            without_service_id += 1
        # service_id discipline: every change carries a slug id. A name
        # resolving to a dataset entry MUST carry that id; genuinely
        # historical entries (service no longer / never in the dataset)
        # carry their slug with historical: true, never null, so API
        # consumers always have a stable service_id.
        sid_value = c.get("service_id")
        resolvable = None
        if isinstance(c.get("service"), str):
            key = c["service"].strip().lower()
            resolvable = (name_to_id or {}).get(key) or CHANGE_NAME_ALIASES.get(key)
            if resolvable and resolvable not in verified_by_id and name_to_id:
                resolvable = None
        if resolvable and not sid_value:
            errors.append(
                f"{label}: service_id: {c.get('service')!r} resolves to "
                f"{resolvable!r} in the dataset; fill service_id "
                "(null is only for historical entries)")
        if sid_value is not None and not isinstance(sid_value, str):
            errors.append(f"{label}: service_id: must be a string or null")
        elif isinstance(sid_value, str) and name_to_id is not None \
                and sid_value not in verified_by_id \
                and c.get("historical") is not True:
            errors.append(
                f"{label}: service_id: {sid_value!r} is not in the dataset "
                "and entry is not marked historical")
        if isinstance(sid_value, str) and not SLUG.match(sid_value):
            errors.append(f"{label}: service_id: must be a slug")
        if not sid_value:
            errors.append(
                f"{label}: service_id: required (slug; historical entries "
                "keep their slug with historical: true)")
        seen_exact[json.dumps(c, sort_keys=True, ensure_ascii=False)] += 1
        for field in ("date", "service", "summary", "source_url"):
            if not isinstance(c.get(field), str) or not c[field].strip():
                errors.append(f"{label}: {field}: must be a non-empty string")
        change_date = c.get("date")
        if isinstance(change_date, str) and DATE_RE.match(change_date):
            try:
                date.fromisoformat(change_date)
            except ValueError:
                errors.append(f"{label}: date: not a real calendar "
                              f"date: {change_date!r}")
            else:
                dates.append(change_date)
                verified = verified_by_id.get(c.get("service_id") or "")
                if verified and change_date > verified:
                    after_verified.append(
                        f"{c['service_id']} change {change_date} > "
                        f"verified_at {verified}")
        elif isinstance(change_date, str):
            errors.append(f"{label}: date: must be YYYY-MM-DD, "
                          f"got {change_date!r}")
        summary = c.get("summary")
        if isinstance(summary, str):
            if summary.lstrip().startswith("{"):
                errors.append(f"{label}: summary: starts with '{{' "
                              "(raw dict repr); rewrite as a human "
                              "sentence from the diff")
            if "None ->" in summary:
                errors.append(f"{label}: summary: contains 'None ->' "
                              "(unrendered diff); state what was added "
                              "in words")
    duplicates = sum(n - 1 for n in seen_exact.values() if n > 1)
    if duplicates:
        errors.append(f"changes: {duplicates} exact duplicate "
                      "entr" + ("y" if duplicates == 1 else "ies"))
    if dates != sorted(dates, reverse=True):
        errors.append("changes: entries must be sorted by date "
                      "descending (newest first)")
    if after_verified:
        warnings.append(
            f"changes: {len(after_verified)} change(s) dated after "
            f"the service verified_at ({'; '.join(after_verified)}); "
            "re-verify the entry or correct the change date"
            + (f"; {without_service_id} change(s) without service_id "
               "not checked" if without_service_id else "")
        )
    return errors, warnings


def load_services(path: Path) -> object:
    """Parse JSON, rejecting duplicate keys inside any object.

    json.loads silently keeps the last duplicate key, so a hand-edited
    entry with two "free_tier" lines would validate against only one
    of them. That is exactly the kind of silent data loss a schema
    validator exists to catch.
    """
    def no_duplicates(pairs: list) -> dict:
        obj: dict = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate key {key!r} in JSON object")
            obj[key] = value
        return obj

    return json.loads(path.read_text(), object_pairs_hook=no_duplicates)


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else ROOT / "data" / "services.json"
    try:
        services = load_services(path)
    except Exception as e:
        print(f"error: cannot read {path}: {e}", file=sys.stderr)
        return 1
    changes = None
    changes_path = path.parent / "changes.json"
    if changes_path.exists():
        try:
            changes = load_services(changes_path)
        except Exception as e:
            print(f"error: cannot read {changes_path}: {e}", file=sys.stderr)
            return 1
    errors, warnings = validate(services, changes)
    for warning in warnings:
        print(f"warning: {warning}")
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    count = len(services) if isinstance(services, list) else 0
    if errors:
        print(f"validate: {count} services, {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    print(f"validate: {count} services, 0 errors, {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
