// Generated runtime adapter for data/mould-route-manifest.json.
// The JSON file is the editable source; keep this adapter in parity with it.
// Manifest SHA256: 70099b07f10146dd7b72a3b16b15785591c05240d0bdbe47de0d24caa203b4ef
export const PRODUCT_FAMILIES = Object.freeze([
  Object.freeze({slug:"mineral-water-closure-cap-molds",route:"/product/Mineral-Water-Closure-cap-Molds.html"}),
  Object.freeze({slug:"five-gallon-water-cap-mould",route:"/product/5-Gallon-Water-Cap-Mould.html"}),
  Object.freeze({slug:"oil-bottle-cap-mould",route:"/product/Oil-bottle-cap-mould.html"}),
  Object.freeze({slug:"flip-top-caps-mould",route:"/product/Flip-top-caps-mould.html"}),
  Object.freeze({slug:"engine-oil-cap-mould",route:"/product/Engine-Oil-Cap-Mould.html"}),
  Object.freeze({slug:"food-packaging-cap-mould",route:"/product/Food-Packaging-Cap-Mould.html"}),
  Object.freeze({slug:"medical-cap-mould",route:"/product/Medical-Cap-Mould.html"}),
  Object.freeze({slug:"personal-care-cap-mould",route:"/product/Personal-Care-Cap-Mould.html"}),
  Object.freeze({slug:"functional-cap-mould",route:"/product/Functional-Cap-Mould.html"}),
  Object.freeze({slug:"plastic-handle-cap-mould",route:"/product/Plastic-Handle-Cap-mould.html"}),
  Object.freeze({slug:"wine-cap-mould",route:"/product/Wine-Cap-Mould.html"}),
  Object.freeze({slug:"pet-preform-mould",route:"/product/PET-Preform-Mould.html"}),
  Object.freeze({slug:"blow-bottle-mould",route:"/product/Blow-Bottle-Mould.html"}),
]);
export const SITE_ROUTES = Object.freeze([
  "/", "/about/", "/products/", "/Plastic-cap-mold.html", "/capabilities/", "/capabilities/mould-design/", "/capabilities/precision-manufacturing/", "/capabilities/trial-sampling/", "/manufacturing/", "/quality-control/", "/request-sample/", "/contact/", "/samples/", "/news/", "/news/Bottle-cap-molds.html", "/Bottle-Cap-Machine/Bottle-Cap-Machine.html", "/video/", "/faq/", "/privacy-policy/"
]);
export const LEGACY_ALIASES = Object.freeze([
  Object.freeze({from:"/about/about_us.html",to:"/about/"}),
  Object.freeze({from:"/about/ABOUT_US.html",to:"/about/"}),
  Object.freeze({from:"/machine/Cap-Auxiliary-Machines.html",to:"/capabilities/"}),
  Object.freeze({from:"/contact/contact_us.html",to:"/contact/"}),
  Object.freeze({from:"/cap-samples/Sample.html",to:"/samples/"}),
  Object.freeze({from:"/news/news.html",to:"/news/"}),
  Object.freeze({from:"/videolist/Cap-Mold-Video.html",to:"/video/"}),
  Object.freeze({from:"/about/FAQs.html",to:"/faq/"}),
  Object.freeze({from:"/blog/",to:"/news/"}),
]);
export const PRODUCT_ROUTE_BY_SLUG = new Map(PRODUCT_FAMILIES.map(row=>[row.slug,row.route]));
export const PRODUCT_SLUG_BY_ROUTE = new Map(PRODUCT_FAMILIES.map(row=>[row.route,row.slug]));

// Canonical runtime route API.  Keep every public route decision in this
// generated manifest; mould-routes.js is only a compatibility adapter for
// historical callers and must not become a second source of truth.
export const MOULD_MODELS = new Set(PRODUCT_FAMILIES.map(row=>row.slug));
export const MOULD_PUBLIC_ROUTES = PRODUCT_ROUTE_BY_SLUG;
export function mouldRoute(model) { const key=String(model || "").toLowerCase(); return PRODUCT_ROUTE_BY_SLUG.get(key) || "/product/" + key + ".html"; }
export function mouldModelFromRoute(route) { const value=String(route || ""); const direct=PRODUCT_SLUG_BY_ROUTE.get(value); if (direct) return direct; const match=value.match(/^\/product\/([a-z0-9][a-z0-9-]{1,63})\.html$/i); return match ? match[1].toLowerCase() : ""; }
export const MOULD_ROUTES = new Set([ ...SITE_ROUTES, ...[...MOULD_PUBLIC_ROUTES.values()], ...[...MOULD_MODELS].map(slug => "/product/" + slug + ".html") ]);
export const MANAGED_MODELS = MOULD_MODELS;
export const MANAGED_ROUTES = MOULD_ROUTES;
export const DYNAMIC_MODEL_RE = /^[a-z0-9][a-z0-9-]{1,63}$/;
export const DYNAMIC_PRODUCT_ROUTE_RE = /^\/product\/[a-z0-9][a-z0-9-]{1,63}\.html$/;
export function isMouldModel(value) { return DYNAMIC_MODEL_RE.test(String(value || "")); }
export function isMouldProductRoute(value) { return DYNAMIC_PRODUCT_ROUTE_RE.test(String(value || "")); }
export function isMouldRoute(value) { const route=String(value || ""); return MOULD_ROUTES.has(route) || isMouldProductRoute(route); }

