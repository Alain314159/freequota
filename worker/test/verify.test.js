import { test } from "node:test";
import assert from "node:assert";
import { ADDR, USDT, TRANSFER, decideQuorum, sponsorPaymentCheck,
  validateSponsorCopy, sponsorBlocksSlot, sponsorEffectiveStatus,
  timingSafeEqualStr, MIN_CONFIRMATIONS } from "../src/lib.js";

const pad = a => "0x" + "0".repeat(24) + a.slice(2).toLowerCase();
const FROM = "0x1111111111111111111111111111111111111111";
const HASH = "0x" + "ab".repeat(32);
const BLOCK_HASH = "0x" + "cd".repeat(32);
function receipt({ block = 900, amount = 5000000, status = "0x1", blockHash = BLOCK_HASH, to = ADDR } = {}) {
  return { status, blockNumber: "0x" + block.toString(16), blockHash,
    logs: [{ address: USDT, topics: [TRANSFER, pad(FROM), pad(to)],
      data: "0x" + (BigInt(amount) * 1000000000000n).toString(16),
      transactionHash: HASH, logIndex: "0x0", blockNumber: "0x" + block.toString(16) }] };
}
const obs = (head, r, blockHash = BLOCK_HASH) => ({ endpoint: "x", head, receipt: r, blockHash });

test("quorum: 2 agreeing endpoints at >=30 confirmations verify", () => {
  const v = decideQuorum([obs(930, receipt()), obs(935, receipt()), obs(900, null)]);
  assert.equal(v.ok, true);
  assert.equal(v.confirmations, 30); // quorum-guaranteed depth, not the max
  assert.equal(v.transfers[0].amount_micro, 5000000);
});

test("quorum: a single endpoint can never verify (no false positive)", () => {
  const v = decideQuorum([obs(2000, receipt()), obs(2000, null), obs(2000, null)]);
  assert.equal(v.ok, false);
  assert.equal(v.reason, "no_quorum");
});

test("quorum: agreeing but under 30 confirmations waits", () => {
  const v = decideQuorum([obs(929, receipt()), obs(929, receipt()), obs(940, receipt())]);
  assert.equal(v.ok, false);
  assert.equal(v.reason, "insufficient_confirmations");
  assert.equal(v.confirmations, 29);
  assert.equal(v.required, MIN_CONFIRMATIONS);
});

test("quorum: disagreement on block hash / amount does not verify", () => {
  const fork = receipt({ blockHash: "0x" + "ef".repeat(32) });
  const v = decideQuorum([obs(2000, receipt()), obs(2000, fork, fork.blockHash),
    obs(2000, receipt({ amount: 999000000 }))]);
  assert.equal(v.ok, false);
  assert.equal(v.reason, "no_quorum");
});

test("quorum: receipt on a fork (canonical hash differs) is ignored", () => {
  const v = decideQuorum([obs(2000, receipt(), "0x" + "ef".repeat(32)),
    obs(2000, receipt(), "0x" + "ef".repeat(32)), obs(2000, null)]);
  assert.equal(v.ok, false);
});

test("quorum: one lying endpoint is outvoted by two honest ones", () => {
  const v = decideQuorum([obs(2000, receipt({ amount: 999000000 })),
    obs(2000, receipt()), obs(2000, receipt())]);
  assert.equal(v.ok, true);
  assert.equal(v.transfers[0].amount_micro, 5000000);
});

test("quorum: definitive negatives need quorum too", () => {
  assert.equal(decideQuorum([obs(2000, null), obs(2000, null), obs(2000, null)]).reason, "not_found");
  assert.equal(decideQuorum([obs(2000, null), obs(2000, receipt()), obs(2000, null)]).reason, "no_quorum");
  const failed = receipt({ status: "0x0" });
  assert.equal(decideQuorum([obs(2000, failed), obs(2000, failed), obs(2000, null)]).reason, "failed");
  const elsewhere = receipt({ to: FROM });
  assert.equal(decideQuorum([obs(2000, elsewhere), obs(2000, elsewhere), obs(2000, null)]).reason, "no_transfer");
  assert.equal(decideQuorum([]).reason, "no_quorum");
});

test("sponsor payment: exactly one transfer of exactly 29 USDT", () => {
  const t = a => [{ amount_micro: a, log_index: 0 }];
  assert.ok(sponsorPaymentCheck(t(29000000)).ok);
  assert.ok(!sponsorPaymentCheck(t(28999999)).ok);
  assert.ok(!sponsorPaymentCheck(t(29001234)).ok); // pledge suffix is not sponsor pay
  assert.ok(!sponsorPaymentCheck([...t(29000000), ...t(1000000)]).ok);
  assert.ok(!sponsorPaymentCheck([]).ok);
});

test("sponsor copy shape: name<=40, tagline<=90, one https link", () => {
  assert.ok(validateSponsorCopy({ name: "Acme", tagline: "Free tier for X", link: "https://acme.example" }).ok);
  assert.ok(!validateSponsorCopy({ name: "Acme", tagline: "x".repeat(91), link: "https://acme.example" }).ok);
  assert.ok(!validateSponsorCopy({ name: "Acme", tagline: "see acme.example", link: "https://acme.example" }).ok);
  assert.ok(!validateSponsorCopy({ name: "Acme", tagline: "ok", link: "http://acme.example" }).ok);
  assert.ok(!validateSponsorCopy({ name: "Admin", tagline: "ok", link: "https://acme.example" }).ok);
});

test("sponsor slot blocking respects reservation and period expiry", () => {
  const now = 1_000_000;
  assert.ok(sponsorBlocksSlot({ status: "accepted", reserved_until: now + 1 }, now));
  assert.ok(!sponsorBlocksSlot({ status: "accepted", reserved_until: now - 1 }, now));
  assert.equal(sponsorEffectiveStatus({ status: "accepted", reserved_until: now - 1 }, now), "reservation_expired");
  assert.ok(sponsorBlocksSlot({ status: "paid" }, now));
  assert.ok(sponsorBlocksSlot({ status: "live", ends_at: now + 1 }, now));
  assert.ok(!sponsorBlocksSlot({ status: "live", ends_at: now - 1 }, now));
  assert.ok(!sponsorBlocksSlot({ status: "cancelled" }, now));
});

test("timing-safe compare", () => {
  assert.ok(timingSafeEqualStr("secret", "secret"));
  assert.ok(!timingSafeEqualStr("secret", "secrex"));
  assert.ok(!timingSafeEqualStr("", ""));
  assert.ok(!timingSafeEqualStr("secret", ""));
});
