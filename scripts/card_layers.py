#!/usr/bin/env python3
"""Card-required in 3 honest layers (deepen B, 2026-12-29).

Layer 1 verified: card_required true/false in services.json (official
source checked). Layer 2 inferred: card_required null but a marked
inference with basis+confidence+evidence fields; inference NEVER
overwrites card_required and is never presented as verified or used
as a hard no-card filter. Layer 3 unknown: no inference made.
Goal: layer 3 < 15% of catalogue, with layer 2 queued for official
verification (notify/quarantine), highest-traffic first.
"""
import datetime, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
NO = re.compile(r"no (credit )?card|without (a )?(credit )?card|card[- ]free|no payment (method|info)", re.I)
YES = re.compile(r"card required|payment method required|requires? (a )?(credit )?card|card on file", re.I)

def layer(s):
    if s.get("card_required") is not None:
        return {"id": s["id"], "layer": "verified", "card_required": s["card_required"],
                "inferred": False, "confidence": "verified",
                "basis": "official source checked", "source_url": s.get("source_url"),
                "verified_at": s.get("verified_at")}
    text = " ".join(str(s.get(k) or "") for k in ("notes", "free_tier", "decision_notes"))
    # Explicitly unconfirmed (e.g. Kilo): no inference at all, unknown.
    if re.search(r"not confirmed|never inferred|card requirement[^.]*not stated", text, re.I):
        return {"id": s["id"], "layer": "unknown", "card_required": None,
                "inferred": False, "confidence": "unknown",
                "basis": "official page checked and silent; inference explicitly not made",
                "source_url": s.get("source_url"), "verified_at": s.get("verified_at")}
    m = NO.search(text) or YES.search(text)
    if m:
        return {"id": s["id"], "layer": "inferred", "card_required": None,
                "inferred_card_required": bool(YES.search(text) and not NO.search(text)),
                "inferred": True, "confidence": "high",
                "basis": "explicit phrase in verified notes, pending official re-check",
                "evidence": text[max(0, m.start()-60):m.end()+60].strip(),
                "source_url": s.get("source_url"), "verified_at": s.get("verified_at")}
    exp = str(s.get("expires") or "")
    if s.get("has_free_tier"):
        conf = "medium" if exp == "never" and s.get("access_type") == "app" else "low"
        return {"id": s["id"], "layer": "inferred", "card_required": None,
                "inferred_card_required": False, "inferred": True, "confidence": conf,
                "basis": f"free tier present (expires {exp or 'unstated'}, access {s.get('access_type')}); "
                         "official page silent on card — inference, not verification",
                "evidence": s.get("free_tier"), "source_url": s.get("source_url"),
                "verified_at": s.get("verified_at")}
    if "trial" in exp.lower():
        return {"id": s["id"], "layer": "inferred", "card_required": None,
                "inferred_card_required": True, "inferred": True, "confidence": "low",
                "basis": "time-boxed trial; trials commonly require a card — inference only",
                "evidence": exp, "source_url": s.get("source_url"),
                "verified_at": s.get("verified_at")}
    return {"id": s["id"], "layer": "unknown", "card_required": None, "inferred": False,
            "confidence": "unknown", "basis": "official page silent; no inference made",
            "source_url": s.get("source_url"), "verified_at": s.get("verified_at")}

def build(services):
    rows = [layer(s) for s in services]
    counts = {k: sum(r["layer"] == k for r in rows) for k in ("verified", "inferred", "unknown")}
    return {"generated": datetime.date.today().isoformat(), "total": len(rows), "counts": counts,
            "unknown_pct": round(100 * counts["unknown"] / len(rows), 1),
            "goal_unknown_pct_below": 15,
            "note": "Inferred is marked and never verified; verify queue = inferred+unknown.",
            "services": rows}

if __name__ == "__main__":
    services = json.loads((ROOT / "data/services.json").read_text())
    out = build(services)
    (ROOT / "data/card-layers.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(out["counts"], "unknown", out["unknown_pct"], "%")
