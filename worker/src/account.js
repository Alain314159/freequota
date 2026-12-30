// Light passwordless account: magic-link sign-in (outbox -> Himalaya),
// favorites sync, opt-in public stack + README card. No password is ever
// stored; magic tokens are single-use/2h (outbox dispatch can take ~30min), sessions hashed/30d.
// Self-contained: parent wires handleAccount() into index.js routes and
// adds /api/account/outbox to follow_dispatch.py (see data/RETENTION.md).
import { SERVICES } from "./dataset.js";
import { timingSafeEqualStr, validateEmail } from "./lib.js";
export const MAGIC_TTL_MS=2*60*60e3, SESSION_TTL_MS=30*86400e3, MAX_FAVORITES=200;
const IDS=new Set(SERVICES.map(s=>s.id)), BY_ID=new Map(SERVICES.map(s=>[s.id,s]));
const SLUG_RE=/^[a-z0-9][a-z0-9-]{2,39}$/;
const SITE="https://freequota.pages.dev";
const CORS={"Access-Control-Allow-Origin":"*","Access-Control-Allow-Methods":"GET,POST,PUT,DELETE,OPTIONS","Access-Control-Allow-Headers":"Content-Type, Authorization, X-Admin-Secret"};
const json=(o,s=200)=>new Response(JSON.stringify(o),{status:s,headers:{"Content-Type":"application/json","Cache-Control":"no-store",...CORS}});
async function sha(s){const b=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(s));return[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join("");}
const tok=()=>[...crypto.getRandomValues(new Uint8Array(32))].map(x=>x.toString(16).padStart(2,"0")).join("");
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

