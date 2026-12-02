import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const source=path=>readFileSync(new URL("../"+path,import.meta.url),"utf8");
const url=contents=>"data:text/javascript;base64,"+Buffer.from(contents).toString("base64");
const tables=source("functions/_shared/table-names.js");
const tableConst=tables.match(/export const TABLES=[\s\S]*?\n\}\);/)[0].replace("export const ","const ");
const usage=source("functions/_shared/r2-usage.js")
 .replace(/import \{\s*TABLES\s*\} from "\.\/table-names\.js";\r?\n/,tableConst);
const productSource=source("functions/_shared/new-product.js")
 .replace('import {MANAGED_MODELS} from "./route-manifest.js";','const MANAGED_MODELS=new Set(["2095"]);')
 .replace('import {imageKey} from "./r2-usage.js";','import {imageKey} from "'+url(usage)+'";');
assert.equal(usage.includes("./table-names.js"),false,"r2 usage fixture must be self-contained");
assert.equal(productSource.includes("./table-names.js"),false,"product fixture must be self-contained");
const norm=await import(url(productSource));
const img="/media/product/"+"a".repeat(32)+".webp";
const good={category:"Water / Beverage Cap Mould",name:"QA Bottle",titleEs:"Botella QA",material:"PP",capacity:"750ml",
 description:"Only used to test manual product flow.",descriptionEs:"Solo para probar el flujo manual de producto.",image:img,seoTitle:"QA | XUYI",seoDescription:"QA test",
 sourceDocument:"puyunsm(1).pdf",sourcePage:"2",sourceSha256:"a".repeat(64),sourceImageSha256:"b".repeat(64),
 imageReviewStatus:"visually_reviewed_source_crop"};
const moduleCopy=label=>({hero:{title:label+" hero"},products:[{title:label+" product",body:"Product context",image:""}],advantages:[{title:"Stable tooling",body:"Reviewed process"}],samples:[{image:"",alt:"Sample"}],quality:[{label:"QC",title:"Quality",body:"Recorded checks"}],technology:{title:"Technology",items:[{title:"Cooling",body:"Controlled cooling",image:"",bullets:["Trial evidence"]}]},projectBrief:{scenarios:[{title:"Use",body:"Production use"},{title:"Line",body:"Machine line"}],parameters:[{title:"Resin",body:"Resin grade"},{title:"Cavities",body:"Cavity target"}],quoteChecklist:["Drawing","Machine data","Trial criteria"],sources:[{label:"Project brief",url:"https://leyamould.com/contact/",note:"Buyer supplied"}],evidenceNote:"Final scope follows the approved drawing and trial record."}});
const sections=[{title:"Scope",body:"Reviewed product scope.",bullets:["Drawing review"]},{title:"Trial",body:"Trial and acceptance record.",bullets:["Sample check"]}];
const faqs=[{question:"What is reviewed first?",answer:"The drawing and intended process."},{question:"What data is needed?",answer:"Resin, cavities and machine interface."},{question:"How is trial evidence handled?",answer:"Samples and agreed checks are recorded."},{question:"What confirms final scope?",answer:"The approved drawing and trial record."}];
assert.equal(norm.normalizeNewProduct("bottle-qa-9001",good,"published").newProduct,true);
assert.throws(()=>norm.normalizeNewProduct("2095",good),"must not override existing original model");
assert.throws(()=>norm.normalizeNewProduct("other/route",good));
assert.throws(()=>norm.normalizeNewProduct("bottle-q",{}, "published"));
assert.throws(()=>norm.normalizeNewProduct("bottle-q",{...good,image:"https://example.org/a.jpg"},"published"));
assert.equal(norm.normalizeNewProduct("bottle-q",{...good,image:""}, "draft").image,"");
assert.throws(()=>norm.normalizeNewProduct("bottle-q",{...good,sourceSha256:"bad"},"draft"));
assert.throws(()=>norm.normalizeNewProduct("bottle-q",{...good,sourceImageSha256:"bad"},"draft"));
const editable=norm.normalizeNewProduct("bottle-q",{...good,image:"/media/product/"+"c".repeat(32)+".webp",
 sourceImageSha256:"",imageReviewStatus:"pending_manual_review"},"draft");
assert.equal(editable.sourceImageSha256,"","Admin image replacement can clear the old source-image hash");
assert.throws(()=>norm.normalizeNewProduct("bottle-q",{...good,imageReviewStatus:"pending_manual_review"},"published"),
 "Replacement images must be reviewed before publication");
let dbRows=new Map(),revision=5,assetFound=false;
globalThis.__allowed={value:false};
globalThis.__rev={value:revision};
globalThis.__raceInsert={value:false};
const apiText=source("functions/api/admin/product-content.js")
 .replace('import { TABLES } from "../../_shared/table-names.js";',tableConst)
 .replace('import { authorizedBuildRequest } from "../../_shared/build-auth.js";','const authorizedBuildRequest=async()=>true;')
 .replace('import { bumpPublishRevision } from "../../_shared/settings-repository.js";','const bumpPublishRevision=async()=>({revision:++globalThis.__rev.value});')
 .replace('import { loadLanguageConfig } from "../../_shared/language-settings.js";','const loadLanguageConfig=async()=>({sourceLocale:"en",languages:[]});')
 .replace(/import \{ MANAGED_MODELS, MOULD_PUBLIC_ROUTES, isMouldModel, mouldRoute \} from "\.\.\/\.\.\/_shared\/route-manifest\.js";/,
  'const MANAGED_MODELS=new Set(["2095","LO-008"]);const MOULD_PUBLIC_ROUTES=new Map();const isMouldModel=value=>/^[a-z0-9][a-z0-9-]{1,63}$/.test(String(value||""));const mouldRoute=model=>"/products/"+String(model||"")+"/";')
 .replace('import { authorizeAdminRequest } from "../../_shared/admin-security.js";','const authorizeAdminRequest=async()=>globalThis.__allowed.value;')
 .replace('import { normalizeNewProduct,CATEGORY_OPTIONS } from "../../_shared/new-product.js";','import {normalizeNewProduct,CATEGORY_OPTIONS} from "'+url(productSource)+'";')
 .replace('import { imageKey } from "../../_shared/r2-usage.js";','import {imageKey} from "'+url(usage)+'";')
 .replace('import {ensureProductSeo,canonicalProductSlug,normalizeProductSeo,upsertProductSeo} from "../../_shared/product-seo.js";',
  'const ensureProductSeo=async()=>{};const canonicalProductSlug=s=>s.toLowerCase();const normalizeProductSeo=s=>s;const upsertProductSeo=async()=>{};');
