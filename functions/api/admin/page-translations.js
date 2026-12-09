import {check,finishReview,mouldRouteForPost,readOverride,ReviewedConflict,writeOverride} from "../../_shared/reviewed-batch.js";
import { TABLES } from "../../_shared/table-names.js";
// Reviewed full-page HTML translations, stored in LEYA MOULD's translation
// override table. Translation drafts must be reviewed before publication.
import { authorizedBuildRequest } from "../../_shared/build-auth.js";
import { loadSiteSetting } from "../../_shared/settings-repository.js";
import { defaultLanguageConfig,normalizeLanguageConfig } from "../../_shared/language-settings.js";
import { MOULD_ROUTES, mouldModelFromRoute } from "../../_shared/route-manifest.js";
import {ensureProductSeo,canonicalProductSlug} from "../../_shared/product-seo.js";
import {blogCard,esc,sortLocalizedBlogIndexByD1Order} from "../../_shared/blog-renderer.js";
import {listBlogPosts} from "../../_shared/blog-repository.js";
const respond=(body,status=200)=>Response.json(body,{status,headers:{"cache-control":"no-store","x-robots-tag":"noindex,nofollow,noarchive"}});
const clean=(v,n)=>String(v??"").trim().slice(0,n);
async function requireAdmin(c){
  if(!c.env.ADMIN_TOKEN)return respond({error:"Admin not configured"},503);
  if(!(await authorizedBuildRequest(c.request,c.env)))return respond({error:"Unauthorized"},401);
  if(!c.env.LEYA_DB)return respond({error:"LEYA_DB missing"},503);
  return null;
}
async function configuredRoutes(db){
  try{return ((await db.prepare("SELECT route FROM site_pages ORDER BY route LIMIT 500").all()).results||[])
    .map(row=>String(row.route||"")).filter(Boolean)}catch{return []}
}

async function publishedSource(db,slug,guards){
  const row=await db.prepare(`SELECT content_json FROM ${TABLES.blogPosts} WHERE slug=? AND status='published'`).bind(slug).first();
  if(!row)throw new ReviewedConflict("Article must be published before approving a translation");
  let post;try{post=JSON.parse(row.content_json)}catch{}
  if(!post||typeof post!=="object"||Array.isArray(post))throw new ReviewedConflict("Published article source is invalid");
  guards.push(check(db,`EXISTS(SELECT 1 FROM ${TABLES.blogPosts} WHERE slug=? AND status='published' AND content_json=?)`,slug,row.content_json));
  return {...post,slug};
}
async function saveBlogTranslationBatch(c,items){
  if(!Array.isArray(items)||!items.length||items.length>250)return respond({error:"Bulk translation batch must contain 1-250 items"},400);
  const db=c.env.LEYA_DB;
  const languageRow=await loadSiteSetting(db,"language_config",defaultLanguageConfig());
  const languageConfig=normalizeLanguageConfig(languageRow.value);
  const allowedLocales=new Set(languageConfig.languages.filter(lang=>lang.code!==languageConfig.sourceLocale).map(lang=>lang.code));
  const seen=new Set(),statements=[],guards=[];
  for(const item of items){
    const route=clean(item?.route,250),locale=clean(item?.locale,12).toLowerCase();
    const title=clean(item?.title,180),description=clean(item?.description,450),html=clean(item?.mainHtml,250000);
    const blogMatch=/^\/blog\/([a-z0-9][a-z0-9-]{1,119})\/$/.exec(route);
    if(!blogMatch||!allowedLocales.has(locale))return respond({error:"Bulk item must target a published Blog detail route and configured non-source locale",route,locale},400);
    const key=locale+"|"+route;
    if(seen.has(key))return respond({error:"Duplicate bulk translation item",route,locale},400);
    seen.add(key);

    if(!title||!description||html.length<120||!/<(?:section|article|div|h1)\b/i.test(html))
      return respond({error:"Full translated title, description and main HTML required",route,locale},400);
    if(/<\s*(?:script|iframe|object|embed|form|style|link|base|meta|svg|math|template)\b|\bon[a-z-]+\s*=|\bsrcdoc\s*=|(?:javascript|vbscript|data)\s*:/i.test(html))
      return respond({error:"Unsafe HTML in translated content",route,locale},400);
    const source=await publishedSource(db,blogMatch[1],guards);
    const canonical=mouldRouteForPost(source);
    const keyName="page:"+(canonical||route);
    const old=await readOverride(db,keyName,locale,guards);
    if(!canonical && old===null)throw new ReviewedConflict("No reviewed canonical translation resource for this article");
    const next=JSON.stringify({title,description,mainHtml:html});
    if(old!==null && old!==next && item.expectedTranslatedJson!==old)throw new ReviewedConflict("Existing translation requires its reviewed prior version");
    if(old!==next)statements.push(writeOverride(db,keyName,locale,next));
  }
  const revision=await finishReview(db,guards,statements);
  return respond({saved:true,reviewed:true,bulk:true,count:items.length,...revision});
}

