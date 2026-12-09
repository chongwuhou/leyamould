// The same stable hash is used by CI preview and the authenticated batch handler.
export const FIELDS=["intro","sections","checklist","matrix","faqs","cta"];
const hosts=new Set(["www.cetie.org","www.iso.org","www.fda.gov","eur-lex.europa.eu","help.autodesk.com","store.astm.org","www.meusburger.com"]);
const stable=value=>Array.isArray(value)?value.map(stable):value!==null && typeof value==="object"?Object.fromEntries(Object.keys(value).sort().map(k=>[k,stable(value[k])])):value;
export async function digest(value){
 const bytes=new TextEncoder().encode(JSON.stringify(stable(value)));
 return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),v=>v.toString(16).padStart(2,"0")).join("");
}
const exactKeys=(v,keys)=>v && typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).sort().join("|")===[...keys].sort().join("|");
const text=v=>typeof v==="string"&&v.trim().length>=2&&v.length<=6000&&!/[<>\u0000-\u0008]/.test(v);
const list=(a,n,f)=>Array.isArray(a)&&a.length===n&&a.every(f);
const obj=(v,k)=>exactKeys(v,k)&&k.every(key=>text(v[key]));
const langs=(v,f)=>exactKeys(v,["en","es"])&&["en","es"].every(k=>f(v[k]));
export function validPatch(body,sources){
 if(!exactKeys(body,FIELDS)||!langs(body.intro,text)||!langs(body.cta,text)||
    !langs(body.sections,a=>list(a,7,v=>obj(v,["heading","paragraph"])))||
    !langs(body.faqs,a=>list(a,4,v=>obj(v,["question","answer"])))||
    !langs(body.checklist,a=>list(a,10,text))||!exactKeys(body.matrix,["headers","rows"])||
    !langs(body.matrix.headers,a=>list(a,3,text))||!Array.isArray(body.matrix.rows)||!body.matrix.rows.length||body.matrix.rows.length>15||
    !body.matrix.rows.every(v=>langs(v,a=>list(a,3,text))))return false;
 if(!Array.isArray(sources)||sources.length>10)return false;
 const used=new Set();
 return sources.every(v=>{
  if(!exactKeys(v,["url","label","boundary"])||!langs(v.label,text)||!langs(v.boundary,text))return false;
  try{const u=new URL(v.url);if(!hosts.has(u.hostname)||u.protocol!=="https:"||u.username||u.password||u.port||used.has(u.href)||/\s/.test(v.url))return false;used.add(u.href);return true}catch{return false}
 });
}
export function bodyOf(editorial){
 if(!editorial||!FIELDS.every(k=>Object.hasOwn(editorial,k)))return null;
 return Object.fromEntries(FIELDS.map(k=>[k,editorial[k]]));
}
function sourceUrl(entry){
 const value=typeof entry==="string"?(entry.match(/https?:\/\/\S+$/)||[])[0]:entry?.url;
 if(!value)return "";try{return new URL(value).href}catch{return "";}
}
export function mergedEditorial(previous,body,sources){
 if(!Array.isArray(previous.evidenceSources))throw Error("Unsupported existing evidence shape");
 const existing=previous.evidenceSources, seen=new Set(existing.map(sourceUrl).filter(Boolean));
 const additions=sources.filter(v=>!seen.has(sourceUrl(v)));
 const materiallyChanged=JSON.stringify(stable(bodyOf(previous)))!==JSON.stringify(stable(body))||additions.length>0;
 const date=materiallyChanged && previous.lastReviewed==="2026-11-24"?{lastReviewed:"2026-12-09"}:{};
 return {...previous,...body,...date,evidenceSources:[...existing,...additions]};
}
export const SEED_PROFILE="d1-seed-20261125-f2aaa0c";
export function trustedOldProfile(current,approved){
 if(current===approved.baseline)return "versioned-registry";
 if(current===approved.oldProfiles?.[SEED_PROFILE])return SEED_PROFILE;
 return null;
}
export async function classify(row,approved,body,sources){
 if(!approved||!validPatch(body,sources)||await digest({body,sources})!==approved.reviewed)return "unapproved";
 if(row?.status!=="published"||!bodyOf(row.editorial))return "missing-or-unpublished";
 const current=await digest(bodyOf(row.editorial));
 if(!Array.isArray(row.editorial.evidenceSources))return "owner-conflict";
 if(current===await digest(body) && (await digest(mergedEditorial(row.editorial,body,sources))===await digest(row.editorial)))return "already-applied";
 return trustedOldProfile(current,approved)?"ready":"owner-conflict";
}
