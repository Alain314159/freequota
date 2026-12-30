#!/usr/bin/env python3
"""Export data/services.json as a reusable dataset (free, no accounts).

Generates:
  site/data/services.csv          flat CSV served by the site
  site/data/schema.md             column documentation
  data/hf-kaggle/services.csv     Hugging Face / Kaggle package (upload manually)
  data/hf-kaggle/services.json    same, JSON copy
  data/hf-kaggle/README.md        dataset card (HF frontmatter + Kaggle notes)
  data/hf-kaggle/LICENSE.md       license note (dataset CC BY 4.0, code MIT)
  data/hf-kaggle/kaggle-dataset-metadata.json  Kaggle CLI metadata template
  worker/src/services-badge.js    minimal id -> badge info bundled in the Worker
  worker/src/dataset.js           agent API/MCP dataset bundled in the Worker

Run: python3 scripts/export_dataset.py   (validates counts against services.json)
     python3 scripts/export_dataset.py --check      (report mirror drift, write nothing; exit 1 on drift)
     python3 scripts/export_dataset.py --no-worker  (sync mirrors only, never touch worker/)
Mirrors: site CSV/schema/manifest + data/hf-kaggle package (HF/Kaggle).
Zenodo: archived by zorvanx, concept DOI 10.5281/zenodo.25769525
(version DOI 10.5281/zenodo.25769526). Hugging Face mirror:
zorvanx/freequota-free-tiers.
"""
import argparse
import csv
import datetime
import hashlib
import io
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://freequota.pages.dev"
REPO = "https://github.com/Alain314159/freequota"

# Preferred column order; any extra keys in the data are appended sorted.
COLUMNS = [
    "id", "name", "category", "tagline", "has_free_tier", "offer_type", "service_status", "api_free_tier",
    "free_tier",
    "card_required", "expires", "access_type", "paid_from", "url",
    "source_url", "verified_at", "use_cases", "specialty", "free_models",
    "paid_models", "context_window", "quality_tier", "best_for", "benchmark",
    "benchmark_source_url", "is_free_model_benchmarked", "regions", "regions_source_url",
    "region_scope", "excluded_countries", "supported_country_count",
    "commercial_use_free", "trains_on_data_free", "ads_free_tier",
    "watermark_free", "over_limit_behavior", "decision_notes", "notes", "check_url",
    "generosity_score", "generosity_coverage", "generosity_provisional",
    "generosity_score_min", "generosity_score_max", "generosity_basis",
    "listing_completeness_percent", "listing_completeness_missing","listing_completeness_not_applicable",
]
DESCRIPTIONS = {
    "id": "Stable slug; page at /services/<id>/ and badge at /badge/<id>.svg",
    "name": "Service display name",
    "category": "Category slug (e.g. llm-api, image-generation)",
    "tagline": "One-line summary",
    "has_free_tier": "true if a real free tier exists (not just a trial)",
    "offer_type": "Derived offer class: recurring_free | finite_free (free but non-renewing/finite) | trial_credit | one_time_package | paid_only | unknown; derived conservatively from free_tier/expires text, unknown when ambiguous, never guessed",
    "api_free_tier": "true only when access includes API and no explicit no-free-API statement; false when the verified text says the API has no free tier (app-only free); empty = unknown/not applicable",
    "service_status": "Derived closure state: closed | winding_down when the verified text says so (including closed to new sign-ups with a legacy free tier); open = no closure recorded in the verified text (not a guarantee the service is up)",
    "free_tier": "Free-tier limits as published by the provider",
    "card_required": "true/false if a payment card is required; empty = unknown",
    "expires": "When the free tier expires ('never', a duration, ...); empty = unknown",
    "access_type": "How it is accessed (api, web, app, ...)",
    "paid_from": "Cheapest paid entry point, as published",
    "url": "Official product/pricing URL",
    "source_url": "Official page proving the free-tier claim",
    "verified_at": "Date the entry was last checked against source_url (YYYY-MM-DD)",
    "use_cases": "Semicolon-separated use cases (chat; code; image; ...)",
    "specialty": "What the service specializes in",
    "free_models": "Models available on the free tier (AI services)",
    "paid_models": "Models only on paid tiers (AI services)",
    "context_window": "Context window of free models, as published",
    "quality_tier": "Rough quality tier of the free offering",
    "best_for": "What the free tier is best for",
    "benchmark": "Benchmark evidence for the models offered",
    "benchmark_source_url": "Source for the benchmark claim",
    "regions": "Regional availability notes, as published",
    "regions_source_url": "Source for the regions claim",
    "is_free_model_benchmarked": "true only if benchmark text says the benchmarked model is the free one; false if paid/flagship/not-free; empty = unknown",
    "region_scope": "unknown | terms-restricted | supported-list | excluded-list, from sourced regions text; unknown never means global",
    "excluded_countries": "ISO codes explicitly excluded in sourced regions text; empty = none recorded, not proof of availability",
    "supported_country_count": "Country count stated for a supported list, when published",
    "commercial_use_free": "Commercial use allowed on free tier; empty = unknown",
    "trains_on_data_free": "Provider may train on free-tier data; empty = unknown",
    "ads_free_tier": "Ads shown on the free tier; empty = unknown",
    "watermark_free": "Watermark on free-tier output; empty = unknown",
    "over_limit_behavior": "What happens over the free limit (stop | queue | degrade | bill) only when the official page states it; empty/null = not stated, never guessed",
    "decision_notes": "Short guidance for choosing this service",
    "notes": "Caveats and fine print",
    "check_url": "URL the daily bot re-checks for changes",
    "generosity_score": "Known generosity points out of 100, terms only (not quota size); never rescaled to 100 at partial coverage; empty = not scored (no free tier)",
    "generosity_coverage": "Share of generosity inputs known, 0-1",
    "generosity_provisional": "true only for a scored entry with coverage < 100% (unscored entries are provisional=false)",
    "generosity_score_min": "Generosity floor: known points (score if every unknown input were unfavourable); empty = not scored",
    "generosity_score_max": "Generosity ceiling: known points + unknown weight (score if every unknown input were favourable); empty = not scored",
    "generosity_basis": "terms_not_quota when scored: generosity rates the terms of the free offer, never the size of the quota; empty = not scored",
    "region_structured": "API-only: {status, excluded (same ISO codes as excluded_countries, named subset only, never complement-derived; UA-43 = Crimea + named oblasts, not whole UA), excluded_format, source_url, note}; excluded=[] with status unknown means no note published, never available everywhere",
    "listing_completeness_percent": "Listing completeness % over applicable checks (10, or 9 when expires is not_applicable for no-free-tier); unknown never counts as present; percent = present/(present+missing)",
    "listing_completeness_missing": "Semicolon-separated completeness checks not met",
    "listing_completeness_not_applicable": "Checks not applicable (expires when no free tier); excluded from percent denominator",
}


