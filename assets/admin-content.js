/*
 * Legacy browser entry point retained for bookmarked/admin integrations.
 * admin/index.html loads admin-structured-content.js directly; this adapter
 * only loads it when an older shell still references this filename.
 */
(()=>{
  if(document.querySelector('script[data-leya-structured-content="1"]'))return;
  const script=document.createElement("script");
  script.src="/assets/admin-structured-content.js";
  script.defer=true;
  script.dataset.leyaStructuredContent="1";
  document.head.appendChild(script);
})();
