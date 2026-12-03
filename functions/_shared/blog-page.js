// Blog document composition: replace the main region and update page metadata.
import EDITORIAL_EVIDENCE from "../../data/editorial-evidence.json";
import SITE_CONFIG from "../../deployment/site.config.json";
import {blogStructuredScripts} from "./blog-seo.js";
import {actualPublishedDate,contentModifiedDate,esc} from "./blog-content.js";

const SITE_ORIGIN=SITE_CONFIG.site.origin;

export function composePage(template,body,post,route){
 if(!template.includes('<main id="main-content">'))throw Error('Blog page template missing');
 let html=template.replace(/<main id="main-content">[\s\S]*?<\/main>/,'<main id="main-content">'+body+'</main>');
 if(post){
  const url=SITE_ORIGIN+route;
  html=html.replace(/<title>[\s\S]*?<\/title>/,'<title>'+esc(post.title)+'</title>');
  html=html.replace(/<meta name="description" content="[^"]*">/,'<meta name="description" content="'+esc(post.description)+'">');
  html=html.replace(/<link rel="canonical" href="[^"]*">/,'<link rel="canonical" href="'+esc(url)+'">');
  html=html.replace(/<meta property="og:url" content="[^"]*">/,'<meta property="og:url" content="'+esc(url)+'">');
  const social=[['og:title',post.title],['og:description',post.description]];
  for(const [key,value] of social){
   const tag='<meta property="'+key+'" content="'+esc(value)+'">';
   const match=new RegExp('<meta property="'+key+'" content="[^"]*">');
   html=match.test(html)?html.replace(match,tag):html.replace('</head>',tag+'</head>');
  }
  const oldOg=html.match(/<meta property="og:image" content="([^"]*)">/);
  const newOgUrl=SITE_ORIGIN+post.cover;
  if(!oldOg || oldOg[1]!==newOgUrl)
   html=html.replace(/<meta property="og:image:(?:width|height)" content="\d+">/g,'');
  html=html.replace(/<meta property="og:image" content="[^"]*">/,'');
  html=html.replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/g,'');
  const sources=EDITORIAL_EVIDENCE[post.slug]?.sources?.filter(s=>/^https:\/\/(?:www\.fda\.gov|support\.gs1\.org|food\.ec\.europa\.eu|eur-lex\.europa\.eu|www\.iso\.org|www\.eastman\.com|www\.uspto\.gov|www\.pantone\.com|health\.clevelandclinic\.org)\//.test(s.url))||[];
  const schema=blogStructuredScripts({...post,locale:'en'},{url,modifiedDate:contentModifiedDate(post),publishedDate:actualPublishedDate(post),sources});
  html=html.replace('</head>','<meta property="og:image" content="'+esc(SITE_ORIGIN+post.cover)+'">'+schema+'</head>');
 }
 return html;
}