def region_structured(s):
    """Structured region, derived from the SAME excluded_countries
    the site/API filter on (ISO codes, UA-43 = Crimea only, never
    whole UA unless Ukraine itself is excluded). Re-parsing country
    names from the note invented exclusions ("UK" inside "Ukraine",
    sanctioning authorities as excluded) and disagreed with
    excluded_countries; the note is evidence, not a second list."""
    note = (s.get("regions") or "").strip()
    return {"status": s.get("region_scope") or "unknown",
            "excluded": list(s.get("excluded_countries") or []),
            "excluded_format": "ISO 3166 codes; UA-43 = Crimea and the Ukrainian oblasts named in the note, never whole Ukraine (UA)",
            "source_url": s.get("regions_source_url"),
            "note": note or "No regional availability note published "
                            "in the verified record."}

OFFER_TYPES = ("recurring_free", "finite_free", "trial_credit", "one_time_package",
               "paid_only", "unknown")

# Explicit text saying the offer is trial/one-time *only*, i.e. there
# is no standing free tier. Keep in sync with the same-named patterns
# in scripts/validate.py (clear_trial_or_one_time_only there also
# splits the error/warning tiers).
_CLEAR_ONLY_RE = re.compile(
    r"^(trial only|one-time trial)\b"
    r"|\bno (recurring|perpetual|standing|ongoing) (monthly )?(free )?(tier|plan)\b"
    r"|\bno recurring free\b",
    re.IGNORECASE,
)
_RECURRING_CUE_RE = re.compile(
    r"\b(monthly|daily|weekly|per month|per day|per week|/month|/mo\b|"
    r"/day|unlimited|forever|reset|every month|every day|each month|"
    r"each day)\b",
    re.IGNORECASE,
)


def _expires_one_time_only(s):
    """expires says one-time/non-replenishing and free_tier shows no
    recurring cue: the recorded offer reads as a one-off package."""
    exp = (s.get("expires") or "").strip()
    if "unconfirmed" in exp.lower():
        return False  # sources disagree; do not classify on it
    if not re.match(r"one-time\b", exp, re.IGNORECASE) \
            and "does not replenish" not in exp.lower():
        return False
    return not _RECURRING_CUE_RE.search(s.get("free_tier") or "")


def _strip_negated_offers(text):
    """Remove negated offer mentions so 'no free trial' / 'no signup
    credits' / 'zero free credits' cannot trigger positive rules."""
    text = re.sub(
        r"\bno (?:free |self-serve free |standing free |recurring free )?"
        r"(?:trial|signup credits?|sign-up credits?|free credits?|"
        r"monthly credits?|trial credits?)\b[^.;]*",
        " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(?:zero|0) (?:free|monthly) credits?\b", " ",
                  text, flags=re.IGNORECASE)
    text = re.sub(r"\bnot (?:a |an )?free (?:tier|plan|trial)\b", " ",
                  text, flags=re.IGNORECASE)
    text = re.sub(
        r"\bno free (?:tier|plan) or (?:free |self-serve )?(?:trial|plan)\b"
        r"[^.;]*", " ", text, flags=re.IGNORECASE)
    return text


