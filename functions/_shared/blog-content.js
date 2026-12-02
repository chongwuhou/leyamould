// Canonical Blog body/content renderer.
// Data-backed buyer guidance, evidence and editable article fields live here;
// card ordering and document metadata are intentionally separate modules.
import EDITORIAL_EVIDENCE from "../../data/editorial-evidence.json";
import BUYER_PATHWAYS from "../../data/blog-buyer-pathways.json";
import BLOG_FEATURE_PATHWAYS from "../../data/blog-feature-pathways.json";
import BUYER_MATRICES from "../../data/blog-buyer-decision-tables.json";
import BLOG_DEPTH from "../../data/blog-depth-evidence-en.json";
import DEEP_PART1 from "../../data/blog-deep-research-part1.json";
import DEEP_PART2 from "../../data/blog-deep-research-part2.json";
import DEEP_PART3 from "../../data/blog-deep-research-part3.json";
import SOURCE_BLOG_GUIDES from "../../data/blog-guides.json";
import INLINE_PART1 from "../../data/blog-inline-edits-reviewed-part1.json";
import INLINE_PART2 from "../../data/blog-inline-edits-reviewed-part2.json";
import {vettedBlogPerson} from "./blog-validation.js";

const REVIEWED_INLINE={...INLINE_PART1,...INLINE_PART2};
const SOURCE_GUIDE_BY_SLUG=Object.fromEntries(SOURCE_BLOG_GUIDES.map(p=>[p.slug,p]));
const ORIGINAL_GUIDE_INTROS=Object.fromEntries(SOURCE_BLOG_GUIDES.map(post=>[post.slug,post.intro]));
const DEEP_ENTRIES={...BLOG_DEPTH.articles,...DEEP_PART1.articles,...DEEP_PART2.articles,...DEEP_PART3.articles};

export const esc = value => String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));

/** Genuine paragraph-level editorial links, conditional on unchanged D1
 * intro, section heading and paragraph. Owner changes take priority.
 */
export function reviewedBlogParagraphNote(post,section,index){
 const source=SOURCE_GUIDE_BY_SLUG[post?.slug],reviewed=REVIEWED_INLINE[post?.slug];
 if(!source||!reviewed||post?.intro!==source.intro
    ||!Array.isArray(post?.sections)||post.sections.length!==source.sections.length
    ||section?.heading!==source.sections[index]?.heading
    ||section?.paragraph!==source.sections[index]?.paragraph)return "";
 const item=reviewed.find(n=>n.section===index);
 if(!item)return "";
 const writing=item.text?.en;
 if(typeof writing!=="string"||writing.split("{model}").length!==2||!/^[0-9]+$/.test(item.sku))
    throw Error("Invalid reviewed model annotation "+post.slug);
 const [before,after]=writing.split("{model}");
 const link='<a class="blog-editorial__product-link" href="/products/'+esc(item.sku)+'/">model '+esc(item.sku)+'</a>';
 return ' <span class="blog-editorial__product-note" data-editorial-model="'+esc(item.sku)+'">'+esc(before)+link+esc(after)+'</span>';
}

export function reviewedBlogRelatedAtEnd(post){
 // Original legacy D1 rows were imported without the manually reviewed
 // related-guide selections; use the reviewed editorial source ONLY while
 // the published article body remains unchanged. Later owner-picked related
 // slugs take priority. An explicit relatedReading=false suppresses this.
 const source=SOURCE_GUIDE_BY_SLUG[post?.slug];
 if(post?.relatedReading===false)return "";
 const chosen=Array.isArray(post?.related)?post.related:[];
 const pristine=Boolean(source)&&post.intro===source.intro &&
   Array.isArray(post.sections)&&post.sections.length===source.sections.length &&
   post.sections.every((s,i)=>s.heading===source.sections[i].heading&&s.paragraph===source.sections[i].paragraph);
 const selected=chosen.length?chosen:(pristine?source.related:[]);
 const used=new Set(),items=[];
 for(const slug of selected){
  if(typeof slug!=="string"||slug===post.slug||used.has(slug))continue;
  const info=SOURCE_GUIDE_BY_SLUG[slug];
  if(!info)continue;
  items.push(info);used.add(slug);
  if(items.length===3)break;
 }
 if(!items.length)return "";
 let out='<section class="section section--soft blog-related"><div class="shell"><div class="section__head"><div><span class="eyebrow">CONTINUE READING</span><h2 class="section__title">Related Buying Guides</h2></div></div><div class="blog-related__grid">';
 for(const info of items)
  out+='<article class="blog-related__item"><a href="/blog/'+esc(info.slug)+'/"><strong>'+esc(info.title)+'</strong></a><p>'+esc(info.description)+'</p></article>';
 return out+'</div></div></section>';
}

