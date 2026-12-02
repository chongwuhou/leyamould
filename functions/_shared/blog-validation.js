// Blog field validation/normalization helpers.
// This module has no D1 or HTML dependencies, so repository and rendering
// layers can share the same checks without importing each other.
export const str=(value,max=300)=>String(value??'').trim().slice(0,max);
export const vettedBlogPerson=post=>{
 const person=post?.authorPerson;
 if(!person||person.verified!==true)return null;
 const name=str(person.name,100),jobTitle=str(person.jobTitle,120),url=str(person.url,300);
 if(name.length<2||jobTitle.length<3)return null;
 if(!/^https:\/\/(?:xuyibottles\.com\/[a-z0-9/_-]+\/|(?:www\.)?linkedin\.com\/in\/[a-z0-9_-]+\/?$)/i.test(url))return null;
 return {"@type":"Person",name,jobTitle,url};
};
export const normalizeBuyerDecisionTable=raw=>{
 if(raw===false)return false;
 if(raw==null)return undefined;
 if(typeof raw!=="object"||Array.isArray(raw))throw Error("Invalid buyer table");
 const title=str(raw.title,180),intro=str(raw.intro,900);
 const head=(Array.isArray(raw.head)?raw.head:[]).map(value=>str(value,100));
 const rows=(Array.isArray(raw.rows)?raw.rows:[]).slice(0,10).map(row=>Array.isArray(row)?row.map(value=>str(value,500)):[]);
 const links=(Array.isArray(raw.links)?raw.links:[]).slice(0,5).map(pair=>Array.isArray(pair)?[str(pair[0],120),str(pair[1],180)]:[]);
 if(title.length<10||intro.length<35||head.length!==3||head.some(value=>value.length<3)
    ||rows.length<4||rows.some(row=>row.length!==3||row.some(value=>value.length<2))
    ||links.some(([label,url])=>!label||!/^\/(?!\/)[a-zA-Z0-9/_#-]+$/.test(url)))
  throw Error("Buyer decision table needs 3 headings, 4+ valid rows and local links");
 return {title,intro,head,rows,links};
};

