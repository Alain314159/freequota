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

// Fast-track: expedited review of a NEW listing submission. Same
// inclusion criteria as the free queue; rejection or a missed SLA
// refunds in full to the sending address. Data updates/corrections of
// listed services are not eligible — they are free for everyone.
export function fastTrackTerms(paidAtMs) {
  return { ...STEPS.fast_track, deadline_ms: paidAtMs + STEPS.fast_track.sla_hours * 3600e3 };
}
export function fastTrackRefund({ decision, paid_at_ms, decided_at_ms } = {}) {
  if (!Number.isFinite(paid_at_ms) || paid_at_ms <= 0)
    return { refund: true, reason: "invalid_payment_time" };
  if (decision === "rejected") return { refund: true, reason: "rejected" };
  if (decision !== "accepted")
    return { refund: true, reason: "no_decision" };
  if (!Number.isFinite(decided_at_ms) || decided_at_ms < paid_at_ms ||
      decided_at_ms > fastTrackTerms(paid_at_ms).deadline_ms)
    return { refund: true, reason: "sla_missed" };
  return { refund: false, reason: "reviewed_in_sla" };
}
const httpsUrl = (u) => {
  try { const x = new URL(String(u || ""));
    return x.protocol === "https:" && !x.username && !x.password &&
      x.hostname.includes(".") ? x.href : null;
  } catch { return null; }
};
export function validateFastTrack(req) {
  if (!req || typeof req !== "object" ||
      typeof req.service_name !== "string" ||
      !req.service_name.trim() || req.service_name.trim().length > 80 ||
      !httpsUrl(req.official_url))
    return { ok: false, error: "service_name (1-80 chars) and https official_url without credentials required" };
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
    // An expired 48h reservation frees the slot; a live row past its
    // end (and any extension/bonus) frees it too.
    !(r.status === "accepted" && r.reserved_until != null && now > r.reserved_until) &&
    !(r.status === "live" && r.ends_at != null &&
      now > Math.max(r.ends_at, r.extension_ends_at || 0, r.bonus_ends_at || 0)));
  return { ok: true, category, slots_total: STEPS.category_sponsor.slots_per_category,
    slots_available: Math.max(0, STEPS.category_sponsor.slots_per_category - live.length),
    price_usdt: STEPS.category_sponsor.price_usdt, period_days: 30 };
}

// Relaunch: only after a verified, published free-tier change, within
// the window. Buys a labelled mention (changes feed + newsletter),
// never a ranking change. Unverified/pending flags do not qualify.
export function relaunchEligible(change, now = Date.now()) {
  if (!change || typeof change !== "object" || change.type === "flagged" ||
      !change.verified_at || !change.source_url || !httpsUrl(change.source_url) ||
      !Number.isFinite(now))
    return { ok: false, error: "needs a verified published change with https source_url" };
  const age = now - Date.parse(change.verified_at);
  if (!(age >= 0 && age <= STEPS.relaunch.window_days * 86400e3))
    return { ok: false, error: "outside 30-day relaunch window" };
  return { ok: true, price_usdt: STEPS.relaunch.price_usdt };
}

// Verified coupon/offer block: code checked on the official page,
// expiry and checked-date shown, removed when expired or false.
export function validateCoupon(c, now = Date.now()) {
  if (!c || typeof c !== "object" || typeof c.code !== "string" ||
      !c.code.trim() || c.code.trim().length > 64 || /\s/.test(c.code.trim()) ||
      !httpsUrl(c.official_url) || !Number.isFinite(now))
    return { ok: false, error: "code (no spaces, max 64) and https official_url without credentials required" };
  if (!c.expires_at || !Number.isFinite(Date.parse(c.expires_at)) ||
      Date.parse(c.expires_at) <= now)
    return { ok: false, error: "coupon needs a future expiry date" };
  if (!c.checked_at || !Number.isFinite(Date.parse(c.checked_at)) ||
      Date.parse(c.checked_at) > now)
    return { ok: false, error: "checked_at required, not in the future (verified, not claimed)" };
  return { ok: true, price_usdt: STEPS.verified_coupon.price_usdt,
    period_days: STEPS.verified_coupon.period_days,
    label: "Offer", rel: PAID_REL };
}

// Affiliate/CPA placement is not sold at all (removed cycle 12):
// no affiliate links, no commissions, no CPA placement — ever.

export const CARD_STEPS = {
  founding: { price_usdt: 29, period_days: 30, bonus_days: 30, slots: 3,
    click_guarantee: 50, price_lock_months: 6 },
  regular: { price_usdt: 49, period_days: 30, bonus_days: 0,
    click_guarantee: null, price_lock_months: null },
  category_sponsor: { price_usdt: 19, period_days: 30, bonus_days: 0, slots_per_category: 1,
    click_guarantee: null, price_lock_months: null },
};
export function stepsPublic() {
  return { steps: STEPS, card_steps: CARD_STEPS, categories: CATEGORIES, paid_rel: PAID_REL,
    never_buys: ["ranking", "inclusion", "verdict", "data-update speed",
      "affiliate placement", "CPA placement"] };
}
