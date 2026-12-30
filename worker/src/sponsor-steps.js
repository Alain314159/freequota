// Commercial steps that never touch ranking (competition round C).
// Pure logic + public terms; fulfilment is manual via GitHub issue until
// wired into the registry. Payment buys labelled surfaces or review
// speed of a *new submission* only — never position, inclusion, verdict,
// or faster/slower publication of verified data changes. Basic data
// updates and corrections are always free and never delayed by payment.

export const STEPS = {
  fast_track: { price_usdt: 9, sla_hours: 48, refund_if_rejected: true,
    refund_if_sla_missed: true },
  category_sponsor: { price_usdt: 19, period_days: 30, slots_per_category: 1 },
  relaunch: { price_usdt: 15, window_days: 30 },
  verified_coupon: { price_usdt: 19, period_days: 90 },
};
export const CATEGORIES = ["free-llm-apis", "free-ai-chatbots",
  "free-ai-image-generators", "free-ai-video-generators",
  "free-ai-music-generators", "free-ai-writing-tools"];
export const PAID_REL = "sponsored nofollow noopener";
export const CPA_DISCLOSURE_EN =
  "Affiliate link: FreeQuota may earn a commission if you sign up. " +
  "Payment never affects ranking, order or recorded limits.";
export const CPA_DISCLOSURE_ES =
  "Enlace de afiliación: FreeQuota puede ganar una comisión si te " +
  "registras. El pago nunca afecta la clasificación, el orden ni los límites registrados.";

// Fast-track: expedited review of a NEW listing submission. Same
// inclusion criteria as the free queue; rejection or a missed SLA
// refunds in full to the sending address. Data updates/corrections of
// listed services are not eligible — they are free for everyone.
export function fastTrackTerms(paidAtMs) {
  return { ...STEPS.fast_track, deadline_ms: paidAtMs + STEPS.fast_track.sla_hours * 3600e3 };
}
export function fastTrackRefund({ decision, paid_at_ms, decided_at_ms }) {
  if (decision === "rejected") return { refund: true, reason: "rejected" };
  if (decided_at_ms == null || decided_at_ms > fastTrackTerms(paid_at_ms).deadline_ms)
    return { refund: true, reason: "sla_missed" };
  return { refund: false, reason: "reviewed_in_sla" };
}
export function validateFastTrack(req) {
  if (!req?.service_name || !/^https:\/\//.test(req?.official_url || ""))
    return { ok: false, error: "service_name and https official_url required" };
  if (req.kind && req.kind !== "new_submission")
    return { ok: false, error: "fast-track is only for new submissions; data updates are free" };
  return { ok: true, price_usdt: STEPS.fast_track.price_usdt };
}

// Category sponsor: one labelled card per /best/ category, outside the
// service list. Occupied only by an accepted/paid/live row for that
// category; never blocks or reorders the list itself.
export function categorySlotState(rows, category, now = Date.now()) {
  if (!CATEGORIES.includes(category)) return { ok: false, error: "unknown category" };
  const live = (rows || []).filter(r => r.step === "category_sponsor" &&
    r.category === category && ["accepted", "paid", "live"].includes(r.status) &&
    (!r.ends_at || r.ends_at > now));
  return { ok: true, category, slots_total: STEPS.category_sponsor.slots_per_category,
    slots_available: Math.max(0, STEPS.category_sponsor.slots_per_category - live.length),
    price_usdt: STEPS.category_sponsor.price_usdt, period_days: 30 };
}

// Relaunch: only after a verified, published free-tier change, within
// the window. Buys a labelled mention (changes feed + newsletter),
// never a ranking change. Unverified/pending flags do not qualify.
export function relaunchEligible(change, now = Date.now()) {
  if (!change || change.type === "flagged" || !change.verified_at)
    return { ok: false, error: "needs a verified published change" };
  const age = now - Date.parse(change.verified_at);
  if (!(age >= 0 && age <= STEPS.relaunch.window_days * 86400e3))
    return { ok: false, error: "outside 30-day relaunch window" };
  return { ok: true, price_usdt: STEPS.relaunch.price_usdt };
}

// Verified coupon/offer block: code checked on the official page,
// expiry and checked-date shown, removed when expired or false.
export function validateCoupon(c, now = Date.now()) {
  if (!c?.code || !/^https:\/\//.test(c?.official_url || ""))
    return { ok: false, error: "code and https official_url required" };
  if (!c.expires_at || Date.parse(c.expires_at) <= now)
    return { ok: false, error: "coupon needs a future expiry date" };
  if (!c.checked_at) return { ok: false, error: "checked_at required (verified, not claimed)" };
  return { ok: true, price_usdt: STEPS.verified_coupon.price_usdt,
    period_days: STEPS.verified_coupon.period_days,
    label: "Offer", rel: PAID_REL };
}

// CPA/affiliation: allowed only with adjacent disclosure + paid rel,
// and never changes order. A link without disclosure is not publishable.
export function validateCpaLink(link) {
  if (!/^https:\/\//.test(link?.url || "")) return { ok: false, error: "https url required" };
  if (link.rel !== PAID_REL) return { ok: false, error: `rel must be "${PAID_REL}"` };
  const d = link.disclosure || "";
  if (d !== CPA_DISCLOSURE_EN && d !== CPA_DISCLOSURE_ES)
    return { ok: false, error: "adjacent CPA disclosure required" };
  return { ok: true, affects_ranking: false };
}

export function stepsPublic() {
  return { steps: STEPS, categories: CATEGORIES, paid_rel: PAID_REL,
    cpa_disclosure: { en: CPA_DISCLOSURE_EN, es: CPA_DISCLOSURE_ES },
    never_buys: ["ranking", "inclusion", "verdict", "data-update speed"] };
}
