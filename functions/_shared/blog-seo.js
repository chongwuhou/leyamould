// Blog SEO/structured-data boundary. It accepts normalized D1 post data and
// returns schema fragments; it does not query D1 or decide editorial content.
import {vettedBlogPerson} from "./blog-validation.js";

const safe=value=>JSON.stringify(value).replace(/</g,"\\u003c");
export function blogStructuredScripts(post,{url,modifiedDate,publishedDate,sources=[]}={}){
 const graph={"@context":"https://schema.org","@type":"BlogPosting",headline:post.title,description:post.description,inLanguage:post.locale||"en",dateModified:modifiedDate||undefined,mainEntityOfPage:url,author:vettedBlogPerson(post)||{"@type":"Organization",name:"LEYA MOULD",url:"https://leyamould.com/about/"},publisher:{"@type":"Organization",name:"LEYA MOULD"},image:["https://leyamould.com"+post.cover]};
 if(publishedDate)graph.datePublished=publishedDate;
 if(Array.isArray(sources)&&sources.length)graph.citation=sources.filter(source=>source&&source.url).map(source=>({"@type":"CreativeWork",name:source.label||source.url,url:source.url}));
 const validFaqs=Array.isArray(post.faqs)?post.faqs.filter(item=>typeof item?.question==="string"&&item.question.trim()&&typeof item?.answer==="string"&&item.answer.trim()):[];
 const faq=validFaqs.length?{"@context":"https://schema.org","@type":"FAQPage",inLanguage:post.locale||"en",url,mainEntity:validFaqs.map(item=>({"@type":"Question",name:item.question,acceptedAnswer:{"@type":"Answer",text:item.answer}}))}:null;
 return '<script type="application/ld+json">'+safe(graph)+'</script>'+(faq?'<script type="application/ld+json">'+safe(faq)+'</script>':'');
}