def offer_type(s):
    """Conservative derived offer class from free_tier/expires text.

    Coherent with has_free_tier by construction: recurring_free is
    returned only when has_free_tier is true, and trial_credit /
    one_time_package / paid_only only when it is false. Anything
    ambiguous, mixed, negated, implied or shutdown-shaped is
    "unknown" -- the class is never guessed from silence.

    has_free_tier=true is itself the verified classification "real
    recurring free tier" (CONTRIBUTING), so it maps to
    recurring_free unless the entry's own text explicitly says
    trial/one-time only, which contradicts the flag and is reported
    as unknown for human review (validate.py errors/warns on it).
    A recurring tier plus a one-time bonus stays recurring_free.
    """
    free_tier = (s.get("free_tier") or "").strip()
    expires = (s.get("expires") or "").strip()
    text = f"{free_tier} {expires}"
    low = text.lower()

    if s.get("has_free_tier") is True:
        if _CLEAR_ONLY_RE.search(free_tier) \
                or re.match(r"trial \d", expires, re.IGNORECASE) \
                or _expires_one_time_only(s):
            return "unknown"
        # Finite-only shapes recorded as free (signup/one-time credits,
        # valid-N-days, first-12-months, lifetime/finite totals, trial
        # key) are not a recurring quota: unknown for human review
        # unless a recurring quota cue stands beside the bonus.
        finite_shape = re.search(
            r"\bone[- ]time\b[^.;]*\bcredits?\b|\bcredits? (?:at|on) sign-?up\b"
            r"|\bfree credits? to start\b|\bvalid (?:for )?\d+ days\b"
            r"|\bfirst 12 months\b|\bfinite totals?\b|\blifetime\b[^.;]*\b(?:credits?|allowance|total)\b"
            r"|\bfree trial (?:key|plan)\b|\btrial key\b"
            r"|\$[\d.,]+ (?:in )?free (?:compute|credits?)\b"
            r"|\b[\d,]+ (?:ai )?credits? at signup\b"
            r"|\b\d+ days from issuance\b|\blifetime of the account\b"
            r"|\bnew sign-?ups closed\b|\bfree starter: [\d,]+ credits\b",

            low)
        recurring_quota = re.search(
            r"\b(?:credits?|requests?|tokens?|calls?|minutes?|messages?|queries|runs?|generations?|images?|videos?)\b[^.;]{0,40}\b(?:per month|/month|/mo\b|monthly|per day|/day|daily|reset)\b"
            r"|\bunlimited\b|\bfree forever\b|\breset(?:s)? monthly\b"
            r"|\$[\d.,]+ (?:of usage )?/month\b|\bplan itself does not expire\b",
            low)
        hard_finite = re.search(
            r"\bfree trial (?:key|plan)\b|\btrial key\b|\bfinite totals?\b"
            r"|\blifetime of the account\b|\bnew sign-?ups closed\b", low)
        # A standing free plan beside a finite bonus is recurring
        # (Murf/Prezi/Manus/Linkup shapes); a finite-only offer is
        # finite_free, never recurring and never unknown-by-default.
        standing_plan = re.search(
            r"\bfree (basic|studio|plan|starter plan|tier)\b|\bdaily refresh\b"
            r"|\btopped back up\b[^.;]*\beach month\b|\bmonthly top-up\b", low)
        # A "free plan/tier" whose whole quota is a finite credit
        # total, one-time credits, or the first N months is finite,
        # however it is labelled (Durable/Mixedbread/Polly shapes).
        finite_only = re.search(
            r"\b\d[\d,]* (?:ai )?credits? total\b"
            r"|\bone-time credits?\b|\bfirst \d+ months\b", low) and \
            not recurring_quota
        if finite_only:
            return "finite_free"
        if standing_plan and not hard_finite:
            return "recurring_free"
        if hard_finite or (finite_shape and not recurring_quota):
            return "finite_free"
        if re.search(r"does not renew|doesn't renew|no renewals?|never renews?|not renew", low) \
                and not recurring_quota:
            return "finite_free"
        return "recurring_free"
    if s.get("has_free_tier") is not False:
        return "unknown"

    # --- has_free_tier=false: classify what exists instead. ---
    # A paid trial is not a free offer.
    if re.search(r"\bpaid \$?[\d.,]* ?trial\b", low):
        return "paid_only"
    positive = _strip_negated_offers(text)
    plow = positive.lower()
    # Implied/may-be-shown offers are not confirmed offers.
    implied = bool(re.search(
        r"\bimplies\b|\bmay be shown\b|\btrial reported\b|"
        r"\breported trial\b", plow))
    shutdown = bool(re.search(
        r"shut ?down|service closed|winding down|wound down|closed to new|"
        r"fully retired|service end|offline;|nothing to sign up for|"
        r"sunsetting|sunset announced|wound down|"
        r"ended 20\d\d-\d\d-\d\d",
        low))

    trial_duration = bool(re.search(
        r"\btrial \d+ (?:days|hours)\b|\b\d+[- ]day (?:free |cloud |full-access )?"
        r"trial\b|\btrial lasts \d+|\btrial of up to \d+|"
        r"\b\d+-hour free trial\b|trial minutes expire \d+|"
        r"^(?:trial only|trial):|\bfree trial only\b|"
        r"\b\d+[- ]day free (?:plan|program)\b",
        plow)) or bool(re.match(r"trial \d", expires, re.IGNORECASE))
    if trial_duration and not shutdown:
        return "trial_credit"
    # Trial credit with a stated validity window (e.g. AI21, Cerebras).
    if re.search(r"\btrial credits?\b", plow) and re.search(
            r"\bvalid \d+|\bexpires? \d+|\b\d+ (?:days|months)\b", plow):
        return "trial_credit"
    if re.search(r"\bone-time trial (?:allowance|minutes)\b", plow):
        return "trial_credit"
    # Cycle25 clear trial shapes: a trial key/plan (Cohere: monthly
    # reset but barred from production) and free credits whose own
    # record says official pages disagree one-time vs monthly
    # (Submagic) are trials, never unknown and never recurring.
    if re.search(r"\bfree trial (?:key|plan)\b|\btrial key\b", plow) \
            and not shutdown:
        return "trial_credit"
    if re.search(r"\bfree: \d+ credits\b[^.]*\bdisagree\b[^.]*"
                 r"\bone-time or monthly\b", plow) and not shutdown:
        return "trial_credit"

    one_time = bool(re.search(
        r"\bone[- ]time (?:free )?(?:credits?|allowance|trial credits?|"
        r"preview|package of free|free runs?)\b"
        r"|\bone[- ]off\b[^.;]*\bfree\b|\bfree\b[^.;]*\bone[- ]off\b"
        r"|\bsign-?up credits?\b|\bsignup credits?\b"
        r"|\bfree credits? (?:for|on sign-?up|to start)\b"
        r"|\bnew (?:accounts?|users?|workspaces?) (?:get|receive)\b"
        r"|\bnew-user (?:package|voucher)\b|\bgift credit\b|\bvoucher\b"
        r"|\blifetime credits?\b|\bfirst [\d,]+(?:\.\d+)? ?[a-z]* ?free\b"
        r"|\bfirst \d+ products free\b|\bfree package\b"
        r"|\bfree (?:inference )?tokens per\b"
        r"|\bstart with \d+ free credits?\b"
        r"|\b\d+ free (?:api )?credits? on sign-?up\b"
        r"|\bone free try\b|\bfree start only\b"
        # Cycle14 clear one-time shapes: one-time N free queries (Serper),
        # one-time starting credits (Baseten), daily refill up to a
        # lifetime allowance that then stops (Genspark), free credit(s)
        # for new accounts/users (Deepgram/Runware), finite total that
        # does not reset (DeepL Developer).
        r"|\bone-time (?:[\d,]+ )?(?:free )?(?:queries|requests|credits?|starting credits?)\b"
        r"|\bone-time starting credits?\b"
        r"|\blifetime (?:free-credit )?allowance\b[^.;]*\brefill\b"
        r"|\brefill then stops\b"
        r"|\bfree credits? for new (?:accounts?|users?)\b"
        r"|\b[\d,]+ [a-z ]*total\b[^.]*\bdoes not reset\b"
        r"|\bdoes not reset\b[^.]*\btotal\b"
        r"|\bcredit for phone verification\b"
        r"|\blimited free runs\b|\bfree account: \d+ \w+ total\b"
        r"|\bone[- ]time \$[\d.,]+ (?:free |usage )?credits?\b"
        # Cycle25: one-time allowance stated parenthetically / with a
        # does-not-reset qualifier (Trae), and free starter points
        # with no standing plan (CopyMonkey).
        r"|\ballowance \(one-time\b|\bone-time\b[^.;]{0,40}\bdoes not reset\b"
        r"|\bfree starter (?:access|points)\b|\bstarter points to try\b",
        plow))
    # Paid one-time packages/fees are not a free one-time package.
    paid_package = bool(re.search(
        r"\bone-time (?:packages? only|setup fee|headshot packages?)\b"
        r"|\bpaid one-time\b|\$\d+(?:\.\d+)? one-time\b", plow))
    if one_time and not paid_package and not implied and not shutdown:
        return "one_time_package"

    if re.search(r"\bfree trial\b|\btrial on request\b", plow) \
            and not re.search(r"demo-based|guided trial|trial credits? "
                              r"(?:are )?included on paid", plow) \
            and not implied and not shutdown:
        return "trial_credit"
    if shutdown:
        return "unknown"

    # paid_only needs an explicit no-free statement AND no positive
    # free-offer cue left in the text (mixed products stay unknown).
    explicit_no_free = bool(re.search(
        r"\bno (?:free|standing free|permanent free|recurring free|"
        r"ongoing free|free consumer|free recording|free assistant|"
        r"free api|free inference|free llm|free ai|free cloud) "
        r"(?:tier|plan|usage|credits?|mode)?\b"
        r"|\bno free tier or (?:pro )?trial\b"
        r"|\bpay-as-you-go only\b|\bprepaid credits only\b"
        r"|\bfee from the first sale\b"
        r"|\bgeneration requires buying credits\b"
        r"|\bstart with zero free credits\b"
        r"|\bmonthly credits = none\b",
        low))
    positive_free_cue = bool(re.search(
        r"\bfree (?:mode|playground|sandbox|collaborator|classroom|"
        r"extension|tools?|previews?|mastering|chat|web service|"
        r"standalone|daily|scans?|seat|account covers|start|try)\b"
        r"|\blisted free\b|\blimited (?:watermarked )?generations remain\b"
        r"|\bdemo/intro offers\b|\bgenerating[^.;]*\bis free\b"
        r"|\bpreviewing[^.;]*\bfree\b|\bfree to download\b"
        r"|\bsandbox mode is free\b|\bone free web service\b"
        r"|\bfree \$0 account\b|\bself-hosted[^.;]*\bfree\b"
        r"|\bfree for (?:teachers|students)\b"
        r"|\bdemo-based\b|\bguided trial\b"
        r"|\bstart with \$\d+ credits\b"
        # Cycle25: free credits that exist/are offered (amount or
        # recurrence unstated, Aragon AI) block paid_only; the honest
        # class is unknown, not "nothing free exists".
        r"|\bfree credits? (?:are offered|exist|offered)\b",
        plow))
    if explicit_no_free and not positive_free_cue and not one_time:
        return "paid_only"
    return "unknown"


