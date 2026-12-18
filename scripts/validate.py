#!/usr/bin/env python3
"""Validate data/services.json against the dataset schema.

Errors (exit 1): missing required fields, duplicate or non-slug ids,
unsafe url/source_url (anti-SSRF: https only, no userinfo, no
localhost/.local/.internal host, no private/reserved IP literal), values outside the access_type / specialty /
quality_tier enums, wrong types (card_required must be bool|null,
has_free_tier bool, use_cases a non-empty list), malformed verified_at
dates, and placeholder strings such as free_models: "None".

Warnings (exit stays 0): null/missing counts for optional and nullable
fields, unknown fields, future verified_at dates, and paired fields
present without their source URL. Null means "not stated on an official
page" in this dataset, so a high null count is information, not an
error -- but it is printed so it cannot grow unnoticed.

Usage: python3 scripts/validate.py [path/to/services.json]
"""
import ipaddress
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
SLUG = re.compile(r"^[a-z0-9-]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

REQUIRED_FIELDS = (
    "id", "name", "category", "tagline", "free_tier", "card_required",
    "expires", "url", "source_url", "verified_at", "has_free_tier",
    "access_type", "paid_from", "use_cases", "specialty",
)
OPTIONAL_STRING_FIELDS = (
    "notes", "decision_notes", "free_models", "paid_models",
    "context_window", "benchmark", "best_for", "regions",
)
OPTIONAL_BOOL_FIELDS = (
    "trains_on_data_free", "ads_free_tier", "commercial_use_free",
    "watermark_free",
)
# check_url: optional secondary official page the bot hashes only when
# source_url cannot be fetched (see scripts/check.py docstring). Same
# anti-SSRF rules as every other URL the bot may fetch.
OPTIONAL_URL_FIELDS = ("benchmark_source_url", "regions_source_url", "check_url")
KNOWN_FIELDS = set(
    REQUIRED_FIELDS + OPTIONAL_STRING_FIELDS + OPTIONAL_BOOL_FIELDS
    + OPTIONAL_URL_FIELDS + ("quality_tier",)
)

ACCESS_TYPES = {"api", "app", "both"}
SPECIALTIES = {"generalist", "specialist"}
QUALITY_TIERS = {"frontier", "strong", "good", "basic"}
PLACEHOLDER_STRINGS = {"none", "null", "n/a", "unknown", "tbd"}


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


def validate(services: object) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(services, list):
        return ["top level: expected a JSON list of service objects"], warnings

    seen_ids: Counter = Counter()
    null_counts: Counter = Counter()
    unknown_fields: Counter = Counter()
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
                null_counts[field] += 1
        for field in KNOWN_FIELDS:
            if field not in s:
                null_counts[field] += 1

        sid = s.get("id")
        if not isinstance(sid, str) or not SLUG.match(sid):
            err("id", f"must match ^[a-z0-9-]+$, got {sid!r}")
        else:
            seen_ids[sid] += 1

        for field in ("name", "category", "tagline", "free_tier"):
            value = s.get(field)
            if not isinstance(value, str) or not value.strip():
                err(field, f"must be a non-empty string, got {value!r}")
        if isinstance(s.get("category"), str) and not SLUG.match(s["category"]):
            err("category", f"must be a slug ^[a-z0-9-]+$, got {s['category']!r}")

        for field in ("url", "source_url"):
            if field in s and (reason := url_error(s[field])):
                err(field, f"unsafe URL {s[field]!r}: {reason}")
        for field in OPTIONAL_URL_FIELDS:
            if s.get(field) is not None and (reason := url_error(s[field])):
                err(field, f"unsafe URL {s[field]!r}: {reason}")

        if "card_required" in s and s["card_required"] is not None \
                and not isinstance(s["card_required"], bool):
            err("card_required", f"must be true, false or null, got {s['card_required']!r}")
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
                    err("use_cases", f"entries must be slugs ^[a-z0-9-]+$, got {case!r}")
            if len(set(use_cases)) != len(use_cases):
                err("use_cases", f"duplicate entries in {use_cases!r}")

        verified = s.get("verified_at")
        if not isinstance(verified, str) or not DATE_RE.match(verified):
            err("verified_at", f"must be a YYYY-MM-DD date, got {verified!r}")
        else:
            try:
                parsed = date.fromisoformat(verified)
            except ValueError:
                err("verified_at", f"not a real calendar date: {verified!r}")
            else:
                if parsed > today:
                    warnings.append(f"{label}: verified_at: {verified} is in the future")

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
        if s.get("benchmark") and not s.get("benchmark_source_url"):
            warnings.append(f"{label}: benchmark present without benchmark_source_url")
        if s.get("regions") and not s.get("regions_source_url"):
            warnings.append(f"{label}: regions present without regions_source_url")

    for sid, count in seen_ids.items():
        if count > 1:
            errors.append(f"{sid}: id: duplicate id, appears {count} times")

    total = len(services)
    for field in sorted(KNOWN_FIELDS):
        count = null_counts[field]
        if count:
            warnings.append(f"null/missing: {field}: {count}/{total}")
    for field, count in sorted(unknown_fields.items()):
        warnings.append(f"unknown field: {field}: on {count} entries (add it to the schema or remove it)")

    return errors, warnings


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else ROOT / "data" / "services.json"
    try:
        services = json.loads(path.read_text())
    except Exception as e:
        print(f"error: cannot read {path}: {e}", file=sys.stderr)
        return 1
    errors, warnings = validate(services)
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
