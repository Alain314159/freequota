// API cache proxy: Cache API for public GET /api/v1, stale-if-error, no auth/PII routes.
export const CACHE_VERSION = "27";
export const cacheable = (req,url)=>req.method==="GET" && url.pathname.startsWith("/api/v1") && !url.searchParams.has("token");
export async function withCache(req,url,produce,cache=globalThis.caches?.default){
 if(!cacheable(req,url)||!cache) return produce();
 const keyUrl=new URL(url.toString());keyUrl.searchParams.set("__fqv",CACHE_VERSION);const key=new Request(keyUrl.toString(),{method:"GET"}); // v27: bypass pre-cycle27 cached responses (negation/search semantics changed)
 const hit=await cache.match(key);
 if(hit){const h=new Headers(hit.headers);h.set("X-FreeQuota-Cache","HIT");h.set("X-FreeQuota-Cache-Version",CACHE_VERSION);return new Response(hit.body,{status:hit.status,headers:h});}
 try{const res=await produce(); if(res.ok){const c=res.clone();const h=new Headers(c.headers);h.set("Cache-Control","public, max-age=3600, stale-if-error=86400");await cache.put(key,new Response(c.body,{status:c.status,headers:h}));} const h=new Headers(res.headers);h.set("X-FreeQuota-Cache","MISS");h.set("X-FreeQuota-Cache-Version",CACHE_VERSION);return new Response(res.body,{status:res.status,headers:h});}
 catch(e){ if(hit) return hit; throw e; }
}