# A sunset PLAN is not a closed service (Copy.ai sunset its free plan
# after an acquisition and keeps selling): plan-sunset wording never
# closes the service. "wound down" / "ended <date>" is past tense: the
# service already stopped (Inception Mercury).
_CLOSED_RE = re.compile(
    r"shut ?down|service closed|fully retired|nothing to sign up for|"
    r"offline;|wound down|stopped being served|"
    r"\bended 20\d\d-\d\d-\d\d\b", re.IGNORECASE)
_WINDING_RE = re.compile(
    r"winding down|closed to new|sunsetting|sunset announced|"
    r"transitioning into \w+ workspace|folded into \w+",
    re.IGNORECASE)
# Explicit shutdown/end date: past = closed, future = winding_down.
# "shutdown announced for 2026-10-31" (Visily, already past) is closed,
# not winding; "shutdown 2027-01-15" (Mem, still ahead) is winding,
# not closed. The announcement date itself ("sunset announced
# 2026-03", Drift) is not a shutdown date and does not match.
_SHUTDOWN_DATE_RE = re.compile(
    r"(?:shut ?down|shuts down|service end|reads end|ended|"
    r"wound down after)\D{0,30}?(20\d\d-\d\d-\d\d)", re.IGNORECASE)


def service_status(s, today=None):
    """Closure state from the verified text. Only a no-free-tier entry
    can be closed/winding_down: a live free tier mentioning a retired
    predecessor (Deno Deploy) is not a closed service."""
    import datetime
    today = today or datetime.date.today()
    text = f"{s.get('free_tier') or ''} {s.get('expires') or ''}"
    # Closed-to-new / shutdown wording in free_tier or expires is a
    # status even when a legacy free tier remains (Cline shape).
    if re.search(r"new sign-?ups closed|sign-?ups closed|closed to new", text, re.I):
        return "winding_down"
    # Dated shutdown decides by the calendar before any announced/
    # winding wording: a past date is closed even when the text says
    # "announced" or "winding down", a future date is winding even
    # when the text says "shutdown".
    m = _SHUTDOWN_DATE_RE.search(text)
    if m:
        try:
            when = datetime.date.fromisoformat(m.group(1))
        except ValueError:
            when = None
        if when is not None:
            return "closed" if when <= today else "winding_down"
    # Announced future shutdown = still operating = winding_down,
    # never closed (Deno Deploy keeps operating until ~Apr 2027).
    if re.search(r"shutdown announced|announced.{0,40}shut ?down|keeps operating|will shut down|shutting down (in|on|around)", text + " " + (s.get('notes') or ''), re.I):
        return "winding_down"
    if _CLOSED_RE.search(text):
        return "closed"
    if _WINDING_RE.search(text):
        return "winding_down"
    return "open"

