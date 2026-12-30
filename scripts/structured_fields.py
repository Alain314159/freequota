#!/usr/bin/env python3
"""Derive structured benchmark/region fields from verified free text.

Conservative by design: is_free_model_benchmarked is True only when the
benchmark text itself says the benchmarked model is the free one, False
only when it says paid/flagship/no-free/not-the-free-tier, else None.
Region scope/exclusions come only from the sourced regions text; a
missing regions field stays unknown, never "global".
"""
import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
COUNTRIES = {
 "Cuba":"CU","Iran":"IR","North Korea":"KP","Russia":"RU","Belarus":"BY",
 "Syria":"SY","Crimea":"UA-43","Venezuela":"VE","Myanmar":"MM","Sudan":"SD",
 "China":"CN","Hong Kong":"HK","United States":"US","USA":"US","Canada":"CA",
 "Mexico":"MX","Spain":"ES","Brazil":"BR","Argentina":"AR","Colombia":"CO",
 "India":"IN","Indonesia":"ID","Nigeria":"NG","Pakistan":"PK","Bangladesh":"BD",
 "Philippines":"PH","Vietnam":"VN","Turkey":"TR","Ukraine":"UA","United Kingdom":"GB",
 "Germany":"DE","France":"FR","Italy":"IT","Japan":"JP","South Korea":"KR",
 "Australia":"AU","Afghanistan":"AF","Yemen":"YE","United Arab Emirates":"AE","South Africa":"ZA","Egypt":"EG","Kenya":"KE","Chile":"CL","Peru":"PE","Lebanon":"LB","Macau":"MO",
}
def benchmark_flag(s):
    b = (s.get("benchmark") or "").strip()
    if not b: return None
    low = b.lower()
    if re.match(r"free\b", low):
        return True
    if any(x in low for x in ("paid flagship","paid model","paid api","paid-tier only",
        "no free","not a free","does not describe the free","may not apply free",
        "does not describe free","not the free","paid/frontier","flagship/paid",
        "paid grok","paid kimi","paid minimax","paid deepseek","paid flagship")):
        return False
    return None
def region_fields(s):
    r = (s.get("regions") or "").strip()
    if not r:
        return {"region_scope":"unknown","excluded_countries":[],"supported_country_count":None}
    low = r.lower()
    excluded=[]
    # Only explicit exclusion lists, not every country mentioned anywhere.
    for pat in (r"restricted locations?:\s*([^.;]+)", r"restricted from\s+([^.;]+)",
                r"embargoed nations?, including\s+([^.;]+)", r"prohibited (?:in|from)\s+([^.;]+)",
                r"not available in\s+([^.;]+)", r"excluded countries?:\s*([^.;]+)", r"cannot be used in\s+([^.;]+)"):
        for m in re.finditer(pat, r, re.I):
            seg=m.group(1)
            for name,code in COUNTRIES.items():
                if re.search(r"\b"+re.escape(name)+r"\b", seg, re.I) and code not in excluded:
                    excluded.append(code)
    # Sentence-level: a country named inside a restriction sentence
    # ("Cuba is not on the supported list", "must not be based in
    # Cuba", "except Cuba", sanctioned-country lists naming Cuba) is
    # excluded even without an explicit "excluded countries:" list.
    # Positive-availability and deployment/data-region sentences are
    # never exclusions.
    _CUES = ("not on the", "not listed", "not supported", "not available",
             "except ", "must not be based", "cannot register",
             "cannot use", "can not use", "not permitted", "prohibited",
             "sanction", "embargo", "restricted", "excluded",
             "unavailable", "blocked", "not eligible")
    _POSITIVE = ("generally available", "available to developers in",
                 "data region", "deployment region", "hosted in",
                 "servers in", "region is", "payments only",
                 "payment methods", "payout")
    for sentence in re.split(r"[.;]", r):
        sl = sentence.lower()
        if any(x in sl for x in _POSITIVE):
            continue
        _eff = re.search(r"effective[^.]*\b(20\d\d)\b", sl)
        if _eff and int(_eff.group(1)) > 2026:
            continue  # future terms are not a current exclusion
        if not any(cue in sl for cue in _CUES):
            continue
        for name, code in COUNTRIES.items():
            if re.search(r"\b" + re.escape(name) + r"\b", sentence, re.I) \
                    and code not in excluded:
                excluded.append(code)
    # UA is the WHOLE of Ukraine: only excluded when Ukraine itself
    # is named as an excluded country, never when only Crimea /
    # Donetsk / Luhansk (regions OF Ukraine, UA-43) are, and never
    # when Ukraine is listed with regional exceptions.
    if "UA" in excluded:
        whole_ua = bool(re.search(
            r"(?:including|except|restricted from|not available in|"
            r"blocked from|sanctioned countries[^.]*?)\b[^.;]*"
            r"(?<!regions of )(?<!oblasts of )(?<!region of )"
            r"\bukraine\b(?! is listed)", low)) and not re.search(
            r"ukraine is listed|regions of ukraine|oblasts of ukraine|"
            r"region of ukraine", low)
        # Explicit whole-country list item ("..., Ukraine and ...")
        # still counts even beside a Crimea mention.
        if re.search(r",\s*ukraine\s*(?:,|and\b)", low):
            whole_ua = True
        if not whole_ua:
            excluded.remove("UA")
    # "Ukraine is listed with certain exceptions" = territorial
    # exception (UA-43 bucket), never whole UA, never nothing.
    if re.search(r"ukraine is listed with (certain )?exceptions", low) and "UA-43" not in excluded:
        excluded.append("UA-43")
    if "UA" in excluded and "UA-43" in excluded:
        excluded.remove("UA-43")
    # Sanctioning authorities are not excluded countries: "embargoed
    # by Canada", "sanctions by the EU, United States or Singapore",
    # "U.S. sanctions" name who sanctions, not who is excluded.
    for name, code in list(COUNTRIES.items()):
        if code in excluded and re.search(
                r"(?:embargoed|sanctioned|restricted) by (?:the )?"
                + re.escape(name.lower()) + r"\b", low):
            excluded.remove(code)
    if "US" in excluded and re.search(
            r"sanctions or embargoes by[^.;]*united states", low):
        excluded.remove("US")
    if "CA" in excluded and "embargoed by canada" in low:
        excluded.remove("CA")
    # "China (excluding Hong Kong SAR)" excludes China, not Hong Kong.
    if "HK" in excluded and re.search(r"excluding hong kong", low):
        excluded.remove("HK")
    m=re.search(r"\b(\d{2,3})\s+countries", low)
    count=int(m.group(1)) if m else None
    if excluded: scope="excluded-list"
    elif count or "supported countr" in low or "supported regions" in low or "available only in" in low:
        scope="supported-list"
    else: scope="terms-restricted"
    return {"region_scope":scope,"excluded_countries":sorted(excluded),
            "supported_country_count":count}
def enrich(services):
    for s in services:
        s["is_free_model_benchmarked"]=benchmark_flag(s)
        s.update(region_fields(s))
    return services
def main():
    p=ROOT/"data/services.json"; services=json.loads(p.read_text())
    enrich(services)
    p.write_text(json.dumps(services,indent=2,ensure_ascii=False)+"\n")
    from collections import Counter
    print("benchmark flag",Counter(str(s["is_free_model_benchmarked"]) for s in services))
    print("region scope",Counter(s["region_scope"] for s in services))
    print("excluded lists",sum(bool(s["excluded_countries"]) for s in services))
if __name__=="__main__": main()