export function validateFavorites(v){
  if(!Array.isArray(v))return{error:"favorites must be an array of service ids"};
  // Removed/unknown ids and >200 lists never lock the account out:
  // unknown ids are dropped and reported, the cap truncates+reports.
  const all=[...new Set(v.map(String))];
  const known=all.filter(id=>IDS.has(id));
  const removed=all.filter(id=>!IDS.has(id));
  return{ok:true,favorites:known.slice(0,MAX_FAVORITES),
    removed_unknown:removed.length,
    truncated:Math.max(0,known.length-MAX_FAVORITES)};
}
export function validateAccountRequest(b){
  if(!b||typeof b!=="object")return{error:"JSON body required"};
  if(b.website)return{error:"invalid submission"};
  if(b.consent!==true)return{error:"consent: true required (magic-link sign-in email only)"};
  const v=validateEmail(b.email);if(v.error)return{error:v.error};
  const email=v.email;
  const locale=b.locale==null?"en":String(b.locale);
  if(!["en","es"].includes(locale))return{error:"locale must be en or es"};
  let favorites=[],removed_unknown=0,truncated=0;
  if(b.favorites!=null){const f=validateFavorites(b.favorites);if(f.error)return f;
    favorites=f.favorites;removed_unknown=f.removed_unknown;truncated=f.truncated;}
  return{ok:true,email,locale,favorites,removed_unknown,truncated};
}
export function validatePublicStack(b){
  if(!b||typeof b!=="object")return{error:"JSON body required"};
  const slug=String(b.slug||"").trim().toLowerCase();
  if(!SLUG_RE.test(slug))return{error:"slug: 3-40 chars, lowercase letters/digits/hyphens"};
  const title=String(b.title||"").trim();
  if(title.length<1||title.length>80)return{error:"title: 1-80 chars"};
  if(typeof b.public!=="boolean")return{error:"public: true/false required (explicit opt-in)"};
  return{ok:true,slug,title,public:b.public};
}
export function stackCardSvg(stack){
  const clip=(t,n)=>[...String(t)].length>n?[...String(t)].slice(0,n-1).join("")+"…":String(t);
  const names=clip(stack.services.slice(0,6).map(s=>s.name).join(" · ")||"No services yet",72);
  const title=clip(stack.title,42);
  const freeCount=stack.services.filter(s=>s.offer_type==="recurring_free"&&(s.service_status||"open")==="open").length;
  const finiteCount=stack.services.filter(s=>s.offer_type==="finite_free").length;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="640" height="120" role="img" aria-label="${esc(title)} on FreeQuota"><rect width="640" height="120" rx="12" fill="#171221"/><text x="24" y="38" font-family="system-ui" font-size="20" fill="#fff">${esc(title)}</text><text x="24" y="66" font-family="system-ui" font-size="14" fill="#cbb8ff">${esc(names)}</text><text x="24" y="94" font-family="system-ui" font-size="13" fill="#9a8fb5">${freeCount} of ${stack.services.length} with a real recurring free tier${finiteCount?` (+${finiteCount} finite)`:""} · FreeQuota · updated ${esc(stack.updated_at.slice(0,10))}</text></svg>`;
}
export function readmeSnippet(stack,origin){
  const title=String(stack.title||"").replace(/[\[\]()\\]/g,"\\$&").replace(/\s+/g," ");
  return `[![${title} — my stack on FreeQuota](${origin}/api/account/stack/${stack.slug}/card.svg)](${SITE}/account/?stack=${stack.slug})`;
}
const ready=new WeakSet();
export async function ensureAccount(env){
  if(ready.has(env.DB))return;
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS accounts(id INTEGER PRIMARY KEY,email TEXT NOT NULL UNIQUE,locale TEXT NOT NULL DEFAULT 'en',favorites TEXT NOT NULL DEFAULT '[]',stack_slug TEXT UNIQUE,stack_title TEXT,stack_public INTEGER NOT NULL DEFAULT 0,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS account_tokens(id INTEGER PRIMARY KEY,account_id INTEGER NOT NULL,kind TEXT NOT NULL,token_hash TEXT NOT NULL UNIQUE,expires_at INTEGER NOT NULL,used_at INTEGER,created_at INTEGER NOT NULL)`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS account_outbox(id INTEGER PRIMARY KEY,account_id INTEGER NOT NULL,kind TEXT NOT NULL,payload TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'queued',created_at INTEGER NOT NULL,sent_at INTEGER)`).run();
  // Pending pre-auth favorites/locale live on the magic token, never on
  // the account: knowing an email must not let anyone merge favorites
  // or change locale before the inbox owner clicks the link.
  const cols=new Set(((await env.DB.prepare("PRAGMA table_info(account_tokens)").all()).results||[]).map(r=>r.name));
  for(const [n,ddl] of [["pending_favorites","TEXT"],["pending_locale","TEXT"]])
    if(!cols.has(n))await env.DB.prepare(`ALTER TABLE account_tokens ADD COLUMN ${n} ${ddl}`).run();
  ready.add(env.DB);
}
const buckets=new Map();
async function rateLimited(req,env,scope,limit,now){
  const ip=req.headers.get("CF-Connecting-IP")||"?";
  const key=scope+":"+await sha("ip:"+(env.ANALYTICS_SALT||"freequota")+":"+new Date(now).toISOString().slice(0,10)+":"+ip)+":"+Math.floor(now/60000);
  const n=(buckets.get(key)||0)+1;if(buckets.size>5000)buckets.clear();buckets.set(key,n);return n>limit;
}
function adminGate(req,env){
  if(!env.SPONSOR_ADMIN_SECRET)return json({error:"admin not configured"},503);
  return timingSafeEqualStr(req.headers.get("X-Admin-Secret")||"",env.SPONSOR_ADMIN_SECRET)?null:json({error:"admin secret required"},401);
}
async function sessionAccount(req,env,now){
  const m=/^Bearer ([0-9a-f]{64})$/.exec(req.headers.get("Authorization")||"");if(!m)return null;
  await ensureAccount(env);
  return env.DB.prepare(`SELECT a.* FROM account_tokens t JOIN accounts a ON a.id=t.account_id WHERE t.kind='session' AND t.token_hash=? AND t.expires_at>? AND t.used_at IS NULL`).bind(await sha(m[1]),now).first();
}
const favs=a=>JSON.parse(a.favorites||"[]");
function publicStack(a,origin){
  const services=favs(a).map(id=>BY_ID.get(id)).filter(Boolean).map(s=>({id:s.id,name:s.name,category:s.category,has_free_tier:!!s.has_free_tier,offer_type:s.offer_type||null,service_status:s.service_status||"open",api_free_tier:s.api_free_tier??null,free_tier:s.free_tier,card_required:s.card_required,verified_at:s.verified_at,source_url:s.source_url,page_url:`${SITE}/services/${s.id}/`}));
  const stack={slug:a.stack_slug,title:a.stack_title,public:!!a.stack_public,updated_at:new Date(a.updated_at).toISOString(),services,
    count:services.length,removed_unknown:favs(a).length-services.length,
    real_free_count:services.filter(x=>x.offer_type==="recurring_free"&&x.service_status==="open").length,
    finite_free_count:services.filter(x=>x.offer_type==="finite_free").length,
    no_free_count:services.filter(x=>!x.has_free_tier).length,
    closed_or_winding_down_count:services.filter(x=>["closed","winding_down"].includes(x.service_status)).length};
  stack.readme_markdown=readmeSnippet(stack,origin);return stack;
}
async function requestLink(req,env,now){
  const v=validateAccountRequest(await req.json().catch(()=>null));if(v.error)return json({error:v.error},400);
  if(await rateLimited(req,env,"account",5,now))return json({error:"rate limited"},429);
  await ensureAccount(env);
  let a=await env.DB.prepare("SELECT * FROM accounts WHERE email=?").bind(v.email).first();
  if(!a){const ins=await env.DB.prepare("INSERT INTO accounts(email,locale,favorites,created_at,updated_at) VALUES(?,'en','[]',?,?)").bind(v.email,now,now).run();a={id:ins.meta.last_row_id,favorites:"[]"};}
  const recent=await env.DB.prepare("SELECT created_at FROM account_outbox WHERE account_id=? AND kind='magic' ORDER BY id DESC").bind(a.id).first();
  // Throttled re-requests never overwrite pending favorites/locale:
  // this endpoint is pre-auth, so knowing an email must not let a
  // third party replace what merges when the owner clicks the link.
  // The first request's pending values ride the existing token.
  if(!recent||now-recent.created_at>=15*60e3){
    const token=tok();
    await env.DB.prepare("INSERT INTO account_tokens(account_id,kind,token_hash,expires_at,created_at,pending_favorites,pending_locale) VALUES(?,'magic',?,?,?,?,?)").bind(a.id,await sha(token),now+MAGIC_TTL_MS,now,null,null).run(); // pre-auth favorites/locale are never stored: knowing an email must not plant what merges on click; the browser merges its own local list after sign-in
    const es=v.locale==="es";const link=`${SITE}${es?"/es":""}/account/?token=${token}`;
    await env.DB.prepare("INSERT INTO account_outbox(account_id,kind,payload,created_at) VALUES(?,'magic',?,?)").bind(a.id,JSON.stringify({to:v.email,subject:es?"Tu enlace de acceso a FreeQuota (2 horas)":"Your FreeQuota sign-in link (2 hours)",body:[es?"Abre este enlace para entrar sin contraseña y sincronizar tus favoritos:":"Open this link to sign in without a password and sync your favorites:","",link,"",es?"Caduca en 2 horas y sirve una sola vez. Si no fuiste tú, ignora este correo.":"It expires in 2 hours and works once. If this was not you, ignore this email.","","— zorvanx, FreeQuota"].join("\n"),magic_url:link}),now).run();
  }
  const throttled=!!recent&&now-recent.created_at<15*60e3;
  const es=v.locale==="es";
  return json({ok:true,status:"magic_link_queued",throttled,
    ...(throttled?{retry_after_seconds:Math.ceil((15*60e3-(now-recent.created_at))/1000)}:{}),
    note:throttled
      ?(es?"Ya se envió un enlace hace poco; usa ese correo o espera 15 minutos para pedir otro.":"A link was already queued recently; use that email or wait 15 minutes to request another.")
      :(es?"Si esa dirección puede entrar, se envió un enlace de un solo uso (2 horas). Sin contraseña.":"If that address can sign in, a one-time link (2 hours) was queued. No password needed.")});
}
async function exchange(req,env,now){
  const b=await req.json().catch(()=>null);const token=String(b?.token||"");
  if(!/^[0-9a-f]{64}$/.test(token))return json({error:"valid token required"},400);
  await ensureAccount(env);
  const t=await env.DB.prepare("SELECT * FROM account_tokens WHERE kind='magic' AND token_hash=? AND expires_at>? AND used_at IS NULL").bind(await sha(token),now).first();
  if(!t)return json({error:"link expired or already used; request a new one"},401);
  // Atomic single-use: concurrent exchanges of the same link race here;
  // only the update that flips used_at from NULL may mint a session.
  const claim=await env.DB.prepare("UPDATE account_tokens SET used_at=? WHERE id=? AND used_at IS NULL AND expires_at>?").bind(now,t.id,now).run();
  if(!claim.meta.changes)return json({error:"link expired or already used; request a new one"},401);
  // Inbox proven: now (and only now) merge the pending favorites/locale
  // that rode along with the magic-link request.
  let mergedTruncated=0;
  if(false && (t.pending_favorites||t.pending_locale)){ // legacy pending values are ignored, never merged
    const cur=await env.DB.prepare("SELECT * FROM accounts WHERE id=?").bind(t.account_id).first();
    let pending=[];try{pending=JSON.parse(t.pending_favorites||"[]")}catch{pending=[]}
    const allMerged=[...new Set([...favs(cur),...pending.filter(id=>IDS.has(id))])];
    const merged=allMerged.slice(0,MAX_FAVORITES);
    if(allMerged.length>MAX_FAVORITES)mergedTruncated=allMerged.length-MAX_FAVORITES;
    await env.DB.prepare("UPDATE accounts SET favorites=?,locale=?,updated_at=? WHERE id=?").bind(JSON.stringify(merged),["en","es"].includes(t.pending_locale)?t.pending_locale:cur.locale,now,t.account_id).run();
  }
  const session=tok();
  await env.DB.prepare("INSERT INTO account_tokens(account_id,kind,token_hash,expires_at,created_at) VALUES(?,'session',?,?,?)").bind(t.account_id,await sha(session),now+SESSION_TTL_MS,now).run();
  const a=await env.DB.prepare("SELECT * FROM accounts WHERE id=?").bind(t.account_id).first();
  return json({ok:true,session_token:session,expires_at:new Date(now+SESSION_TTL_MS).toISOString(),email:a.email,favorites:favs(a),stack:a.stack_slug?publicStack(a,new URL(req.url).origin):null,
    ...(mergedTruncated?{favorites_truncated:mergedTruncated,note:`Favorites capped at ${MAX_FAVORITES}; ${mergedTruncated} were not kept.`}:{})});
}
export async function handleAccount(req,env,{now=Date.now()}={}){
  const url=new URL(req.url),p=url.pathname;
  if(!p.startsWith("/api/account/")&&p!=="/api/account")return null;
  if(req.method==="OPTIONS")return new Response(null,{status:204,headers:CORS});
  const METHODS={"/api/account/request":["POST"],"/api/account/session":["POST"],"/api/account/outbox":["GET","POST"],"/api/account/me":["GET"],"/api/account/favorites":["GET","PUT"],"/api/account/public-stack":["PUT"],"/api/account/logout":["POST"],"/api/account":["DELETE"]};
  if(METHODS[p]&&!METHODS[p].includes(req.method))
    return new Response(JSON.stringify({error:`method ${req.method} not allowed; use ${METHODS[p].join(" or ")}`}),{status:405,headers:{"Content-Type":"application/json",Allow:METHODS[p].join(", "),...CORS}});
  if(p==="/api/account/request"&&req.method==="POST")return requestLink(req,env,now);
  if(p==="/api/account/session"&&req.method==="POST")return exchange(req,env,now);
  if(p==="/api/account/outbox"&&["GET","POST"].includes(req.method)){
    const g=adminGate(req,env);if(g)return g;await ensureAccount(env);
    if(req.method==="GET"){const rows=(await env.DB.prepare("SELECT id,kind,payload FROM account_outbox WHERE status='queued' ORDER BY id LIMIT 100").all()).results;return json({outbox:rows.map(r=>({id:r.id,kind:r.kind,...JSON.parse(r.payload)}))});}
    const b=await req.json().catch(()=>({}));let marked=0;
    for(const id of(b.sent_ids||[]).filter(Number.isInteger)){const u=await env.DB.prepare("UPDATE account_outbox SET status='sent',sent_at=?,payload='{}' WHERE id=? AND status='queued'").bind(now,id).run();marked+=u.meta.changes;}
    return json({ok:true,marked});
  }
  const stackMatch=/^\/api\/account\/stack\/([a-z0-9-]+)(\/card\.svg)?$/.exec(p);
  if(stackMatch&&["GET","HEAD"].includes(req.method)){
    await ensureAccount(env);
    const a=await env.DB.prepare("SELECT * FROM accounts WHERE stack_slug=? AND stack_public=1").bind(stackMatch[1]).first();
    if(!a)return json({error:"public stack not found"},404);
    const stack=publicStack(a,url.origin);
    if(stackMatch[2])return new Response(req.method==="HEAD"?null:stackCardSvg(stack),{headers:{"Content-Type":"image/svg+xml","Cache-Control":"public, max-age=3600",...CORS}});
    const body=JSON.stringify({ok:true,stack});
    return new Response(req.method==="HEAD"?null:body,{headers:{"Content-Type":"application/json","Content-Length":String(new TextEncoder().encode(body).length),...CORS}});
  }
  const a=await sessionAccount(req,env,now);
  if(!a)return json({error:"sign-in required (magic link)"},401);
  if(p==="/api/account/me"&&req.method==="GET")return json({ok:true,email:a.email,favorites:favs(a),stack:a.stack_slug?publicStack(a,url.origin):null});
  if(p==="/api/account/favorites"&&req.method==="GET")return json({ok:true,favorites:favs(a)});
  if(p==="/api/account/favorites"&&req.method==="PUT"){
    const b=await req.json().catch(()=>null);const v=validateFavorites(b?.favorites);if(v.error)return json({error:v.error},400);
    const all=b.merge?[...new Set([...favs(a),...v.favorites])]:v.favorites;
    const next=all.slice(0,MAX_FAVORITES);
    await env.DB.prepare("UPDATE accounts SET favorites=?,updated_at=? WHERE id=?").bind(JSON.stringify(next),now,a.id).run();
    const trunc=Math.max(0,all.length-MAX_FAVORITES)+(v.truncated||0);
    return json({ok:true,favorites:next,
      ...(v.removed_unknown?{removed_unknown:v.removed_unknown}:{}),
      ...(trunc?{favorites_truncated:trunc,
        note:`Favorites capped at ${MAX_FAVORITES}; ${trunc} were not kept.`}:{})});
  }
  if(p==="/api/account/public-stack"&&req.method==="PUT"){
    const v=validatePublicStack(await req.json().catch(()=>null));if(v.error)return json({error:v.error},400);
    const clash=await env.DB.prepare("SELECT id FROM accounts WHERE stack_slug=? AND id<>?").bind(v.slug,a.id).first();
    if(clash)return json({error:"slug already taken"},409);
    await env.DB.prepare("UPDATE accounts SET stack_slug=?,stack_title=?,stack_public=?,updated_at=? WHERE id=?").bind(v.slug,v.title,v.public?1:0,now,a.id).run();
    const updated=await env.DB.prepare("SELECT * FROM accounts WHERE id=?").bind(a.id).first();
    return json({ok:true,stack:publicStack(updated,url.origin)});
  }
  if(p==="/api/account/logout"&&req.method==="POST"){
    const token=(req.headers.get("Authorization")||"").slice(7);
    await env.DB.prepare("UPDATE account_tokens SET used_at=? WHERE kind='session' AND token_hash=?").bind(now,await sha(token)).run();
    return json({ok:true});
  }
  if(p==="/api/account"&&req.method==="DELETE"){
    // Deleting the account also deletes the newsletter subscription
    // for the same address (separate table, same person).
    try{const nl=await env.DB.prepare("SELECT id FROM newsletter_subscribers WHERE email=?").bind(a.email).first();
      if(nl){await env.DB.prepare("DELETE FROM newsletter_outbox WHERE subscriber_id=?").bind(nl.id).run();
        await env.DB.prepare("DELETE FROM newsletter_subscribers WHERE id=?").bind(nl.id).run();}}catch{}
    await env.DB.prepare("DELETE FROM account_outbox WHERE account_id=?").bind(a.id).run();
    await env.DB.prepare("DELETE FROM account_tokens WHERE account_id=?").bind(a.id).run();
    await env.DB.prepare("DELETE FROM accounts WHERE id=?").bind(a.id).run();
    return json({ok:true,deleted:true});
  }
  return json({error:"unknown account endpoint"},404);
}
