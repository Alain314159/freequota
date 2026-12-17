export const ADDR="0xBFb17191B4f4E5f18463E6Fb7a3640ff64574372";
export const USDT="0x55d398326f99059fF775485246999027B3197955";
export const TRANSFER="0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef";
const RESERVED=/^(admin|official|free ?tier ?radar|support|team|moderator|binance|trust ?wallet)$/i;
const BAD=/\b(fuck|shit|bitch|nigger|faggot|puta|mierda|cojones?|maric[oó]n)\b/i;
export function filterName(raw){
  if(raw==null||String(raw).trim()==="")return{ok:true,name:null};
  let n=String(raw).normalize("NFKC").trim().replace(/\s+/g," ");
  if(n.length>40)return{ok:false,error:"name too long (max 40)"};
  if(/https?:|www\.|\.(com|net|org|io|xyz|top)\b|@|</i.test(n))return{ok:false,error:"links not allowed in name"};
  if(!/^[\p{L}\p{N} ._\-']+$/u.test(n))return{ok:false,error:"only letters, numbers, space . _ - ' allowed"};
  if(RESERVED.test(n)||BAD.test(n))return{ok:false,error:"name not allowed"};
  return{ok:true,name:n};
}
// amounts in micro-USDT (1e-6). Pledge amount = base + 0.001000 + code(0..9999 micro)
export function pledgeAmountMicro(baseUsdt,code){
  if(!Number.isInteger(baseUsdt)||baseUsdt<1||baseUsdt>10000)throw new Error("amount must be whole USDT 1..10000");
  if(!Number.isInteger(code)||code<1000||code>9999)throw new Error("bad code");
  return baseUsdt*1000000+code;
}
export function formatMicro(m){const s=String(m).padStart(7,"0");return s.slice(0,-6)+"."+s.slice(-6);}
export function weiToMicro(wei){return Number(BigInt(wei)/1000000000000n);} // 18->6 dec, floor
// exact, or exchange deducted whole cents (multiples of 10000 micro) up to 0.10 USDT
export function matchesPledge(receivedMicro,pledgeMicro){
  const diff=pledgeMicro-receivedMicro;
  return diff===0||(diff>0&&diff<=100000&&diff%10000===0);
}
export function parseTransferLog(log){
  if(!log||log.address?.toLowerCase()!==USDT.toLowerCase())return null;
  const t=log.topics||[]; if(t[0]!==TRANSFER||t.length<3)return null;
  const to="0x"+t[2].slice(-40); if(to.toLowerCase()!==ADDR.toLowerCase())return null;
  return{tx_hash:log.transactionHash,log_index:parseInt(log.logIndex,16),block_number:parseInt(log.blockNumber,16),
    from_addr:"0x"+t[1].slice(-40),amount_micro:weiToMicro(BigInt(log.data))};
}