def api_free_tier(s):
    """Structured free-API flag: explicit no-free-API text wins."""
    if s.get("access_type") not in ("api", "both"):
        # App-only access with explicit no-free-API text is false, not unknown.
        text = f"{s.get('free_tier') or ''} {s.get('notes') or ''}"
        return False if re.search(r"no free (tier|api)[^.]*\bapi\b|api itself has no|free app (plan|only)|app[- ]only", text, re.I) else None
    if not s.get("has_free_tier"):
        return False
    text = f"{s.get('free_tier') or ''} {s.get('notes') or ''}"
    if re.search(r"no free (tier|api|usage)[^.]*\bapi\b|\bapi\b[^.]*\bno free (tier|signup credits?)\b|api itself has no|free app (plan|only)|app[- ]only|consumer app (free|only)|api is (a )?separate paid", text, re.I):
        return False
    return True

def listing_completeness(s, today=None):
    """Same checks as worker claim completeness(): present/missing/
    not_applicable. Unknown (null/absent/placeholder) never counts
    as present; expires is not_applicable without a free tier, and
    percent is over applicable checks only."""
    import datetime, re as _re
    today = today or datetime.date.today()
    try:
        age = (today - datetime.date.fromisoformat(s.get("verified_at") or "")).days
        fresh = 0 <= age <= 90
    except ValueError:
        fresh = False
    def present(v):
        return bool(v) and not _re.match(
            r"(?i)(unknown|none listed|not (stated|published|disclosed|listed)|n/?a)\b",
            str(v).strip())
    checks = [
        ("tagline", present(s.get("tagline"))),
        ("category", present(s.get("category"))),
        ("free_tier", present(s.get("free_tier"))),
        ("card_required", isinstance(s.get("card_required"), bool)),
        ("expires", None if s.get("has_free_tier") is False else present(s.get("expires"))),
        ("paid_from", present(s.get("paid_from"))),
        ("url", str(s.get("url") or "").startswith("https://")),
        ("source_url", str(s.get("source_url") or "").startswith("https://")),
        ("access_type", present(s.get("access_type"))),
        ("verified_at_fresh", fresh),
    ]
    present_=[k for k,ok in checks if ok is True]
    missing=[k for k,ok in checks if ok is False]
    na=[k for k,ok in checks if ok is None]
    denom=len(present_)+len(missing)
    return {"percent": round(100*len(present_)/denom) if denom else 0,
            "present": present_, "missing": missing,
            "not_applicable": na, "verified_at": s.get("verified_at")}

def enrich_derived(s, trap_entry=None):
    """Set derived fields on a service dict in place and return it.

    offer_type is derived here from free_tier/expires text.
    Generosity comes from data/trap-fields.json (scripts/
    trap_fields.py), but coherence with has_free_tier is enforced
    here too: no free tier always exports score/min/max/basis null
    and coverage 0, even if trap-fields.json is stale. The score is
    known points only (never rescaled); min/max bracket what the
    unknown inputs could still add, and generosity_basis labels it
    terms_not_quota whenever scored.
    """
    tr = trap_entry or {}
    # Explicit null, never a missing key: over-limit behaviour is
    # unknown unless a verified record states it.
    if s.get("over_limit_behavior") is None:
        s["over_limit_behavior"] = (trap_entry or {}).get("over_limit_behavior")
    s["offer_type"] = offer_type(s)
    s["service_status"] = service_status(s)
    s["api_free_tier"] = api_free_tier(s)
    if s.get("has_free_tier") is not True:
        s["generosity_score"] = None
        s["generosity_coverage"] = 0
        s["generosity_score_min"] = None
        s["generosity_score_max"] = None
        s["generosity_basis"] = None
    else:
        score = tr.get("generosity_score")
        coverage = tr.get("generosity_coverage")
        s["generosity_score"] = score
        s["generosity_coverage"] = coverage
        if score is None:
            s["generosity_score_min"] = None
            s["generosity_score_max"] = None
            s["generosity_basis"] = None
        else:
            s["generosity_score_min"] = tr.get("generosity_score_min", score)
            s["generosity_score_max"] = tr.get(
                "generosity_score_max",
                score + round((1 - (coverage or 0)) * 100))
            s["generosity_basis"] = tr.get("generosity_basis") \
                or "terms_not_quota"
    s["generosity_provisional"] = s.get("generosity_score") is not None and (s.get("generosity_coverage") or 0) < 1
    return s


