import{test}from"node:test";import assert from"node:assert";
import{filterName,pledgeAmountMicro,formatMicro,matchesPledge,parseTransferLog,ADDR,USDT,TRANSFER}from"../src/lib.js";
test("suffix v2",()=>{assert.equal(formatMicro(pledgeAmountMicro(5,1234)),"5.001234");
 assert.ok(matchesPledge(5001234,5001234));assert.ok(matchesPledge(4991234,5001234)); // -0.01 fee
 assert.ok(!matchesPledge(4991235,5001234));assert.ok(!matchesPledge(5001234,6001234));});
test("names",()=>{assert.equal(filterName("  Ana María ").name,"Ana María");assert.equal(filterName("").name,null);
 assert.ok(!filterName("visit evil.com").ok);assert.ok(!filterName("Admin").ok);assert.ok(!filterName("<b>x</b>").ok);});
test("log parse",()=>{const pad=a=>"0x"+"0".repeat(24)+a.slice(2).toLowerCase();
 const log={address:USDT,topics:[TRANSFER,pad("0x1111111111111111111111111111111111111111"),pad(ADDR)],
 data:"0x"+(5001234n*1000000000000n).toString(16),transactionHash:"0xabc",logIndex:"0x2",blockNumber:"0x10"};
 const p=parseTransferLog(log);assert.equal(p.amount_micro,5001234);assert.equal(p.log_index,2);});
