import test from "node:test";import assert from "node:assert";
import {cacheable,withCache} from "../src/cache-proxy.js";
test("cache proxy",async()=>{assert.equal(cacheable(new Request("https://x/api/v1"),new URL("https://x/api/v1")),true);assert.equal(cacheable(new Request("https://x/api/v1?token=1"),new URL("https://x/api/v1?token=1")),false);
let store=new Map();const cache={match:async k=>store.get(k.url)?.clone(),put:async(k,v)=>store.set(k.url,v)};
let n=0;const p=async()=>new Response("ok"+(++n));
let r=await withCache(new Request("https://x/api/v1"),new URL("https://x/api/v1"),p,cache);assert.equal(r.headers.get("X-FreeQuota-Cache"),"MISS");
r=await withCache(new Request("https://x/api/v1"),new URL("https://x/api/v1"),p,cache);assert.equal(await r.text(),"ok1");});
