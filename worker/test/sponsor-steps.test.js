import { test } from "node:test";
import assert from "node:assert";
import { fastTrackRefund, validateFastTrack, categorySlotState,
  relaunchEligible, validateCoupon, validateCpaLink, stepsPublic,
  CPA_DISCLOSURE_EN } from "../src/sponsor-steps.js";

const T0 = Date.parse("2026-12-29T00:00:00Z");
test("approved step prices: fast-track 9, category 19/30d, relaunch 15, coupon 19/90d", () => {
  const s = stepsPublic().steps;
  assert.deepEqual([s.fast_track.price_usdt, s.category_sponsor.price_usdt,
    s.category_sponsor.period_days, s.relaunch.price_usdt,
    s.verified_coupon.price_usdt, s.verified_coupon.period_days],
    [9, 19, 30, 15, 19, 90]);
});
test("fast-track refunds on rejection and on missed SLA, not in-SLA acceptance", () => {
  assert.equal(fastTrackRefund({ decision: "rejected", paid_at_ms: T0, decided_at_ms: T0 }).refund, true);
  assert.equal(fastTrackRefund({ decision: "accepted", paid_at_ms: T0, decided_at_ms: T0 + 49 * 3600e3 }).reason, "sla_missed");
  assert.equal(fastTrackRefund({ decision: "accepted", paid_at_ms: T0, decided_at_ms: T0 + 3600e3 }).refund, false);
  assert.equal(validateFastTrack({ service_name: "X", official_url: "https://x.dev", kind: "data_update" }).ok, false);
  assert.equal(validateFastTrack({ service_name: "X", official_url: "https://x.dev" }).ok, true);
});
test("category sponsor: one slot, unknown category rejected, expired frees slot", () => {
  assert.equal(categorySlotState([], "free-llm-apis", T0).slots_available, 1);
  const rows = [{ step: "category_sponsor", category: "free-llm-apis", status: "live", ends_at: T0 + 86400e3 }];
  assert.equal(categorySlotState(rows, "free-llm-apis", T0).slots_available, 0);
  assert.equal(categorySlotState(rows, "free-llm-apis", T0 + 2 * 86400e3).slots_available, 1);
  assert.equal(categorySlotState([], "nope", T0).ok, false);
});
test("relaunch only for verified published change inside 30 days", () => {
  assert.equal(relaunchEligible({ type: "limit_changed", verified_at: "2026-12-20" }, T0).ok, true);
  assert.equal(relaunchEligible({ type: "flagged", verified_at: "2026-12-20" }, T0).ok, false);
  assert.equal(relaunchEligible({ type: "limit_changed", verified_at: "2026-11-01" }, T0).ok, false);
});
test("coupon needs code, official https, future expiry, checked date", () => {
  const good = { code: "FREE10", official_url: "https://x.dev/pricing",
    expires_at: "2027-01-31", checked_at: "2026-12-29" };
  assert.equal(validateCoupon(good, T0).ok, true);
  assert.equal(validateCoupon({ ...good, expires_at: "2026-01-01" }, T0).ok, false);
  assert.equal(validateCoupon({ ...good, checked_at: null }, T0).ok, false);
});
test("CPA link publishable only with disclosure and paid rel, never ranking", () => {
  const good = { url: "https://x.dev/?ref=fq", rel: "sponsored nofollow noopener", disclosure: CPA_DISCLOSURE_EN };
  assert.deepEqual(validateCpaLink(good), { ok: true, affects_ranking: false });
  assert.equal(validateCpaLink({ ...good, disclosure: "" }).ok, false);
  assert.equal(validateCpaLink({ ...good, rel: "noopener" }).ok, false);
  assert.ok(stepsPublic().never_buys.includes("ranking"));
});