const api=await import(url(apiText));
const db={
 prepare(sql){
  return {
   bind(...args){
    return {
     first:async()=>{
      const row=dbRows.get(args[0]);
      return row?{content_json:row.content,publication_status:row.status}:null;
     },
     run:async()=>{
      if(sql.includes("INSERT INTO xuyi_product_content")){
       if(sql.includes("ON CONFLICT(model) DO NOTHING")){
        if(globalThis.__raceInsert.value&&!dbRows.has(args[0])){
         dbRows.set(args[0],{content:JSON.stringify({newProduct:true,name:"Concurrent owner value"}),status:"draft"});
         globalThis.__raceInsert.value=false;
         return {success:true,meta:{changes:0}};
        }
        if(dbRows.has(args[0]))return {success:true,meta:{changes:0}};
       }
       dbRows.set(args[0],{content:args[1],status:args[2]});
       return {success:true,meta:{changes:1}};
      }
      return {success:true,meta:{changes:1}};
     }
    };
   },
   run:async()=>({success:true}),
   all:async()=>({results:[...dbRows].map(([model,row])=>({
    model,content_json:row.content,publication_status:row.status,updated_at:"2026-10-10"
   }))})
  };
 }
};
const env={ADMIN_TOKEN:"test-admin",LEYA_DB:db,
 LEYA_ASSETS:{head:async()=>assetFound?{size:15200}:null}};
const ctx=body=>({request:new Request("https://leyamould.com/api/admin/product-content",{
 method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(body)}),env});
const payload=(model,status,content)=>({action:"create_product",model,status,content});
let res=await api.onRequestPost(ctx(payload("bottle-qa-9001","published",good)));
assert.equal(res.status,401,"Build token must not be able to create new products");
globalThis.__allowed.value=true;
res=await api.onRequestPost(ctx(payload("2095","draft",good)));
assert.equal(res.status,400,"Legacy model collisions rejected");
res=await api.onRequestPost(ctx(payload("bottle-qa-9001","published",good)));
assert.equal(res.status,409,"Missing R2 image rejects publication");
assetFound=true;
res=await api.onRequestPost(ctx(payload("bottle-qa-9001","draft",{...good,image:""})));
assert.equal(res.status,200,"New product draft may save without image");
assert.equal(dbRows.get("bottle-qa-9001").status,"draft");
const structuredPayload={...good}; delete structuredPayload.category;
res=await api.onRequestPost(ctx({action:"save_product",model:"bottle-qa-9001",status:"published",content:{...structuredPayload,structured:moduleCopy("QA Bottle"),structuredEs:moduleCopy("Botella QA"),sections,sectionsEs:sections,faqs,faqsEs:faqs}}));
assert.equal(res.status,200,"New product publishes with verified R2 image");
const output=await res.json();
assert.equal(output.route,"/products/bottle-qa-9001/");
assert.equal(output.revision,7);
assert.equal(dbRows.get("bottle-qa-9001").status,"published");
res=await api.onRequestPost(ctx({...payload("bottle-qa-9001","draft",{...good,name:"Overwrite attempt"}),createOnly:true}));
assert.equal(res.status,409,"Create-only import rejects an existing D1 product");
assert.equal(JSON.parse(dbRows.get("bottle-qa-9001").content).name,"QA Bottle","Existing owner content remains unchanged");
globalThis.__raceInsert.value=true;
res=await api.onRequestPost(ctx({...payload("bottle-qa-race","draft",{...good,image:""}),createOnly:true}));
assert.equal(res.status,409,"Atomic create-only insert rejects a concurrent duplicate");
assert.equal(JSON.parse(dbRows.get("bottle-qa-race").content).name,"Concurrent owner value","Concurrent owner write is not overwritten");
res=await api.onRequestPost(ctx(payload("bottle-qa-9001","draft",{...good,name:"Owner-edited product copy"})));
assert.equal(res.status,200,"Existing imported new products remain editable");
assert.equal(JSON.parse(dbRows.get("bottle-qa-9001").content).name,"Owner-edited product copy","D1 owner edit is saved");
const list=await (await api.onRequestGet({request:new Request("https://leyamould.com/api/admin/product-content"),env})).json();
assert.equal(list.items.length,2);
assert.equal(list.categories.length,9);
assert.equal(list.items[0].content.newProduct,true);
assert.deepEqual(list.catalogModels,["2095","LO-008","bottle-qa-9001","bottle-qa-race"],"Source and verified dynamic models remain searchable");
console.log("XUYI_SINGLE_PRODUCT_CMS_API_TESTS_PASSED; isolated mock only; no remote D1 writes");