export async function onRequestGet(c){
  const denied=await requireAdmin(c);if(denied)return denied;
  const rows=(await c.env.LEYA_DB.prepare(
    `SELECT resource_id,locale,translated_json,reviewed_at FROM ${TABLES.translationOverrides} WHERE resource_id LIKE 'page:%' ORDER BY locale,resource_id LIMIT 12000`
  ).all()).results||[];
  return respond({items:rows.map(x=>({route:x.resource_id.slice(5),locale:x.locale,
    content:JSON.parse(x.translated_json),reviewedAt:x.reviewed_at}))});
}
async function saveRequest(c){
  const denied=await requireAdmin(c);if(denied)return denied;
  let p;try{p=await c.request.json()}catch{return respond({error:"Invalid JSON"},400)}
  if(p?.action==="bulk-update")return saveBlogTranslationBatch(c,p.items);
  const route=clean(p.route,250),locale=clean(p.locale,12).toLowerCase();
  const title=clean(p.title,180),description=clean(p.description,450),html=clean(p.mainHtml,250000);
  if(!(route==="/"||/^\/(?:[A-Za-z0-9_-]+\/)+$/.test(route)||/^\/[A-Za-z0-9_-]+(?:\/[A-Za-z0-9_-]+)*\.html$/.test(route)))
    return respond({error:"Invalid LEYA route"},400);
  const db=c.env.LEYA_DB;
  const languageRow=await loadSiteSetting(db,"language_config",defaultLanguageConfig());
  const languageConfig=normalizeLanguageConfig(languageRow.value);
  // Translation may be prepared while a language remains disabled/draft.
  // Publication is gated separately by publishReady and the build registry.
  if(locale===languageConfig.sourceLocale||
     !languageConfig.languages.some(lang=>lang.code===locale))
    return respond({error:"Locale must exist in the LEYA MOULD language registry and differ from the source language"},400);
  if(!title||!description||html.length<120||!/<(?:section|article|div|h1)\b/i.test(html))
    return respond({error:"Full translated title, description and main HTML required"},400);
  if(/<\s*(?:script|iframe|object|embed|form|style|link|base|meta|svg|math|template)\b|\bon[a-z-]+\s*=|\bsrcdoc\s*=|(?:javascript|vbscript|data)\s*:/i.test(html))
    return respond({error:"Unsafe HTML in translated content"},400);
  const configured=new Set(await configuredRoutes(db));
  const blogMatch=/^\/blog\/([a-z0-9][a-z0-9-]{1,119})\/$/.exec(route);
  const productMatch=/^\/product\/([A-Za-z0-9][A-Za-z0-9-]{1,80})\.html$/.exec(route);
  const guards=[];
  let sourcePost=null,canonical=null;
  if(blogMatch){
    sourcePost=await publishedSource(db,blogMatch[1],guards);
    canonical=mouldRouteForPost(sourcePost);
  }else if(productMatch){
    // Product eligibility comes from D1. The static route manifest is only a
    // compatibility index and cannot authorize a product translation.
    const rawSlug=productMatch[1],model=mouldModelFromRoute(route)||rawSlug.toLowerCase();
    const aliases=[model];
    const marks=aliases.map(()=>"?").join(",");
    let record;
    try{record=await db.prepare(`SELECT publication_status FROM ${TABLES.productContent} WHERE model IN (`+marks+") LIMIT 1")
      .bind(...aliases).first()}
    catch{return respond({error:"Unable to validate D1 product route"},503)}
    if(record?.publication_status!=="published")
      return respond({error:"Product must be published in English before translating"},409);
  }else if(!MOULD_ROUTES.has(route)&&!configured.has(route)){
    return respond({error:"Unknown LEYA MOULD route"},400);
  }
  const translatedJson=JSON.stringify({title,description,mainHtml:html});
  const resource="page:"+(canonical||route),original=await readOverride(db,resource,locale,guards);
  if(blogMatch&&!canonical&&original===null)throw new ReviewedConflict("No reviewed canonical translation resource for this article");
  if(p.expectedTranslatedJson!==undefined && original!==p.expectedTranslatedJson)throw new ReviewedConflict("Translation changed since review");
  const statements=original===translatedJson?[]:[writeOverride(db,resource,locale,translatedJson)];
  if(blogMatch && !canonical){
    const indexRow={translated_json:await readOverride(db,"page:/blog/",locale,guards)};
    if(!indexRow?.translated_json)return respond({error:"The target language Blog index is not initialized"},409);
    let index;try{index=JSON.parse(indexRow.translated_json)}catch{return respond({error:"Target language Blog index JSON is invalid"},409)}
    const slug=blogMatch[1],localePrefixes=new Set(languageConfig.languages.map(lang=>lang.pathPrefix).filter(Boolean));
    const canonicalBlogPath=href=>{
      const parts=String(href||"").split("?")[0].split("/").filter(Boolean);
      if(parts.length===2&&parts[0]==="blog")return "/blog/"+parts[1]+"/";
      if(parts.length===3&&localePrefixes.has(parts[0])&&parts[1]==="blog")return "/blog/"+parts[2]+"/";
      return "";
    };
    const cardRe=/<article class="news-card">[\s\S]*?<\/article>/g;
    const current=String(index.mainHtml||""),cards=[...current.matchAll(cardRe)],matched=cards.filter(item=>[...item[0].matchAll(/href="([^"]+)"/g)].some(match=>canonicalBlogPath(match[1])==="/blog/"+slug+"/"));
    const d1Order=(await listBlogPosts(db,"published")).map(post=>post.slug);
    if(!d1Order.includes(slug))return respond({error:"Published D1 Blog order does not contain this article"},409);
    if(matched.length>1)return respond({error:"Target language Blog index contains duplicate cards"},409);
    let nextIndex=current;
    if(matched.length===1){
      const oldCard=matched[0][0];
      const updatedCard=oldCard
        .replace(/(<h3><a[^>]*>)[\s\S]*?(<\/a><\/h3>)/i,"$1"+esc(title)+"$2")
        .replace(/(<p>)[\s\S]*?(<\/p>)/i,"$1"+esc(description)+"$2");
      nextIndex=current.replace(oldCard,updatedCard);
    }else{
      const card=blogCard({...sourcePost,slug,title,description});
      const tail="</div></div></section>";
      if(!current.endsWith(tail))return respond({error:"Target language Blog index has an unexpected structure"},409);
      nextIndex=current.slice(0,-tail.length)+card+tail;
    }
    let ordered;try{ordered=sortLocalizedBlogIndexByD1Order(nextIndex,d1Order)}catch(error){return respond({error:"Target language Blog index failed D1 order validation: "+String(error.message||error)},409)}
    const nextIndexJson=JSON.stringify({...index,mainHtml:ordered});
    if(nextIndexJson!==indexRow.translated_json)statements.push(writeOverride(db,"page:/blog/",locale,nextIndexJson));
  }
  if(route.startsWith("/product/")){
    await ensureProductSeo(db);
    const slug=canonicalProductSlug(route.split("/")[2].replace(/\.html$/,""));
    statements.push(db.prepare(`INSERT INTO ${TABLES.productSeo}(slug,locale,seo_title,meta_description,updated_at) VALUES(?,?,?,?,CURRENT_TIMESTAMP) `+
      "ON CONFLICT(slug,locale) DO UPDATE SET seo_title=excluded.seo_title,meta_description=excluded.meta_description,updated_at=CURRENT_TIMESTAMP")
      .bind(slug,locale,title,description));
  }
  const revision=await finishReview(db,guards,statements);
  return respond({saved:true,reviewed:true,route:canonical||route,locale,...revision});
}
export async function onRequestPost(c){
  try{return await saveRequest(c)}catch(e){
    return e instanceof ReviewedConflict?respond({error:e.message},409):respond({error:"Translation write failed"},503);
  }
}