def cell(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return "; ".join(str(v) for v in value)
    return str(value)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="report mirror drift, write nothing")
    parser.add_argument("--no-worker", action="store_true",
                        help="sync mirrors only; do not write worker/ bundles")
    parser.add_argument("--refresh-manifest", action="store_true",
                        help="rewrite only the manifest, hashing every "
                             "served site/data + site/api file as it "
                             "exists on disk (run last, after all "
                             "generators, so parquet/aliases/confidence "
                             "hashes are the served bytes)")
    args = parser.parse_args(argv)
    services = json.loads((ROOT / "data/services.json").read_text())
    _trap_early = {}
    try:
        _tf0 = json.loads((ROOT / "data/trap-fields.json").read_text())
        _trap_early = {x["id"]: x for x in _tf0.get("services", _tf0)}
    except Exception:
        pass
    for _s in services:
        _tr = _trap_early.get(_s["id"], {})
        _s.setdefault("watermark_free", _tr.get("watermark_free"))
        for _k in ("commercial_use_free","trains_on_data_free","ads_free_tier","expires","quality_tier"):
            _s.setdefault(_k, None)
        enrich_derived(_s, _tr)
        _c = listing_completeness(_s)
        _s["listing_completeness_percent"] = _c["percent"]
        _s["listing_completeness_missing"] = _c["missing"]
        _s["listing_completeness_not_applicable"] = _c.get("not_applicable",[])
    assert isinstance(services, list) and services, "services.json must be a non-empty list"
    ids = [s["id"] for s in services]
    assert len(ids) == len(set(ids)), "duplicate service ids"
    extra = sorted({k for s in services for k in s} - set(COLUMNS))
    columns = COLUMNS + extra
    free = sum(1 for s in services if s.get("has_free_tier"))
    real_free = sum(1 for s in services if offer_type(s) == "recurring_free" and service_status(s) == "open")
    finite_open = sum(1 for s in services if offer_type(s) == "finite_free" and service_status(s) == "open")
    winding_free = sum(1 for s in services if s.get("has_free_tier")
                       and service_status(s) == "winding_down")
    # Partition check: real + finite-open + winding-with-free +
    # no-free-tier = total. Every count surface states these bases.
    assert real_free + finite_open + winding_free + (len(services) - free) == len(services)
    verified_max = max(s.get("verified_at", "") for s in services)
    # generated_at is the export date, NOT the latest verification
    # date (they were conflated). --check reuses the committed stamp
    # so the gate does not drift at midnight; a real export re-stamps.
    generated_at = datetime.date.today().isoformat()
    if args.check or args.refresh_manifest:
        try:
            _old = json.loads((ROOT / "site/data/manifest.json").read_text())
            if _old.get("generated_at"):
                generated_at = _old["generated_at"]
        except Exception:
            pass

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for s in services:
        writer.writerow({c: cell(s.get(c)) for c in columns})
    csv_text = buf.getvalue()
    # Validate round-trip count.
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    assert len(rows) == len(services), (len(rows), len(services))

    outputs = {}

    def write(rel, text):
        outputs[rel] = text

    write("site/data/services.csv", csv_text)
    write("data/hf-kaggle/services.csv", csv_text)
    write("data/hf-kaggle/services.json",
          json.dumps(services, indent=2, ensure_ascii=False) + "\n")

    schema = [
        "# FreeQuota dataset schema", "",
        f"{len(services)} services: {real_free} with a real free tier "
        f"(recurring, open), {finite_open} with a finite free quota "
        f"(open, does not renew), {winding_free} with a free tier but "
        f"winding down, {len(services) - free} with no free tier "
        f"(has_free_tier=false). Last verified {verified_max}.",
        f"Source: {REPO} · Site: {SITE} · CSV: {SITE}/data/services.csv",
        "Generated by `scripts/export_dataset.py` from `data/services.json`; "
        "do not edit by hand.", "",
        "Booleans are `true`/`false`; empty means unknown/not applicable. "
        "List fields are semicolon-separated. In REST/MCP JSON unknown "
        "is explicit null. In static JSON optional enrichment keys may "
        "be absent when unknown (absence = unknown, never false); core "
        "keys always present. services-lite.json is sparse: empty/"
        "unknown omitted, benchmark/regions truncated to 140 chars. "
        "services.parquet is a 9-column subset: id,name,category,"
        "has_free_tier,card_required,expires,access_type,verified_at,"
        "source_url.", "",
        f"`generated_at` (manifest/API): {generated_at} — the date this "
        "export was generated; `latest_verified_at` is the newest "
        "per-service verification date. They are different facts.", "",
        "## Licence", "",
        "Code: MIT (`LICENSE` in the repo). Dataset compilation "
        "(this file, services.json/csv/parquet, changes.json): "
        "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/) — "
        "attribution required: \"FreeQuota by zorvanx — "
        "https://freequota.pages.dev\" plus the snapshot date. The "
        "CC BY grant is additional and does not revoke the MIT grant "
        "over the repository; individual facts are not copyrighted, "
        "CC BY covers the compilation/selection/annotations. See "
        "`data/DATASET-LICENSE.md` in the repo.", "",
        "## Served artefacts (every file under /data/ and /api/)", "",
        "- `services.json` / `services-lite.json` / "
        "`services-enrich.json` / `services.csv` / "
        "`services.parquet` — the dataset (full / first-paint lite / "
        "lazy enrich delta / flat CSV / Parquet).",
        "- `changes.json` — confirmed changes; `confidence.json` — "
        "per-entry confidence tiers; `schema.md` — this dictionary.",
        "- `manifest.json` — counts, generated_at, licence and "
        "SHA-256+bytes of EVERY served /data/ and /api/ file plus "
        "the repo mirrors listed in `files` (itself excluded: a file "
        "cannot hash itself). That is the whole promise: if a served "
        "file is not in `files`, or its hash differs, the copy is "
        "stale or tampered — regenerate, do not trust it.",
        "- `signed-manifest.json` — legacy name, honestly UNSIGNED: "
        "SHA-256 of the SERVED /data/services.json and "
        "/data/changes.json bytes plus a hash of that map. No "
        "cryptographic signature exists; `signed: false` says so. "
        "Prefer manifest.json, which covers every served file.",
        "- `ia3a.json`, `ia3-b.json`, `response3-b.json` — derived "
        "analysis artefacts (positioning/metrics, field audit, "
        "mutation/geography report) generated by scripts/ia3_a.py, "
        "ia3_b.py and response3_b.py from the same dataset. They are "
        "reports about the data, not dataset rows; counts in them "
        "are as of their `generated`/`generated_for` stamp and the "
        "manifest hash proves which bytes were served.", "",
        "## Changes dictionary (`changes.json` / API `/changes`)", "",
        "| Field | Meaning |", "|---|---|",
        "| `date` | Date the change was confirmed (YYYY-MM-DD) |",
        "| `service` / `service_id` | Display name / stable slug (historical entries keep their slug) |",
        "| `summary` | What changed, in plain language |",
        "| `source_url` | Official page proving the change |",
        "| `type` | `provider_change` (provider changed the offer) or `correction` (our record was fixed) |",
        "| `kind` | API-only finer class: correction | free_removed | free_worsened | free_improved | card | price | other |",
        "| `historical` | true only for services no longer listed; absent/false = currently listed |",
        "", "## Service columns", "",
        "| Column | Type | Filled | Description |", "|---|---|---|---|",
    ]
    for c in columns:
        types = sorted({type(s[c]).__name__ for s in services if s.get(c) is not None})
        filled = sum(1 for s in services if s.get(c) not in (None, "", []))
        schema.append(f"| `{c}` | {'/'.join(types) or '-'} | {filled}/{len(services)} "
                      f"| {DESCRIPTIONS.get(c, '')} |")
    write("site/data/schema.md", "\n".join(schema) + "\n")

    card = f"""---
license: cc-by-4.0
task_categories:
  - tabular-classification
  - text-retrieval
language:
  - en
tags:
  - free-tier
  - saas
  - ai-tools
  - pricing
  - developer-tools
size_categories:
  - n<1K
pretty_name: FreeQuota — verified free tiers of {len(services)} services
configs:
  - config_name: default
    data_files:
      - split: train
        path: services.csv
---

# FreeQuota dataset

Verified free tiers (and confirmed absences of one) for **{len(services)}
services** — {real_free} with a real free tier (recurring, open),
{finite_open} with a finite free quota (open, does not renew),
{winding_free} with a free tier but winding down, and
{len(services) - free} with no free tier. The {len(services) - real_free}
without a *real* free tier are those last three groups together, not
{len(services) - real_free} services with nothing free.
Every row carries the official `source_url` proving the claim and a
`verified_at` date (latest: {verified_max}); a daily bot re-checks sources
for changes. Live site: {SITE} · Source repo: {REPO}

## Files

- `services.csv` — flat table, one row per service (schema: {SITE}/data/schema.md)
- `services.json` — same data as JSON (list of objects)

## Columns

{chr(10).join(f"- `{c}` — {DESCRIPTIONS.get(c, '')}" for c in columns)}

## License

Dataset compilation: CC BY 4.0 (attribution required: "FreeQuota by
zorvanx — https://freequota.pages.dev" plus the snapshot date; see
LICENSE.md). Code in the source repo: MIT. The CC BY grant is
additional and does not revoke the MIT grant over the repository.
Free-tier limits belong to their respective services; always confirm
on the official page before depending on a free tier.

## Kaggle

This folder is also the Kaggle package: `kaggle-dataset-metadata.json` is the
CLI metadata template (fill in your Kaggle username in `id` before
`kaggle datasets create -p .`). No upload has been performed by the exporter;
this package is the synced local mirror, kept identical to the site CSV/JSON
by `scripts/export_dataset.py` (`--check` reports drift, `manifest.json`
carries SHA-256 of every mirror file).

## Citation

Cite via `CITATION.cff` in the source repo ({REPO}), or the archived
Zenodo dataset by zorvanx: concept DOI
[10.5281/zenodo.25769525](https://doi.org/10.5281/zenodo.25769525)
(always the latest version; this version:
[10.5281/zenodo.25769526](https://doi.org/10.5281/zenodo.25769526)).
Hugging Face mirror:
[zorvanx/freequota-free-tiers](https://huggingface.co/datasets/zorvanx/freequota-free-tiers).

```bibtex
@misc{{freequota,
  author = {{zorvanx}},
  title = {{FreeQuota — verified free tiers of {len(services)} AI APIs and developer services}},
  url = {{https://doi.org/10.5281/zenodo.25769525}},
  doi = {{10.5281/zenodo.25769525}},
  note = {{Dataset verified against official pricing pages; latest verification {verified_max}. Dataset CC BY 4.0, code MIT. Site: {SITE}}}
}}
```
"""
    write("data/hf-kaggle/README.md", card)
    write("data/hf-kaggle/LICENSE.md",
          "# License\n\nDataset compilation: CC BY 4.0 "
          "(https://creativecommons.org/licenses/by/4.0/) — attribution "
          "required: \"FreeQuota by zorvanx — " + SITE + "\" plus the "
          "snapshot date. Code in the source repository: MIT "
          f"({REPO}/blob/main/LICENSE). The CC BY grant is additional "
          "and does not revoke the MIT grant over the repository. "
          "Service names, limits and trademarks belong to their owners.\n")
    write("data/hf-kaggle/kaggle-dataset-metadata.json", json.dumps({
        "title": "FreeQuota — verified free tiers of online services",
        "id": "YOUR_KAGGLE_USERNAME/freequota-free-tiers",
        "licenses": [{"name": "CC BY 4.0"}],
        "keywords": ["free tier", "saas", "ai tools", "pricing"],
        "resources": [
            {"path": "services.csv", "description": "One row per service; see schema at " + SITE + "/data/schema.md"},
            {"path": "services.json", "description": "Same data as JSON"},
        ],
    }, indent=2) + "\n")

    badge = {s["id"]: {"name": s["name"], "free": bool(s.get("has_free_tier")),
                       "offer_type": s.get("offer_type"), "service_status": s.get("service_status"),
                       "verified_at": s.get("verified_at", "")} for s in services}
    if not args.no_worker:
        write("worker/src/services-badge.js",
            "// GENERATED by scripts/export_dataset.py — do not edit by hand.\n"
            f"// {len(badge)} services, {free} with a free tier, verified up to {verified_max}.\n"
            "export const BADGE_SERVICES = "
            + json.dumps(badge, ensure_ascii=False, separators=(",", ":")) + ";\n")

    # Agent API/MCP bundle: decision fields only (full record stays in
    # services.json), each with verified_at + official source_url.
    fields = ["id", "name", "category", "tagline", "has_free_tier",
              "offer_type", "service_status", "api_free_tier", "free_tier", "card_required", "expires", "access_type",
              "paid_from", "url", "source_url", "verified_at", "use_cases",
              "specialty", "over_limit_behavior", "benchmark",
              "benchmark_source_url", "is_free_model_benchmarked", "regions",
              "regions_source_url", "region_scope", "excluded_countries",
              "supported_country_count", "commercial_use_free",
              "trains_on_data_free", "ads_free_tier", "watermark_free", "quality_tier",
              "free_models", "paid_models", "best_for", "context_window",
              "decision_notes", "notes"]
    trap={}
    try:
        _tf=json.loads((ROOT/"data/trap-fields.json").read_text()); trap={x["id"]:x for x in _tf.get("services",_tf)}
    except Exception as e: raise SystemExit(f"trap-fields unreadable: {e}")
    slim = [{**{k: s.get(k) for k in fields},
             "generosity_score": s.get("generosity_score"),
             "generosity_coverage": s.get("generosity_coverage"),
             "generosity_provisional": s.get("generosity_provisional"),
             "generosity_score_min": s.get("generosity_score_min"),
             "generosity_score_max": s.get("generosity_score_max"),
             "generosity_basis": s.get("generosity_basis"),
             "listing_completeness": listing_completeness(s),
             "region_structured": region_structured(s)} for s in services]
    write("data/regions-structured.json", json.dumps(
        {s["id"]: region_structured(s) for s in services},
        indent=2, ensure_ascii=False) + "\n")
    changes = json.loads((ROOT / "data/changes.json").read_text())
    meta = {"latest_verified_at": verified_max,
            "generated_at": generated_at, "services": len(services),
            "with_free_tier": free,
            "with_real_free_tier": real_free,
            "finite_free_open": finite_open,
            "winding_down_with_free_tier": winding_free,
            "without_free_tier": len(services) - free}
    if not args.no_worker:
        write("worker/src/dataset.js",
            "// GENERATED by scripts/export_dataset.py — do not edit by hand.\n"
            f"// {len(slim)} services, {free} with a free tier, "
            f"verified up to {verified_max}. Dataset CC BY 4.0, code MIT.\n"
            "export const META = " + json.dumps(meta, ensure_ascii=False) + ";\n"
            "export const SERVICES = "
            + json.dumps(slim, ensure_ascii=False, separators=(",", ":")) + ";\n"
            "export const CHANGES = "
            + json.dumps(changes, ensure_ascii=False, separators=(",", ":")) + ";\n")

    # Manifest: hashes of EVERY served data/API file (site/data/* and
    # site/api/*, parquet and aliases included) plus the repo mirrors,
    # not itself, so any copy can be checked for drift. Files this
    # exporter generates hash their new content; files other
    # generators own (parquet, confidence, aliases...) hash the bytes
    # on disk, and --refresh-manifest (run last in the pipeline)
    # re-hashes the final served bytes.
    served = {}
    for _dir in ("site/data", "site/api"):
        for _f in sorted((ROOT / _dir).rglob("*")):
            if _f.is_file():
                served[_f.relative_to(ROOT).as_posix()] = _f.read_bytes()
    file_bytes = {}
    for rel, text in outputs.items():
        if not rel.startswith("worker/"):
            file_bytes[rel] = text.encode()
    for rel, data in served.items():
        if rel == "site/data/manifest.json":
            continue
        if args.refresh_manifest or rel not in file_bytes:
            file_bytes[rel] = data
    manifest = {
        "dataset": "FreeQuota — verified free tiers",
        "source": "data/services.json",
        "site": SITE,
        "repo": REPO,
        "services": len(services),
        "with_free_tier": free,
        "with_real_free_tier": real_free,
        "without_free_tier": len(services) - free,
        "finite_free_open": finite_open,
        "winding_down_with_free_tier": winding_free,
        "partition": "services = with_real_free_tier + finite_free_open "
                     "+ winding_down_with_free_tier + without_free_tier",
        "generated_at": generated_at,
        "latest_verified_at": verified_max,
        "license": {"code": "MIT",
                    "dataset": "CC-BY-4.0",
                    "dataset_url": "https://creativecommons.org/licenses/by/4.0/",
                    "attribution": "FreeQuota by zorvanx — " + SITE,
                    "note": "CC BY covers the dataset compilation and "
                            "requires attribution; it is additional "
                            "to, and does not revoke, the MIT grant "
                            "over the repository code."},
        "manifest_promise": "files{} carries SHA-256+bytes of every "
                            "served site/data + site/api file and the "
                            "repo mirrors listed, manifest.json itself "
                            "excluded; a served file missing from "
                            "files{} or with a different hash is stale "
                            "or tampered.",
        "zenodo": {
            "concept_doi": "10.5281/zenodo.25769525",
            "version_doi": "10.5281/zenodo.25769526",
            "creator": "zorvanx",
            "url": "https://doi.org/10.5281/zenodo.25769525",
        },
        "huggingface": "https://huggingface.co/datasets/zorvanx/freequota-free-tiers",
        "files": {
            rel: {
                "sha256": hashlib.sha256(data).hexdigest(),
                "bytes": len(data),
            }
            for rel, data in sorted(file_bytes.items())
        },
    }
    manifest_text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    write("site/data/manifest.json", manifest_text)
    write("data/hf-kaggle/manifest.json", manifest_text)

    if args.refresh_manifest:
        for rel in ("site/data/manifest.json", "data/hf-kaggle/manifest.json"):
            path = ROOT / rel
            if not path.exists() or path.read_bytes() != outputs[rel].encode():
                path.write_bytes(outputs[rel].encode())
                print(f"wrote {rel} ({len(file_bytes)} files hashed)")
            else:
                print(f"unchanged {rel} ({len(file_bytes)} files hashed)")
        return 0

    if args.check:
        drift = []
        for rel, text in sorted(outputs.items()):
            path = ROOT / rel
            if not path.exists():
                drift.append(f"MISSING {rel}")
            elif path.read_bytes() != text.encode():
                drift.append(f"DRIFT {rel}")
        if drift:
            print("\n".join(drift))
            print(f"CHECK FAILED: {len(drift)} mirror file(s) out of sync; "
                  "run scripts/export_dataset.py to sync")
            return 1
        print(f"CHECK OK: {len(outputs)} mirror files in sync "
              f"({len(services)} services, verified up to {verified_max})")
        return 0

    for rel, text in sorted(outputs.items()):
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_bytes() != text.encode():
            path.write_bytes(text.encode())
            print(f"wrote {rel} ({len(text)} bytes)")
        else:
            print(f"unchanged {rel}")
    print(f"OK: {len(services)} services, {free} free, "
          f"{len(services) - free} no free tier, verified up to {verified_max}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
