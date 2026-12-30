import test from "node:test"; import assert from "node:assert";
import { weeklyEvent, weeklyBadge, deals, foundingBonus, validateSignal } from "../src/community.js";
import { ownerReportData } from "../src/claim.js";
test("weekly rank verified only, votes never decide",()=>{
 const ev=weeklyEvent([{service_id:"groq",date:"2026-12-28",summary:"a",type:"changed"},
 {service_id:"groq",date:"2026-12-29",summary:"b",type:"changed"},
 {service_id:"exa",date:"2026-12-29",summary:"c",type:"flagged"}],new Date("2026-12-29T12:00:00Z"));
 assert.equal(ev.total_verified_changes,2); assert.equal(ev.rank[0].service_id,"groq");
 assert.match(ev.criterion,/never decide/); assert.match(weeklyBadge(ev),/svg/);});
test("deals labelled, expired separated, expiry honest",()=>{
 const d=deals([{id:"a",name:"A",has_free_tier:false,free_tier:"$100 startup credits",expires:"2026-01-01",verified_at:"2026-12-01",source_url:"https://a.example"},
 {id:"b",name:"B",has_free_tier:false,free_tier:"14-day trial",expires:"trial",verified_at:"2026-12-01",source_url:"https://b.example"}],"2026-12-29");
 assert.equal(d.expired.length,1); assert.equal(d.live[0].kind,"trial");
 assert.equal(d.live[0].expiry_date,null);});
test("founding bonus slots",()=>{assert.equal(foundingBonus(0).bonus_slots_left,3);
 assert.equal(foundingBonus(3).bonus_available,false);});
test("signal validation",()=>{assert.ok(validateSignal({service_id:"groq",kind:"useful"}).ok);
 assert.ok(validateSignal({service_id:"nope",kind:"useful"}).error);});
test("owner panel report next actions",()=>{
 const r=ownerReportData({id:"groq",name:"Groq",has_free_tier:true,free_tier:"x",verified_at:"2026-12-29",source_url:"https://groq.com"},null);
 assert.ok(r.next_actions.length>=3); assert.ok(r.embeds);});