export function renderDepthEvidence(post){
 const row=DEEP_ENTRIES[post?.slug];
 // Any D1 editor update to the article intro overrides this stock source
 // expansion. An explicit false also wins and survives normalized CMS saves.
 const original=row?.baselineIntro??ORIGINAL_GUIDE_INTROS[post?.slug];
 if(!row||!original||post?.depthEvidence===false||String(post?.intro||"").trim()!==original)return "";
 let out='<section class="blog-deep-dive" id="source-reviewed-deep-dive"><h2>'+esc(row.title||'Material sourcing: detailed buyer decisions')+'</h2>';
 for(const section of row.sections)
  out+='<section class="blog-deep-dive__section"><h3>'+esc(section.heading)+'</h3><p>'+esc(section.paragraph)+'</p></section>';
 if(Array.isArray(row.sources)&&row.sources.length){
  out+='<nav class="blog-deep-dive__sources" aria-label="Official research references"><h3>Research references from official authorities</h3><ul>';
  for(const source of row.sources){
   if(!/^https:\/\/(?:www\.fda\.gov|www\.cpsc\.gov|www\.iso\.org|www\.ftc\.gov|www\.ista\.org|www\.eastman\.com|support\.gs1\.org|food\.ec\.europa\.eu|eur-lex\.europa\.eu|echa\.europa\.eu|iccwbo\.org|www\.uspto\.gov|www\.uspto\.gov|www\.pantone\.com|health\.clevelandclinic\.org)\//.test(source.url))continue;
   out+='<li><a href="'+esc(source.url)+'" rel="noopener noreferrer" target="_blank">'+esc(source.label)+' ↗</a></li>';
  }
  out+='</ul><p>These independent educational sources are not certificates of any XUYI product, material or factory.</p></nav>';
 }
 return out+'</section>';
}

export function renderBuyerDecisionTable(post){
 const entry=post?.buyerDecisionTable===false?null:
             (post?.buyerDecisionTable && typeof post.buyerDecisionTable==="object"?
               post.buyerDecisionTable:BUYER_MATRICES.articles[post?.slug]);
 if(!entry)return "";
 const head=entry.head,rows=entry.rows;
 if(!Array.isArray(head)||head.length!==3||!Array.isArray(rows)||rows.length<4)return "";
 if(rows.some(row=>!Array.isArray(row)||row.length!==3))return "";
 const safeLinks=(Array.isArray(entry.links)?entry.links:[]).filter(([label,url])=>
   typeof label==="string"&&typeof url==="string"&&/^\/(?!\/)[A-Za-z0-9/_#-]+$/.test(url));
 let body='<section class="blog-buyer-matrix" id="buyer-decision-table"><h2>'+esc(entry.title)+'</h2><p>'+esc(entry.intro)+'</p><div class="blog-buyer-matrix__scroll"><table><thead><tr>';
 body+=head.map(value=>'<th scope="col">'+esc(value)+'</th>').join('');
 body+='</tr></thead><tbody>';
 for(const cells of rows)
  body+='<tr><th scope="row">'+esc(cells[0])+'</th>'+cells.slice(1).map(value=>'<td>'+esc(value)+'</td>').join('')+'</tr>';
 body+='</tbody></table></div><p class="blog-buyer-matrix__note">Buyer decision criteria, not XUYI certification, published MOQ or guaranteed delivery times. Verify the exact model and market requirements.</p>';
 body+='<nav class="blog-buyer-matrix__links" aria-label="Relevant product and collection references">';
 body+=safeLinks.map(([label,url])=>'<a href="'+esc(url)+'">'+esc(label)+' →</a>').join('');
 return body+'</nav></section>';
}

/** CMS body paragraphs are plain text with optional trusted local links. */
export function renderEditableParagraph(value){
 return esc(value).replace(/\[([^\]\n]{2,100})\]\(\/products\/([a-zA-Z0-9_-]{2,80})\/\)/g,
   (_,label,slug)=>'<a class="blog-editorial__product-link" href="/products/'+slug+'/">'+label+'</a>');
}

function verifiedEvidence(post){
 const evidence=EDITORIAL_EVIDENCE[post?.slug];
 if(!evidence)return "";
 const sourceLinks=evidence.sources.filter(s=>
  /^https:\/\/(?:www\.fda\.gov|support\.gs1\.org|food\.ec\.europa\.eu|eur-lex\.europa\.eu|www\.iso\.org|www\.eastman\.com|www\.uspto\.gov|www\.pantone\.com|health\.clevelandclinic\.org)\//.test(s.url))
  .map(s=>'<li><a href="'+esc(s.url)+'" target="_blank" rel="noopener noreferrer">'+esc(s.label)+' ↗</a></li>').join("");
 if(sourceLinks.length===0)return "";
 return '<section class="blog-evidence" id="primary-sources" aria-labelledby="primary-sources-heading"><span class="eyebrow">SOURCE-CHECKED BUYER NOTES</span><h2 id="primary-sources-heading">'+esc(evidence.title)+'</h2><p>'+esc(evidence.insight)+'</p><p><strong>Practical next step:</strong> '+esc(evidence.next_step)+'</p><h3>Primary references</h3><ul>'+sourceLinks+'</ul><p class="blog-evidence__caveat">External regulations and standards are independent references, not product certification or proof of testing by XUYI. Confirm applicability and the latest rules for the exact product, destination and transaction date.</p></section>';
}

function contentModifiedDate(post){
 const value=String(post?.updated||"").slice(0,10);
 if(renderDepthEvidence(post)&&value<"2026-10-14")return "2026-10-14";
 return EDITORIAL_EVIDENCE[post?.slug] && value<"2026-10-10"?"2026-10-10":value;
}
export function actualPublishedDate(post){
 const raw=String(post?.published_at||post?.updated||"").slice(0,10);
 return /^\d{4}-\d{2}-\d{2}$/.test(raw)?raw:"";
}
export {contentModifiedDate};
const str=(x,max=300)=>String(x??'').trim().slice(0,max);

function reviewedProductNotes(post,sectionIndex){
 if(post?.product_notes===false||!Array.isArray(post?.product_notes))return "";
 const notes=post.product_notes.filter(x=>Number(x?.section)===sectionIndex).slice(0,5);
 const used=new Set();
 let out="";
 for(const note of notes){
  const sku=String(note?.sku||"");
  if(!/^[A-Za-z0-9][A-Za-z0-9-]{1,23}$/.test(sku)||used.has(sku))continue;
  const pattern=str(note?.text?.en,1000);
  const label=str(note?.label?.en,180);
  if(pattern.split("{product}").length!==2||label.length<3)continue;
  used.add(sku);
  const link='<a class="blog-editorial__product-link" href="/products/'+sku+'/">'+esc(label)+'</a>';
  const parts=pattern.split("{product}");
  out+=' <span class="blog-editorial__product-note" data-editorial-model="'+sku+'">'+esc(parts[0])+link+esc(parts[1])+'</span>';
 }
 return out;
}

export function blogHtml(post){
 let body='<section class="page-intro"><div class="shell"><div class="breadcrumb"><a href="/">Home</a> / <a href="/blog/">Blog</a> / Buying Guide</div><span class="eyebrow">XUYI · PLASTIC DRINKWARE</span><h1>'+esc(post.title)+'</h1><p>'+esc(post.description)+'</p></div></section>';
 body+='<section class="section blog-editorial"><div class="shell"><div class="blog-detail__cover"><img src="'+esc(post.cover)+'" alt="'+esc(post.coverAlt||post.title)+'" width="1200" height="800" loading="eager"></div><div class="blog-editorial__layout"><aside class="blog-editorial__aside"><div class="blog-toc"><span class="eyebrow">IN THIS GUIDE</span><nav aria-label="Article sections">';
 for(let i=0;i<post.sections.length;i++)body+='<a href="#article-section-'+i+'">'+esc(post.sections[i].heading)+'</a>';
 const published=actualPublishedDate(post),modified=contentModifiedDate(post);
 const timeline=(published?'<time datetime="'+esc(published)+'">Published '+esc(published)+'</time>':'')+
   (modified&&modified>published?' · <time datetime="'+esc(modified)+'">Reviewed '+esc(modified)+'</time>':'');
 const person=vettedBlogPerson(post);
 const byline='<p class="blog-author-byline"><a rel="author" href="'+esc(person?.url||'/about/')+'">'+
   (person?'By '+esc(person.name)+' · '+esc(person.jobTitle):'By LEYA MOULD · Product Sourcing Editorial Team')+'</a></p>';
 body+='</nav><a class="blog-toc__quote" href="/contact/#inquiry">Discuss your project →</a></div></aside><article class="article blog-editorial__body"><div class="blog-meta"><span>BUYER RESOURCES</span><span>'+timeline+'</span></div>'+byline+'<p class="blog-lede">'+esc(post.intro)+'</p>';
 if(post.checklist?.length){body+='<div class="blog-takeaway"><strong>Before requesting a quote</strong><ul>';for(const tip of post.checklist.slice(0,3))body+='<li>'+esc(tip)+'</li>';body+='</ul></div>'}
 post.sections.forEach((section,i)=>{body+='<section class="blog-section" id="article-section-'+i+'"><h2>'+esc(section.heading)+'</h2><p>'+renderEditableParagraph(section.paragraph)+reviewedBlogParagraphNote(post,section,i)+reviewedProductNotes(post,i)+'</p></section>'});
 body+=verifiedEvidence(post);
 body+=renderBuyerDecisionTable(post);
 body+=renderDepthEvidence(post);
 if(post.checklist?.length){body+='<section class="blog-checklist"><h2>Buyer checklist</h2><ul>';for(const tip of post.checklist)body+='<li>'+esc(tip)+'</li>';body+='</ul></section>'}
 if(post.faqs?.length){body+='<section class="blog-faq"><h2>Frequently asked questions</h2>';for(const q of post.faqs)body+='<details><summary>'+esc(q.question)+'</summary><p>'+esc(q.answer)+'</p></details>';body+='</section>'}
 body+='<div class="blog-editorial__cta"><h2>Need a quote for a specific model?</h2><p>Send the model, expected order quantity, logo requirements and destination market. XUYI can review confirmed material and customization options.</p><a class="button" href="/contact/#inquiry">Request a Plastic Bottle Quote →</a></div>';
 const destination=BUYER_PATHWAYS[post.slug];
 if(destination){
  const allowed={
   "collections/sports-water-bottles":"Compare plastic sports water bottles",
   "collections/kids-water-bottles":"Browse children's bottle models",
   "capabilities/custom-water-bottle":"Review custom plastic bottle options",
   "request-sample":"Plan a product sample request",
   "features/straw-lid":"Explore straw-lid bottle designs",
   "capabilities/oem-odm":"Compare OEM and ODM services"
  };
  if(!Object.hasOwn(allowed,destination))throw Error("Unknown editorial link target");
  body+='<section class="seo-next-buyer"><h2>Continue your sourcing research</h2><p>View this related product or buying guide: <a href="/'+esc(destination)+'/">'+esc(allowed[destination])+' →</a></p></section>';
 }
 if(post.relatedReading===false)body+='<!-- XUYI_OWNER_RELATED_READING_DISABLED -->';
 body+=reviewedBlogRelatedAtEnd(post);
 body+='</article></div></div></section>';
 const features=BLOG_FEATURE_PATHWAYS["blog/"+post.slug]||[];
 if(features.length){
  const labels={
   "applications/everyday-hydration":"Everyday hydration applications",
   "applications/kids-school":"Kids and school bottle applications",
   "applications/outdoor-travel":"Outdoor and travel applications",
   "applications/promotional-gifts":"Promotional gift bottle applications",
   "features/large-capacity":"Large-capacity bottle designs",
   "features/carry-handle":"Carry-handle bottle options",
   "features/gradient-colors":"Gradient-color bottle options",
   "features/straw-lid":"Straw-lid bottle options",
   "blog/bulk-water-bottles-for-school-student-programs":"School and student-program bottle buying guide",
   "blog/corporate-wellness-water-bottle-bulk-sourcing":"Corporate wellness bottle sourcing guide",
   "blog/parks-recreation-water-bottle-bulk-procurement":"Parks and recreation bottle procurement guide"
  };
  let links="";
  for(const target of features){
   if(!Object.hasOwn(labels,target))throw Error("Unexpected curated feature pathway");
   links+='<a href="/'+esc(target)+'/">'+esc(labels[target])+' →</a>';
  }
  body+='<section class="section buyer-pathways" aria-label="Explore related buyer resources"><div class="shell"><h2>Explore related buyer resources</h2><p>Compare relevant use cases, procurement guidance and bottle features before selecting a model.</p><div class="buyer-pathways__links">'+links+'</div></div></section>';
 }
 return body;
}

