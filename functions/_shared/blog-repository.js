// Blog persistence boundary.
//
// This module owns D1 schema/query/normalization only. HTML rendering, cards,
// editorial evidence and SEO belong to blog-renderer.js. D1 identifiers remain
// retained for database compatibility; do not add new tables here.
import {normalizeBuyerDecisionTable,str,vettedBlogPerson} from "./blog-validation.js";
import {INDEXES,TABLES} from "./table-names.js";

const slugOk=value=>/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(value)&&value.length<=120;
const IMAGE=/^(\/media\/(?:ppt\/slide-\d{3}\.webp|excel\/row-\d{3}\.webp|group\/[a-z0-9-]+\.webp|blog\/[a-z0-9_-]+\.(?:webp|png|jpg|jpeg))|\/assets\/[a-zA-Z0-9/_-]+\.(?:webp|png|jpg|jpeg))$/;

export async function ensureBlogSchema(db){
 await db.prepare(`CREATE TABLE IF NOT EXISTS ${TABLES.blogPosts} (slug TEXT PRIMARY KEY,status TEXT NOT NULL DEFAULT 'draft',content_json TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,published_at TEXT)`).run();
 await db.prepare(`CREATE INDEX IF NOT EXISTS ${INDEXES.blogStatus} ON ${TABLES.blogPosts}(status,updated_at)`).run();
 await db.prepare(`CREATE TABLE IF NOT EXISTS ${TABLES.blogDrafts} (slug TEXT PRIMARY KEY,draft_json TEXT NOT NULL,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)`).run();
}

export function normalizeBlogPost(raw){
 const slug=str(raw?.slug,140).toLowerCase();if(!slugOk(slug))throw Error('Invalid slug.');
 const title=str(raw?.title,125),description=str(raw?.description,250),intro=str(raw?.intro,2000);
 if(title.length<12||description.length<25||intro.length<50)throw Error('Title, description and introduction must be substantive.');
 const cover=str(raw?.cover,220);if(!IMAGE.test(cover))throw Error('Use a local image path.');
 const coverAlt=str(raw?.coverAlt,240)||title;
 const items=raw?.sections;
 if(!Array.isArray(items)||items.length<2||items.length>24)throw Error('Please write 2–24 article sections.');
 const sections=items.map(section=>({heading:str(section?.heading,140),paragraph:str(section?.paragraph,4200)}));
 if(sections.some(section=>section.heading.length<5||section.paragraph.length<60))throw Error('Each section needs a heading and paragraph.');
 const faqs=(Array.isArray(raw?.faqs)?raw.faqs:[]).slice(0,12).map(item=>({question:str(item?.question,220),answer:str(item?.answer,1500)}));
 if(faqs.some(item=>!item.question||!item.answer))throw Error('FAQ questions and answers must be complete.');
 const checklist=(Array.isArray(raw?.checklist)?raw.checklist:[]).slice(0,16).map(value=>str(value,300)).filter(Boolean);
 const related=(Array.isArray(raw?.related)?raw.related:[]).slice(0,5).map(value=>str(value,120)).filter(slugOk).filter(value=>value!==slug);
 const group=str(raw?.group,70)||'Buyer Resources',updated=new Date().toISOString().slice(0,10);
 const primary_keyword=str(raw?.primary_keyword,110),secondary_keywords=(Array.isArray(raw?.secondary_keywords)?raw.secondary_keywords:[]).slice(0,12).map(value=>str(value,110)).filter(Boolean);
 const buyerDecisionTable=normalizeBuyerDecisionTable(raw?.buyerDecisionTable);
 return {slug,title,description,intro,cover,coverAlt,sections,faqs,checklist,related,group,category:'Buyer Resources',primary_keyword,secondary_keywords,updated,
  ...(buyerDecisionTable!==undefined?{buyerDecisionTable}:{}),
  ...(raw?.depthEvidence===false?{depthEvidence:false}:{}),
  ...(raw?.relatedReading===false?{relatedReading:false}:{}),
  ...(vettedBlogPerson(raw)?{authorPerson:{...vettedBlogPerson(raw),verified:true}}:{})};
}

export async function listBlogPosts(db,status=''){
 await ensureBlogSchema(db);
 const statement=status?db.prepare(`SELECT * FROM ${TABLES.blogPosts} WHERE status=? ORDER BY COALESCE(published_at,updated_at) DESC,slug ASC`).bind(status):db.prepare(`SELECT * FROM ${TABLES.blogPosts} ORDER BY COALESCE(published_at,updated_at) DESC,slug ASC`);
 const rows=(await statement.all()).results||[];
 const saved=(await db.prepare(`SELECT slug FROM ${TABLES.blogDrafts}`).all()).results||[];
 const hasDraft=new Set(saved.map(row=>row.slug));
 return rows.map(row=>{let post={};try{post=JSON.parse(row.content_json)}catch{}return {...post,slug:row.slug,status:row.status,updated_at:row.updated_at,published_at:row.published_at,has_draft:hasDraft.has(row.slug)};});
}

export async function findBlogPost(db,slug){
 await ensureBlogSchema(db);
 const row=await db.prepare(`SELECT * FROM ${TABLES.blogPosts} WHERE slug=?`).bind(slug).first();
 if(!row)return null;
 let post;try{post=JSON.parse(row.content_json)}catch{return null}
 return {...post,status:row.status,updated_at:row.updated_at,published_at:row.published_at};
}

export async function findEditableBlogPost(db,slug){
 const post=await findBlogPost(db,slug);if(!post)return null;
 const draft=await db.prepare(`SELECT draft_json FROM ${TABLES.blogDrafts} WHERE slug=?`).bind(slug).first();
 if(!draft)return post;
 try{return {...JSON.parse(draft.draft_json),status:post.status,isDraftVersion:true,slug,published_at:post.published_at}}
 catch{return post}
}


